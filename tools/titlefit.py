"""Offline: turn a reference title logo into font/title_logo.png, which titlegfx.py builds the title logo from.

usage: titlefit.py REFERENCE.png      (needs numpy; the build itself does not)

The reference is a 4:3 screen grab (any size) of the logo on black. Its logo box (LOGO_BOX, TM blanked) is scaled to
the 288x160 sprite block (18x10 cells, keeping the 320x224 screen's pixel aspect), the ENGLISH tag
(font/title_glyphs.txt) is drawn under FIGHTERS and the original ™ goes after it. Then three 15-colour palettes are
fitted (k-means), one per 16x16 cell, as the hardware needs: a cell uses palette 64, 65 or 66.
Output: an indexed PNG, index = 16 * palette + colour (0 = transparent).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
import titlegfx, build

ROOT = titlegfx.ROOT
CW, CH, NP, NC = titlegfx.CW, titlegfx.CH, 3, 15
LOGO_BOX = (15, 43, 1442, 793)            # in the 1461x1076 reference
TM_BOX = (1350, 660, 1461, 700)           # reference ™, blanked
TOP = 2                                   # canvas row of the logo's top
ENGLISH_AT = (166, 125)                   # touches the bottom of FIGHTERS' shadow (y=124)
TM_AT = (266, 128)
ENGLISH_FILL = [(255, 255, 255), (255, 255, 230), (255, 250, 170), (255, 240, 110), (255, 226, 60), (255, 205, 30),
                (255, 185, 20), (255, 165, 10), (250, 140, 0), (245, 120, 0), (240, 100, 0), (232, 80, 0), (222, 60, 0),
                (210, 45, 0), (200, 30, 0)]
OUT = os.path.join(ROOT, 'font', 'title_logo.png')


def canvas(ref_path):
    ref = Image.open(ref_path).convert('RGB')
    k = 1461 / ref.size[0]
    a = np.asarray(ref.resize((1461, round(ref.size[1] * k)), Image.LANCZOS)).copy()
    x0, y0, x1, y1 = TM_BOX; a[y0:y1, x0:x1] = 0
    x0, y0, x1, y1 = LOGO_BOX
    sx, sy = 1461 / 320, a.shape[0] / 224                  # reference px per screen px
    s = CW / ((x1 - x0) / sx)
    w, h = round((x1 - x0) / sx * s), round((y1 - y0) / sy * s)
    small = np.asarray(Image.fromarray(a[y0:y1, x0:x1]).resize((w, h), Image.LANCZOS)).astype(float)
    can = np.zeros((CH, CW, 3)); can[TOP:TOP + h, :w] = small
    assert TOP + h <= 148, 'logo runs into the PUSH START line'

    def put(x, y, c):
        if 0 <= x < CW and 0 <= y < CH: can[y, x] = c
    ex, ey = ENGLISH_AT
    ink = {(ex + x, ey + y) for y, r in enumerate(titlegfx.load_masks()['ENGLISH']) for x, v in enumerate(r) if v == '#'}
    for x, y in ink:                                       # blue drop shadow like the logo's
        for dx in range(1, 5):
            for dy in range(1, 4): put(x + dx, y + dy, (16, 40, 200))
    for x, y in ink:
        for dx, dy in ((1, 0), (1, 1), (0, 1)): put(x + dx, y + dy, (0, 0, 40))
    for x, y in ink:
        put(x, y, (200, 200, 215) if (x - 1, y) not in ink else ENGLISH_FILL[y - ey])
    # ™ from the original logo art, original colours (palette 65 in the original palette table)
    d = bytearray(build.swap16(open(os.path.join(ROOT, 'orig', '080-p1.bin'), 'rb').read()))
    c1 = open(os.path.join(ROOT, 'orig', '080-c1.bin'), 'rb').read(); c2 = open(os.path.join(ROOT, 'orig', '080-c2.bin'), 'rb').read()
    _, opx = titlegfx.orig_canvas(d, c1, c2)
    x0, y0, x1, y1 = titlegfx.TM_SRC
    for (x, y), v in opx.items():
        if x0 <= x < x1 and y0 <= y < y1 and v:
            wd = int.from_bytes(d[titlegfx.PAL_TABLE + 32 + v * 2:titlegfx.PAL_TABLE + 34 + v * 2], 'big')
            put(x - x0 + TM_AT[0], y - y0 + TM_AT[1], [c * 255 / 31 for c in titlegfx.ng_rgb5(wd)])
    return np.clip(can, 0, 255)


def fit(can, seed=1, rounds=12):
    rng = np.random.default_rng(seed)
    opaque = can.max(axis=2) >= 24
    cells = {}
    for r in range(CH // 16):
        for c in range(CW // 16):
            m = opaque[r * 16:r * 16 + 16, c * 16:c * 16 + 16]
            if m.any(): cells[(c, r)] = can[r * 16:r * 16 + 16, c * 16:c * 16 + 16][m]
    q5 = lambda P: np.clip(np.round(P * 31 / 255), 0, 31) * 255 / 31     # what the hardware can show

    def kmeans(X, k, it=25):
        C = X[rng.choice(len(X), k, replace=len(X) < k)].copy()
        for _ in range(it):
            dist = ((X[:, None] - C[None]) ** 2).sum(-1); a = dist.argmin(1)
            for j in range(k): C[j] = X[a == j].mean(0) if (a == j).any() else X[dist.min(1).argmax()]
        return q5(C)
    err = lambda X, P: ((X[:, None] - P[None]) ** 2).sum(-1).min(1).sum()

    def start(X):                                           # chrome / red-yellow / blue by dominant hue
        r, g, b = X[:, 0], X[:, 1], X[:, 2]
        return 1 if (r > b + 60).mean() > 0.08 else (2 if (b > r + 40).mean() > 0.35 else 0)
    assign = {k: start(v) for k, v in cells.items()}
    best = None
    for _ in range(rounds):
        pals = [kmeans(np.concatenate([v for k, v in cells.items() if assign[k] == p]), NC) for p in range(NP)]
        e = {k: [err(v, P) for P in pals] for k, v in cells.items()}
        total = sum(min(x) for x in e.values())
        if best is None or total < best[0]: best = (total, pals, dict(assign))
        assign = {k: int(np.argmin(x)) for k, x in e.items()}
    _, pals, assign = best
    for k, v in cells.items():                              # final: best palette per cell for these palettes
        assign[k] = int(np.argmin([err(v, P) for P in pals]))
    idx = np.zeros((CH, CW), np.uint8)
    for (c, r), p in assign.items():
        for y in range(r * 16, r * 16 + 16):
            for x in range(c * 16, c * 16 + 16):
                if opaque[y, x]: idx[y, x] = 16 * p + 1 + int(((pals[p] - can[y, x]) ** 2).sum(1).argmin())
    flat = [0, 0, 0] * 48
    for p in range(NP):
        for i, col in enumerate(pals[p]): flat[(16 * p + 1 + i) * 3:(16 * p + 2 + i) * 3] = [int(round(v)) for v in col]
    im = Image.fromarray(idx, 'P'); im.putpalette(flat)
    return im


if __name__ == '__main__':
    fit(canvas(sys.argv[1])).save(OUT)
    print('->', OUT)
