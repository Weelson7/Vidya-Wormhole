# ViWo — to do

Two lists: the defects the SQC rebuild found (2026-11-23), and the capability gaps parked earlier.
Nothing here is started unless it says so. The owner decides what to take.

## 0. Next session (written 2026-12-23; the local checkout of 2026-12-03 is being removed)

Everything needed is in the remote: branch `makeover` and tags `v1.46.0`..`v1.46.14`, the proof
evidence (`sqc/proof/features/`), the proof plan (`sqc/proof/QUEUE.md`), the agents' brief
(`sqc/proof/BRIEF.md`), the GUI harness (`sqc/proof/ui/`) and the other briefs
(`sqc/proof/briefs/`). Two old stashes of 2026-11-23 (Android plugin, content search: both
committed later in 1.39/1.40) are kept as branches `archive/stash-2026-11-23-android` and
`archive/stash-2026-11-23-search`; delete them once nobody needs them.

### 0.1 Set up again on a fresh clone (Windows)
- [ ] `git clone` the repo, `git checkout makeover`; `py -3.10 -m venv .venv`, then
  `pip install -e ".[unity,sevenzip,renpy,isolation,dev]"` (CLAUDE.md, "Commands").
- [ ] `third_party/` (4.9 GB of pinned tools, gitignored) comes back by itself on the first run
  (`auto_install = on`) or with `viwo install <id>`; jadx and a Python 3.10 build of angr were
  never installed here (`viwo install jadx`, `viwo install angr`).
- [ ] `Test-games/` (gitignored): the free Freedoom 1/2 WADs and Chocolate Doom 3.1.0, downloaded
  once by the owner; put them back under `Test-games/freedoom` and `Test-games/chocolate-doom/engine`.
- [ ] The proof worktrees: `git worktree add ../viwo-a1 --detach <newest tag>` and `../viwo-a2`
  (ports 8291/9351 and 8292/9352, as `sqc/proof/BRIEF.md` says).

### 0.2 Fix what the proofs found and are not fixed yet
- [ ] **Proof 10, static analysis** (`sqc/proof/features/10-analysis.md`, run on 1.46.12): D3 two
  targets whose keys collide (`Game.exe` and `bin\Game.exe`; `a b.exe` and `a-b.exe`) leave one,
  unsaid (`core/analysis/__init__.py` `targets_for`: `setdefault` on name-only keys; give the
  second a distinct key when its paths differ); D1 `--slot` errors hide the cause (unknown slot,
  tool missing with its install hint, kind not taken: `_pick`); D8 a GUI CANCEL reads ANALYSIS
  FAILED (`_process.py` `failed`, `analysis.js:148`: raise `cancelled` when the token is set);
  D4 the caps (50 executables, 500 Lua chunks) drop targets unsaid (`plugins/generic`: a
  `TargetNote`); D5 `--timeout` does not reach GDRE or unrpyc (fixed 3600 s); D2 a bad emulate
  request is `failed` not `invalid_request` (`emulate.py:68`, `failover.py:56`); D6 a tool's
  error cut mid-word (last whole lines instead); D11 a hard-killed ViWo leaves Ghidra running;
  D7, D9, D12 GUI wording, top-level-only artifacts, diff keys `<key>--<key>`.
- [ ] **Proof 18, runtime tools** (`sqc/proof/features/18-runtime.md`, PARTIAL, run on 1.46.13):
  the defects named in its rows: D1 a short trace (2-4 s) fails `frida-trace wrote no log`
  instead of saying it caught nothing; D2 a missing frida-trace or a gone pid blames the log,
  the cause only in the hint, an empty run folder left; D3 `trace --seconds 0` never ends
  (refuse `<= 0` as hook does); D4 the soundcard install hint is a dead end on Python 3.10
  (`pythons.soundcard = 3.12-3.14`); D5 dump/profile errors as raw errno, empty folders left;
  D6 no `--pid`/`--name` reads `0 processes named ''`; D7 run folders `__1` where doc 11.2
  says `_1`; D8 `profile --seconds 0` names the wrong cause; D9 a process that exits mid-run is
  not said (profile samples a dead pid to the end); D10 Ctrl+C during hook drops `hook.log`.

### 0.3 Finish the feature proof, then certify
- [ ] Run again from the start: **11 workspace-sort-trash** (cut before it wrote anything) and
  **18 runtime** (finish the rows after 21, then its GUI column).
- [ ] Still to prove: 12 merger, 16 isolation, 19 attach, 20 changes, 21 server-security-jobs,
  22 system-tools, 23 guides, 24 desktop-apps-android, 25 safety, 26 ui-shell (pairs and rules
  in `sqc/proof/QUEUE.md`: two agents at once, never two dynamic-arm features together; move
  each worktree to the newest tag first; fix each proof's findings with tests and commit through
  `tools/version.py commit --full` before the next pair).
- [ ] Then write the readiness certification from `sqc/proof/features/`, saying plainly what
  could not be proven on this machine (real games of most engines, a real IL2CPP/Unreal game
  under its agent, Vulkan/D3D12 capture, a guest OS, LibVMI, a second machine, the frozen build).

### 0.4 Waiting on the owner
- [ ] Four files Team Fortress 2 itself wrote into its folder during proof 17 (`steam_appid.txt`,
  `tf\cfg\config.cfg`, `tf\cfg\sixense_bindings.cfg`, `tf\trainingprogress.txt`): keep or
  remove (ViWo writes nothing into a game folder, so it was left).
- [ ] Should a capture run the game from a patched copy, as agents do, so the game's own writes
  stay out of its folder (some games must run where they are installed)?
- [ ] Section F below (refusals and gates with no option), `viwo-node.md` section 11, the repack
  plan's hash-or-stamp choice, Special K's reasoning (HANDOFF open work).

## A. SQC findings (2026-11-23)

Found by rewriting the whole SQC suite and running every check that needs neither eyes nor a
commercial game, on v1.36.0 plus search and APK (now v1.39.0 and v1.40.0). Each line
names the check that failed; the check's row in `sqc/` holds the exact output. Not fixed.

### A1. Safety rules broken
- [x] (1.40.2) **SQC-SAFE-10 — writes into a game ViWo already knows.** After extracting a game,
  `extract --workspace <game>\out` and `repack --out <game>\copy` both run. With a game path on
  the run, the guard compares only against that run's game, never `games.json`
  (`core/pipeline/guard.py` 32-40).
- [x] (1.40.2) **SQC-SAFE-06 — cleanup ignores the workspace lock.** `sanitize <ws> --apply` runs while
  another extraction holds `.extraction_metadata\lock` (a second `extract` is refused `busy`).
- [x] (1.40.2) **SQC-CLEAN-03 — a stale plan is applied.** A file changed after planning; apply still
  trashed two files "as duplicates of" it.
- [x] (1.40.2) **SQC-EXT-05 — the Ren'Py spare reader drops a hostile member silently.** With
  `--slot unarchive.rpa=unrpa,rpa-safe`, `../escape.txt` is dropped with no warning; the default
  reader says it.
- [x] (1.40.2) **SQC-SEC-08 / SQC-CLI-10 — two servers on one port.** A second `viwo serve --port N`
  starts while the first listens: `QuietServer` keeps `allow_reuse_address`, which on Windows
  lets another process bind a port in use (`viwo/api/server.py` 235-248).

### A2. Does not work
- [x] (1.41.0) **SQC-RT-16 — a user keystore cannot be used for APK signing.** `[options.android]
  keystore` / `key_alias` are refused as "secrets are not allowed in the ini" (the secret-word
  filter matches "key": `core/wiring/ini.py` 17, 143); `viwo repack` has no `--option` and
  `POST /api/repack` takes no options. The debug key is always used.
- [x] (1.41.0) **SQC-DEP-10 — the APK signer cannot be installed.** `viwo install uber-apk-signer`:
  `unknown dependency id(s)`; no backend declares the dependency (`plugins/android/sign.py` 15),
  so the startup installer skips it too, yet the "left UNSIGNED" note tells the user to run it.
- [x] (1.41.0) **SQC-RT-15 — a Defold encrypted edit fails its round trip.** `Verify game.arci: 1
  member(s) FAILED`; re-extracting the copy: `1 encrypted resource(s) not decrypted`.
- [x] (1.41.0) **SQC-MERGE-04 — files the merger trashed are stuck.** "Trash after build" moves the
  inputs into `.trash\merger\`, but `/api/status` shows `trashed {}`, RESTORE finds nothing and
  CLEAR TRASH is disabled (`core/curation/trash.py` 38-45 counts only groups and items).
- [x] (1.41.0) **SQC-GUIDE-04 — a runbook's "you do" step crashes without a terminal.** stdin from NUL:
  `viwo: internal: EOFError`, exit 1 (`viwo/cli_guides.py` 91-93: `isatty()` is true for NUL on
  Windows and EOFError is not caught).
- [x] (1.41.0) **SQC-DYN-09 — the CPU profiler samples about 5 times a second, not 1000.** Each round
  lists the whole system's threads (`viwo/os/_win_probe.py` 77, `threads_of`: 170 ms a call).

- [x] (1.41.0) **`viwo mod apply --after` leaves a half-applied copy.** When two mods write the same
  bytes it fails with `zz2 was made for another version` (wrong: it is the same version) only
  after copying the game and writing the first mod (`viwo/core/mods.py` around 222).
- [x] (1.41.0) **`viwo install` exits 0 when the tool asked for was refused** (`Installed: nothing`,
  `FAILED repak: ...`).
- [x] (1.41.0) **Guide JSON files with a UTF-8 BOM are refused** (`viwo/core/guides.py`); PowerShell 5.1's
  `Set-Content -Encoding utf8` writes one.
- [x] (1.41.0) **`[tools]` takes one plain path only**, so six tools cannot be pointed at from an ini:
  RenderDoc's Python, Unicorn, angr, unluac, unrpyc, AssetStudioMod (they need a command prefix
  or a worker folder).

### A3. Never-silent rule broken
- [x] (1.40.3) **`record` hides its real cause.** It answers `unavailable: audio capture needs soundcard`
  while `viwo slots` lists soundcard as found; the cause was a numpy import error.
- [x] (1.40.3) **SQC-RT-14 — packer notes never reach the console.** "left UNSIGNED", "signed with a
  debug key" and ".NET resource whose size changed: not written" are in `report.json` only; the
  console says `verified`.
- [x] (1.40.3) **SQC-RT-08 — no Overwatch reminder on repack.** Plan and build print none and
  `report.json` has `warnings: []` (doc 18.3 says every run carries it).
- [x] (1.40.3) **SQC-SAFE-07 — temp left after a killed run.** A 1.0 GB staging folder under
  `viwo-data\tmp\` stays after the next run and nothing mentions it.
- [x] (1.40.3) **SQC-DYN-03 — an empty trace is not said, and dump/trace/profile show no progress.** An
  8 s trace answered `events: 0` with no warning; the three jobs write no log line at all.

### A4. UI
- [x] (1.41.2) **SQC-UI-09 / SQC-DYN-11 — the job chip opens the wrong job.** The running job's chip
  opens JOBS on the job that was latest when the page loaded, with CANCEL JOB hidden
  (`views/jobs.js` 47 picks the latest only when nothing is selected).
- [x] (1.41.2) **SQC-UI-02 — at 1024 px.** SETTINGS scrolls sideways; the arm switch in the 64 px rail
  clips its labels (`DYNAMI`, `PATCHIN`).
- [x] (1.41.2) **SQC-UI-16 — the home pages are out of date.** DYNAMIC HOME lists hooks and network as
  PLANNED though `viwo hook` and mitmproxy ship; PATCHING HOME has no isolation row
  (`views/home.js` 28-34).

### A4b. Isolation, as seen on v1.36.0 (check against the isolation work committed since)
- [x] (1.41.2) RUNTIME > ISOLATION PATCHER START sent no tier, memory, CPUs or headless and always asked
  for a snapshot, so with VirtualBox installed it would start a VirtualBox VM, 4096 MB, with a
  window (`views/runtime.js` 106; `core/isolation/session.py` 56-58 picks the first ready tier).
- [x] (1.41.2) The journal was not reconciled after `rollback`: an entry survived `stop` and the next
  session's `undo` reported `restored: 2, edits: 2`, one from the old session.
- [x] (1.41.2) The one-shot `viwo isolate EXE` printed `Isolation session is up; viwo isolate stop ...
  ends it` though it closes the guest by itself (`session.py` 94).

### A5. Docs and release
- [x] (1.41.1) `docs/contract/18-round-trip.md` 192 names the report `<set>.report.json`; the file is
  `<name>.patch.report.json`.
- [x] (1.41.1) `docs/contract/19-guides.md` 141-143 lists the recorded routes without `/api/search`
  (`viwo/api/recording.py` 26 records it).
- [x] (1.41.0) Doc 11.7 says the profiler samples "about every millisecond"; it does not (SQC-DYN-09).
- [x] (1.41.1) **SQC-REL-04 — `docs/release-notes.md` still says 1.6.0**; `viwo info` prints no version.
- [x] (1.41.1) Doc 03 line 15 on `--carve all` does not match `core/pipeline/carving.py` 47-55.

### A6. Smaller, seen on the way (no failing check of their own)
- [x] (1.41.1) Real repak on an unreadable, unencrypted pak is reported as `needs_key`, and the message
  starts mid-word (`agic of 0x0 instead of ...`).
- [x] (1.41.1) A Wolf RPG keyed archive with no or a wrong key reads "not a Wolf RPG / DXArchive file"
  instead of `needs_key` (`plugins/wolfrpg/wolf.py` 61).
- [x] (1.41.1) The fake GodotPckTool and repak of `tests/test_godot.py` / `tests/test_unreal.py` fail on
  the packers' arguments (`'--output' is not in list`).
- [x] (1.41.2) Console: a trailing `Time: 1 s: ` with nothing after it; a refused repack target still
  prints `Copying the game to <target>` first; a line break before `; used ffmpeg-decode`; the
  slots VERSION column shows raw probe output for `[tools]`-located tools; XP and VX Ace runs warn
  `rpgmv-builtin exported nothing`.

### A7. The SQC rebuild itself
- [x] (1.41.2) Wording seen on the way: attach-off says `runtime capture is off` where dump says `the
  dynamic arm is off`; attach asks `confirm before capturing`; `Collected 4100 file(s)` has no
  thousands separator; the `viwo workbook` table misaligns on the mitmproxy id; an `asm: nop`
  over a 10-byte `mov` shows only `nop` in the new disassembly.
- [x] (1.41.2) `22-isolation.md` covers v1.36.0 only; revise for the isolation work committed since.
- [ ] `Test-games/` holds only Freedoom and Chocolate Doom; Burning Snow and the Godot "MAD
  game" are gone (no recorded source), so the checks that need them are NOT RUN.

## B. Mine
- [x] (1.41.1) On Linux a recorded pid of 0 counted as alive, so a gone QEMU session answered
  `busy` instead of "exited": a process id of 0 or below is never alive (`viwo/os`).
- [x] (1.46.0) Rerun the suite on Linux (WSL, Python 3.10) and bring HANDOFF's Linux section up to date.

## C. Capability gaps parked earlier (2026-11-19)

### "Find the thing I want to change"
- [x] (1.43.0) **[File-high] "Change it in the app, then show me what changed."** Snapshot files + registry
  (optionally memory), the user flips a setting in the running app, ViWo diffs and points at the
  file/key/offset that holds it. `viwo diff` only compares two static game versions, not an action.

### "Patch it and keep it working"
- [ ] Inside it, open: a name held in a framework's own table has no address to follow. Free
  Download Manager's `MaxConnectionsPerServerLimit` is a Qt meta-object property name; by hand
  (2026-12-02) its tables lead to the getter (`mov eax, 0xff; ret` at file offset 0x42df0 of
  6.33.2). Build that Qt route (name -> property -> accessor) in the `qt` plugin.
- [x] (1.44.0) **[File-medium] Intent -> location last mile.** Tie a user's words ("the connection limit") to
  the actual constant/instruction via string-xref (the analysis arm) feeding `patch.sig`. The
  machinery exists (`patch.bytes`/`patch.sig`/disasm); the glue from a name to the immediate is
  manual (the FDM last step). Analysis-heavy.
- [x] (1.42.0) **Patch portability and re-apply after update.** Export a patch as an AOB-signature
  recipe; when the app updates, re-locate by signature and re-apply, or warn that it moved.
  `signature()` exists but there is no user flow or update watch.

### "Reach more targets"
- Mobile: decided 2026-11-23, APK support yes, no mobile runtime; built at 1.40.0. Open inside it:
  no dex decompiler is pinned; no Android IL2CPP analysis target. [x] (1.45.0) jadx pinned
  (dex/apk/jar/class to Java source, kind `jvm_bytecode`) and the Android IL2CPP target (one
  `il2cpp` per ABI for Cpp2IL, native `.so` for Ghidra); both unverified on a real game APK.

### "Understand / trust what happened"
- [x] (1.42.0) **A user-facing per-run report.** "Here's what I found, what is editable vs one-way,
  what is patchable, what hit a wall." Partly covered by `survey` + the ASSETS plan + run records,
  but not as one readable summary.

### Not gaps
Sharing patches and community scripts tie to the **indexes repo, which is owner/GitHub-blocked**
-> **[Skip]** until it exists.

## D. Found while fixing section A (2026-12-02)

### Isolation (SQC-ISO, on 1.40.2)
- [x] (1.44.1) **A VirtualBox rollback orphans the VM when `viwo isolate start` holds the session**
  (SQC-ISO-10): the holder takes the power-off for the guest ending and forgets the session; a
  `stop` racing the holder crashed it with a PermissionError.
- [x] (1.44.1) **A QEMU start fails now and then with `busy` and leaves its QEMU running** (SQC-ISO-11,
  -18): the QMP greeting can take longer than the client waits (UEFI on TCG).
- [x] (1.46.0) **A VirtualBox guest in real mode cannot be patched** (SQC-ISO-10): the gdb stub's
  registers are unreadable there (`vbox_session._cpu`); long-mode guests work.
- [x] (1.46.0) Small: `restore` with nothing kept answers `restored: []` without a reason; the UI's DUMP
  PROGRAM error is titled "PROGRAM FAILED"; the `not_found` box's hint speaks of a missing file
  for "no session runs"; the API route drops the session's log lines.

### Behaviour to decide (owner)
- [x] (1.46.0) **A workspace or patched copy anywhere inside a Steam library is refused** (the guard knows
  libraries, not games): a copy beside a Steam game in `steamapps\common` no longer works with a
  game path either (1.40.2 made both cases alike). Narrow it to "inside a Steam game"?
- [x] (1.46.0) **A changed file an action acts on refuses the whole cleanup plan; a changed basis holds
  back only that action.** Make the first per-action too?
- [x] (1.46.0) **CLEANUP undo after its original left the trash**: when a "replace" cleanup's original is
  deleted from the trash, a later UNDO still removes the copy it made, so neither file is left.

### Defects
- [x] (1.46.0) `viwo-data\games.json` collects the temp folders of test runs (a test or tool boots against
  the real register); with the stricter guard such stale entries matter more.
- [x] (1.45.1) The server stalls during a carving extraction: `GET /api/jobs` took 4.7 to 9.2 s per call
  on the zip-bomb fixture, so JOBS froze and a cancel came too late. (Also a profiling item.)
- [x] (1.46.0) The v1 routes answer `busy` with HTTP 200; doc 12.3 says 409.
- [x] (1.46.0) CLI `analyze` into a folder with the user's own files writes `.analysis/` there; the server
  refuses it.
- [x] (1.46.0) A relative `keystore` path in `[options.android]` resolves from the current folder, not the
  ini's, unlike `[tools]`.
- [x] (1.46.0) `core.convert` does not notice an extraction that decoded the file between plan and apply.
- [x] (1.46.0) The server's own folders (`[server] workspace`, `merged`, `logs`, `temp`) are created at
  startup without the game-folder guard.
- [ ] A real Defold bundle whose encrypted resources are all stored uncompressed has nothing to
  verify a key against; such resources are refused by name.
- [x] (1.46.0) Console: RPG Maker XP and VX Ace runs warn `rpgmv-builtin exported nothing`.
- [ ] `SQC-SAFE-07`'s 1 GB kill by hand is not re-run. (The UI halves of the checks of files
  01 to 10 were run at 1.46.0; files 11 to 22 are in progress.)

## E. Last (owner, 2026-12-02)
- [x] (1.45.1) **Profile ViWo itself and optimise all operations**: measure time and memory per operation
  (boot, detection, survey, extraction stages, decode, repack, search, API routes, UI load) on the
  fixtures and the real game here, optimise where the time goes, report before and after.
- Left open by the two profiling rounds (figures in `docs/HANDOFF.md`, "Speed"):
  - [x] (1.46.0) A content search read a large file once per signature: the hits of one file
    are found in one pass, and a single signature reads its file at most once per start.
  - [x] (1.46.0) Every unpacker paid 1.5 ms a member for its name and containment check
    (`ws.Names`): asked once a folder now; the readers with the most members make a folder
    once. Still open: the other readers call `mkdir` per member (67 µs each).
  - [ ] `viwo trace` and `viwo record` were not profiled: Frida and the sound package are not
    installed here for Python 3.10.
  - Not a defect: a command's start is 0.4 s (Python 0.09 s, ViWo's imports 0.3 s, the 33 plugin
    packages most of it); what is left of an extraction is the file system (files created and
    renamed by one writer), plus an antivirus's first read of each new file when one is on.

## F. From the audit of 2026-12-03 (an independent Opus pass over the whole code)

### Settled by the owner (2026-12-03), done at 1.46.0
- The game-folder guard keeps one guarantee: the folder given to a run as its game is never
  written. No list of games (`games.json`), no Steam, Epic or GOG checks, no patched copy
  refused as a place, no "may be a game". ViWo's own dot-folders go into any folder named.

### Left for the owner: refusals and gates with no option (README "Philosophy" 3 and 6)
Each is said when it refuses; none depends on what a game is. Decide per line: keep, make it
an option, or turn it into a warning.
- [ ] `analysis` is a feature switch that is off by default, and its refusal carries the "you
  are responsible for having the right" text (`core/analysis/__init__.py`, doc 6.5 calls it
  "information, never a refusal"). The auditor's reading: point 3 allows one opt-in for
  anti-cheat and online titles only. Put `analysis` in the default features?
- [ ] The capture confirmation is asked once per game folder (and per patched copy), also when
  there is no warning to show; README says "you confirm once". One remembered confirmation?
- [ ] `capture` and the runtime agents need the executable inside the game folder: a launcher
  or wrapper outside it cannot be started.
- [ ] An extraction into a folder holding files ViWo did not write is refused even with
  `--on-existing new` (which would write a sibling folder and never touch it).
- [ ] `viwo unpack --out` needs a new or empty folder (a member named like a file already
  there would overwrite it: `ws.Names` checks its own names only).
- [ ] Moving, renaming and deleting (SORT, trash, a cleanup's apply and undo) need a ViWo
  workspace; a folder of the user's own can be scanned but not cleaned without converting it,
  and converting moves every file into groups. An option to clean a folder in place?
- [ ] A drive root or the home folder is never converted into a workspace.
- [ ] Conflicting mods are refused unless one declares `after`; no "apply in the order given".
- [ ] Hard caps with no option: a search needle's length, `--context` 4096, the `refs` window.
- [ ] The server refuses a `Host` it does not know (a hostname, a reverse proxy): no
  allowed-hosts key.
- [ ] `CONFORMANCE.md` rejects Special K for `hook.overlay` partly because it "works around
  CAPCOM's copy protection": that reason is against README point 5 and the byproduct rule (the
  licence screen it shows in the game is the other reason). Confirm or pin it.
- Kept, as the owner's own engineering rules: secrets refused in the ini (given per run),
  https-only checksummed downloads (`[tools]` points at anything installed by hand).

### Left by the SQC pass of 2026-12-03 (files 01 to 22 run in the real UI)
- [ ] `needs_key` cannot be reached from the UI: an encrypted archive is a warning in a run
  that completes (as SQC-EXT-07 asks), so the `ENCRYPTION KEY NEEDED` box never shows and the
  warning points at no key field. Link the warning to ENGINE OPTIONS?
- [ ] A killed `viwo capture` leaves qrenderdoc and renderdoccmd running (SQC-CAP-04 allows
  ending them by hand; the tree of a killed ViWo is not ViWo's to end, a job object would be).
- [ ] Small: EXTRACT's cancelled box has its own NEXT text; a recorded runbook's summary
  holds the recording time.
- [ ] The fixes of this pass's UI findings (the token alert, FILES SCANNED, the runbook SAVE,
  the workbook kept over a reload, INSTALL ALL MISSING, the landing with reduced motion, the
  SORT undo toast) are unit-tested where they have a server side and not yet re-run in a
  browser.
- Still NOT RUN, by what it needs: a real game of the engine (Unity, Unreal, IL2CPP, Ren'Py,
  anti-cheat titles), Frida and the worker packages, a network install, a guest OS or a
  LibVMI host, Firefox, a second machine, a frozen build.

### Left by the feature proofs (`sqc/proof/features/`, from 2026-12-03)
- [ ] 01: EXTRACT keeps the previous game's pick and engine options after DETECTION FAILED or
  a game change, and RUN stays enabled; for a game with a game plugin (Cyberpunk, Bannerlord)
  AUTO PICK names only that plugin while the run also uses the engine's, so the missing-tools
  box leaves the engine's tools out.
- [ ] 01: `--verbose` prints the ini path and the bindings, not every value with its source
  (doc 9.1); `--json static` prints text; a command is accepted under the wrong arm
  (`viwo dynamic detect`); `viwo info` prints its notes twice.
- [ ] 02: an encrypted container with no key anywhere (Unreal, Godot, a locked zip or xapk)
  counts as covered: the survey checks that a tool is bound, not that a key exists.
- [ ] 02: `Test-games` (a source port plus a data-only game) is surveyed as one game: the rule
  of doc 12.4 (one program in one sub-folder is one game) gives the wrong answer there; the
  library split ignores detection (a Ren'Py root splits into two generic games); a junction as
  a library member is followed outside the library.
- [ ] 02: the CLI stores no survey report and cannot list the stored ones (the GUI does both).
- [ ] 13: PNG bytes put into a `.txt` member pass the same-format check and then fail with
  no reason; a 32x32 PNG for a 64x64 Doom flat is written and reported verified (the packer
  does not check the size its format needs).
- [ ] 13: counts: some report lines are
  duplicated; new files outside `_added/` are ignored without a word; "NO EDITS YET" shows
  beside a list of skipped edits.
- [ ] 13: not proven: Unity `pack.unity` (needs a real Unity asset file), Ren'Py `.rpyc` to
  `.rpy` (needs a real compiled `.rpyc`).
- [ ] 04: a Godot PCK embedded in an executable has no packer (GDRE's `--pck-patch` takes an
  executable with `--embed`); Doom edits could go out as a PWAD (the engine's mod form, loaded
  with `-file`) and a Doom picture taller than 254 pixels is not written yet.
- [ ] 04: GameMaker texture pages in its QOI form are kept and named, not decoded (beside PNG
  pages they are not written out); a repainted GameMaker PNG almost never keeps its byte
  length, so its edit is refused at pack time and the plan does not warn before.
- [ ] 04: extracting a patched copy collects its `.viwo-patched/report.json` as a game file.
- [ ] 04: not proven: a real game of Godot, Defold, AGS, Bethesda, GameMaker, Genie, KiriKiri or
  LÖVE; a real NIF (skinned, SSE/FO4 shapes); AGS CLIB versions 6 to 20; LÖVE and KiriKiri
  loading the rebuilt files; Defold's XTEA against the engine.
- [ ] 05: Wolf RPG: a version 6 DXArchive may use 64-bit header fields and 64-byte entries
  (DxLib's DXArchive.h, GARbro); ViWo reads 32-bit fields, and the fixture shares that reading.
  Needs a real Wolf RPG game to settle.
- [ ] 05: GameMaker: one refused member fails its whole container; Ren'Py `overwrite` writes an
  RPA-2.0 archive back as RPA-3.0.
- [ ] 05: not proven: Unreal IoStore on a real `.utoc` and asset export (a real UE game);
  Cyberpunk Kraken members and CR2W (the game's Oodle); Total War DB tables, rigid models,
  PFH5; real Wolf RPG, GameMaker, TyranoScript and XNA LZX data; a game loading a change.
- [ ] 06: a replace that cannot remove a held file still leaves the workspace partly cleared
  (now said as `busy`); checking every file before removing any would avoid it.
- [ ] 14: the GUI's PATCHES view omits the changed files and the disassembly the CLI prints, and a
  hint names the CLI flag; the plan's disassembly of a patch inside an instruction starts
  mid-instruction; after an update the copy's set file is its AOB form; a job that finishes
  although CANCEL was pressed reads CANCELLED (core/jobs.py); `asm` on a non-PE file and other
  small wording.
- [ ] 07: the GUI's EXTRACT has no control for `core.decode` / `core.decode_video` (the API takes
  them); its live counters end wrong (FILES SCANNED, FILES DECODED); a successful fallback is
  missing from the result's warnings and shows at error level in the GUI log; Ctrl+C in a
  large carve waits for the scan (5 s on 600 MiB); two `viwo unpack` into one new `--out` at
  once both write; a killed `viwo unpack` leaves its temp folder; a damaged tar still gives
  nothing; tool messages and small wording (`0 embedded file(s)` before `Carved 3`).
- [ ] 15: `requires`/`after` have no GUI control (the API ignores them); the GUI's APPLY hides each
  file's state, CHECK takes only the first of several zips, its refusal box shows the game
  folder's next step; a later mod laid over an earlier one reads `adapts`, not `over`; no
  progress while mods are written; a file edited with size and time kept is not packed.
- [ ] 08: refs in code with no function list may read a real reference as "unread" (two
  hand-made ELF files); the overall search cap counts the files it did not search without
  naming them; junctions skipped without a word; `--text -iwad` is taken for an option (hint
  `--text=-iwad`); `POST /api/refs` with window 0 uses 40; small wording.
- [ ] 09: the copy a `replace` made, whose original was deleted from the trash by hand, is named
  on every undo (doc 5.2 says once); CLEANUP has no CANCEL of its own (JOBS has); `Applied 0
  action(s); undo with --undo <id>` offers an undo of nothing; the CLI text never shows where a
  rename went.
- [ ] 17: no way to give the game launch arguments or environment variables (`SDL_RENDER_DRIVER`,
  `-vulkan`); a capture could run from a patched copy, as agents do, so the game's own writes
  stay out of its folder (the owner's call: some games must run where installed);
  `alreadyStatic` counts earlier captures too; the GUI shows TOOL NOT INSTALLED for a game with
  no agent, asks the confirmation every run, and its step strip says GATHER skipped; raw
  RenderDoc lines; `notCopied` without folders; `.viwo-tools.json` copied into the copy.
- [ ] 17: not proven: a real IL2CPP or Unreal game under its agent, attended F12, Vulkan and
  Direct3D 12 captures, TF2 with Steam running.
- [ ] 03: a duplicate whose name differs only in case is recorded in provenance as
  `png/tex.png` while the file on disk is `Tex.png`.
- [ ] 03: not proven: a child tool killed by a cancel mid-archive (needs a fixture that keeps
  7z or vgmstream busy), the BROWSE pickers (a native dialog headless Edge cannot drive).

### Docs the audit found stale
- [ ] The coverage figures disagree and are both old (`CONFORMANCE.md` 17.5: 98.6 / 95.3 at
  1.6.23; HANDOFF: 98.2 / 95.0 at 1.20.58). Measure again.
- [ ] README "you confirm once" against doc 11.1 (once per game folder): see above.
