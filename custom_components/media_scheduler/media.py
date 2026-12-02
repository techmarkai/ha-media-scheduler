"""Everything that touches the filesystem under MEDIA_ROOT.

Every read, write and delete goes through `safe_path`, so confinement to
the configured root is enforced in exactly one place.
"""
from __future__ import annotations

import logging
import os
import shutil

from .const import AUDIO_EXT, MEDIA_EXT, MEDIA_ROOT, MEDIA_SOURCE_PREFIX

# Set from the config entry by configure(); defaults keep the original layout.
SOURCE_URI = "media-source://media_source/local/%s" % MEDIA_SOURCE_PREFIX

_LOGGER = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 300 * 1024 * 1024
CHUNK = 256 * 1024
# Characters we refuse in a name the user types, beyond path separators.
BAD_NAME_CHARS = set('\\/:*?"<>|\x00')


class MediaError(ValueError):
    """Anything the user can fix: bad name, outside the root, already exists."""


def configure(root: str, source_uri: str) -> None:
    global MEDIA_ROOT, SOURCE_URI
    MEDIA_ROOT, SOURCE_URI = root, source_uri


def source_uri_for(media_dirs: dict[str, str], path: str) -> str | None:
    """media-source URI base for `path`, or None if no media dir contains it.

    Files outside HA's media_dirs can't be served to a player, so a root must
    sit inside one: /media (local disk and "media" network mounts) by default.
    """
    path = os.path.normpath(path)
    for source_id, base in media_dirs.items():
        base = os.path.normpath(base)
        if path == base or path.startswith(base + os.sep):
            rel = os.path.relpath(path, base).replace(os.sep, "/")
            uri = "media-source://media_source/%s" % source_id
            return uri if rel == "." else "%s/%s" % (uri, rel)
    return None


def candidate_roots(media_dirs: dict[str, str], depth: int = 2) -> list[str]:
    """Folders under each media dir, `depth` levels deep, for the options picker."""
    out: list[str] = []
    for base in media_dirs.values():
        if not os.path.isdir(base):
            continue
        out.append(os.path.normpath(base))
        start = base.rstrip(os.sep).count(os.sep)
        for dirpath, dirnames, _files in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            if dirpath.rstrip(os.sep).count(os.sep) - start >= depth:
                dirnames[:] = []
            if dirpath != base:
                out.append(os.path.normpath(dirpath))
    return sorted(set(out), key=str.lower)


def _root() -> str:
    return os.path.realpath(MEDIA_ROOT)


def safe_path(rel: str, *, allow_root: bool = False) -> str:
    """Absolute path for a user-supplied path relative to MEDIA_ROOT.

    Rejects absolutes, traversal and symlinks that leave the root. Says nothing
    about whether the path exists or what kind of thing it is.
    """
    rel = (rel or "").strip().replace("\\", "/").strip("/")
    if not rel:
        if allow_root:
            return _root()
        raise MediaError("A path is required")
    if "\x00" in rel:
        raise MediaError("Invalid path")
    root = _root()
    full = os.path.realpath(os.path.join(root, rel))
    if full != root and os.path.commonpath([root, full]) != root:
        raise MediaError("Path is outside %s" % MEDIA_ROOT)
    if full == root and not allow_root:
        raise MediaError("That is the media root")
    return full


def rel_of(full: str) -> str:
    """Path relative to MEDIA_ROOT, with forward slashes."""
    return os.path.relpath(full, _root()).replace(os.sep, "/")


def check_name(name: str) -> str:
    """Validate a single new file or folder name (not a path)."""
    name = (name or "").strip().strip(".")
    if not name:
        raise MediaError("A name is required")
    if set(name) & BAD_NAME_CHARS:
        raise MediaError('A name cannot contain \\ / : * ? " < > |')
    if len(name) > 180:
        raise MediaError("That name is too long")
    return name


# --- reading ---


def list_media_files() -> list[dict]:
    """Every playable file under MEDIA_ROOT, as paths relative to it."""
    out: list[dict] = []
    root = _root()
    if not os.path.isdir(root):
        return out
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() not in MEDIA_EXT:
                continue
            full = os.path.join(dirpath, name)
            try:
                size = os.path.getsize(full)
            except OSError:
                size = 0
            out.append({"path": rel_of(full), "name": name, "size": size})
    out.sort(key=lambda f: f["path"].lower())
    return out


def list_folders() -> list[dict]:
    """Folders under MEDIA_ROOT, root first, each with its playable-file count."""
    root = _root()
    out = [{"path": "", "name": MEDIA_ROOT, "depth": 0, "files": 0}]
    if not os.path.isdir(root):
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort(key=str.lower)
        count = sum(1 for n in filenames if os.path.splitext(n)[1].lower() in MEDIA_EXT)
        if dirpath == root:
            out[0]["files"] = count
            continue
        rel = rel_of(dirpath)
        out.append(
            {"path": rel, "name": os.path.basename(dirpath), "depth": rel.count("/") + 1, "files": count}
        )
    return out


def resolve_media(rel: str) -> str:
    """Validate a playable file path and return its media-source URI."""
    full = safe_path(rel)
    if os.path.splitext(full)[1].lower() not in MEDIA_EXT:
        raise MediaError("Not a media file: %s" % rel)
    if not os.path.isfile(full):
        raise MediaError("Media file not found: %s" % rel)
    return "%s/%s" % (SOURCE_URI, rel_of(full))


def media_type(rel: str) -> str:
    return "music" if os.path.splitext(rel)[1].lower() in AUDIO_EXT else "video"


# --- writing ---


def create_folder(parent_rel: str, name: str) -> str:
    """Make a folder inside `parent_rel`. Returns its path relative to the root."""
    name = check_name(name)
    parent = safe_path(parent_rel, allow_root=True)
    if not os.path.isdir(parent):
        raise MediaError("That folder no longer exists")
    full = safe_path(os.path.join(rel_of(parent), name) if parent != _root() else name)
    if os.path.exists(full):
        raise MediaError("“%s” already exists here" % name)
    os.makedirs(full)
    return rel_of(full)


def open_for_upload(folder_rel: str, filename: str) -> tuple[str, str]:
    """Pick a non-clashing destination for an upload. Returns (full, rel)."""
    name = check_name(os.path.basename(filename))
    if os.path.splitext(name)[1].lower() not in MEDIA_EXT:
        raise MediaError("“%s” is not a supported media file" % name)
    folder = safe_path(folder_rel, allow_root=True)
    if not os.path.isdir(folder):
        raise MediaError("That folder no longer exists")
    base = rel_of(folder) if folder != _root() else ""
    stem, ext = os.path.splitext(name)
    candidate = name
    for n in range(1, 100):
        full = safe_path(f"{base}/{candidate}" if base else candidate)
        if not os.path.exists(full):
            return full, rel_of(full)
        candidate = f"{stem} ({n}){ext}"
    raise MediaError("Too many files named like “%s”" % name)


def inspect_target(rel: str) -> dict:
    """What a delete would remove: kind, and for a folder what is inside."""
    full = safe_path(rel)
    if os.path.isdir(full):
        files, folders = 0, 0
        for _dp, dns, fns in os.walk(full):
            folders += len(dns)
            files += len(fns)
        return {"path": rel_of(full), "kind": "folder", "files": files, "folders": folders}
    if os.path.isfile(full):
        return {"path": rel_of(full), "kind": "file", "files": 1, "folders": 0}
    raise MediaError("That item no longer exists")


def delete_target(rel: str) -> dict:
    """Delete a file, or a folder and everything in it."""
    info = inspect_target(rel)
    full = safe_path(rel)
    if info["kind"] == "folder":
        shutil.rmtree(full)
    else:
        os.remove(full)
    _LOGGER.info("Media Scheduler deleted %s %s", info["kind"], info["path"])
    return info
