"""What the feature proof of the round trip found (sqc/proof/features/13-repack.md), each as
the property that now holds:

1. A patched copy never holds the workspace it is built from, nor lies in it: building it
   clears the folder first, and the workspace with the user's edits went with it.
2. A file as the target is said as that; a refused folder of the user's gets no lock file.
3. A cancel during the copy stops it between two files; the copy is marked unfinished, so a
   later build redoes it and a patch or mod never stacks on it.
4. Edits whose container has no packer here leave the copy NOT verified, and say why; a
   packer's reason reaches the CLI; a build that is not verified exits 1.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.helpers import make_zip, runtime, tree_hashes, write_ini
from viwo import cli_format
from viwo.cli import main
from viwo.contracts import CancelToken, ExtractionRequest, ViwoError
from viwo.core import roundtrip
from viwo.core.pipeline.runner import extract
from viwo.core.roundtrip import COPYING, MARKER, prepare_copy, repack


class RoundTripProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.rt = runtime(self.root)
        self.game = self.root / "game"
        self.game.mkdir()
        make_zip(self.game / "data.zip", {"a.txt": b"old", "b.txt": b"keep"})
        (self.game / "readme.txt").write_text("hello")
        self.ws = self.root / "ws"
        request = ExtractionRequest(str(self.game), str(self.ws))
        extract(self.rt, request, "j", lambda e: None, CancelToken())
        (self.ws / "txt" / "a.txt").write_bytes(b"NEW")

    def _unbound(self):
        """pack.zip as it is on a machine without its packer: no backend, the reason said."""
        return replace(self.rt.bindings["pack.zip"], main="", spare="", reasons=("x",))

    def _both(self) -> None:
        """A loose edit too: the copy is then made, without the zip's edit."""
        (self.ws / "txt" / "readme.txt").write_text("edited")

    def test_the_copy_never_holds_its_workspace_nor_lies_in_it(self) -> None:
        copy = self.root / "copy"
        self.assertTrue(repack(self.rt, self.ws, copy)["verified"])
        inner = copy / "work"  # a workspace made inside the copy, then rebuilt into it
        request = ExtractionRequest(str(self.game), str(inner))
        extract(self.rt, request, "j", lambda e: None, CancelToken())
        (inner / "txt" / "a.txt").write_bytes(b"MY PRECIOUS EDIT")
        before = tree_hashes(inner)
        for target in (copy, inner, inner / "deeper"):
            with self.subTest(target=target), self.assertRaises(ViwoError) as err:
                repack(self.rt, inner, target)
            self.assertEqual(err.exception.code, "refused")
        self.assertEqual(tree_hashes(inner), before)  # the edit is still there

    def test_a_file_target_and_a_refused_folder_get_nothing(self) -> None:
        a_file = self.root / "note.txt"
        a_file.write_text("x")
        with self.assertRaises(ViwoError) as err:
            repack(self.rt, self.ws, a_file)
        self.assertEqual(err.exception.code, "invalid_request")
        mine = self.root / "mine"
        mine.mkdir()
        (mine / "keep.txt").write_text("x")
        with self.assertRaises(ViwoError) as err:
            repack(self.rt, self.ws, mine)
        self.assertEqual(err.exception.code, "refused")
        self.assertEqual(os.listdir(mine), ["keep.txt"])  # no lock file put there first

    def test_a_cancelled_copy_is_marked_unfinished_and_redone(self) -> None:
        copy, cancel = self.root / "copy", CancelToken()
        real = roundtrip.shutil.copy2

        def copy2(src, dst, **kw):
            cancel.cancel()  # the user stops the run while the first file is copied
            return real(src, dst, **kw)

        with (
            mock.patch.object(roundtrip.shutil, "copy2", copy2),
            self.assertRaises(ViwoError) as err,
        ):
            repack(self.rt, self.ws, copy, None, cancel)
        self.assertEqual(err.exception.code, "cancelled")
        self.assertTrue((copy / MARKER / COPYING).is_file())  # ViWo's, and unfinished
        self.assertEqual(prepare_copy(self.rt, self.game, copy, None, "patch", reuse=True), [])
        self.assertFalse((copy / MARKER / COPYING).exists())  # redone, not stacked on
        self.assertEqual((copy / "readme.txt").read_text(), "hello")
        self.assertTrue(repack(self.rt, self.ws, copy)["verified"])

    def test_edits_no_packer_takes_leave_the_copy_not_verified(self) -> None:
        self._both()
        with mock.patch.dict(self.rt.bindings, {"pack.zip": self._unbound()}):
            report = repack(self.rt, self.ws, self.root / "copy")
        self.assertEqual(report["left"], ["data.zip"])
        self.assertFalse(report["verified"])
        self.assertTrue(
            any("data.zip: pack.zip has no packer here: x" in w for w in report["warnings"])
        )

    def test_the_cli_says_why_and_exits_1_when_not_verified(self) -> None:
        self._both()
        text = cli_format.repack({
            "game": "g", "edits": 1, "plan": [], "skipped": [], "warnings": [], "target": "t",
            "results": [{"container": "data.zip", "failed": ["a.txt"], "error": "too tall"}],
            "verified": False})  # fmt: skip
        self.assertIn("why: too tall", text)
        ini = write_ini(self.root)
        bad = {"pack.zip": self._unbound()}
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(self.rt.bindings, bad),
            mock.patch("viwo.cli.boot_for_cli", return_value=self.rt),
        ):
            with redirect_stdout(out), redirect_stderr(err):
                code = main(
                    [
                        "--json",
                        "--ini",
                        str(ini),
                        "repack",
                        str(self.ws),
                        "--out",
                        str(self.root / "c"),
                    ]
                )
        self.assertEqual(code, 1, err.getvalue())
        answer = json.loads(out.getvalue())
        self.assertFalse(answer["ok"])
        self.assertIn("NOT verified", answer["error"]["message"])
        self.assertFalse(answer["data"]["verified"])


if __name__ == "__main__":
    unittest.main()
