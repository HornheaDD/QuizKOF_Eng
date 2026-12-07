"""Title screen: one extra fix-layer text line under PUSH START.

Title text is fix-layer strings queued with `lea record,a6 ; jsr/jmp $13244` (0x13244 queues the pointer, the
vblank routine 0x13258 draws it). Record: VRAM address word (0x7000 + col*32 + row), then commands: a byte with
bit 7 = address-step byte follows, bit 6 = attribute byte follows (high byte of each fix word: palette nibble +
tile bank), low 6 bits = character count - 1, then the characters (tile = bank*0x100 + char); a 0 byte ends it.
The copyright line `(c)SNK (c)SAURUS 1995` (row 25, attribute 0x63 = palette 6, bank 3) is queued at two sites:
  0x1732  lea $179a(pc),a6 ; jsr $13244.l      (before the title/attract scene)
  0x3E32  lea $3e5c(pc),a6 ; jmp $13244.l      (title screen)
Both now go to a stub that queues the copyright and then the extra line (row 23, between PUSH START on row 21 and
the copyright). The fix font (bank 3) has upper case only, so lower-case letters are drawn into empty tiles
0x3E1+ in the same style: 7x7 body, colour = row + 1 (gradient 1-7), colour E shadow one pixel down-right.
"""
import os, sys

TEXT = 'Translation by HornHeaDD 2026'
ROW = 23
ATTR = 0x63                     # palette 6, tile bank 3 (as the copyright line)
STUB = 0x20B40                  # unread 0xFF run 0x20B24-0x20BFF (chaptergfx.py uses 0x20C00+)
STUB_END = 0x20BE0              # hudgfx.py stub at 0x20BE0
SITES = [(0x1732, '4dfa00664eb900013244', 0x4EB9),    # jsr STUB.l
         (0x3E32, '4dfa00284ef900013244', 0x4EF9)]    # jmp STUB.l
COPYRIGHT = 0x3E5C              # record; the copy at 0x179A is identical
PRINT = 0x13244
LOWER_TILE0 = 0x3E1             # empty fix tiles 0x3E0-0x3EF
SHADOW = 0xE

LOWER = {
    'a': ['.......', '.......', '.11111.', '.....11', '.111111', '11...11', '.111111'],
    'b': ['11.....', '11.....', '111111.', '11...11', '11...11', '11...11', '111111.'],
    'e': ['.......', '.......', '.11111.', '11...11', '1111111', '11.....', '.11111.'],
    'g': ['.......', '.111111', '11...11', '11...11', '.111111', '.....11', '.11111.'],
    'h': ['11.....', '11.....', '111111.', '11...11', '11...11', '11...11', '11...11'],
    'i': ['..11...', '.......', '.111...', '..11...', '..11...', '..11...', '.1111..'],
    'l': ['.111...', '..11...', '..11...', '..11...', '..11...', '..11...', '.1111..'],
    'n': ['.......', '.......', '111111.', '11...11', '11...11', '11...11', '11...11'],
    'o': ['.......', '.......', '.11111.', '11...11', '11...11', '11...11', '.11111.'],
    'r': ['.......', '.......', '11.111.', '111..11', '11.....', '11.....', '11.....'],
    's': ['.......', '.......', '.111111', '11.....', '.11111.', '.....11', '111111.'],
    't': ['..11...', '..11...', '111111.', '..11...', '..11...', '..11...', '...111.'],
    'y': ['.......', '11...11', '11...11', '11...11', '.111111', '.....11', '.11111.'],
}


def glyph_px(rows):
    px = [[0] * 8 for _ in range(8)]
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if v == '1': px[y][x] = y + 1
    for y in range(7, 0, -1):
        for x in range(7, 0, -1):
            if px[y][x] == 0 and 1 <= px[y - 1][x - 1] <= 7: px[y][x] = SHADOW
    return px


def put_fix(s1, n, px):
    for g, x0 in enumerate((4, 6, 0, 2)):
        for y in range(8):
            s1[n * 32 + g * 8 + y] = px[y][x0] | px[y][x0 + 1] << 4


def charmap():
    """character -> byte in the record (tile = 0x300 + byte)."""
    m = {}
    used = sorted({c for c in TEXT if c.islower()})
    for i, c in enumerate(used): m[c] = LOWER_TILE0 - 0x300 + i
    for c in TEXT:
        if c.isupper() or c.isdigit() or c == ' ': m[c] = ord(c)
    return m, used


def apply(d, s1):
    """d: big-endian P ROM; s1: fix ROM bytearray."""
    m, used = charmap()
    for i, c in enumerate(used):
        n = LOWER_TILE0 + i
        assert n < 0x3F0 and not any(s1[n * 32:n * 32 + 32]), 'fix tile %x not empty' % n
        put_fix(s1, n, glyph_px(LOWER[c]))
    col = (40 - len(TEXT)) // 2
    rec = (0x7000 + col * 32 + ROW).to_bytes(2, 'big') + bytes([0x40 | (len(TEXT) - 1), ATTR])
    rec += bytes(m[c] for c in TEXT) + b'\x00'
    assert d[COPYRIGHT:COPYRIGHT + 22] == d[0x179A:0x179A + 22] and d[COPYRIGHT:COPYRIGHT + 4].hex() == '71795063'
    L = lambda a: a.to_bytes(4, 'big')
    stub = (bytes.fromhex('4df9') + L(COPYRIGHT) + bytes.fromhex('4eb9') + L(PRINT)      # lea COPYRIGHT,a6 ; jsr PRINT
            + bytes.fromhex('4df9') + L(0) + bytes.fromhex('4ef9') + L(PRINT))          # lea LINE,a6 ; jmp PRINT
    line = STUB + len(stub)
    stub = stub[:14] + L(line) + stub[18:]
    blob = stub + rec
    assert STUB + len(blob) <= STUB_END and d[STUB:STUB + len(blob)] == b'\xff' * len(blob), 'title text space not free'
    d[STUB:STUB + len(blob)] = blob
    for at, orig, op in SITES:
        assert d[at:at + 10].hex() == orig, hex(at)
        d[at:at + 10] = op.to_bytes(2, 'big') + L(STUB) + bytes.fromhex('4e714e71')


if __name__ == '__main__':
    m, used = charmap()
    for c in used:
        print(c); print('\n'.join(''.join('.' if v == 0 else '%x' % v for v in r) for r in glyph_px(LOWER[c])))
