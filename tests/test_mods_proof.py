"""What the feature proof of mod packages found (sqc/proof/features/15-mods.md), each as the
property that now holds:

D4, D6. A file whose bytes are not the ones the manifest names, or one listed and missing from
     the zip, is refused before anything is written (no copy made).
D9, D10. A mod never writes ViWo's own folders; a malformed manifest is refused by what is
     wrong (it was `internal`).
D1, D11. An `adapts` apply says the mod's other changes to the file are not applied; the copy
     keeps the mod's AOB patch sets, so a mod packed from it adapts too.
D12, D14, D13. A missing game folder is `not_found`; pack refuses a folder as its output and a
     zip inside the copy, says a replaced zip and the game files the copy lacks.
D20. A cancel stops the apply.
"""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.helpers import runtime
from tests.test_mods import game_and_copy
from viwo.contracts import CancelToken, ViwoError
from viwo.core import mods
from viwo.core.roundtrip import MARKER


class ModProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.game, self.copy = game_and_copy(self.root)
        self.mod = self.root / "out" / "my.zip"
        mods.pack(self.game, self.copy, self.mod, "my mod")
        self.rt = runtime(self.root)

    def _rewritten(self, change) -> Path:
        """The mod with its manifest or members changed by `change(manifest, members)`."""
        with zipfile.ZipFile(self.mod) as src:
            members = {n: src.read(n) for n in src.namelist()}
        manifest = json.loads(members.pop(mods.MANIFEST))
        change(manifest, members)
        out = self.root / "bad.zip"
        with zipfile.ZipFile(out, "w") as dst:
            dst.writestr(mods.MANIFEST, json.dumps(manifest))
            for name, data in members.items():
                dst.writestr(name, data)
        return out

    def _refused(self, mod: Path, code: str, words: str) -> None:
        target = self.root / "target"
        with self.assertRaises(ViwoError) as err:
            mods.apply(self.rt, self.game, [mod], target)
        self.assertEqual(err.exception.code, code, err.exception.message)
        self.assertIn(words, err.exception.message)
        self.assertFalse(target.exists())  # nothing written, no copy made

    def test_d4_d6_lying_and_missing_members_write_nothing(self) -> None:
        lying = self._rewritten(lambda m, f: f.update({"files/data/new.txt": b"other bytes"}))
        self._refused(lying, "failed", "is not the file its manifest names")
        missing = self._rewritten(lambda m, f: f.pop("files/data/new.txt"))
        self._refused(missing, "failed", "is listed but not in the zip")

    def test_d9_d10_own_folders_and_malformed_manifests(self) -> None:
        def own(manifest, members):
            item = dict(manifest["files"][0], path=f"{MARKER}/x.json")
            manifest["files"].append(item)
            members[f"files/{MARKER}/x.json"] = b"{}"

        self._refused(self._rewritten(own), "refused", "never writes ViWo's own folders")
        for change, words in (
            (lambda m, f: m.update(schema=9), "schema 1"),
            (lambda m, f: m.update(requires="abc"), "requires is not a list"),
            (lambda m, f: m["files"].append("x"), "needs path, original and sha256"),
            (lambda m, f: m["files"][0].update(sha256="zz"), "not sha256"),
        ):
            with self.subTest(words=words):
                self._refused(self._rewritten(change), "invalid_request", words)

    def test_d1_d11_adapting_is_said_and_the_patches_stay(self) -> None:
        exe = bytearray((self.game / "Game.exe").read_bytes())
        exe[20] = 7  # another game version, the patched place unchanged
        (self.game / "Game.exe").write_bytes(bytes(exe))
        target = self.root / "target"
        report = mods.apply(self.rt, self.game, [self.mod], target)
        self.assertTrue(any("only the mod's AOB patches" in w for w in report["warnings"]))
        self.assertTrue((target / MARKER / "p.aob.patch.json").is_file())
        again = mods.pack(self.game, target, self.root / "again.zip", "again")
        self.assertEqual(again["manifest"]["patches"], ["p.aob.patch.json"])

    def test_d12_d13_d14_pack_and_game_words(self) -> None:
        with self.assertRaises(ViwoError) as err:
            mods.check(self.root / "nowhere", self.mod)
        self.assertEqual(err.exception.code, "not_found")
        with self.assertRaises(ViwoError) as err:
            mods.pack(self.game, self.copy, self.root / "out", "x")
        self.assertEqual(err.exception.code, "invalid_request")
        with self.assertRaises(ViwoError) as err:
            mods.pack(self.game, self.copy, self.copy / "inside.zip", "x")
        self.assertEqual(err.exception.code, "refused")
        (self.copy / "data" / "text.txt").unlink()
        done = mods.pack(self.game, self.copy, self.mod, "my mod")
        self.assertTrue(any("was there and is replaced" in w for w in done["warnings"]))
        self.assertTrue(any("1 game file(s) are not in the copy" in w for w in done["warnings"]))

    def test_d20_a_cancel_stops_the_apply(self) -> None:
        cancel = CancelToken()
        cancel.cancel()
        with self.assertRaises(ViwoError) as err:
            mods.apply(self.rt, self.game, [self.mod], self.root / "target", None, cancel)
        self.assertEqual(err.exception.code, "cancelled")


if __name__ == "__main__":
    unittest.main()
