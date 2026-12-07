# To-do

## Next
- [ ] Translation workflow: tag all 6069 questions K / C / R (sample: script/sample_tagged.txt, ~34% R)
- [ ] Review priority (user, 2026-12-04): the localized replacements are reviewed batch by batch; the STRAIGHT_
      files are reviewed later. Reviewed so far: STRAIGHT_games.txt #1696-#1795.
- [ ] Localized Games policy (decided 2026-12-04): 106 of 400 Games questions are Dragon Quest. Keep DQ I-IV /
      general DQ ones a Dragon Warrior player could answer; replace DQ V/VI, Torneko and Japanese-only details,
      and thin the tier-2 run #1977-#2022 (46 DQ in a row) to about half. Replacements favour series that are
      scarce in the category (Zelda, Sonic, Mortal Kombat, Castlevania, DKC, Mega Man...), not more Mario.
      Naming: keep "Dragon Quest" and its Japanese-version names (not "Dragon Warrior"/Ragnar/Taloon).
- [ ] Translate questions block by block (translation/questions/STRAIGHT_<subject>.txt = straight translation of every question); replacements
      go in translation/questions_localized.txt with Src: + Status: draft/ok for review
- [ ] Localized Movies tiers 2-4 (user, 2026-12-05): add Star Trek replacements (films/TV before 1995), spread by
  difficulty since tiers are adaptive levels (docs/TECHNICAL.md): e.g. "Khaaan!" (Star Trek II), Kirk's middle name
  Tiberius, Picard / Data (TNG), Klingon homeworld. Lit/History #3095 (Blish "Uchuu Daisakusen" = Star Trek) -> R.
- [ ] Play-test the new dialogue in place: chapters 2-4, the Colosseum and the endings (all 6 characters), the
      character profile database (#0875-#1229, how is it reached?), the command-input quiz (#0997-#1021), VS win
      quotes with move hints (#1230-#1239). Rendering checked by swapping them into the first message box only.
- [ ] Names to confirm: the villain scientist キューリッチ = "Kyurich", his machine グランマー = "Granmar";
      the Ryo/Robert fence pun (#1267-1268) is localized, not literal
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
- [ ] Identify the level-2 kanji tiles 0xD60+ (unmapped codes in the dumps)
- [ ] Gold amounts use full-width digits ("200" looks wide) — maybe swap to pair-tile digits

## Graphics (pre-drawn text)
- [ ] NEXT (user request 2026-12-06): the blue attack-bar labels on both sides of the fight screen (see
      images/SPECIALS.png; a meter/timer that fills up to the special move). Six labels per side, top to bottom:
      必殺技 Special Move, ジャンプ攻撃 Jump Attack, 大キック Heavy Kick, 大パンチ Heavy Punch, 小キック Light Kick,
      小パンチ Light Punch. Find whether they're sprites or fix tiles (VRAM dump on that screen), then redraw.
- [ ] Genre name plates 0-9 in the shopgfx.py frame table (genre select after buying it, slot reels?); the slot
      machine (CHANCE) reels show genre / difficulty / choices in Japanese
- [ ] NEXT (user request 2026-12-06): the Player 2 join box. OK / 途中参加 labels (decided: the 2-player OK/途中参加 box becomes "P2 START!" or "P2 JOIN IN!"), slot-machine reels (スポーツ, 難易度...), shop menu labels

## Release
- [ ] Patch format (per-file xdelta/IPS for the MAME set; .neo for MiSTer/Darksoft?)
- [ ] README with patching instructions; test on other emulators / hardware

## Done
- [x] Chapter card headings "Chapter One:" .. "Final Chapter:" (chaptergfx.py), how-to-play STICK label
      (howtogfx.py), title-screen text line (titletext.py),
      quiz HUD 正解率 -> CORRECT and question banner 第N問 -> "ROUND N", continue countdown -> CONTINUE? (hudgfx.py);
      #0646 痴漢の親父 now "A creepy old man"; opening crawl lettering emboldened
      with a dark outline (crawlgfx.py); attract-mode text page (attractgfx.py); MVS soft dip menu in English
      (softdip.py); continue fighter select (contgfx.py); item shop plates, banner, GOLD (shopgfx.py) — 2026-12-06
- [x] Story choice labels (choicegfx.py), YOU WIN banner (wingfx.py), MASH! card (mashgfx.py), tighter two-digit
      round numbers (hudgfx.py) — 2026-12-07
- [x] Text format decoded, full Japanese dump (script/questions_jp.txt, script/dialogue_jp.txt)
- [x] Lossless round-trip of both text banks (tools/textbank.py), relocatable combined text pool
- [x] Pair-tile English rendering, build pipeline, proof of concept in MAME
- [x] Genre/tier structure (0x14334) and answer shuffle understood
- [x] Demo slice (2026-12-04): dialogue 0-759 + item messages, 88 questions, chapter titles, gold message;
      `tools/build.py --demo` fills untranslated question slots with translated ones (demo only!)
- [x] Chapter 1 card fix (title overran into code at 0x4D68); card hold 4 s, input locked 2 s (codepatch.py)
- [x] How-to-play screen text (ui.txt howto1-3)
- [x] All 1318 dialogue strings translated (2026-12-04); command arrows ↑↗→↘↓↙←↖ = game tiles 0x1A4-0x1AB
- [x] Two editions: build.py --edition localized|straight (questions_localized.txt overrides)
- [x] Attract-mode story crawl (crawlgfx.py, translation/crawl.txt)
- [x] Title logo QUIZ / KING OF / FIGHTERS (titlegfx.py)
- [x] Quota-clear banner QUOTA CLEAR! / BANZAI! (menugfx.py)
- [x] Mode select items STORY / VS QUIZ (menugfx.py) — other lists after 0x69AE8 may be more menus to redraw
