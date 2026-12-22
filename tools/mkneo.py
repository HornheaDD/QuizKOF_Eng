#!/usr/bin/env python3
"""Pack a built edition into a TerraOnion NeoBuilder .neo file (NeoSD cartridges; also loads in the MiSTer NeoGeo core).

usage: mkneo.py [--edition localized|straight] [--src DIR] [-o OUT]
Input:  build/<edition>/mame/quizkof/ (run build.py first), or --src: any folder holding the ten patched
        080-*.* files of the MAME set (e.g. after applying the release patches)
Output: Mister/quizkof_en.neo (localized) or Mister/quizkof_en_straight.neo (straight) unless -o is given.

.neo layout (checked against a NeoBuilder-made file): 4096-byte header, then P, S, M, V, C.
  header: 'NEO\\x01', then little-endian u32 sizes P S M V1 V2 C at 0x04, year 0x1C, genre 0x20, screenshot 0x24,
          NGH 0x28, name (33 bytes) 0x2C, manufacturer (17 bytes) 0x4D
  P: the p1 file as MAME stores it (no word swap)     S, M: as-is
  V: v1+v2+v3 concatenated (V2 size 0: one shared ADPCM region)
  C: c1/c2 byte-interleaved, then c3/c4 byte-interleaved
"""
import argparse, os, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {'localized': 'quizkof_en.neo', 'straight': 'quizkof_en_straight.neo'}


def interleave(a, b):
    o = bytearray(len(a) * 2); o[0::2] = a; o[1::2] = b
    return bytes(o)


def build(src, out, title):
    r = lambda n: open(os.path.join(src, n), 'rb').read()
    P, S, M = r('080-p1.p1'), r('080-s1.s1'), r('080-m1.m1')
    V = r('080-v1.v1') + r('080-v2.v2') + r('080-v3.v3')
    C = interleave(r('080-c1.c1'), r('080-c2.c2')) + interleave(r('080-c3.c3'), r('080-c4.c4'))
    h = bytearray(4096)
    h[0:4] = b'NEO\x01'
    struct.pack_into('<6I', h, 0x04, len(P), len(S), len(M), len(V), 0, len(C))
    struct.pack_into('<4I', h, 0x1C, 1995, 8, 0, 0x080)       # year, genre (8 = quiz), screenshot, NGH 080
    name = title.encode()[:32]; h[0x2C:0x2C + len(name)] = name
    h[0x4D:0x4D + 6] = b'Saurus'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'wb') as f:
        f.write(bytes(h) + P + S + M + V + C)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--edition', choices=NAMES, default='localized')
    ap.add_argument('--src', help='folder with the patched MAME files (default: the build output)')
    ap.add_argument('-o', '--out')
    a = ap.parse_args()
    src = a.src or os.path.join(ROOT, 'build', a.edition, 'mame', 'quizkof')
    if not os.path.isdir(src):
        raise SystemExit('%s not found: run tools/build.py --edition %s first' % (src, a.edition))
    out = a.out or os.path.join(ROOT, 'Mister', NAMES[a.edition])
    title = 'Quiz King of Fighters (English)' if a.edition == 'localized' else 'Quiz King of Fighters (Straight)'     # header holds 32 characters
    print('->', build(src, out, title), '(%s)' % a.edition)
