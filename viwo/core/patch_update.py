"""Patch sets after a game update (doc 18.8 UPDATE). A patched copy remembers what was applied to
it (`.viwo-patched/applied.json`: each set, when, the hash each patched file had in the game, and
where each patch landed), and every applied set travels with the copy in its AOB form, whose
patterns were grown until unique in the copy as that set found it. So when the game changes:
`status` says so (the hashes no longer match), `plan_update` finds the sets again in turn, each
in the game as the sets before it leave it, and says whether each patch sits where it was
(`same`), elsewhere (`moved`, from where to where) or nowhere (`lost`, with the reason), and
`update` rebuilds the copy from the updated game and applies the sets again. Nothing is written
unless every patch is found. While the copy is rebuilt, the sets wait in its metadata folder
(`PENDING`): a run cut short there is taken up by the next one."""

import json
import shutil
import tempfile
import time
from pathlib import Path

from viwo import __version__
from viwo.contracts import workspace as ws
from viwo.contracts.errors import ViwoError

from . import patchsets
from .pipeline.collect import sha256
from .roundtrip import MARKER, prepare_copy
from .steps import tell
from .workspace import read_json, write_atomic

LOG = "applied.json"
PENDING = f"{ws.METADATA_DIR}/patch-update"  # the sets of a copy being rebuilt, kept outside it
REBUILT = "the copy was rebuilt from the game: a repack or mods put into it must be applied again"


def _hash(game: Path, rel: str) -> str:
    path = ws.member_path(game, rel)
    return sha256(path) if path is not None and path.is_file() else ""


def _home(copy: Path) -> Path:
    """Where the copy's sets are read from: the pending store while a rebuild is unfinished."""
    pending = copy / PENDING
    return pending if (pending / LOG).is_file() else copy / MARKER


def _aob(copy: Path, name: str) -> Path:
    return _home(copy) / f"{name}.aob.patch.json"


def record(game: Path, copy: Path, name: str, report: dict) -> None:
    """Remember a set that was just applied (called by patchsets.apply)."""
    aob = read_json(copy / MARKER / f"{name}.aob.patch.json", {}).get("patches", [])
    left, offsets = list(report["results"]), []
    for patch in aob:  # the AOB form holds only the patches a unique pattern was found for
        hit = next(
            (r for r in left if r["file"] == patch["file"] and r["new"] == patch["patched"]), None
        )
        offsets.append(hit["offset"] if hit else None)
        if hit:
            left.remove(hit)
    files = sorted({r["file"] for r in report["results"]})
    spans = [[r["file"], r["offset"], len(bytes.fromhex(r["new"]))] for r in report["results"]]
    entry = {
        "set": name,
        "applied": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "viwo": __version__,
        "files": {rel: _hash(game, rel) for rel in files},
        "offsets": offsets,
        "spans": spans,
        "noPattern": len(report["results"]) - len(aob),
    }
    log = [e for e in read_json(copy / MARKER / LOG, []) if e.get("set") != name]
    write_atomic(copy / MARKER / LOG, json.dumps([*log, entry], indent=1))


def overwritten(copy: Path, name: str, results: list) -> list[str]:
    """Never silent: the patches of this set that write bytes an earlier set wrote."""
    said = []
    for entry in (e for e in applied(copy) if e["set"] != name):
        for file, start, size in entry.get("spans", []):
            for r in results:
                end = r["offset"] + len(bytes.fromhex(r["new"]))
                same = r["file"].lower() == str(file).lower()
                if same and r["offset"] < start + size and start < end:
                    said.append(
                        f"{r['file']} {r['offset']:#x}: writes bytes set {entry['set']} wrote"
                    )
    return list(dict.fromkeys(said))


def applied(copy: Path) -> list[dict]:
    """The sets applied to this copy, in order. A copy made before sets were recorded (no log)
    lists its exported AOB forms by age, with nothing known about the game they were made for."""
    home = _home(copy)
    if (home / LOG).is_file():
        return [e for e in read_json(home / LOG, []) if isinstance(e, dict) and e.get("set")]
    older = sorted(home.glob("*.aob.patch.json"), key=lambda p: p.stat().st_mtime)
    names = [p.name.removesuffix(".aob.patch.json") for p in older]
    return [{"set": n, "applied": "", "files": {}, "offsets": []} for n in names]


def status(game: Path, copy: Path) -> dict:
    """Whether the game changed since each set was applied: the update watch."""
    sets = []
    for entry in applied(copy):
        changed = sorted(f for f, h in entry["files"].items() if _hash(game, f) != h)
        state = "unknown" if not entry["files"] else "game changed" if changed else "current"
        sets.append(
            {"set": entry["set"], "applied": entry["applied"], "state": state, "changed": changed}
        )
    if not sets:
        raise ViwoError("not_found", f"no patch set was applied to {copy}")
    stale = any(s["state"] != "current" for s in sets)
    pending = (copy / PENDING / LOG).is_file()
    return {"game": str(game), "copy": str(copy), "sets": sets, "changed": stale or pending}


def _located(rt, folder: Path, copy: Path, entry: dict) -> tuple[dict, dict]:
    """One set's patches found again in `folder` by their patterns: (the rows, the plan)."""
    name, path = entry["set"], _aob(copy, entry["set"])
    aob = read_json(path, {}) if path.is_file() else {}
    none = entry.get("noPattern", 0)
    why = f"{none} patch(es) had no unique pattern and cannot be found again" if none else ""
    if not aob.get("patches"):
        why = why or "its AOB form is not in the copy"
        return {"set": name, "ok": False, "patches": [], "why": why}, {}
    planned = {**patchsets.plan(folder, aob, rt.os), "patches": aob["patches"]}
    rows = []
    for index, r in enumerate(planned["results"]):
        was = entry["offsets"][index] if index < len(entry["offsets"]) else None
        found = r["status"] in ("ready", "already")
        state = "lost" if not found else "same" if was in (None, r["offset"]) else "moved"
        rows.append(
            {"file": r["file"], "state": state, "was": was, "now": r["offset"], "why": r["reason"]}
        )
    return {"set": name, "ok": planned["ok"] and not none, "patches": rows, "why": why}, planned


def plan_update(rt, game: Path, copy: Path) -> dict:
    """Every applied set located in turn, each in the game as the sets before it leave it (the
    files they touch, staged in a scratch folder: the game is never written); nothing else is
    written."""
    entries = applied(copy)
    if not entries:
        raise ViwoError("not_found", f"no patch set was applied to {copy}")
    rt.temp_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="viwo-update-plan-", dir=rt.temp_root) as tmp:
        stage, sets = Path(tmp), []
        for entry in entries:
            for patch in read_json(_aob(copy, entry["set"]), {}).get("patches", []):
                _stage(game, stage, str(patch.get("file", "")))
        for entry in entries:
            one, planned = _located(rt, stage, copy, entry)
            sets.append(one)
            for patch, r in zip(planned.get("patches", ()), planned.get("results", ())):
                if r["status"] == "ready":  # the next set finds the bytes as this one left them
                    patchsets.write(stage, patch, r)
    rows = [{"set": one["set"], **patch} for one in sets for patch in one["patches"]]
    count = {state: sum(r["state"] == state for r in rows) for state in ("same", "moved", "lost")}
    head = {"game": str(game), "copy": str(copy), "patches": rows, "sets": sets}
    return {**head, **count, "ok": all(one["ok"] for one in sets)}


def _stage(game: Path, stage: Path, rel: str) -> None:
    source, target = ws.member_path(game, rel), ws.member_path(stage, rel)
    if source is not None and source.is_file() and target is not None and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def update(rt, game: Path, copy: Path, sink=None, cancel=None) -> dict:
    """Rebuild the copy from the game as it is now and apply every set again, by pattern."""
    planned = plan_update(rt, game, copy)
    if not planned["ok"]:
        bad = [
            f"{s['set']}: {s['why'] or 'a patch is lost'}" for s in planned["sets"] if not s["ok"]
        ]
        raise ViwoError(
            "failed",
            "the patches cannot all be found in this version: " + "; ".join(bad[:5]),
            hint="nothing was written; `--plan` lists each patch",
        )
    pending = _keep(copy, planned["sets"])
    prepare_copy(rt, game, copy, (sink, cancel), "patch")
    with tempfile.TemporaryDirectory(prefix="viwo-update-", dir=rt.temp_root) as tmp:
        reports = []
        for one in planned["sets"]:  # named as the set, so it is recorded under its own name
            path = Path(tmp) / f"{one['set']}.patch.json"
            shutil.copy2(pending / f"{one['set']}.aob.patch.json", path)
            reports.append(patchsets.apply(rt, game, path, copy, sink, cancel))
    shutil.rmtree(pending)  # every set is in the copy again
    tell(sink, REBUILT, "patch", "warn")
    done = {**planned, "applied": len(reports), "verified": all(r["verified"] for r in reports)}
    return {**done, "warnings": [REBUILT]}


def _keep(copy: Path, sets: list) -> Path:
    """The sets and their log, put where the rebuild does not reach before it starts."""
    pending = copy / PENDING
    if (pending / LOG).is_file():
        return pending  # an earlier update was cut short: its sets are already here
    pending.mkdir(parents=True, exist_ok=True)
    for one in sets:
        shutil.copy2(copy / MARKER / f"{one['set']}.aob.patch.json", pending)
    log = json.dumps(applied(copy), indent=1)  # last: the store is whole once its log is there
    write_atomic(pending / LOG, log)
    return pending
