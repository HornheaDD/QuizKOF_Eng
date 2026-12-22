#!/usr/bin/env python3
"""Build the English ROM set.

usage: build.py [--edition localized|straight] [--demo]

Editions (same story, menus and graphics; only the question set differs):
  localized  (default) translation/questions/STRAIGHT_*.txt with translation/questions_localized.txt on top: Japan-specific
             questions replaced by English-language ones
  straight   translation/questions/STRAIGHT_*.txt only: every original question, translated as-is
Output: build/<edition>/mame/quizkof/ (run MAME with -rompath build/<edition>/mame) and
        build/<edition>/zip/quizkof.zip. Untranslated entries keep the Japanese.
"""
import os, re, shutil, sys, zipfile
sys.path.insert(0, os.path.dirname(__file__))
import textbank as tb, entext, pairfont, uistr, codepatch, menugfx, titlegfx, crawlgfx, chaptergfx, howtogfx, titletext, hudgfx, attractgfx, softdip, contgfx, shopgfx, choicegfx, wingfx, mashgfx, joingfx, attackgfx, vsgfx, p2modegfx, slotgfx, profilegfx, tourneygfx, leftovergfx, drawgfx, soundpatch, creditgfx, creditlogo, jinglevol, numfix, darksoft

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'orig')
EDITIONS = ('localized', 'straight')
OUT = ZIP = None          # set per edition in main()
PAGE_LINES = 2           # dialogue box: 2 lines of 32 characters per page
ANSWER_CHARS = 15        # 16 would touch the next column's A-D label
FONT_END = 0xD5A          # codes below this are font tiles (level-1 set); pair tiles go into unused ones


def mame_name(f):
    base = f[:-4]; return base + '.' + base.split('-')[1]


def swap16(b):
    s = bytearray(len(b)); s[0::2] = b[1::2]; s[1::2] = b[0::2]; return s


def parse_entries(path, keyed=False):
    """'#NNNN' (or '#key' if keyed) header followed by 'Key: value' lines (or plain text lines)."""
    ents = {}; cur = None
    if not os.path.exists(path): return ents
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith(';'): continue
        m = re.match(r'#(\S+)\s*$', line) if keyed else re.match(r'#(\d+)\s*$', line)
        if m: cur = m.group(1) if keyed else int(m.group(1)); ents[cur] = []; continue
        if cur is not None: ents[cur].append(line)
    return ents


def wrap_pages(text, max_lines=None):
    pages = text.split('{page}')
    return '{page}'.join(entext.wrap(p.strip()) for p in pages)


def genre_tiers(d):
    """(genre, tier) -> list of question indices, from the picker table at 0x14334.
    The picker's block counter runs from the table count down to 0, so each tier has count+1 blocks of 16."""
    out = {}
    for g in range(10):
        o = 0x14334 + g * 16
        for t in range(4):
            n = (int.from_bytes(d[o + t*2:o + t*2 + 2], 'big') + 1) * 16
            b = int.from_bytes(d[o + 8 + t*2:o + 10 + t*2], 'big')
            out[(g, t)] = list(range(b, b + n))
    return out


def out_paths(edition):
    return (os.path.join(ROOT, 'build', edition, 'mame', 'quizkof'),
            os.path.join(ROOT, 'build', edition, 'zip', 'quizkof.zip'))


def main():
    global OUT, ZIP
    demo = '--demo' in sys.argv
    edition = 'localized'
    if '--edition' in sys.argv:
        edition = sys.argv[sys.argv.index('--edition') + 1]
        if edition not in EDITIONS: raise SystemExit('unknown edition %r (use %s)' % (edition, ' / '.join(EDITIONS)))
    if OUT is None: OUT, ZIP = out_paths(edition)
    d = bytearray(swap16(open(os.path.join(ORIG, '080-p1.bin'), 'rb').read()))
    qs = tb.read_questions(d); ds = tb.read_dialogue(d)
    # straight translation: one file per subject, translation/questions/STRAIGHT_<subject>.txt
    qdir = os.path.join(ROOT, 'translation', 'questions')
    qfiles = sorted(os.path.join(qdir, f) for f in os.listdir(qdir) if f.startswith('STRAIGHT_') and f.endswith('.txt'))
    tq = {}
    for fp in qfiles:
        part = parse_entries(fp)
        dup = sorted(set(part) & set(tq))
        if dup: raise SystemExit('%s: questions already translated elsewhere: %s' % (fp, dup[:10]))
        tq.update(part)
    loc = parse_entries(os.path.join(ROOT, 'translation', 'questions_localized.txt'))
    drafts = [i for i, lines in loc.items() if any(l.split(':', 1)[0].strip() == 'Status' and
                                                    l.split(':', 1)[1].strip() != 'ok' for l in lines)]
    if edition == 'localized': tq.update(loc)
    td = parse_entries(os.path.join(ROOT, 'translation', 'dialogue.txt'))

    # codes still needed by Japanese text that stays -> not available for pair tiles
    # (question slots the picker never reaches are filled below, so their Japanese is dropped too)
    reachable = {i for idx in genre_tiers(d).values() for i in idx}
    keep = set()
    for i, (q, a) in enumerate(qs):
        if i not in tq and i in reachable and not demo: keep.update(q); [keep.update(x) for x in a]
    for i, s in enumerate(ds):
        if i not in td: keep.update(s)
    reserved = set(range(0, 0x6C + 62 + 1))       # symbols/digits/Latin: may be used by fixed UI
    reserved |= set(entext.CMD_ARROWS.values())   # command arrows, written as plain ↑↗→↘↓↙←↖ in the text
    reserved |= set(range(0x343, 0x347))          # codes in table 0x202DE (How-to-play screen); purpose unclear, kept reserved
    # full-width symbols the English text uses directly ({jp:X}, e.g. arrows) must keep their tiles
    for fp in qfiles + [os.path.join(ROOT, 'translation', fn) for fn in ('questions_localized.txt', 'dialogue.txt', 'ui.txt')]:
        if os.path.exists(fp):
            reserved |= {entext.CHAR[m] for m in re.findall(r'\{jp:(.)\}', open(fp, encoding='utf-8').read())}
    free = [c for c in range(0x153, FONT_END) if c not in keep and c not in reserved]
    alloc = entext.PairAlloc(free)
    numfix.reserve(alloc)                  # four marker codes for runtime digits ({num})
    errors = []

    for i, lines in sorted(tq.items()):
        kv = dict((k.strip(), v) for k, v in (l.split(':', 1) for l in lines))   # Q, A (+ Src, Status: ignored here)
        try:
            qtxt = entext.wrap(kv['Q'].strip())
            ql = entext.encode_lines(qtxt, alloc)
            if len(ql) > 2: raise ValueError('question needs %d lines: %r' % (len(ql), qtxt))
            q = entext.join_lines(ql)
            ans = []
            for a in kv['A'].split('|'):
                al = entext.encode_lines(a.strip(), alloc)
                if len(al) != 1 or not 1 <= entext.visible_len(a.strip()) <= ANSWER_CHARS:
                    raise ValueError('answer must be 1-%d characters: %r' % (ANSWER_CHARS, a.strip()))
                ans.append(al[0])
            if len(ans) != 4: raise ValueError('need 4 answers')
            qs[i] = (q, ans)
        except (ValueError, KeyError) as e:
            errors.append('question #%04d: %s' % (i, e))

    for i, lines in sorted(td.items()):
        try:
            txt = wrap_pages(' '.join(l.strip() for l in lines))
            if '{page}' in txt and entext.CHAR['＃'] not in ds[i]:
                raise ValueError('{page} used, but the original has no page break (box may not page)')
            for pg in txt.split('{page}'):
                n = len(pg.split('\\n'))
                if n > PAGE_LINES: raise ValueError('page needs %d lines (max %d): %r' % (n, PAGE_LINES, pg))
            ds[i] = entext.join_lines(entext.encode_lines(txt, alloc))
        except ValueError as e:
            errors.append('dialogue #%04d: %s' % (i, e))
    numfix.apply(d, alloc)                  # dialogue digits as pair tiles

    tu = {}
    for k, lines in parse_entries(os.path.join(ROOT, 'translation', 'ui.txt'), keyed=True).items():
        tu[k] = lines[0] if lines else ''
    errors += uistr.apply(d, tu, alloc)
    codepatch.apply(d)
    softdip.apply(d)
    # graphics in C3/C4 (title logo also rewrites its tile map in the P ROM, so do it before the P ROM is saved)
    c3 = bytearray(open(os.path.join(ORIG, '080-c3.bin'), 'rb').read())
    c4 = bytearray(open(os.path.join(ORIG, '080-c4.bin'), 'rb').read())
    titlegfx.apply(d, open(os.path.join(ORIG, '080-c1.bin'), 'rb').read(), open(os.path.join(ORIG, '080-c2.bin'), 'rb').read(), c3, c4, edition)
    menugfx.apply(c3, c4, d)
    crawlgfx.apply(d, c3, c4)
    chaptergfx.apply(d, c3, c4)         # after uistr: copies the chapter subtitle tiles into its data blocks
    s1 = bytearray(open(os.path.join(ORIG, '080-s1.bin'), 'rb').read())
    titletext.apply(d, s1)
    hudgfx.apply(s1)
    hudgfx.apply_continue(s1)
    hudgfx.apply_banner(d, c3, c4)
    contgfx.check(d); contgfx.apply(c3, c4)
    shopgfx.apply_plates(d, c3, c4)
    choicegfx.apply(d, c3, c4)
    wingfx.apply(c3, c4)
    mashgfx.apply(c3, c4)
    joingfx.apply(c3, c4)
    joingfx.apply_wait(c3, c4)
    joingfx.apply_p1(d, c3, c4)          # P1 versions of both boxes, picked by side
    attackgfx.apply(d, c3, c4)
    profilegfx.apply(c3, c4)
    vsgfx.apply(d, c3, c4)
    p2modegfx.apply(d, c3, c4)
    p2modegfx.apply_card(d, c3, c4)
    attractgfx.apply(d, s1)
    creditgfx.apply(d, s1)                  # ending credits: names in brush lettering
    creditlogo.apply(d, c3, c4)             # ending credits: one more page, TRANSLATION BY + logo
    jinglevol.apply(d)                      # answer-jingle volume on MODE SELECT (left / right)
    tourneygfx.apply(d, c3, c4)
    leftovergfx.apply(d, c3, c4)
    drawgfx.apply(d, c3, c4)                # VS tie banner -> DRAW

    if errors:
        print('\n'.join(errors)); sys.exit(1)

    # slots the picker never reaches (#6048-6068, the tail of the bank) are never asked:
    # fill them with the smallest translated question so their Japanese needs no font codes
    size = lambda q: len(q[0]) + sum(len(a) for a in q[1])
    smallest = qs[min(tq, key=lambda j: size(qs[j]))]
    for i in range(len(qs)):
        if i not in tq and i not in reachable: qs[i] = smallest

    # real space use, before any demo filling: untranslated reachable slots keep their Japanese
    real_free = tb.POOL_END - tb.write_banks(bytearray(d), qs, ds)['end']

    if demo:
        # DEMO ONLY: fill every untranslated question slot with a translated question,
        # same genre+tier if possible, else same genre, else any.
        # Copies are chosen no bigger than the Japanese they replace where possible, so the pool doesn't overflow.
        gt = genre_tiers(d); slot = {}
        for (g, t), idx in gt.items():
            for i in idx: slot[i] = (g, t)
        done = sorted(tq)
        size = lambda q: len(q[0]) + sum(len(a) for a in q[1])
        orig = {i: size(q) for i, q in enumerate(qs)}
        k = 0
        for i in range(len(qs)):
            if i in tq or i not in reachable: continue
            g, t = slot.get(i, (None, None))
            pool = [j for j in done if slot.get(j) == (g, t)] or [j for j in done if slot.get(j, (None,))[0] == g] or done
            fit = [j for j in pool if size(qs[j]) <= orig[i]]
            pick = fit[k % len(fit)] if fit else min(pool, key=lambda j: size(qs[j]))
            qs[i] = qs[pick]; k += 1
        print('DEMO build: untranslated question slots filled with copies of translated ones')

    lay = tb.write_banks(d, qs, ds)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(ORIG):          # MAME names: 080-p1.p1, 080-c1.c1, ...
        if f.endswith('.bin'):
            shutil.copyfile(os.path.join(ORIG, f), os.path.join(OUT, mame_name(f)))

    c1 = bytearray(open(os.path.join(ORIG, '080-c1.bin'), 'rb').read())
    c2 = bytearray(open(os.path.join(ORIG, '080-c2.bin'), 'rb').read())
    for pair, code in alloc.map.items():
        if code: pairfont.put_tile(c1, c2, code, pairfont.pair_pixels(pair))
    howtogfx.apply(c1, c2)
    shopgfx.apply_banner(c1, c2)
    slotgfx.apply(d, c1, c2, c3, c4)        # also repoints two reel maps in d
    open(os.path.join(OUT, mame_name('080-p1.bin')), 'wb').write(swap16(d))
    open(os.path.join(OUT, mame_name('080-c1.bin')), 'wb').write(c1)
    open(os.path.join(OUT, mame_name('080-c2.bin')), 'wb').write(c2)
    open(os.path.join(OUT, mame_name('080-c3.bin')), 'wb').write(c3)
    open(os.path.join(OUT, mame_name('080-c4.bin')), 'wb').write(c4)
    open(os.path.join(OUT, mame_name('080-s1.bin')), 'wb').write(s1)
    m1 = bytearray(open(os.path.join(ORIG, '080-m1.bin'), 'rb').read())
    soundpatch.apply(m1)                    # quieter right-answer jingle
    jinglevol.apply_m1(m1)                  # QUIET / ORIGINAL copies of the jingle
    open(os.path.join(OUT, mame_name('080-m1.bin')), 'wb').write(m1)

    print('%s edition: questions translated %d (%d localized replacements%s), dialogue %d'
          % (edition.upper(), len(tq), len(loc) if edition == 'localized' else 0,
             ', %d still draft' % len(drafts) if edition == 'localized' and drafts else '', len(td)))
    print('pair tiles used %d, free left %d' % (len(alloc.map) - 1, len(alloc.free)))
    print('text pool: dialogue table 0x%x, question table 0x%x, end 0x%x (%d bytes free)'
          % (lay['dtable'], lay['qtable'], lay['end'], tb.POOL_END - lay['end']))
    print('text pool, real use (untranslated text kept as Japanese): %d bytes free%s'
          % (real_free, '' if not demo else '  [the demo figure above counts filler copies instead]'))
    os.makedirs(os.path.dirname(ZIP), exist_ok=True)
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(OUT)): z.write(os.path.join(OUT, f), f)
    print('-> %s' % OUT)
    print('-> %s%s' % (ZIP, '  (%s, DEMO build)' % edition if demo else '  (%s)' % edition))
    if OUT == out_paths(edition)[0]:
        darksoft.make(edition)              # Darksoft multi-cart folder next to the MAME files


if __name__ == '__main__':
    main()
