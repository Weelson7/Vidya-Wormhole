# Run records, replay and the workspace report: proof at v1.46.5 (2026-12-03)

Scope: (1) the run record a finished extraction writes to
`<workspace>/.extraction_metadata/runs/<job id>.json` (`viwo/core/records.py`,
`core/pipeline/runner.py` `_report`): request with secrets as `<secret>`, effective ini, bindings,
tool versions, result; (2) `viwo replay RECORD --workspace W [--on-existing] [--option]`
(doc 12.3, 12.4); (3) `viwo report WORKSPACE [--no-save]`, `POST /api/report`, WORKSPACE > REPORT
(doc 6.8). Inputs: the SQC fixtures (built into scratch) and `Test-games\freedoom` (read-only).
Out of scope: the extraction itself (proofs 03/04), repack itself (proof 13).

## Verdict
PROVEN WITH DEFECTS.
- CLI: run records keep secrets as `<secret>` (no leak found anywhere), replay rebuilds a
  byte-identical workspace (fixtures and the 4,100 files of freedoom), asks for secrets again and
  refuses the game folder; but the record has neither tool versions nor ini values (D1, D2),
  replay says nothing when it departs from the record (D4), mangles `core.*` options (D5),
  drops extra `--option`s silently (D6) and answers a damaged record with `internal` (D3); the
  report is right after a clean extraction but wrong after cleanup, trash or a cancelled replace
  (D7, D11) and counts places as files (D8).
- GUI: WORKSPACE > REPORT gives the same text as the CLI on 11 workspaces and saves it; it
  carries the same wrong counts (D7, D11) and a misleading refusal on a folder ViWo did not make
  (D9). Replay has no GUI (N/A).

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Run record written by a finished extraction, one per run, at `.extraction_metadata/runs/<job id>.json` | PROVEN | | wolfrpg `keyed` + `--option wolfrpg.decryption_key=wolfpass`: `runs/20261203-083407-0001.json`, keys `bindings context finished job request result viwo`; `result` = the run's counts (6 files, 1/1 archives, `wolf-builtin x1`) |
| 2 | Secret given by `--option` stored as `<secret>`, in no file or log | PROVEN | | `request.options.wolfrpg.decryption_key = "<secret>"`; byte search (utf-8 and utf-16, any case, binary files too) of the whole scratch (workspaces, home, `viwo-data`, captured stdout/stderr): `0 hit(s) in 205 file(s)`; again after the replays: 0 in 224 |
| 3 | Record holds the effective ini | FAILED | | `context.ini` = the ini path, `context.ini_values` = 63 entries of `section.key -> default/base/ini` (the *source* of each value), no value at all: see D2 |
| 4 | Record holds each tool's version | FAILED | | `context.tools`: 43 tools with location and kind, `version` empty for all 43 (tools from `[tools]` lines, pip packages, system tools): see D1 |
| 5 | Record holds the slot bindings | PROVEN | | `bindings` 118 slots `[main, spare]` and `context.bindings` 118 with `promoted` |
| 6 | Replay without the stored secret | PROVEN | | exit 1, `viwo: needs_key: secret option wolfrpg.decryption_key is not stored` + `hint: pass --option wolfrpg.decryption_key=VALUE`; `--json` envelope `code needs_key`; the target workspace not created |
| 7 | Replay with the key: same workspace | PROVEN | | `tree.py cmp ws\wolf1 ws\wolf1r`: IDENTICAL (11 entries, sha256); with metadata: only the record name differs and `.viwo-workspace` (its own stamp); `provenance.jsonl` identical; records differ only in `job`, `finished`, `result.workspace`, `result.manifestsPath`; game folder hash identical before/after |
| 8 | Replay with a wrong key | PROVEN | | exit 0, `Archives 0/1`, `WARNING: game:Data.wolf: needs_key: the key does not open this archive ...`, on stderr too; the wrong key in no file |
| 9 | Secrets through an external tool: Godot `encryption_key` (fake gdre), Unreal `aes_key` (fake repak) | PROVEN | | records `<secret>`; replay without: `needs_key ... godot.encryption_key` / `unreal.aes_key`, exit 1; with: trees IDENTICAL (4 vs 4); `ab`x32 and the 66-char Unreal key in no file of the workspaces, home or captured output (only in the fixture's own key file and fake tools); `%TEMP%` searched too (hits only in another agent's test `.pyc`) |
| 10 | `--on-existing` on replay: none (ask), `cancel`, `new`, `replace` | PROVEN | | none: exit 2 `needs_decision: ...wolf1r already holds an extraction` + hint naming the three; `cancel`: exit 130 `cancelled: extraction cancelled by the re-extraction choice`; `new`: `wolf1r-2` made, IDENTICAL to the original; `replace`: a file I added (`png\myedit.txt`) gone, the older record kept beside the new one, IDENTICAL |
| 11 | Replay into the game folder, inside it, into its parent | PROVEN | | exit 3 `refused: the workspace (...keyed) is the game folder`, `... is inside the game folder`, `the game folder (...) is inside the workspace`; game hash IDENTICAL |
| 12 | Replay twice; replay into the record's own workspace (`replace`); a record from another workspace / outside any workspace | PROVEN | | `ws\wolf1` replayed into itself: two records, tree IDENTICAL to a copy taken before; records replayed from `dmg\` (no workspace) run |
| 13 | A damaged record | FAILED | | truncated JSON, BOM, binary, no `request`: exit 2 `invalid_request: not a ViWo run record: <path> (<why>)`. But a JSON array, `request: null`, no `game_path`, no `mode`, a bad `mode`/`carve`/`mixed_policy`, `options` not an object: exit 1 `viwo: internal: KeyError: 'game_path'` / `ValueError: 'bogus' is not a valid ExtractionMode` + `hint: run viwo diag and attach the bundle to a bug report`: see D3 |
| 14 | A record whose game folder is gone / is a file / is relative | PROVEN | | exit 2 `invalid_request: game folder not found: <path>`; nothing created |
| 15 | A record naming a plugin that no longer exists | PROVEN | | exit 2 `unknown or disabled plugin(s): nosuchplugin` + the enabled list |
| 16 | A record of an auto run replayed where its plugin is now off (`wolfrpg = off`) | FAILED | | exit 0, `Extracted with: generic`, 1 file instead of 6, no warning that it departs from the record (only the progress line `option wolfrpg.*: no plugin 'wolfrpg' is loaded: ignored`): see D4 |
| 17 | A record of a game folder that changed since | FAILED | | `games\zb` (a copy of `zip-basic`): `theme.ogg` appended, `added.txt` new; replay exit 0, `6 collected` vs 5, `differs: ogg/theme.ogg`, `only in B: txt/added.txt`, nothing said: see D4 |
| 18 | A record naming an option of a plugin that does not exist | PROVEN | | replayed; the progress line `option nosuch.*: no plugin 'nosuch' is loaded: ignored` |
| 19 | Non-secret option kept by the record and replayed | FAILED | | `--option doom.raw_lumps=true` kept as `"true"`; but `--option core.decode=off` (doc 3.1) stored as `"<secret>"`, and the replay refuses: exit 1 `needs_key: secret option core.decode is not stored`: see D5 |
| 20 | `--option` given to replay for a key the record does not hold as `<secret>` | FAILED | | `--option doom.raw_lumps=false --option unreal.aes_key=00112233` on a record with `doom.raw_lumps=true`: exit 0, the new record still `raw_lumps: true`, the two values dropped without a word: see D6 |
| 21 | Report: five sections, saved as `.reports/report-<stamp>.md` + `.json` | PROVEN | | `zip-basic` copy: `# ViWo report`, `What came out` (5 files, 1 of 1 archive, `py-zipfile x1`), `What you can change`, `What can be read as code or patched`, `What the run said, and what stopped`; `Saved: ...\ws\zb2\.reports\report-20261203-084031.md`, the `.json` beside it |
| 22 | Report counts against the workspace | PROVEN | | zb2: `5 file(s)`, by type `ogg 1, png 2, txt 1, zip 1` = the 5 files on disk; doom: 13 = 13 files, `2 of 3 archive(s)` = 2 WADs read + `broken.wad` failed |
| 23 | "Can go back" claims tried with `viwo repack` | PROVEN | | zb2 `txt/readme.txt` ("written back into its container by pack.zip"): repack verified, `data.zip` in the copy holds `hello\r\nEDITED-BY-P06\r\n`; doom `png/TITLEPIC.png` ("by pack.wad"): pixel (0,0) changed, repack verified, re-extracted from the copy: pixel read back, whole image equal; pyfrozen `txt/data.txt` ("by pack.pyi"): read back `EDITED-P06` from the re-extracted copy; game folders hash-identical |
| 24 | "One way" claims and their reasons | PROVEN | | pyfrozen: `one way, 3: a decoded view, one way: no Python decompiler is pinned; the disassembly is a read-only view`; repack of an edited `txt/app.dis.txt`: `Skipped : txt/app.dis.txt: decode.pyc is one way: <the same reason>`; kaitai: `json/ 1 one way: a Kaitai parse tree is a read-only structured view` |
| 25 | "What stopped" against the run record | PROVEN | | doom: `game:broken.wad: failed: WAD directory lies outside the file` = the record's `checks.warnings`; ue1 (Unreal, fake tools) see row 29 |
| 26 | Targets section | PROVEN | PROVEN | pyfrozen: `app-exe (native_binary): app.exe; tool ghidra-headless`; zip-basic/doom/kaitai: `No plugin proposes a target in this game` |
| 27 | Real game (`Test-games\freedoom`): record, replay, report | PROVEN | PROVEN | extract 4,100 files from 6,679 scanned, 18.8 s; replay into `fd1r`: IDENTICAL (4,108 entries; with metadata only the record name and the marker differ); report 1.1 s (its `6,679 file(s) can go back` for 4,100 files: D8); freedoom hash IDENTICAL after every run (10 files) |
| 28 | "Can go back" on the real game | PROVEN | | `png/AQF001.png` (in both WADs, one deduplicated file) edited; `repack --plan`: `freedoom1.wad -> pack.wad` and `freedoom2.wad -> pack.wad`; repack verified; `unpack` of the copy's `freedoom2.wad`: `flats\AQF001.png` pixel (0,0) = the edited `(103, 83, 63, 255)` |
| 29 | Stops: a wrong key, a failed exporter, a broken archive | PROVEN | PROVEN | `wolf1w`: `Archives were discovered but none extracted successfully.` + the `needs_key` line; `ue1`: `export.unreal: failed: ... no engine version found (option engine)` (listed twice, see D10); doom: the broken WAD |
| 30 | The game folder gone | PROVEN | PROVEN | `games\zb2` removed: `Game: ... (not there any more)`, `0 file(s) can go back ...; 5 are one way`, each `one way: the game folder is not there: a patched copy is made from it`, targets `The game folder is not there any more`; replay: exit 2 `game folder not found` |
| 31 | No extraction / missing folder / not a workspace / the game folder | PROVEN | FAILED (wording) | CLI: an empty folder, `games\dirty`, the freedoom folder: exit 1 `not_found: no extraction run record: extract into this workspace first`; a missing folder: `not_found: workspace not found: <path>`; `--json`: the envelope. GUI: the empty folder `NO REPORT // NOT FOUND` with the same message; `games\dirty` and the freedoom folder `NO REPORT // REFUSED: <folder> is not a ViWo workspace: nothing in it is moved or deleted`: see D9. Nothing written into any of them (freedoom hash IDENTICAL, `games\dirty` listing unchanged) |
| 32 | An extraction of an empty game | PROVEN | PROVEN | `0 file(s) in the workspace; 0 of 0 archive(s)`, `What the run said`: `No files were scanned from source roots.`, `No files were copied into the output folder.` |
| 33 | `--no-save` writes nothing; saved writes only `.reports/` | PROVEN | N/A (no such control) | sha256 of every workspace file around `--no-save` (4,105 and 18 files): unchanged; a saved report: the only files newer than the call in the scratch and the worktree are `ws\zb1\.reports\report-<stamp>.md` and `.json` |
| 34 | `--json` against the text and the saved files | PROVEN | | one JSON document on stdout, stderr empty; `report_text.text(data)` == the text output; the saved `.json` == the `--json` data; the saved `.md` == the text without `Saved:`; `found.files` and `byType` == the files on disk per folder (freedoom 4,100, doom 13) |
| 35 | Report while an extraction holds the workspace | PROVEN | | saving: exit 1 `busy: workspace ... is locked by another ViWo process` + the lock path; `--no-save` reads meanwhile (the old record) |
| 36 | GUI: extraction with the key in ENGINE OPTIONS, the run record, then REPORT | | PROVEN | field `type=password`, label `ARCHIVE KEY SECRET · NEVER STORED`; result shows `RUN RECORD ...\runs\20261203-084836-0002.json`; record `decryption_key: "<secret>"`; `wolfpass` in no file of the scratch (13,194 files, Edge profile and server log included) and not in `/api/jobs`, `/api/jobs/<id>`, its events, `/api/logs`; REPORT panel with the five sections and OPEN FOLDER (not clicked: it opens the desktop file manager) |
| 37 | GUI report == CLI report | | PROVEN | 10 workspaces (gwolf, fd1, doom1, pyf, kai, ue1, wolf1w, zb2, empty1, dirty1): the REPORT panel's text == `viwo report --no-save` == the `.md` the GUI saved |
| 38 | A GUI run's record replayed by the CLI | PROVEN | | `viwo replay <GUI record> --option wolfrpg.decryption_key=...`: IDENTICAL to the GUI workspace and to the CLI's `ws\wolf1` |
| 40 | Report after a cleanup (`sanitize --apply`) | FAILED | | 5 of 8 files to `.trash/`, 1 renamed: the report still says `8 file(s) in the workspace`, `By type: db 1, import 1, jpg 2, png 3, txt 1`, and lists `.trash/: 5 back` as a type folder that "can go back": see D7. After `--undo` the report is right again |
| 41 | Report after WORKSPACE > TRASH | | FAILED | `png` trashed (toast `Moved png to trash as png (2 files)`, stats `KEPT FILES 3`, `IN TRASH 2`); REPORT on the same page: `5 file(s) in the workspace`, `png/: 2 back`: see D7; after RESTORE: right again |
| 42 | Cancelled run: no record; report afterwards | PROVEN (no record) | FAILED (report) | GUI EXTRACT freedoom into `fd1r` with REPLACE, CANCEL JOB after 6 s: ended 2.1 s later, `EXTRACTION // CANCELLED`, runs folder unchanged (2 records, no new one); the workspace holds 0 files; REPORT (GUI and CLI alike): `4,100 file(s) in the workspace`, `6,679 file(s) can go back`, `Nothing: the run gave no warning`: see D11. `repack --plan` on it knows: `Skipped: 6679 extracted file(s) were moved, renamed or trashed`. `viwo replay` of the older record with `replace` restored it: IDENTICAL to `fd1` |
| 43 | Failed run: no record | PROVEN | | replay `--on-existing replace` while a workspace file is held open: exit 1, no new record; but see D13 (outside this feature) |
| 44 | Effective ini values in the record, replay under another ini | FAILED | | `homeo` ini with `[options.doom] raw_lumps = true`: 20 files; the record holds `"options.doom.raw_lumps": "ini"` and not the value; replay under `home`: 13 files (`only in A: lmp/POSSA1.lmp ...`), nothing said: see D2, D4 |
| 45 | Tool versions when tools sit in the ini's own `third_party\` | PROVEN | | `homev` with `third_party\unrar` copied in: `unrar 7.30 beta 2`; the 42 others (`[tools]` lines, pip packages) still `""`: see D1 |
| 46 | Non-ASCII and spaces (`games\Spiel mit Ümläut 日本`, `ws\Wörk späce ✓`, `ws\Rëplay 日本`) | PROVEN | PROVEN | extract, replay (IDENTICAL), report saved under `.reports\`; GUI SWITCH + REPORT == CLI text |
| 47 | Mixed mode, extension filter, `--carve all` kept and replayed | PROVEN | | record `mode mixed`, `plugins [qt, chromium, dotnet, java]`, `selected_exts`, `carve all`; replay IDENTICAL (11 entries) |
| 48 | `--json` replay and the arm prefix (`viwo static replay`, `viwo static report`) | PROVEN | | envelope `ok: true`, `data` = the result with `checks.warnings`; same for report |
| 49 | A record from an older ViWo, no `finished`, a damaged record beside it | PROVEN WITH DEFECT | | `Extracted: time not recorded, by ViWo 1.40.0 (this is 1.46.5)`; the damaged newer record is passed over in silence: see D14 |
| 50 | Wrong keys through external tools: no leak | PROVEN | | Godot `cd`x32: `needs_key: pck is encrypted`; Unreal `0x`+`ef`x32; neither in any of 13,745 files of the scratch |
| 51 | Reports in the same second | FAILED (blemish) | | three `POST /api/report` one after the other: all three answer `report-20261203-085453.md`, one file pair remains: see D12. Two at once: the second `busy` |
| 39 | Replay in the GUI | N/A | N/A (no control) | no replay route in `viwo/api/` and no control in `viwo/web/js` (the only "replay" there is the runbook workflow, doc 19.3) |

## Defects
Most severe first.

**D11. The report describes the previous run after a cancelled (or failed) replace, though the
workspace is empty.** Where: `viwo/core/report.py:27-36` (`newest_run`), `:147-153` (`found` from
the record), `_editable` reading the provenance that `replace` keeps
(`core/workspace.py:105-111` keeps `.extraction_metadata/`). Steps: GUI EXTRACT freedoom into a
used workspace, answer REPLACE, CANCEL JOB after 6 s; WORKSPACE > REPORT (or `viwo report`).
Expected (doc 6.8: "files in the workspace", "what can go back"; owner's never-silent rule): the
counts of the workspace as it is, or a word that the newest run did not finish. Got: `4,100
file(s) in the workspace`, `6,679 file(s) can go back`, `Nothing: the run gave no warning` over
a workspace with 0 files (`repack --plan` on the same workspace does see it: `6679 extracted
file(s) were moved, renamed or trashed`). Same after a failed replace (`zb1r`: 6 claimed, 4
there). Unfit: the one page meant to say "what happened" says the opposite.

**D7. The report counts files that cleanup or the trash removed, and shows `.trash/` as a type
that can go back.** Where: `core/report.py:147-153` (`found.files`/`byType` from the record),
`:90-101` (`_editable` groups provenance by the first path part, so `.trash/...` becomes a group;
a WORKSPACE > TRASH leaves the provenance at `png/...`). Steps: (a) extract `games\dirty`,
`viwo sanitize W --apply` (5 to trash, 1 rename), `viwo report W`; (b) GUI WORKSPACE > TRASH on
`png`, then REPORT. Expected (doc 6.8 "files in the workspace", "per type folder"): the files
there now. Got: (a) `8 file(s) in the workspace`, `By type: db 1, import 1, jpg 2, png 3, txt 1`,
`` `.trash/`: 5 back ``; (b) the stats above say `KEPT FILES 3`, `IN TRASH 2`, the report under
them `5 file(s) in the workspace`, `png/: 2 back`. Serious: extract, clean, report is the normal
order.

**D4. Replay never says when it departs from the record.** Where: `viwo/cli_extra.py:38-68`,
`cli.py:126-133`: the record's plugins, tools, bindings and result are not compared with the
replay; the record holds no snapshot of the game folder. Steps: (a) replay a `wolfrpg` record
with `wolfrpg = off` in the ini; (b) change a file of the game and add one, replay; (c) replay
a record made under an ini with `[options.doom] raw_lumps = true` under another ini. Expected
(doc 12.3 "with the same tools it gives the same workspace"; never silent): a word when the
tools, the plugins or the game differ from the record. Got: exit 0 and no warning in all three:
(a) `generic`, 1 file instead of 6; (b) `differs: ogg/theme.ogg`, `only in B: txt/added.txt`;
(c) 13 files instead of 20. Serious for a feature whose point is reproducibility.

**D2. The run record has no effective ini values.** Where: `core/records.py:46`
(`ini_values = dict(config.sources)`), `core/wiring/ini.py:41, 209-220` (`sources` maps
`section.key` to `default|base|ini|cli`). Expected (doc 12.3 "the effective ini"; doc 9.1 "the
effective configuration, with the source of every value"): the values with their sources. Got:
63 entries like `"options.doom.raw_lumps": "ini"`, no value; the ini file itself may have
changed since. Blocks checking a replay against its record (see D4c).

**D1. The run record has no tool versions.** Where: `core/records.py:40`,
`core/thirdparty.py:130-138` (`installed_version` answers only for a tool under
`<ini folder>/third_party/`; Python packages and `[tools]` paths get `""`). Expected (doc 12.3
"each tool's version"; `records.py` docstring "same record + same tools is checkable from the
record alone"): a version per tool. Got: 43 tools, every `version` empty with `[tools]` lines;
with `unrar` in the ini's own `third_party\`: that one `7.30 beta 2`, the pip packages (UnityPy,
Pillow, py7zr...) still empty in every setup. Moderate.

**D5. `core.*` options are stored as `<secret>` and replay refuses them.** Where:
`core/records.py:17-19` (`rt.plugins.get("core")` is None, so every `core` key counts as
secret), `cli_extra.py:49-55`. Steps: `viwo extract G --workspace W --option core.decode=off`;
`viwo replay <record> --workspace W2`. Expected (doc 2.1: only secret options are masked; doc 3.1
documents `core.decode`, `core.decode_video`): `"decode": "off"` in the record, replayed as is.
Got: `"core": {"decode": "<secret>"}`; replay exit 1 `needs_key: secret option core.decode is not
stored`. Moderate (the record loses a setting; replay asks for a "key" that is none).

**D3. A damaged record answers `internal` with "attach a bug report".** Where:
`cli_extra.py:42-45`: only `json.loads(...)["request"]` is inside the `try`; the fields are read
outside it. Steps: replay a record that is a JSON array, has `request: null`, lacks `game_path`
or `mode`, has `mode`/`carve`/`mixed_policy` `bogus`, or `options` not an object. Expected (doc
12.3b: `internal` is a programming error; a bad input is `invalid_request`, exit 2, as for a
truncated file): `invalid_request: not a ViWo run record: <path> (<field>)`. Got: exit 1
`viwo: internal: KeyError: 'game_path'` / `ValueError: 'bogus' is not a valid ExtractionMode` /
`TypeError: list indices must be integers...` + `hint: run viwo diag and attach the bundle to a
bug report`. Blemish (names the field, but as a crash). Also `selected_exts: ".png"` (a string)
is taken as the set of its characters: 0 files collected.

**D6. `--option` on replay for anything but a stored `<secret>` is dropped without a word.**
Where: `cli_extra.py:46-56`. Steps: a record with `doom.raw_lumps=true`; `viwo replay ...
--option doom.raw_lumps=false --option unreal.aes_key=00112233`. Expected (never silent; the
help says `--option: secret: plugin.key=value`): said as ignored, or applied. Got: exit 0, the
new record `raw_lumps: true`, nothing said. Blemish.

**D8. "Can go back" counts places in the game, but is worded as files.** Where:
`core/report_text.py:30-33`, `core/report.py:93-97` (one count per provenance entry). Steps:
`viwo report` on freedoom. Got: `4,100 file(s) in the workspace` and `6,679 file(s) can go back`;
`png/: 5,532 back` for 3,095 files (2,579 files deduplicated from both WADs, each written back
into both: `repack --plan` says `Edits: 2 file(s)` for one edited file). Blemish: true as
members, confusing as files.

**D9. GUI REPORT on a folder ViWo did not make is refused with the move/delete rule.** Where:
`api/handlers_report.py:17` (`app.locked` refuses a foreign folder). Steps: SWITCH to
`games\dirty` (or the freedoom folder), REPORT. Got: `NO REPORT // REFUSED: <folder> is not a
ViWo workspace: nothing in it is moved or deleted` + NEXT `... or switch the feature on`. The CLI
on the same folder: `not_found: no extraction run record: extract into this workspace first`.
Expected: the CLI's answer (CLI and GUI agree). Blemish.

**D10. The same stop is listed twice.** Where: `core/report.py:117-129` (`checks.warnings` and
then `plugin <id>: <error>`, the same text). Got on `ue1`: `export.unreal: failed: ...` and
`plugin unreal: export.unreal: failed: ...`. Blemish.

**D12. Reports in the same second overwrite each other.** Where: `core/report.py:164` (stamp to
the second). Three `POST /api/report` in a row: all three answer `report-20261203-085453.md`; one
pair remains. Blemish.

**D14. A damaged newest record is passed over in silence.** Where: `core/report.py:31`. A
record `{` beside the real one: the report describes the older one and says nothing of it.
Blemish.

**D13 (found here, belongs to extraction / doc 4.3).** `--on-existing replace` while a file of
the workspace is held open by another program: exit 1 `viwo: internal: PermissionError: [WinError
32] ... png\title.png` + `attach a bug report`, and the workspace is left half cleared (2 of 6
files gone, the old record and provenance kept). Where: `core/workspace.py:105-111`. Expected: a
named cause and next step (close the program holding it), nothing removed before it is known that
all can be. Moderate.

## Not provable on this machine
- Write-back of a real encrypted Godot PCK named "can go back" by the report: the fixture's
  `encrypted\data.pck` is a stand-in for the fake tools; the pinned GodotPckTool fails on it
  (`basic_ios::clear: iostream error`). Needs a real Godot game with an encrypted PCK and its key.
- Ctrl+C on a CLI extraction/replay (exit 130, no record): the harness cannot deliver a console
  Ctrl+C to the child alone; the cancel was proven through the GUI's CANCEL JOB (same job code).
- Replay in the GUI: no such surface.

## How it was run
- Worktree `viwo-a1` at `v1.46.5` (`git describe --tags`), interpreter
  `Vidya Wormhole\.venv\Scripts\python.exe` (3.10).
- Fixtures: `python sqc\fixtures\build_fixtures.py --out <scratch>\p06\sqc --tools-from "<main checkout>"`.
- Homes: `<scratch>\p06\home\startup.ini` (worktree `startup.ini`, `auto_install = off`, port
  8291, `[tools]` = the pinned tools of the main checkout) and `<scratch>\p06\homeg\startup.ini`
  (the same with the fake gdre/godotpcktool/repak/retoc of the fixtures).
- Scripts in `<scratch>\p06\scripts\`: `v.py` (runs `python -m viwo --ini <home> ...`, keeps exit
  code, stdout, stderr), `tree.py` (sha256 of every file of a tree, metadata dot-folders aside
  unless `--all`; diff of two trees), `rec.py` (record summary), `recdiff.py` (two records, leaf
  by leaf), `sgrep.py` (byte search, utf-8 and utf-16, any case, binary files included),
  `damage.py` + `replay_all.py` (18 damaged/odd record variants, each replayed), `jsoncheck.py`
  (`--json --no-save` vs text vs saved files vs disk; hashes around `--no-save`), `guicmp.py`
  (GUI text vs `report --no-save` vs the saved `.md`), `editpng.py` (one pixel changed),
  `oldrec.py`.
- Typical commands: `viwo --ini <home> extract <game> --workspace <W> [--option wolfrpg.decryption_key=wolfpass]`;
  `viwo --ini <home> replay <W>\.extraction_metadata\runs\<id>.json --workspace <W2> [--on-existing new|replace|cancel] [--option ...]`;
  `viwo --ini <home> [--json] report <W> [--no-save]`; `viwo repack <W> --out <copy>` and
  `unpack`/`extract` of the copy to read an edit back; `viwo sanitize <W> --apply` / `--undo`.
- Keys: Wolf RPG `wolfpass` (first-party decoder), Godot `ab`x32 (fake gdre), Unreal key of
  `sqc\unreal\unreal-key.txt` (fake repak); wrong keys `zzWRONGzz`, `cd`x32, `0x`+`ef`x32.
- GUI: `viwo --ini <home> serve --no-browser --port 8291`; Edge 158 `--headless=new
  --remote-debugging-port=9351 --user-data-dir=<scratch>\p06\edge`; scripts in `<scratch>\p06\ui\`
  on the brief's `cdp.mjs`: `gui.mjs` (SWITCH through the top bar's workspace chip and its dialog,
  EXTRACT with DETECT ENGINE, the ENGINE OPTIONS field and RUN EXTRACTION, the decision dialog,
  WORKSPACE > REPORT), `s1.mjs` (keyed extraction + REPORT + JOBS), `s2.mjs` (SWITCH + REPORT over a
  list), `s3.mjs` (TRASH / RESTORE + REPORT), `s4.mjs` (REPLACE + CANCEL JOB + REPORT), `apis.mjs`
  (routes fetched from the page, for the secret check only), `twice.mjs` (`POST /api/report` x3,
  an API check, not a GUI proof).
- At the end: server and Edge stopped (no process with `p06`, ports 8291/9351 free); `<scratch>\p06`
  checked for links (none) and deleted.
- Tools: the main checkout's pinned set through `[tools]` (gdre, godotpcktool, repak, retoc,
  sevenzip, unrar 7.30 beta 2, ...), fixture fakes for Godot/Unreal; Node and Edge 158.
