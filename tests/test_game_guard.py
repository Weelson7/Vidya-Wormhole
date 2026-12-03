"""L3: the game folder is read-only, structurally (doc 3.1 PREPARE, doc 18 COPY), and that is
the guard's whole reach (owner, 2026-12-03: README "Philosophy" 3 and 6).

Properties, over random game layouts and random markers on the game folder (a patched copy
copied over the install carries `.viwo-patched/`, a stray `.viwo-workspace` may be there too):

1. `guard.guarded(game, folder)` refuses exactly the folders that are the game, lie inside it
   or hold it; ViWo's temp folder may hold it. No marker on either folder changes the answer.
2. Nothing else is refused for what it may be: with or without a game, a folder in a Steam
   library, in an Epic or GOG install, in a patched copy, in a game an earlier run was given,
   or holding files of the user's own, is handed back. ViWo keeps no list of games.
3. Every CLI command that takes a game and a folder it writes (workspace, --out, --copy), run
   with that folder = the game, a folder inside it (new or existing) or the folder holding it,
   exits `refused` (3), says why, and leaves the game's tree byte-identical, its folders too.
4. The same commands run for one game into a folder beside or inside ANOTHER game are not
   refused; a cleanup plan reads any folder, and only moving its files needs a ViWo workspace.
"""

from __future__ import annotations

import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import homes, make_zip, runtime
from tests.test_cli import run
from viwo import cli
from viwo.cli import EXIT
from viwo.contracts import ViwoError
from viwo.contracts import workspace as ws
from viwo.core.pipeline.guard import PATCHED, guarded

INI = "[startup]\nfeatures = extraction, capture, analysis\n[plugins]\ngeneric = on\n"


def _state(folder: Path) -> dict[str, str]:
    """Every entry under folder: a file's bytes, or "dir" (a created empty folder shows too)."""
    return {
        p.relative_to(folder).as_posix(): p.read_bytes().hex() if p.is_file() else "dir"
        for p in folder.rglob("*")
    }


def _game(root: Path, rng: random.Random, marks: set[str]) -> Path:
    game = root / "lib" / "Game"
    body = bytearray(b"MZ" + rng.randbytes(254))
    for i in range(rng.randint(1, 6)):
        part = game / rng.choice(["data", "bin", "data/sub"]) / f"f{i}.bin"
        part.parent.mkdir(parents=True, exist_ok=True)
        part.write_bytes(rng.randbytes(rng.randint(0, 200)))
    (game / "Game.exe").write_bytes(bytes(body))
    if "patched" in marks:
        (game / PATCHED).mkdir()
        (game / PATCHED / "report.json").write_text("{}")
    if "workspace" in marks:
        (game / ws.MARKER).write_text("")
    return game


def _inputs(root: Path, game: Path) -> dict[str, Path]:
    """What the commands read besides the game: a fitting patch set, a mod, a run record."""
    body = (game / "Game.exe").read_bytes()
    patch = {"file": "Game.exe", "offset": "0x2", "original": f"{body[2]:02x}"}
    patch["patched"] = f"{(body[2] + 1) % 256:02x}"
    sets = root / "in" / "p.patch.json"
    sets.parent.mkdir(parents=True, exist_ok=True)
    sets.write_text(json.dumps({"schema": 1, "patches": [patch]}))
    mod = make_zip(root / "in" / "m.zip", {"viwo-mod.json": b'{"name": "m", "files": []}'})
    work = root / "in" / "ws"
    (work / ws.RUNS_DIR).mkdir(parents=True)
    (work / ws.MARKER).write_text("")
    record = work / ws.RUNS_DIR / "job.json"
    request = {"game_path": str(game), "mode": "auto"}
    record.write_text(json.dumps({"finished": "1", "request": request}))
    script = root / "in" / "hook.js"
    script.write_text("console.log('x');")
    return {"set": sets, "mod": mod, "ws": work, "record": record, "script": script}


def _with_game(game: Path, given: dict[str, Path], ok: Path) -> dict[str, list[str]]:
    """command -> argv with {P} where the folder under test goes."""
    g, exe = str(game), str(game / "Game.exe")
    return {
        "extract": ["extract", g, "--workspace", "{P}", "--on-existing", "new"],
        "replay": ["replay", str(given["record"]), "--workspace", "{P}", "--on-existing", "new"],
        "capture": ["capture", g, "--exe", exe, "--workspace", "{P}", "--confirm"],
        "attach": ["attach", g, "--target", "game-exe", "--workspace", "{P}", "--confirm"],
        "analyze": ["analyze", g, "--target", "game-exe", "--workspace", "{P}"],
        "analyze --open": ["analyze", g, "--target", "game-exe", "--workspace", "{P}", "--open"],
        "agent": ["agent", g, "--exe", exe, "--workspace", "{P}"],
        "agent --copy": ["agent", g, "--exe", exe, "--workspace", str(ok), "--copy", "{P}"],
        "patch": ["patch", g, str(given["set"]), "--out", "{P}"],
        "mod apply": ["mod", "apply", g, str(given["mod"]), "--copy", "{P}"],
        "repack": ["repack", str(given["ws"]), "--out", "{P}"],
    }


def _without_game(given: dict[str, Path]) -> dict[str, list[str]]:
    pid = ["--pid", "4242", "--workspace", "{P}"]
    analyses = [str(given["ws"] / ".analysis" / "a" / k) for k in ("old", "new")]
    return {
        "dump": ["dump", *pid],
        "trace": ["trace", *pid],
        "hook": ["hook", *pid, "--script", str(given["script"])],
        "profile": ["profile", *pid],
        "record": ["record", "--workspace", "{P}"],
        "sanitize": ["sanitize", "{P}"],
        "sanitize --apply": ["sanitize", "{P}", "--apply"],
        "unpack --out": ["unpack", str(given["mod"]), "--out", "{P}"],
        "diff --out": ["diff", *analyses, "--out", "{P}"],
    }


class GuardPropertyTests(unittest.TestCase):
    def test_refused_exactly_when_the_folder_is_in_holds_or_is_the_game(self) -> None:
        rng = random.Random(41)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(30):
                parts = [f"d{rng.randrange(3)}" for _ in range(rng.randint(1, 4))]
                game = root / f"r{i}" / Path(*parts)
                game.mkdir(parents=True)
                for mark in rng.sample([PATCHED, ws.MARKER], rng.randint(0, 2)):
                    (game / mark).mkdir()  # a marker never switches the guard off
                up = rng.randint(0, len(parts))
                above = game.parents[up - 1] if up else game
                down = Path(*(f"s{rng.randrange(2)}" for _ in range(rng.randint(0, 2))))
                aside = root / f"r{i}" / "elsewhere" / down
                folder = rng.choice([above, game / down, aside])
                f, g = folder.resolve(), game.resolve()
                bad = f == g or g in f.parents or f in g.parents  # is, is inside, holds
                with self.subTest(game=game, folder=folder):
                    if bad:
                        with self.assertRaises(ViwoError) as err:
                            guarded(game, folder, "patched copy", temp=root)
                        self.assertEqual(err.exception.code, "refused")
                        self.assertIn("game folder", err.exception.message)
                        self.assertTrue(err.exception.hint)
                    else:
                        self.assertEqual(guarded(game, folder, temp=root), folder)

    def test_no_place_is_refused_for_what_it_may_be(self) -> None:
        rng = random.Random(43)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            game = root / "own" / "Game"
            game.mkdir(parents=True)
            places = {
                "a Steam game": root / "SteamLibrary" / "steamapps" / "common" / "Portal",
                "a Steam library": root / "SteamLibrary" / "steamapps" / "workshop",
                "an Epic install": root / "epic" / "Game",
                "a GOG install": root / "gog" / "Game",
                "a patched copy": root / "copy",
                "an earlier game": root / "lib" / "Earlier",
                "the user's files": root / "mine",
            }
            for at in places.values():
                (at / "data").mkdir(parents=True)
                (at / "data" / "file.bin").write_bytes(b"x")
            manifest = '"AppState"\n{\n\t"installdir"\t\t"Portal"\n}\n'
            (root / "SteamLibrary" / "steamapps" / "appmanifest_400.acf").write_text(manifest)
            (places["an Epic install"] / ".egstore").mkdir()
            (places["a GOG install"] / "goggame-1207.info").write_text("{}")
            (places["a patched copy"] / PATCHED).mkdir()
            guarded(places["an earlier game"], root / "elsewhere")  # a run was given it
            for _ in range(80):
                what = rng.choice(sorted(places))
                down = Path(*(f"n{rng.randrange(2)}" for _ in range(rng.randint(0, 2))))
                folder = places[what] / rng.choice(["", "data"]) / down
                label = rng.choice(["workspace", "patched copy", "output folder"])
                with self.subTest(what=what, folder=folder):
                    self.assertEqual(guarded(game, folder, label, temp=root), folder)
                    self.assertEqual(guarded(None, folder, label), folder)
            self.assertFalse(list(root.rglob("games.json")))  # no list of games is kept


def _entries(folder: Path) -> list[Path]:
    return list(folder.iterdir()) if folder.is_dir() else []


class CommandMatrixTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        env = mock.patch.dict(os.environ, homes(self.tmp.name))
        env.start()
        self.addCleanup(env.stop)
        (self.root / "rt").mkdir()
        self.rt = runtime(self.root / "rt", INI)
        boot = mock.patch.object(cli, "boot_for_cli", return_value=self.rt)
        boot.start()
        self.addCleanup(boot.stop)
        self.ini = str(self.root / "rt" / "test.ini")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _refused(self, name: str, argv: list[str], folder: Path, lib: Path) -> None:
        before = _state(lib)
        line = ["--quiet", "--ini", self.ini, *(str(folder) if a == "{P}" else a for a in argv)]
        code, _, err = run(line)
        with self.subTest(command=name, folder=folder):
            self.assertEqual(code, EXIT["refused"], err)
            self.assertIn("viwo: refused:", err)
            self.assertIn("game", err)  # the reason names the game (or a folder that may be one)
            self.assertNotIn("Traceback", err)
            self.assertEqual(_state(lib), before)  # byte-identical, no folder created

    def test_every_command_with_a_game_refuses_its_folder_in_on_or_around_it(self) -> None:
        rng = random.Random(47)
        for i in range(2):
            marks = set(rng.sample(["patched", "workspace"], rng.randint(0, 2)))
            root = self.root / f"case{i}"
            game = _game(root, rng, marks)
            given = _inputs(root, game)
            folders = [game, game / "data", game / "new" / "out", game.parent]
            for name, argv in _with_game(game, given, root / "fine").items():
                for folder in folders:
                    self._refused(name, argv, folder, game.parent)

    def test_a_run_for_one_game_writes_beside_and_inside_another(self) -> None:
        """What the removed checks refused: a workspace in a game an earlier run was given, a
        patched copy beside the games of a Steam library whose manifest names the game."""
        rng = random.Random(53)
        root = self.root / "two"
        other = _game(root / "a", rng, set())
        steam = root / "SteamLibrary" / "steamapps"
        game = _game(steam, rng, set())  # steamapps/lib/Game
        (steam / "appmanifest_7.acf").write_text('"installdir"\t\t"Game"\n')
        given = _inputs(root, game)
        code, _, err = run(["--quiet", "--ini", self.ini, "extract", str(other), "--workspace",
                            str(root / "fine")])  # fmt: skip
        self.assertEqual(code, 0, err)  # an earlier run was given `other`
        before = {k: v for k, v in _state(other).items() if not k.startswith("out")}
        for argv in (
            ["extract", str(game), "--workspace", str(other / "out" / "ws")],
            ["patch", str(game), str(given["set"]), "--out", str(game.parent / "Game-patched")],
        ):
            code, _, err = run(["--quiet", "--ini", self.ini, *argv])
            with self.subTest(command=argv[0]):
                self.assertEqual(code, 0, err)
        self.assertTrue((other / "out" / "ws" / ws.MARKER).is_file())
        self.assertTrue((game.parent / "Game-patched" / PATCHED).is_dir())
        after = {k: v for k, v in _state(other).items() if not k.startswith("out")}
        self.assertEqual(after, before)  # the other game's own files: as they were

    def test_cleanup_reads_any_folder_and_moves_files_in_a_workspace_only(self) -> None:
        mine = self.root / "mine"
        mine.mkdir()
        for name in ("a.txt", "b.txt"):
            (mine / name).write_bytes(b"the same bytes")
        code, out, err = run(["--quiet", "--json", "--ini", self.ini, "sanitize", str(mine)])
        self.assertEqual(code, 0, err)  # a plan: read, and saved in ViWo's own dot-folder
        self.assertEqual(sorted(p.name for p in mine.iterdir()), [".sanitizer", "a.txt", "b.txt"])
        code, _, err = run(["--quiet", "--ini", self.ini, "sanitize", str(mine), "--apply"])
        self.assertEqual(code, EXIT["refused"], err)
        self.assertIn("is not a ViWo workspace: nothing in it is moved or deleted", err)
        self.assertEqual(sorted(p.name for p in mine.iterdir()), [".sanitizer", "a.txt", "b.txt"])
        code, _, err = run(["--quiet", "--ini", self.ini, "unpack", str(mine / "a.txt"), "--out",
                            str(mine)])  # fmt: skip
        self.assertEqual(code, EXIT["refused"], err)
        self.assertIn("is not empty", err)


if __name__ == "__main__":
    unittest.main()
