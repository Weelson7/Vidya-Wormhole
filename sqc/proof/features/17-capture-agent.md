# Dynamic arm capture and runtime agents: proof at v1.46.10 (2026-12-03)
Scope: `viwo capture` (RenderDoc, slot `capture.gpu`): POLICY -> CAPTURE -> HARVEST -> GATHER ->
DIFF -> REPORT, the unattended frame, what is harvested and whether it is right, the diff
against static extraction, the warnings model (doc 11.1), timeout, cancel, a game that does not
start, a missing tool; `viwo agent` (doc 11.3, `runtime.unreal` UE4SS, `runtime.unity`
BepInEx): install into a patched copy, pre-answered first run, progress every 30 s, stop at
finish or `--timeout`, outputs into the workspace, unfinished runs, `notCopied`, an engine with
no agent. GUI: CAPTURE and RUNTIME > RUNTIME AGENT, progress, result, CANCEL. Out of scope: dump,
trace, hook, profile, record, attach, isolation (other features). Games: a copy of Chocolate Doom
3.1 + Freedoom 2 in scratch; Team Fortress 2 (Steam). No Unity or Unreal game may be launched
here: the agents are proven on game folders built to look like one, with stand-in executables
written for this proof (said per row).

## Verdict
PROVEN WITH DEFECTS. CLI: an unattended capture of a D3D11 game works end to end and its harvest
is right (counts equal RenderDoc's own), the policy is warnings plus one opt-in as promised, and
the agent flow (copy, install, wait, progress, timeout, collect) works on stand-in games; but a
game that does not start, crashes or uses Direct3D 9 is waited on for 2+ minutes and never
named, the game's own writes into its folder are not put back (TF2 left 4 new files), agent runs
are not locked, a reused copy goes stale and hands back an earlier run's files, and an Unreal
launcher leaves the game running. GUI: CAPTURE and RUNTIME run the same jobs with the same files,
but a cancelled run is shown as FAILED (capture) or COMPLETE (agent), the step strip shows GATHER
skipped, and the result badge always says GAME FOLDER RESTORED.
Counts: 43 rows; CLI: 25 proven (several with blemishes), 8 failed, 1 not provable here; GUI: 5
proven, 4 failed (rows 19, 7g, 33, 35, 36 and 6g, 12g, 20g, 29g; the GUI counterparts of rows 2,
3, 5 and 11 are covered by rows 19, 35 and 36). An empty GUI cell means not run in the GUI.
Agents were proven on stand-in executables only (see "Not provable").

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | `capture -h`, `agent -h`: every option listed | PROVEN | N/A | capture: game, `--exe`, `--workspace`, `--confirm`, `--auto SECONDS` (default 30, 0 = F12), `--json/--quiet/--verbose`; agent: game, `--exe`, `--workspace`, `--copy`, `--timeout` (600). No option passes arguments or environment to the game (see D3) |
| 2 | Switch off: refused, nothing written | PROVEN | | `--features extraction`: `viwo: refused: the dynamic arm is off`, hint `add capture to [startup] features in the ini (SETTINGS)`, exit 3; workspace not created |
| 3 | No confirmation: `needs_decision` with the text | PROVEN | | exit 2, hint = the confirmation text + `; the network is reachable: go offline before launching if the game allows it`; workspace not created, `confirmed.json` not written |
| 4 | Bad input refused | PROVEN (blemish) | | exe outside the game, exe missing inside it, exe = the folder: all `viwo: refused: the executable must be a file inside the game folder`, exit 3, no hint (a missing file is not called missing); game missing: `not_found: game folder not found: ...`, exit 1; workspace inside the game: `refused: the workspace (...) is inside the game folder (...)`, hint `choose a location outside the game`; a folder with the user's own file: `refused: ...userfiles is not empty and is not a ViWo workspace`, the file untouched |
| 5 | Anti-cheat marker: a warning, never a gate | PROVEN | | fixture `capture\anticheat` (`EasyAntiCheat\`): `[CAPTURE:WARN] anti-cheat present: Easy Anti-Cheat (EasyAntiCheat). ViWo does not evade it: ...` and the launch went ahead |
| 6 | A game that does not start | FAILED (D2) | | fixture's 66-byte `Game.exe` (`MZ` + spaces), `--auto 3`: `Launching Game.exe under RenderDoc ...`, `Trigger helper exit 0; stopped Game.exe`, `viwo: failed: the trigger helper took no capture`, exit 1 after **129 s**; the cause (the exe never ran) is not said, and the waiting goes on 120 s after the delay |
| 7 | Unattended capture on a real game (Chocolate Doom, D3D11) | PROVEN | | `SDL_RENDER_DRIVER=direct3d11` in the environment, `--auto 10`: `Launching ...`, `Trigger helper exit 0; stopped chocolate-doom.exe`, `Harvested viwo_frame356.rdc: ok`, `Captured 7 file(s), 7 new vs static`, exit 0 after 22 s; no game, renderdoccmd or qrenderdoc left; game copy 38/38 files identical |
| 8 | What is harvested is right | PROVEN | | `rdc\viwo_frame356.rdc` (1,265,846 B), `png\tex_57/69/71/437.png`, `txt\shader_35_vertex.txt`, `shader_38_pixel.txt` (`ps_4_0` disassembly). RenderDoc's own replay of the frame (`qrenderdoc --py rdcount.py`): `driver D3D11`, 4 textures (57 1920x1080, 69 320x200, 71 1600x1200, 437 320x200, all B8G8R8A8) = the 4 PNGs, 2 draws (`ID3D11DeviceContext::Draw()`, 6 vertices each), shaders 35 (vertex) + 38 (pixel) = the 2 texts. Pillow decodes all 4 PNGs at those sizes; `tex_57.png` is the Freedoom Phase 2 title screen as shown. 7 provenance lines `capture:renderdoc:20261203-100922:...`, each file's sha256 matches |
| 9 | Meshes | N/A | N/A | the harvest writes textures and shader disassembly only (doc 11.2 promises no meshes); RenderDoc saw 4 buffers (the vertex data of the 2 quads), none harvested |
| 10 | Diff against static extraction | PROVEN (D5) | | `extract` of the copy into `ws\c12` (3,598 files, `png\TITLEPIC.png`), then a capture into it: `7 new vs static`: the captured title screen `tex_69.png` is not matched to `TITLEPIC.png` (same picture, palette rounding: every channel within 3, 63,456 of 64,000 pixels differ, so the bytes differ). A second capture into the same workspace: `"alreadyStatic": 6, "newVsStatic": 1` (only the `.rdc` new): the 6 were found by the **first capture**, not by static extraction (D5) |
| 11 | Missing tool | PROVEN | | no `[tools]` renderdoccmd/rdpython: `viwo: unavailable: no capture backend`, hint `install RenderDoc (MIT) for runtime capture`, exit 1; only `rdpython` missing: the same words (RenderDoc's Python is not named) |
| 12 | Ctrl+C mid-capture (CLI) | PROVEN | | Ctrl+C in the CLI's console 8 s in (`ctrlc.py`): `viwo: cancelled: stopped by Ctrl+C`, exit 130 at 8.4 s; no chocolate-doom, renderdoccmd or qrenderdoc left; the workspace holds only its marker; no staging folder left in `data\tmp` |
| 13 | Attended mode (`--auto 0`, F12) | NOT PROVABLE HERE (F12 needs the game window focused; a background process cannot give it focus) | | F12 sent by `keybd_event` twice, game not in front: no capture; the game ended by hand: `viwo: failed: '...\chocolate-doom.exe' finished executing.` (renderdoccmd's own last line; ViWo does not say that no capture was taken, D6), exit 1, nothing left running |
| 15 | Second capture into the same workspace at once | PROVEN | | 3 s after the first: `viwo: busy: workspace ...\c17 is locked by another ViWo process, which still runs`, hint names the lock; the first ended normally (7 files) |
| 16 | Two captures into two workspaces at once | PROVEN | | 5 s apart: both `Harvested ...: ok`, 7 files each, each frame in its own workspace (`viwo_frame538.rdc`, `viwo_frame536.rdc`); nothing left running |
| 17 | Spaces and non-ASCII in paths | PROVEN | | game `p17\games\Dööm spaß ü`, workspace `p17\ws\wö rk ß`: `Captured 7 file(s)`, exit 0, all 7 files and the record there |
| 18 | Steps said on the console | PROVEN (blemish) | | stages printed: `CAPTURE` (launch, trigger), `HARVEST`, `REPORT`; POLICY, GATHER and DIFF run but are not said as steps (only the warnings and the final count) |
| 14 | A D3D9 game (SDL's default renderer) | FAILED (D2) | | Chocolate Doom without `SDL_RENDER_DRIVER`, `--auto 10`: `Trigger helper exit 0`, `viwo: failed: the trigger helper took no capture` after 133 s; nothing says RenderDoc cannot capture Direct3D 9 (doc 13: "no D3D9/10") |
| 19 | GUI CAPTURE: the view, CHECK, warnings, confirmation | N/A | PROVEN (blemish D12) | headless Edge, `#capture`: controls `HOW TO: RENDERDOC`, `cap-game`, BROWSE, `cap-exe`, BROWSE, `cap-auto` (number), CHECK, CANCEL (hidden), `LAUNCH + CAPTURE` (disabled: `ENTER THE GAME FOLDER`, then `PRESS CHECK`, then `CONFIRM FIRST`); CHECK -> `// WHAT YOU SHOULD KNOW (1)`, `WARNING the network is reachable: ...`, checkbox `cap-confirm` `I confirm: my own install, ...`. The Doom copy was confirmed already (`confirmed.json`, by the CLI), yet the view asks again, before every run |
| 7g | GUI unattended capture of Doom | N/A | PROVEN (D4, D12) | `--auto` 10, confirm, LAUNCH: run panel lines `Launching chocolate-doom.exe under RenderDoc; one frame captured after 10 s` (1.0 s), `Trigger helper exit 0; stopped ...` (14.8 s), `Harvested viwo_frame351.rdc: ok`, `Captured 7 file(s), 7 new vs static` (20.5 s); `COMPLETE 7 FILES · 7 NEW VS STATIC 00:20.4`; stats `1 CAPTURES, 1 HARVESTED OK, 7 GATHERED, 7 NEW VS STATIC, 4 EVENTS, 0 WARNINGS`; RESULT `GATHERED 7, NEW VS STATIC 7, ALREADY STATIC 0, BACKEND RENDERDOC`, NOTES = the 2 warnings; toast `Captured 7 file(s), 7 not seen by static extraction.`; the 4 thumbnails load through `/preview/` at 1920x1080, 320x200, 1600x1200, 320x200; the same 7 files as the CLI in the server's workspace. Step strip: `POLICY, RESTORE skipped, CAPTURE, HARVEST, GATHER skipped, DIFF, REPORT`: GATHER is shown skipped though 7 files were gathered; the badge says `GAME FOLDER RESTORED` though nothing was restored (D4) |
| 12g | GUI cancel of a capture (view's CANCEL and JOBS' CANCEL JOB) | N/A | FAILED (D13) | CANCEL in the action bar 6 s in (auto 30): `Trigger helper exit -9; stopped chocolate-doom.exe` 2.7 s later, no game/renderdoccmd/qrenderdoc left, no file gathered; but the view says `FAILED`, `CAPTURE FAILED`, `the trigger helper took no capture`, next `No capture was taken, or the game did not start: press F12 in the game before quitting it.`, toast `Capture failed: ...`. JOBS lists the same job `CAPTURE CANCELLED` with `code: failed`. Through the RUNNING chip -> JOBS -> `CANCEL JOB`: `CAPTURE CANCELLED` 0.8 s later, processes gone; back in CAPTURE the view again shows `FAILED` and the F12 advice |
| 33 | GUI RUN AGENT (stand-in IL2CPP) | N/A | PROVEN (blemish) | RUNTIME > RUNTIME AGENT controls: `rt-game`, BROWSE, `rt-exe`, BROWSE, RUN AGENT (no timeout and no copy field: the API takes neither, 600 s fixed). Lines `Copying the game to ...\home\data\workspace.agent-copy`, `Copied game files: 6`, `Installing ...`, `Running MyGame.exe ...` (1.0 s), `Waiting for bepinex-agent: 30 / 600 s` (31.2 s), `Collected 3 file(s) ...` (35.8 s); `COMPLETE AGENT DONE 00:35.8`, RESULT `AGENT bepinex-agent, FINISHED true, COPY ..., OUTPUTDIR ...`, OPEN FOLDER, toast `agent finished.`; the 3 files in the server workspace's `.runtime\agent\bepinex-agent`. The result does not list the collected files (the CLI does) |
| 20g | GUI: an engine with no agent | N/A | FAILED (D14) | Doom copy: `AGENT FAILED // TOOL NOT INSTALLED`, `no runtime agent for this game (doom)`, `HINT: Unity (BepInEx) and Unreal (UE4SS) have one`, next `A tool this needs is missing. Install it with one click in SYSTEM, then try again. Open SYSTEM →`: no tool can be installed for Doom |
| 29g | GUI: CANCEL JOB on an agent run | N/A | FAILED (D13) | stand-in writing 2 dlls without the ready line: chip `RUNNING RUNTIME AGENT` -> JOBS -> CANCEL JOB: `RUNTIME AGENT CANCELLED` 2.9 s later, MyGame.exe gone; RUNTIME shows `COMPLETE AGENT DONE`, `FINISHED false`, warning `... did not finish (the game closed, the run was cancelled or 600 s passed): what it wrote so far was kept` |
| 34 | Two agent runs into one workspace at once | FAILED (D15) | | 3 s apart, same workspace: no `busy`; the second reused the first's copy (`Installing ...` while the first game ran from it), two MyGame.exe ran from one copy, both ended `finished: true` at 10:31:24 on the first run's ready line (the second's own game was due at 10:31:27) |
| 35 | Warnings: online title, ToS-sensitive plugin, anti-cheat service running | PROVEN | PROVEN | CLI (no `--confirm`, nothing launched): `online/competitive title: Apex Legends (online). ...`; Overwatch fixture: `online/competitive title: Overwatch (online only). ...` + `terms-of-service-sensitive plugin: overwatch`; a process of mine named `beservice.exe` running: `anti-cheat service running now: BattlEye service`. GUI CHECK shows the same lines as `WARNING ...` (2, 2, 3 and 2 items); a missing folder: `CHECK FAILED // NOT FOUND Game folder not found: ...`. TF2: only the network warning (VAC is in no list) |
| 36 | GUI: RenderDoc missing, switch off | N/A | PROVEN | server on an ini without the RenderDoc lines: `RENDERDOC NOT INSTALLED The capture needs renderdoccmd and its Python. SYSTEM installs the pinned release with one click. Open SYSTEM →`, LAUNCH disabled `RENDERDOC NOT INSTALLED (SYSTEM)`. Server with `--features extraction`: `RUNTIME CAPTURE IS OFF ... TURN ON`, LAUNCH disabled `CAPTURE IS OFF (SETTINGS)`; RUN AGENT: `AGENT FAILED // REFUSED the dynamic arm is off`, hint `add capture to [startup] features in the ini (SETTINGS)` |
| 6g | GUI: an exe that cannot start | N/A | FAILED (D2) | fixture `capture\clean\Game.exe`, delay 1: `Launching Game.exe ...` at 1.0 s, nothing more until `Trigger helper exit 0; stopped Game.exe` at 124.7 s, `CAPTURE FAILED 02:04.5`, `the trigger helper took no capture`, next `... press F12 in the game before quitting it.` (an unattended run) |
| 37 | Team Fortress 2 (real game, Steam not running) | FAILED (D2, D4) | | `capture "...\Team Fortress 2" --exe ...\tf_win64.exe --confirm --auto 30`: tf_win64.exe ran under RenderDoc for about 22 s, then `steamerrorreporter64.exe` appeared and the game was gone (Steam wrote `Steam\dumps\crash_tf_win64.exe_20261203103237_1.dmp`); ViWo went on waiting and ended at 158 s with `viwo: failed: the trigger helper took no capture`, no word of the game ending. Again with `--auto 8` (the frame asked for while the game ran): no capture, game gone at about 25 s (second crash dump), ViWo failed at 132 s. Nothing of ViWo's left running; Steam was never started. The game folder is NOT byte-identical: 1,458 files unchanged, 4 new files written by the game itself while ViWo ran it in place (see D4) |
| 38 | Agent through an Unreal launcher exe | FAILED (D16) | | stand-in `Proj.exe` that starts `Proj\Binaries\Win64\Proj-Win64-Shipping.exe` and exits (what an Unreal launcher does; SQC-DYN-04 names the launcher `Void's Cave.exe`): `Running Proj.exe until ue4ss-agent is done`, then at once `viwo: failed: ue4ss-agent did not finish (the game closed, the run was cancelled or 60 s passed) and wrote nothing`, exit 1 within a second; the shipping exe (UE4SS installed next to it) **kept running** after ViWo ended (ended by hand, pid 26896) |
| 20 | Agent: an engine with no agent | PROVEN | | Doom copy: `viwo: unavailable: no runtime agent for this game (doom)`, hint `Unity (BepInEx) and Unreal (UE4SS) have one`, exit 1, no copy, no workspace |
| 21 | Agent: switch off | PROVEN | | `--features extraction`: `refused: the dynamic arm is off`, exit 3 |
| 22 | Agent: exe outside the game, copy inside the game | PROVEN | | `invalid_request: ...chocolate-doom.exe is not inside the game folder ...unity-il2cpp`, hint `give the game's own executable; ...`, exit 2; `--copy <game>\copy`: `refused: the patched copy (...) is inside the game folder (...)`, exit 3; neither made a copy |
| 23 | Agent: BepInEx (IL2CPP) install, run, collect | PROVEN (stand-in exe) | | stand-in folder `unity-il2cpp` (MyGame.exe = `standin.exe`, GameAssembly.dll, UnityPlayer.dll, `MyGame_Data\globalgamemanagers`, `il2cpp_data\Metadata`; detected `unity 0.92`): `Copying the game to ...\a01.agent-copy`, `Copied game files: 6`, `Installing bepinex-agent ...`, `Running MyGame.exe until bepinex-agent is done`, `Collected 3 file(s) into ...\a01\.runtime\agent\bepinex-agent`, `finished: true`, exit 0 after 10 s. In the copy: `winhttp.dll`, `doorstop_config.ini`, `BepInEx\core`, `BepInEx\config\BepInEx.cfg` = `[Logging.Console] Enabled = false`, `.viwo-patched\`; the game started with `-screen-fullscreen 0 -screen-width 640 -screen-height 360` (recorded by the stand-in). Game folder 6/6 files identical. A real IL2CPP game was not run |
| 24 | Agent: UE4SS (Unreal) install, run, collect | PROVEN (stand-in exe) | | stand-in `unreal\Proj\Binaries\Win64\Proj-Win64-Shipping.exe` + `Content\Paks\*.pak` (detected `unreal 0.92`): `finished: true`, `Mappings.usmap`, `UE4SS_ObjectDump.txt`, `UE4SS.log` collected, exit 0 after 7 s. In the copy's Win64: `dwmapi.dll`, `UE4SS.dll`, `UE4SS-settings.ini` with `ConsoleEnabled = 0`, `GuiConsoleEnabled = 0`, `GuiConsoleVisible = 0`; `Mods\mods.txt` every bundled mod `: 0`, `ViwoDump : 1`; `main.lua` = `ExecuteWithDelay(20000, ...) DumpUSMAP, DumpAllObjects, io.open("viwo-done.txt")`; args `-windowed -ResX=640 -ResY=360`. Game folder 4/4 identical. Whether UE4SS 3.0.1 really runs this Lua in a game: not shown (no Unreal game may be run) |
| 25 | Agent: progress every 30 s | PROVEN | | agent finishing at 70 s, `--timeout 100`: `10:21:50 Waiting for bepinex-agent: 30 / 100 s`, `10:22:20 Waiting for bepinex-agent: 61 / 100 s`, then `Collected 3 file(s)` at 10:22:30 |
| 26 | Agent: stopped at `--timeout`, unfinished run with files | PROVEN (blemish D9) | | `--timeout 20`, agent wrote 2 dlls and a log without the ready line: warning `bepinex-agent did not finish (the game closed, the run was cancelled or 20 s passed): what it wrote so far was kept` (console, `viwo: warning:`, `warnings`), `finished: false`, 3 files collected, exit 0; game process ended |
| 27 | Agent: unfinished, nothing written; game that exits at once | PROVEN (blemish D9) | | `--timeout 15`, nothing written: `viwo: failed: bepinex-agent did not finish (the game closed, the run was cancelled or 15 s passed) and wrote nothing`, hint `let the game run until the agent is done, or raise --timeout`, exit 1 at 16 s. Game exiting at once, `--timeout 60`: the same text with `60 s passed`, exit 1 **after 2 s**: ViWo knows the game closed but names three possible causes and a timeout that did not pass |
| 28 | Agent: `notCopied` | PROVEN (blemish) | | `MyGame_Data\locked.bin` held open with no sharing by another process: `1 item(s) not copied: locked.bin (Permission denied)` (warn event), `"notCopied": ["locked.bin (Permission denied)"]`, run finished; the entry gives the file name, not its folder; it is not in `warnings`, so the CLI's closing `viwo: warning:` lines do not repeat it |
| 29 | Agent: Ctrl+C mid-run (CLI) | PROVEN | | 6 s in: `viwo: cancelled: stopped by Ctrl+C`, exit 130 at 6.3 s; no MyGame.exe left |
| 30 | Agent: a reused copy | FAILED (D7, D8) | | rerun into `ws\a01` after `mode.txt` changed in the game: no `Copying` line, the copy keeps the old `mode.txt` (a changed game is not carried into a reused copy, and the reuse is not said). Rerun where the agent writes nothing: `files: [Assembly-CSharp.dll, UnityEngine.CoreModule.dll]` stamped 10:23:30, from the run before (10:23:44 start), reported as `what it wrote so far was kept`, exit 0 |
| 31 | Agent: a Mono build | FAILED (D10) | | `unavailable: bepinex-agent: a Mono build: its assemblies are in the files already (analysis.dotnet)`, exit 1, but only after `Copying the game to ...\a09.agent-copy` (a full copy, left on disk, not said) |
| 32 | Agent: exe missing inside the game | FAILED (D11) | | `--exe <game>\Nope.exe`: full copy, BepInEx installed, then `viwo: internal: FileNotFoundError: [WinError 2] The system cannot find the file specified`, hint `run viwo diag ...`, exit 1; copy left |

## Defects
Most severe first.

- **D4 (high) The game's own writes during a capture are neither put back nor (on a failed run)
  said; the UI promises the opposite.** Steps: `viwo capture "<Steam>\Team Fortress 2" --exe
  ...\tf_win64.exe --confirm --auto 30`; hash the folder before and after. Got: 4 new files in
  the game folder (`steam_appid.txt`, `tf\cfg\config.cfg`, `tf\cfg\sixense_bindings.cfg`,
  `tf\trainingprogress.txt`), the run `failed` with no word of them. Stand-in that writes
  `written-by-game.cfg` next to itself: the same (file stays, nothing said). Expected: CAPTURE
  says `GAME FOLDER RESTORED: anything the capture agent writes next to the game is journaled and
  put back` (`viwo/web/js/views/capture.js:36`) and the result badge always reads `GAME FOLDER
  RESTORED` (`capture-result.js:39`: `res.gameUnchanged` is never sent); CLAUDE.md "never
  silent". Code: the game runs in its own folder (`viwo/core/capture/__init__.py:98`), there is no
  journal, and the change check runs only after a successful `_run` (`__init__.py:126-133`).
- **D16 (high) An Unreal launcher exe ends the agent run at once and leaves the game running.**
  Steps: stand-in `Proj.exe` that starts `Proj\Binaries\Win64\Proj-Win64-Shipping.exe` and exits;
  `viwo agent <game> --exe <game>\Proj.exe ...`. Got: `failed: ue4ss-agent did not finish ... and
  wrote nothing` within a second; the shipping exe (with UE4SS) kept running after ViWo ended.
  Expected (doc 11.3): run the copy as a tracked child until the agent is done, then stop it.
  SQC-DYN-04 itself names the launcher (`Void's Cave.exe`). Code: `_wait` stops when the
  launched process is gone (`viwo/core/capture/agents.py:46`), the launch is the given exe
  (`agents.py:98`) although `shipping()` (`viwo/plugins/unreal/agent.py:27`) knows the real one.
- **D2 (high) A game that does not start, crashes, or draws with an API RenderDoc cannot capture
  is waited on until the trigger's timeout and the cause is never said.** Fixture exe (`MZ` +
  spaces): failed after 129 s; Doom on Direct3D 9 (SDL's default): 133 s; TF2 crashed at about
  22 s, ViWo waited until 158 s; GUI: 2 min 4 s. Every time: `Trigger helper exit 0; stopped
  <exe>` and `failed: the trigger helper took no capture` (the GUI adds `press F12 in the game
  before quitting it` to an unattended run). Expected: "never silent", a message that names the
  cause and the next step (brief; doc 13 knows RenderDoc has no D3D9/10). Code:
  `viwo/core/capture/renderdoc.py:91-102` never looks at `child.alive()` while the trigger waits
  `after + 120` s; renderdoccmd's output is discarded (`launch` pipes to DEVNULL); the trigger's
  exit code is always 0 under `qrenderdoc --py`, so `Trigger helper exit 0` says nothing.
- **D13 (medium) A cancelled run is shown as FAILED (capture) or COMPLETE (agent) in its view.**
  Steps: CAPTURE > LAUNCH, then CANCEL (or JOBS > CANCEL JOB); RUNTIME > RUN AGENT, then CANCEL
  JOB. Got: capture view `FAILED`, `the trigger helper took no capture`, F12 advice, `code:
  failed`; agent view `COMPLETE AGENT DONE`; JOBS shows both `CANCELLED`. The processes do end
  (0.8-2.9 s). Code: the trigger run returns on cancel instead of raising
  (`renderdoc.py:93-102`), so `__init__.py:106-107` raises `failed`; `_wait` breaks on cancel and
  the run returns normally (`agents.py:49-56`); `capture.js:122` waits for `code ===
  "cancelled"`. CLI Ctrl+C is right (`cancelled: stopped by Ctrl+C`, exit 130).
- **D15 (medium) Agent runs take no lock.** Two `viwo agent` runs into one workspace 3 s apart:
  no `busy`, both used the same copy (the second installed into it while the first game ran from
  it), both reported `finished: true` on the first run's ready line. A capture into the same
  workspace answers `busy`. Code: `viwo/cli_dynamic.py:12-21` (no `held`),
  `viwo/api/handlers_capture.py:87` (`app.job`, not `locked_job`).
- **D8 (medium) BepInEx on a reused copy hands back the previous run's files as this run's.**
  Rerun into the same workspace where the agent writes nothing: `files: [Assembly-CSharp.dll,
  UnityEngine.CoreModule.dll]` stamped 10:23:30 (the run before), `what it wrote so far was
  kept`, exit 0 (should be `failed ... wrote nothing`). Code: `viwo/plugins/unity/agent.py:32`
  removes only the log; `outputs()` (`:46-49`) takes every `interop\*.dll`. UE4SS removes its
  stale files (`unreal/agent.py:53-54`).
- **D7 (medium) A reused agent copy is never refreshed and the reuse is not said.** The game
  changed (`mode.txt`) between two runs into one workspace: no `Copying` line, no "reusing"
  line, the copy kept the old file; a file left out once (`notCopied`) stays missing for good.
  After a game update the agent dumps the old build. Code: `agents.py:91` with
  `roundtrip.prepare_copy(..., reuse=True)` returning at `roundtrip.py:135-136`.
- **D10 (medium) A Mono Unity game is refused only after a full copy.** `unavailable: ... a Mono
  build` came after `Copying the game to ...\a09.agent-copy`; the copy is left and not
  mentioned. The comment at `agents.py:90` says "refused before anything is copied"; `accepts`
  runs after `prepare_copy` (`agents.py:91-93`).
- **D11 (medium) An exe that is missing inside the game folder gives an internal error after a
  full copy and install:** `viwo: internal: FileNotFoundError: [WinError 2] ...`, hint `run viwo
  diag`. Code: `_exe_in_game` (`agents.py:59-68`) checks the path only; the launch fails at
  `agents.py:98`.
- **D3 (medium) No way to give the game arguments or environment.** Doom captured only with
  `SDL_RENDER_DRIVER=direct3d11` set in ViWo's own environment (inherited); TF2 cannot be given
  `-novid -windowed` or `-vulkan`. `spec["args"] = []` (`__init__.py:98`); no CLI option, no API
  field. Also: RenderDoc's Vulkan layer is not registered on this machine (`renderdoccmd
  vulkanlayer --explain`: needs `--register --system` as administrator), so Vulkan games are not
  captured, and nothing in ViWo says so (`viwo slots` shows the tool's version as `** NOTE:
  Vulka...`).
- **D5 (low) "alreadyStatic" counts files an earlier capture produced.** Second capture into one
  workspace: `"alreadyStatic": 6, "newVsStatic": 1`, console `1 new vs static`; the 6 came from
  the first capture. `_known_hashes` takes every provenance entry (`__init__.py:51-54`). And the
  byte hash never matches a decoded texture to its captured twin (TITLEPIC vs the captured title
  screen: same picture, channel values within 3), so "which ones static extraction had missed"
  (CAPTURE's text) overstates.
- **D14 (low) GUI, engine with no agent: `TOOL NOT INSTALLED` and "Install it with one click in
  SYSTEM"** for Doom, where nothing can be installed (`agents.py:37-41` answers `unavailable`).
- **D9 (low) The unfinished-agent message names three causes and the timeout even when ViWo
  knows which one:** a game that exited after 1 s: `did not finish (the game closed, the run was
  cancelled or 60 s passed)` (`agents.py:73`).
- **D6 (low) Attended mode with no capture ends with renderdoccmd's own line** `'...\chocolate-
  doom.exe' finished executing.` instead of "no capture was taken" (`renderdoc.py:75-76`).
- **D12 (low) GUI asks the confirmation before every capture** although the folder is in
  `confirmed.json` (`capture.js:68,128`); the CLI asks once.
- Blemishes: refusals of a bad exe have no hint and call a missing file "must be a file inside the
  game folder"; `unavailable: no capture backend` claims the workspace first (an empty workspace
  with its marker is left); POLICY/GATHER/DIFF are not said as steps, and the GUI strip shows
  GATHER `skipped` and an undocumented RESTORE step; `notCopied` gives the file name without its
  folder and is not repeated in the closing warnings; ViWo's `.viwo-tools.json` locate cache is
  copied into the patched copy with the agent (`unity/agent.py:31`, `unreal/agent.py:60`); the
  agent result in the GUI does not list the collected files; the GUI has no timeout for agents
  (600 s fixed); VAC titles (TF2) get no warning (data).

## Not provable on this machine
- A real Unity IL2CPP or Unreal game under its agent (none of the allowed games is one): needs an
  IL2CPP game and a UE 4.12-5.3 game cleared for launch. Proven here only with stand-in exes that
  imitate the agent's output once its files sit next to them: install, settings, arguments,
  waiting, progress, timeout, collection. Not shown: that BepInEx be.785 really generates the
  interop assemblies (and its download), that UE4SS 3.0.1 really runs the Lua and writes the
  `.usmap`, that no console window appears.
- Attended capture (`--auto 0`, F12): needs the game window in front; a background process cannot
  give it focus (two tries, F12 by `keybd_event`, no capture).
- A capture of a Vulkan game (the layer needs an administrator registration) and of a D3D12 game
  (none allowed here).
- TF2 with Steam running (not started, so that Steam would not update the folder or log in); TF2
  draws with Direct3D 9 by default, which RenderDoc cannot capture in any case.

## How it was run
- Worktree `C:\Users\weel-\Desktop\Ideas\Apps\viwo-a2` at v1.46.10 (c3bc579);
  `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe -m viwo --ini <scratch>\p17\home\startup.ini ...`
  (scratch `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a2\p17`). The ini: the worktree's,
  `features = extraction, sorting, merger, capture`, `auto_install = off`, `av_exclusions = off`,
  port 8292, data under `p17\home\data`, `[tools]` renderdoccmd, rdpython
  (`"...qrenderdoc.exe" --py`), ue4ss, bepinex from the main checkout's `third_party`.
- Game copy: `p17\games\doom` = `Test-games\chocolate-doom\engine` + `freedoom2.wad` (38 files).
- Hashes: `p17\scripts\hashdir.py snap|diff` (path, size, sha256 of every file). Results: Doom
  copy 38/38 identical after every run; `Test-games\chocolate-doom\engine` 37/37 and
  `Test-games\freedoom` 10/10 identical; stand-in game folders identical across each agent run;
  TF2 (`C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2`, 1,458 files, 33.3 GB):
  1,458 unchanged, 4 new files written by the game during the two capture runs and **left in
  place** (deleting them would be a write into a game folder; the owner decides):
  `steam_appid.txt` (`440`), `tf\cfg\config.cfg`, `tf\cfg\sixense_bindings.cfg`,
  `tf\trainingprogress.txt`. Steam's crash reporter also wrote
  `C:\Program Files (x86)\Steam\dumps\crash_tf_win64.exe_20261203103237_1.dmp` and
  `..._20261203103708_1.dmp`.
- CLI runs: `p17\scripts\v.ps1 <log> <viwo args>` (stdout, stderr, exit, seconds); Ctrl+C:
  `ctrlc.py SECONDS LOG -- <args>` (viwo in a console of its own, `GenerateConsoleCtrlEvent` from
  an attached helper); attended F12: `attended.py`; concurrency: `twice.py`, `twoagents.py`; TF2:
  `tf2.py WS AUTO` (process list every 5 s). Doom captures with `SDL_RENDER_DRIVER=direct3d11` in
  the environment (also for the server), except row 14.
- Harvest checks: `checkpng.py` (Pillow full decode, provenance sha256), `pixeq.py`, and
  `rdcount.py` run by `qrenderdoc.exe --py` (RenderDoc 1.47's own replay: driver, textures,
  buffers, draws, shaders).
- Stand-in games: `standin.cs` compiled with `Add-Type -OutputType WindowsApplication` (5,632 B);
  it records its arguments and, only when the agent's files sit next to it (BepInEx:
  `winhttp.dll` + `BepInEx\core`; UE4SS: `UE4SS.dll` + `Mods\ViwoDump\Scripts\main.lua`), writes
  the files the agent would; `mode.txt` picks finish/slow/partial/nothing/exit/write-game/launcher.
  Folders: `unity-il2cpp` (detected unity 0.92), `unity-mono`, `unreal` (unreal 0.92), `writer`;
  `fakesvc\beservice.exe` = the stand-in under an anti-cheat service's name. Fixtures:
  `sqc\fixtures\build_fixtures.py --out p17\sqc --only capture overwatch unity-markers unreal`.
- GUI: `viwo --ini <ini> serve --no-browser --port 8292` (also with `home2\startup.ini`, no
  RenderDoc lines, and with `--features extraction`), Edge 158 `--headless=new
  --remote-debugging-port=9352 --user-data-dir=p17\edge`; scripts in `p17\ui` on the brief's
  `cdp.mjs`: `cap1.mjs` (view, CHECK), `cap2.mjs` (confirm, LAUNCH, lines as they come, CANCEL
  after N s, result), `canceljob.mjs` (RUNNING chip -> JOBS -> CANCEL JOB -> back), `rt1.mjs`
  (RUNTIME agent), `warn.mjs` (CHECK on several folders), `jobs.mjs`, `thumbs.mjs`
  (`/preview/` images decode). Screenshots were read for the CAPTURE result.
- Tools: RenderDoc 1.47 (renderdoccmd, qrenderdoc), UE4SS 3.0.1, BepInEx 6.0.0-be.785 from the
  main checkout's `third_party`; Chocolate Doom 3.1.0, Freedoom 2 0.13.0; TF2 64-bit
  (`tf_win64.exe`). Everything in scratch was removed at the end; nothing left running.
