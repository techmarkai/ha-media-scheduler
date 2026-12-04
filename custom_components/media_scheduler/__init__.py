"""Media Scheduler - web UI for scheduling playback of files in a media folder."""
from __future__ import annotations

import logging
import os

from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.components.frontend import (
    add_extra_js_url,
    async_register_built_in_panel,
    async_remove_panel,
    remove_extra_js_url,
)
from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import CONF_MEDIA_ROOT, CONF_PLAYERS, CONF_RADIO, DOMAIN, MEDIA_ROOT
from . import media, radio
from .media import (
    CHUNK,
    MAX_UPLOAD_BYTES,
    MediaError,
    create_folder,
    delete_target,
    inspect_target,
    list_folders,
    list_media_files,
    open_for_upload,
)
from .scheduler import ScheduleManager

_LOGGER = logging.getLogger(__name__)

PANEL_URL = "/media_scheduler_static"
# No YAML options; `media_scheduler:` on its own is the whole config.
CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Turn a legacy `media_scheduler:` YAML line into a config entry."""
    if DOMAIN in config:
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN, context={"source": SOURCE_IMPORT}, data={}
            )
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    root = entry.options.get(CONF_MEDIA_ROOT, MEDIA_ROOT)
    uri = media.source_uri_for(hass.config.media_dirs, root)
    if uri is None:
        _LOGGER.error("%s is not inside a media folder %s; using %s",
                      root, hass.config.media_dirs, MEDIA_ROOT)
        root, uri = MEDIA_ROOT, media.source_uri_for(hass.config.media_dirs, MEDIA_ROOT)
    # ponytail: module-level root, fine for a single-instance integration
    media.configure(root, uri or media.SOURCE_URI)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    manager = ScheduleManager(hass)
    manager.allowed = list(entry.options.get(CONF_PLAYERS, []))
    manager.radio = [i for i in entry.options.get(CONF_RADIO, list(radio.BY_ID)) if i in radio.BY_ID]
    await manager.async_load()
    hass.data[DOMAIN] = manager

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, lambda _e: manager.shutdown())
    )

    panel_dir = os.path.join(os.path.dirname(__file__), "panel")
    # aiohttp routes can't be removed, so views/static path register once per
    # HA run; a reload only rebuilds the manager and the panel.
    if not hass.data.get(f"{DOMAIN}_http"):
        hass.data[f"{DOMAIN}_http"] = True
        for view in (MediaFilesView, MediaFolderView, MediaUploadView,
                     MediaDeleteView, SchedulesView, ScheduleView, PlayView, RadioView, CardView):
            hass.http.register_view(view)
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_URL, panel_dir, cache_headers=False)]
        )
    # The frontend caches a custom panel's ES module by URL (service worker
    # included), so a redeployed panel.js is never re-fetched without this.
    version = int(
        await hass.async_add_executor_job(os.path.getmtime, os.path.join(panel_dir, "panel.js"))
    )
    # Lovelace cards load on every dashboard; no manual resource needed.
    cards_v = int(
        await hass.async_add_executor_job(os.path.getmtime, os.path.join(panel_dir, "cards.js"))
    )
    cards_url = f"{PANEL_URL}/cards.js?v={cards_v}"
    add_extra_js_url(hass, cards_url)
    entry.async_on_unload(lambda: remove_extra_js_url(hass, cards_url))
    async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title="Media Scheduler",
        sidebar_icon="mdi:playlist-music",
        frontend_url_path="media-scheduler",
        require_admin=True,
        config={
            "_panel_custom": {
                "name": "media-scheduler-panel",
                "module_url": f"{PANEL_URL}/panel.js?v={version}",
                "embed_iframe": False,
                "trust_external": False,
            }
        },
    )
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    async_remove_panel(hass, "media-scheduler")
    manager = hass.data.pop(DOMAIN, None)
    if manager:
        manager.shutdown()
    return True


def _schedules_using(hass: HomeAssistant, rel: str, kind: str) -> list[str]:
    """Names of schedules that reference this file, or anything in this folder."""
    manager = hass.data[DOMAIN]
    prefix = rel + "/"
    out = []
    for s in manager.schedules.values():
        for f in s["files"]:
            if f == rel or (kind == "folder" and f.startswith(prefix)):
                out.append(s["name"])
                break
    return out


class MediaFilesView(HomeAssistantView):
    """GET the files and folders available in the media folder."""

    url = "/api/media_scheduler/files"
    name = "api:media_scheduler:files"

    async def get(self, request):
        hass = request.app["hass"]
        files = await hass.async_add_executor_job(list_media_files)
        folders = await hass.async_add_executor_job(list_folders)
        return self.json({
            "files": files, "folders": folders, "root": media.MEDIA_ROOT,
            "players": hass.data[DOMAIN].allowed,
        })


class MediaFolderView(HomeAssistantView):
    """Create a folder inside the media folder."""

    url = "/api/media_scheduler/media/folder"
    name = "api:media_scheduler:media:folder"

    async def post(self, request):
        hass = request.app["hass"]
        try:
            data = await request.json()
            path = await hass.async_add_executor_job(
                create_folder, data.get("parent", ""), data.get("name", "")
            )
        except MediaError as err:
            return self.json({"error": str(err)}, status_code=400)
        except OSError as err:
            return self.json({"error": "Could not create folder: %s" % err}, status_code=400)
        return self.json({"path": path})


class MediaUploadView(HomeAssistantView):
    """Upload a media file into a folder under the media folder."""

    url = "/api/media_scheduler/media/upload"
    name = "api:media_scheduler:media:upload"

    async def post(self, request):
        hass = request.app["hass"]
        try:
            reader = await request.multipart()
        except Exception:  # noqa: BLE001
            return self.json({"error": "Expected a file upload"}, status_code=400)

        folder = ""
        saved = []
        while True:
            field = await reader.next()
            if field is None:
                break
            if field.name == "folder":
                folder = (await field.text()).strip()
                continue
            if field.name != "file" or not field.filename:
                continue
            try:
                full, rel = await hass.async_add_executor_job(
                    open_for_upload, folder, field.filename
                )
                size = await self._async_write(hass, field, full)
            except MediaError as err:
                return self.json({"error": str(err)}, status_code=400)
            except OSError as err:
                return self.json({"error": "Could not save file: %s" % err}, status_code=400)
            saved.append({"path": rel, "size": size})

        if not saved:
            return self.json({"error": "No file was sent"}, status_code=400)
        return self.json({"saved": saved})

    @staticmethod
    async def _async_write(hass: HomeAssistant, field, full: str) -> int:
        """Stream the upload to disk, removing a partial file on failure."""
        handle = await hass.async_add_executor_job(lambda: open(full, "wb"))
        size = 0
        try:
            while True:
                chunk = await field.read_chunk(CHUNK)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise MediaError(
                        "File is larger than %d MB" % (MAX_UPLOAD_BYTES // (1024 * 1024))
                    )
                await hass.async_add_executor_job(handle.write, chunk)
        except BaseException:
            await hass.async_add_executor_job(handle.close)
            await hass.async_add_executor_job(lambda: os.path.exists(full) and os.remove(full))
            raise
        await hass.async_add_executor_job(handle.close)
        return size


class MediaDeleteView(HomeAssistantView):
    """Delete a file, or a folder and its contents, under the media folder."""

    url = "/api/media_scheduler/media/delete"
    name = "api:media_scheduler:media:delete"

    async def post(self, request):
        hass = request.app["hass"]
        try:
            data = await request.json()
            path = str(data.get("path") or "")
            info = await hass.async_add_executor_job(inspect_target, path)
        except MediaError as err:
            return self.json({"error": str(err)}, status_code=400)

        info["used_by"] = _schedules_using(hass, info["path"], info["kind"])

        # Two things need an explicit yes: a folder with anything in it, and
        # anything a schedule still plays. Both are reported before deleting.
        needs_confirm = info["used_by"] or (
            info["kind"] == "folder" and (info["files"] or info["folders"])
        )
        if needs_confirm and not data.get("confirm"):
            return self.json({"confirm_required": True, **info}, status_code=409)

        try:
            await hass.async_add_executor_job(delete_target, path)
        except MediaError as err:
            return self.json({"error": str(err)}, status_code=400)
        except OSError as err:
            return self.json({"error": "Could not delete: %s" % err}, status_code=400)
        return self.json({"deleted": True, **info})


class PlayView(HomeAssistantView):
    """Play files on a player now (Player tab)."""

    url = "/api/media_scheduler/play"
    name = "api:media_scheduler:play"

    async def post(self, request):
        manager = request.app["hass"].data[DOMAIN]
        try:
            data = await request.json()
            played = await manager.async_play_now(data)
        except ValueError as err:
            return self.json({"error": str(err)}, status_code=400)
        return self.json({"queued": played})


class RadioView(HomeAssistantView):
    """Play one of the enabled built-in radio stations."""

    url = "/api/media_scheduler/radio"
    name = "api:media_scheduler:radio"

    async def post(self, request):
        manager = request.app["hass"].data[DOMAIN]
        try:
            data = await request.json()
            station = await manager.async_play_radio(data)
        except ValueError as err:
            return self.json({"error": str(err)}, status_code=400)
        return self.json({"playing": station})


class CardView(HomeAssistantView):
    """What the Lovelace cards need in one small request: allowed players, playlists, radio."""

    url = "/api/media_scheduler/card"
    name = "api:media_scheduler:card"

    async def get(self, request):
        manager = request.app["hass"].data[DOMAIN]
        return self.json({
            "players": manager.allowed,
            "playlists": [
                {k: s.get(k) for k in ("id", "name", "files", "shuffle", "volume", "enabled")}
                for s in manager.as_list()
            ],
            "radio": [s for s in radio.STATIONS if s["id"] in manager.radio],
        })


class SchedulesView(HomeAssistantView):
    """List and create schedules."""

    url = "/api/media_scheduler/schedules"
    name = "api:media_scheduler:schedules"

    async def get(self, request):
        return self.json(request.app["hass"].data[DOMAIN].as_list())

    async def post(self, request):
        manager = request.app["hass"].data[DOMAIN]
        try:
            data = await request.json()
            schedule = await manager.async_upsert(data)
        except ValueError as err:
            return self.json({"error": str(err)}, status_code=400)
        return self.json(schedule)


class ScheduleView(HomeAssistantView):
    """Update or delete one schedule."""

    url = "/api/media_scheduler/schedules/{schedule_id}"
    name = "api:media_scheduler:schedule"

    async def put(self, request, schedule_id: str):
        manager = request.app["hass"].data[DOMAIN]
        if schedule_id not in manager.schedules:
            return self.json({"error": "not found"}, status_code=404)
        try:
            data = await request.json()
            data["id"] = schedule_id
            schedule = await manager.async_upsert(data)
        except ValueError as err:
            return self.json({"error": str(err)}, status_code=400)
        return self.json(schedule)

    async def delete(self, request, schedule_id: str):
        manager = request.app["hass"].data[DOMAIN]
        if not await manager.async_delete(schedule_id):
            return self.json({"error": "not found"}, status_code=404)
        return self.json({"ok": True})
