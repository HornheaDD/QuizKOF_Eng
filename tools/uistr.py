"""UI strings stored as 16-bit tile codes inside the program (not in the text banks).

Kinds:
  inline  N tiles written in place, padded with blank tiles
  chapter chapter card subtitle: up to CHAPTER_MAX tiles, kept in CHAPTER for chaptergfx.py, which puts them in the
          card's own data block (the old in-place slots, N tiles, get the first N and are no longer read)
  lstr    length-prefixed string (word = count-1, then codes) written in place, max N tiles
  reloc   length-prefixed string moved to free space; the long at `ptr` is repointed
  strided N tiles at addr, addr+stride, ... (interleaved rows of a table), padded with 0xFFF
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import entext

FREE_START, FREE_END = 0x21000, 0x25C00      # 0xFF-filled, verified unread during play (0x25C00+: jinglevol.py, 0x25F00+: codepatch.py)

SPEC = {
    # chapter title cards (「...」 drawn after the 第N章 graphic)
    'chapter1': ('chapter', 0x4D4E, 13),   # 13, not 14: 0x4D68 is code (card fade-in)
    'chapter2': ('chapter', 0x91B0, 7),
    'chapter3': ('chapter', 0xBEF4, 8),
    'chapter4': ('chapter', 0xC1CE, 7),
    # "How to play" controls screen after Start: 10 sprite columns x 3 lines, table at 0x202A2 (draw loop 0x2025A)
    'howto1': ('strided', 0x202A2, 10, 6),   # next to the lever:  スゴロク移動・諸設定
    'howto2': ('strided', 0x202A4, 10, 6),   # next to A-D bracket: 解答決定と
    'howto3': ('strided', 0x202A6, 10, 6),   #                      諸選択の決定時に使用
    # "<name> got <amount> gold!" (built at 0x6080); name table at 0x615C (indexed from 1: the 68k reads 0x6158 + char*4)
    'gold.Haohmaru': ('reloc', 0x615C),
    'gold.Ryo':      ('reloc', 0x6160),
    'gold.Terry':    ('reloc', 0x6164),
    'gold.Mai':      ('reloc', 0x6168),
    'gold.Robert':   ('reloc', 0x616C),
    'gold.Nakoruru': ('reloc', 0x6170),
    'gold.single':   ('reloc', 0x6174),   # は
    'gold.team':     ('reloc', 0x6178),   # たちは
    'gold.suffix':   ('lstr', 0x621E, 9), # ゴールド獲得した。
    # boss names クラウザー / ギース / 天草四郎: length-prefixed strings at 0xBD48+, pointers at 0xBD3C. No reader found
    # (not read in boss fights, story or slot play); translated anyway, since their Japanese codes become pair tiles
    'boss.Krauser':  ('reloc', 0xBD3C),
    'boss.Geese':    ('reloc', 0xBD40),
    'boss.Amakusa':  ('reloc', 0xBD44),
}
CHAPTER_MAX = 18        # 288 px of the 320 px screen
CHAPTER = {}            # key -> subtitle tile codes (filled by apply)


def apply(d, entries, alloc):
    """d: bytearray (big-endian P ROM). entries: {key: text}. Returns list of errors."""
    errors = []; free = FREE_START
    for key, text in entries.items():
        if key not in SPEC: errors.append('ui: unknown key %s' % key); continue
        kind = SPEC[key][0]
        try:
            lines = entext.encode_lines(text, alloc, strip=(kind in ('inline', 'strided', 'chapter')))
            if len(lines) != 1: raise ValueError('must be one line')
            codes = lines[0]
        except ValueError as e:
            errors.append('ui %s: %s' % (key, e)); continue
        if kind == 'chapter':
            if len(codes) > CHAPTER_MAX: errors.append('ui %s: %d tiles, max %d' % (key, len(codes), CHAPTER_MAX)); continue
            CHAPTER[key] = codes
            n = SPEC[key][2]
            old = (codes + [0] * n)[:n]
            for i, c in enumerate(old): d[SPEC[key][1] + 2*i:SPEC[key][1] + 2*i + 2] = c.to_bytes(2, 'big')
        elif kind == 'inline':
            n = SPEC[key][2]
            if len(codes) > n: errors.append('ui %s: %d tiles, max %d' % (key, len(codes), n)); continue
            codes = codes + [0] * (n - len(codes))
            for i, c in enumerate(codes): d[SPEC[key][1] + 2*i:SPEC[key][1] + 2*i + 2] = c.to_bytes(2, 'big')
        elif kind == 'strided':
            _, a, n, stride = SPEC[key]
            if len(codes) > n: errors.append('ui %s: %d tiles, max %d' % (key, len(codes), n)); continue
            codes = codes + [0xFFF] * (n - len(codes))
            for i, c in enumerate(codes): d[a + stride*i:a + stride*i + 2] = c.to_bytes(2, 'big')
        elif kind == 'lstr':
            n = SPEC[key][2]
            if len(codes) > n: errors.append('ui %s: %d tiles, max %d' % (key, len(codes), n)); continue
            a = SPEC[key][1]
            blob = (len(codes) - 1).to_bytes(2, 'big') + b''.join(c.to_bytes(2, 'big') for c in codes)
            d[a:a + len(blob)] = blob
        elif kind == 'reloc':
            flag = None
            if key in GOLD_NAMES:
                # a name with an even letter count followed by a space ends in a half-empty pair tile, which shows
                # as a double space before "got": write such names bare, flagged so goldfix picks " got " instead
                name = text.rstrip(' ')
                flag = 8 if len(name) % 2 == 0 else 0
                codes = entext.encode_lines(name if flag else name + ' ', alloc, strip=False)[0]
            blob = (len(codes) - 1).to_bytes(2, 'big') + b''.join(c.to_bytes(2, 'big') for c in codes)
            if flag is not None: blob += flag.to_bytes(2, 'big')
            if free + len(blob) > FREE_END: errors.append('ui: free space full'); continue
            d[free:free + len(blob)] = blob
            d[SPEC[key][1]:SPEC[key][1] + 4] = free.to_bytes(4, 'big')
            free += len(blob)
    if all(k in entries for k in ('gold.single', 'gold.team')):
        free = goldfix(d, entries, alloc, free, errors)
    return errors


GOLD_NAMES = ('gold.Haohmaru', 'gold.Ryo', 'gold.Terry', 'gold.Mai', 'gold.Robert', 'gold.Nakoruru')
GOLD_STUB = 0x6232      # the original Japanese name strings (0x6232-0x626D), unused once relocated
GOLD_CALL = 0x60F8      # movea.l $6174(pc,d1.w),a1 : picks は / たちは (d1 = 0 or 4), a1 = just past the name


def goldfix(d, entries, alloc, free, errors):
    """After a flagged (even-length) name, use a variant of "got" / "& co. got" with a leading space."""
    assert d[GOLD_CALL:GOLD_CALL + 4] == bytes.fromhex('227b107a'), 'gold: unexpected code at 0x60F8'
    ptrs = [int.from_bytes(d[0x6174:0x6178], 'big'), int.from_bytes(d[0x6178:0x617C], 'big')]
    for key in ('gold.single', 'gold.team'):
        codes = entext.encode_lines(' ' + entries[key], alloc, strip=False)[0]
        blob = (len(codes) - 1).to_bytes(2, 'big') + b''.join(c.to_bytes(2, 'big') for c in codes)
        if free + len(blob) > FREE_END: errors.append('ui: free space full'); return free
        d[free:free + len(blob)] = blob; ptrs.append(free); free += len(blob)
    table = GOLD_STUB + 12
    stub = (bytes.fromhex('d251')                                                    # add.w (a1),d1   ; + flag
            + bytes.fromhex('43fa') + (table - (GOLD_STUB + 4)).to_bytes(2, 'big')   # lea table(pc),a1
            + bytes.fromhex('22711000')                                              # movea.l (a1,d1.w),a1
            + bytes.fromhex('4e75'))                                                 # rts
    blob = stub + b''.join(p.to_bytes(4, 'big') for p in ptrs)
    assert table + 16 <= 0x626E
    assert len(stub) == table - GOLD_STUB
    d[GOLD_STUB:GOLD_STUB + len(blob)] = blob
    d[GOLD_CALL:GOLD_CALL + 4] = bytes.fromhex('4eba') + (GOLD_STUB - (GOLD_CALL + 2)).to_bytes(2, 'big')   # jsr stub(pc)
    return free
