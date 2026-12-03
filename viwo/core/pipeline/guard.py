"""Game-folder guard: a run never changes its game (doc 0: the game folder is read-only).
ViWo writes only to staging, scratch and the folder the user names; this module refuses the
layouts that would put those inside the run's game, and verifies the game afterwards.

That is the whole guarantee (owner, 2026-12-03; README "Philosophy" 3 and 6): the folder given
as the game is never written. Where else the user points a workspace, a patched copy or an
output is the user's call: ViWo keeps no list of games, reads no store's marks and refuses no
place for what it may be."""

import os
from pathlib import Path

from viwo.contracts import workspace as ws
from viwo.contracts.errors import ViwoError

Snapshot = dict[str, tuple[int, int]]
PATCHED = ".viwo-patched"  # the marker of a patched copy (doc 18): a game one can run


def guarded(game: Path | None, folder: Path, label: str = "workspace", temp=None) -> Path:
    """`folder`, once it is known not to put a write into the run's game: not the game, not
    inside it, not holding it (a workspace that holds the game would have it among its groups,
    which "replace" clears; `temp`, ViWo's temp folder, may hold it). With no game (a run on a
    process id, a workspace tool) there is nothing to compare with: the folder is returned."""
    if game is not None:
        refuse_writes_inside(game, **{label: folder})
        if temp is not None:
            refuse_writes_inside(game, temp_folder=temp)
    return folder


def refuse_writes_inside(game: Path, **targets: Path) -> None:
    """Refuse a target that is the game, lies inside it or (but for the temp folder) holds it."""
    for label, target in targets.items():
        said = "temp folder" if label == "temp_folder" else label
        _contained(game, target, said, holds=label != "temp_folder")


def _same(one: Path, other: Path) -> bool:
    """The same folder on disk, however each path spells it: an extended path (`\\\\?\\`), a
    share of this very machine, a substituted drive, another case. A path that is not there
    is the same as nothing."""
    try:
        return one == other or os.path.samefile(one, other)
    except (OSError, ValueError):
        return False


def _contained(game: Path, target: Path, label: str, holds: bool) -> None:
    root, resolved = game.resolve(), target.resolve()
    at = next((p for p in (resolved, *resolved.parents) if _same(p, root)), None)
    if at is not None:
        where = "is the game folder" if at == resolved else "is inside the game folder"
        raise ViwoError(
            "refused",
            f"the {label} ({target}) {where} ({game})",
            hint="choose a location outside the game; ViWo never writes there",
        )
    if holds and any(_same(p, resolved) for p in root.parents):
        raise ViwoError(
            "refused",
            f"the game folder ({game}) is inside the {label} ({target})",
            hint=f"choose a {label} that does not hold the game",
        )


def snapshot(game: Path) -> Snapshot:
    """Cheap fingerprint of every file: relative path -> (size, mtime in ns)."""
    found: Snapshot = {}
    for dirpath, _, filenames in ws.walk(game):
        for name in filenames:
            path = Path(dirpath) / name
            try:
                st = path.stat()
            except OSError:
                continue
            found[path.relative_to(game).as_posix()] = (st.st_size, st.st_mtime_ns)
    return found


def changes(before: Snapshot, after: Snapshot) -> list[str]:
    keys = set(before) | set(after)
    return sorted(k for k in keys if before.get(k) != after.get(k))


def change_warning(before: Snapshot, after: Snapshot, during: str) -> str:
    """ "GAME FOLDER CHANGED during <x>: ..." naming what vanished (an antivirus quarantine
    removes files; ViWo never writes there), or "" when nothing changed."""
    touched = changes(before, after)
    if not touched:
        return ""
    gone = [t for t in touched if t in before and t not in after]
    text = f"GAME FOLDER CHANGED during {during}: {', '.join(touched[:10])}"
    if gone:
        text += f" ({len(gone)} removed by someone else, e.g. an antivirus: {', '.join(gone[:5])})"
    return text
