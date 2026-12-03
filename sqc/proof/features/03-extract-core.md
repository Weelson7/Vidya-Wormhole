# Extraction pipeline (core): proof at v1.46.2 (2026-12-03)
Scope: `viwo extract GAME --workspace W` and `/api/extract` + the EXTRACT view: modes (auto, single,
mixed x selected/detected/all), `--on-existing` (ask/new/replace/cancel and the GUI dialog), carving
(off/unknown/all), the extension filter, plugin options and secrets for the run, cancel (Ctrl+C,
CANCEL JOB), the workspace lock (`busy`), a folder holding other files, the game-folder guard (doc
3.1), odd paths (spaces, non-ASCII, `\\?\`, UNC, junction, 8.3), the workspace layout, provenance, the
run record, the accounting of every game file, CLI/record/GUI numbers, reproducibility, the game
folder byte-identical. Out of scope: per-engine depth (format quality of each plugin), replay,
analysis, capture, repack (other agents). Everything below was run, not read, unless marked.

## Verdict
PROVEN WITH DEFECTS. CLI: every option works as documented on the fixtures and Freedoom (layout,
accounting, numbers, reproducibility, lock, Ctrl+C, refusals), but the one guarantee of doc 3.1
breaks: a game or workspace spelled `\\?\C:\...` or `\\localhost\C$\...` is written into (D1), and
files outside a plugin's source roots are left out without a word (D8); `--option key=false` turns
an option on (D3). GUI: the EXTRACT view, the re-extraction dialog, CANCEL JOB, JOBS and every mode,
filter, carve and option control give byte-identical workspaces to the CLI, with the same D1 and D8,
and `/api/extract` takes a relative game path against the server's own folder (D10).

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Freedoom auto extraction: layout (groups by ext, marker, `.extraction_metadata/runs/<job>.json`, `provenance.jsonl`) | PROVEN | PROVEN | `Extracted with: doom (auto)`, `Files : 4100 collected from 6679 scanned`, groups html 2, lmp 807, mid 76, pdf 3, png 3095, txt 6, wad 2, wav 109; marker `{"app": "viwo", "id": ..., "created_by": "viwo 1.46.2", "created": ..., "contract": "1.2"}`; 8 s. GUI workspace byte-identical (4101 files, 0 differing) |
| 2 | Every Freedoom file accounted for | PROVEN | PROVEN | 10/10 game files in provenance as `game:<rel>` (kind loose); both WADs as containers (3109 + 3560 members); 6679 provenance lines = scannedFiles; 4100 distinct paths = files on disk; 0 on disk without provenance, 0 provenance paths missing, 0 size mismatches |
| 3 | Numbers: CLI text = `--json` = run record = disk = GUI | PROVEN | PROVEN | text `4100 collected from 6679 scanned`, `2/2 unpacked`; `--json` copiedFiles 4100, scannedFiles 6679, archives 2/2, copiedByExt same; record `result` same; disk group counts same; GUI RESULT `COPIED 4,100`, `SCANNED 6,679`, `ARCHIVES 2/2`, the 8 chips; JOBS detail the same |
| 4 | `--json` envelope holds every doc 3.5 key; progress only on stderr | PROVEN | N/A | data keys archivesExtracted archivesFound byBackend carvedFiles checks collectedFromInventory contractVersion copiedByExt copiedFiles detection extractorType inventoryItems logs manifestsPath mode movedFiles plugins runRecord scannedFiles success workspace |
| 5 | Same extraction twice = same workspace | PROVEN | PROVEN | fd1 vs fd2 vs `VIWO_WORKERS=1` run vs the GUI run: 4101 files each, 0 differing (sha256); `provenance.jsonl` byte-identical (`fc /b`); `on 1 workers` said |
| 6 | Game folder byte-identical after every run | PROVEN | PROVEN | snapshot (sha256, size, mtime_ns, dirs, root mtime) before / after each CLI and GUI run: IDENTICAL (except D1's runs) |
| 7 | Guard: workspace = game, inside it, holding it; 8.3 short name, upper case, `..`, trailing dot, forward slashes, a junction to the game (both ways) | PROVEN | PROVEN | CLI exit 3 `refused: the workspace (...) is inside the game folder (...)` / `is the game folder` / `the game folder (...) is inside the workspace`, hint `choose a location outside the game; ViWo never writes there`, target not created. GUI (SWITCH to `<game>\gui-out`): `EXTRACTION FAILED // REFUSED`, same message and hint, `code: refused` |
| 8 | Guard: game or workspace spelled `\\?\C:\...`, workspace as `\\localhost\C$\...` | FAILED (D1) | FAILED (D1) | CLI exit 0, 6-12 files written into the game (`<game>\out-prefixed\png\title.png`...), only `GAME FOLDER CHANGED during extraction: ...`; it also collected its own lock file (`noext/lock`). GUI: `ALARM // GAME FOLDER CHANGED DURING EXTRACTION ... Something else did (a running game, sync tool or antivirus)`, toast `Extraction complete: 6 files copied.` |
| 9 | Extraction into a folder holding the user's files (ask / replace / new) | PROVEN WITH DEFECT (D2) | PROVEN | CLI each exit 3 `refused: ...\mine has files and was not created by ViWo`, hint `choose an empty folder or a ViWo workspace`; files unchanged, no sibling; but `.extraction_metadata\lock` was created in the user's folder and removed during each refusal (watcher; folder mtime changed). GUI: `EXTRACTION FAILED // REFUSED`, same text, refused before any job |
| 10 | Modes on a mixed game (Ren'Py fixture + `doom2.wad`): auto, single doom, single generic, mixed selected / detected / all | PROVEN | PROVEN | auto `Selected plugin(s): renpy`, 13 files; single doom 16; mixed selected/detected `renpy, doom`, 16; all: 33 plugins, export warnings only, exit 0. GUI bar `mixed · AUTO renpy`, `· SINGLE doom`, `· MIXED renpy+doom`, policy notes as written; each GUI workspace byte-identical to its CLI twin (provenance included) |
| 11 | Bad mode input: `--plugin nosuch`, `--mixed renpy,nosuch`, `--mixed renpy,,doom`, `--plugin DOOM` | PROVEN WITH DEFECTS (D5, D7) | N/A (chips offer valid ids only) | exit 2 `invalid_request: unknown or disabled plugin(s): nosuch`, hint lists the enabled ids; but the folder is claimed first (`m3\.viwo-workspace` left); `renpy,,doom` names an empty plugin; `DOOM` refused while the API lowercases |
| 12 | Flags that do nothing: `--policy all` without `--mixed`, `--plugin doom --mixed renpy`, `--mixed ""` | FAILED (D7) | N/A | each runs (auto / single doom / auto), exit 0, without a word that a flag was ignored |
| 13 | `--on-existing` / the re-extraction dialog: ask, new, new again, replace, cancel | PROVEN | PROVEN | CLI ask exit 2 `needs_decision: ...\e1 already holds an extraction`, hint `... re-run with --on-existing new \| replace \| cancel`; new `e1-2`, then `e1-3`; replace keeps `.trash`, `.sanitizer`, `.analysis`, earlier run record, marker id; cancel exit 130 `cancelled: extraction cancelled by the re-extraction choice`. GUI modal `WORKSPACE ALREADY HOLDS AN EXTRACTION` `CANCEL / REPLACE / NEW FOLDER`: CANCEL adds no job; REPLACE 4,100; NEW FOLDER 4,100 into `workspace-2`, which becomes active |
| 14 | `replace` and the user's own files in an owned workspace | PROVEN (note) | PROVEN | an edited `png\user-edit.png` and a loose top-level `my-notes.txt` are deleted without a list; the GUI dialog says `REPLACE permanently deletes the extracted files ..., your edits and SORT decisions included` |
| 15 | Workspace edge cases: a file, an empty folder, a marker-only folder, a relative path, a 212-char path; game missing / a file / empty | PROVEN | PROVEN | file: exit 2 `not a folder`; empty / marker-only: claimed, 5 files; relative: extracted (printed `Workspace:` stays relative); deep: 11 files (LongPathsEnabled = 1); missing game: exit 2 `game folder not found`, workspace not created; empty game: exit 0, `No files were scanned from source roots.`, `No files were copied into the output folder.`. GUI: missing game `EXTRACTION FAILED // CHECK YOUR INPUT game folder not found`, empty game the two warnings; SWITCH to a folder that does not exist is refused (`Folder not found`): the GUI cannot name a new workspace folder |
| 16 | Carving: unknown, off, all, all on nested-traversal, a bad value | PROVEN | PROVEN | `Carving 1 unrecognized file(s) ... on 16 workers`, `Carved 15 file(s) from assets.bin via signature-carver`; off: no CARVE line, 1 file; all: 15; nested-traversal all: no CARVE stage; `--carve some` exit 2 with the choices. GUI notes `... in files nothing else recognizes` / `nowhere (off)` / `in every file, executables included`, CARVED 15 / - / 15, byte-identical to the CLI |
| 17 | Extension filter: `.png`, ` .PNG , .Ogg `, `.txt` (a zip member), `.nosuch`, `""`; GUI IMAGES preset, CLEAR, typed `ogg txt` | PROVEN | PROVEN | `.png`: 2 png + `extension filter: 3 file(s) of other types left out (zip 1, ogg 1, txt 1)`; case/spaces normalised; `.nosuch`: 0 files + `No files were copied into the output folder.`. GUI IMAGES fills `.png .jpg .jpeg .webp .gif .bmp .dds`, same 2 png; typed `ogg txt` -> `.ogg .txt`, ogg 1 + txt 1 |
| 18 | Extension without its dot (`--exts png`) | FAILED (D6) | PROVEN | CLI 0 files, `left out (png 2, ...)`; the GUI adds the dot |
| 19 | Plugin option on: `doom.raw_lumps` | PROVEN | PROVEN | CLI `=true` and GUI checkbox: lmp 3 -> 10, byte-identical |
| 20 | Plugin option off: `doom.raw_lumps=false`, `=0` | FAILED (D3) | PROVEN | CLI both give lmp 10 (on); GUI unticked sends `false`: lmp 3 |
| 21 | Unknown option owner / key / malformed (`nosuch.key=1`, `doom.nosuch=1`, `garbage`) | FAILED (D4) | N/A | exit 0, nothing says the option was not used |
| 22 | Secrets for the run (Godot PCK key; an unknown `doom.my_password`) | PROVEN | PROVEN | the key reached gdre (`needs_key ... Did you set the correct key?`); record `"encryption_key": "<secret>"`, `"my_password": "<secret>"`, plain `note` as given; key in no file of the scratch home (server log included), workspace, CLI or server output. GUI password field `SECRET · NEVER STORED`, not in JOBS |
| 23 | Lock: a second run while one runs | PROVEN | PROVEN | lock `{"pid", "started", "host", "time"}` 0.5 s after start; CLI second run (replace / ask / new) exit 1 `busy: workspace ...\busy Été 画像 is locked by another ViWo process, which still runs`, hint names the lock; first run unaffected. GUI RUN while a CLI run holds it: `EXTRACTION FAILED // WORKSPACE BUSY`, hint, `Open JOBS →`, `code: busy`; CLI run exit 0, 4100 files |
| 24 | Cancel mid-run | PROVEN | PROVEN WITH DEFECT (D9) | CLI real `CTRL_C_EVENT` during the WAD unpack: exit 130 in 0.13 s, `viwo: cancelled: stopped by Ctrl+C`; staging, lock gone; workspace only its marker; the next run needs no `--on-existing`. GUI CANCEL JOB 1.5 s after RUN: stopped in 1.0 s, `Cancellation requested.`, `Extraction cancelled.`, RESULT `CANCELLED`, JOBS `EXTRACTION CANCELLED`; staging gone; the feed says `OK freedoom1.wad: 1977 file(s)` for the cut-short WAD |
| 25 | Spaces and non-ASCII (`Frée Doom 画像 (copie)` -> `busy Été 画像`; `Jeu Été 画像`) | PROVEN | PROVEN | 4100 / 6679, every file accounted for, byte-identical to the ASCII run; GUI detects and reads `Jeu Été 画像` (refusal and D1 runs) |
| 26 | GUI EXTRACT end to end: idle view, DETECT, action bar, RUN, progress rail and counters, RESULT, NEXT, JOBS | N/A | PROVEN | `DOOM (WAD) AUTO PICK 90%`; rail PREPARE..REPORT with `EXPORT skipped`, `DECODE skipped`; counters `freedoom1.wad · 1,000 / 3,109 · 32%`, `Identified files · 2,649 / 6,669`, `Scanned files · 2,380 / 6,679`; `COMPLETE · 4,100 FILES COPIED`; RESULT warnings list = CLI warnings (carve fixture, `2 WARNINGS`); NEXT `BROWSE BY TYPE →` opens `#workspace` (`TYPES 17`, `KEPT FILES 18`); JOBS rows and detail; no console error in the six scenario scripts that logged them |
| 27 | Files outside the chosen plugin's source roots (Ren'Py auto: `MyVN.exe`, `renpy/__init__.py`) | FAILED (D8) | FAILED (D8) | not collected, not in scannedFiles (13), not in provenance, no warning or log line; the GUI run (13 files) says nothing either |
| 28 | Odd names: empty file, no extension, `.hidden`, `.cfg/`, case twins, a duplicate, emoji, `% & ^ ! $`, 200-char name, a file held open exclusively | PROVEN WITH DEFECT (D11) | N/A | 10 of 12 collected, `tex__1.png` for the twin, the duplicate deduped; `1 file(s) could not be read (antivirus block or lock), skipped: locked.dat (Permission denied)`; game IDENTICAL; provenance names the duplicate `png/tex.png`, the file on disk is `Tex.png` |
| 29 | Relative game path | N/A (relative to the cwd, as any CLI) | FAILED (D10) | GUI game `docs\contract` (relative to the server's folder, the worktree): 22 md files of ViWo's own docs extracted; DETECT for the same says `game folder not found: None` |
| 30 | `--quiet`, `--verbose` | PROVEN | N/A | quiet: 0 stderr lines; verbose: `[CLI] ini: ...` and the bindings first |
| 31 | Game and workspace pickers (BROWSE) | N/A | NOT PROVABLE HERE | a native folder dialog opened by the server on the desktop; headless Edge cannot drive it. Typed paths and SWITCH > OPEN proven instead |
| 32 | A cancelled run's child tool is killed | NOT RUN | NOT RUN | no fixture keeps a child tool (7z, vgmstream) busy long enough to cancel inside it; Freedoom and the zip bomb unpack in process |

## Defects
**D1 (severe: breaks the one guarantee of doc 3.1).** Where: `viwo/core/pipeline/guard.py:38-47`
(`_contained` compares `game.resolve()` with `target.resolve()` by parts; Python 3.10 keeps a `\\?\`
prefix and a UNC spelling, so the same folder never compares equal), and `viwo/core/pipeline/collect.py:97,131`
(`avoid = workspace.resolve()`: the run walks into its own workspace). Steps:
`viwo extract "<game>" --workspace "\\?\<game>\out"` (or game `\\?\<game>`, workspace `<game>\out`; or
workspace `\\localhost\C$\<path inside game>`); GUI: game `\\?\<game>`, SWITCH to `<game>\gui-out`, RUN.
Expected (doc 3.1, README Philosophy 3/6): `refused`, exit 3, nothing written. Got: exit 0, a workspace
with groups inside the game folder, its own `lock`, run records and provenance copied in as `noext/lock`,
`json/...`, `jsonl/...`; only a warning; the GUI ALARM blames "a running game, sync tool or antivirus"
(`viwo/web/js/views/extract-result.js:18`) and toasts `Extraction complete`. Makes the guarantee unfit
until paths are normalised (strip `\\?\`, map UNC/admin shares or compare by file id) before the check.

**D8 (medium: never-silent rule and "every file out").** Where: `viwo/core/pipeline/sources.py:54-71`
(only the chosen plugins' `source_roots` are walked). Steps: `viwo extract <renpy+doom2.wad game>`
(auto). Expected (CLAUDE.md "never silent"; the brief's accounting): each file collected, unpacked or
named as skipped. Got: `MyVN.exe` and `renpy/__init__.py` absent from the workspace, from
`scannedFiles` (13), from provenance and from every line; GUI the same. Single doom / generic collect them
(16), so the choice of mode silently changes what comes out.

**D3 (medium).** Where: `viwo/cli_args.py:259-265` (values stay strings), `viwo/core/context.py:51`
(no coercion by the option's kind), `viwo/plugins/doom/wad.py:142` (`bool(ctx.options.get("raw_lumps"))`).
Steps: `--option doom.raw_lumps=false` or `=0`. Expected: off (doc 3.2 `plugin_options`). Got: on (lmp
10, as with `true`). The GUI sends a JSON boolean and is right; any plugin reading a bool with
`bool()` instead of `option_bool` has the same fault from the CLI.

**D4 (medium-low).** Where: `viwo/cli_args.py:259-265`, `viwo/core/context.py:45-54`. Steps:
`--option nosuch.key=1`, `--option doom.nosuch=1`, `--option garbage`. Expected: never silent. Got: exit
0, not a word; a mistyped secret name (`unreal.aeskey=`) would be dropped unnoticed.

**D10 (medium-low).** Where: `viwo/api/app.py:254-268` (`request_from_payload` takes `gamePath` as
given; `runner.py:96-98` checks `Path(...).is_dir()` against the server's cwd). Steps: GUI game
`docs\contract`, RUN. Expected (doc 4.1 security 6): a relative path is refused. Got: the server's own
`docs\contract` extracted (22 files); DETECT refuses it but says `game folder not found: None`.

**D2 (low).** Where: `viwo/core/pipeline/runner.py:102-104` (`workspace_lock` before `precheck`),
`viwo/core/workspace.py:198-205`. Steps: CLI extract into a folder holding the user's files. Expected
(doc 12.3): "a folder with files ViWo did not make gets no lock file". Got: `.extraction_metadata\lock`
created and removed in the user's folder (its mtime changes). The GUI prechecks first and is clean.

**D5 (low).** Where: `viwo/core/pipeline/runner.py:103-106` claims the workspace before `_select`
validates the plugins. Steps: `--plugin nosuch --workspace <new folder>`. Expected: exit 2, nothing
made. Got: exit 2 and a new folder holding `.viwo-workspace`.

**D6 (low).** Where: `viwo/cli_args.py:275`. `--exts png` keeps nothing (`left out (png 2, ...)`); the
GUI's `parseExts` (`extract.js:206`) adds the dot. CLI and GUI disagree on the same input.

**D7 (low).** Where: `viwo/cli_args.py:268-275`. `--plugin` silently wins over `--mixed`; `--policy`
without `--mixed` and `--mixed ""` are ignored silently; `--plugin DOOM` is refused while
`/api/extract` lowercases ids (`app.py:259`); `--mixed renpy,,doom` says `unknown or disabled
plugin(s): ` with an empty name.

**D9 (low).** Where: `viwo/plugins/doom/wad.py:146-155`: the pool stops on cancel and the unpacker
still returns `OK` with the lumps written so far (`OK freedoom1.wad: 1977 file(s) via wad-builtin` of
3109). The job ends `cancelled`, so the run is said; the line is wrong.

**D11 (low).** Where: `viwo/core/pipeline/collect.py:107-118` (`_place` returns the incoming name for a
duplicate). A duplicate whose name differs in case only (`c/tex.png` = `a/Tex.png`) gets provenance
path `png/tex.png`; the file is `png/Tex.png`. Breaks exact-path consumers (round trip, Linux).

**D12 (blemish).** `extract-result.js:71`: the NEXT line of every `refused`, the guard's included,
says `... or empty this one`, which does not help when the workspace lies inside the game.

Note (not counted): with decoded copies the summary reads `Files : 17 collected from 16 scanned`
(doc 0.4 counts decoded copies in `copiedFiles` only); decode `off` is not said in the log.

## Not provable on this machine
- BROWSE pickers: a native dialog on the desktop, not reachable from headless Edge.
- Killing a child tool on cancel: needs a fixture that keeps 7z / vgmstream / WolvenKit busy for
  seconds (a large real archive or game); not run.
- Long-path failure: `LongPathsEnabled = 1` here, so a 212-char workspace works; a machine without it
  was not available.

## How it was run
- ViWo 1.46.2 (worktree `viwo-a2`, detached at tag v1.46.2), Python 3.10 of the main checkout's
  `.venv`, `--ini <scratch>\home\startup.ini` (copy of `startup.ini`, `auto_install = off`, `[tools]`
  pointing at the main checkout's `third_party\`: 7-Zip, ffmpeg, ffprobe, vgmstream, gdre, ...).
  Edge 158 headless, CDP port 9352; server `viwo serve --no-browser --port 8292`.
- Fixtures: `python sqc\fixtures\build_fixtures.py --out <scratch>\sqc` (+ `--only zip-bomb`); mixed game
  = `renpy\game` + `doom\game\doom2.wad`; Freedoom read-only from `Test-games\freedoom` and a copy at
  `<scratch>\games\Frée Doom 画像 (copie)`; `Jeu Été 画像` = zip-basic copy; `odd` built by `odd.py`.
- Scripts (scratch, deleted afterwards): `snap.py` (sha256/size/mtime_ns/dirs/root-mtime snapshot and
  workspace tree compare), `audit.py` (layout, numbers, provenance, game-file accounting),
  `guard_cli.py` (13 workspace spellings), `foreign.py` (refusal + watcher for a transient lock),
  `matrix.py` (modes, on-existing, carve, exts, options), `busy.py`, `ctrlc.py` (a hidden console;
  `GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0)` once the feed says `1000/3109 lumps`), `odd.py`; GUI
  `lib.mjs` + `s1..s7.mjs` on the harness `cdp.mjs` (Freedoom end to end + JOBS; dialog and CANCEL JOB;
  modes, options, filter, carve, secret; guard, foreign, busy; result warnings, NEXT, empty, missing and
  relative game).
- Example: `python -m viwo --ini <ini> --json extract "<game>" --workspace "\\?\<game>\out-prefixed"` (D1).
