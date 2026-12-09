"""Attack-bar labels on the fight screen (left column under the score): 必殺技 / ジャンプ攻撃 / 大キック / 大パンチ /
小キック / 小パンチ, now SPECIAL / JUMP / H KICK / H PUNCH / L KICK / L PUNCH; sword fighters have 大斬り / 中斬り /
小斬り instead of the punches and kicks, now H SLASH / M SLASH / L SLASH (tiles 0x51-0x56, also used by the
ALL BIG PUNCHES item's all-大斬り layout).

Original: one 62x14 bevelled blue bar per 16-px row, 4 tiles per bar in the 0xB5xx page (C3/C4, palette 125), with
tiles shared between bars (大 / 小 / キック / パンチ):
  SPECIAL 3E 42 48 4D   JUMP 3F 43 49 4E   HVY KICK 40 44 4A 4F   HVY PUNCH 40 45 4B 50
  LT KICK 41 46 4C 4F   LT PUNCH 41 47 4B 50
The bars are placed by 211 layout records (0x67488-...; Player 1 and Player 2 sides): `B5 pp` (tile page, palette) + 24 tile low bytes,
column by column, 6 rows per column; or 48 bytes of (tile low byte, attribute) pairs. Ten row orders occur (meter
animation, each fighter's move set, both sides), but a row's second-column tile always identifies its label.

Shared tiles would pin HVY / LT / KICK / PUNCH to the same x in several bars, so every bar gets its own 4 new tiles in
the empty C3/C4 padding (0xFE80-0xFE97 for the first six labels, 0xFE60-0xFE6B for the slashes) and every record is repointed (page byte B5 -> FE, low bytes
remapped). The original tiles are left as they are. Lettering: brush strokes (smallbrush.py; thin nib and
little slant so H PUNCH stays legible in 47 px), fill coloured by row like the original (9 orange at the top ..
E white at the bottom), F shadow right of / below the strokes, each label (with its shadow) centred on the whole
bar. ジャンプ攻撃 is just JUMP: JUMP ATK in brush letters was too cramped. (Until 2026-12-09 the bars used the
shop/HUD 13-row block font; render_block() keeps that version.) The clean bar is rebuilt from the six originals (per pixel, the majority
non-letter colour).
"""
import os, sys, re
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import pairfont, titlegfx, smallbrush
from shopgfx import G13

OLD_HI = 0xB5
OLD = [(0x3E, 0x42, 0x48, 0x4D), (0x3F, 0x43, 0x49, 0x4E), (0x40, 0x44, 0x4A, 0x4F), (0x40, 0x45, 0x4B, 0x50),
       (0x41, 0x46, 0x4C, 0x4F), (0x41, 0x47, 0x4B, 0x50),
       (0x40, 0x52, 0x55, 0x56), (0x51, 0x53, 0x55, 0x56), (0x41, 0x54, 0x55, 0x56)]    # 大斬り 中斬り 小斬り
LABELS = ['SPECIAL', 'JUMP', 'H KICK', 'H PUNCH', 'L KICK', 'L PUNCH', 'H SLASH', 'M SLASH', 'L SLASH']
NEW_HI = 0xFE                        # padding; crawlgfx uses 0xFE00-0xFE11, p2modegfx 0xFE12-0xFE45, vsgfx 0xFEA0+
NEW_LO = [0x80, 0x84, 0x88, 0x8C, 0x90, 0x94, 0x60, 0x64, 0x68]   # first of each label's 4 new tiles
RECORDS = 211                        # 130 for the punch / kick fighters, 81 with the sword fighters' slash bars
LETTER = set(range(9, 15))           # 9-E letter fill; F = shadow inside the bar, frame at x 63 / y 14

G = dict(G13)
G['J'] = ['..111', '..111'] + ['...11'] * 8 + ['11.11', '11111', '.111.']
G['V'] = ['11.11'] * 9 + ['.111.', '.111.', '.111.', '..1..']
FILL = [9, 9, 0xA, 0xA, 0xA, 0xB, 0xB, 0xC, 0xC, 0xD, 0xD, 0xD, 0xE]   # rows 1-13
SPACE = 3
CENTRE2 = 63                         # twice the bar's centre x (frame spans x 1-62)
LEFT, RIGHT = 3, 56                  # letters + shadow must stay inside the bevels


def width(text):
    return sum(SPACE if c == ' ' else len(G[c][0]) for c in text) + len(text) - 1


def read(c3, c4):
    """The six original bars as 64x16 pixel rows."""
    return [[sum((titlegfx.tile_px(c3, c4, ((OLD_HI << 8) | OLD[k][c]) - 0x8000)[y] for c in range(4)), [])
             for y in range(16)] for k in range(6)]


def clean(bars):
    out = [[0] * 64 for _ in range(16)]
    for y in range(16):
        inner = Counter(b[y][x] for b in bars for x in range(20, 50) if b[y][x] not in LETTER and b[y][x] != 0xF)
        for x in range(64):
            frame = x == 63 or y == 14
            vals = [b[y][x] for b in bars if b[y][x] not in LETTER and (frame or b[y][x] != 0xF)]
            out[y][x] = Counter(vals).most_common(1)[0][0] if vals else inner.most_common(1)[0][0]
    return out


def render_block(bg, text):
    body = [[0] * 64 for _ in range(16)]
    w = width(text)
    x = (CENTRE2 - w + 1) // 2        # letters plus their 1-px shadow (w + 1 px) centred on the bar
    assert x >= LEFT and x + w <= RIGHT, text
    for ch in text:
        if ch == ' ': x += SPACE + 1; continue
        for r, row in enumerate(G[ch]):
            for c, v in enumerate(row):
                if v == '1': body[1 + r][x + c] = FILL[r]
        x += len(G[ch][0]) + 1
    px = [r[:] for r in bg]
    for y in range(16):
        for x in range(64):
            if body[y][x]: px[y][x] = body[y][x]
            elif (x and body[y][x - 1]) or (y and body[y - 1][x]) or (x and y and body[y - 1][x - 1]): px[y][x] = 0xF
    return px


BRUSH = dict(stroke=1.4, gap=1.6, slant=.06)
BRUSH_MAXW = 47                      # centred on CENTRE2 with its shadow, x must stay within LEFT..RIGHT


def render(bg, text, seed=1):
    m = smallbrush.mask(text, BRUSH_MAXW, seed=seed, **BRUSH)
    w = len(m[0])
    x = (CENTRE2 - w) // 2
    assert x >= LEFT and x + w + 1 <= RIGHT, text
    return smallbrush.paint(bg, m, x, 1 + (13 - len(m)) // 2, FILL, 0xF)


def bars(c3, c4):
    bg = clean(read(c3, c4))
    return [render(bg, t, k + 1) for k, t in enumerate(LABELS)]


def records(d):
    """(address, stride) of every bar layout record; stride 1 = tile bytes, 2 = (tile, attribute) pairs.
    A record matches when all 24 tiles are bar tiles consistent with the labels its second column names."""
    col1 = {o[1]: k for k, o in enumerate(OLD)}
    out = []
    for m in re.finditer(bytes([OLD_HI]) + b'[\x00-\x0f]', bytes(d)):
        i = m.start() + 2
        for st in (1, 2):
            tiles = list(d[i:i + 24 * st:st])
            if len(tiles) < 24 or not all(t in col1 for t in tiles[6:12]): continue
            if st == 2 and not all(a <= 3 for a in d[i + 1:i + 48:2]): continue
            labs = [col1[t] for t in tiles[6:12]]
            if all(tiles[c * 6 + r] == OLD[labs[r]][c] for c in range(4) for r in range(6)):
                out.append((m.start(), st))
                break
    return out


def apply(d, c3, c4):
    col1 = {o[1]: k for k, o in enumerate(OLD)}
    recs = records(d)
    assert len(recs) == RECORDS, 'attack-bar records: found %d' % len(recs)
    for a, st in recs:
        tiles = [d[a + 2 + k * st] for k in range(24)]
        labs = [col1[tiles[6 + r]] for r in range(6)]
        for c in range(4):
            for r in range(6):
                k = c * 6 + r
                assert tiles[k] == OLD[labs[r]][c], 'attack-bar record %X' % a
                d[a + 2 + k * st] = NEW_LO[labs[r]] + c
        d[a] = NEW_HI
    for k, px in enumerate(bars(c3, c4)):
        for c in range(4):
            t = ((NEW_HI << 8) | (NEW_LO[k] + c)) - 0x8000
            assert not any(any(r) for r in titlegfx.tile_px(c3, c4, t)), 'tile %X not free' % (t + 0x8000)
            pairfont.put_tile(c3, c4, t, [row[c * 16:c * 16 + 16] for row in px])
