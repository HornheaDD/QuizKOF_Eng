"""English title logo ("QUIZ / KING OF / FIGHTERS" + ENGLISH) from font/title_logo.png.

The logo is one 18x10-cell sprite block drawn from a packed map at 0x383B3 (pointers at 0x3E02 and 0x26778):
  byte W, byte H, then per column runs: cmd byte (low 5 bits = count-1; 0x80: palette byte follows,
  0x40: tile bits 16-19 byte follows, 0x20: tile high byte follows), then one low byte per tile.
Original: tiles 0x56F5-0x5761 with 72 cells on the shared blank 0x56F5. We give every cell its own new tile in
the empty padding of C3/C4 (0xFC00 + col*10 + row) and rewrite the map in place.
The map's palette byte per cell is 0/1/2 = palette 64/65/66. Those three palettes are only used by the logo, so
the art brings its own: font/title_logo.png is indexed, index = 16 * (palette - 64) + colour, 0 transparent,
made by titlefit.py (from a reference logo; the art is a scaled-down copy of it with the ENGLISH tag added).
The palettes go into the ROM's palette table at PAL_TABLE.
Each edition puts its own word before the ENGLISH tag (EDITION_WORD, letters in font/title_glyphs.txt), drawn at build
time with the tag's colours: US/UK ENGLISH (localized), JAPAN ENGLISH (straight).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = 0x383B3
MAP_MAX = 341                     # bytes used by the original map
W, H = 18, 10
TILE0 = 0xFC00                    # new tiles: TILE0 + col*10 + row (C3/C4 padding, empty in the original)
CW, CH = W * 16, H * 16
TM_SRC = (264, 120, 284, 128)     # ™ in the original art (box on the canvas); titlefit.py reuses it
PAL_TABLE = 0x42B68               # palette 64 (65, 66 follow, 32 bytes each): the logo's own, loaded for the title
ART = os.path.join(ROOT, 'font', 'title_logo.png')

EDITION_WORD = {'localized': 'US/UK', 'straight': 'JAPAN'}
TAG_Y = 125                       # top row of the ENGLISH tag in the art
WORD_END = 157                    # right edge (exclusive) of the edition word; ENGLISH's ink starts at 166
TAG_FILL = [10, 10, 2, 2, 11, 11, 11, 9, 9, 9, 9, 8, 8, 8, 7]   # palette 65 colour per letter row, as ENGLISH
TAG_EDGE, TAG_DARK, TAG_SHADOW = 12, 1, 6
LOGO_SHADOW = 3                   # the logo's own drop shadow, which the letters may cover


def load_masks():
    m = {}; cur = None
    for line in open(os.path.join(ROOT, 'font', 'title_glyphs.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('== '): cur = line[3:]; m[cur] = []
        elif cur and line and line[0] in '.#': m[cur].append(line)
    return m


def decode_map(d, a=MAP):
    w, h = d[a], d[a + 1]; p = a + 2; cols = []; pal = bank = hi = 0
    for c in range(w):
        col = []
        while len(col) < h:
            b = d[p]; p += 1; n = (b & 0x1F) + 1
            if b & 0x80: pal = d[p]; p += 1
            if b & 0x40: bank = d[p]; p += 1
            if b & 0x20: hi = d[p]; p += 1
            for _ in range(n): col.append((bank << 16 | hi << 8 | d[p], pal)); p += 1
        cols.append(col)
    return w, h, cols, p - a


def encode_map(cols):
    out = bytearray([W, H])
    for c, col in enumerate(cols):
        k = 0; first = True
        while k < H:
            pal = col[k][1]; n = 1
            while k + n < H and col[k + n][1] == pal: n += 1
            t0 = col[k][0]
            if first:
                out += bytes([0xE0 | (n - 1), pal, t0 >> 16, (t0 >> 8) & 0xFF]); first = False
            else:
                out += bytes([0x80 | (n - 1), pal])
            for i in range(n):
                t = col[k + i][0]; assert t >> 8 == t0 >> 8, 'tile high byte changes inside a run'
                out.append(t & 0xFF)
            k += n
    return bytes(out)


def orig_canvas(d, c1, c2):
    _, _, cols, _ = decode_map(d)
    px = {}
    for c in range(W):
        for r in range(H):
            t = cols[c][r][0]; assert t < 0x8000
            tile = tile_px(c1, c2, t)
            for y in range(16):
                for x in range(16):
                    if tile[y][x]: px[(c * 16 + x, r * 16 + y)] = tile[y][x]
    return cols, px


def tile_px(ca, cb, n):
    px = [[0] * 16 for _ in range(16)]
    for q, (x0, y0) in enumerate(((8, 0), (8, 8), (0, 0), (0, 8))):
        for y in range(8):
            o = n * 64 + q * 16 + y * 2
            p0, p1, p2, p3 = ca[o], ca[o + 1], cb[o], cb[o + 1]
            for x in range(8):
                px[y0 + y][x0 + x] = (p0 >> x & 1) | (p1 >> x & 1) << 1 | (p2 >> x & 1) << 2 | (p3 >> x & 1) << 3
    return px


def ng_rgb5(w):
    """Neo-Geo colour word -> 5-bit (r, g, b)"""
    return (((w >> 7) & 0x1E) | ((w >> 14) & 1), ((w >> 3) & 0x1E) | ((w >> 13) & 1), ((w << 1) & 0x1E) | ((w >> 12) & 1))


def ng_word(rgb):
    """8-bit (r, g, b) -> Neo-Geo colour word (dark bit clear)"""
    r, g, b = (min(31, round(v * 31 / 255)) for v in rgb)
    return (r & 1) << 14 | (g & 1) << 13 | (b & 1) << 12 | (r >> 1) << 8 | (g >> 1) << 4 | (b >> 1)


def draw_word(px, word):
    """Draw an edition word left of ENGLISH, styled like it (light left edge, dark rim, blue drop shadow)."""
    rows = load_masks()[word]
    x0 = WORD_END - len(rows[0])
    ink = {(x0 + x, TAG_Y + y) for y, r in enumerate(rows) for x, v in enumerate(r) if v == '#'}
    out = {}
    for x, y in ink:
        for dx in range(1, 5):
            for dy in range(1, 4): out[x + dx, y + dy] = TAG_SHADOW
    for x, y in ink:
        for dx, dy in ((1, 0), (1, 1), (0, 1)): out[x + dx, y + dy] = TAG_DARK
    for x, y in ink: out[x, y] = TAG_FILL[y - TAG_Y] if (x - 1, y) in ink else TAG_EDGE
    for (x, y), v in out.items():
        old = px[x, y] & 15
        if (x, y) in ink: assert old in (0, TAG_DARK, LOGO_SHADOW), 'edition word runs into the logo at %d,%d' % (x, y)
        elif old: continue                # shadow stays behind the existing art
        px[x, y] = 16 + v


def load_art(edition=None):
    from PIL import Image
    im = Image.open(ART); assert im.mode == 'P' and im.size == (CW, CH)
    flat = im.getpalette()
    px = im.load()
    if edition: draw_word(px, EDITION_WORD[edition])
    return px, [[ng_word(flat[(16 * p + i) * 3:(16 * p + i) * 3 + 3]) for i in range(16)] for p in range(3)]


def apply(d, c1, c2, c3, c4, edition):
    """d: P ROM (big-endian) -- map rewritten in place, palettes 64-66 replaced; c1/c2 read (original map);
    c3/c4: new tiles written."""
    cols, _ = orig_canvas(d, c1, c2)
    px_art, pals = load_art(edition)
    new = []
    for c in range(W):
        col = []
        for r in range(H):
            t = TILE0 + c * 10 + r
            px = [[px_art[c * 16 + x, r * 16 + y] for x in range(16)] for y in range(16)]
            used = {v >> 4 for row in px for v in row if v & 15}
            assert len(used) <= 1, 'cell %d,%d mixes palettes' % (c, r)
            pal = used.pop() if used else cols[c][r][1]
            o = (t - 0x8000) * 64
            assert not any(c3[o:o + 64]) and not any(c4[o:o + 64]), 'tile 0x%X not free' % t
            pairfont.put_tile(c3, c4, t - 0x8000, [[v & 15 for v in row] for row in px])
            col.append((t, pal))
        new.append(col)
    blob = encode_map(new)
    assert len(blob) <= MAP_MAX, 'new logo map %d bytes > %d' % (len(blob), MAP_MAX)
    d[MAP:MAP + len(blob)] = blob
    assert decode_map(d)[2] == new
    for p in range(3):
        a = PAL_TABLE + 32 * p
        assert d[a:a + 2] == b'\0\0'
        for i in range(1, 16): d[a + 2 * i:a + 2 * i + 2] = pals[p][i].to_bytes(2, 'big')
