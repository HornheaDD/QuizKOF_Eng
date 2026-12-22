# Quiz King of Fighters (Saurus/SNK 1995, NGM-080) — technical notes

ROM set `quizkof` (MAME). Files in `orig/`: `080-p1.bin` (1 MB 68000 program, stored word-swapped —
`work/p1_be.bin` is the byte-swapped big-endian view; all offsets below are in that view = 68k address),
`080-s1.bin` fix layer, `080-c1..c4.bin` sprites (c1/c2 = tiles 0x0000-0x7FFF, c3/c4 = 0x8000-0xFFFF),
`080-m1` Z80, `080-v1..v3` ADPCM.

## Running in MAME

BIOS set copied to `work/roms/neogeo.zip`; run with `-bios japan -rompath work/roms`.
Lua drivers in `work/`: `play.lua` (scripted inputs `QSCRIPT="frame:coin,frame:start,frame:A,..."`,
snapshot + VRAM dump every `QEVERY` frames), `ramdump.lua`, `tap.lua` (write-tap on RAM, prints PC).
VRAM is read through 0x3C0000/0x3C0002 (address / data). `tools/vramrender.py` rebuilds the sprite layer
from a dump and lists the tile per sprite cell.

## Main text font (sprite tiles)

Sprite tiles 0x000-0xD59: 16x16 font, colours 1-3 (outlined), in JIS X 0208 order with the gaps removed
(`tools/charset.py`): row 1 symbols (0x000 = blank), part of row 2, digits / Latin (0x06C-0x0A9),
hiragana 0x0AA, katakana 0x0FD, Greek 0x153, Cyrillic 0x183 (lowercase а-р replaced by 8 arrows 0x1A4 and
roman numerals I-X 0x1AC; arrow order 0x1A4.. = ↑↗→↘↓↙←↖, the coloured command arrows), level-1 kanji 0x1C5 (亜) - 0xD59 (腕). 0xD60+ = some level-2 kanji (unmapped yet).
**The text code is the tile number** (12 bits).

## Text encoding

12-bit codes packed big-endian, 3 bytes = 2 codes (`tools/questions.py: unpack12`).

### Question bank — 6069 questions
- Pointer table 0x98000 (longs, terminated by 0xFFFFFFFF); record i spans ptr[i]..ptr[i+1] (low 20 bits).
- Data 0x9E800-0xFFFFF.
- Top 12 bits of the pointer: four 3-bit fields = (length-1) of answers 1..4 (bits 31-29, 28-26, 25-23, 22-20).
  Answers are the tail of the record; the question is the rest.
- Question: max 32 codes = 2 lines x 16 (lines padded with code 0). Answers: max 8 codes each.
- Answer 1 is the correct one (shuffled at display time).
- Decoder: 0x12500 (called with A0 -> table entry), output RAM 0x103D10.

### Dialogue / messages — 1318 strings
- Pointer table 0x96B00 (address read from 0x3C004), plain 32-bit pointers, data 0x89CEA-0x967E2.
- `＃` = new page, `＊` = number inserted at runtime, lines are 16 codes (padded with blanks).

## UI strings inside the program (16-bit codes)

A third kind of text: short strings stored as plain 16-bit tile codes in the code area, handled by
`tools/uistr.py` from `translation/ui.txt`:
- Chapter titles 「...」 drawn tile by tile after the 第N章 graphic: originally 0x4D4E (13 tiles; 0x4D68 is code), 0x91B0 (7),
  0xBEF4 (8), 0xC1CE (7). Now kind `chapter`: up to 18 tiles, handed to `tools/chaptergfx.py`, which puts them in
  each card's data block and centres them (the old slots get the first N tiles but are no longer read). The longest
  card uses 24 sprites, the same as the original Chapter One card.
- How-to-play (controls) screen after Start: 3 lines x 10 tiles, interleaved table at 0x202A2 (stride 6; draw loop
  0x2025A). Table 0x202DE holds font codes 0x343-0x346 (reserved in build.py, purpose unclear); the orange レバー
  label actually shown is sprite art in tiles 0x399C-0x39A7 (redrawn as STICK by `tools/howtogfx.py`).
- Gold message, built at 0x6080: `<name> + は/たちは + <amount> + ゴールド獲得した。`. Each piece is
  `word count-1, codes...`. Name pointers at 0x615C-0x6170 (the code indexes 0x6158 + char*4, char from 1;
  0x6158 itself is code), は/たちは pointers at 0x6174/0x6178, amounts via 0x61A4+, suffix at 0x621E (9 codes max).
  Names are relocated to 0x21000+ (inside the 0xFF run 0x20B24-0x25FFF, verified never read in play).
  Pair tiles hold two letters and every piece starts on a new tile, so `uistr.goldfix` cuts the pieces to keep the
  letters packed: odd names "Ryo " + "got " / "& co. got " + "300 gold!", even names "Robert" + " got" /
  " & co. got" + " 300 gold!". Names carry a flag word after the string (0 odd, 8 even). 0x60F8
  (`movea.l $6174(pc,d1.w),a1`) -> `jsr $6232`: stub 1 adds the flag to d1, keeps it in the high word of d2 (only
  the low word, the tile attribute, is ever stored) and loads the connector from a 4-entry table. 0x6122
  (`movea.l $61A0(pc,d1.w),a1`, the amount) -> `jsr $6254`: stub 2 loads from a table in free space at
  index*16 + flag. The amounts are pair-tile digits with the suffix glued on (20 strings: 100-900, 1000, each
  with and without a leading space), replacing the wide full-width digits (codes 0x6C-0x75); the old suffix
  copy at 0x6132 is skipped (`bra.s $6142`). Both stubs and the connector table sit in the old Japanese name
  strings 0x6232-0x626D. Checked in MAME: "Robert got 300 gold!", "Terry got 200 gold!", "Terry & co. got 200
  gold!", "Haohmaru & co. got 300 gold!".
- VS win quotes #1230-#1239: picked at 0x16E10 (scene 36 sub 0x14, the fight scene's result) from a table of 10
  message ids, entry (-$43B8(A5) - 0x268) / 4: Haohmaru, Ryo, Terry, Mai, Robert, Nakoruru, then Takuma, Krauser,
  Geese, Amakusa (shown when a boss wins a fight). Page 1 is the taunt, page 2 the super-move hint; page 1 turns
  by itself. Checked in MAME for all ten (the bosses by writing their value to 0x103C48 during a VS win).
- Dialogue numbers (`{num}`, the game's ＊): the line builder (0x125E2, ＊ test at 0x12664 / 0x126B0) swapped each ＊
  for one full-width digit tile (0x6C + next word of the digit list at 0x103D10; 0xFF94 = blank). Now (`numfix.py`)
  the encoder pairs each {num} like a letter; a pair holding a digit becomes one of four marker codes (digit digit,
  space digit, digit space, digit '.'; the first four free font codes), and both ＊ tests call a stub at 0x25800 that
  reads the digits and looks the pair tile up in a 132-entry table (11x11 digit/blank pairs + 11 digit-'.' pairs).
  A one-digit number in a two-digit field still shows its blank ("deals  8 damage!"), as in the original layout.
- Scene 92 is the ending (sub 0, state table 0x12B8, script 0x28DAE run from 0x1A68) followed by the credits (sub 4,
  0x1F1C0). The ending scripts are longs (0x1D6E wait, 0x1D08 message = id*4, ...) at 0x28DAE-0x2A5xx.
- Scanning for kana-heavy 16-bit runs (strides 2-8, original vs built ROM) finds one more real list: boss names
  クラウザー / ギース / 天草四郎 at 0xBD48+ (pointers 0xBD3C-0xBD44). No reader found (MAME read tap: nothing in
  boss fights, story or slot play); relocated in English by uistr.py anyway. The other hits are code and data.

## Code patches (`tools/codepatch.py`)

- Chapter title cards: state machine per chapter (state index -$43E8(a5), timer -$4392(a5)): fade-in 0x20 frames,
  hold 0xB4 frames (set at 0x4D8A/0x91E0/0xBF26/0xC1FE), fade-out 0x20. The hold handlers (0x4D92/0x91E8/0xBF2E/0xC206)
  ended the hold on any newly pressed A-D (-$3B90(a5) = OR of BIOS P1/P2 CHANGE bytes; chapter 3: any input).
  Patched: hold 240 frames, input ignored for the first 120, via `jmp $25F00` to a shared routine.

## MVS soft dip menu (`tools/softdip.py`)

The header pointers at 0x116/0x11A/0x11E (Japan/USA/Europe) all point to one table at 0x202: 16-byte game name,
unused time/count fields, 10 option bytes (high nibble default, low nibble choice count), then 12-byte strings in the
BIOS fix font (option name, then its choices). Renamed to English in place: LIVES, CONTINUE, DIFFICULTY, DEMO SOUND,
SHOW LEVEL, SHOW CREDITS, HOW TO PLAY, ▼NEXT PAGE (BIOS page break), BONUS LIFE, BONUS SCORE. The game reads the
values at 0x10FD8A-0x10FD93; for the OFF/ON settings choice 0 is OFF (factory default ON). SHOW LEVEL / SHOW CREDITS
are read every frame at 0x1148 / 0x119C (MVS only). The BIOS caches the game name in backup RAM the first time a game
boots, so a board that already ran the Japanese ROM keeps showing the Japanese title until its backup RAM is cleared;
the option labels are read from the ROM each time.

## Continue fighter select and item shop (`tools/contgfx.py`, `tools/shopgfx.py`)

- Continue select: レバー左右で/選んで下さい = 64x48 sprite block (tiles 0x83D9-0x83E5), now USE STICK / TO CHOOSE;
  fighter names in the arrow bar: frames at 0x57DD2 (`83 2D` + 4 tile low bytes each), tiles 0x832A-0x833F.
- Shop item plates: 30 frames of 64x32 at 0x6A01E (10 bytes: tile high byte, palette, 4 columns x top/bottom
  low bytes). 0-9 genre names (GENRE SELECT; frames 0/5/7/9 moved to tiles 0xFF06-0xFF25 because they use the blank
  plate tile), 10-29 items. Shared tiles stay shared (2/3 CHOICES share the
  right half, KICKS/PUNCHES share one tile; QUOTA -1/-2 columns reordered so the shared half comes first).
  Tile 0xB72B = shared blank plate. Shop reached in MAME by freezing the life counter (0x10150A) and auto-playing
  story mode.
- Shop banner (backdrop sprites, C1/C2 0x39B9...) now GO FOR THE HIGH SCORE!!; 所持金 -> GOLD (0x39C0...).

## Slot Quiz reels (`tools/slotgfx.py`)

- Reached in story mode when a boss says "Let's settle this with a Slot quiz!": three reels (genre / difficulty /
  number of choices) stopped with A-C. Each reel strip is a sprite map in the P ROM: `63 00` (tile page, palette)
  + 3 columns x 32 tile low bytes; symbols are 48x32 (2 tiles per column), the 7 symbol first. Maps: genre
  0x4ABF0, difficulty 0x4AC52, choices 0x4ACB4. Palette 160: white symbol F, ink 2 / 1 / 4, shadow E.
- Genre symbols have their own tiles (0x6356 / 0x636C / 0x6382 + 2 * genre) and are redrawn in place. The
  difficulty and choices symbols share tiles (難易 / 択), so those two maps move to page 0xFF (0xFF26-0xFF55,
  C3/C4 padding; the 7 symbol is copied) and every symbol gets its own tiles: LEVEL N, N CHOICES.
- MEDAL labels in the left panel (English in the original, but a 5-row MEDAL whose shadow closes the gaps):
  redrawn 6 rows tall with the shadow only below (tiles 0x166C-0x1670, 0x1672-0x1675).
- build.py writes the P ROM after the C1/C2 graphics now, since slotgfx edits both.

## Story choices, fight banners (`tools/choicegfx.py`, `tools/wingfx.py`, `tools/mashgfx.py`)

- Pick-who-to-talk-to labels (Ⓐ左側の人物 / Ⓑ右側の人物, Ⓐ木陰 Ⓑ手すり Ⓒベンチ, Ⓐ/Ⓑ ...の研究室): one row of 16x16
  tiles in the 0xDFxx page each; lists at 0x7608A (`DF pp` + tile low bytes, three palette variants per label,
  0xFF = no tile). Badges 0xDFB7/BD/C4 kept; text tiles redrawn as word strips (LEFT, RIGHT, PERSON, LAB, TREE,
  RAILING, BENCH) and the lists repointed.
- Fight win banner 勝ち (two 64x64 blocks either side of the dinosaur, 0xB4DB-0xB4F8, 0xB411 = shared blank) now
  YOU [dino] WIN.
- Button Mash quiz card 連打 now MASH!! in comic lettering. It flashes between two 64x48 starbursts: 0xB6AF-0xB6BA
  (star colours 9-D; was white F letters / black E outline) and 0xB6BB-0xB6C6 (orange star 2-5; was red 6 / white F);
  frame list at 0x69DA8. One shared palette (ROM 0x42848). New lettering: hand-pixelled letters with an italic lean
  and arch, 1px coloured ring + 1px black ring; frame 1 white on red, frame 2 red on yellow.
  Reached via dialogue #0174 (hunt for pointer 175).
- Player 2 join box OK/途中参加 (64x80, tiles 0x858C-0x859F, palette 209) now P2 / PRESS / START! in brush strokes
  (`tools/joingfx.py`: stroke paths stamped with an oval nib at 4x, reduced and shaded; the navy texture repeats
  every 9 rows, so the clean background is rebuilt from it).
- Attack-bar labels 必殺技/ジャンプ攻撃/大キック/大パンチ/小キック/小パンチ (62x14 bars, 4 tiles each in the 0xB5xx page,
  palette 125, 大/小/キック/パンチ tiles shared) now SPECIAL / JUMP / H KICK / H PUNCH / L KICK / L PUNCH in small
  brush lettering (`tools/attackgfx.py`, `tools/smallbrush.py`; 47 px of lettering fits a bar). Sword fighters' 大斬り/中斬り/小斬り (tiles 0x51-0x56) are now H SLASH / M SLASH / L SLASH.
  Every bar gets its own new tiles (0xFE80-0xFE97, slashes 0xFE60-0xFE6B) and all 211 layout records (both player sides)
  (`B5 pp` + 24 tile bytes or 24 tile/attribute pairs) are repointed, so each label
  is centred on the bar independently. Original tiles untouched.
- Character profile screen (console mode only: MODE SELECT > PROFILES): labels
  格闘スタイル/生年月日/血液型/出身地 and 趣味好物/身長体重/メッセージ/EXIT are two 80x64 blocks (5 columns x 4 tiles,
  column c = first + 4c, one 80x16 label per tile row) at 0xE369 and 0xE37D, palette 241 (1-6 blue plate, 7 frame,
  8 bevel, 9 shadow, A-F red letters). Redrawn in place in brush lettering (`tools/profilegfx.py`): FIGHT STYLE /
  BIRTHDAY / BLOOD TYPE / HOMETOWN / HOBBIES / STATS / MESSAGE / EXIT.
- P2 boxes (`tools/joingfx.py`, palette 209, 64x80, 4 cols x 5 tiles): join box 0x858C-0x859F (P2 / PRESS / START!)
  and the please-wait box しばらくお待ち下さい 0x85A0-0x85B3 (P2 / PLEASE / WAIT), both redrawn in place, static
  (an alternating-blink version against CRT burn-in was tried and dropped).
- P2 joining mid-story (`tools/p2modegfx.py`): mode choice ストーリー / 対戦 = two 48x16 words placed by `DF pp <3 lo> FF`
  records at 0x76062 / 0x76068 (+ 0x76076 / 0x7607C for the other highlight state), palettes 215 dim / 216 lit;
  repointed to new tiles 0xFF00-0xFF05 as STORY / VS QUIZ. Picking VS shows a 208x64 card 挑戦者現る! /
  対戦クイズ画面に移ります (packed map at 0x38256, tiles 0x5651-0x5682, palette 32): rebuilt in new tiles 0xFE15-0xFE48
  as NEW CHALLENGER! / GET READY FOR A QUIZ BATTLE!, map rewritten in place.
- VS screen (`tools/vsgfx.py`): fighter names テリー VS 舞 etc. (96x48, ten records: 覇王丸 `B3 01` at 0x67272, リョウ as 18
  tile words at 0x67288, the other eight `B4 01` at 0x672AC + 20n) get 18 new tiles each (0xFF88.., 0xFEA0..) in brush
  lettering (joingfx stroke alphabet), red-yellow bands; bout banners 一本目 / 二本目 / 最終戦 (`B8 00` at 0x6A1D2 + 20n)
  -> BOUT 1 / BOUT 2 / FINAL BOUT in brush (new tiles 0xFD60..); fight-start 始め (`B4 02` at 0x6734C / 0x6735E) -> READY / GO!
  in place, brush lettering sized by joingfx.brush_fit to keep off GO!'s blank cell (same for YOU / WIN, wingfx.py).
  VS mode reached in MAME: 3 coins, 2 Players Start, one Down on MODE SELECT, then A on both sides.
- P1 versions of the join / please-wait boxes (`joingfx.apply_p1`): the game draws the same box (sprite parts 530 / 531,
  shape frames at 0x7EC1C / 0x7EC24, format 2 = page+palette word then one low byte per tile) on whichever side is
  free, so with player 2 alone (player 1 out of lives) player 1's side said "P2 PRESS START!". New tiles 0xFBD3-0xFBFA
  hold P1 / PRESS / START! and P1 / PLEASE / WAIT; the part lookup in the object renderer (0x11AC8 `lea $45008,a1`)
  is now `jsr $25B80`: for part*4 = 0x848 / 0x84C on an object left of centre (x at 6(a2) < 0xA0; player 1's box sits
  at 0x30), a1 points at two new part records at 0x25BA4 instead. Checked in MAME: P1 box with player 2 alone, P2 box
  unchanged in a one-player game. The please-wait box was only checked as tiles (not reached in a test run).
- Colosseum tournament (`tools/tourneygfx.py`): table rows 第一試合 / 第二試合 / 準決勝 / 決勝 (`E2 pp` + 16 low bytes at
  0x774C4 + 18n, 128x32) and the banner before each fight (0x7750C, 0x7753C: `E2 03` + 45 low bytes, 240x48; 0x7756C,
  0x775EE: `04 00` + 64 / 56 tile words, 256x64 / 224x64) -> MATCH 1 / MATCH 2 / SEMIFINAL / FINAL in brush lettering.
  New tiles 0xFD93.. and 0xFB9C.., the rest reuses the old lettering tiles. Checked in MAME, all four rounds.
- Small leftovers (`tools/leftovergfx.py`): boss names GEESE / KRAUSER / TAKUMA / AMAKUSA for the fighter-name bar
  (0x85D4-0x85E3), sprite CONTINUE? (0x8163-0x8166), and the lists CONTINUE / START OVER / RETURNING TO STORY at
  0x76022-0x76043 (page 0xDF). Found by tile scan; where they appear in the game is not confirmed.
- Round banner on the Slot Quiz: the machine's front panel is sprites 241-260 and the banner's normal object list is
  81-240, so the reel frames covered it (also in the original). `hudgfx.front_stub()` (0x3BF20) moves the banner's
  objects to the front object list (priority 0xF0, sprites 301-348) when the quiz mode word at 0x103C26 is 0x10.
- VS tie banner 引き分け (`tools/drawgfx.py`): sprite part 1278, object shape 0xC0 spawned at 0x1700C -> DRAW. Checked in
  MAME (VS mode, both players' "lost" bit 7 at 0x101504 / 0x101584 set when the round result is decided).
- Leftover-Japanese audit (2026-12-11): every sprite part (2808 records at 0x45008: byte 0 = format << 5 | height - 1,
  high nibble of byte 1 = width - 1, low 20 bits = data pointer; formats decoded at 0x11C64-0x11FE2) and every packed
  background map (202, back to back from 0x2CF4A to 0x39887) was drawn assembled and the unchanged ones looked through.
  DRAW was the only text left; the rest is scenery (Chinatown signs, dojo scrolls). Japanese tiles still in the C ROMs
  (0x5652.., 0xB3E1.., 0xB53E.., 0xB72C.., 0xB827.., 0xDFAF.., 0xE2E7..) have no sprite part or map pointing at them.
- Round banner digits: two-digit rounds use 24 px boxes (0x583C/0x5872); a stub at 0x3BF00 (jsr from 0x5848)
  nudges a tens "1" right so 11 doesn't read as "1 1".

## Sound driver (M1, Z80): right-answer jingle volume (`tools/soundpatch.py`, `tools/jinglevol.py`)
- The 68k sends sound commands by writing 0x320000; the Z80 NMI handler (0x0066) queues them, the main loop (0x0133)
  looks each up in the type table 0x6087 + command (1-5; handlers 0x0C6D, 0x01EC music, 0x0299, 0x05D6, 0x09DC).
- Right answer = command 0x68 (also sent: 0x1C, 0x20 each time). Type 5 = SSG jingle: header pointer 0x3C90 +
  2 * (command - 0x60) -> 0x3DD4; tracks SSG A 0x3DE2, SSG B 0x3DFB, SSG C 0x3E13 (empty, off), control 0x3E14.
  Track format and volume byte: see soundpatch.py. The YM2610 ports carry the data byte in the high address byte
  (`out (c),a`), so a MAME io tap must cover 0x0000-0xFFFF and filter on the low byte.
- The original jingle uses envelope mode (peak level, two voices) and was ~50% louder than the wrong-answer sound.
  Now fixed level 14 with a 5-step fade copying the envelope decay: 24% quieter measured (jingle alone, MAME
  recording minus a copy with the jingle silenced). LEVEL 15 with the same fade measured within 4% of the original.
- Volume setting (`tools/jinglevol.py`): left / right on MODE SELECT picks OFF / QUIET / NORMAL / ORIGINAL (fix-layer
  line on row 19, saved in backup RAM byte 0x10EE02; the BIOS stores the block when the game returns to attract).
  QUIET (level 12, ~50% of NORMAL) and ORIGINAL (the original bytes) are new type-5 commands 0x71 / 0x72 at
  0x2D60+, in the unused gap between the per-command tables 0x2C54 + cmd and 0x2E00 + cmd. On the 68k side every
  sound goes through 0x132E2 (D0 = id, table 0x13384 -> command, queue 0x10160E); 0x13300 calls a stub that swaps
  0x68 for the chosen command or drops it. Scene numbers (-$43EC(A5)) are byte offsets into the table at 0x488;
  MODE SELECT = scene 8 (handler 0x478C), sub-scene 12 (0x103C16), waiting in sub-state 8 (0x103C18).
  Game-written backup bytes (MAME write watch, game code only): 0x10E002-0x10E0B0, plus 0x10EE00 (attractgfx.py).

## Space budget (measured 2026-12-04)

Pool 0x89CEA-0xFFFFF = 484,118 bytes for both banks + tables. Original Japanese repacked: 18,333 bytes free.
Japanese 255,164 question codes + 34,467 dialogue codes. English via pair tiles measured x1.00 (questions) and x1.01
(dialogue) in codes; projected full English ~462 KB. Distinct pair tiles fit V = 60.8 n^0.265 -> ~1700 for the whole
text (3075 codes free once no Japanese is left). Question/dialogue records must stay contiguous (length = next
pointer - this pointer); the pointer tables can live anywhere below 0x100000. Unused 0xFF runs outside the pool:
0x20B24-0x25FFF (partly used: titletext 0x20B40+, chaptergfx 0x20C00+, uistr 0x21000+, codepatch 0x25F00+),
0x3B002-0x3BFFF (partly used: attractgfx 0x3B010+).

## Question picking: genres and tiers (read from code, 2026-12-05)
- Picker table 0x14334: 10 genres x 16 bytes = 4 tier block counts (x16 questions) + 4 tier start indices
  (each tier really has count+1 blocks: the picker's block counter runs from the count down to 0, so the
  16-question block after each listed range is asked too; seen in play, e.g. #1586)
  (`build.genre_tiers`). Init at 0x14270 gives each genre/tier a random start block; picker at 0x142AC takes
  genre from a per-round table (0x144D4, indexed by $bc7e) and tier from $bc2e.
- Tiers are adaptive difficulty levels 0-3 (our "tier 1-4"), not stages: $bc2e is copied from a per-mode level
  ($bc34 / $bc3a / $bc40). A run of right answers raises it (0x5B44: not above 3; threshold table by DIP
  difficulty $7d8c&7 and level), wrong answers lower it (0x5B10) - same pattern at 0x7990 and 0x169E0.
  Some modes force tier 0 (0x39CA, 0x3C2E, 0x152B2).
- So a question is only ever asked while the player is at its own tier: tier 1 is seen by everyone,
  tier 4 only by players on a winning streak.

## Demo builds

`python3 tools/build.py --demo` fills every untranslated question with a copy of a translated one from the
same genre+tier (else same genre, else any), so the game shows only English questions and no Japanese
question text keeps kanji codes reserved. Demo only: it repeats questions. Since every askable question is
translated (2026-12-21) it changes nothing; a plain build is the normal one.

Every build (demo or not) fills the 21 slots the picker never reaches (#6048-6068) with a copy of the smallest translated question, so their Japanese reserves no font codes.
Without this the full build runs out of pair tiles.

## Graphic text (not in the text banks)
- Attract story crawl: 20x11 sprite block from a packed map at 0x34113 (+ closing line, 20x1 map at 0x340F3), one
  glyph tile per Japanese character (0x3C13-0x3C4F), blank 0x3A96, palette byte 9. Same map format as the title
  logo, but runs continue across columns. English via `tools/crawlgfx.py` + `translation/crawl.txt`: pair-letter
  tiles in the original diagonal colour gradient (index ~7.4+0.31y-0.35x, shadow F), new tiles 0xFD00+/0xFE00+.
  Other attract scenes may use more glyph sets around 0x3C00 (not checked).
  Sprite objects for the scene at 0x2676E+ (sprite no., size, map pointer, palette, y, ..., 16.16 speed). The scene
  itself is on a timer (closing line at ~frame 2920 from power-on), so the crawl speed only changes how much empty
  screen follows: patched 0xA000 -> 0x8000 (0.625 -> 0.5 px/frame, codepatch.py), text clears just in time.
- Mode-select items: tiles 0xB580-0xB588 (C3/C4), drawn from byte lists at 0x69AE8 (`b5 01 <low bytes> ff`, more
  lists follow for other menus; the first byte is the tile page, the length comes from the caller, as some lists have
  no `ff`). Redrawn in English by `tools/menugfx.py` (glyphs `font/menu_glyphs.txt`), bold: the 1-pixel strokes
  doubled to the right, colour by row, shadow colour 2. ストーリー repeats its ー tile, so STORY is repointed to page
  0xFF (0xFF80-0xFF84, codepatch.py).
- Level select (home mode, already English): lists at 0x69B00 EASY, 0x69B08 NORMAL, 0x69B10 HARD, 0x69B18 MVS, then
  0x69B1E YES (Y E S) and 0x69B24 NO (N, blank, O); one letter per tile, letters shared (0xB58E-0xB599 = E A S Y N
  O R M L H D V, 0xB577 blank). The four level words are repointed to their own tiles 0xFF56-0xFF68 and set
  proportionally in bold; the shared letters (still used by YES / NO) are redrawn bold, one per tile.
- Quota-clear banner ノルマクリア + 万歳: sprite def at 0x673DE (`0600`, then 12 columns x 4 tile words), tiles
  0xB4F9-0xB512, palette 22; 0xB411 = shared blank cell (also filler elsewhere — keep empty). Fill colours run in
  2-row bands 7,6,5,4,3,2,1,8, outline F, drop shadow D; 万歳 is A with outline 9. Redrawn by `menugfx.py` from
  `font/banner_glyphs.txt` (BANZAI!, pre-rendered from Roboto Black Italic); QUOTA CLEAR! is brush lettering
  (joingfx stroke alphabet), sized to keep off the blank cells (usable rows 16-47; row 3 and col 0 row 1 are blank).
- Title logo: one 18x10-cell block from a packed map at 0x383B3 (pointers 0x3E02, 0x26778; format in
  `tools/titlegfx.py`), original tiles 0x56F5-0x5761 (72 cells on blank 0x56F5), palettes 64 chrome / 65 red / 66 blue
  by cell. Rebuilt in English by `titlegfx.py`: every cell gets its own tile 0xFC00+col*10+row (C3/C4 padding) and
  the map is rewritten in place (<=341 bytes). The map's palette byte (0/1/2 = 64/65/66) is per cell, and those three
  palettes belong to the logo alone (table at 0x42B68, colour 0 first), so the English logo brings its own colours.
  Art: `font/title_logo.png`, indexed (16 * palette + colour), made offline by `tools/titlefit.py` from a reference
  logo: scaled to 288x144, ENGLISH tag (`font/title_glyphs.txt`) drawn under FIGHTERS, original ™ after it, then
  three 15-colour palettes fitted with one palette per cell. Keep the logo above y~148: the INSERT COIN / PUSH START
  line is fix-layer text drawn on top at y~150.
- Chapter card headings 第一章/第二章/第三章/最終章: tiles 0xF40-0xF5E (5x2 sprites, palette 0xF0), each card drawn by
  its own routine (0x4C9A, 0x90FC, 0xBE3A = 最終章, 0xC11A = 第三章 — ROM order, not story order) from a PC-relative
  table with the counts as immediates. Replaced by `tools/chaptergfx.py`: one shared routine at 0x20C00 + a data
  block per card (heading up to 12 columns, centred), "Chapter One:" etc. from `font/chapter_glyphs.txt` in new
  tiles 0xFB40+. Each entry becomes `lea $3c0002,a0 ; lea BLOCK.l,a4 ; jmp $20C00.l`.
- Title logo edition tag: `titlegfx.py` draws a word before ENGLISH at build time, US/UK (localized) or JAPAN
  (straight); letters in `font/title_glyphs.txt`, colours from palette 65 like the ENGLISH tag.
- Title screen fix-layer text: records queued via 0x13244 (format in `tools/titletext.py`); the copyright line is
  queued at 0x1732 and 0x3E32. Both now call a stub at 0x20B40 that also queues one extra line (row 23,
  `tools/titletext.py`).
  Lower-case fix glyphs added in empty fix tiles 0x3E1+ (bank 3 has upper case only). The build now writes s1.
- Quiz HUD 正解率 (answer rate): fix tiles 0x300-0x305 / 0x310-0x315 (bank 3, palette 4), redrawn as CORRECT;
  question banner 第N問: three objects spawned at 0x57F4-0x58D6 (x in D1 before each `jsr $120C2`): 第 (sprite glyph
  tiles 0xB536-0xB539, x 0x60), the number (x 0x90, or 0x80 + 0xA0 for 10+), 問 (0xB53A-0xB53D, x 0xC0); arrival
  delays in object byte +5. Now "ROUND N": the word spans the 第 + 問 glyphs placed side by side, centred, shifted
  16 px left for two-digit numbers by a stub at 0x20BE0, and 問 arrives with 第. Both by `tools/hudgfx.py`
- Attract mode: scene table slot 0x488 (scene 0 = attract, 0x4E8) points at a wrapper (`tools/attractgfx.py`) that
  holds the attract start (sub-state -$43E8(A5) = 0, BIOS request $7DAE(A5) = 2) for 480 frames with a fix-layer
  page (palette 15 set to white); timer word 0x10EE00. Fix font bank 3 has no . , * ( ): drawn into 0x3EE/0x3EF and 0x3BD-0x3BF; / is 0x36A, - is
  0x36B. The timer word is inside the game's backup RAM block (0x10E000, 0xF00 bytes, from the ROM header), which the
  BIOS restores when it hands over to the game, so the page can start mid-count: it's redrawn every 64 frames
  (drawing only at 0 gave up to 8 s of black screen in console mode). 0x10EF00+ is the memory-card save buffer.
- Ending credits (scene 92): fix-layer records queued via 0x13244 (`lea rec(pc),a6 ; nop ; jsr $13244` in the page
  routines 0x1F400-0x1FB10, records 0x1FB8A-0x20167), already in English. Font: 8x16, two bank-4 fix tiles per
  letter (0x420/0x430 + code, P-Z 0x440/0x450, digits 0x400/0x410); headings palette 15, names palette 14.
  `tools/creditgfx.py` points the 43 name records (not THANK YOU / PRESENTED) at brush-lettered copies of the 28
  letters they use, in empty bank-4 tiles 0x46A-0x4FE; the original font is untouched.
  Page order is a state table (handler 0x1F1C0, 58 longs at 0x1F1CA: per page draw / fade in 0x1F30C / hold 0x1F338
  / fade out + fix clear 0x1F2B2, then 0x1FB5E back to the title). `tools/creditlogo.py` points the handler at a copy
  of the table with one more page before the end: TRANSLATION BY (credits font) and the HornHeaDD logo as 14x5
  sprites written straight to VRAM (sprites 360-373, tiles 0xFCB4-0xFCF9, palette 48, faded in from a palette at
  0x3BEC8 = table entry -10 of 0x3C008), code and data at 0x3B980. Checked in MAME: fades in and out with the page,
  sprites hidden on the last fade-out frame, GAME OVER follows clean. Only about 69 fix tiles are empty in the
  whole S ROM, so larger fix-layer art needs sprites.
- Continue countdown コンティニュー?: fix tiles 0x362-0x369 / 0x372-0x379 (bank 3, palette 7, 64x16), redrawn as
  CONTINUE? by `tools/hudgfx.py`.
- OK/途中参加, slot reels, shop menu — graphics, to be inventoried.

## English text: pair tiles (proof of concept working, 2026-12-04)

English is drawn with **pair tiles**: each 16x16 font tile holds two 8x16 characters (book-serif glyphs from
`font/font_serif.txt`, drawn 2 rows down: colour 1 ink, colour 2 mid-tone for edge smoothing, colour 3 shadow
one pixel below). In every text palette seen so far colour 2 lies between ink and box (16: white / lavender / navy;
17: red answer highlight; 240: grey chapter subtitle). Every letter keeps its own 8-px cell (`pairfont.KERN`,
closing up loose pairs inside a tile, is off: it made spacing uneven across tile edges). `font/font8x12.txt` (the earlier plain font) is still
used by the crawl.
Every distinct character pair used by the translation gets its own font code (`tools/entext.py: PairAlloc`),
and `tools/pairfont.py` writes the tiles into `080-c1/c2`. No 68000 code changes are needed: the game draws
whatever tile the code names, typewriter effect, answer shuffle and `＊` number substitution all work.

- Codes 0x000-0x0AA (symbols, digits, Latin) are kept as-is (may be used by fixed UI). Pair tiles are taken
  from 0x153-0xD59 codes not used by any Japanese text still in the build (PoC: ~780 free; once everything
  is translated the whole kana/kanji range, ~3000 tiles, is free).
- Limits (checked by `tools/build.py`): question 2 lines x 32 chars; answers 15 chars (16 touches the next
  column's letter); dialogue pages 2 lines x 32 chars, `{page}` only where the Japanese has `＃`.
- The mode-select help box (strings 0, 1) shows exactly 2 lines and does not page.

## Build

`python3 tools/build.py` -> `build/mame/quizkof/` with MAME file names (`080-p1.p1`, `080-c1.c1`, ...).
Run: `mame quizkof -bios japan -rompath "build/mame;work/roms"` (MAME warns about checksums; that's expected).
Note: MAME finds ROMs by CRC, so the original set must not be in the rompath (it would be used instead).
`work/play.lua`: set `QNOVRAM=1` for dense snapshots — VRAM dumps during boot trip the BIOS VRAM test.
