# Static analysis: proof at v1.46.12 (2026-12-03)
Scope: `viwo analyze` (`--list`, `--target`, `--slot`, `--set`, `--timeout`, `--open`, `--json`) and
`viwo diff`; the API `GET /api/analysis/targets`, `POST /api/analysis/run|open|diff`; the GUI's
ANALYSIS view (GAME, TARGETS, extras and CONTINUE IN GHIDRA per row, RUN OPTIONS, VERSION DIFF,
RUN/RESULT, ANALYZE/CANCEL, HOW TO). The analysis slots of doc 6.2/8 whose tool is pinned in the
main checkout's `third_party\` (Ghidra 12.2 + JDK 25, ilspycmd 11.2 + .NET 10, Cpp2IL, unluac,
unrpyc 2.0.4, GDRE 2.7.4, DIE 3.21, Unicorn 2.1.4 worker, angr 9.2.223 worker) and the handoff
`handoff.native`. Out of scope: content search, refs, report, changes (other proofs); jadx is
not pinned in the main checkout (its missing-tool path is checked instead).

## Verdict
PROVEN WITH DEFECTS. CLI: every pinned analyzer gave the right answer on inputs whose answer was
known (Ghidra names and decompiles my functions, ilspycmd/unluac/unrpyc/GDRE return the source,
DIE names MinGW, Unicorn and angr compute what the code does), the game folders stayed
byte-identical, timeout and Ctrl+C end the whole tool tree, a second run is `busy`; but colliding
target keys and caps drop binaries unsaid (D3, D4), `--slot` errors hide the missing tool (D1) and
`--timeout` does not reach GDRE/unrpyc (D5). GUI: ANALYSIS lists, runs, cancels, hands off to
Ghidra and diffs with the CLI's results byte for byte, but reports a user's CANCEL as ANALYSIS
FAILED (D8).

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | `--list` per kind: native (generic), .NET (dotnet), gdscript (godot), Lua (generic), rpyc (renpy), jar (java), chocolate-doom | PROVEN | PROVEN (row 34) | cgame `viwo-test-exe` (handoff ghidra-gui, extras emulate + die); csgame `assembly-csharp`, `proofgame` (dotnet) + `proofgame-exe` (native); gdgame `gdscript` 2 .gdc; luagame `lua-bytecode` 2 chunks (the text `plain.lua` left out); rpygame `rpyc`; jgame `demo-jar` (jvm_bytecode); doom `chocolate-doom-setup-exe`, `chocolate-doom-exe`, DLLs not targets; `problems: []` |
| 2 | analysis.native (Ghidra 12.2) on a program I compiled (MinGW x64, `-O1`) | PROVEN | PROVEN (row 35) | 36 s; `functions.csv` rows `140001490,viwo_add_scaled,6`, `140001496,viwo_xor_decode`, `1400014c0,viwo_check_key`, `1400014f4,viwo_ticks` = objdump's addresses; `decompiled.c` `return param_1 * 3 + param_2;` (source `a * 3 + b`); strings.txt `"ViWo proof banner: %s %d %d %u\n"`; symbols.tsv; project `ws\c.ghidra\viwo-test-exe\viwo.gpr` beside the workspace |
| 3 | analysis.native on the real exes (chocolate-doom, read-only) | PROVEN | | setup exe 34 s, 553 functions; chocolate-doom.exe 54 s, 1343 functions; Ghidra imported the copy `p10\home\viwo-data\tmp\viwo-analyze-*\input\...exe`, `Import succeeded`, `ViWo export done` relayed |
| 4 | Second run into the same workspace at once | PROVEN | PROVEN (row 41) | `viwo: busy: workspace ...\ws\doom is locked by another ViWo process, which still runs`, hint names the lock file, exit 1 |
| 5 | analysis.protector (DIE 3.21) | PROVEN | PROVEN (row 36) | MinGW exe: `file: PE64 (Header)` / `Compiler: MinGW`, note `no packer or protector detected`; csc exe: `PE32`, `Linker: Microsoft Linker(11.0)`, `Library: .NET Framework(CLR 4.0.30319)` |
| 6 | analysis.dotnet (ilspycmd 11.2) on a C# class I compiled (csc 4.x) | PROVEN | PROVEN (row 45) | `ViwoProof\Inventory.cs` reads as the source: `gold += amount * 2;`, `throw new ArgumentException("negative gold")`, `"Welcome to the wormhole, gold=" + gold`; note `3 C# files (project mode)` |
| 7 | analysis.script (unluac) on hand-assembled Lua 5.1 chunks (no luac here) | PROVEN | PROVEN (row 45) | `init.lua` and `1-init.lua` = `local a = 6` / `local b = a * 7` / `print("answer", b)`; note `2/2 chunks` |
| 8 | analysis.python (unrpyc 2.0.4) on a RPC2 .rpyc I built (pickled fake `renpy.ast` nodes) | PROVEN | PROVEN (row 45) | `script.rpy`: `label start:` / `e "Hello from the wormhole."` / `"The gold is 250."` / `return` |
| 9 | analysis.gdscript (GDRE 2.7.4) on two scripts compiled by GDRE `--compile --bytecode=4.3.0` | PROVEN | PROVEN (row 45) | `GDRE Tools: decompiling 2 .gdc file(s) as 4.3.0` (version from the header: no exe in the folder); `main.gd`, `player.gd` equal the sources line for line |
| 10 | analysis.emulate (Unicorn 2.1.4 worker) | PROVEN | PROVEN (row 36) | `viwo_xor_decode` with `args=hex:78747e7f7b,5,0x10`, `dump=arg0:5` -> `status: returned`, `arg0.bin` = `hello`; `start=0x140001490 args=5,4` -> `return: 0x13` (5*3+4); `rva:0x14c0` with `hex:5669576f` -> `0x1`; `export:viwo_ticks` -> `status: import`, `KERNEL32.dll!GetTickCount` named, exit 1 |
| 11 | GPL worker runs as its own process | PROVEN | | during a run: `python.exe -I ...\viwo\data\workers\emulate.py --lib ...` pid 20996, parent 12892 (the ViWo process); `import unicorn/angr` appears only in `viwo/data/workers/*.py` |
| 12 | Timeout stops the tool (emulate, endless loop, `--timeout 6`) | PROVEN | PROVEN (row 49) | exit after 7.0 s, `viwo: failed: the analyzer timed out or was cancelled`; both worker processes (venv launcher + interpreter) gone right after |
| 13 | analysis.symbolic (angr 9.2.223 worker) | PROVEN (off the product's own interpreter, see Not provable) | | `find=0x1400014e0 args=sym:4 start=export:viwo_check_key` -> `status: found`, `arg0=5669576f` (= "ViWo", what the routine checks), 6.8 s, run by Miniconda's Python 3.13 through an ini `[tools] angr = ...` line |
| 14 | Version diff (`viwo diff`) | PROVEN | PROVEN (row 43) | my v1 vs v2 (only `viwo_add_scaled` changed): `same 142, changed 1`, diff.txt `changed 140001490 -> 140001490 viwo_add_scaled`; doom setup vs doom: `same 388, removed 165, added 955` (as SQC-AN-09) |
| 15 | Feature off (`--features extraction`) | PROVEN | PROVEN (row 44) | `viwo: refused: static analysis is off`, hint `add analysis to [startup] features ... you are responsible ...`, exit 3, no workspace made; `--list` still answers |
| 16 | Workspace guard (holds the game / is the game / inside the game) | PROVEN | PROVEN (row 42) | three `refused` lines naming both folders, exit 3; `games\cgame\out` not created |
| 17 | Unknown target, no `--workspace`, missing game folder, `--set start` without `=` | PROVEN | | `not_found ... hint: targets: viwo-test-exe` exit 1; `invalid_request: give --workspace <folder>` exit 2; `not_found: game folder not found` exit 1; `invalid_request: --set takes KEY=VALUE` exit 2 |
| 18 | Missing tool of a kind's own slot (ghidra, unluac pointed at a missing path; jadx not pinned) | PROVEN | | `unavailable: analysis.native has no available backend`, hint `... viwo install ghidra (with the JDK it needs)`; same for unluac and jadx (`viwo install jadx`), exit 1 |
| 19 | Missing tool of an extra slot (`--slot analysis.protector` with DIE missing; `--slot analysis.symbolic` with angr not installed) | FAILED | | `viwo: unavailable: no analyzer slot for native_binary targets yet`: no tool named, no install hint (defect D1) |
| 20 | `--slot` naming a slot that does not take the kind / does not exist | FAILED (message) | | `--slot analysis.script` and `--slot analysis.bogus` both answer `no analyzer slot for native_binary targets yet` (D1) |
| 21 | Emulate request errors (no `start`, bad arg) | PROVEN WITH DEFECT | | `viwo: failed: ViwoError: give the routine's address: start=0x...` exit 1 (SQC-AN-10 expects `invalid_request`, exit 2; the hint is lost; an empty `.analysis\unicorn-emulate\<key>\` is left) (D2) |
| 22 | Timeout stops Ghidra's whole tree (`--timeout 20`, chocolate-doom.exe) | PROVEN | | at 15 s: cmd.exe + java.exe + 11 decompile.exe; exit at 20.9 s `the analyzer timed out or was cancelled`; at +1 s none left; staging `home\viwo-data\tmp` empty |
| 23 | Ctrl+C stops Ghidra's tree (CLI, console of its own, Ctrl+C at 30 s) | PROVEN | | `viwo: cancelled: stopped by Ctrl+C`, exit 130 in 0.19 s; first sample 0.2 s after: no Ghidra process left (the 1.45.2 failure, 16-30 s, is gone) |
| 24 | `--open` before any run; unknown handoff; kind without handoff | PROVEN | | `failed: no Ghidra project yet: run the analysis first` exit 1, no workspace made; `unavailable: no handoff bogus-tool for native_binary targets`; `unavailable: no handoff for gdscript_bytecode targets` |
| 25 | `--open` (Continue in Ghidra) on an analysed target, CLI waits, Ctrl+C ends it | PROVEN | | `[ANALYZE] Continue in Ghidra running (pid 7760); close it to return`; pid 7760 `ghidra.GhidraRun ...\ws\c.ghidra\viwo-test-exe\viwo.gpr`, windows `Ghidra: viwo` and `Tip of the Day` (see note N1); Ctrl+C: viwo exit 130, the GUI JVM (own process group, so not hit by the Ctrl+C) gone at the first sample (0.1 s) |
| 26 | Game folders unchanged; nothing written outside scratch | PROVEN | | the 6 input folders and chocolate-doom `engine` (37 files) hash the same before and after every CLI run above; `git status` of the worktree shows only this file; Ghidra writes its own `%APPDATA%\ghidra` / `%LOCALAPPDATA%\ghidra` files (logs, caches, preferences) |
| 27 | Key collisions: `a b.exe` + `a-b.exe`; `Foo.dll` + `foo.exe` (.NET); `Game.exe` + `bin\Game.exe` | FAILED | FAILED | one of each pair is dropped without a word: `--list` and TARGETS show `a b.exe` only, `Foo.dll` only as `.NET`, `Game.exe` only; `problems: []` (D3) |
| 28 | Caps: 60 exes; 600 Lua chunks | FAILED | FAILED | 50 exe targets listed, the other 10 not mentioned; Lua label `600 Lua bytecode chunk(s)` but 500 paths, the run says `unluac: decompiling 500 Lua chunk(s)` and notes `500/500 chunks`: 100 dropped unsaid (D4) |
| 29 | Spaces and non-ASCII in game folder, exe name and workspace (`games\odd names é ü\Mon Jeu é.exe` -> `ws\espace é ü`) | PROVEN | | key `mon-jeu-exe`; Ghidra imported the copy `Mon_Jeu__.exe`; the four exports with `viwo_add_scaled` etc.; project `ws\espace é ü.ghidra\mon-jeu-exe`; the record keeps the original path |
| 30 | Empty folder | PROVEN | PROVEN | CLI `targets: [], problems: []`; GUI `No target proposed for this folder.`, bar `NO TARGET IN THIS FOLDER`, ANALYZE disabled |
| 31 | Cpp2IL force options on the Android fixture (stand-in libraries) | PROVEN (as SQC-AN-13) | | `--list` on the extracted APK: `il2cpp-arm64-v8a` / `-armeabi-v7a` (`engine_version 2022.3.10f1`, `arch`) + six `.so` targets; `odd`: three warnings; run: `Using force options`, Cpp2IL then fails on the stand-ins; `odd` without a version: `the il2cpp target names no Unity version: give it with --set unity_version=<v>` |
| 32 | A failing tool's message (Cpp2IL on stand-ins; Ghidra on a stand-in `.so`) | PROVEN WITH DEFECT | | the CLI's last line is the raw last 400 characters: `failed: ean allowUserToInputAddresses) in C:\Users\Sam\...` ending with Cpp2IL's `Waiting for you to press enter`; Ghidra: `failed: ssAnalyzer) ERROR REPORT: Import failed ...`. The cause (`LibCpp2ILInitializationException ... EndOfStreamException`) is only in the relayed log (D6) |
| 33 | `--timeout` per analyzer (`--timeout 1`) | FAILED (GDRE) | | ilspycmd: `timed out or was cancelled` at 1.9 s (honoured); GDRE ran 3.5 s and succeeded (ignored: fixed 3600 s); unrpyc also fixed 3600 s by code (`plugins/renpy/decompile.py:71`, its run is too short to show it) (D5) |
| 34 | GUI: GAME / LIST TARGETS / TARGETS table / bar reasons | | PROVEN | before listing: `ENTER THE GAME FOLDER`, ANALYZE disabled; the same targets as the CLI for all inputs (kind, plugin, analyzer, extras UNICORN EMULATE / DETECT IT EASY, CONTINUE IN GHIDRA); missing folder: `LISTING FAILED // NOT FOUND` (with a stray `HINT: an absolute path`); jar: `NO ANALYZER YET`, bar `NO ANALYZER FOR DEMO.JAR YET` (no tool named, D7) |
| 35 | GUI: ANALYZE (Ghidra) and RESULT | | PROVEN | 25.6 s; while running: `ANALYSING…`, CANCEL shown, radios and extras disabled; RESULT `BACKEND ghidra-headless`, `OUTPUT ...\workspace\.analysis\ghidra-headless\viwo-test-exe`, 4 files; the four exports are byte-identical to the CLI run's |
| 36 | GUI: extras DETECT IT EASY, UNICORN EMULATE with RUN OPTIONS | | PROVEN | DIE: `no packer or protector detected`, identify.json/.txt; emulate xor: `returned: the routine returned`, `arg0.bin`; `start=export:viwo_ticks`: toast `Analysis failed: import: the routine called the import KERNEL32.dll!GetTickCount`; no start: `ViwoError: give the routine's address` (D2) |
| 37 | GUI: CONTINUE IN GHIDRA; closes with the server | | PROVEN | toast `Continue in Ghidra: started (pid 9188). It closes with ViWo.`; pid 9188 = `ghidra.GhidraRun ...\workspace.ghidra\viwo-test-exe\viwo.gpr`, child of the server; server Ctrl+C: GhidraRun gone at 0.8 s, server exit 0 |
| 38 | GUI: CONTINUE IN GHIDRA before any run | | PROVEN | toast `Continue in Ghidra failed: no Ghidra project yet: run the analysis first` |
| 39 | GUI: HOW TO: GHIDRA | | PROVEN | opens WORKBOOKS (`#workbooks`) on the Ghidra workbooks (`2 OF 6`, `Find the code that uses a string`, step 1 of 6) |
| 40 | GUI: CANCEL mid-run (chocolate-doom.exe at 20 s) | | PROVEN WITH DEFECT | Ghidra's tree gone (only the unrelated CLI minidump run's Ghidra remained); JOBS: `CANCELLED`; but ANALYSIS shows `RUN FAILED / ANALYSIS FAILED`, an ERROR toast `Analysis failed: the analyzer timed out or was cancelled`, and JOBS detail `ANALYSIS CANCELLED // IT DID NOT WORK ... code: failed` (D8) |
| 41 | Second run while one runs (GUI job + CLI; GUI job + API) | PROVEN | PROVEN | CLI into the server's workspace: `busy: ... locked by another ViWo process`; in-page `api.analyze` during the GUI job: `busy workspace ... is busy with another job` |
| 42 | GUI: workspace guard (game folder holds the active workspace) | | PROVEN | `ANALYSIS FAILED // REFUSED`, `the workspace (...\viwo-data\workspace) is inside the game folder (...\viwo-data)`, hint `choose a location outside the game` |
| 43 | GUI: VERSION DIFF / COMPARE | | PROVEN | v1/v2: `SAME 142 / CHANGED 1`; doom: `SAME 388 / REMOVED 165 / ADDED 955` (= CLI); no functions.csv: `DIFF FAILED // NOT FOUND ... HINT: run the analysis first`; relative or empty: `give both analysis folders as absolute paths`. Two versions of one binary always land in `diff\<key>--<key>` (a second pair overwrites the first) |
| 44 | GUI: feature off (`--features extraction,sorting,merger`) | | PROVEN | TARGETS: `ANALYSIS IS OFF ... not because anyone judges what you analyse. TURN ON` (TURN ON not clicked: it would install tools), bar `ANALYSIS IS OFF (SETTINGS)`, ANALYZE and the row buttons disabled; API run and open: `refused static analysis is off` with the hint |
| 45 | GUI: ANALYZE on the .NET, Lua, rpyc and gdscript targets | | PROVEN | RESULT notes `3 C# files (project mode)`, `2/2 chunks`, `1/1 scripts`, `2/2 scripts, bytecode 4.3.0`; `Inventory.cs`, `init.lua`, `script.rpy`, `main.gd` byte-identical to the CLI's; the .NET RESULT lists only `Assembly-CSharp.csproj` (D9) |
| 46 | analysis.memory (Ghidra's dump loader) on a minidump of my own program (`MiniDumpWriteDump`, 10 MB) | PROVEN | | target `27480-dmp`, `memory_image`, `memory dump 27480.dmp`; 9 min 23 s; 12,653 functions, `strings.txt` holds `"ViWo proof banner..."` at `7ff68a96a000` (the module's load address); 5 min with no progress line during the export (D10) |
| 47 | The static arm never runs the game | PROVEN | | 622 samples (every 100 ms) of the process list during a Ghidra, a DIE and an emulate run: no `chocolate-doom*`/`viwo_test` process; Unicorn emulates, never starts the exe |
| 48 | GPL engine never loaded into ViWo | PROVEN | | after a GUI emulate run, the server process (pid 20828) has 55 modules, none `unicorn`/`angr`/`z3`/`pyvex` |
| 49 | GUI: timeout through RUN OPTIONS (`timeout_s=5`, endless loop) | | PROVEN | the run ended after 5.9 s with `Analysis failed: the analyzer timed out or was cancelled`; no `emulate.py` process left |
| 50 | `--json` envelopes | PROVEN | N/A | `{"ok": false, ..., "error": {"code": "not_found", ..., "hint": "targets: viwo-test-exe"}}`; success `{"ok": true, "data": {"target": ...}}` |
| 51 | Handoff after ViWo is killed hard (`Stop-Process -Force` on `viwo analyze --open`) | FAILED (limitation) | | the Ghidra GUI (pid 26228) still ran 3 s later (killed by hand): the child is reaped by `atexit` only (D11) |
| 52 | Output only under `.analysis/<backend>/<key>/` (+ `<workspace>.ghidra/`), emptied on a rerun | PROVEN | PROVEN | CLI workspaces hold only `.analysis` after the runs (the lock folder is removed); the server's holds `.analysis` + `.viwo-workspace`; a rerun with a bad option emptied the earlier `arg0.bin`/`result.json` (doc 6.5); a cancelled GUI run left its 955 KB input copy in `home\viwo-data\tmp\viwo-analyze-r3edgejv` (no owner record; the next run's sweep removes it after its grace time) |

## Defects
D1. (moderate) `--slot` errors hide the cause. `viwo/core/analysis/__init__.py:121-122` (`_pick`): any
`--slot` whose binding is unbound, that does not take the kind, or does not exist answers
`unavailable: no analyzer slot for native_binary targets yet`. Steps: an ini with `die =
C:/nowhere/diec.exe`, `viwo analyze <game> --target <exe> --slot analysis.protector --workspace W`;
or `--slot analysis.symbolic` with angr not installed (it is `on_demand`, so this is the normal
first-run state). Expected (doc 6.2, owner's "never silent", SQC-AN-05 step 3 for the own slot):
the missing tool named with `viwo install die` / `viwo install angr`; an unknown slot named as
unknown. Got: the same misleading sentence for all three; for SOLVE the user is never told how to
get angr (the GUI shows no SOLVE button at all while angr is missing).

D2. (low) A bad emulate/solve request is a `failed` with the exception class in it.
`viwo/core/analysis/emulate.py:68` calls `worker_spec` inside `analyze`, so its
`ViwoError("invalid_request", ...)` is caught by `viwo/core/pipeline/failover.py:56-57` and becomes
`failed: ViwoError: give the routine's address: start=0x...` (exit 1, the hint with the option
list dropped). Expected (SQC-AN-10 step 4): `invalid_request: give the routine's address:
start=0x...`. It also leaves an empty `.analysis\unicorn-emulate\<key>\` (the folder is emptied
before the check), and the same text shows in the GUI toast.

D3. (moderate) Targets whose keys collide are dropped without a word. `viwo/core/analysis/__init__.py:92`
(`out.setdefault(target.key, target)`) with keys made from the file name only
(`contracts/analysis.py:23-25` for generic, `plugins/dotnet/__init__.py:113` `stem.lower()`).
Steps: a folder with `Game.exe` and `bin\Game.exe` (a launcher and the real exe: a common
layout), or `a b.exe` + `a-b.exe`, or .NET `Foo.dll` + `foo.exe`; `viwo analyze <folder> --list`.
Got: one target per pair, `problems: []`, the same in ANALYSIS. Expected: every executable up to
two folders down (doc 6.1 generic row) or a note naming what was left out (never silent). The
user cannot analyse the second binary at all.

D4. (low) Caps drop targets unsaid. `viwo/plugins/generic/__init__.py:43` (`[:50]` exes) and
`:15-19` (`[:2000]` files, `chunks[:500]` paths while the label counts all). Steps: 60 exes ->
50 targets, nothing said; 600 Lua chunks -> label `600 Lua bytecode chunk(s)`, run `decompiling
500`, note `500/500 chunks`. Expected: the rest counted in a note, as the android plugin does
(doc 6.1 android row).

D5. (low) `--timeout` (and `timeout_s`) is ignored by GDRE and unrpyc: `viwo/plugins/godot/gdscript.py:65-67`
and `viwo/plugins/renpy/decompile.py:71` pass a fixed `timeout=3600`. Steps: `viwo analyze
<gdc folder> --target gdscript --timeout 1` ran 3.5 s and succeeded (ilspycmd with the same
flag stopped at 1.9 s). Expected: `viwo analyze --timeout` applies to the analyzer (doc 6.4,
`viwo analyze -h`). The same two runs relay no tool line (no `on_line`), so a long GDRE/unrpyc
run shows only its first line.

D6. (low) A failing tool's message is the raw last 400 characters of its output
(`viwo/core/analysis/_process.py:21`): Cpp2IL on the stand-in fixture ends
`viwo: failed: ean allowUserToInputAddresses) in C:\Users\Sam\...Program.cs:line 608 ... Waiting
for you to press enter - feel free to copy the error...`; Ghidra on a stand-in `.so`:
`failed: ssAnalyzer) ERROR REPORT: Import failed ...`. The cause line
(`LibCpp2ILInitializationException ... EndOfStreamException`) is in the relayed log, not in the
error the CLI/GUI ends with.

D7. (blemish) GUI gaps around a missing analyzer: the jar row reads `NO ANALYZER YET` and the
bar `NO ANALYZER FOR DEMO.JAR YET` without naming jadx or `viwo install jadx` (the CLI does);
its kind badge is the raw `jvm_bytecode` (`viwo/web/js/views/analysis.js:13` KIND has no entry);
any `unavailable` result says `Install the tool in SYSTEM (Ghidra + JDK)` whatever the tool
(`analysis.js:149`); a missing game folder shows `HINT: an absolute path` under an absolute path.

D8. (moderate, GUI) A user's CANCEL is reported as a failure. Steps: ANALYSIS, ANALYZE
`chocolate-doom.exe`, CANCEL after 20 s. Got: the tool tree ends (good) and JOBS lists the job
`CANCELLED`, but ANALYSIS shows `RUN FAILED / ANALYSIS FAILED`, an ERROR toast `Analysis failed:
the analyzer timed out or was cancelled`, and the JOBS detail reads `ANALYSIS CANCELLED // IT DID
NOT WORK ... code: failed`. Expected (SQC-AN-03 step 3, CHANGELOG 1.46.2): cancelled. Suspected:
`viwo/core/analysis/_process.py:19-20` reports a cancel as FAILED with code `failed`; the job state
is fixed to `cancelled` but its error code is not, and `analysis.js:148` keys on `err.code ===
"cancelled"`. The CLI's own text for a timeout or cancel is the same ambiguous sentence with no
next step (e.g. raise `--timeout`).

D9. (blemish) `record.json` `artifacts` and the GUI RESULT list only the files at the top of the
output folder (`viwo/core/analysis/__init__.py:207`): an ilspycmd run of 3 `.cs` files says `1
ARTIFACT(S)` (`Assembly-CSharp.csproj`). Same-named Lua chunks of two folders come out as
`init.lua` and `1-init.lua` with nothing recording which is which.

D10. (blemish, never silent) Long silent stretches: the minidump run printed nothing but Ghidra
warnings for 5 min during `ViwoExport` (decompiled.c 23.9 MB); unluac over 500 chunks prints one
line for the whole run. Owner's rule "always say what and where".

D11. (low) A handoff child outlives a ViWo that is killed (not exited): `viwo/os/_shared.py:23-32`
reaps `CHILDREN` in `atexit` only (no job object). Steps: `viwo analyze ... --open`, then
`Stop-Process -Force` on ViWo: Ghidra keeps running. Doc 8.3a: "it is killed when ViWo exits".
Ctrl+C of the CLI and of `viwo serve` do end it (rows 25, 37).

D12. (blemish) VERSION DIFF writes to `.analysis/diff/<old key>--<new key>/`; for its own use case
(one binary, two game versions, same key) every pair lands in `viwo-test-exe--viwo-test-exe` and
overwrites the last one (`viwo/api/handlers_analysis.py:92`; the CLI default sits under NEW's
workspace, so it collides only within one workspace).

Notes (not defects): N1. CONTINUE IN GHIDRA showed Ghidra's `Tip of the Day` window: the user's
`%APPDATA%\ghidra\ghidra_12.2_PUBLIC\preferences` holds `SHOW_TIPS=true` (written by Ghidra when a
tip window was once closed with the box ticked); ViWo keeps an existing answer as the user's
(doc 8.3a), so this follows the contract, but it means one Ghidra tips dialog closed by hand is
enough to bring the window back on every handoff. N2. Ghidra writes its own logs, caches and
preferences under `%APPDATA%\ghidra` and `%LOCALAPPDATA%\ghidra`. N3. The main checkout's
`third_party\unicorn` and `angr` carry `.viwo-pin` marks without `@python3.10`, and angr's
extension modules are `cp313`: ViWo's own lookup (`core/workers.py:46-50`) treats both as not
installed on this 3.10 interpreter; they were reached here through `[tools]` lines only.

## Not provable on this machine
- jadx (`analysis.jvm`): not in the main checkout's `third_party\`; proving it needs `viwo install
  jadx` (a download). Only its missing-tool message was checked.
- angr on ViWo's own interpreter (3.10): the pinned folder is built for CPython 3.13 (run by
  3.10: `SyntaxError: invalid syntax (graph.py, line 17)`, said as `failed: error: ...`); a 3.10
  install needs `viwo install angr` (download). The worker itself was proven with Miniconda's
  Python 3.13 (row 13).
- Cpp2IL on a real IL2CPP build (Unity game or APK): none on this machine; only the fixture's
  stand-ins (the tool starts and fails on them, as SQC-AN-13 says).
- DIE naming a packer or protector: no packed binary or packer (UPX, Themida, VMProtect) here.
- Real `luac` chunks and a Ren'Py-compiled `.rpyc`: no luac or Ren'Py SDK; both were built by hand
  (Lua 5.1 assembled byte by byte, the `.rpyc` as a pickle of fake `renpy.ast` nodes).
- ANALYSIS > TURN ON (feature switch): not clicked, it would start the feature's tool install job.

## How it was run
- Interpreter: `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe` (3.10.6),
  cwd the worktree `viwo-a1` at 603e5b5 (v1.46.12).
- ini: `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p10\home\startup.ini`: features
  `extraction, sorting, merger, analysis`, `auto_install = off`, `[tools]` lines to the main
  checkout's `third_party\` (ghidra analyzeHeadless.bat, jdk java.exe, ilspycmd, dotnet, cpp2il,
  unluac as `java -jar`, unrpyc as `python unrpyc.py`, gdre, die `diec.exe`, unicorn as
  `python -I <worktree>\viwo\data\workers\emulate.py --lib <main>\third_party\unicorn`).
  `angr313.ini` (`base = startup.ini`) adds `angr = "C:/Miniconda3/python.exe" -I
  <worktree>\viwo\data\workers\symbolic.py --lib <main>\third_party\angr`; `missing.ini` points
  ghidra, die and unluac at `C:/nowhere/...`.
- Tool versions: Ghidra 12.2 on Temurin JDK 25.0.5+8, ilspycmd 11.2.0.10050 on .NET 10.0.14,
  Cpp2IL 2022.1.0-pre-release.21, unluac 1.2.3.569, unrpyc 2.0.4 (prints v2.0.3), GDRE 2.7.4,
  DIE 3.21, Unicorn 2.1.4, angr 9.2.223.
- Inputs (all under `p10\games\`): `cgame\viwo_test.exe` from `viwo_test.c` (MinGW-w64 gcc 15.2,
  `gcc -O1 -fno-inline`; exports `viwo_add_scaled` a*3+b, `viwo_xor_decode` buf[i]^=key+i,
  `viwo_check_key` "ViWo" -> success block at 0x1400014e0, `viwo_ticks` calls GetTickCount);
  `cgame2` the same with `a * 5 - b`; `spin\spin.exe` (an endless loop); `csgame` (csc 4.x:
  `ProofGame.exe`, `Assembly-CSharp.dll`); `gdgame` (`gdre_tools --headless --compile=main.gd
  --compile=player.gd --bytecode=4.3.0`); `luagame` (`make_lua.py`, Lua 5.1 by hand, plus a text
  `plain.lua`); `rpygame\game\script.rpyc` (`make_rpyc.py`); `jgame\demo.jar` (pinned javac/jar);
  `make_odd.py`: `odd names é ü`, `collide`, `many-exes` (60), `many-lua` (600),
  `dumps\<pid>.dmp` (`MiniDumpWriteDump` of `viwo_test.exe` sleeping); fixtures
  `build_fixtures.py --only android-il2cpp defold`, then `viwo extract ...\android-il2cpp\apk`.
- CLI: `& <python> -m viwo --ini <ini> analyze <game> --list | --target K --workspace W [--slot S]
  [--set k=v] [--timeout N] [--open [H]]` and `viwo diff OLD NEW [--out D]`, from the worktree.
  Ctrl+C: `ctrlc.py` runs ViWo in a console of its own (`Start-Process`) and calls
  `GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0)` after N s; the tree is sampled every 0.5 s from
  `Win32_Process`. Game hashes: `hashdir.ps1` (sha256 of every file, before and after).
- GUI: `viwo serve --no-browser --port 8291` (run under `ctrlc_flag.py` so it can be Ctrl+C'd),
  headless Edge 158 `--remote-debugging-port=9351 --user-data-dir=p10\edge`; `ui\drv.mjs` evaluates
  step scripts (`ui\s1.js`..`s10.js`, with `pre.js`) in the page: they type into `#an-game`,
  click LIST TARGETS / ANALYZE / CANCEL / DETECT IT EASY / UNICORN EMULATE / CONTINUE IN GHIDRA /
  HOW TO: GHIDRA / COMPARE, fill `#an-opts`, and read the view's text, toasts and JOBS. The
  busy check and the feature-off API checks call the page's own `api.js` (no token otherwise).
- Scratch `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p10\` (emptied at the end).
