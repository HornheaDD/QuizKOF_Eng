#!/usr/bin/env python3
"""Turn a compact translation batch into review entries for translation/questions/STRAIGHT_<subject>.txt.

Batch lines: NNNN|TAG|note|question|answer1 (correct)|answer2|answer3|answer4
  TAG: K = translated as-is, C = translated with context/adapted wording, R = Japan-specific (the localized
  edition should replace it: add an entry to translation/questions_localized.txt)
usage: qbatch.py batch.txt >> translation/questions/STRAIGHT_<subject>.txt
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
jp = {}
for l in open(os.path.join(ROOT, 'script', 'questions_jp.txt'), encoding='utf-8'):
    p = l.rstrip('\n').split(' ', 2)
    if len(p) == 3 and p[0].isdigit(): jp[int(p[0])] = p[2][2:] if p[2].startswith('Q:') else p[2]
for line in open(sys.argv[1], encoding='utf-8'):
    line = line.rstrip('\n')
    if not line.strip() or line.startswith(';'): continue
    f = line.split('|')
    if len(f) != 8: raise SystemExit('bad line (need 8 fields): ' + line)
    n, tag, note, q = int(f[0]), f[1], f[2], f[3]
    print('#%04d' % n)
    print('; JP: ' + jp[n])
    print('; ' + tag + (' - ' + note if note else ''))
    print('Q: ' + q)
    print('A: ' + ' | '.join(f[4:]))
    print()
