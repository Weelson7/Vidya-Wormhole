# Content search and from words to the instruction: proof at v1.46.9 (2026-12-03)
Scope: `viwo search` / `POST /api/search` / SEARCH (doc 6.7) and `viwo refs` / `POST /api/refs` /
SEARCH > WHO USES IT (doc 6.10): every query kind the code offers (text as UTF-8, UTF-16LE,
UTF-16BE, any case; integers 1/2/4/8 bytes LE/BE signed/unsigned; floats f32/f64 LE/BE; AOB byte
patterns with `??`), over one file, a game folder and a workspace; caps; hit rows (context, PE
section/RVA/VA, unique signature); the saved report; COPY PATCH and its entry through
`viwo patch --plan`; cancel; a large binary; unreadable files; non-ASCII paths; refs on PEs built
here (x64 and x86 compiled with MSYS2 gcc 15.2, two hand-made ELF files) and on Chocolate Doom
3.1.0 (x86), each claimed reference re-decoded with capstone and compared with an independent
linear sweep. Not offered by the code (so not proven): Shift-JIS or other legacy encodings, regex
queries, a `--signatures` control in the GUI. Out of scope: patch set apply itself (proof 14).

## Verdict
PROVEN WITH DEFECTS.
- CLI: every query kind found exactly the hits an independent Python search finds (files, game
  folders, workspaces, 600 MB, 4,100 files), caps/unreadable/limits are said, every claimed
  reference in the compiled x64/x86 PEs and Chocolate Doom is a real one and none was missed, and a
  `--value/--to` entry changed the built program's behaviour (20 -> 50); but redirected text output
  crashes on non-Latin-1 names (D1), refs entries name the bare exe (D2), the member note is only
  in JSON (D3), and on two hand-made ELFs real references were called "unread" (D4).
- GUI: SEARCH and WHO USES IT give the same hits, references and constants as the CLI, cancel
  works, refusals are shown; COPY PATCH is right for loose files but copies a bare exe name from
  WHO USES IT (D2) and a workspace path without a word for a member of a container (D3).

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|------------------------------------------|
| 1 | Text, exact case, UTF-8/UTF-16LE/UTF-16BE, over a folder (5 files, one in `Größe und 日本 folder\файл здоровья.bin`) | PROVEN | PROVEN | `Health`: 4 hits = independent `re` search over the same bytes (4); context bytes all equal the file's; every signature matches exactly once at hit-`at` |
| 2 | Text, any case (`-i`), ASCII, Latin (`Größe`), Cyrillic (`здоровье`), CJK (`日本語テキスト`) | PROVEN | PROVEN | 10 / 3 / 6 / 3 hits, each = independent search; `ß` does not find `SS` (no multi-character case forms, as doc 6.7 says) |
| 3 | Integers: 2/4/8 bytes LE/BE (`1234`, `0x4d2`), negative (`-2` as i16/i32/i64), too big for 16 bits (`70000`), width 1 on request, `--widths 8` | PROVEN | PROVEN | 12 / 12 / 6 / 2 / 3 / 2 hits, each = independent `int.to_bytes` search; notes `1-byte forms not tried (ask for width 1)`, `16-bit forms not tried: the value does not fit` |
| 4 | Floats: `1.5` (4 forms), `0.1` (nearest f32 said), `1e300` (f32 not tried, said), `-1.5` (0 hits) | PROVEN | PROVEN (1.5) | 4 / 2 / 1 / 0 hits = `struct.pack` search; notes printed |
| 5 | AOB with `??`, lower case hex, overlapping matches; malformed patterns | PROVEN | PROVEN | `48 8B ?? 05`: 5 hits (incl. 2 overlapping) = independent; `488B??05`, `48 8B ? 05`, `4G 11` -> `invalid_request: bad byte ...`, exit 2 (hint empty); `?? ??` accepted: 96 hits (every position) |
| 6 | Shift-JIS / other legacy encodings, regex queries | N/A (not offered) | N/A | code offers text (UTF-8/16), number, bytes only; a Shift-JIS word is findable only as `--bytes` |
| 7 | CLI text output with non-ASCII paths or words, stdout redirected | FAILED | N/A (GUI shows them) | `viwo search <dir> --text Health > out.txt`: search runs, then `UnicodeEncodeError: 'charmap' codec can't encode characters`, exit 1 (Defect D1). `--json` is not affected |
| 8 | `viwo refs` x64 PE built with gcc 15.2 (`refs64.c`): string passed by `lea rcx,[rip+..]`, string reached through a pointer in `.data` (`via`), string nobody refers to | PROVEN | PROVEN (row 23) | each claimed reference decoded again by capstone at its VA and checked against a full linear sweep of `.text`: 3/3 correct, 0 missed; `NobodyRefersToThis` listed as unreferenced with the warning; constants' bytes/offsets/values all checked (0 wrong) |
| 9 | `viwo refs` x86 PE (`refs32.c`, gcc -m32, no CRT): `mov [abs], imm32` reference, pointer table `via` | PROVEN | PROVEN (row 23) | 3/3 references correct, 0 missed; `this PE x86 file lists no functions` said; 7 constants each checked (0 wrong) |
| 10 | `--value/--to`: entry `patched` filled; a widened imm8 refused with the reason; the entries through `viwo patch --plan` and applied to a copy | PROVEN | PROVEN | `mov eax, 0x14` -> `"patched": "32 00 00 00"`; `--value 32 --to 200` on `add rsp, 0x20` -> `fits: false` (GUI: `⚠ 200 does not fit: this instruction holds -128..127 in 1 byte(s)...`); both offset and AOB forms `ready` in `--plan`; applied copy: `refs64.exe a b` prints `MaxConnectionsPerServer=50` (original 20); x86 `mov edx, 0x6987` -> `00 70 00 00` ready; game folder hash unchanged |
| 11 | Search over a ViWo workspace (dot entries left out), hits name the game file (`gameFile`), members say they are inside a container | PROVEN (JSON) | PARTLY (D3) | `mygame` extracted to `ws\w1`: 7 hits in 6 files = independent; `.search`, `.extraction_metadata`, marker not searched (files 6 on every rerun); loose hits `gameFile` `refs64.exe`, `Größe dir/config.ini`, `data.zip`; members `exe/tool64.exe`, `txt/settings.txt` carry `patch.note "inside data.zip: ..."`. The note is shown neither in the CLI text nor in the GUI (D3) |
| 12 | COPY PATCH from a hit, the entry through `viwo patch --plan` | PROVEN | PROVEN (loose), FAILED (members, D3) | GUI clipboard e.g. `{"file": "Größe dir/config.ini", "pattern": "4D 61 78 43 6F 6E 6E 65", "at": 0, "patched": ""}`; with `patched` filled, `--plan` on `mygame`: 5 loose entries `ready` (incl. the non-ASCII path, `data.zip` x2), the 2 member entries `missing  no such file in the game folder` |
| 13 | Caps: per file and overall, said only when a hit is dropped; files left unsearched | PROVEN | PROVEN | `--per-file 3` on 3 hits: no warning; `--per-file 2`: `text.bin: hits capped at 2 per file; the hit at 0x92 ...` (0x92 = the independent 3rd hit); `--max-hits 5`: `num.bin: ... overall cap of 5; the hit at 0x4a` (= the 6th `00`), `1 file(s) after num.bin not searched (overall cap)`; GUI shows the same WARNING lines. The unsearched files are counted, not named (doc 6.7 says "names", blemish B2) |
| 14 | Limits refused: `--max-hits 0`, `--per-file -1`, `--context 5000`, bad widths, not a number | PROVEN | PROVEN | `invalid_request: hit caps start at 1, context is 0 to 4096 bytes`, exit 2; GUI error box `SEARCH FAILED // CHECK YOUR INPUT` + ERROR toast |
| 15 | Unreadable: a file held open without sharing, a folder denied by ACL | PROVEN | PROVEN | `Cannot read locked dir: Access is denied`, `Cannot read held.bin: Permission denied`; `unreadable[]` lists both; `Searched 1 of 2 file(s)` |
| 16 | Where the report lands: `--workspace` new (claimed), a folder of own files (`.search` only), inside the searched folder (refused), a file inside a workspace (that workspace), the GUI's active workspace, a folder holding the active workspace (searched, not saved, said) | PROVEN | PROVEN | new: `.viwo-workspace` + `.search`; own folder: `mine.txt` + `.search`, no marker; `refused: the results folder (...\mygame\res) is inside the game folder`, exit 3, not created; GUI: `SAVED ...\ws\w1\.search\<stamp>-text.json`; GUI on `p08\ws`: WARNING `the results are not saved in ...\w1: the results folder ... is inside the game folder (...\ws)` |
| 17 | A 600 MB binary (needle across the 8 MiB boundaries and at the end) | PROVEN | PROVEN | 4 hits = independent (`0x7ffffb`, `0x37ffffb`, `0xf7ffffb`, `0x257ffff1`); CLI 2.8 s exact, 6.7 s any case, 3.3 s number, 2.6 s AOB; peak private 32-39 MiB; peak working set 639 MiB (the signature pass maps the whole file: shared file pages, not private); GUI 5.3 s, same 4 rows; `Searching big.bin (600 MB)` and MB progress said |
| 18 | Cancel during a long search | N/A (CLI has no cancel; Ctrl+C) | PROVEN | GUI CANCEL at 1.5 s of an any-case search of 600 MB: `CANCELLED · SEARCH STOPPED` 0.7 s later, progress stopped at `48 / 600` MB, error box `SEARCH FAILED // CANCELLED search cancelled`, no report written (`.search` count unchanged); API `POST /api/jobs/<id>/cancel` -> the search answers `code: cancelled` 0.1 s later |
| 19 | Real game folders and a real workspace: Freedoom (10 files, 61.7 MB), Chocolate Doom engine (37 files), Freedoom extracted (4,100 files, 96.9 MB) | PROVEN | | `MAP01` 9 hits, `Chocolate Doom` 100 hits, `Freedoom -i` 166 hits in 4,100 files in 1.9 s, each = independent search; `--number 64 --max-hits 100000`: every hit kept is a true one, the cap said with `3,351 file(s) after lmp/MAP27_SEGS.lmp not searched`; both game folders byte-identical after all runs (sha256 lists) |
| 20 | Two searches at the same time; `POST /api/jobs {kind: search}`; API refusals | PROVEN (API) | N/A | two concurrent `/api/search` on 600 MB: both 4 hits, saved `...-text.json` and `...-text__1.json`; `/api/jobs` answers the same report; `kind: regex` -> `search for text, a number or bytes, not 'regex'`; `perFile: many` refused |
| 21 | `viwo refs` on Chocolate Doom 3.1.0 (x86 PE, read-only): `snd_samplerate`, `mouse_threshold`, `Chocolate Doom 3.1.0` | PROVEN | | 14 + 1 + 1 code references, each re-decoded by capstone and found by the independent linear sweep; 0 missed, 0 wrong; config-table strings listed as `pointer` (no code reads the slot: the oracle agrees); constants' bytes/values all correct |
| 22 | `viwo refs` on hand-made ELF64 and ELF32 (code right after the headers) | FAILED (D4) | | references found at the right bytes but listed as `unread ... data inside code, or a chance match`; capstone decodes `lea rdi, [rip + 0x79]` -> the string and `push 0x8048100`; no constants given |
| 23 | WHO USES IT in the GUI: from a text hit, a bytes hit (`at`), a pointer (`via`), x86, a non-executable, a string nobody refers to, a bad value | PROVEN | PROVEN | same references/constants as the CLI (`lea rcx, [rip + 0xbb56]`, `-5 mov eax, 0x14 = 20 ... → 32 00 00 00`; `the bytes at 0xb000`; `(through the pointer @ 0xae00)`; `PE x86 ... mov edx, 0x6987`); `config.ini is no PE or ELF image` error box; `nothing refers to it by address` + warning; `value must be a whole number ... not 'twenty'` |
| 24 | COPY PATCH in WHO USES IT for an exe below the game root | FAILED (D2) | FAILED (D2) | hit `bin/x64/refs64.exe` in `nested game`: clipboard `{"file": "refs64.exe", "pattern": "B8 14 00 00 00 39 C1 0F", "at": 1, "patched": "32 00 00 00"}`; `viwo patch "nested game" --plan` -> `refs64.exe ? missing  no such file in the game folder` |
| 25 | refs refusals: `--at` bad / in the headers / past the end, `--window 0/2001`, `--value 1.5`, not a PE, cut PE, empty file, missing file, a folder | PROVEN | partly | messages name the cause (`--at must be a whole number`, `the bytes @ 0x10 is in no loaded part of the file`, `the window is 1 to 2000`, `cut.exe is no PE or ELF image`); empty file says `no file to read` (blemish); API `window: "0"` silently becomes 40 (B3) |
| 27 | refs limits said: ARM code (refs64.exe copy with machine 0xAA64), capstone missing (hidden by a `PYTHONPATH` stub that raises ImportError), caps (20 occurrences, 12 signatures) | PROVEN | | `arm64 code is not read: only pointers stored in the file are found` + the `.data` pointer; `capstone is not installed: references are found but not read as instructions (... viwo install capstone)` + the reference without instruction; Chocolate Doom `--text snd_`: `the words occur more than 20 times: the first 20`, `signatures for the first 12 of 144 constants` |
| 28 | Hit rows in a PE: section/RVA/VA, null in the headers and an overlay | PROVEN | PROVEN | `ServerPortNumber` `.rdata` rva 0xd01c va 0x14000d01c (= my own section table); `program cannot be run` @0x53 and an appended `OVERLAY-MARK` -> section/rva/va null; GUI column `.rdata · RVA 0xd000 · VA 0x14000d000`, `—` for non-PE |
| 29 | Two loose game files with the same name (`a\readme.txt`, `b\deep\readme.txt`) searched in the workspace | PROVEN | | workspace `txt/readme.txt` -> `gameFile a/readme.txt`, `txt/readme__1.txt` -> `b/deep/readme.txt`; both entries `ready` in `--plan` |
| 30 | GUI under load: 20,000 hits over the Freedoom workspace; a 65,537-byte needle | N/A | PROVEN | 20,000 rows rendered, search + render 4.5 s; `search for at most 65,536 bytes at once` |
| 26 | The game folders and inputs left as they were | PROVEN | PROVEN | sha256 lists of Freedoom (10), Chocolate Doom engine (37), `mygame` (4), `se` (5) identical before and after every CLI and GUI run |

## Defects
### D1 CLI text output crashes on characters outside the console code page when stdout is redirected
- Where: `viwo search` (and any command whose text output holds such characters), `viwo/cli.py:246`
  `print(_formatter(args)(envelope.data))`; no UTF-8 reconfigure of stdout.
- Steps: `viwo search <folder holding "Größe und 日本 folder\файл здоровья.bin"> --text Health --quiet > out.txt`
  (or `viwo search text.bin --text 日本語 > out.txt`), from PowerShell or cmd, no `PYTHONIOENCODING`.
- Expected: the hits printed (doc 6.7: paths in the report are relative POSIX paths; CLAUDE.md:
  never silent). Got: the search completes, then a Python traceback `UnicodeEncodeError: 'charmap'
  codec can't encode characters in position 10-11`, exit 1, nothing on stdout. In an interactive
  console it prints fine; `--json` (ASCII-escaped) is fine.
- How bad: blemish to moderate: any redirected or piped text output (`> hits.txt`, `| findstr`)
  of a search in a game with non-Latin-1 names or for CJK/Cyrillic words fails.

### D2 WHO USES IT / `viwo refs` patch entries name the executable's bare file name, not its path in the game
- Where: `viwo/core/refs.py:69` (`run.name = file.name`) -> `refs_code.py:97`
  (`"patch": {"file": name, ...}`); `web/js/views/refs.js:34` copies `c.patch.file`. The search's
  `gameFile` mapping (v1.46.9, `core/search.py:97 _game_files`) is not applied to refs.
- Steps: a game folder with `bin\x64\refs64.exe`; SEARCH it for `MaxConnectionsPerServer`, WHO
  USES IT on the hit `bin/x64/refs64.exe`, `20` / `50`, FIND, COPY PATCH; put the entry in a set;
  `viwo patch "<game>" set.patch.json --plan`. Same by the CLI (`viwo refs <game>\bin\x64\refs64.exe`).
- Expected: an entry that applies to the game (doc 18.8: `file` is the game file; doc 6.10:
  "a patch set entry"). Got: `"file": "refs64.exe"` -> `missing  no such file in the game folder`.
  From a workspace hit the same happens for an exe that sat below the game root (the workspace
  path is `exe/<name>`, the entry says `<name>`).
- How bad: moderate: the finished entry (the point of `--value/--to`) does not apply for any game
  whose executable is not at the game root (Unreal `Binaries\Win64`, many others); fixable by hand.

### D3 A hit inside a container: the "member" note is shown nowhere but the JSON; GUI COPY PATCH copies the workspace path
- Where: `web/js/views/search.js:117-119` (`patchEntry`: the AOB form keeps only `file`, `pattern`,
  `at`; `patch.note` is dropped and never rendered in `results()`); `cli_search.py:47-68` (`text`
  prints neither `gameFile` nor `patch.note`).
- Steps: extract `mygame` (a `data.zip` holding `cfg/settings.txt` and `bin/tool64.exe`) to
  `ws\w1`; SEARCH `ws\w1` for `MaxConnectionsPerServer`; COPY PATCH on `exe/tool64.exe`.
- Expected (CHANGELOG 1.46.9: "COPY PATCH ... names the game file (a file from inside a container says so)"; CLAUDE.md never
  silent): the user is told the hit is inside `data.zip` and goes back through repack. Got:
  clipboard `{"file": "exe/tool64.exe", "pattern": "4D 61 78 43 6F 6E 6E 65", "at": 0, "patched": ""}`
  and the usual "Patch entry copied" toast; nothing on the row; the CLI text output shows only
  `exe/tool64.exe @ 0xb000`. `--plan` then says `missing`. The note exists only in `--json` / the
  saved report (`patch.note "inside data.zip: a patch set writes game files, repack members"`).
- How bad: moderate (silent at the moment of copying; caught later by `--plan` as `missing`).

### D4 `viwo refs` without a function list can miss the instruction and call a real reference "unread"
- Where: `viwo/core/refs_code.py:48-60` (`around`: without function bounds it tries 16 starts
  from `at - 192`; all 16 linear decodings can converge on the same wrong instruction boundary).
- Steps: `p08\scripts\make_elf.py` (ELF64: one R+X PT_LOAD from offset 0, `lea rdi,[rip+0x79]`
  at 0x80 after zero padding; ELF32: `push 0x8048100`); `viwo refs elf64.bin --text ElfSettingName --value 20 --to 99`.
- Expected (doc 6.10 INSTRUCTION): the instruction and the constant `mov esi, 0x14`. Got:
  `code LOAD 0x400083: no instruction read here points at it: data inside code, or a chance
  match` (and a second chance-match row at 0x4000fc), 0 constants. Capstone at 0x400080 reads
  `lea rdi, [rip + 0x79]` (-> 0x400100, the string). Seen only on these hand-made files; the
  compiled PEs and Chocolate Doom (x86, no function list) were all read right.
- How bad: blemish on real binaries so far (said as `unread`, not silent), but the reason it gives
  is wrong; ELF files never have a function list here.

### Blemishes (small, each seen)
- B1 Refusals of a bad query carry an empty hint in the CLI (`bad byte '488B??05' in '488B??05'`,
  `hit caps start at 1, ...`: `"hint": ""`); the GUI adds its generic NEXT line.
- B2 The overall cap counts the files left unsearched (`3,351 file(s) after lmp/MAP27_SEGS.lmp not
  searched`) but does not name them; doc 6.7 says it "names the files left unsearched";
  `capped[]` holds only `{file, at, overall}` (`core/search.py:88-89`).
- B3 `POST /api/refs {window: "0"}` silently uses 40 (`api/handlers_refs.py:27`, `... or
  ask.window`); the CLI refuses 0 (`the window is 1 to 2000`). The GUI has no window field.
- B4 A linked folder (junction) inside a searched folder is left out without a word
  (`core/search.py:128`); doc 6.7 says links are not followed, CLAUDE.md says a skipped file is said.
  Two junctions in `p08\in\linky`: `files: 1`, no warning.
- B5 CLI values that start with `-` and are not plain negative numbers are taken for options:
  `--text -iwad`, `--number -0x8000`, `--to -0x10` -> argparse `expected one argument`, no hint
  that `--text=-iwad` works. Game switches (`-iwad`, `-nomouse`) are natural things to search for.
- B6 `viwo refs` on an empty file: `not_found: no file to read at ...` (the file is there, it is empty).
- B7 A reference through a pointer prints `(through the pointer @ 0xae00)`: a file offset, while the
  pointer's own row shows its VA `.data 0x14000c000` (`cli_refs.py:63`, `web/js/views/refs.js:50`).
- B8 A large file's working set grows to its size during the signature pass (600 MB file: peak
  working set 639 MiB, private 39 MiB): shared file pages, reclaimable; doc 6.7 "memory stays at
  one chunk" holds for private memory only.
- B9 GUI `UNREADABLE 2 file(s)` counts a folder as a file. The `results_folder` docstring
  (`core/search.py:293-297`) still says "a folder of someone else's files is refused"; the code and
  doc 6.7 give it `.search/` (seen: `mine.txt` + `.search`).
- Observation, not a defect: `--to` without `--value` fills `patched` for every constant beside the
  reference (`add rsp, 0x20` -> `50` too): doc 6.10 says so; the user must pick.

## Not provable on this machine
- Frida / runtime: not part of this feature.
- A real ELF from a compiler (no Linux toolchain here; WSL not used): only the two hand-made ELF
  files were read (D4). Real ARM code reading is out of scope by design (pointers only, said: row 27).
- Shift-JIS / other legacy text encodings and regex: not offered by the code (N/A, row 6).

## How it was run
- Python: `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe` (3.10.6),
  capstone 5.0.7; worktree `viwo-a1` at tag v1.46.9; ini `p08\home\startup.ini` (copy of
  `startup.ini`, `auto_install = off`, port 8291, `keystone = <main>\third_party\keystone\...\kstool.exe`).
- Scratch: `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p08\` (fixtures in `p08\sqc`,
  built with `sqc\fixtures\build_fixtures.py --only zip-basic doom electron frameworks gamemaker hostile-names`).
  Kept after the run: `p08\scripts\` and `p08\ui\` (the scripts below and the screenshots); the
  rest was deleted.
- Inputs: `scripts\make_inputs.py p08\in` (text/num/aob files with known bytes, a
  `Größe und 日本 folder\файл здоровья.bin`); `make_games.py` (`mygame`: refs64.exe, refs32.exe,
  `Größe dir\config.ini`, `data.zip` with `cfg/settings.txt` + `bin/tool64.exe`; `nested game\bin\x64\refs64.exe`);
  `make_big.py big.bin 600`; `make_elf.py`; `in\src\refs64.c` (`gcc -O1 -fno-inline`) and
  `refs32.c` (`gcc -m32 -O1 -fno-inline -ffreestanding -nostdlib -Wl,-e,_start@0`), MSYS2 gcc 15.2.0.
- CLI: `scripts\se.py NAME TARGET text|number|bytes VALUE [args]` runs `viwo --json search` and
  `check_hits.py` (independent `re`/`struct`/`int.to_bytes` search per file, context bytes and
  every signature resolved once); `scripts\rf.py NAME EXE [args]` runs `viwo --json refs` and
  `oracle_refs.py` (own PE section parse, a full linear capstone sweep of every code section,
  each claimed instruction re-decoded at its VA, each constant's offset/size/value/patched
  checked); `peak.py` (time and peak memory via psutil); `set_from_refs.py` / `set_from_hits.py`
  (patch sets exactly as COPY PATCH builds them) then `viwo patch GAME SET --plan` and `--out COPY`;
  `refs_edges.ps1`; `api_checks.py` (token from the page; `/api/refs`, `/api/search`, `/api/jobs`,
  two concurrent searches, cancel through `/api/jobs/<id>/cancel`); `hashdir.py` before/after.
- GUI: `viwo --ini p08\home\startup.ini serve --no-browser --port 8291`; Edge 158 `--headless=new
  --remote-debugging-port=9351 --user-data-dir=p08\edge`; `ui\g1.mjs` (workspace switched through
  the SWITCH dialog, every kind, COPY PATCH with the clipboard permission granted over CDP),
  `g2.mjs` (WHO USES IT, FIND, COPY PATCH), `g3.mjs` (refusals, unsaved warning, 600 MB, CANCEL),
  `g4.mjs` (unreadable, THE GAME, 20,000 hits, oversize needle, non-ASCII file); all read the
  page's DOM text; screenshots in `ui\shots\`.
