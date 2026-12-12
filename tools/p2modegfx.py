"""P2 join (mid-story): P2's mode choice box ストーリー / 対戦 (up / down arrows) -> STORY / VS QUIZ, and the card
shown when P2 picks VS: 挑戦者現る! / 対戦クイズ画面に移ります。 -> NEW CHALLENGER! / GET READY FOR A QUIZ BATTLE!

Each word is a 48x16 strip of 3 tiles placed by `DF pp <3 tile low bytes> FF` records (two sets, one per highlight
state: 0x76062 / 0x76076 = 対戦 0xDFAF-0xDFB1, 0x76068 / 0x7607C = ストーリー 0xDFB2-0xDFB4; palettes 215 dim /
216 lit). 対戦's middle tile is empty (possibly a shared blank), so both words get new tiles 0xFF00-0xFF05 (C3/C4
padding) and the records are repointed. Style as the original: fill colour = row number (1-14, red -> orange ->
red gradient in palette 216), colour F outline (white when lit, grey-blue when dim).

Challenger card: one 208x64 block (13 columns x 4 tiles, palette 32) from a packed map at 0x38256 (format in
titlegfx.py; here one 32-tile run + one 20-tile run that continue across columns), original tiles 0x5651-0x5682
with 0x5651 reused as blank. Every cell gets a new tile 0xFE15 + col*4 + row and the map is rewritten in place
(same length). Style: fill colour by row, 15 yellow at the top -> 2 red at the bottom, colour 1 (purple) shadow
right / below. Both lines in brush lettering (joingfx); the small bottom line opens up its Q and R.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, titlegfx, joingfx
from vsgfx import G as G0

G = dict(G0)
G['Z'] = ['111111'] * 2 + ['....11', '...11.', '...11.', '..11..', '..11..', '.11...', '.11...', '11....', '11....'] + \
         ['111111'] * 2

WORDS = [('VS QUIZ', (0x76062, 0x76076), (0xAF, 0xB0, 0xB1)),
         ('STORY',   (0x76068, 0x7607C), (0xB2, 0xB3, 0xB4))]
PAGE_OLD, PAGE_NEW, LO_NEW = 0xDF, 0xFF, 0x00     # new tiles 0xFF00 + 3 * word + column
SPACE = 3


def render(text):
    """48x16: letters in rows 1-14 (the 13-row font with its middle row doubled), F outline."""
    rows = lambda g: g[:7] + g[6:]
    w = sum(SPACE if c == ' ' else len(G[c][0]) for c in text) + len(text) - 1
    assert w + 2 <= 48, text
    body = [[0] * 48 for _ in range(16)]
    x = (48 - w) // 2
    for ch in text:
        if ch == ' ': x += SPACE + 1; continue
        for r, row in enumerate(rows(G[ch])):
            for c, v in enumerate(row):
                if v == '1': body[1 + r][x + c] = 1 + r
        x += len(G[ch][0]) + 1
    can = [r[:] for r in body]
    for y in range(16):
        for x in range(48):
            if not body[y][x] and any(0 <= y + dy < 16 and 0 <= x + dx < 48 and body[y + dy][x + dx]
                                      for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                can[y][x] = 0xF
    return can


def apply(d, c3, c4):
    for k, (text, recs, old) in enumerate(WORDS):
        new = [LO_NEW + 3 * k + i for i in range(3)]
        for a in recs:
            assert d[a] == PAGE_OLD and tuple(d[a + 2:a + 5]) == old and d[a + 5] == 0xFF, 'P2 mode record %X moved' % a
            d[a] = PAGE_NEW
            d[a + 2:a + 5] = bytes(new)
        can = render(text)
        for i, lo in enumerate(new):
            t = (PAGE_NEW << 8 | lo) - 0x8000
            assert not any(any(r) for r in titlegfx.tile_px(c3, c4, t)), 'tile %X not free' % (t + 0x8000)
            pairfont.put_tile(c3, c4, t, [row[i * 16:i * 16 + 16] for row in can])


CARD_MAP = 0x38256
CARD_TILE0 = 0xFE15                  # 52 new tiles, padding (crawlgfx uses 0xFE00-0xFE14, attackgfx 0xFE80+)
CARD_TEXT = ('NEW CHALLENGER!', 'GET READY FOR A QUIZ BATTLE!')


# bottom line (~16 px brush): Q with a longer tail and an open counter, R with its leg notched off the bowl
L2_GLYPHS = {'Q': [([(.5, .04), (.2, .18), (.1, .52), (.26, .9), (.6, .97), (.88, .72), (.9, .3), (.68, .06), (.42, .06)],
                    'press', 'stop'), ([(.5, .62), (.8, .88), (1.12, 1.08)], 'press', 'taper')]}
L2_HOLES = {**joingfx.HOLES, 'Q': [[(.36, .26), (.64, .26), (.62, .58), (.36, .6)]],
            'R': [[(.32, .16), (.66, .16), (.62, .4), (.32, .42)], [(.55, .56), (1.12, .56), (1.12, .96)]]}
L2_WIDTHS = {'Q': 1.25, 'R': 1.05}


def render_card(l1, l2):
    W, H = 208, 64
    body = [[0] * W for _ in range(H)]
    m = joingfx.brush_mask(l1, 202, 30)
    h, w = len(m), len(m[0]); x0 = (W - 2 - w) // 2; y0 = 1 + (30 - h) // 2
    for y in range(h):
        for x in range(w):
            if m[y][x] == '#': body[y0 + y][x0 + x] = max(2, 15 - int(y * 14 / h))
    m = joingfx.brush_mask(l2, 202, 18, holes=L2_HOLES, cw_over=L2_WIDTHS, glyphs=L2_GLYPHS)
    h, w = len(m), len(m[0]); x0 = (W - 2 - w) // 2; y0 = 37 + (18 - h) // 2
    for y in range(h):
        for x in range(w):
            if m[y][x] == '#': body[y0 + y][x0 + x] = max(2, 15 - int(y * 14 / h))
    can = [r[:] for r in body]
    for y in range(H):
        for x in range(W):
            if not body[y][x] and any(y - dy >= 0 and x - dx >= 0 and body[y - dy][x - dx]
                                      for dx, dy in ((1, 0), (0, 1), (1, 1))):
                can[y][x] = 1
    return can


def apply_card(d, c3, c4):
    a = CARD_MAP
    old = bytes([13, 4, 0xFF, 0, 0, 0x56, 0x51, 0x51]) + bytes(range(0x52, 0x70)) + bytes([0x13]) + \
          bytes(range(0x70, 0x81)) + bytes([0x51, 0x81, 0x82])
    assert d[a:a + len(old)] == old, 'challenger card map moved'
    lows = [(CARD_TILE0 + k) & 0xFF for k in range(52)]          # cell k = col * 4 + row (column order)
    new = bytes([13, 4, 0xFF, 0, 0, CARD_TILE0 >> 8]) + bytes(lows[:32]) + bytes([0x13]) + bytes(lows[32:])
    assert len(new) == len(old) and {CARD_TILE0 >> 8} == {(CARD_TILE0 + k) >> 8 for k in range(52)}
    d[a:a + len(new)] = new
    can = render_card(*CARD_TEXT)
    for k in range(52):
        c, r = divmod(k, 4)
        t = CARD_TILE0 + k - 0x8000
        assert not any(any(row) for row in titlegfx.tile_px(c3, c4, t)), 'tile %X not free' % (t + 0x8000)
        pairfont.put_tile(c3, c4, t, [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]])
