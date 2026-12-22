"""Numbers in dialogue ({num}, the game's ＊) drawn as narrow pair-tile digits.

The dialogue line builder (0x125E2) swaps every ＊ for one full-width digit tile (0x6C + the next word of the
digit list at 0x103D10; 0xFF94 there = blank). That left English numbers spread out ("Life 3 0 0").

Now the encoder treats each {num} as one character and pairs it like any other letter. A pair that holds a
number digit becomes one of four marker codes (reserved from the free font codes):
    M+0  digit digit      M+1  space digit      M+2  digit space      M+3  digit '.'
Both copies of the builder's ＊ test (0x12664 and 0x126B0: cmpi/bne/move/addi, 14 bytes) become
`jsr STUB` + 4 nops. The stub keeps the old ＊ behaviour, and for a marker reads one or two digits from the list
(anything outside 0-9 counts as blank) and looks the pair tile up in a table built here from the pair font.
"""
import entext

STUB = 0x25800                 # free (0xFF) up to 0x25B80; uistr stops below
SITES = (0x12664, 0x126B0)
ORIG = bytes.fromhex('0c4000556600000a301c0640006c')   # 0x12664; the copy at 0x126B0 differs only in the bne
DIGITS = '0123456789 '         # index 10 = blank


def reserve(alloc):
    """Take four consecutive free codes as markers and tell the encoder about them."""
    f = alloc.free
    for i in range(len(f) - 3):
        if f[i + 3] == f[i] + 3:
            m = f[i]; del f[i:i + 4]
            entext.NUM_MARK = (m, m + 1, m + 2, m + 3)
            return m
    raise SystemExit('numfix: no four consecutive free codes')


def stub(m0):
    w = lambda v: v.to_bytes(2, 'big')
    code = b''.join([
        bytes.fromhex('0c400055'), bytes.fromhex('6608'),         # cmpi.w #$55,d0 / bne.s markers
        bytes.fromhex('301c'), bytes.fromhex('0640006c'),         # move.w (a4)+,d0 / addi.w #$6c,d0
        bytes.fromhex('4e75'),                                    # rts
        bytes.fromhex('0c40') + w(m0), bytes.fromhex('6544'),     # 0e: cmpi.w #M0,d0 / bcs.s ret
        bytes.fromhex('0c40') + w(m0 + 3), bytes.fromhex('623e'), # 14: cmpi.w #M3,d0 / bhi.s ret
        bytes.fromhex('2f01'),                                    # 1a: move.l d1,-(sp)
        bytes.fromhex('0440') + w(m0), bytes.fromhex('3200'),     # 1c: subi.w #M0,d0 / move.w d0,d1 (kind)
        bytes.fromhex('0c410001'), bytes.fromhex('6604'),         # 22: cmpi.w #1,d1 / bne.s +4
        bytes.fromhex('700a'), bytes.fromhex('6002'),             # 28: moveq #10,d0 / bra.s +2
        bytes.fromhex('612c'),                                    # 2c: bsr.s dig          d0 = left
        bytes.fromhex('0c410003'), bytes.fromhex('6718'),         # 2e: cmpi.w #3,d1 / beq.s dot
        bytes.fromhex('c0fc000b'),                                # 34: mulu.w #11,d0
        bytes.fromhex('0c410002'), bytes.fromhex('6606'),         # 38: cmpi.w #2,d1 / bne.s +6
        bytes.fromhex('0640000a'), bytes.fromhex('600c'),         # 3e: addi.w #10,d0 / bra.s look
        bytes.fromhex('3200'), bytes.fromhex('6112'),             # 44: move.w d0,d1 / bsr.s dig
        bytes.fromhex('d041'), bytes.fromhex('6004'),             # 48: add.w d1,d0 / bra.s look
        bytes.fromhex('06400079'),                                # 4c: dot: addi.w #121,d0
        bytes.fromhex('d040'),                                    # 50: look: add.w d0,d0
        bytes.fromhex('303b0012'),                                # 52: move.w table(pc,d0.w),d0
        bytes.fromhex('221f'),                                    # 56: move.l (sp)+,d1
        bytes.fromhex('4e75'),                                    # 58: ret: rts
        bytes.fromhex('301c'), bytes.fromhex('0c400009'),         # 5a: dig: move.w (a4)+,d0 / cmpi.w #9,d0
        bytes.fromhex('6302'), bytes.fromhex('700a'),             # 60: bls.s +2 / moveq #10,d0
        bytes.fromhex('4e75'),                                    # 64: rts
    ])
    assert len(code) == 0x66, hex(len(code))
    return code


def apply(d, alloc):
    m0 = entext.NUM_MARK[0]
    table = [alloc.code(a + b) for a in DIGITS for b in DIGITS] + [alloc.code(a + '.') for a in DIGITS]
    blob = stub(m0) + b''.join(c.to_bytes(2, 'big') for c in table)
    assert STUB + len(blob) <= 0x25B80 and set(d[STUB:STUB + len(blob)]) == {0xFF}
    d[STUB:STUB + len(blob)] = blob
    for a in SITES:
        assert d[a:a + 6] == ORIG[:6] and d[a + 8:a + 14] == ORIG[8:], hex(a)
        d[a:a + 14] = bytes.fromhex('4eb9') + STUB.to_bytes(4, 'big') + bytes.fromhex('4e71') * 4
