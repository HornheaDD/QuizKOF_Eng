"""Small sprite texts that were still Japanese (found by scanning every C ROM tile, 2026-12-10), C3/C4:

- ギース / クラウザー / タクマ / アマクサ: boss names for the fighter-name bar, 4 tiles each (0x85D4-0x85E3, records
  `85 2D` at 0x583D8), same style as the names in contgfx.py. Redrawn in place.
- コンティニュー?: 64x16, tiles 0x8163-0x8166 (record `81 02` at 0x56C38). Fill 1-7 from the top, shadow E.
- 続きから始める / 最初から始める ("continue" / "start from the beginning"): lists at 0x76024 / 0x7602E, 7 tiles each, page 0xDF
  (0xFF ends a list; 0xDFCB is a blank tile). They shared から始める; the nine tiles 0xDF85-0xDF8D now hold CONTINUE (4) and START OVER (5).
- ストーリー画面に戻ります ("returning to the story screen"): 11 tiles, list at 0x76038 -> RETURNING TO STORY in 0xDF8E-0xDF98.
The last three appear together after a challenger's VS match during a story game, when one player loses and
doesn't continue (seen by the user, 2026-12-22).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont
from shopgfx import G13

G = dict(G13)
G['?'] = ['.1111.', '111111', '11..11', '11..11', '...111', '..111.', '..11..', '..11..', '..11..', '......', '......',
          '..11..', '..11..']
SPACE = 4
NAMES = [('GEESE', 0x85D4), ('KRAUSER', 0x85D8), ('TAKUMA', 0x85DC), ('AMAKUSA', 0x85E0)]


def body(text, W, top, colour, left=None):
    w = sum(SPACE if c == ' ' else len(G[c][0]) + 2 for c in text) - 2
    x = (W - w) // 2 if left is None else left
    assert x >= 0 and x + w < W, text
    can = [[0] * W for _ in range(16)]
    for ch in text:
        if ch == ' ': x += SPACE; continue
        for r, row in enumerate(G[ch]):
            for c, v in enumerate(row):
                if v == '1': can[top + r][x + c] = colour(r)
        x += len(G[ch][0]) + 2
    return can


def spread(can, col, steps):
    W = len(can[0])
    return [[v or (col if any(0 <= y + dy < 16 and 0 <= x + dx < W and can[y + dy][x + dx] for dx, dy in steps) else 0)
             for x, v in enumerate(row)] for y, row in enumerate(can)]


AROUND = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
DOWN_RIGHT = [(-1, 0), (0, -1), (-1, -1)]


def put(c3, c4, first, can):
    for i in range(len(can[0]) // 16):
        pairfont.put_tile(c3, c4, first + i - 0x8000, [r[i * 16:i * 16 + 16] for r in can])


def images():
    for name, t in NAMES:
        yield t, spread(spread(body(name, 64, 1, lambda r: 13 - r), 0xE, AROUND), 0xF, DOWN_RIGHT)
    yield 0x8163, spread(body('CONTINUE?', 64, 1, lambda r: 1 + r // 2), 0xE, DOWN_RIGHT)
    yield 0xDF85, spread(body('CONTINUE', 64, 1, lambda r: min(13, 2 + r), 1), 0xF, DOWN_RIGHT)
    yield 0xDF89, spread(body('START OVER', 80, 1, lambda r: min(13, 2 + r), 1), 0xF, DOWN_RIGHT)
    yield 0xDF8E, spread(spread(body('RETURNING TO STORY', 176, 1, lambda r: 9 - r * 8 // 13), 0xE, AROUND), 0xF, DOWN_RIGHT)


def apply(d, c3, c4):
    assert d[0x583D8:0x583F0].hex() == '852dd4d5d6d7852dd8d9dadb852ddcdddedf852de0e1e2e3', 'boss name records moved'
    assert d[0x56C38:0x56C3E].hex() == '810263646566', 'continue record moved'
    # each list is drawn as a row of sprite tiles that must all be written: unused slots get the blank tile
    # 0xDFCB (0xFF there ends the list early and leaves stale tiles on screen)
    for a, old, new in ((0x76024, '85868788898a8b', '85868788cbcbcb'), (0x7602E, '8c8d8788898a8b', '898a8b8c8dcbcb'),
                        (0x76038, '8e8f909190929394959697' + '98', '8e8f909192939495969798cb')):
        n = len(old) // 2
        assert d[a:a + n].hex() == old, 'list %X moved' % a
        d[a:a + n] = bytes.fromhex(new)
    for t, can in images(): put(c3, c4, t, can)
