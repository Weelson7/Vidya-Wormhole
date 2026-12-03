"""Ren'Py archive (RPA) backends: a safe in-process reader (main) and unrpa (spare).

RPA indexes are zlib-compressed Python pickles. Unpickling untrusted data runs
code, so the safe reader refuses every global except the two bytes builders
protocol 2 uses (`_codecs.encode`, `bytes`). Anything else marks the archive as failed.
"""

import codecs
import io
import pickle
import zlib

from viwo.contracts import workspace as ws
from viwo.contracts.plugin import option_bool
from viwo.contracts.slots import Unarchiver
from viwo.contracts.types import DependencySpec, Outcome, OutcomeKind
from viwo.contracts.workspace import count_files

UNRPA = DependencySpec.of("unrpa")
# what a damaged or hostile archive raises in the safe reader: a named failure, never a crash
BAD = (ValueError, OSError, OverflowError, zlib.error, pickle.UnpicklingError, EOFError)


# The only callables an RPA index may reference: building bytes values.
_ALLOWED = {
    ("_codecs", "encode"): codecs.encode,
    ("builtins", "bytes"): bytes,
    ("__builtin__", "bytes"): bytes,
}


class _SafeUnpickler(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        if (module, name) in _ALLOWED:
            return _ALLOWED[(module, name)]
        raise pickle.UnpicklingError(f"forbidden global in RPA index: {module}.{name}")


def _text(value) -> str:
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8")
        except UnicodeDecodeError:
            return value.decode("latin-1")
    return str(value)


def _safe_load(fh, offset: int):
    """The pickle at `offset`, zlib-packed, read under the safe rules: what is unsafe raises
    UnpicklingError, what is no index raises one of BAD."""
    fh.seek(offset)
    inflate = zlib.decompressobj()
    packed = inflate.decompress(fh.read(), INDEX_LIMIT)  # bounded: a bomb stops here
    if inflate.unconsumed_tail:
        raise ValueError("RPA index inflates past 256 MiB")
    return _SafeUnpickler(io.BytesIO(packed), encoding="bytes").load()


def read_index(fh) -> dict[str, list[tuple[int, int, bytes]]]:
    """Parse an RPA-2.0/3.0 header and index. Raises ValueError when unsupported."""
    parts = fh.readline(80).split()  # "RPA-3.0 <offset> <key>": bounded, any file may come here
    if not parts or parts[0] not in (b"RPA-2.0", b"RPA-3.0"):
        raise ValueError(f"unsupported RPA header {parts[0][:16] if parts else b''}")
    if len(parts) < (3 if parts[0] == b"RPA-3.0" else 2):
        raise ValueError("RPA header cut short")
    offset = int(parts[1], 16)
    key = int(parts[2], 16) if parts[0] == b"RPA-3.0" else 0
    raw = _safe_load(fh, offset)
    if not isinstance(raw, dict):
        raise ValueError("RPA index is not a mapping")
    try:
        return {_text(name): [_chunk(c, key) for c in chunks] for name, chunks in raw.items()}
    except (TypeError, IndexError, AttributeError) as exc:
        raise ValueError(f"RPA index entry malformed ({exc})") from exc


INDEX_LIMIT = 256 << 20


def _chunk(chunk, key: int) -> tuple[int, int, bytes]:
    start = chunk[2] if len(chunk) > 2 else b""
    prefix = start.encode("latin-1") if isinstance(start, str) else bytes(start)
    return int(chunk[0]) ^ key, int(chunk[1]) ^ key, prefix


class RpaSafe(Unarchiver):
    backend_id, owner, license = "rpa-safe", "renpy", "MIT"
    parses_untrusted_in_process = True  # doc 8.4: untrusted bytes in the ViWo process

    def extract(self, archive, dest, ctx) -> Outcome:
        try:
            with open(archive, "rb") as fh:
                index, names = read_index(fh), ws.Names(dest)
                said = [self._write(fh, names, name, chunks) for name, chunks in index.items()]
        except BAD as exc:
            return Outcome(OutcomeKind.FAILED, error=str(exc)[:300])
        notes = list(names.save())
        if short := said.count("short"):
            notes.append(f"{short} member(s) shorter than the index says (a cut archive)")
        return Outcome(OutcomeKind.OK, said.count("ok") + short, notes=tuple(notes))

    @staticmethod
    def _write(fh, names: ws.Names, name: str, chunks) -> str:
        """ "ok", "short" (written, but the archive ended early) or "unsafe" (skipped)."""
        target = names.place(name)
        if target is None:
            return "unsafe"
        whole = True
        with open(target, "wb") as out:
            for offset, length, prefix in chunks:
                fh.seek(offset)
                want = max(0, length - len(prefix))
                data = fh.read(want)
                whole = whole and len(data) == want
                out.write(prefix + data)
        return "ok" if whole else "short"


OUTSIDE = (
    "{n} entr(ies) whose name leads out of the folder: unrpa has no way to leave them out, "
    "the safe reader does (rpa-safe)"
)
HOSTILE = "{why}: the index would run code, it is not handed to unrpa (it unpickles freely)"
UNCHECKED = (
    "its index could not be read under the safe rules, so it is not handed to unrpa, which "
    "unpickles it freely (doc 13.6); for an archive you trust: --option renpy.unrpa_unchecked=on"
)


def _index_anywhere(fh) -> dict | None:
    """The index under the safe rules, whatever the header's version: RPA-2.0/3.0 as the
    safe reader reads them, else at each hexadecimal number of the header line taken as its
    offset (RPA-3.2, RPA-4.0, ALT-1.0 keep it there). None when none is found."""
    try:
        fh.seek(0)
        return read_index(fh)
    except pickle.UnpicklingError:
        raise
    except BAD:
        pass
    fh.seek(0)
    for token in fh.readline(120).split()[1:]:
        try:
            raw = _safe_load(fh, int(token, 16))
        except pickle.UnpicklingError:
            raise
        except BAD:
            continue
        if isinstance(raw, dict):
            return raw
    return None


def refusal(archive, unchecked: bool = False) -> str:
    """Why unrpa may not have this archive, "" when it may. It unpickles the index freely and
    writes every member where its name says: it gets an archive whose index reads under the
    safe rules and names nothing out of the folder. An index that would run code is never
    handed to it; one that cannot be checked only with `unrpa_unchecked`."""
    try:
        with open(archive, "rb") as fh:
            index = _index_anywhere(fh)
    except pickle.UnpicklingError as exc:
        return HOSTILE.format(why=exc)
    except BAD:
        index = None
    if index is None:
        return "" if unchecked else UNCHECKED
    outside = sum(ws.writable(_text(name)) is None for name in index)
    return OUTSIDE.format(n=outside) if outside else ""


class Unrpa(Unarchiver):
    backend_id, owner, license, isolation = "unrpa", "renpy", "GPL-3.0", "subprocess"

    requires = (UNRPA,)

    def extract(self, archive, dest, ctx) -> Outcome:
        if (tool := ctx.os.tools.locate(UNRPA)) is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=UNRPA.hint)
        unchecked = option_bool(getattr(ctx, "options", None), "unrpa_unchecked")
        if why := refusal(archive, unchecked):
            return Outcome(OutcomeKind.FAILED, error=why)
        argv = [*tool.argv_prefix, "-mp", str(dest), str(archive)]
        result = ctx.os.process.run(argv, timeout=3600, cancel=ctx.cancel)
        if not result.ok:  # the tool's last lines, whole: a traceback's head says nothing
            lines = [x for x in (result.stderr or result.stdout).strip().splitlines() if x.strip()]
            text = " | ".join(x.strip() for x in lines[-3:])
            return Outcome(OutcomeKind.FAILED, error=text or f"exit {result.returncode}")
        return Outcome(OutcomeKind.OK, count_files(dest))
