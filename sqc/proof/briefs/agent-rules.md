# Rules for a ViWo fix agent (read fully before starting)

ViWo (Vidya Wormhole) is a local-first game/software reverse-engineering orchestrator: Python 3.10
floor, stdlib first, plain-ES-module web UI, MIT. You get ONE item and ONE git worktree.

## Where you work
- Your worktree is named in your brief (`C:\Users\weel-\Desktop\Ideas\Apps\viwo-a1` or `viwo-a2`).
  Edit files only there.
- The main checkout `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole` is READ-ONLY for you. You
  use from it: the interpreter `.venv\Scripts\python.exe` (Python 3.10.6; run it with your
  worktree as the current directory, e.g. `<python> -m viwo ...`, `<python> -m unittest tests.x`,
  `<python> -m ruff ...`), the pinned tools under `third_party\` (point a run at one with an ini
  `[tools]` line or a `VIWO_<ID>` environment variable; never copy or install), and the two free
  games under `Test-games\` (`freedoom`, `chocolate-doom\engine`).
- Scratch (fixtures, workspaces, logs): `C:\Users\weel-\AppData\Local\Temp\viwo-agent\<your
  worktree name>\`. Build the SQC fixtures there when you need them:
  `<python> sqc\fixtures\build_fixtures.py --out <scratch>\sqc`.
- If you start `viwo serve`, use the port in your brief with `--no-browser`, and stop it.

## First
Read `CLAUDE.md`, `ARCHITECTURE.md` and `docs/HANDOFF.md` in your worktree (binding: size caps,
never silent, read-only game folder, safe names, docs are the source of truth), then the item's
entry in `todo.md` and the SQC check it names under `sqc/` (steps, expected result, the result
row with what was observed).

## The job
1. Reproduce the defect first, the way the SQC check does. If it does not reproduce, say so and
   stop: do not invent a fix.
2. Fix the cause, generally: valid for every game, engine, language and OS the code serves, no
   per-title or per-fixture special case. Anything specific belongs in a slot, plugin, data file
   or option. Nothing may become silent: a refusal, a fallback, a skip is said in the CLI and the
   UI. ViWo refuses nothing because of what a game is or what the user intends; engineering rules
   (the game folder is read-only, locks, containment) are not such refusals.
3. Add regression tests (unit level, fixtures built in the test; follow the neighbouring tests).
4. Re-run the SQC check by hand and rewrite its result row: result, the version text `NEXT`, a
   short factual note of what you saw, `agent`, today's date. Fix the check's steps or expected
   text if your change makes them wrong.
5. Update the docs the change touches in the same work: the contract doc (`docs/contract/`),
   its `CONFORMANCE.md` row, `docs/HANDOFF.md` open work, `docs/ui.md` if the UI changed.
6. Run: `<python> -m ruff format viwo tests tools packaging sqc`, `<python> -m ruff check viwo
   tests tools packaging sqc`, `<python> tools\loc_count.py --report`, then the tests you touched
   and the set `<python> tools\affected.py` names, through `<python> tools\run_tests.py <modules>`
   (if it answers "all", run the modules of the packages you touched plus `tests.test_loc`,
   `tests.test_config`, `tests.test_ui_lint`, and say that you did). If you changed plugins,
   slots or config keys also run `<python> -m viwo config generate`.

## Do not
- Do NOT edit `CHANGELOG.md`, `todo.md` or the budgets in `loc_caps.ini` (the merger does). If
  only a package budget blocks `loc_count.py`, leave it and report the number; function, file and
  line caps you must respect by splitting code.
- Do NOT commit, tag, push or run `tools/version.py commit`. Git only to look (`status`, `diff`,
  `log`, `show`). Leave your work uncommitted in the worktree.
- NEVER create symlinks or junctions. NEVER delete anything outside your scratch folder. Do not
  write into the main checkout. Do not install or download anything unless the brief says so.
- Do not start, register or change any VirtualBox VM unless the brief says so.
- No model names and no AI attribution anywhere. Edit text files as UTF-8 (never PowerShell
  `Get-Content`/`Set-Content` round trips: they corrupt UTF-8).
- Stay on your item. Other defects you notice go into your report, not into your diff.

## Report (your final message)
- Cause, with file and line. Whether it reproduced.
- The fix in a few lines; files changed.
- Tests run, with their exact result lines; the SQC check's new result.
- A CHANGELOG entry for it, one to three sentences, user-facing.
- Budget needs (`loc_count.py` output if it failed), anything left open, anything else you saw.
Say exactly what was run versus only written.
