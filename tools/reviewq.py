#!/usr/bin/env python3
"""Keep new question entries in a TO REVIEW section at the end of a question file.

usage:
  reviewq.py park FILE N [N ...]   move entries #N to the TO REVIEW section at the end of FILE
  reviewq.py park-drafts FILE      move every entry with "Status: draft" there
  reviewq.py place FILE            move everything in TO REVIEW back into number order, drop the section

The build reads entries by number, so where they sit in the file doesn't matter to it.
"""
import re, sys

HEAD = '; ==== TO REVIEW: new entries, moved into number order once approved ===='


def split(t):
    """-> (main lines, review lines, blank lines at the end of the main part)"""
    k = t.find('\n' + HEAD + '\n')
    m, r = (t[:k], t[k + len(HEAD) + 2:]) if k >= 0 else (t, '')
    if not m.endswith('\n'): m += '\n'
    lines = m[:-1].split('\n')
    trail = len(lines) - len(bare(lines))
    return bare(lines), r.strip('\n').split('\n') if r.strip() else [], trail


def entries(lines):
    """-> list of [number or None, [lines]]; each entry keeps the blank lines after it.
    None = text that isn't an entry (file header, section comments)."""
    out = []; cur = None
    for l in lines:
        m = re.match(r'#(\d+)$', l)
        if m or l.startswith('; ----') or l.startswith('; ===='):
            cur = [int(m[1]) if m else None, [l]]; out.append(cur)
        elif cur is None:
            cur = [None, [l]]; out.append(cur)
        else:
            cur[1].append(l)
    return out


def bare(b):
    b = list(b)
    while b and b[-1] == '': b.pop()
    return b


def join(main, review, trail):
    t = '\n'.join(bare(main)) + '\n' + '\n' * trail
    if review:
        t += '\n' + HEAD + '\n\n' + '\n\n'.join('\n'.join(b) for b in review) + '\n'
    return t


def park(path, want):
    t = open(path, encoding='utf-8', newline='').read()
    main, rev, trail = split(t)
    es = entries(main); rv = [bare(b) for n, b in entries(rev) if n is not None]
    found = {n for n, b in es if n in want}
    if found != set(want):
        raise SystemExit('not found in %s: %s' % (path, sorted(set(want) - found)))
    rv += [bare(b) for n, b in es if n in want]
    rv.sort(key=lambda b: int(b[0][1:]))
    main = []                            # a removed entry's extra blank lines stay behind
    for n, b in es:
        if n in want:
            extra = len(b) - len(bare(b)) - 1
            if extra > 0: main += [''] * extra
        else:
            main += b
    open(path, 'w', encoding='utf-8', newline='').write(join(main, rv, trail))
    print('%s: %d entries in TO REVIEW' % (path, len(rv)))


def tier_starts():
    """first question number of every genre/tier block (an entry there goes after its section header)"""
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build
    d = bytearray(build.swap16(open(os.path.join(build.ORIG, '080-p1.bin'), 'rb').read()))
    return {idx[0] for idx in build.genre_tiers(d).values() if idx}


def place(path):
    t = open(path, encoding='utf-8', newline='').read()
    main, rev, trail = split(t)
    starts = tier_starts()
    rv = sorted([(n, bare(b)) for n, b in entries(rev) if n is not None])
    es = entries(main)
    if es: es[-1][1].append('')
    for n, b in rv:
        idx = [i for i, (k, _) in enumerate(es) if k is not None and k < n]
        if not idx: raise SystemExit('no entry before #%d in %s' % (n, path))
        best = max(idx, key=lambda i: es[i][0])
        nxt = next((i for i in range(best + 1, len(es)) if es[i][0] is not None), len(es))
        if any(es[i][0] is None for i in range(best + 1, nxt)) and any(es[best][0] < s <= n for s in starts):
            es.insert(nxt, [n, b + ['']])         # first entries of a tier go after its section header
            continue
        pred = es[best][1]; gap = len(pred) - len(bare(pred))
        es[best][1] = bare(pred) + ['']          # the predecessor's extra blank lines move after the new entry
        es.insert(best + 1, [n, b + [''] * max(gap, 1)])
    out = join([l for n, b in es for l in b], [], trail)
    open(path, 'w', encoding='utf-8', newline='').write(out)
    print('%s: %d entries placed' % (path, len(rv)))


if __name__ == '__main__':
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == 'park':
        park(path, {int(x) for x in sys.argv[3:]})
    elif cmd == 'park-drafts':
        t = open(path, encoding='utf-8').read()
        park(path, {n for n, b in entries(t.split('\n')) if n is not None and 'Status: draft' in b})
    elif cmd == 'place':
        place(path)
    else:
        raise SystemExit(__doc__)
