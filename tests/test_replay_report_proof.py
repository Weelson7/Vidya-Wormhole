"""What the feature proof of run records, replay and the report found
(sqc/proof/features/06-replay-report.md), each as the property that now holds:

1. The report counts what is in the workspace now: a file trashed, cleaned up or gone after a
   cancelled replace is not counted, and how many are gone is said; a file is counted once.
2. A damaged run record is named; two reports in one second get two files; a stop is said once.
3. The run record holds the effective ini's values (secrets `<secret>`), a Python package's
   version, a tool's size and time when its version is not known; `core.*` options are kept.
4. Replay: a damaged record is `invalid_request`; an option given over the record's is said;
   where the result, the plugins or the ini differ from the record, that is said.
5. A replace that cannot remove a file is `busy`, with what to do, not `internal`.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import make_zip, runtime
from viwo.cli_replay import differences, replay_request
from viwo.contracts import CancelToken, ExtractionRequest, ViwoError
from viwo.contracts import workspace as ws
from viwo.contracts.pipeline import OnExisting
from viwo.core import records, report
from viwo.core import workspace as core_ws
from viwo.core.pipeline.runner import extract


class ReplayReportProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.rt = runtime(self.root)
        self.game = self.root / "game"
        make_zip(self.game / "data.zip", {"a.txt": b"a", "b.txt": b"b", "c.png": b"\x89PNG"})
        (self.game / "readme.txt").write_text("hello")
        self.ws = self.root / "ws"
        request = ExtractionRequest(
            str(self.game), str(self.ws), plugin_options={"core": {"x": "1"}}
        )
        extract(self.rt, request, "j", lambda e: None, CancelToken())
        self.record = next((self.ws / ws.RUNS_DIR).glob("*.json"))

    def test_the_report_counts_what_is_there_now(self) -> None:
        before = report.build(self.rt, self.ws)
        self.assertEqual(before["found"]["gone"], 0)
        self.assertEqual(before["found"]["there"], before["found"]["files"])
        files = [
            p for p in self.ws.rglob("*.txt") if not ws.is_reserved(p.relative_to(self.ws).parts[0])
        ]
        (self.ws / ".trash").mkdir(exist_ok=True)
        shutil.move(str(files[0]), str(self.ws / ".trash" / files[0].name))
        files[1].unlink()
        after = report.build(self.rt, self.ws)
        self.assertEqual(after["found"]["gone"], 2)
        self.assertEqual(after["found"]["there"], before["found"]["there"] - 2)
        self.assertNotIn(".trash", after["editable"])  # the trash is no file type
        self.assertTrue(any("2 file(s) of the run are no longer" in w for w in after["walls"]))
        for group in (g for name, g in after["editable"].items()):
            self.assertGreaterEqual(group["back"] + group["oneWay"], 1)

    def test_a_damaged_record_two_reports_and_a_stop_said_once(self) -> None:
        (self.ws / ws.RUNS_DIR / "broken.json").write_text("{not json", encoding="utf-8")
        data = report.build(self.rt, self.ws)
        self.assertIn("run record broken.json cannot be read: not used", data["walls"])
        with mock.patch.object(report.time, "strftime", lambda fmt: "20261203-000000"):
            names = {report.write(self.rt, self.ws)["report"] for _ in range(3)}
        self.assertEqual(len(names), 3)
        result = {"checks": {"warnings": ["game:x.pck: needs_key: give it"]},
                  "plugins": [{"id": "generic", "error": "needs_key: give it"}]}  # fmt: skip
        self.assertEqual(report._walls(self.rt, result), ["game:x.pck: needs_key: give it"])

    def test_the_record_holds_values_versions_and_core_options(self) -> None:
        stored = json.loads(self.record.read_text(encoding="utf-8"))
        self.assertEqual(stored["request"]["options"]["core"], {"x": "1"})  # not <secret>
        values = (
            stored["context"]["ini_effective"] if "context" in stored else stored["ini_effective"]
        )
        self.assertIn("startup.profile", values)
        self.rt.config.options.setdefault("unreal", {})["aes_key"] = "00" * 32
        self.assertEqual(records.effective(self.rt)["options.unreal.aes_key"], records.SECRET)
        item = {"id": "pillow", "kind": "python", "location": "", "version": ""}
        self.assertTrue(records._version(item, None))  # the package's own version
        tool = self.root / "tool.exe"
        tool.write_bytes(b"MZ" * 10)
        self.assertEqual(records._identity(str(tool))["size"], 20)
        self.assertEqual(records._identity(""), {})

    def test_replay_says_a_damaged_record_options_and_differences(self) -> None:
        odd = '{"request": {"game_path": "g", "mode": "auto", "selected_exts": "png"}}'
        for body in ("[]", '{"request": null}', '{"request": {"mode": "x"}}', odd):
            bad = self.root / "bad.json"
            bad.write_text(body, encoding="utf-8")
            with self.subTest(body=body), self.assertRaises(ViwoError) as err:
                replay_request(bad, self.ws, OnExisting.REPLACE, {})
            self.assertEqual(err.exception.code, "invalid_request")
        given = {"core": {"x": "2"}, "generic": {"y": "3"}}
        request, record, said = replay_request(self.record, self.ws, OnExisting.REPLACE, given)
        self.assertEqual(request.plugin_options["core"]["x"], "2")
        self.assertEqual(len(said), 2)
        self.assertNotIn("2", " ".join(said).replace("replay", ""))  # names, never values
        now = {**record["result"], "copiedFiles": 1, "plugins": [{"id": "generic"}]}
        lines = differences(self.rt, record, now)
        self.assertTrue(any("files:" in line and "1 now" in line for line in lines), lines)
        self.assertEqual(differences(self.rt, record, record["result"]), [])
        self.rt.config.plugins["doom"] = not self.rt.config.plugins.get("doom", False)
        self.assertTrue(
            any("plugins.doom" in line for line in differences(self.rt, record, record["result"]))
        )

    def test_a_replace_that_cannot_clear_says_busy(self) -> None:
        held = PermissionError(13, "The process cannot access the file", str(self.ws / "txt"))
        with (
            mock.patch.object(core_ws.shutil, "rmtree", side_effect=held),
            self.assertRaises(ViwoError) as err,
        ):
            core_ws._replace_groups(self.ws)
        self.assertEqual(err.exception.code, "busy")
        self.assertIn("partly cleared", err.exception.message)
        self.assertIn("close the program", err.exception.hint)


if __name__ == "__main__":
    unittest.main()
