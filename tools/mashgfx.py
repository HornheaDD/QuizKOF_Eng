"""Button Mash quiz card: 連打 ("mash") on the starburst above the hand pressing a button. Now MASH!! in comic lettering.

The starburst + lettering is a 64x48 block, 4 columns x 3 tiles: 0xB6AF-0xB6B1, 0xB6B2-0xB6B4, 0xB6B5-0xB6B7,
0xB6B8-0xB6BA (C3/C4). The card flashes between two frames: the second is a bigger orange star, 0xB6BB-0xB6C6.
Both frames use one palette (ROM 0x42848): 2-5 orange star, 6 red, 9-D blue-to-yellow star, E black, F white.
In each frame the old lettering (frame 1: F letters / E outline, frame 2: 6 letters / F outline) is painted over
with the star's centre colour, then MASH!! is drawn: hand-pixelled 12-row letters with an italic lean and a
gentle arch (each letter dropped by OFF), a 1px coloured ring, then a 1px black ring.
Frame 1: white letters, red ring. Frame 2: red letters, yellow ring.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, titlegfx

# frames: first tile (4 columns x 3 tiles follow), star colours, star centre colour, old letter, old outline,
#         new letter, new ring
FRAMES = [(0xB6AF, range(9, 0xE), 0xD, 0xF, 0xE, 0xF, 6),
          (0xB6BB, range(2, 6), 5, 6, 0xF, 6, 0xD)]
BLACK = 0xE
GLYPHS = {
    'M': ["11.......11", "111.....111", "1111...1111", "11111.11111", "111.111.111", "111..1..111",
          "111.....111", "111.....111", "111.....111", "111.....111", "111.....111", "111.....111"],
    'A': ["...111....", "..11111...", "..11111...", ".111.111..", ".111.111..", ".111.111..",
          "111...111.", "111111111.", "1111111111", "111....111", "111....111", "111....111"],
    'S': [".111111..", "11111111.", "111...111", "1111.....", ".111111..", "..111111.",
          ".....1111", "......111", "111...111", "1111..111", ".1111111.", "..11111.."],
    'H': ["111...111"] * 5 + ["111111111"] * 2 + ["111...111"] * 5,
    '!': ["111"] * 7 + [".1.", "...", "...", "111", "111"],
}
TEXT = 'MASH!!'
GAP = [1, 1, 1, 2, 2]       # pixels between letters
OFF = [3, 1, 0, 0, 1, 2]    # per-letter drop: arch, high in the middle
H = 12                      # letter rows
SHEAR = 6                   # italic: shift right 1 px per 6 rows going up
TOP = 16                    # first letter row on the 64x48 card


def read(c3, c4, t0):
    can = [[0] * 64 for _ in range(48)]
    for c in range(4):
        for r in range(3):
            px = titlegfx.tile_px(c3, c4, t0 + c * 3 + r - 0x8000)
            for y in range(16):
                for x in range(16): can[r * 16 + y][c * 16 + x] = px[y][x]
    return can


def lettering():
    w = sum(len(GLYPHS[ch][0]) for ch in TEXT) + sum(GAP) + H // SHEAR
    m = [[0] * w for _ in range(H + max(OFF))]
    x = 0
    for i, ch in enumerate(TEXT):
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for k, v in enumerate(row):
                if v == '1': m[r + OFF[i]][x + k + (H - 1 - r) // SHEAR] = 1
        x += len(g[0]) + (GAP[i] if i < len(GAP) else 0)
    return m


def grow(m):
    h, w = len(m), len(m[0])
    return [[int(any(0 <= y + dy < h and 0 <= x + dx < w and m[y + dy][x + dx]
                     for dy in (-1, 0, 1) for dx in (-1, 0, 1))) for x in range(w)] for y in range(h)]


def render(can, stars, centre, old_ink, old_edge, ink, ring):
    star = lambda v: v in stars
    old = can
    can = [row[:] for row in old]
    for y in range(48):
        for x in range(64):
            if old[y][x] in (old_ink, old_edge):
                row = old[y]; col = [old[yy][x] for yy in range(48)]
                inside = ((any(star(v) for v in row[:x]) and any(star(v) for v in row[x + 1:])) or
                          (any(star(v) for v in col[:y]) and any(star(v) for v in col[y + 1:])))
                can[y][x] = centre if inside else 0
    b = lettering()
    P = 2
    body = [[0] * (len(b[0]) + 2 * P) for _ in range(P)] + \
           [[0] * P + row + [0] * P for row in b] + [[0] * (len(b[0]) + 2 * P) for _ in range(P)]
    r1 = grow(body); r2 = grow(r1)
    ox = (64 - len(body[0])) // 2; oy = TOP - P
    assert ox >= 0 and oy + len(body) <= 48
    for y, row in enumerate(body):
        for x, v in enumerate(row):
            c = ink if v else ring if r1[y][x] else BLACK if r2[y][x] else None
            if c is not None: can[oy + y][ox + x] = c
    return can


def apply(c3, c4):
    for t0, *cols in FRAMES:
        can = render(read(c3, c4, t0), *cols)
        for c in range(4):
            for r in range(3):
                pairfont.put_tile(c3, c4, t0 + c * 3 + r - 0x8000,
                                  [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]])
