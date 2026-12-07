"""Slot Quiz reels (CHANCE): three reels of 48x32 symbols (3 columns x 2 tiles, C1/C2, palette 160), set by
stopping them with A / B / C: genre, difficulty, number of choices.

Each reel strip is a sprite map in the P ROM: `63 00` (tile page, palette) + 3 columns x 32 tile low bytes
(column by column; every symbol is a 2-tile pair per column, the 7 symbol 0x6354 / 0x636A / 0x6380 first).
  genre      0x4ABF0: ジャンル names, 10 symbols, column c tiles 0x6356 / 0x636C / 0x6382 + 2 * genre (all unique):
             redrawn in place
  difficulty 0x4AC52: 難易度N, columns 1-2 shared by all four symbols, only the digit tile differs
  choices    0x4ACB4: N択, digit tiles per symbol, 択 shared
Shared tiles would pin the English to the Japanese layout (and page 0x63 has no free tiles), so the difficulty
and choices maps move to page 0xFF (C3/C4 padding 0xFF26+): every symbol gets its own 6 tiles, the 7 symbol is
copied over once, and the original tiles are left as they are.
Style as the original: white symbol (colour F), one ink colour per reel (genre 2 magenta, difficulty 1,
choices 4), colour E shadow right of / below the strokes. Lettering: the shop/HUD 13-row font.
English: genre names as in the dialogue's genre list (two lines where needed), LEVEL N, N CHOICES.

MEDAL labels (left panel, already English in the original): five small boxes (3 / 2 / 1 / 2 / 3 MEDAL), each the
right part of tile 0x166C-0x1670 + 0x1672-0x1675 (0x1672 serves both 3 MEDAL boxes), palette 49. The original
5-row MEDAL with a right/below shadow closes up; redrawn 6 rows tall (the digit's height) with 1-px strokes,
red at the top to orange at the bottom (colours 3 2 1, as the original), shadow (E) only below, so the 1-px gaps
between the letters stay open. The digits and boxes are kept.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont
from titlegfx import tile_px
from shopgfx import G13

G = dict(G13)
G['4'] = ['...11', '..111', '.1111', '.1111', '11.11', '11.11', '11.11', '11111', '11111', '...11', '...11', '...11',
          '...11']
G['.'] = ['..'] * 11 + ['11', '11']
# 4-wide digits for N CHOICES (with the 5-wide ones the line only fits with a 2-px gap, which the shadow fills)
NARROW = {'2': ['.11.', '1111', '1.11', '..11', '..11', '.111', '.11.', '111.', '11..', '11..', '11..', '1111', '1111'],
          '3': ['111.', '1111', '..11', '..11', '..11', '.111', '.11.', '.111', '..11', '..11', '..11', '1111', '111.'],
          '4': ['..11', '..11', '.111', '.111', '1.11', '1.11', '1.11', '1111', '1111', '..11', '..11', '..11', '..11']}
BG, SHADOW = 0xF, 0xE
SPACE = 3

GENRE_COLS = (0x6356, 0x636C, 0x6382)
GENRES = [['GENERAL'], ['SPORTS'], ['POLITICS', '& ECON.'], ['ANIME', '& MANGA'], ['GAMES'], ['LIT. &', 'HISTORY'],
          ['CARS', '& BIKES'], ['SHOWBIZ', '& MUSIC'], ['MOVIES'], ['NEO GEO', 'TRIVIA']]
GENRE_MAP = 0x4ABF0
LEVEL_MAP, CHOICE_MAP = 0x4AC52, 0x4ACB4
SEVEN = (0x54, 0x6A, 0x80)                     # the 7 symbol's top tile low byte per column (page 0x63)
LEVEL_KEY = {0x9A: 1, 0x9C: 4, 0x9E: 2, 0xA0: 3}   # column 3 top low byte -> digit
CHOICE_KEY = {0xA2: 4, 0xA4: 3, 0xA6: 2}           # column 1 top low byte -> digit
NEW_PAGE, NEW_LO = 0xFF, 0x26                  # 0xFF26-0xFF55: 7 symbol, then 6 tiles per symbol
INK = {'genre': 2, 'level': 1, 'choices': 4}


def glyph(ch, h):
    g = G[ch]
    return g if h == 13 else [g[min(12, int(r * 13 / h))] for r in range(h)]


def width(text):
    return sum(SPACE if c == ' ' else len(G[c][0]) + 1 for c in text) - 1


def draw(body, text, x, top, h):
    for ch in text:
        if ch == ' ': x += SPACE; continue
        g = glyph(ch, h)
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[top + r][x + c] = 1
        x += len(g[0]) + 1


def finish(body, ink):
    can = [[BG] * 48 for _ in range(32)]
    for y in range(32):
        for x in range(48):
            if body[y][x]: can[y][x] = ink
            elif (x and body[y][x - 1]) or (y and body[y - 1][x]) or (x and y and body[y - 1][x - 1]):
                can[y][x] = SHADOW
    return can


def blank():
    return [[0] * 48 for _ in range(32)]


def genre(lines):
    body = blank()
    if len(lines) == 1:
        w = width(lines[0]); assert w + 1 <= 46, lines
        draw(body, lines[0], (47 - w) // 2, 9, 13)
    else:
        for (text, top) in zip(lines, (4, 17)):
            w = width(text); assert w + 1 <= 46, lines
            draw(body, text, (47 - w) // 2, top, 11)
    return finish(body, INK['genre'])


def level(n):
    body = blank()
    text = 'LEVEL %d' % n
    w = width(text); assert w + 1 <= 46
    draw(body, text, (47 - w) // 2, 9, 13)
    return finish(body, INK['level'])


def choices(n):
    body = blank()
    digit = NARROW[str(n)]
    dw, gap = len(digit[0]), 3
    w = dw + gap + width('CHOICES'); assert w + 1 <= 46, w
    x = (47 - w) // 2
    for r, row in enumerate(digit):
        for c, v in enumerate(row):
            if v == '1': body[9 + r][x + c] = 1
    draw(body, 'CHOICES', x + dw + gap, 9, 13)
    return finish(body, INK['choices'])


def cells(can, col):
    return [[row[col * 16:col * 16 + 16] for row in can[h * 16:h * 16 + 16]] for h in range(2)]


def genre_tiles():
    """-> {tile: 16x16 px} for the genre reel (in place, page 0x63)."""
    out = {}
    for g, lines in enumerate(GENRES):
        can = genre(lines)
        for c, t0 in enumerate(GENRE_COLS):
            for h, px in enumerate(cells(can, c)): out[t0 + 2 * g + h] = px
    return out


def read_map(d, a):
    assert d[a] == 0x63 and d[a + 1] == 0x00, 'slot reel map %X moved' % a
    return [list(d[a + 2 + c * 32:a + 2 + c * 32 + 32]) for c in range(3)]


def move_reels(d, c1, c2):
    """Repoint the difficulty and choices maps to page 0xFF. -> {tile: px} for the new tiles."""
    out = {}; nxt = [NEW_LO]
    def alloc(can_cells):
        lo = nxt[0]; nxt[0] += 6
        for c in range(3):
            for h in range(2): out[(NEW_PAGE << 8) | (lo + c * 2 + h)] = can_cells[c][h]
        return lo
    seven = [[tile_px(c1, c2, 0x6300 | (SEVEN[c] + h)) for h in range(2)] for c in range(3)]
    seven_lo = alloc(seven)
    for a, key_col, keys, make in ((LEVEL_MAP, 2, LEVEL_KEY, level), (CHOICE_MAP, 0, CHOICE_KEY, choices)):
        cols = read_map(d, a)
        new = {}
        for r in range(0, 32, 2):
            if cols[0][r] == SEVEN[0]:
                assert [cols[c][r] for c in range(3)] == list(SEVEN), 'reel %X row %d' % (a, r)
                lo = seven_lo
            else:
                n = keys[cols[key_col][r]]
                if n not in new:
                    can = make(n); new[n] = alloc([cells(can, c) for c in range(3)])
                lo = new[n]
            for c in range(3):
                assert cols[c][r + 1] in (cols[c][r] + 1, cols[c][r] + 2, cols[c][r] + 3), 'reel %X pairs' % a
                d[a + 2 + c * 32 + r] = lo + c * 2
                d[a + 2 + c * 32 + r + 1] = lo + c * 2 + 1
        d[a] = NEW_PAGE
    assert nxt[0] <= 0x80
    return out


def apply(d, c1, c2, c3, c4):
    """d: big-endian P ROM; c1/c2: C ROM pair for tiles 0-0x7FFF; c3/c4: for tiles 0x8000-0xFFFF."""
    used = {v for row in tile_px(c1, c2, GENRE_COLS[1]) for v in row}
    assert used <= {BG, SHADOW, INK['genre']} and BG in used, 'slot genre tiles moved'
    for t, px in genre_tiles().items():
        pairfont.put_tile(c1, c2, t, px)
    apply_medals(c1, c2)
    for t, px in move_reels(d, c1, c2).items():
        assert not any(any(r) for r in tile_px(c3, c4, t - 0x8000)), 'tile %X not free' % t
        pairfont.put_tile(c3, c4, t - 0x8000, px)


MEDAL_ROWS = [(0x166C, 0x1672), (0x166D, 0x1673), (0x166E, 0x1674), (0x166F, 0x1675), (0x1670, 0x1672)]
MEDAL_FONT = {'M': ['1...1', '11.11', '1.1.1', '1.1.1', '1...1', '1...1'], 'E': ['111', '1..', '11.', '1..', '1..', '111'],
              'D': ['11.', '1.1', '1.1', '1.1', '1.1', '11.'], 'A': ['.1.', '1.1', '1.1', '111', '1.1', '1.1'],
              'L': ['1.', '1.', '1.', '1.', '1.', '11']}
MEDAL_GRAD = [3, 3, 2, 2, 1, 1]
MEDAL_X = 8                                     # first letter column (digit at 2-5, its shadow at 6)


def medal(px):
    """px: 16x32 label (two tiles side by side) -> the same with MEDAL redrawn."""
    can = [r[:] for r in px]
    top = min(y for y in range(16) if 0xF in can[y])          # digit's first row
    bg = can[top - 1][10]
    x1 = max(x for x in range(32) if can[top - 1][x] == bg)   # last inner column of the box
    for y in range(top, top + 7):
        for x in range(MEDAL_X - 1, x1 + 1): can[y][x] = bg
    body = [[0] * 32 for _ in range(16)]
    x = MEDAL_X
    for ch in 'MEDAL':
        g = MEDAL_FONT[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[top + r][x + c] = MEDAL_GRAD[r]
        x += len(g[0]) + 1
    assert x - 2 <= x1, 'MEDAL too wide for its box'
    for y in range(16):
        for x in range(32):
            if body[y][x]: can[y][x] = body[y][x]
            elif y and body[y - 1][x] and can[y][x] == bg: can[y][x] = SHADOW
    return can


def apply_medals(c1, c2):
    out = {}
    for t1, t2 in MEDAL_ROWS:
        px = [a + b for a, b in zip(tile_px(c1, c2, t1), tile_px(c1, c2, t2))]
        assert 0xF in sum(px, []), 'MEDAL label tiles moved'
        can = medal(px)
        for t, half in ((t1, [r[:16] for r in can]), (t2, [r[16:] for r in can])):
            assert out.get(t, half) == half, 'shared MEDAL tile %X differs' % t
            out[t] = half
    for t, px in out.items():
        pairfont.put_tile(c1, c2, t, px)
