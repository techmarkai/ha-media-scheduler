"""Self-check for the pure logic: path confinement, validation, next_run.

Run: python test_scheduler.py   (no pytest, no Home Assistant needed)
"""
import os
import sys
import tempfile
import types
from datetime import datetime, timezone

# Stub the Home Assistant modules scheduler.py imports at module level.
for name in (
    "homeassistant",
    "homeassistant.const",
    "homeassistant.core",
    "homeassistant.helpers",
    "homeassistant.helpers.event",
    "homeassistant.helpers.entity_registry",
    "homeassistant.helpers.storage",
    "homeassistant.util",
):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["homeassistant.core"].HomeAssistant = object
sys.modules["homeassistant.core"].callback = lambda f: f
sys.modules["homeassistant.core"].Context = lambda: types.SimpleNamespace(id="ours")
sys.modules["homeassistant.const"].EVENT_CALL_SERVICE = "call_service"
sys.modules["homeassistant.const"].EVENT_HOMEASSISTANT_STARTED = "started"
sys.modules["homeassistant.helpers.event"].async_track_state_change_event = lambda *a: (lambda: None)
sys.modules["homeassistant.helpers.event"].async_track_point_in_time = lambda *a: None
sys.modules["homeassistant.helpers.storage"].Store = object
sys.modules["homeassistant.helpers"].entity_registry = sys.modules["homeassistant.helpers.entity_registry"]
sys.modules["homeassistant.util"].dt = types.ModuleType("dt")

# Import scheduler.py as part of a package so its relative `from .const` works.
import importlib  # noqa: E402

_here = os.path.dirname(os.path.abspath(__file__))
_pkg = types.ModuleType("ms")
_pkg.__path__ = [_here]
sys.modules["ms"] = _pkg
scheduler = importlib.import_module("ms.scheduler")
media = importlib.import_module("ms.media")

UTC = timezone.utc


def test_path_confinement(root):
    media.MEDIA_ROOT = root
    open(os.path.join(root, "song.mp3"), "wb").close()
    os.makedirs(os.path.join(root, "sub"), exist_ok=True)
    open(os.path.join(root, "sub", "clip.mp4"), "wb").close()
    open(os.path.join(os.path.dirname(root), "outside.mp3"), "wb").close()

    assert scheduler.resolve_media("song.mp3").endswith("/local/media/song.mp3")
    assert scheduler.resolve_media("sub/clip.mp4").endswith("/local/media/sub/clip.mp4")
    assert scheduler.media_type("song.mp3") == "music"
    assert scheduler.media_type("sub/clip.mp4") == "video"

    for bad in ("../outside.mp3", "/etc/passwd", "sub/../../outside.mp3", "", "missing.mp3", "song.txt"):
        try:
            scheduler.resolve_media(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted path outside /media/media: %r" % bad)

    assert sorted(f["path"] for f in scheduler.list_media_files()) == ["song.mp3", "sub/clip.mp4"]
    assert [f["path"] for f in media.list_folders()] == ["", "sub"]


def test_media_management(root):
    media.MEDIA_ROOT = root

    # Create a folder, then one inside it.
    assert media.create_folder("", "Quran") == "Quran"
    assert media.create_folder("Quran", "2007") == "Quran/2007"
    assert os.path.isdir(os.path.join(root, "Quran", "2007"))

    def rejects(fn, *a):
        try:
            fn(*a)
        except media.MediaError:
            return True
        raise AssertionError("accepted: %r %r" % (fn.__name__, a))

    rejects(media.create_folder, "", "Quran")          # already exists
    rejects(media.create_folder, "", "a/b")            # separators in a name
    rejects(media.create_folder, "", "..")             # traversal as a name
    rejects(media.create_folder, "", "")               # empty
    rejects(media.create_folder, "../escape", "x")     # parent outside the root

    # Uploads land in the chosen folder and never clash.
    full, rel = media.open_for_upload("Quran", "a.mp3")
    assert rel == "Quran/a.mp3"
    open(full, "wb").close()
    _full2, rel2 = media.open_for_upload("Quran", "a.mp3")
    assert rel2 == "Quran/a (1).mp3"

    rejects(media.open_for_upload, "Quran", "notes.txt")  # not playable
    rejects(media.open_for_upload, "nope", "a.mp3")       # missing folder
    # A filename carrying a path is reduced to its basename, never escapes.
    assert media.open_for_upload("Quran", "../../evil.mp3")[1] == "Quran/evil.mp3"

    # Delete reports what a folder holds before it is removed.
    info = media.inspect_target("Quran")
    assert info["kind"] == "folder" and info["files"] == 1 and info["folders"] == 1
    assert media.inspect_target("Quran/a.mp3")["kind"] == "file"

    media.delete_target("Quran/a.mp3")
    assert not os.path.exists(os.path.join(root, "Quran", "a.mp3"))
    media.delete_target("Quran")
    assert not os.path.exists(os.path.join(root, "Quran"))

    rejects(media.inspect_target, "Quran")        # gone
    rejects(media.inspect_target, "../outside.mp3")
    rejects(media.inspect_target, "")             # never the root itself
    rejects(media.safe_path, "../..")             # traversal
    # A leading slash is read as relative to the root, never as an absolute path.
    assert media.safe_path("/etc") == os.path.join(os.path.realpath(root), "etc")


def test_validate():
    base = {"name": "Morning", "media_player": "media_player.kitchen", "files": ["song.mp3"],
            "recurrence": "daily", "start_time": "08:00"}
    s = scheduler.validate(base)
    assert s["id"] and s["enabled"] is True and s["days"] == [] and s["date"] is None

    def rejects(**over):
        try:
            scheduler.validate({**base, **over})
        except ValueError:
            return True
        raise AssertionError("accepted bad schedule: %r" % over)

    assert s["volume"] is None and scheduler.validate({**base, "volume": "35"})["volume"] == 35
    assert rejects(volume=101) and rejects(volume=-1) and rejects(volume="loud")

    rejects(name="  ")
    rejects(media_player="light.kitchen")
    rejects(files=[])
    rejects(files=["../outside.mp3"])
    rejects(recurrence="hourly")
    rejects(end_time="07:00")                       # end before start
    rejects(recurrence="weekly", days=[])           # weekly needs days
    rejects(recurrence="once", date=None)           # once needs a date
    rejects(start_date="2026-02-01", end_date="2026-01-01")

    w = scheduler.validate({**base, "recurrence": "weekly", "days": [5, 0, 0]})
    assert w["days"] == [0, 5]

    # Playback modes.
    assert s["repeat"] == "once" and s["repeat_count"] == 1 and s["shuffle"] is False
    c = scheduler.validate({**base, "repeat": "count", "repeat_count": "5", "shuffle": True})
    assert c["repeat_count"] == 5 and c["shuffle"] is True
    f = scheduler.validate({**base, "repeat": "forever", "end_time": "09:00"})
    assert f["repeat"] == "forever"

    rejects(repeat="loop")
    rejects(repeat="count", repeat_count=1)      # count needs >= 2
    rejects(repeat="count", repeat_count=101)    # and a sane ceiling
    rejects(repeat="count", repeat_count="lots")
    rejects(repeat="forever")                    # forever needs an end time


class _FakeManager:
    """Only build_queue is exercised, and it touches no Home Assistant state."""
    build_queue = scheduler.ScheduleManager.build_queue


def test_build_queue():
    m = _FakeManager()
    files = ["a.mp3", "b.mp3", "c.mp3"]
    base = {"files": files, "repeat": "once", "repeat_count": 1, "shuffle": False}

    assert m.build_queue(base, 0) == (files, False)

    q, player_repeat = m.build_queue({**base, "repeat": "count", "repeat_count": 3}, 0)
    assert q == files * 3 and player_repeat is False

    # Shuffle keeps every track, changes only the order.
    q, _ = m.build_queue({**base, "shuffle": True}, 0)
    assert sorted(q) == sorted(files)

    # forever: hand repeat to a player that supports REPEAT_SET...
    q, player_repeat = m.build_queue({**base, "repeat": "forever"}, scheduler.FEATURE_REPEAT_SET)
    assert q == files and player_repeat is True
    # ...otherwise expand the queue ourselves.
    q, player_repeat = m.build_queue({**base, "repeat": "forever"}, 0)
    assert len(q) == len(files) * scheduler.MAX_EXPANDED_PASSES and player_repeat is False


def test_music_assistant_one_call(root):
    """A Music Assistant playlist goes out as ONE call; others queue item by item."""
    import asyncio
    for n in ("one.mp3", "two.mp3", "three.mp3"):
        open(os.path.join(root, n), "w").close()
    calls = []

    class Services:
        async def async_call(self, domain, service, data, blocking=False):
            calls.append((domain, service, data))

    m = scheduler.ScheduleManager.__new__(scheduler.ScheduleManager)
    async def run_job(fn, *args):
        return fn(*args)

    m.hass = types.SimpleNamespace(services=Services(), async_add_executor_job=run_job)
    m._features = lambda p: scheduler.FEATURE_MEDIA_ENQUEUE
    ma_calls = []

    async def fake_ma(player, uris, enqueue):
        ma_calls.append((player, uris, enqueue))
        return len(uris)

    m._play_ma = fake_ma
    sched = {"name": "t", "media_player": "media_player.x", "files": ["one.mp3", "two.mp3", "three.mp3"],
             "repeat": "once", "repeat_count": 1, "shuffle": False}

    m._is_music_assistant = lambda p: True
    assert asyncio.run(m.async_play(dict(sched))) == 3
    assert len(ma_calls) == 1 and len(ma_calls[0][1]) == 3 and ma_calls[0][2] == "replace"
    assert not [c for c in calls if c[1] == "play_media"]

    m._is_music_assistant = lambda p: False
    assert asyncio.run(m.async_play(dict(sched))) == 3
    enq = [c[2]["enqueue"] for c in calls if c[1] == "play_media"]
    assert enq == ["replace", "add", "add"]



def test_radio():
    """Only enabled stations play, only on allowed players, and a running sequence is cancelled."""
    import asyncio
    calls, cancelled = [], []

    class Services:
        async def async_call(self, domain, service, data, blocking=False):
            calls.append(data)

    m = scheduler.ScheduleManager.__new__(scheduler.ScheduleManager)
    m.hass = types.SimpleNamespace(services=Services(), states=types.SimpleNamespace(get=lambda e: object()))
    m.allowed, m.radio = ["media_player.amp"], ["lo_lush"]
    m._cancel_seq = cancelled.append
    play = lambda d: asyncio.run(m.async_play_radio(d))
    assert play({"media_player": "media_player.amp", "station": "lo_lush"}) == "SomaFM Lush"
    assert calls[-1]["media_content_id"] == scheduler.BY_ID["lo_lush"]["url"] and cancelled == ["media_player.amp"]
    for bad in ({"media_player": "media_player.amp", "station": "jo_mazaj"},   # disabled
                {"media_player": "media_player.amp", "station": "nope"},       # unknown
                {"media_player": "media_player.other", "station": "lo_lush"}): # not allowed
        try:
            play(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    assert len(calls) == 1



def test_reassign_players():
    """Removing a player from the allowed list moves its schedules to the first allowed one."""
    m = scheduler.ScheduleManager.__new__(scheduler.ScheduleManager)
    m.schedules = {"a": {"name": "a", "media_player": "media_player.old"},
                   "b": {"name": "b", "media_player": "media_player.keep"}}
    m.allowed = []
    assert not m._reassign_players()
    m.allowed = ["media_player.new", "media_player.keep"]
    assert m._reassign_players()
    assert m.schedules["a"]["media_player"] == "media_player.new"
    assert m.schedules["b"]["media_player"] == "media_player.keep"
    assert not m._reassign_players()


def test_sequencer():
    """Players that cannot queue: one item at a time, advanced by player events."""
    from datetime import timedelta
    clock = [datetime(2026, 1, 1, tzinfo=UTC)]
    scheduler.dt_util.utcnow = lambda: clock[0]
    played, tasks = [], []
    hass = types.SimpleNamespace(async_create_task=lambda c: tasks.append(c))
    seq = scheduler.Sequencer(hass, "media_player.amp", [("a.mp3", "u/a"), ("b.mp3", "u/b"), ("c.mp3", "u/c")], "t")
    done = []
    seq.on_done = done.append

    async def fake_play():
        played.append(seq.items[seq.idx][0])
        seq._grace_until = clock[0] + scheduler.SEQ_GRACE
        seq._pos = None

    seq._play = fake_play
    run = lambda: [__import__("asyncio").run(t) for t in tasks] and tasks.clear()
    st = lambda state, pos=None, dur=None: types.SimpleNamespace(
        state=state, attributes={"media_position": pos, "media_duration": dur})
    ev = lambda old, new: types.SimpleNamespace(data={"old_state": old, "new_state": new})
    call = lambda svc, ctx="user", ent="media_player.amp": types.SimpleNamespace(
        data={"domain": "media_player", "service": svc, "service_data": {"entity_id": ent}},
        context=types.SimpleNamespace(id=ctx))
    later = lambda: clock.__setitem__(0, clock[0] + timedelta(seconds=10))

    __import__("asyncio").run(seq._play())
    assert played == ["a.mp3"]
    # idle inside the grace window (the switch itself) does not advance
    seq._on_state(ev(st("playing"), st("idle"))); run()
    assert played == ["a.mp3"]
    # track end: playing -> idle
    later(); seq._on_state(ev(st("playing"), st("idle"))); run()
    assert played == ["a.mp3", "b.mp3"]
    # device on its own repeat: position wraps from the end back to 0
    later()
    seq._on_state(ev(st("playing"), st("playing", 290, 300)))
    seq._on_state(ev(st("playing"), st("playing", 3, 300))); run()
    assert played[-1] == "c.mp3"
    # previous / next from the card move through the list; our own calls are ignored
    seq._on_call(call("media_previous_track")); run()
    assert played[-1] == "b.mp3"
    seq._on_call(call("media_next_track", ctx="ours")); run()
    assert played[-1] == "b.mp3"
    seq._on_call(call("media_next_track", ent="media_player.other")); run()
    assert played[-1] == "b.mp3"
    # pause does nothing; stop ends the sequence
    seq._on_call(call("media_pause")); assert not done
    seq._on_call(call("media_stop")); assert done == [seq]

    # last item on a device that repeats by itself: stop it instead of looping forever
    stops = []

    async def svc_call(domain, service, data, blocking=False, context=None):
        stops.append(service)

    hass.services = types.SimpleNamespace(async_call=svc_call)
    seq2 = scheduler.Sequencer(hass, "media_player.amp", [("a.mp3", "u/a")], "t")
    seq2.on_done = lambda s: None
    seq2._play = fake_play
    __import__("asyncio").run(seq2._play()); later()
    seq2._on_state(ev(st("playing"), st("playing", 295, 300)))
    seq2._on_state(ev(st("playing"), st("playing", 2, 300))); run()
    assert stops == ["media_stop"]


def test_announcement_resumes():
    """An Azan played over the list (pause, play_media, ends) resumes the same track and spot."""
    import asyncio
    from datetime import timedelta
    clock = [datetime(2026, 1, 1, tzinfo=UTC)]
    scheduler.dt_util.utcnow = lambda: clock[0]
    tasks, calls, played = [], [], []
    real_sleep = asyncio.sleep
    scheduler.asyncio = types.SimpleNamespace(sleep=lambda s: real_sleep(0))

    async def svc(domain, service, data, blocking=False, context=None):
        calls.append((service, data.get("seek_position")))

    hass = types.SimpleNamespace(async_create_task=lambda c: tasks.append(c),
                                 services=types.SimpleNamespace(async_call=svc))
    seq = scheduler.Sequencer(hass, "media_player.amp", [("a.mp3", "u/a"), ("b.mp3", "u/b")], "t")
    seq.on_done = lambda s: None

    async def fake_play():
        played.append(seq.items[seq.idx][0])
        seq._grace_until = clock[0] + scheduler.SEQ_GRACE
        seq._pos = None

    seq._play = fake_play
    run = lambda: [asyncio.run(t) for t in tasks] and tasks.clear()
    st = lambda state, pos=None, dur=None: types.SimpleNamespace(
        state=state, attributes={"media_position": pos, "media_duration": dur})
    ev = lambda old, new: seq._on_state(types.SimpleNamespace(data={"old_state": old, "new_state": new}))
    call = lambda svc_name: seq._on_call(types.SimpleNamespace(
        data={"domain": "media_player", "service": svc_name, "service_data": {"entity_id": "media_player.amp"}},
        context=types.SimpleNamespace(id="automation")))

    asyncio.run(seq._play())
    clock[0] += timedelta(seconds=10)
    ev(st("playing"), st("playing", 120, 600))       # track a at 2:00
    call("media_pause"); ev(st("playing"), st("paused", 120, 600))
    call("play_media")                                # the Azan
    ev(st("paused"), st("playing", 0, 180))
    ev(st("playing"), st("playing", 90, 180))
    assert played == ["a.mp3"] and seq._held          # held, not advanced, not cancelled
    ev(st("playing"), st("idle"))                     # Azan finished
    run()
    assert played == ["a.mp3", "a.mp3"] and ("media_seek", 120) in calls and not seq._held

    # an interruption that runs past the limit ends the list instead
    done = []
    seq.on_done = done.append
    call("play_media")
    clock[0] += scheduler.SEQ_INTERRUPT_MAX + timedelta(minutes=1)
    ev(st("playing"), st("playing", 5, 3600))
    assert done == [seq]


def test_resume(root):
    """After a restart: follow a still-playing track, or carry on if it just ended."""
    import asyncio
    from datetime import timedelta
    for n in ("r1.mp3", "r2.mp3"):
        open(os.path.join(root, n), "w").close()
    now = datetime(2026, 1, 1, 12, tzinfo=UTC)
    scheduler.dt_util.utcnow = lambda: now
    scheduler.dt_util.parse_datetime = datetime.fromisoformat

    async def run_job(fn, *args):
        return fn(*args)

    def manager(state, attrs):
        m = scheduler.ScheduleManager.__new__(scheduler.ScheduleManager)
        m._seq = {}
        m.hass = types.SimpleNamespace(
            states=types.SimpleNamespace(get=lambda e: types.SimpleNamespace(state=state, attributes=attrs)),
            async_add_executor_job=run_job,
            bus=types.SimpleNamespace(async_listen=lambda *a: (lambda: None)))
        started = []

        async def fake_start(self):
            started.append(self.idx)

        scheduler.Sequencer.start = fake_start
        return m, started

    saved = lambda ago: [{"player": "media_player.amp", "name": "t", "idx": 0, "files": ["r1.mp3", "r2.mp3"],
                          "saved": (now - ago).isoformat()}]
    url = {"media_title": "http://ha/media/local/media/r1.mp3?authSig=x"}

    m, started = manager("playing", url)            # same track still playing: attach, no replay
    asyncio.run(m._async_resume(saved(timedelta(minutes=1))))
    assert m._seq["media_player.amp"].idx == 0 and started == []

    m, started = manager("idle", url)               # ended during a short restart: next track
    asyncio.run(m._async_resume(saved(timedelta(minutes=2))))
    assert started == [1]

    m, started = manager("idle", url)               # long outage: leave the player alone
    asyncio.run(m._async_resume(saved(timedelta(hours=2))))
    assert started == [] and not m._seq

    m, started = manager("playing", {"media_title": "Some radio"})   # someone else is playing
    asyncio.run(m._async_resume(saved(timedelta(minutes=1))))
    assert not m._seq


def test_next_run():
    now = datetime(2026, 11, 12, 9, 0, tzinfo=UTC)  # a Thursday

    daily = {"enabled": True, "recurrence": "daily", "start_time": "08:00"}
    assert scheduler.next_run(daily, now) == datetime(2026, 11, 13, 8, 0, tzinfo=UTC)
    assert scheduler.next_run({**daily, "start_time": "10:00"}, now) == datetime(2026, 11, 12, 10, 0, tzinfo=UTC)
    assert scheduler.next_run({**daily, "enabled": False}, now) is None

    # Friday+Saturday only -> next is Friday the 13th.
    weekly = {"enabled": True, "recurrence": "weekly", "start_time": "08:00", "days": [4, 5]}
    assert scheduler.next_run(weekly, now) == datetime(2026, 11, 13, 8, 0, tzinfo=UTC)

    once_past = {"enabled": True, "recurrence": "once", "start_time": "08:00", "date": "2026-11-12"}
    assert scheduler.next_run(once_past, now) is None
    once_future = {**once_past, "date": "2026-11-20"}
    assert scheduler.next_run(once_future, now) == datetime(2026, 11, 20, 8, 0, tzinfo=UTC)

    # Date window bounds.
    assert scheduler.next_run({**daily, "end_date": "2026-11-12"}, now) is None
    assert scheduler.next_run({**daily, "start_date": "2026-12-01"}, now) == datetime(2026, 12, 1, 8, 0, tzinfo=UTC)


def test_configurable_root(tmp):
    base = os.path.join(tmp, "mdirs")
    nas = os.path.join(base, "nas", "music")
    os.makedirs(nas)
    os.makedirs(os.path.join(base, ".hidden"))
    dirs = {"local": base}
    assert media.source_uri_for(dirs, base) == "media-source://media_source/local"
    assert media.source_uri_for(dirs, nas) == "media-source://media_source/local/nas/music"
    assert media.source_uri_for(dirs, base + "x") is None  # prefix, not a child
    assert media.source_uri_for(dirs, tmp) is None
    roots = media.candidate_roots(dirs)
    assert os.path.normpath(nas) in roots and not any(".hidden" in r for r in roots), roots
    open(os.path.join(nas, "a.mp3"), "w").close()
    media.configure(nas, media.source_uri_for(dirs, nas))
    assert media.resolve_media("a.mp3") == "media-source://media_source/local/nas/music/a.mp3"
    assert media.list_folders()[0]["name"] == nas


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "media")
        os.makedirs(root)
        test_path_confinement(root)
        test_media_management(root)
        test_validate()
        test_build_queue()
        test_music_assistant_one_call(root)
        test_radio()
        test_reassign_players()
        test_sequencer()
        test_announcement_resumes()
        test_resume(root)
        test_next_run()
        test_configurable_root(tmp)
    print("all checks passed")
