"""T1 patch sets (doc 16.2b, patching arm): byte patches written into a marked patched copy of the
game, never into the game. A patch set is JSON (`*.patch.json`):

    {"schema": 1, "title": "...", "patches": [
      {"file": "Game.exe", "offset": "0x1a2b", "original": "74 05", "patched": "EB 05"},
      {"file": "Game.exe", "pattern": "74 ?? 8B 45 FC", "at": 0, "patched": "EB"},
      {"file": "Game.exe", "rva": "0x1010", "asm": "jmp 0x401020; nop"}]}

An offset patch writes only where the original bytes are found; a pattern (AOB, `??` = any byte)
must match exactly once (overlapping matches count), so it survives game updates that move the
code; `rva` addresses a PE image, and `asm` is assembled at the edit's address (Keystone, a
separate process). Two patches that would write the same bytes of a file are refused. Bytes that
already read as `patched` are reported `already` (re-applying a set is harmless). Every write is
read back. The set is the user's content: ViWo applies bytes, it does not author them."""

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

from viwo.contracts import workspace as ws
from viwo.contracts.errors import ViwoError

from .patch_format import HEX, _bytes, _regex, aob, load  # noqa: F401  (this module's API)
from .patch_tools import around, assemble, pe, rva_to_offset, signature
from .roundtrip import COPYING, MARKER, prepare_copy
from .steps import tell
from .workspace import write_atomic

NO_PATTERN = "no unique pattern: this patch cannot be found again after a game update"


def _hits(data: bytes, pattern: bytes, mask: list[bool]) -> list[int]:
    """Every place the pattern matches, overlapping ones included (a lookahead: on int3 or
    NOP padding `CC CC CC` matches twice in four bytes, and that is not a unique match)."""
    rx = _regex(pattern, mask)
    return [m.start() for m in re.finditer(b"(?=" + rx + b")", data, re.DOTALL)]


def _offset(data: bytes, patch: dict) -> int | str:
    """Where the patch goes, or why it cannot. A pattern that the patch itself overwrites is
    also looked for in its patched form, so an applied set is found again (`already`)."""
    try:
        if "rva" in patch:
            return rva_to_offset(data, int(str(patch["rva"]), 0))
        if "pattern" not in patch:
            return int(str(patch["offset"]), 0)
    except (KeyError, ValueError):
        return "give an offset, an rva or a pattern (a number such as 0x1a2b)"
    pattern, mask = _bytes(patch["pattern"], wild=True)
    at = int(patch.get("at", 0))
    new = _bytes(patch["patched"])[0] if "patched" in patch else b""  # asm: no patched form
    hits = _hits(data, pattern, mask)
    if not hits and new:
        after = bytearray(pattern), list(mask)
        for i, b in enumerate(new):
            if 0 <= at + i < len(pattern):
                after[0][at + i], after[1][at + i] = b, True
        hits = _hits(data, bytes(after[0]), after[1])
    if len(hits) != 1:
        return f"pattern matches {len(hits)} times (needs exactly one)"
    return hits[0] + at


def _file(game: Path, patch: dict) -> Path | None:
    path = ws.member_path(game, str(patch.get("file", "")))
    return path if path is not None and path.is_file() else None


def locate(game: Path, patch: dict, host=None) -> dict:
    """One patch checked against a folder: offset, the old and new bytes (an `asm` edit is
    assembled at its address through `host`), their disassembly for a PE, and a status:
    ready, already, mismatch or missing (`plan` adds overlap). An `original` longer than the
    new bytes is compared whole."""
    out = {"file": str(patch.get("file", "")), "status": "missing", "offset": None, "reason": ""}
    path = _file(game, patch)
    if path is None:
        return {**out, "reason": "no such file in the game folder"}
    data = path.read_bytes()
    where = _offset(data, patch)
    if isinstance(where, str):
        return {**out, "status": "mismatch", "reason": where}
    new = (
        assemble(host, patch["asm"], data, where) if "asm" in patch else _bytes(patch["patched"])[0]
    )
    original = _bytes(patch["original"])[0] if "original" in patch else None
    span = max(len(new), len(original or b""))
    if where < 0 or where + span > len(data):  # never grow or underrun the binary
        reason = f"out of range: {span} byte(s) at {where:#x} in a {len(data):#x}-byte file"
        return {**out, "status": "mismatch", "offset": where, "reason": reason}
    current = data[where : where + len(new)]
    fits = original is None or data[where : where + len(original)] == original
    status = "already" if current == new else "ready" if fits else "mismatch"
    found = data[where : where + span].hex(" ")
    reason = "" if status != "mismatch" else f"found {found} at {where:#x}"
    out.update(status=status, offset=where, reason=reason, old=current.hex(" "), new=new.hex(" "))
    if pe(data):
        out["disasm"] = around(data, where, new)
    return out


def _overlaps(game: Path, patches: list, results: list) -> None:
    """Two located patches whose byte ranges in one file overlap would corrupt each other (the
    later write wins, the set no longer re-applies): both become `overlap`, naming the other."""
    spans: dict = {}  # one file (however its name is spelled) -> [(start, end, patch index)]
    for i, (patch, r) in enumerate(zip(patches, results)):
        if r["status"] in ("ready", "already"):
            end = r["offset"] + len(bytes.fromhex(r["new"]))
            spans.setdefault(_file(game, patch), []).append((r["offset"], end, i))
    clashes = [
        (p, q)
        for found in spans.values()
        for x, p in enumerate(found)
        for q in found[x + 1 :]
        if p[0] < q[1] and q[0] < p[1]
    ]
    for (a, a_end, i), (b, b_end, j) in clashes:
        why = f"patches {i + 1} ({a:#x}-{a_end - 1:#x}) and {j + 1} ({b:#x}-{b_end - 1:#x})"
        why += " write the same bytes"
        for k in (i, j):
            said = results[k]["reason"] if results[k]["status"] == "overlap" else ""
            results[k].update(status="overlap", reason=f"{said}; {why}" if said else why)


def plan(game: Path, patch_set: dict, host=None) -> dict:
    """Every patch located (`locate`), then two that would write the same bytes refused."""
    results = [locate(game, p, host) for p in patch_set["patches"]]
    _overlaps(game, patch_set["patches"], results)
    ok = all(r["status"] in ("ready", "already") for r in results)
    return {"title": patch_set.get("title", ""), "game": str(game), "results": results, "ok": ok}


def _outside(path: Path, where: int, length: int) -> str:
    """sha256 of every byte of the file but [where, where + length), read in pieces: a write's
    read-back never holds a large file in memory twice."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        left = where
        while left > 0 and (chunk := fh.read(min(left, 1 << 20))):
            digest.update(chunk)
            left -= len(chunk)
        fh.seek(where + length)
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write(target: Path, patch: dict, result: dict) -> bool:
    """Write the edit, then read it back: the range holds the new bytes and every other byte is
    what it was (doc 18.8 VERIFY)."""
    where, new = result["offset"], bytes.fromhex(result["new"])
    path = _file(target, patch)
    if path is None:  # the copy step could not copy it (an antivirus hold): this patch fails
        return False
    before = _outside(path, where, len(new))
    with open(path, "r+b") as fh:
        fh.seek(where)
        fh.write(new)
    with open(path, "rb") as fh:
        fh.seek(where)
        back = fh.read(len(new))
    return back == new and _outside(path, where, len(new)) == before


def export(game: Path, patch_set: dict, report: dict, folder: Path, name: str) -> list[str]:
    """The portable forms (doc 18.8 EXPORT): a byte diff and an AOB patch set whose patterns
    are unique in `game` as it is before the set writes (the copy with the earlier sets in it),
    so the sets re-applied in turn after an update find their bytes. The patches with no unique
    pattern are returned (said: they cannot be found again)."""
    lines, said, read = [], [], {}
    aob_set = {"schema": 1, "title": f"{patch_set.get('title', name)} (AOB)", "patches": []}
    for patch, r in zip(patch_set["patches"], report["results"]):
        lines.append(f"{r['file']} {r['offset']:#x}: {r['old']} -> {r['new']}")
        path = _file(game, patch)
        try:
            if path is None:
                raise ViwoError("not_found", "the file is not in this folder")
            pattern, at = signature(read.setdefault(path, path.read_bytes()), r["offset"])
        except ViwoError as exc:
            lines.append(f"  no AOB: {exc.message}")
            said.append(f"{r['file']} {r['offset']:#x}: {NO_PATTERN} ({exc.message})")
            continue
        patched = {"file": r["file"], "pattern": pattern, "at": at, "patched": r["new"]}
        aob_set["patches"].append(patched)
    (folder / f"{name}.diff.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (folder / f"{name}.aob.patch.json").write_text(json.dumps(aob_set, indent=1), encoding="utf-8")
    return said


def checked_on(game: Path, target: Path | None) -> Path:
    """The folder a set is checked against: the copy it is written into when that is a whole
    patched copy (the patches stack on what is there), else the game it is copied from."""
    whole = target is not None and (target / MARKER).is_dir()
    return target if whole and not (target / MARKER / COPYING).exists() else game


def _stopped(cancel) -> None:
    if cancel is not None and cancel.cancelled:
        hint = "apply the set again: the patches already written read `already`"
        raise ViwoError("cancelled", "cancelled between two patches", hint=hint)


def apply(rt, game: Path, set_path: Path, target: Path, say=None, cancel=None) -> dict:
    """Plan against the folder that gets written (the copy when it is one already, so edits and
    patches stack; else the game it is copied from), copy, write every ready patch and read it
    back. A cancel is heard during the copy and between two patches."""
    from .patch_update import overwritten, record  # what was applied, for the update check

    patch_set = load(set_path)
    report = plan(checked_on(game, target), patch_set, rt.os)
    if not report["ok"]:
        bad = [
            f"{r['file']}: {r['status']} ({r['reason']})"
            for r in report["results"]
            if r["status"] not in ("ready", "already")
        ]
        raise ViwoError("failed", "the patch set does not fit this game: " + "; ".join(bad[:5]))
    report["game"], report["warnings"] = str(game), []
    report["notCopied"] = prepare_copy(rt, game, target, (say, cancel), "patch", reuse=True)
    name = Path(set_path).name.removesuffix(".json").removesuffix(".patch")
    fresh = any(r["status"] == "ready" for r in report["results"])
    if fresh or not (target / MARKER / f"{name}.aob.patch.json").is_file():  # never old = new
        report["warnings"] += export(target, patch_set, report, target / MARKER, name)
    report["warnings"] += overwritten(target, name, report["results"])
    for patch, result in zip(patch_set["patches"], report["results"]):
        _stopped(cancel)
        if result["status"] == "ready":
            result["written"] = write(target, patch, result)
    report["verified"] = all(r.get("written", True) for r in report["results"])
    write_atomic(target / MARKER / f"{name}.report.json", json.dumps(report, indent=2))
    kept = target / MARKER / Path(set_path).name  # the set travels with the copy
    if not kept.exists() or not os.path.samefile(set_path, kept):
        shutil.copy2(set_path, kept)
    record(game, target, name, report)
    for line in report["warnings"]:
        tell(say, line, "patch", "warn")
    tell(say, f"Patched copy ready: {len(report['results'])} patch(es)", "patch")
    return report
