"""Story choice labels (pick who to talk to): Ⓐ左側の人物 / Ⓑ右側の人物 (bar), Ⓐ木陰 Ⓑ手すり Ⓒベンチ (park),
Ⓐ左側の研究室 / Ⓑ右側の研究室.

Each label is one row of 16x16 sprite tiles in the 0xDFxx page, one kana/kanji per tile (C3/C4). The label lists
at 0x7608A: `DF pp` (tile high byte, palette) + the tile low bytes, three palette variants per label (pp 0/1 and
the badge's own colour); 0xFF = no tile. Badges: A 0xDFB7, B 0xDFBD, C 0xDFC4 (kept). The text tiles
(0xDFB8-0xDFCA without the badges, 17 tiles) are redrawn as English word strips and the lists repointed.
Style: fill coloured by row (F at the top down to A), colour E shadow right of / below the strokes.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont
from shopgfx import glyph, G13

HI = 0xDF
WORDS = {   # word -> tiles (each 16 px)
    'LEFT': [0xB8, 0xB9], 'RIGHT': [0xBE, 0xBF], 'PERSON': [0xBA, 0xBB, 0xBC], 'LAB': [0xC8, 0xC9],
    'TREE': [0xC0, 0xC1], 'RAILING': [0xC2, 0xC3, 0xC5], 'BENCH': [0xC6, 0xC7, 0xCA],
}
A, B, C = 0xB7, 0xBD, 0xC4
# (address of the tile bytes, old, new); three palette variants of each label
LISTS = []
for at in (0x7608C, 0x76094, 0x7609C):
    LISTS.append((at, 'b7b8b9babbbc', [A] + WORDS['LEFT'] + WORDS['PERSON']))
for at in (0x760A4, 0x760AC, 0x760B4):
    LISTS.append((at, 'bdbeb9babbbc', [B] + WORDS['RIGHT'] + WORDS['PERSON']))
for at in (0x760BC, 0x760C2, 0x760C8):
    LISTS.append((at, 'b7bfc0ff', [A] + WORDS['TREE'] + [0xFF]))
for at in (0x760CE, 0x760D4, 0x760DA):
    LISTS.append((at, 'bdc1c2c3', [B] + WORDS['RAILING']))
for at in (0x760E0, 0x760E6, 0x760EC):
    LISTS.append((at, 'c4c5c6c7', [C] + WORDS['BENCH']))
for at in (0x760F2, 0x760FC, 0x76106):
    LISTS.append((at, 'b7b8b9bac8c9caff', [A] + WORDS['LEFT'] + WORDS['LAB'] + [0xFF] * 3))
for at in (0x76110, 0x7611A, 0x76124):
    LISTS.append((at, 'bdbeb9bac8c9caff', [B] + WORDS['RIGHT'] + WORDS['LAB'] + [0xFF] * 3))

ROWS = {1: 0xF, 2: 0xF, 3: 0xF, 4: 0xD, 5: 0xD, 6: 0xC, 7: 0xC, 8: 0xC, 9: 0xB, 10: 0xB, 11: 0xB, 12: 0xA, 13: 0xA}
SHADOW = 0xE


def render(word, ntiles):
    W = 16 * ntiles
    body = [[0] * W for _ in range(16)]
    x = 2
    for ch in word:
        g = glyph(ch, 13)
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[1 + r][x + c] = ROWS[1 + r]
        x += len(g[0]) + 1
    assert x <= W - 1, word
    px = [r[:] for r in body]
    for y in range(16):
        for x in range(W):
            if not body[y][x] and ((x > 0 and body[y][x - 1]) or (y > 0 and body[y - 1][x])
                                   or (x > 0 and y > 0 and body[y - 1][x - 1])):
                px[y][x] = SHADOW
    return px


def apply(d, c3, c4):
    for at, old, new in LISTS:
        assert d[at:at + len(old) // 2].hex() == old, hex(at)
        assert len(new) == len(old) // 2
        d[at:at + len(new)] = bytes(new)
    for word, tiles in WORDS.items():
        px = render(word, len(tiles))
        for i, t in enumerate(tiles):
            pairfont.put_tile(c3, c4, ((HI << 8) | t) - 0x8000, [r[i * 16:i * 16 + 16] for r in px])


if __name__ == '__main__':
    for word, tiles in WORDS.items():
        print(word)
        for r in render(word, len(tiles)): print(''.join('.' if v == 0 else '%x' % v for v in r))
