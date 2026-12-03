"""What the feature proofs of 2026-12-03 found in detection, the global flags and the
extraction pipeline (sqc/proof/features/01, 03), each as the property that now holds:

1. The guard knows the game's folder however a path spells it (an extended `\\\\?\\` path, a
   share of this machine): a workspace in the game was accepted under such a spelling.
2. Detection reads a folder level by level, so what marks an engine near the top is seen
   whatever lies beside it, and a reading cut short is said by the CLI and the API.
3. `viwo serve` boots with the command line's global flags, at start and after a reload; an
   `--ini` that is not a file is refused by name.
4. An option's value is taken as its plugin declares it (`false` is off), a value that is not
   one is refused, an option nobody has is named; `--plugin`, `--mixed`, `--policy` and
   `--exts` say what does not fit.
5. Files outside the folders the chosen plugin collects from are counted and said; a refused
   run leaves no folder, marker or lock behind.
"""

from __future__ import annotations

import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.helpers import make_zip, runtime, write_ini
from tests.test_cli import run
from viwo import cli_request
from viwo.api import app as app_module
from viwo.cli import EXIT
from viwo.contracts import CancelToken, ExtractionRequest, ViwoError
from viwo.contracts.pipeline import ExtractionMode
from viwo.core.context import typed
from viwo.core.pipeline.guard import guarded
from viwo.core.pipeline.probe import FolderProbe
from viwo.core.pipeline.runner import extract
from viwo.core.wiring.boot import boot


def spellings(path: Path) -> list[Path]:
    """The same folder, spelled the ways Windows allows (elsewhere: the path itself)."""
    if sys.platform != "win32":
        return [path]
    full = str(path.resolve())
    share = f"\\\\localhost\\{full[0]}$\\{full[3:]}"
    return [path, Path("\\\\?\\" + full), Path(share), Path(full.upper()), Path(full + "\\.")]


class GuardSpellingTests(unittest.TestCase):
    def test_the_game_is_known_however_a_path_spells_it(self) -> None:
        rng = random.Random(7)
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "lib" / "Game"
            (game / "data").mkdir(parents=True)
            away = Path(tmp) / "elsewhere"
            away.mkdir()
            for _ in range(40):
                as_game = rng.choice(spellings(game))
                inner = rng.choice(["", "data", "new", "new/out"])
                base = rng.choice(spellings(game))
                target = Path(str(base) + ("\\" + inner.replace("/", "\\") if inner else ""))
                with self.subTest(game=str(as_game), target=str(target)):
                    with self.assertRaises(ViwoError) as err:
                        guarded(as_game, target)
                    self.assertEqual(err.exception.code, "refused")
                    self.assertIn("game folder", err.exception.message)
                holder = rng.choice(spellings(game.parent))
                with self.subTest(holder=str(holder)), self.assertRaises(ViwoError):
                    guarded(as_game, holder)  # a workspace that holds the game
                free = rng.choice(spellings(away)) / "ws"
                self.assertEqual(guarded(as_game, free), free)
            self.assertEqual(sorted(p.name for p in game.iterdir()), ["data"])


class ProbeTests(unittest.TestCase):
    def test_a_folder_is_read_level_by_level_and_a_cut_is_said(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "g"
            for i in range(30):  # a deep, wide folder sorted before the one that marks the engine
                (game / "aa" / f"d{i}").mkdir(parents=True)
                (game / "aa" / f"d{i}" / "f.bin").write_bytes(b"x")
            (game / "zz").mkdir()
            (game / "zz" / "DOOM.WAD").write_bytes(b"IWAD" + bytes(8))
            probe = FolderProbe(game, limit=20)  # 5 entries of a folder at most
            self.assertTrue(probe.truncated)
            self.assertTrue(probe.has_name("doom.wad"))  # `aa` did not take the reading from `zz`
            self.assertLessEqual(sum(1 for low, _, _ in probe._rel if low.startswith("aa/d")), 10)
            whole = FolderProbe(game)
            self.assertFalse(whole.truncated)
            self.assertEqual(len(whole._rel), 2 + 30 + 1 + 30)
            self.assertFalse(FolderProbe(game, limit=120).truncated)  # all read: nothing to say
            self.assertTrue(FolderProbe(game, limit=63).truncated)  # 30 folders, 15 a folder
            rt = runtime(Path(tmp), "[plugins]\ngeneric = on\ndoom = on\n")
            with mock.patch("viwo.cli.FolderProbe", lambda path: FolderProbe(path, limit=20)):
                code, out, err = run(["--ini", str(Path(tmp) / "test.ini"), "detect", str(game)])
            self.assertEqual(code, 0, err)
            self.assertIn("more entries than detection reads (20,", err + out)
            self.assertTrue(rt.plugins)

    def test_a_linked_folder_is_not_entered_and_an_unreadable_one_holds_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "g"
            (game / "real").mkdir(parents=True)
            (game / "real" / "a.txt").write_text("a")
            with mock.patch("viwo.core.pipeline.probe.ws.link_like", lambda p: p.endswith("real")):
                self.assertEqual(FolderProbe(game)._rel, [])
            with mock.patch("viwo.core.pipeline.probe.os.scandir", side_effect=PermissionError):
                self.assertEqual(FolderProbe(game)._rel, [])


class ServeAndIniTests(unittest.TestCase):
    def test_the_server_boots_with_the_command_lines_flags_and_keeps_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ini = write_ini(Path(tmp), "[plugins]\ngeneric = on\ndoom = on\n")
            calls = []

            def again():
                calls.append(1)
                return boot(ini, overrides=({"doom": False}, {}), features=("extraction",))

            self.addCleanup(app_module.reset_app)
            app_module.reset_app()
            app = app_module.get_app(ini, again)
            self.assertNotIn("doom", app.rt.plugins)
            self.assertEqual(app.rt.config.features, ("extraction",))
            app.reload()  # after an install: the flags hold
            self.assertEqual((len(calls), "doom" in app.rt.plugins), (2, False))
            plain = app_module.App(boot(ini), ini)
            plain.reload()
            self.assertIn("doom", plain.rt.plugins)

    def test_an_ini_that_is_not_a_file_is_refused_by_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for bad in (Path(tmp) / "nope.ini", Path(tmp)):
                with self.subTest(bad=bad), self.assertRaises(ViwoError) as err:
                    boot(bad)
                self.assertEqual(err.exception.code, "invalid_request")
                self.assertIn(str(bad), err.exception.message)
            code, _, err = run(["--ini", str(Path(tmp) / "nope.ini"), "info"])
            self.assertEqual(code, EXIT["invalid_request"], err)
            self.assertNotIn("Traceback", err)
            code, _, err = run(["--ini", str(Path(tmp) / "nope.ini"), "serve", "--no-browser"])
            self.assertEqual(code, EXIT["invalid_request"], err)  # said, never a traceback
            self.assertIn("startup ini not found", err)


class OptionTests(unittest.TestCase):
    def test_a_value_is_what_its_plugin_declares(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt = runtime(Path(tmp), "[plugins]\ngeneric = on\ndoom = on\n")
            off = [(text, False) for text in ("false", "0", "off", "NO")]
            on = [(text, True) for text in ("true", "1", "on", " Yes ")]
            for text, want in off + on:
                self.assertIs(typed(rt, "doom", {"raw_lumps": text})["raw_lumps"], want, text)
            self.assertIs(typed(rt, "doom", {"raw_lumps": True})["raw_lumps"], True)
            self.assertEqual(typed(rt, "doom", {"raw_lumps": ""}), {"raw_lumps": ""})  # unset
            self.assertEqual(typed(rt, "doom", {"other": "false"}), {"other": "false"})
            self.assertEqual(typed(rt, "nosuch", {"x": "false"}), {"x": "false"})
            with self.assertRaises(ViwoError) as err:
                typed(rt, "doom", {"raw_lumps": "maybe"})
            self.assertIn("doom.raw_lumps is on or off, not 'maybe'", err.exception.message)

    def test_the_flags_say_what_does_not_fit(self) -> None:
        def args(**given):
            base = dict.fromkeys(("plugin", "mixed", "policy", "exts"))
            base |= {"option": [], "game": "g", "workspace": "w"}
            base |= {"on_existing": "new", "carve": "unknown"}
            return SimpleNamespace(**{**base, **given})

        ok = cli_request.request(args(plugin="DOOM", exts="png, .OGG,,"))
        self.assertEqual((ok.mode, ok.plugins), (ExtractionMode.SINGLE, ("doom",)))
        self.assertEqual(ok.selected_exts, frozenset({".png", ".ogg"}))
        mixed = cli_request.request(args(mixed="unity,, Godot ", policy="detected"))
        self.assertEqual((mixed.mode, mixed.plugins), (ExtractionMode.MIXED, ("unity", "godot")))
        self.assertEqual(cli_request.request(args(mixed="", policy="all")).plugins, ())
        for bad in (args(plugin="a", mixed="b"), args(mixed=""), args(mixed=" , "),
                    args(policy="all"), args(option=["garbage"]), args(option=["doom=1"]),
                    args(option=[".k=1"]), args(option=["doom.=1"])):  # fmt: skip
            with self.subTest(bad=vars(bad)), self.assertRaises(ViwoError) as err:
                cli_request.request(bad)
            self.assertEqual(err.exception.code, "invalid_request")
            self.assertTrue(err.exception.message)
        self.assertEqual(
            cli_request.options(["Doom.raw_lumps=a=b"]), {"doom": {"raw_lumps": "a=b"}}
        )


class RunTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.rt = runtime(self.root, "[plugins]\ngeneric = on\nrenpy = on\ndoom = on\n")

    def _extract(self, game: Path, ws: Path, **more):
        said = []
        request = ExtractionRequest(str(game), str(ws), **more)
        return extract(self.rt, request, "j", said.append, CancelToken()), said

    def test_files_outside_the_plugins_folder_are_counted_and_said(self) -> None:
        game = self.root / "vn"
        (game / "game").mkdir(parents=True)
        (game / "renpy").mkdir()
        make_zip(game / "game" / "x.zip", {"a.txt": b"a"})
        (game / "game" / "script.rpy").write_text("label start:\n")
        (game / "MyVN.exe").write_bytes(b"MZ")
        (game / "renpy" / "__init__.py").write_text("")
        result, said = self._extract(game, self.root / "ws")
        self.assertEqual(result.runs[0].plugin_id, "renpy")
        lines = [e.message for e in said if e.level == "warn" and "not collected" in e.message]
        self.assertEqual(len(lines), 1, [e.message for e in said])
        self.assertIn("2 game file(s) outside game are not collected", lines[0])
        self.assertIn("MyVN.exe", lines[0])
        both, said = self._extract(game, self.root / "ws2", mode=ExtractionMode.MIXED,
                                   plugins=("renpy", "generic"))  # fmt: skip
        self.assertFalse([e for e in said if "not collected" in e.message])
        self.assertTrue((self.root / "ws2" / "exe" / "MyVN.exe").is_file())

    def test_an_option_nobody_has_is_named_and_a_refused_run_leaves_nothing(self) -> None:
        game = self.root / "g"
        game.mkdir()
        (game / "a.txt").write_text("a")
        options = {"nosuch": {"key": "1"}, "doom": {"nosuch": "1", "raw_lumps": "off"}}
        _, said = self._extract(game, self.root / "ws", plugin_options=options)
        warned = [e.message for e in said if e.level == "warn" and e.message.startswith("option")]
        self.assertEqual(len(warned), 2, warned)
        self.assertIn("no plugin 'nosuch' is loaded", warned[1] + warned[0])
        self.assertIn("doom has no such option (it has: raw_lumps)", warned[0] + warned[1])
        fresh = self.root / "fresh"
        with self.assertRaises(ViwoError) as err:
            self._extract(game, fresh, mode=ExtractionMode.SINGLE, plugins=("nosuch",))
        self.assertEqual(err.exception.code, "invalid_request")
        self.assertFalse(fresh.exists())  # no folder, no marker
        mine = self.root / "mine"
        mine.mkdir()
        (mine / "keep.txt").write_text("x")
        made = []
        with mock.patch("viwo.core.pipeline.runner.workspace_lock", side_effect=made.append):
            with self.assertRaises(ViwoError) as err:
                self._extract(game, mine)
        self.assertEqual((err.exception.code, made), ("refused", []))  # refused before any lock
        self.assertEqual(os.listdir(mine), ["keep.txt"])

    def test_the_api_takes_no_relative_game_path(self) -> None:
        with self.assertRaises(ViwoError) as err:
            app_module.request_from_payload({"gamePath": "docs\\contract"}, str(self.root))
        self.assertIn("gamePath must be an absolute path: docs\\contract", err.exception.message)
        ok = app_module.request_from_payload({"gamePath": str(self.root)}, str(self.root))
        self.assertEqual(ok.game_path, str(self.root))


if __name__ == "__main__":
    unittest.main()
