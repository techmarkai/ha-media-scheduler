"""Schedule storage + the backend timer that fires playback."""
from __future__ import annotations

import asyncio
import logging
import random
import uuid
from urllib.parse import unquote
from datetime import date, datetime, time, timedelta

from homeassistant.const import EVENT_CALL_SERVICE, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_point_in_time, async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .radio import BY_ID
from .const import (
    FEATURE_MEDIA_ENQUEUE,
    FEATURE_REPEAT_SET,
    FEATURE_SHUFFLE_SET,
    MAX_EXPANDED_PASSES,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .media import list_media_files, media_type, resolve_media  # noqa: F401 (re-exported)

_LOGGER = logging.getLogger(__name__)

# Services from anyone else that end a sequence on that player.
SEQ_CANCEL = {"media_stop", "turn_off", "clear_playlist", "select_source"}
# Someone else's play_media (an Azan / doorbell announcement) holds the list;
# it resumes where it was once that sound ends, unless it runs this long.
SEQ_INTERRUPT_MAX = timedelta(minutes=15)
SEQ_GRACE = timedelta(seconds=4)
SEQ_WRAP = 15  # seconds: position near the end, then near 0 = the track looped
SEQ_RESUME_WINDOW = timedelta(minutes=10)  # after a restart, still play the next track
SEQ_STORAGE_KEY = "media_scheduler.sequences"


class Sequencer:
    """Plays a list one item at a time on a player that cannot queue.

    Event-driven, no polling: advances when the player leaves "playing" for an
    idle state, or when its position wraps from the end back to 0 (a device on
    its own repeat never goes idle). Stop / power off cancel it; someone
    else's play_media (an announcement) holds it and it resumes at the same
    track and position afterwards; next/previous move through the list.
    """

    def __init__(self, hass, player: str, items: list[tuple[str, str]], name: str) -> None:
        self.hass, self.player, self.items, self.name = hass, player, list(items), name
        self.idx = 0
        self.ctx = Context()
        self.on_done = None
        self.on_change = None
        self._grace_until = None
        self._pos = None
        self._held = None  # {"since", "pos", "saw", "hpos"} while interrupted
        self._unsubs: list = []

    async def start(self) -> None:
        self.attach()
        await self._play()

    def attach(self) -> None:
        """Start listening; also how a sequence picks up again after a restart."""
        self._unsubs.append(async_track_state_change_event(self.hass, [self.player], self._on_state))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._on_call))

    def detach(self) -> None:
        """Stop listening but keep the saved state (HA shutting down / reloading)."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    def cancel(self) -> None:
        self.detach()
        if self.on_done:
            self.on_done(self)

    def dump(self) -> dict:
        return {"player": self.player, "name": self.name, "idx": self.idx,
                "files": [rel for rel, _u in self.items], "saved": dt_util.utcnow().isoformat()}

    async def _play(self) -> None:
        while self.idx < len(self.items):
            rel, uri = self.items[self.idx]
            if uri is None:  # file gone since the list was saved
                self.idx += 1
                continue
            self._grace_until = dt_util.utcnow() + SEQ_GRACE
            self._pos = None
            try:
                await self.hass.services.async_call(
                    "media_player", "play_media",
                    {"entity_id": self.player, "media_content_id": uri, "media_content_type": media_type(rel)},
                    blocking=True, context=self.ctx,
                )
                if self.on_change:
                    self.on_change(self)
                return
            except Exception:  # noqa: BLE001 - skip a bad file, keep the list going
                _LOGGER.exception("Schedule %s: play_media failed for %s", self.name, rel)
                self.idx += 1
        self.cancel()

    def _on_held_state(self, old, new, pos, dur) -> None:
        """Interrupted: wait for the other sound to end, then pick the list up again."""
        held = self._held
        if dt_util.utcnow() - held["since"] > SEQ_INTERRUPT_MAX:
            self.cancel()
            return
        ended = held["saw"] and bool(old and old.state == "playing" and new.state in ("idle", "standby"))
        looped = (held["saw"] and new.state == "playing" and pos is not None and bool(dur)
                  and held["hpos"] is not None and held["hpos"] >= dur - SEQ_WRAP and pos < SEQ_WRAP)
        if new.state == "playing":
            held["saw"] = True
        if pos is not None:
            held["hpos"] = pos
        if ended or looped:
            self._held = None
            self.hass.async_create_task(self._resume(held["pos"]))

    async def _resume(self, pos) -> None:
        await self._play()
        if pos and pos > SEQ_WRAP:
            await asyncio.sleep(2)  # let the player start before seeking
            try:
                await self.hass.services.async_call(
                    "media_player", "media_seek", {"entity_id": self.player, "seek_position": pos},
                    blocking=True, context=self.ctx)
            except Exception:  # noqa: BLE001 - no seek: the track starts over
                _LOGGER.debug("Seek after resume failed on %s", self.player)

    def _jump(self, step: int, looping: bool = False) -> None:
        self.idx = max(0, self.idx + step)
        if self.idx >= len(self.items):
            if looping:
                # The device repeats on its own (LinkPlay repeat-all): without
                # this the last track would play forever.
                self.hass.async_create_task(self.hass.services.async_call(
                    "media_player", "media_stop", {"entity_id": self.player}, context=self.ctx))
            self.cancel()
            return
        self.hass.async_create_task(self._play())

    @callback
    def _on_call(self, event) -> None:
        data = event.data
        if data.get("domain") != "media_player" or event.context.id == self.ctx.id:
            return
        ents = (data.get("service_data") or {}).get("entity_id")
        if ents != self.player and not (isinstance(ents, (list, tuple)) and self.player in ents):
            return
        service = data.get("service")
        if service == "media_next_track":
            self._jump(1)
        elif service == "media_previous_track":
            self._jump(-1)
        elif service in SEQ_CANCEL:
            self.cancel()
        elif service == "play_media" and not self._held:
            self._held = {"since": dt_util.utcnow(), "pos": self._pos, "saw": False, "hpos": None}

    @callback
    def _on_state(self, event) -> None:
        new, old = event.data.get("new_state"), event.data.get("old_state")
        if new is None or new.state in ("off", "unavailable"):
            self.cancel()
            return
        pos = new.attributes.get("media_position")
        dur = new.attributes.get("media_duration")
        if self._held:
            self._on_held_state(old, new, pos, dur)
            return
        if self._grace_until and dt_util.utcnow() < self._grace_until:
            return  # positions here may still be the previous track's
        ended = bool(old and old.state == "playing" and new.state in ("idle", "standby"))
        looped = (not ended and new.state == "playing" and pos is not None and bool(dur)
                  and self._pos is not None and self._pos >= dur - SEQ_WRAP and pos < SEQ_WRAP)
        if pos is not None:
            self._pos = pos
        if ended or looped:
            self._jump(1, looping=looped)

VALID_RECURRENCE = {"once", "daily", "weekly"}
VALID_REPEAT = {"once", "count", "forever"}
VALID_PLAYER_REPEAT = {"off", "all", "one"}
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

    volume = validate_volume(data.get("volume"))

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


def validate_volume(volume) -> int | None:
    """Optional volume, 0-100; None leaves the player as it is."""
    if volume in (None, ""):
        return None
    try:
        volume = int(volume)
    except (TypeError, ValueError):
        raise ValueError("Volume must be a whole number") from None
    if not 0 <= volume <= 100:
        raise ValueError("Volume must be between 0 and 100")
    return volume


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
        # Players chosen in the integration options; empty means any player.
        self.allowed: list[str] = []
        self.radio: list[str] = []  # enabled built-in station ids
        self._seq: dict[str, Sequencer] = {}
        self._seq_store = Store(hass, 1, SEQ_STORAGE_KEY)

    def check_player(self, player: str) -> None:
        if self.allowed and player not in self.allowed:
            raise ValueError("%s is not an allowed player (Configure the integration to add it)" % player)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        for item in data.get("schedules", []):
            self.schedules[item["id"]] = item
        if self._reassign_players():
            await self._async_save()
        for schedule_id in list(self.schedules):
            self._arm(schedule_id)
        saved = (await self._seq_store.async_load() or {}).get("seqs", [])
        if saved:
            if self.hass.is_running:
                self.hass.async_create_task(self._async_resume(saved))
            else:
                self.hass.bus.async_listen_once(
                    EVENT_HOMEASSISTANT_STARTED, lambda _e: self.hass.async_create_task(self._async_resume(saved)))

    def _persist_seqs(self) -> None:
        store = getattr(self, "_seq_store", None)
        if store:
            store.async_delay_save(lambda: {"seqs": [s.dump() for s in self._seq.values()]}, 2)

    def _register_seq(self, seq: Sequencer) -> None:
        def done(s):
            if self._seq.get(s.player) is s:
                self._seq.pop(s.player)
                self._persist_seqs()

        seq.on_done = done
        seq.on_change = lambda _s: self._persist_seqs()
        self._seq[seq.player] = seq

    async def _async_resume(self, saved: list[dict]) -> None:
        """Pick sequences up again after a restart or reload."""
        for d in saved:
            player, idx = d.get("player"), int(d.get("idx", 0))
            files = list(d.get("files") or [])
            state = self.hass.states.get(player or "")
            if not state or player in self._seq or not 0 <= idx < len(files):
                continue

            def _resolve(files=files):
                out = []
                for rel in files:
                    try:
                        out.append((rel, resolve_media(rel)))
                    except ValueError:
                        out.append((rel, None))
                return out

            items = await self.hass.async_add_executor_job(_resolve)
            seq = Sequencer(self.hass, player, items, d.get("name") or "Play now")
            seq.idx = idx
            heard = unquote(" ".join(str(state.attributes.get(k) or "")
                                     for k in ("media_content_id", "media_title")))
            ours = files[idx] in heard or not heard.strip()
            saved_at = dt_util.parse_datetime(d.get("saved") or "")
            recent = bool(saved_at and dt_util.utcnow() - saved_at < SEQ_RESUME_WINDOW)
            if state.state in ("playing", "paused", "buffering") and ours:
                self._register_seq(seq)
                seq.attach()  # same track still playing: just keep following it
                _LOGGER.info("Resumed sequence on %s at item %d/%d", player, idx + 1, len(files))
            elif state.state in ("idle", "standby", "on") and recent and idx + 1 < len(files):
                seq.idx = idx + 1
                self._register_seq(seq)
                await seq.start()  # the track ended while HA was down: carry on
                _LOGGER.info("Resumed sequence on %s with item %d/%d", player, seq.idx + 1, len(files))
        self._persist_seqs()

    def _reassign_players(self) -> bool:
        """Schedules on a player the integration no longer allows move to its first allowed player."""
        if not self.allowed:
            return False
        moved = False
        for sch in self.schedules.values():
            if sch.get("media_player") not in self.allowed:
                _LOGGER.warning("Schedule %s: %s is no longer allowed, moved to %s",
                                sch.get("name"), sch.get("media_player"), self.allowed[0])
                sch["media_player"] = self.allowed[0]
                moved = True
        return moved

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
        self.check_player(schedule["media_player"])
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
        for seq in list(getattr(self, "_seq", {}).values()):
            seq.detach()  # keep the saved state so the sequence resumes after restart

    def _cancel_seq(self, player: str) -> None:
        seq = getattr(self, "_seq", {}).pop(player, None)
        if seq:
            seq.cancel()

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
        if schedule:
            await self.async_play(schedule)

    async def async_play_radio(self, data: dict) -> str:
        """Play an enabled built-in radio station; it replaces whatever was playing."""
        player = str(data.get("media_player") or "").strip()
        if not player.startswith("media_player.") or self.hass.states.get(player) is None:
            raise ValueError("Pick a media player")
        self.check_player(player)
        station = BY_ID.get(str(data.get("station") or ""))
        if station is None or station["id"] not in self.radio:
            raise ValueError("Unknown or disabled radio station")
        self._cancel_seq(player)
        await self.hass.services.async_call(
            "media_player", "play_media",
            {"entity_id": player, "media_content_id": station["url"], "media_content_type": "music"},
            blocking=True,
        )
        return station["name"]

    async def async_play_now(self, data: dict) -> int:
        """Play files on a player right away (the panel's Player tab)."""
        player = str(data.get("media_player") or "").strip()
        if not player.startswith("media_player.") or self.hass.states.get(player) is None:
            raise ValueError("Pick a media player")
        self.check_player(player)
        files = data.get("files") or []
        if not isinstance(files, list) or not files:
            raise ValueError("Pick at least one media file")
        files = [str(f) for f in files]
        await self.hass.async_add_executor_job(lambda: [resolve_media(f) for f in files])
        repeat = data.get("repeat") or "off"
        if repeat not in VALID_PLAYER_REPEAT:
            raise ValueError("Repeat must be off, all or one")
        volume = validate_volume(data.get("volume"))
        enqueue = "add" if data.get("mode") == "add" else "replace"

        features = self._features(player)
        shuffle = bool(data.get("shuffle"))
        # A player that shuffles itself keeps its Shuffle button in step;
        # otherwise the queue is shuffled here.
        player_shuffles = (enqueue == "replace" and bool(features & FEATURE_SHUFFLE_SET)
                           and bool(features & FEATURE_MEDIA_ENQUEUE))
        if player_shuffles:
            await self._quiet_call("shuffle_set", {"entity_id": player, "shuffle": shuffle})
        played = await self.async_play(
            {"name": "Play now", "media_player": player, "files": files,
             "shuffle": shuffle and not player_shuffles, "repeat": "once", "volume": volume},
            first_enqueue=enqueue,
        )
        if not played:
            raise ValueError("Nothing could be played")
        if enqueue == "replace" and features & FEATURE_REPEAT_SET:
            await self._quiet_call("repeat_set", {"entity_id": player, "repeat": repeat})
        return played

    def _is_music_assistant(self, player: str) -> bool:
        entry = er.async_get(self.hass).async_get(player)
        return bool(entry and entry.platform == "music_assistant")

    async def _play_ma(self, player: str, uris: list[str], enqueue: str) -> int:
        """Queue every item on a Music Assistant player with one service call."""
        from homeassistant.components import media_source
        from homeassistant.components.media_player import async_process_play_media_url

        urls = []
        for uri in uris:
            res = await media_source.async_resolve_media(self.hass, uri, player)
            urls.append(async_process_play_media_url(self.hass, res.url))
        await self.hass.services.async_call(
            "music_assistant", "play_media",
            {"entity_id": player, "media_id": urls, "enqueue": enqueue},
            blocking=True,
        )
        return len(urls)

    async def _quiet_call(self, service: str, data: dict) -> None:
        try:
            await self.hass.services.async_call("media_player", service, data, blocking=True)
        except Exception:  # noqa: BLE001 - optional player feature
            _LOGGER.warning("%s failed on %s", service, data.get("entity_id"))

    async def async_play(self, schedule: dict, first_enqueue: str = "replace") -> int:
        """Queue a schedule's files on its player. Returns how many were queued."""
        player = schedule["media_player"]
        features = self._features(player)
        is_ma = self._is_music_assistant(player)
        # A player that cannot queue gets one item at a time from a Sequencer;
        # repeats are expanded into the list rather than left to the device.
        sequence = not is_ma and not features & FEATURE_MEDIA_ENQUEUE
        if first_enqueue != "add":
            self._cancel_seq(player)
        queue, use_player_repeat = self.build_queue(
            schedule, features & ~FEATURE_REPEAT_SET if sequence else features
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

        def _resolve_all():
            out = []
            for rel in queue:
                try:
                    out.append((rel, resolve_media(rel)))
                except ValueError as err:
                    _LOGGER.warning("Schedule %s: skipping %s (%s)", schedule["name"], rel, err)
            return out

        # resolve_media stats files on disk: keep it off the event loop.
        items = await self.hass.async_add_executor_job(_resolve_all)

        played = 0
        if sequence and items:
            if not hasattr(self, "_seq"):
                self._seq = {}
            active = self._seq.get(player)
            if first_enqueue == "add" and active:
                active.items.extend(items)
                self._persist_seqs()
                return len(items)
            # Even a single item: a device on its own repeat would loop it forever.
            if features & FEATURE_REPEAT_SET:
                # a device repeating one track never reports the end
                await self._quiet_call("repeat_set", {"entity_id": player, "repeat": "off"})
            seq = Sequencer(self.hass, player, items, schedule["name"])
            self._register_seq(seq)
            await seq.start()
            played = len(items)
            items = []
        # Music Assistant starts an "add" right away while the player is still
        # spinning up from the first item, so one-by-one queueing plays every
        # track for a second. Hand it the whole list in one call instead.
        if len(items) > 1 and is_ma:
            try:
                played = await self._play_ma(player, [u for _r, u in items], first_enqueue)
                items = []
            except Exception:  # noqa: BLE001 - fall back to one call per item
                _LOGGER.exception("Schedule %s: Music Assistant queue failed, queueing one by one", schedule["name"])
        for rel, uri in items:
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": player,
                        "media_content_id": uri,
                        "media_content_type": media_type(rel),
                        **({"enqueue": first_enqueue if played == 0 else "add"}
                           if features & FEATURE_MEDIA_ENQUEUE or is_ma else {}),
                    },
                    blocking=True,
                )
            except Exception:  # noqa: BLE001 - never let one bad file kill the timer
                _LOGGER.exception("Schedule %s: play_media failed for %s", schedule["name"], rel)
                continue
            played += 1

        if not played:
            _LOGGER.error("Schedule %s: nothing playable", schedule["name"])
            return 0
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
                return played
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
        return played
