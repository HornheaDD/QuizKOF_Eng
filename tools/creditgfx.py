"""Ending credits: the names in brush lettering. Headings stay in the game's own font.

The credits (scene 92) are fix-layer text. Each page's code calls 0x13244 with A6 pointing at a string record
(`lea rec(pc),a6 ; nop ; jsr $13244`), records at 0x1FB8A-0x20167:
    word  VRAM address (0x7000 + 32 * column + row)
    then per tile row: byte (0x40 | n-1 on the first row, 0x80 | n-1 after), byte (palette << 4 | tile bank on the
    first row, row step after), n tile low bytes
    word  0x00FF end
The font is 8x16, two fix tiles per letter in bank 4 (top 0x420 + code, bottom 0x430 + code; P-Z at 0x440 / 0x450,
digits 0x400 / 0x410, the middle dot is a blank top over 0x45B). Headings use palette 15 (lilac), names palette 14
(yellow to orange: colours 1-7 down the letter in pairs of rows, colour 14 a shadow right of / below the ink).

Here every palette-14 record on the name pages (not the THANK YOU / PRESENTED pages at the end) is pointed at a
second, brush-lettered copy of the letters in empty bank-4 tiles; the original font is left alone (headings, and
whatever else uses it). Letters are drawn with the joingfx.py stroke glyphs, one per 8-px cell, same colours.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import joingfx, smallbrush

CODE = (0x1F400, 0x1FB10)          # the page routines that queue the records
KEEP = {0x200FA, 0x20114, 0x20134, 0x2014E}   # THANK YOU / FOR PLAYING! / PRESENTED / BY SAURUS: original font
NAME_PAL = 0xE4
# empty bank-4 tiles for the new letters (0x420/0x430 stay: the space; 0x4E0/0x4F0/0x4FF left as possible blanks)
FREE = [0x46A + i for i in range(6)] + [0x475, 0x477] + list(range(0x479, 0x480)) + \
       list(range(0x4B4, 0x4C0)) + list(range(0x4C4, 0x4D0)) + list(range(0x4D4, 0x4E0)) + list(range(0x4F1, 0x4FF))

# code pairs (top low byte, bottom low byte) -> letter
def _pairs():
    p = {(0x20 + i, 0x30 + i): chr(0x40 + i) for i in range(1, 16)}           # A-O
    p.update({(0x40 + i, 0x50 + i): chr(0x50 + i) for i in range(11)})       # P-Z
    p.update({(i, 0x10 + i): '1234567890'[i] for i in range(10)})
    p[(0x0B, 0x1B)] = '!'
    return p
PAIRS = _pairs()
BLANK = {(0x20, 0x30), (0x20, 0x5B)}   # space, middle dot: left as they are

GLYPHS = dict(smallbrush.GLYPHS)
GLYPHS.update({
    '3': [([(.12, .12), (.4, .02), (.75, .06), (.82, .28), (.5, .47), (.85, .62), (.85, .86), (.5, .98), (.1, .88)],
           'press', 'taper')],
    '4': [([(.62, .02), (.35, .4), (.08, .7), (.5, .7), (.95, .69)], 'press', 'taper'),
          ([(.66, .25), (.66, .6), (.65, 1.0)], 'press', 'taper')],
    # smallbrush's M has hairline diagonals that vanish at this size
    'M': [([(.1, .08), (.08, .5), (.06, 1.0)], 'press', 'stop'), ([(.12, .06), (.5, .55)], 'press', 'stop'),
          ([(.5, .55), (.88, .06)], 'press', 'stop'), ([(.9, .06), (.92, .5), (.94, 1.0)], 'press', 'stop')],
})
CW = {'1': .6, 'I': .35, '!': .3, 'M': 1.2}
WIDE = 'MW'            # may use all 8 columns (their shadow column is lost under the next letter)

S = 8                  # supersampling
INK_W, TOP, BOT = 7, 1, 14       # ink area: columns 0-6, rows 1-14 of the 8x16 cell (column 7, row 15: shadow)
STROKE, SLANT, THRESH = 1.2, .12, 110     # thinner nib than smallbrush's 1.7: letters here are only 7 px wide


def glyph(ch):
    """8x16 rows of colour indices (0 = clear)."""
    h = BOT - TOP + 1
    iw = 8 if ch in WIDE else INK_W
    lh = h - STROKE
    lw = 6.6
    while True:
        big = Image.new('L', (16 * S, 16 * S), 0)
        joingfx.draw_word(ImageDraw.Draw(big), ch, 4 * S, (TOP + STROKE / 2) * S, lw * S, lh * S, 0, STROKE * S,
                          slant=SLANT, seed=1, cw_over=CW, glyphs=GLYPHS)
        sm = big.resize((16, 16), Image.BOX)
        ink = [[sm.getpixel((x, y)) >= THRESH for x in range(16)] for y in range(16)]
        xs = [x for x in range(16) if any(ink[y][x] for y in range(16))]
        if xs[-1] - xs[0] + 1 <= iw:
            break
        lw -= .2
        assert lw > 3, ch
    ys = [y for y in range(16) if any(ink[y])]
    assert ys[0] >= TOP and ys[-1] <= BOT, (ch, ys)
    ox = xs[0] - (iw - (xs[-1] - xs[0] + 1)) // 2      # centre in the ink columns
    body = [[ink[y][x + ox] if 0 <= x + ox < 16 else False for x in range(8)] for y in range(16)]
    px = [[0] * 8 for _ in range(16)]
    for y in range(16):
        for x in range(8):
            if body[y][x]:
                px[y][x] = min(7, max(1, (y + 1) // 2))
            elif (x and body[y][x - 1]) or (y and body[y - 1][x]) or (x and y and body[y - 1][x - 1]):
                px[y][x] = 14
    return px


def records(d):
    """Addresses of the credits string records, in page order."""
    out = []
    for m in re.finditer(rb'\x4d\xfa..\x4e\x71\x4e\xb9\x00\x01\x32\x44', bytes(d[CODE[0]:CODE[1]]), re.S):
        a = CODE[0] + m.start()
        t = a + 2 + int.from_bytes(d[a + 2:a + 4], 'big', signed=True)
        if t not in out:
            out.append(t)
    return out


def rows(d, t):
    """[(offset of the tile bytes, n)] of the record at t; checks the format."""
    p = t + 2; out = []
    while not (d[p] == 0 and d[p + 1] == 0xFF):
        n = (d[p] & 0x3F) + 1
        assert d[p] & 0xC0 == (0x40 if not out else 0x80), hex(t)
        out.append((p + 2, n)); p += 2 + n
    return out


def name_records(d):
    out = []
    for t in records(d):
        if t in KEEP or d[t + 3] != NAME_PAL:
            continue
        r = rows(d, t)
        assert len(r) == 2 and r[0][1] == r[1][1], hex(t)
        out.append((t, r))
    return out


def text(d, r):
    (a, n), (b, _) = r
    return ''.join(PAIRS.get((d[a + i], d[b + i]), ' ') for i in range(n))


def put_fix(s1, n, px):
    for g, x0 in enumerate((4, 6, 0, 2)):
        for y in range(8):
            s1[n * 32 + g * 8 + y] = px[y][x0] | px[y][x0 + 1] << 4


def apply(d, s1):
    recs = name_records(d)
    assert len(recs) == 43, len(recs)
    used = sorted({(d[r[0][0] + i], d[r[1][0] + i]) for _, r in recs for i in range(r[0][1])} - BLANK)
    assert all(p in PAIRS for p in used), [p for p in used if p not in PAIRS]
    assert 2 * len(used) <= len(FREE), len(used)
    new = {}
    for k, p in enumerate(used):
        top, bot = FREE[2 * k], FREE[2 * k + 1]
        for t in (top, bot):
            assert not any(s1[t * 32:t * 32 + 32]), hex(t)
        px = glyph(PAIRS[p])
        put_fix(s1, top, px[:8]); put_fix(s1, bot, px[8:])
        new[p] = (top & 0xFF, bot & 0xFF)
    for _, ((a, n), (b, _)) in recs:
        for i in range(n):
            p = (d[a + i], d[b + i])
            if p in new:
                d[a + i], d[b + i] = new[p]


def preview(path='creditgfx_preview.png'):
    """The brush letters next to the original ones, in palette-14 colours."""
    pal = {0: (0, 0, 0), 14: (60, 20, 0)}
    grad = [(255, 255, 22), (255, 233, 22), (255, 217, 14), (255, 190, 14), (255, 169, 8), (255, 152, 8), (255, 117, 0)]
    pal.update({i + 1: c for i, c in enumerate(grad)})
    chars = 'ABCDEFGHIJKLMNOPRSTUWYZ1234!'
    im = Image.new('RGB', (len(chars) * 9 + 1, 17), (40, 40, 48))
    for i, c in enumerate(chars):
        for y, r in enumerate(glyph(c)):
            for x, v in enumerate(r):
                im.putpixel((1 + i * 9 + x, y), pal.get(v, (255, 0, 255)))
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(path)


if __name__ == '__main__':
    preview(sys.argv[1] if len(sys.argv) > 1 else 'creditgfx_preview.png')
