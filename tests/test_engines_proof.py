"""What the feature proof of the engine plugins, first half, found
(sqc/proof/features/04-engines-a.md), each as the property that now holds:

1. Godot: the round trip writes member names in any script and an encrypted PCK with its key
   (GDRE Tools); the spare (GodotPckTool) says what it cannot take before it runs.
2. Godot: a key that is no key, a locked PCK and a key that does not open it are each said as
   that, in whole lines; `recover` given for one run turns the export on.
3. Doom: a lump named like a Windows device goes back under its own name; an edited raw lump
   copy goes back; the member a picture fails at is named.
4. Defold: a user key that does not verify, the engine's default used instead, is said.
5. GameMaker: texture pages in GameMaker's QOI form are kept and named, never lost unsaid.
6. An encoder's notes reach the report's warnings; the copy's final count is said.
"""

from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.helpers import runtime
from tests.test_doom import make_picture, make_wad
from tests.test_gamemaker import build_form, png_bytes, raw, txtr
from tests.test_godot import _ctx, _result
from tests.test_wad_pack import CTX, palette
from viwo.contracts import CancelToken, ExtractionRequest
from viwo.contracts import workspace as ws
from viwo.contracts.types import Outcome, OutcomeKind
from viwo.core import roundtrip, roundtrip_encode
from viwo.core.pipeline import export
from viwo.core.pipeline.runner import extract
from viwo.core.roundtrip import repack
from viwo.plugins import defold
from viwo.plugins.doom.pack import WadWriter, members
from viwo.plugins.doom.wad import directory, read
from viwo.plugins.gamemaker import iff
from viwo.plugins.godot import GodotPlugin
from viwo.plugins.godot.pck import BAD_KEY, LOCKED, GdrePckPatch, GdreTools, GodotPckPacker

KEY = "000102030405060708090A0B0C0D0E0F101112131415161718191A1B1C1D1E1F"
REFUSED = "ERROR: Can't load project! (Did you set the correct key?)"


class GodotTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.src = self.root / "edit.bin"
        self.src.write_bytes(b"edited")

    def test_gdre_writes_every_safe_member_any_script_and_the_key(self) -> None:
        container, seen = self.root / "Game.pck", []
        container.write_bytes(b"old")

        def run(argv, **kw):
            seen.append(argv)
            Path(next(a for a in argv if a.startswith("--output="))[9:]).write_bytes(b"new")
            return _result(True)

        names = {"données/été.txt": self.src, "a/b.png": self.src, "../evil.txt": self.src}
        ctx = _ctx(self.root, run)
        ctx.options = {"encryption_key": KEY}
        out = GdrePckPatch().pack(container, names, ctx)
        self.assertEqual((out.kind, out.files), (OutcomeKind.OK, 2))
        self.assertEqual(container.read_bytes(), b"new")  # the patched PCK took its place
        dests = sorted(a.split("=", 2)[2] for a in seen[0] if a.startswith("--patch-file="))
        self.assertEqual(dests, ["res://a/b.png", "res://données/été.txt"])
        self.assertIn(f"--key={KEY}", seen[0])
        ctx.options = {"encryption_key": "xyz"}
        out = GdrePckPatch().pack(container, names, ctx)
        self.assertEqual((out.kind, out.error), (OutcomeKind.FAILED, BAD_KEY))
        self.assertEqual(len(seen), 1)  # a key that is no key never reaches the tool

    def test_the_spare_says_what_it_cannot_take_before_it_runs(self) -> None:
        run = mock.Mock(side_effect=AssertionError("ran"))
        ctx = _ctx(self.root, run)
        out = GodotPckPacker().pack(self.root / "g.pck", {"données/été.txt": self.src}, ctx)
        self.assertIn("ASCII names only: données/été.txt", out.error)
        ctx.options = {"encryption_key": KEY}
        out = GodotPckPacker().pack(self.root / "g.pck", {"a.txt": self.src}, ctx)
        self.assertEqual(out.error, "GodotPckTool writes no encrypted PCK")

    def test_a_locked_pck_a_wrong_key_and_no_key_are_each_said(self) -> None:
        log = f"line one\n{REFUSED}\n   at: load_project (gdre_settings.cpp:742)\n"
        ran = []

        def run(argv, **kw):
            ran.append(argv)
            return _result(False, log)

        for key, said in (("", LOCKED), (KEY, "the key given does not open this PCK")):
            ctx = _ctx(self.root, run)
            ctx.options = {"encryption_key": key}
            out = GdreTools().extract(self.root / "g.pck", self.root / "out", ctx)
            self.assertEqual(out.kind, OutcomeKind.NEEDS_KEY)
            self.assertTrue(out.error.startswith(said), out.error)
            self.assertIn(REFUSED, out.error)  # the tool's lines whole, never cut in the middle
            self.assertNotIn(KEY, out.error)
        ctx = _ctx(self.root, run)
        ctx.options = {"encryption_key": "not-a-key"}
        out = GdreTools().extract(self.root / "g.pck", self.root / "out", ctx)
        self.assertEqual((out.kind, out.error, len(ran)), (OutcomeKind.NEEDS_KEY, BAD_KEY, 2))

    def test_recover_given_for_one_run_turns_the_export_on(self) -> None:
        plugin = GodotPlugin()
        plugin.configure({})
        self.assertEqual(plugin.export_slot(), "")
        self.assertEqual(plugin.export_slot_for({"recover": "on"}), "export.godot")
        self.assertEqual(plugin.export_slot_for({"recover": "false"}), "")
        staging = self.root / "staging"
        ctx = SimpleNamespace(options={"recover": True}, staging=staging)
        rt = SimpleNamespace(
            plugins={"godot": plugin}, bindings={"export.godot": None}, backends={}
        )
        run = SimpleNamespace(
            rt=rt, detections={"godot": None}, ctx=lambda *a: ctx, log=lambda *a: None, cancel=None
        )
        done = (Outcome(OutcomeKind.OK, 3), "gdre-recover")
        with mock.patch.object(export, "run_with_failover", return_value=done) as ran:
            result = export.export_one(run, "godot")
        ran.assert_called_once()
        self.assertEqual((result.exported, result.backend), (3, "gdre-recover"))


class DoomTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.pal = palette(random.Random(4))
        self.game = self.root / "game"
        self.game.mkdir()
        entries = [("PLAYPAL", self.pal), ("P_START", b""), ("PIC1", make_picture())]
        entries += [("P_END", b""), ("CON", b"console text\n"), ("AUX", b"aux text\n")]
        self.wad = make_wad(self.game / "doom.wad", entries, b"IWAD")

    def _lump(self, wad: Path, name: str) -> bytes:
        return read(wad, next(lump for lump in directory(wad)[1] if lump.name == name))

    def test_a_device_named_lump_goes_back_under_its_own_name(self) -> None:
        rt, work = runtime(self.root, "[plugins]\ndoom = on\n"), self.root / "ws"
        extract(
            rt, ExtractionRequest(str(self.game), str(work)), "j", lambda e: None, CancelToken()
        )
        found = {p.name: p for p in work.rglob("*") if p.is_file() and "CON" in p.name.upper()}
        self.assertEqual(len(found), 1, found)  # altered on disk (doc 2.5), on every OS
        (only,) = found.values()
        self.assertFalse(ws.RESERVED.match(only.name), only)
        only.write_bytes(b"EDITED\n")
        report = repack(rt, work, self.root / "copy")
        self.assertTrue(report["verified"], report)
        self.assertEqual(report["skipped"], [])  # not "moved, renamed or trashed"
        self.assertEqual(self._lump(self.root / "copy" / "doom.wad", "CON"), b"EDITED\n")

    def test_a_raw_lump_copy_goes_back_and_a_failing_picture_is_named(self) -> None:
        listed = members(self.wad, self.pal)
        self.assertEqual(listed["lumps/PIC1.lmp"][1], "raw")
        self.assertEqual(listed["lumps/PIC1.lmp"][0], listed["patches/PIC1.png"][0])
        raw_copy = self.root / "PIC1.lmp"
        raw_copy.write_bytes(make_picture()[:-1] + b"\xfe")
        ctx = SimpleNamespace(**vars(CTX), game_root=self.game)
        out = WadWriter().pack(self.wad, {"lumps/PIC1.lmp": raw_copy}, ctx)
        self.assertEqual((out.kind, out.notes), (OutcomeKind.OK, ()))
        self.assertEqual(self._lump(self.wad, "PIC1"), raw_copy.read_bytes())
        from PIL import Image

        self.setUp()  # the WAD as it was: its PIC1 a picture again
        tall = self.root / "tall.png"
        Image.new("RGBA", (2, 300), (255, 0, 0, 255)).save(tall)
        out = WadWriter().pack(self.wad, {"patches/PIC1.png": tall}, ctx)
        self.assertEqual(out.kind, OutcomeKind.FAILED)
        self.assertIn("patches/PIC1.png: pictures taller than 254", out.error)


class OtherEngineTests(unittest.TestCase):
    def test_defold_says_the_default_key_was_used(self) -> None:
        ctx = SimpleNamespace(options={"decryption_key": "NotTheKey"})
        self.assertEqual(defold._fell_back(ctx, defold.DEFAULT_KEY), (defold.UNVERIFIED,))
        self.assertEqual(defold._fell_back(ctx, b"NotTheKey"), ())
        self.assertEqual(defold._fell_back(SimpleNamespace(options={}), defold.DEFAULT_KEY), ())

    def test_gamemaker_qoi_pages_are_kept_and_named(self) -> None:
        qoi = b"fioq" + bytes([4, 0, 4, 0, 8, 0, 0, 0]) + b"\x01" * 8
        blob = build_form([("GEN8", raw(b"\0" * 40)), ("TXTR", txtr([qoi]))])
        ranges, _, notes = iff.surface(blob)
        self.assertIn("chunks/TXTR.bin", ranges)  # no PNG page: the chunk, whole
        self.assertTrue(any("1 texture page(s) in GameMaker's QOI form" in n for n in notes))
        mixed = build_form([("GEN8", raw(b"\0" * 40)), ("TXTR", txtr([png_bytes(), qoi]))])
        ranges, _, notes = iff.surface(mixed)
        self.assertIn("textures/0000.png", ranges)
        self.assertNotIn("chunks/TXTR.bin", ranges)  # members never overlap
        self.assertTrue(any("not written out" in n for n in notes), notes)

    def test_encoder_notes_reach_the_warnings_and_the_copy_count_is_final(self) -> None:
        way = SimpleNamespace(derived="a.png", source=Path("a"), slot="decode.x", backend="b")
        out = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(out, ignore_errors=True))

        def encode(edited, source, target, ctx):
            target.write_bytes(b"x")
            return Outcome(OutcomeKind.OK, 1, notes=("1 painted pixel(s) outside the frames",))

        backend = SimpleNamespace(owner="genie", encode=encode)
        item = SimpleNamespace(container="g.drs", ways={"m": way}, members={"m": out / "in"})
        rt = SimpleNamespace(backends={"b": backend})
        said = []
        with mock.patch.object(roundtrip_encode, "owned", lambda ctx, *a: ctx):
            failed = roundtrip_encode.encode_all(
                rt, [item], out, SimpleNamespace(log=lambda *a, **k: None), {}, said
            )
        self.assertEqual((failed, said), ([], ["a.png: 1 painted pixel(s) outside the frames"]))
        game, copy, told = out / "game", out / "copy", []
        game.mkdir()
        for n in range(3):
            (game / f"{n}.bin").write_bytes(b"1")
        roundtrip._copy_tree(game, copy, told.append)
        self.assertEqual(told[-1], "Copied game files: 3")


if __name__ == "__main__":
    unittest.main()
