"""Quiz question bank: pointer table at 0x98000 (P ROM, big-endian view), 12-bit packed text.
Entry long: bits 31-29 len(ans4)-1? ... see docs. Answers are stored at the end of each record."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from charset import TILE
TABLE = 0x98000
def L(d, o): return int.from_bytes(d[o:o+4], 'big')
def unpack12(b):
    out = []
    for i in range(0, len(b) - 1, 3):
        out.append((b[i] << 4) | (b[i+1] >> 4))
        if i + 2 < len(b): out.append(((b[i+1] & 15) << 8) | b[i+2])
    return out
def decode(d, idx):
    a, b = L(d, TABLE + idx*4), L(d, TABLE + idx*4 + 4)
    s, e = a & 0xfffff, b & 0xfffff
    # same as the game: count = bytes*?  game: D7=(end-start)-1 bytes loop, 2 codes per 3 bytes
    codes = unpack12(d[s:e])
    lens = [((a >> sh) & 7) + 1 for sh in (29, 26, 23, 20)]   # D1..D4
    # D4 taken first from the end, then D3, D2, D1
    ans = []
    p = len(codes)
    for ln in reversed(lens):
        ans.insert(0, codes[p-ln:p]); p -= ln
    return codes[:p], ans, lens, s, e
def text(codes): return ''.join(TILE.get(c, '<%03x>' % c) for c in codes)
def count(d):
    n = 0
    while L(d, TABLE + n*4 + 4) != 0xffffffff: n += 1
    return n
if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    n = count(d); print('# questions', n)
    for i in range(int(sys.argv[2]) if len(sys.argv) > 2 else 0, min(n, int(sys.argv[3]) if len(sys.argv) > 3 else n)):
        q, ans, lens, s, e = decode(d, i)
        print('%04d %05x Q:%s | %s' % (i, s, text(q), ' / '.join(text(a) for a in ans)))
