# To-do

## Next
- [ ] Translation workflow: tag all 6069 questions K / C / R (sample: script/sample_tagged.txt, ~34% R)
- [ ] Translate questions block by block (questions.txt = straight translation of every question); replacements
      go in translation/questions_localized.txt with Src: + Status: draft/ok for review
- [ ] Dialogue 760-1289 (chapters 2-4, endings) — 0-759 and 1290-1317 done
- [ ] Text pool space — measured 2026-12-04: NOT a blocker. English with pair tiles is the same size as the
      Japanese (questions x1.00, dialogue x1.01); original Japanese leaves 18.3 KB free, full English projected
      ~462 KB of the 484 KB pool (~20 KB spare). "558 bytes free" was the demo filler (build now also prints the real
      figure). Watch the real figure as replacements come in; reserves if needed: move the dialogue pointer table
      (5 KB) to the 0xFF block at 0x20B24, drop line padding (~16 KB, needs decoder changes), 4 KB at 0x3B002.
- [ ] Pair tiles: ~1700 distinct pairs projected for the full text vs 3075 font codes once all Japanese is gone.
      Partial non-demo builds run out (untranslated Japanese holds its kanji codes) — use --demo until most text is done.
- [ ] Remaining 16-bit "UI strings" in the program (tools/uistr.py has chapter titles + gold message);
      inventory the rest (name lists at 0xBD48, shop/genre reels, etc.). NB: any such table we don't know about
      loses glyphs silently, because build.py hands its codes to pair tiles (seen: 移 on the How-to-play
      screen). Tables may hold codes with a stride (0x202A2 was stride 6), so search masked/strided.
- [ ] How-to-play screen: orange レバー label is art in font tiles 0x343-0x346 — redraw as "Stick"/"Lever"?
- [ ] Identify the level-2 kanji tiles 0xD60+ (unmapped codes in the dumps)
- [ ] Gold amounts use full-width digits ("200" looks wide) — maybe swap to pair-tile digits

## Graphics (pre-drawn text)
- [ ] 第一章 chapter cards,
      正解率 / OK / 途中参加 labels, slot-machine reels (スポーツ, 難易度...), shop menu labels, 勝ち banners

## Release
- [ ] Patch format (per-file xdelta/IPS for the MAME set; .neo for MiSTer/Darksoft?)
- [ ] README with patching instructions; test on other emulators / hardware

## Done
- [x] Text format decoded, full Japanese dump (script/questions_jp.txt, script/dialogue_jp.txt)
- [x] Lossless round-trip of both text banks (tools/textbank.py), relocatable combined text pool
- [x] Pair-tile English rendering, build pipeline, proof of concept in MAME
- [x] Genre/tier structure (0x14334) and answer shuffle understood
- [x] Demo slice (2026-12-04): dialogue 0-759 + item messages, 88 questions, chapter titles, gold message;
      `tools/build.py --demo` fills untranslated question slots with translated ones (demo only!)
- [x] Chapter 1 card fix (title overran into code at 0x4D68); card hold 4 s, input locked 2 s (codepatch.py)
- [x] How-to-play screen text (ui.txt howto1-3)
- [x] Two editions: build.py --edition localized|straight (questions_localized.txt overrides)
- [x] Attract-mode story crawl (crawlgfx.py, translation/crawl.txt)
- [x] Title logo QUIZ / KING OF / FIGHTERS (titlegfx.py)
- [x] Quota-clear banner QUOTA CLEAR! / BANZAI! (menugfx.py)
- [x] Mode select items STORY / VS QUIZ (menugfx.py) — other lists after 0x69AE8 may be more menus to redraw
