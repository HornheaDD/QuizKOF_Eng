"""Fight-quiz win banner 勝ち (the dinosaur mascot stands between the two glyphs): now YOU [dino] WIN!.

勝 = 64x64 sprite block, columns (0xB4DB-0xB4DE) (0xB4DF-0xB4E2) (0xB4E3-0xB4E6) (0xB4E7-0xB4EA);
ち = (0xB4EB 0xB4EC 0xB4ED -) (0xB4EE-0xB4F1) (0xB4F2-0xB4F5) (- 0xB4F6 0xB4F7 0xB4F8), '-' = 0xB411, a shared
blank tile (kept blank: the letters stay in rows 16-47). C3/C4. Style: strokes filled with diagonal stripes
(colours 1-A repeating along x+y), colour F shadow down-right. YOU / WIN are brush lettering (joingfx.brush_fit / stripe_block); render() is the
older block-letter version.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, joingfx
from shopgfx import G13

LEFT = [[0xB4DB, 0xB4DC, 0xB4DD, 0xB4DE], [0xB4DF, 0xB4E0, 0xB4E1, 0xB4E2],
        [0xB4E3, 0xB4E4, 0xB4E5, 0xB4E6], [0xB4E7, 0xB4E8, 0xB4E9, 0xB4EA]]
RIGHT = [[0xB4EB, 0xB4EC, 0xB4ED, None], [0xB4EE, 0xB4EF, 0xB4F0, 0xB4F1],
         [0xB4F2, 0xB4F3, 0xB4F4, 0xB4F5], [None, 0xB4F6, 0xB4F7, 0xB4F8]]
TOP, H, SX, GAP, SHADOW = 16, 29, 3, 3, 3


def render(word):
    body = [[0] * 64 for _ in range(64)]
    w = sum(len(G13[c][0]) * SX for c in word) + GAP * (len(word) - 1)
    x = (64 - SHADOW - w) // 2
    for ch in word:
        g = G13[ch]
        gw = len(g[0]) * SX
        for y in range(H):
            row = g[min(12, y * 13 // H)]
            for xx in range(gw):
                if row[xx // SX] == '1': body[TOP + y][x + xx] = 1
        x += gw + GAP
    can = [[0] * 64 for _ in range(64)]
    for y in range(64):
        for x in range(64):
            if body[y][x]:
                can[y][x] = 1 + (-(x + y)) % 10
            elif any(0 <= y - d < 64 and 0 <= x - d < 64 and body[y - d][x - d] for d in range(1, SHADOW + 1)):
                can[y][x] = 0xF
    return can


def put(c3, c4, cols, can):
    for c, col in enumerate(cols):
        for r, t in enumerate(col):
            px = [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]]
            if t is None:
                assert not any(v for row in px for v in row), 'letters on the shared blank tile'
                continue
            pairfont.put_tile(c3, c4, t - 0x8000, px)


def blanks(cols):
    return {(c, r) for c, col in enumerate(cols) for r, t in enumerate(col) if t is None}


def apply(c3, c4):
    # brush lettering (joingfx), the largest common size that keeps off the blank cells of ち's block
    you, win = joingfx.brush_fit([('YOU', blanks(LEFT)), ('WIN!', blanks(RIGHT))], cw_over={'!': .7})   # ! clear of N
    put(c3, c4, LEFT, joingfx.stripe_block(you))
    put(c3, c4, RIGHT, joingfx.stripe_block(win))


if __name__ == '__main__':
    for w in ('YOU', 'WIN'):
        for r in render(w)[12:52]: print(''.join('.' if v == 0 else '%x' % v for v in r))
        print()
