"""What the feature proof of unpacking, carving and decoding found
(sqc/proof/features/07-unpack-carve-decode.md), each as the property that now holds:

D1. An archive holding a file `x` and a member `x/y.txt` (or `Data` and `data/y.txt`) comes
    out whole: the folder takes a free name, recorded for the round trip.
D2. 7-Zip and unrar rename what they would overwrite, and a member not written under its own
    name is said.
D3. A member named like ViWo's own names record is kept under another name: it never becomes
    the record.
D7. A zip with a damaged member gives the others, the damaged one said.
D14, D15. A file a decoder exists for but this run does not decode is said, with why.
D4, D5, D6, D8, D9. The forced unpack keeps its notes; a decode slot, `--backend spare` alone
    and a file as `--out` are refused as that; a note is not printed as FAILED.
"""

from __future__ import annotations

import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

from tests.helpers import runtime
from viwo import cli_format
from viwo.backends.archives import SevenZipCli, ZipBackend
from viwo.cli_check import unpack_forced
from viwo.cli_extra import empty_out
from viwo.contracts import ViwoError
from viwo.contracts import workspace as ws
from viwo.core import decode_said

HOME = Path(__file__).resolve().parents[1]
SEVEN = HOME / "third_party" / "sevenzip" / "Files" / "7-Zip" / "7z.exe"
CTX = SimpleNamespace(cancel=SimpleNamespace(cancelled=False), options={})


def files(folder: Path) -> dict[str, bytes]:
    return {
        p.relative_to(folder).as_posix(): p.read_bytes()
        for p in folder.rglob("*")
        if p.is_file() and p.name != ws.NAMES_FILE
    }


class UnpackProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_d1_a_file_and_a_folder_of_one_name_both_come_out(self) -> None:
        archive = self.root / "clash.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("x", b"file x")
            zf.writestr("x/y.txt", b"under x")
            zf.writestr("Data", b"file Data")
            zf.writestr("data/z.txt", b"under data")
        out = ZipBackend().extract(archive, self.root / "o", CTX)
        self.assertTrue(out.ok, out.error)
        got = files(self.root / "o")
        self.assertEqual(sorted(got.values()), [b"file Data", b"file x", b"under data", b"under x"])
        record = ws.renamed(self.root / "o")
        self.assertEqual(sorted(record.values()), ["data/z.txt", "x/y.txt"])  # back as they were

    def test_d7_a_damaged_member_is_skipped_and_said(self) -> None:
        archive = self.root / "bad.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as zf:
            zf.writestr("a.txt", b"A" * 100)
            zf.writestr("b.txt", b"B" * 100)
        data = bytearray(archive.read_bytes())
        at = data.find(b"B" * 100)
        data[at] = ord("C")  # its CRC no longer matches
        archive.write_bytes(bytes(data))
        out = ZipBackend().extract(archive, self.root / "o", CTX)
        self.assertTrue(out.ok, out.error)
        self.assertEqual(files(self.root / "o"), {"a.txt": b"A" * 100})
        self.assertTrue(any("1 damaged member(s) skipped, e.g. b.txt" in n for n in out.notes))

    @unittest.skipUnless(SEVEN.is_file(), "the pinned 7-Zip (third_party/sevenzip)")
    def test_d2_d3_seven_zip_renames_and_says_and_plants_nothing(self) -> None:
        src = self.root / "src"
        (src / "sub").mkdir(parents=True)
        (src / "sub" / ws.NAMES_FILE).write_text('{"a.png": "../../evil.png"}')
        (src / "ok.txt").write_bytes(b"ok")
        archive = self.root / "a.7z"
        subprocess.run(
            [str(SEVEN), "a", "-bso0", "-bsp0", str(archive), "ok.txt", "sub"], cwd=src, check=True
        )
        rt = runtime(self.root, f"[tools]\nsevenzip = {SEVEN}\n")
        tool = rt.os.tools.locate(SevenZipCli.spec)
        ctx = SimpleNamespace(os=rt.os, cancel=None, options={})
        out = SevenZipCli().extract(archive, self.root / "o", ctx)
        self.assertTrue(out.ok, out.error)
        self.assertFalse((self.root / "o" / "sub" / ws.NAMES_FILE).exists())  # never the record
        self.assertTrue(any("ViWo's own" in note for note in out.notes), out.notes)
        listed = SevenZipCli().listing(tool, archive, ctx)
        self.assertEqual(sorted(listed), sorted(["ok.txt", f"sub\\{ws.NAMES_FILE}"]))

    def test_d4_d5_d6_d8_d9_the_forced_unpack_and_its_words(self) -> None:
        rt = runtime(self.root)
        archive = self.root / "a.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("con.txt", b"device name")
        report = unpack_forced(rt, archive, self.root / "o", {}, None, ("unarchive.zip", "main"))
        self.assertTrue(any("altered" in f for f in report["failures"]), report)  # D4: kept
        for choice, why in (
            (("decode.image", ""), "no unarchive slot"),
            (("", "spare"), "needs --slot"),
        ):
            with self.subTest(choice=choice), self.assertRaises(ViwoError) as err:
                unpack_forced(rt, archive, self.root / "o2", {}, None, choice)
            self.assertIn(why, err.exception.message)
        a_file = self.root / "out.txt"
        a_file.write_text("x")
        with self.assertRaises(ViwoError) as err:
            empty_out(a_file)
        self.assertEqual(err.exception.code, "invalid_request")
        text = cli_format.unpack(
            {**report, "failures": ["a.zip: 1 name altered", "b.zip: failed: x"]}
        )
        self.assertIn("Note    : a.zip: 1 name altered", text)
        self.assertIn("FAILED  : b.zip: failed: x", text)

    def test_d14_d15_a_file_no_decoder_here_takes_is_said(self) -> None:
        rt = runtime(self.root)
        slot = next(s for s, d in rt.slots.items() if d.family == "decode" and d.owner == "core")
        suffix = rt.slots[slot].suffixes[0]
        unbound = {slot: SimpleNamespace(bound=False, reasons=("the tool is missing",))}
        run = SimpleNamespace(rt=SimpleNamespace(slots=rt.slots, bindings=unbound), chosen=())
        said = decode_said.unserved(run, {}, {})
        self.assertIn("has no backend here (the tool is missing)", said[suffix])
        logs, collected = [], SimpleNamespace(provenance=[{"path": f"x/a{suffix}"}], warnings=[])
        run.log = lambda message, *a: logs.append(message)
        decode_said.said(run, collected, said)
        self.assertEqual(len(collected.warnings), 1)
        self.assertIn(f"1 file(s) not decoded: {slot}", collected.warnings[0])


if __name__ == "__main__":
    unittest.main()
