"""Schedule storage + the backend timer that fires playback."""
from __future__ import annotations

import logging
import random
import uuid
from datetime import date, datetime, time, timedelta

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    FEATURE_MEDIA_ENQUEUE,
    FEATURE_REPEAT_SET,
    MAX_EXPANDED_PASSES,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .media import list_media_files, media_type, resolve_media  # noqa: F401 (re-exported)

_LOGGER = logging.getLogger(__name__)

VALID_RECURRENCE = {"once", "daily", "weekly"}
VALID_REPEAT = {"once", "count", "forever"}
MAX_REPEAT_COUNT = 100


def _parse_time(value: str) -> time:
    parts = [int(p) for p in value.split(":")[:2]]
    return time(parts[0], parts[1])


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def validate(data: dict) -> dict:
    """Validate an incoming schedule from the UI. Raises ValueError."""
    name = str(data.get("name") or "").strip()
    if not name:
        raise ValueError("Name is required")

    player = str(data.get("media_player") or "").strip()
    if not player.startswith("media_player."):
        raise ValueError("Pick a media player")

    files = data.get("files") or []
    if not isinstance(files, list) or not files:
        raise ValueError("Pick at least one media file")
    files = [str(f) for f in files]
    for f in files:
        resolve_media(f)  # raises if outside the media folder

    recurrence = data.get("recurrence")
    if recurrence not in VALID_RECURRENCE:
        raise ValueError("Recurrence must be once, daily or weekly")

    start_time = str(data.get("start_time") or "")
    _parse_time(start_time)
    end_time = data.get("end_time") or None
    if end_time:
        end_time = str(end_time)
        if _parse_time(end_time) <= _parse_time(start_time):
            raise ValueError("End time must be after start time")

    repeat = data.get("repeat") or "once"
    if repeat not in VALID_REPEAT:
        raise ValueError("Repeat must be once, count or forever")
    repeat_count = 1
    if repeat == "count":
        try:
            repeat_count = int(data.get("repeat_count"))
        except (TypeError, ValueError):
            raise ValueError("Repeat count must be a whole number") from None
        if not 2 <= repeat_count <= MAX_REPEAT_COUNT:
            raise ValueError("Repeat count must be between 2 and %d" % MAX_REPEAT_COUNT)
    if repeat == "forever" and not end_time:
        raise ValueError("Repeating until the end needs an end time")

    days = data.get("days") or []
    if recurrence == "weekly":
        days = sorted({int(d) for d in days})
        if not days or any(d < 0 or d > 6 for d in days):
            raise ValueError("Pick at least one weekday")
    else:
        days = []

    on_date = data.get("date") or None
    if recurrence == "once":
        if not on_date:
            raise ValueError("Pick a date")
        _parse_date(str(on_date))
        on_date = str(on_date)
    else:
        on_date = None

    start_date = data.get("start_date") or None
    end_date = data.get("end_date") or None
    for d in (start_date, end_date):
        if d:
            _parse_date(str(d))
    if start_date and end_date and _parse_date(str(end_date)) < _parse_date(str(start_date)):
        raise ValueError("End date must be on or after start date")

    # Optional per-schedule volume, 0-100; None leaves the player as it is.
    volume = data.get("volume")
    if volume in (None, ""):
        volume = None
    else:
        try:
            volume = int(volume)
        except (TypeError, ValueError):
            raise ValueError("Volume must be a whole number") from None
        if not 0 <= volume <= 100:
            raise ValueError("Volume must be between 0 and 100")

    return {
        "id": str(data.get("id") or uuid.uuid4().hex[:12]),
        "volume": volume,
        "name": name,
        "enabled": bool(data.get("enabled", True)),
        "media_player": player,
        "files": files,
        "recurrence": recurrence,
        "repeat": repeat,
        "repeat_count": repeat_count,
        "shuffle": bool(data.get("shuffle", False)),
        "start_time": start_time,
        "end_time": end_time,
        "days": days,
        "date": on_date,
        "start_date": str(start_date) if start_date else None,
        "end_date": str(end_date) if end_date else None,
    }


def next_run(schedule: dict, after: datetime) -> datetime | None:
    """First fire time strictly after `after`, or None if it never runs again."""
    if not schedule.get("enabled", True):
        return None
    tz = after.tzinfo
    start = _parse_time(schedule["start_time"])

    if schedule["recurrence"] == "once":
        when = datetime.combine(_parse_date(schedule["date"]), start, tzinfo=tz)
        return when if when > after else None

    lower = _parse_date(schedule["start_date"]) if schedule.get("start_date") else None
    upper = _parse_date(schedule["end_date"]) if schedule.get("end_date") else None
    days = schedule.get("days") or []

    day = after.date()
    # 367 iterations cover any weekday pattern plus a leap year of date bounds.
    for _ in range(367):
        if upper and day > upper:
            return None
        if (lower is None or day >= lower) and (
            schedule["recurrence"] == "daily" or day.weekday() in days
        ):
            when = datetime.combine(day, start, tzinfo=tz)
            if when > after:
                return when
        day += timedelta(days=1)
    return None


class ScheduleManager:
    """Owns the schedule list and one timer per schedule.

    Lives inside Home Assistant, so schedules keep firing whatever dashboard
    the user is on and whether or not any browser or app is open.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.schedules: dict[str, dict] = {}
        self._unsub: dict[str, object] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        for item in data.get("schedules", []):
            self.schedules[item["id"]] = item
        for schedule_id in list(self.schedules):
            self._arm(schedule_id)

    async def _async_save(self) -> None:
        await self._store.async_save({"schedules": list(self.schedules.values())})

    def as_list(self) -> list[dict]:
        now = dt_util.now()
        out = []
        for s in self.schedules.values():
            nxt = next_run(s, now)
            out.append({**s, "next_run": nxt.isoformat() if nxt else None})
        out.sort(key=lambda s: (s["next_run"] is None, s["next_run"] or "", s["name"]))
        return out

    async def async_upsert(self, data: dict) -> dict:
        schedule = validate(data)
        self.schedules[schedule["id"]] = schedule
        await self._async_save()
        self._arm(schedule["id"])
        return schedule

    async def async_delete(self, schedule_id: str) -> bool:
        if schedule_id not in self.schedules:
            return False
        self._disarm(schedule_id)
        del self.schedules[schedule_id]
        await self._async_save()
        return True

    # --- timers ---

    def _disarm(self, schedule_id: str) -> None:
        unsub = self._unsub.pop(schedule_id, None)
        if unsub:
            unsub()

    @callback
    def _arm(self, schedule_id: str) -> None:
        self._disarm(schedule_id)
        schedule = self.schedules.get(schedule_id)
        if not schedule:
            return
        when = next_run(schedule, dt_util.now())
        if when is None:
            return

        @callback
        def _fire(_now) -> None:
            self._unsub.pop(schedule_id, None)
            self.hass.async_create_task(self._async_play(schedule_id))
            self._arm(schedule_id)

        self._unsub[schedule_id] = async_track_point_in_time(self.hass, _fire, when)

    def shutdown(self) -> None:
        for schedule_id in list(self._unsub):
            self._disarm(schedule_id)

    # --- playback ---

    def _features(self, player: str) -> int:
        state = self.hass.states.get(player)
        return int(state.attributes.get("supported_features", 0)) if state else 0

    def build_queue(self, schedule: dict, features: int) -> tuple[list[str], bool]:
        """The exact play order for one firing.

        Returns (queue, use_player_repeat). Shuffle is done here so it works on
        every player; repeat is handed to the player when it supports it.
        """
        files = list(schedule["files"])
        shuffle = schedule.get("shuffle", False)
        repeat = schedule.get("repeat", "once")

        def one_pass() -> list[str]:
            pass_files = list(files)
            if shuffle:
                random.shuffle(pass_files)
            return pass_files

        if repeat == "once":
            return one_pass(), False
        if repeat == "count":
            passes = int(schedule.get("repeat_count", 1))
            queue: list[str] = []
            for _ in range(passes):
                queue.extend(one_pass())
            return queue, False

        # forever: end_time is required, so something always stops it.
        if features & FEATURE_REPEAT_SET:
            return one_pass(), True
        queue = []
        for _ in range(MAX_EXPANDED_PASSES):
            queue.extend(one_pass())
        return queue, False

    async def _async_play(self, schedule_id: str) -> None:
        schedule = self.schedules.get(schedule_id)
        if not schedule:
            return
        player = schedule["media_player"]
        features = self._features(player)
        queue, use_player_repeat = self.build_queue(schedule, features)

        if len(queue) > 1 and not features & FEATURE_MEDIA_ENQUEUE:
            _LOGGER.warning(
                "Schedule %s: %s cannot queue media, only the first item will play",
                schedule["name"],
                player,
            )

        if schedule.get("volume") is not None:
            try:
                await self.hass.services.async_call(
                    "media_player", "volume_set",
                    {"entity_id": player, "volume_level": schedule["volume"] / 100},
                    blocking=True,
                )
            except Exception:  # noqa: BLE001 - a player without volume still plays
                _LOGGER.warning("Schedule %s: volume_set failed on %s", schedule["name"], player)

        if use_player_repeat:
            try:
                await self.hass.services.async_call(
                    "media_player", "repeat_set", {"entity_id": player, "repeat": "all"},
                    blocking=True,
                )
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Schedule %s: repeat_set failed on %s", schedule["name"], player)
                use_player_repeat = False

        played = 0
        for rel in queue:
            try:
                uri = resolve_media(rel)
            except ValueError as err:
                _LOGGER.warning("Schedule %s: skipping %s (%s)", schedule["name"], rel, err)
                continue
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": player,
                        "media_content_id": uri,
                        "media_content_type": media_type(rel),
                        "enqueue": "replace" if played == 0 else "add",
                    },
                    blocking=True,
                )
            except Exception:  # noqa: BLE001 - never let one bad file kill the timer
                _LOGGER.exception("Schedule %s: play_media failed for %s", schedule["name"], rel)
                continue
            played += 1

        if not played:
            _LOGGER.error("Schedule %s: nothing playable", schedule["name"])
            return
        _LOGGER.info(
            "Schedule %s queued %d item(s) on %s (repeat=%s, shuffle=%s)",
            schedule["name"], played, player, schedule.get("repeat"), schedule.get("shuffle"),
        )

        if schedule.get("end_time"):
            now = dt_util.now()
            stop_at = datetime.combine(
                now.date(), _parse_time(schedule["end_time"]), tzinfo=now.tzinfo
            )
            if stop_at <= now:
                return
            restore_repeat = use_player_repeat

            async def _do_stop() -> None:
                if restore_repeat:
                    await self.hass.services.async_call(
                        "media_player", "repeat_set", {"entity_id": player, "repeat": "off"}
                    )
                await self.hass.services.async_call(
                    "media_player", "media_stop", {"entity_id": player}
                )

            @callback
            def _stop(_now) -> None:
                self.hass.async_create_task(_do_stop())

            async_track_point_in_time(self.hass, _stop, stop_at)
