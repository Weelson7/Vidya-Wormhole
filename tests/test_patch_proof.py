"""What the feature proof of patch sets found (sqc/proof/features/14-patch-sets.md), each as the
property that now holds:

D6.  Two sets whose patches sit close together survive a game update: each set's pattern is
     taken from the copy as that set found it, and the update finds the sets in turn.
D20. An update cut short leaves a copy ViWo still knows: marked unfinished, its sets kept;
     the next update takes it up and both sets are in the copy again.
D18. A cancel reaches the copy and every patch: the apply stops.
D4.  CHECK reads the copy APPLY writes into, when it is one.
D7.  A patch with no unique pattern is said at apply time, and the update says why it cannot
     find it (not a set-format error).
D1, D2, D3. Malformed entries are refused by number; a byte-order mark is read past; an
     `original` longer than the new bytes is compared whole.
D5, D9, D15, D16, D17. A set writing another set's bytes is said; the report names the game;
     a re-apply keeps the diff; a set's own exported AOB form applied adds no phantom set and
     no internal error.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import runtime
from tests.test_patchsets import make_pe
from viwo.contracts import CancelToken, ViwoError
from viwo.core import patch_update, patchsets, roundtrip
from viwo.core.roundtrip import COPYING, MARKER


def one(offset: int, original: str, patched: str) -> dict:
    return {"file": "G.exe", "offset": hex(offset), "original": original, "patched": patched}


class PatchProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.rt = runtime(self.root, "[plugins]\ngeneric = on\n")
        self.game, self.copy = self.root / "game", self.root / "copy"
        self.game.mkdir()
        make_pe(self.game / "G.exe")
        self.data = (self.game / "G.exe").read_bytes()

    def _set(self, name: str, *patches: dict) -> Path:
        path = self.root / f"{name}.patch.json"
        path.write_text(json.dumps({"schema": 1, "title": name, "patches": list(patches)}))
        return path

    def _bytes_at(self, at: int, size: int = 1) -> str:
        return self.data[at : at + size].hex(" ")

    def _two_sets(self) -> tuple[int, int]:
        a, b = 0x212, 0x210  # B writes two bytes before A's: B's pattern holds A's byte
        patchsets.apply(
            self.rt, self.game, self._set("a", one(a, self._bytes_at(a), "11")), self.copy
        )
        patchsets.apply(
            self.rt, self.game, self._set("b", one(b, self._bytes_at(b), "22")), self.copy
        )
        return a, b

    def _update_the_game(self) -> None:
        data = bytearray(self.data)
        data[0x100:0x3F0] = b"\xcc" * 16 + data[0x100:0x3E0]  # 16 bytes earlier: both move
        (self.game / "G.exe").write_bytes(bytes(data))

    def test_d6_stacked_sets_survive_an_update(self) -> None:
        a, b = self._two_sets()
        self._update_the_game()
        planned = patch_update.plan_update(self.rt, self.game, self.copy)
        self.assertTrue(planned["ok"], planned)
        done = patch_update.update(self.rt, self.game, self.copy)
        self.assertTrue(done["verified"])
        out = (self.copy / "G.exe").read_bytes()
        self.assertEqual((out[a + 16], out[b + 16]), (0x11, 0x22))
        self.assertEqual([e["set"] for e in patch_update.applied(self.copy)], ["a", "b"])

    def test_d20_an_update_cut_short_is_taken_up(self) -> None:
        self._two_sets()
        self._update_the_game()
        cut = mock.Mock(side_effect=KeyboardInterrupt)  # Ctrl+C while the game is copied
        with mock.patch.object(roundtrip, "_copy_tree", cut), self.assertRaises(KeyboardInterrupt):
            patch_update.update(self.rt, self.game, self.copy)
        self.assertTrue((self.copy / MARKER / COPYING).is_file())  # ViWo's, unfinished
        self.assertTrue(patch_update.status(self.game, self.copy)["changed"])
        done = patch_update.update(self.rt, self.game, self.copy)
        self.assertTrue(done["verified"])
        self.assertFalse((self.copy / patch_update.PENDING).exists())
        self.assertEqual([e["set"] for e in patch_update.applied(self.copy)], ["a", "b"])

    def test_d18_a_cancel_stops_the_apply(self) -> None:
        cancel = CancelToken()
        cancel.cancel()
        path = self._set("c", one(0x210, self._bytes_at(0x210), "33"))
        with self.assertRaises(ViwoError) as err:
            patchsets.apply(self.rt, self.game, path, self.copy, None, cancel)
        self.assertEqual(err.exception.code, "cancelled")

    def test_d4_d7_check_reads_the_copy_and_a_lost_pattern_is_said(self) -> None:
        self.assertEqual(patchsets.checked_on(self.game, self.copy), self.game)  # no copy yet
        filler = bytes([0xCC]) * 0x400  # no window of it is unique
        (self.game / "pad.bin").write_bytes(filler)
        lone = {"file": "pad.bin", "offset": "0x10", "original": "cc", "patched": "90"}
        report = patchsets.apply(self.rt, self.game, self._set("pad", lone), self.copy)
        self.assertEqual(patchsets.checked_on(self.game, self.copy), self.copy)
        self.assertTrue(any(patchsets.NO_PATTERN in w for w in report["warnings"]))
        planned = patch_update.plan_update(self.rt, self.game, self.copy)
        self.assertFalse(planned["ok"])
        self.assertIn("no unique pattern", planned["sets"][0]["why"])

    def test_d1_d2_d3_entries_checked_bom_and_long_originals(self) -> None:
        bad = (
            ("x", "is not an object"),
            ({"offset": "0x1", "patched": "90"}, "names no file"),
            ({"file": "G.exe", "offset": "0x1", "pattern": "90", "patched": "90"}, "exactly one"),
            ({"file": "G.exe", "offset": "0x1"}, "patched bytes or asm"),
            ({"file": "G.exe", "pattern": "90 90", "at": "0x2", "patched": "90"}, "whole number"),
            ({"file": "G.exe", "pattern": "90 90", "at": 5, "patched": "90"}, "outside"),
        )
        for entry, why in bad:
            with self.subTest(why=why), self.assertRaises(ViwoError) as err:
                patchsets.load(self._set("bad", one(0x210, "00", "90"), entry))
            self.assertEqual(err.exception.code, "invalid_request")
            self.assertIn("patch 2 ", err.exception.message)
            self.assertIn(why, err.exception.message)
        bom = self.root / "bom.patch.json"
        bom.write_text(
            "﻿" + json.dumps({"schema": 1, "patches": [one(0x210, "00", "90")]}), encoding="utf-8"
        )
        self.assertEqual(len(patchsets.load(bom)["patches"]), 1)
        long = one(0x210, self._bytes_at(0x210, 4), "90")
        self.assertEqual(patchsets.locate(self.game, long)["status"], "ready")

    def test_d5_d9_d15_d16_d17_stacking_and_re_applying(self) -> None:
        first = self._set("first", one(0x210, self._bytes_at(0x210, 2), "41 42"))
        report = patchsets.apply(self.rt, self.game, first, self.copy)
        self.assertEqual(report["game"], str(self.game))
        diff = (self.copy / MARKER / "first.diff.txt").read_text()
        patchsets.apply(self.rt, self.game, first, self.copy)  # again: every patch `already`
        self.assertEqual((self.copy / MARKER / "first.diff.txt").read_text(), diff)
        own = self.copy / MARKER / "first.aob.patch.json"
        patchsets.apply(self.rt, self.game, own, self.copy)  # its own AOB form, in place
        over = self._set("over", one(0x211, "42", "43"))
        report = patchsets.apply(self.rt, self.game, over, self.copy)
        self.assertTrue(any("bytes set first wrote" in w for w in report["warnings"]), report)
        names = [e["set"] for e in patch_update.applied(self.copy)]
        self.assertEqual(sorted(set(names)), sorted(names))  # no phantom set listed twice
        self.assertNotIn("", names)


if __name__ == "__main__":
    unittest.main()
