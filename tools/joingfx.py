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


def read(c3, c4):
    can = [[0] * 64 for _ in range(80)]
    for c in range(4):
        for r in range(5):
            px = titlegfx.tile_px(c3, c4, FIRST + c * 5 + r - 0x8000)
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
 'U': [([(.15,.05),(.13,.6),(.3,.95),(.6,.98),(.85,.75),(.87,.05)], 'press', 'flick')],
 'H': [([(.15,.05),(.15,1.0)], 'press', 'taper'), ([(.85,.05),(.85,1.0)], 'press', 'taper'),
       ([(.15,.5),(.5,.48),(.85,.48)], 'thin', 'stop')],
}

HOLES = {'A': [(.33,.62), (.71,.62), (.52,.14)]}   # counter carved out after the strokes
CW = {'I': .75, '1': .75, '!': .3}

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

def draw_word(dr, word, x0, y0, lw, lh, gap, base, slant=.12, seed=1):
    rnd = random.Random(seed); x = x0
    for ch in word:
        cw = lw * CW.get(ch, 1.0)
        for pts, s, e in L[ch]:
            path = catmull(pts)
            for i, (u, v) in enumerate(path):
                t = i / (len(path) - 1)
                px = x + u*cw + (1-v)*lh*slant; py = y0 + v*lh
                r = base * width(t, s, e) / 2
                # oblique nib: ellipse a bit wider than tall, plus a little jitter for a dry-brush edge
                rx, ry = r * 1.1 + rnd.uniform(-.3, .3), r * .9
                dr.ellipse((px-rx, py-ry, px+rx, py+ry), fill=255)
        if ch in HOLES:
            dr.polygon([(x + u*cw + (1-v)*lh*slant, y0 + v*lh) for u, v in HOLES[ch]], fill=0)
        x += cw + gap

def render(base, lines, S=4):
    big = Image.new('L', (64*S, 80*S), 0); dr = ImageDraw.Draw(big)
    for word, y, h, stroke, seed in lines:
        n = len(word); lw = h * (.62 if h > 20 else .54); gap = h * (.1 if h > 20 else .15)
        lwS, hS, gS = lw*S, h*S, gap*S
        wS = sum(lwS*CW.get(c, 1.0) for c in word) + (n-1)*gS + hS*.12
        draw_word(dr, word, (64*S - wS)/2, y*S, lwS, hS, gS, stroke*S, seed=seed)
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
