<img src="icon.png" width="96" alt="">

# Media Scheduler

Sidebar panel for Home Assistant that creates, views and deletes media playback
schedules. Files come **only** from one media folder (default `/media/media`). Change it in Settings → Devices & services → Media Scheduler → Configure: pick a local-disk folder or a Network storage share (usage *Media*, appears as `/media/<name>`).

The timers live in the HA backend (`async_track_point_in_time`), so schedules
fire whether or not a browser, dashboard or app is open, and are re-armed from
`.storage` on every HA restart.

## Install

### HACS (recommended)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=techmarkai&repository=ha-media-scheduler&category=integration)

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/techmarkai/ha-media-scheduler`, category **Integration**.
2. Install **Media Scheduler**, then restart Home Assistant.
3. Settings → Devices & services → **Add integration** → *Media Scheduler*.

**Media Scheduler** appears in the sidebar (admins only).

### Manual

Copy `custom_components/media_scheduler` to `<ha config>/custom_components/`,
restart, then add the integration as in step 3. An old `media_scheduler:` line in
`configuration.yaml` is imported automatically and can be removed.

Put your audio/video files in `/media/media` (create the folder if needed).
Requires HA's `media_source` to serve `/media` as `local` (the default when a
`media_dirs` override isn't set).

## Dashboard cards

Installing the integration also adds two Lovelace cards, loaded on every dashboard automatically (no resource to add).
In a dashboard: **Edit → Add card → search "Media Scheduler"**. Both have a visual editor.

| Card | Use |
|---|---|
| **Media Scheduler Player** (`custom:media-scheduler-card`) | Art (optional blurred backdrop), track, progress/seek, shuffle · prev · play · next · stop · repeat, volume slider, one-tap playlists |
| **Media Scheduler Mini Player** (`custom:media-scheduler-mini-card`) | One row: art/icon, track, stop (while playing), play/pause; optional volume slider |

```yaml
type: custom:media-scheduler-card
entity: media_player.living_room   # empty = first allowed player
color: amber                       # any HA colour name, "gold", or CSS colour
show_player_picker: true           # switch between the allowed players
show_playlists: true               # your schedules as one-tap chips
```

Options: `name`, `icon`, `layout` (normal/minimal), `color`, `show_art`, `art_background`, `show_progress`,
`show_volume`, `show_shuffle_repeat`, `show_playlists`, `show_player_picker`, `show_browse`, `browse_timeout` (seconds, default 30, 0 = never), `volume_step`.
The folder button browses only the integration's media folder; tap a file to play it, or **Play all** for a folder. **Select** (tick icon) builds a playlist across folders: tick tracks, then **Play** (replaces the queue) or **Queue** (adds after what is playing); the browser hides once playback starts or after `browse_timeout` seconds of no use. Tapping the card itself does nothing (no more-info).
Controls appear only when the player supports them. 

## Players stay in sync

The cards and schedules follow the integration's **Allowed players**. A card whose player is no longer allowed
switches to the first allowed one (cards re-read players, playlists and stations every minute), and schedules on
a removed player are moved to the first allowed player when the options are saved.

## Radio

Both cards have a **Radio** button (card option *Radio stations*). It lists the built-in stations with their
logos; tap one to play it on the card's player (it replaces whatever is playing and ends a running playlist).
While a station plays, the card shows its name, logo and, when the stream sends it, the current song.

Built in: 23 Jordanian stations (Jordan Radio, Amman FM, Radio Jordan, Holy Quran Radio, Mazaj, Hayat, Husna,
Hala, Rotana, Fann, Yaqeen, Mood, Watar, Nai, Bliss, Jeish, Noon, Play 99.5, Dahab, Ain, Al-Balad, Fusha,
Yarmouk) and 5 worldwide 24/7 lounge stations (SomaFM Groove Salad, Secret Agent and Lush, Jazz Radio Lounge,
Klassik Radio Lounge). **Settings → Devices & services → Media Scheduler → Configure → Radio stations** picks
which ones the cards offer; untick all to switch radio off. Streams and logos are each station's own public
URLs (logos are linked, not bundled), so a station that changes its stream may stop working until an update.

The enabled stations are also a **media source**: *Media → Media Scheduler Radio* and every player's
*Browse media* list them, and automations can play one with
`media-source://media_scheduler/<station id>` (for example `media-source://media_scheduler/jo_quran`).

## Players that cannot queue (LinkPlay and others)

Some players (LinkPlay amplifiers, many DLNA/UPnP renderers) take one track at a time. For these Media Scheduler runs
its own lightweight sequencer: it plays a track, and when the player reports the end (it goes idle, or its position
wraps back to 0 because the device repeats by itself) it plays the next. Stop or power-off ends the playlist; an announcement
played over it (e.g. an Azan automation) pauses it, and it resumes the same track at the same position when the
announcement ends (interruptions over 15 minutes end it); Next / Previous move through it. The sequence is saved, so after a Home Assistant restart it
keeps following the track that is playing, or moves on to the next one if the track ended during a short restart
(under 10 minutes). Music Assistant players get the whole list in one call instead.

## What the UI does

- **Player tab** — play media right now: pick a player from the allowed list, search or browse the library, press ▶ on a track or tick several and *Play selection* / *Add to queue*. Big now-playing deck with artwork, seek, shuffle, previous / play-pause / stop / next, repeat (off / all / one), mute and volume.
- **Allowed players** — Settings → Devices & services → Media Scheduler → **Configure** → *Allowed players*. Only those appear in the panel and can be played to (empty = every media player).

- **Play bar** — pinned at the bottom: current track, progress (click to seek), previous / play-pause / stop / next, mute and volume, for the players your schedules use.
- **Per-schedule volume** — each schedule can set the player's volume (0–100%) right before it starts, or leave it as is.

- **Browse/select** — lists every audio/video file under `/media/media`, filterable.
- **Playlist** — tick files, reorder with ↑/↓; queued via `play_media` (`enqueue: replace` then `add`).
- **When** — start time, optional end time (stops the player), and Once / Daily /
  Custom weekdays, plus an optional first/last-day window.
- **View** — cards show playlist, player, recurrence, status and next run time.
- **Delete** — with a confirmation prompt. Pause/Resume without deleting.

## Check

```
python custom_components/media_scheduler/test_scheduler.py
```

Covers path confinement (`../`, absolutes, symlinks, non-media extensions),
schedule validation, and `next_run` across daily/weekly/once and date windows.

## Notes / ceilings

- `list_media_files` walks `/media/media` on every panel load.
  <!-- ponytail: full walk per request; cache + mtime check if the library gets large -->
- The panel polls every 60s to refresh "next run" instead of opening a websocket
  subscription.
- Playlist queueing relies on the target `media_player` supporting `enqueue`.
  Players without it will only play the first track.
