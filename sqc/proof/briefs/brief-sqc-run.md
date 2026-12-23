# Item: run the SQC checks still marked NOT RUN (your share is named in your prompt)

Binding rules: `the main checkout's sqc\proof\briefs\agent-rules.md`
(read it fully first; "Where you work", "Do not" and "Report" apply as written). This item is a
test pass, not a fix: you change NO product code. Where the rules say "reproduce and fix", read
"run the check and record what you saw".

## What `sqc/` is
The owner's manual quality checks: one file per area, each check with steps, the expected result
and a result row in the file's Results table (`| ID | Result | Version | Notes | Tester | Date |`).
Many rows say NOT RUN, wholly or for some steps (often "PASS CLI; NOT RUN UI").
`sqc/00-README.md` explains the format; `sqc/fixtures/build_fixtures.py --out <scratch>\sqc`
builds the fixture games; `sqc/games.md` lists the real games (most are no longer on this machine).

## The job
For every check in your share whose row holds NOT RUN:
1. Decide whether it can run on this machine now, without downloading anything and without the
   things that are gone or off limits (below). If not, leave the result as it is and make sure
   the Notes say exactly what it needs (one short clause); do not pad.
2. If it can, run it as written, on your worktree's code (`<python> -m viwo ...` with the
   worktree as the current directory). UI steps: drive the real web UI in headless Microsoft
   Edge over the DevTools protocol. A small harness from an earlier pass is in
   `the main checkout's sqc\proof\briefs\ui\`
   (`cdp.mjs` and examples; Node is installed). Copy what you need into your scratch folder;
   start `viwo serve --no-browser` on your port and stop it when done. Look at what the page
   really shows (DOM text, a screenshot when layout matters), not at what the code should do.
3. Rewrite the row: the result (PASS / FAIL / PASS steps a-b; NOT RUN step c), the version text
   `NEXT`, a short factual note of what you saw (the key line or number), `agent`, today's date
   (2026-12-02). A FAIL is a finding, not something to fix: describe it precisely (steps, what
   was expected, what came, the file and line you suspect) in the row and in your report.
   If a check's steps or expected text are wrong for today's behaviour and the behaviour is
   right by the contract docs (`docs/contract/`), correct the check's text and say so.

## Available / not available
- Games: only `Test-games\freedoom` and `Test-games\chocolate-doom\engine` in the main checkout
  (read-only; they may be launched: offline, free), plus the SQC fixtures you build. The other
  real games of `sqc/games.md` are gone: checks that need them stay NOT RUN.
- Tools: the pinned ones under the main checkout's `third_party\` (point at them with an ini
  `[tools]` line or `VIWO_<ID>`). Do not install or download anything, do not run installers,
  no UAC prompts. Checks about first-run installs or downloads stay NOT RUN unless they can be
  shown with a local stand-in the check itself allows.
- VirtualBox: do not start, register or change any VM (the VM `viwo-win11-build` is the owner's:
  never touch it). QEMU of the pinned set may be used where a check says so; leave no process
  behind and say so in the report.
- Never write into a game folder or the main checkout; workspaces and copies go to your scratch.

## You edit only
The result rows (and, where wrong, the check text) of the `sqc/*.md` files of your share.
Nothing else: no code, no docs, no CHANGELOG, no todo.

## Report (your final message)
- A table: check, old result, new result, one line of evidence.
- Every FAIL and every other defect you saw, each as: where, steps, expected, got, suspected
  cause (file:line). These go to the owner's todo list, so make them stand on their own.
- What stays NOT RUN, grouped by what it needs (a real game, a device, an installer, a guest OS,
  the owner's eyes).
- What you left running or on disk (should be nothing outside your scratch folder).
