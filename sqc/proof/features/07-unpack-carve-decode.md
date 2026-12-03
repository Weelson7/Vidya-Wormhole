# Unpack, carve, decode (the generic extraction arms): proof at v1.46.7 (2026-12-03)
Scope: `viwo unpack ARCHIVE --out DIR` (auto, `--slot`, `--backend`, `--json`), the core unarchive
slots and their main/spare failover (doc 8.2, 8.4: `unarchive.zip` py-zipfile/sevenzip-cli,
`unarchive.tar` py-tarfile/sevenzip-cli, `unarchive.7z` sevenzip-cli/py7zr, `unarchive.rar`
unrar-cli/sevenzip-cli, `unarchive.unitypackage`), the UNPACK stage of `viwo extract` (nesting,
names, damaged/encrypted archives, bombs), CARVE (`carve.signatures`, `--carve`), DECODE (the core
`decode.*` slots: `decode.image`, `decode.audio`, `decode.video`; `core.decode`,
`core.decode_video`), and the EXTRACT view's carve control, progress rail and counters, RESULT and
WORKSPACE groups. There is no UNPACK view and no `/api/unpack` (docs/ui.md, `viwo/api`): `viwo
unpack` is CLI only. Out of scope: per-engine unarchivers and plugin decoders (proofs 04 and 05;
the Doom WAD is used once as a real container), the guard (proofs 01/03), repack. Everything below
was run, not read, unless marked "read".

## Verdict
PROVEN WITH DEFECTS. CLI: every core format the slot table lists unpacks byte-right (zip in five
methods, tar in eight spellings, 7z in four, RAR4, unitypackage, nested to depth 10), failover and
supplement say what they did, hostile names in zip/tar are altered and recorded, the carver returns
byte-identical files with no false positive in 300 MiB of noise, and DDS/ADX/PCM decode right; but
one member that is both a file and a folder fails the whole archive (D1), names through 7-Zip are
lost or planted without a word (D2, D3), a damaged archive gives nothing at all (D7), and several
skips are silent (D4, D11, D14, D15). GUI: the EXTRACT view runs the same unpack/carve/decode and
gives a byte-identical workspace (provenance included), CANCEL JOB stops a carve in 0.9 s; it has
no control for `core.decode` / `core.decode_video` (D16) and its live counters end wrong (D18).

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Zip: deflate, stored, bzip2, lzma (Python zipfile) and Deflate64 (7-Zip) | PROVEN | PROVEN (40) | each `OK ...: 6 file(s)`; all 6 sha256 = the source manifest (`img/pic.png fd57fa42c471`, `日本語/éàü.txt d6bdb533c503`...), same set as `7z x`; Deflate64: `py-zipfile failed: That compression method is not supported; used sevenzip-cli`, 6 right files, `byBackend {"sevenzip-cli": 1}` |
| 2 | Tar and its compressions: `.tar .tar.gz .tgz .tar.bz2 .tbz2 .tbz .tar.xz .txz` (Python tarfile) | PROVEN | PROVEN (40) | 8/8 `OK ... 6 file(s) via py-tarfile`, hashes = manifest (7-Zip itself stops at the inner `.tar`) |
| 3 | 7z: LZMA2, PPMd, BCJ2, a multi-volume set (`multi.7z.001`..`.004`, 7-Zip) | PROVEN | PROVEN (40) | 4/4 `OK ... 6 file(s) via sevenzip-cli`, hashes = manifest; the `.001` is found by its magic |
| 4 | RAR (fixture `pack.rar`, RAR4 stored; no RAR writer on this machine) | PROVEN | PROVEN (40) | `OK pack.rar: 1 file(s) via unrar-cli`, same bytes as `7z x` |
| 5 | `.unitypackage` (tar.gz of `<guid>/asset`, `<guid>/pathname`) | PROVEN | N/A | `[UNITY:UNPACK] OK fmt.unitypackage: 4 file(s) via py-tarfile` (GUID layout kept as stored) |
| 6 | Formats no core slot lists: `.cab` (makecab), `.wim`, single `.gz`/`.bz2`/`.xz` (7-Zip), a tar named `.dat` | PROVEN as designed (N1) | PROVEN (40: `cab`, `gz`, `xz` collected as files) | each exit 1 `failed: not a known archive`, hint empty; `--slot unarchive.7z` unpacks them right (cab 1, wim 6, gz 1, tar 6 files), `--slot unarchive.tar` the `.dat` tar; a zip named `.dat` is found by its magic |
| 7 | `--slot` / `--backend`: `--slot unarchive.zip --backend spare` (7-Zip), `--slot unarchive.7z --backend spare` (py7zr), `--slot unarchive.tar --backend main` | PROVEN | N/A | 6 right files each, `byBackend` names the backend, `"slot"` in the JSON |
| 8 | Refusals: `--slot unarchive.nosuch`, `--backend nosuch`, `--slot unarchive.zip --backend unrar-cli`, `--slot unarchive.7z --backend py7zr` on a zip | PROVEN | N/A | exit 2 `unknown slot unarchive.nosuch` (hint `see viwo slots`); exit 2 `nosuch is bound to no slot`; exit 1 with unrar's `is not RAR archive`; exit 1 `not a 7z file` |
| 9 | `--backend spare` / `main` without `--slot` | FAILED (D6) | N/A | exit 2 `spare is bound to no slot` |
| 10 | `--slot` of another family (`--slot decode.image`) | FAILED (D5) | N/A | exit 1 `internal: AttributeError: 'FfmpegImage' object has no attribute 'extract'`, hint `run viwo diag` |
| 11 | Hostile names in zip and tar (py-zipfile / py-tarfile): `../`, `a/../../`, `/abs`, `C:/`, `C:x`, `//server/share`, CON/aux/com1/nul, case twins, duplicates, trailing dot/space, `? * \| :`, `.viwo-names.json`, `.viwo-workspace`, a 255-char name, a 370-char path, CJK, emoji, backslash | PROVEN | PROVEN (40) | `16 member name(s) Windows cannot write altered (originals recorded for the round trip)`, `4 entr(ies) whose name leads out of the folder skipped`, 25 files; record maps `_CON: CON`, `case__1.txt: case.txt`, `.viwo-names__1.json: .viwo-names.json`...; nothing written outside the out folder (searched `C:\`, scratch, worktree: no `trav.txt`, `abs.txt`, `drive.txt`, `unc.txt`; `git status` shows this file only) |
| 12 | Tar links and devices (fixture `evil.tar`: symlink and hardlink out) | PROVEN | N/A | `2 link or device member(s) skipped`, `1 entr(ies) whose name leads out of the folder skipped` |
| 13 | A member that is both a file and a folder (`x` + `x/y.txt`; `Data` + `data/y.txt`) | FAILED (D1) | FAILED (D1) | zip, tar and 7z each fail whole: 0 of 3 files, `[WinError 183] Cannot create a file when that file already exists` after the spare's `Cannot open output file`; 7-Zip alone writes 2 of 3. GUI: `FAILED conflict.zip`, ARCHIVES 13/16 |
| 14 | Names through 7-Zip (7z main; zip/tar spare): case twins, duplicates, `../ok.txt` beside `ok.txt`, escapes | FAILED (D2) | FAILED (D2) | `case.7z` (Case.txt, case.txt, ok.txt): `OK case.7z: 2 file(s)`, no note (GUI the same); `travcollide.7z`: `OK ...: 1 file(s)` of 2, no note; `trav.7z`: `../trav.txt` -> `trav.txt`, `/abs.txt` -> `abs.txt`, `a/../../u.txt` -> `a/u.txt`, renamed by 7-Zip without a note or a names record; nothing escaped |
| 15 | A member named `.viwo-names.json` through 7-Zip | FAILED (D3) | not run | `names2.7z`: the member lands as the unpack folder's record; `planted.7z` (img.png + a record mapping it to `../../../planted/evil.png`): `viwo extract` writes provenance `"member": "../../../planted/evil.png"` for `png/img.png`, and the member itself is not collected |
| 16 | Notes of a forced backend (`--slot unarchive.zip --backend main` on `names2.zip`) | FAILED (D4) | N/A | 25 files, 4 escapes skipped and 16 renamed, but `"failures": []` and no stderr line (auto mode says both) |
| 17 | Encrypted archives without a password: AES-256 zip, ZipCrypto zip, 7z data-encrypted, 7z header-encrypted (7-Zip), fixture `locked.zip`/`locked.7z` | PROVEN (said) | PROVEN (40) | each exit 1, `needs_key: ERROR: Wrong password : ...` / `Cannot open encrypted archive. Wrong password?` after the main's `is encrypted, password required`; 0 files, no prompt, no hang; GUI WARNINGS `game:data/enc_aes.zip: needs_key: ...` |
| 18 | Encrypted archives with the password | NOT PROVABLE (N2) | N/A | no option takes an archive password (`-p` / `-p-` by design, doc 7); `--option core.password=PASS` ignored without a word (proof 03 D4) |
| 19 | Damaged: truncated zip, zip without its end record, a bad CRC in one member, truncated `.tar.gz` and `.tar`, truncated and bit-flipped 7z, empty `.zip`/`.7z`, text named `.zip` | said: PROVEN; salvage: FAILED (D7) | PROVEN (40: `FAILED bad_crc.zip`) | each exit 1, both backends named (`ERROR: CRC Failed : bin\data.bin (after py-zipfile failed: Bad CRC-32 for file 'bin/data.bin')`), no partial file left; but 0 files where 7-Zip alone recovers 6/6 (`bad_crc.zip`, `bad_noend.zip`, `bad_flip.7z`) and 4/6 (`bad_trunc.zip`) |
| 20 | Zip bomb (fixture, 1 GiB member) | PROVEN | N/A | 4.5 s, peak private 28 MiB (process tree), `zeros.bin` 1,073,741,824 bytes |
| 21 | Huge ratio: `ratio.zip` 2.0 MB -> 8 x 256 MiB | PROVEN (N3) | N/A | 8.0 s, peak private 31 MiB, 2,147,483,648 bytes written, nothing said about the ratio |
| 22 | Declared size lie (`lie.zip`: headers 10 bytes, stream 100 MiB) | PROVEN | N/A | exit 1 `ERROR: Data Error : lie.bin (after py-zipfile failed: Bad CRC-32 for file 'lie.bin')`, nothing written |
| 23 | Nested: zip > tar.gz > 7z > zip; 13 zip levels | PROVEN | PROVEN (40) | 4 archives, the PNG at `nest_zip_tgz_7z_zip.zip!outer.tar.gz!mid.7z!inner.zip/inner/pic.png` (sha = manifest); 11 levels, `FAILED  : ...!lvl10.zip: nesting deeper than 10`, `lvl10.zip` kept |
| 24 | `--out` and paths: not empty, a file, missing archive, a folder as archive, non-ASCII + spaces (`Jeu Été 画像 (copie)\données 画像.zip` -> `sortie Été 画像`), same out twice, out beside the archive, relative out | PROVEN except a file (D8) | N/A | exit 3 `refused: ...\notempty is not empty` (user file untouched); exit 2 `archive not found: ...`; non-ASCII: 6 right files; out is a file: exit 1 `internal: NotADirectoryError: [WinError 267]` |
| 25 | Two `viwo unpack` into the same new `--out` at once | FAILED (D19) | N/A | both exit with `Unpacked ...`; the folder holds `ratio.zip\` and `fmt_lzma2.7z\` |
| 26 | Failover: main missing (unrar -> 7-Zip promoted), boot overrides `--slot unarchive.zip=sevenzip-cli,py-zipfile` and `=none,sevenzip-cli` | PROVEN | N/A | `viwo slots`: `unarchive.rar sevenzip-cli (promoted)`; `OK pack.rar: 1 file(s) via sevenzip-cli`; overrides `via sevenzip-cli` |
| 27 | Bad boot override (`--slot unarchive.zip=nosuch` / `=ffmpeg-image`) | PROVEN in `viwo slots` only | N/A | `warning: [slots] unarchive.zip: unknown backend 'nosuch'; default main 'py-zipfile' used` (and the default spare is gone: `py-zipfile -`); `viwo unpack` with it runs via py-zipfile and says nothing |
| 28 | `[slot_policy] unarchive.zip = supplement` | PROVEN | N/A | plain zip: nothing added, nothing said; `names2.zip`: `supplement sevenzip-cli added 3 file(s) py-zipfile did not write` (7-Zip's in-folder rewrites `abs.txt`, `a/trav2.txt`, `server/share/unc.txt`), 28 files; the text summary labels each note `FAILED  :` (D9) |
| 29 | Ctrl+C during `viwo unpack` (ratio bomb; real CTRL_C_EVENT in a hidden console) | PROVEN | N/A | exit 130 0.20 s after the event, `viwo: cancelled: stopped by Ctrl+C`; out folder not created; its temp folder removed |
| 30 | A `viwo unpack` killed outright (pipeline closed under it) | FAILED (D10) | N/A | `viwo-data\tmp\tmp2w2zmi9r\unpack\archive_00001_...` (6 files) stays; later `viwo unpack` and `viwo extract` runs leave it |
| 31 | Real container: `viwo unpack freedoom2.wad` (read-only Freedoom) | PROVEN | N/A | `OK freedoom2.wad: 3560 file(s) via wad-builtin` = 3560 non-empty lumps of 3610 by an independent read of the WAD directory; 12.8 s, peak private 40 MiB; game folder IDENTICAL (sha256, size, mtime) |
| 32 | CARVE: 23 parts in `assets.bin` (91,586 bytes; Pillow, ffmpeg, Python, 7-Zip, hand-made headers), each between random bytes | PROVEN | PROVEN (41) | 14 byte-identical to what was embedded (sha256): PNG, JPEG, GIF, WebP, WAV, OGG Vorbis, Opus, MP4 (H.264), AVI, MIDI, DDS, zip, 7z, a JPEG holding a JPEG thumbnail (carved whole); the zlib stream -> `.txt`, the gzip stream -> `.png`, both equal to the inflated originals; the stored zip's `inside.png` stays in the zip (unpacked as `png/inside.png`); carved zip/7z unpacked; the carved DDS decoded (16x16) |
| 33 | What is left unknown | PROVEN (N4) | | not carved, as the signature list says: FLAC, MP3, BMP, TTF, KTX; a PNG without IEND, a WAV whose RIFF size passes the end: not carved; no line says a blob gave nothing (`noise.dat`) |
| 34 | Overlap and truncation (`edge.bin`) | PROVEN | | a truncated PNG right before a good PNG, a truncated JPEG right before a good JPEG: the good ones carved byte-identical, the truncated not; a PNG whose tEXt holds a WAV: the PNG whole, no WAV; a 10 MiB zlib stream -> `.txt` (10,485,760 bytes, equal) |
| 35 | A zlib stream inflating past 64 MiB (80 MiB) | FAILED (D11) | | not carved and not said: `Carved 4 file(s) from edge.bin`, no line for it |
| 36 | False positives: 3 MiB and 300 MiB of `os.urandom` (`--carve all`) | PROVEN | | 0 files carved; 300 MiB in 3 s, peak private 30 MiB |
| 37 | A 600 MiB blob (random, a PNG at 100 MiB, a JPEG at 300 MiB, a zip at the end) | PROVEN | PROVEN | `Scanning big.bin (600 MB)`, `carve took 7 s`, `@06400000.png`, `@12c0008d.jpg`, `@2580049a.zip` = the offsets written, sha256 equal; peak private 34 MiB (working set 645 MiB: mapped pages); the line before reads `Carve-scanned files: 1 / 1 (0 embedded file(s) found)` (D12). GUI: CARVED 3, 5 files |
| 38 | Cancel during the carve of the 600 MiB blob | PROVEN WITH DEFECT (D13) | PROVEN | CLI: exit 130, workspace holds its marker only, but 5.56 s after the Ctrl+C (sent 0.8 s into a 7 s scan). GUI CANCEL JOB at 1.1 s: stopped 0.9 s later, `Cancellation requested.`, `Extraction cancelled.`, RESULT `CANCELLED`, rail `verify (stopped here)`, workspace holds `.viwo-workspace` and the metadata only |
| 39 | `decode.image` (ffmpeg-image, spare pillow-image): DXT1, DXT5, mipmapped DXT1, BC4 (ATI1), BC7 (DX10 mode 6), B8G8R8A8, a cubemap; DDS written by hand | PROVEN (N5, N6) | PROVEN (42) | sizes right (64x32, 64x32, 64x64 = level 0, 32x32, 32x16, 32x16, 16x16); BC4, BC7 (`ffmpeg does not read BC7 DDS; used pillow-image`), RGBA8: 0 wrong pixels; DXT1/DXT5: colour within 1 of the exact 565 expansion (ffmpeg truncates; max diff to Pillow's decode 1), alpha exact; cubemap: face 0 only, not said |
| 40 | GUI EXTRACT on the mixed game (`Mix Été 画像`: 12 archives incl. deflate64, rar, 7z, conflict, bad CRC, AES, case twins, cab, nested, names2; the blob; 5 media files) | N/A | PROVEN | DETECT `Generic AUTO PICK 40%`; rail `prepare..report`, `export skipped`; RESULT `6 WARNINGS`, COPIED 79, SCANNED 93, ARCHIVES 13/16, CARVED 16, 24 ext chips; WARNINGS = the CLI's 6; backend table py-tarfile 2, py-zipfile 5, sevenzip-cli 5, unrar-cli 1; WORKSPACE `TYPES 24`, `KEPT FILES 79`; vs the CLI workspace: 80 files each, 0 differing but the marker, `provenance.jsonl` byte-identical (`fc /b`); game folder IDENTICAL; no console error |
| 41 | GUI carve control UNKNOWN / ALL / OFF on the blob game | N/A | PROVEN | notes `in files nothing else recognizes` / `in every file, executables included` / `nowhere (off)`; ALL: CARVED 16, 22 files; OFF: rail `carve skipped`, 2 files |
| 42 | GUI decode on the decode set | N/A | PROVEN | 25 files, byte-identical to the CLI run (marker aside); WARNINGS = the CLI's (`2 file(s) could not be decoded by decode.audio`, `... decode.image`); log lines of each fallback |
| 43 | `audio` (vgmstream, spare ffmpeg-decode): CRI ADX (ffmpeg `adpcm_adx`, 1.5 s), a PCM RIFF named `.wem` (1.0 s) | PROVEN | PROVEN (42) | `wav/voice.wav` 1.501 s 44100 Hz, `wav/pcm.wav` 1.000 s 22050 Hz; with vgmstream missing (`decode.audio ffmpeg-decode (promoted)`): `voice.adx.wav`, `pcm.wem.wav` |
| 44 | Files a decoder cannot read: truncated DDS, random `.dds`, random `.wem`, `FSB5`+random `.fsb`, an empty `.dds`; `core.decode_video=on` with a random `.bik` | PROVEN (said, kept) | PROVEN (42; video by API, D16) | `1 empty file(s) not decoded, e.g. dds/tex_empty.dds`; `2 file(s) could not be decoded by decode.image: e.g. ...`, `... decode.audio ...`, `1 file(s) could not be decoded by decode.video: e.g. bik/movie.bik: ...Invalid data...`; in `--json` `warnings` and `WARNING :`; originals kept. Tool text is cut mid-word (`essed Buffer is too small`), a failed spare still reads `...; used ffmpeg-decode` (D20) |
| 45 | `core.decode=off` / `=false` | PROVEN (D15: not said) | NOT PROVABLE in the view (D16); API: PROVEN | 15 files, no png/wav group, no line says decoding was off; `/api/extract` with `pluginOptions.core.decode=false`: 15 files, with `decode_video=true`: the `.bik` warning |
| 46 | A decode slot with no backend (`--slot decode.audio=vgmstream-cli,none`, vgmstream missing) | FAILED (D14) | | 4 audio files left undecoded, not one line |
| 47 | `.bik` with video decoding off (default) | PROVEN (D15: not said) | PROVEN (same) | `bik/movie.bik` collected, not decoded, nothing said |
| 48 | GUI live counters at the end of a run with decode | N/A | FAILED (D18) | blob game, ALL: `1 FILES SCANNED` (RESULT says 21), `0 FILES DECODED` (1 decoded); screenshot `extract-result.png` |
| 49 | Game folders unchanged | PROVEN | PROVEN | `Mix Été 画像` and Freedoom: sha256, size, mtime, folders, root mtime IDENTICAL after the CLI and GUI runs |

## Defects
**D1 (severe: one member loses the whole archive).** Where: `viwo/contracts/workspace.py:136`
(`Names.place` makes the member's folder; a file of that name is already there: `FileExistsError`),
caught as damage in `viwo/backends/archives.py:55,77` -> FAILED; the 7-Zip spare (`archives.py:108`)
fails on the same member, so `failover.py` returns FAILED and `unpack.py:107` deletes everything.
Steps: an archive with members `x`, `x/y.txt`, `ok.txt` (or `Data`, `data/y.txt` on Windows, where
case decides nothing), `viwo unpack` or `viwo extract`. Expected (doc 8.2 "An unpacker counts every
entry it skips by reason ... and returns the counts as notes"; memory "Windows names: altered and
recorded, never skipped"): `ok.txt` out, the clashing member altered or counted. Got: exit 1 / FAILED,
0 of 3 files, through zip, tar and 7z alike; 7-Zip alone writes 2. Unfit for archives made on Linux
(a file `Data` beside a folder `data`).

**D2 (medium: silent loss).** Where: `viwo/backends/archives.py:108` (`7z x -y`: overwrite all) and
`:116` (`unrar -o+`); `_done` only counts what is on disk. Steps: a 7z with `Case.txt` and `case.txt`,
or `../ok.txt` and `ok.txt` (escape rewritten by 7-Zip onto a real name); also any zip/tar that falls
over to 7-Zip. Expected (doc 8.2 never silent; doc 2.5 names; the zip path keeps `case__1.txt`): every
member out or counted. Got: `OK case.7z: 2 file(s)` of 3 and `OK travcollide.7z: 1 file(s)` of 2,
nothing said, CLI and GUI; 7-Zip's renames (`../trav.txt` -> `trav.txt`, `/abs.txt` -> `abs.txt`)
get no names record, so the round trip cannot put them back.

**D3 (medium: an archive plants ViWo's own record).** Where: the 7-Zip and py7zr backends write
members by their own names, so a member `.viwo-names.json` becomes the unpack folder's record
(`workspace.py:103` OWN_FILES is honoured by `Names` only), read by `viwo/core/pipeline/sources.py:18`
(`ws.renamed(folder)`) and `viwo/core/roundtrip.py:164`. Steps: `planted.7z` = `img.png` + a
`.viwo-names.json` holding `{"img.png": "../../../planted/evil.png"}`; `viwo extract`. Expected
(`workspace.py` "an archive cannot plant a names record"): the member kept under another name.
Got: provenance `"member": "../../../planted/evil.png"` for `png/img.png`; the member itself is not
collected. What the round trip then does with that name was read, not run.

**D7 (medium: nothing salvaged).** Where: `viwo/backends/archives.py:55,77,96-99` and
`failover.py` `fresh()` (every attempt's output is wiped when it fails). Steps: a zip whose one
member has a bad CRC, a zip without its end record, a truncated zip, a 7z with one flipped byte.
Expected (doc 8.2 counts "an archive cut short" among the entries an unpacker skips, i.e. the rest
comes out): the readable members. Got: 0 files and one FAILED line; 7-Zip alone recovers 6/6, 6/6,
4/6, 6/6. A damaged game archive yields nothing but the archive itself.

**D14 (medium-low: doc 8.2 rule 3).** Where: `viwo/core/decode.py:172` (`_wanted` drops unbound
slots). Steps: `--slot decode.audio=vgmstream-cli,none` with vgmstream missing, `viwo extract` on
`.adx`/`.wem`/`.fsb`. Expected (doc 8.2: "stages that need it report `unavailable` with the install
hint"): a warning naming the files and the tool. Got: 4 files left undecoded, not one line.

**D11 (medium-low, never silent).** Where: `viwo/core/carve/streams.py:19,66,73` (`LIMIT` 64 MiB:
a longer stream returns None). Steps: an 80 MiB zlib stream in a blob. Expected: carved, or said as
skipped for its size. Got: neither.

**D16 (medium-low, CLI/GUI disagree).** Where: `viwo/web/js/views/extract.js` (no field for the
core options; `/api/plugins` lists none for `core`). Steps: EXTRACT, look for decode or video
decoding. Expected (doc 3.1 options `core.decode=off`, `core.decode_video=on`; the brief): a control.
Got: none; the GUI cannot decode Bink at all nor turn decoding off (`/api/extract` takes
`pluginOptions.core` and honours it: shown by an API call from the page).

**D13 (low-medium).** Where: CLI cancel path during CARVE (`viwo/core/pipeline/carving.py:87`, the
main thread waits on the pool; read). Steps: `viwo extract` on a 600 MiB blob, Ctrl+C during
`Scanning big.bin`. Expected (doc 3.1, `carve/seek.py` "a cancel stops at the next window"): a
stop within a window. Got: 5.56 s (the scan's rest); the GUI's CANCEL JOB stops in 0.9 s.

**D4 (low-medium).** Where: `viwo/cli_check.py:81-91` (`unpack_forced` drops `outcome.notes`,
`"failures": []`). Steps: `viwo unpack names2.zip --slot unarchive.zip --backend main`. Got: 4
skipped escapes and 16 renames, not a word.

**D18 (low).** Where: `viwo/web/js/progress.js:27-28`: DECODE's own collect prints `Scanned files:
1 / 1`, which overwrites FILES SCANNED; `Decoded files:` is only printed by the throttled ticker.
Got: `1 FILES SCANNED`, `0 FILES DECODED` after a run that scanned 21 and decoded 1.

**D15 (low).** Where: `viwo/core/decode.py:287` returns without a line; `.bik` skipped by `_wanted`
when video is off. Expected: never silent. Got: `core.decode=off` and an undecoded Bink say nothing.

**D17 (low).** Where: `viwo/core/pipeline/unpack.py:109-110` logs `outcome.fallback` but does not
add it to the failures/warnings; doc 8.2: "and, where it keeps warnings, into the result". Got:
`fmt_deflate64.zip: py-zipfile failed ...; used sevenzip-cli` on stderr and in the GUI log only, not in
RESULT/`--json` warnings; the GUI log shows that successful fallback at level `err`.

**D19 (low).** Where: `viwo/cli_extra.py:76-79,95` (emptiness checked before, `copytree(...,
dirs_exist_ok=True)` after). Steps: two `viwo unpack` into the same new `--out` at once. Got: both
succeed into one folder (doc 3.1: "`viwo unpack --out` takes a new or empty folder").

**D5 (low).** `viwo/cli_check.py:48-60`: `_backend_for` never checks that the slot is `unarchive.*`;
`viwo unpack --slot decode.image` ends in `internal: AttributeError`.

**D6 (low).** `viwo/cli_check.py:69-75`: `--backend main|spare` without `--slot` looks for a backend
named `spare`: `spare is bound to no slot`, instead of using the archive's slot or asking for `--slot`.
`--backend sevenzip-cli` alone reports `"slot": "unarchive.7z"` for a `.tar.gz`.

**D8 (low).** `viwo/cli_extra.py:78`: `--out` naming a file: `internal: NotADirectoryError`.

**D9 (blemish).** `viwo/cli_format.py:109` prints every note as `FAILED  :` (`FAILED  : names2.zip:
supplement sevenzip-cli added 3 file(s)`).

**D10 (low).** A `viwo unpack` killed outright leaves `viwo-data\tmp\tmp*\unpack\...`; nothing
removes it later (extraction staging has a dead-owner cleanup, this folder has none).

**D12 (blemish).** `viwo/core/pipeline/carving.py:88` ticks before `_tally`: `Carve-scanned files:
1 / 1 (0 embedded file(s) found)` right before `Carved 3 file(s)`.

**D20 (blemish).** `viwo/core/decode.py:69,136,155,251` keep the last 300/200 characters of the
tool's text, cut mid-word (`essed Buffer is too small`); a failed spare reads `...; used
ffmpeg-decode`; a failure whose spare said nothing reads `e.g. fsb/garbage.fsb: (after ...)`. 7-Zip
messages show non-ASCII names as `___\���.txt`. The GUI's "WHICH TOOL HANDLED THE FILES" says `No
backend activity recorded.` after a run where three decoders and the carver worked.

Notes (not defects):
- N1: no core slot for `.cab`, `.iso`, `.msi`, `.wim`, single `.gz/.bz2/.xz`, or a tar without its
  suffix (no `ustar` magic): `not a known archive`, with an empty hint; `--slot unarchive.7z` does them.
- N2: an encrypted archive cannot be opened even when the user knows the password (doc 7: never
  forced open); the message says `needs_key` but names no next step.
- N3: no bound on the bytes an archive may write (a 2 MB zip wrote 2 GiB); memory stays flat.
- N4: no signature for FLAC, MP3, BMP, TTF/OTF, KTX; no line per blob that gave nothing.
- N5: DXT colours are ffmpeg's (truncated 565 expansion, within 1).
- N6: a cubemap DDS decodes to face 0 only, without a note; no core decoder for KTX, VTF (source
  plugin only), ASTC/ETC, fonts or text encodings.

## Not provable on this machine
- RAR5, a RAR with case twins (D2 for unrar): no RAR writer here; only the fixture's RAR4.
- Bink video and Bink 2 decoding: no real `.bik`/`.bk2` and no game `bink2w64.dll`; only the
  failure path was run.
- Real Wwise/FMOD/XACT audio: no encoder; vgmstream was shown on CRI ADX and a PCM RIFF.
- BC6H: no independent encoder at hand.
- A missing ffmpeg: a system ffmpeg 7.1.1 in `C:\Program Files\ffmpeg` is found whatever the ini says.

## How it was run
- ViWo 1.46.7 (worktree `viwo-a1`, tag v1.46.7), Python 3.10 of the main checkout's `.venv`,
  `--ini <scratch>\p07\home\startup.ini` (copy of `startup.ini`, `auto_install = off`, port 8291,
  `[tools]` sevenzip, unrar, ffmpeg 6.1.1, ffprobe, vgmstream from the main checkout's
  `third_party\`); `home2` (unrar missing, `[slot_policy] unarchive.zip = supplement`), `home4`
  (ffmpeg/vgmstream/ffprobe pointed at missing files, PATH bare). Edge 158 headless, DevTools 9351;
  server `viwo serve --no-browser --port 8291`. 7-Zip from `third_party\sevenzip`, Pillow 11.3.0,
  py7zr 1.1.4, psutil 7.2.2.
- Fixtures: `build_fixtures.py --out <scratch>\p07\sqc --only` zip-basic, nested-traversal,
  archives-all, deep-nesting, hostile-names, encrypted-zip, carve, zip-bomb.
- Inputs (scripts in `<scratch>\p07\scripts`, deleted afterwards): `mk_archives.py` (zip x5 methods,
  tar x8, 7z x4 + multi-volume, AES/ZipCrypto/7z encrypted, cab via makecab, wim/gz/bz2/xz via 7-Zip,
  damaged copies, hostile names, nested); `mk_names7z.py`, `mk_trav7z.py` (7z with an uncompressed
  header, names patched to `../`, `/`, `C:/`, CRCs recomputed), `mk_conflicts.py` (file/folder and
  case clashes), `mk_bombs.py` (ratio, size lie), `mk_media.py` (blob of 23 parts, DDS by hand,
  ADX/OGG/Opus/MP4/AVI/FLAC/MP3 by ffmpeg), `mk_bigblobs.py` (600 MiB, 300 MiB, edge cases),
  `mk_planted.py`.
- Drivers: `run_unpack.py` (`viwo --json unpack` beside `7z x`, both trees hashed), `watch.py` (peak
  private bytes and working set of the process tree), `ctrlc.py` (hidden console, real
  `GenerateConsoleCtrlEvent(CTRL_C_EVENT)`), `check_carve.py`, `check_decode.py` (pixels and WAV
  lengths), `snap.py` (game snapshot, workspace tree compare), `wadcount.py`; GUI `g1.mjs` (path,
  DETECT, carve control, RUN, rail and counters sampled every 200 ms, CANCEL JOB, RESULT,
  WORKSPACE) and `api_core.mjs` (the one API fallback, for D16) on the harness `cdp.mjs`.
- Example: `python -m viwo --ini <ini> --json unpack <in>\conf\case.7z --out <out>` (D2).
