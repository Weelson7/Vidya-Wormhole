"""GameProbe implementation: one bounded scan shared by all plugins (doc 2.3)."""

import fnmatch
import os
from collections import deque
from functools import lru_cache
from pathlib import Path

from viwo.contracts import workspace as ws
from viwo.contracts.types import DetectionResult

CUT = (  # said wherever a detection is shown (never silent)
    "the folder has more entries than detection reads ({limit:,}, a quarter of that in any one "
    "folder): it was read level by level from the top, and what marks an engine only past "
    "that is not seen"
)


def _listed(folder: Path) -> list[tuple[str, bool]]:
    """(name, is a folder) of one folder, folders first, by name; a link-like folder is left
    out (never walked into, as `ws.walk`), an unreadable folder holds nothing."""
    try:
        with os.scandir(folder) as rows:
            found = [(row.name, row.is_dir()) for row in rows]
    except OSError:
        return []
    kept = [(n, d) for n, d in found if not (d and ws.link_like(os.path.join(folder, n)))]
    return sorted(kept, key=lambda item: (not item[1], item[0].lower()))


class FolderProbe:
    def __init__(self, root: Path, limit: int = 200000) -> None:
        self._root, self.limit = root, limit
        # (lowercased relative posix path, is_dir, real relative path): matching is
        # case-insensitive, the paths handed back keep their case (Linux is case-sensitive)
        self._rel: list[tuple[str, bool, str]] = []
        self.truncated = False
        folders = deque([("", root)])  # level by level: an engine's marks are near the top
        share = max(1, limit // 4)  # no one folder takes the reading from its neighbours
        while folders and len(self._rel) < limit:
            prefix, folder = folders.popleft()
            rows = _listed(folder)
            self.truncated |= len(rows) > share
            for name, is_dir in rows[:share]:
                self._rel.append((f"{prefix}{name}".lower(), is_dir, f"{prefix}{name}"))
                if is_dir:
                    folders.append((f"{prefix}{name}/", folder / name))
        self.truncated |= bool(folders)
        self._names = {rel.rsplit("/", 1)[-1] for rel, _, _ in self._rel}

    @property
    def root(self) -> Path:
        return self._root

    def has_name(self, *names: str) -> bool:
        return any(name.lower() in self._names for name in names)

    def find(self, pattern: str, limit: int = 100) -> list[Path]:
        """Case-insensitive glob on basenames, or on relative paths when it has a '/'."""
        pat = pattern.lower().removeprefix("**/")
        on_path = "/" in pat
        hits = []
        for rel, _, real in self._rel:
            subject = rel if on_path else rel.rsplit("/", 1)[-1]
            if fnmatch.fnmatchcase(subject, pat):
                hits.append(self._root / real)
                if len(hits) >= limit:
                    break
        return hits

    def with_suffix(self, *suffixes: str) -> list[Path]:
        wanted = tuple(s.lower() for s in suffixes)
        return [
            self._root / real
            for rel, is_dir, real in self._rel
            if not is_dir and rel.endswith(wanted)
        ]

    def head(self, path: Path, size: int = 64) -> bytes:
        return _read(path, size, False)

    def tail(self, path: Path, size: int = 64) -> bytes:
        return _read(path, size, True)


def _read(path: Path, size: int, from_end: bool) -> bytes:
    """Head or tail bytes; cached per (path, size, mtime), so a changed file (a game update,
    a rebuilt patched copy) is read again in a long-running server."""
    try:
        st = path.stat()
    except OSError:
        return b""
    return _cached(path, st.st_size, st.st_mtime_ns, size, from_end)


@lru_cache(maxsize=4096)
def _cached(path: Path, length: int, _mtime: int, size: int, from_end: bool) -> bytes:
    try:
        with open(path, "rb") as fh:
            if from_end:
                fh.seek(max(0, length - size))
            return fh.read(size)
    except OSError:
        return b""


def ends(path: Path, size: int) -> tuple[bytes, bytes]:
    """A file's first and last `size` bytes from one look and one open (identifying an
    extraction's files asks for both of every file); cached like `_read`."""
    try:
        st = path.stat()
    except OSError:
        return b"", b""
    return _both(path, st.st_size, st.st_mtime_ns, size)


@lru_cache(maxsize=4096)
def _both(path: Path, length: int, _mtime: int, size: int) -> tuple[bytes, bytes]:
    try:
        with open(path, "rb") as fh:
            head = fh.read(size)
            if length <= size:
                return head, head
            fh.seek(length - size)
            return head, fh.read(size)
    except OSError:
        return b"", b""


FAILED = "detect failed: "


def said(probe: FolderProbe, found: dict[str, DetectionResult]) -> list[str]:
    """What a detection must not keep quiet: a reading cut short, a plugin whose own detection
    failed (it answers 0 and would otherwise read as "not this engine")."""
    lines = [CUT.format(limit=probe.limit)] if probe.truncated else []
    for plugin_id, result in sorted(found.items()):
        if result.evidence and result.evidence[0].startswith(FAILED):
            why = result.evidence[0][len(FAILED) :]
            lines.append(f"plugin {plugin_id} could not detect: {why}")
    return lines


def detect_all(rt, probe: FolderProbe) -> dict[str, DetectionResult]:
    found = {}
    for plugin_id, plugin in rt.plugins.items():
        try:
            found[plugin_id] = plugin.detect(probe)
        except Exception as exc:  # detect must never take the run down
            found[plugin_id] = DetectionResult(
                plugin_id, 0.0, (f"{FAILED}{type(exc).__name__}: {exc}",), plugin_id
            )
    return found
