"""What the feature proof of content search and refs found (sqc/proof/features/08-search-refs.md),
each as the property that now holds:

D2. A refs patch entry names the file's path in the game (the GUI passes it from the search,
    the CLI takes `--game`), so `viwo patch --plan` finds it; without one, that is said.
D3. A search hit inside a container says so in the CLI text (and in the GUI's copy toast).
D1. Text output redirected to a file is UTF-8: a name in any script never ends the run.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.test_refs import HAS_CAPSTONE, pe64
from viwo import cli, cli_search
from viwo.api import handlers_refs
from viwo.core import refs
from viwo.core.refs_code import Ask


@unittest.skipUnless(HAS_CAPSTONE, "capstone reads the instructions")
class RefsNameTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.game = self.root / "game"
        (self.game / "bin" / "x64").mkdir(parents=True)
        self.exe = self.game / "bin" / "x64" / "Tool.exe"
        self.exe.write_bytes(pe64())

    def _files(self, report: dict) -> set[str]:
        return {
            c["patch"]["file"]
            for t in report["targets"]
            for r in t["references"]
            for c in r.get("constants", [])
        }

    def test_d2_entries_name_the_path_in_the_game(self) -> None:
        found = refs.find(
            self.exe, {"text": "MaxConnections"}, Ask(20, 128), None, None, "bin/x64/Tool.exe"
        )
        self.assertEqual(self._files(found), {"bin/x64/Tool.exe"})
        app = mock.Mock(workspace=None)
        with mock.patch("viwo.core.search.results_folder", return_value=None):
            answer = handlers_refs.references(app, {
                "target": str(self.game), "file": "bin/x64/Tool.exe",
                "text": "MaxConnections", "value": "20", "to": "128"})  # fmt: skip
        self.assertEqual(self._files(answer), {"bin/x64/Tool.exe"})

    def test_d2_the_cli_names_it_with_game_and_says_when_it_cannot(self) -> None:
        argv = ["refs", str(self.exe), "--text", "MaxConnections", "--value", "20", "--to", "128"]
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            self.assertEqual(cli.main(["--json", *argv, "--game", str(self.game)]), 0)
        self.assertIn('"file": "bin/x64/Tool.exe"', out.getvalue())
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            self.assertEqual(cli.main(["--json", *argv]), 0)
        self.assertIn("give --game GAME", out.getvalue())


class SearchTextTests(unittest.TestCase):
    def test_d3_a_member_hit_says_so_in_the_text(self) -> None:
        note = {"file": "exe/tool.exe", "note": "inside data.zip: x"}
        hit = {"file": "exe/tool.exe", "offset": 2, "encoding": "utf-8", "before": "",
               "match": "41", "after": "", "patch": note}  # fmt: skip
        loose = {**hit, "file": "exe/game.exe", "gameFile": "bin/game.exe", "patch": {}}
        query = {"kind": "text", "value": "A", "tried": ["utf-8"], "notes": []}
        data = {"hits": [hit, loose], "hitCount": 2, "filesWithHits": 2, "searched": 2,
                "query": query}  # fmt: skip
        text = cli_search.text(data)
        self.assertIn("inside data.zip: x", text)
        self.assertIn("game file bin/game.exe", text)


if __name__ == "__main__":
    unittest.main()
