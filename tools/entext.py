"""English text -> 12-bit tile codes using 'pair tiles' (two 8px characters per 16px font tile).

Markup in translation files:
  \\n       new line            {page}  new page (dialogue, the game's ＃)
  {num}    one runtime digit (the game's ＊), paired like a letter (see numfix.py)
  {blank}  the game's two-tile [?] box (fill-in-the-blank questions)
  {jp:X}   original full-width character X (one whole tile)
  ↑↗→↘↓↙←↖ the game's coloured command arrows (one whole tile each, as in the move-command texts)
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from charset import CHAR

CMD_ARROWS = {a: 0x1A4 + i for i, a in enumerate('↑↗→↘↓↙←↖')}   # 0x1A4-0x1AB (replaced Cyrillic)
LINE_TILES = 16          # 16 tiles = 32 characters per line
NUM = '\x01'             # {num} inside the character stream
NUM_MARK = None          # (digit digit, space digit, digit space, digit '.') marker codes, set by numfix.reserve
TOKEN = re.compile(r'\{page\}|\{num\}|\{blank\}|\{jp:(.)\}|\\n|.', re.S)


class PairAlloc:
    """Assigns a font code to each distinct character pair."""
    def __init__(self, free_codes):
        self.free = list(free_codes)
        self.map = {'  ': 0}            # blank tile is code 0
    def code(self, pair):
        if pair not in self.map:
            if not self.free:
                raise SystemExit('out of free tiles for pair %r' % pair)
            self.map[pair] = self.free.pop(0)
        return self.map[pair]


def tokens(s):
    for m in TOKEN.finditer(s):
        t = m.group(0)
        if t == '\\n': yield ('nl', None)
        elif t == '{page}': yield ('tile', CHAR['＃'])
        elif t == '{num}': yield ('ch', NUM)
        elif t == '{blank}': yield ('tile', 0x42); yield ('tile', 0x43)   # the game's [?] box
        elif m.group(1): yield ('tile', CHAR[m.group(1)])
        elif t in CMD_ARROWS: yield ('tile', CMD_ARROWS[t])
        else: yield ('ch', t)


def wrap(s, width=LINE_TILES * 2):
    """Word-wrap plain text (no explicit \\n inside a paragraph) to `width` characters."""
    out = []
    for para in s.split('\\n'):
        line = ''
        for w in para.split(' '):
            cand = (line + ' ' + w) if line else w
            if visible_len(cand) <= width: line = cand
            else:
                out.append(line); line = w
        out.append(line)
    return '\\n'.join(out)


def visible_len(s):
    n = 0
    for kind, v in tokens(s):
        if kind == 'ch': n += 1
        elif kind == 'tile': n += 2 + (n & 1)
    return n


def encode_lines(s, alloc, pad_lines=True, strip=True):
    """Returns list of lines, each a list of codes (<= LINE_TILES)."""
    lines = []; cur = []; half = None
    def flush_half():
        nonlocal half
        if half == NUM: cur.append(NUM_MARK[2])
        elif half is not None: cur.append(alloc.code(half + ' '))
        half = None
    for kind, v in tokens(s):
        if kind == 'nl':
            flush_half(); lines.append(cur); cur = []
        elif kind == 'tile':
            flush_half(); cur.append(v)
            if v == CHAR['＃']:          # page break starts a fresh page
                lines.append(cur); cur = []
        else:
            if half is None: half = v
            elif NUM not in (half, v): cur.append(alloc.code(half + v)); half = None
            else:                               # a pair holding a runtime digit: marker code (numfix.py)
                k = {(NUM, NUM): 0, (' ', NUM): 1, (NUM, ' '): 2, (NUM, '.'): 3}.get((half, v))
                if k is not None: cur.append(NUM_MARK[k]); half = None
                elif v == NUM: cur.append(alloc.code(half + ' ')); half = NUM   # other char + digit: pad the char
                else: cur.append(NUM_MARK[2]); half = v                         # digit + other char: pad the digit
    flush_half(); lines.append(cur)
    for l in lines:
        if len([c for c in l if c != CHAR['＃']]) > LINE_TILES: raise ValueError('line too long (%d tiles): %r' % (len(l), s))
    if not strip: return lines
    # strip trailing blanks
    return [l[:max([i + 1 for i, c in enumerate(l) if c] or [0])] for l in lines]


def join_lines(lines):
    """Pad every line except the last (and lines ending with a page break) to LINE_TILES."""
    out = []
    for i, l in enumerate(lines):
        out += l
        if i < len(lines) - 1 and not (l and l[-1] == CHAR['＃']):
            out += [0] * (LINE_TILES - len(l))
    return out
