# Prove one ViWo feature in depth, by the CLI and in the GUI

ViWo (Vidya Wormhole) is a local-first game and software reverse-engineering orchestrator:
Python 3.10, a CLI (`viwo`), a web UI (`viwo serve`), three arms (static, dynamic, patching).
The owner wants to know whether the software is ready **as it is**. You get ONE feature. Your
job is to prove, by using it for real, what works, what does not, and what cannot be shown on
this machine. You are not here to make it pass: a failure you find is the most valuable thing
you can bring back. You change no product code.

## Where you work
- Your worktree (named in your prompt): `C:\Users\weel-\Desktop\Ideas\Apps\viwo-a1` or
  `viwo-a2`, at the committed version named in your prompt. Run ViWo from it:
  `<python> -m viwo ...` with the worktree as the current directory.
- `<python>` = `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe`.
- The main checkout `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole` is READ-ONLY for you.
  From it you use: the interpreter, the pinned tools under `third_party\` (point a run at them
  with `[tools]` lines in your own ini or `VIWO_<ID>`; never copy or install into it), and the
  two free games `Test-games\freedoom` and `Test-games\chocolate-doom\engine` (read-only; they
  may be launched: offline, free).
- Scratch: `C:\Users\weel-\AppData\Local\Temp\viwo-agent\<your worktree name>\`. Everything you
  create goes there: fixtures (`<python> sqc\fixtures\build_fixtures.py --out <scratch>\sqc`,
  `--list` names them), workspaces, patched copies, your ini and its data folder. Every run
  uses `--ini <scratch>\home\startup.ini` (copy the worktree's `startup.ini`, set
  `auto_install = off` unless your feature is the installer, add `[tools]` lines) so nothing
  is written into the main checkout or the worktree's own `viwo-data`.
- Ports are in your prompt (the server and the browser's DevTools port). Use no others.

## First
Read in your worktree: `CLAUDE.md`, `README.md` (the "Philosophy" section and the command
tables), `docs/HANDOFF.md`, then the contract documents of your feature (`docs/contract/`, the
numbers are in your prompt), `docs/ui.md` for its view, and its `sqc/*.md` checks. The contract
is what the feature promises; the SQC file is what was checked before. Then read the code of
the feature enough to know every option, sub-command, route and UI control it has.

## What "proved in depth" means
For your feature, build the list of everything it offers before you run anything:
- every CLI command, sub-command and flag (`<python> -m viwo <command> -h`), `--json` included;
- every API route behind it and every control of its UI view (buttons, fields, toggles, keys);
- what its contract promises: results, messages, files written, what is never written.
Then prove each item **twice where both exist**: once by the CLI, once in the GUI.
1. **It does what it says** on real input: the fixtures, the two free games, the pinned tools.
   Check the result itself (the files, their bytes, the report, the game's state), not the
   exit code alone.
2. **It refuses and fails as it says**: bad input, a missing file, a missing tool, a wrong
   option, a cancel mid-run, a second run at the same time. The message must name the cause
   and the next step; nothing may be silent (a skip, a fallback, an empty result is said).
3. **It leaves things as promised**: the game folder byte-identical after every run (hash it
   before and after); nothing written outside the workspace or copy it was given; no secret in
   any file or log; no process left running.
4. **CLI and GUI agree**: the same input gives the same result both ways.
5. **Look for what nobody checked**: odd names, empty input, very large or very many files,
   paths with spaces and non-ASCII characters, running it twice, undo after undo. Spend real
   effort here; the prepared checks have been run already.

### The GUI, for real
Drive the real web UI in headless Microsoft Edge over the DevTools protocol. A small harness is
in the main checkout's `sqc\proof\ui\`
(`cdp.mjs` and examples; Node is installed): copy what you need into your scratch. Start
`<python> -m viwo --ini <your ini> serve --no-browser --port <your port>`; start Edge with
`--headless=new --remote-debugging-port=<your port> --user-data-dir=<scratch>\edge`. Click the
real controls, read what the page really shows (DOM text; a screenshot where layout matters),
and wait for jobs to finish. An API call alone is not a GUI proof; say so where you fell back
to one, and why.

## Rules
- You change NO product code, test or doc. The one file you write in the worktree is your
  evidence file (below). Do not commit, stash, reset or check out anything.
- Never write into a game folder, the main checkout, or anywhere outside your scratch and your
  evidence file. NEVER create symlinks or junctions outside a temp folder of your own, and
  check for links before deleting any folder.
- No downloads and no installers, unless your prompt says your feature needs one. No UAC.
- VirtualBox is off limits (never start, register or change a VM; `viwo-win11-build` is the
  owner's) unless your prompt says otherwise. QEMU of the pinned set may be used where your
  feature needs it and must be ended.
- Frida and the `soundcard` package are not installed for this Python: what needs them cannot
  be proven here; say so, do not work around it.
- End every process you start (your server, every msedge.exe with your user-data-dir, games,
  tools, QEMU) and empty your scratch when you finish. Say what you left, if anything.
- Git Bash rewrites arguments that start with `/api/...` into Windows paths, and Bash heredocs
  mangle backslashes: prefer PowerShell, and write every script with the Write tool.
- Do not trust a claim because a document makes it, and do not report something as working
  because its command exited 0. If you did not see it, it is not proven.

## Evidence file (write it as you go, not at the end)
`sqc\proof\features\<your feature's file name>.md` in your worktree (the name is in your
prompt). Append to it after each item, so nothing is lost if you are stopped. Layout:

```
# <Feature>: proof at <the version in your prompt> (<date>)
Scope: <what this feature covers, one paragraph; what is out of scope and why>
## Verdict
<PROVEN / PROVEN WITH DEFECTS / NOT PROVEN>: one sentence each for CLI and GUI.
## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
(one row per item; cells: PROVEN, FAILED, NOT PROVABLE HERE (why), N/A (no such surface))
## Defects
(each: where, steps, expected (and which document says so), got, suspected file:line, how bad)
## Not provable on this machine
(each: what it needs)
## How it was run
(the exact commands and scripts, enough for someone to repeat it; versions of the tools used)
```
Keep it factual and short per row; no praise, no padding.

## Your final message (the report; it goes to the coordinating engineer)
- The verdict and the counts: items proven by CLI, by GUI, failed, not provable.
- Every defect, standing on its own (where, steps, expected, got, suspected file:line), most
  severe first, and for each whether it makes the feature unfit for use or is a blemish.
- What you could not prove and what it would take.
- What you left running or on disk.
Say exactly what you ran versus what you only read.
