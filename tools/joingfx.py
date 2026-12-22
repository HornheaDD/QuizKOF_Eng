"""Player 2 join box on the quiz/fight screen: OK / 途中参加 ("join midway") in yellow brush lettering.

64x80 sprite block, 4 columns x 5 tiles: column c = tiles 0x858C + 5c .. +4 (C3/C4), palette: 1 navy, 6/8/9 darker
navy (background texture), 2-5 yellow (dark to bright), F white frame, E black shadow. The texture repeats every
9 rows, so the clean background is rebuilt per column from the majority colour at each row phase (the old
lettering drops out), then P2 / PRESS / START! is drawn as brush strokes: each letter is a set of stroke paths,
stamped with an oval nib at 4x scale with a pressure profile (pressed entry, tapered or stopped end), slanted,
then reduced to 1x and shaded (5 top/left edges, 3/2 bottom/right, 4 inside, colour 6 shadow down-right).
"""
import random
from collections import Counter
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import pairfont, titlegfx

FIRST = 0x858C
LINES = [('P2', 4, 30, 6.0, 3), ('PRESS', 42, 14, 2.6, 5), ('START!', 60, 14, 2.6, 7)]   # word, top, height, stroke, seed


def read(c3, c4, first=FIRST):
    can = [[0] * 64 for _ in range(80)]
    for c in range(4):
        for r in range(5):
            px = titlegfx.tile_px(c3, c4, first + c * 5 + r - 0x8000)
            for y in range(16):
                for x in range(16): can[r * 16 + y][c * 16 + x] = px[y][x]
    return can


def clean(can):
    out = [r[:] for r in can]
    for x in range(1, 61):
        for ph in range(9):
            vals = [can[y][x] for y in range(1, 77) if y % 9 == ph and can[y][x] in (1, 6, 8, 9)]
            v = Counter(vals).most_common(1)[0][0] if vals else 1
            for y in range(1, 77):
                if y % 9 == ph: out[y][x] = v
    return out


# stroke = (points, start, end): start 'press' (blob entry) / 'thin'; end 'taper' / 'stop' (rounded) / 'flick'
L = {
 'P': [([(.2,.06),(.2,.5),(.19,1.0)], 'press', 'taper'),
       ([(.16,.08),(.55,.03),(.86,.18),(.84,.42),(.55,.55),(.22,.55)], 'thin', 'stop')],
 '2': [([(.1,.3),(.28,.06),(.65,.03),(.88,.22),(.78,.5),(.4,.78),(.1,.96),(.55,.92),(.95,.94)], 'press', 'taper')],
 'R': [([(.18,.06),(.18,.5),(.17,1.0)], 'press', 'stop'),
       ([(.15,.08),(.55,.03),(.85,.18),(.82,.4),(.55,.52),(.22,.53)], 'thin', 'stop'),
       ([(.45,.53),(.7,.75),(.95,1.0)], 'thin', 'taper')],
 'E': [([(.18,.07),(.18,.5),(.18,.95)], 'press', 'stop'),
       ([(.14,.07),(.5,.05),(.88,.06)], 'thin', 'taper'),
       ([(.18,.5),(.45,.48),(.72,.48)], 'thin', 'taper'),
       ([(.14,.95),(.5,.94),(.92,.93)], 'thin', 'taper')],
 'S': [([(.88,.16),(.62,.02),(.28,.06),(.13,.27),(.35,.45),(.7,.56),(.88,.76),(.72,.95),(.38,.99),(.08,.86)], 'press', 'taper')],
 'T': [([(.02,.08),(.5,.05),(.98,.06)], 'press', 'taper'),
       ([(.5,.07),(.5,.55),(.48,1.0)], 'press', 'taper')],
 'A': [([(.52,.02),(.3,.5),(.04,1.0)], 'press', 'taper'),
       ([(.52,.02),(.75,.5),(.97,1.0)], 'thin', 'stop'),
       ([(.2,.76),(.5,.74),(.82,.73)], 'thin', 'taper')],
 '!': [([(.5,.0),(.5,.4),(.5,.72)], 'press', 'taper'), ([(.5,.9),(.5,.97)], 'press', 'stop')],
 'Y': [([(.08,.04),(.3,.3),(.52,.54)], 'press', 'stop'),
       ([(.94,.04),(.72,.3),(.52,.54),(.5,.78),(.48,1.0)], 'press', 'taper')],
 'M': [([(.12,.05),(.1,.5),(.08,1.0)], 'press', 'taper'), ([(.14,.06),(.32,.35),(.5,.62)], 'thin', 'stop'),
       ([(.5,.62),(.68,.35),(.86,.06)], 'thin', 'stop'), ([(.88,.05),(.9,.5),(.92,1.0)], 'press', 'taper')],
 'I': [([(.5,.04),(.5,.5),(.48,1.0)], 'press', 'taper')],
 'O': [([(.5,.04),(.2,.18),(.1,.52),(.26,.9),(.6,.97),(.88,.72),(.9,.3),(.68,.06),(.42,.06)], 'press', 'stop')],
 'B': [([(.18,.05),(.18,.5),(.18,.96)], 'press', 'stop'),
       ([(.15,.06),(.6,.03),(.82,.2),(.72,.4),(.26,.48)], 'thin', 'stop'),
       ([(.26,.48),(.74,.52),(.9,.72),(.76,.93),(.18,.97)], 'thin', 'taper')],
 'N': [([(.14,.06),(.13,.5),(.12,1.0)], 'press', 'taper'), ([(.16,.05),(.5,.5),(.86,.97)], 'thin', 'stop'),
       ([(.86,.04),(.87,.5),(.86,.97)], 'press', 'stop')],
 'K': [([(.16,.05),(.16,.5),(.15,1.0)], 'press', 'taper'), ([(.88,.05),(.52,.36),(.2,.56)], 'press', 'taper'),
       ([(.36,.46),(.64,.72),(.94,1.0)], 'thin', 'taper')],
 'G': [([(.88,.18),(.62,.03),(.28,.08),(.1,.45),(.22,.86),(.55,.98),(.86,.86),(.88,.6),(.56,.57)], 'press', 'stop')],
 'Q': [([(.5,.04),(.2,.18),(.1,.52),(.26,.9),(.6,.97),(.88,.72),(.9,.3),(.68,.06),(.42,.06)], 'press', 'stop'),
       ([(.52,.66),(.74,.84),(.98,1.02)], 'thin', 'taper')],
 'C': [([(.88,.2),(.65,.04),(.3,.08),(.1,.45),(.22,.86),(.55,.98),(.9,.82)], 'press', 'taper')],
 'L': [([(.18,.04),(.17,.5),(.16,.93)], 'press', 'stop'), ([(.16,.93),(.55,.93),(.94,.92)], 'thin', 'taper')],
 'W': [([(.04,.05),(.18,.55),(.28,.97)], 'press', 'stop'), ([(.28,.97),(.5,.38)], 'thin', 'stop'),
       ([(.5,.38),(.72,.97)], 'thin', 'stop'), ([(.72,.97),(.84,.5),(.97,.04)], 'thin', 'taper')],
 'Z': [([(.08,.07),(.5,.05),(.9,.06)], 'press', 'stop'), ([(.88,.08),(.5,.5),(.1,.92)], 'thin', 'stop'),
       ([(.1,.93),(.5,.92),(.94,.91)], 'thin', 'taper')],
 'D': [([(.18,.05),(.18,.5),(.18,.95)], 'press', 'stop'),
       ([(.15,.06),(.6,.05),(.88,.3),(.88,.7),(.6,.94),(.18,.96)], 'thin', 'stop')],
 '1': [([(.25,.22),(.45,.12),(.6,.03)], 'thin', 'stop'), ([(.6,.03),(.6,.5),(.58,1.0)], 'press', 'taper')],
 'F': [([(.18,.07),(.18,.5),(.17,1.0)], 'press', 'taper'), ([(.14,.07),(.5,.05),(.9,.06)], 'thin', 'taper'),
       ([(.18,.5),(.45,.48),(.72,.48)], 'thin', 'taper')],
 'U': [([(.15,.05),(.13,.6),(.3,.95),(.6,.98),(.85,.75),(.87,.05)], 'press', 'flick')],
 'H': [([(.15,.05),(.15,1.0)], 'press', 'taper'), ([(.85,.05),(.85,1.0)], 'press', 'taper'),
       ([(.15,.5),(.5,.48),(.85,.48)], 'thin', 'stop')],
}

HOLES = {'A': [(.33,.62), (.71,.62), (.52,.14)]}   # counter carved out after the strokes
CW = {'I': .45, '1': .75, '!': .3, 'M': 1.2, 'W': 1.3, ' ': .45}

def catmull(pts, n=24):
    if len(pts) == 2: return [(pts[0][0] + (pts[1][0]-pts[0][0])*t/n, pts[0][1] + (pts[1][1]-pts[0][1])*t/n) for t in range(n+1)]
    p = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n; t2, t3 = t*t, t*t*t
            out.append(tuple(.5*((2*p[i][j]) + (-p[i-1][j]+p[i+1][j])*t + (2*p[i-1][j]-5*p[i][j]+4*p[i+1][j]-p[i+2][j])*t2
                               + (-p[i-1][j]+3*p[i][j]-3*p[i+1][j]+p[i+2][j])*t3) for j in (0, 1)))
    out.append(pts[-1]); return out

def width(t, start, end):
    w = 1.0
    if start == 'press': w *= 1.35 - .35*min(1, t/.12) if t < .12 else 1.0
    else: w *= .55 + .45*min(1, t/.1)
    if end == 'taper' and t > .7: w *= max(.15, 1 - (t-.7)/.3*.85)
    if end == 'stop' and t > .9: w *= 1.15
    if end == 'flick' and t > .85: w *= max(.2, 1 - (t-.85)/.15*.8)
    return w

def draw_word(dr, word, x0, y0, lw, lh, gap, base, slant=.12, seed=1, holes=None, cw_over=None, glyphs=None):
    rnd = random.Random(seed); x = x0
    widths = {**CW, **(cw_over or {})}
    for ch in word:
        cw = lw * widths.get(ch, 1.0)
        if ch == ' ':
            x += cw + gap; continue
        for pts, s, e in {**L, **(glyphs or {})}[ch]:
            path = catmull(pts)
            for i, (u, v) in enumerate(path):
                t = i / (len(path) - 1)
                px = x + u*cw + (1-v)*lh*slant; py = y0 + v*lh
                r = base * width(t, s, e) / 2
                # oblique nib: ellipse a bit wider than tall, plus a little jitter for a dry-brush edge
                rx, ry = r * 1.1 + rnd.uniform(-.3, .3), r * .9
                dr.ellipse((px-rx, py-ry, px+rx, py+ry), fill=255)
        for poly in (holes or HOLES).get(ch, []) if isinstance((holes or HOLES).get(ch, [None])[0], list) else \
                ([(holes or HOLES)[ch]] if ch in (holes or HOLES) else []):
            dr.polygon([(x + u*cw + (1-v)*lh*slant, y0 + v*lh) for u, v in poly], fill=0)
        x += cw + gap

def brush_mask(text, maxw, hmax, aspect=.52, slant=.12, seed=1, S=4, thresh=110, holes=None, cw_over=None,
               glyphs=None):
    """Brush lettering of text, as large as fits maxw x hmax: rows of '#'/'.', cropped to the ink."""
    h = hmax
    while True:
        stroke = min(5.0, max(2.4, h * .14))
        lw, gap = h * aspect, max(1.2, h * .07)
        pad = int(stroke + 3)
        w = sum(lw * {**CW, **(cw_over or {})}.get(c, 1.0) for c in text) + gap * (len(text) - 1) + h * slant
        big = Image.new('L', (int(w + 2 * pad) * S, int(h + 2 * pad) * S), 0)
        draw_word(ImageDraw.Draw(big), text, pad * S, pad * S, lw * S, h * S, gap * S, stroke * S, slant=slant, seed=seed,
                  holes=holes, cw_over=cw_over, glyphs=glyphs)
        small = big.resize((big.width // S, big.height // S), Image.BOX)
        ink = [[small.getpixel((x, y)) >= thresh for x in range(small.width)] for y in range(small.height)]
        ys = [y for y in range(len(ink)) if any(ink[y])]
        xs = [x for x in range(small.width) if any(ink[y][x] for y in ys)]
        if (xs[-1] - xs[0] + 1 <= maxw and ys[-1] - ys[0] + 1 <= hmax) or h < 8:
            return [''.join('#' if ink[y][x] else '.' for x in range(xs[0], xs[-1] + 1)) for y in range(ys[0], ys[-1] + 1)]
        h -= .5


def render(base, lines, S=4, holes=None, cw_over=None):
    big = Image.new('L', (64*S, 80*S), 0); dr = ImageDraw.Draw(big)
    for word, y, h, stroke, seed in lines:
        n = len(word); lw = h * (.62 if h > 20 else .54); gap = h * (.1 if h > 20 else .15)
        lwS, hS, gS = lw*S, h*S, gap*S
        wS = sum(lwS*{**CW, **(cw_over or {})}.get(c, 1.0) for c in word) + (n-1)*gS + hS*.12
        draw_word(dr, word, (64*S - wS)/2, y*S, lwS, hS, gS, stroke*S, seed=seed, holes=holes, cw_over=cw_over)
    small = big.resize((64, 80), Image.BOX)
    body = [[small.getpixel((x, y)) >= 110 for x in range(64)] for y in range(80)]
    for y in range(80):
        for x in range(64):
            if not (2 <= x <= 59 and 2 <= y <= 75): body[y][x] = False
    can = clean(base)
    for y in range(80):
        for x in range(64):
            if body[y][x]:
                up = not body[y-1][x]; lf = not body[y][x-1]; dn = not body[y+1][x]; rt = not body[y][x+1]
                cov = small.getpixel((x, y))
                can[y][x] = 5 if (up or lf) else 2 if (dn and rt) else 3 if (dn or rt) else (4 if cov > 200 else 3)
            elif body[y-1][x-1] or body[y-1][x] or body[y][x-1]:
                can[y][x] = 6
    return can


def apply(c3, c4):
    base = read(c3, c4)
    assert base[0][0] == 0xF and base[79][0] == 0xE and base[40][1] == 1, 'join box tiles moved'
    can = render(base, LINES)
    for c in range(4):
        for r in range(5):
            pairfont.put_tile(c3, c4, FIRST + c * 5 + r - 0x8000, [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]])


# ---- P2 "please wait" box しばらくお待ち下さい (shown on P2's side for a moment when P2 joins during a story fight, before
# PLAYER SELECT): same 64x80 frame and palette 209, tiles 0x85A0-0x85B3, redrawn in place as P2 / PLEASE / WAIT.
# The small W gets extra width, thinner strokes for its line and carved valleys so it doesn't fill in.
WAIT_FIRST = 0x85A0
WAIT_LINES = [('P2', 4, 30, 6.0, 3), ('PLEASE', 42, 14, 2.6, 5), ('WAIT', 60, 14, 2.0, 7)]
WAIT_HOLES = {**HOLES, 'W': [[(.13, -.1), (.43, -.1), (.29, .62)], [(.57, -.1), (.87, -.1), (.71, .62)],
                             [(.38, 1.1), (.62, 1.1), (.5, .72)]]}


def apply_wait(c3, c4):
    base = read(c3, c4, WAIT_FIRST)
    assert base[0][0] == 0xF and base[79][0] == 0xE and base[40][1] in (1, 6, 8, 9), 'wait box tiles moved'
    can = render(base, WAIT_LINES, holes=WAIT_HOLES, cw_over={'W': 2.0})
    for c in range(4):
        for r in range(5):
            pairfont.put_tile(c3, c4, WAIT_FIRST + c * 5 + r - 0x8000,
                              [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]])


def brush_fit(words, W=64, H=64, blanks=(), shadow=3, hmax=46, maxw=60, **kw):
    """Largest common letter height for several words, each in its own W x H block of 16x16 cells, keeping the ink and
    its diagonal shadow (1..shadow px down-right) off the block's blank cells. words: list of (text, set of blank
    (col, row) cells); kw goes to brush_mask. Returns [(mask, x0, y0)] per word, each placed as near the block centre as it fits."""
    h = min(len(brush_mask(t, maxw, hmax, **kw)) for t, _ in words)     # widest word sets the common height
    while h >= 12:
        out = []
        for text, blank in words:
            m = brush_mask(text, maxw, h, **kw)
            mh, mw = len(m), len(m[0])
            if mh > H - shadow or mw > W - shadow: break
            ink = [(x, y) for y in range(mh) for x in range(mw) if m[y][x] == '#']
            cx, cy = (W - shadow - mw) // 2, (H - shadow - mh) // 2
            spots = sorted(((x0, y0) for x0 in range(0, W - shadow - mw + 1) for y0 in range(0, H - shadow - mh + 1)),
                           key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
            for x0, y0 in spots:
                if all(((x0 + x + d) // 16, (y0 + y + d) // 16) not in blank
                       for x, y in ink for d in range(shadow + 1)):
                    out.append((m, x0, y0)); break
            else:
                break
        if len(out) == len(words):
            return out
        h -= 1
    raise ValueError('brush_fit: no fit for %r' % (words,))


def stripe_block(placed, W=64, H=64, shadow=3):
    """Brush mask placed in a block: diagonal stripe fill 1..A along x+y, F shadow down-right (勝ち / 始め style)."""
    m, x0, y0 = placed
    body = [[False] * W for _ in range(H)]
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v == '#': body[y0 + y][x0 + x] = True
    can = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if body[y][x]:
                can[y][x] = 1 + (-(x + y)) % 10
            elif any(0 <= y - d and 0 <= x - d and body[y - d][x - d] for d in range(1, shadow + 1)):
                can[y][x] = 0xF
    return can


# ---- P1 versions of both boxes. The game draws the same box on whichever side is free: with player 2 playing alone
# (player 1 out of lives), the join box on player 1's side said "P2". The original OK / 途中参加 named no player.
# New tiles P1_TILES (C3/C4 padding, page 0xFB) hold P1 / PRESS / START! and P1 / PLEASE / WAIT; two new sprite-part
# records + data live in free P ROM at P1_AT. The part lookup in the object renderer (0x11AC8: lea $45008,a1, then
# adda.w d0,a1 with d0 = part*4) becomes jsr P1_STUB: for part 530 (join box, d0 = 0x848) or 531 (please wait, 0x84C)
# on an object left of screen centre (x at 6(a2) < 0xA0; player 1's box sits at x 0x30, player 2's on the right),
# a1 is pointed at the P1 records instead.
P1_TILES = 0xFBD3               # 40 tiles 0xFBD3-0xFBFA (tourneygfx's pool stops at 0xFBD3)
P1_AT = 0x25B80                 # stub, 2 records, 2 x 22 bytes of part data (0x25B80-0x25BFF, free; uistr stops below)
LOOKUP = 0x11AC8
PART_JOIN, PART_WAIT = 530, 531


def apply_p1(d, c3, c4):
    assert d[LOOKUP:LOOKUP + 6] == bytes.fromhex('43f900045008'), 'joingfx: part lookup moved'
    assert all(v == 0xFF for v in d[P1_AT:P1_AT + 0x80]), 'joingfx: P1 area not free'
    for t in range(P1_TILES, P1_TILES + 40):
        assert not any(any(r) for r in titlegfx.tile_px(c3, c4, t - 0x8000)), 'joingfx: tile %X not free' % t
    boxes = [(PART_JOIN, FIRST, [('P1',) + LINES[0][1:]] + LINES[1:], {}),
             (PART_WAIT, WAIT_FIRST, [('P1',) + WAIT_LINES[0][1:]] + WAIT_LINES[1:], dict(holes=WAIT_HOLES, cw_over={'W': 2.0}))]
    recs, datas = [], []
    for k, (part, first, lines, kw) in enumerate(boxes):
        rec = d[0x45008 + 4 * part:0x45008 + 4 * part + 4]
        ptr = int.from_bytes(rec, 'big') & 0xFFFFF
        assert d[ptr:ptr + 2] == bytes.fromhex('8521') and d[ptr + 2] == first & 0xFF, 'joingfx: part %d data moved' % part
        # the P2 box is already redrawn in place (apply / apply_wait run first): read its frame back, swap the number
        can = render(read(c3, c4, first), lines, **kw)
        t0 = P1_TILES + 20 * k
        for c in range(4):
            for r in range(5):
                pairfont.put_tile(c3, c4, t0 + c * 5 + r - 0x8000, [row[c * 16:c * 16 + 16] for row in can[r * 16:r * 16 + 16]])
        recs.append(rec[:1]); datas.append(bytes([t0 >> 8, d[ptr + 1]]) + bytes((t0 + i) & 0xFF for i in range(20)))
    stub_len = 36
    rec_at = P1_AT + stub_len
    data_at = [rec_at + 8, rec_at + 8 + 22]
    out = bytearray()
    for k, part in enumerate((PART_JOIN, PART_WAIT)):
        rec = d[0x45008 + 4 * part:0x45008 + 4 * part + 4]
        hi = (rec[0] << 24) | ((rec[1] & 0xF0) << 16)
        out += (hi | data_at[k]).to_bytes(4, 'big')
    recs_bytes = bytes(out)
    base = rec_at - 4 * PART_JOIN
    stub = bytearray()
    stub += bytes.fromhex('43f900045008')                       # lea $45008,a1
    stub += bytes.fromhex('0c40') + (4 * PART_JOIN).to_bytes(2, 'big')   # cmpi.w #$848,d0
    j1 = len(stub); stub += b'\x65\x00'                         # bcs.s done
    stub += bytes.fromhex('0c40') + (4 * PART_WAIT).to_bytes(2, 'big')   # cmpi.w #$84c,d0
    j2 = len(stub); stub += b'\x62\x00'                         # bhi.s done
    stub += bytes.fromhex('0c6a00a00006')                       # cmpi.w #$a0,6(a2)
    j3 = len(stub); stub += b'\x64\x00'                         # bcc.s done
    stub += bytes.fromhex('43f9') + base.to_bytes(4, 'big')     # lea P1 records - $848,a1
    done = len(stub); stub += bytes.fromhex('4e75')             # rts
    for j in (j1, j2, j3): stub[j + 1] = done - (j + 2)
    assert len(stub) <= stub_len
    stub += b'\xff' * (stub_len - len(stub))
    blob = bytes(stub) + recs_bytes + datas[0] + datas[1]
    assert len(blob) <= 0x80
    d[P1_AT:P1_AT + len(blob)] = blob
    d[LOOKUP:LOOKUP + 6] = bytes.fromhex('4eb9') + P1_AT.to_bytes(4, 'big')     # jsr P1_STUB
