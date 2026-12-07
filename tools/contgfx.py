"""Continue screen, fighter select (after pressing START to continue): sprite lettering in C3/C4.

レバー左右で / 選んで下さい ("choose with the stick, left/right"): 64x48 block, 4 columns x 3 tiles
(0x83D9-0x83DB, 0x83DD-0x83DF, 0x83E0-0x83E2, 0x83E3-0x83E5; the bar frame at 0x57EBC places them).
Two lines; per line one outline row, 14 fill rows coloured E..1 top to bottom, colour F outline.
Redrawn as USE STICK / TO CHOOSE.

Fighter name in the arrow bar: 4 sprites x 1 tile (64x16). Name frames at 0x57DD2: `83 2D` + 4 tile low bytes per
fighter: Haohmaru 2A-2D, Nakoruru 2E-31, Robert 32-35, Mai 26 36 37 26 (0x8326 = shared blank), Terry 38-3B,
Ryo 3C-3F. Style: row 0 outline, fill rows 1-13 coloured D..1, colour E outline, colour F shadow right of / below
the outline. Redrawn with the English names.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pairfont

G13 = {
    'A': ['.111.', '11111'] + ['11.11'] * 4 + ['11111'] * 2 + ['11.11'] * 5,
    'B': ['1111.', '11111'] + ['11.11'] * 3 + ['1111.'] * 2 + ['11.11'] * 4 + ['11111', '1111.'],
    'C': ['.1111', '11111'] + ['11...'] * 9 + ['11111', '.1111'],
    'E': ['11111'] * 2 + ['11...'] * 3 + ['1111.'] * 2 + ['11...'] * 4 + ['11111'] * 2,
    'H': ['11.11'] * 5 + ['11111'] * 2 + ['11.11'] * 6,
    'I': ['11'] * 13,
    'K': ['11.11'] * 4 + ['1111.', '111..', '111..', '1111.'] + ['11.11'] * 5,
    'M': ['11...11', '111.111', '1111111', '11.1.11', '11.1.11'] + ['11...11'] * 8,
    'N': ['11..11', '111.11', '111.11', '111111', '111111', '11.111', '11.111'] + ['11..11'] * 6,
    'O': ['.111.', '11111'] + ['11.11'] * 9 + ['11111', '.111.'],
    'R': ['1111.', '11111'] + ['11.11'] * 3 + ['11111', '1111.'] + ['11.11'] * 6,
    'S': ['.1111', '11111', '11...', '11...', '111..', '.111.', '..111', '...11', '...11', '...11', '...11',
          '11111', '1111.'],
    'T': ['111111'] * 2 + ['..11..'] * 11,
    'U': ['11.11'] * 11 + ['11111', '.111.'],
    'Y': ['11..11'] * 4 + ['111111', '.1111.'] + ['..11..'] * 7,
}
SPACE = 3


def glyph(ch, rows):
    g = G13[ch]
    if rows == 14: g = g[:6] + [g[6]] + g[6:]      # stretch the middle
    return g


def text_width(text):
    return sum(SPACE if c == ' ' else len(G13[c][0]) + 2 for c in text) - 2


def draw(body, text, x, y0, rows, colour):
    for ch in text:
        if ch == ' ': x += SPACE; continue
        g = glyph(ch, rows)
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[y0 + r][x + c] = colour(r)
        x += len(g[0]) + 2


def outline(body, W, H, col):
    px = [r[:] for r in body]
    for y in range(H):
        for x in range(W):
            if not body[y][x] and any(0 <= y + dy < H and 0 <= x + dx < W and body[y + dy][x + dx]
                                      for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                px[y][x] = col
    return px


INSTR = ['USE STICK', 'TO CHOOSE']
INSTR_COLS = [(0x83D9, 0x83DA, 0x83DB), (0x83DD, 0x83DE, 0x83DF), (0x83E0, 0x83E1, 0x83E2), (0x83E3, 0x83E4, 0x83E5)]


def render_instr():
    W, H = 64, 48
    body = [[0] * W for _ in range(H)]
    for i, line in enumerate(INSTR):
        w = text_width(line)
        assert w <= W - 2, line
        draw(body, line, (W - w) // 2, 9 + i * 16, 14, lambda r: 0xE - r)
    return outline(body, W, H, 0xF)


NAMES = [('HAOHMARU', [0x832A, 0x832B, 0x832C, 0x832D]), ('NAKORURU', [0x832E, 0x832F, 0x8330, 0x8331]),
         ('ROBERT', [0x8332, 0x8333, 0x8334, 0x8335]), ('MAI', [0x8336, 0x8337]),
         ('TERRY', [0x8338, 0x8339, 0x833A, 0x833B]), ('RYO', [0x833C, 0x833D, 0x833E, 0x833F])]
NAME_FRAMES = 0x57DD1
NAME_FRAMES_OLD = 'ff832d2a2b2c2d832d2e2f3031832d32333435832d26363726832d38393a3b832d3c3d3e3f'


def render_name(name, W):
    H = 16
    body = [[0] * W for _ in range(H)]
    w = text_width(name)
    assert w <= W - 3, name
    draw(body, name, (W - w) // 2, 1, 13, lambda r: 0xD - r)
    px = outline(body, W, H, 0xE)
    out = [r[:] for r in px]
    for y in range(H):
        for x in range(W):
            if px[y][x] == 0 and ((x > 0 and px[y][x - 1] == 0xE) or (y > 0 and px[y - 1][x] == 0xE)):
                out[y][x] = 0xF
    return out


def apply(c3, c4):
    """c3/c4: C ROM pair for tiles 0x8000-0xFFFF."""
    px = render_instr()
    for c, col in enumerate(INSTR_COLS):
        for r, t in enumerate(col):
            pairfont.put_tile(c3, c4, t - 0x8000, [row[c * 16:c * 16 + 16] for row in px[r * 16:r * 16 + 16]])
    for name, tiles in NAMES:
        px = render_name(name, 16 * len(tiles))
        for i, t in enumerate(tiles):
            pairfont.put_tile(c3, c4, t - 0x8000, [row[i * 16:i * 16 + 16] for row in px])


def check(d):
    assert d[NAME_FRAMES:NAME_FRAMES + len(NAME_FRAMES_OLD) // 2].hex() == NAME_FRAMES_OLD, 'name frames moved'


if __name__ == '__main__':
    for r in render_instr(): print(''.join('.' if v == 0 else '%x' % v for v in r))
    for name, tiles in NAMES:
        print()
        for r in render_name(name, 16 * len(tiles)): print(''.join('.' if v == 0 else '%x' % v for v in r))
