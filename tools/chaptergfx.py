"""Chapter title cards: replace the 第N章 heading art with "Chapter One:" etc.

Original: each card is drawn by its own routine (entry = `lea $3c0002,a0` then `lea table(pc),a4`), which sets up
sprites 1..N: 5 two-tile columns for the heading (tiles 0xF40-0xF5E, palette 0xF0, 80x32 px at x=120) followed by
one-tile columns for the 「...」 subtitle (uistr.py writes those tiles in place). Table layout (A4):
  +0 heading y, +2 heading x, +4 subtitle y, +6 subtitle x (raw SCB3/SCB4 values >> 7), +8 attribute word (0xF000),
  +10/+12 SCB3 addresses of the two chain heads (0x8201, 0x8206), +14 5 x (top, bottom) heading tiles, then the
  subtitle tiles. The counts (sprites, subtitle length) are immediates in the code, so a wider heading can't be done
  in place.
New: one shared routine (same register use, same VRAM writes) driven by a data block per card, with a heading of
up to 12 columns (192 px) centred on x=160. Each card entry jumps there after setting A0:
  lea BLOCK.l,a4 ; jmp ROUTINE.l          (overwrites the old `lea table(pc),a4` and what follows)
Data block: +0 sprites-1, +2 subtitle tiles, +4..+11 positions, +12 attribute, +14/+16 SCB3 chain heads,
+18 heading (top, bottom) tile pairs then the subtitle tiles (from uistr.CHAPTER, any length up to
uistr.CHAPTER_MAX, centred on x=160).
The routines are in ROM order, not story order: 0xBE3A is 最終章 (ui.txt key chapter3), 0xC11A is 第三章 (chapter4).
Heading lettering: font/chapter_glyphs.txt (Liberation Serif Bold), colour 1 with a colour-3 shadow like the kanji.
New tiles: C3/C4 padding 0xFB40+ (empty in the original; titlegfx uses 0xFC00+, crawlgfx 0xFD00+, menugfx 0xFF80+).
usage (preview): chaptergfx.py out.png
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, uistr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (card routine entry, old table, old subtitle length, heading text, ui.txt subtitle key)
CARDS = [
    (0x4C9A, 0x4D2C, 13, 'Chapter One:', 'chapter1'),
    (0x90FC, 0x918E, 7, 'Chapter Two:', 'chapter2'),
    (0xBE3A, 0xBED2, 8, 'Final Chapter:', 'chapter3'),
    (0xC11A, 0xC1AC, 7, 'Chapter Three:', 'chapter4'),
]
OLD_COLS = 5
TILE0 = 0xFB40                  # new heading tiles (C3/C4 padding)
TILE_END = 0xFC00
CODE = 0x20C00                  # routine + data blocks, in the unread 0xFF run 0x20B24-0x20FFF
CODE_END = 0x21000              # uistr.py starts at 0x21000
FILL, SHADOW = 1, 3


def w(*xs):
    return b''.join((x & 0xFFFF).to_bytes(2, 'big') for x in xs)


def routine():
    """Hand-assembled; mirrors the original card routines (A0 = $3C0002 set by the caller, A4 = data block)."""
    c = bytearray()
    c += w(0x48E7, 0x0810)                      # movem.l d4/a3,-(a7)
    c += w(0x317C, 0x0200, 0x0002)              # move.w #$200,2(a0)       VRAM modulo: SCB2 -> SCB3
    c += w(0x323C, 0x8001)                      # move.w #$8001,d1
    c += w(0x3014)                              # move.w (a4),d0            sprites-1
    l1 = len(c)
    c += w(0x3141, 0xFFFE)                      # move.w d1,-2(a0)
    c += w(0x30BC, 0x0FFF)                      # move.w #$fff,(a0)         SCB2: no shrink
    c += w(0x30BC, 0x0040)                      # move.w #$40,(a0)          SCB3: sticky
    c += w(0x5241)                              # addq.w #1,d1
    c += w(0x51C8, l1 - (len(c) + 2))           # dbra d0,l1
    c += w(0x30BC, 0x0000, 0x30BC, 0x0000)      # move.w #0,(a0) x2         (as the original)
    c += w(0x43EC, 14)                          # lea 14(a4),a1             chain heads
    c += w(0x47EC, 4)                           # lea 4(a4),a3              positions
    c += w(0x7001)                              # moveq #1,d0
    l2 = len(c)
    c += w(0x3159, 0xFFFE)                      # move.w (a1)+,-2(a0)
    c += w(0x361B, 0xEF4B, 0x5243)              # move.w (a3)+,d3 ; lsl.w #7,d3 ; addq.w #1,d3   y, size 1
    c += w(0x4A40, 0x6702, 0x5243)              # tst.w d0 ; beq.s +2 ; addq.w #1,d3            heading: size 2
    c += w(0x3083)                              # move.w d3,(a0)            SCB3
    c += w(0x361B, 0xEF4B, 0x3083)              # move.w (a3)+,d3 ; lsl.w #7,d3 ; move.w d3,(a0) SCB4 x
    c += w(0x51C8, l2 - (len(c) + 2))           # dbra d0,l2
    c += w(0x317C, 0x0001, 0x0002)              # move.w #1,2(a0)           modulo 1
    c += w(0x45EC, 12)                          # lea 12(a4),a2             attribute
    c += w(0x43EC, 18)                          # lea 18(a4),a1             tiles
    c += w(0x343C, 0x0040)                      # move.w #$40,d2            SCB1 of sprite 1
    c += w(0x3014)                              # move.w (a4),d0
    c += w(0x382C, 2)                           # move.w 2(a4),d4           subtitle tile count
    l3 = len(c)
    c += w(0x3142, 0xFFFE)                      # move.w d2,-2(a0)
    c += w(0x7201)                              # moveq #1,d1               2 tiles (heading)
    c += w(0xB044, 0x6402, 0x4241)              # cmp.w d4,d0 ; bcc.s +2 ; clr.w d1   1 tile (subtitle)
    l4 = len(c)
    c += w(0x3099, 0x4E71, 0x3092)              # move.w (a1)+,(a0) ; nop ; move.w (a2),(a0)
    c += w(0x51C9, l4 - (len(c) + 2))           # dbra d1,l4
    c += w(0x0642, 0x0040)                      # addi.w #$40,d2
    c += w(0x51C8, l3 - (len(c) + 2))           # dbra d0,l3
    c += w(0x4CDF, 0x0810)                      # movem.l (a7)+,d4/a3
    c += w(0x4E75)                              # rts
    return bytes(c)


def load():
    g = {}; cur = None
    for line in open(os.path.join(ROOT, 'font', 'chapter_glyphs.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith(';') or not line: continue
        if line.startswith('== '): cur = line[3:]; g[cur] = []; continue
        g[cur].append(line)
    return g


def render(mask):
    """mask rows -> (columns, pixel canvas 16*cols x 32)."""
    h, wd = len(mask), len(mask[0])
    cols = (wd + 1 + 15) // 16
    W = cols * 16
    px = [[0] * W for _ in range(32)]
    x0, y0 = (W - wd - 1) // 2, (32 - h - 1) // 2
    for y, row in enumerate(mask):
        for x, ch in enumerate(row):
            if ch == '#':
                px[y0 + y][x0 + x] = FILL
    for y in range(31, 0, -1):
        for x in range(W - 1, 0, -1):
            if px[y][x] == 0 and px[y - 1][x - 1] == FILL:
                px[y][x] = SHADOW
    return cols, px


def tile_of(px, col, row):
    return [r[col * 16:col * 16 + 16] for r in px[row * 16:row * 16 + 16]]


def apply(d, c3, c4):
    """d: big-endian P ROM (after uistr.py); c3/c4: C ROM pair for tiles 0x8000-0xFFFF."""
    W = lambda a: int.from_bytes(d[a:a + 2], 'big')
    glyphs = load()
    code = routine()
    assert d[CODE:CODE_END] == b'\xff' * (CODE_END - CODE), 'chapter card code space not free'
    d[CODE:CODE + len(code)] = code
    rout = CODE
    at = (CODE + len(code) + 15) & ~15
    tile = TILE0
    for entry, table, nsub, text, key in CARDS:
        assert d[entry:entry + 6].hex() == '41f9003c0002', hex(entry)
        assert d[entry + 6:entry + 8].hex() == '49fa' and entry + 8 + int.from_bytes(d[entry + 8:entry + 10], 'big', signed=True) == table, hex(entry)
        assert W(table + 8) == 0xF000 and W(table + 10) == 0x8201 and W(table + 12) == 0x8200 + 1 + OLD_COLS, hex(table)
        cols, px = render(glyphs[text])
        assert cols <= 12
        tiles = []
        for c in range(cols):
            pair = []
            for r in range(2):
                assert tile < TILE_END
                o = (tile - 0x8000) * 64
                assert not any(c3[o:o + 64]) and not any(c4[o:o + 64]), 'tile %x not empty' % tile
                pairfont.put_tile(c3, c4, tile - 0x8000, tile_of(px, c, r))
                pair.append(tile); tile += 1
            tiles += pair
        # subtitle: from uistr.py (any length up to CHAPTER_MAX), else the old in-place tiles; centred
        sub = uistr.CHAPTER.get(key) or [W(table + 14 + OLD_COLS * 4 + 2 * i) for i in range(nsub)]
        nsub = len(sub)
        block = w(cols + nsub - 1, nsub,
                  W(table), 160 - cols * 8, W(table + 4), 160 - nsub * 8,
                  0xF000, 0x8201, 0x8201 + cols) + w(*tiles) + w(*sub)
        assert at + len(block) <= CODE_END, 'chapter card data overflow'
        d[at:at + len(block)] = block
        d[entry + 6:entry + 18] = w(0x49F9) + at.to_bytes(4, 'big') + w(0x4EF9) + rout.to_bytes(4, 'big')
        at = (at + len(block) + 1) & ~1


if __name__ == '__main__':
    from PIL import Image
    g = load()
    ims = []
    for _, _, _, text, _ in CARDS:
        cols, px = render(g[text])
        im = Image.new('RGB', (cols * 16, 32))
        for y in range(32):
            for x in range(cols * 16):
                im.putpixel((x, y), {0: (0, 0, 0), FILL: (230, 40, 40), SHADOW: (90, 0, 0)}[px[y][x]])
        ims.append(im)
    out = Image.new('RGB', (200, 36 * len(ims)))
    for i, im in enumerate(ims): out.paste(im, (0, i * 36))
    out.resize((400, 72 * len(ims)), Image.NEAREST).save(sys.argv[1])
