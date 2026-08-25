# DECREE — RACE ARMOUR IDENTITIES & MOUNTS (2026-08-24)

Caleb's order (8/24): all race variants, unique armour per race that suits them, researched online
first. Tegnar mounts = larger horses. Lizard mount = council's call under his grant.
**Caleb approved the full package 8/24 morning: "those all sound good keep going."**

The full research stands at `analysis/race_armor_research.md` (the binding detail — armour
languages, reference anchors, per-race NEVER-borrow fences, mount specs). This decree records what
is now LAW and what his approval settled. Where this decree conflicts with the 8/18 synthesis,
this decree wins; ROSTER_PLAN_2026-08-19 still governs the human blocs.

## SETTLED BY HIS APPROVAL
1. **Lizardmen: "iron is a rank."** Bog iron only, Sunscale elite only; the lizard ladder tops out
   lighter-armoured than the human one. Balance statement as much as art.
2. **Horde inversion: goblins wear dwarf gear that FITS; orcs wear gear that DOESN'T.** Goblins
   read better-equipped than orcs — approved knowingly.
3. **Vespera's western undead cap at t2** ("no rank" ideology: t1 + one alternate t2, no t3).
   Flavor faction, not a full third undead army, unless he later reverses.
4. **Fen-drake = quadruped monitor** (horse-clone: 3/5 leg, splayed track, level neck, wedge head,
   tail_01..04 mass behind the rider, dorsal scutes; withers 1.15m; no barding ever). Bipedal
   raptor rejected on ur-donor economy — one asset must not cost four.
5. **Tegnar heavy horse = ×1.30 linear + destrier reproportion** (withers 2.08m, deep chest,
   thick cannons, big level-carried head, broad hooves; t3 five-part lamellar barding). BUILT LAST
   of the mount clones — it amplifies the two dimensions his first horse failed on; measure barrel
   depth + chest round before any render.

## LAWS CARRIED INTO EVERY RACE BUILD
- The five armour languages + the separation table (research §5) are binding; each race's
  NEVER-borrow fence is a hard gate. The one collision to police: horde SLAB vs Tegnar BANDS.
- Grips are master data (8/24 ruling): any race weapon of a human armory class inherits Caleb's
  grip verbatim. **Tegnar exception: oversized weapons cannot inherit unscaled — Tegnar grips are
  placed fresh ONCE and become that race's master data, same law one level down.**
- The hunch law (pose → bake mesh → Apply Pose as Rest), tone-match, sheet-serves-the-model,
  no procedural geometry, floating-weapon law (BVH surface at the fist, angles kept), 44px read
  is the acceptance instrument, texture ≤1MB per blend.
- Horde and Tegnar are gated by the vertical-slice retarget proof before roster depth (the
  skeleton already passed its gate 8/24 — the recipe is proven).

## BUILD WAVE — SEQUENCED BY THE FEASIBILITY AUDIT (analysis/race_build_feasibility.md)
**Headline: 128 armory pieces (undead 34 / orc 29 / goblin 29 / lizard 36) already exist attached
to nobody — Wave 0 is WIRING, not modelling. Only Tegnar is a real build.**
- **Wave 0, zero new geometry**: goblin config FIRST (only race body with no config — invisible to
  gates today) · arm/grip/clip/render orc, lizardman, goblin on the proven arm_undead_skeleton.py
  template · attach the 128 pieces via config armour blocks + tone pass · every piece checked
  against its race's armour LANGUAGE (research §§1-3) — wiring does not waive the identity gates.
- **Wave 1, Tegnar**: body at armature_scale 1.3547, NO rest surgery (retarget is free — object
  scale carries the clips; goblin 0.70 is the proof) · lamellar language · grips placed fresh ONCE
  = Tegnar master data · heavy horse LAST with a rider-knee-vs-barrel gate (the +15% barrel puts
  knees 22mm INSIDE on current numbers — nothing gates it today).
- **Grip rungs (feasibility)**: (1) verbatim where rest bones bit-identical AND geometry identical
  — all three race shields are the SAME mesh as the human's, so his existing shield placement
  solves undead+horde+shared; (2) fraction-of-length transfer otherwise; (3) his hand for new
  classes only. Orc/goblin forfeited rung 1 (hunch rewrote their rest bones) — rung 2 for them.
- **Riskiest item (DA)**: the race-derivation pipeline stages are dead code; no gaze/torso-pitch/
  foot-slide gates exist; the goblin fork is 15 files/zero reuse. RULING ADOPTED: Wave 0 runs with
  NO pipeline refactor (three signed bodies must not move); the generalisation budget is spent
  once, on Tegnar, where nothing approved can break; the three missing gates land as new rows then.
- 714mm Tegnar stride vs unchanged RTS move speed + the 64×128 sprite cell can't hold an 8-ft
  figure at human px/metre — flagged to the deferred D1 renderer decision, not blocking.

## RECORD
Research: analysis/race_armor_research.md (52KB, 8/24 00:52, survived the overnight API outage).
Feasibility: analysis/race_build_feasibility.md (rerun in flight when this was written).
Approvals: Caleb, 8/24 morning, in-session. Actionables tracked in CHARACTER_PIPELINE_TODO.md.
