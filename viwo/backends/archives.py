"""Core-owned unarchive backends (doc 8.4): stdlib zip/tar, 7-Zip CLI, py7zr, unrar CLI."""

import shutil
import tarfile
import zipfile
import zlib
from pathlib import Path

from viwo.contracts import workspace as ws
from viwo.contracts.slots import Unarchiver
from viwo.contracts.types import DependencySpec, Outcome, OutcomeKind
from viwo.contracts.workspace import count_files

SEVENZIP = DependencySpec.of("sevenzip")
UNRAR = DependencySpec.of("unrar")
PY7ZR = DependencySpec.of("py7zr")


# what the stdlib readers raise on damaged bytes besides their own error: a bad name
# (UnicodeDecodeError is a ValueError), a stream cut short (EOFError), bad deflate data
DAMAGED = (OSError, ValueError, EOFError, zlib.error)


def _done(dest: Path, names: ws.Names | None = None, links: int = 0) -> Outcome:
    notes = () if names is not None else _planted(dest)  # a tool wrote the names as they are
    files = count_files(dest)
    notes += (f"{links} link or device member(s) skipped",) if links else ()
    return Outcome(OutcomeKind.OK, files, notes=(names.save() if names else ()) + notes)


def _planted(dest: Path) -> tuple[str, ...]:
    """A member a tool wrote under the name of one of ViWo's own files (the names record, the
    export map) is renamed: an archive never plants a record ViWo then trusts."""
    said = []
    for own in sorted(ws.OWN_FILES):
        for found in dest.rglob(own):
            moved = ws.next_free(found.with_name(found.stem + "__member" + found.suffix))
            found.rename(moved)
            said.append(f"a member named {own} (ViWo's own) kept as {moved.name}")
    return tuple(said)


def _lost(listed: list[str], dest: Path) -> tuple[str, ...]:
    """Never silent: members a tool did not write under their own names (a name only the
    case tells apart, one that leads out of the folder: the tool renames them)."""
    there = {p.relative_to(dest).as_posix().lower() for p in dest.rglob("*") if p.is_file()}
    lost = [name for name in listed if name.replace("\\", "/").lower() not in there]
    if not lost:
        return ()
    shown = ", ".join(lost[:3]) + (f" and {len(lost) - 3} more" if len(lost) > 3 else "")
    return (f"{len(lost)} member(s) not written under their own name: {shown}",)


def _tail(text: str, lines: int = 3) -> str:
    """A tool's last lines, whole (a message cut in the middle of a word says nothing)."""
    kept = [line.strip() for line in text.splitlines() if line.strip()]
    return " | ".join(kept[-lines:])


def _cancelled(ctx) -> bool:
    """A verify read-back may run without a cancel token."""
    return bool(getattr(getattr(ctx, "cancel", None), "cancelled", False))


def _copy_member(names: ws.Names, name: str, src) -> None:
    target = names.place(name)
    if target is not None:
        with src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)


class ZipBackend(Unarchiver):
    backend_id, license = "py-zipfile", "PSF-2.0"
    parses_untrusted_in_process = True  # doc 8.4: untrusted bytes in the ViWo process

    def extract(self, archive, dest, ctx) -> Outcome:
        names = ws.Names(dest)
        try:
            with zipfile.ZipFile(archive) as zf:
                bad = [
                    info.filename
                    for info in zf.infolist()
                    if not _cancelled(ctx) and not info.is_dir() and not _member(names, zf, info)
                ]
        except (zipfile.BadZipFile, *DAMAGED, RuntimeError, NotImplementedError) as exc:
            return Outcome(OutcomeKind.FAILED, error=(str(exc) or type(exc).__name__)[:300])
        done = _done(dest, names)
        if bad and not done.files:  # nothing readable: the spare may read more
            return Outcome(OutcomeKind.FAILED, error=f"no member could be read, e.g. {bad[0]}")
        said = (f"{len(bad)} damaged member(s) skipped, e.g. {bad[0]}",) if bad else ()
        return Outcome(OutcomeKind.OK, done.files, notes=done.notes + said)


def _member(names: ws.Names, zf, info) -> bool:
    """One zip member written; False when its bytes are damaged (bad CRC, cut short): the
    partial file is removed and the next member read."""
    target = names.place(info.filename)
    if target is None:  # a name that leads out: skipped, counted by `names`
        return True
    try:
        with zf.open(info) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
        return True
    except (zipfile.BadZipFile, EOFError, zlib.error):
        target.unlink(missing_ok=True)
        return False


class TarBackend(Unarchiver):
    """Regular files only: links and devices are never recreated (counted)."""

    backend_id, license = "py-tarfile", "PSF-2.0"
    parses_untrusted_in_process = True  # doc 8.4: untrusted bytes in the ViWo process

    def extract(self, archive, dest, ctx) -> Outcome:
        names, links = ws.Names(dest), 0
        try:
            with tarfile.open(archive, "r:*") as tf:
                for member in tf:
                    if _cancelled(ctx):
                        break
                    if member.isfile():
                        _copy_member(names, member.name, tf.extractfile(member))
                    else:
                        links += not member.isdir()
        except (tarfile.TarError, *DAMAGED) as exc:
            return Outcome(OutcomeKind.FAILED, error=(str(exc) or type(exc).__name__)[:300])
        return _done(dest, names, links)


class _CliBackend(Unarchiver):
    """A command-line unpacker; each subclass gives its `argv(archive, dest)`."""

    spec: DependencySpec

    def dependencies(self):
        return (self.spec,)

    def extract(self, archive, dest, ctx) -> Outcome:
        if (tool := ctx.os.tools.locate(self.spec)) is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=self.spec.hint)
        result = ctx.os.process.run(
            [*tool.argv_prefix, *self.argv(archive, dest)], timeout=3600, cancel=ctx.cancel
        )
        text = (result.stderr or result.stdout).strip()
        if "password" in text.lower() and not result.ok:
            return Outcome(OutcomeKind.NEEDS_KEY, error=_tail(text) or "archive is encrypted")
        if not result.ok and not count_files(dest):
            return Outcome(
                OutcomeKind.FAILED, error=_tail(text) or f"exit code {result.returncode}"
            )
        done = _done(dest)
        notes = done.notes + _lost(self.listing(tool, archive, ctx), dest)
        if not result.ok:  # a damaged archive: what came out is kept, and the tool's words said
            notes += (f"the tool reported errors, {done.files} file(s) came out: {_tail(text)}",)
        return Outcome(OutcomeKind.OK, done.files, notes=notes)

    def listing(self, tool, archive: Path, ctx) -> list[str]:
        """The archive's file members as the tool lists them ([] when it cannot say)."""
        return []


class SevenZipCli(_CliBackend):
    backend_id, license, isolation, spec = "sevenzip-cli", "LGPL-2.1", "subprocess", SEVENZIP
    self_check_args = ()

    def argv(self, archive: Path, dest: Path) -> list[str]:
        return ["x", "-aou", "-y", "-p", f"-o{dest}", str(archive)]  # rename, never overwrite

    def listing(self, tool, archive: Path, ctx) -> list[str]:
        argv = [*tool.argv_prefix, "l", "-slt", "-ba", "-p", str(archive)]
        result = ctx.os.process.run(argv, timeout=600, cancel=ctx.cancel)
        files, path = [], None
        for line in (result.stdout or "").splitlines():
            if line.startswith("Path = "):
                path = line[7:].strip()
            elif line.startswith("Attributes = ") and path is not None:  # `D...`: a folder
                files += [path] if "D" not in (line[13:].split() or [""])[0] else []
                path = None
        return files


class UnrarCli(_CliBackend):
    backend_id, license, isolation, spec = "unrar-cli", "unRAR", "subprocess", UNRAR
    self_check_args = ()

    def argv(self, archive: Path, dest: Path) -> list[str]:
        return ["x", "-or", "-y", "-p-", str(archive), f"{dest}/"]  # rename, never overwrite


class Py7zrBackend(Unarchiver):
    backend_id, license = "py7zr", "LGPL-2.1"
    parses_untrusted_in_process = True  # doc 8.4: untrusted bytes in the ViWo process

    requires = (PY7ZR,)

    def extract(self, archive, dest, ctx) -> Outcome:
        try:
            import py7zr
        except ImportError:
            return Outcome(OutcomeKind.UNAVAILABLE, error=PY7ZR.hint)
        try:
            with py7zr.SevenZipFile(archive, mode="r") as sz:
                if sz.needs_password():
                    return Outcome(OutcomeKind.NEEDS_KEY, error="archive is encrypted")
                sz.extractall(path=dest)
        except Exception as exc:  # py7zr raises many unrelated types
            return Outcome(OutcomeKind.FAILED, error=(str(exc) or type(exc).__name__)[:300])
        return _done(dest)
