"""Redraw pre-drawn menu lettering (sprite tiles in the C ROMs) in English.

Mode select items (sprite strips drawn from byte lists at 0x69AE8: `b5 01 <low bytes> ff` = tiles 0xB5xx):
  ストーリー  0xB580 0xB581 0xB582 0xB583 0xB582   -> list repointed to 0xFF80-0xFF84 (codepatch.py): the ー tile
              is shared, so STORY needs 5 new tiles; 0xFB39-0xFFFF is empty padding after the last graphic.
              (Not "blank" tiles inside the art: 0xB59A looks unused but is filler in the win animation.)
  対戦クイズ  0xB584-0xB588
  キャラ紹介  0xB589-0xB58D  (third item, only shown in home/AES mode; leads to the character profiles)
Level select (home mode; English in the original): the next lists, one letter per tile, letters shared between
words (0xB58E-0xB599 = E A S Y N O R M L H D V, 0xB577 blank). EASY / NORMAL / HARD / MVS are repointed to their
own tiles 0xFF56-0xFF68 (codepatch.LEVEL_LISTS) so they can be set proportionally; the shared letter tiles stay
in use by the YES / NO lists after them and are redrawn one bold letter per tile.
Style of the originals: 1-pixel strokes on tile rows 1-14, colour by row (3 at the top, 4..D on rows 5..14 —
the item palettes turn that into the gradient), colour 2 shadow on the pixel to the right. Ours: the same, with
the strokes doubled to the right (bold), left-aligned at column 1 like the originals.
Glyphs: font/menu_glyphs.txt. usage (preview): menugfx.py out.png
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, joingfx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAP = 1                  # blank columns between bold letters; the shadow sits in the first one
SPACE = 5

# (text, tiles, layout): 'left' = proportional from column 1, 'tile' = one letter centred per tile.
ITEMS = [
    ('STORY',    [0xFF80, 0xFF81, 0xFF82, 0xFF83, 0xFF84], 'left'),
    ('VS QUIZ',  [0xB584, 0xB585, 0xB586, 0xB587, 0xB588], 'left'),
    ('PROFILES', [0xB589, 0xB58A, 0xB58B, 0xB58C, 0xB58D], 'left'),
    ('EASY',     list(range(0xFF56, 0xFF5B)), 'left'),
    ('NORMAL',   list(range(0xFF5B, 0xFF61)), 'left'),
    ('HARD',     list(range(0xFF61, 0xFF66)), 'left'),
    ('MVS',      list(range(0xFF66, 0xFF69)), 'left'),
    ('EASYNORMLHDV', list(range(0xB58E, 0xB59A)), 'tile'),     # shared letters (YES / NO)
]


def load():
    g = {}; cur = None
    for line in open(os.path.join(ROOT, 'font', 'menu_glyphs.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('== '): cur = line[3:]; g[cur] = []
        elif cur and line and line[0] in '.#': g[cur].append(line)
    for k, rows in g.items(): assert len(rows) == 14, k
    return g


def colour(row):
    return 3 if row <= 4 else row - 1


def render(text, ntiles, layout):
    g = load(); W = ntiles * 16
    ink = [[0] * W for _ in range(16)]
    def put(ch, x0):
        for y, r in enumerate(g[ch]):
            for x, c in enumerate(r):
                if c == '#': ink[1 + y][x0 + x] = ink[1 + y][x0 + x + 1] = 1      # bold: doubled to the right
    if layout == 'tile':
        for i, ch in enumerate(text):
            w = len(g[ch][0]); put(ch, i * 16 + (14 - w) // 2)
    else:
        widths = [SPACE if ch == ' ' else len(g[ch][0]) + 1 for ch in text]
        total = 1 + sum(widths) + GAP * (len(text) - 1) + 1          # left margin, letters, gaps, last shadow
        if total > W: raise SystemExit('menu text too wide: %r (%d > %d px)' % (text, total, W))
        x = 1
        for ch, w in zip(text, widths):
            if ch != ' ': put(ch, x)
            x += w + GAP
    px = [[colour(y) if ink[y][x] else 0 for x in range(W)] for y in range(16)]
    for y in range(16):
        for x in range(1, W):
            if not px[y][x] and ink[y][x - 1]: px[y][x] = 2
    return [[row[t * 16:(t + 1) * 16] for row in px] for t in range(ntiles)]


# ---- Quota-clear banner (ノルマクリア + 万歳): sprite def at 0x673DE (`0600` + 12 columns x 4 tile words), palette 22.
# Cells holding 0xB411 are the shared blank tile and must stay empty; the others are the banner's own tiles.
BANNER_DEF = 0x673DE
BANNER_BLANK = 0xB411
BAND = [7, 6, 5, 4, 3, 2, 1, 8]          # fill colour per 2-row band, top down (as in the original lettering)


def load_masks():
    m = {}; cur = None
    for line in open(os.path.join(ROOT, 'font', 'banner_glyphs.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('== '): cur = line[3:]; m[cur] = []
        elif cur and line and line[0] in '.#': m[cur].append(line)
    return m


def banner_cells(d):
    """P ROM -> 12 columns x 4 tile codes."""
    assert d[BANNER_DEF:BANNER_DEF + 2] == b'\x06\x00', 'banner def moved?'
    w = [int.from_bytes(d[BANNER_DEF + 2 + 2*i:BANNER_DEF + 4 + 2*i], 'big') for i in range(48)]
    return [w[c*4:c*4 + 4] for c in range(12)]


def render_banner():
    W, H = 192, 64
    img = [[0] * W for _ in range(H)]
    m = load_masks()
    def layer(mask, x0, y0, fill, outline, shadow):
        h, w = len(mask), len(mask[0])
        ink = {(x0 + x, y0 + y) for y in range(h) for x in range(w) if mask[y][x] == '#'}
        ring = {(x + dx, y + dy) for x, y in ink for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - ink
        body = ink | ring
        sh = {(x + dx, y + dy) for x, y in body for dx in range(0, shadow[0] + 1) for dy in range(0, shadow[1] + 1)} - body
        for (x, y) in sh: img[y][x] = 0xD
        for (x, y) in ring: img[y][x] = outline
        for (x, y) in ink: img[y][x] = fill(y - y0)
    # brush lettering (BANZAI! stays block: too small to brush). Largest size whose ink + outline + shadow keeps
    # off the shared blank cells (usable: rows 16-31 x>=16, rows 32-47 x<=175), found by search.
    q = joingfx.brush_mask('QUOTA CLEAR!', 182, 28.5)
    layer(q, 17, 17, lambda r: BAND[(r // 2) % len(BAND)], 0xF, (3, 2))
    b = m['BANZAI!']
    layer(b, 64 + (64 - len(b[0]) - 3) // 2, 2, lambda r: 0xA, 0x9, (1, 1))
    return img


def apply_banner(c3, c4, d):
    img = render_banner(); cells = banner_cells(d)
    for c in range(12):
        for r in range(4):
            px = [row[c*16:(c + 1)*16] for row in img[r*16:(r + 1)*16]]
            t = cells[c][r]
            if t == BANNER_BLANK:
                assert not any(any(row) for row in px), 'banner art spills into blank cell col %d row %d' % (c, r)
                continue
            assert 0xB4F9 <= t <= 0xB512, hex(t)
            pairfont.put_tile(c3, c4, t - 0x8000, px)


def apply(c3, c4, d=None):
    """c3/c4: bytearrays of the C ROM pair holding tiles 0x8000-0xFFFF; d: P ROM (big-endian) for the banner layout."""
    if d is not None: apply_banner(c3, c4, d)
    for text, tiles, layout in ITEMS:
        for t, px in zip(tiles, render(text, len(tiles), layout)):
            if t >= 0xFB39:     # padding area: must still be empty
                o = (t - 0x8000) * 64
                assert not any(c3[o:o + 64]) and not any(c4[o:o + 64]), 'tile 0x%X not free' % t
            pairfont.put_tile(c3, c4, t - 0x8000, px)


if __name__ == '__main__':
    from PIL import Image
    pal = [(0, 0, 80), (0, 0, 0), (60, 30, 0)] + [(255, 255 - i * 14, 40) for i in range(13)]
    W = 16 * max(len(t) for _, t, _ in ITEMS)
    im = Image.new('RGB', (W, 20 * len(ITEMS)), pal[0])
    for k, (text, tiles, layout) in enumerate(ITEMS):
        for i, px in enumerate(render(text, len(tiles), layout)):
            for y in range(16):
                for x in range(16):
                    if px[y][x]: im.putpixel((i * 16 + x, k * 20 + y), pal[px[y][x]])
    im.resize((W * 4, 80 * len(ITEMS)), Image.NEAREST).save(sys.argv[1])
