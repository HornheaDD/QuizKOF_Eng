#!/usr/bin/env python3
"""Make the release patches: one xdelta3 patch per changed ROM file of the MAME quizkof set, for each edition.

usage: mkpatch.py [localized|straight ...]   (default: both; run tools/build.py for each edition first)
Output: release/<edition>/080-XX.XX.xdelta (p1, s1, m1, c1-c4; v1-v3 are unchanged) + checksums.txt
Each patch is applied back to the original and compared with the build before it is kept.
"""
import hashlib, os, subprocess, sys, tempfile, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'orig')
OUT = os.path.join(ROOT, 'release')
FILES = ['p1', 's1', 'm1', 'c1', 'c2', 'c3', 'c4', 'v1', 'v2', 'v3']
# MAME's quizkof set: the patches only apply to these exact files
ORIG_CRC = {'p1': 0x4440315e, 's1': 0xd7b86102, 'm1': 0xf5f44172, 'c1': 0xea1d764a, 'c2': 0xd331d4a4,
            'c3': 0xb4851bfe, 'c4': 0xca6f5460, 'v1': 0x0be18f60, 'v2': 0x4abde3ff, 'v3': 0xf02844e2}


def crc(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def make(edition):
    src = os.path.join(ROOT, 'build', edition, 'mame', 'quizkof')
    dst = os.path.join(OUT, edition)
    os.makedirs(dst, exist_ok=True)
    lines = ['Quiz King of Fighters English (%s edition): CRC32 / SHA1 of the patched files' % edition, '']
    for n in FILES:
        name = '080-%s.%s' % (n, n)
        o_path = os.path.join(ORIG, '080-%s.bin' % n)
        o = open(o_path, 'rb').read()
        assert crc(o) == ORIG_CRC[n], '%s: orig/ does not match the MAME quizkof set' % name
        new = open(os.path.join(src, name), 'rb').read()
        lines.append('%-10s %08x  %s%s' % (name, crc(new), hashlib.sha1(new).hexdigest(),
                                           '' if new != o else '  (unchanged, no patch)'))
        if new == o:
            continue
        patch = os.path.join(dst, name + '.xdelta')
        subprocess.run(['xdelta3', '-f', '-e', '-9', '-S', 'none', '-s', o_path, os.path.join(src, name), patch], check=True)
        with tempfile.NamedTemporaryFile() as t:                       # apply it back: must give the build exactly
            subprocess.run(['xdelta3', '-f', '-d', '-s', o_path, patch, t.name], check=True)
            assert open(t.name, 'rb').read() == new, name
    open(os.path.join(dst, 'checksums.txt'), 'w').write('\n'.join(lines) + '\n')
    print('-> %s' % dst)


if __name__ == '__main__':
    for ed in sys.argv[1:] or ['localized', 'straight']:
        make(ed)
