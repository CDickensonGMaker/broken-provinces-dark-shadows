# HANDOFF — 2026-08-24 night (session limit)

State of the five-race build day. Next session: read this + the memory handoff, check the three
in-flight results in production\blender_notes.md (agents ledger there), then resume the QUEUE.

## DONE TODAY (all staged in production\human_review_scene.blend, his live review scene)
- All FIVE race ladders complete: humans 29 configs · undead 13 (arrows planted) · horde 28 ·
  lizardmen 9 · Tegnar 9. Blocks: humans y<=0 · undead y8+ · horde y16+ · lizard y24+ · tegnar y32+.
- Palm-frame grip law proven + wired (grip_law.py, PALM_GRIPS_MASTER.json); his placements
  everywhere, scale-normalized; floating-weapon law; fist gate re-pointed to palm datum.
- Tegnar: Frazetta rework (pug face, 4-step black skin, barbarian helm), +20% (2.9261m,
  horse ×1.56), his hand-placed sabre = locked master (tegnar_war_sabre_grip.json).
- Helmets rebuilt (orc box, goblin kettle, undead spangenhelm, Pallbearer crest).
- Posing pass: 79 figures in his approved stances (0.00 gate); clipping zeroed; orc/goblin
  retargeted idles exist (HE_sword_idle_orc / HE_shoulder_idle_goblin in the scene).
- fen-drake + Tegnar heavy horse built; mounts contract survives rescale (drake_seat.json).
- Roster/.tres side is OWNED by the caleb-de session — display names decreed in
  war_room\synthesis.md §II (Tugan Rider, Span-Lord, Devourer's Guard, Pit-Born, Pallbearers,
  Vespera's Freed; spelling Tegnar; undead flag BONE). Model IDs unchanged. Do not edit
  battle_system\data\regiments\*.tres from the model window.

## IN FLIGHT AT HANDOFF (3 agents; they save incrementally; check ledgers for their reports)
1. HORDE SHIELDS + RIDERS: crude wooden war-painted shields (orc big/battered, goblin tidy
   wicker) + wolf (goblin) and boar (orc) mount clones + riding units per the riders law.
2. UNDEAD/LIZARD/TEGNAR RIDERS: skeleton cavalry on undead horse, drake rider (low seat),
   Tegnar on heavy horse; + propagates his sabre master into tegnar_units.blend source.
3. HORDE CARRIAGE REBAKE: his hand-placed orc carriage (production\orc_carriage_master.json,
   LOCKED — hunch + arm) becomes the horde base; swings rebased as per-frame deltas (arcs
   unchanged); goblins get his deltas through their rest divergence; 30 figures + sources.

## THE QUEUE (his priority order)
1. Personality layers per race — showcase comes AFTER these (his order). Specs in memory
   bp-horse file: undead = zombie LEGS + human arms/torso, slowed (RECON zombie clips bind
   zero-retarget); lizard = additive tail_01..04 wiggle; goblin = attack hop; orc = planted +
   war-cry intro beat (his carriage rebake is the base; YELL AUDIO = game-side, flagged to
   roster window); Tegnar = orc power + confident one-hand horsemanship. HUMAN CLIPS ARE
   IMMUTABLE TRUTH — race-prefixed derived copies only, gated vs source.
2. THE SHOWCASE: all five armies animated at once in his window (after personalities).
3. Two RECON zombies -> undead roster, medieval re-dress (queued behind rider wave, same blend).
4. Per-race ARMY LIBRARY blends ("save them as their own individual army libraries").
5. Unique SIEGE WEAPONS per race (needs a design pass — war room).

## HIS OPEN VETOES / EYE ITEMS
+20% Tegnar (ref human staged beside him) · Tegnar 44px head = dark blob w/ pale face (nature of
black skin) · orc face variants cost (+434 tri/variant, 2 new painted cells) · goblin spear reads
as pike (1.55x height) · lizard attack hold unauthored (his hand) · round-shield master wants ONE
placement from his hand · lizard belt cuts tail root (20mm edge raise, needs his nod) · pavise
cants 50° on idle (his placement was authored on prime guard) · Vespera needs one new cloth piece
to vary more · greatsword 22mm vs register · musketeer t3 under-dressed · greave 9mm asymmetry ·
drake needs own Death clip · undead horse rotation-channel hoof sink ~6% · tack/stirrups re-run
vs his new seat + stale rein station · review scene carries ~13MB duplicate old sheets · unit
cavalry blends still have A-pose left arm (rein fix is scene/build-tool only) · D1 renderer
decision now urgent (8-ft figure vs 64x128 cell).

## LAWS MADE TODAY (memory files exist for each)
grips-are-master-data-variants-inherit · one-library-one-placement-all-races (+ IMMUTABLE
amendment) · save-as-you-go · palm frame = cross-race grip datum · riders law (human cavalry
masters, scaled) · variants law (2-3 looks per unit) · floating weapons snap to fist, angles kept
· renders/staging show shipping pose · EA five-faction scope (Human+Undead cut superseded).
