"""English title logo ("QUIZ / KING OF / FIGHTERS") in the style of the original クイズキングオブファイターズ.

The logo is one 18x10-cell sprite block drawn from a packed map at 0x383B3 (pointers at 0x3E02 and 0x26778):
  byte W, byte H, then per column runs: cmd byte (low 5 bits = count-1; 0x80: palette byte follows,
  0x40: tile bits 16-19 byte follows, 0x20: tile high byte follows), then one low byte per tile.
Original: tiles 0x56F5-0x5761 with 72 cells on the shared blank 0x56F5. We give every cell its own new tile in
the empty padding of C3/C4 (0xFC00 + col*10 + row) and rewrite the map in place (same palette per cell).
Palettes: 64 chrome (QUIZ, rows 0-3), 65 red/yellow, 66 blue (KING OF). The palette is a per-cell byte in the map,
so each cell gets the one its pixels need (cell_palettes); a cell may not mix red/yellow and blue fill. Indices 1-5
(silver/white), E (grey) and F (navy shadow) are the same colours in 65 and 66.
Letter masks: font/title_glyphs.txt. usage (preview): titlegfx.py out.png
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

# placement (x, y) of each mask on the 288x160 canvas (canvas y = screen y)
PLACE = {'QUIZ': (22, 9), 'F': (16, 64), 'KING OF': (104, 66), 'IGHTERS': (94, 98), 'ENGLISH': (172, 131)}
TM_SRC = (264, 120, 284, 128)     # ™ in the original art (box on the canvas), moved to TM_AT
TM_AT = (268, 98)                 # ends at x=287, the right edge of the logo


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


# ---- colour schemes (index per screen row; palette 65 red/yellow, 66 blue, 64 chrome) ----
def red_fill(y, x):
    if y >= 137: return 0xD
    if y >= 128 or y <= 77: return 0xC if (x + y) & 1 else 0xD
    if y >= 122 or y <= 81: return 0xC
    if y >= 116 or y <= 89: return 0xB if (x + y) & 1 else 0xC
    seq = {96: 0xA, 97: 0xA, 98: 9, 99: 9, 100: 8, 101: 7, 102: 6, 103: 5, 104: 5, 105: 6, 106: 7, 107: 8,
           108: 9, 109: 9, 110: 0xA, 111: 0xA}
    return seq.get(y, 0xB)


def blue_fill(y, x):
    seq = [9, 9, 9, 8, 8, 7, 6, 0xD, 5, 5, 6, 7, 8, 9, 9, 0xA, 0xA, 0xA]   # top of KING OF (y=66) down
    i = (y - 66) * len(seq) // 26
    return seq[max(0, min(len(seq) - 1, i))]


def gold_fill(y, x):
    # ENGLISH tag: white -> yellow -> orange (palette 65)
    r = y - PLACE['ENGLISH'][1]
    return [5, 5, 6, 6, 7, 7, 7, 8, 8, 8, 9, 9, 9, 0xA, 0xA][max(0, min(14, r))]


def chrome_fill(y, x):
    # chrome: bright sky darkening to a dark horizon, bright ground below it fading down; diagonal reflection streaks
    qy = PLACE['QUIZ'][1]; r = (y - qy) / 46.0
    if r < 0.50: v = 1 + int(r / 0.50 * 8.99)          # 1..9
    elif r < 0.55: v = 0xA
    elif r < 0.60: v = 1
    else: v = 2 + int((r - 0.60) / 0.40 * 6.99)        # 2..8
    k = (x + (y - qy) * 2) % 46                          # streaks lean with the italic
    if k < 3: v = max(1, v - 4)
    elif k < 5: v = max(1, v - 2)
    return v


def wedge(points):
    """filled polygon -> set of pixels"""
    from PIL import Image, ImageDraw
    im = Image.new('1', (CW, CH), 0); ImageDraw.Draw(im).polygon(points, fill=1)
    px = im.load()
    return {(x, y) for y in range(CH) for x in range(CW) if px[x, y]}


def ink_of(mask, x0, y0):
    return {(x0 + x, y0 + y) for y in range(len(mask)) for x in range(len(mask[0])) if mask[y][x] == '#'}


def paint(img, ink, fill, rim=None, edge=None, shadow=None, extrude=None, top=None, bottom=None):
    """Layers drawn back to front: shadow, extrusion, edge, letters (rim on the left, highlight on top,
    darker bottom line). img: {(x,y): (index, part)}; later parts overwrite earlier ones."""
    if shadow:
        sx, sy = shadow
        for x, y in ink:
            for dx in range(3, sx + 1):
                for dy in range(2, sy + 1):
                    p = (x + dx, y + dy)
                    if p not in ink: img[p] = (0xF, 'shadow')
    if extrude:
        for i, col in enumerate(extrude, 1):
            for x, y in ink:
                p = (x + i, y + i)
                if p not in ink and (p not in img or img[p][1] != 'ink'): img[p] = (col, 'shadow')
    if edge:
        for x, y in ink:
            for dx, dy in ((1, 0), (2, 0), (3, 0), (1, 1), (2, 1), (3, 1)):
                p = (x + dx, y + dy)
                if p not in ink: img[p] = (edge, 'shadow')
    for x, y in ink:
        v = fill(y, x)
        if bottom is not None and (x, y + 1) not in ink: v = bottom
        if top is not None and (x, y - 1) not in ink: v = top
        if rim:
            left = next((i for i in range(len(rim)) if (x - i - 1, y) not in ink), None)
            if left is not None: v = rim[left]
        img[(x, y)] = (v, 'ink')


def region_pal(x, y):
    r, c = y // 16, x // 16
    return 0 if r < 4 else (2 if r < 6 and c >= 7 else 1)


SHARED = (1, 2, 3, 4, 5, 0xE, 0xF)       # same colour in palettes 65 and 66


def render(orig_px=None):
    """-> {(x,y): (index, palette offset)}. orig_px: original canvas {(x,y): index} for the ™."""
    m = load_masks()
    # QUIZ: chrome, palette 64, rows 0-3 only
    q = {}
    paint(q, ink_of(m['QUIZ'], *PLACE['QUIZ']), chrome_fill, rim=(3, 1), top=1,
          extrude=(0xB, 0xB, 0xC, 0xD, 0xE))
    # lower block: KING OF (blue) first, then FIGHTERS in front of it (K tucks behind the F's bar), ENGLISH on top
    low = {}
    paint(low, ink_of(m['KING OF'], *PLACE['KING OF']), blue_fill, rim=(3, 2, 1), top=5, bottom=0xA,
          edge=0xE, shadow=(7, 4))
    blue = {p for p, (v, k) in low.items() if k == 'ink'}
    fx, fy = PLACE['F']
    f_ink = ink_of(m['F'], fx, fy)
    # sweeps: pointed left end on the F's top bar, stem tapering to a point down-left
    f_ink |= wedge([(fx + 27, fy), (fx + 25, fy + 14), (fx - 12, fy + 14)])     # overlaps the bar: no seam
    f_ink |= wedge([(fx + 2, fy + 77), (fx + 27, fy + 77), (fx - 14, fy + 93)])
    g = PLACE['IGHTERS']
    i_ink = ink_of(m['IGHTERS'], *g)
    paint(low, i_ink, red_fill, rim=(3, 2, 1), top=5, bottom=0xD, edge=0xE, shadow=(8, 5))
    paint(low, f_ink, red_fill, rim=(3, 2, 1), top=5, bottom=0xD, edge=0xE, shadow=(9, 6))
    paint(low, ink_of(m['ENGLISH'], *PLACE['ENGLISH']), gold_fill, rim=(3, 1), edge=0xE, shadow=(5, 3))
    if orig_px:
        x0, y0, x1, y1 = TM_SRC
        for (x, y), v in orig_px.items():
            if x0 <= x < x1 and y0 <= y < y1 and v:
                low[(x - x0 + TM_AT[0], y - y0 + TM_AT[1])] = (v, 'ink')
    out = {}                                      # (x,y) -> (index, palette needed or None if shared)
    for (x, y), (v, k) in q.items():
        assert 0 <= x < CW and 0 <= y < 64, 'QUIZ leaves the top 4 rows at %d,%d' % (x, y)
        out[(x, y)] = (v, 0)
    for (x, y), (v, k) in low.items():
        if not (0 <= x < CW and 64 <= y < CH):
            assert k == 'shadow' and y >= CH, 'lower logo outside the canvas at %d,%d' % (x, y)
            continue                                   # shadow running off the bottom edge is fine
        out[(x, y)] = (v, None if v in SHARED else (2 if (x, y) in blue and k == 'ink' else 1))
    return out


def cell_palettes(art, default):
    """palette offset per cell: whatever its pixels need (fails if a cell needs two), else the original one"""
    pals = [[default[c][r] for r in range(H)] for c in range(W)]
    need = {}
    for (x, y), (v, p) in art.items():
        if p is None: continue
        c, r = x // 16, y // 16
        assert need.get((c, r), p) == p, 'cell %d,%d needs palettes %d and %d' % (c, r, 64 + need[(c, r)], 64 + p)
        need[(c, r)] = p
    for (c, r), p in need.items(): pals[c][r] = p
    return pals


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


def apply(d, c1, c2, c3, c4):
    """d: P ROM (big-endian) -- map rewritten in place; c1/c2 read (original ™); c3/c4: new tiles written."""
    cols, opx = orig_canvas(d, c1, c2)
    art = render(opx)
    pals = cell_palettes(art, [[cols[c][r][1] for r in range(H)] for c in range(W)])
    new = []
    for c in range(W):
        col = []
        for r in range(H):
            pal = pals[c][r]; t = TILE0 + c * 10 + r
            px = [[0] * 16 for _ in range(16)]
            for y in range(16):
                for x in range(16):
                    v = art.get((c * 16 + x, r * 16 + y))
                    if v:
                        assert v[1] is None or v[1] == pal
                        px[y][x] = v[0]
            o = (t - 0x8000) * 64
            assert not any(c3[o:o + 64]) and not any(c4[o:o + 64]), 'tile 0x%X not free' % t
            pairfont.put_tile(c3, c4, t - 0x8000, px)
            col.append((t, pal))
        new.append(col)
    blob = encode_map(new)
    assert len(blob) <= MAP_MAX, 'new logo map %d bytes > %d' % (len(blob), MAP_MAX)
    d[MAP:MAP + len(blob)] = blob
    assert decode_map(d)[2] == new


if __name__ == '__main__':
    from PIL import Image
    sys.path.insert(0, os.path.dirname(__file__))
    import build
    p = bytearray(build.swap16(open(os.path.join(ROOT, 'orig', '080-p1.bin'), 'rb').read()))
    c1 = open(os.path.join(ROOT, 'orig', '080-c1.bin'), 'rb').read(); c2 = open(os.path.join(ROOT, 'orig', '080-c2.bin'), 'rb').read()
    pal = sys.argv[2] if len(sys.argv) > 2 else None
    cols, opx = orig_canvas(p, c1, c2)
    art = render(opx)
    pals = cell_palettes(art, [[cols[c][r][1] for r in range(H)] for c in range(W)])
    PAL = None
    if pal:
        pd = open(pal, 'rb').read()
        def rgb(w):
            r = ((w >> 8) & 0xF) << 2 | ((w >> 14) & 1) << 1; g = ((w >> 4) & 0xF) << 2 | ((w >> 13) & 1) << 1
            b = (w & 0xF) << 2 | ((w >> 12) & 1) << 1
            return tuple(int(v * 255 / 62) for v in (r, g, b))
        PAL = {q: [rgb(int.from_bytes(pd[(q * 16 + i) * 2:(q * 16 + i) * 2 + 2], 'big')) for i in range(16)] for q in (64, 65, 66)}
    im = Image.new('RGB', (CW, CH), (20, 0, 30))
    for (x, y), (v, pq) in art.items():
        pq = pals[x // 16][y // 16]
        im.putpixel((x, y), PAL[64 + pq][v] if PAL else (v * 16, v * 16, v * 16))
    im.resize((CW * 3, CH * 3), Image.NEAREST).save(sys.argv[1])
