"""Attract-mode story crawl in English (translation/crawl.txt).

The crawl is a 20x11-cell sprite block from a packed map at 0x34113 (text lines on rows 0,2,..,10), the closing
line 今、勇者達が結集する。 a 20x1 map at 0x340F3. Map format as in titlegfx.py, except that a run may continue into
the next column (cells are filled column by column). Originally one glyph tile per Japanese character
(0x3C13-0x3C4F, shared by both maps), blank 0x3A96.
Here every text cell gets its own new tile with two English letters (font/font8x12.txt, emboldened 1 px), coloured like the
original glyphs: index ~ 7.4 + 0.31*y - 0.35*x (3..C, the palette turns it into the blue-green gradient), with a
colour F shadow to the right of / below each stroke. New tiles live in empty C3/C4 padding:
crawl 0xFD00 (blank) + 0xFD01.., final line 0xFE00 (blank) + 0xFE01.. — one tile page each, so the maps need no
high-byte switches and shrink well below the original sizes.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL, CRAWL_MAX = 0x34113, 490
FINAL, FINAL_MAX = 0x340F3, 32
CRAWL_PAGE, FINAL_PAGE = 0xFD00, 0xFE00
LEFT = 1                      # first column of the crawl lines
OUTLINE = True                # colour F outline instead of the drop shadow (separates bold letters)
BOLD = True                   # embolden the 1-px font (user: the crawl text looked too thin)


def decode(d, a):
    w, h = d[a], d[a + 1]; p = a + 2; cells = []; pal = bank = hi = 0
    while len(cells) < w * h:
        b = d[p]; p += 1; n = (b & 0x1F) + 1
        if b & 0x80: pal = d[p]; p += 1
        if b & 0x40: bank = d[p]; p += 1
        if b & 0x20: hi = d[p]; p += 1
        for _ in range(n): cells.append((bank << 16 | hi << 8 | d[p], pal)); p += 1
    return w, h, cells, p - a


def encode(w, h, cells):
    out = bytearray([w, h]); i = 0; cur = None
    while i < len(cells):
        t, pal = cells[i]; key = (pal, t >> 16, (t >> 8) & 0xFF)
        n = 1
        while i + n < len(cells) and n < 32:
            t2, p2 = cells[i + n]
            if (p2, t2 >> 16, (t2 >> 8) & 0xFF) != key: break
            n += 1
        b = n - 1; extra = b''
        if cur is None or key[0] != cur[0]: b |= 0x80; extra += bytes([key[0]])
        if cur is None or key[1] != cur[1]: b |= 0x40; extra += bytes([key[1]])
        if cur is None or key[2] != cur[2]: b |= 0x20; extra += bytes([key[2]])
        out += bytes([b]) + extra + bytes(c[0] & 0xFF for c in cells[i:i + n])
        cur = key; i += n
    return bytes(out)


def load_text():
    ents = {}; cur = None
    for line in open(os.path.join(ROOT, 'translation', 'crawl.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith(';'): continue
        if line.startswith('#'): cur = line[1:].strip(); continue
        if cur: ents[cur] = line.strip()
    return ents


def line_tiles(text, col0, ncols):
    """render a whole line (2 characters per 16-px cell from cell col0) as one strip, so the outline / shadow also
    crosses cell boundaries (incl. into the blank cell before the line) -> {cell column: 16x16 tile}"""
    if pairfont.FONT is None: pairfont.FONT = pairfont.load_font()
    W = ncols * 16
    ink = [[0] * W for _ in range(16)]
    for i, ch in enumerate(text):
        g = pairfont.FONT.get(ch)
        if g is None: raise SystemExit('crawl: no glyph for %r' % ch)
        for y, row in enumerate(g):
            for x, c in enumerate(row[:8]):
                if c == '#': ink[pairfont.Y0 + y][col0 * 16 + i * 8 + x] = 1
    if BOLD:   # widen every stroke 1 px to the right (glyphs use columns 0-6 of their 8, so column 7 is free)
        # (but never into a 1-px gap between strokes, so m, w, # etc. keep their counters open)
        ink = [[1 if row[x] or (x > 0 and row[x - 1] and not (x < W - 1 and row[x + 1])) else 0 for x in range(W)]
               for row in ink]
    px = [[0] * W for _ in range(16)]
    for y in range(16):
        for x in range(W):
            if ink[y][x]: px[y][x] = max(3, min(12, round(7.4 + 0.31 * y - 0.35 * (x % 16))))
            elif OUTLINE and any(0 <= y + dy < 16 and 0 <= x + dx < W and ink[y + dy][x + dx]
                                 for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                px[y][x] = 0xF                         # dark outline all round
            elif not OUTLINE and ((x > 0 and ink[y][x - 1]) or (x > 0 and y > 0 and ink[y - 1][x - 1])
                                  or (y > 0 and ink[y - 1][x])):
                px[y][x] = 0xF                         # shadow right, below-right and below
    out = {}
    for c in range(ncols):
        t = [r[c * 16:c * 16 + 16] for r in px]
        if any(any(r) for r in t): out[c] = t
    return out


def pairs(text):
    if len(text) % 2: text += ' '
    return [text[i:i + 2] for i in range(0, len(text), 2)]


def apply(d, c3, c4):
    txt = load_text()

    def put(t, px):
        o = (t - 0x8000) * 64
        assert not any(c3[o:o + 64]) and not any(c4[o:o + 64]), 'tile 0x%X not free' % t
        pairfont.put_tile(c3, c4, t - 0x8000, px)

    # crawl block
    w, h, cells, size = decode(d, CRAWL)
    assert (w, h, size) == (20, 11, CRAWL_MAX), 'crawl map moved?'
    blank = [[0] * 16 for _ in range(16)]
    put(CRAWL_PAGE, blank)
    new = [(CRAWL_PAGE, pal) for _, pal in cells]
    nxt = CRAWL_PAGE + 1
    for i in range(6):
        ps = pairs(txt[str(i + 1)])
        if LEFT + len(ps) > w: raise SystemExit('crawl line %d too long (%d chars, max %d)' % (i + 1, len(txt[str(i + 1)]), 2 * (w - LEFT)))
        r = 2 * i
        for c, tpx in sorted(line_tiles(txt[str(i + 1)], LEFT, w).items()):
            put(nxt, tpx); new[c * h + r] = (nxt, cells[c * h + r][1]); nxt += 1
    assert nxt <= CRAWL_PAGE + 0x100
    blob = encode(w, h, new)
    assert len(blob) <= CRAWL_MAX, 'crawl map %d bytes > %d' % (len(blob), CRAWL_MAX)
    d[CRAWL:CRAWL + len(blob)] = blob
    assert decode(d, CRAWL)[2] == new

    # closing line, centred
    w, h, cells, size = decode(d, FINAL)
    assert (w, h, size) == (20, 1, FINAL_MAX), 'final-line map moved?'
    put(FINAL_PAGE, blank)
    ps = pairs(txt['final'])
    if len(ps) > w: raise SystemExit('crawl final line too long')
    x0 = (w - len(ps)) // 2
    new = [(FINAL_PAGE, pal) for _, pal in cells]
    nxt = FINAL_PAGE + 1
    for c, tpx in sorted(line_tiles(txt['final'], x0, w).items()):
        put(nxt, tpx); new[c] = (nxt, 9); nxt += 1                      # palette 9 = the text palette
    blob = encode(w, h, new)
    assert len(blob) <= FINAL_MAX, 'final-line map %d bytes > %d' % (len(blob), FINAL_MAX)
    d[FINAL:FINAL + len(blob)] = blob
    assert decode(d, FINAL)[2] == new
