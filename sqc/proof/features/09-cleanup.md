# Asset sanitizer (CLEANUP): proof at v1.46.11 (2026-12-03)
Scope: `viwo sanitize` (plan, `--recipe` x6, `--apply`, `--undo`, `--json`, `--quiet`, `--verbose`),
the routes `GET /api/sanitizer/recipes`, `POST /api/sanitizer/plan|apply|undo` and the GUI's CLEANUP
view (recipe picker, SCAN, FINDINGS with ticks and group boxes, APPLY SELECTED, LAST CLEANUP, UNDO
THIS CLEANUP, the warnings and error boxes), driven in headless Edge over CDP. Every rule:
`core.zero_byte`, `core.junk`, `core.extension`, `core.health`, `core.duplicate`, `renpy.cache`,
`core.convert`, `core.convert_replace`, `core.transcode_audio`, `core.transcode_video`,
`core.renumber`. Out of scope: WORKSPACE's own trash views (another proof), except where they release
the cleanup journal (doc 5.2), which was run.

## Verdict
PROVEN WITH DEFECTS.
- CLI: plan, apply and undo do what doc 5 says on every rule, on 4100 files (Freedoom) in about a
  second, byte for byte (sha256 + mtime) back after every undo, game folder untouched, lock and
  refusals right; but a cancel (Ctrl+C) does not say what it changed or how to undo it (D6), a
  held file leaves a stray copy (D2), the undo text hides what it could not restore (D1), and the
  safe recipe wrongly renames Ogg Opus files (D5).
- GUI: scan, tick, apply, undo, stale plan, busy, refusal, lossy unticked, warnings all as
  ui.md says, and the GUI's plan and result equal the CLI's; but a cancelled apply is reported as
  "not applied" and loses its UNDO while files were written (D6, unfit for that path), and LAST
  CLEANUP names the planned name instead of the real one (D9).

Counts (rows below): CLI proven 26 (2 of them with defects), failed 6; GUI proven 23 (4 with
defects), failed 4, not run 3; API-only 2 (1 failed); not provable here: 4 items.

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Safe plan on `dirty-workspace`: each finding right, plan read-only | PROVEN | PROVEN | CLI: 7 findings, checked by hand: `jpg/photo.jpg`, `png/ok.png`, `png/copy.png` same sha256 `abe0f8c3...`; `other.jpg` starts `89 50 4E 47`; `cut.png` truncated; 8 asset hashes unchanged, only `.sanitizer/plans/<id>.json` added. GUI: `NO SCAN YET`, APPLY disabled `scan first`; SCAN 0.7 s: `SCANNED 8 FINDINGS 7 SELECTED 6 REPORT ONLY 1`; groups `EMPTY FILES 1`, `ENGINE / OS JUNK 2`, `WRONG EXTENSION 1` (`is really .png → other.png`), `EXACT DUPLICATES 2` (`same bytes as png/copy.png`), `HEALTH 1 REPORT ONLY` without a box; `WHAT EACH RULE DOES` |
| 2 | Apply moves (never deletes) exactly what is accepted | PROVEN | PROVEN | CLI `Applied 6 action(s)`: 5 files in `.trash/items/<group>/` with their sha256, `jpg/other.png`, `cut.png` untouched, journal = the 6 moves. GUI: duplicates unticked, `APPLY SELECTED (4)`, toast `Cleanup applied: 4 file(s) moved, renamed or copied.`, rows `IN TRASH`/`RENAMED`, LAST CLEANUP `APPLIED 4 TO TRASH 3 RENAMED 1`; disk: exactly the 4 ticked moved, duplicates in place |
| 3 | Undo restores every byte and name | PROVEN | PROVEN | CLI `Restored 6 file(s), removed 0 made`; snapshot before plan vs after undo: 0 gone/new/changed, mtimes equal; again: `viwo: not_found: nothing to undo for <id>`, exit 1. GUI: LAST CLEANUP survives a page reload; UNDO toast `4 file(s) back where they were, 0 copy(ies) removed.`; 8 assets equal |
| 4 | `--json` envelopes | PROVEN | N/A | plan `data`: `planId, recipeId, scanned 8, total 7, offset 0, limit 0`, findings `index, rule, path, action, severity, lossy, size, to` (rename), `basis ["png/copy.png"]`, no stamps; `applied`: `applied 6, moved[6], trashed 5, converted [], failed [], skipped [], undoToken` |
| 5 | Undo with a trashed file deleted by hand; undo again | FAILED (D1) | NOT RUN | JSON `restored 0, notRestored [".trash/items/db/Thumbs.db"]`; text only `Restored 5 file(s), removed 0 made`, exit 0, no warning; the 2nd undo the same, with the file still journaled |
| 6 | Planted hard cases (`plant.py`, 35 files, the answer known): exactly the expected findings | PROVEN | PROVEN | 18 = 18 expected: 3 copies of one PNG: `dup/a.png` kept, `dup/a__1.png` + `other/a.png` trashed; a 300 KB blob, a same-size copy 1 bit off mid-file and one off in the last byte: neither flagged, only the true copy `bin/copy of blob.bin`; same name other bytes (`same/x/pic.png`, `same/y/pic.png`) not flagged; two empty files: `empty file`, not duplicates; `save.bak` + identical `save.txt`: only the .bak; junk in any case (`THUMBS.DB`, `Desktop.ini`, `.DS_Store`, `x.META`, `y.Tmp`, `tex.png.import`, `emoji_🎮.tmp`); not junk `meta.txt`, `thumbs.db.txt`, `Ελληνικά.ini`; `.jpeg` JPEG not renamed; a 15-byte PNG head ignored; `png 14 bytes of trailing data` and a truncated PNG report-only; a PNG named `.jpg` duplicating a `.png`: the `.jpg` trashed; `uni/日本語の画像.png` same bytes as `uni/ünïcødé copy.png`. GUI: the same 18 + a planted `.rpyb`, non-ASCII paths shown right, `SELECTED 17` |
| 7 | Rename onto a name already taken | PROVEN | PROVEN WITH DEFECTS (D9) | `ext/pic.dat` (a PNG) with `ext/pic.png` present: became `ext/pic__1.png`, `pic.png` untouched; GUI LAST CLEANUP says `→ pic.png` |
| 8 | Read-only files | PROVEN | NOT RUN | `junk/y.Tmp`, `other/a.png` read-only: trashed and back, still read-only, bytes and mtimes equal |
| 9 | A file held open by another program during apply | FAILED (D2) | FAILED (D2) | CLI `viwo: warning: junk/x.META: [WinError 32] ... being used by another process`, `Applied 15`, exit 0, original stays, but an unjournaled copy stays in `.trash/items/junk/x.META` after the undo; on a rename both `jpg/other.jpg` and `jpg/other.png` exist. GUI: `1 failed`, LAST CLEANUP `FAILED 1` + the WinError line, the same stray copy in the trash |
| 10 | Undo of the hard-case apply | PROVEN | PROVEN | CLI `Restored 15`; GUI `17 file(s) back`; both trees equal to a fresh plant (size, sha256, mtime) |
| 11 | A folder that is not a ViWo workspace | PROVEN | PROVEN | CLI: plan exit 0 (only `.sanitizer\plans\<id>.json` added); `--apply` and `--undo`: `viwo: refused: ...\mine is not a ViWo workspace: nothing in it is moved or deleted`, hint `extract a game into it first, or convert the folder into a workspace`, exit 3; a missing folder `not_found`, exit 1. GUI: SWITCH toast `Not created by ViWo: ...`; SCAN works; APPLY: box `NOT APPLIED // REFUSED ...`, error toast; nothing moved |
| 12 | Every recipe planned on an extracted workspace (`phases`) | PROVEN | PROVEN (phase1, phase2-replace, phase3-audio, phase3-renumber) | phase1/2: `0 finding(s) in 5 file(s)`; `transcode wav/tone.wav (WAV to Opus 128 kb/s in Ogg: LOSSY, the original stays)`; `transcode avi/clip.avi (AVI to H.264 / AAC MP4: LOSSY, ...)`; `rename png/frame1.png (sequence frame#: number 1 of 3)` and two more |
| 13 | phase3-audio / -video with the pinned ffmpeg, outputs opened | PROVEN | NOT RUN (the GUI transcode was only run cancelled, row 27) | `transcode wav/tone.wav -> ogg/tone.ogg`, `transcode avi/clip.avi -> mp4/clip.mp4`, 0.7 s each; ffprobe `opus 48000`, `h264 64x64 2.000000 s` (source mpeg4 64x64 2.0 s); provenance `kind derived`, `transcode:ffmpeg:wav/tone.wav:tone.ogg`; originals untouched |
| 14 | phase3-renumber apply + undo | PROVEN | PROVEN WITH DEFECTS (D9) | CLI `frame01/02/03.png` (from frame1, frame3, frame10), provenance rewritten, undo `Restored 3`. GUI `a1 a3 a4`, only `a4 → a3` ticked: became `a3__1.png` (nothing overwritten), LAST CLEANUP says `→ a3.png`; UNDO back |
| 15 | Undo of transcodes and renumber, byte for byte | PROVEN | | 5 assets and `provenance.jsonl` content equal before/after |
| 16 | phase2-convert: hand-made workspace (no run record) and `carve` | PROVEN WITH DEFECTS (D3) | PROVEN WITH DEFECTS (D3) | carve: 3 findings (bnk, fsb, wem stubs), failures said. Hand-made: `xnb/logo.xnb -> png/logo.png`, `dds/tex.dds -> png/tex.dds.png` byte-identical to extraction's output (Pillow pixels + bytes), `xnb/beep.xnb -> wav/beep.wav` same sha256; but a PCM WAV offered to `decode.kaitai_wav` (-> `json/tone.json` dump) and a text XML to `decode.axml` (`wrote nothing`) |
| 17 | phase2-replace apply and undo (edited copy, original deleted from the trash) | PROVEN WITH DEFECTS (D4, D1) | PROVEN | CLI: undo `restored 3, removed 2, notRestored [wav/beep.wav, .trash/items/xnb/beep.xnb, png/logo.png]`, edited copy and lost original's copy kept, but that copy stays journaled and is named on every undo. GUI: 4 rows `COPY MADE · ORIGINAL IN TRASH`, LAST CLEANUP `APPLIED 4 TO TRASH 4 COPIES 4 FAILED 2` with `REPLACE dds/tex.dds → png/tex.dds.png`...; UNDO `4 file(s) back ..., 4 copy(ies) removed.`; 6 assets equal |
| 18 | `renpy.cache` | PROVEN | PROVEN WITH DEFECTS (D8) | extracted `renpy` fixture + planted `rpyb/bytecode-39.rpyb` (200 B): `trash ... (Ren'Py cache (.rpyb): the engine rebuilds it)`; an empty `.rpyb` is `empty file`; apply + undo equal. GUI group titled `renpy.cache`, badge `?` |
| 19 | Large workspace: Freedoom, 4100 files | PROVEN | PROVEN (scan) | extract 8.9 s; plan 1.1 s, 208 duplicates each checked by sha256 (`checkdups.py`: 0 wrong, 79 groups, each keeps exactly one, none missed); apply 1.5 s; undo 0.8 s, 4100 files equal; game folder sha256 identical. GUI SCAN 0.7-1.3 s |
| 20 | Freedoom renumber (369) and audio (109) apply + undo | PROVEN | | renumber 1.3 s, no name taken, every file at its planned name, content multiset equal, undo `Restored 369`; audio 13.7 s `applied 109 failed 0` (`DSBAREXP.ogg` opus 48 kHz 1.02 s from pcm_u8 22050 Hz), undo `removed 109 made`; 4100 equal |
| 21 | A second run at the same time | PROVEN | PROVEN | CLI 2nd `--apply` / `--undo`: `viwo: busy: workspace ... is locked by another ViWo process, which still runs`, hint names the lock, exit 1; a plan runs meanwhile; lock gone after. GUI during a CLI apply: SCAN works; APPLY: `NOT APPLIED // WORKSPACE BUSY`, `Open JOBS →`, error toast; nothing moved |
| 22 | Ogg Opus files (phase 3's own copies included) | FAILED (D5) | FAILED (D5) | safe plan after phase3-audio: `rename ogg/tone.ogg (is really .opus)`; GUI scan during an audio apply: `20 rename` ticked by default for the made `.ogg` files |
| 23 | Very long paths (442 characters) | PROVEN | | junk, empty and duplicate past 260 characters, applied and undone (`LongPathsEnabled = 1` here) |
| 24 | Recipe picker | N/A | PROVEN | six radios: `Safe cleanup LOSSLESS phase 1 · 6 rule(s)` (title lists the 6 ids), `Open-format copies LOSSLESS`, `Open formats, originals to the trash LOSSLESS`, `Audio to Opus LOSSY`, `Video to H.264 MP4 LOSSY`, `Renumber sequences LOSSLESS` |
| 25 | CLI and GUI agree | PROVEN | PROVEN | same plan: GUI's saved plan vs `viwo --json sanitize` of the same workspace: 7/7 findings, same order (`cmpplans.py`); same result: GUI apply of a hard-case plant vs CLI `--apply` of an identical plant: assets + trash trees equal (36 = 36, size + sha256) |
| 26 | LOSSY findings unticked by default | PROVEN (a lossy recipe applies only when `--recipe` names it) | PROVEN | `AUDIO TO OPUS 109 FILES LOSSY COPY 0/109 ticked`, APPLY disabled `tick findings to apply`; after the group box `109 LOSSY copy`, `APPLY SELECTED (109)` |
| 27 | Cancel mid-apply | FAILED (D6) | FAILED (D6) | GUI: CANCEL JOB in JOBS at ~6 s: job `CANCELLED`, 72 copies made and journaled, but CLEANUP says `NOT APPLIED // CANCELLED`, no LAST CLEANUP, no UNDO. CLI: Ctrl+C (`ctrlc.py`) at `36 / 109`: `viwo: cancelled: stopped by Ctrl+C`, exit 130, lock released, 35 copies journaled, no token said. Both batches undone by `--undo <id read from .sanitizer\journal>` (`removed 72 made`, `removed 35 made`; 4100 equal): the batch IS undoable, only not reachable |
| 28 | phase 3 applied twice | FAILED (D7) | | 2nd plan offers `wav/tone.wav` again: `ogg/tone__1.ogg` identical to `tone.ogg` |
| 29 | A stale plan: files changed between SCAN and APPLY | N/A (`--apply` plans and applies at once) | PROVEN | `txt/empty.txt` rewritten, a byte appended to `png/copy.png`, APPLY (6): toast `3 file(s) moved...` + `3 not applied: a file changed since the scan, scan again`; LAST CLEANUP `NOT APPLIED 3` with `txt/empty.txt: trash not applied: txt/empty.txt changed since the scan (empty file); scan again` and the two `png/copy.png changed` lines; rows unticked; files kept; UNDO `3 file(s) back` (SQC-CLEAN-03's UI part, never run before) |
| 30 | Routes the GUI does not reach (`api.mjs`) | N/A | API: PROVEN | `path: "png"` scanned 3; `offset 2, limit 3` indexes 2-4 of 7; `path` `..`, `C:/Windows`, `nothere`: `invalid_request`; bogus recipe, bad/unknown plan id, bad `accept`, bad token: named errors; same plan applied twice: 2nd `applied 0`, each `failed: <path>: file is gone or outside the workspace`; undo, undo again `not_found` |
| 31 | `accept: []` | N/A | API: FAILED (D10) | applies the whole safe plan: `applied 6, trashed 5` |
| 32 | SCAN with an UNDO pending; UNDO of a cleanup the CLI already undid | | PROVEN | confirm `SCAN AGAIN: A new scan drops the UNDO for the last cleanup...`, CANCEL keeps it; after a CLI undo, UNDO: toast `Nothing to undo: that cleanup was already reversed.` |
| 33 | Clean and empty workspaces | PROVEN | PROVEN | `0 finding(s) in 5 file(s)`; `WORKSPACE IS CLEAN 5 files scanned. Nothing to clean.`, APPLY disabled; `WORKSPACE EMPTY ... GO TO EXTRACT` before and after SCAN |
| 34 | A recipe that cannot act (`[slots] media.encode = none`) | PROVEN | PROVEN | CLI `viwo: warning: core.transcode_audio: ffmpeg (media.encode) is not bound: install ffmpeg (with ffprobe)`; GUI picker `cannot act now: ...`, box `THE RECIPE CANNOT ACT FULLY` above the (empty) findings |
| 35 | Cleanup's trashed files leaving the trash through WORKSPACE, then UNDO | N/A | PROVEN | `IN TRASH 5 recoverable · 5 also by CLEANUP UNDO`; RESTORE `.db` toast `... 1 of them were trashed by CLEANUP <id>: its UNDO no longer lists them`; CLEAR TRASH confirm `... 4 of them were trashed by CLEANUP; its UNDO cannot bring those back afterwards.`; UNDO `1 file(s) back`, no error |
| 36 | What each step reports | PROVEN | PROVEN | `[CORE:SCAN] Scanning files: n / n`, `[CORE:HASH] Hashing files`, `[CORE:APPLY] Applying actions: 19 / 109 ...`, `[CORE:UNDO] Undoing actions`; per-file `viwo: warning: <path>: <reason>`; `--quiet` drops progress, `--verbose` adds the slot table. GUI: the job in JOBS and the chip; toasts as above |
| 37 | Files at the root of a scanned folder | FAILED (D11) | FAILED (D11) | a game-like folder with 3 root files + 5 in sub-folders: `0 finding(s) in 5 file(s)`; GUI on `mine` `SCANNED 2` of 3 files; nothing said |
| 38 | Game folder and main checkout untouched | PROVEN | | Freedoom game folder sha256 of all 10 files identical before/after, no dot folder created; nothing written outside `p09` (git status of the worktree: only this file) |

## Defects (most severe first)
### D6 A cancelled apply hides what it changed; the GUI drops its UNDO
- Where: GUI `viwo/web/js/views/cleanup.js:204-231` `apply()` (an error, `cancelled` included,
  goes to `S.applyErr`; the undo token is kept only on success; the job's failure answer carries
  no report or journal id). CLI `viwo/cli.py:231-232` (Ctrl+C becomes a bare
  `cancelled` failure) with `viwo/cli_extra.py:82-103` (the plan id is printed only at the end).
- Steps: Freedoom workspace; GUI: recipe `Audio to Opus`, SCAN, tick the group, APPLY SELECTED
  (109), then JOBS > the running CLEANUP job > CANCEL JOB after ~6 s. CLI: `viwo sanitize
  <freedoom ws> --recipe phase3-audio --apply`, Ctrl+C after ~5 s.
- Expected: doc 5.2 "A cancel anywhere in apply leaves the batch undoable"; ui.md: LAST CLEANUP
  lists each file with what it became and offers UNDO; never silent.
- Got: GUI: 72 Opus copies written and journaled, but `NOT APPLIED // CANCELLED`, toast `Cleanup
  not applied: apply cancelled`, every row still ticked, no LAST CLEANUP, no UNDO; APPLY again
  would write 72 `__1` copies (D7). CLI: `viwo: cancelled: stopped by Ctrl+C`, exit 130, 35
  copies written, neither said nor the token to undo them. The undo itself works
  (`--undo <id from .sanitizer\journal\>`).
- How bad: unfit for use on the cancel path in the GUI (told nothing changed, undo out of
  reach); blemish in the CLI.

### D2 A move that fails on a held file leaves an unjournaled copy behind
- Where: `viwo/core/sanitizer_journal.py:53-57` `move`: `shutil.move` falls back to copy + unlink
  when `os.rename` fails (sharing violation); when the unlink fails too the copy stays.
- Steps: keep a workspace file open in another program (`hold.py`: plain `open(..., "rb")`);
  `viwo sanitize WS --apply` (or the GUI's APPLY); undo.
- Expected: a failed action changes nothing; undo is exactly the actions applied (doc 5.2).
- Got: trash: the warning names the file and it is not counted, but `.trash\items\...\x.META`
  (same bytes) stays, unjournaled, through the undo. Rename: `jpg\other.jpg` AND `jpg\other.png`
  both exist after the apply: a stray, provenance-less asset no undo removes.
- How bad: blemish for a trash (no loss; the trash gains a phantom copy); real for a rename
  (the workspace gains a file; a round trip or the next scan sees it).

### D5 The safe recipe renames every Ogg Opus file to `.opus`, phase 3's own copies included
- Where: `viwo/core/sanitizer_rules.py:100-102` (`SAME`, :23, has no `.ogg`/`.opus` pair) with the
  carver's Ogg sizer answering `.opus` (`viwo/core/carve/formats.py:151`).
- Steps: `viwo sanitize phases --recipe phase3-audio --apply`; `viwo sanitize phases`.
- Expected: no finding: Opus in Ogg is a correct `.ogg`; doc 5.1 itself writes the copy as `.ogg`.
- Got: `rename ogg/tone.ogg (is really .opus)`, applied by `--apply`, ticked by default in the GUI;
  the same for every copy on Freedoom and for any game shipping Opus in `.ogg`.
- How bad: blemish (undoable rename, content untouched), but a wrong finding in the default
  "safe" recipe.

### D3 Phase 2 in a workspace without a run record offers decoders that do not apply
- Where: `viwo/core/sanitizer_convert.py:116-129` `Convert.inspect`, `lossless_slots` :48-57.
- Steps: a marked workspace without a run record holding a PCM `wav\tone.wav` and a text
  `xml\config.xml`; `--recipe phase2-convert` (`--apply`), `--recipe phase2-replace --apply`.
- Expected: an open-format copy of a file a lossless decoder reads (doc 5.1); kaitai "decodes only
  when picked" (fixture list); WAV is already open.
- Got: `convert wav/tone.wav (WAV to an open format by decode.kaitai_wav ...)` -> `json/tone.json`
  (88 KB Kaitai dump); with replace the WAV goes to the trash for that JSON; `xml/config.xml`
  offered to `decode.axml` and `failed: core.convert wrote nothing` (no reason); the copy
  `wav/beep.wav` made from an XNB is offered to kaitai on the next scan. Doc 5.1's "every bound
  slot" for such a workspace takes in slots that match any file of a common suffix.
- How bad: blemish (opt-in recipe, undoable).

### D10 API: an empty accept list applies every safe action
- Where: `viwo/api/handlers_tools.py:70` `accept = d.get("accept") or "all-safe"` (`[]` is falsy).
- Steps: `POST /api/sanitizer/plan {}`, then `POST /api/sanitizer/apply {planId, accept: []}`.
- Expected: doc 5.3 `accept: [index]`: an empty list picks nothing.
- Got: `applied 6, trashed 5`.
- How bad: blemish for the GUI (never sends `[]`); a trap for any other client.

### D1 CLI undo is silent about what it could not restore
- Where: `viwo/cli_format.py:164-165` (restored/removed only); `viwo/cli_extra.py:92`
  (`Envelope.success` without `notRestored` as warnings).
- Steps: `--apply` on `dirty-workspace`; delete `.trash\items\db\Thumbs.db`; `--undo <token>`.
- Expected: the file not restored named (doc 5.2 `notRestored`; never silent).
- Got: `Restored 5 file(s), removed 0 made`, exit 0, no warning; the name only in `--json`; the
  next undo again `Restored 0 ...` with the entry still journaled.
- How bad: blemish; the user believes the undo complete.

### D7 Phase 3 makes the same lossy copy again on every apply
- Where: `viwo/core/sanitizer_convert.py:175-181` `Transcode.inspect` (no check of an earlier
  copy, unlike `Convert`'s `Known.read`).
- Steps: `viwo sanitize phases --recipe phase3-audio --apply` twice.
- Expected: a file already transcoded left out, as phase 2 leaves out a file already decoded.
- Got: `ogg/tone.ogg`, then `ogg/tone__1.ogg`, identical.
- How bad: blemish (undoable); with D6 a retried GUI apply duplicates every copy.

### D9 LAST CLEANUP names the planned name, not the name a rename got
- Where: `viwo/web/js/views/cleanup.js:219` (`to: made.get(x.path) || x.to`: the plan's `to`,
  not the report's `moved[].to`).
- Steps: `ext/pic.dat` (a PNG) beside an existing `ext/pic.png`; SCAN; APPLY. Or renumber with
  one rename unticked.
- Expected: ui.md "LAST CLEANUP lists each file with what it became".
- Got: `RENAME ext/pic.dat → pic.png` (it is `pic__1.png`; `pic.png` is another file);
  `png/a4.png → a3.png` (it is `a3__1.png`). The CLI text never says where a rename went, and its
  plan line omits the target (`rename ext/pic.dat (is really .png)`).
- How bad: blemish (points the user at the wrong file).

### D11 A plan skips the files at the scanned folder's root, unsaid
- Where: `viwo/core/sanitizer.py:78-91` `_asset_files` (only sub-folders, `g.is_dir()`).
- Steps: a folder with files at its root and in sub-folders; `viwo sanitize <folder>` or SCAN.
- Expected: doc 5.2 "A plan reads any folder"; never silent.
- Got: `0 finding(s) in 5 file(s)` for 8 files; the 3 root files are not read, counted or named.
  A ViWo workspace has only its own files at the root, so this hits the user's and game folders
  doc 5.2 invites.
- How bad: blemish.

### D4 The copy of a `replace` whose original was deleted from the trash by hand stays journaled
- Where: `viwo/core/sanitizer_journal.py:135-142` `_last_copy` (`coming` stays true while the
  failed move of the lost original is in `left`).
- Steps: phase2-replace apply; delete `.trash\items\xnb\beep.xnb`; `--undo` twice.
- Expected: doc 5.2: the copy "is named in `notRestored` once and leaves the journal".
- Got: every undo names `wav/beep.wav` and `.trash/items/xnb/beep.xnb`; the entry
  `{"made": "wav/beep.wav", "for": "xnb/beep.xnb"}` stays: should a file reappear at
  `xnb/beep.xnb`, a later undo deletes `wav/beep.wav`.
- How bad: blemish.

### D8 GUI: a plugin rule's findings show as a raw id with a `?` action
- Where: `viwo/web/js/views/cleanup.js:8-15` (`RULES`: core rules only), :149 (`[rule, "?", ...]`).
- Steps: a workspace with a non-empty `.rpyb`; Safe cleanup; SCAN.
- Expected: findings grouped and explained; `renpy.cache` is a built-in rule of the safe recipe
  (doc 5.1).
- Got: header `renpy.cache 1 FILE ?`, no note; `WHAT EACH RULE DOES` omits it. It applies fine.
- How bad: blemish.

### Smaller notes (no defect report)
- N2 `renpy.cache` fires in any workspace (an XNA workspace's `.rpyb` too); unlike phase 2's
  plugin slots it is not gated by the run records.
- N3 the zero-byte rule offers a game's empty `py/__init__.py` (meaningful in a Python package)
  for the trash; per doc 5.1 ("zero-byte files").
- N4 CLEANUP has no CANCEL button of its own (EXTRACT, SEARCH, SURVEY... have one): a cleanup is
  cancelled only through JOBS.
- N5 API `accept [99, -1]` (out of range): `applied 0`, nothing said.
- N6 `--apply` with nothing to apply prints `Applied 0 action(s); undo with --undo <id>`, and that
  id answers `not_found`.
- N7 a recipe that cannot act shows `WORKSPACE IS CLEAN ... Nothing to clean.` under its warning,
  with the WAV still there; the unready hint says `install ffmpeg` while ffmpeg is installed and
  the slot was switched off.
- N8 LAST CLEANUP keeps `TO TRASH 5 recoverable` after WORKSPACE cleared the trash.
- N9 the REFUSED box's NEXT line ends `... or switch the feature on.` (no feature involved).
- N10 the bar for `replace` findings says `0 → workspace trash · ... 6 copy` although every
  original goes to the trash.
- N11 a held file's failure is the raw `[WinError 32] ...` text, not the API's `in use by another
  program ... close it, then try again` wording.
- N12 a failed BNK stub reads `ffmpeg-decode: (after vgmstream-cli failed: ...) (vgmstream-cli
  failed: ...; used ffmpeg-decode)`: the spare's own reason is empty and the main's is said twice.

## Not provable on this machine
- Paths over 260 characters with `LongPathsEnabled = 0`: this machine has it on.
- Phase 2 on real game audio (FSB, BNK, WEM, HCA...) and real Bink 1 video: no such files here;
  only signature stubs (which fail, and are said). The vgmstream success path was not seen.
- A real Ren'Py game's `game/cache/*.rpyb`: no Ren'Py game installed; planted files only.
- A lock held by another host (the age rule of `_stale`): one machine.
- Not run for time (could be run here): a GUI transcode apply to the end (13.7 s by CLI), read-only
  files and a hand-deleted trash file through the GUI's UNDO.

## How it was run
- Python `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe` (3.10),
  worktree `C:\Users\weel-\Desktop\Ideas\Apps\viwo-a1` at 9db6b18 (v1.46.11), current directory.
- Scratch `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p09`; ini `p09\home\startup.ini`:
  the worktree's with `auto_install = off`, `[server] port 8291`, data under `p09\data`, `[tools]`
  ffmpeg, ffprobe, vgmstream (`vgmstream-cli.exe`), sevenzip, unrar from the main checkout's
  `third_party\` (ffmpeg/ffprobe 6.1.1 pinned; `C:\Program Files\ffmpeg` is also found as a known
  dir). `noenc.ini` = the same with `[slots] media.encode = none`.
- Fixtures: `python sqc\fixtures\build_fixtures.py --out p09\sqc`; workspaces
  `python -m viwo --ini <ini> --quiet extract <game> --workspace p09\x\<name>` for phases, carve,
  renpy, xna, doom, sort-game and `Test-games\freedoom`; marked workspaces made by copying
  `dirty-workspace\ws` or by `p09\scripts\plant.py` / `plantlong.py` (an empty `.viwo-workspace`).
- CLI: `python -m viwo --ini <ini> [--json] sanitize <ws> [--recipe R] [--apply | --undo ID]`.
- Hashes: `p09\scripts\snap.py save <ws> <json>` / `diff a b [--mtime]` (size, sha256, mtime of
  every file); `checkdups.py` (every duplicate finding vs sha256), `cmpplans.py` (two plans),
  `imgcmp.py` (Pillow pixel compare); ffprobe for the transcodes.
- Held file: `hold.py <file> <s>` started with `Start-Process`; Ctrl+C: `ctrlc.py <s> <out> --
  <viwo argv>` started in its own console (`os.kill(0, CTRL_C_EVENT)`).
- GUI: `python -m viwo --ini <ini> serve --no-browser --port 8291`; Edge 158 `--headless=new
  --remote-debugging-port=9351 --user-data-dir=p09\edge`; Node 24 scripts in `p09\scripts`
  (`gui.mjs` helpers over the brief's `cdp.mjs`): `g1.mjs`/`gundo.mjs` (scan, untick, apply,
  reload, undo), `gall.mjs` (any recipe, `UNTICK`/`TICK` env), `gstale.mjs`, `gbusy.mjs`,
  `gcancel.mjs` (JOBS > CANCEL JOB), `gmisc.mjs`, `gwarn.mjs`, `gtrash.mjs`; API: `api.mjs`,
  `api2.mjs`. They click the real controls (`#ws-btn` SWITCH dialog, recipe radios, SCAN, row
  and group checkboxes, APPLY SELECTED, UNDO THIS CLEANUP, the modals) and read the DOM.
- Everything was ended (server, Edge, holders) and `p09` emptied except `p09\scripts`.
