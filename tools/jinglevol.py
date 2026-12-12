"""Right-answer jingle volume setting: OFF / QUIET / NORMAL / ORIGINAL, chosen with left / right on MODE SELECT.

Sound ROM (M1): the jingle is sound command 0x68 (made quieter by soundpatch.py = NORMAL). Two more copies are
added as the unused type-5 commands 0x71 (QUIET, same notes LEVEL_QUIET) and 0x72 (ORIGINAL, the original track
bytes): header + tracks at 0x2D60-0x2DDE, in the zero gap between the per-command tables 0x2C54 + cmd and
0x2E00 + cmd (no code reads it: checked with read watches over attract + 30000 frames of play). Type table
0x6087 + cmd = 5, pointer table 0x3C90 + 2 * (cmd - 0x60). Their entries in the 0x2C54 / 0x2E00 tables are 0,
as for 0x68.

Main program: every sound goes through 0x132E2 (D0 = sound id; table 0x13384 maps it to the command byte, which is
queued at 0x101610 + index). Its `move.b (a1,d0.w),4(a0,d1.w) ; addq.w #1,(a0) ; andi.w #$1f,(a0)` at 0x13300
becomes a call to SND, which swaps command 0x68 for the chosen copy, or queues nothing for OFF.

The setting is one byte in the game's backup RAM block (0x10E000-0x10EEFF, kept by the BIOS; the game's own code
only writes 0x10E002-0x10E0B0, and attractgfx.py has 0x10EE00): SETTING = level XOR 2, so 0 (a blank block) is
NORMAL; anything above 3 also counts as NORMAL. FLAG (next byte) = the line is on screen.

MODE SELECT is scene 8, sub-scene 12 (0x103C16), waiting for input in sub-state 8 (0x103C18); its menu only uses
up / down and A / C / D to confirm. Scene table slot 0x490 (scene 8; the scene number is the byte offset) points at WRAP: the original handler, then while the
menu waits, left / right (BIOS P1 / P2 change bytes 0x10FD97 / 0x10FD9D, bits 2 / 3) step the level, save it,
redraw the line and play the jingle (sound id 14) as a preview. The line is fix-layer text (row 19, between the
menu box and the help box, bank-3 font, palette 6 = the yellow of TIME / CREDIT), queued via 0x13244, and cleared
when the menu is left.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import soundpatch

# ---- sound ROM ----
CMD_NORMAL, CMD_QUIET, CMD_ORIG = 0x68, 0x71, 0x72
LEVEL_QUIET = 12                      # NORMAL is soundpatch.LEVEL (14); one level ~3 dB: about half of NORMAL
M1_DATA, M1_END = 0x2D60, 0x2DF0
HEADER_TAIL = bytes.fromhex('0101000100')      # on/off flags + 0xFE1E start value, as in the 0x68 header
CONTROL = 0x3E14                               # 0x68's control track, shared


def _header(a, b, c):
    return bytes([0x01]) + b''.join(x.to_bytes(2, 'little') for x in (a, b, c, CONTROL)) + HEADER_TAIL


def apply_m1(m):
    """m: bytearray (M1 ROM), after soundpatch.apply."""
    assert not any(m[M1_DATA - 8:M1_END]), 'M1 gap 0x2D58-0x2DEF not empty'
    for c in (CMD_QUIET, CMD_ORIG):
        assert m[0x6087 + c] == 0 and m[0x3C90 + 2 * (c - 0x60):0x3C92 + 2 * (c - 0x60)] == b'\0\0', hex(c)
        assert m[0x2C54 + c] == m[0x2C54 + CMD_NORMAL] and m[0x2E00 + c] == m[0x2E00 + CMD_NORMAL], hex(c)
    assert m[0x3DD4:0x3DE2] == _header(0x3DE2, 0x3DFB, 0x3E13), 'jingle header moved?'
    out = bytearray(); p = M1_DATA; hdrs = {}
    # QUIET: soundpatch's tracks at a lower level; SSG C plays the end byte of SSG B (switched off anyway)
    qa = soundpatch.track([0xA1, 0x8A, 0xA1, 0x8A], LEVEL_QUIET)
    qb = soundpatch.track([0xAE, 0xA1, 0xAE, 0xA1], LEVEL_QUIET)
    h = p; ta = h + 14; tb = ta + len(qa)
    out += _header(ta, tb, tb + len(qb) - 1) + qa + qb; hdrs[CMD_QUIET] = h
    # ORIGINAL: the original bytes (SSG A ends 0x55; SSG B ends 0x55, which SSG C shares)
    oa, ob = soundpatch.ORIG[:25], soundpatch.ORIG[25:]
    assert oa[-1] == ob[-1] == 0x55
    h = p + len(out); ta = h + 14; tb = ta + len(oa)
    out += _header(ta, tb, tb + len(ob) - 1) + oa + ob; hdrs[CMD_ORIG] = h
    assert M1_DATA + len(out) <= M1_END
    m[M1_DATA:M1_DATA + len(out)] = out
    for c, h in hdrs.items():
        m[0x6087 + c] = 5
        m[0x3C90 + 2 * (c - 0x60):0x3C92 + 2 * (c - 0x60)] = h.to_bytes(2, 'little')


# ---- main program ----
CODE, CODE_END = 0x25C00, 0x25F00     # tail of the 0xFF run uistr.py uses (it stops at 0x25C00)
SOUND_HOOK = 0x13300
SOUND_HOOK_ORIG = bytes.fromhex('11b10000100452500250001f')
SCENE_SLOT = 0x488 + 8            # scene numbers are byte offsets into the table
SCENE_ORIG = 0x478C
PRINT, PLAY = 0x13244, 0x132E2
JINGLE_ID = 14                        # 0x13384 + 14 = 0x68
SETTING, FLAG = 0x10EE02, 0x10EE03
SUBSCENE, SUBSTATE = 0x103C16, 0x103C18
MENU_SUBSCENE, MENU_WAIT = 12, 8
P1_CHANGE, P2_CHANGE = 0x10FD97, 0x10FD9D
ROW = 19
ATTR = (6 << 4) | 3                   # palette 6, fix bank 3
NAMES = ['OFF', 'QUIET', 'NORMAL', 'ORIGINAL']        # level 0-3; SETTING = level ^ 2
LABEL = 'JINGLE VOLUME'


def line(name):
    return '%s  < %s >' % (LABEL, name.center(8))


def record(text):
    col = 1 + (38 - len(text)) // 2
    r = (0x7000 + col * 32 + ROW).to_bytes(2, 'big') + bytes([0x40 | (len(text) - 1), ATTR]) + text.encode('ascii')
    r += b'\x00'
    return r + (b'\xff' if len(r) & 1 else b'')


class Asm:
    """tiny helper: words, labels, 8-bit / 16-bit PC-relative fixups"""
    def __init__(self, base):
        self.base, self.c, self.lab, self.fix = base, bytearray(), {}, []
    def w(self, *ws):
        for x in ws: self.c += (x & 0xFFFF).to_bytes(2, 'big')
    def L(self, x): self.c += x.to_bytes(4, 'big')
    def here(self, name): self.lab[name] = len(self.c)
    def b8(self, op, name):            # bcc.s: op = 0x6x00
        self.fix.append(('s', len(self.c), name)); self.w(op)
    def b16(self, op, name):           # bcc.w / bsr.w
        self.w(op); self.fix.append(('w', len(self.c), name)); self.w(0)
    def pcrel(self, name):             # 16-bit displacement word for d16(pc) (relative to this word)
        self.fix.append(('w', len(self.c), name)); self.w(0)
    def pcidx(self, hi, name):         # brief extension word d8(pc,Xn): hi = 0xX000
        self.fix.append(('x', len(self.c), name, hi)); self.w(0)
    def done(self):
        for f in self.fix:
            kind, at, name = f[:3]; t = self.lab[name]
            if kind == 's':
                disp = t - (at + 2); assert -128 <= disp < 128 and disp != 0, name
                self.c[at + 1] = disp & 0xFF
            elif kind == 'w':
                disp = t - at; assert -32768 <= disp < 32768
                self.c[at:at + 2] = (disp & 0xFFFF).to_bytes(2, 'big')
            else:
                disp = t - at; assert -128 <= disp < 128
                self.c[at:at + 2] = (f[3] | (disp & 0xFF)).to_bytes(2, 'big')
        return bytes(self.c)


def code():
    a = Asm(CODE)
    # ---- SND: called from 0x13300 inside the sound routine (A0 queue, D1 index, A1 table, D0 id; D2/D3 saved)
    a.here('SND')
    a.w(0x1431, 0x0000)                        # move.b (a1,d0.w),d2
    a.w(0x0C02, CMD_NORMAL)                    # cmpi.b #$68,d2
    a.b8(0x6600, 'store')                      # bne.s store
    a.w(0x7600)                                # moveq #0,d3
    a.w(0x1639); a.L(SETTING)                  # move.b SETTING.l,d3
    a.w(0x0C03, 0x0003)                        # cmpi.b #3,d3
    a.b8(0x6200, 'store')                      # bhi.s store          (garbage: NORMAL)
    a.w(0x143B); a.pcidx(0x3000, 'cmds')       # move.b cmds(pc,d3.w),d2
    a.b8(0x6700, 'snd_done')                   # beq.s done           (OFF: nothing queued)
    a.here('store')
    a.w(0x1182, 0x1004)                        # move.b d2,4(a0,d1.w)
    a.w(0x5250)                                # addq.w #1,(a0)
    a.w(0x0250, 0x001F)                        # andi.w #$1f,(a0)
    a.here('snd_done')
    a.w(0x4E75)                                # rts
    a.here('cmds')
    a.c += bytes([CMD_NORMAL, CMD_ORIG, 0x00, CMD_QUIET])   # by SETTING (level ^ 2)
    # ---- WRAP: scene 8 handler
    a.here('WRAP')
    a.w(0x4EB9); a.L(SCENE_ORIG)               # jsr original
    a.w(0x48E7, 0xFFFE)                        # movem.l d0-d7/a0-a6,-(a7)
    a.w(0x0C79, MENU_SUBSCENE); a.L(SUBSCENE)  # cmpi.w #12,SUBSCENE
    a.b16(0x6600, 'notmenu')                   # bne.w notmenu
    a.w(0x0C79, MENU_WAIT); a.L(SUBSTATE)      # cmpi.w #8,SUBSTATE
    a.b16(0x6600, 'leaving')                   # bne.w leaving
    a.w(0x7200)                                # moveq #0,d1
    a.w(0x1239); a.L(SETTING)                  # move.b SETTING.l,d1
    a.w(0x0C01, 0x0003)                        # cmpi.b #3,d1
    a.b8(0x6300, 'ok')                         # bls.s ok
    a.w(0x7200)                                # moveq #0,d1
    a.here('ok')
    a.w(0x0A01, 0x0002)                        # eori.b #2,d1          d1 = level
    a.w(0x1439); a.L(P1_CHANGE)                # move.b P1_CHANGE.l,d2
    a.w(0x8439); a.L(P2_CHANGE)                # or.b P2_CHANGE.l,d2
    a.w(0x0802, 0x0002)                        # btst #2,d2            left
    a.b8(0x6700, 'right')                      # beq.s right
    a.w(0x4A01)                                # tst.b d1
    a.b8(0x6700, 'right')                      # beq.s right           (already OFF)
    a.w(0x5301)                                # subq.b #1,d1
    a.b8(0x6000, 'changed')                    # bra.s changed
    a.here('right')
    a.w(0x0802, 0x0003)                        # btst #3,d2            right
    a.b8(0x6700, 'same')                       # beq.s same
    a.w(0x0C01, 0x0003)                        # cmpi.b #3,d1
    a.b8(0x6700, 'same')                       # beq.s same            (already ORIGINAL)
    a.w(0x5201)                                # addq.b #1,d1
    a.here('changed')
    a.w(0x1001)                                # move.b d1,d0
    a.w(0x0A00, 0x0002)                        # eori.b #2,d0
    a.w(0x13C0); a.L(SETTING)                  # move.b d0,SETTING.l
    a.b16(0x6100, 'draw')                      # bsr.w draw
    a.w(0x700E)                                # moveq #JINGLE_ID,d0
    assert JINGLE_ID == 14
    a.w(0x4EB9); a.L(PLAY)                     # jsr PLAY             (preview; OFF plays nothing)
    a.b8(0x6000, 'out')                        # bra.s out
    a.here('same')
    a.w(0x4A39); a.L(FLAG)                     # tst.b FLAG.l
    a.b8(0x6600, 'out')                        # bne.s out
    a.b16(0x6100, 'draw')                      # bsr.w draw           (first frame of the menu)
    a.b8(0x6000, 'out')                        # bra.s out
    a.here('leaving')
    a.w(0x4A39); a.L(FLAG)                     # tst.b FLAG.l
    a.b8(0x6700, 'out')                        # beq.s out
    a.w(0x4239); a.L(FLAG)                     # clr.b FLAG.l
    a.w(0x4DFA); a.pcrel('clear')              # lea clear(pc),a6
    a.w(0x4EB9); a.L(PRINT)                    # jsr PRINT
    a.b8(0x6000, 'out')                        # bra.s out
    a.here('notmenu')
    a.w(0x4239); a.L(FLAG)                     # clr.b FLAG.l
    a.here('out')
    a.w(0x4CDF, 0x7FFF)                        # movem.l (a7)+,d0-d7/a0-a6
    a.w(0x4E75)                                # rts
    # draw: d1 = level
    a.here('draw')
    a.w(0x13FC, 0x0001); a.L(FLAG)             # move.b #1,FLAG.l
    a.w(0x0241, 0x0003)                        # andi.w #3,d1
    a.w(0xD241)                                # add.w d1,d1
    a.w(0xD241)                                # add.w d1,d1
    a.w(0x41FA); a.pcrel('recs')               # lea recs(pc),a0
    a.w(0x2C70, 0x1000)                        # movea.l 0(a0,d1.w),a6
    a.w(0x4EB9); a.L(PRINT)                    # jsr PRINT
    a.w(0x4E75)                                # rts
    # data
    recs_at = len(a.c) + 16
    a.here('recs')
    a.c += b'\0' * 16                          # 4 absolute pointers, filled below
    a.here('clear')
    a.c += record(' ' * len(line(NAMES[0])))
    ptrs = []
    for n in NAMES:
        ptrs.append(CODE + len(a.c)); a.c += record(line(n))
    a.c[recs_at - 16:recs_at] = b''.join(p.to_bytes(4, 'big') for p in ptrs)
    blob = a.done()
    return blob, CODE + a.lab['SND'], CODE + a.lab['WRAP']


def apply(d):
    """d: big-endian P ROM."""
    blob, snd, wrap = code()
    assert CODE + len(blob) <= CODE_END and d[CODE:CODE + len(blob)] == b'\xff' * len(blob), 'jingle code space'
    assert d[SOUND_HOOK:SOUND_HOOK + 12] == SOUND_HOOK_ORIG, 'sound routine moved?'
    assert int.from_bytes(d[SCENE_SLOT:SCENE_SLOT + 4], 'big') == SCENE_ORIG, 'scene table moved?'
    assert len(set(len(line(n)) for n in NAMES)) == 1
    d[CODE:CODE + len(blob)] = blob
    d[SOUND_HOOK:SOUND_HOOK + 12] = (0x4EB9).to_bytes(2, 'big') + snd.to_bytes(4, 'big') + bytes.fromhex('4e714e714e71')
    d[SCENE_SLOT:SCENE_SLOT + 4] = wrap.to_bytes(4, 'big')
