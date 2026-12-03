"""Where an unpacker writes each archive member (doc 2.5): writable names, the altered ones
recorded for COLLECT and the round trip."""

import json
import os
from pathlib import Path, PurePosixPath

from . import workspace as ws  # ws.inside at call time: one place to stand in for it
from .workspace import COLLISION, NAMES_FILE, OWN_FILES, writable


class Names:
    """Where an unpacker writes each member under dest: writable names; an altered one gets a
    free name and is recorded in NAMES_FILE (altered -> original), so COLLECT gives provenance
    the original and the round trip writes the member back under it. Altered too: a name only
    the case tells from one already written (`Foo.txt`, `foo.txt`: one file on Windows), and a
    member named like ViWo's own files (an archive cannot plant a names record)."""

    def __init__(self, dest: Path) -> None:
        self.dest, self.altered, self.escapes, self.seen = dest, {}, 0, set()
        self.folders: dict[str, str] = {}  # lowercased folder path -> its first spelling
        self.kept: dict[Path, bool] = {}  # a member's folder -> it stays inside dest
        self.made: set[Path] = set()  # the folders `place` made
        self.moved: dict[str, str] = {}  # a folder whose name a file took -> its free name

    def _inside(self, path: Path) -> bool:
        """`inside(dest, path)`, a folder asked once: the members of a folder share every
        component but the last, and where nothing is yet a member is what its folder is.
        Something already there (a link?) is looked at whole."""
        folder = path.parent
        if folder not in self.kept:
            self.kept[folder] = ws.inside(self.dest, folder)
        try:
            os.lstat(path)
        except OSError:
            return self.kept[folder]
        return ws.inside(self.dest, path)

    def place(self, name: str) -> Path | None:
        """`target(name)` with its folder made: once a folder, not once a member."""
        path = self.target(name)
        if path is not None and path.parent not in self.made:
            path.parent.mkdir(parents=True, exist_ok=True)
            self.made.add(path.parent)
        return path

    def _spelled(self, rel: PurePosixPath) -> PurePosixPath:
        """Folders as first written (`B/` and `b/` are one folder on Windows): the record's
        keys then match the files on disk."""
        parts = list(rel.parts)
        for i in range(len(parts) - 1):
            parts[i] = self.folders.setdefault("/".join(parts[: i + 1]).lower(), parts[i])
        return PurePosixPath(*parts)

    def target(self, name: str) -> Path | None:
        rel = writable(name)
        if rel is None:
            self.escapes += 1
            return None
        rel = self._clear(self._spelled(rel))
        original = "/".join(p for p in name.replace("\\", "/").split("/") if p not in ("", "."))
        if not self._inside(self.dest.joinpath(*rel.parts)):  # a link inside dest
            self.escapes += 1
            return None
        plain = rel.as_posix() == original and original not in self.altered
        if plain and original.lower() not in self.seen and rel.name not in OWN_FILES:
            self.seen.add(original.lower())
            return self.dest.joinpath(*rel.parts)
        base = path = self.dest.joinpath(*rel.parts)
        index = 1
        while self._taken(path) or path.name in OWN_FILES:
            path = base.with_name(COLLISION.format(stem=base.stem, index=index, suffix=base.suffix))
            index += 1  # "a?.png" and "a*.png" are both kept
        self.altered[path.relative_to(self.dest).as_posix()] = original
        self.seen.add(path.relative_to(self.dest).as_posix().lower())
        return path

    def _clear(self, rel: PurePosixPath) -> PurePosixPath:
        """A folder of `rel` whose name a file of this archive already took (`x`, then `x/y`)
        gets a free name, the same for every later member under it."""
        parts, out = list(rel.parts), list(rel.parts)
        for i in range(len(parts) - 1):
            key = "/".join(parts[: i + 1]).lower()
            if key in self.seen and key not in self.moved:
                n = 1
                while f"{key}__{n}" in self.seen:
                    n += 1
                self.moved[key] = f"{parts[i]}__{n}"
            out[i] = self.moved.get(key, out[i])
        return PurePosixPath(*out)

    def _taken(self, path: Path) -> bool:
        rel = path.relative_to(self.dest).as_posix()
        return path.exists() or rel in self.altered or rel.lower() in self.seen

    def save(self) -> tuple[str, ...]:
        """Write the record; the notes to return (never silent)."""
        notes = []
        if self.altered:
            self.dest.mkdir(parents=True, exist_ok=True)
            record = json.dumps(self.altered, ensure_ascii=False, indent=0)
            (self.dest / NAMES_FILE).write_text(record, encoding="utf-8")
            notes.append(
                f"{len(self.altered)} member name(s) Windows cannot write altered "
                "(originals recorded for the round trip)"
            )
        if self.escapes:
            notes.append(f"{self.escapes} entr(ies) whose name leads out of the folder skipped")
        return tuple(notes)


def renamed(folder: Path) -> dict[str, str]:
    """The NAMES_FILE record of an unpack folder (altered relative path -> original name)."""
    try:
        data = json.loads((folder / NAMES_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
