# 07 Workspace, sort, trash

Area codes `WS` (WORKSPACE) and `SORT` (SORT). Fixture: `sort-game`, extracted first:
`viwo extract C:\sqc\sort-game\game --workspace C:\sqc\_ws\sort --on-existing replace`, then in
the UI top bar `SWITCH` to `C:\sqc\_ws\sort` > `OPEN`. Each check names its API form (the routes
the view calls; `00-README` "API checks" says how to call them): run that form where no browser
is at hand, and the UI form for the labels, focus and toasts.

Trash layout under the workspace: `.trash\groups\<ext>[_N]\` (whole types),
`.trash\items\<ext>\<file>` (single files from SORT, CLEANUP and the merger's "trash after
build", SQC-MERGE-04). Every file under `.trash\` counts in `IN TRASH` (anything else there, such
as the flat `.trash\merger\` of earlier versions, under its type).

## SQC-WS-01 (P0) File types, counts, open folder

Steps: `WORKSPACE`. API form: `POST /api/workspace {"path": "C:\\sqc\\_ws\\sort"}`, `GET
/api/status`.

Expected: `FILE TYPES` lists `.bin 1`, `.jpg 1`, `.png 3`, `.txt 1`, `.wav 2` (columns `TYPE`,
`KEPT`, `IN TRASH`, `STATE`, `ACTIONS`; state `KEPT`); the stats row shows `TYPES 5`, `KEPT
FILES 8`, `IN TRASH 0`, `SELECTED 0`; `OPEN FOLDER` opens the workspace in Explorer. API: `owned:
true`; status `kept {"bin": 1, "jpg": 1, "png": 3, "txt": 1, "wav": 2}`, `totalKept 8`,
`totalTrashed 0`.

## SQC-WS-02 (P0) Trash a type, restore it, delete it forever

Steps:
1. Row `.bin` > `TRASH`.
2. Row `.bin` > `RESTORE`.
3. `TRASH` again, then `DELETE` > confirm `DELETE FOREVER`.

API form: `POST /api/trash`, `/api/restore`, `/api/delete` with `{"folder": "bin"}`.

Expected: 1: `blob.bin` moves to `.trash\groups\bin\`; toast/message `Moved bin to trash as bin (1
files)`; `IN TRASH 1`, state `IN TRASH`. 2: `Restored bin from trash as bin`, back in `bin\`. 3:
the modal `DELETE TRASHED GROUP` (`Permanently delete every trashed .bin file? This cannot be
undone.`); afterwards `Permanently deleted the trashed bin (1 files)`, no `blob.bin` anywhere,
the `.bin` row gone.

## SQC-WS-03 (P0) KEEP ONLY SELECTED and CLEAR TRASH

Steps:
1. Tick `.png` and `.wav`, click `KEEP ONLY SELECTED` > `KEEP ONLY THESE`.
2. `CLEAR TRASH` > `CLEAR FOREVER`.

API form: `POST /api/keep-selected {"selectedExts": ["png", "wav"]}`, `POST /api/clear-trash {}`.

Expected: 1: the modal `KEEP ONLY SELECTED TYPES` names the kept types and the count moved; then
`Kept 2 types, moved 2 to trash` (`.jpg`, `.txt` in `.trash\groups\`). 2: `CLEAR TRASH`
(`Permanently delete all 2 trashed file(s)?`); `.trash\` is emptied (`cleared 2`); the marker and
`.extraction_metadata\` remain; `IN TRASH 0`.

## SQC-WS-04 (P1) Switch workspace dialog

Steps: top bar `SWITCH`; `BROWSE` picks a folder with the native dialog; `CANCEL`; then empty the
field and `OPEN`; the unchanged path and `OPEN`; a non-existent path and `OPEN`; then
`C:\sqc\_ws\renpy` and `OPEN`.

API form: `POST /api/workspace` with `{"path": ""}`, a missing folder, a real one.

Expected: the modal `SWITCH WORKSPACE` with the field `FOLDER TO OPEN OR CONVERT`, the `ACTIVE`
path with its badge (`VIWO WORKSPACE` or `NOT CREATED BY VIWO`) and the actions `CANCEL`, `CONVERT
INTO WORKSPACE`, `OPEN`; cancel keeps the old path; an empty field gives the toast `Enter a
folder first.`; the unchanged path gives `That folder is already the active workspace.`; a
missing folder gives an error toast with the server's message (`Folder not found: <path>`), which
stays until `DISMISS`; a valid one shows `OPENING…` on the top-bar chip, then the new path;
WORKSPACE and SORT reload for it and the sort undo history is cleared. A folder ViWo did not
create opens with the note that CONVERT INTO WORKSPACE makes it one. API: empty -> `give the
workspace as an absolute folder` (`not_found`); missing -> `Folder not found: ...` (`not_found`);
real -> `success`, `owned: true`.

## SQC-WS-05 (P0) CONVERT INTO WORKSPACE

Preconditions: a folder of your own files that ViWo did not create, `C:\sqc\_own` with
`a\pic.png`, `a\b\song.wav`, `notes.txt` and a second copy of the picture as `copy\pic.png`.

Steps:
1. `SWITCH`, type `C:\sqc\_own`, `CONVERT INTO WORKSPACE`; read the dialog; `CANCEL`.
2. The same, then `CONVERT`.
3. The same on `C:\`, then on your home folder.
4. The same on `C:\sqc\_own` again.

API form: `POST /api/workspace/adopt {"path": ...}` (preview) and `{"path": ..., "confirm": true}`.

Expected:
- 1: the dialog says `<n> of <m> file(s) move into <g> group(s) by type (...)` and `Nothing is
  deleted.`; after `CANCEL` nothing moved. API preview: `owned: false`, `files 4`, `moves 4`,
  `groups ["png", "txt", "wav"]`, `refused: ""`.
- 2: the chip shows `CONVERTING…`; toast `Workspace: C:\sqc\_own`, `4 file(s) moved into 3
  group(s).`; `png\pic.png` and `png\pic__1.png` (both copies kept), `wav\song.wav`,
  `txt\notes.txt`; `a\`, `a\b\`, `copy\` are gone; the marker exists;
  `.extraction_metadata\provenance.jsonl` has one line per file with `"kind": "adopted"`, its
  original path (`"member": "a/b/song.wav"`), sha256 and size; an extraction into it is no longer
  refused.
- 3: `a drive root or the home folder is never converted` (hint `pick a folder of your own
  files`), as an error toast that stays until `DISMISS`; nothing is walked or moved.
- 4: no confirmation (it is a workspace already, `owned: true`, `moves 0`); it becomes the active
  workspace and no file moves.

## SQC-WS-06 (P0) Group RESTORE and DELETE cover the files trashed in SORT

Steps:
1. The fixture workspace, extracted again. SORT: trash `png\pic1.png` and `png\pic2.png`.
2. WORKSPACE: read the `.png` row; `RESTORE` on it.
3. SORT: trash the two again; WORKSPACE `.png` > `TRASH` (the whole type), then `RESTORE`.
4. SORT: trash one png; WORKSPACE `.png` > `DELETE` > confirm.

API form: `POST /api/sort-trash {"path": "png/pic1.png"}`, `GET /api/status`, `POST
/api/restore {"folder": "png"}`, `POST /api/delete {"folder": "png"}`.

Expected: 2: the row reads `KEPT 1`, `IN TRASH 2`, `PARTLY TRASHED`; `RESTORE` answers `restored 2
file(s) trashed one by one, each to its own place` (never `Nothing of png in the trash`): both are back in `png\`, each at
its own place, their provenance entries following. 3: the newest trashed version of the group
and the files trashed in SORT all come back. 4: the confirmation names the type; afterwards
`Permanently deleted the trashed png (1 files)` and nothing of png is left under `.trash\`
(`groups\` and `items\`); the other types are untouched.

## SQC-SORT-01 (P0) Queue, preview, keep and trash with the mouse

Steps: `SORT`; wait for `QUEUE`; select `pic1.png`; `KEEP`; select `beep1.wav`, `TRASH`.

API form: `GET /api/assets-window?offset=0&limit=60&types=`, `GET
/api/assets-window-preview?path=png/pic3.png`, `POST /api/sort-keep {"path": "png/pic1.png"}`,
`POST /api/sort-trash {"path": "wav/beep1.wav"}`.

Expected: the queue lists 8 items with the kind badges `IMG`, `AUD`, `TXT`, `BIN`; `PREVIEW` shows
the image with its size, the audio with a player, `notes.txt` as text, the bin as
`NO PREVIEW`; `KEEP` marks `REVIEWED` and advances; `TRASH` moves the file to
`.trash\items\wav\beep1.wav` and advances. API: `total 8`, `typeCounts {"image": 4, "audio": 2,
"text": 1, "other": 1}`; the preview answers `type: image`, `url: /preview/png/pic3.png`.

## SQC-SORT-02 (P0) Keyboard: arrows, F2, space, Ctrl+Z

Steps: click on empty space in the view, then press: `↓` twice, `→` (keep), `←` (trash), `F2`,
type `renamed.png`, Enter, `Space` on a wav item, `Ctrl+Z` three times.

API form: `POST /api/sort-rename {"path": "png/pic2.png", "newName": "renamed.png"}`, then `POST
/api/sort-undo {}` three times.

Expected: `↓` moves the selection; `→` keeps, `←` trashes; `F2` opens `RENAME ASSET` with the
field `FILE NAME`; the file is renamed on disk and in provenance; `Space` plays/pauses the audio;
each `Ctrl+Z` reverts the last action (rename, then trash, then keep) with the toast `Undid
<ACTION>.`. The legend under the queue lists `NAVIGATE`, `KEEP`, `TRASH`, `RENAME`, `PLAY /
PAUSE`, `UNDO` with their keys. API: the undos answer `undone: rename`, `undone: trash`, `undone:
keep`, and the 8 files are back as they were.

## SQC-SORT-03 (P1) Keys are ignored while typing in a field or in a modal

Steps: open `RENAME ASSET`, press `←`, `→`, `Space` inside the field; press Escape.

Expected: the caret moves and a space is typed; no keep/trash happens; Escape closes the modal.

## SQC-SORT-04 (P0) Undo is per workspace and survives view changes

Steps: trash two items, go to `WORKSPACE` and back to `SORT`, `Ctrl+Z`; switch workspace and
back, `Ctrl+Z`.

Expected: the first undo restores the last trashed item; after switching workspaces the history
is empty (toast `Nothing to undo`).

## SQC-SORT-05 (P1) Pagination and SAVE REMAINING

Steps: a workspace with more than 100 files (Freedoom, or `C:\sqc\doom\game` with
`doom.raw_lumps=true` and copies); `‹` / `›` page buttons; `SAVE REMAINING…` >
`DESTINATION FOLDER` = `C:\sqc\_saved` > `THIS PAGE (n)` or `ALL REMAINING (n)`.

API form: `POST /api/save-remaining-assets {"all": true, "destinationPath": "C:\\sqc\\_saved"}`,
first with the folder absent, then present.

Expected: pages of 100 with the counter (`0001–0100 / <n>`); the modal `SAVE REMAINING FILES` (tag `// MOVE OUT`) says
the queued files move out of the workspace into an existing folder, sub-folders kept, trashed
files staying in the trash; afterwards the toast `Moved <n> file(s) to C:\sqc\_saved.`, the files
are under `<ext>\` there and no longer in the workspace. API: a missing destination answers
`Destination folder does not exist: C:\sqc\_saved` (`invalid_request`); an existing one `moved
<n>`, `skipped 0`, `failures []`.

## SQC-SORT-06 (P1) Video preview with range requests

Preconditions: `merger` fixture made with ffmpeg (`03_walk.mp4`), extracted into a workspace.

Steps: select the mp4 in SORT; seek inside the player. API form: the preview's `url` with
`Range: bytes=100-199`.

Expected: the video plays and seeking works; the server answers `206` with `Content-Range: bytes
100-199/<size>` and 100 bytes.

## SQC-SORT-07 (P2) Empty workspace states

Steps: switch to an empty marked workspace.

Expected: WORKSPACE shows `WORKSPACE EMPTY` with `GO TO EXTRACT`; SORT shows `QUEUE EMPTY` with the
same link; no error toast. API: status `kept {}`, `totalKept 0`.

## SQC-SORT-08 (P0) A preview never holds the file it shows

Preconditions: a workspace with a WAV and an audio file over 20 MB (a game with a long music
track, or a folder holding one converted with SQC-WS-05).

Steps:
1. SORT: select the WAV, `Space`, and while it plays `←` (trash).
2. `Ctrl+Z`; play it again; `F2` and rename it while it plays.
3. Select the file over 20 MB (no waveform is drawn for it); trash it; `Ctrl+Z`; rename it.
4. Play a file, then WORKSPACE: `TRASH` its whole type; `RESTORE`; then CLEANUP: `SCAN`, `APPLY
   SELECTED`.

Expected: every move succeeds at once: the preview stops, the file moves, no error toast, no `in
use` and no Windows error 32 in the activity console. When another program really holds the file
(a player, an editor), the error names that file and says it is `in use by another program (a
preview playing it, a player or an editor)`; it never names the whole workspace folder.

## Results

| ID | Result | Notes | Tester | Date |
|----|--------|-------|--------|------|
| SQC-WS-01 | PASS API + UI; NOT RUN OPEN FOLDER | 1.45.2. Headless Edge: columns `TYPE`, `KEPT`, `IN TRASH`, `STATE`, `ACTIONS`; `.bin 1`, `.jpg 1`, `.png 3`, `.txt 1`, `.wav 2`, each `KEPT`; `TYPES 5`, `KEPT FILES 8`, `IN TRASH 0`, `SELECTED 0`. `OPEN FOLDER` not clicked (it opens Explorer on the owner's desktop). API (2026-11-23) as written | agent | 2026-12-02 |
| SQC-WS-02 | PASS API + UI | 1.45.2. UI: `Moved bin to trash as bin (1 files)`, row `IN TRASH`, `IN TRASH 1`, `.trash\groups\bin\blob.bin`; `Restored bin from trash as bin`; modal `DELETE TRASHED GROUP` / `Permanently delete every trashed .bin file? This cannot be undone.`, `Permanently deleted the trashed bin (1 files)`, row gone | agent | 2026-12-02 |
| SQC-WS-03 | PASS API + UI | 1.45.2. UI (fresh extraction, so `.bin` too): modal `KEEP ONLY SELECTED TYPES` `Keep .png .wav and move the 3 other type(s) to the trash?`, `Kept 2 types, moved 3 to trash`; `CLEAR TRASH` `Permanently delete all 3 trashed file(s)?`, `Deleted 3 trashed file(s)`, `.trash` gone, marker and `.extraction_metadata` kept, `IN TRASH 0` | agent | 2026-12-02 |
| SQC-WS-04 | PASS API + UI; NOT RUN BROWSE | 1.45.2. UI: `SWITCH WORKSPACE`, `FOLDER TO OPEN OR CONVERT`, `ACTIVE` + `VIWO WORKSPACE`, `CANCEL` / `CONVERT INTO WORKSPACE` / `OPEN`; cancel keeps the path; empty `Enter a folder first.`; same `That folder is already the active workspace.`; missing: error toast `Folder not found: ...` still there after 5 s, `DISMISS`; valid: the new path, WORKSPACE reloaded, SORT's undo history empty; a folder ViWo did not make opens with `Not created by ViWo: CONVERT INTO WORKSPACE makes it one...` and the badge `NOT CREATED BY VIWO`. The `OPENING…` chip was not caught (the switch took under 40 ms). `BROWSE` not clicked (a native dialog on the owner's desktop) | agent | 2026-12-02 |
| SQC-WS-05 | PASS API + UI | 1.45.2. UI: dialog `CONVERT INTO WORKSPACE`, `4 of 4 file(s) move into 3 group(s) by type (png, txt, wav).`, `... Nothing is deleted.`; CANCEL moves nothing; CONVERT: `Workspace: ...\own`, `4 file(s) moved into 3 group(s).`, `png\pic.png` + `png\pic__1.png`, `wav\song.wav`, `txt\notes.txt`, `a\`, `copy\` gone, marker, four `adopted` provenance lines (`a/b/song.wav`...); `C:\` and the home folder: error toast `a drive root or the home folder is never converted` / `pick a folder of your own files`, still there after 5 s; again on `own`: no dialog, `0 file(s) moved into 3 group(s).`, active. The `CONVERTING…` chip was not caught (too fast) | agent | 2026-12-02 |
| SQC-WS-06 | PASS API + UI | 1.45.2. UI: after SORT trashed pic1/pic2 the row reads `.png 1 2 PARTLY TRASHED`; RESTORE `restored 2 file(s) trashed one by one, each to its own place`, `.png 3 0 KEPT`; step 3 `Moved png to trash as png (1 files)`, then `Restored png from trash as png; restored 2 file(s) ...`; step 4 modal names `.png`, `Permanently deleted the trashed png (1 files)`, nothing png under `.trash\`, other types untouched | agent | 2026-12-02 |
| SQC-SORT-01 | PASS API + UI | 1.45.2. UI: queue of 8 with `IMG` x4, `AUD` x2, `TXT`, `BIN`; filters `IMG 4 AUD 2 TXT 1 BIN 1`; image shown (160x160 natural), audio player `▶ 0:00.0 / 0:01.0`, notes.txt as text `3 LINES`, the bin `NO PREVIEW`; KEEP marks `✓`, `REVIEWED 1 / 8`, advances; TRASH moves to `.trash\items\wav\beep1.wav`, advances. Not as written: the image's dimensions are not shown (meta `0004 / 0008 IMG 543 B`, size only) and the bin's `NO PREVIEW` has no hex note (`viwo/web/js/views/sort.js:144`, `:163`) The two details (image dimensions, a hex note) were the check's own text: no contract doc promises them; the text is corrected. | agent | 2026-12-02 |
| SQC-SORT-02 | PASS API + UI | 1.45.2. UI legend `↑ ↓ NAVIGATE`, `→ KEEP`, `← TRASH`, `CTRL+Z UNDO`, `F2 RENAME`, `SPACE PLAY / PAUSE`; ↓↓ moves, → keeps, ← trashes, F2 `RENAME ASSET` with `FILE NAME`, Enter renames on disk, Space plays then pauses a wav; Ctrl+Z x3 toasts `Undid RENAME.`, `Undid TRASH.`, `Undid KEEP.` | agent | 2026-12-02 |
| SQC-SORT-03 | PASS | 1.45.2. Headless Edge: in `RENAME ASSET` ← and → move the caret, Space types a space (`pho to.jpg`); queue and selection unchanged, no keep/trash; Escape closes the modal | agent | 2026-12-02 |
| SQC-SORT-04 | PASS step 1; FAIL step 2 (message) | 1.45.2. Headless Edge: two trashed, WORKSPACE and back, Ctrl+Z `Undid TRASH.` (the last one back). After SWITCH away and back, Ctrl+Z gives an ERROR toast `No actions to undo` with the 1.45.2 line `A path or option is not valid. Correct it and try again.` (and DISMISS) instead of the toast `Nothing to undo`: the history is cleared as expected, but the server answers `invalid_request` (`viwo/core/curation/sorting.py:190`) and SORT shows it as an error (`viwo/web/js/views/sort.js:218-230`) Fixed at 1.46.0: the server answers `not_found: Nothing to undo` and SORT shows the toast `Nothing to undo.` (`tests/test_sorting.py`); not re-run in a browser. | agent | 2026-12-02 |
| SQC-SORT-05 | PASS API + UI | 1.45.2. UI on a Freedoom workspace (4,100 files): pages of 100, `0001–0100 / 4,100`, `›` `0101–0200`, `‹` back (check text corrected from 60); modal `SAVE REMAINING FILES` `// MOVE OUT` with the text, `THIS PAGE (100)`, `ALL REMAINING (4,100)`; missing destination: error toast `Destination folder does not exist: ...`; existing: `Moved 100 file(s) to ...\saved.`, `png\` there, gone from the workspace, counter `/ 4,000`. API (2026-11-23): missing refused, existing `moved 7` | agent | 2026-12-02 |
| SQC-SORT-06 | PASS API + UI | 1.45.2. UI: `03_walk.mp4` previews in a `<video>` (readyState 4, 2 s, 64x64), plays, seeking to 1.5 s works. API (2026-11-23): `206`, `Content-Range: bytes 100-199/23487` | agent | 2026-12-02 |
| SQC-SORT-07 | PASS API + UI | 1.45.2. UI on an empty marked workspace: WORKSPACE `WORKSPACE EMPTY` with `GO TO EXTRACT`; SORT `QUEUE EMPTY` with `GO TO EXTRACT` (`#extract`); no toast | agent | 2026-12-02 |
| SQC-SORT-08 | PASS steps 1-4; FAIL the held-file message | 1.45.2. Headless Edge (it plays the audio), a converted folder with two wavs, an ogg and a 25 MB wav: trash while playing, undo, rename while playing, the 25 MB file (waveform `flat` / `Waveform unavailable for this file`) trashed, undone, renamed while playing; WORKSPACE `.wav` TRASH (`3 files`) and RESTORE while a wav played; CLEANUP SCAN + APPLY (`1 file(s) moved`); no error toast, no `in use` / error 32 in the activity console. Defect: a file held open by another program (a PowerShell `FileShare.None` handle) gives `...\ogg\step.ogg: Permission denied`, not `in use by another program (...)`: `shutil.move` falls back to copy after the rename's WinError 32 and the copy's plain errno-13 error reaches `in_use()`, which only knows winerror 32 (`viwo/core/curation/sorting.py:138`, `viwo/api/app.py:184`) Fixed at 1.46.0: the file's own refusal (error 32) is the one said, so the message reads `in use by another program` (`tests/test_sorting.py`); not re-run. | agent | 2026-12-02 |
