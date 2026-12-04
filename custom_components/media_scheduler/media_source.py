"""The enabled built-in radio stations as a Home Assistant media source.

Shows up as "Media Scheduler Radio" in Media and in every player's Browse
media, so any media player and automation can play a station:
media-source://media_scheduler/<station id>.
"""
from __future__ import annotations

from homeassistant.components.media_player import MediaClass
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .radio import BY_ID, STATIONS

GROUP = "group:"


async def async_get_media_source(hass: HomeAssistant) -> MediaSource:
    return RadioSource(hass)


def _mime(url: str) -> str:
    return "application/vnd.apple.mpegurl" if url.split("?")[0].endswith(".m3u8") else "audio/mpeg"


class RadioSource(MediaSource):
    name = "Media Scheduler Radio"

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(DOMAIN)
        self.hass = hass

    def _enabled(self) -> list[dict]:
        manager = self.hass.data.get(DOMAIN)
        on = set(getattr(manager, "radio", []))
        return [s for s in STATIONS if s["id"] in on]

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        station = BY_ID.get(item.identifier or "")
        if station is None or station not in self._enabled():
            raise Unresolvable(f"Unknown or disabled radio station: {item.identifier}")
        return PlayMedia(station["url"], _mime(station["url"]))

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        stations = self._enabled()
        ident = item.identifier or ""
        if ident.startswith(GROUP):
            group = ident[len(GROUP):]
            return self._dir(ident, group, [self._station(s) for s in stations if s["group"] == group])
        if ident:
            raise Unresolvable(f"Unknown radio folder: {ident}")
        groups = list(dict.fromkeys(s["group"] for s in stations))
        return self._dir("", self.name, [self._dir(GROUP + g, g, None) for g in groups])

    def _dir(self, ident: str, title: str, children) -> BrowseMediaSource:
        return BrowseMediaSource(
            domain=DOMAIN, identifier=ident or None, media_class=MediaClass.DIRECTORY,
            media_content_type="", title=title, can_play=False, can_expand=True,
            children=children, children_media_class=MediaClass.MUSIC if ident else MediaClass.DIRECTORY,
        )

    def _station(self, s: dict) -> BrowseMediaSource:
        return BrowseMediaSource(
            domain=DOMAIN, identifier=s["id"], media_class=MediaClass.MUSIC,
            media_content_type=_mime(s["url"]),
            title=f"{s['name']} · {s['name_ar']}" if s["name_ar"] else s["name"],
            can_play=True, can_expand=False, thumbnail=s["logo"] or None,
        )
