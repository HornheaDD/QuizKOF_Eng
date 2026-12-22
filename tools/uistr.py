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

FREE_START, FREE_END = 0x21000, 0x25800      # 0xFF-filled, verified unread during play (0x25800+: numfix.py, 0x25B80+: joingfx P1 boxes, 0x25C00+: jinglevol.py, 0x25F00+: codepatch.py)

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
    'gold.suffix':   ('amounts', 0x61A4), # ゴールド獲得した。: glued onto each amount by goldfix, the old piece skipped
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
        if kind == 'amounts': continue          # written by goldfix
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
    if all(k in entries for k in ('gold.single', 'gold.team', 'gold.suffix')):
        free = goldfix(d, entries, alloc, free, errors)
    return errors


GOLD_NAMES = ('gold.Haohmaru', 'gold.Ryo', 'gold.Terry', 'gold.Mai', 'gold.Robert', 'gold.Nakoruru')
GOLD_STUB = 0x6232      # the original Japanese name strings (0x6232-0x626D), unused once relocated
GOLD_END = 0x626E
GOLD_CALL = 0x60F8      # movea.l $6174(pc,d1.w),a1 : picks は / たちは (d1 = 0 or 4), a1 = just past the name
GOLD_AMOUNTS = 0x61A4   # 10 pointers (100 ... 900, 1000), each to full-width digit codes 0x6C-0x75 ('0'-'9')
GOLD_ACALL = 0x6122     # movea.l $61A0(pc,d1.w),a1 : picks the amount (d1 = index*4, 4..40)
GOLD_SUFFIX = 0x6132    # lea $621E(pc),a1 + copy loop for the suffix piece, up to 0x6142


def _lstr(codes):
    return (len(codes) - 1).to_bytes(2, 'big') + b''.join(c.to_bytes(2, 'big') for c in codes)


def goldfix(d, entries, alloc, free, errors):
    """"<name> got <amount> gold!" with no stray spaces. Pair tiles hold two letters and every piece starts on a new
    tile, so the pieces are cut to keep the letters packed:
      odd name:  "Ryo " + "got " / "& co. got " + "300 gold!"
      even name: "Robert" + " got" / " & co. got" + " 300 gold!"
    Names carry a flag word (0 odd, 8 even, written by apply). Stub 1 (called at 0x60F8) picks the connector by
    d1 + flag and keeps the flag in the high word of d2 (only its low word, the tile attribute, is ever written);
    stub 2 (called at 0x6122) picks the amount by index*16 + flag. The amounts are pair-tile digits with the suffix
    glued on, so the old suffix piece is skipped (bra.s at 0x6132). Replaces the wide full-width digits."""
    assert d[GOLD_CALL:GOLD_CALL + 4] == bytes.fromhex('227b107a'), 'gold: unexpected code at 0x60F8'
    assert d[GOLD_ACALL:GOLD_ACALL + 4] == bytes.fromhex('227b107c'), 'gold: unexpected code at 0x6122'
    assert d[GOLD_SUFFIX:GOLD_SUFFIX + 4] == bytes.fromhex('43fa00ea'), 'gold: unexpected code at 0x6132'

    def put(codes):
        nonlocal free
        blob = _lstr(codes)
        if free + len(blob) > FREE_END: raise ValueError('ui: free space full')
        d[free:free + len(blob)] = blob; free += len(blob); return free - len(blob)

    try:
        # connectors: [odd single, odd team, even single, even team]
        conn = [put(entext.encode_lines(entries[k].rstrip(' ') + ' ', alloc, strip=False)[0]) for k in ('gold.single', 'gold.team')]
        conn += [put(entext.encode_lines(' ' + entries[k].rstrip(' '), alloc, strip=False)[0]) for k in ('gold.single', 'gold.team')]
        # amounts: 16 bytes per index (odd pointer, 0, even pointer, 0), index 1..10
        amt = bytearray(16 * 10)
        for i in range(10):
            pa = GOLD_AMOUNTS + 4 * i
            a = int.from_bytes(d[pa:pa + 4], 'big')
            n = int.from_bytes(d[a:a + 2], 'big') + 1
            codes = [int.from_bytes(d[a + 2 + 2*k:a + 4 + 2*k], 'big') for k in range(n)]
            assert all(0x6C <= c <= 0x75 for c in codes), 'gold: amount %d not full-width digits' % i
            digits = ''.join(str(c - 0x6C) for c in codes)
            assert int(digits) == (100 * (i + 1) if i < 9 else 1000)
            text = digits + entries['gold.suffix']
            amt[16*i:16*i + 4] = put(entext.encode_lines(text, alloc, strip=False)[0]).to_bytes(4, 'big')
            amt[16*i + 8:16*i + 12] = put(entext.encode_lines(' ' + text, alloc, strip=False)[0]).to_bytes(4, 'big')
        free = (free + 1) & ~1
        atable = free
        if free + len(amt) > FREE_END: raise ValueError('ui: free space full')
        d[free:free + len(amt)] = amt; free += len(amt)
    except ValueError as e:
        errors.append(str(e)); return free

    ctable = GOLD_STUB + 18
    stub1 = (bytes.fromhex('d251')                                                   # add.w (a1),d1   ; + flag
             + bytes.fromhex('4842') + bytes.fromhex('3411') + bytes.fromhex('4842')  # swap d2 ; move.w (a1),d2 ; swap d2
             + bytes.fromhex('43fa') + (ctable - (GOLD_STUB + 10)).to_bytes(2, 'big') # lea ctable(pc),a1
             + bytes.fromhex('22711000')                                              # movea.l (a1,d1.w),a1
             + bytes.fromhex('4e75'))                                                 # rts
    assert len(stub1) == ctable - GOLD_STUB
    stub2_at = ctable + 16
    stub2 = (bytes.fromhex('d241d241')                                               # add.w d1,d1 (x2): index*16
             + bytes.fromhex('4842d2424842')                                          # swap d2 ; add.w d2,d1 ; swap d2
             + bytes.fromhex('227c') + (atable - 16).to_bytes(4, 'big')               # movea.l #atable-16,a1
             + bytes.fromhex('22711000')                                              # movea.l (a1,d1.w),a1
             + bytes.fromhex('4e75'))                                                 # rts
    blob = stub1 + b''.join(p.to_bytes(4, 'big') for p in conn) + stub2
    assert GOLD_STUB + len(blob) <= GOLD_END, 'gold: stubs overflow 0x%X' % (GOLD_STUB + len(blob))
    d[GOLD_STUB:GOLD_STUB + len(blob)] = blob
    d[GOLD_CALL:GOLD_CALL + 4] = bytes.fromhex('4eba') + (GOLD_STUB - (GOLD_CALL + 2)).to_bytes(2, 'big')    # jsr stub1(pc)
    d[GOLD_ACALL:GOLD_ACALL + 4] = bytes.fromhex('4eba') + (stub2_at - (GOLD_ACALL + 2)).to_bytes(2, 'big')  # jsr stub2(pc)
    d[GOLD_SUFFIX:GOLD_SUFFIX + 2] = bytes.fromhex('600e')      # bra.s 0x6142: skip the old suffix piece
    return free
