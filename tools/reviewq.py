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
    """-> (main lines, review lines): the file split at the TO REVIEW header."""
    lines = t.rstrip('\n').split('\n')
    if HEAD in lines:
        i = lines.index(HEAD)
        return lines[:i], lines[i + 1:]
    return lines, []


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


def join(main, review):
    t = '\n'.join(main).rstrip('\n') + '\n'
    if review:
        t += '\n' + HEAD + '\n\n' + '\n\n'.join('\n'.join(b) for b in review) + '\n'
    return t


def park(path, want):
    t = open(path, encoding='utf-8', newline='').read()
    main, rev = split(t)
    es = entries(main); rv = [bare(b) for n, b in entries(rev) if n is not None]
    found = {n for n, b in es if n in want}
    if found != set(want):
        raise SystemExit('not found in %s: %s' % (path, sorted(set(want) - found)))
    rv += [bare(b) for n, b in es if n in want]
    rv.sort(key=lambda b: int(b[0][1:]))
    main = [l for n, b in es if n not in want for l in b]
    open(path, 'w', encoding='utf-8', newline='').write(join(main, rv))
    print('%s: %d entries in TO REVIEW' % (path, len(rv)))


def place(path):
    t = open(path, encoding='utf-8', newline='').read()
    main, rev = split(t)
    rv = sorted([(n, bare(b)) for n, b in entries(rev) if n is not None])
    es = entries(main)
    if es and es[-1][1][-1] != '': es[-1][1].append('')
    for n, b in rv:
        idx = [i for i, (k, _) in enumerate(es) if k is not None and k < n]
        if not idx: raise SystemExit('no entry before #%d in %s' % (n, path))
        best = max(idx, key=lambda i: es[i][0])
        pred = es[best][1]; trail = len(pred) - len(bare(pred))
        es[best][1] = bare(pred) + ['']          # the predecessor's extra blank lines move after the new entry
        es.insert(best + 1, [n, b + [''] * max(trail, 1)])
    out = '\n'.join(l for n, b in es for l in b).rstrip('\n') + '\n'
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
