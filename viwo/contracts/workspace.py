"""Workspace layout contract (doc 4.3)."""

import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

from .paths import files, inside, link_like, walk  # noqa: F401  (callers use ws.walk, ...)

MARKER = ".viwo-workspace"
METADATA_DIR = ".extraction_metadata"
RUNS_DIR = f"{METADATA_DIR}/runs"
PROVENANCE_FILE = f"{METADATA_DIR}/provenance.jsonl"
TRASH_DIR = ".trash"
NOEXT = ".noext"
COLLISION = "{stem}__{index}{suffix}"
EXPORT_MAP = ".viwo-export-map.json"  # staging: exported file -> [container, member]
NAMES_FILE = ".viwo-names.json"  # an unpack folder: altered member path -> original name


def count_files(folder: Path) -> int:
    """Files under a folder, recursively, read from the folder listings alone (one question
    per folder, not one per file); a linked folder is not entered."""
    return sum(len(names) for _, _, names in os.walk(folder))


def is_reserved(name: str) -> bool:
    """Top-level names starting with "." are never asset groups."""
    return name.startswith(".")


def ext_of(path: Path) -> str:
    return path.suffix.lower().strip() or NOEXT


def ext_folder(ext: str) -> str:
    return ext[1:] if ext.startswith(".") else ext


def has_marker(folder: Path) -> bool:
    return (folder / MARKER).exists()


def next_free(path: Path) -> Path:
    if not path.exists():
        return path
    index = 1
    while True:
        candidate = path.with_name(
            COLLISION.format(stem=path.stem, index=index, suffix=path.suffix)
        )
        if not candidate.exists():
            return candidate
        index += 1


RESERVED = re.compile(r"^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?$", re.IGNORECASE)
INVALID = re.compile(r'[<>"|?*\x00-\x1f]')  # characters no Windows file name may hold


def safe_member(name: str) -> PurePosixPath | None:
    """An archive member name as a relative path, or None when it could leave the target on
    any OS: absolute, "..", a drive or stream (":" anywhere), Windows device names, a character
    Windows refuses (< > " | ? * or a control character), or parts ending in "." / " " (which
    Windows silently rewrites). Callers count what they skip and say it."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or name.startswith(("/", "\\")):
        return None
    for part in parts:
        if part == ".." or ":" in part or part[-1] in ". " or RESERVED.match(part):
            return None
        if INVALID.search(part):
            return None
    return PurePosixPath(*parts)


def relative(name: str) -> PurePosixPath | None:
    """A name a request gives, as a path that stays under the folder it is joined to: None for
    an absolute path, a drive or UNC root (Windows would open `\\\\host\\share` just to
    resolve it) or a ".." part. Checked before the path touches the disk. Unlike safe_member
    it keeps what only Windows refuses: such files exist in a workspace on Linux."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    drive = os.name == "nt" and bool(PureWindowsPath(name).anchor)  # `C:x` leaves the folder
    rooted = name.startswith(("/", "\\")) or drive
    return None if rooted or not parts or ".." in parts else PurePosixPath(*parts)


def writable(name: str) -> PurePosixPath | None:
    """A member name as a relative path every OS can write: what Windows refuses (see
    safe_member) is altered to "_"; None only for an escape (absolute, "..", empty)."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or name.startswith(("/", "\\")) or ".." in parts:
        return None
    return PurePosixPath(*(_writable_part(p) for p in parts))


def _writable_part(part: str) -> str:
    part = INVALID.sub("_", part).replace(":", "_")
    part = part[:-1] + "_" if part[-1] in ". " else part
    return "_" + part if RESERVED.match(part) else part


OWN_FILES = {MARKER, EXPORT_MAP, NAMES_FILE}  # ViWo's own: a member never takes these names


def member_path(root: Path, rel: str) -> Path | None:
    """`rel` (a member name, a path read back from a record) under `root`; None when it is
    unsafe (see safe_member) or leads out of root, through a link included (see inside)."""
    member = safe_member(rel)
    path = root.joinpath(*member.parts) if member is not None else None
    return path if path is not None and inside(root, path) else None


def stage_members(members: dict[str, Path], root: Path) -> list[Path]:
    """Copy edited members to root/<member> for a packer (unsafe names are skipped); returns
    the staged files."""
    staged = []
    for member, source in members.items():
        rel = safe_member(member)
        if rel is not None:
            target = root.joinpath(*rel.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
            staged.append(target)
    return staged


from .names import Names, renamed  # noqa: E402, F401  (ws.Names, ws.renamed)
