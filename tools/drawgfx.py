"""Tie banner 引き分け -> DRAW (brush lettering), shown when a two-player game ends level.

Sprite part 1278 (part table 0x45008 + 4n -> data 0x671EC): `B3 00` (tile page, palette) + 48 low tile bytes, 16 columns
x 3 tiles. Tiles 0xB39A-0xB3C3 (C3/C4) belong to it alone; 0xB3A6 is its blank cell. Style of the original: fill in
two-row bands of colours 1-C from the top, colour D shadow down-right, colour E soft edge of the shadow.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import joingfx, titlegfx
from tourneygfx import Pool, cells

PART, DATA, W, H = 0x45008 + 1278 * 4, 0x671EC, 256, 48
BLANK = 0xB3A6
TILES = [t for t in range(0xB39A, 0xB3C4) if t != BLANK]
TEXT, TOP, LH, LW, STROKE, GAP, SLANT, S = 'DRAW', 3, 37, 34, 7.6, 9, .12, 4
DEPTH = 3


def render():
    total = sum(LW * joingfx.CW.get(c, 1.0) for c in TEXT) + GAP * (len(TEXT) - 1) + LH * SLANT + DEPTH
    im = Image.new('L', (W * S, H * S)); dr = ImageDraw.Draw(im)
    joingfx.draw_word(dr, TEXT, (W - total) / 2 * S, TOP * S, LW * S, LH * S, GAP * S, STROKE * S, slant=SLANT, seed=3)
    px = im.resize((W, H), Image.BOX).load()
    ink = [[px[x, y] > 110 for x in range(W)] for y in range(H)]
    near = lambda x, y, n: any(y >= k and x >= k and ink[y - k][x - k] for k in range(1, n + 1))
    return [[1 + (y // 2) % 12 if ink[y][x] else 0xD if near(x, y, DEPTH) else 0xE if near(x, y, DEPTH + 1) else 0
             for x in range(W)] for y in range(H)]


def apply(d, c3, c4):
    assert d[PART:PART + 4] == (0x42 << 24 | 0xF << 20 | DATA).to_bytes(4, 'big'), 'DRAW part moved'
    assert d[DATA:DATA + 5].hex() == 'b3009a9b9c', 'DRAW data moved'
    assert not any(any(r) for r in titlegfx.tile_px(c3, c4, BLANK - 0x8000))
    pool = Pool(TILES, BLANK, c3, c4)
    d[DATA + 2:DATA + 50] = bytes(pool.put(px) & 0xFF for px in cells(render(), 3))


if __name__ == '__main__':
    for r in render(): print(''.join('%X' % v if v else '.' for v in r[40:220]))
