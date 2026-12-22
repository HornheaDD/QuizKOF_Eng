"""Darksoft Neo-Geo multi-cart folder (build/<edition>/darksoft/quizkof/) from the MAME files of a build.

  prom    080-p1 as is (MAME's .p1 byte order; quizkof has no p2)
  crom0   c1+c2 then c3+c4: two bytes of the odd ROM, then two bytes of the even ROM, and so on
  srom    080-s1 as is
  m1rom   080-m1 as is
  vroma0  v1 + v2 + v3
  fpga    "10" (standard bankswitching, full C ROM address: Darksoft's default for an unprotected game)

Both editions confirmed working on a real Darksoft kit (2026-12-22).

Usage: python3 tools/darksoft.py [localized|straight ...]   (default: both; from the build output)
       python3 tools/darksoft.py --src DIR --out DIR      (any folder with the ten patched 080-*.* MAME files;
                                                          writes DIR/quizkof)
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def crom_pair(a, b):
    assert len(a) == len(b)
    out = bytearray(len(a) * 2)
    for k in (0, 1):
        out[k::4] = a[k::2]
        out[2 + k::4] = b[k::2]
    return out


def make(edition=None, src=None, out=None):
    src = src or os.path.join(ROOT, 'build', edition, 'mame', 'quizkof')
    dst = os.path.join(out or os.path.join(ROOT, 'build', edition, 'darksoft'), 'quizkof')
    os.makedirs(dst, exist_ok=True)
    rd = lambda n: open(os.path.join(src, '080-%s.%s' % (n, n)), 'rb').read()
    files = {
        'prom': rd('p1'),
        'crom0': crom_pair(rd('c1'), rd('c2')) + crom_pair(rd('c3'), rd('c4')),
        'srom': rd('s1'),
        'm1rom': rd('m1'),
        'vroma0': rd('v1') + rd('v2') + rd('v3'),
        'fpga': b'10',
    }
    for n, data in files.items():
        open(os.path.join(dst, n), 'wb').write(data)
    print('-> %s' % dst)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--src' in a:
        make(src=a[a.index('--src') + 1], out=a[a.index('--out') + 1] if '--out' in a else '.')
    else:
        for ed in a or ['localized', 'straight']:
            make(ed)
