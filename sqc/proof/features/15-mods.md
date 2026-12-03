# Mod packages: proof at v1.46.8 (2026-12-03)
Scope: doc 18.9 (`viwo/core/mods.py`, `core/mods_apply.py`): `viwo mod pack|check|apply`, the
API job kind `mod` (`POST /api/mod`) and the GUI's PATCHES + MODS > MOD PACKAGE (CHECK / PACK /
APPLY, RUN), plus the copy rules of 18.1-18.2/18.6, the AOB patches of 18.8 and the lock of doc
12. Game: a scratch copy of Chocolate Doom 3.1.0 (`Test-games\chocolate-doom\engine` +
`freedoom2.wad`); copies made by `viwo patch` and by `viwo repack` of a WAD lump. Out of scope:
patch-set behaviour already proven in 14-patch-sets (only cross-referenced).

## Verdict
PROVEN WITH DEFECTS.
- CLI: pack, check (`fits`, `new`, `installed`, `adapts`, `differs`), ordered apply, `over`,
  the refusals, traversal names, `busy` and Ctrl+C all work byte for byte on Chocolate Doom, and
  the modded copy runs with both changes visible. But a mod's own hashes are never checked (a
  lying zip is applied as `fits`), a missing member leaves a half-applied copy with an
  `internal` error, `adapts` drops the mod's non-patch bytes without a word, and malformed
  manifests end as `internal`.
- GUI: CHECK, PACK and APPLY give the same bytes as the CLI and the refusals show in error
  boxes. But CANCEL JOB does not stop an apply (JOBS then says CANCELLED while the view says
  DONE/OK), the files' states are not shown after an apply, a second zip is ignored by CHECK,
  and there is no control for `requires`/`after`.

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | pack: the zip holds exactly the changed/added files + a correct manifest | PROVEN | (GUI row) | `title.zip` (copy by `viwo patch`): members `viwo-mod.json`, `files/chocolate-doom.exe`, `patches/title.aob.patch.json`; `pic.zip` (copy by `viwo repack` of TITLEPIC): `files/freedoom2.wad` only; `both.zip`: both files + the AOB set. Helper hashed every listed file: `original` = game's sha256, `sha256` = copy's = zip member's; listed set == the byte diff game vs copy (37 of 38 files unchanged, not packed); `name`, `game: cd`, `viwo: 1.46.8`, `requires/after: []` |
| 2 | check: `fits` on the game, `installed` on the copy it came from | PROVEN | (GUI row) | `title.zip` on game: `state: fits`, `fits: true`; on `cA`: `installed` |
| 3 | apply: copy = game + the mods' files, nothing else | PROVEN | (GUI row) | `mod apply cd pic.zip title.zip --copy cPT`: `applied: 2`, both `fits`; helper `expect`: 38 files, missing/extra/wrong all empty |
| 4 | the modded copy runs and shows both changes | PROVEN | N/A | Chocolate Doom started from a copy of `cPT`: window title `Freedoom: Phase 2 - ViWo-Proof-15! 3.1.0` (original: `... - Chocolate Doom 3.1.0`), screenshot shows the red block painted into TITLEPIC; process stopped |
| 5 | game folder byte-identical | PROVEN | (end) | 38 files hashed incl. hidden folders before and after: IDENTICAL; no lock file ever in the game |
| 6 | check against other versions: `adapts` / `differs` | PROVEN | (GUI row) | v2 (exe's last byte flipped), v3 (16 bytes inserted at 0x70000): exe `adapts`, `fits: true`; v4 (the 14 patched bytes zeroed): `differs`, `fits: false`; v5 (WAD's last byte flipped): `pic` `differs` (no AOB patches for a WAD) |
| 7 | apply on another version: AOB patches at the new place, the version's own bytes kept | PROVEN | (GUI row) | `both.zip` on v2: the copy's exe differs from v2's only at 0x82e14-0x82e21 (v2's own last byte kept); on v3 only at 0x82e24-0x82e31 (16 later), `ViWo-Proof-15! 3.1.0` read there; v2's copy run: title `Freedoom: Phase 2 - ViWo-Proof-15! 3.1.0` |
| 8 | apply refused for a mod that does not fit, nothing written | PROVEN | (GUI row) | v4: `viwo: failed: both was made for another version: chocolate-doom.exe` / `hint: nothing was written`, exit 1, copy folder not created; v5 the same naming `freedoom2.wad` |
| 9 | refusals: cycle, missing requirement, duplicate name, conflict | PROVEN | N/A (GUI cannot set requires/after: D5) | `mod load order has a cycle: ca -> cb -> ca` (requires) and `aa -> ab -> aa` (after), exit 2; `mod needx requires x, which is not in the list`, exit 2; `two mods share the name title`, exit 2; `refused: mods conflict: chocolate-doom.exe: title and ww` + hint `declare after...`, exit 3; same-bytes conflict (title vs t3) also refused. Each: copy folder not created; into an existing copy (`cB`): its 38 hashes unchanged |
| 10 | load order and `over` | PROVEN, label wrong (D3) | N/A (D5) | `apply ww2.zip title.zip` (ww2 `--after title`): `order: [title, ww2]`, exe has both `ViWo-Proof-15!` and `ZZ` at 0x7c0c8; `title` + `t2` (`--after title`, same 14 bytes): `over`, bytes `SecondMod-Wins`; `pic` + `pic2` (WAD, no patches): `over`, file replaced, `expect` exact. ww2's row says `adapts`, not `over` |
| 11 | stacking on an existing copy | PROVEN | - | `ww.zip` into `cB` (title applied in an earlier run): `adapts`, exe has both changes |
| 12 | a mod applied twice | PROVEN | - | `pic`+`title` into `cPT` again: both `installed`, `applied: 2`, 38 hashes IDENTICAL before/after |
| 13 | `adapts` keeps every change of the mod | FAILED (D1) | - | `hand.zip` (title patch set + 2 bytes edited by hand at 0x7c0c8): on v2 `adapts`, `applied: 1`, no warning; the copy differs from v2 only at 0x82e14-0x82e21: the hand edit is gone |
| 14 | the game given vs the copy's game | FAILED (D2) | - | `mod apply v4 both.zip --copy cB` (cB made from `cd`; `both` does not fit v4): `fits`/`installed`, `applied: 2`, freedoom2.wad changed in cB; v4 never consulted, nothing said |
| 15 | hostile names refused by apply, nothing written | PROVEN | - | `../x`, `sub/../../x`, absolute `C:/...`, `/x`, `C:x`, `//localhost/c$/x`, `..\x`, `x.exe:ads`, `CON`, `evil. `, `linkdir/x` through a junction the copy holds: each `refused: unsafe path in the mod: <path>`, exit 3, copy not created (junction: copy untouched, target folder empty). `mod check` calls each of them `new` with `fits: true` (D8) |
| 16 | a manifest that lies about the hash | FAILED (D4) | - | `liar.zip`: `original` = the game's exe hash, `sha256` = the title exe's, member = exe with `EVILEVILEVIL!!` at 0x82e14: check `fits`, apply `fits`, `applied: 1`, exit 0; the copy holds `EVILEVILEVIL!!`; `mod check <copy> liar.zip` afterwards says `differs` |
| 17 | a file listed but missing from the zip | FAILED (D6) | - | `missing.zip` (`aaa-first.txt` present, `zzz-missing.txt` listed only): check `fits`; apply `internal: KeyError: "There is no item named 'files/zzz-missing.txt'..."` + `run viwo diag`, exit 1, and the copy is left made, holding `aaa-first.txt`: half-applied |
| 18 | zip bomb | FAILED (D7) | - | `bomb.zip` 1.04 MB, one 1 GiB member, manifest sha256 `000...`: check 28 MiB; apply peak working set 1,982 MiB (the member read whole into memory, twice its size), 1,073,741,824-byte file written, `applied: 1`, no size cap, wrong hash not seen |
| 19 | a member that is a link; members not listed | PROVEN (safe) | - | `link.zip` (unix symlink entry to `../../../../Windows/win.ini`): written as a regular 27-byte file holding the text; `unlisted.zip` (extra `files/unlisted.txt`, `files/../evil-unlisted.txt`, `other/x.txt`): only `listed.txt` written, nothing outside; the extras are ignored without a word |
| 20 | a mod writing ViWo's own folders | FAILED (D9) | - | `.viwo-patched/applied.json` and `.extraction_metadata/evil.txt` as mod paths: `new`, written; `applied.json` replaced (`patch --status` then: `no patch set was applied`) |
| 21 | malformed manifests | FAILED (D10) | - | not JSON / not a zip / no manifest: `invalid_request: ... is not a ViWo mod: ...`, exit 2 (good). No `files`, `files` a string, `path` an int, no `path`, `name` a list, manifest a list, `patches` naming a set not in the zip: `internal: KeyError/TypeError/AttributeError` + `run viwo diag`. `requires: "abc"`: `requires a, which is not in the list`. `schema: 9` applied as 1. `files: []`: a copy made, `applied: 0`, nothing said |
| 22 | non-ASCII and spaces in member names | PROVEN | - | `dätä földer/ünï cödé ✓.txt`: check `new`, applied, file at that path in the copy |
| 23 | pack: non-ASCII copy and zip paths, `--requires` list | PROVEN | - | copy `work\pk ü copy`, zip `mods\dir with spaces ü\edge mod.zip`, `--name "edge mod" --requires "title, other mod"`: `requires: [title, other mod]`, `dätä dir/ünï cödé.bin` packed with the right hashes |
| 24 | pack: what the copy changed that the mod does not carry | FAILED (D11, D13) | - | same copy: `README.html` deleted -> not in the mod, not said; `NEWS.html` one byte changed with size and mtime kept -> not in the mod (size+mtime shortcut, `mods.py:36-38`), not said; a copy made by `mod apply` packs `patches: []` (apply records nothing in `.viwo-patched/`), so the re-packed mod `differs` on v2 where the original `adapts` |
| 25 | pack refusals | PROVEN | - | not a copy / the game / a missing folder: `invalid_request: <dir> is not a ViWo patched copy`, exit 2; no change: `failed: the patched copy does not differ from the game`, exit 1; zip inside the game: `refused: the mod (...) is inside the game folder`, exit 3, nothing created; no `--copy`: `mod pack needs --copy <patched copy>` |
| 26 | pack odd outputs | FAILED (blemish, D14) | - | OUT an existing folder: `internal: PermissionError ... Permission denied` + `run viwo diag`; OUT inside the copy: the second pack carries the first zip (`files/self.zip`); an existing zip is overwritten without a word (411,859 -> 10,934,859 bytes) |
| 27 | a missing game folder | FAILED (D12) | - | `mod check <missing> title.zip unicode.zip`: exit 0, `differs` / `fits: true`; `mod apply <missing> unicode.zip --copy ng2`: `internal: FileNotFoundError: [WinError 3]` and `ng2\.viwo-patched\copying` left behind; with title.zip: `title was made for another version` |
| 28 | CLI Ctrl+C during the copy step | PROVEN, then FAILED (D15) | (GUI row) | game `big` (cd + 3 GiB `data.pak`): Ctrl+C at 2.5 s -> `viwo: cancelled: stopped by Ctrl+C` 2.1 s later; copy holds 5 files + a partial `data.pak`, `.viwo-patched\copying` present, no process left. Next `apply title.zip` redoes the copy (`Copying the game...`), `expect` exact. But `apply pic.zip` into that cut-short copy: `failed: pic was made for another version: freedoom2.wad` (the file was not copied yet) |
| 29 | CLI Ctrl+C during the mod writes | PROVEN with blemish (D16) | (GUI row) | `multi.zip` (6 x 400 MiB) into an existing copy, Ctrl+C at 3.5 s: `cancelled: stopped by Ctrl+C`; the copy holds `part00`-`part02` (whole), not 03-05, nothing says the copy now holds half the mod; a rerun: 3 `installed` + 3 `new`, `applied: 6` |
| 30 | a second run on the same copy: `busy` | PROVEN | (GUI row) | while `apply multi.zip` runs into `cBusy`: a second `apply` and a `pack` each `viwo: busy: workspace ...cBusy is locked by another ViWo process, which still runs` + hint naming `...\.extraction_metadata\lock`, exit 1, no zip written; `check` (no lock) runs; the first run ends `applied: 6`, `expect` exact (44 files) |
| 31 | progress while applying | FAILED (blemish, D17) | (GUI row) | the CLI says `Copying the game...` / `Copied game files: 38`, then nothing for the 5 s the six 400 MiB files are written: no mod or file named; the human output of every `mod` command is the raw JSON |
| 32 | GUI CHECK: fits / adapts / differs | (rows 2, 6) | PROVEN | MOD PACKAGE > CHECK, RUN: `MOD CHECK OK`, `FITS true`, table `PATH STATE` `chocolate-doom.exe fits`; v2 + both: `adapts` / `fits`; v4 + both: badge `SEE BELOW`, `FITS false`, `chocolate-doom.exe differs` (same as the CLI) |
| 33 | GUI CHECK with two zips | - | FAILED (blemish, D19) | `pic.zip, both.zip` on v4: only `pic` shown (`FITS true`, badge OK); `both`, which does not fit v4, is dropped without a word |
| 34 | GUI PACK | (row 1) | PROVEN | `MOD ZIP TO WRITE` `gui-both.zip`, copy `cWT`, NAME `gui-both`: `MOD PACK OK`, `FILES 2`; the zip holds the same members as the CLI's `both.zip`, hashes checked by the helper, `name: gui-both` |
| 35 | GUI APPLY, several mods, and on another version | (rows 3, 7, 10) | PROVEN, per-file states hidden (D18) | `pic.zip, title.zip` -> `gPT`: `MOD APPLY OK`, `APPLIED 2`, table `MOD NAME FITS`; `expect` exact. `both.zip` on v3 -> `gv3`: 38 hashes IDENTICAL to the CLI's `cv3`; `ww2.zip, title.zip` -> `gover`: IDENTICAL to the CLI's `o1`. The table never shows the files' `fits` / `adapts` / `over` / `installed` |
| 36 | GUI refusals | (rows 8, 9, 15, 25) | PROVEN, NEXT text off (D21) | error boxes: `MOD APPLY FAILED // IT DID NOT WORK both was made for another version ... HINT: nothing was written`; `// REFUSED mods conflict: chocolate-doom.exe: title and ww` + hint; `// CHECK YOUR INPUT` for the cycle, `needx requires x`, `two mods share the name title`; `// REFUSED unsafe path in the mod: ../evil-trav.txt`; copy inside the game: `// REFUSED the patched copy (...\cd\sub) is inside the game folder`; relative zip: `give the mod zip as an absolute path`; no copy: `mod apply needs copy, an absolute folder`; PACK of a plain folder: `is not a ViWo patched copy`. No folder created in any of them. The REFUSED box's NEXT says `ViWo never writes into the game folder ... Pick another folder, or switch the feature on` for a conflict or an unsafe path too |
| 37 | GUI with the hostile zips | (rows 16, 17, 21) | FAILED as in the CLI (D4, D6, D10) | `liar.zip`: `MOD APPLY OK`, `APPLIED 1`, copy holds `EVILEVILEVIL!!`; `missing.zip`: `// SOMETHING BROKE INSIDE VIWO KeyError ...`, `code: internal`, `gmiss\aaa-first.txt` left; `nofiles.zip`: `KeyError: 'files'`, internal |
| 38 | GUI apply twice | (row 12) | PROVEN | `pic.zip, title.zip` into `gPT` again: `OK`, `APPLIED 2`; the progress panel then says `waiting for the job to start`, `0 EVENTS` although the job is done |
| 39 | GUI CANCEL JOB during APPLY | (rows 28, 29) | FAILED (D20) | big game + `multi.zip` -> `gcan`; the job chip, JOBS, CANCEL JOB at 2.2 s (copy step): the job ran on 7.3 s more, copied all 39 files and wrote all 6 parts (2.4 GiB); JOBS then shows `MOD PACKAGE CANCELLED ... applied 6` while PATCHES shows `MOD APPLY DONE`, badge `OK`, `APPLIED 6`. Same code path as the known patch-apply cancel (14-patch-sets) |
| 40 | GUI busy, both ways | (row 30) | PROVEN | CLI `apply multi.zip` running into `gbusy`: GUI APPLY and PACK on it -> `MOD APPLY FAILED // WORKSPACE BUSY ... locked by another ViWo process, which still runs`, hint naming the lock, `code: busy`, no zip; GUI APPLY running into `gbusy2`: the CLI `apply` -> `viwo: busy: ...`, exit 1; the GUI's run ends exact (`expect` ok) |
| 41 | API job kind `mod` through `POST /api/jobs` | - | API only (no GUI control uses it) | from the page with its token: `{kind: mod, params: {action: apply, gamePath: v2, mods: [both.zip], copy}}` -> 200, `adapts`/`fits`, `applied: 2`, copy IDENTICAL to the CLI's; `action: pack` with `requires`/`after` -> `requires: [], after: []` (ignored without a word, D5) |
| 42 | GUI requires / after | - | N/A (no such control) | PACK offers NAME only; the API takes no `requires`/`after` (D5) |
| 43 | 5,000 files | PROVEN, silent (D17) | - | a copy with 5,000 added 64-byte files: pack 3.1 s warm (58 s the first time right after the files were made; ViWo's own work profiled in process: 2.1 s, the rest the OS), `files: 5001`; check 1.4 s; apply 16.7 s, `applied: 5001`, `expect` exact (5,038 files); no progress line during any of them |
| 44 | a mod built from an `asm` patch | PROVEN | - | `rva 0x13e0, asm nop` -> the copy's `asm.aob.patch.json` holds `pattern C7 05 60 60 4D 00 01 00`, `patched 90`; on v3: `adapts`, the copy differs from v3 only at 0x7e0 |
## Defects
Most severe first. "Unfit" = the feature cannot be relied on for that use; "blemish" = it works
but says less, or says it wrong.

- **D4 A mod's file hashes are never verified (moderate-high: unfit for mods from others).**
  `mod apply cd liar.zip --copy C` where the manifest's `sha256` is the title exe's but the
  member holds other bytes. Expected: the manifest's hashes mean something; a member that does
  not hash to its `sha256` is refused (doc 18.9 defines `files[].sha256`; "never silent").
  Got: `fits`, `applied: 1`, exit 0 (CLI and GUI); the copy holds `EVILEVILEVIL!!`;
  `mod check C liar.zip` afterwards says `differs`. Same with the zip bomb (`sha256 000...`).
  `core/mods_apply.py:75-76` writes `archive.read(...)` unchecked; `mods.check` never reads a
  member.
- **D6 A listed file missing from the zip: `internal` and a half-applied copy (moderate).**
  `missing.zip` lists `aaa-first.txt` (present) and `zzz-missing.txt` (absent). Expected (doc
  18.9): "checked ... before anything is written ... no half-applied copy is left". Got: check
  `fits`; apply copies the game, writes `aaa-first.txt`, then `internal: KeyError: "There is no
  item named 'files/zzz-missing.txt'..."` + "run viwo diag" (GUI: `SOMETHING BROKE INSIDE
  VIWO`). `mods_apply.py:23-43` (preflight) never checks the members exist; the read at :76.
- **D1 `adapts` drops the mod's bytes outside its AOB patches without a word (moderate).**
  A copy patched by `title.patch.json`, then 2 more bytes changed at 0x7c0c8; packed as
  `hand.zip`; `mod apply v2 hand.zip`. Expected: every change of the mod, or a warning naming
  what cannot follow ("never silent"). Got: `adapts`, `applied: 1`, exit 0; the copy has the
  title patch only. `mods.py:117-119` decides `adapts` from the patches alone; `mods_apply.py:72-74`
  writes only them.
- **D20 GUI CANCEL JOB does not stop a mod apply, and the two views disagree (moderate).**
  Same code path as the known patch-apply cancel (14-patch-sets): `api/handlers_tools.py:188-191`
  drops `cancel`, `mods.apply` gets `sink` not `(sink, cancel)`, `_apply_one` has no check.
  New here: JOBS shows `MOD PACKAGE CANCELLED ... applied 6` while PATCHES shows `MOD APPLY DONE`,
  `OK`, `APPLIED 6`.
- **D15 A copy cut short by a cancel refuses a mod as "made for another version" (moderate).**
  Ctrl+C during the copy step, then `mod apply big pic.zip --copy <that copy>`. Expected (doc
  18.3 COPY): a cut-short copy is redone by the next build. Got: `failed: pic was made for
  another version: freedoom2.wad`, hint `nothing was written` (the WAD was not copied yet); a mod
  whose files were copied passes and the copy is redone. `mods_apply.py:89` takes the copy as
  the start folder whenever `.viwo-patched/` exists, ignoring its `copying` mark
  (`roundtrip.py:133` knows it).
- **D7 Zip bomb: the member is read whole into memory (moderate-low).** `bomb.zip`, 1 MB with a
  1 GiB member: peak working set 1,982 MiB, the 1 GiB file written, `applied: 1`. No size or
  ratio limit; a member larger than free RAM ends in a MemoryError. `mods_apply.py:76`.
- **D12 A missing game folder (low-moderate).** CLI `mod check <missing>` answers exit 0 with
  states (`fits: true` for added files); `mod apply <missing>` gives `internal: FileNotFoundError`
  and leaves `<copy>\.viwo-patched\copying`; with a mod that changes a file it says `made for
  another version`. `viwo patch` checks the folder (`cli_patch.py:27`); `mod` does not (`:56-69`).
- **D2 With an existing copy, the game named is not the one checked (low-moderate).**
  `mod apply v4 both.zip --copy cB` (cB copied from `cd`; `both` does not fit v4): `fits`, applied.
  Doc 18.9 says the list is checked against the copy, so the check is as designed, but nothing
  says the copy was made from another game than the one given. `mods_apply.py:89`.
- **D11 `mod apply` records nothing in the copy (low-moderate).** After an apply
  `.viwo-patched\` is empty: a mod packed again from that copy carries `patches: []` and `differs`
  on v2 where the original `adapts`; `patch --status` knows nothing of the mods. `mods_apply.py`
  (no record), `mods.py:58` (patches only from `.viwo-patched/*.aob.patch.json`).
- **D13 pack leaves out what it cannot see, without a word (low).** A deleted game file is not
  in the mod and not said; a file changed with its size and mtime kept is not packed
  (`mods.py:36-38`).
- **D9 A mod may write ViWo's own folders (low).** Paths `.viwo-patched/applied.json` and
  `.extraction_metadata/evil.txt` are `new` and written (pack skips them, `mods.py:24`; apply
  does not); the overwritten `applied.json` makes `patch --status` say no set was applied.
- **D10 Malformed manifests end as `internal` (low).** No `files`, `files` a string, a path that
  is an int, no `path`, `name` a list, a manifest that is a list, `patches` naming a missing set:
  `internal: KeyError/TypeError/AttributeError` + "run viwo diag" (same class as malformed patch
  entries in 14-patch-sets). `requires: "abc"` reads as `requires a`; `schema: 9` is applied as
  1; `files: []` makes a copy with `applied: 0` and no word. `mods.py:80-95`.
- **D5 `requires` / `after` exist only in the CLI (low, gap).** The GUI's PACK has NAME only
  (`web/js/views/patches.js:104-105`); the API passes `name` only (`handlers_tools.py:190`) and
  ignores `requires`/`after` in the body silently. Doc 18.9's API shape matches the code, so
  the GUI cannot make a mod that declares order.
- **D3 A later mod laid over an earlier one is reported `adapts`, not `over` (blemish).**
  `apply ww2.zip title.zip` (ww2 `--after title`, other bytes of the same exe): ww2's row says
  `adapts`; bytes correct. Doc 18.9 names the state `over`. `mods_apply.py:63-71` (the check on
  the copy resolves the patch first).
- **D8 `mod check` calls unsafe paths `new` with `fits: true` (blemish).** Every traversal,
  absolute, drive, UNC, ADS, device or junction path: check `new`, `fits: true`; apply refuses.
  `mods.py:105-116`.
- **D14 pack's odd outputs (blemish).** OUT an existing folder: `internal: PermissionError`; OUT
  inside the copy: the next pack carries the earlier zip; an existing zip is overwritten without
  a word (`mods.py:70-71`).
- **D16 Ctrl+C during the writes leaves half a mod and says only `cancelled` (blemish).** 3 of
  6 files written; a rerun completes (`installed` + `new`).
- **D17 No progress while mods are written; the human output is raw JSON (blemish, "always say
  what and where").** After `Copied game files: N` nothing names a mod or a file (5 s for
  2.4 GiB, 16.7 s for 5,000 files); CLI and GUI alike. `mods_apply.py:62-78` sends no events.
- **D18 GUI APPLY hides the files' states (blemish).** The result table shows `MOD NAME FITS`
  only; `adapts`, `over`, `installed` are not visible (`patches.js:64-71` shows the first list
  of objects, scalar columns only).
- **D19 GUI CHECK with several zips checks the first only, silently (blemish).**
  `handlers_tools.py:183` (`mod_list[0]`).
- **D21 GUI REFUSED box's NEXT text is the game-folder text for every refusal (blemish).** A
  mod conflict or an unsafe path gets "ViWo never writes into the game folder ... switch the
  feature on" (`ui/feedback.js` ERRORS table). Refusals without a hint (cycle, missing
  requirement, duplicate, unsafe path) give no next step in the CLI.

## Not provable on this machine
- Nothing of this feature needed a missing tool: Keystone (`kstool` 0.9.2) and capstone were
  present; no download was needed.
- A member larger than free RAM (the MemoryError D7 predicts) was not run: it would need a
  multi-GiB allocation on the owner's machine.

## How it was run
- Worktree `viwo-a2` at v1.46.8 (3183dba); `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe`
  (3.10.6) `-m viwo --ini <scratch>\p15\home\startup.ini ...` (the worktree's `startup.ini`,
  `auto_install = off`, `av_exclusions = off`, port 8292, data folders in the scratch,
  `[tools] keystone = <main>/third_party/keystone/keystone-0.9.2-win64/kstool.exe`).
- Game `cd` = a copy of `Test-games\chocolate-doom\engine` + `Test-games\freedoom\freedoom2.wad`
  (38 files). Versions: `v2` exe's last byte flipped; `v3` 16 bytes inserted at 0x70000; `v4`
  the 14 bytes at 0x82e14 zeroed; `v5` the WAD's last byte flipped; `big` = `cd` + a 3 GiB
  `data.pak` of zeros.
- Copies: `viwo patch cd title.patch.json --out cA` (`0x82e14` `Chocolate Doom` ->
  `ViWo-Proof-15!`), `ww.patch.json` (`0x7c0c8` `43 68` -> `5A 5A`), `title2.patch.json`
  (`SecondMod-Wins`), `asm.patch.json` (`rva 0x13e0`, `nop`); `viwo extract cd --workspace ws
  --carve off`, TITLEPIC.png (then M_DOOM.png) painted red with Pillow, `viwo repack ws --out cW`.
- Mods: `viwo --json mod pack|check|apply ...` as in the rows; hostile zips built by
  `scripts\hostile.py` (34 zips), `multi.py` (6 x 400 MiB), a 5,000-file copy. A helper
  (`tree.py`) hashed whole trees (hidden folders included), listed differing byte ranges,
  checked every manifest hash against the game, the copy and the zip member, and checked a
  copy = game + the mods' files.
- Visible proof: `rungame.ps1` copied the patched copy, started `chocolate-doom.exe -iwad
  <run>\freedoom2.wad -window -nosound -nomusic -nograbmouse -width 640 -height 400`, read
  `MainWindowTitle`, took a PrintWindow screenshot, stopped the process.
- Ctrl+C: the CLI started in its own hidden console; a second PowerShell `AttachConsole` +
  `GenerateConsoleCtrlEvent(CTRL_C_EVENT)` after 2.5 s (copy step) or 3.5 s (writes).
- Busy: one CLI apply in the background, a second CLI apply / pack / check 2.5 s later.
- GUI: `viwo serve --no-browser --port 8292`; Edge 158 `--headless=new
  --remote-debugging-port=9352 --user-data-dir=<scratch>\edge`; `gui.mjs` (from the brief's
  `cdp.mjs`) picked CHECK / PACK / APPLY in MOD PACKAGE, filled `pt-game`, `pt-mods`,
  `pt-copy`, `pt-name`, clicked RUN, read the RUN and result panels; `gcancel.mjs` clicked the
  job chip and CANCEL JOB. Row 41 alone is an API call (from the page, with its token), as no
  GUI control uses `/api/jobs` for mods.
- Game folders hashed at the start and the end: `cd` (38 files) and `big` (39) IDENTICAL.
