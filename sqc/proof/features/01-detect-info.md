# Engine detection, runtime information and the global flags: proof at v1.46.2 (2026-12-03)
Scope: `viwo detect`, `viwo info`, the global flags before the command (`--ini`, `--os`,
`--profile`, `--features`, `--plugin ID=on|off`, `--slot SLOT=MAIN[,SPARE]`, `--json`, `--quiet`,
`--verbose`), the arm listings (`viwo static|dynamic|patching|system`, `viwo <arm> <command>`),
bare `viwo`, `viwo -h` and its exit codes; in the GUI the DETECT panel of EXTRACT (engines,
confidence, evidence, AUTO PICK, MODE, ENGINE OPTIONS, badges), the three arm HOME pages and the
top-bar game selector. Detection on every fixture `sqc\fixtures\build_fixtures.py` builds, on
Freedoom and Chocolate Doom, and on folders that are no game. Out of scope: the extraction run
itself (proved by the extraction agent), survey, slots `--check`, install.

## Verdict
PROVEN WITH DEFECTS.
CLI: detection is right on all 87 folders (72 fixture folders, the two free games, non-games,
synthetic signatures), read-only (hashes + an audit hook) and stable; `info`, the arm listings,
every global flag and the exit codes 0/1/2/3/4/130 work as documented, but a folder past 200,000
entries is detected wrong without a word (D1), `--ini` to a missing file falls back silently (D4),
`--verbose` prints less than documented (D10).
GUI: the DETECT panel agrees with the CLI on 87/87 folders, ENGINE OPTIONS, badges, the arm homes
and the game selector (PICK through the native dialog) work; but the global flags do not reach
`viwo serve` at all (D2), a bad ini crashes it with a traceback (D3), and EXTRACT shows stale or
partial picks (D9).
Counts: 39 items; CLI proven 30 (3 of them with defects), CLI failed 1, CLI N/A 8; GUI proven
19 (3 with defects), GUI failed 8 (six of them the flags through `serve`), GUI N/A 12.

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|-----------------------------------------|
| 1 | bare `viwo` guide | PROVEN | N/A | commands, the three arms, the philosophy paragraph; exit 0 |
| 2 | `viwo -h` by arm, global flags, exit codes | PROVEN | N/A | static 11, dynamic 9, patching 4, system 9, add-ons `qt-resources`; options list all 9 flags; epilog exit codes 0/1/2/3/4/130. Blemish: the epilog's "global flags" line omits `--profile` (D11) |
| 3 | `viwo static|dynamic|patching|system` | PROVEN | N/A | each prints only its arm, exit 0; `viwo --json static` prints the same text, no envelope (D11) |
| 4 | `viwo <arm> <command>` = `viwo <command>` | PROVEN | N/A | `--json static detect doom\game` and `--json detect doom\game`: byte-identical documents. A wrong arm is not checked: `viwo dynamic detect ...` runs detect, exit 0 (D11) |
| 5 | `viwo info` text | PROVEN | N/A | `ViWo : 1.46.2`, `OS layer : windows`, `Startup : ...p01\home\startup.ini`, 33 plugins, 118 slot rows, `Notes:` 40 lines; every note printed a second time on stderr as `viwo: warning:` (D11) |
| 6 | `viwo --json info` (before and after the command) | PROVEN | N/A | `data` keys version, os, osName, ini, contract 1.2, iniContract, features, sources, plugins (33), slots, problems; `warnings == data.problems`; `info --json` gives the same |
| 7 | `--features a,b` | PROVEN | FAILED (D2) | `--features extraction,capture --json info`: features `[extraction, capture]`, `sources.startup.features = cli`. A misspelt feature (`extraktion`) is taken as is, no problem said, and switches off all three defaults (D8). `--features ""` = the ini's |
| 8 | `--profile P` | PROVEN | FAILED (D2) | `--profile renpy`: plugins `generic, renpy`, `sources.startup.profile = cli`; `--profile unity detect doom\game`: rows generic 0.40, unity 0.00 only; `--profile nosuch`: `viwo: invalid_request: unknown profile 'nosuch'; one of (...)`, exit 2 |
| 9 | `--plugin ID=on|off` | PROVEN | FAILED (D2) | `--plugin doom=off`: 32 plugins, `sources.plugins.doom = cli`, `detect doom\game` no doom row, generic first; repeatable (`doom=off --plugin renpy=off`: 31); over the profile (`--profile renpy --plugin doom=on`: doom, generic, renpy); `doom=maybe` / `doom`: `expected <id>=on|off`, exit 2; `nosuch=on`: problem `unknown plugin 'nosuch' in [plugins] ignored`, exit 0; after the command word: argparse `unrecognized arguments`, exit 2. Silent: `generic=off` ignored without a word; `redengine=off` drops `cyberpunk2077` from `detect` with no warning there (D7) |
| 10 | `--slot SLOT=MAIN[,SPARE]` | PROVEN | FAILED (D2) | `--slot unarchive.zip=sevenzip-cli,py-zipfile`: main sevenzip-cli, spare py-zipfile, `source: cli`; `=none,sevenzip-cli`: sevenzip-cli promoted; `=nosuch`: reason `unknown backend 'nosuch'; default main 'py-zipfile' used`; `nosuch.slot=...`: `unknown slot 'nosuch.slot' ignored`; no `=` / three backends: `expected <slot>=<main>[,<spare>]`, exit 2. Note: `=wad-builtin` (a WAD reader as the zip slot) is accepted with no word: same family, so doc 9.4 allows it |
| 11 | `--os auto|linux|windows` | PROVEN | FAILED (D2) | `--os windows`/`auto`: `sources.startup.os = cli`; `--os linux info`: `viwo: refused: OS layer 'linux' cannot run on this host`, exit 3 (also from `os = linux` in an ini); `--os macos`: `viwo: invalid_request: unknown OS layer: macos`, exit 2 (neither names the valid values or a next step, D11) |
| 12 | `--ini PATH` | PROVEN WITH DEFECTS | FAILED (D2, D3) | another ini and its `base =`: `ini ...with-base.ini <- ...base.ini`, features from the base (`sources.startup.features = base`), renpy off from the base, doom on from the ini; contract 9.0 / a base loop / a missing base / a broken header: `viwo: invalid_request: ...`, exit 2; unknown key, section, plugin, backend, slot: one problem each, exit 0. A missing file or a folder given as `--ini`: built-in defaults, exit 0, nothing said (D4) |
| 13 | `--json` (stdout is one document) | PROVEN | N/A | 91 detect runs: every stdout parsed as one JSON envelope; errors as `{"ok": false, "error": {code, message, owner, hint}}` with the same exit code |
| 14 | `--quiet` | PROVEN | N/A | `survey doom\game`: stderr `[SURVEY] 1/1 ...` without, empty with `--quiet` (before or after the command); stdout identical |
| 15 | `--verbose` | PROVEN WITH DEFECTS | N/A | stderr `[CLI] memory ceiling ...`, `[CLI] ini: <path>`, one `[CLI] <slot>: main / spare` per slot; not the effective values with their sources that doc 9.1 says it prints (D10) |
| 17 | `viwo detect` names the engine on every fixture | PROVEN | PROVEN | 72 fixture folders (every leaf `build_fixtures.py` makes, `ini\` and `_tools\` included): top row, confidence and evidence as SQC-DET-01 for all 30 of its folders; 33 rows each, generic 0.40 everywhere, quickbms and kaitai 0.00. Full table below |
| 18 | detection on the two free games | PROVEN | PROVEN | Freedoom: `doom 0.90 IWAD (Doom engine game data)`; Chocolate Doom `engine\`: `doom 0.60 Doom engine executable / source port` (AUTO PICK Doom in the GUI) |
| 19 | detection on folders that are no game | PROVEN | PROVEN | empty folder, one `hello.txt`, a folder of my documents (txt, csv, md, docx, zip, pdf, a sub-folder with a space): `generic 0.40`, every other 0.00, GUI `GENERIC 40% AUTO PICK`, `32 other engine plugins found no match.`; the same documents plus a sub-folder `Engine\`: `unreal 0.60 Unreal engine folders`, AUTO PICK Unreal (D5) |
| 20 | two engines mixed in one folder | PROVEN | PROVEN | Doom fixture + Ren'Py fixture in one folder: `renpy 0.95`, `doom 0.90`, `generic 0.40`; AUTO picks renpy only (doc 3.3: AUTO is the best one; MIXED > DETECTED takes both) |
| 21 | engines without a fixture (from their documented signatures) | PROVEN | PROVEN | `*.drs` with the Ensemble header: genie 0.85; `PFH5` `.pack`: warscape 0.85; `RDAR` `.archive`: redengine 0.85; + `Cyberpunk2077.exe`: cyberpunk2077 0.90 and redengine 0.85; `TPAC`: taleworlds 0.85; + `Bannerlord.exe`: bannerlord 0.90 and taleworlds 0.85. A text file named `notes.wolf`: wolfrpg 0.90 "strong" (suffix only, D6) |
| 22 | detection reads only | PROVEN | PROVEN | CLI: 88 folders hashed (name, size, mtime_ns, sha256 of every file) before and after three runs each: 88/88 unchanged (Freedoom and Chocolate Doom included). In process with a Python audit hook over `detect_all` (the function `/api/detect` calls) on 87 folders: 0 opens for writing, 0 process starts, 0 mkdir/remove/rename/utime. GUI: after the GUI passes the newest write under the fixtures is the build (04:13), Freedoom/Chocolate Doom 23/11, file counts unchanged (10, 37) |
| 23 | detection is stable | PROVEN | N/A | two `--json detect` runs per folder: byte-identical stdout, 88/88 |
| 24 | CLI and GUI agree | PROVEN | PROVEN | 87/87 folders: the same engines (confidence > 0), the same percentages and the same evidence lists in the DETECT panel as in `viwo --json detect`; the two error folders give the same message both ways |
| 25 | missing folder / a file instead of a folder | PROVEN | PROVEN | CLI `viwo: invalid_request: game folder not found: <path>`, exit 2, no hint (D11); a file path gets the same "not found" though it exists (D11). GUI `DETECTION FAILED // CHECK YOUR INPUT`, the message, `NEXT Check the folder path: it must be the game's own folder.`, `code: invalid_request`; after it the MODE note still shows the previous game's pick (D9) |
| 26 | path with spaces and non-ASCII | PROVEN | PROVEN | `ng\ゲーム フォルダ é` holding `Doom ゲーム\`: doom 0.90 both ways; exit 0 |
| 27 | a folder past the probe's 200,000-entry limit | FAILED (D1) | FAILED (D1) | `aa\` 200,001 empty files + `zz\doom2.wad` (IWAD): `generic 0.40` only, `doom 0.00`; `warnings: []`, stderr empty; GUI `GENERIC 40% AUTO PICK`, no note. The same `zz\` alone: `doom 0.90` |
| 28 | EXTRACT > DETECT panel content | N/A | PROVEN | one `.det` row per engine with confidence > 0, highest first, name, `NN%`, meter, evidence list; `AUTO PICK` on the auto choice; `N other engine plugins found no match.`; RUN EXTRACTION enabled; the action bar `<folder> · AUTO <plugin> · all types → workspace`; OPTIONAL TOOLS NOT INSTALLED box naming each missing tool of the picked plugin (Godot, Unreal, Ren'Py, Unity, Overwatch, Cyberpunk) |
| 29 | ENGINE OPTIONS and badges | N/A | PROVEN | Ren'Py `decompile` checkbox; Godot key (password, `SECRET · NEVER STORED`) + `recover`; Unreal `aes_key` (password, SECRET badge), `find_key`, `usmap`, `engine`, `models`; Unity 3 checkboxes; Wolf RPG key (SECRET); Android keystore, alias and two passwords (SECRET · NEVER STORED); Overwatch legend `OVERWATCH (DATATOOL) OPTIONS` + `TOS-SENSITIVE`, AUTO picks it (no refusal); none for generic, warscape |
| 30 | AUTO PICK for an engine with a game plugin | N/A | PROVEN WITH DEFECTS (D9) | Cyberpunk markers: AUTO PICK and `Current pick: cyberpunk2077` only, REDengine 4 85% without the badge; the run itself takes `redengine, cyberpunk2077` (`runner.py:127-128`, `with_games`; read, not run), so the OPTIONAL TOOLS box leaves out WolvenKit, which the run needs. Same for Bannerlord/TaleWorlds |
| 31 | arm HOME pages | N/A | PROVEN | STATIC (S0): START HERE + PICK A GAME FOLDER, END-TO-END PATH S1-S8 (ANALYSIS row holds EMULATE + SOLVE); DYNAMIC (D0): D1 CAPTURE, D2 RUNTIME with 7 sub-steps; PATCHING (P0): P1-P3 and D2 RUNTIME `(opens in DYNAMIC)`; all 14 OPEN buttons land on the view they name (`#survey` ... `#runtime`); no PLANNED step; no console error |
| 32 | top-bar game selector follows the game | N/A | PROVEN | before: `—` and PICK; after `setGame` or a DETECT on EXTRACT: the path (title = full path, `localStorage viwo.gamePath`), START HERE gone on the three homes. A failed detection still becomes the game of the strip (a file path, a missing folder) |
| 33 | top-bar PICK (native folder dialog) | N/A | PROVEN | click PICK: the server opens `Select folder` (class #32770) at the current game; folder typed into its edit (id 1152) + `Select Folder`: `/api/browse-folder` 200, strip and `viwo.gamePath` = `sqc\renpy\game`; Cancel: strip unchanged, toast `NOTE No folder selected Stopped on request. Run it again whenever you are ready.` (dialog driven through Win32 messages, it opens on the desktop) |
| 34 | EXTRACT controls around DETECT | N/A | PROVEN WITH DEFECTS (D9) | empty path: toast `NOTE Enter a game folder first.`; a real Enter key in the path runs detection; SINGLE preselects the auto pick (Ren'Py), a chip moves it (Doom) and ENGINE OPTIONS follow; Overwatch chip carries `TOS`; MIXED starts with the auto set, POLICY SELECTED / DETECTED / ALL with their texts (ALL lists 11 option sets); no chip picked: RUN disabled, `pick plugins for MIXED`; triple click on DETECT ENGINE: one `/api/detect` request; a game set from the strip: `Another game: DETECT ENGINE runs again when you open EXTRACT.`, re-opening EXTRACT detects Doom |
| 35 | several detections at once | PROVEN | PROVEN | six `--json detect` of Freedoom at once: all exit 0, identical stdout; GUI triple click above |
| 36 | non-ASCII ini path, stdout to a file | PROVEN | N/A | ini in `p01\ゲーム ini\`: `viwo --ini ... info > file`: exit 0, `Startup : ...\ゲーム ini\startup.ini` written in UTF-8 |
| 37 | a plugin whose detect raises | PROVEN WITH DEFECTS (D7) | FAILED (D7) | test drop-in `boomer` (raises on a folder with `boom.txt`, passes conformance): the run goes on, Doom found; CLI row `boomer 0.00 detect failed: boom: the plugin's own bug`, no warning, warnings `[]`; GUI shows nothing of it and counts it in `32 other engine plugins found no match.` |
| 38 | path pasted with quotes (Explorer "Copy as path"), forward slashes, trailing `\`, other case, spaces around | N/A | PROVEN WITH DEFECTS (D12) | slashes, trailing separator, `SQC\DOOM\GAME`, spaces around: Doom 90%; `"C:\...\doom\game"` with its quotes: `DETECTION FAILED`, `game folder not found: "C:\...\game"` |
| 39 | `info` and SYSTEM agree | PROVEN | PROVEN | SYSTEM: `STARTUP INI <ini>`, `OS WINDOWS contract 1.2`, `PLUGINS 33`, `STARTUP NOTES 40`, FEATURES `EXTRACTION SORTING MERGER`; `--json info`: the same 33 plugins, 40 problems, the same features |
| 16 | exit codes | PROVEN (0, 1, 2, 3, 4, 130) | N/A | 0 ok; 1 `report <empty folder>`: `viwo: not_found: no extraction run record: ...`; 2 bad request (`detect` of a missing folder, a bad flag value, a bad ini, argparse errors); 3 `--os linux`; 4 `serve` with `strict_preflight = on` (`viwo: strict_preflight is on and these formats have no tool:` + one line per slot, on stdout); 130: a real Ctrl+C sent to the console of a running `survey ng-big --deep` after 3 s: stderr `viwo: cancelled: stopped by Ctrl+C`, exit 130. Off-contract: `serve` with a bad ini exits 1 with a traceback (D3) |

### Detection per folder (CLI `--json detect`; GUI the same in all 87 cases)
Files = files in the folder; every folder unchanged after the runs (sha256 + mtime).

| Folder | Files | Top | Evidence | Others > 0 |
|---|---|---|---|---|
| sqc\ags\game | 2 | ags 0.90 | AGS packfile behind the game's executable; AGS setup and runtime files | generic 0.40 |
| sqc\android\apk, bundle, locked | 1 each | android 0.90 | Android packages (APK or bundle) | generic |
| sqc\android\obb | 1 | android 0.60 | Android expansion files (.obb) | generic |
| sqc\android-il2cpp\apk | 1 | android 0.90 | Android packages (APK or bundle) | generic |
| sqc\android-il2cpp\odd | 14 | unity 0.92 | Unity player/data marker files; Unity managed/IL2CPP code | android 0.60, generic |
| sqc\bethesda\game | 3 | bethesda 0.90 | BSA/BA2 archives | generic |
| sqc\defold\plain, encrypted | 4 each | defold 0.90 | Defold bundle (game.arci, game.arcd); Defold manifest and project settings | generic |
| sqc\doom\game | 3 | doom 0.90 | IWAD (Doom engine game data); PWAD (Doom engine add-on data) | generic |
| sqc\electron\game | 3 | electron 0.80 | app.asar archive; Electron / NW.js runtime | generic |
| sqc\electron\nw | 2 | electron 0.55 | Electron / NW.js runtime | generic |
| sqc\frameworks\chromium / dotnet / java / pyfrozen / qt | 1 each | chromium 0.85 / dotnet 0.80 / java 0.85 / pyfrozen 0.85 / qt 0.85 | Chromium .pak resource packs / managed .NET assemblies / Java archives (.jar/.war/.ear) / PyInstaller onefile executable / Qt resource collections (.rcc) | generic |
| sqc\gamemaker\game | 2 | gamemaker 0.90 | GameMaker data file (FORM/GEN8 container) | generic |
| sqc\godot\standalone, encrypted, broken | 1 each | godot 0.90 | PCK archive (GDPC) | generic |
| sqc\godot\embedded | 1 | godot 0.90 | PCK embedded in the executable | generic |
| sqc\kirikiri\plain, mixed | 1 each | kirikiri 0.90 | XP3 archives | generic |
| sqc\library\lib, lib\Doomish | 11 / 5 | doom 0.90 | IWAD (Doom engine game data); Doom engine executable / source port | generic |
| sqc\love2d\archive | 1 | love2d 0.90 | LÖVE game archive (.love) | generic |
| sqc\love2d\fused | 2 | love2d 0.90 | LÖVE game fused onto its executable; LÖVE runtime (love.dll) | generic |
| sqc\overwatch\Overwatch | 5 | overwatch 0.95 | Overwatch executable; Blizzard CASC storage | generic |
| sqc\renpy\game | 6 | renpy 0.95 | renpy/ engine folder; .rpa archives; .rpy/.rpyc scripts | generic |
| sqc\roundtrip\rpa | 3 | renpy 0.85 | renpy/ engine folder; .rpa archives | generic |
| sqc\rpgmaker\mv, roundtrip\mv | 11 / 8 | rpgmaker 0.90 | RPG Maker runtime / archive files; RPG Maker MV/MZ encrypted media; RPG Maker data/System.json + img/ | generic |
| sqc\rpgmaker\xp, vxace | 2 / 1 | rpgmaker 0.90 | RPG Maker runtime / archive files | generic |
| sqc\source-vpk\game | 2 | source 0.90 | Valve VPK archives | generic |
| sqc\tyranoscript\MyNovel | 11 | tyranoscript 0.90 | TyranoScript engine (tyrano/); scenario scripts (*.ks); TyranoScript config (Config.tjs) | generic |
| sqc\unity-markers\game | 4 | unity 0.92 | Unity player/data marker files; *_Data folder pattern | generic |
| sqc\unreal\plain, locked | 4 each | unreal 0.92 | Unreal .pak archives | generic |
| sqc\unreal\keyinexe | 7 | unreal 0.92 | Unreal .pak archives; Unreal shipping executable | generic |
| sqc\unreal\iostore | 5 | unreal 0.92 | Unreal IoStore containers (.utoc/.ucas) | generic |
| sqc\wolfrpg\plain, keyed | 2 / 1 | wolfrpg 0.90 | Wolf RPG / DXArchive .wolf files; Wolf RPG runtime / archive files | generic |
| sqc\xna\game | 4 | xna 0.90 | XNB content files; XNA, FNA or MonoGame framework | generic |
| sqc\ archives-all, capture\{anticheat, Apex Legends, clean}, carve, deep-nesting, dirty-workspace\ws, encrypted-zip, hostile-names, ini, kaitai, library\lib\Odd, merger, nested-traversal, phases, quickbms\game, roundtrip\{loose, zip}, sort-game, zip-basic, *\_tools | 1-14 | generic 0.40 | No strong engine-specific signature needed | - |
| Test-games\freedoom | 10 | doom 0.90 | IWAD (Doom engine game data) | generic |
| Test-games\chocolate-doom\engine | 37 | doom 0.60 | Doom engine executable / source port | generic |
| ng\empty, ng\onefile, ng\docs | 0 / 1 / 8 | generic 0.40 | No strong engine-specific signature needed | - |
| ng\docs-engine (docs + `Engine\`) | 10 | unreal 0.60 | Unreal engine folders | generic |
| ng\mixed (Doom + Ren'Py) | 9 | renpy 0.95 | renpy/ engine folder; .rpa archives; .rpy/.rpyc scripts | doom 0.90, generic |
| ng\ゲーム フォルダ é | 4 | doom 0.90 | IWAD; PWAD | generic |
| ng\markers\genie / warscape / redengine / taleworlds | 1 each | 0.85 each | DRS resource archives / PFH pack archives / RDAR archives / TPAC asset packages | generic |
| ng\markers\cyberpunk | 2 | cyberpunk2077 0.90 | Cyberpunk 2077 launcher or executable | redengine 0.85, generic |
| ng\markers\bannerlord | 2 | bannerlord 0.90 | Bannerlord launcher or executable | taleworlds 0.85, generic |
| ng\markers\fake-wolf (`notes.wolf`, text) | 1 | wolfrpg 0.90 | Wolf RPG / DXArchive .wolf files | generic |
| ng-big (200,001 files + IWAD in `zz\`) | 200,004 | generic 0.40 | - | doom 0.00 (D1) |
| ng\onefile\hello.txt (a file), ng\does-not-exist | - | invalid_request, exit 2 | game folder not found | - |

## Defects
Most severe first.

- **D2 `viwo serve` ignores the global flags `--os`, `--profile`, `--features`, `--plugin`, `--slot`** (serious: the flags do not exist for the GUI). Steps: `viwo --ini <ini> --features extraction,capture --profile renpy --plugin doom=on --slot unarchive.zip=sevenzip-cli,py-zipfile serve --no-browser --port 8291`; GET `/api/distro`; in the GUI SYSTEM and EXTRACT > DETECT on `sqc\doom\game` with a server started `--plugin doom=off`. Expected (doc 9.1 value source 4, doc 12.4 "Global flags", README "Add `--json` to any command"; `viwo -h` lists them for every command): the run's configuration. Got: features `extraction, sorting, merger`, 33 plugins, every source `ini`, `unarchive.zip` default; SYSTEM `FEATURES EXTRACTION SORTING MERGER`, `PLUGINS 33`; DETECT `Doom (WAD) 90% AUTO PICK` with doom switched off; `--os linux serve` starts serving instead of `refused` exit 3. Suspected: `viwo/cli.py:215-218` passes only `args.ini` to `serve()`; `viwo/api/server.py:253-256` / `api/app.py:193-196` boot with the ini alone (and SETTINGS' `App.reload()` would drop them again).
- **D1 Detection silently stops at 200,000 folder entries** (serious for large games: a wrong engine, nothing said). Steps: a folder with `aa\` holding 200,001 empty files and `zz\doom2.wad` (an IWAD); `viwo --json detect` it, and DETECT in the GUI. Expected: the IWAD found, or the cut said (CLAUDE.md "Never silent"; doc 2.3 "bounded file count"; extraction says it, `runner.py:120`). Got: `generic 0.40`, `doom 0.00`, `warnings: []`, stderr empty; GUI `GENERIC 40% AUTO PICK`, no note; `zz\` alone gives `doom 0.90`. Suspected: `viwo/core/pipeline/probe.py:24-26` sets `truncated`, which `viwo/cli.py:88-91` (`_query`) and `viwo/api/routes.py:61-89` (`_detect`) never read.
- **D3 `viwo --ini <bad ini> serve` prints a Python traceback, exit 1** (moderate). Steps: an ini with `[startup] contract = 9.0`; `viwo --ini it serve --no-browser --port 8291`. Expected (doc 9.3 step 2; `cli.py` "never a traceback for the user"): `viwo: invalid_request: [startup] contract = 9.0: ...`, exit 2, as `info` gives. Got: `Traceback (most recent call last): ... viwo.contracts.errors.ViwoError: [startup] contract = 9.0: this ViWo implements contract 1.2 (major versions must match)`, exit 1. Suspected: `viwo/cli.py:215-218` runs `serve` outside the `try` that turns errors into envelopes.
- **D4 `--ini` naming a missing file or a folder silently runs on built-in defaults** (moderate). Steps: `viwo --ini <p01>\inis\does-not-exist.ini --json info`; `viwo --ini <p01>\inis --json info`; `viwo --ini <missing> serve`. Expected (doc 9.3 step 2 "bad file ... exit 2 with the reason"; never silent): a refusal naming the path. Got: exit 0, `ini: defaults` (or the folder path), sources empty or all `default`, no problem; `serve` then put its data under the current folder: it created `viwo-data\logs`, `merged`, `workspace` and a log in the worktree (removed by me afterwards). Suspected: `viwo/core/wiring/ini.py:238-239` (`not path.exists()` -> defaults) and `:242-243` (`configparser.read` skips a folder without a word); `ServerConfig.under(Path.cwd())` `ini.py:43`.
- **D5 Any sub-folder named `Engine` makes a folder "probably Unreal"** (low-moderate). Steps: a folder of documents plus `Engine\maintenance.txt`; detect. Expected (doc 2.10: an engine plugin detects by the engine's own file signatures; generic for a folder that is no game, as for the same folder without `Engine\`): generic. Got: `unreal 0.60 Unreal engine folders`, AUTO PICK Unreal Engine, the GUI asks to install repak, QuickBMS, retoc, UAS, UE4SS. Suspected: `viwo/plugins/unreal/__init__.py:73` (`"engine"` in MARKERS) with `:89-91`, and AUTO taking any non-generic score above 0 (`viwo/core/pipeline/select.py:44-45`).
- **D7 A plugin's failure or absence is silent in detection** (low). (a) A drop-in whose `detect()` raises: CLI shows a 0.00 row with `detect failed: ...` and no warning (`warnings: []`); the GUI hides it and counts it in `32 other engine plugins found no match.` (`viwo/web/js/views/extract.js:101-112` shows only confidence > 0). (b) `--plugin redengine=off detect <Cyberpunk folder>`: `cyberpunk2077` is gone from the answer with no word; the problem `plugin cyberpunk2077 disabled: its engine plugin redengine is off` is only in `info` (`viwo/cli.py:88-91` returns detect without `rt.problems`). (c) `--plugin generic=off` is dropped without a word (`viwo/core/wiring/registry.py:203`). Expected: never silent; doc 2.2 "core catches it and records it against the plugin".
- **D9 EXTRACT shows stale or partial plugin choices** (low, GUI). (a) After DETECTION FAILED or a game changed from the strip, MODE still says `Current pick: warscape` (the previous game) and ENGINE OPTIONS still show the previous plugin's fields; with an empty path the action bar reads `no game folder · AUTO generic`; RUN EXTRACTION stays enabled after DETECTION FAILED. Suspected: `extract.js:62-67` (`forget`) and `:83-85` (the `catch`) do not call `renderMode()`; `blocker()` `:188-194` ignores a failed detection. (b) For a game plugin AUTO PICK and `Current pick: cyberpunk2077` name only the game plugin (REDengine 85% without the badge; Bannerlord likewise), while the run takes `redengine, cyberpunk2077` (`viwo/core/pipeline/runner.py:127-128` `with_games`; read in code, not run); so OPTIONAL TOOLS NOT INSTALLED leaves out WolvenKit, which that run needs. Suspected: `viwo/api/routes.py:71-80` computes `auto` with `select_plugins` only.
- **D6 Wolf RPG scores 0.90 on any `.wolf` name** (low). A text file `notes.wolf`: `wolfrpg 0.90`, AUTO PICK Wolf RPG; every other archive engine checks magic bytes. Suspected: `viwo/plugins/wolfrpg/__init__.py:115-121` (suffix only; the DXArchive magic `0x5844` is in `wolf.py:23`).
- **D8 An unknown feature name is taken without a word** (low). `--features extraktion`: features `["extraktion"]`, no problem, all three defaults off (an extraction would then be refused as "extraction is off"). The same for `[startup] features` in the ini. Suspected: `viwo/core/wiring/boot.py:141-142`, `ini.py:80-81`.
- **D10 `--verbose` does not print the effective configuration** (low, doc vs code). Doc 9.1: "`viwo --verbose <command>` also prints it" (the effective configuration with the source of every value); 12.4 "(also the effective ini and bindings)". Got: `[CLI] ini: <path>` and one `[CLI] <slot>: main / spare` line per slot. Suspected: `viwo/cli.py:94-98`.
- **D12 A path pasted with its quotes fails** (low, GUI). Explorer's "Copy as path" gives `"C:\...\game"`: `DETECTION FAILED // CHECK YOUR INPUT`, `game folder not found: "C:\...\game"`, the NEXT line does not mention the quotes. Suspected: `extract.js:70` trims only spaces; `routes.py:63-65`.
- **D11 CLI blemishes**: the epilog's "global flags" line omits `--profile` (`viwo/cli_args.py:26-28`); `viwo --json static` prints text, no envelope (`cli.py:208-210`); a wrong arm is accepted (`viwo dynamic detect ...` runs detect; `cli_arms.split_arm`); `info` prints its 40 notes twice (stdout `Notes:` and stderr `viwo: warning:`); errors with no hint or next step: `detect` of a missing folder, `--os linux` (`refused`, hint empty), `--os macos` (valid values not named); `detect <a file>` answers "game folder not found" for a file that exists; detect's text columns break for ids over 11 characters (`cyberpunk2077`, `tyranoscript`, `cli_format.py:20`); the strict-preflight refusal of `serve` goes to stdout.
- Note, not a defect by the doc: `--slot unarchive.zip=wad-builtin` (the WAD reader as the zip slot) is accepted with no word; doc 9.4 only checks the family.

## Not provable on this machine
- Detection on real games of the other engines (Unity, Unreal, Godot, Ren'Py, Source, Bethesda, Cyberpunk 2077, Bannerlord, Total War, Age of Empires, ...): only the two free Doom games are here; the rest was proven on fixtures and on files built from each plugin's documented signature.
- `--os linux` on a Linux host (only the refusal on Windows was run); the Linux OS layer needs a Linux machine.
- A real game folder past 200,000 entries (D1 was shown on a synthetic one).

## How it was run
- Python: `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe` (3.10.6),
  run from the worktree `C:\Users\weel-\Desktop\Ideas\Apps\viwo-a1` (v1.46.2, 27102ee).
- Scratch `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p01\`; ini
  `p01\home\startup.ini` = the worktree's `startup.ini` with `auto_install = off`.
- Fixtures: `python sqc\fixtures\build_fixtures.py --out p01\sqc`.
- Non-game and signature folders (`p01\ng\`): `mk_nongames.py` (empty, one file, a folder of
  documents, the same with `Engine\`, Doom + Ren'Py mixed, a non-ASCII path with spaces, genie /
  warscape / redengine / Cyberpunk / taleworlds / Bannerlord markers, a text `notes.wolf`);
  `mk_big.py` (`ng-big`: 200,001 empty files in `aa\`, the Doom IWAD in `zz\`).
- CLI matrix: `detect_matrix.py <python> <worktree> <ini> folders.txt detect.json`: per folder a
  snapshot (relative name, size, mtime_ns, sha256), `viwo --ini <ini> --json detect F`,
  `viwo --ini <ini> detect F`, `--json detect F` again, a second snapshot.
- Read-only audit: `audit_detect.py` (run from the worktree) boots the runtime and calls
  `detect_all(rt, FolderProbe(F))` per folder under `sys.addaudithook`, recording `open` for
  writing, `subprocess.Popen`, `_winapi.CreateProcess`, `os.mkdir/remove/rename/utime/...`.
- Flags: `flags.py` (62 cases: info, features, profile, plugin, slot, os, ini variants incl.
  bad contract, base loop, missing base, broken header, unknown keys, base layering; verbose,
  quiet, arm listings, help, argparse errors, strict-preflight `serve`); `serve_flags.py`
  (`serve` with a bad ini, a missing ini, `--os linux`, all flags; reads `/api/distro` with the
  page token); `concurrent.py` (six detects at once); `ctrlc.py` (own console, child started, then
  `GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0)` after 3 s, exit code recorded).
- GUI: `viwo --ini p01\home\startup.ini serve --no-browser --port 8291` (later the same with
  `--plugin doom=off --features extraction,capture`, then `p01\home2\startup.ini` with
  `custom_dirs = ../dropins` for the `boomer` drop-in); Edge 158.0.4370.45
  `--headless=new --remote-debugging-port=9351 --user-data-dir=p01\edge`; Node 24.11.1 scripts
  over the harness `cdp.mjs`: `gui_home.mjs` (three homes, 14 OPEN buttons, strip before/after a
  game), `gui_detect.mjs` (per folder: type the path, click DETECT ENGINE, wait, read rows, badges,
  evidence, no-match line, MODE note, ENGINE OPTIONS fieldsets and badges, RUN state, action bar,
  strip), `gui_extra.mjs` (empty path, real Enter key, SINGLE/MIXED/POLICY chips, game changed from
  the strip, triple click), `gui_pick.mjs` + `win32_dialog.ps1` (PICK, the server's native
  `Select folder` dialog answered through Win32 `WM_SETTEXT` on edit 1152 and `BM_CLICK` on
  Select Folder / Cancel), `gui_system.mjs` (SYSTEM). CLI vs GUI: `compare.py`.
- Every script lived in `p01\scripts` and `p01\ui`; all were removed with the scratch at the end.
