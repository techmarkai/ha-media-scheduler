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
