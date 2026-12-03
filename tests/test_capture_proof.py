"""What the feature proof of capture and agents found (sqc/proof/features/17-capture-agent.md),
each as the property that now holds:

D4.  What the game writes in its own folder during a capture is said, after a failed capture
     too; the result says whether the folder is unchanged (it claimed a restore nobody does).
D2.  A game that ends before a frame is captured stops the wait at once, and why is said.
D10, D11. An agent that does not fit the game, or a missing executable, is refused before a
     copy is made.
D16. An Unreal launcher is not what the agent run waits on: the game's own binary is.
D8.  A reused copy never hands back the last run's BepInEx interop as this run's.
"""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.helpers import runtime
from viwo.contracts import CancelToken, ViwoError
from viwo.core import capture as cap
from viwo.core.capture import renderdoc
from viwo.core.capture.agents import run_agent
from viwo.core.capture.runtime import RuntimeRequest
from viwo.plugins.unity.agent import BepInExAgent
from viwo.plugins.unreal.agent import Ue4ssAgent

ON = "[startup]\nfeatures = extraction, capture\n[plugins]\nunity = on\nunreal = on\n"


class CaptureProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_d4_a_failed_capture_says_what_the_game_wrote(self) -> None:
        game = self.root / "game"
        game.mkdir()
        exe = game / "G.exe"
        exe.write_bytes(b"MZ")
        rt = runtime(self.root, ON)

        def crashed(*a, **k):
            (game / "config.cfg").write_text("written by the game")  # the game's own write
            raise ViwoError("failed", "the game ended before a frame was captured")

        req = cap.CaptureRequest(game, exe, self.root / "ws", True, 5)
        with (
            mock.patch.object(cap, "check", return_value=[]),
            mock.patch.object(cap, "_prepare", return_value=set()),
            mock.patch.object(cap, "_run", crashed),
            self.assertRaises(ViwoError) as err,
        ):
            cap.capture(rt, req)
        self.assertIn("GAME FOLDER CHANGED", err.exception.message)
        self.assertIn("config.cfg", err.exception.message)
        self.assertIn("ViWo puts nothing back", err.exception.message)

    def test_d2_the_wait_ends_when_the_game_does(self) -> None:
        child = SimpleNamespace(alive=lambda: False)
        stop, ended = CancelToken(), []
        began = time.monotonic()
        renderdoc._watch(child, None, stop, ended)
        self.assertTrue(stop.cancelled)
        self.assertEqual(len(ended), 1)
        self.assertLess(time.monotonic() - began, 2)
        self.assertIn("Direct3D 9", renderdoc.ENDED)

    def test_d10_d11_refused_before_a_copy_is_made(self) -> None:
        game = self.root / "mono"
        (game / "G_Data" / "Managed").mkdir(parents=True)
        (game / "G_Data" / "Managed" / "Assembly-CSharp.dll").write_bytes(b"MZ")
        (game / "G.exe").write_bytes(b"MZ")
        (game / "UnityPlayer.dll").write_bytes(b"MZ")
        bep = self.root / "bep"
        bep.mkdir()
        (bep / "winhttp.dll").write_bytes(b"MZ")
        rt = runtime(self.root, ON + f"[tools]\nbepinex = {bep / 'winhttp.dll'}\n")
        copy = self.root / "copy"
        for exe, code in ((game / "G.exe", "unavailable"), (game / "Gone.exe", "not_found")):
            req = RuntimeRequest(self.root / "ws", game=game, exe=exe, timeout=5, copy=copy)
            with self.subTest(exe=exe.name), self.assertRaises(ViwoError) as err:
                run_agent(rt, req)
            self.assertEqual(err.exception.code, code)
            self.assertFalse(copy.exists())  # nothing copied first

    def test_d16_d8_the_game_binary_runs_and_old_interop_goes(self) -> None:
        copy = self.root / "copy"
        win64 = copy / "Foo" / "Binaries" / "Win64"
        win64.mkdir(parents=True)
        shipping = win64 / "Foo-Win64-Shipping.exe"
        shipping.write_bytes(b"MZ")
        launcher = copy / "Foo.exe"
        launcher.write_bytes(b"MZ")
        self.assertEqual(Ue4ssAgent().launched(copy, launcher), shipping)
        game = self.root / "unity"
        old = game / "BepInEx" / "interop"
        old.mkdir(parents=True)
        (old / "Assembly-CSharp.dll").write_bytes(b"last run")
        tool = self.root / "bep"
        tool.mkdir()
        (tool / "winhttp.dll").write_bytes(b"MZ")
        ctx = SimpleNamespace(os=SimpleNamespace(tools=SimpleNamespace(
            locate=lambda spec: SimpleNamespace(path=str(tool / "winhttp.dll")))))  # fmt: skip
        BepInExAgent().install(game, game / "G.exe", ctx)
        self.assertFalse(old.exists())


if __name__ == "__main__":
    unittest.main()
