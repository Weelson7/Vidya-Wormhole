> **PARTIAL**: the agent proving this feature was stopped by a usage limit on 2026-12-03 before it
> finished. What follows is what it had written by then. Run the proof again (todo.md, "Next session").

# Dynamic arm runtime tools on a running process: proof at v1.46.13 (2026-12-03)
Scope: `viwo dump`, `viwo trace`, `viwo hook`, `viwo profile`, `viwo record` with every flag, the
routes `POST /api/runtime/{dump,trace,hook,profile,record}` and RUNTIME > RUNNING PROCESS in the
web UI (contract doc 11.1, 11.2, 11.4-11.7; doc 12 command table; doc 1 `dump_process`). Targets:
own processes (Python scripts, notepad.exe) and a scratch copy of Chocolate Doom with Freedoom.
Out of scope: `capture` (RenderDoc), `agent`, `attach`, isolation (other proofs).

## Verdict
(filled in at the end)

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Every flag of dump/trace/hook/profile/record (`-h`) | PROVEN | N/A | dump: `--pid --name --workspace`; trace: + `--functions` (default `CreateFileW`, comma list) `--seconds` (default 10); hook: + `--script` (required) `--seconds`; profile: + `--seconds`; record: `--workspace --seconds`; all `--json --quiet --verbose`. Help states no default for `--seconds`/`--functions` and not that `--functions` is comma-separated (doc 12 does) |
| 2 | `capture` off answers `refused` with the hint (doc 11.1) | PROVEN | | all five with `home-off` ini: `viwo: refused: the dynamic arm is off` / `hint: add capture to [startup] features in the ini (SETTINGS)`, exit 3; `--json` envelope `code: refused`; the workspace folder was not created |
| 3 | Missing Frida (trace) | FAILED | | no PYTHONPATH: `Tracing CreateFileW in process 10420 for 3 s` then `viwo: failed: frida-trace wrote no log`, hint = Python's `No module named 'frida_tools'`, exit 1; no install step named; empty `.runtime\trace\10420-<stamp>\` left (D2) |
| 4 | Missing Frida (hook) | PROVEN | | `viwo: unavailable: Frida is not installed` / `hint: install Frida: \`viwo install frida-tools\` (and \`frida\`)`, exit 1, nothing written |
| 5 | Missing soundcard (record) | PROVEN WITH DEFECT | | `viwo: unavailable: audio capture could not load soundcard and numpy (No module named 'numpy')` / `hint: install soundcard: \`viwo install soundcard\``; on Python 3.10 that install refuses (`pythons.soundcard = 3.12-3.14`, thirdparty.py:237-243), so the hint is a dead end (D4) |
| 6 | Trace: calls I caused, in `.runtime/trace/<pid>-<stamp>/trace.log`, `--seconds` honoured | PROVEN | | beat.exe (CreateFileW then Sleep(500) in a loop): 15 s -> 34 `CreateFileW()` lines, run took 15.9 s; `--name beat.exe --functions "CreateFile*, Sleep" --seconds 12` -> 42 `CreateFileW()` + 42 `Sleep()` (pairs, as the loop does); workspace path with a space and `ü`; no Frida process left |
| 7 | Trace: empty list refused | PROVEN | | `--functions " , "` -> `viwo: invalid_request: give at least one function to trace`, exit 2 |
| 8 | Trace: a short run says it caught nothing | FAILED | | 6 s on `GetTickCount` -> `events: 0` + the warning (CLI `viwo: warning:` and `warnings`). But 2 s and 4 s -> `viwo: failed: frida-trace wrote no log`, hint `Attaching...`, exit 1, empty run folder left: the promised "an empty trace is said" (SQC-DYN-03 step 5) turns into a failure (D1) |
| 9 | Trace: `--seconds 0` | FAILED | | `Tracing CreateFileW in process 10420 for 0 s` and the trace never ended: frida-trace still running 2.5 min later (killed by hand, then `Trace ended: 600 call(s)`, exit 0). `timeout=0` means "no deadline" in `os/_shared.py:102`; trace does not refuse `seconds <= 0` as hook does (D3) |
| 10 | Dump: a full minidump of the process, in `.runtime/dump/<pid>-<stamp>/` | PROVEN | | `--pid 10420` -> `10420.dmp` 200,035,418 bytes in 0.8 s; header `MDMP`, 12 streams (3,4,7,9,13,15,21,22), flags 0x220002 (full memory), ModuleListStream 34 modules, first `...\p18\targets\beat.exe`, Memory64 377 ranges 200,007,680 bytes, arch 9 (AMD64) |
| 11 | Dump by `--name` (case-insensitive) | PROVEN | | `--name beat.exe` and `--name BEAT.EXE` -> pid 10420; `--name beat` (no .exe) -> `not_found: 0 running process(es) named 'beat'` |
| 12 | A name matching several processes -> `needs_decision` | PROVEN | | `--name python.exe` -> `viwo: needs_decision: 16 running process(es) named 'python.exe'` / `hint: give --pid`, exit 2, nothing written |
| 13 | A new folder per run, suffix within one second | PROVEN WITH DEFECT | | three dumps started at once: `10420-20261203-105511`, `..._511__1`, `..._511__2` (two underscores; doc 11.2 says `_1`, `_2`: D7). Every later run of every kind got its own folder |
| 14 | Dump: pid that does not exist / not allowed / no target | PROVEN WITH DEFECT | | `--pid 999999` -> `failed: cannot dump process 999999: [Errno 87] cannot open process 999999`; `--pid 4` -> `[Errno 5] cannot open process 4`; `--pid -5` accepted, `[Errno 87]`; no hint, the numbers are not put in words (no such process / access denied), and each leaves an empty `.runtime\dump\<pid>-<stamp>\` (D5). No `--pid`/`--name` at all -> `not_found: 0 running process(es) named ''` (doc 12 makes one of them required: D6) |
| 15 | Hook: the user's script runs, its lines relayed and kept, hot reload, ends by itself | PROVEN | | `mods.js` (main module, 3 modules, Interceptor on `kernelbase!CreateFileW` printing the path) `--seconds 25`: first lines 9 s after the start, `main module: beat.exe ...`, `CreateFileW ...\targets\marker-c.txt` (the file beat opens); `console.log("again")` appended at 12 s -> the script ran again with `again`; ended at 37 s (25 + 10 s grace + attach); `18 line(s) from mods.js: ...\.runtime\hook\10420-<stamp>\hook.log`, the log holds the same 18 lines; beat kept running; Frida's helper `%TEMP%\frida-<hash>\idund.exe --background` outlived the run about 30 s and then ended by itself |
| 16 | Hook: refusals and failures | PROVEN | | missing script -> `invalid_request: no hook script at ...nope.js` + hint; `--seconds 0` -> `invalid_request: give the seconds the script runs (more than 0)`; pid 999999 -> `Failed to attach: unable to find process with pid 999999` relayed, `failed: Frida could not run throw.js in process 999999`, 3 s; syntax error -> `Error: could not parse ... line 1: expecting ';'` relayed and as hint, exit 1; a script that throws -> `Error: boom from script` + stack, exit 1 |
| 17 | Trace: pid that does not exist | PROVEN WITH DEFECT | | `failed: frida-trace wrote no log`, hint `Attaching... Failed to attach: unable to find process with pid 999999`; the cause is only in the hint, the message blames the log; empty run folder left (D2) |
| 18 | Profile: samples, modules, threads, named exports | PROVEN | | `--pid 10420 --seconds 5` -> 6,692 samples in 5.7 s; `hotspots.txt`: `beat.exe!viwo_hot_spin+0x27 4.56%` ... (6 rows, about 25% together, the spinning thread), `MODULES 75.00% ntdll.dll 25.00% beat.exe`, 4 threads 25% each; `hotspots.json` beside it |
| 19 | Profile: refusals | PROVEN WITH DEFECT | | pid 999999 -> `failed: cannot sample process 999999: [Errno 87] cannot open process 999999` (D5); `--seconds 0` -> `failed: no sample of process 10420: it exited or refused access` (the cause named is wrong: D8) |
| 20 | A process that exits during the run | PROVEN WITH DEFECT | | beat.exe living 14 s, runs of 30 s: trace ended with it (16.5 s, 38 calls, success, the exit not said); hook relayed Frida's `Process terminated`, 11 lines, success at 14.5 s; profile kept sampling the dead pid to the full 30 s (31.1 s) and answered success, 5,290 samples, nothing said about the exit (D9) |
| 21 | CLI cancel (a real Ctrl+C in the viwo console) | PROVEN WITH DEFECT | | hook at 13.6 s: `viwo: cancelled: stopped by Ctrl+C`, exit 130 at once, no Frida process left, beat kept running, but `hook.log` is not written: the run folder is empty although 9 lines had been relayed (D10). trace at 10.6 s: same answer, frida-trace gone, the partial `trace.log` stays. profile at 4.6 s: same answer, nothing written |

## Defects

## Not provable on this machine

## How it was run
- Worktree `C:\Users\weel-\Desktop\Ideas\Apps\viwo-a2` at `v1.46.13`; Python 3.10.6 (the main
  checkout's `.venv`); scratch `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a2\p18`.
- Inis: `p18\home\startup.ini` (the worktree's, `auto_install = off`, `capture` added to
  features, port 8292) and `p18\home-off\startup.ini` (the same without `capture`).
- Frida: the pinned install lives in the main checkout's `third_party\python` (frida 17.25.2,
  frida-tools 14.11.0, `_frida.pyd` imports on 3.10). ViWo looks for `third_party\` next to the
  active ini, so with a scratch ini it finds nothing; runs marked "Frida via PYTHONPATH" set
  `PYTHONPATH=<main checkout>\third_party\python` for the viwo process (the same folder ViWo's
  own `thirdparty.activate` would add if the ini lay in the main checkout). Nothing installed.
