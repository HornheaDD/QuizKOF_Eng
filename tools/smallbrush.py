"""Brush lettering for small labels (13-pixel rows): the joingfx.py stroke glyphs with a thin nib, drawn at 8x and
reduced. joingfx.brush_mask never goes below a 2.4-px stroke, which merges letters at this size.

Used by profilegfx.py (profile-screen labels) and attackgfx.py (fight-screen attack bars).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import joingfx

# glyphs that are missing from joingfx.L, or too busy at this size (M, L)
GLYPHS = {
    'X': [([(.06, .05), (.5, .5), (.95, .97)], 'press', 'taper'), ([(.92, .04), (.5, .5), (.06, .97)], 'press', 'taper')],
    'J': [([(.4, .05), (.7, .05), (.95, .06)], 'thin', 'taper'),
          ([(.72, .06), (.72, .6), (.6, .92), (.35, .98), (.12, .82)], 'press', 'taper')],
    'M': [([(.12, .08), (.1, .5), (.08, 1.0)], 'press', 'stop'), ([(.13, .07), (.5, .6)], 'thin', 'stop'),
          ([(.5, .6), (.87, .07)], 'thin', 'stop'), ([(.88, .07), (.9, .5), (.92, 1.0)], 'press', 'stop')],
    'L': [([(.2, .04), (.19, .5), (.18, .93)], 'thin', 'stop'), ([(.18, .93), (.55, .93), (.94, .92)], 'thin', 'taper')],
}
WIDTHS = {'I': .35, ' ': .5}


def mask(text, maxw, h=13, stroke=1.7, aspect=.62, gap=1.6, slant=.12, seed=1, S=8, thresh=100, widths=None):
    """Rows of '#'/'.', cropped to the ink, at most maxw x h. Narrows the letters (then the gaps) until it fits."""
    cw = {**WIDTHS, **(widths or {})}
    lh = h - stroke                     # the nib reaches past the nominal letter height
    while True:
        lw, pad = h * aspect, 4
        w = sum(lw * {**joingfx.CW, **cw}.get(c, 1.0) for c in text) + gap * (len(text) - 1) + h * slant
        big = Image.new('L', (int(w + 2 * pad) * S, int(h + 2 * pad) * S), 0)
        joingfx.draw_word(ImageDraw.Draw(big), text, pad * S, pad * S, lw * S, lh * S, gap * S, stroke * S,
                          slant=slant, seed=seed, cw_over=cw, glyphs=GLYPHS)
        sm = big.resize((big.width // S, big.height // S), Image.BOX)
        ink = [[sm.getpixel((x, y)) >= thresh for x in range(sm.width)] for y in range(sm.height)]
        ys = [y for y in range(len(ink)) if any(ink[y])]
        xs = [x for x in range(sm.width) if any(ink[y][x] for y in ys)]
        if ys[-1] - ys[0] + 1 > h:
            lh -= .25; assert lh > 6, text
        elif xs[-1] - xs[0] + 1 <= maxw:
            return [''.join('#' if ink[y][x] else '.' for x in range(xs[0], xs[-1] + 1)) for y in range(ys[0], ys[-1] + 1)]
        else:
            aspect -= .02; gap = max(1.0, gap - .05)
            assert aspect > .35, 'does not fit: %r in %d px' % (text, maxw)


def paint(bg, m, ox, oy, fill, shadow):
    """Copy of bg with mask m at (ox, oy): ink coloured fill[row - oy0] (fill is indexed by y - 1, the first letter
    row), shadow colour to the right of / below / diagonally below-right of the ink."""
    H, W = len(bg), len(bg[0])
    body = [[False] * W for _ in range(H)]
    for y, row in enumerate(m):
        for x, c in enumerate(row):
            if c == '#': body[oy + y][ox + x] = True
    px = [r[:] for r in bg]
    for y in range(H):
        for x in range(W):
            if body[y][x]: px[y][x] = fill[min(max(y - 1, 0), len(fill) - 1)]
            elif (x and body[y][x - 1]) or (y and body[y - 1][x]) or (x and y and body[y - 1][x - 1]): px[y][x] = shadow
    return px
