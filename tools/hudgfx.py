"""In-game HUD lettering.

正解率 (answer rate, top left of the quiz screen: 正解率 000%  LIFE ♥♥♥) is fix-layer art: bank-3 fix tiles
0x300-0x305 over 0x310-0x315 (48x16, palette 4), followed by the big digits (0x306+/0x316+) and %.
Redrawn as CORRECT in the style of the big digits: 2-pixel strokes on rows 2-13 coloured by row (2,2,3,3,...7,7),
colour F outline. Letters are 7 px wide including the outline and share outline columns (pitch 6).

第N問 (question banner, zooms in at the start of each question): three 32x32 sprite glyphs at x=96 / 144 / 192:
第 = tiles 0xB536/0xB537 (left column top/bottom) + 0xB538/0xB539, the number (gradient digits 0xB5xx), and
問 = 0xB53A-0xB53D (same two-column layout). Now reads "ROUND N" (user's choice, 2026-12-06): the word is drawn
across the 第 and 問 glyphs, which are moved side by side, and the whole banner is re-centred (see POS below).
Style: italic letters, fill in diagonal bands (colours 2-A), colour E outline, colour F shadow below / right of
the outline, as the original glyphs. Letters: font/hud_glyphs.txt.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TILES_TOP = [0x300 + i for i in range(6)]
TILES_BOT = [0x310 + i for i in range(6)]
TEXT = 'CORRECT'
OUTLINE = 0xF
PITCH = 6

GLYPHS = {   # 5 x 12 bodies
    'C': ['.1111', '11111'] + ['11...'] * 8 + ['11111', '.1111'],
    'O': ['.111.', '11111'] + ['11.11'] * 8 + ['11111', '.111.'],
    'R': ['1111.', '11111', '11.11', '11.11', '11.11', '11111', '1111.', '11.11', '11.11', '11.11', '11.11', '11.11'],
    'E': ['11111', '11111', '11...', '11...', '11...', '1111.', '1111.', '11...', '11...', '11...', '11111', '11111'],
    'T': ['11111', '11111'] + ['.111.'] * 10,
}


def render():
    W = 48
    body = [[0] * W for _ in range(16)]
    width = PITCH * len(TEXT) + 1
    x = (W - width) // 2 + 1
    for ch in TEXT:
        for r, row in enumerate(GLYPHS[ch]):
            for c, v in enumerate(row):
                if v == '1': body[2 + r][x + c] = 2 + r // 2
        x += PITCH
    px = [row[:] for row in body]
    for y in range(16):
        for x in range(W):
            if not body[y][x] and any(0 <= y + dy < 16 and 0 <= x + dx < W and body[y + dy][x + dx]
                                      for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                px[y][x] = OUTLINE
    return px


def put_fix(s1, n, px):
    for g, x0 in enumerate((4, 6, 0, 2)):
        for y in range(8):
            s1[n * 32 + g * 8 + y] = px[y][x0] | px[y][x0 + 1] << 4


BANNER = [(0xB536, 0xB537), (0xB538, 0xB539), (0xB53A, 0xB53B), (0xB53C, 0xB53D)]   # (top, bottom) per column
B_OUTLINE, B_SHADOW = 0xE, 0xF
WORD = 'ROUND'

# Banner placement (spawn code 0x57F4-0x58D6, each glyph object gets its x in D1 before `jsr $120C2`).
# Original: 第 0x60, one digit 0x90 / two digits 0x80 + 0xA0, 問 0xC0 (spans 96-223, centred on 160).
# New: ROUND = 第 object + 問 object side by side (word body x+1..x+61), the number's box 58 px after the word
# (digit art starts ~9 px into its box: ~6 px gap). One digit: centred on 160; two digits: the word moves 16 px
# left by a stub (question number, BCD word at -$43D0(A5), >= 10), tens/ones at word+58 / +90.
POS = [(0x57FC, 0x60, 0x76),     # 第 -> ROU (left half)   two digits: 0x66
       (0x5826, 0x90, 0xB4),     # one digit
       (0x583C, 0x80, 0xA4),     # tens (two digits; boxes 24 apart, a tens 1 another +5 via TENS_STUB)
       (0x5872, 0xA0, 0xBC),     # ones (two digits)
       (0x58BA, 0xC0, 0x96)]     # 問 -> ND (right half)   two digits: 0x86
JSR_SITES = [0x5808, 0x58C6]     # the 第 and 問 spawns: jsr $120C2.l -> jsr STUB.l
SPAWN = 0x120C2
# Arrival delays (byte +5 of each object): 第 0x15, then +0x15 per digit, 問 last. ROU and ND are one word, so
# 問 gets 第's delay: `addi.b #$15,d7 ; move.b d7,5(a0)` -> `move.b #$15,5(a0) ; nop` (d7 is scratch in this state
# handler, which loads it on entry at 0x5788).
DELAY_AT, DELAY_OLD, DELAY_NEW = 0x58DC, '0607001511470005', '117c001500054e71'
STUB = 0x20BE0                   # unread 0xFF run (titletext.py uses 0x20B40-0x20BDF)
# Tens digit: the digit art is centred in its 32-px box and the 1 is narrow, so "1x" read as "1 x". The tens
# spawn (jsr at 0x5848) goes through TENS_STUB, which moves a tens 1 five more pixels right.
TENS_JSR = 0x5848
TENS_STUB = 0x3BF00              # 0xFF run after attractgfx.py's code/data
# Slot Quiz: the machine's front panel is sprites 241-260, above the normal object list (81-240), so the gold reel
# frames cut through the banner (in the original too). In that mode only (quiz mode word -$43DA(A5) = 0x10) every
# banner object moves to the game's front object list (priority >= 0xF0, sprites 301-348). All four spawns end here.
ONES_JSR = 0x588C
FRONT_STUB = 0x3BF20


def load_word():
    rows = []; on = False
    for line in open(os.path.join(ROOT, 'font', 'hud_glyphs.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('== '): on = line[3:] == WORD; continue
        if on and line and not line.startswith(';'): rows.append(line)
    return rows


def render_word():
    """-> 64x32 canvas: diagonal-band gradient fill (colours 2-A), colour E outline, colour F shadow."""
    m = load_word()
    h, w = len(m), len(m[0])
    W = 64
    assert w <= W - 3 and h <= 29
    body = [[0] * W for _ in range(32)]
    x0, y0 = 1, 2
    for y, row in enumerate(m):
        for x, c in enumerate(row):
            if c == '#':
                X, Y = x0 + x, y0 + y
                body[Y][X] = min(0xA, 2 + abs(X // 2 + Y - 31) // 3)
    px = [r[:] for r in body]
    for y in range(32):
        for x in range(W):
            if not body[y][x] and any(0 <= y + dy < 32 and 0 <= x + dx < W and body[y + dy][x + dx]
                                      for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                px[y][x] = B_OUTLINE
    out = [r[:] for r in px]
    for y in range(32):
        for x in range(W):
            if px[y][x] == 0 and ((x > 0 and px[y][x - 1] == B_OUTLINE) or (y > 0 and px[y - 1][x] == B_OUTLINE)):
                out[y][x] = B_SHADOW
    return out


def stub():
    return bytes.fromhex('0c6d0010bc30'      # cmpi.w #$10,-$43d0(a5)   question number >= 10 (BCD)?
                         '650e'              # bcs.s done
                         '04410010'          # subi.w #$10,d1           yes: 16 px left
                         '0c6d0020bc30'      # cmpi.w #$20,-$43d0(a5)   tens digit 2+ (wider than a 1)?
                         '6502'              # bcs.s done
                         '5941'              # subq.w #4,d1             4 px more
                         '4ef9') + FRONT_STUB.to_bytes(4, 'big')   # done: jmp FRONT_STUB


def tens_stub():
    return bytes.fromhex('3f00'            # move.w d0,-(sp)
                         '302dbc30'        # move.w -$43d0(a5),d0   question number (BCD)
                         '024000f0'        # andi.w #$f0,d0
                         '0c400010'        # cmpi.w #$10,d0         tens digit 1?
                         '6602'            # bne.s +2
                         '5a41'            # addq.w #5,d1
                         '301f'            # move.w (sp)+,d0
                         '4ef9') + FRONT_STUB.to_bytes(4, 'big')   # jmp FRONT_STUB


def front_stub():
    return (bytes.fromhex('4eb9') + SPAWN.to_bytes(4, 'big')   # jsr $120C2.l   (queues the object, last in the list)
            + bytes.fromhex('0c6d0010bc26'      # cmpi.w #$10,-$43da(a5)   Slot Quiz?
                            '6620'              # bne.s done
                            '536d9a36'          # subq.w #1,-$65ca(a5)     take it back off the normal queue
                            '117c00f00001'      # move.b #$f0,1(a0)        front priority
                            '526d9ada'          # addq.w #1,-$6526(a5)     and queue it for the front list, as $12166
                            '302d9ada'          # move.w -$6526(a5),d0
                            'd040'              # add.w d0,d0
                            '2f09'              # move.l a1,-(sp)
                            '43ed9a8a'          # lea -$6576(a5),a1
                            '33900000'          # move.w (a0),(a1,d0.w)
                            '225f'              # movea.l (sp)+,a1
                            '4e75'))            # done: rts


def apply_banner(d, c3, c4):
    """d: big-endian P ROM; c3/c4: C ROM pair for tiles 0x8000-0xFFFF."""
    import pairfont
    px = render_word()
    for col, pair in enumerate(BANNER):
        for half, t in enumerate(pair):
            pairfont.put_tile(c3, c4, t - 0x8000, [r[col * 16:col * 16 + 16] for r in px[half * 16:half * 16 + 16]])
    for at, old, new in POS:
        assert d[at:at + 4] == bytes.fromhex('323c') + old.to_bytes(2, 'big'), hex(at)
        d[at + 2:at + 4] = new.to_bytes(2, 'big')
    code = stub()
    assert d[STUB:STUB + len(code)] == b'\xff' * len(code), 'banner stub space not free'
    d[STUB:STUB + len(code)] = code
    for at in JSR_SITES:
        assert d[at:at + 6] == bytes.fromhex('4eb9') + SPAWN.to_bytes(4, 'big'), hex(at)
        d[at + 2:at + 6] = STUB.to_bytes(4, 'big')
    code = tens_stub()
    assert d[TENS_STUB:TENS_STUB + len(code)] == b'\xff' * len(code), 'tens stub space not free'
    d[TENS_STUB:TENS_STUB + len(code)] = code
    assert d[TENS_JSR:TENS_JSR + 6] == bytes.fromhex('4eb9') + SPAWN.to_bytes(4, 'big')
    d[TENS_JSR + 2:TENS_JSR + 6] = TENS_STUB.to_bytes(4, 'big')
    assert d[ONES_JSR:ONES_JSR + 6] == bytes.fromhex('4eb9') + SPAWN.to_bytes(4, 'big')
    d[ONES_JSR + 2:ONES_JSR + 6] = FRONT_STUB.to_bytes(4, 'big')
    code = front_stub()
    assert d[FRONT_STUB:FRONT_STUB + len(code)] == b'\xff' * len(code), 'front stub space not free'
    d[FRONT_STUB:FRONT_STUB + len(code)] = code
    assert d[DELAY_AT:DELAY_AT + 8].hex() == DELAY_OLD
    d[DELAY_AT:DELAY_AT + 8] = bytes.fromhex(DELAY_NEW)


def apply(s1):
    px = render()
    for i in range(6):
        put_fix(s1, TILES_TOP[i], [r[i * 8:i * 8 + 8] for r in px[0:8]])
        put_fix(s1, TILES_BOT[i], [r[i * 8:i * 8 + 8] for r in px[8:16]])


# コンティニュー? (continue countdown, top of the player's portrait box): fix tiles 0x362-0x369 over 0x372-0x379
# (bank 3, palette 7, 64x16). Original style: 2-px strokes on rows 1-14 coloured by row pair (1..7), colour E
# shadow right of / below the strokes, no outline. Redrawn as CONTINUE?.
CONT_TOP = [0x362 + i for i in range(8)]
CONT_BOT = [0x372 + i for i in range(8)]
CONT_TEXT = 'CONTINUE?'
CONT_GLYPHS = {   # 14 rows
    'C': ['.1111', '11111'] + ['11...'] * 10 + ['11111', '.1111'],
    'O': ['.111.', '11111'] + ['11.11'] * 10 + ['11111', '.111.'],
    'N': ['11..11'] * 2 + ['111.11'] * 3 + ['111111'] * 4 + ['11.111'] * 3 + ['11..11'] * 2,
    'T': ['111111'] * 2 + ['..11..'] * 12,
    'I': ['11'] * 14,
    'U': ['11.11'] * 12 + ['11111', '.111.'],
    'E': ['11111'] * 2 + ['11...'] * 4 + ['1111.'] * 2 + ['11...'] * 4 + ['11111'] * 2,
    '?': ['.111.', '11111', '11.11', '...11', '...11', '..111', '.111.', '.11..', '.11..', '.11..', '.....', '.....',
          '.11..', '.11..'],
}


def render_continue():
    W = 64
    body = [[0] * W for _ in range(16)]
    width = sum(len(CONT_GLYPHS[c][0]) + 2 for c in CONT_TEXT) - 1
    assert width <= W, width
    x = (W - width) // 2
    for ch in CONT_TEXT:
        g = CONT_GLYPHS[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '1': body[1 + r][x + c] = 1 + r // 2
        x += len(g[0]) + 2
    px = [r[:] for r in body]
    for y in range(16):
        for x in range(W):
            if body[y][x]:
                for dy, dx in ((0, 1), (1, 0), (1, 1)):
                    if y + dy < 16 and x + dx < W and not body[y + dy][x + dx]: px[y + dy][x + dx] = 0xE
    return px


def apply_continue(s1):
    px = render_continue()
    for i in range(8):
        put_fix(s1, CONT_TOP[i], [r[i * 8:i * 8 + 8] for r in px[0:8]])
        put_fix(s1, CONT_BOT[i], [r[i * 8:i * 8 + 8] for r in px[8:16]])


if __name__ == '__main__':
    for r in render(): print(''.join('.' if v == 0 else '%x' % v for v in r))
    print()
    for r in render_word(): print(''.join('.' if v == 0 else '%x' % v for v in r))
    print()
    for r in render_continue(): print(''.join('.' if v == 0 else '%x' % v for v in r))
