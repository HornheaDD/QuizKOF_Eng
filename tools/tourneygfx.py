"""Colosseum tournament lettering: the TOURNAMENT table (第一試合 / 第二試合 / 準決勝 / 決勝) and the big banner before each
fight, now MATCH 1 / MATCH 2 / SEMIFINAL / FINAL in brush lettering (joingfx stroke alphabet).

Table: 4 records at 0x774C4 + 18n: `E2 pp` + 16 tile low bytes (8 columns x 2 tiles, 128x32, column by column).
No outline; fill graded by row over the height, 1 -> A from the top (final: A -> 1).
Banners: 第一試合 / 第二試合 at 0x7750C / 0x7753C, `E2 03` + 45 low bytes (15 columns x 3 tiles, 240x48); 準決勝 at 0x7756C,
`04 00` + 64 tile words (16 columns x 4, 256x64); 決勝 at 0x775EE, `04 00` + 56 words (14 columns x 4, 224x64).
Outline E, drop shadow F down-right; fill cycles through 1-C, by row (matches 1-2) or diagonally (semifinal, final).
Shared blank cell 0xE2B1. The records are rewritten in place (same length, so the positions stay).

Tiles: identical cells are stored once. The table reuses the original lettering tiles of page 0xE2 (0xE2AD-0xE2FC), the
semifinal / final banners 0xE2FD-0xE32C and then padding 0xFB9C+, matches 1-2 padding in page 0xFD (0xFD93+, the first
one is their blank).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import pairfont, titlegfx, joingfx

BLANK = 0xE2B1
TABLE = [('MATCH 1', 0x774C4, 0x00), ('MATCH 2', 0x774D6, 0x0F), ('SEMIFINAL', 0x774E8, 0x01), ('FINAL', 0x774FA, 0x02)]
ROUNDS = [('MATCH 1', 0x7750C), ('MATCH 2', 0x7753C)]
FINALS = [('SEMIFINAL', 0x7756C, 16), ('FINAL', 0x775EE, 14)]          # address of the `04 00` word, columns
TABLE_TILES = [t for t in range(0xE2AD, 0xE2FD) if t != BLANK]
FINAL_TILES = list(range(0xE2FD, 0xE32D)) + list(range(0xFB9C, 0xFBD3))   # 0xFBD3+: joingfx P1 boxes
ROUND_TILES = list(range(0xFD93, 0xFE00))


WIDTHS = {**joingfx.CW, 'F': .82}          # closes the gap after the F


def lettering(text, W, H, h, lw, stroke, gap, shift=0, slant=.12, S=4):
    """Ink mask (W x H) of text in brush strokes: letters h high, lw wide, centred, then moved right by
    shift pixels (measured in MAME: the block is not always centred in its box / on the screen)."""
    def width(t): return sum(lw * WIDTHS.get(c, 1.0) for c in t) + gap * (len(t) - 1) + h * slant
    x0 = (W - width(text)) / 2 + shift; y0 = (H - h) / 2
    big = Image.new('L', (W * S, H * S), 0)
    joingfx.draw_word(ImageDraw.Draw(big), text, x0 * S, y0 * S, lw * S, h * S, gap * S, stroke * S, slant=slant, seed=5,
                      cw_over=WIDTHS)
    small = big.resize((W, H), Image.BOX)
    return [[small.getpixel((x, y)) >= 110 for x in range(W)] for y in range(H)]


def render_table(text, final):
    W, H = 128, 32
    wide = len(text) > 7
    body = lettering(text, W, H, 24, 11.6 if wide else 13.5, 3.2 if wide else 3.8, 2.4 if wide else 3.2,
                     shift={'MATCH 1': 5, 'MATCH 2': 5}.get(text, 6))
    ys = [y for y in range(H) if any(body[y])]
    top, n = ys[0], ys[-1] - ys[0]
    ramp = lambda y: 1 + (y - top) * 9 // n
    return [[(11 - ramp(y) if final else ramp(y)) if body[y][x] else 0 for x in range(W)] for y in range(H)]


def finish(body, W, H, fill, depth):
    out = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if body[y][x]: out[y][x] = fill(x, y)
            elif any(0 <= y + dy < H and 0 <= x + dx < W and body[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                out[y][x] = 0xE
    solid = [[bool(v) for v in r] for r in out]
    for y in range(H):
        for x in range(W):
            if not out[y][x] and any(y >= k and x >= k and solid[y - k][x - k] for k in range(1, depth + 1)):
                out[y][x] = 0xF
    return out


def render_round(text):
    body = lettering(text, 240, 48, 37, 27, 6.6, 6)
    return finish(body, 240, 48, lambda x, y: 12 - (y + 3) % 12, 3)


def render_final(text, cols):
    W = cols * 16
    body = lettering(text, W, 64, 50, 23, 6.2, 4.4, shift=-5) if len(text) > 5 else lettering(text, W, 64, 52, 34, 8, 8, shift=6)
    return finish(body, W, 64, lambda x, y: 1 + (x - y) % 12, 4)


def cells(can, rows):
    return [[r[c * 16:c * 16 + 16] for r in can[k * 16:k * 16 + 16]] for c in range(len(can[0]) // 16) for k in range(rows)]


class Pool:
    """Hands out tiles, storing identical cells once; empty cells give the blank tile."""
    def __init__(self, tiles, blank, c3, c4):
        self.free, self.blank, self.seen, self.c3, self.c4 = list(tiles), blank, {}, c3, c4

    def put(self, px):
        if not any(any(r) for r in px): return self.blank
        key = tuple(map(tuple, px))
        if key not in self.seen:
            if not self.free: raise SystemExit('tourneygfx: out of tiles')
            t = self.free.pop(0)
            if t >= 0xFB39 and any(any(r) for r in titlegfx.tile_px(self.c3, self.c4, t - 0x8000)):
                raise SystemExit('tourneygfx: tile %X not free' % t)
            pairfont.put_tile(self.c3, self.c4, t - 0x8000, px); self.seen[key] = t
        return self.seen[key]


def apply(d, c3, c4):
    assert not any(any(r) for r in titlegfx.tile_px(c3, c4, BLANK - 0x8000)), 'blank cell moved'
    pool = Pool(TABLE_TILES, BLANK, c3, c4)
    for text, a, pal in TABLE:
        assert d[a] == 0xE2 and d[a + 1] == pal, 'table record %X moved' % a
        d[a + 2:a + 18] = bytes(pool.put(px) & 0xFF for px in cells(render_table(text, text == 'FINAL'), 2))
    assert not any(any(r) for r in titlegfx.tile_px(c3, c4, ROUND_TILES[0] - 0x8000))
    pool = Pool(ROUND_TILES[1:], ROUND_TILES[0], c3, c4)
    for text, a in ROUNDS:
        assert d[a:a + 5].hex() == 'e203d9dadb', 'banner record %X moved' % a
        d[a] = ROUND_TILES[0] >> 8
        d[a + 2:a + 47] = bytes(pool.put(px) & 0xFF for px in cells(render_round(text), 3))
    pool = Pool(FINAL_TILES, BLANK, c3, c4)
    for text, a, cols in FINALS:
        assert d[a:a + 2].hex() == '0400' and d[a + 2] in (0xE2, 0xE3), 'banner record %X moved' % a
        for i, px in enumerate(cells(render_final(text, cols), 4)):
            d[a + 2 + 2 * i:a + 4 + 2 * i] = pool.put(px).to_bytes(2, 'big')
