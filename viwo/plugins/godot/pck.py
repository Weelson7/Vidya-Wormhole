"""Godot PCK identification (standalone and embedded) and unpack backends."""

import re
import shutil
import struct
import tempfile
from pathlib import Path

from viwo.contracts import workspace as ws
from viwo.contracts.plugin import masked
from viwo.contracts.slots import Exporter, Match, Packer, Unarchiver
from viwo.contracts.types import DependencySpec, Outcome, OutcomeKind
from viwo.contracts.workspace import count_files, stage_members

MAGIC = b"GDPC"
GDRE = DependencySpec.of("gdre")
PCKTOOL = DependencySpec.of("godotpcktool")


def embedded_chunk(path: Path, tail: bytes) -> tuple[int, int] | None:
    """(offset, size) of a PCK appended to an executable, from the GDPC trailer."""
    if len(tail) < 12 or tail[-4:] != MAGIC:
        return None
    (size,) = struct.unpack("<Q", tail[-12:-4])
    offset = path.stat().st_size - 12 - size
    if size <= 0 or offset < 0:
        return None
    with open(path, "rb") as fh:
        fh.seek(offset)
        return (offset, size) if fh.read(4) == MAGIC else None


def pe_sections(head: bytes) -> list[str]:
    """Section names of a PE image from its first bytes (empty when it is not a PE)."""
    if len(head) < 0x40 or head[:2] != b"MZ":
        return []
    pe = struct.unpack_from("<I", head, 0x3C)[0]
    if pe + 24 > len(head) or head[pe : pe + 4] != b"PE\0\0":
        return []
    nsec = struct.unpack_from("<H", head, pe + 6)[0]
    start = pe + 24 + struct.unpack_from("<H", head, pe + 20)[0]
    whole = min(nsec, (len(head) - start) // 40)  # the section headers these bytes hold in full
    raws = (head[start + 40 * i : start + 40 * i + 8] for i in range(whole))
    return [raw.rstrip(b"\0").decode("ascii", "replace") for raw in raws]


def godot_executable(head: bytes) -> bool:
    """A Godot export template: its PE carries the "pck" section the embed step fills."""
    return "pck" in pe_sections(head)


def identify_pck(path: Path, head: bytes, tail: bytes) -> Match | None:
    if head.startswith(MAGIC):
        return Match("unarchive.pck", path)
    chunk = embedded_chunk(path, tail)
    return Match("unarchive.pck", path, chunk[0], chunk[1]) if chunk else None


TOOL_NOISE = {"gdre_export.log"}
KEY = re.compile(r"[0-9A-Fa-f]{64}")
BAD_KEY = "godot.encryption_key is not a key: a Godot key is 64 hex characters"
LOCKED = "the PCK is encrypted: give its key as godot.encryption_key (64 hex characters)"


def tail(text: str, lines: int = 3) -> str:
    """A tool's last lines, whole: a line cut in the middle says nothing."""
    kept = [line.strip() for line in text.splitlines() if line.strip()]
    return " | ".join(kept[-lines:])


def _failed(text: str, key: str, code: int) -> Outcome:
    """A tool's failure with its cause first: a locked PCK, a key that does not open it."""
    said = tail(text) or f"exit {code}"
    low = text.lower()
    if "encrypt" in low or "correct key" in low:
        why = "the key given does not open this PCK (godot.encryption_key)" if key else LOCKED
        return Outcome(OutcomeKind.NEEDS_KEY, error=f"{why}; the tool said: {said}")
    return Outcome(OutcomeKind.FAILED, error=said)


def _files(dest: Path) -> int:
    """Extracted files, without the tools' own logs."""
    for p in dest.rglob("*"):
        if p.is_file() and p.name in TOOL_NOISE:
            p.unlink()
    return count_files(dest)


class _PckCli(Unarchiver):
    """A PCK command-line tool; each subclass gives its `argv(archive, dest, key)`."""

    spec: DependencySpec
    owner = "godot"

    def dependencies(self):
        return (self.spec,)

    def extract(self, archive, dest, ctx) -> Outcome:
        if (tool := ctx.os.tools.locate(self.spec)) is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=self.spec.hint)
        key = str(ctx.options.get("encryption_key", "") or "")
        if key and not KEY.fullmatch(key):
            return Outcome(OutcomeKind.NEEDS_KEY, error=BAD_KEY)
        result = ctx.os.process.run(
            [*tool.argv_prefix, *self.argv(archive, dest, key)],
            timeout=3600,
            cancel=ctx.cancel,
            on_line=ctx.tool_output("unpack", mask=key),
        )
        text = masked((result.stderr or result.stdout).strip(), key)
        if not result.ok:
            return _failed(text, key, result.returncode)
        files = _files(dest)
        if not files:
            return Outcome(OutcomeKind.FAILED, error="the tool reported success but wrote no file")
        return Outcome(OutcomeKind.OK, files)


class GdreTools(_PckCli):
    backend_id, license, isolation, spec = "gdre-tools", "MIT", "subprocess", GDRE

    def argv(self, archive: Path, dest: Path, key: str) -> list[str]:
        args = ["--headless", f"--extract={archive}", f"--output={dest}"]
        return args + ([f"--key={key}"] if key else [])


class GdreRecover(Exporter):
    """export.godot (doc 8.4): GDRE Tools recovers the project (scripts, scenes, resources)
    from the first PCK or the embedded PCK of the executable, into the plugin staging."""

    backend_id, owner, license, isolation = "gdre-recover", "godot", "MIT", "subprocess"

    requires = (GDRE,)

    def export(self, ctx) -> Outcome:
        if (tool := ctx.os.tools.locate(GDRE)) is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=GDRE.hint)
        target = _recover_target(ctx.game_root)
        if target is None:
            return Outcome(OutcomeKind.OK, 0, notes=("no PCK to recover",))
        key = str(ctx.options.get("encryption_key", "") or "")  # the key UNPACK used
        argv = [*tool.argv_prefix, "--headless", f"--recover={target}", f"--output={ctx.staging}"]
        argv += [f"--key={key}"] if key else []
        result = ctx.os.process.run(
            argv, timeout=3600, cancel=ctx.cancel, on_line=ctx.tool_output("export", mask=key)
        )
        files = _files(ctx.staging)
        why = tail(masked((result.stderr or result.stdout), key))
        if not result.ok and not files:
            return Outcome(OutcomeKind.FAILED, error=why)
        partial = () if result.ok else (f"GDRE stopped with an error after {files} file(s): {why}",)
        return Outcome(OutcomeKind.OK, files, notes=partial)


def _recover_target(root: Path) -> Path | None:
    """The game's main pack: `<exe>.pck` beside an executable, else an executable carrying an
    embedded PCK, else the first other PCK (an add-on or DLC pack only when nothing else)."""
    found = ws.files(root)
    packs = [p for p in found if p.suffix.lower() == ".pck"]
    stems = {p.with_suffix("").as_posix().lower() for p in found if p.suffix.lower() == ".exe"}
    stems |= {p.as_posix().lower() for p in found if not p.suffix}  # Linux executables
    main = [p for p in packs if p.with_suffix("").as_posix().lower() in stems]
    if main:
        return main[0]
    for path in found:
        if path.suffix.lower() in (".exe", "") or path.suffix.lower().startswith(".x86"):
            with open(path, "rb") as fh:
                fh.seek(0, 2)
                fh.seek(max(0, fh.tell() - 64))
                if embedded_chunk(path, fh.read(64)):
                    return path
    return packs[0] if packs else None


class GodotPckTool(_PckCli):
    backend_id, license, isolation, spec = "godotpcktool", "MIT", "subprocess", PCKTOOL

    def argv(self, archive: Path, dest: Path, key: str) -> list[str]:
        return ["--pack", str(archive), "--action", "extract", "--output", str(dest)]


class GdrePckPatch(Packer):
    """Round trip (main): GDRE Tools rewrites the copied PCK with the edited files, names in any
    script, and an encrypted PCK decrypted and encrypted again with its key."""

    backend_id, owner, license, isolation = "gdre-pck-patch", "godot", "MIT", "subprocess"

    requires = (GDRE,)

    def pack(self, container, members, ctx) -> Outcome:
        if (tool := ctx.os.tools.locate(GDRE)) is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=GDRE.hint)
        key = str(ctx.options.get("encryption_key", "") or "")
        if key and not KEY.fullmatch(key):
            return Outcome(OutcomeKind.FAILED, error=BAD_KEY)
        ctx.scratch.mkdir(parents=True, exist_ok=True)
        root = Path(tempfile.mkdtemp(prefix="pck-", dir=ctx.scratch))  # one per pack call
        out = root / f"patched{container.suffix}"
        argv = [*tool.argv_prefix, "--headless", f"--pck-patch={container}", f"--output={out}"]
        safe = sorted((m, s) for m, s in members.items() if ws.safe_member(m) is not None)
        for n, (member, source) in enumerate(safe):
            staged = root / f"m{n}"  # a plain name: the member's own goes after the `=`
            shutil.copyfile(source, staged)
            argv.append(f"--patch-file={staged}=res://{ws.safe_member(member).as_posix()}")
        argv += [f"--key={key}"] if key else []
        result = ctx.os.process.run(
            argv, timeout=3600, cancel=ctx.cancel, on_line=ctx.tool_output("pack", mask=key)
        )
        if not result.ok or not out.is_file():
            return _failed(masked(result.stderr or result.stdout, key), key, result.returncode)
        shutil.move(str(out), str(container))
        return Outcome(OutcomeKind.OK, len(safe))


class GodotPckPacker(Packer):
    """Round trip (spare): GodotPckTool adds (replaces) the edited files inside the copied PCK;
    it writes no encrypted PCK and takes ASCII names only, and says so before it runs."""

    backend_id, owner, license, isolation = "godotpcktool-pack", "godot", "MIT", "subprocess"

    requires = (PCKTOOL,)

    def pack(self, container, members, ctx) -> Outcome:
        if (tool := ctx.os.tools.locate(PCKTOOL)) is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=PCKTOOL.hint)
        if ctx.options.get("encryption_key"):
            return Outcome(OutcomeKind.FAILED, error="GodotPckTool writes no encrypted PCK")
        if wide := [m for m in members if not m.isascii()]:
            return Outcome(
                OutcomeKind.FAILED, error=f"GodotPckTool takes ASCII names only: {wide[0]}"
            )
        ctx.scratch.mkdir(parents=True, exist_ok=True)
        root = Path(tempfile.mkdtemp(prefix="pck-", dir=ctx.scratch))  # one per pack call
        staged = stage_members(members, root)
        argv = [*tool.argv_prefix, "--pack", str(container), "--action", "add"]
        argv += ["--remove-prefix", str(root), *map(str, staged)]
        result = ctx.os.process.run(
            argv, timeout=3600, cancel=ctx.cancel, on_line=ctx.tool_output("pack")
        )
        if not result.ok:
            return Outcome(OutcomeKind.FAILED, error=tail(result.stderr or result.stdout))
        return Outcome(OutcomeKind.OK, len(staged))
