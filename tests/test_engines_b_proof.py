"""What the feature proof of the engine plugins, second half, found besides the hostile RPA
(sqc/proof/features/05-engines-b.md; that one is tests/test_rpa_hostile.py), each as the
property that now holds:

D2. A loose file whose name only Windows refuses goes back under its own name, or says why it
    did not; a name that leads out of the copy says that.
D3. A user's AES key is verified on the pak index before it is used, as a found one is (D18).
D4. An edited file of a one-way decoder (`.mdl` to `.glb`) says it is one way, not "moved".
D5. An option a plugin reads at startup only, given for one run, is said, not dropped.
D6. Every note of an exporter is said, not the first one alone.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests.helpers import runtime
from tests.test_roundtrip_encode import decoded, workspace
from tests.test_unreal import KEY, make_pak
from viwo.contracts.types import Outcome, OutcomeKind
from viwo.core import roundtrip
from viwo.core.pipeline import export, runner
from viwo.core.roundtrip import repack
from viwo.core.roundtrip_plan import PlanItem
from viwo.plugins.quickbms import QuickBmsPlugin
from viwo.plugins.unreal.keys import resolve_key


class EnginesSecondHalfTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_d2_a_loose_file_goes_back_under_its_name_or_says_why(self) -> None:
        src = self.root / "edited.txt"
        src.write_bytes(b"edited")
        copy = self.root / "copy"
        copy.mkdir()
        item = PlanItem("", "override")
        item.members.update({"game/bad/con.txt": src, "game/ok.txt": src, "../out.txt": src})
        result = roundtrip._override(item, copy)
        self.assertNotIn("game/ok.txt", result["failed"])
        self.assertIn("../out.txt: its name leads out of the copy", result["error"])
        if "game/bad/con.txt" in result["failed"]:  # an OS that refuses the name: said
            self.assertIn("game/bad/con.txt:", result["error"])
        else:
            self.assertEqual((copy / "game" / "bad" / "con.txt").read_bytes(), b"edited")
        self.assertFalse((self.root / "out.txt").exists())

    def test_d3_a_users_key_is_verified_before_it_is_used(self) -> None:
        pak = make_pak(self.root / "g.pak", KEY)
        ctx = SimpleNamespace(game_root=self.root, log=lambda *a, **k: None)
        ctx.options = {"aes_key": (bytes(32)).hex()}
        key, problem = resolve_key(pak, ctx)
        self.assertEqual(key, "")
        self.assertIn("aes_key does not open the index of g.pak", problem)
        ctx.options = {"aes_key": KEY.hex()}
        self.assertEqual(resolve_key(pak, ctx), (KEY.hex(), ""))

    def test_d4_a_one_way_decoders_edit_says_one_way(self) -> None:
        rt, game = runtime(self.root, "[plugins]\nsource = on\n"), self.root / "g"
        game.mkdir()
        member = {"kind": "member", "container": "models.vpk", "member": "prop.mdl"}
        files = {
            "mdl/prop.mdl": (b"IDST", member),
            "glb/prop.glb": (b"glTF", decoded("mdl/prop.mdl", "prop.glb", "mdl-builtin")),
            "glb/b.glb": (b"glTF", decoded("decode.mdl", "b.glb", "mdl-builtin")),
        }
        work = workspace(self.root, game, files)
        for rel in ("glb/prop.glb", "glb/b.glb"):
            (work / rel).write_bytes(b"edited")
        report = repack(rt, work, None, apply=False)
        why = dict(s.split(": ", 1) for s in report["skipped"])
        for rel in ("glb/prop.glb", "glb/b.glb"):
            self.assertIn("decode.mdl is one way", why[rel])
            self.assertNotIn("no longer in the workspace", why[rel])

    def test_d5_a_startup_only_option_given_for_one_run_is_said(self) -> None:
        said = []
        plugin = QuickBmsPlugin()
        run = SimpleNamespace(
            request=SimpleNamespace(plugin_options={"quickbms": {"scripts": "C:/mine"}}),
            rt=SimpleNamespace(plugins={"quickbms": plugin}),
            log=lambda message, *a: said.append(message),
        )
        runner._options_said(run)
        self.assertEqual(len(said), 1, said)
        self.assertIn("quickbms.scripts is read at startup only", said[0])
        self.assertIn("[options.quickbms]", said[0])

    def test_d6_every_note_of_an_exporter_is_said(self) -> None:
        notes = tuple(f"asset {n} failed" for n in range(5))
        lines = export._said(Outcome(OutcomeKind.OK, 3, notes=notes), "export.unity", "uas")
        self.assertEqual(lines, [f"export.unity: uas: {note}" for note in notes])
        many = tuple(str(n) for n in range(export.NOTES + 7))
        lines = export._said(Outcome(OutcomeKind.OK, 3, notes=many), "export.unity", "uas")
        self.assertEqual(lines[-1], "export.unity: uas: 7 more note(s)")


if __name__ == "__main__":
    unittest.main()
