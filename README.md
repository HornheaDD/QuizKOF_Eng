# Quiz King of Fighters — English translation

Fan translation of Quiz King of Fighters (Saurus/SNK, 1995, Neo-Geo). HornheaDD, with Claude.

**Status: version 1.0 released.** Download the patches from the [Releases page](https://github.com/HornheaDD/QuizKOF_Eng/releases/latest).

Everything is in English: all dialogue (story through the ending, help texts, shop and item messages, character
profiles), all 6,048 quiz questions, and the pre-drawn graphics (title logo, menus, quiz screen labels, fight banners,
move cards, item shop, Player 2 join screens, Slot Quiz reels and more).

## Screenshots

![Title screen](docs/screenshots/title.png)
![Quiz screen](docs/screenshots/quiz.png)
![Story choice](docs/screenshots/choices.png)
![Button Mash quiz](docs/screenshots/mash.png)
![Fight won](docs/screenshots/win.png)

## Two editions

The story, menus and graphics are the same; only the questions differ. Pick one:

- **Localized** — questions about Japan-only topics (Japanese TV, celebrities, wordplay that only works in Japanese)
  are replaced with questions on similar subjects that English-speaking players can answer. Recommended.
- **Straight** — every original question translated as it was, Japan-specific ones included. For players who want the
  original quiz content.

## What you need

- The MAME `quizkof` ROM set (the parent set, not a clone). The patches only work on these exact files:

  | File | CRC32 | | File | CRC32 |
  |---|---|---|---|---|
  | 080-p1.p1 | 4440315e | | 080-c1.c1 | ea1d764a |
  | 080-s1.s1 | d7b86102 | | 080-c2.c2 | d331d4a4 |
  | 080-m1.m1 | f5f44172 | | 080-c3.c3 | b4851bfe |
  | 080-v1.v1 | 0be18f60 | | 080-c4.c4 | ca6f5460 |
  | 080-v2.v2 | 4abde3ff | | | |
  | 080-v3.v3 | f02844e2 | | | |

- An xdelta patcher: [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) (Windows / Mac / Linux, with a
  window) or the `xdelta3` command-line tool.
- For MAME: the Neo-Geo BIOS (`neogeo.zip`), as for any Neo-Geo game.

No game data is included here, only patches. You need your own copy of the game.

## Patching

Download the zip for the edition you want from the [Releases page](https://github.com/HornheaDD/QuizKOF_Eng/releases/latest)
(`QuizKOF_English_Localized_1.0.zip` or `QuizKOF_English_Straight_1.0.zip`). Each holds seven `.xdelta` files, one for
each ROM file the translation changes, and `checksums.txt` with the CRC32 and SHA1 of every patched file. The three
sound files (`080-v1.v1`, `080-v2.v2`, `080-v3.v3`) are not changed and have no patch.

1. Unzip your `quizkof.zip` into a new folder. Keep the original zip somewhere safe.
2. Apply each patch to the file with the same name: `080-p1.p1.xdelta` to `080-p1.p1`, `080-s1.s1.xdelta` to
   `080-s1.s1`, and so on for all seven.
   - **Delta Patcher:** choose the original file, then the patch, then Apply patch. Untick "backup original file"
     if you don't want the `.bak` copies; it patches the file in place.
   - **Command line:** for each file, for example

         xdelta3 -d -s 080-p1.p1 080-p1.p1.xdelta 080-p1.p1.new

     then replace `080-p1.p1` with `080-p1.p1.new`.
3. Check the results against `checksums.txt` if you like.

You now have the ten files of the English set. What to do next depends on how you play.

### MAME

Zip the ten files (no folder inside the zip) as `quizkof.zip` and put it in a ROM folder next to `neogeo.zip`.
**Don't keep the original Japanese `quizkof.zip` in any of MAME's ROM folders:** MAME finds files by checksum and
may quietly load the Japanese set instead.

MAME warns that some files have wrong checksums when the game starts. That's expected for any patched game: press a
key to continue (or start MAME with `-skip_gameinfo`).

### Darksoft Neo-Geo multi-cart, MiSTer, NeoSD / NeoSD Pro

Only the patches are distributed, so convert the patched set yourself the way you do for any other game: Darksoft's
conversion steps for the multi-cart, TerraOnion's NeoBuilder for a `.neo` file (MiSTer NeoGeo core, NeoSD and NeoSD Pro).
Start from the ten patched files, zipped as `quizkof.zip` if your tool wants a MAME zip.

Tested: Darksoft on real hardware, and the `.neo` in the MiSTer NeoGeo core and on NeoSD / NeoSD Pro (BackBit: see
below).

If you have Python 3, two scripts in this repository do the conversion from a folder of the ten patched files:

    python3 tools/darksoft.py --src <folder with the patched files> --out <output folder>   # Darksoft folder "quizkof"
    python3 tools/mkneo.py --src <folder with the patched files> -o quizkof_en.neo          # .neo for MiSTer / NeoSD

### BackBit Platinum (MVS cartridge)

The BackBit reads unzipped MAME sets straight from its microSD card, and Quiz King of Fighters isn't encrypted, so
no conversion is needed. It also doesn't care what the folder is called, which makes it easy to keep the English and
Japanese versions side by side:

1. Put the ten patched files (unzipped) in a folder with any name you like, for example `Quiz KOF English`.
2. Copy that folder to the BackBit's microSD card (FAT32 or exFAT) with your other Neo-Geo games.

Tested on a BackBit by the translator.

### FinalBurn Neo and other emulators

FinalBurn Neo: tested, works. Use the patched `quizkof.zip` as for MAME (and keep the original out of its ROM
folders). Other emulators haven't been tested.

## Playing tips

- **Console (AES) mode** adds a third MODE SELECT item, PROFILES (the character profile database). On an AES console
  or with an AES BIOS it's there automatically. In MAME's arcade driver, run the game with
  `-autoboot_script tools/consolemode.lua` to switch it on.
- **Answer jingle volume:** on MODE SELECT, push left / right to pick OFF, QUIET, NORMAL or ORIGINAL for the
  right-answer jingle. The choice is saved.

## Building from source

For working on the translation itself. Put your own `quizkof` ROM files in `orig/` (as `080-p1.bin` and so on, the
files from the MAME set renamed to `.bin`), and `neogeo.zip` in `work/roms/`.

    python3 tools/build.py                             # localized edition (default)
    python3 tools/build.py --edition straight

Each build writes the MAME set to `build/<edition>/mame/quizkof/` (also zipped in `build/<edition>/zip/`) and the
Darksoft folder to `build/<edition>/darksoft/quizkof/`. To run it:

    mame quizkof -bios japan -rompath "build/<edition>/mame;work/roms"

`work/roms` must not contain the original `quizkof.zip` (see the MAME section above).

- `python3 tools/mkneo.py [--edition straight]` writes `Mister/quizkof_en.neo` (or `quizkof_en_straight.neo`).
- `python3 tools/mkpatch.py` writes the release patches to `release/<edition>/` and checks that each one applies
  back to the built file.

Translations are in `translation/`: `dialogue.txt`, `ui.txt`, `questions_localized.txt` (localized edition) and
`questions/STRAIGHT_<subject>.txt` (straight edition). See `docs/TECHNICAL.md` for the ROM formats and code patches,
and `TODO.md` for what's left.
