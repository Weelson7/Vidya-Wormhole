"""What the feature proof of CLEANUP found (sqc/proof/features/09-cleanup.md), each as the
property that now holds:

D6.  A cancel mid-apply names the undo token of what it already changed, and that undo
     brings every file back.
D2.  A file another program holds stays where it is, whole: no stray copy lands in the trash.
D5.  An Ogg Opus or Theora stream in a `.ogg` file is not renamed.
D7.  A file already transcoded, and the copy a transcode made, are not transcoded again.
D10. An empty list of findings applies nothing (it applied the whole safe plan).
D11. Files at the workspace's top level are not scanned, and that is said.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import runtime, tree_hashes
from tests.test_sanitizer import make_workspace
from viwo.api import app as app_module
from viwo.api.handlers import POST
from viwo.contracts import CancelToken, ViwoError
from viwo.core import provenance, sanitizer, sanitizer_journal, sanitizer_rules
from viwo.core.sanitizer_convert import Known


class CleanupProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.ws = make_workspace(self.root)

    def test_d6_a_cancel_names_the_undo_and_the_undo_works(self) -> None:
        before = tree_hashes(self.ws, skip_reserved=True)
        plan = sanitizer.plan(self.ws)
        cancel, real = CancelToken(), sanitizer._act

        def act(workspace, finding):  # the user stops the run once the first action is done
            cancel.cancel()
            return real(workspace, finding)

        with mock.patch.object(sanitizer, "_act", act), self.assertRaises(ViwoError) as err:
            sanitizer.apply(self.ws, plan["planId"], "all-safe", None, cancel)
        self.assertEqual(err.exception.code, "cancelled")
        self.assertIn(f"--undo {plan['planId']}", err.exception.message)
        self.assertEqual(err.exception.hint, f"undo token: {plan['planId']}")
        self.assertNotEqual(tree_hashes(self.ws, skip_reserved=True), before)  # it did act
        sanitizer.undo(self.ws, plan["planId"])
        self.assertEqual(tree_hashes(self.ws, skip_reserved=True), before)

    def test_d2_a_held_file_leaves_no_stray_copy(self) -> None:
        src = self.ws / "txt" / "held.txt"
        src.write_text("held")
        held = PermissionError(32, "The process cannot access the file")
        with mock.patch.object(sanitizer_journal.os, "rename", side_effect=held):
            with self.assertRaises(PermissionError):
                sanitizer_journal.move(src, self.ws / ".trash" / "items" / "held.txt")
        self.assertTrue(src.is_file())
        self.assertFalse((self.ws / ".trash" / "items" / "held.txt").exists())

    def test_d5_d7_ogg_names_and_transcodes_once(self) -> None:
        self.assertIn((".ogg", ".opus"), sanitizer_rules.FITS)
        self.assertIn((".ogg", ".ogv"), sanitizer_rules.FITS)
        line = {"path": "ogg/tone.ogg", "origin": "transcode:ffmpeg:wav/tone.wav", "sha256": "0"}
        with mock.patch.object(provenance, "entries", return_value=[line]):
            known = Known.of(self.ws)
        self.assertEqual(known.made, {"ogg/tone.ogg", "wav/tone.wav"})

    def test_d10_d11_an_empty_choice_and_top_level_files(self) -> None:
        app = app_module.App(runtime(self.root))
        app.set_workspace(self.ws)
        plan = POST["/api/sanitizer/plan"](app, {})
        before = tree_hashes(self.ws, skip_reserved=True)
        done = POST["/api/sanitizer/apply"](app, {"planId": plan["planId"], "accept": []})
        self.assertEqual(done["applied"], 0, done)
        self.assertEqual(tree_hashes(self.ws, skip_reserved=True), before)
        (self.ws / "loose.bin").write_bytes(b"x")
        again = sanitizer.plan(self.ws)
        self.assertTrue(any("top level are not scanned" in w for w in again["warnings"]))


if __name__ == "__main__":
    unittest.main()
