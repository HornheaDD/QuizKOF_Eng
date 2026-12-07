"""MVS soft dip menu (BIOS settings screen): English names for the game's settings.

The header pointers at 0x116 / 0x11A / 0x11E (Japan / USA / Europe tables) all point to one table at 0x202:
16-byte game name, 2 time words + 2 count bytes (unused, FF), 10 option bytes (high nibble default choice, low
nibble number of choices), then 12-byte strings: each option's name followed by its choices. The strings are in
the BIOS fix font (ASCII-compatible for upper case, digits and punctuation). The game reads the chosen values at
0x10FD8A-0x10FD93 ($7D8A(A5)...); for the OFF/ON options choice 0 is OFF.

Option 8 (▼つぎのデータ, one blank choice) is the BIOS's page break. The bonus-score choices keep their original
bytes: the 0x5F 0x60 pair is a BIOS glyph for "000" that lets 150000 etc. fit in 12 characters.
"""
TABLE = 0x202
OPTIONS = '03123812121212011304'   # unchanged; checked so a moved/changed table fails loudly
OFF_ON = ['OFF', 'ON']
NAME = 'QUIZ K.O.F.'
STRINGS = [
    ('LIFE\x16\x17\x18\x19', 'LIVES', ['3', '4', '5']),
    ('\xc9\xed\xd2\xef\xd5\xf4\xf9', 'CONTINUE', OFF_ON),
    ('\x00\x01\x02\x03\x04\x05', 'DIFFICULTY', [str(i) for i in range(1, 9)]),
    ('\xd2\xf7\xe2 \xca\xc2\xed\xd3\xf7', 'DEMO SOUND', OFF_ON),
    ('LEVEL \x9a\xb5\x82\x8b\xb7', 'SHOW LEVEL', OFF_ON),
    ('\xc7\xe9\xcb\xf7\xf6\xd3 \x9a\xb5\x82\x8b\xb7', 'SHOW CREDITS', OFF_ON),
    ('\x7c\x7d\x7e\x7f\xbc\xbd\xbe\xbf\xfc\xfd', 'HOW TO PLAY', OFF_ON),
    ('\x13\x91\x86\xb7\x98\xd2\xf7\xf9\xcf', '\x13NEXT PAGE', ['']),
    ('\xdd\xf7\xf9\xd4\xcc\x16\x17\x18\x19', 'BONUS LIFE', ['EVERY', 'SECOND', 'OFF']),
    ('\xdd\xf7\xf9\xd4\xcc \xe9\xf9\xd3', 'BONUS SCORE', None),      # choices kept
]


def pad(s):
    b = s.encode('latin-1')
    assert len(b) <= 12, s
    return b + b' ' * (12 - len(b))


def apply(d):
    for off in (0x116, 0x11A, 0x11E):
        assert int.from_bytes(d[off:off + 4], 'big') == TABLE
    assert d[TABLE + 16:TABLE + 32].hex() == 'ffffffffffff' + OPTIONS, 'soft dip header changed'
    d[TABLE:TABLE + 16] = NAME.encode('ascii').ljust(16)
    p = TABLE + 32
    for i, (old, name, choices) in enumerate(STRINGS):
        n = int(OPTIONS[i * 2 + 1], 16)
        assert d[p:p + 12] == pad(old), 'soft dip string %d changed' % i
        d[p:p + 12] = pad(name)
        p += 12
        if choices is not None:
            assert len(choices) == n
            for c in choices:
                d[p:p + 12] = pad(c)
                p += 12
        else:
            p += 12 * n
    assert d[p:p + 10] == b'\xff' * 10, 'soft dip table end not where expected'
