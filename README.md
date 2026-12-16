# Quiz King of Fighters — English translation (work in progress)

Fan translation of Quiz King of Fighters (Saurus/SNK, 1995, Neo-Geo). HornheaDD, with Claude.

## Status: playable demo slice

- All dialogue: story through the ending, help texts, shop and item messages, character profiles
- 3,372 of the 6,069 questions translated, about 56% (Games, Neo Geo, Movies, Cars & Bikes, Sports,
  Anime, Showbiz & Music, Politics & Economy, Literature & History complete; General Knowledge in progress). The demo build repeats translated questions to fill the untranslated slots, so you'll see repeats
- Chapter titles, attract-mode story crawl, How to Play screen, continue screen
- Pre-drawn graphics: title logo, mode select, quiz screen labels (CORRECT, ROUND N, CONTINUE?), brush-lettered
  fight banners (QUOTA CLEAR!, YOU WIN!, BOUT 1 / FINAL BOUT, READY... GO!), VS screen names, fight move cards
  (incl. the sword fighters' SLASH cards), item shop plates and genre names, story choice labels, MASH! card,
  Player 2 join screens (PRESS START!, PLEASE WAIT, STORY / VS QUIZ, NEW CHALLENGER!), Slot Quiz reels
- Still Japanese: most of the question bank

Planned: two editions — a localized one (Japan-specific questions replaced with English-language references)
and a straight translation that keeps every original question.

## Screenshots

![Title screen](docs/screenshots/title.png)
![Quiz screen](docs/screenshots/quiz.png)
![Story choice](docs/screenshots/choices.png)
![Button Mash quiz](docs/screenshots/mash.png)
![Fight won](docs/screenshots/win.png)

## Build and run (MAME)

Two editions share the story, menus and graphics and differ only in the questions:
**localized** (Japan-specific questions replaced with English-language ones, `translation/questions_localized.txt`)
and **straight** (every original question translated as-is, `translation/questions/STRAIGHT_<subject>.txt`).

    python3 tools/build.py --demo                      # localized edition (default)
    python3 tools/build.py --demo --edition straight
    mame quizkof -bios japan -rompath "build/localized/mame;work/roms"

Each edition is written to `build/<edition>/mame/quizkof/` and `build/<edition>/zip/quizkof.zip` (the same set,
zipped) for use with your own MAME setup: put the zip in a ROM folder that doesn't also hold the original
`quizkof.zip`, next to `neogeo.zip`.

No game data is included in this repository: put your own `quizkof` ROM files in `orig/` (see `docs/TECHNICAL.md`).

`work/roms` must contain `neogeo.zip` and must NOT contain the original `quizkof.zip` (MAME picks ROMs by
CRC and would silently use the Japanese set). MAME warns about wrong checksums — that's expected.

## Console (AES) mode in MAME

In home-console mode the game adds a third MODE SELECT item, PROFILES (the character profile database).
MAME's MVS driver can run it that way without an AES BIOS or UniBIOS:

    mame quizkof -bios japan -rompath "build/localized/mame;work/roms" -autoboot_script tools/consolemode.lua

## MiSTer

    python3 tools/mkneo.py                       # Mister/quizkof_en.neo (localized)
    python3 tools/mkneo.py --edition straight    # Mister/quizkof_en_straight.neo

Run `tools/build.py` first. Copy the .neo to `games/NeoGeo/` on the MiSTer and load it from the NeoGeo core.

See `docs/TECHNICAL.md` for the formats and `TODO.md` for what's next.
