# Survey (read-only coverage report): proof at v1.46.2 (2026-12-03)
Scope: `viwo survey FOLDER [--deep]` (with `--json`, `--quiet`, `--verbose`, the `[hooks]` around
it), the stored reports (`<ini folder>\viwo-data\surveys\`, `GET /api/surveys`,
`GET /api/survey-report?id=`), `POST /api/survey`, `POST /api/jobs {kind: survey}`, and the GUI
SURVEY view (path field + Enter, BROWSE, DEEP, SURVEY and CANCEL, the SURVEY RUN panel, the
summary stats, the per-game cards with engine, coverage, category bar and legend, unknown blobs
with their DENSE / STRUCTURED badges, OPTIONAL TOOLS block, RUN DEEP SURVEY, EXTRACT hand-over,
SURVEY REPORTS with REFRESH / OPEN, the HOW TO READ A SURVEY key). Out of scope: detection itself
(feature 01), the extraction the card hands over to, runbook recording of a survey (doc 19).

## Verdict
PROVEN WITH DEFECTS. CLI: the numbers are right against the disk in every folder tried (every
byte of every surveyed file in one category, dense calls match measured entropy, nothing written
into any game), but the report misleads in several common cases (decoder-only formats such as XNB
called encrypted, `--deep` calls a whole blob covered for one carved file, encrypted containers
without a key counted as covered, unreadable files and dot/junction folders dropped silently,
libraries mis-split) and a long survey prints no progress. GUI: shows the same data as the CLI
(stored report = CLI JSON in 19 of 19 cases) with a good run panel, but CANCEL of a deep survey is
reported as COMPLETE and leaves a wrong DEEP report stored, and two same-second surveys of one
folder overwrite each other's report.

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | `survey -h`, `static survey -h` | PROVEN | N/A | `usage: viwo survey [-h] [--json] [--quiet] [--verbose] [--deep] folder`, exit 0; `viwo static survey -h` the same |
| 2 | library fixture `library\lib`, quick then deep | PROVEN | PROVEN | CLI: Doomish doom 0.90 100 % (asset 1/5 B, code 1/2 B, container 1/29 B = 3 files 36 B = disk); Odd generic 0 % (code 5002, container 109, unknown 86260, unknown-dense 200000 = 291371 B = disk); deep: `carvable 1 files`, Odd 30 % (`0.302`). GUI: `2 GAME(S) SURVEYED · REPORT 20261203-044826-lib`, `GAMES 2`, `FULLY COVERED 1/2`, `TOTAL DATA 280 KB`, cards worst first (ODD 0 %, DOOMISH 100 %); RUN DEEP SURVEY: `deep survey`, ODD 30 %, `CARVABLE 1 · 84 KB`. Stored reports = CLI JSON (2 of 2 games identical, quick and deep) |
| 3 | DENSE / STRUCTURED call vs own entropy | PROVEN | PROVEN | own Shannon (bit/B) / zlib-1 ratio: `secret.pak` dense 7.999 / 1.000; `assets.bin` structured 6.881 / 0.060; 1 GiB random dense 8.000 / 1.000; LZ4 `beep.xnb` dense 7.778 / 1.009; `blob.bin` (0-255 x4) structured 8.000 / 0.280 (repetitive: right); Fonts `.ttc` structured 6.0-7.0 / 0.45-0.51; `.chm` structured 7.5-7.65 / 0.79-0.81. GUI badges `DENSE` ("encrypted or compressed — needs a key, a decoder or runtime capture") and `STRUCTURED` ("carver may find files: run DEEP") per blob |
| 4 | every fixture game folder (74 folders of 37 fixtures), `--json` | PROVEN WITH DEFECTS (D1, D5) | PROVEN WITH DEFECTS (D1) | all exit 0; categories = disk bytes and file count in all 74 (own walk, 0 mismatches); engines as detect. XNA game 0 %, LZ4 `beep.xnb` DENSE although `decode.xnb` is bound and `extract` writes `wav\beep.wav` (D1, same card in the GUI); `roundtrip\rpa` (detect: `renpy 0.85`) split into two generic "games" `game` and `renpy` (D5) |
| 5 | the fixtures folder as a library (38 games), quick + deep | PROVEN | PROVEN | CLI 38 games, 0 mismatches, `32/38 game(s) fully covered`, 0.63 s; deep 0.66 s, only `carve` (0 -> 100 %) and `library` (0.0 -> 0.302) change. GUI 38 cards, `FULLY COVERED 32/38`, deep `33/38`; stored reports = CLI JSON 38 of 38 games, quick and deep |
| 6 | Freedoom, Chocolate Doom `engine\` and `chocolate-doom\` | PROVEN | PROVEN | Freedoom `doom (0.90)` 100 %, asset 8 / 4.1 MB, container 2 / 57.6 MB = 61716528 B = disk; Chocolate Doom `doom (0.60)` 100 %, asset 7, code 30 = 17320990 B = disk; `chocolate-doom\` = the same one game; deep changes nothing; ~0.55 s. GUI the same (`59 MB pullable`, one card each), stored = CLI JSON |
| 7 | `Test-games` as a library | FAILED (D6) | FAILED (D6) | ONE game `Test-games` (doom 0.90, 47 files 79037518 B), not two; GUI one card `TEST-GAMES` |
| 8 | folders that are no game | PROVEN WITH DEFECTS (D4) | PROVEN WITH DEFECTS (D4) | `C:\Windows\Fonts` 541 files 406436966 B = disk, generic, 38 %, 0.96 s (deep 3.05 s, same); `C:\Windows\Media` 98.6 %; `C:\Windows\Web` library of 4; `C:\Windows\Help`: 4 empty sub-folders reported as games at 100 %, `5/6 game(s) fully covered` (D4); `C:\Windows\System32` 25665 files, 139 s cold / 13.9 s warm (CLI), GUI FILES SCANNED 25,665 |
| 9 | nothing written into the game; where the report goes | PROVEN | PROVEN | sha256 of `library\lib` (7 files), the whole fixture tree and `Test-games` (47 files) IDENTICAL after quick, deep, parallel, Ctrl+C, GUI and during-extraction runs; nothing created inside any surveyed folder. CLI writes no file at all; GUI/API write `<ini folder>\viwo-data\surveys\<yyyymmdd-hhmmss>-<folder slug>.json` (`Report saved: ...` in the run log) |
| 10 | `--deep`: what it changes, what it costs | PROVEN WITH DEFECTS (D2) | PROVEN WITH DEFECTS (D2) | only unknown blobs change: one with a carver hit becomes `carvable` and leaves the unknown list. Cost: 1 GiB blob 0.64 s quick vs 9.1 s deep (GUI 14.3 s); Fonts 0.96 vs 3.05 s; fixtures 0.63 vs 0.66 s. 1 GiB random + ONE 245-byte PNG: `carvable 1,073.7 MB`, `coverage 100%`, `1/1 fully covered`; GUI `1.0 GB pullable`, `FULLY COVERED 1/1` (D2) |
| 11 | text output vs `--json` | PROVEN | N/A | every case both ways: same games, categories, coverage, unknown list; envelope `ok, data.games[], error, warnings[]`; stdout only the document |
| 12 | `--quiet`, `--verbose` | PROVEN | N/A | `--quiet` (before or after the command) leaves stderr empty, stdout the same; `--verbose` adds memory ceiling, effective ini and bindings (128 stderr lines), stdout the same |
| 13 | progress of a long survey | FAILED (D3) | PROVEN | CLI: deep 1 GiB 9 s and System32 139 s print one line `[SURVEY] 1/1 <path>` and nothing until the answer. GUI: SURVEY RUN with SCAN / IDENTIFY / PROBE / CARVE / DECODE, `Scanning files: 25,665`, `Identifying files: 2 / 2`, `Carving unknown blobs: 1 / 1`, counters GAMES / FILES SCANNED / CONTAINERS / ARCHIVES PROBED / BLOBS CARVED / EVENTS / WARNINGS |
| 14 | missing folder, a file, no argument, wrong option, quoted path | PROVEN WITH DEFECTS (D7) | PROVEN WITH DEFECTS (D7) | CLI missing: `viwo: not_found: folder not found: ...\nope`, exit 1, no hint; a file: the same `folder not found: ...\a-file.bin`, `hint: ""`; no folder: `the following arguments are required: folder`, exit 2; `--depth`: `unrecognized arguments`, exit 2. GUI: `SURVEY FAILED // NOT FOUND`, `Folder not found: ...\a-file.bin`, `HINT: an absolute path`, `NEXT Check the folder path...`, plus an ERROR toast; `"C:\...\freedoom"` with quotes: not found |
| 15 | empty folder | PROVEN | PROVEN (D4 blemish) | CLI `No games found: pick a game folder or a folder of game folders.`, exit 0, JSON `games: []`. GUI `NO GAMES FOUND` + hint, no toast; stats `GAMES 0`, `COVERED 100%` and a report stored for it |
| 16 | path with spaces and non-ASCII | PROVEN | PROVEN | `edge\ゲーム フォルダ é\doom game ü`: doom 0.90, 100 %, container 3, path printed right in console, JSON and card `DOOM GAME Ü`; report id `...-doom_game` |
| 17 | unreadable file (read denied by icacls) | FAILED (D8) | FAILED (D8) | `unreadable 1 files 0.0 MB`: its 40000 B counted as 0, not named, `warnings: []`; GUI `UNREADABLE 1 · 0 B`, no note. System32: 343 unreadable, all 0 B |
| 18 | folder with a junction | PROVEN WITH DEFECTS (D9) | PROVEN WITH DEFECTS (D9) | junction `linked\` (-> 1 MB + PNG) inside a game: not entered, not counted, not said (CLI and card); a junction as a library member (`jlib\linkedgame`) is surveyed as a game, reading its target outside the library |
| 19 | dot folders | FAILED (D10) | FAILED (D10) | `dotdirs`: `.git\objects.bin` 100000 B and `data\.cache\c.bin` 70000 B left out silently (2 of 4 files counted); `onlydot`: one game, no category, 100 %, `1/1 fully covered` (GUI `no data files found`, 100 %) |
| 20 | library of 400 games | PROVEN | PROVEN | `[SURVEY] 1/400` ... `400/400`, 1.6-4.4 s, 0 mismatches; GUI 400 cards in 4.9 s, `UNDER 50% 400`, stored = CLI JSON 400 of 400 |
| 21 | very large single file (1 GiB) | PROVEN WITH DEFECTS (D2) | PROVEN WITH DEFECTS (D2) | quick 0.64 s (two 64 KiB samples) `unknown-dense 1,073.7 MB`; deep see D2 |
| 22 | cancel mid-survey | PROVEN | FAILED (D13) | CLI: Ctrl+C 3 s into a deep 1 GiB survey: `viwo: cancelled: stopped by Ctrl+C`, exit 130, 0.07 s later; `--json` envelope `code: cancelled`. GUI quick (System32, CANCEL at 3 s): `SURVEY CANCELLED // CANCELLED`, `identify cancelled`, 0.62 s, no report, job `cancelled` (toast says `Survey failed: identify cancelled`, D19). GUI deep (1 GiB, CANCEL at 3 s): job `cancelled` in /api/jobs, but the view says `COMPLETE · 1 GAME(S) SURVEYED · REPORT 20261203-045052-big`, the card shows `DENSE 1.0 GB` (a finished deep survey says CARVABLE 1.0 GB), the report count goes 21 -> 22 (D13) |
| 23 | two (three) surveys at once | PROVEN | PROVEN | CLI: three deep surveys of `edge\big` in parallel, all exit 0, 16.3 s, outputs byte-identical. GUI: two tabs, A deep 1 GiB, B quick library: B done at 4.4 s while A ran (0.46 s alone), A at 10.7 s, both stored; `GET /api/jobs` 78 ms median / 110 ms max during a deep survey (16 ms idle) |
| 24 | report ids of surveys of one folder in the same second | N/A (no CLI report) | FAILED (D16, by the API) | four `POST /api/survey` of `library\lib` at once: two answers carry the same `reportId 20261203-045337-lib`, 3 files for 4 surveys (one overwritten); in another run one job `failed internal: PermissionError ... .20261203-045317-lib-3.json.tmp` |
| 25 | survey while an extraction of the same game runs | PROVEN | PROVEN | `extract Test-games\freedoom` running (exit 0, 4100 files); CLI and GUI surveys started during it finish first, exit 0 / COMPLETE, identical to the survey alone; no `busy`; Test-games unchanged |
| 26 | near 100 %: CLI vs GUI | FAILED (D11) | PROVEN | `edge\near` coverage 0.996: CLI `coverage ... 100%`, `1/1 game(s) fully covered`; GUI `99%`, `FULLY COVERED 0/1` |
| 27 | a file a tool can open counts as that tool's | PROVEN | PROVEN | without `[tools]`: Godot `container-no-tool 4`, 90.6 %, `missing: unarchive.pck (see viwo slots)`; Unreal `container-no-tool 4`, 63.3 %, `unarchive.upak`, `unarchive.utoc`; with `[tools] godotpcktool, gdre, repak, retoc`: `container 4`, 100 %. GUI card `NO TOOL 4 · 195 B` and `OPTIONAL TOOLS NOT INSTALLED · WOULD COVER MORE` with the slot and `Install them in SYSTEM (one click) →` |
| 28 | encrypted containers without a key | FAILED (D12) | not run with tools bound (the cards render the same report data) | `unreal\locked` (no key anywhere) `container 1`, 100 %, `1/1 fully covered`; `godot\encrypted`, `encrypted-zip` (zip + 7z), `android\locked` the same |
| 29 | stored reports: list, order, OPEN, REFRESH | N/A (D17) | PROVEN | `SURVEY REPORTS`: WHEN / FOLDER / GAMES / DEPTH (QUICK/DEEP) / OPEN, newest first, the open one marked; OPEN of the quick report after a deep one shows the quick cards and stats again; REFRESH re-reads; reports survive a reload and a server restart |
| 30 | stored reports: error paths | N/A | PROVEN WITH DEFECTS (D14) | report file deleted after listing, OPEN: toast `Report not opened: no survey report <id>` + `refresh this view`; `id=..\..\startup`: `invalid_request not a survey report id`; damaged file: left out of the list silently, `GET ?id=` answers HTTP 500 `internal error`; header-less file: blank row, OPEN `not a survey report id: 'null'` |
| 31 | `POST /api/jobs {kind: survey, params}` | N/A | PROVEN (API, no control) | same answer as `/api/survey`, `deep: true` honoured, report stored; `deep: "false"` (string) runs deep (D15) |
| 32 | path field, Enter, SURVEY enabled state, DEEP toggle | N/A | PROVEN | empty field: SURVEY disabled, `pick a folder`, bar `no folder · QUICK · read-only`; Enter in the field starts it (11 of 22 cases); DEEP `aria-pressed` true/false, bar `DEEP (carver on unknown files)`, kept over a reload and shared by a second tab |
| 33 | RUN DEEP SURVEY | N/A | PROVEN | on ODD: DEEP turns on, the whole folder is surveyed again, new report `...-044827-lib` DEEP; the button is gone once deep |
| 34 | EXTRACT hand-over | N/A | PROVEN | `EXTRACT →` on FREEDOOM: `#extract`, GAME FOLDER = the game's path, top-bar game set, DETECT shows `DOOM AUTO PICK 90%`; back on SURVEY the path field holds the game |
| 35 | HOW TO READ A SURVEY key | N/A | PROVEN WITH DEFECTS (D18) | idle view lists all 10 categories with meanings, the coverage formula and DENSE / STRUCTURED; gone as soon as cards show, back only after a reload |
| 36 | BROWSE | N/A | NOT PROVABLE HERE | the server's tkinter folder dialog never appears in this session: `/api/browse-folder` answers `cancelled: No folder selected` in 1.3 s; the field stays, nothing is said |
| 37 | `[hooks]` before/after a survey | PROVEN | N/A | `[HOOKS:BEFORE_SURVEY] BEFORE survey <game>`, `[HOOKS:AFTER_SURVEY] AFTER survey succeeded` |
| 38 | CLI and GUI agree | PROVEN | PROVEN | stored GUI report vs CLI `--json`, 19 cases (fixtures quick/deep, Freedoom, Chocolate Doom, Test-games, XNA, Godot, near, empty, non-ASCII, unreadable, dotdirs, onlydot, junction, emptysubs, 400 games, 1 GiB quick/deep, Fonts): every game identical; only the presentation differs (D11) |

## Defects
**D13 (GUI, serious) CANCEL of a deep survey is shown as complete and stores a wrong report.**
Steps: SURVEY `edge\big` (1 GiB random with one PNG) with DEEP on, CANCEL after 3 s. Expected
(sqc/03 SQC-SUR-04, doc 12.3 cancellation): `SURVEY CANCELLED`, no report. Got: job `cancelled`
in `/api/jobs`, but the view `COMPLETE · 1 GAME(S) SURVEYED · REPORT 20261203-045052-big`, the
card `DENSE 1.0 GB` (the uncancelled deep survey says CARVABLE 1.0 GB), report stored as DEEP,
only toast `Cancellation requested.`. Suspected: the carver returns a partial count on cancel
(`viwo/core/carve/__init__.py:109-117`), `_examine` falls through to the dense check and the
survey ends normally (`viwo/core/survey.py:157-175`, `:222-230`), and the handler saves it
(`viwo/api/handlers_tools.py:33-36`). Quick-survey cancel is right. Makes cancel untrustworthy
and leaves a wrong report in the list.

**D1 (CLI + GUI, serious) Formats a `decode.*` slot reads are reported as unknown.** Steps:
`viwo survey sqc\xna\game`. Expected: README "which files each tool can open"; doc 16.0b rung 1
lists XNA/FNA/MonoGame. Got: `xna (0.90)`, coverage 0 %, `? Content/beep.xnb (dense:
encrypted/compressed)`, card "needs a key, a decoder or runtime capture", while `decode.xnb` is
bound (`xnb-builtin`), lz4 is installed and `viwo extract` writes `wav\beep.wav`. Suspected:
`viwo/core/survey.py:98-114` consults only unarchive identifiers, KNOWN, the exporter's claimed
suffixes and CODE; decoders are only counted (`:190`). Every engine whose loose files are read by
a decode slot (XNB; untested: loose `.vtf`, `.slp`, `.locres`, `.nif`, `.mdl`, `.qm`) gets a
wrong, alarming report.

**D2 (CLI + GUI, moderate) `--deep` counts a whole blob as covered for one carved file.** Steps:
1 GiB of random bytes with one 245-byte PNG; `viwo survey edge\big --deep`. Got:
`carvable 1 files 1,073.7 MB`, `coverage 100%`, `1/1 game(s) fully covered`; GUI `1.0 GB
pullable`. Expected: the dense blob stays flagged (doc 16.0b "flags dense unknown blobs"); 245 B
are pullable. Suspected `viwo/core/survey.py:165-167` (any hit -> whole file carvable, before the
dense check).

**D12 (CLI + GUI, moderate) Encrypted containers without a key count as covered.** Steps:
survey `sqc\unreal\locked` (no key anywhere) with repak bound. Got `container 1`, 100 %, fully
covered; the same for `godot\encrypted`, `encrypted-zip` and `android\locked`. Expected: README
"which files each tool can open". Suspected `viwo/core/survey.py:135-146` (bound tool = covered).

**D6 (CLI + GUI, moderate) A library with one program-holding sub-folder is one game.** Steps:
`viwo survey Test-games` (chocolate-doom\engine has the exe, freedoom is data only). Got one game
`Test-games`; also `edge\ゲーム フォルダ é` (a Doom game + a library folder) became one game at 2 %.
This is the rule of doc 12.4 ("one program in one subfolder is one game"), so the contract itself
gives the wrong result for source-port + data-game libraries. `viwo/core/survey.py:208-219`.

**D8 (CLI + GUI, moderate) Unreadable files lose their size and name, silently.** Steps: deny
read on `unreadable\locked.bin` (40000 B), survey. Got `unreadable 1 files 0.0 MB`, no name, no
warning; categories no longer add up to the folder. System32: 343 such files. Expected: never
silent (CLAUDE.md), each skipped file said. `viwo/core/survey.py:123-127`, `:169-171`.

**D10 (CLI + GUI, moderate) Dot folders are left out silently.** `dotdirs`: `.git\` and
`data\.cache\` (170000 B) in no category, nothing said; a folder of only `.cache\` is a game at
100 %. `viwo/core/survey.py:90`, `:213`. Breaks "every byte in one category" (Epic's `.egstore`
is a real case).

**D3 (CLI, moderate) No progress on the CLI.** Steps: `viwo survey C:\Windows\System32` (139 s)
or `edge\big --deep` (9 s). Got one `[SURVEY] 1/1` line. Expected doc 4.4 "The CLI prints them
on stderr"; the survey emits scan/identify/probe/carve events (the GUI shows them). Suspected
`viwo/cli_extra.py:143-150` (`_survey` passes no sink; not in `LONG`).

**D16 (API/GUI, low) Same-second surveys of one folder overwrite or fail.** Four
`POST /api/survey` at once: two got `reportId 20261203-045337-lib`, 3 files for 4 runs; another
run: `internal: PermissionError ... .<id>.tmp`. Expected: "numbered files ... never overwritten"
(`viwo/core/surveys.py:1`). Check-then-write race in `surveys.py:21-40` with the shared tmp name
of `viwo/core/workspace.py:41`.

**D9 (CLI + GUI, low) Junctions.** Inside a game a junction is skipped without a word; as a
library member it is followed and its target (outside the library) surveyed.
`viwo/core/survey.py:87-95` (via `contracts/paths.py:24-28`), `:213-214`.

**D4 (CLI + GUI, low) Empty sub-folders are games at 100 %.** `emptysubs` gives `4/4 fully
covered` with `Leftover` and `Uninstalled` empty; `C:\Windows\Help` `5/6`; an empty folder's GUI
stats say `COVERED 100%` and a report is stored for it. `survey.py:53`, `:208-219`.

**D5 (CLI + GUI, low) The library split ignores detection.** `sqc\roundtrip\rpa` (`detect`:
`renpy 0.85`) is split into generic `game` and `renpy` (the latter empty, 100 %).
`survey.py:213-219`.

**D7 (CLI + GUI, low) Wrong cause and no next step for bad paths.** A file: `folder not found:
...\a-file.bin` (it exists), CLI hint empty, GUI `HINT: an absolute path` for an absolute path;
missing folder: no CLI hint; a path in quotes is not found. `viwo/cli_extra.py:146-147`, the
API's `existing()` in `viwo/api/app.py`.

**D11 (CLI vs GUI, low) Near-100 % games.** 0.996: CLI `100%` and fully covered (threshold
0.99, `:.0%`), GUI `99%`, not covered (floor, 0.999). `viwo/cli_format.py:124,132` vs
`viwo/web/js/views/survey-card.js:23-24`, `survey.js:123`. Also the CLI prints every size in MB
with one decimal: everything under 50 KB reads `0.0 MB` (`cli_format.py:114-115`).

**D14 (API/GUI, low) Damaged stored reports.** A damaged report file is skipped from the list
without a word; `GET /api/survey-report?id=<it>` answers HTTP 500 `internal error`; a header-less
one is a blank row whose OPEN says `not a survey report id: 'null'`. `viwo/core/surveys.py:52-53`,
`:63-72`.

**D17 (CLI, low) Stored reports have no CLI side.** A CLI survey stores nothing and no command
lists or opens stored reports; doc 12.1: "Every capability is reachable from the CLI".
`viwo/cli_extra.py:143-150`.

**D18 (GUI, blemish) The key shows only before the first survey** (`survey.js:80-86`, mounted
once); after a survey the meanings are only in the legend tooltips.

**D19 (GUI, blemish) A cancelled quick survey toasts `Survey failed: identify cancelled`** next
to the `SURVEY CANCELLED` box (`survey.js:111`).

**D15 (API, blemish) `deep: "false"` (string) runs a deep survey** (`handlers_tools.py:27`).

## Not provable on this machine
- BROWSE: the server's tkinter folder dialog does not open in this agent session (answers
  `cancelled` in 1.3 s); needs an interactive desktop session.
- A real library of 10+ installed games (SQC-SUR-04): only Freedoom and Chocolate Doom are here;
  the 400-folder synthetic library and System32 stood in.
- Real encrypted game archives with and without keys, real XNA/Source/Bethesda games with loose
  decode-only files (D1 is shown on the XNA fixture only).

## How it was run
- Python 3.10.6 `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe`,
  worktree `viwo-a1` at 27102ee (v1.46.2), `python -m viwo --ini <ini> ...` from the worktree.
- Scratch `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p02\`. Inis: `home\startup.ini`
  (worktree ini, `auto_install = off`, no `[tools]`); `tools\startup.ini` (+ `[tools]`
  godotpcktool, gdre, repak, retoc from the main checkout's `third_party\`); `hooks\startup.ini`
  (+ `before_survey` / `after_survey` echo).
- Fixtures: `sqc\fixtures\build_fixtures.py --out p02\sqc`. Edge folders: `scripts\mk_edge.py`
  (empty, a file, non-ASCII copies, near-100 %, dot folders, two junctions to `edge\jtarget`
  made with `mklink /J`, unreadable file + `icacls /deny <user>:(R)`, empty sub-folders, 400
  games, 1 GiB random + PNG).
- CLI: `scripts\sv.ps1` (text + `--json`, timed), `all_fixtures.ps1` (74 folders),
  `verify.py` (own sha256 manifests, categories vs own walk, Shannon entropy + zlib-1 ratio),
  `cmp.py` (survey documents per game), `ctrlc.py` (own console, `GenerateConsoleCtrlEvent` after
  3 s), `concurrent.ps1` (three parallel deep surveys; survey during `extract`).
- GUI: `serve --no-browser --port 8291`; Edge 158.0.4370.45 `--headless=new
  --remote-debugging-port=9351 --user-data-dir=p02\edge`; Node 24.11.1 over the harness
  `cdp.mjs`: `g1_library.mjs` (idle, quick, RUN DEEP SURVEY, REFRESH, OPEN), `g2_paths.mjs` (22
  folders, half by Enter), `g3_cancel.mjs` (deep CANCEL, two tabs), `g4_cancel_quick.mjs`
  (System32 CANCEL), `g5_handover.mjs` (EXTRACT, DEEP over reload, OPEN of a deleted report),
  `g6_reports.mjs` (damaged reports), `g7_browse.mjs` + `dialog.ps1` (BROWSE). API probes:
  `api.py` (token from the page), `responsive.py`; `agree.ps1` compared 19 stored reports with
  the CLI JSON.
