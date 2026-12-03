"""What the feature proof of the engine plugins, second half, found first
(sqc/proof/features/05-engines-b.md, D1, severe): a Ren'Py archive whose index pickle calls a
command was refused by the safe reader, then handed to the spare, unrpa, which unpickles it
freely: the command ran. Now unrpa gets only an archive whose index reads under the safe
rules, whatever its header version; an index that would run code never reaches it, an index
that cannot be checked only with `renpy.unrpa_unchecked`, and the refusal says why.
The hostile pickles here are only ever read by the safe unpickler, never loaded."""

from __future__ import annotations

import os
import pickle
import tempfile
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from viwo.contracts.types import OutcomeKind
from viwo.plugins.renpy.rpa import HOSTILE, UNCHECKED, RpaSafe, Unrpa, refusal


class _Command:
    def __reduce__(self):  # what a hostile index holds: a call of os.system
        return (os.system, ("echo never",))


def rpa(path: Path, index: bytes, header: bytes = b"RPA-3.0") -> Path:
    """An archive: header line, one member's bytes, then the zlib-packed index."""
    body = b"hello"
    offset = 51  # the header line below is 51 bytes long
    line = header + b" %016x %08x\n" % (offset + len(body), 0)
    line = line.ljust(offset - 1, b" ") + b"\n" if len(line) < offset else line
    path.write_bytes(line + body + zlib.compress(index))
    return path


SAFE = pickle.dumps({"a.txt": [(51, 5, b"")]}, protocol=2)
HOSTILE_INDEX = pickle.dumps({"a.txt": [(51, 5, b"")], "x": _Command()}, protocol=2)


def ctx(options=None):
    run = mock.Mock(return_value=SimpleNamespace(ok=True, stderr="", stdout="", returncode=0))
    tool = SimpleNamespace(argv_prefix=("unrpa",))
    host = SimpleNamespace(
        tools=SimpleNamespace(locate=lambda spec: tool), process=SimpleNamespace(run=run)
    )
    return SimpleNamespace(os=host, options=options or {}, cancel=None), run


class HostileRpaTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_an_index_that_would_run_code_never_reaches_unrpa(self) -> None:
        for header in (b"RPA-3.0", b"RPA-3.2", b"RPA-4.0", b"ALT-1.0"):
            archive = rpa(self.root / "x.rpa", HOSTILE_INDEX, header)
            for unchecked in (False, True):  # the option never lets this one through
                with self.subTest(header=header, unchecked=unchecked):
                    view, run = ctx({"unrpa_unchecked": unchecked})
                    out = Unrpa().extract(archive, self.root / "out", view)
                    self.assertEqual(out.kind, OutcomeKind.FAILED)
                    self.assertIn("forbidden global", out.error)
                    self.assertIn("would run code", out.error)
                    run.assert_not_called()
        out = RpaSafe().extract(archive, self.root / "safe", ctx()[0])
        self.assertEqual(out.kind, OutcomeKind.FAILED)  # the main refuses it as before

    def test_a_safe_index_of_any_version_goes_to_unrpa(self) -> None:
        for header in (b"RPA-3.0", b"RPA-3.2", b"RPA-4.0"):
            archive = rpa(self.root / "ok.rpa", SAFE, header)
            self.assertEqual(refusal(archive), "", header)
            view, run = ctx()
            self.assertEqual(Unrpa().extract(archive, self.root / "o", view).kind, OutcomeKind.OK)
            run.assert_called_once()

    def test_an_index_that_cannot_be_checked_goes_only_when_asked(self) -> None:
        archive = self.root / "odd.rpa"
        archive.write_bytes(b"ZiX-12B 00 00\n" + os.urandom(200))
        self.assertEqual(refusal(archive), UNCHECKED)
        self.assertEqual(refusal(archive, unchecked=True), "")
        view, run = ctx({"unrpa_unchecked": "on"})
        Unrpa().extract(archive, self.root / "o", view)
        run.assert_called_once()
        self.assertIn("unrpa_unchecked", UNCHECKED)
        self.assertIn("{why}", HOSTILE)


if __name__ == "__main__":
    unittest.main()
