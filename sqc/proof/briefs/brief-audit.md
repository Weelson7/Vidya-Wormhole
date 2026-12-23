# Audit: an uncommitted change set and the project's open-work lists

You audit; you fix nothing. ViWo (Vidya Wormhole) is a local-first game/software
reverse-engineering orchestrator: Python 3.10 floor, stdlib first, plain-ES-module web UI.
Read `CLAUDE.md`, `ARCHITECTURE.md` and `docs/HANDOFF.md` in the worktree first: the rules there
are binding for the code you judge (the game folder is read-only, never silent, safe names and
containment, size caps, docs are the source of truth and describe the current state only, no
boundaries because of what a game is or what the user intends).

## Where
- The change: `C:\Users\weel-\Desktop\Ideas\Apps\viwo-m`, a git worktree at commit `e81d14e`
  (v1.45.2) with uncommitted edits. `git status` and `git diff` (plus the untracked
  `tests/test_guard_stores.py`) are the change. READ-ONLY for you: edit nothing there, do not
  commit, stash, reset or check out anything.
- Interpreter: `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe`
  (run it with the worktree as the current directory: `<python> -m unittest tests.x`,
  `<python> tools\run_tests.py tests.a tests.b`).
- Scratch for your own probes: `C:\Users\weel-\AppData\Local\Temp\viwo-agent\audit\` (create
  it; write nothing anywhere else; remove it when done). Never create symlinks or junctions
  outside a temp folder of your own, and remove any you make before deleting a folder.
- Do not install or download anything, do not touch VirtualBox, do not start `viwo serve` on a
  port below 8300 (two other agents use 8291/8292 and the worktrees `viwo-a1`, `viwo-a2`: leave
  those alone). Prefer PowerShell; write scripts with the Write tool (Bash heredocs mangle
  backslashes).

## What the change says it does
The author's changelog entry is
`the main checkout's sqc\proof\briefs\entry-d.md`.
Take it as claims to check, not as facts. The items it answers are in `todo.md` section D
("Found while fixing section A") and section E ("Left open by the two profiling rounds").

## Part 1: audit the change (most of your effort)
For every hunk, decide whether it is correct, whether it does what the entry claims, and what
it breaks. Reproduce a suspicion with a small probe before reporting it. Look hardest at:
1. `viwo/contracts/workspace.py` `Names._inside` / `place`: the containment check of every
   archive member, now asked once per folder. Is it still exactly as strict as
   `contracts/paths.py` `inside` for every member (links and junctions at any depth, a folder
   that becomes a link, case-insensitive names, a member whose folder is another member's file,
   a name that exists as a folder, Linux symlinks)? Can an archive now write outside `dest`
   where it could not before? The seven readers switched to `place`.
2. `viwo/core/pipeline/guard.py`: the Steam rule narrowed to manifest-named games (`_steam`),
   `outside_games(..., holds=)`, `_contained(..., real=)`; `viwo/api/app.py` and
   `viwo/core/wiring/boot.py` guarding ViWo's own folders. Can a write now land in a game that
   was refused before, other than the intended case (a folder beside the games in
   `steamapps/common` that no manifest installs)? Manifest parsing (quoting, case, encodings,
   several libraries, `installdir` with separators), a library with manifests for other games
   only, Linux and macOS layouts, a boot whose temp folder already exists inside a game.
3. `viwo/core/sanitizer*.py`: a changed file now holds back its own action instead of refusing
   the plan; undo keeps a `replace` copy whose original is not back; `core.convert` re-reads
   what was decoded at apply (`RuleContext.run`). Wrong counts, journal entries that can never
   be undone, a `rename` whose own file changed, plans saved before this change (no `for`).
4. `viwo/core/patch_tools.py` `signature` / `signatures` and `viwo/core/search.py`: same
   answers as before for every input (overlapping occurrences, the end of the file, mapped
   files, the cap `MANY`)? `viwo/core/carve/seek.py` `find_all`'s early stop.
5. `viwo/core/analysis/__init__.py` (foreign workspace refused), `viwo/core/wiring/boot.py`
   (ini path options), `viwo/core/pipeline/export.py` + `plugins/rpgmaker/mv.py`, the isolation
   bits (`coldguest.py`, `session.py`, `api/handlers_isolation.py`, `web/js/views/isolation.js`,
   `cleanup.js`), `tests/__init__.py` (the tests' own games register: does it hide a real
   defect, can it leak into product behaviour?).
6. The tests added or changed: do they test the claim, or would they pass with the fix
   removed? Name claims with no test.
7. Docs against code: every doc passage the diff touches (`docs/contract/03, 05, 06, 09, 11,
   12`, `CONFORMANCE.md`, `docs/HANDOFF.md`, `docs/ui.md`) and any passage elsewhere that the
   change made false and the diff did not touch (grep for `plan is stale`, `Steam librar`,
   `steamapps`, `exported nothing`, `notRestored`, `signature`).
8. The rules: caps (`<python> tools\loc_count.py`), `ruff check`, layering (plugins import
   neither core nor each other), Python 3.10 syntax, nothing silent.

## Part 2: audit the open-work lists (a smaller pass)
`todo.md`, `docs/HANDOFF.md` "Open work" and `docs/contract/CONFORMANCE.md` say what is done,
partial and open. Sample them against the code: an item ticked or "implemented" that the code
does not do, an open item that is in fact done, open work in the code or docs that no list
names (grep the code for TODO/FIXME/"not yet"/"unverified", compare). Do not re-audit the whole
project: twenty well-chosen checks, each with its evidence.

## Report (your final message; it goes to the engineer who made the change)
- Findings, most severe first. Each: file:line, what is wrong, a concrete failure scenario
  (inputs or state, then the wrong result), how you confirmed it (probe run, or reading only),
  and CONFIRMED or PLAUSIBLE. No style remarks, no praise.
- Claims of the entry you verified true (one line each), and claims you could not verify.
- Part 2: the list discrepancies, each with evidence.
- What you ran (tests with their result lines) and what you left on disk (should be nothing).
