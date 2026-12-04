"""Render pair tiles (two 8x12 glyphs in a 16x16 sprite tile, game style: colour 1 ink, colour 3 shadow
one pixel below) and write them into the C ROM pair (c1/c2 for tiles < 0x8000)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Y0 = 2           # glyph row 0 lands on tile row 2 (cap top row 3, baseline row 11)


def load_font(path=os.path.join(ROOT, 'font', 'font8x12.txt')):
    glyphs = {}; cur = None; rows = []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('== '):
            if cur is not None: glyphs[cur] = rows
            k = line[3:]
            cur = chr(int(k, 16)) if k.startswith('0x') else k; rows = []
        elif cur is not None and line and line[0] in '.#':
            rows.append(line)
    if cur is not None: glyphs[cur] = rows
    return glyphs


FONT = None


def pair_pixels(pair):
    global FONT
    if FONT is None: FONT = load_font()
    px = [[0] * 16 for _ in range(16)]
    for half, ch in enumerate(pair):
        g = FONT.get(ch)
        if g is None: raise SystemExit('no glyph for %r' % ch)
        for y, row in enumerate(g):
            for x, c in enumerate(row[:8]):
                if c == '#': px[Y0 + y][half * 8 + x] = 1
    for y in range(15, 0, -1):          # drop shadow
        for x in range(16):
            if px[y][x] == 0 and px[y - 1][x] == 1: px[y][x] = 3
    return px


def put_tile(ca, cb, n, px):
    """ca/cb: bytearrays of the odd/even C ROM of the pair; n: tile index within the pair."""
    for q, (x0, y0) in enumerate(((8, 0), (8, 8), (0, 0), (0, 8))):
        for y in range(8):
            o = n * 64 + q * 16 + y * 2
            p = [0, 0, 0, 0]
            for x in range(8):
                v = px[y0 + y][x0 + x]
                for b in range(4):
                    if v >> b & 1: p[b] |= 1 << x
            ca[o], ca[o + 1], cb[o], cb[o + 1] = p
