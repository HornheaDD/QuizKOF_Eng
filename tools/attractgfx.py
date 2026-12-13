"""Attract mode: one extra fix-layer text page at the start of the game's attract sequence.

The main loop (0x46A) calls the scene handler from the table at 0x488 by the scene index -$43EC(A5); scene 0 =
attract (0x4E8), whose sub-state -$43E8(A5) starts at 0 each time the BIOS hands the attract mode to the game
(BIOS user request $7DAE(A5) = 2). Scene 0's table slot now points at WRAP:

  sub-state != 0           -> STATE = 0, run the original handler
  request != 2 or STATE=-1 -> run the original handler
  STATE % REDRAW = 0       -> queue the page record (clears rows 2-29 and draws the text, fix print queue 0x13244)
  every frame              -> palette 15 = white text / black shadow; STATE += 1; skip the original handler
  STATE >= FRAMES          -> queue the clear record, STATE = -1, the attract sequence starts as before

Text: the game's fix font, bank 3 (upper case and digits at their ASCII codes, - = 0x36B as in LEVEL-4), attribute
0xF3 = palette 15, bank 3. Bank 3 has no . or , (0x32C-0x32E are graphics), so they are drawn into empty fix tiles
0x3EE / 0x3EF in the font's style (colour 7 at the bottom, colour E shadow); titletext.py uses 0x3E1-0x3EB.
Code + records live in the unread 0xFF run 0x3B002-0x3BFFF. STATE is a RAM word that is zero in all dumps.
STATE (0x10EE00) lies inside the game's backup RAM block (header: 0x10E000, 0xF00 bytes), which the MVS BIOS saves
and restores when it hands over to the game: a run stopped mid-page comes back with STATE = 1..479. Drawing the
page only at STATE = 0 then gave up to 8 s of black screen (seen in console mode, 2026-12-11), hence the redraw
every REDRAW frames: the text shows within about a second from any starting value. (0x10EF00+ is not free either:
it's the memory-card save buffer.)
"""
import os, sys

ORIG_HANDLER = 0x4E8
TABLE_SLOT = 0x488
PRINT = 0x13244
BASE, END = 0x3B010, 0x3C000
STATE = 0x10EE00
FRAMES = 480                     # 8 seconds
REDRAW = 64                      # the page is (re)queued whenever STATE is a multiple of this, see below
PAL = 15
ATTR = (PAL << 4) | 3            # palette 15, tile bank 3
COL0, COLS = 1, 38               # visible fix columns 1-38
ROW0, ROWS = 2, 28               # visible fix rows 2-29

TITLE = 'WARNING'
BODY = ['THIS GAME IS AUTHORIZED FOR USE ON',
        'THE NEO-GEO SYSTEM.',
        '',
        'THIS TRANSLATION IS DISTRIBUTED',
        '*FOR FREE.* ANYONE SELLING OR',
        'PAYING FOR IT WILL BE CONSIDERED A',
        'SCAMMER AND MOCKED (MERCILESSLY) ON',
        'THE NEO-GEO.COM FORUMS.',
        '',
        'JUST PLAY THE DAMN GAME.']       # '' = paragraph break
SIGN = '-HORNHEADD'
TITLE_ROW, BODY_ROW, SIGN_ROW = 3, 6, 24       # body lines every 2nd row, a break adds 1 more (row 28 = LEVEL/CREDIT)

PUNCT = {'-': 0x6B, '/': 0x6A, '.': 0xEE, ',': 0xEF, '*': 0xBD, '(': 0xBE, ')': 0xBF}   # record byte (tile 0x300 + byte)
PUNCT_GLYPHS = {0x3EE: ['........'] * 5 + ['...77e..', '...77e..', '...eee..'],
                0x3EF: ['........'] * 4 + ['...77e..', '...77e..', '...7ee..', '..7ee...']}


def _glyph(mask):
    """'#' mask (7 rows) -> font-style rows: colour = row + 1, colour E shadow right / below / diagonal"""
    m = [r.ljust(8, '.') for r in mask] + ['........']
    on = lambda x, y: 0 <= y < 8 and 0 <= x < 8 and m[y][x] == '#'
    return [''.join('%x' % (y + 1) if on(x, y) else 'e' if on(x - 1, y) or on(x, y - 1) or on(x - 1, y - 1) else '.'
                    for x in range(8)) for y in range(8)]


PUNCT_GLYPHS.update({
    0x3BD: _glyph(['', '...#', '.#.#.#', '..###', '.#.#.#', '...#', '']),                        # *
    0x3BE: _glyph(['....##', '...##', '..##', '..##', '..##', '...##', '....##']),               # (
    0x3BF: _glyph(['.##', '..##', '...##', '...##', '...##', '..##', '.##']),                     # )
})

# white text (fix font colours 1-7), black shadow (colour E)
PALETTE = [0x0000] + [0x7FFF] * 7 + [0x0000] * 6 + [0x8000, 0x0000]


def screen_rows(blank):
    """-> {fix row: 38-char string}"""
    rows = {r: ' ' * COLS for r in range(ROW0, ROW0 + ROWS)}
    if blank: return rows
    width = max(len(s) for s in BODY)
    left = (COLS - width) // 2

    def put(r, x, s):
        rows[r] = rows[r][:x] + s + rows[r][x + len(s):]
    put(TITLE_ROW, (COLS - len(TITLE)) // 2, TITLE)
    r = BODY_ROW
    for s in BODY:
        if s: put(r, left, s)
        r += 2 if s else 1
    assert r - 2 < SIGN_ROW < 28, 'warning text runs into the signature'
    put(SIGN_ROW, left + width - len(SIGN), SIGN)
    return rows


def record(rows):
    """one fix-print record: a 38-char segment per row, stepping one row down between segments"""
    ok = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ') | set(PUNCT)
    out = bytearray((0x7000 + COL0 * 32 + ROW0).to_bytes(2, 'big'))
    for i, r in enumerate(sorted(rows)):
        s = rows[r]
        assert len(s) == COLS and set(s) <= ok, s
        out += bytes([0x40 | (COLS - 1), ATTR]) if i == 0 else bytes([0x80 | (COLS - 1), 0x01])
        out += bytes(PUNCT.get(ch, ord(ch)) for ch in s)
    return bytes(out) + b'\x00'


def w(*xs):
    return b''.join((x & 0xFFFF).to_bytes(2, 'big') for x in xs)


def L(a):
    return a.to_bytes(4, 'big')


def code(page, clear, pal):
    """hand-assembled WRAP (position-dependent: absolute addresses only)"""
    c = bytearray()
    c += w(0x4A6D, 0xBC18)                          # tst.w -$43e8(a5)          sub-state
    c += w(0x6600, 0)                               # bne.w reset               (patched below)
    j_reset = len(c) - 2
    c += w(0x0C2D, 0x0002, 0x7DAE)                  # cmpi.b #2,$7dae(a5)       BIOS request = attract
    c += w(0x6600, 0)                               # bne.w orig
    j_orig1 = len(c) - 2
    c += w(0x3039) + L(STATE)                       # move.w STATE.l,d0
    c += w(0x0C40, 0xFFFF)                          # cmpi.w #-1,d0
    c += w(0x6700, 0)                               # beq.w orig
    j_orig2 = len(c) - 2
    c += w(0x3200)                                  # move.w d0,d1
    c += w(0x0241, REDRAW - 1)                      # andi.w #REDRAW-1,d1
    c += w(0x6600, 0)                               # bne.w count               (draw at 0, REDRAW, 2*REDRAW..)
    j_count = len(c) - 2
    c += w(0x4DF9) + L(page) + w(0x4EB9) + L(PRINT)  # lea page,a6 ; jsr PRINT
    l_count = len(c)
    c += w(0x41F9) + L(pal)                         # lea pal,a0
    c += w(0x43F9) + L(0x400000 + PAL * 32)         # lea palette RAM,a1
    c += w(0x720F)                                  # moveq #15,d1
    l_loop = len(c)
    c += w(0x32D8)                                  # move.w (a0)+,(a1)+
    c += w(0x51C9, (l_loop - (len(c) + 2)) & 0xFFFF)   # dbra d1,loop
    c += w(0x5240)                                  # addq.w #1,d0
    c += w(0x33C0) + L(STATE)                       # move.w d0,STATE.l
    c += w(0x0C40, FRAMES)                          # cmpi.w #FRAMES,d0
    c += w(0x6500, 0)                               # bcs.w done
    j_done = len(c) - 2
    c += w(0x4DF9) + L(clear) + w(0x4EB9) + L(PRINT)  # lea clear,a6 ; jsr PRINT
    c += w(0x33FC, 0xFFFF) + L(STATE)               # move.w #-1,STATE.l
    l_done = len(c)
    c += w(0x4E75)                                  # rts                       (original handler skipped)
    l_reset = len(c)
    c += w(0x4279) + L(STATE)                       # clr.w STATE.l
    l_orig = len(c)
    c += w(0x4EF9) + L(ORIG_HANDLER)                # jmp original handler

    def fix(at, target):
        c[at:at + 2] = ((target - at) & 0xFFFF).to_bytes(2, 'big')
    fix(j_reset, l_reset); fix(j_orig1, l_orig); fix(j_orig2, l_orig); fix(j_count, l_count); fix(j_done, l_done)
    return bytes(c)


def apply(d, s1):
    """d: big-endian P ROM; s1: fix ROM (checked: the characters used exist in bank 3)."""
    for n, rows in PUNCT_GLYPHS.items():
        assert not any(s1[n * 32:n * 32 + 32]), 'fix tile %x not empty' % n
        px = [[0 if v == '.' else int(v, 16) for v in r] for r in rows]
        for g, x0 in enumerate((4, 6, 0, 2)):
            for y in range(8):
                s1[n * 32 + g * 8 + y] = px[y][x0] | px[y][x0 + 1] << 4
    for ch in set(''.join(BODY) + TITLE + SIGN) - {' '}:
        n = 0x300 + PUNCT.get(ch, ord(ch))
        assert any(s1[n * 32:n * 32 + 32]), 'no fix glyph for %r' % ch
    assert not any(s1[0x320 * 32:0x321 * 32]), 'fix tile 0x320 (space) not blank'
    assert d[TABLE_SLOT:TABLE_SLOT + 4] == L(ORIG_HANDLER), 'scene table moved?'
    page, clear = record(screen_rows(False)), record(screen_rows(True))
    pal = w(*PALETTE)
    size = 0x80
    at_page = BASE + size
    at_clear = at_page + len(page) + (len(page) & 1)
    at_pal = at_clear + len(clear) + (len(clear) & 1)
    blob_end = at_pal + len(pal)
    c = code(at_page, at_clear, at_pal)
    assert len(c) <= size, len(c)
    assert blob_end <= END and d[BASE:blob_end] == b'\xff' * (blob_end - BASE), 'attract page space not free'
    d[BASE:BASE + len(c)] = c
    d[at_page:at_page + len(page)] = page
    d[at_clear:at_clear + len(clear)] = clear
    d[at_pal:at_pal + len(pal)] = pal
    d[TABLE_SLOT:TABLE_SLOT + 4] = L(BASE)


if __name__ == '__main__':
    for r, s in sorted(screen_rows(False).items()): print('%2d |%s|' % (r, s))
