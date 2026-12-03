# Engine plugins, first half: proof at v1.46.3 (2026-12-03)

Scope: what each engine plugin of the first half gets out of a game of its engine and what goes
back: Doom (WAD), AGS (CLIB), Bethesda (BSA/BA2, NIF to .glb), Defold (arci/arcd), GameMaker
(FORM data.win), Genie (DRS, SLP), Godot (PCK, .ctex/.stex, GDScript), KiriKiri (XP3), LÖVE
(love2d) and Kaitai (.ksy). Per engine: detection, every container and format the plugin claims
(doc 2.7, 13.3, 18.3/18.4, CONFORMANCE), the decoded outputs opened and checked, what is skipped
or one-way, and the way back (edit, `viwo repack`, rebuilt container re-extracted). CLI and GUI.
Out of scope: the other engines and the desktop-application plugins (other agents).

Data kinds named per engine: **fixture** = written by ViWo's own test builders
(`sqc/fixtures/build_fixtures.py`, a weaker proof: reader and builder may share a wrong idea of
the format); **self-built** = bytes I wrote from the public format description, independent of
ViWo's builders but not of my reading of the format; **independent** = made by another
implementation (the engine's own tool, a pinned third-party tool, a library such as Pillow,
lz4, etcpak, texture2ddecoder); **real** = a real game's files (only Freedoom is on this machine).

## Verdict
**PROVEN WITH DEFECTS.** CLI: every engine detects, extracts and decodes correctly on the data
at hand, and the way back works for Doom, AGS, Bethesda, Defold, Genie, KiriKiri, LÖVE and
plain Godot PCKs; it fails for encrypted Godot PCKs and for any Godot member with a non-ASCII
name, loses GameMaker QOI texture pages silently, and the CLI hides every packer's failure reason
and exits 0 on a failed repack. GUI: EXTRACT, WORKSPACE, ASSETS and PATCHED COPY give the same
results as the CLI byte for byte and show failure reasons the CLI hides; Godot's `recover`
toggle does nothing. Only Doom rests on real game data (and its patched copy ran in Chocolate
Doom); every other engine rests on fixtures, my own format-built data, or files from
independent tools. Per engine: "Per-engine verdicts" below.

## Set-up established so far
- Worktree `C:\Users\weel-\Desktop\Ideas\Apps\viwo-a1` at tag `v1.46.3` (`git describe`), clean
  apart from the evidence files of other features.
- Interpreter: main checkout's `.venv` (Python 3.10.6); `viwo info` reports `ViWo : 1.46.3`, so
  the worktree's package is the one run (cwd first on `sys.path` with `-m viwo`).
- Scratch: `C:\Users\weel-\AppData\Local\Temp\viwo-agent\viwo-a1\p04\` (the older folders in
  `...\viwo-a1\` are left from earlier sessions of other agents; not mine).
- Ini: `p04\home\startup.ini` = the worktree's `startup.ini` with `auto_install = off`,
  `av_exclusions = off`, port 8291, workspace/logs/temp under `p04\data\`, plus a `[tools]` line
  for every pinned tool of the main checkout's `third_party\` (from
  `build_fixtures.py --tools-from`).
- Fixtures built: `build_fixtures.py --out p04\sqc --only godot doom kirikiri bethesda ags
  defold gamemaker love2d kaitai --tools-from <main checkout>`. There is **no genie fixture** in
  the builder's list (`--list`): Genie data has to be self-built. There is no NIF fixture either.
  `real-containers\godot\data.pck` is written by the real GodotPckTool (independent).
- Fixtures are tiny (27 B to 5 KB per container): thin data for every engine but Doom (Freedoom).
- Bindings seen in `viwo info`: unarchive.wad wad-builtin, unarchive.clib clib-builtin,
  unarchive.bsa/ba2 bsa-/ba2-builtin, decode.nif nif-builtin, unarchive.arci arci-builtin,
  unarchive.gamemaker gm-builtin, unarchive.drs drs-builtin, decode.slp slp-builtin,
  unarchive.pck gdre-tools (spare godotpcktool), export.godot gdre-recover, decode.ctex
  ctex-builtin, analysis.gdscript gdre-decompile, unarchive.xp3 (xp3-builtin),
  unarchive.love love-zip, decode.kaitai_wav kaitai-wav; packers pack.wad wad-writer, pack.clib
  clib-writer, pack.bsa/ba2 loose-override, pack.arci arci-writer, pack.gamemaker gm-writer,
  pack.drs drs-writer, pack.pck godotpcktool-pack, pack.xp3 xp3-writer, pack.love love-pack.

## Code read (not run) so far, with points to test
- doom (`wad.py`, `lumps.py`, `pack.py`): duplicate lump names are written with
  `next_free` (`NAME__1`), and `pack.members` assumes the same scheme; pictures taller than 254
  px cannot be written back (`pack.py:81`, "not written yet"); lump names are cleaned by a regex,
  not through `contracts.workspace.Names` (device names such as `CON` not handled there).
- ags (`clib.py`, `pack.py`): versions 6, 10, 11, 15, 20, 21, 30; a rebuilt library keeps its
  table byte for byte but for offsets/sizes.
- bethesda (`archives.py`, `nif.py`, `nifmodels.py`, `partition.py`): `partition.py` says
  "Tests only: no real NIF has been read".
- defold (`__init__.py`, `archive.py`, `crypt.py`): `_keys` tries the user's key, then the
  built-in default: to test whether a wrong user key is said or silently replaced by the default.

## Doom (WAD)
Data: **real** (Freedoom 1 and 2, `Test-games\freedoom`, 3,109 + 3,560 lumps), the fixture
(`sqc\doom`), and a **self-built** IWAD (`mkwad.py`: a 250-px picture, two lumps named DUPE, lumps
named CON and AUX, a sprite namespace) in a folder named `doom edge ü` (space, non-ASCII).
The outputs were checked by **my own decoder** (`doomcheck.py`, written from the picture/flat/DMX
descriptions, not ViWo's code): independent of ViWo's reader.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| D1 | detect: IWAD 0.90 with evidence; fixture IWAD+PWAD | PROVEN | (below) | `doom 0.90 IWAD (Doom engine game data)` |
| D2 | extract Freedoom: every lump out | PROVEN | (below) | `OK freedoom1.wad: 3109`, `freedoom2.wad: 3560`, 21 s; 6,679 provenance lines, 4,101 files (identical content stored once) |
| D3 | pictures, flats, sounds decoded right (independent decoder) | PROVEN | - | freedoom2: 1,349 sprites, 1,052 patches, 333 graphics, 240 flats: pixels and grAb offsets equal; 109 DMX sounds: WAV 8-bit mono at the lump's rate, samples equal; 35 MIDI, 119 raw lumps byte-equal. 0 problems (1 name my checker could not map: `VILE\0` -> `VILE_0`) |
| D4 | fixture: IWAD, PWAD, broken WAD said | PROVEN | - | `FAILED broken.wad: WAD directory lies outside the file`, run succeeds, 13 files |
| D5 | `raw_lumps` option; bad value refused | PROVEN | (below) | 13 files with raw `.lmp` copies; `raw_lumps=maybe` -> `viwo: invalid_request: option doom.raw_lumps is on or off, not 'maybe'`, exit 2 |
| D6 | `viwo unpack` one WAD; no spare; non-empty out; broken WAD | PROVEN | N/A | 3,560 files; `unarchive.wad has no spare backend` exit 1; `is not empty` exit 3; broken: exit 1 with the cause |
| D7 | round trip on Freedoom: TITLEPIC (off-palette colour), a flat and a sprite in both WADs, a sound replaced by a 16-bit stereo 22 kHz WAV, a map lump byte | PROVEN | (below) | plan 4+4 members; `Packed : freedoom1.wad verified`, `freedoom2.wad verified`; `wadcmp.py`: same 3,163/3,610 lumps in the same order, only the edited lumps changed; re-extracted: pixels = the edit mapped to the nearest palette colour, (250,5,5) -> (255,0,0); PLAYA1 offsets (18,54) kept though Pillow dropped grAb; DSPISTOL now DMX 22,050 Hz, 11,025 samples + 32 pads |
| D8 | game folder untouched | PROVEN | | `hashdir.py --check`: 55 files, 0 differ after extract, unpack, repack |
| D9 | duplicate lump names, paths with space and `ü` | PROVEN | - | `DUPE.png`, `DUPE__1.png`; the edit of `DUPE__1` lands in the second DUPE lump only |
| D10 | a picture taller than 254 px goes back | FAILED (refused, reason hidden) | | see defects 1 and 2 |
| D11 | lumps named `CON`/`AUX` | FAILED | | see defect 3 |
| D12 | an edited raw-lump copy (`raw_lumps`) goes back | FAILED (refused) | | see defect 4 |
| D13 | the mod form | doc wrong | | see defect 5 |
| D14 | the game loads the change | PROVEN (real engine) | (GUI-built copy) | Chocolate Doom 3.1.0 (`Test-games\chocolate-doom\engine`, config/savedir pointed into the scratch, engine folder 0 differ after) on the copy ASSETS wrote: the repainted TITLEPIC (red box) is drawn (`shots\doom1-title.png`), and the demo shows the blue square of the edited FLOOR0_1 on the floor, absent in the same frame of the original WAD (`doom1-game.png` vs `doom1-orig.png`) |

## Godot (PCK, .ctex, GDScript)
Data: **independent** PCKs written by the pinned **GDRE Tools 2.7.4** (`--pck-create`, PCK v2
engine 4.3.0, PCK v1 engine 3.5.0, and one encrypted with a 64-hex key), from a project folder of
mine (`mkgodot.py`): `icon.png`, `notes.txt`, `main.gd`, `données/été.txt` (non-ASCII path), and
seven imported textures whose `.ctex` header I wrote from Godot's CompressedTexture2D layout with
payloads made by **Pillow** (PNG, lossless WebP, raw RGBA8) and **etcpak** (DXT1 with 7 mip
levels, BC3, BC7, ETC2), the block data checked first with **texture2ddecoder** (max diff 10-19
vs the source picture, so channel order and data are right). Embedded: that PCK appended to a
stub as Godot does (REL_FILEBASE flag, size, `GDPC`); GDRE's own `--embed` wrote a plain PCK and
GDRE refuses my stub ("EXE does not have an embedded pck"), so the embedded case is self-built.
A `.gdc` compiled by GDRE (`--compile --bytecode=4.3.0`). No real Godot game here.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| G1 | detect + extract PCK v2 (real GDRE main) | PROVEN | (below) | `OK Game.pck: 13 file(s) via gdre-tools`; groups ctex 7, gd 1, png 9, txt 2; `txt\été.txt` content intact |
| G2 | PCK v1 (Godot 3) and the PCK embedded in an executable | PROVEN | | v1: 13 files; embedded: `OK Game.exe: 13 file(s)` (ViWo carves the chunk to a temp file, GDRE reads it) |
| G3 | `.ctex` decoded right | PROVEN | | `ctexcmp.py`: PNG, WebP, RGBA8 pixel-exact to the source; DXT1 max diff 1, BC3 1, BC7 0 vs texture2ddecoder's decode |
| G4 | ETC2 texture named, not silent | PROVEN | | `1 file(s) could not be decoded by decode.ctex: ... Godot image format 30 (ETC2): no ETC2 decoder in ViWo` |
| G5 | encrypted PCK: right key | PROVEN | (below) | `OK data.pck: 13 file(s) via gdre-tools`; record `"encryption_key": "<secret>"` |
| G6 | encrypted PCK: no key, wrong key, malformed key | PROVEN WITH DEFECT | | nothing comes out, `needs_key`, exit 0; message see defect 6 |
| G7 | the key in no file or log | PROVEN | (below) | the 64-hex right and wrong keys found in no file under the scratch (workspaces, records, stderr captures); records hold `<secret>`. Note: the key is on GDRE's command line (`--key=`) while it runs (visible to local processes), masked in the relayed output |
| G8 | round trip: notes.txt and six edited texture PNGs back through `decode.ctex` and `pack.pck` (real GodotPckTool 2.3) | PROVEN | (below) | plan names each `png/tex_*.png -> .godot/imported/tex_*.ctex (decode.ctex)`; `Packed : Game.pck verified`; independently: GodotPckTool lists the new PCK, GDRE extracts it, my parse + Pillow/texture2ddecoder read each new `.ctex`: header kept, same image fields, tags `PNG `/`WEBP` kept, DXT1 7 levels and same size, every edit visible (corner colours), max diff vs the edited PNG 0 (PNG/WebP/RGBA8), 1 (DXT1, BC3), 29 (BC7 mode 6, inside doc 18.3's bound) |
| G9 | an edited file with a non-ASCII name | FAILED | | defect 7 |
| G10 | encrypted PCK way back with the right key | FAILED | | defect 8 |
| G11 | embedded PCK way back | said, not done | | plan: `Warning : Game.exe: no packer for this container (yet)`, nothing written, exit 0 (doc 2.7/18.4 do not say embedded PCKs have no way back) |
| G12 | `recover` option (export.godot, GDRE `--recover`) | ini: PROVEN; `--option`: FAILED | | defect 9 |
| G13 | GDScript `.gdc` decompiled (`viwo analyze`, features `analysis`) | PROVEN | not done | target `gdscript` listed; bytecode found from the header (`1/1 scripts, bytecode 4.3.0`); `main.gd` equals the source line for line |
| G14 | game folder untouched | PROVEN | | `hashdir.py --check` 0 differ |

## Defold (game.arci / game.arcd / game.dmanifest)
Data: the **fixture** (`sqc\defold\plain`, `encrypted`: built by ViWo's test code), and a
**self-built** copy of the encrypted fixture re-keyed with a custom key `MyGameKey-2026`
(`defoldkey.py`: my own XTEA-CTR from the public description; it decrypted the fixture's resource
with the built-in key to `-- lua source`, checked by the `lz4` package inflating it to its declared
size). Read back by **my own** arci/arcd parser + XTEA + `lz4` (`defoldread.py`). No real Defold
bundle here (CONFORMANCE's real-data pass used an official example, deleted since).

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| F1 | detect 0.90 (bundle + manifest) | PROVEN | (below) | `Defold bundle (game.arci, game.arcd), Defold manifest and project settings` |
| F2 | extract plain (LZ4) and encrypted (built-in key) | PROVEN (fixture) | | `txt\title.txt` = `Jumper`; `luac\enc.luac` = `-- lua source`, four `local x = 1` |
| F3 | custom key: none / wrong / right | PROVEN | (below) | none and wrong: `1 encrypted resource(s) not decrypted (no verified key: neither decryption_key nor the engine's default verifies): enc.luac`; right: `OK game.arci: 2 file(s)`, `enc.luac` decrypted; record `"decryption_key": "<secret>"`; neither key in any file of the scratch |
| F4 | a wrong user key on a bundle the built-in key opens | FAILED (silent fallback) | | defect 10 |
| F5 | round trip with the custom key: an encrypted LZ4 script grown 71 -> 661 bytes and a plain text grown 10 -> 37 bytes | PROVEN | (below) | `Packed : game.arci verified`; independent read: version 6, header MD5 = MD5 of the rest, the script LZ4 (50 bytes) and XTEA with the custom key decrypting to the edit, the text stored at the next 4-aligned offset (52); `game.dmanifest` and `game.projectc` byte-identical |
| F6 | an encrypted edit with no key / a wrong key refused by name | PROVEN (in report.json); CLI hides it | | `game.arci: encrypted, not written back (no verified key: ...): enc.luac` only in report.json (defect 1); the unencrypted edit of the same bundle is not written either; exit 0 (defect 2) |
| F7 | `.arcd`, `.dmanifest` not collected | noted | | `4 collected from 6 scanned`: claimed suffixes, read with their `.arci`; the workspace has `arci\game.arci` only |

## AGS (CLIB)
Data: the **fixture** (`sqc\ags\game`: a v21 library behind a stub exe, ViWo's test builder) and
**self-built** CLIB version 30 libraries (`mkags.py`, from AGS's multifilelib description):
`game1\game.ags` alone (a latin-1 name `café.txt`, an empty asset), `game2` a two-part library
(`game.ags` + `game.001` holding `speech.vox`), `game3` the library behind a 512-byte stub exe
with the 64-bit tail. Read back by **my own** v30 reader (`agsread.py`). No real AGS game here;
versions 6, 10, 11, 15, 20 not exercised (no data of them; the fixture covers 21).

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| A1 | detect: packfile alone / behind the exe | PROVEN | (below) | `0.90 AGS packfiles (CLIB), AGS setup and runtime files`; `AGS packfile behind the game's executable` |
| A2 | extract v21 behind exe, v30 alone, v30 multi-part, v30 behind exe | PROVEN | | fixture `OK Quest.exe: 2 file(s)` (`crm\room1.crm`, `dta\game28.dta`); game1 3 files incl. `txt\café.txt` and the 0-byte `dat\empty.dat`; game2 4 files, `game.001` said: `part 1 of a multi-file library: its assets come out with the first`; game3 3 files; sizes and bytes as written |
| A3 | round trip, multi-part: `speech.vox` (in `game.001`) grown, `café.txt` edited | PROVEN | (below) | `Packed : game.ags verified`, `note: 1 edited asset(s) moved from another part into this one`; my reader: `speech.vox part 0 size 139` = the edit, `café.txt` = the edit, `room1.crm` unchanged, `game.001` byte-identical (left as it is, as doc 18.4 says) |
| A4 | round trip behind the exe (v30) and v21 (fixture) | PROVEN | | game3: the 512 stub bytes kept, tail kept, `room1.crm` = the edit, others unchanged; fixture v21: `Packed : Quest.exe verified` |
| A5 | game folder untouched | PROVEN | | `hashdir.py --check`: 9 files, 0 differ |

## KiriKiri (XP3)
Data: the **fixture** (`sqc\kirikiri\plain`, `mixed` with one encrypted entry) and a
**self-built** XP3 (`mkxp3.py`, from the public description): the version-2 header (0x17
redirect), a stored (not zlib) index, a two-segment file (zlib + raw), a Japanese file name
(`image/背景.png`), the same name `logo.png` in two folders, `krkr.exe`. Read back by **my own**
XP3 reader (`xp3read.py`, adler32 checked). No KiriKiri game here (CONFORMANCE's real pass used a
test game, not on this machine).

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| K1 | detect | PROVEN | (below) | `0.90 XP3 archives, KiriKiri runtime` |
| K2 | extract: plain, encrypted entry named, v2 header, stored index, two segments, Japanese name, same name twice | PROVEN | | fixture as SQC-EXT-12 (`1 encrypted entries skipped (game-specific cipher)`); mine: `OK data.xp3: 4 file(s)`, `ks\first.ks` 28 bytes = both segments joined, `png\背景.png`, `png\logo.png` + `png\logo__1.png` with provenance `image/logo.png` / `system/logo.png` |
| K3 | round trip as the next patch archive | PROVEN | (below) | `MOD: a separate file the engine loads over data.xp3`; `Packed : patch.xp3 verified`; my reader: `first.ks` = the edit, adler ok; `data.xp3` byte-identical in the copy |
| K4 | one name from two folders, the root-only rule | said | | `note: one file name, several folders, the last one is in: image/logo.png, system/logo.png` (only `system/logo.png` is in the patch) and `a file the game names with its folder stays` |
| K5 | a game with its own `patch.xp3`; a second repack into the same copy | PROVEN | | the game's `patch.xp3` (277 bytes) untouched, ViWo writes `patch2.xp3` with its `.patch2.xp3.viwo` marker; the second run rewrites `patch2.xp3`, no `patch3.xp3` |
| K6 | game folder untouched | PROVEN | | `hashdir.py --check` 0 differ |

## LÖVE (love2d)
Data: the **fixture** (`sqc\love2d`) and **independent** zips written by the pinned **7-Zip**
(`main.lua`, `conf.lua`, `assets/été.png`, UTF-8 names): `love-a\game.love`, and `love-f\Proof.exe`
= a 4 KB stub + that zip (`copy /b` form) + `love.dll`. Read back by **7-Zip** (`t`, `l -slt`,
`e`). No `love.exe` here: that LÖVE's PhysFS loads the rebuilt fused file is not proven.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| L1 | detect `.love` / fused | PROVEN | (below) | `0.90 LÖVE game archive (.love)`; `LÖVE game fused onto its executable, LÖVE runtime (love.dll)` |
| L2 | extract both | PROVEN | | `OK game.love: 3 file(s)`, `OK Proof.exe: 3 file(s) via love-zip`; `png\été.png` 108 bytes, the two `.lua` |
| L3 | round trip `.love` and fused | PROVEN | (below) | `Packed : game.love verified` (`zip rebuilt as the .love`), `Packed : Proof.exe verified` (`zip rebuilt after the executable's own bytes`); 7-Zip: `Everything is Ok`, 3 files each, `main.lua` = the edit, stored methods kept, the 4,096 stub bytes identical |
| L4 | game folder untouched | PROVEN | | 0 differ |

## Bethesda (BSA, BA2, NIF to .glb)
Data: the **fixture** (`sqc\bethesda`: BSA 104 + BA2 GNRL) and **self-built** archives
(`mkbeth.py`, from the UESP BSA/BA2 descriptions; name hashes left 0): `Skyrim - Misc.bsa` v105 with
**LZ4 frames by the `lz4` package** and embedded names, `Oblivion - Misc.bsa` v103 zlib,
`Fallout4 - Main.ba2` GNRL zlib, `Fallout4 - Textures.ba2` DX10 (BC1 by **etcpak**, 2 mips); a
Skyrim-LE NIF (stream 83) I wrote from niftools' nif.xml: NiNode translated (10,20,30) > NiTriShape
cube (8 vertices, 12 outward triangles, normals, UVs) > BSLightingShaderProperty >
BSShaderTextureSet naming `textures\tex.dds`, and that DDS. Checked by **my own** GLB reader
(`glbcheck.py`), Pillow and texture2ddecoder. Caution: the NIF reader and my NIF both come from
nif.xml; **no real NIF has ever been read** (also said in `partition.py`), and no Bethesda game is
here. Skyrim SE BSTriShape, skinning, Fallout 4 shapes were not exercised.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| B1 | detect | PROVEN | (below) | `0.90 BSA/BA2 archives, master plugin files (.esm)` |
| B2 | extract BSA 103/104/105 (zlib, LZ4, embedded names), BA2 GNRL and DX10 | PROVEN | | fixture 3 txt; mine: all texts byte-equal; `dds\wall.dds` rebuilt with a DX10 header (DXGI 71, 16x16, 2 mips) that Pillow opens, its BC1 data = what etcpak wrote |
| B3 | DDS to PNG | PROVEN | | `png\tex.dds.png`, `png\wall.dds.png`: max diff 1 vs texture2ddecoder |
| B4 | NIF to `.glb` (geometry, axes, winding, material, embedded texture) | PROVEN (self-built NIF) | (below) | `1 NIF(s): 1 written as .glb ... 0 of 1 material(s) untextured`; GLB valid (magic, v2, length), nodes `Root > Cube`, root translation (-10, 30, 20) = NIF (-x, z, y), 8 positions = NIF (-x, z, y), 36 indices max 7 (in range), normals unit, UVs kept, 12/12 triangles still outward, material `CubeShader` with the PNG of `tex.dds` embedded (16x16) |
| B5 | NIFs refused by name; untextured counted | PROVEN | | `decode.nif: 2 NIF(s) refused, e.g. old.nif: NIF 20.0.0.5, user version 12: 20.2.0.7, 12, stream 83/100/130 are read` (the other: NiTriStrips); `1 of 1 material(s) untextured (no colour map, or its .dds not in the run)` |
| B6 | round trip as loose files in `Data/` (texts from three archives, two textures through `decode.image`) | PROVEN | (below) | `--mode overwrite` said: `MOD: ... this engine has no rewrite of it`; `Packed : Data verified` x4 with the Fallout 4 ini note and the archive-invalidation note for BSA 103; `Data\interface\ui.txt`, `Data\menus\credits.txt`, `Data\Strings\proof.txt` = the edits; `Data\Textures\proof\wall.dds` DX10 DXGI 71, 2 mips, 308 bytes like the original, the green box decoded by texture2ddecoder; `tex.dds` DXT1 with the red box; the four archives byte-identical |
| B7 | game folder untouched | PROVEN | | 0 differ |

## GameMaker (FORM data.win)
Data: the **fixture** (`sqc\gamemaker`: PNG texture pages, WAV + OGG, STRG, CODE) and a
**self-built** `data.win` (`mkgm.py`, from UndertaleModTool's public description) whose texture
page is stored the way GameMaker 2022+ stores it, QOI with GameMaker's `fioq` header, plus a
UTF-8 string (`Wörld`). No built GameMaker game here; UndertaleModTool is not pinned, so no
independent reader was used.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| M1 | detect | PROVEN | (below) | `0.90 GameMaker data file (FORM/GEN8 container)` |
| M2 | extract fixture: chunks, PNGs, audio, strings | PROVEN (fixture) | | `OK data.win: 7 file(s)`; `png\0000.png`, `png\0001.png`, `wav\0000.wav`, `ogg\0001.ogg`, `json\strings.json`, `bin\GEN8.bin`, `bin\CODE.bin`; the three notes shown, as `WARNING` lines although they are information (blemish) |
| M3 | strings.json, UTF-8 | PROVEN | | `["Hello", "Wörld"]` |
| M4 | a QOI texture page (GameMaker 2022+) | FAILED | | defect 11 |
| M5 | same-size edits back in place (CODE byte, WAV sample) | PROVEN | (below) | `Packed : data.win verified`; size kept, exactly 2 bytes differ (offsets 274, 374) |
| M6 | a repainted texture | refused by name (report only) | | `data.win: textures/0000.png: size changed (84 vs 73); re-chunk not done` in report.json only (defect 1); the same-size edits of that run are dropped with it; the plan announces none of it and lists `strings.json` as a member; exit 0 (defect 2). As documented (doc 18.4), but in practice no repainted PNG keeps its byte length, so textures are one-way |

## Genie / Age of Empires (DRS, SLP)
Data: **self-built only** (the fixture builder has no genie fixture): `mkdrs.py`, from the public
DRS and SLP 2.0N descriptions (openage's documentation): `interfac.drs` holding the palette (BINA
50500, JASC-PAL, 256 colours of my own), `graphics.drs` holding two SLPs (frame 0: 8x4 with colour
list, skip, player colour list, fill, shadow, big colour list, outline pixel, an empty row;
frame 1: 4x2 fill) and a WAV. Expected pixels written by my own reading (`expected.json`). No Age
of Empires install here (CONFORMANCE's real pass was AoE II HD).

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| E1 | detect by DRS | PROVEN | (below) | `0.85 DRS resource archives` |
| E2 | extract DRS: `<id>.<ext>` members | PROVEN | | `bina\50500.bina`, `slp\100.slp`, `slp\101.slp`, `wav\200.wav` |
| E3 | SLP to PNG sheet with the game's palette | PROVEN (self-built) | (below) | `slp/100.slp: 2 frame(s)`; `slpcheck.py`: sheet 16x4, 0 of 40 pixels differ from my prediction (player colour = index + 16, shadow (0,0,0,128), outline and skips transparent) |
| E4 | round trip: sheet repainted (exact palette colour, a pixel in an empty row, a pixel outside every frame), WAV edited | PROVEN | (below) | plan `png/100.png -> 100.slp (decode.slp)`; `Packed : Data/graphics.drs verified`; re-extracted sheet: both marks in place, only the outside pixel lost; `101.slp` (same bytes, not edited) unchanged; WAV byte-equal |
| E5 | what the SLP encoder does not keep is said | partly | | stderr: `1 painted pixel(s) outside the frames are not kept` and the palette note; not in the summary nor in report.json (defect 12) |
| E6 | game folder untouched | PROVEN | | 0 differ |

## Kaitai (`.ksy` declarative form, `defs/wav.ksy`)
Data: the **fixture** (`sqc\kaitai\game\sound.wav`) and **independent** WAVs: two written by the
pinned **ffmpeg** (30 s 16-bit stereo 44.1 kHz with a LIST chunk, 5.3 MB; 32-bit float mono, which
ffmpeg writes as WAVE_FORMAT_EXTENSIBLE with fact and LIST chunks), two Doom sounds from the
Freedoom extraction (8-bit mono, odd data length), and a self-built valid RIFF whose odd-sized data
chunk is followed by its pad byte and another chunk.

| # | Item | CLI | GUI | Evidence |
|---|------|-----|-----|----------|
| T1 | detects nothing; runs only when picked | PROVEN | (below) | without `--plugin`: `Extracted with: generic (auto)`, `wav 5`, no JSON; with `--plugin kaitai`: `Extracted with: kaitai (single)` |
| T2 | WAV to a JSON tree, right values | PROVEN | | fixture: `pcm`, 2 ch, 44100, data 4 bytes; ffmpeg sine: `pcm` 2 ch 44100 16-bit, chunks LIST (40) and data (5,292,000) = the file's sizes; float: format 65534 (no enum, as the `.ksy` lists none), fact + LIST + data; 5.3 MB WAV -> 10.6 MB JSON in under 1 s of run time |
| T3 | what the definition cannot read is named | PROVEN | | `1 file(s) could not be decoded by decode.kaitai_wav: e.g. wav/odd.wav: odd.wav: the .ksy structure runs past the end of the data`. That file is a valid RIFF (pad byte after an odd chunk): `wav.ksy` has no pad rule; a limit of the bundled proof definition, said by name |
| T4 | one way | as documented | | no `pack`/encode: a JSON edit has no way back (doc 13.2a) |

## GUI (headless Edge 158 over DevTools, server `viwo serve` on 8291)
"(below)" in the engine tables points here. Driven by `ui\extract.mjs` (top bar SWITCH dialog ->
OPEN a fresh workspace, GAME FOLDER, DETECT ENGINE, MODE, ENGINE OPTIONS fields by their ids,
RUN EXTRACTION, the REPLACE question when asked, the RESULT panel, then WORKSPACE's FILE TYPES)
and `ui\assets.mjs` (ASSETS or PATCHED COPY: PLAN, ENGINE OPTIONS after the plan, WRITTEN TO
field, WRITE / BUILD PATCHED COPY, the VERIFY / RESULT cards). Edits were made on disk by the same
scripts as for the CLI (a user edits with their own tools). Console errors: none in any run.

| # | Item | GUI | Evidence |
|---|------|-----|----------|
| U1 | EXTRACT for every engine: DETECT panel, result panel, WORKSPACE groups = the CLI's | PROVEN | Freedoom `COPIED 4,100 ... SCANNED 6,679`, groups html 2, lmp 807, mid 76, pdf 3, png 3,095, txt 6, wad 2, wav 109 (= CLI); AGS 7, Defold 4 (key) / 3 (no key, the same warning text), Bethesda 16 incl. `glb 1`, GameMaker 9 and QOI 5 (no word, as CLI), Genie 9, KiriKiri 6, LÖVE 5, Kaitai (SINGLE chip) 9 with the odd.wav warning, Godot 21 with the ETC2 warning |
| U2 | ENGINE OPTIONS: Doom bool; Godot key (`SECRET · NEVER STORED`, password field) + `recover` toggle; Defold key | PROVEN | right Godot key: `OK data.pck: 13 file(s)`, 20 files; wrong key: `ARCHIVES 0/1`, the same cut GDRE text as the CLI (defect 6); Defold key: `luac 1`; no key: `1 encrypted resource(s) not decrypted ...` |
| U3 | `recover` toggle | FAILED | ticked, the run record stores `"recover": "True"`, no EXPORT stage, `EXPORTED 0` (defect 9 holds in the GUI: a control that does nothing) |
| U4 | key in no log, record, API or page storage | PROVEN | both Godot keys and the Defold key: 0 hits in `data\logs\viwo-*.log`, the workspaces, `/api/jobs`, 9 jobs' `/api/jobs/<id>` + events (204 KB), `/api/logs`, localStorage/sessionStorage (`apigrep.mjs`); records `<secret>` |
| U5 | ASSETS on Freedoom (the CLI's 8 edits) | PROVEN | `EDITS 8 ... CONTAINERS 2 CANNOT 0`, `VERIFIED ✓ CONTAINERS 2 VERIFIED 2`, both WADs byte-identical to the CLI-built ones; that copy then ran in Chocolate Doom (D14) |
| U6 | PATCHED COPY / ASSETS round trips: AGS (multi-part), Genie (SLP sheet), Bethesda (5 edits, 4 containers), Defold (custom key in ENGINE OPTIONS), KiriKiri, LÖVE fused, GameMaker same-size | PROVEN | each `VERIFIED ✓`; GUI output byte-identical to the CLI's for graphics.drs, game.arcd + game.arci, patch.xp3, Proof.exe, data.win, wall.dds, ui.txt (the AGS GUI run carried 1 of the 2 edits: my script's non-ASCII path was mangled by PowerShell, not ViWo); per-container notes shown (`1 edited asset(s) moved ...`, `one file name, several folders ...`, `zip rebuilt after the executable's own bytes`); Genie's encoder notes shown as `2 WARNINGS` in the progress panel |
| U7 | failures shown with their cause | PROVEN (better than the CLI) | Godot encrypted: the card shows `✕ ... ERROR: pck is encrypted ... couldn't load existing target pck`; Godot non-ASCII member: `terminate called after throwing ... filesystem_error` (defects 7, 8 hold in the GUI); the toast then says `Written, but some members did not verify.` although nothing was written (blemish, defect 13) |
| U8 | progress counter | FAILED (blemish) | `0 GAME FILES COPIED` on every ASSETS / PATCHED COPY run although the copy holds every game file (10 for Freedoom) (defect 13) |

## Per-engine verdicts
| Engine | Verdict | Rests on |
|--------|---------|----------|
| Doom | PROVEN WITH DEFECTS (1-5) | real data (Freedoom 1+2, every lump checked by an independent decoder) + the real engine loading the patched copy |
| Godot | PROVEN WITH DEFECTS (6-9): extraction, textures and the plain round trip work; encrypted and non-ASCII round trips fail | independent PCKs (GDRE Tools), Pillow/etcpak textures, GodotPckTool/GDRE/texture2ddecoder read-back; no real game |
| Defold | PROVEN WITH DEFECT (10) | fixture + a self-built re-keyed bundle, read back by my own parser/XTEA + lz4; no real bundle |
| AGS | PROVEN | fixture (v21) + self-built v30 libraries read back by my own reader; versions 6-20 untested; no real game |
| Bethesda | PROVEN (archives); NIF to .glb PROVEN only on a NIF I wrote from nif.xml | self-built BSA 103/105, BA2 GNRL/DX10 (lz4, etcpak, Pillow, texture2ddecoder); no real NIF or game |
| GameMaker | PROVEN WITH DEFECT (11): PNG-page games read; a QOI page is silently lost; texture edits never go back in practice | fixture + self-built data.win; no built game, no independent reader |
| Genie | PROVEN (on my own data only) with defect 12 (blemish) | self-built DRS + SLP, pixels predicted by my reading of SLP 2.0N; no real data |
| KiriKiri | PROVEN | fixture + self-built XP3 (v2 header, segments, Japanese names) read back by my own reader; no real game |
| LÖVE | PROVEN | 7-Zip-built zips (independent), fused form; the rebuilt fused file not run in LÖVE (no love.exe) |
| Kaitai | PROVEN (one-way as documented) | fixture + ffmpeg-written WAVs; the bundled `wav.ksy` refuses a valid padded RIFF, by name |

## What was proven
| # | Item | CLI | GUI | Evidence (the key line, number or file) |
|---|------|-----|-----|-----------------------------------------|
| P | see the per-engine tables above (D, G, F, A, B, M, E, K, L, T) and the GUI table (U) | 73 items: 59 proven, 8 failed (D10-D12, G9, G10, G12 per run, F4, M4), 6 partly or said-not-done (D13, G6, G11, F6, M6, E5) | 8 grouped items over all 10 engines: 6 proven, 2 failed (U3, U8) | the rows above |

## Defects
1. **CLI repack hides the packer's error** (every engine). Steps: self-built WAD, resize the
   250-px `TALLPIC.png` to 4x300, `viwo repack WS --out COPY`. Expected (never silent; doc 18.3
   REPORT, owner's "always say what"): the reason on screen. Got: `Packed : edge.wad FAILED:
   graphics/DUPE__1.png, graphics/TALLPIC.png` and nothing else, on stdout and stderr; the reason
   `WAD not rebuilt: pictures taller than 254 pixels are not written yet` is only in
   `.viwo-patched\report.json` `results[].error`. Suspected `viwo/cli_format.py:147-150` (prints
   `failed` and `notes`, never `error`). Also: one refused picture drops every other edit of that
   WAD (DUPE__1 not written either), which the screen does not say. Blemish-to-serious: the user
   has no cause on screen.
2. **Repack that fails exits 0.** Same run: `Result : ... (NOT verified)`, exit 0; `--json`
   envelope `"ok": true`. Expected (doc 12.4: `1 failed`): non-zero, `ok: false`. Cause: `viwo/cli_extra.py:106-116` returns
   `Envelope.success(report)` whatever `report.verified` is (exit from `cli.py:244`). Serious for
   scripts and runbooks.
3. **Doom lumps with a Windows device name bypass `Names` and their edits are dropped with a
   wrong reason.** Steps: self-built IWAD with lumps `CON` (text) and `AUX`; extract (Windows 11
   writes `txt\CON.txt`, `lmp\AUX.lmp`); edit both; repack. Expected (doc 2.5: every in-process
   unarchive backend writes through `contracts.workspace.Names`, device names altered and
   recorded for the round trip): the edits go back. Got: `Skipped : 2 extracted file(s) were
   moved, renamed or trashed: lmp/AUX.lmp, txt/CON.txt` although both files are there; the same
   false line appears on every repack of that workspace, edited or not. Suspected
   `viwo/plugins/doom/wad.py:169-186` (`_writer` writes the name as it is) meeting
   `viwo/core/roundtrip_edits.py:82` (`ws.safe_member` refuses the reserved name, so the file
   counts as missing). On Windows 10 (device names with an extension still reserved) the
   extraction itself would presumably fail: not provable here. Blemish (such lump names are rare).
4. **An edited raw-lump copy (`raw_lumps = on`) cannot go back and the message is wrong.** Steps:
   extract with `--option doom.raw_lumps=true`, change a byte of `lmp\TROOA1.lmp` (the raw copy of
   sprite TROOA1), repack. Got: plan lists it as a member, then `Packed : edge.wad FAILED:
   lumps/TROOA1.lmp`, `note: 1 member(s) the WAD does not hold: not added`, exit 0. The WAD does
   hold that lump; `pack.members` (`viwo/plugins/doom/pack.py:26-43`) knows only the converted
   names. Expected: the raw lump written back (it is the lump's own bytes), or the plan saying
   raw copies are read-only. Blemish.
5. **Doc 18.3 is wrong about Doom's mod form.** Plan line: `OVERWRITE: freedoom1.wad rewritten in
   the copy: the engine loads nothing over it, so there is no mod form`; doc 18.3 lists Doom under
   "the engine loads nothing over its container". Every Doom engine loads PWADs over the IWAD
   (`-file`), the engine's own mod form, which ViWo could write (it already reads PWADs). Doc /
   design gap, low. Also doc 18.4 `pack.wad` does not name the 254-px limit the writer has.
6. **Godot: no key and wrong key give a cut tool log, not a cause and a next step.** Steps:
   extract the GDRE-encrypted PCK without `encryption_key`, then with a wrong one. Got (both the
   same): `FAILED data.pck:  (modules\gdsdecomp\utility\gdre_settings.cpp:440)` and `WARNING :
   game:data.pck: needs_key:  (modules\gdsdecomp\...:440) ERROR: Can't load project! ... (Did you
   set the correct key?)`. Expected (brief, doc 8.2 / SQC-EXT-07 with the fake tool: `pck is
   encrypted`): "the PCK is encrypted: give godot.encryption_key" and, with a key, "the key does
   not open it". Suspected `viwo/plugins/godot/pck.py:87-90` (the last 300 characters of GDRE's
   stderr, cut mid-line). A malformed key (`xyz`) reaches GDRE unchecked (`ERROR: not a valid
   key`). Blemish.
7. **Godot repack fails for any edited member whose name is not ASCII.** Steps: in the GDRE-made
   PCK, edit `txt\été.txt` (member `données/été.txt`) with other edits, repack. Got: `Packed :
   Game.pck FAILED: notes.txt, données/été.txt, ...` (every edit lost), the cause only in
   report.json: GodotPckTool `filesystem error: Cannot convert character sequence: Illegal byte
   sequence` (terminate). Same edits without that one: verified. Expected (doc 18.4 pack.pck): the
   PCK rewritten. The pinned GodotPckTool 2.3 cannot take a non-ASCII file name; GDRE's own
   `--pck-patch` (pinned already) might. Suspected `viwo/plugins/godot/pck.py:167-180`. Serious
   for games with non-ASCII paths (common in Japanese and Chinese Godot games).
8. **Encrypted PCK: no way back even with the right key; the plan does not say so.** Steps:
   workspace of the encrypted PCK extracted with the right key, edit `notes.txt`, `repack --plan
   --option godot.encryption_key=<key>` (plan shows `data.pck -> pack.pck`, no warning), then
   `--out`. Got: `Packed : data.pck FAILED: notes.txt`; GodotPckTool `ERROR: pck is encrypted ...
   couldn't load existing target pck`; exit 0. Expected (doc 18.4: `pack.pck` "encrypted PCKs
   need the key"): with the key, the PCK rewritten (encrypted again). The packer never passes the
   key; GodotPckTool has no key option. Suspected `viwo/plugins/godot/pck.py:160-180`. Serious
   for encrypted Godot games (the case the key option exists for).
9. **Godot `recover` given per run is silently ignored.** Steps: `viwo extract GAME --option
   godot.recover=on`. Got: no EXPORT stage; the run record stores `"recover": "on"`. With
   `[options.godot] recover = on` in the ini the same run shows `[CORE:EXPORT] Exporting Godot
   assets (export.godot)` and GDRE's `Recovery started`. Expected (doc 2.1: "A plugin gets its
   options as it declares them, whoever gave them (the ini, --option, the API)"; never silent).
   Cause: `viwo/plugins/godot/__init__.py:78-82` reads `recover` only in `configure()` at boot.
   Medium (the GUI's ENGINE OPTIONS toggle is checked below).
10. **Defold: a wrong user key falls back to the built-in key without a word.** Steps: extract
    the fixture `sqc\defold\encrypted` (built-in key) with `--option
    defold.decryption_key=NotTheKey`. Got: `OK game.arci: 2 file(s)`, the script decrypted, no
    line saying the given key did not verify and the engine's default was used. Expected (owner's
    never-silent rule: a fallback is said; D18 "verified before use"): a note "decryption_key
    does not verify; the engine's default key does". Cause: `viwo/plugins/defold/__init__.py:70-90`
    (`_keys` + `_pick_key` try both, say neither). The same holds at repack. Blemish.
11. **GameMaker: a QOI texture page vanishes without a word.** Steps: self-built `data.win` whose
    TXTR holds one texture entry with GameMaker 2022+'s `fioq` (QOI) blob; extract. Got: `OK
    data.win: 3 file(s)` (GEN8, CODE, strings.json); no texture, no `chunks/TXTR.bin`, no note;
    the TXTR bytes are nowhere in the workspace. Expected (doc 2.7: "surfaces every chunk";
    iff.py's own docstring: "each byte region of the file shown exactly once"; never silent):
    the page decoded, or kept raw and named ("1 texture in QOI: not decoded"). Cause:
    `viwo/plugins/gamemaker/iff.py:104-108` (TXTR yields only embedded PNGs and is never written
    raw; `tex == 0` gives no note). Serious for modern GameMaker games (QOI/BZ2-QOI pages are
    the default of recent GameMaker versions, as far as I know: not verified on a real game here).
12. **An encoder's notes are not in the repack summary or report.** Steps: Genie, paint a pixel
    outside every frame of an SLP sheet, repack. Got: the stderr progress line `100.png: 1 painted
    pixel(s) outside the frames are not kept`; the summary has no Warning line and report.json's
    `warnings` is empty, no `outside` anywhere in it. Expected (doc 18.3 ENCODE: what the encoded
    member does not keep "is a warning with the file"). Suspected the ENCODE step of
    `viwo/core/roundtrip_encode.py` (notes sent as events only). Blemish.
13. **GUI repack progress and toast say the wrong thing.** (a) Every ASSETS / PATCHED COPY run
    shows `0 GAME FILES COPIED` although the copy holds all the game's files: the counter
    (`viwo/web/js/progress.js:101`) waits for `Copied game files: N`, which the copy's ticker
    (`viwo/core/roundtrip.py:73`) emits only on its timer, never at the end. (b) When the packer
    wrote nothing (Godot encrypted, non-ASCII), the toast reads `Written, but some members did not
    verify.` (`viwo/web/js/views/assets.js:152`). Blemish.

## Not provable on this machine
- **A real game of Godot, Defold, AGS, Bethesda, GameMaker, Genie, KiriKiri or LÖVE**: none is
  installed. Everything but Doom rests on fixtures (ViWo's own builders), data I wrote from the
  public format descriptions, or files made by independent tools (GDRE, GodotPckTool, 7-Zip,
  ffmpeg, Pillow, etcpak, lz4). Needed: one real install per engine, and for "the game loads it",
  running the patched copy (only Doom was run).
- **A real NIF** (Skyrim, Skyrim SE, Fallout 4): the reader and my NIF both come from nif.xml;
  skinned shapes, BSTriShape (SSE/FO4) and partitions not exercised at all.
- **GameMaker's QOI/BZ2 texture pages on a real game, and UndertaleModTool as an independent
  reader**: not pinned.
- **AGS CLIB versions 6, 10, 11, 15, 20**: no data of them (my writer covers 30, the fixture 21).
- **Defold XTEA against the engine**: only my reimplementation of the same description and the
  fixture; the engine's test vector was not re-run here.
- **LÖVE loading the rebuilt fused file** (needs `love.exe`/PhysFS), **KiriKiri loading
  `patch.xp3`** (needs the engine).
- **Doom lumps named CON/AUX on Windows 10**: Windows 11 here accepts `CON.txt`.
- **BSA 105 without the `lz4` package** (it is installed in this Python).

## How it was run
- `<py>` = `C:\Users\weel-\Desktop\Ideas\Apps\Vidya Wormhole\.venv\Scripts\python.exe` (3.10.6),
  cwd the worktree; every command `-m viwo --ini <scratch>\p04\home\startup.ini ...`.
- Tools: GDRE Tools 2.7.4, GodotPckTool 2.3, 7-Zip (pinned), ffmpeg (pinned), Chocolate Doom
  3.1.0; Python packages Pillow 11.3, lz4 4.4.5, etcpak 0.9.15, texture2ddecoder 1.0.6; Node 24.11;
  Edge 158 headless (`--remote-debugging-port=9351 --user-data-dir=<scratch>\p04\edge`).
- Data builders (scratch `p04\scripts\`): `mkwad.py`, `mkgodot.py` (+ GDRE `--pck-create`,
  `--compile`), `defoldkey.py`, `mkags.py`, `mkxp3.py`, `mkbeth.py`, `mkbeth2.py`, `mkgm.py`,
  `mkdrs.py`; fixtures `sqc\fixtures\build_fixtures.py --out <scratch>\p04\sqc --only godot doom
  kirikiri bethesda ags defold gamemaker love2d kaitai --tools-from <main checkout>`.
- Independent checkers: `doomcheck.py`, `wadcmp.py`, `doomrt.py`, `ctexref.py`, `ctexcmp.py`,
  `ctexcheck.py`, `defoldread.py`, `agsread.py`, `xp3read.py`, `bethcheck.py`, `glbcheck.py`,
  `slpcheck.py`; `hashdir.py` snapshots of every game folder before, `--check` after (0 differ).
- CLI per engine: `detect GAME`, `extract GAME --workspace WS --on-existing replace [--option
  p.k=v] [--plugin kaitai]`, `unpack ARCHIVE --out DIR`, edits by script, `repack WS --plan`,
  `repack WS --out COPY [--mode overwrite] [--option ...]`, then `extract COPY` and the checkers.
- GUI: `ui\extract.mjs`, `ui\assets.mjs`, `ui\switch.mjs`, `ui\apigrep.mjs`, `ui\batch.ps1`,
  `ui\batch2.ps1` (copied from the brief's `cdp.mjs`); screenshots in `p04\shots\`.
- Left: nothing running (server, Edge with my profile, Chocolate Doom ended; ports 8291/9351
  free); `<scratch>\p04\` deleted after a reparse-point check (0 links), screenshots with it. The
  older folders in `viwo-agent\viwo-a1\` are from earlier sessions, not touched. A stray 82-byte
  file (named after my edit text) one of my PowerShell lines created in the worktree root was removed; the worktree
  holds only this evidence file as a change.
- Game: `tools\game_shot.ps1 -Exe <chocolate-doom.exe> -WorkDir <scratch>\cd -Arguments "-iwad
  <copy>\freedoom1.wad -config <scratch>\cd\c.cfg -extraconfig <scratch>\cd\e.cfg -savedir
  <scratch>\cd -window -nosound -nomusic"`.
