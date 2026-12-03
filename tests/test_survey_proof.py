"""What the feature proof of the survey found (sqc/proof/features/02-survey.md), each as the
property that now holds:

1. A cancel during the carver's read of a blob ends the survey as cancelled: nothing is
   reported and nothing stored (it ended "complete" with a cut-short answer).
2. A file one of ViWo's decoders reads is covered (`decode`), or named with its missing tool;
   only what the carver finds in a blob is covered, the rest stays unknown.
3. An unreadable file keeps its size and is named; dot folders are game files; an empty
   sub-folder is no game; a file given for a folder is said as that.
4. Two reports of one folder in the same second get two names; a damaged stored report is a
   named failure; `deep: "false"` is off; 99.6 % is not "fully covered" and 3 KB is not 0.0 MB.
"""

from __future__ import annotations

import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import runtime
from tests.test_carve import blob
from tests.test_cli import run
from viwo import cli_format
from viwo.api.handlers_tools import survey_library
from viwo.cli import EXIT
from viwo.contracts import CancelToken, ViwoError
from viwo.core import survey as core
from viwo.core import surveys


class SurveyProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.rt = runtime(self.root, "[plugins]\ngeneric = on\nxna = on\n")
        self.game = self.root / "game"
        self.game.mkdir()

    def test_a_cancel_inside_the_carver_ends_the_survey_cancelled(self) -> None:
        (self.game / "big.bin").write_bytes(os.urandom(300_000))
        cancel = CancelToken()

        def stopped(path, token):  # the carver stops where it is and hands back what it has
            token.cancel()
            return 0, 0

        with mock.patch.object(core, "embedded", stopped), self.assertRaises(ViwoError) as err:
            core.survey(self.rt, self.game, True, None, cancel)
        self.assertEqual(err.exception.code, "cancelled")

    def test_only_what_the_carver_finds_is_covered(self) -> None:
        png = blob(self.root)[0]
        body = os.urandom(400_000) + png + os.urandom(400_000)
        (self.game / "mixed.bin").write_bytes(body)
        (self.game / "Game.exe").write_bytes(b"MZ")
        quick = core.survey(self.rt, self.game)[0]
        self.assertEqual(quick["categories"]["unknown-dense"], {"files": 1, "bytes": len(body)})
        deep = core.survey(self.rt, self.game, deep=True)[0]
        carved = deep["categories"]["carvable"]["bytes"]
        self.assertEqual(deep["categories"]["carvable"]["files"], 1)
        self.assertLess(carved, 2 * len(png) + 1)  # the picture, not the megabyte around it
        self.assertEqual(
            deep["categories"]["unknown-dense"], {"files": 0, "bytes": len(body) - carved}
        )
        self.assertLess(deep["coverage"], 0.05)
        self.assertEqual(deep["unknown"][0]["bytes"], len(body) - carved)
        self.assertGreaterEqual(deep["unknown"][0]["carved"], 1)
        files = sum(c["files"] for c in deep["categories"].values())
        self.assertEqual(files, 2)  # every file counted once
        total = sum(c["bytes"] for c in deep["categories"].values())
        self.assertEqual(total, len(body) + 2)  # and every byte

    def test_a_format_a_decoder_reads_is_covered_or_its_tool_named(self) -> None:
        (self.game / "beep.xnb").write_bytes(b"XNBw" + os.urandom(50_000))
        slot = next(
            s for s, d in self.rt.slots.items() if d.family == "decode" and ".xnb" in d.suffixes
        )
        report = core.survey(self.rt, self.game)[0]
        bound = self.rt.bindings[slot].bound
        self.assertEqual(
            report["categories"]["decode" if bound else "container-no-tool"]["files"], 1
        )
        self.assertEqual(report["unknown"], [])
        self.assertEqual(report["coverage"], 1.0 if bound else 0.0)
        with mock.patch.object(type(self.rt.bindings[slot]), "bound", False):
            missing = core.survey(self.rt, self.game)[0]
        self.assertEqual(missing["categories"]["container-no-tool"]["files"], 1)
        self.assertTrue(any(slot in tool for tool in missing["missingTools"]), missing)

    def test_unreadable_files_dot_folders_and_empty_folders(self) -> None:
        (self.game / ".cache").mkdir()
        (self.game / ".cache" / "data.bin").write_bytes(os.urandom(200_000))
        (self.game / "locked.dat").write_bytes(os.urandom(120_000))
        real, said = core._sort, []

        def sort(rt, report, path, claimed):
            if path.name == "locked.dat":
                raise PermissionError("denied")
            return real(rt, report, path, claimed)

        with mock.patch.object(core, "_sort", sort):
            report = core.survey(self.rt, self.game, sink=said.append)[0]
        self.assertEqual(report["categories"]["unreadable"], {"files": 1, "bytes": 120_000})
        self.assertEqual(report["unreadable"], ["locked.dat"])
        warned = [e.message for e in said if e.level == "warn"]
        self.assertEqual(warned, ["1 file(s) could not be read: locked.dat"])
        self.assertEqual(report["unknown"][0]["file"], ".cache/data.bin")  # a game file too
        library = self.root / "lib"
        for name in ("A", "B", "Empty"):
            (library / name).mkdir(parents=True)
        (library / "A" / "a.bin").write_bytes(b"a")
        (library / "B" / "b.bin").write_bytes(b"b")
        (library / "Empty" / "sub").mkdir()
        self.assertEqual([p.name for p in core.games_in(library, self.rt)], ["A", "B"])
        code, _, err = run(
            ["--ini", str(self.root / "test.ini"), "survey", str(library / "A" / "a.bin")]
        )
        self.assertEqual(code, EXIT["invalid_request"], err)
        self.assertIn("is a file: survey takes a folder", err)

    def test_reports_named_in_one_second_never_share_a_name(self) -> None:
        folder, made = self.root / "reports", []
        workers = [
            threading.Thread(target=lambda: made.append(surveys.save(folder, self.game, False, [])))
            for _ in range(8)
        ]
        with mock.patch.object(surveys.time, "strftime", lambda fmt: "20261203-000000"):
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
        self.assertEqual(len({m["id"] for m in made}), 8)
        self.assertEqual(len(list(folder.glob("*.json"))), 8)
        (folder / f"{made[0]['id']}.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(ViwoError) as err:
            surveys.load(folder, made[0]["id"])
        self.assertEqual(err.exception.code, "failed")
        self.assertIn("cannot be read", err.exception.message)

    def test_text_that_reads_as_off_is_off_and_numbers_are_honest(self) -> None:
        seen = []
        app = mock.Mock(rt=self.rt)
        app.server.logs = self.root / "logs"
        app.job = lambda kind, fn, where: fn("j", None, CancelToken())
        fake = lambda rt, folder, deep, *rest: seen.append(deep) or []  # noqa: E731
        with mock.patch("viwo.api.handlers_tools.survey", fake):
            for given in ("false", "0", False, "true", True):
                survey_library(app, {"folder": str(self.game), "deep": given})
        self.assertEqual(seen, [False, False, False, True, True])
        game = {"path": "g", "engine": "generic", "confidence": 0.0, "coverage": 0.996,
                "categories": {"asset": {"files": 1, "bytes": 3200}}, "unknown": [],
                "missingTools": [], "unreadable": ["a/b.bin"]}  # fmt: skip
        text = cli_format.survey({"games": [game]})
        self.assertIn("99%", text)
        self.assertIn("0/1 game(s) fully covered", text)
        self.assertIn("3.2 KB", text)
        self.assertIn("unreadable: a/b.bin", text)
        self.assertEqual((cli_format._mb(999), cli_format._mb(250_000)), ("999 B", "0.2 MB"))


if __name__ == "__main__":
    unittest.main()
