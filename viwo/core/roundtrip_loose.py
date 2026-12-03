"""Round trip: loose files copied over in the patched copy (doc 18.3, `override`)."""

import shutil
from pathlib import Path

from viwo.contracts import workspace as ws

from .pipeline.collect import sha256
from .roundtrip_plan import PlanItem


def override(item: PlanItem, target: Path) -> dict:
    """Loose files copied over under their own names (doc 2.5: a name only Windows refuses is
    the game's, and goes back as it is where the OS takes it); never through a link or outside
    the patched copy. Each file that does not go back says why."""
    bad, why = [], []
    for member, source in item.members.items():
        rel = ws.relative(member)
        dest = target.joinpath(*rel.parts) if rel is not None else None
        if dest is None or not ws.inside(target, dest):
            bad, why = bad + [member], why + [f"{member}: its name leads out of the copy"]
            continue
        try:
            _put_loose(dest, source)
        except OSError as exc:
            bad, why = bad + [member], why + [f"{member}: {exc.strerror or exc}"]
            continue
        bad += (
            [member]
            if (dest.exists() if source is None else sha256(dest) != sha256(source))
            else []
        )
    result = {"container": "", "slot": "override", "members": len(item.members), "failed": bad}
    return {**result, "error": "; ".join(why[:3])} if why else result


def _put_loose(dest: Path, source: Path | None) -> None:
    if source is None:  # a replaced file (a stale .rpyc) leaves the copy
        dest.unlink(missing_ok=True)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
