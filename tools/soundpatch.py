"""Sound driver (M1, Z80) patches: the right-answer jingle (sound command 0x68) made quieter.

Command 0x68 is a type-5 sound (type table 0x6087 + command; handler 0x09DC): an SSG (square-wave) jingle. Header at
0x3DD4 (pointer table 0x3C90 + 2 * (command - 0x60)): priority, four track pointers (SSG A 0x3DE2, SSG B 0x3DFB,
SSG C 0x3E13 = empty and switched off, control 0x3E14), four on/off flags, then the starting value of 0xFE1E.
Track bytes: 0x01-0x30 = note (length, then volume byte, then pitch byte: octave / note); 0x51 xx = 0xFE1E;
0x53 shape lo hi = SSG envelope shape and period (regs 0D, 0B, 0C; restarts the envelope); 0x55 = end.
Volume byte: bit 7 clear = tied to the previous note, bit 6 must be clear, low 6 bits go straight to the SSG
volume register (bit 4 = envelope mode, bits 0-3 = fixed level 0-15).

The original plays every note in envelope mode: two voices at the chip's peak level, the last note fading through
envelope shape 1 (period 0x2000, about 4.4 dB per 0.1 s). That's much louder than the other sound effects. Here
the notes use fixed levels instead, starting LEVEL down from the top (one level ~3 dB), and the last note fades in
five fixed steps that follow the original decay. The new tracks fill exactly the 50 bytes of the old ones
(0x3DE2-0x3E13; the redundant `51 00` and the envelope commands are dropped), so no pointer changes.
"""

JINGLE = 0x3DE2
ORIG = bytes.fromhex('5301ffff510004b0a104b08a04b0a153010020510030b08a55'      # SSG A, 0x3DE2
                     '5301ffff04b0ae04b0a104b0ae5301002030b0a13030a155')         # SSG B, 0x3DFB; 0x3E13 = 55 (SSG C)
LEVEL = 14                                       # 15 = top: 14 is ~26% quieter than the original
FADE = [(5, 0), (7, 2), (10, 4), (12, 7), (14, 10)]      # last note: (length, levels below LEVEL); 48 = the old 0x30


def track(pitches, level=LEVEL):
    vol = lambda tie, lv: (0x00 if tie else 0x80) | 0x20 | max(lv, 0)      # 0x20 as in the original bytes
    t = b''.join(bytes([4, vol(False, level), p]) for p in pitches[:3])
    for i, (n, down) in enumerate(FADE):
        t += bytes([n, vol(i > 0, level - down), pitches[3]])
    return t + b'\x55'


def apply(m):
    """m: bytearray (M1 ROM)."""
    assert m[JINGLE:JINGLE + len(ORIG) + 1] == ORIG + b'\x55', 'right-answer jingle moved?'
    assert m[0x3DD4:0x3DE2].hex() == '01e23dfb3d133e143e0101000100', 'jingle header moved?'
    new = track([0xA1, 0x8A, 0xA1, 0x8A]) + track([0xAE, 0xA1, 0xAE, 0xA1])
    assert len(new) == len(ORIG) + 1 and new[24] == new[-1] == 0x55     # SSG B still at 0x3DFB, SSG C at 0x3E13
    m[JINGLE:JINGLE + len(new)] = new
