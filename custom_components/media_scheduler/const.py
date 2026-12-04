DOMAIN = "media_scheduler"
STORAGE_KEY = "media_scheduler.schedules"
STORAGE_VERSION = 1

CONF_MEDIA_ROOT = "media_root"
CONF_PLAYERS = "players"
CONF_RADIO = "radio_stations"  # enabled station ids; absent = all, empty = radio off

# Default folder; changeable in the integration options. Files may ONLY come
# from the configured folder. Everything else is rejected.
MEDIA_ROOT = "/media/media"
# Path of MEDIA_ROOT relative to HA's "local" media source root (/media).
MEDIA_SOURCE_PREFIX = "media"

# MediaPlayerEntityFeature bits we probe on the target player.
FEATURE_SHUFFLE_SET = 32768
FEATURE_REPEAT_SET = 262144
FEATURE_MEDIA_ENQUEUE = 2097152

# How many passes a "repeat until end time" queue is expanded to when the
# player cannot do repeat itself.
# ponytail: fixed expansion ceiling; track durations would size it exactly
MAX_EXPANDED_PASSES = 200

AUDIO_EXT = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".opus", ".wma"}
VIDEO_EXT = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v"}
MEDIA_EXT = AUDIO_EXT | VIDEO_EXT
