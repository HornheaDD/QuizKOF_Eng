"""Read / write the two 12-bit text banks in the P ROM (big-endian view)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
QTABLE, QDATA, QEND = 0x98000, 0x9E800, 0x100000
DTABLE, DDATA, DEND = 0x96B00, 0x89CEA, 0x96B00   # dialogue data must stay below its table

def L(d, o): return int.from_bytes(d[o:o+4], 'big')

def unpack12(b, n=None):
    out = []
    for i in range(0, len(b) - 1, 3):
        out.append((b[i] << 4) | (b[i+1] >> 4))
        if i + 2 < len(b): out.append(((b[i+1] & 15) << 8) | b[i+2])
    return out if n is None else out[:n]

def pack12(codes):
    out = bytearray()
    for i in range(0, len(codes), 2):
        a = codes[i]
        if i + 1 < len(codes):
            b = codes[i+1]; out += bytes([a >> 4, ((a & 15) << 4) | (b >> 8), b & 255])
        else:
            out += bytes([a >> 4, (a & 15) << 4])
    return bytes(out)

def read_questions(d):
    qs = []; i = 0
    while L(d, QTABLE + i*4 + 4) != 0xffffffff:
        a, b = L(d, QTABLE + i*4), L(d, QTABLE + i*4 + 4)
        codes = unpack12(d[a & 0xfffff:b & 0xfffff])
        lens = [((a >> sh) & 7) + 1 for sh in (29, 26, 23, 20)]
        p = len(codes) - sum(lens)
        q = codes[:p]; ans = []
        for ln in lens: ans.append(codes[p:p+ln]); p += ln
        qs.append((q, ans)); i += 1
    return qs

def read_dialogue(d):
    out = []; i = 0
    while L(d, DTABLE + i*4 + 4) != 0xffffffff:
        out.append(unpack12(d[L(d, DTABLE + i*4):L(d, DTABLE + i*4 + 4)])); i += 1
    return out

def write_questions(d, qs):
    """d: bytearray. qs: list of (question codes, [4 answer code lists])."""
    p = QDATA; ptrs = []
    for q, ans in qs:
        assert len(q) <= 32, q
        for a in ans: assert 1 <= len(a) <= 8, a
        f = 0
        for ln, sh in zip((len(a) for a in ans), (29, 26, 23, 20)): f |= (ln - 1) << sh
        ptrs.append(f | p)
        blob = pack12(q + [c for a in ans for c in a])
        d[p:p+len(blob)] = blob; p += len(blob)
    if p > QEND: raise SystemExit('question bank overflow: 0x%x > 0x%x' % (p, QEND))
    ptrs.append(p | (L(d, QTABLE + len(qs)*4) & 0xfff00000))   # end pointer (keep original flag bits)
    for i, v in enumerate(ptrs): d[QTABLE + i*4:QTABLE + i*4 + 4] = v.to_bytes(4, 'big')
    return p

def write_dialogue(d, strs):
    p = DDATA; ptrs = []
    for s in strs:
        ptrs.append(p); blob = pack12(s); d[p:p+len(blob)] = blob; p += len(blob)
    if p > DEND: raise SystemExit('dialogue bank overflow: 0x%x > 0x%x' % (p, DEND))
    ptrs.append(p)
    for i, v in enumerate(ptrs): d[DTABLE + i*4:DTABLE + i*4 + 4] = v.to_bytes(4, 'big')
    return p

if __name__ == '__main__':   # round-trip test
    d = open(sys.argv[1], 'rb').read()
    qs = read_questions(d); ds = read_dialogue(d)
    e = bytearray(d)
    pe = write_questions(e, qs); de = write_dialogue(e, ds)
    print('questions', len(qs), 'end 0x%x' % pe, ' dialogue', len(ds), 'end 0x%x' % de)
    diff = [i for i in range(len(d)) if d[i] != e[i]]
    print('differences:', len(diff), [hex(x) for x in diff[:10]])


# ---- combined layout: both banks share 0x89CEA-0xFFFFF, tables are relocatable ----
POOL_START, POOL_END = 0x89CEA, 0x100000
DTABLE_REF = 0x3C004      # long: address of the dialogue pointer table (read by code at 0x1260C)
QTABLE_REF = 0x59EA       # operand of 'lea $98000.l,A0' (question table)


def write_banks(d, qs, ds):
    """Repack dialogue data, dialogue table, question table and question data into the pool.
    Returns dict of section addresses."""
    qend_flags = L(d, QTABLE + len(qs) * 4) & 0xfff00000
    blob = bytearray()
    def here(): return POOL_START + len(blob)
    # dialogue data
    dptr = []
    for s in ds:
        dptr.append(here()); blob += pack12(s)
    dptr.append(here())
    while here() & 3: blob.append(0xff)
    dtable = here()
    for v in dptr: blob += v.to_bytes(4, 'big')
    blob += b'\xff\xff\xff\xff'
    qtable = here()
    blob += bytes(4 * (len(qs) + 2))           # placeholder
    qptr = []
    for q, ans in qs:
        assert len(q) <= 32, q
        f = 0
        for a, sh in zip(ans, (29, 26, 23, 20)):
            assert 1 <= len(a) <= 8, a
            f |= (len(a) - 1) << sh
        qptr.append(f | here())
        blob += pack12(q + [c for a in ans for c in a])
    qptr.append(qend_flags | here())
    for i, v in enumerate(qptr):
        blob[qtable - POOL_START + i*4: qtable - POOL_START + i*4 + 4] = v.to_bytes(4, 'big')
    blob[qtable - POOL_START + len(qptr)*4: qtable - POOL_START + len(qptr)*4 + 4] = b'\xff' * 4
    end = here()
    if end > POOL_END:
        raise SystemExit('text pool overflow: 0x%x > 0x%x (%d bytes over)' % (end, POOL_END, end - POOL_END))
    d[POOL_START:POOL_END] = bytes(blob) + b'\xff' * (POOL_END - end)
    d[DTABLE_REF:DTABLE_REF + 4] = dtable.to_bytes(4, 'big')
    d[QTABLE_REF:QTABLE_REF + 4] = qtable.to_bytes(4, 'big')
    return dict(dtable=dtable, qtable=qtable, end=end)


def read_questions_at(d, table):
    global QTABLE
    old = QTABLE; QTABLE = table
    try: return read_questions(d)
    finally: QTABLE = old


def read_dialogue_at(d, table):
    global DTABLE
    old = DTABLE; DTABLE = table
    try: return read_dialogue(d)
    finally: DTABLE = old
