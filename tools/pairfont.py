"""Render pair tiles (two 8x12 glyphs in a 16x16 sprite tile, game style: colour 1 ink, colour 2 mid-tone
(edge smoothing), colour 3 shadow one pixel below) and write them into the C ROM pair (c1/c2 for tiles < 0x8000)."""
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
        elif cur is not None and line and line[0] in '.#+':
            rows.append(line)
    if cur is not None: glyphs[cur] = rows
    return glyphs


FONT = None        # font8x12.txt (still used by the crawl)
MAIN = None        # font_serif.txt: main text (questions, answers, dialogue)
KERN = False       # (off: closing up pairs made spacing uneven across tile edges, e.g. 'Aiki ju ju tsu')


def _cell(g):
    """glyph rows -> 12x8 colour grid ('#' = 1 ink, '+' = 2 mid-tone)"""
    return [[{'#': 1, '+': 2}.get(c, 0) for c in (g[y] if y < len(g) else '')[:8].ljust(8, '.')] for y in range(12)]


def _cols(g):
    return [x for x in range(8) if any(g[y][x] for y in range(12))]


def pair_pixels(pair):
    global MAIN
    if MAIN is None: MAIN = load_font(os.path.join(ROOT, 'font', 'font_serif.txt'))
    cells = []
    for ch in pair:
        g = MAIN.get(ch)
        if g is None: raise SystemExit('no glyph for %r' % ch)
        cells.append(_cell(g))
    a, b = cells
    if KERN:
        ca, cb = _cols(a), _cols(b)
        if ca and cb:
            gap = 8 + cb[0] - ca[-1] - 1
            if gap >= 3 and ca[-1] < 7: a = [[0] + r[:7] for r in a]
            if gap >= 4 and cb[0] > 0: b = [r[1:] + [0] for r in b]
    px = [[0] * 16 for _ in range(16)]
    for y in range(12):
        px[Y0 + y] = a[y] + b[y]
    for y in range(15, 0, -1):          # drop shadow
        for x in range(16):
            if px[y][x] == 0 and px[y - 1][x] in (1, 2): px[y][x] = 3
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
