# Engine plugins, second half: proof at v1.46.3 (2026-12-03)

Scope: per engine, what its plugin detects, reads, decodes and writes back: Ren'Py, Unity, Unreal,
RPG Maker, Source, REDengine/Cyberpunk 2077, Total War (warscape), TaleWorlds/Bannerlord,
Overwatch (tos_sensitive), Wolf RPG, XNA/FNA/MonoGame, GameMaker, TyranoScript, QuickBMS. By the
CLI (`detect`, `extract`, `unpack`, `repack`) and in the GUI (EXTRACT with ENGINE OPTIONS, result
panel, WORKSPACE, ASSETS, PATCHED COPY). Out of scope: the first half of the engines (agent
viwo-a1), desktop-application plugins (another agent). The brief said no real game of these
engines is here; in fact Steam holds Unity games, Team Fortress 2 (Source), Mount & Blade II
Dedicated Server (TaleWorlds) and Overwatch: the first three were read (never written, hashed
before and after), Overwatch was not touched (CLAUDE.md: real-game tests of a tos_sensitive
plugin are the operator's). Every verdict says what its data is: REAL (a shipped game), INDEP
(written by an independent tool), BUILT (written here from the public format), FIXTURE (ViWo's
own test code: the weakest, reader and fixture may share a wrong idea).

## Verdict
PROVEN WITH DEFECTS. CLI: every engine detects, extracts and writes back what it claims on the
data at hand, with one severe defect (a hostile Ren'Py archive runs code through the unrpa spare)
and five medium/low ones. GUI: EXTRACT with ENGINE OPTIONS (Unreal and Wolf RPG keys: none,
wrong, right), the result panel, WORKSPACE, ASSETS and PATCHED COPY give the CLI's results and
show the same defects (D1 runs from the GUI too; D2's failure has no reason there either); no key
in any file, log, job, event or view. Counts: 92 items proven by the CLI, 22 in the GUI, 7 failed
(D1-D7), 14 not provable here.

| Engine | Verdict | Data |
|--------|---------|------|
| Ren'Py | PROVEN WITH DEFECTS (D1 severe, D2) | REAL `.rpyc` (Ren'Py 8.2 corpus) + BUILT RPA |
| Unity | PROVEN WITH A DEFECT (D6) | REAL (Pandora's Toybox, Among Us), cross-checked by AssetStudioModCLI |
| Unreal | PROVEN WITH A DEFECT (D3) for pak/locres; IoStore and assets not provable | INDEP (repak) + BUILT (locres, encrypted index) |
| RPG Maker | PROVEN | BUILT (MZ, XP, VX Ace) |
| Source | PROVEN WITH A BLEMISH (D4) | REAL (TF2 VPK/VTF/MDL) + BUILT + FIXTURE model |
| REDengine / Cyberpunk | PROVEN for stored members; Kraken/CR2W not provable | INDEP (WolvenKit) |
| Total War | PROVEN on built data; DB/models not provable | BUILT |
| TaleWorlds | PROVEN (no textures in the packages) | REAL (M&B II DS packages) |
| Overwatch | PROVEN on the fake DataTool | FIXTURE (real install deliberately untouched) |
| Wolf RPG | PROVEN ON THE FIXTURE ONLY; format doubt | FIXTURE |
| XNA/FNA/MonoGame | PROVEN | BUILT (Pillow/ffmpeg payloads) + FIXTURE |
| GameMaker | PROVEN ON THE FIXTURE ONLY | FIXTURE |
| TyranoScript | PROVEN ON THE FIXTURE ONLY | FIXTURE |
| QuickBMS | PROVEN WITH A DEFECT (D5) | INDEP (real quickbms.exe on a built container) |

## Per engine

### Ren'Py — PROVEN WITH DEFECTS (CLI); data: real Ren'Py 8.2 `.rpyc` + RPAs built here from the format
Data: (a) fixture `renpy` (ViWo test code); (b) a game `Ré Question 質問` built by `mk_renpy.py`:
four `.rpyc` compiled by Ren'Py 8.2 itself (unrpyc's test corpus `the_question-8.2`, with the
expected decompiled `.rpy`), an RPA-3.0 (key 0x42424242) and an RPA-2.0 written here from
renpy/loader.py's format: PNG and WAV made by ffmpeg, a real tutorial `.rpyc`, a member with a
prefix (`start` bytes), a member in two chunks, a UTF-8 non-ASCII name, a device name `con.txt`.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| R1 | detect | PROVEN | see GUI section | `renpy 0.95` (engine folder, .rpa, .rpyc) |
| R2 | RPA-3.0 / RPA-2.0 extract, prefix, multi-chunk, non-ASCII, device name | PROVEN | | all 14 member copies sha256-equal to the bytes written; `con.txt` -> `txt\_con.txt` + note; game folder byte-identical (sha256+mtime) |
| R3 | `.rpyc` -> `.rpy` (unrpyc) | PROVEN | | 5/5 decompiled `.rpy` equal to unrpyc's expected output for Ren'Py 8.2 (incl. one `.rpyc` that came out of the RPA) |
| R4 | repack `--plan`, `mod` | PROVEN | | edited PNG/TXT loose under `game/`, edited `script.rpy` loose and `game/script.rpyc` removed; `(verified)` |
| R5 | repack `overwrite` | PROVEN | | both RPAs rewritten; read back by an independent reader (`read_rpa.py`): edited members = workspace bytes, 5 others = originals |
| R6 | edited `.rpy` decoded from an archived `.rpyc` | PROVEN | | `tutorial/script.rpyc` dropped from both RPAs, `game/tutorial/script.rpy` loose |
| R7 | edited member with a Windows-unwritable name, `mod` | FAILED (D2) | | `Packed : loose files FAILED: game/bad/con.txt`, no reason anywhere, exit 0 |
| R8 | `unpack` one RPA; damaged RPAs | PROVEN | | `OK archive.rpa: 7 file(s)`; a cut archive: `1 member(s) shorter than the index says`; wrong header named |
| R9 | hostile RPA index (pickle calling `os.system`) | FAILED (D1) | | rpa-safe refuses `nt.system`, then the spare unrpa unpickles it: the command RAN (`pwned.txt` written in ViWo's working folder), by `viwo unpack` and by `viwo extract` |
| R10 | hostile `.rpyc` (same pickle) through unrpyc | PROVEN | | not executed; `Errors were encountered during decompilation. Check the log` (the log is not shown: blemish) |

Notes: `overwrite` writes an RPA-2.0 archive back as RPA-3.0 (pack.rpa only writes 3.0; Ren'Py
reads both since 6.14, so only a pre-2012 game could mind; doc does not promise the version).
A `[tools] unrpyc = ...unrpyc.py` line fails with `WinError 193` (a `.py` is not run with Python
from a config override); a `.cmd` wrapper works.

### Unreal — PROVEN WITH DEFECTS (CLI) for `.pak` and `.locres`; data: paks written by the real repak 0.2.3, `.locres` and the encrypted index built here from the format
Data: `UE Réel` (`MyGame/Content/Paks/pakchunk0..2-Windows.pak`, written by the pinned repak
0.2.3: V11, V8B with Zlib, V3; members: a `.uasset` of random bytes, `DefaultGame.ini`, two
`.locres` (v2 and legacy), a non-ASCII name). `.locres` v0/v1/v2/v3 written by `mk_locres.py`
from the public layout. Encrypted pak: repak 0.2.3 cannot encrypt, so `mk_encpak.py` AES-256-ECB
encrypts the index of repak's V8B pak and sets the footer flag; the real repak lists it with the
key (independent check of the file). `UE KeyInExe`: the key inlined in a stub shipping exe as eight
`mov dword ptr [rbp+disp8], imm32`; `UE Locked`: no key anywhere.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| U1 | detect | PROVEN | | `unreal 0.92` (.pak archives, shipping executable) |
| U2 | pak V11 / V8B+Zlib / V3 extract | PROVEN | | `OK pakchunkN-Windows.pak: 5 file(s) via repak-cli` x3; game byte-identical |
| U3 | `decode.locres` v0, v1, v2, v3 | PROVEN | | all four JSON = the table written (UTF-16 string `Grüße, 世界!`, shared string) |
| U4 | locres way back, edited | PROVEN | | `_P.pak` read by repak: edited text, new key at the end, a shared string split (refcounts 1/1), the unused string dropped |
| U5 | locres way back, unchanged content | PROVEN | | v0-v3 re-encoded byte for byte (a non-canonical empty FString of my first builder was normalised: UE writes length 0) |
| U6 | new key in a v3 table | PROVEN | | `not encoded: ... Menu/Extra: a new key in a version 3 table needs its CityHash64`; result NOT verified, exit 0 |
| U7 | repack `mod` -> `_P.pak` | PROVEN | | `pakchunkN-Windows_P.pak` x3, each in its container's version (V11, V8B, V3 per `repak info`), 2 members each, verified |
| U8 | AES: key in the exe | PROVEN | | `AES key found in the game's files, verified on pakchunk0-Windows.pak`, 5 files |
| U9 | AES: none / malformed / `find_key=off` | PROVEN | | `needs_key: encrypted: no key in the game's executables opens the index; give aes_key`; `aes_key must be 32 bytes as hex or base64`; `encrypted: give the AES key (option aes_key)` |
| U10 | AES: right key | PROVEN | | 5 files; record `"aes_key": "<secret>"` |
| U11 | AES: wrong 32-byte key | FAILED (D3) | | `needs_key: of 0x0 instead of 0x5a6f12e1` |
| U12 | key in no file | PROVEN | | `grep_secret.py` (hex both cases, base64, raw, UTF-16) over workspaces, copies, the ini home: 0 hits |
| U13 | IoStore with the real retoc | NOT PROVABLE HERE | | no real `.utoc` (the fixture is for the fake retoc: real retoc says `failed to fill whole buffer`, said as a failure); retoc cannot write a container from loose files |
| U14 | assets/models (`export.unreal`, `.uemodel` -> `.glb`) | NOT PROVABLE HERE | | needs real cooked packages, the engine version and mappings: `export.unreal: failed: ... no engine version found (option engine)` (a warning on every run) |

Notes: three paks holding the same edited member get three identical `_P.pak` files.

### RPG Maker — PROVEN (CLI); data: built here from the public format descriptions (weak: the same public description ViWo follows), media by ffmpeg
Data (`mk_rpgm.py`): `RPGM MZ ゲーム` (`js/rmmz_core.js`, `data/System.json` key, `.png_` x2 one
with a non-ASCII name, `.ogg_` Vorbis, `.m4a_` AAC, all made by ffmpeg and encrypted with the
RPGMV header + 16-byte XOR); `RPGM MZ decoy` (System.json holds a wrong key); `RPGM XP`
(`Game.rgssad` v1, key 0xDEADCAFE, backslash names, a non-ASCII name); `RPGM VXAce`
(`Game.rgss3a` v3, seeded key, per-file keys). No RPG Maker tool or game on this machine.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| P1 | detect MZ / XP / VX Ace | PROVEN | | `rpgmaker 0.90` each |
| P2 | MZ `.png_`/`.ogg_`/`.m4a_` decrypted | PROVEN | | sha256 of PNG/OGG/M4A = ffmpeg's originals |
| P3 | decoy System.json key | PROVEN | | `System.json's key does not open the images: the PNG signature's key is used`; same right outputs |
| P4 | RGSSAD v1 / RGSS3A v3 extract | PROVEN | | `OK Game.rgssad: 4 file(s)`, `OK Game.rgss3a: 4 file(s)`; all 4 members sha256-equal to the source |
| P5 | repack MZ (`pack.rpgmaker`) | PROVEN | | `Title.png_` re-encrypted; independent decrypt = the edited PNG (e592f0d7...); plan says no mod form, and why |
| P6 | repack XP / VX Ace (`pack.rgssad`) | PROVEN | | archives rebuilt; an independent reader (`read_rgss.py`): edited member = edit, 3 others = originals |
| P7 | MV fixture (`.rpgmvp`/`.rpgmvo`), traversal in v3 | (SQC-EXT-11, not re-run) | | |

### Source — PROVEN WITH A BLEMISH (CLI) on REAL Team Fortress 2 VPKs, plus VPK/VTF built here (Pillow's DXT encoder) and a model from ViWo's own test builder
Data (`mk_source.py`): `Source Jeu\hl2mod\pak01_dir.vpk` (v2; members inline, in part `_000`,
one with 8 preload bytes, a non-ASCII name) + `pak01_000.vpk`; VTF 7.1 I8, 7.2 BGRA8888 with
a full mip chain and a DXT1 thumbnail, 7.4 DXT5 with a resource table, 7.5 DXT1, 7.2 RGB565, a
two-frame animated VTF (DXT blocks written by Pillow 11.3's DDS encoder, not by ViWo); a studio
model v47 (`.mdl` + `.vvd` + `.dx90.vtx`, 3 bones, 13 triangles in LOD 0) written by
`tests/test_source_models.py`'s builder, with `tex0.vmt` naming `tex0_color.vtf`.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| S1 | detect | PROVEN | | `source 0.90` (VPK, gameinfo.txt) |
| S2 | VPK v2 dir + part, preload, non-ASCII | PROVEN | | `OK pak01_dir.vpk: 11 file(s)`; 11/11 members sha256-equal (`check_prov.py`); the part not collected twice |
| S3 | `decode.vtf` 7.1-7.5, I8/BGRA8888/DXT1/DXT5, mip chains, thumbnails, resources | PROVEN | | 5 PNGs pixel-identical (max channel diff 0) to Pillow's own decode of the same data |
| S4 | unsupported VTF format | PROVEN | | `tex_565.vtf: VTF image format 4 is not decoded yet` (warning) |
| S5 | `decode.mdl` -> `.glb` | PROVEN (on a ViWo-built model) | | `check_glb.py`: 1 mesh, 96 vertices, 13 triangles (= the builder's LOD 0), every index in range, 1 skin, `tex0` textured with the embedded 32x32 PNG |
| S6 | repack `mod` -> `custom/!viwo_pak01.vpk` | PROVEN | | read by an independent VPK/VTF reader: BGRA8888 VTF with 7 mips = the edited PNG (diff 0); the DXT5 one written as BGRA8888 (doc 18.3) = the edited PNG; edited text equal |
| S7 | animated VTF edited | PROVEN | | `Skipped : png/anim.png: anim.vtf: an animated, cube or volume texture: only single images go back` |
| S9 | REAL: Team Fortress 2 VPKs (`tf2_misc_dir.vpk` + `_000`, `tf2_textures_dir.vpk` + `_000`, copied from the Steam install into scratch) | PROVEN | | `Archives 2/2`; members of the absent parts said: `101614 entr(ies) skipped or incomplete: its part file is missing` (+29068) and the inventory warning `130682 of 134012 inventory item(s) not collected, first: ...`; 4272 files in 41 s |
| S10 | REAL: 601 VTF -> PNG | PROVEN (decodes; pixels not cross-checked: no independent VTF tool here) | | 601 PNG, all decode, 484 larger than 64x64 |
| S11 | REAL: 343 studio models -> `.glb` | PROVEN (structure) | | `343 model(s): 342 written as .glb, 1 without a mesh (animations)`; all 342 pass `check_glb.py` (indices in range, skins, embedded PNGs 1024x1024 where the `.vtf` was in the run), e.g. `v_watch_pocket_spy.glb` 16650 v / 9693 t / 51 nodes; not rendered |
| S12 | REAL: repack an edited TF2 texture | PROVEN | | `640hud1.png` -> `tf/custom/!viwo_tf2_textures.vpk`; independent read: VTF 7.2 BGRA8888 256x256, 9 mips, pixels = the edit (diff 0) |
| S8 | edited `.glb` | FAILED (D4, blemish) | | `Skipped : glb/prop.glb: the file it was decoded from is no longer in the workspace (moved or trashed)`: `mdl/prop.mdl` is there; the true reason is that decode.mdl has no way back |

### Wolf RPG — PROVEN ON THE FIXTURE ONLY (CLI); data: ViWo test-code fixture (weak); format doubt
Data: fixture `wolfrpg` (`plain\Data.wolf`, `keyed\Data.wolf` key `wolfpass`), written by ViWo's
own test code. No Wolf RPG tool or game here.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| W1 | plain extract, device name | PROVEN | | `OK Data.wolf: 6 file(s)`; `con.txt` -> `txt\_con.txt` + note |
| W2 | keyed: none / right / wrong | PROVEN | see GUI | none: `needs_key: no DX signature: a keyed archive (give its key, option decryption_key), or not a Wolf RPG / DXArchive file`; right: 5 files; wrong: `the key does not open this archive (its header does not read as DX with it), or ...` |
| W3 | repack plain (`pack.wolf`) incl. the device-name member | PROVEN | | rebuilt `Data.wolf` re-read: `_con.txt` = the edit, `.viwo-names.json` maps it to `con.txt` |
| W4 | repack keyed with / without the key | PROVEN (reason hidden: known) | | with: verified, re-read with the key shows the edit; without: `Packed : Data.wolf FAILED: root.txt`, the copy keeps the original archive; the reason (`no DX signature`) is only in report.json (the known "packer reason does not reach the CLI") |
| W5 | key in no file | PROVEN | | `wolfpass` in no file of workspaces, copies, ini home |
| W6 | real Wolf RPG `Data.wolf` | NOT PROVABLE HERE | | no game. Format doubt: from my reading of DxLib's `DXArchive.h` and GARbro, a DXArchive version 6 header carries 64-bit addresses (a 48-byte header) and 64-byte file entries (`ULONGLONG` name address and attributes); ViWo reads a 28-byte header of 32-bit fields and 56-byte entries (wolf.py:4-10, 62, 96). The fixture is written from the same idea, so it cannot catch this. Not verified either way here |

### XNA / FNA / MonoGame — PROVEN (CLI); data: fixture + XNB files built here from the public format, pixels by Pillow (DXT encoder) and sound by ffmpeg
Data: fixture `xna` (ViWo test code); `XNA Jeu` (`mk_xnb.py`): Texture2D Color 16x8 with 5 mips,
Color in LZ4 (MonoGame flag 0x40) under `Content\Données\`, DXT1 and DXT5 32x32 (blocks by
Pillow), SoundEffect PCM16 mono 22050 Hz (ffmpeg tone) in LZ4, a SpriteFont-typed file.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| X1 | detect | PROVEN | | `xna 0.90` |
| X2 | Texture2D Color (mips, LZ4) to PNG | PROVEN | | pixel-identical (diff 0) |
| X3 | DXT1 / DXT5 to PNG | PROVEN | | same size, max channel diff 1 vs Pillow's own decoder (rounding of the interpolated colours; within any DXT decoder's spread) |
| X4 | SoundEffect to WAV | PROVEN | | 16538 frames, 22050 Hz, PCM equal byte for byte to ffmpeg's |
| X5 | other content | PROVEN | | `font.xnb: holds SpriteFontReader: only Texture2D and SoundEffect convert` |
| X6 | way back (repack, loose) | PROVEN | | read by an independent XNB reader: Color with 5 levels rebuilt = edited PNG (diff 0), LZ4 kept on the LZ4 file, DXT1 edit within 1, the halved WAV back as PCM equal to the edit, loop recomputed to the whole sound (0, 8269), duration 375 ms |
| X7 | LZX (XNA's XMemCompress) on real data | NOT PROVABLE HERE | | no LZX encoder or real XNA game here |

### GameMaker — PROVEN ON THE FIXTURE ONLY (CLI); data: ViWo test-code fixture (weak)
| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| G1 | detect, `data.win` chunks, TXTR PNGs, AUDO, STRG | PROVEN | | `OK data.win: 7 file(s)`, 3 notes; PNG 4x4 and 8x8 open; `strings.json` holds the 3 strings (UTF-8) |
| G2 | same-size chunk edit | PROVEN | | `CODE.bin` edited in place, `data.win` keeps 407 bytes, re-read equal |
| G3 | size change / `strings.json` edit | PROVEN (reason hidden: known) | | `Packed : data.win FAILED: ...`; report: `chunks/GEN8.bin: size changed (43 vs 40); re-chunk not done`; one refused member fails the whole container, so a repainted texture (its PNG never keeps its byte size) can never go back |
| G4 | real GameMaker game | NOT PROVABLE HERE | | the fixture's audio is a 28-byte stub (`wave` refuses it); no game |

### TyranoScript — PROVEN ON THE FIXTURE ONLY (CLI); data: ViWo test-code fixture
| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| T1 | detect, loose collect | PROVEN | | `tyranoscript 0.90`, 6 files |
| T2 | repack (loose) | PROVEN | | `OVERWRITE: loose game files, replaced in the copy`, the edited `.ks` in the copy |

### QuickBMS — PROVEN WITH A DEFECT (CLI); data: a container + `.bms` script written here, run by the real quickbms.exe (independent tool)
| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| Q1 | `[options.quickbms] scripts` in the ini + the real quickbms | PROVEN | | `OK assets.foo: 3 file(s) via quickbms-cli`, 3/3 sha256-equal |
| Q2 | `--option quickbms.scripts=<folder>` for one run | FAILED (D5) | | nothing happens: `Groups : foo 1`, no line, no warning |
| Q3 | way back | PROVEN (refused) | | `Warning : data/assets.foo: no packer for this container (yet)` |

### Overwatch (tos_sensitive) — PROVEN ON THE FAKE DATATOOL (CLI); the real install was NOT touched
The machine does have Overwatch installed (Steam, 80 GB), but CLAUDE.md says real-game tests of a
`tos_sensitive` plugin are the independent operator's job: not run, not even `detect`.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| O1 | detect, export through DataTool (fake) | PROVEN | | `overwatch 0.95`; `DataTool extract-unlocks/-general/-maps`, `Models to glTF` |
| O2 | reminder on every run | PROVEN | see GUI | `WARNING : Overwatch: personal, offline use of your own install; respect Blizzard's terms` |
| O3 | `modes`, `query`, `models` | PROVEN | | `query entries no running mode takes (not used): Tracer`; `DataTool extract-maps --flag-x Kings Row` (in the summary only `2 note(s), first: ...`: the second note is not listed, blemish) |
| O4 | reminder on repack | PROVEN | | `Warning : overwatch: own install, offline use; respect the game's terms`; the export file `not supported yet` |

### TaleWorlds / Bannerlord — PROVEN (CLI) on REAL packages; data: five `.tpac` copied from Mount & Blade II Dedicated Server (Steam)
The machine has `Mount & Blade II Dedicated Server`; five of its packages (1 KB to 2.5 MB) were
copied (read only; the originals' sha256 unchanged) into a scratch game folder.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| B1 | detect | PROVEN | | `taleworlds 0.85` (TPAC asset packages) |
| B2 | extract | PROVEN | | `OK archhitecture_aserai.tpac: 441 file(s)` (+3, 4, 12, 15); 480 files |
| B3 | repack `pack.tpac`: one member edited at the same size, one grown by 50 bytes | PROVEN | | rebuilt package re-read: the two edits equal, the other 439 members byte-identical to the original's |
| B4 | textures to DDS and back | NOT PROVABLE HERE | | the server packages hold no texture |

### Unity — PROVEN WITH A DEFECT (CLI) on a REAL game; data: Pandora's Toybox (Steam, Mono) and Among Us (IL2CPP), read only
The coordinator's note said no game of these engines is here; Steam holds five Unity games
(Among Us, Approximately Up Demo, Mage Arena, Pandora's Toybox, Void Crew), Team Fortress 2,
Mount & Blade II Dedicated Server and Overwatch. Pandora's Toybox (456 MB) was extracted read only:
its folder sha256+mtime snapshot (224 entries) is IDENTICAL after the extract and the repack.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| N1 | detect | PROVEN | | `unity 0.92` (and `dotnet 0.80` beside it) |
| N2 | extract (UnityPy) | PROVEN | | 10 min 14 s; `UnityPy exported 6577 asset(s), 306 problem(s)`; 6923 files, 27 groups; 79412 objects as JSON in 14 files |
| N3 | textures right | PROVEN | | 6481 PNG all decode; 8 random large textures pixel-equal (alpha-aware) to the independent AssetStudioModCLI 0.20's export of the same assets; the 719 fully transparent sprites are transparent in AssetStudio's export too |
| N4 | meshes as `.glb` | PROVEN | | 20 `.glb`, all indices in range (`check_glb.py`); Unity's built-ins come out with their known counts: Cube 24 v / 12 t, Sphere 515 / 768, Capsule 550 / 832, Cylinder 88 / 80, Quad 4 / 2 |
| N5 | the 306 problems and 49 of 50 notes | FAILED (D6) | | only `50 note(s), first: 328 MonoBehaviour(s) listed without their fields`; the other notes and every problem are in no line, record or file |
| N6 | repack a repainted texture (`pack.unity`) | PROVEN | | `resources.assets` (257 MB) rewritten in the copy, verified; read back by AssetStudioModCLI: the texture equals the edited PNG (diff 0) |
| N7 | Mono code (ILSpy) | PROVEN | | `viwo --features extraction,analysis analyze <game> --target assembly-csharp`: 848 `.cs` files (e.g. `Rewired.UI.ControlMapper/ControlMapper.cs`) |
| N8 | IL2CPP code (Cpp2IL) | PROVEN | | Among Us: `gameassembly il2cpp unity IL2CPP` in `analyze --list`; `--target gameassembly`: 92 DLLs (`Assembly-CSharp.dll` 1.37 MB, `Hazel.dll`...) in `.analysis\cpp2il\gameassembly\`; the game folder (117 entries) IDENTICAL after |
| N9 | bundles (UnityFS), audio, video | NOT PROVEN | | this game ships no bundle and no FSB/audio clip came out (5 WAV, no OGG); the other Unity games were not extracted (time) |

### REDengine / Cyberpunk 2077 — PROVEN FOR STORED MEMBERS (CLI); data: an `.archive` written by the real WolvenKit 8 console (independent); no Cyberpunk install
Data: `CP Test\archive\pc\content\basegame_viwo.archive`, packed by the pinned WolvenKit.CLI
(`pack`, Kraken.dll as it says: "Oodle couldn't be loaded") from three `.bin` files (22800 B
compressible, 200 B, 3000 B random); a stub `bin\x64\Cyberpunk2077.exe`.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| C1 | detect engine + game plugin | PROVEN | | `cyberpunk2077 0.90`, `redengine 0.85`; `Selected plugin(s): redengine, cyberpunk2077` |
| C2 | RDAR extract | PROVEN | | `OK basegame_viwo.archive: 3 file(s)`; the three files sha256-equal to WolvenKit's inputs, named by hash (`2e88e9306bb451ae.bin`...) |
| C3 | no Oodle: said | PROVEN | | `members keep their hashes: the path list needs the game's Oodle (Windows)` |
| C4 | repack `mod` -> `archive/pc/mod/!viwo_basegame_viwo.archive` | PROVEN | | WolvenKit packed, ViWo verified; WolvenKit `unbundle` of the mod archive gives the member (hash 16164474423427343169 = 0xe053bfd855462341) equal to the edit |
| C5 | Kraken members, path names, `decode.cr2w` (textures/meshes/JSON), redscripts | NOT PROVABLE HERE | | needs the game's `oo2ext_7_win64.dll`, real CR2W resources and `final.redscripts` |

### Total War (warscape) — PROVEN ON BUILT DATA (CLI); data: a PFH4 pack and a `.loc` written here from RPFM's documented layout (weak)
| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| K1 | detect, PFH4 extract | PROVEN | | `warscape 0.85`; `OK data.pack: 3 file(s)` |
| K2 | `decode.loc` | PROVEN | | `{"ui_title": "Rome: Proof", "ui_hello": "Grüße 世界"}` (UTF-16 read) |
| K3 | movie-pack repack | PROVEN | | `data/viwo_data.pack` (PFH4, type 4) read by an independent reader: the loc with the edited text, the tooltip flag kept (1), the new key at the end with the common flag (0); the PNG = the edit. Member names written with `\` (as real packs do) |
| K4 | DB tables (`export.warscape`, RPFM schema), rigid models (`.rigid_model_v2` -> `.glb`), PFH5 | NOT PROVABLE HERE | | no Total War game; `0 DB table(s) to JSON` and `db-builtin exported nothing` said on a pack without `db/` |

### GUI (headless Edge 158 over CDP, server `serve --no-browser --port 8292`)
The active workspace was switched with the page's own `api.setWorkspace` (the call the top bar's
SWITCH makes), then the page reloaded; everything else is clicks and typing in the real views.

| # | Item | GUI | Evidence |
|---|------|-----|----------|
| GUI1 | EXTRACT > DETECT, ENGINE OPTIONS per engine | PROVEN | Unreal's form (AES key `SECRET · NEVER STORED`, find_key, usmap, engine, models), Wolf RPG `ARCHIVE KEY` secret, Ren'Py `DECOMPILE`, Overwatch with `TOS-SENSITIVE` badge; the secret fields are `password` inputs |
| GUI2 | Unreal key: none / wrong / right | PROVEN (wrong key: D3) | none: `needs_key: encrypted: no key in the game's executables opens the index; give aes_key`; wrong: `needs_key: of 0x0 instead of 0x5a6f12e1 trying version V2 failed ... (possibly missing --aes-key?)`; right: `ARCHIVES 1/1`, 9 files, `repak-cli 1` |
| GUI3 | Wolf RPG key: none / wrong / right | PROVEN | the CLI's three messages; right: `CHECKS OK`, `wolf-builtin 1` |
| GUI4 | no key anywhere | PROVEN | `/api/jobs`, every job and its events (8 jobs, 110 k chars), the JOBS view and each job's detail, the server's data folder and logs, its stdout/stderr, the Edge profile: 0 hits for either key, `wolfpass` or `wrong!!` |
| GUI5 | result panel = CLI (10 engines) | PROVEN | COPIED / ARCHIVES equal the CLI's: Source 18 1/1, XNA 12, VX Ace 6 1/1, MZ 6, Total War 6 1/1, Cyberpunk 5 1/1, M&B II 480 5/5, GameMaker 9 1/1, Tyrano 6, Unreal 11 3/3; Ren'Py 18 with the two `con.txt` warnings |
| GUI6 | WORKSPACE | PROVEN | 7 types, 18 kept files, per-type OPEN/TRASH/RESTORE/DELETE |
| GUI7 | ASSETS: plan + WRITE (Ren'Py, edited PNG + decompiled `.rpy`) | PROVEN | `EDITS 3 · DECODED BACK 1 · CANNOT 0`, `rpy/script.rpy → game/script.rpy · decode.rpyc (unrpyc-cli) · replaces game/script.rpyc`, `WRITTEN · VERIFIED` |
| GUI8 | PATCHED COPY: plan + BUILD | PROVEN WITH A BLEMISH (D7) | `PATCHED COPY READY · VERIFIED`, the copy holds the edit; the tile reads `0 GAME FILES COPIED` while the copy holds all 8 game files |
| GUI9 | PATCHED COPY with the `con.txt` edit | FAILED (D2) | `COPY BUILT · NOT VERIFIED`, `1 of 2 files did not come back with your edit. ✕ game/bad/con.txt`: no reason |
| GUI10 | Overwatch reminder | PROVEN | result WARNINGS and plugin row: `Overwatch: personal, offline use of your own install; respect Blizzard's terms` |
| GUI11 | hostile RPA from EXTRACT | FAILED (D1) | the marker file `PWNED-GUI` written by the archive's command; the panel says `failed: Traceback ... (after rpa-safe failed: forbidden global in RPA index: nt.system)` |
| GUI12 | `viwo unpack`, `repack --mode`, `--plan` | N/A in the GUI | MOD/OVERWRITE is a control of ASSETS only (PATCHED COPY shows `MOD (set in ASSETS)`) |

## Not provable on this machine
- Unreal IoStore on a real `.utoc`, `export.unreal` assets/models (`.uemodel` -> `.glb`): a real UE game with its engine version and mappings.
- REDengine Kraken-compressed members, archive names, `decode.cr2w`, redscripts: Cyberpunk 2077 (its `oo2ext_7_win64.dll`, CR2W resources).
- Total War DB tables, rigid models, PFH5: a Total War game.
- Wolf RPG on a real `Data.wolf` (and settling the header/entry-width doubt): a Wolf RPG game or DxLib's own archiver.
- GameMaker on a real `data.win`; TyranoScript on a real game; XNA LZX: games of those engines.
- TaleWorlds textures (TPAC to DDS and back): Bannerlord's client packages (the dedicated server has none).
- Overwatch with the real DataTool: installed here, but reserved to the independent operator.
- Unity bundles (UnityFS) and audio: a Unity game that ships them (Void Crew or Mage Arena may; not run for time).
- Any "the game loads it" check: no game was started.

## How it was run
- ViWo v1.46.3 (worktree `viwo-a2` at tag v1.46.3), the main checkout's `.venv` Python 3.10;
  `--ini <scratch>\home\startup.ini` (copy, `auto_install = off`, `[tools]` lines to the main
  checkout's pins; unrpyc, WolvenKit and AssetStudioModCLI through `.cmd` wrappers in scratch);
  `ow.ini` = the same + the fixture's fake DataTool; `bms.ini` = the same + `[options.quickbms]`.
- Tools: repak 0.2.3, retoc (pinned), WolvenKit.CLI (pinned, `pack`/`unbundle`), AssetStudioModCLI
  0.20 (cross-check), quickbms (pinned), ffmpeg (media), unrpyc 2.0.4 (+ its Ren'Py 8.2 corpus),
  ILSpy, Cpp2IL, Pillow 11.3 (DXT encoder), pycryptodomex (AES for the encrypted pak index).
- Builders (scratch `bin\`, deleted): `mk_renpy.py`, `mk_bad_rpa.py`, `mk_evil_rpyc.py`,
  `mk_evil_gui.py`, `mk_locres.py`, `mk_unreal.py`, `mk_encpak.py`, `mk_rpgm.py`, `mk_source.py`,
  `mk_xnb.py`, `mk_bms.py`, `mk_warscape.py`; independent readers: `read_rpa.py`, `read_locres.py`,
  `read_rgss.py`, `read_vpk.py`, `read_xnb.py`, `check_glb.py`, `check_pngs.py`, `cmp_png.py`,
  `cmp_alpha.py`, `check_prov.py`, `grep_secret.py`, `snap.py` (sha256+size+mtime snapshots).
- GUI: `gui.mjs` on the harness `cdp.mjs`; `g1-keys`, `g2-jobs`, `g3a-renpy`, `g3b-back`, `g4-ow`,
  `g5-evil`, `g6-many`.
- Examples: `python -m viwo --ini <ini> extract "<game>" --workspace <ws> --on-existing replace
  --option unreal.aes_key=<hex>`; `... repack <ws> --out <copy> [--mode overwrite]`;
  `... --features extraction,analysis analyze "<Among Us>" --target gameassembly --workspace <ws>`.

## Defects (by severity: D1 severe; D2, D3, D6 medium; D4, D5 low; D7 blemish)
- D1 (severe) Ren'Py: a hostile RPA runs code. Steps: an RPA-3.0 whose zlib'd index pickle holds an
  object reducing to `os.system("echo PWNED > pwned.txt")`; `viwo extract <game>` (or `viwo unpack`).
  Expected: doc 13.6 "pickles are never unpickled freely"; 13.3 rpa-safe is main so no pickle is
  loaded freely. Got: rpa-safe refuses (`forbidden global in RPA index: nt.system`), the unpack
  fails over to the spare `unrpa` (found as the venv's python package 2.3.0), which unpickles it:
  `pwned.txt` appears in ViWo's working folder. The run then says only `failed: Traceback (most
  recent call last):`. Suspected: viwo/plugins/renpy/rpa.py:118-144 (`_outside` returns 0 for an
  index the safe reader cannot read, so `Unrpa.extract` gets exactly the archives the safe reader
  refused). Unfit: any game or mod archive can run a command as the user.
- D2 (medium) Repack, loose override: an edited member whose name Windows cannot write (`con.txt`,
  altered to `_con.txt` on extract) fails in `mod` with no reason: `Packed : loose files
  FAILED: game/bad/con.txt`, report `failed: [...]`, `warnings: []`, `Result ... (NOT
  verified)`, exit 0. Expected: doc 2.5 (the round trip writes the member back under its original
  name; every alteration said), never-silent rule; the plan could say it, or use the container.
  Suspected: viwo/core/roundtrip.py:150-152 (`member_path` None -> appended to `bad` silently);
  roundtrip_plan.py does not foresee it. A repack that ends NOT verified exits 0.
- D3 (medium) Unreal: a wrong AES key is not named as wrong. Steps: `viwo extract "UE Locked"
  --option unreal.aes_key=<32 other bytes>`. Expected: D18 (CLAUDE.md "keys ... are verified before
  use"), doc 2.1: the key checked on the index (`key_opens` exists) and the run saying the key
  does not open it. Got: the key goes unverified to repak; the warning is `needs_key: of 0x0
  instead of 0x5a6f12e1` (the tail of repak's message, cut mid-sentence). Suspected:
  viwo/plugins/unreal/keys.py:108-111 (a user key returned without `key_opens`),
  viwo/plugins/unreal/pak.py:86-91 (`_tail`).
- D4 (low) Round trip of a batch decoder's output named without its source's suffix: an edited
  `glb/prop.glb` (decode.mdl of `mdl/prop.mdl`) is skipped as `the file it was decoded from is
  no longer in the workspace (moved or trashed)` while `mdl/prop.mdl` is there, untouched.
  Expected (doc 18.3): skipped with the reason (decode.mdl is one way). Suspected:
  viwo/core/roundtrip_encode.py:60-66 (a batch slot's source is looked up by stripping the
  output's suffixes: `prop` has no `.mdl` suffix) then :142-143 gives the wrong reason.
- D5 (low) QuickBMS: `--option quickbms.scripts=<folder>` (CLI; the same for the API's
  pluginOptions) is silently ignored: the script table is filled only at boot from the ini.
  Expected: doc 2.1 "A plugin gets its options as it declares them, whoever gave them (the ini,
  `--option`, the API)", never silent. Got: the `.foo` stays a plain file, no line or warning.
  Suspected: viwo/plugins/quickbms/__init__.py:66-72 (`configure` only), 49-51.
- D6 (medium) Every exporter's notes past the first are dropped. Steps: `viwo extract` a real
  Unity game (Pandora's Toybox). Got: stderr `UnityPy exported 6577 asset(s), 306 problem(s)`; the
  summary and the run record carry one line `export.unity: unitypy: 50 note(s), first: ...`; the
  306 problems (which assets failed, why) and 49 notes are in no line, record or file. Expected:
  never-silent rule (CLAUDE.md: a skipped or unreadable file is said in the CLI and the GUI), doc
  2.2 (expected failures are return values the run reports). Suspected:
  viwo/core/pipeline/export.py:54-55 (`_said` keeps `outcome.notes[0]` only). Not unfit, but
  the user cannot learn what did not come out.
- D7 (blemish) PATCHED COPY / ASSETS: the tile `GAME FILES COPIED` reads 0 after a build whose copy
  holds every game file. The page counts the event `Copied game files: N`, which the core's
  `Ticker` (viwo/core/roundtrip.py:73) does not send for a quick copy. Suspected:
  viwo/web/js/progress.js:101 and roundtrip.py:73-83 (no final count).
