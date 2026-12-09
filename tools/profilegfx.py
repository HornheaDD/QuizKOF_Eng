"""Character profile screen (console mode: MODE SELECT > PROFILES) menu labels, in brush lettering.

Two 80x64 sprite blocks, 5 columns x 4 tiles (column c = first + 4c .. +3), one 80x16 label per tile row, palette 241:
  left  0xE369: 格闘スタイル 生年月日 血液型 出身地   -> FIGHT STYLE / BIRTHDAY / BLOOD TYPE / HOMETOWN
  right 0xE37D: 趣味好物 身長体重 メッセージ EXIT      -> HOBBIES / STATS / MESSAGE / EXIT
The tiles are used only by these blocks, so they are redrawn in place.
Palette 241 (unselected): 1-6 blue plate (bright to dark), 7 frame, 8 bevel, 9 letter shadow, A-F red letters
(A bright .. F dark); the letters are shaded by row, F at the top to A at the bottom, with a 9 shadow right / below.
The clean plate is rebuilt from the eight originals (per pixel, the majority non-letter colour).
"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, titlegfx, smallbrush

BLOCKS = [(0xE369, ['FIGHT STYLE', 'BIRTHDAY', 'BLOOD TYPE', 'HOMETOWN']),
          (0xE37D, ['HOBBIES', 'STATS', 'MESSAGE', 'EXIT'])]
LETTER = set(range(9, 16))
FILL = [0xF, 0xF, 0xE, 0xE, 0xD, 0xD, 0xC, 0xC, 0xB, 0xB, 0xA, 0xA, 0xA]   # rows 1-13, as in the originals
X0, X1 = 6, 75                       # lettering (with its shadow) stays inside the bevels


def read(c3, c4):
    return [[sum((titlegfx.tile_px(c3, c4, first + c * 4 + r - 0x8000)[y] for c in range(5)), []) for y in range(16)]
            for first, _ in BLOCKS for r in range(4)]


def clean(labels):
    out = [[0] * 80 for _ in range(16)]
    for y in range(16):
        inner = Counter(l[y][x] for l in labels for x in range(10, 70) if l[y][x] not in LETTER)
        for x in range(80):
            v = [l[y][x] for l in labels if l[y][x] not in LETTER]
            out[y][x] = Counter(v).most_common(1)[0][0] if v else inner.most_common(1)[0][0]
    return out


def render(bg, text, seed):
    m = smallbrush.mask(text, X1 - X0 - 1, seed=seed)
    ox = X0 + (X1 - X0 - 1 - len(m[0])) // 2
    oy = 1 + (13 - len(m)) // 2
    return smallbrush.paint(bg, m, ox, oy, FILL, 9)


def labels(c3, c4):
    bg = clean(read(c3, c4))
    return [render(bg, t, k + 1) for k, t in enumerate(t for _, ts in BLOCKS for t in ts)]


def apply(c3, c4):
    imgs = labels(c3, c4)
    for b, (first, texts) in enumerate(BLOCKS):
        for r in range(4):
            px = imgs[b * 4 + r]
            for c in range(5):
                pairfont.put_tile(c3, c4, first + c * 4 + r - 0x8000, [row[c * 16:c * 16 + 16] for row in px])


if __name__ == '__main__':          # preview: profilegfx.py out.png
    from PIL import Image
    pal = {0: (0, 0, 0), 1: (95, 0, 255), 2: (79, 0, 233), 3: (65, 0, 203), 4: (52, 0, 176), 5: (44, 0, 152),
           6: (38, 0, 138), 7: (0, 0, 8), 8: (0, 73, 211), 9: (0, 0, 44), 10: (255, 0, 0), 11: (233, 0, 0),
           12: (211, 0, 0), 13: (176, 0, 0), 14: (152, 0, 0), 15: (117, 0, 0)}
    R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'orig')
    c3 = open(os.path.join(R, '080-c3.bin'), 'rb').read(); c4 = open(os.path.join(R, '080-c4.bin'), 'rb').read()
    imgs = labels(c3, c4)
    im = Image.new('RGB', (170, 70))
    for k, px in enumerate(imgs):
        for y in range(16):
            for x in range(80): im.putpixel((x + (k // 4) * 90, y + (k % 4) * 17), pal[px[y][x]])
    im.resize((680, 280), Image.NEAREST).save(sys.argv[1])
