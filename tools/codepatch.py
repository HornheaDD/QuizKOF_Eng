"""Small 68k code patches (hand-assembled; each site is checked against the original bytes first).

Chapter title cards (第N章「...」): the card fades in, holds, then fades out. Originally the hold was 180 frames
(~3 s) and any new A-D press (chapter 3: any input) ended it at once, so tapping through the preceding
dialogue usually skipped the card. Now: hold HOLD frames, input ignored until the timer drops to LOCK
(i.e. for the first HOLD-LOCK frames), then A-D skips as before. The hold-state handlers jump to one
shared routine placed in the 0xFF-filled block (see uistr.FREE_END).
"""

CARD_HOLD = 240           # frames (~4 s at 59.2 Hz); original 180
CARD_LOCK = 120           # input ignored while timer > this (first 120 frames, ~2 s)
CARD_ROUTINE = 0x25F00

# (address of `move.w #$b4,-$4392(a5)` = start of fade-in -> hold, address of hold-state handler, its first 6 bytes)
CARDS = [
    (0x4D8A, 0x4D92, '102dc4700200'),   # chapter 1
    (0x91E0, 0x91E8, '102dc4700200'),   # chapter 2
    (0xBF26, 0xBF2E, '4a2dc4706600'),   # chapter 3
    (0xC1FE, 0xC206, '102dc4700200'),   # chapter 4
]


def card_routine():
    w = lambda *xs: b''.join(x.to_bytes(2, 'big') for x in xs)
    code = (
        w(0x536D, 0xBC6E) +                 # subq.w #1,-$4392(a5)      timer
        w(0x6712) +                         # beq.s  adv                 hold over
        w(0x0C6D, CARD_LOCK, 0xBC6E) +      # cmpi.w #LOCK,-$4392(a5)
        w(0x6214) +                         # bhi.s  ret                 still locked
        w(0x102D, 0xC470) +                 # move.b -$3b90(a5),d0       newly pressed buttons
        w(0x0200, 0x00F0) +                 # andi.b #$f0,d0             A-D
        w(0x670A) +                         # beq.s  ret
        w(0x586D, 0xBC18) +                 # adv: addq.w #4,-$43e8(a5)  next state (fade out)
        w(0x3B7C, 0x0020, 0xBC6E) +         # move.w #$20,-$4392(a5)
        w(0x4E75))                          # ret: rts
    assert len(code) == 36
    return code


# Mode select: ストーリー is drawn from the list `b5 01 80 81 82 83 82 ff` (high byte, ?, low bytes) = tiles
# 0xB580.. with the ー tile used twice. STORY needs 5 distinct tiles: point the list at 0xFF80-0xFF84 (menugfx.py)
STORY_LIST = 0x69AE8
# Level select (home mode): EASY / NORMAL / HARD / MVS share letter tiles 0xB58E-0xB599. Each list gets its own
# tiles on page 0xFF (menugfx.py draws the words proportionally there); list lengths and ff bytes are kept, as
# some lists have no end marker (the length comes from the caller).
LEVEL_LISTS = [(0x69B00, 'b5018e8f909177ff', 0xFF56), (0x69B08, 'b501929394958f96', 0xFF5B),
               (0x69B10, 'b501978f949877ff', 0xFF61), (0x69B18, 'b501959990ff', 0xFF66)]


# Attract story crawl: scroll speed in its sprite object (0x26792: sprite 0x15D, 20 wide, map 0x34113, ...),
# 16.16 fixed point px/frame. 0xA000 = 0.625 left ~2.7 s of empty screen before the closing line; 0x8000 = 0.5
# (the closing line's own speed) reads easier and still clears the screen just as the closing line appears.
CRAWL_SPEED = 0x267AA
CRAWL_SPEED_NEW = 0x8000


def apply(d):
    """d: bytearray (big-endian P ROM)."""
    assert d[CRAWL_SPEED - 0x18:CRAWL_SPEED - 0x0C].hex() == '015d0000000a001400034113', 'crawl object moved?'
    assert d[CRAWL_SPEED:CRAWL_SPEED + 2].hex() == 'a000'
    d[CRAWL_SPEED:CRAWL_SPEED + 2] = CRAWL_SPEED_NEW.to_bytes(2, 'big')
    assert d[STORY_LIST:STORY_LIST + 8].hex() == 'b5018081828382ff', 'mode select list moved?'
    d[STORY_LIST:STORY_LIST + 8] = bytes.fromhex('ff018081828384ff')
    for a, orig, first in LEVEL_LISTS:
        n = len(orig) // 2
        assert d[a:a + n].hex() == orig, 'level select list moved? 0x%X' % a
        tiles = [b for b in d[a + 2:a + n] if b != 0xFF]
        d[a] = 0xFF
        d[a + 2:a + 2 + len(tiles)] = bytes(range(first & 0xFF, (first & 0xFF) + len(tiles)))
    code = card_routine()
    assert d[CARD_ROUTINE:CARD_ROUTINE + len(code)] == b'\xff' * len(code), 'card routine space not free'
    d[CARD_ROUTINE:CARD_ROUTINE + len(code)] = code
    for hold_at, handler, orig in CARDS:
        assert d[hold_at:hold_at + 6].hex() == '3b7c00b4bc6e', hex(hold_at)
        assert d[handler:handler + 6].hex() == orig, hex(handler)
        d[hold_at + 2:hold_at + 4] = CARD_HOLD.to_bytes(2, 'big')
        d[handler:handler + 6] = bytes.fromhex('4ef9') + CARD_ROUTINE.to_bytes(4, 'big')   # jmp CARD_ROUTINE.l
