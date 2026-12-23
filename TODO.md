# To-do

## Next
- [x] Translation workflow: tag all 6069 questions K / C / R (sample: script/sample_tagged.txt, ~34% R)
- [x] Review priority (user, 2026-12-04): the localized replacements were reviewed batch by batch. A separate
      STRAIGHT_ review pass was dropped (user, 2026-12-21). Reviewed so far: STRAIGHT_games.txt #1696-#1795.
- [x] Localized Games policy (decided 2026-12-04): 106 of 400 Games questions are Dragon Quest. Keep DQ I-IV /
      general DQ ones a Dragon Warrior player could answer; replace DQ V/VI, Torneko and Japanese-only details,
      and thin the tier-2 run #1977-#2022 (46 DQ in a row) to about half. Replacements favour series that are
      scarce in the category (Zelda, Sonic, Mortal Kombat, Castlevania, DKC, Mega Man...), not more Mario.
      Naming: keep "Dragon Quest" and its Japanese-version names (not "Dragon Warrior"/Ragnar/Taloon).
- [x] (2026-12-21) All 6,048 askable questions translated in both editions; full builds work (localized 20,176 bytes
      of text pool free, straight 6,822: keep rewordings short)
- [x] Translate questions block by block (translation/questions/STRAIGHT_<subject>.txt = straight translation of every question); replacements
      go in translation/questions_localized.txt with Src: + Status: draft/ok for review
- [x] Localized Movies tiers 2-4 (user, 2026-12-05): add Star Trek replacements (films/TV before 1995), spread by
  difficulty since tiers are adaptive levels (docs/TECHNICAL.md): e.g. "Khaaan!" (Star Trek II), Kirk's middle name
  Tiberius, Picard / Data (TNG), Klingon homeworld. Lit/History #3095 (Blish "Uchuu Daisakusen" = Star Trek) -> R.
- [x] Story play-through in MAME (2026-12-21, auto-play with screenshots, localized build): all 6 characters from the
      start to the credits incl. the endings; map events, shops, items, fight quizzes, command/mash/spot/slot quizzes.
      Found and fixed: double space in "<name> got" for Robert/Haohmaru/Nakoruru; Ryo's Ko-Ou Ken / Ko-Hou and
      Nakoruru's Amube Yatoro spelled two ways.
- [x] Checked in place (2026-12-21): VS win quotes with move hints #1230-#1239, all ten in MAME (the four boss quotes
      forced during a VS win); Geese's hint "Gauge lit:" -> "Gauge lit up:" (odd length left a double space). (Character profiles #0875-#1229 checked in place by the user; the command-input quiz #0997-#1021 checked in the story play-through.)
- [x] Names confirmed by the user (2026-12-21): the villain scientist キューリッチ = "Kyurich", his machine グランマー = "Gran-Mar";
      the Ryo/Robert fence pun (#1267-1268) is localized, not literal
- [x] Text pool space — measured 2026-12-04: NOT a blocker. English with pair tiles is the same size as the
      Japanese (questions x1.00, dialogue x1.01); original Japanese leaves 18.3 KB free, full English projected
      ~462 KB of the 484 KB pool (~20 KB spare). "558 bytes free" was the demo filler (build now also prints the real
      figure). Watch the real figure as replacements come in; reserves if needed: move the dialogue pointer table
      (5 KB) to the 0xFF block at 0x20B24, drop line padding (~16 KB, needs decoder changes), 4 KB at 0x3B002.
- [x] Pair tiles: ~1700 distinct pairs projected for the full text vs 3075 font codes once all Japanese is gone.
      Full builds fit since all questions are translated (2026-12-21); --demo is no longer needed.
- [x] Leftover 16-bit "UI strings" in the program: scanned the whole P ROM (kana-heavy runs, strides 2-8, original
      vs built) — 2026-12-07. Only one real list was left: boss names at 0xBD48 (no reader found, translated
      anyway in ui.txt). Still worth a look during the endings play-test, since a table we don't know about loses
      its glyphs silently (its codes become pair tiles).
- [x] Identify the level-2 kanji tiles 0xD60+: read from the font as needed (sprview.py), all questions done
- [x] Gold amounts in pair-tile digits with " gold!" glued on, no stray spaces for even/odd names, single and "& co." (2026-12-21)
- [x] Numbers in dialogue ({num}: quotas, life, damage) in narrow pair-tile digits (numfix.py); checked in MAME
      (damage, quota, boss life) and simulated for every {num} line — 2026-12-22

## Graphics (pre-drawn text)
- [ ] Old Japanese graphics still in the ROM but with no known use (title logo, story text, VS names, slot reels, attack
      bar, genre plates, bouts, chapter headings, fonts; tile ranges in docs/TECHNICAL.md): watch for them in play
- [x] BOUT 2 / FINAL BOUT checked in MAME (VS match split 1-1 into a final bout) — 2026-12-22
- [x] Join box said "P2 PRESS START!" on player 1's side when player 2 plays alone: P1 versions of the join and
      please-wait boxes, picked by side (joingfx.apply_p1) — 2026-12-22
- [x] Leftover texts: RETURNING TO STORY / START OVER / CONTINUE appear after a challenger's VS match in a story
      game (found by the user); unused list slots now get blank tile 0xDFCB instead of the 0xFF end mark (stale
      tiles showed there), checked in MAME (AES). Sprite CONTINUE? seen. Boss names in the name bar: never seen,
      probably unused — 2026-12-22
- [x] VS tie banner: DRAW (drawgfx.py); full audit of sprites and backgrounds for leftover Japanese — 2026-12-11
- [x] Tournament table and banners: MATCH 1 / MATCH 2 / SEMIFINAL / FINAL (tourneygfx.py) — 2026-12-10

## Ideas for later (user, 2026-12-11)
- [x] Credits: TRANSLATION BY + the HornHeaDD logo as one more page after PRESENTED BY SAURUS (2026-12-21,
      tools/creditlogo.py; logo cut from images/DDlogo.jpeg by tools/creditlogofit.py -> font/credit_logo.png).
- [ ] Credits: thanks to the testers, once testing is finished (names from the user). Found: not a scroll but timed pages of
      fix-layer records, each page its own routine (0x1F400-0x1FB10, see TECHNICAL.md); a new page means a new
      routine + records. The font has A-Z, digits, ! and a middle dot.
- [x] (Superseded 2026-12-21: these blocks turned out to be asked already, see genre_tiers; all translated.)
      Restored questions (after General Knowledge is done): 661 complete original questions the game never asks,
      in 40 blocks, one after each genre tier (16 each, e.g. #0320-#0335; the last, #6032-#6068, has 37). Raising a
      tier's block count in the picker table (0x14334) by one makes it use the block after it, so +16 questions per
      tier. More than one extra block per tier means renumbering. A block's 16 questions must all be translated
      first. 7 of the 661 repeat questions the game already asks. Check first: text space (~20 KB free in the
      localized edition), whether the game tracks asked questions by tier size, then a MAME test.
- [x] Flashier menu text: MODE SELECT (STORY / VS QUIZ / PROFILES) and LEVEL SELECT (EASY / NORMAL / HARD / MVS)
      now bold; the user chose bold over italic, outlined and brush from a mockup.

## Release
- [x] Patch format: one xdelta per changed MAME file per edition (tools/mkpatch.py -> release/<edition>/, verified by
      applying back); Darksoft / .neo made from the patched set with darksoft.py / mkneo.py --src — 2026-12-22
- [x] README: patching instructions written (2026-12-22), reviewed by the user 2026-12-23; released as 1.0 (patches only) 2026-12-23; test on other emulators / hardware (FinalBurn Neo, the .neo on MiSTer and NeoSD / NeoSD Pro, and the BackBit confirmed working by the user, 2026-12-22. Darksoft multi-cart: both editions
      confirmed working on real hardware by the user, 2026-12-22)

## Done
- [x] Answer-jingle volume OFF / QUIET / NORMAL / ORIGINAL with left / right on MODE SELECT, saved (jinglevol.py)
- [x] Ending credits: the names in brush lettering, headings in the original font (creditgfx.py)
- [x] Console mode: up to 8 s of black screen before the attract sequence (warning page timer restored from
      backup RAM mid-count); the page now redraws itself (attractgfx.py)
- [x] Right-answer jingle (sound 0x68) about 24% quieter, same notes and fade (soundpatch.py)
- [x] Chapter card headings "Chapter One:" .. "Final Chapter:" (chaptergfx.py), how-to-play STICK label
      (howtogfx.py), title-screen text line (titletext.py),
      quiz HUD 正解率 -> CORRECT and question banner 第N問 -> "ROUND N", continue countdown -> CONTINUE? (hudgfx.py);
      #0646 痴漢の親父 now "A creepy old man"; opening crawl lettering emboldened
      with a dark outline (crawlgfx.py); attract-mode text page (attractgfx.py); MVS soft dip menu in English
      (softdip.py); continue fighter select (contgfx.py); item shop plates, banner, GOLD (shopgfx.py) — 2026-12-06
- [x] Story choice labels (choicegfx.py), YOU WIN banner (wingfx.py), MASH! card (mashgfx.py), tighter two-digit
      round numbers (hudgfx.py), P2 PRESS START! join box in brush lettering (joingfx.py),
      attack-bar labels incl. Player 2 side (attackgfx.py), VS names / BOUT banners / READY GO! (vsgfx.py),
      P2 PLEASE WAIT box, P2 STORY / VS QUIZ choice and NEW CHALLENGER! card (p2modegfx.py)
      — 2026-12-07
- [x] Shop genre plates, sword fighters' SLASH bars, second MASH! frame, Slot Quiz reels (slotgfx.py) — 2026-12-07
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
