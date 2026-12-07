"""How-to-play screen: redraw the orange レバー label as STICK.

The label is sprite art in C1/C2 (bank 3): sprites at x=32..95, y=96..127 use tiles
  top 0x399C 0x399E 0x39A4 0x39A6 / bottom 0x399D 0x399F 0x39A5 0x39A7.
On that 64x32 canvas the label sits in rows 8-22, x 0-55; the same tiles also hold the top of the A below
(rows 24+ of 0x399F) and the start of the pointer line (x 56+ of 0x39A6/0x39A7), which are left alone.
(The old note about font codes 0x343-0x346 / table 0x202DE in build.py is a different thing: those codes are
still reserved there.)
Style of the original: 2-pixel strokes filled with a vertical gradient (colours 2..8 down the glyph), a 1-pixel
outline in colour 1 (the original's sparse colour-9 shadow is left out: on 2-pixel
letters it just fills the gaps).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont
from titlegfx import tile_px

TILES = [(0x399C, 0x399D), (0x399E, 0x399F), (0x39A4, 0x39A5), (0x39A6, 0x39A7)]   # (top, bottom) per column
ROW0, ROW1, XMAX = 8, 22, 55          # label box on the 64x32 canvas (inclusive)
TEXT = 'STICK'
GRADIENT = [2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8]      # body rows 0-12
OUTLINE = 1

GLYPHS = {
    'S': ['.11111.', '1111111', '11...11', '11.....', '111....', '.11111.', '..11111',
          '....111', '.....11', '.....11', '11...11', '1111111', '.11111.'],
    'T': ['1111111', '1111111'] + ['..111..'] * 11,
    'I': ['1111', '1111'] + ['.11.'] * 9 + ['1111', '1111'],
    'C': ['.11111.', '1111111', '11...11'] + ['11.....'] * 7 + ['11...11', '1111111', '.11111.'],
    'K': ['11...11', '11...11', '11..11.', '11.11..', '1111...', '111....', '111....',
          '1111...', '11.11..', '11..11.', '11...11', '11...11', '11...11'],
}


def render():
    """-> 64x32 canvas of the new label (0 = transparent), and the label box it may replace."""
    body = [[0] * 64 for _ in range(32)]
    x = 2
    for ch in TEXT:
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[ROW0 + 1 + r][x + c] = GRADIENT[r]
        x += len(g[0]) + 2
    assert x - 2 + 1 <= XMAX - 1, 'label too wide'
    px = [row[:] for row in body]
    for y in range(ROW0, ROW1 + 1):
        for x in range(64):
            if body[y][x]: continue
            if any(0 <= y + dy < 32 and 0 <= x + dx < 64 and body[y + dy][x + dx]
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                px[y][x] = OUTLINE
    return px


def apply(c1, c2):
    """c1/c2: C ROM pair holding tiles 0x0000-0x7FFF (after pair tiles are written)."""
    new = render()
    for col, pair in enumerate(TILES):
        for half, t in enumerate(pair):
            px = tile_px(c1, c2, t)
            for y in range(16):
                cy = half * 16 + y
                if not ROW0 <= cy <= ROW1: continue
                for x in range(16):
                    cx = col * 16 + x
                    if cx <= XMAX: px[y][x] = new[cy][cx]
            pairfont.put_tile(c1, c2, t, px)


if __name__ == '__main__':
    for row in render()[ROW0 - 1:ROW1 + 2]:
        print(''.join('.' if v == 0 else '%x' % v for v in row[:58]))
