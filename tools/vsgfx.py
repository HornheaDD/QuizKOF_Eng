"""VS screen fighter names (テリー VS 舞 ...), the bout banners 一本目 / 二本目 / 最終戦 and the fight-start banner 始め.

Names: 96x48 sprite blocks (6 columns x 3 tiles, column by column), brush lettering, red-yellow-red horizontal bands
(palette 1..13 is a red -> yellow -> red ramp), navy (F) shadow down-right. Ten layout records:
  覇王丸 0x67272 `B3 01` + 18 tile low bytes        リョウ 0x67288 18 full tile words (0xB3F3-0xB404)
  テリー 舞 ロバート ナコルル タクマ クラウザー ギース 天草四郎: 0x672AC.. `B4 01` + 18 low bytes, 20 bytes apart
Some cells use the shared blank 0xB411 and テリー / タクマ share tile 0xB40A, so every name gets 18 new tiles in
the C3/C4 padding and its record is repointed (page byte + low bytes, or the tile words); old tiles untouched.

始め: two 64x64 blocks shown 48 px apart (x 72 and x 184): `B4 02` records 0x6734C (0xB488-0xB497) and 0x6735E
(0xB498-0xB4A6, one cell = shared blank 0xB411, kept blank). Diagonal colour stripes 1..A along x+y, F shadow
down-right (the 勝ち style, see wingfx.py). Redrawn in place as READY / GO! in brush lettering.

Bout banners (VS mode, before each bout): 96x48, `B8 00` + 18 low bytes at 0x6A1D2 / 0x6A1E6 / 0x6A1FA (二本目 shares
本目 with 一本目). Fill red (7) shading to a yellow band (1) low in the letters, white (E) outline, black (F) shadow
down-right. New tiles for each (0xFD60..), records repointed: BOUT 1 / BOUT 2 / FINAL BOUT (two lines), brush lettering.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, titlegfx, joingfx
from PIL import Image, ImageDraw
from shopgfx import G13

G = dict(G13)
G['!'] = ['11'] * 9 + ['..', '..', '11', '11']
G['V'] = ['11.11'] * 9 + ['.111.', '.111.', '.111.', '..1..']
G['J'] = ['..111', '..111'] + ['...11'] * 8 + ['11.11', '11111', '.111.']

# (name, record address, kind): kind 'lo' = page byte + 18 low bytes at addr+2, 'words' = 18 tile words at addr
NAMES = [('HAOHMARU', 0x67272, 'lo'), ('RYO', 0x67288, 'words'),
         ('TERRY', 0x672AC, 'lo'), ('MAI', 0x672C0, 'lo'), ('ROBERT', 0x672D4, 'lo'), ('NAKORURU', 0x672E8, 'lo'),
         ('TAKUMA', 0x672FC, 'lo'), ('KRAUSER', 0x67310, 'lo'), ('GEESE', 0x67324, 'lo'), ('AMAKUSA', 0x67338, 'lo')]
NAME_PAGE_OLD = {0x67272: 0xB3}
# new tiles: 18 per name; names 0-5 in 0xFF88.., 6-9 in 0xFEA0.. (padding)
def name_tiles(k):
    base = 0xFF88 + 18 * k if k < 6 else 0xFEA0 + 18 * (k - 6)
    return [base + i for i in range(18)]

NW, NH = 96, 48
N_TOP, N_H, N_SX, N_GAP = 6, 34, 2, 2


def band(y):
    return 13 - ((y - N_TOP) % 12)          # 13 .. 2 repeating: red -> yellow -> red stripes


def text_w(text, sx, gap):
    return sum(len(G[c][0]) * sx for c in text) + gap * (len(text) - 1)


def render_name(text, S=4):
    """Brush lettering (joingfx stroke alphabet), red-yellow bands by row, navy shadow down-right.
    Letters keep at least ASPECT width/height: long names get shorter letters (centred on the same middle row)."""
    mid, hmax, slant, gap, ASPECT = 23, 34, .12, 1.8, .40
    n = len(text)
    units = sum(joingfx.CW.get(c, 1.0) for c in text)
    def fit(h):
        stroke = min(4.4, max(2.6, h * .13))
        avail = NW - 8 - stroke * 1.2 - h * slant - gap * (n - 1)
        return min(h * .55, avail / units), stroke
    h = hmax
    while fit(h)[0] < ASPECT * h: h -= .5
    lw, stroke = fit(h)
    big = Image.new('L', (NW * S, NH * S), 0)
    dr = ImageDraw.Draw(big)
    w = units * lw + gap * (n - 1) + h * slant
    x0 = (NW - 3 - w) / 2 + stroke * .2
    joingfx.draw_word(dr, text, x0 * S, (mid - h / 2) * S, lw * S, h * S, gap * S, stroke * S, slant=slant, seed=n)
    small = big.resize((NW, NH), Image.BOX)
    body = [[small.getpixel((x, y)) >= 110 for x in range(NW)] for y in range(NH)]
    top = min(y for y in range(NH) if any(body[y]))
    can = [[0] * NW for _ in range(NH)]
    for y in range(NH):
        for x in range(NW):
            if body[y][x]:
                can[y][x] = 13 - ((y - top) % 12)
            elif any(0 <= y - dy < NH and 0 <= x - dx < NW and body[y - dy][x - dx]
                     for dx, dy in ((1, 0), (0, 1), (1, 1), (2, 2), (1, 2), (2, 1), (2, 3), (3, 2))):
                can[y][x] = 0xF
    assert not any(can[y][x] for y in range(NH) for x in (0, NW - 1)), text
    return can


BEGIN = [('READY', 0x6734C), ('GO!', 0x6735E)]
BLANK = 0xB411
B_TOP, B_H, B_GAP, B_SHADOW = 17, 29, 2, 3


def render_begin(text):
    sx = 3 if text_w(text, 3, B_GAP) <= 64 - B_SHADOW - 2 else 2
    w = text_w(text, sx, B_GAP)
    assert w <= 64 - B_SHADOW, text
    body = [[0] * 64 for _ in range(64)]
    x = (64 - B_SHADOW - w) // 2
    for ch in text:
        g = G[ch]
        for y in range(B_H):
            row = g[min(12, y * 13 // B_H)]
            for xx in range(len(row) * sx):
                if row[xx // sx] == '1': body[B_TOP + y][x + xx] = 1
        x += len(g[0]) * sx + B_GAP
    can = [[0] * 64 for _ in range(64)]
    for y in range(64):
        for x in range(64):
            if body[y][x]:
                can[y][x] = 1 + (-(x + y)) % 10
            elif any(0 <= y - d < 64 and 0 <= x - d < 64 and body[y - d][x - d] for d in range(1, B_SHADOW + 1)):
                can[y][x] = 0xF
    return can


def name_cells(can):
    """18 cells, column by column (3 per column)."""
    return [[row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]] for c in range(6) for r in range(3)]


BOUTS = [(['BOUT 1'], 0x6A1D2), (['BOUT 2'], 0x6A1E6), (['FINAL', 'BOUT'], 0x6A1FA)]
BOUT_TILE0 = 0xFD60
# fill colour by height within a line (sampled from 一本目: red top 45%, yellow band at ~62%, red at the bottom)
PROFILE = [7] * 21 + [6, 5, 4, 4, 3, 3, 2, 2, 1, 1, 2, 2, 3, 3, 4, 5, 6, 7, 7]


def bout_tiles(k):
    return [BOUT_TILE0 + 18 * k + i for i in range(18)]


def render_bout(lines):
    W, H = 96, 48
    body = [[0] * W for _ in range(H)]
    if len(lines) == 1:
        spec = [(lines[0], 2, 6, 34)]                   # text, x scale, top, height
    else:
        spec = []                                           # two lines, brush lettering, common height
        hh = min(len(joingfx.brush_mask(t, 86, 20)) for t in lines)
        for t, top in zip(lines, (2, 25)):
            m = joingfx.brush_mask(t, 86, hh)
            h, w = len(m), len(m[0]); x0 = (W - 3 - w) // 2; y0 = top + (20 - h) // 2
            for y in range(h):
                for x in range(w):
                    if m[y][x] == '#': body[y0 + y][x0 + x] = PROFILE[min(len(PROFILE) - 1, y * len(PROFILE) // h)]
    if len(lines) == 1:                                   # single line: brush lettering (joingfx), like the names
        m = joingfx.brush_mask(lines[0], 86, 34)
        h, w = len(m), len(m[0]); x0 = (W - 3 - w) // 2; y0 = 6 + (34 - h) // 2
        for y in range(h):
            for x in range(w):
                if m[y][x] == '#': body[y0 + y][x0 + x] = PROFILE[min(len(PROFILE) - 1, y * len(PROFILE) // h)]
        spec = []
    for text, sx, top, h in spec:
        w = sum(2 * sx if c == ' ' else len(G[c][0]) * sx for c in text) + 3 * (len(text) - 1)
        assert w <= W - 6, text
        x = (W - 3 - w) // 2
        for ch in text:
            if ch == ' ': x += 2 * sx + 3; continue
            g = G[ch]
            for y in range(h):
                row = g[min(12, y * 13 // h)]
                for xx in range(len(row) * sx):
                    if row[xx // sx] == '1':
                        body[top + y][x + xx] = PROFILE[min(len(PROFILE) - 1, y * len(PROFILE) // h)]
            x += len(g[0]) * sx + 3
    can = [r[:] for r in body]
    near = lambda y, x, d: any(0 <= y + dy < H and 0 <= x + dx < W and body[y + dy][x + dx]
                               for dy in range(-d, d + 1) for dx in range(-d, d + 1))
    for y in range(H):
        for x in range(W):
            if not body[y][x] and near(y, x, 1): can[y][x] = 0xE
    out = [r[:] for r in can]
    for y in range(H):
        for x in range(W):
            if not can[y][x] and any(0 <= y - d < H and 0 <= x - d < W and can[y - d][x - d] for d in (1, 2)):
                out[y][x] = 0xF
    return out


def apply(d, c3, c4):
    for k, (text, a, kind) in enumerate(NAMES):
        tiles = name_tiles(k)
        if kind == 'words':
            old = [int.from_bytes(d[a + 2 * i:a + 2 * i + 2], 'big') for i in range(18)]
            assert old == list(range(0xB3F3, 0xB405)), 'RYO name record moved'
            for i, t in enumerate(tiles): d[a + 2 * i:a + 2 * i + 2] = t.to_bytes(2, 'big')
        else:
            assert d[a] == NAME_PAGE_OLD.get(a, 0xB4) and d[a + 1] == 1, 'name record %X moved' % a
            pages = {t >> 8 for t in tiles}
            assert len(pages) == 1
            d[a] = pages.pop()
            d[a + 2:a + 20] = bytes(t & 0xFF for t in tiles)
        for t, px in zip(tiles, name_cells(render_name(text))):
            assert not any(any(r) for r in titlegfx.tile_px(c3, c4, t - 0x8000)), 'tile %X not free' % t
            pairfont.put_tile(c3, c4, t - 0x8000, px)
    for k, (lines, a) in enumerate(BOUTS):
        assert d[a] == 0xB8 and d[a + 1] == 0, 'bout record %X moved' % a
        tiles = bout_tiles(k)
        d[a] = tiles[0] >> 8
        d[a + 2:a + 20] = bytes(t & 0xFF for t in tiles)
        for t, px in zip(tiles, name_cells(render_bout(lines))):
            assert not any(any(r) for r in titlegfx.tile_px(c3, c4, t - 0x8000)), 'tile %X not free' % t
            pairfont.put_tile(c3, c4, t - 0x8000, px)
    lows = {text: [d[a + 2 + i] for i in range(16)] for text, a in BEGIN}
    fits = joingfx.brush_fit([(text, {(i // 4, i % 4) for i, lo in enumerate(lows[text]) if 0xB400 | lo == BLANK})
                              for text, _ in BEGIN])
    for (text, a), placed in zip(BEGIN, fits):
        assert d[a] == 0xB4 and d[a + 1] == 2, 'begin record %X moved' % a
        can = joingfx.stripe_block(placed)          # brush lettering; render_begin() is the older block version
        for c in range(4):
            for r in range(4):
                t = 0xB400 | d[a + 2 + c * 4 + r]
                px = [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]]
                if t == BLANK:
                    assert not any(v for row in px for v in row), 'letters on the shared blank tile'
                    continue
                pairfont.put_tile(c3, c4, t - 0x8000, px)
