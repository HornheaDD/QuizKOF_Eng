"""Ending credits: one extra page after PRESENTED BY SAURUS: "TRANSLATION BY" and the HornHeaDD logo.

The credits scene's handler (0x1F1C0) is `move.w -$43E8(a5),d0 ; movea.l 4(pc,d0.w),a0 ; jmp (a0)` with its state
table right after it (0x1F1CA, 58 longs): per page four states (page draw, fade in 0x1F30C, hold 0x1F338, fade out +
fix clear 0x1F2B2), then 0x1FB5E (back to the title). The handler now jumps to DISP, which reads a copy of the table
with four more states before the last one:
  PAGE    queue the heading record (fix print 0x13244), draw the logo sprites, 0x20 frames of fade-in
  FADEIN  fade palettes 14/15 (fix heading, list 0x1F334 as the original) and 48 (logo) in from the ROM palettes
          (0x1282E steps the palette buffer toward palette table entry n at 0x3C008 + 32n; n may be negative)
  HOLD    HOLD frames (the original's hold 0x1F338 also triggers a per-page picture animation, so not reused)
  FADEOUT the original 0x1F2B2 (fades 14/15 and 48/49, then clears the fix layer); on its last frame the logo
          sprites are hidden (height 0)
The logo is drawn straight into VRAM (as chaptergfx.py's card routine does): sprites N0..N0+13, 5 tiles each,
palette 48 (the credits load each page picture's palette there; the fade-out already fades it), new tiles at TILE0
(C3/C4 padding). Art: font/credit_logo.png (indexed, 0 transparent), made by creditlogofit.py.
Heading: the credits font (bank 4, two fix tiles per letter), palette 15 as the original headings.
Code, records, tile list and palette live in the 0xFF run after attractgfx.py's data (0x3B978-0x3BEFF).
"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import pairfont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'font', 'credit_logo.png')

HANDLER = 0x1F1C0
OLD_TABLE, OLD_N = 0x1F1CA, 58
FADE_IN, FADE_OUT, LAST = 0x1F30C, 0x1F2B2, 0x1FB5E
PRINT, PAL_STEP, HEAD_LIST = 0x13244, 0x1282E, 0x1F334
PAL_TABLE = 0x3C008
BASE, END = 0x3B980, 0x3BF00      # hudgfx.py stubs start at 0x3BF00
PAL_AT = 0x3BEC8                  # = PAL_TABLE - 10 * 32
TILE0 = 0xFCB4                    # 70 tiles, up to 0xFCF9 (0xFCB4-0xFCFF empty; titlegfx ends at 0xFCB3)
N0 = 360                          # sprites 360-373 (object lists use 81-348)
COLS, ROWS = 14, 5
PAL = 48
X, Y = 48, 100                    # logo top-left on screen (pixels, fix-layer coordinates)
HOLD = 0x1E0                      # 8 seconds, as the other pages
HEAD = 'TRANSLATION BY'
HEAD_ROW = 10                     # fix row (two rows tall)
HEAD_ATTR = 0xF4                  # palette 15, bank 4


def w(*xs):
    return b''.join((x & 0xFFFF).to_bytes(2, 'big') for x in xs)


def L(a):
    return a.to_bytes(4, 'big')


def neo_colour(r, g, b):
    r, g, b = r >> 3, g >> 3, b >> 3
    return (r & 1) << 14 | (g & 1) << 13 | (b & 1) << 12 | (r >> 1) << 8 | (g >> 1) << 4 | (b >> 1)


def head_record():
    col = (40 - len(HEAD)) // 2
    top, bot = bytearray(), bytearray()
    for ch in HEAD:
        if ch == ' ': t = 0x20
        elif ch <= 'O': t = 0x20 + ord(ch) - 0x40
        else: t = 0x40 + ord(ch) - 0x50
        top.append(t); bot.append(t + 0x10)
    n = len(HEAD) - 1
    return (w(0x7000 + col * 32 + HEAD_ROW) + bytes([0x40 | n, HEAD_ATTR]) + top +
            bytes([0x80 | n, 0x01]) + bot + w(0x00FF))


class Asm:
    def __init__(self, at): self.at, self.c, self.fix = at, bytearray(), []
    def here(self): return self.at + len(self.c)
    def __iadd__(self, b): self.c += b; return self
    def dbra(self, reg, target):      # dbra dN,target
        self.c += w(0x51C8 | reg, target - (self.here() + 2))
    def bne(self, label):             # bne.w label (patched later)
        self.c += w(0x6600, 0); self.fix.append((len(self.c) - 2, label))
    def done(self, labels):
        for o, lab in self.fix:
            self.c[o:o + 2] = ((labels[lab] - (self.at + o)) & 0xFFFF).to_bytes(2, 'big')
        return bytes(self.c)


def vram_fill(a, addr, first, rest):
    """write `first` then COLS-1 x `rest` from VRAM address addr (modulo 1, A0 = $3C0002)"""
    a += w(0x317C, addr, 0xFFFE)                 # move.w #addr,-2(a0)
    a += w(0x30BC, first)                        # move.w #first,(a0)
    a += w(0x7000 | (COLS - 2))                  # moveq #COLS-2,d0
    l = a.here()
    a += w(0x30BC, rest)                         # move.w #rest,(a0)
    a.dbra(0, l)


def code(at, tiles_at, head_at, list_at, table_at):
    a = Asm(at); lab = {}
    lab['disp'] = a.here()
    a += w(0x302D, 0xBC18)                       # move.w -$43e8(a5),d0
    a += w(0x41F9) + L(table_at)                 # lea TABLE,a0
    a += w(0x2070, 0x0000)                       # movea.l 0(a0,d0.w),a0
    a += w(0x4ED0)                               # jmp (a0)

    lab['page'] = a.here()
    a += w(0x4DF9) + L(head_at) + w(0x4EB9) + L(PRINT)   # lea head,a6 ; jsr PRINT
    a += w(0x41F9) + L(0x3C0002)                 # lea $3c0002,a0
    a += w(0x317C, 0x0001, 0x0002)               # move.w #1,2(a0)        VRAM modulo 1
    a += w(0x43F9) + L(tiles_at)                 # lea tiles,a1
    a += w(0x343C, N0 * 64)                      # move.w #N0*64,d2       SCB1 of the first sprite
    a += w(0x7000 | (COLS - 1))                  # moveq #COLS-1,d0
    l1 = a.here()
    a += w(0x3142, 0xFFFE)                       # move.w d2,-2(a0)
    a += w(0x7200 | (ROWS - 1))                  # moveq #ROWS-1,d1
    l2 = a.here()
    a += w(0x3099)                               # move.w (a1)+,(a0)       tile
    a += w(0x30BC, PAL << 8)                     # move.w #PAL<<8,(a0)    attribute
    a.dbra(1, l2)
    a += w(0x0642, 0x0040)                       # addi.w #$40,d2
    a.dbra(0, l1)
    vram_fill(a, 0x8000 + N0, 0x0FFF, 0x0FFF)    # SCB2: no shrink
    vram_fill(a, 0x8200 + N0, ((496 - Y) & 0x1FF) << 7 | ROWS, 0x0040)   # SCB3: y + height, then sticky
    vram_fill(a, 0x8400 + N0, X << 7, 0)         # SCB4: x
    a += w(0x3B7C, 0x0020, 0x096A)               # move.w #$20,$96a(a5)
    a += w(0x586D, 0xBC18)                       # addq.w #4,-$43e8(a5)
    a += w(0x4E75)

    lab['fadein'] = a.here()
    a += w(0x41F9) + L(HEAD_LIST)                # lea $1f334,a0          palettes 14/15 <- ROM 6/7
    a += w(0x303C, 0x01C0, 0x7E01)               # move.w #$1c0,d0 ; moveq #1,d7
    a += w(0x4EB9) + L(PAL_STEP)
    a += w(0x41F9) + L(list_at)                  # lea list,a0            palette 48 <- the logo's
    a += w(0x303C, PAL * 32, 0x7E00)             # move.w #PAL*32,d0 ; moveq #0,d7
    a += w(0x4EB9) + L(PAL_STEP)
    a += w(0x536D, 0x096A)                       # subq.w #1,$96a(a5)
    a.bne('ret1')
    a += w(0x586D, 0xBC18)                       # addq.w #4,-$43e8(a5)
    a += w(0x3B7C, HOLD, 0x096A)                 # move.w #HOLD,$96a(a5)
    lab['ret1'] = a.here()
    a += w(0x4E75)

    lab['hold'] = a.here()
    a += w(0x536D, 0x096A)                       # subq.w #1,$96a(a5)
    a.bne('ret2')
    a += w(0x586D, 0xBC18)                       # addq.w #4,-$43e8(a5)
    a += w(0x3B7C, 0x0040, 0x096A)               # move.w #$40,$96a(a5)   fade-out length, as 0x1F338
    lab['ret2'] = a.here()
    a += w(0x4E75)

    lab['fadeout'] = a.here()
    a += w(0x0C6D, 0x0001, 0x096A)               # cmpi.w #1,$96a(a5)     last frame of the fade-out?
    a.bne('go')
    a += w(0x41F9) + L(0x3C0002)                 # lea $3c0002,a0
    a += w(0x317C, 0x0001, 0x0002)               # move.w #1,2(a0)
    vram_fill(a, 0x8200 + N0, 0, 0)              # SCB3 = 0: height 0, logo gone
    lab['go'] = a.here()
    a += w(0x4EF9) + L(FADE_OUT)                 # jmp $1f2b2
    return a.done(lab), lab


def tiles_from_art():
    im = Image.open(ART)
    assert im.mode == 'P' and im.size == (COLS * 16, ROWS * 16), (im.mode, im.size)
    px = list(im.getdata()); wd = im.size[0]
    pal = im.getpalette()[:48]
    out = []
    for c in range(COLS):
        for r in range(ROWS):
            out.append([[px[(r * 16 + y) * wd + c * 16 + x] for x in range(16)] for y in range(16)])
    colours = [0x0000] + [neo_colour(*pal[i * 3:i * 3 + 3]) for i in range(1, 16)]
    return out, colours


def apply(d, c3, c4):
    """d: big-endian P ROM (after attractgfx.py); c3/c4: C ROM pair for tiles 0x8000-0xFFFF."""
    assert d[HANDLER:HANDLER + 10].hex() == '302dbc18207b00044ed0', 'credits handler moved?'
    old = [int.from_bytes(d[OLD_TABLE + 4 * i:OLD_TABLE + 4 * i + 4], 'big') for i in range(OLD_N)]
    assert old[-1] == LAST and old[-5:-1] == [0x1FAF4, FADE_IN, 0x1F338, FADE_OUT], [hex(x) for x in old[-5:]]
    assert (PAL_AT - PAL_TABLE) % 32 == 0 and -0x8000 <= PAL_AT - PAL_TABLE < 0
    tiles, colours = tiles_from_art()
    for i, t in enumerate(tiles):
        n = TILE0 + i - 0x8000
        assert not any(c3[n * 64:n * 64 + 64]) and not any(c4[n * 64:n * 64 + 64]), 'tile %x not empty' % (n + 0x8000)
        pairfont.put_tile(c3, c4, n, t)
    assert d[BASE:END] == b'\xff' * (END - BASE), 'credit logo space not free'

    head = head_record()
    tile_words = w(*[TILE0 + i for i in range(len(tiles))])
    size = 0x1C0                                  # code (checked below)
    tiles_at = BASE + size
    head_at = tiles_at + len(tile_words)
    list_at = head_at + len(head) + (len(head) & 1)
    table_at = list_at + 2
    table_end = table_at + 4 * (OLD_N + 4)
    c, lab = code(BASE, tiles_at, head_at, list_at, table_at)
    assert len(c) <= size, hex(len(c))
    assert table_end <= PAL_AT, hex(table_end)
    table = old[:-1] + [lab['page'], lab['fadein'], lab['hold'], lab['fadeout'], LAST]
    d[BASE:BASE + len(c)] = c
    d[tiles_at:tiles_at + len(tile_words)] = tile_words
    d[head_at:head_at + len(head)] = head
    d[list_at:list_at + 2] = w((PAL_AT - PAL_TABLE) // 32)
    d[table_at:table_end] = b''.join(L(x) for x in table)
    d[PAL_AT:PAL_AT + 32] = w(*colours)
    d[HANDLER:HANDLER + 10] = w(0x4EF9) + L(lab['disp']) + w(0x4E71, 0x4E71)


if __name__ == '__main__':
    print(head_record().hex(' '))
    c, lab = code(BASE, 0, 0, 0, 0)
    print(len(c), {k: hex(v) for k, v in lab.items()})
