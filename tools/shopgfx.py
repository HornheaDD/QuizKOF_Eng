"""Item shop screen: sprite lettering in C3/C4 (item plates) and C1/C2 (banner, gold label).

Item plates: 64x32 frames, table at 0x6A01E, 10 bytes each: tile high byte (0xB7), palette (+144 on screen),
8 tile low bytes = 4 columns x (top, bottom). 30 frames: 0-9 genre names (genre select / slot reels), 10 1UP,
11 2UP, 12 全回復, 13 倍消し, 14 ?, 15 スピードUP, 16 2択, 17 3択, 18 タイムスロー, 19 ジャンルセレクト, 20 ノルマ1減,
21 ノルマ2減, 22 買わない, 23 blank plate, 24 全部必殺技, 25 全部大キック, 26 全部大パンチ, 27 パワー倍増, 28 敵ライフ減,
29 捨てない. Genre plates 0, 5, 7 and 9 use the shared blank tile where the English needs ink, so those
frames move to new tiles 0xFF06-0xFF25 (C3/C4 padding; GENRE_NEW). Plate colour F; each frame has its own gradient fill (by row) and shadow colour, which are read
from the original art and reused. Tiles shared between frames are kept shared (the renders are checked to
agree on them); tile 0x2B is the shared blank plate and stays blank.

Banner LET'S TRY THE BEST SCORE!! (top left): 4x7 pixel caps, colour E on colour 3, rows 9-15 of the top tile
row of the backdrop sprites 1-9 (tiles 0x39B9 0x39C2 0x39CC 0x39D5 0x39DF 0x39E9 0x39F1 0x39FB 0x3A03),
box interior x 11-133.
所持金 (gold held, bottom left): tiles 0x39C0/0x39CA/0x39D3/0x39DD over 0x39C1/0x39CB/0x39D4/0x39DE, colour 1
background from x 16, text rows 9-23 coloured by row.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont
from titlegfx import tile_px

# ---------------------------------------------------------------- font (5-wide, 2-px strokes, 13 rows)
G13 = {
    'A': ['.111.', '11111'] + ['11.11'] * 4 + ['11111'] * 2 + ['11.11'] * 5,
    'B': ['1111.', '11111'] + ['11.11'] * 3 + ['1111.'] * 2 + ['11.11'] * 4 + ['11111', '1111.'],
    'C': ['.1111', '11111'] + ['11...'] * 9 + ['11111', '.1111'],
    'D': ['1111.', '11111'] + ['11.11'] * 9 + ['11111', '1111.'],
    'E': ['11111'] * 2 + ['11...'] * 3 + ['1111.'] * 2 + ['11...'] * 4 + ['11111'] * 2,
    'F': ['11111'] * 2 + ['11...'] * 3 + ['1111.'] * 2 + ['11...'] * 6,
    'G': ['.1111', '11111', '11...', '11...', '11...', '11.11', '11.11', '11.11', '11.11', '11.11', '11.11',
          '11111', '.1111'],
    'H': ['11.11'] * 5 + ['11111'] * 2 + ['11.11'] * 6,
    'I': ['11'] * 13,
    'K': ['11.11'] * 4 + ['1111.', '111..', '111..', '1111.'] + ['11.11'] * 5,
    'L': ['11...'] * 11 + ['11111'] * 2,
    'M': ['11...11', '111.111', '1111111', '11.1.11', '11.1.11'] + ['11...11'] * 8,
    'N': ['11..11', '111.11', '111.11', '111111', '111111', '11.111', '11.111'] + ['11..11'] * 6,
    'O': ['.111.', '11111'] + ['11.11'] * 9 + ['11111', '.111.'],
    'P': ['1111.', '11111'] + ['11.11'] * 4 + ['11111', '1111.'] + ['11...'] * 5,
    'Q': ['.111.', '11111'] + ['11.11'] * 8 + ['11111', '.1111', '...11'],
    'R': ['1111.', '11111'] + ['11.11'] * 3 + ['11111', '1111.'] + ['11.11'] * 6,
    'S': ['.1111', '11111', '11...', '11...', '111..', '.111.', '..111', '...11', '...11', '...11', '...11',
          '11111', '1111.'],
    'T': ['111111'] * 2 + ['..11..'] * 11,
    'U': ['11.11'] * 11 + ['11111', '.111.'],
    'W': ['11...11'] * 7 + ['11.1.11'] * 2 + ['1111111', '111.111', '11...11', '1.....1'],
    'X': ['11.11'] * 3 + ['.111.'] * 2 + ['..1..'] * 3 + ['.111.'] * 2 + ['11.11'] * 3,
    'Y': ['11..11'] * 4 + ['111111', '.1111.'] + ['..11..'] * 7,
    '1': ['.11', '111', '111'] + ['.11'] * 10,
    '2': ['.111.', '11111', '11.11', '...11', '...11', '..111', '.111.', '111..', '11...', '11...', '11...',
          '11111', '11111'],
    '3': ['.111.', '11111', '11.11', '...11', '...11', '..111', '..11.', '..111', '...11', '...11', '11.11',
          '11111', '.111.'],
    '-': ['....'] * 5 + ['1111'] * 2 + ['....'] * 6,
    "'": ['11', '11', '1.'] + ['..'] * 10,
    'V': ['11.11'] * 9 + ['.111.', '.111.', '.111.', '..1..'],
    'Z': ['111111'] * 2 + ['....11', '...11.', '...11.', '..11..', '..11..', '.11...', '.11...', '11....', '11....'] +
         ['111111'] * 2,
    '&': ['.111..', '11111.', '11.11.', '11.11.', '11111.', '.111..', '1111.1', '11.111', '11..11', '11..11',
          '11.111', '111111', '.111.1'],
}
SPACE = 3


def glyph(ch, h):
    g = G13[ch]
    if h == 13: return g
    return [g[min(12, int(r * 13 / h))] for r in range(h)]


def width(text, gap=1):
    return sum(SPACE if c == ' ' else len(G13[c][0]) + gap for c in text) - gap


# 6-wide C / H / O with 2-px counters (CHOICES: the 5-wide ones close up under the shadow)
WIDE = {
    'C': ['.11111', '111111', '11....', '11....', '11....', '11....', '11....', '11....', '11....', '11....',
          '11....', '111111', '.11111'],
    'H': ['11..11'] * 5 + ['111111'] * 2 + ['11..11'] * 6,
    'O': ['.1111.', '111111'] + ['11..11'] * 9 + ['111111', '.1111.'],
}


# ---------------------------------------------------------------- item plates
TABLE = 0x6A01E
PLATE = 0xF
BLANK = 0x2B
TWO = [(3, 13), (17, 13)]        # (top row, height) for two-line plates (shadow lands on rows 16 / 30)
ONE = [(9, 14)]

# frame -> (lines, layout)   layout: list of (top, height); a line is text, or (text, x0) to pin it
PLATES = {
    12: (['FULL', 'HEAL'], TWO),
    13: (['DOUBLE', 'POINTS'], TWO),
    15: (['SPEED', 'UP'], TWO),
    16: None, 17: None,          # 2 / 3 CHOICES: special layout below
    18: (['TIME', 'SLOW'], TWO),
    19: (['GENRE', 'SELECT'], TWO),
    20: None, 21: None,          # QUOTA -1 / -2: special layout below
    22: (['NO', 'THANKS'], TWO),
    24: ([('ALL', 20), 'SPECIALS'], TWO),
    25: ([('ALL BIG', 20), 'KICKS'], TWO),
    26: ([('ALL BIG', 20), 'PUNCHES'], TWO),
    27: (['POWER X2'], ONE),
    28: (['FOE LIFE', 'DOWN'], TWO),
    29: (["DON'T", 'DISCARD'], TWO),
    # genre names (GENRE SELECT): same wording as the dialogue's genre list
    0: (['GENERAL'], ONE),
    1: (['MOVIES'], ONE),
    2: (['SHOWBIZ', '& MUSIC'], TWO),
    3: (['SPORTS'], ONE),
    4: (['CARS', '& BIKES'], TWO),
    5: (['ANIME', '& MANGA'], TWO),
    6: (['LITERATURE', '& HISTORY'], TWO),
    7: (['GAMES'], ONE),
    8: (['POLITICS', '& ECONOMY'], TWO),
    9: (['NEO GEO', 'TRIVIA'], TWO),
}
# genre frames that use the shared blank plate tile (0x2B) where the English needs ink: whole frame moves to new
# tiles in C3/C4 padding (0xFF06 + 8 * n, column order top/bottom); the frame's tile high byte becomes 0xFF
GENRE_NEW = {0: 0xFF06, 5: 0xFF0E, 7: 0xFF16, 9: 0xFF1E}
# Per-plate colours (gradient top to bottom, per line; shadow), picked from each original's palette:
# the bright colours of its lettering for the fill, its darkest for the shadow (style() reads them
# automatically, but several originals mix outline colours into the lettering, which turns into stripes).
STYLES = {
    12: ([[9, 9, 9, 0xB]], 0xC),
    13: ([[9, 0xC, 0xC]], 0xB),
    15: ([[5, 4, 3, 2]], 0xB),
    16: ([[9, 9, 0xA, 0xB]], 0xE), 17: ([[9, 9, 0xA, 0xB]], 0xE),
    18: ([[0xE, 0xD, 0xC, 0xB]], 7),
    19: ([[5, 4, 3, 2]], 0xD),
    20: ([[9, 0xC, 0xC]], 0xB), 21: ([[9, 0xC, 0xC]], 0xB),
    22: ([[0xB, 0xA, 9, 8, 7, 6]], 0xE),
    24: ([[1], [8, 9, 0xA, 0xB]], 0xD), 25: ([[1], [8, 9, 0xA, 0xB]], 0xD), 26: ([[1], [8, 9, 0xA, 0xB]], 0xD),
    27: ([[8, 9, 0xA, 0xB, 0xC]], 0xD),
    28: ([[0xE, 5, 4, 3, 2]], 1),
    29: ([[0xB, 0xA, 9, 8, 7, 6]], 0xE),
    # genres: pink edges -> white middle, black shadow (as the originals; style() trips on their mixed outlines)
    **{k: ([[4, 5, 6, 0xE, 0xE, 0xE, 0xE, 0xE, 0xE, 6, 5, 4, 3]], 1) for k in range(10)},
}
# QUOTA -1/-2: tiles b9-bc (unique) and bd-c0 (shared) -> shared half first (QUOTA), number second
QUOTA_ORDER = {20: 'bdbebfc0b9babbbc', 21: 'bdbebfc0c1c2c3c4'}
QUOTA_OLD = {20: 'b9babbbcbdbebfc0', 21: 'c1c2c3c4bdbebfc0'}


def frame_tiles(d, k):
    a = TABLE + k * 10
    hi = d[a]
    return [[(hi << 8) | d[a + 2 + c * 2 + h] for h in range(2)] for c in range(4)]


def read_frame(c3, c4, tiles):
    can = [[0] * 64 for _ in range(32)]
    for c in range(4):
        for h in range(2):
            px = tile_px(c3, c4, tiles[c][h] - 0x8000)
            for y in range(16):
                for x in range(16): can[h * 16 + y][c * 16 + x] = px[y][x]
    return can


def style(can):
    """-> (gradient: fill colours top to bottom of the first text line, shadow colour) from the original art."""
    from collections import Counter
    after = Counter(); total = Counter()
    for y in range(32):
        for x in range(64):
            v = can[y][x]
            if v in (0, PLATE): continue
            total[v] += 1
            for py, px_ in ((y, x - 1), (y - 1, x)):
                if py >= 0 and px_ >= 0 and can[py][px_] not in (0, PLATE, v): after[v] += 1
    shadow = max(total, key=lambda v: (after[v] / total[v], total[v])) if total else 0xE
    rows = []
    for y in range(32):
        c = Counter(v for v in can[y] if v not in (0, PLATE, shadow))
        rows.append(c.most_common(1)[0][0] if c else None)
    start = next(i for i, v in enumerate(rows) if v is not None)
    end = start
    while end < 32 and rows[end] is not None: end += 1
    return rows[start:end], shadow


def paint(lines, layout, fill, shadow, gap=1, font=None):
    body = [[0] * 64 for _ in range(32)]
    if isinstance(fill[0], int): fill = [fill]
    for i, (ln, (top, h)) in enumerate(zip(lines, layout)):
        grad = fill[min(i, len(fill) - 1)]
        if isinstance(ln, tuple): ln, x = ln
        else: x = (64 - sum(SPACE if c == ' ' else len((font or G13).get(c, G13.get(c))[0]) + gap for c in ln) + gap) // 2
        for ch in ln:
            if ch == ' ': x += SPACE; continue
            g = [font[ch][min(12, int(r * 13 / h))] for r in range(h)] if font and ch in font else glyph(ch, h)
            for r, row in enumerate(g):
                for c, v in enumerate(row):
                    if v == '1': body[top + r][x + c] = grad[r * len(grad) // h]
            x += len(g[0]) + gap
    can = [[PLATE] * 64 for _ in range(32)]
    for y in range(32):
        for x in range(64):
            if body[y][x]: can[y][x] = body[y][x]
            elif (x > 0 and body[y][x - 1]) or (y > 0 and body[y - 1][x]) or (x > 0 and y > 0 and body[y - 1][x - 1]):
                can[y][x] = shadow
    return can


def render_plates(d, c3, c4):
    """-> {tile: 16x16 px} for every redrawn plate tile, with consistency checks."""
    out = {}
    def put(tiles, can, k):
        for c in range(4):
            for h in range(2):
                t = tiles[c][h]
                px = [r[c * 16:c * 16 + 16] for r in can[h * 16:h * 16 + 16]]
                if t & 0xFF == BLANK:
                    assert all(v == PLATE for r in px for v in r), 'frame %d draws on the blank plate' % k
                    continue
                if t in out: assert out[t] == px, 'frame %d disagrees on shared tile %x' % (k, t)
                out[t] = px
    for k, spec in PLATES.items():
        tiles = frame_tiles(d, k)
        fill, shadow = STYLES[k] if k in STYLES else style(read_frame(c3, c4, tiles))
        if k in GENRE_NEW:
            tiles = [[GENRE_NEW[k] + c * 2 + h for h in range(2)] for c in range(4)]
        if k in (16, 17):
            can = paint(['%d CHOICES' % (k - 14)], ONE, fill, shadow, gap=2, font=WIDE)   # 2 px: shadows stay apart
        elif k in (20, 21):
            tiles = [[0xB700 | int(QUOTA_ORDER[k][i:i + 2], 16) for i in (c * 4, c * 4 + 2)] for c in range(4)]
            can = paint([('QUOTA -%d' % (k - 19), (64 - width('QUOTA -2')) // 2)], ONE, fill, shadow)
        else:
            lines, layout = spec
            can = paint(lines, layout, fill, shadow)
        put(tiles, can, k)
    return out


def apply_plates(d, c3, c4):
    for k in (20, 21):
        a = TABLE + k * 10 + 2
        assert d[a:a + 8].hex() == QUOTA_OLD[k], 'quota frame %d changed' % k
    tiles = render_plates(d, c3, c4)
    for k in (20, 21):
        a = TABLE + k * 10 + 2
        d[a:a + 8] = bytes.fromhex(QUOTA_ORDER[k])
    for k, t0 in GENRE_NEW.items():
        a = TABLE + k * 10
        assert d[a] == 0xB7, 'genre frame %d moved' % k
        d[a] = t0 >> 8
        d[a + 2:a + 10] = bytes((t0 + i) & 0xFF for i in range(8))
    for t, px in tiles.items():
        if t >> 8 == 0xFF:
            assert not any(any(r) for r in tile_px(c3, c4, t - 0x8000)), 'tile %X not free' % t
        pairfont.put_tile(c3, c4, t - 0x8000, px)


# ---------------------------------------------------------------- banner and gold label (C1/C2)
SMALL = {   # 4x7 caps (and narrower punctuation)
    'G': ['.111', '1...', '1...', '1.11', '1..1', '1..1', '.111'],
    'O': ['.11.', '1..1', '1..1', '1..1', '1..1', '1..1', '.11.'],
    'F': ['1111', '1...', '1...', '111.', '1...', '1...', '1...'],
    'R': ['111.', '1..1', '1..1', '111.', '1.1.', '1..1', '1..1'],
    'T': ['111', '.1.', '.1.', '.1.', '.1.', '.1.', '.1.'],
    'H': ['1..1', '1..1', '1..1', '1111', '1..1', '1..1', '1..1'],
    'E': ['1111', '1...', '1...', '111.', '1...', '1...', '1111'],
    'I': ['111', '.1.', '.1.', '.1.', '.1.', '.1.', '111'],
    'S': ['.111', '1...', '1...', '.11.', '...1', '...1', '111.'],
    'C': ['.111', '1...', '1...', '1...', '1...', '1...', '.111'],
    '!': ['1', '1', '1', '1', '1', '.', '1'],
}
BANNER_TEXT = 'GO FOR THE HIGH SCORE!!'
BANNER_TILES = [0x39B9, 0x39C2, 0x39CC, 0x39D5, 0x39DF, 0x39E9, 0x39F1, 0x39FB, 0x3A03]
BANNER_X0, BANNER_X1, BANNER_BG, BANNER_INK = 11, 133, 0x3, 0xE

GOLD_TEXT = 'GOLD'
GOLD_TILES = [(0x39C0, 0x39C1), (0x39CA, 0x39CB), (0x39D3, 0x39D4), (0x39DD, 0x39DE)]
GOLD_ROWS = {9: 8, 10: 9, 11: 0xA, 12: 0xB, 13: 0xF, 14: 0xF, 15: 0xF, 16: 0xF, 17: 0xF, 18: 0xF, 19: 0xB,
             20: 0xA, 21: 9, 22: 8, 23: 7}
GOLD_X0, GOLD_X1, GOLD_BG = 16, 63, 1


def apply_banner(c1, c2):

    strip = [[0] * 16 * len(BANNER_TILES) for _ in range(16)]
    tiles = [tile_px(c1, c2, t) for t in BANNER_TILES]
    for i, px in enumerate(tiles):
        for y in range(16):
            for x in range(16): strip[y][i * 16 + x] = px[y][x]
    for y in range(8, 16):
        for x in range(BANNER_X0, BANNER_X1 + 1):
            assert strip[y][x] in (BANNER_BG, BANNER_INK), (x, y)
            strip[y][x] = BANNER_BG
    w = sum(len(SMALL[c][0]) + 1 if c != ' ' else 3 for c in BANNER_TEXT) - 1
    assert w <= BANNER_X1 - BANNER_X0 - 3, w
    x = BANNER_X0 + (BANNER_X1 - BANNER_X0 + 1 - w) // 2
    for ch in BANNER_TEXT:
        if ch == ' ': x += 3; continue
        for r, row in enumerate(SMALL[ch]):
            for c, v in enumerate(row):
                if v == '1': strip[9 + r][x + c] = BANNER_INK
        x += len(SMALL[ch][0]) + 1
    for i, t in enumerate(BANNER_TILES):
        pairfont.put_tile(c1, c2, t, [r[i * 16:i * 16 + 16] for r in strip])

    can = [[0] * 64 for _ in range(32)]
    for c, (top, bot) in enumerate(GOLD_TILES):
        for h, t in enumerate((top, bot)):
            px = tile_px(c1, c2, t)
            for y in range(16):
                for x in range(16): can[h * 16 + y][c * 16 + x] = px[y][x]
    for y in GOLD_ROWS:
        for x in range(GOLD_X0, GOLD_X1 + 1): can[y][x] = GOLD_BG
    x = GOLD_X0 + (GOLD_X1 - GOLD_X0 + 1 - width(GOLD_TEXT, 2)) // 2
    for ch in GOLD_TEXT:
        g = glyph(ch, 15)
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': can[9 + r][x + c] = GOLD_ROWS[9 + r]
        x += len(g[0]) + 2
    for c, (top, bot) in enumerate(GOLD_TILES):
        for h, t in enumerate((top, bot)):
            pairfont.put_tile(c1, c2, t, [r[c * 16:c * 16 + 16] for r in can[h * 16:h * 16 + 16]])
