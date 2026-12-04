"""Tile index <-> character for the 16x16 sprite font (JIS X 0208 order, packed)."""
def _jis(row, col):
    try: return bytes([0xA0+row, 0xA0+col]).decode('euc_jp')
    except Exception: return None
def build():
    t = {}
    n = 0
    def add(row, cols):
        nonlocal n
        for c in cols:
            t[n] = _jis(row, c) or '?'; n += 1
    add(1, range(1, 95))            # 0x000-0x05D symbols
    add(2, range(1, 15))            # 0x05E-0x06B
    add(3, list(range(16, 26)) + list(range(33, 59)) + list(range(65, 91)))  # digits, A-Z, a-z
    add(4, range(1, 84))            # hiragana
    add(5, range(1, 87))            # katakana
    add(6, list(range(1, 25)) + list(range(33, 57)))   # greek
    add(7, list(range(1, 34)) + list(range(49, 82)))   # cyrillic
    for r in range(16, 48):
        add(r, range(1, 95 if r < 47 else 52))
    t[0x42] = '[?]'; t[0x43] = '[?]'
    for i, s in enumerate('↑↗→↘↓↙←↖'): t[0x1A4 + i] = s
    for i, s in enumerate(['I','II','III','IV','V','VI','VII','VIII','IX','X']): t[0x1AC + i] = '{%s}' % s
    return t
TILE = build()
CHAR = {}
for k, v in TILE.items(): CHAR.setdefault(v, k)
