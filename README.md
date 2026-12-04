# Quiz King of Fighters — English translation (work in progress)

Fan translation of Quiz King of Fighters (Saurus/SNK, 1995, Neo-Geo). HornheaDD, with Claude.

## Status: playable demo slice

- All story/menu dialogue through chapter 1 and the first bosses, help texts, shop and item messages
- 88 translated questions (sports, anime, showbiz/music, general). The demo build repeats them to fill every
  question slot, so you'll see repeats — the real question bank is not translated yet
- Chapter titles and the gold message
- English title logo, attract-mode story crawl, mode select, How to Play screen, "Quota Clear!" banner
- Still Japanese: some pre-drawn graphics (slot reels, shop labels, 正解率/OK labels, 勝ち banner), later chapters,
  most of the question bank

Planned: two editions — a localized one (Japan-specific questions replaced with English-language references)
and a straight translation that keeps every original question.

## Build and run (MAME)

Two editions share the story, menus and graphics and differ only in the questions:
**localized** (Japan-specific questions replaced with English-language ones, `translation/questions_localized.txt`)
and **straight** (every original question translated as-is, `translation/questions.txt`).

    python3 tools/build.py --demo                      # localized edition (default)
    python3 tools/build.py --demo --edition straight
    mame quizkof -bios japan -rompath "build/localized/mame;work/roms"

Each edition is written to `build/<edition>/mame/quizkof/` and `build/<edition>/zip/quizkof.zip` (the same set,
zipped) for use with your own MAME setup: put the zip in a ROM folder that doesn't also hold the original
`quizkof.zip`, next to `neogeo.zip`.

No game data is included in this repository: put your own `quizkof` ROM files in `orig/` (see `docs/TECHNICAL.md`).

`work/roms` must contain `neogeo.zip` and must NOT contain the original `quizkof.zip` (MAME picks ROMs by
CRC and would silently use the Japanese set). MAME warns about wrong checksums — that's expected.

See `docs/TECHNICAL.md` for the formats and `TODO.md` for what's next.
