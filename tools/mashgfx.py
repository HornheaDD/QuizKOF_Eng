"""Button Mash quiz card: 連打 ("mash") on the starburst above the hand pressing a button. Now MASH!

The starburst + lettering is a 64x48 block, 4 columns x 3 tiles: 0xB6AF-0xB6B1, 0xB6B2-0xB6B4, 0xB6B5-0xB6B7,
0xB6B8-0xB6BA (C3/C4), palette colours 9-D = star (dark edge to bright centre), F = white letters, E = black
letter outline. The old lettering (every E/F pixel) is painted over with the star's centre colour D, then MASH!
is drawn in F with an E outline, centred on the star.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, titlegfx
from shopgfx import G13

COLS = [(0xB6AF, 0xB6B0, 0xB6B1), (0xB6B2, 0xB6B3, 0xB6B4), (0xB6B5, 0xB6B6, 0xB6B7), (0xB6B8, 0xB6B9, 0xB6BA)]
BANG = ['11'] * 9 + ['..', '11', '11']
TEXT = 'MASH!'
TOP = 17     # first letter row (the old lettering spans rows 15-31)


def read(c3, c4):
    can = [[0] * 64 for _ in range(48)]
    for c, col in enumerate(COLS):
        for r, t in enumerate(col):
            px = titlegfx.tile_px(c3, c4, t - 0x8000)
            for y in range(16):
                for x in range(16): can[r * 16 + y][c * 16 + x] = px[y][x]
    return can


def render(can):
    star = lambda v: 9 <= v <= 0xD
    old = can
    can = [row[:] for row in old]
    for y in range(48):
        for x in range(64):
            if old[y][x] in (0xE, 0xF):
                row = old[y]; col = [old[yy][x] for yy in range(48)]
                inside = ((any(star(v) for v in row[:x]) and any(star(v) for v in row[x + 1:])) or
                          (any(star(v) for v in col[:y]) and any(star(v) for v in col[y + 1:])))
                can[y][x] = 0xD if inside else 0
    glyphs = [BANG if ch == '!' else G13[ch] for ch in TEXT]
    w = sum(len(g[0]) for g in glyphs) + 2 * (len(glyphs) - 1)
    x = (64 - w) // 2
    body = [[0] * 64 for _ in range(48)]
    for g in glyphs:
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[TOP + r][x + c] = 1
        x += len(g[0]) + 2
    for y in range(48):
        for x in range(64):
            if body[y][x]:
                can[y][x] = 0xF
            elif any(0 <= y + dy < 48 and 0 <= x + dx < 64 and body[y + dy][x + dx]
                     for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                can[y][x] = 0xE
    return can


def apply(c3, c4):
    can = render(read(c3, c4))
    for c, col in enumerate(COLS):
        for r, t in enumerate(col):
            pairfont.put_tile(c3, c4, t - 0x8000, [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]])
