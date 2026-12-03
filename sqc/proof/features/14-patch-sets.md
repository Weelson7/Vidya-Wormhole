# Binary patch sets: proof at v1.46.6 (2026-12-03)
Scope: doc 18.8 patch sets: `viwo patch GAME SET [--plan] [--out DIR]`, `--status`, `--update [--plan]`;
`POST /api/patch`; PATCHING > PATCHES + MODS > PATCH SET (CHECK, APPLY, GAME UPDATED?, FIND AGAIN,
RE-APPLY); the places that make entries (SEARCH > COPY PATCH, SEARCH > WHO USES IT > COPY PATCH,
`viwo refs`). Entry kinds: offset (+ original), pattern (AOB, `??`, `at`), rva, asm (Keystone).
Out of scope: mod packages (doc 18.9) beyond what a patch set shares with them; live patching
under isolation (doc 11.8).
Game used: a copy of `Test-games\chocolate-doom\engine` (Chocolate Doom 3.1.0, 32-bit PE) in
scratch, plus hand-built binaries. Tools: Keystone 0.9.2 `kstool` (pinned, main checkout's
`third_party`, by a `[tools]` line), capstone 5.0.9 (venv).

## Verdict
PROVEN WITH DEFECTS. CLI: every entry kind lands exactly the given bytes at exactly the given
place and no other byte of any file changes (byte diffs over whole folders, a 1 GiB file, an x64
and an x86 PE), the patched Chocolate Doom runs and shows the patch in its window title, the
contract's refusals hold and the game folder is never written; but a malformed set can end as
`internal`, a plan reads the game while apply reads an existing copy, and UPDATE loses a set when
two sets sit within one AOB window (D6) or when a patch had no unique pattern (D7), and Ctrl+C
during an update leaves a copy ViWo then refuses (D20). GUI: CHECK, APPLY, re-apply, GAME
UPDATED?, FIND AGAIN, RE-APPLY and COPY PATCH (game hits, WHO USES IT) give the CLI's results
byte for byte; CANCEL JOB stops nothing while JOBS says CANCELLED (D18), and COPY PATCH on a
workspace hit names a path the game does not have (D13).

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Every entry kind in one set, `--plan` then `--out` (offset+original as hex string; offset as a JSON number without original; pattern with `??` and `at: 15`; rva+original+patched; rva+asm through kstool; a pattern in `data dir/ünï cödé.bin`) | PROVEN | see 20 | plan: 6 x `ready`, nothing written (game tree hash equal, `--out` folder not created). apply: `verified: true`, `notCopied: []`; byte diff of the copy against the game over all 39 files: exactly 5 ranges in the exe (0x7e0 c7->90, 0x7bf39 43->58, 0x7bf84 `69 73`->`49 53`, 0x7c0c8 `43 68`->`5a 5a`, 0x82e14 14 bytes) and 1 in the sub-folder file (0x3e9 `ad be`->`00 00`); every other byte of every file equal; marker holds `applied.json, kinds.aob.patch.json, kinds.diff.txt, kinds.patch.json, kinds.report.json` |
| 2 | A patched copy that runs and shows the patch | PROVEN | N/A | set `title`: offset 0x82e14 `Chocolate Doom` -> `ViWo-Proof-14!`; the copy started with `-iwad freedoom1.wad -window`: window title `Freedoom: Phase 1 - ViWo-Proof-14! 3.1.0` (the unpatched copy: `Freedoom: Phase 1 - Chocolate Doom 3.1.0`); process ended after, none left |
| 3 | Refusals as the contract lists them, each by `--plan` (exit 0, `ok: false`, the row's status) and by `--out` into a new folder (exit 1 `failed`, folder not created, game tree hash equal): expected bytes differ; pattern 0 times; 12 times; `00 00 00` (127707 overlapping matches); offset past the end, straddling the end, exactly at the end, `-1`; file missing, `../cd/...`, `C:/Windows/win.ini`, no `file` key; two entries writing the same bytes (offset+offset with the name in other case; pattern+offset with `./` before the name) | PROVEN | see 21 | e.g. `mismatch (found 43 68 at 0x7bf39)`, `pattern matches 0 times (needs exactly one)`, `out of range: 2 byte(s) at 0xe960d in a 0xe960e-byte file`, `missing (no such file in the game folder)`, both rows `overlap` `patches 1 (0x7bf75-0x7bf75) and 2 (0x7bf75-0x7bf75) write the same bytes` |
| 4 | Malformed set files: not JSON, empty file, schema 2, empty or non-list `patches`, bad hex `GG`, `??` in `patched`, `5858` glued, empty `patched`, offset `abc`, RVA in no section, RVA on a non-PE, asm Keystone refuses, set file missing, set path a folder | PROVEN | see 21 | `invalid_request` exit 2 naming the cause (`bad byte 'GG' in 'GG'`, `a patch set needs schema 1 and a non-empty patches list`, `Keystone could not assemble 'blorp eax, 1'`), nothing written |
| 5 | Malformed set files that end as `internal` (no cause in the user's terms, "attach a bug report"): an entry without `patched`/`asm`; `"at": "0x2"`; an entry that is a string; a top-level JSON list | FAILED | see 21 | `internal: KeyError: 'patched'`, `ValueError: invalid literal for int() with base 10: '0x2'`, `AttributeError: 'str' object has no attribute 'get'`, `AttributeError: 'list' object has no attribute 'get'`; exit 1. Nothing written (D1) |
| 6 | Odd but accepted, said nowhere: `offset` and `pattern` both given (offset ignored, pattern used); `at: -1` and `at: 40` (bytes written outside the pattern); `asm` on a non-PE file (assembled as x64 at the offset, written into `COPYING.html`); `original` longer than `patched` refused as `found 43 at 0x7bf39` although `43 68 6F 63` is there; a set saved with a UTF-8 BOM refused (`Unexpected UTF-8 BOM`) | FAILED (blemishes) | - | diffs of the copies: `pattern-and-offset` wrote 0x7bf75 (the pattern's place, not 0x10); `at-negative` wrote 0x7bf74; see D2, D3 |
| 7 | The same set applied twice into its copy | PROVEN | see 22 | every row `already`, `verified: true`; the copy's bytes equal before and after; `applied.json` still one entry `kinds` |
| 8 | A second set stacked on a copy (other bytes) | PROVEN | - | `ready`, verified; diff now 7 ranges in the exe (the 5 of set 1 + `OTHER-SET-HERE` at 0x7ff2e) + the sub-folder file; `applied.json` `['kinds', 'other']` |
| 9 | A set over bytes another set already changed: with `original` (game bytes) | PROVEN (refused) / FAILED (plan) | - | apply: exit 1 `mismatch (found 56 69 57 6f ... at 0x82e14)`, copy unchanged. But `--plan` (with or without `--out`) says `ready`: the plan reads the game, apply reads the copy (D4); the message says "does not fit this game" though it is the copy's other set |
| 10 | A set over bytes another set changed, without `original` | FAILED (silent) | - | `ready`, the earlier set's bytes overwritten (`ViWo` -> `OVER`), no warning; both sets stay in `applied.json` claiming the same bytes (D5) |
| 11 | UPDATE on a game changed in place (16 bytes inserted at 0x70000, 1 byte appended), set of 4 (offset, AOB with `??`, rva+asm, sub-folder file) | PROVEN | see 23 | `--status`: `current` before; after the shift `game changed` naming `chocolate-doom.exe`. `--update --plan`: `moved` 536084->536100 and 507780->507796, `same` 2016 and 1001, `ok: true`, nothing written. `--update`: `applied: 1`, `verified: true`, warning `the copy was rebuilt from the game...` in the CLI; byte diff copy vs updated game exactly 0x7e0, 0x7bf94, 0x82e24 (+16) and 0x3e9 in the sub-folder file; game unchanged; `--status` again `current` |
| 12 | UPDATE when a patch is lost (its place zeroed in the game) | PROVEN | see 23 | plan row `lost`, `why: pattern matches 0 times (needs exactly one)`, `ok: false`; `--update`: `viwo: failed: the patches cannot all be found in this version: upd: a patch is lost` / `hint: nothing was written; --plan lists each patch`, exit 1; copy tree and marker byte-identical before/after |
| 13 | UPDATE with two stacked sets whose bytes are within one AOB window (set A `6F 63`->`59 59` at 0x7bf3b, then set B `43 68`->`58 58` at 0x7bf39), game changed elsewhere | FAILED | - | `--update --plan`: `ok: true`, both `same`. `--update`: rebuilds the copy, applies A, then `viwo: failed: ... mismatch (pattern matches 0 times)`, exit 1; the copy is left rebuilt with A only: B's bytes, `setb.*` files and its `applied.json` entry are gone (D6) |
| 14 | A patch with no unique signature (inside a run of zeros), then UPDATE | FAILED | - | apply: exit 0, no warning in the CLI or the result (only `diff.txt`: `no AOB: no unique signature of up to 64 bytes around 0x6d656`); `applied.json` `noPattern: 1`. `--update --plan` and `--update`: `invalid_request: a patch set needs schema 1 and a non-empty patches list` instead of the row `lost` with its reason (D7) |
| 15 | After an UPDATE the copy's own set file is replaced by its AOB form | FAILED (blemish) | - | `.viwo-patched\upd.patch.json` after the update holds the AOB form (`title: update proof (AOB)`, no `asm`, no `original`); doc 18.8 EXPORT: "and the set itself" (D8) |
| 16 | Where a copy may go: `--out` = the game, inside it, holding it, a user's non-empty folder, a file; `--update --out` = the game | PROVEN | see 24 | exit 3 `refused` `the patched copy (...\cd) is the game folder`, `is inside the game folder` (`sub` not created), `the game folder ... is inside the patched copy`, `...users-own is not empty and is not a ViWo patched copy` (`mine.txt` alone after); exit 2 `...a-file.bin is a file: the patched copy is a folder` |
| 17 | Argument errors: no `--out` and no `--plan`; game missing or a file; `--status` without `--out`, on a folder that is no copy, on an empty folder; `--update --plan` on no copy | PROVEN | see 24 | `give --out <folder> (or --plan)` exit 2; `game folder not found: ...` exit 1; `give --out <the patched copy>` exit 2; `no patch set was applied to ...` exit 1. Blemishes: `--status --out <missing folder>` says `give --out <the patched copy>` though one was given; a set file given with `--status` is ignored without a word |
| 18 | `--plan` writes nothing, also with `--out` an existing copy | PROVEN | see 20 | game and copy tree hashes and marker bytes equal before/after; but that plan reads the game, not the copy (D4) |
| 19 | GUI: PATCHES + MODS > PATCH SET, the view's controls | N/A | PROVEN | headless Edge: GAME FOLDER, PATCH SET FILE, PATCHED COPY (+ BROWSE each), CHECK, APPLY, the update note, GAME UPDATED?, FIND AGAIN, RE-APPLY; no page errors |
| 20 | GUI: CHECK then APPLY with the 6-kind set (row 1) | see 1 | PROVEN | CHECK: `PATCH CHECK` `OK`, table `FILE STATUS OFFSET REASON OLD NEW`, 6 x `ready` with the CLI's offsets; APPLY: run log `Copying the game to ...gui-kinds`, `Copied game files: 38`, `Patched copy ready: 6 patch(es)`, `VERIFIED true`; the copy's byte diff against the game is identical to the CLI copy's (same 6 ranges, nothing else). The plan's disassembly (doc 18.8 PLAN) is not shown in the GUI: the table keeps scalar columns only |
| 21 | GUI: refusals: overlap (CHECK), mismatch, entry without `patched`, top-level list, not JSON, pattern 12 times (CHECK), set file missing | see 3-5 | PROVEN (D1 also here) | `PATCH CHECK SEE BELOW` with both rows `overlap ... write the same bytes`; `PATCH APPLY FAILED // IT DID NOT WORK the patch set does not fit this game: ...mismatch (found 43 68 at 0x7bf39)` `code: failed`; `// CHECK YOUR INPUT cannot read the patch set ...` `code: invalid_request`; `// NOT FOUND Patch set not found: ...` `code: not_found`; but `// SOMETHING BROKE INSIDE VIWO KeyError: 'patched'` "This is a bug, not your mistake" `code: internal` (and the same for the list); `gui-bad` never created |
| 22 | GUI: APPLY again into the same copy | see 7 | PROVEN | 6 x `already`, `VERIFIED true`, `Patched copy ready: 6 patch(es)` (no copy step). The panel's `GAME` then shows the copy's path (`...out\gui-kinds`), not the game: the report's `game` is the folder planned against (D9) |
| 23 | GUI: GAME UPDATED?, FIND AGAIN, RE-APPLY on a copy made by APPLY (set of 4), the game then shifted (16 bytes at 0x70000), then a patched place zeroed | see 11-12 | PROVEN | before: `CHANGED false`, `upd ... current`; after the shift `CHANGED true`, `game changed`; FIND AGAIN `SAME 2 MOVED 2 LOST 0 OK true`, rows `moved 536084 536100`, `moved 507780 507796`; RE-APPLY `VERIFIED true`, run log `the copy was rebuilt from the game: ...`; copy diff vs the shifted game = the CLI's (0x7e0, 0x7bf94, 0x82e24, sub-folder 0x3e9); then `current`. Zeroed: FIND AGAIN `SAME 3 MOVED 0 LOST 1 OK false`, row `lost 507796 pattern matches 0 times (needs exactly one)`; RE-APPLY `PATCH UPDATE FAILED // IT DID NOT WORK ... upd: a patch is lost`, HINT `nothing was written; --plan lists each patch` (a CLI flag in the GUI); copy hashes equal before/after. GAME UPDATED? does not name the changed files (the `changed` list is not shown) (D11) |
| 25 | GUI: the crossing sets of row 13 (APPLY seta, APPLY setb, game shifted, FIND AGAIN, RE-APPLY) | see 13 | FAILED | FIND AGAIN `MOVED 2 LOST 0 OK true`; RE-APPLY: `Copied game files: 38`, `Patched copy ready: 1 patch(es)`, then `PATCH UPDATE FAILED // IT DID NOT WORK the patch set does not fit this game: ... pattern matches 0 times`; the copy left with seta's bytes only (diff `0x7bf4b 6f 63 -> 59 59`), `setb.*` gone from `.viwo-patched` (D6) |
| 26 | Entries from content search: a hit in the game folder, in one file, in a workspace, each as its AOB and offset form, `patched` filled in, then `--plan` / CHECK on the game | PROVEN (game folder, one file) / FAILED (workspace) | PROVEN / FAILED | game folder: `{"file": "chocolate-doom-setup.exe", "pattern": "43 68 6F 63 ... 20 69", "at": 0}` -> `ready`; one file: `chocolate-doom.exe` -> `ready` at 507765 (`43`->`59`), CLI and GUI COPY PATCH give the same entry. Workspace (WHERE = an extraction of the same game): the entry names `exe/chocolate-doom.exe` (the workspace's group folder), and CHECK / `--plan` on the game answer `missing (no such file in the game folder)` (D13). The offset form carries `original` = the whole 22-byte match, so a 1-byte `patched` is `mismatch (found 43 at 0x7bf75)` (D3) |
| 27 | Entries from `viwo refs` / SEARCH > WHO USES IT (value 0x47e374 -> 0x47e375) | PROVEN | PROVEN | CLI: `mov dword ptr [esp], 0x47e374`, patch `{"file": "chocolate-doom.exe", "offset": "0x1dc5", "original": "74 e3 47 00", "patched": "75 e3 47 00"}`, sig `C7 04 24 74 E3 47 00 E8 at 3`; both forms `ready` at 7621. GUI: the same row, COPY PATCH put `{"file": "chocolate-doom.exe", "pattern": "C7 04 24 74 E3 47 00 E8", "at": 3, "patched": "75 e3 47 00"}` on the clipboard; CHECK `ready 7621`, APPLY verified, the copy differs from the game in the one byte 0x1dc5 `74`->`75`. The plan's disassembly of that entry starts at the immediate, not the instruction: `old 4029c5: je 0x4029aa`, `new 4029c5: jne 0x4029aa` for a `mov dword ptr [esp], imm32` at 0x4029c2 (D14) |
| 28 | Two runs into one new copy at once (20,000-file game) | PROVEN | PROVEN | CLI+CLI: the second exit 1 `busy` `workspace ...\race-new is locked by another ViWo process, which still runs`, hint names the lock file; the first finished `ok` and the copy holds the one patch. CLI then GUI APPLY into the same copy: `PATCH APPLY FAILED // WORKSPACE BUSY`, same message and lock file, `code: busy` |
| 40 | `asm` in a 64-bit PE (a copy of `notepad.exe`): `jmp <entry+0x100>` at the entry RVA | PROVEN | not run | `e9 fb 00 00 00` (rel32 251 = 0x100 - 5, assembled at its own VA 0x1400019c0), disasm `jmp 0x140001ac0`; apply verified, the copy differs in exactly 0x19c0-0x19c4 |
| 29 | Ctrl+C in the CLI while the copy is made | PROVEN | see 30 | exit 130 at once, `cancelled` `stopped by Ctrl+C`; the copy left with 1,344 of 20,038 files and its marker saying `copying`; the same command again redid the copy (`Copied game files: 20,038`), `ready`, `ok`, and the byte diff against the game is the one patch, nothing else |
| 30 | GUI: CANCEL JOB on a patch APPLY while it copies (20,038 files) | N/A | FAILED | CANCEL JOB clicked 3.2 s after APPLY; the run went on copying for 43 s to the end and patched the copy; JOBS then says `PATCH SET CANCELLED 44.2 s`, while PATCHES + MODS says `PATCH APPLY DONE`, `Copied game files: 20,038`, `Patched copy ready: 1 patch(es)`. The cancel stopped nothing and the two views disagree (D18) |
| 31 | EXPORT: `<set>.diff.txt`, `<set>.aob.patch.json`, `<set>.report.json`, the set, `applied.json` | PROVEN | - | all five in `.viwo-patched\`; the AOB form has one entry per patch, patterns grown until unique (8 to 24 bytes), the asm entry as its bytes (`C7 05 60 60 4D 00 01 00` -> `90`). After a re-apply (all `already`) `diff.txt` reads `0x82e14: 56 69 ... -> 56 69 ...` (old = new): the first apply's original bytes are overwritten (D15) |
| 32 | The exported AOB set applied to a new copy of the same game | PROVEN | - | 6 x `ready`, the copy byte-identical to the one the original set made. But `--status` then lists a phantom set `kinds` `unknown` beside `kinds.aob` `current`, and `changed: true` with no change (D16) |
| 33 | A copy's own exported AOB file applied to that copy (BROWSE into `.viwo-patched\`) | FAILED | - | exit 1 `internal: SameFileError: ... kinds.aob.patch.json and ... are the same file`, after the writes and exports were done (D17) |
| 34 | Paths with spaces and non-ASCII: game `jeu à tester ü`, set `titre é.patch.json`, copy `copie ü ñ` / `copie gui ü`; a target file `data dir/ünï cödé.bin` (rows 1, 11) | PROVEN | PROVEN | CLI and GUI: `ready`, verified, the copy differs from the game only at 0x82e14; marker files `titre é.aob.patch.json` etc.; `--status` / GAME UPDATED? `titre é ... current` |
| 35 | GUI: the set over bytes another set changed (row 9) | see 9 | PROVEN (refused) / FAILED (CHECK) | CHECK says `ready 536084`; APPLY `PATCH APPLY FAILED // IT DID NOT WORK ... mismatch (found 56 69 57 6f ... at 0x82e14)`: CHECK and APPLY disagree on an existing copy (D4) |
| 36 | GUI: FIND AGAIN / RE-APPLY on the copy whose patch had no unique pattern (row 14) | see 14 | FAILED | GAME UPDATED? `np ... current`; FIND AGAIN and RE-APPLY `PATCH UPDATE FAILED // CHECK YOUR INPUT` `code: invalid_request` (the set-format message), no row `lost` (D7) |
| 37 | A 1 GiB file in the game: a pattern with `??` and an offset patch 1 MiB before its end | PROVEN (bytes) / FAILED (memory) | not run | plan 12.1 s, peak RSS 1,058 MB; apply 25.5 s, `verified`, peak RSS 4,128 MB; the copy differs from the original in exactly 0x3ff00004, 0x3ff00008, 0x3ff00009. Memory is about four times the file's size: the file is read whole for the plan, before and after the write and for the AOB export (D19). A multi-GB pak was not tried (it would pass the machine's free memory) |
| 38 | An `asm` entry without Keystone (an ini without the `[tools]` line) | PROVEN | not run | exit 1 `unavailable: an asm patch needs Keystone`, hint `install Keystone (GPL-2, run as a separate process): viwo install keystone` |
| 39 | Ctrl+C during `--update` (the rebuild of a 20,038-file copy that held one set) | FAILED | N/A (GUI cancel stops nothing, row 30) | exit 130 `cancelled`; the copy left with 3,046 files and no `.viwo-patched` at all: `applied.json` and the AOB forms are gone (they were moved to a temp folder that the interrupt deleted). Then `--status` / `--update --plan`: `not_found: no patch set was applied to ...`, and a fitting set into it: `refused: ...big-gui is not empty and is not a ViWo patched copy`: the copy can only be deleted by hand (D20) |
| 24 | GUI: APPLY into a user's non-empty folder, into the game, into a relative path | see 16 | PROVEN (wording differs) | game: `// REFUSED the patched copy (...\cd) is the game folder`; relative: `// CHECK YOUR INPUT out must be an absolute folder`; user's folder: refused, `mine.txt` alone after, but the GUI says `...users-own is not a ViWo workspace: nothing in it is moved or deleted` / HINT `extract a game into it first, or open a workspace ViWo made`, where the CLI says `is not empty and is not a ViWo patched copy` (D10) |

| 41 | The game folder never written; nothing left running | PROVEN | PROVEN | `Test-games\chocolate-doom\engine` file hashes equal to the start's after all runs; the scratch game `cd` exe hash `94F627BD...` start and end, no new entry in it but the `data dir` this proof added before row 1; every run's script compared the game tree hash before/after; no `chocolate-doom` process after each start |
| 42 | `viwo patch` text output (no `--json`) | FAILED (blemish) | N/A | the generic formatter prints the raw result JSON (results, disasm lists) instead of a summary (D21) |

## Defects
Most severe first. File:line are suspected places from reading the code at v1.46.6.

- **D6 UPDATE loses a set when two sets lie within one AOB window (severe; UPDATE unfit for
  stacked sets that touch nearby bytes).** Steps: copy the game; `patch GAME seta --out C`
  (`0x7bf3b` `6F 63`->`59 59`), `patch GAME setb --out C` (`0x7bf39` `43 68`->`58 58`); change the
  game elsewhere; `--update --plan` (ok, both same/moved); `--update`. Expected (18.8 UPDATE): the
  copy rebuilt with both sets, or "when one patch is lost nothing is written". Got: the copy is
  cleared, rebuilt, seta applied, then `failed: ... mismatch (pattern matches 0 times)`, exit 1;
  the copy keeps seta only, `setb.*` and its `applied.json` entry are gone. Same in the GUI (FIND
  AGAIN `OK true`, RE-APPLY fails after `Copied game files: 38`). Cause: the plan locates each set
  alone in the game (`core/patch_update.py:109-117`), the update applies them in turn to the
  copy (`:133-139` -> `patchsets.apply` reuse plans against the copy, `core/patchsets.py:207-208`),
  and setb's AOB pattern was grown on the game's bytes (`patchsets.py:187-192`), which seta has
  since changed.
- **D20 Ctrl+C during `--update` leaves a copy without its marker or records (moderate-severe).**
  Steps: a 20,038-file copy with one set; change the game; `patch GAME --update --out C`; Ctrl+C
  after 4 s. Expected: a cancel said, the copy ViWo's to redo (as 18.3 COPY promises for a cut
  copy). Got: exit 130 `cancelled`; 3,046 files left, no `.viwo-patched` (applied.json and the
  AOB forms deleted with the temp folder); `--status`: `no patch set was applied`; a fitting set
  into it: `refused: ... is not empty and is not a ViWo patched copy`. Cause: `prepare_copy`
  deletes the old copy before it writes the marker (`core/roundtrip.py:138-143`); the AOB forms
  live only in a temp folder during the rebuild (`core/patch_update.py:133-138`).
- **D18 GUI CANCEL JOB does not stop a patch run (moderate).** Steps: PATCHES APPLY on a
  20,038-file game into a new copy; JOBS > CANCEL JOB after 3 s. Expected: the run stops (or the
  cancel is refused and said); JOBS and PATCHES agree. Got: the copy went on 43 s to the end and
  was patched; JOBS `CANCELLED`, PATCHES `PATCH APPLY DONE ... Patched copy ready`. Cause: the
  cancel token is never passed (`api/handlers_tools.py:159-160`, `:130-131`;
  `core/patchsets.py:216` calls `prepare_copy` without `(sink, cancel)`); `core/jobs.py:117`
  then marks the finished job `cancelled`. RE-APPLY has the same path.
- **D4 The plan reads the game, apply reads an existing copy (moderate).** Steps: a copy where set
  A changed 0x82e14; set C with `original` = the game's bytes there; `--plan --out COPY` (or GUI
  CHECK). Expected: `--plan` says where each patch lands in what APPLY will write. Got: `ready`;
  APPLY then `mismatch (found 56 69 ...)`. Cause: `cli_patch.py:33-34` and
  `api/handlers_tools.py:154-157` plan against the game; `web/js/views/patches.js:97-98` sends no
  `out` for CHECK; `patchsets.apply` plans against the copy (`patchsets.py:207-208`). The refusal
  also says "does not fit this game" when the copy's other set is the cause.
- **D13 COPY PATCH / search entries from a workspace name the workspace path (moderate).** Steps:
  extract the game; SEARCH WHERE = the workspace (or `viwo search WS`), text `Chocolate Doom is
  free`; COPY PATCH; fill `patched`; CHECK on the game. Expected (ui.md SEARCH, COPY PATCH "a patch
  set entry"): an entry the game's set accepts. Got: `"file": "exe/chocolate-doom.exe"`, CHECK
  `missing (no such file in the game folder)`. Cause: the hit's path is relative to WHERE
  (`core/search.py:109`, `:197`; `web/js/views/search.js:117-119`); the provenance's game path is
  not used.
- **D7 A patch with no unique signature (moderate).** Steps: an offset patch inside a run of 300
  zero bytes; apply; `--update --plan` / FIND AGAIN. Expected (18.8 UPDATE): the patch `lost`
  with "had no unique pattern"; and never silent at apply time. Got: apply exit 0 with no
  warning (only `diff.txt` says `no AOB`); the AOB form has `patches: []`; FIND AGAIN / RE-APPLY:
  `invalid_request: a patch set needs schema 1 and a non-empty patches list`. Cause:
  `core/patch_update.py:95` loads the AOB form through `patchsets.load`, which refuses an empty
  list (`core/patchsets.py:50-53`); `patchsets.py:193-195` only writes the note into the diff.
- **D19 Memory about four times the patched file's size (moderate for data files).** A 1 GiB file:
  plan peak RSS 1,058 MB, apply 4,128 MB. A patch to a multi-GB pak or archive would pass this
  machine's free memory. Cause: whole-file reads in `core/patchsets.py:113` (locate), `:171` and
  `:175` (write: before and after), `:192` (export).
- **D1 Malformed entries end as `internal` (blemish; nothing is written).** An entry without
  `patched`/`asm` (`KeyError: 'patched'`), `"at": "0x2"` (`ValueError`), an entry that is a string,
  a top-level list (`AttributeError`); exit 1, GUI "SOMETHING BROKE INSIDE VIWO ... This is a bug,
  not your mistake". Expected: `invalid_request` naming the entry. Cause: `core/patchsets.py:45-54`
  checks only the top level; `:86` `int(patch.get("at", 0))` is outside the `try`; `:118`
  `patch["patched"]`.
- **D5 A later set overwrites an earlier set's bytes without a word (blemish, feeds D6).** A set
  with no `original` over bytes set `kinds` wrote: `ready`, written, no warning; `applied.json`
  keeps both. `core/patchsets.py:203-229` checks overlaps only inside one set.
- **D16 An exported AOB set applied as a set makes a phantom set (blemish).** `patch GAME
  C1/.viwo-patched/kinds.aob.patch.json --out C2`; `--status`: a set `kinds` `unknown` beside
  `kinds.aob` `current`, `changed: true` (GAME UPDATED? `CHANGED true`) though nothing changed.
  `core/patch_update.py:63-72` (the glob of `*.aob.patch.json` takes the set's own copy
  `kinds.aob.patch.json` for an older set `kinds`).
- **D3 `original` of another length than `patched` (blemish).** `original` `43 68 6F 63`, `patched`
  `58` at 0x7bf39: `mismatch (found 43 at 0x7bf39)` though the original bytes are there. A search
  hit's offset form (COPY PATCH without a signature) carries the whole match as `original`, so
  any shorter `patched` fails this way. `core/patchsets.py:123-126` compares only `len(patched)`
  bytes.
- **D14 The plan's disassembly of a patch inside an instruction (blemish, misleading).** A `viwo
  refs` constant (imm32 of `mov dword ptr [esp], 0x47e374` at 0x4029c2) is shown as `4029c5: je
  0x4029aa` -> `jne`. `core/patch_tools.py:136-146` (`around`) decodes from the patched byte, not
  from the start of the instruction holding it.
- **D2 Accepted without a word (blemish).** `offset` and `pattern` together (offset ignored);
  `at` outside the pattern (-1, 40); `asm` on a non-PE file (assembled as x64 at the file offset).
  `core/patchsets.py:79-97`, `core/patch_tools.py:76-78`. A set saved with a UTF-8 BOM (Windows
  editors) is refused (`Unexpected UTF-8 BOM`), said; `patchsets.py:47` reads `utf-8`, not
  `utf-8-sig`.
- **D10 GUI refusal of a user's non-empty folder gives the workspace rule (blemish).** GUI: `... is
  not a ViWo workspace: nothing in it is moved or deleted`, HINT `extract a game into it first`;
  CLI: `... is not empty and is not a ViWo patched copy`. `api/app.py:146-152` (the lock's
  foreign-folder check) answers before the copy's own check.
- **D11 GUI shows less than the result (blemish).** GAME UPDATED? does not name the changed files;
  CHECK does not show the disassembly (doc 18.8 PLAN); RE-APPLY's hint says ``--plan`` (a CLI
  flag). `web/js/views/patches.js:64-71` keeps scalar columns only; `core/patch_update.py:130`.
- **D8 After UPDATE the copy's set file is its AOB form (blemish).** `.viwo-patched\upd.patch.json`
  becomes the AOB form (no `asm`, no `original`); 18.8 EXPORT says the set travels with the copy.
  `core/patch_update.py:136-139` re-applies the kept AOB forms named `<set>.patch.json`.
- **D9 The report's `game` names the copy on a re-apply (blemish).** GUI `GAME ...\out\gui-kinds`.
  `core/patchsets.py:208` plans against the copy and `plan` records that folder as `game`.
- **D15 A re-apply overwrites the byte diff with old = new (blemish).** `kinds.diff.txt` after a
  re-apply: `56 69 ... -> 56 69 ...`. `core/patchsets.py:222-223`.
- **D17 A copy's own AOB file applied to that copy: `internal: SameFileError` after the writes
  (blemish).** `core/patchsets.py:224`.
- **D21 `viwo patch` text output is raw JSON (blemish).** `cli.py:258`, no `patch` entry in
  `cli_format.FORMATTERS`.
- **D22 Small CLI wording (blemish).** `--status --out <missing folder>` answers `give --out <the
  patched copy>`; a set file given with `--status`/`--update` is ignored without a word
  (`cli_patch.py:29-30`, `:46-47`).

## Not provable on this machine
- capstone missing (the disassembly left out, said): the venv's capstone was not removed (no
  changes to the shared interpreter).
- A multi-GB target file (D19 would exhaust this machine's free memory; not run on purpose).
- A real game update (two published versions of one game): imitated by inserting/zeroing bytes.
- Linux.
- Running the game from the GUI: the GUI has no launcher for a patched copy (N/A); the visible
  proof (row 2) was by starting the copy's exe.

## How it was run
- Python: `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe` (3.10.6),
  `-m viwo --ini <scratch>\p14\home\startup.ini` from the worktree `viwo-a2` at v1.46.6.
- ini: the worktree's `startup.ini` with `auto_install = off`, port 8292, and
  `[tools] keystone = <main>/third_party/keystone/keystone-0.9.2-win64/kstool.exe`.
- Game: `<scratch>\p14\games\cd` = a copy of `Test-games\chocolate-doom\engine`, plus
  `data dir\ünï cödé.bin` (4,096 seeded random bytes, `DE AD BE EF 11 22 33 44` at 1000).
  Other "games" were copies of it changed in place to imitate updates: 16 bytes
  (`00..0F`) inserted at 0x70000 of the exe and one byte appended; then `Chocolate Doom is free`
  zeroed. `big` = `cd` + 20,000 files of 1 KiB; `large` = the exe + a 1 GiB `data.pak`; `x64` = a
  copy of `C:\Windows\System32\notepad.exe`.
- Every CLI run: `viwo --ini ... --json patch GAME SET (--plan | --out COPY)`,
  `patch GAME --status --out COPY`, `patch GAME --update [--plan] --out COPY`, also
  `viwo search`, `viwo refs`, `viwo extract` for the entry makers. A helper diffed the copy
  against the game file by file, byte by byte (every differing range listed, missing/extra files
  and size changes reported), and hashed the game tree before and after.
- Sets used (as in the rows): `kinds` (row 1), `title` (`{"file": "chocolate-doom.exe", "offset":
  "0x82e14", "original": "43 68 6F 63 6F 6C 61 74 65 20 44 6F 6F 6D", "patched": "56 69 57 6F 2D
  50 72 6F 6F 66 2D 31 34 21"}`), `upd` (row 11), `seta`/`setb` (row 13), 36 malformed and
  refused variants (rows 3-6).
- The visible proof: the copy started as `chocolate-doom.exe -iwad <Test-games>\freedoom\freedoom1.wad
  -window -nosound -nomusic -nograbmouse -width 640 -height 400` from a copy of the patched copy;
  `MainWindowTitle` read after the window appeared; the process stopped.
- Ctrl+C: the CLI started in a new console, `AttachConsole` + `GenerateConsoleCtrlEvent(CTRL_C_EVENT)`
  after 3-4 s.
- GUI: `viwo --ini ... serve --no-browser --port 8292`; Edge 158 `--headless=new
  --remote-debugging-port=9352 --user-data-dir=<scratch>\edge`; a CDP script (from the brief's
  `cdp.mjs`) set the fields `pt-game`, `pt-set`, `pt-out`, `se-target`, `se-value`, `rf-value`,
  `rf-to`, clicked CHECK, APPLY, GAME UPDATED?, FIND AGAIN, RE-APPLY, SEARCH, COPY PATCH, WHO USES
  IT, FIND, the job chip and CANCEL JOB, read the panels' text and the clipboard
  (`Browser.grantPermissions` clipboardReadWrite, focus emulation).
- Tools: Keystone 0.9.2 `kstool.exe` (pinned), capstone 5.0.9, Python 3.10.6, Node, Edge 158.
- Left behind: nothing. The server, Edge and every game start were ended; the scratch `p14`
  (no links in it) was deleted after the run.
