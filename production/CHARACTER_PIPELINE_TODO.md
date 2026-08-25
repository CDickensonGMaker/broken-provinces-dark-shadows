# Character Pipeline — Working Tracker
Decree: `war_room/synthesis.md` (2026-08-18). Analyses in `war_room/analysis/`.

## Ruled by Caleb 2026-08-18
- **D1 renderer fence: DEFERRED by Caleb** — "just make the models for now and ill worry
  about that stuff later." Build models; no sprite-contract work yet; keep flat-side-view
  silhouette bench checks (cheap insurance either way).
- **D2 musket slots: race-flavored replacements ADOPTED** — undead Necromancer's Aides,
  horde Stone Hurler crew, lizardmen none (behemoth is the power pick); musket is a
  human-exclusive identity unit.
- **D3 MVP cut list: ADOPTED.**

## Still awaiting Caleb
- [ ] Fen drake vs true bipedal raptor (Tegnar-class exception) — not blocking

## In flight
- [ ] Human spearman template — built; UV-alignment + hair fix pass running (live window)
- [ ] BODY SKINS — ALL RACES sheet — Caleb generating from provided prompt

## Queue — RE-ORDERED by Caleb 8/18: "one of each race type first... and than well give each one a weapon and start like that"
**Race-proof lineup wave (one armed representative per race, THEN roster depth):**
- [x] 1. Human spearman + spear — **PASSED Caleb's eye 8/18** ("looks like a basic milita
      unit"); one defect: spear tip 180° flipped — fix dispatched. 608 tris, kettle helm
      (pith-helmet donor; sheet only has nasal helms — his call open), Mosin-rod spear.
- [x] 2. Skeleton warrior — **DONE 8/18**, saved in `undead_army_units.blend` beside the human.
      434 tris, bare skull (helm would hide the palest identifying element; rusted nasal helms
      go to the undead LINE tier instead). Shrink measured: forearm 0.62 · shin 0.69 · neck
      0.63–0.67 · waist 0.64 · chest 1.02 kept · head 1.08. **UV hash identical to the human,
      0/958 loops differ — the recipe is proven.** Replacement agent caught the prior agent's
      false claims: the ivory slab was never shrunk (110px, 12 skull polys sampling it, incl. a
      FRONT-facing jaw poly) and the waist was never shrunk at all. Both fixed by measurement.
      Open for his eye: flat untextured forearms/hands (the 70-degenerate-UV consequence), a
      small dark diamond on the crown, shins milder than the architect's spec, skull-vs-helm.
- [x] 3. Orc bruiser — **DONE 8/18**, `horde\horde_units.blend`. 440 tris (434 body + 6 tusk),
      counts invariant, shoulder mass 1.336× human, height 1.871m, 231/263 verts moved (max
      132.5mm). Bare-headed deliberately (a helm fills the neckless notch the trapezius edit
      creates, and the green tusked face is his only large area of race colour). Set 1 Iron
      Spike, green recoloured to (84,107,60) because the sheet's orc cells are olive (R>G).
      Tusks are a separate 6-tri object bone-parented to Head so the count gate survives —
      3 tris each, because a flat 2-tri tusk vanishes edge-on in the sprite side view.
      **0 degenerate-UV polys** — gave them real cylindrical islands, hash moved to `73a006a5`.
- [x] **RETARGET GATE — PASSED, but the prescribed method was WRONG.** See RECIPE §3a: rest-pose
      rotation adds only +1.7° (deformation is `pose @ rest⁻¹` — changing rest CONJUGATES, it
      doesn't ADD) and drove gaze to −66°. The working method is pose → bake mesh → **Apply Pose
      as Rest Pose**, which holds +16° on every frame with zero new foot slide, grips within
      3.5%, and gaze LEVELER than the human. **Horde roster unblocked; no clip needs fixing.**
- [x] 4b. Skeleton limb fix + **half-rotted revenant** — DONE 8/18. Forearms 0.50 shaft / 0.90
      elbow, shins 0.50 / 0.92 knee, femur 0.55, real bone-strip islands (paired radius+ulna,
      composited tibia+fibula), tone-matched within 0.85/channel, 0 degenerate polys. Revenant
      at x=+3.0: right arm + left thigh restored to donor flesh width (shaft radius 0.0389–0.049
      vs the bare left's 0.0194–0.0245), advanced-decay face from RECON's zombie atlas.
- [ ] 4. Lizardman spearman + bone spear (snout + tail_01..04)
- [x] 5. HORSE + UNDEAD HORSE — **DONE 8/18** → `D:\Projects\Asset COllector\mounts\`
      (`bp_mounts.blend`, `exports\horse.glb` 633KB + `undead_horse.glb` 636KB, README,
      contact sheet, re-runnable `tools\`). Both **796 tris / 400 verts**, withers 1.561m,
      **28-bone shared rig** (spine 6, tail 4, legs 4×4, root, body), 0 n-gons, 0 unweighted,
      weights exactly 1.0. Clips Idle/Walk/WalkSlow/Run/Death. One 256×512 atlas, 228KB
      embedded; **colourway swap is a pure V offset of 0.125, rows 5/6/7 reserved for
      wolf/boar/drake.** Conventions: forward −Y up +Z in Blender, origin at ground centre,
      **rider seat (0.000, +0.071, +1.513)** identical on both.
      Method kept from the first attempt: donor verts moved by a measured deformation field,
      the same field applied to rest bones, baked location channels corrected through the
      field's local Jacobian — so the CC0 clips survive turning a cow into a horse.
      **Five defects the crashed agent never reported, all fixed:** world bbox was scaled 5.4×
      (stale `matrix_basis` from zeroing `matrix_world` while the parent armature still held
      its own) · the "barcode" was DUTY CYCLE not contrast (equal-width pale/dark bands are a
      zebra at any tone — bone now owns ~75% of the area with narrow score lines) · the stripes
      weren't even from the ribcage (donor `Shoulders` group was being sent to the head/neck UV
      column) · belly clearance was 0.926m not the claimed 0.787m · **both GLBs contained all
      10 actions** (`use_selection` limits objects, NOT actions — shared bone names mean each
      mount shipped the other's clips).
      Soft spots left for his eye: head is slab-sided and slightly bovine head-on; chest depth
      0.71m vs a real horse's ~0.78m; undead ribs converge into a chevron at the neck join
      (invisible past ~100px, but worth a UV tweak before the drake reuses the layout).
- [ ] 4b. **HALF-ROTTED REVENANT** (Caleb 8/18) — same body, asymmetric treatment: one arm +
      opposite thigh kept at donor width (rot has bulk), exposed limbs bone-thin; decay palette
      (`all skin sheets.png` ROTTING FLESH cells + RECON `zed_rotted_recovered_gore_tex.png` +
      zombie face atlas rows 5–6 = 20 advanced-decay heads). Desiccated Horde / Bone Revenant tier.
- [ ] 6. **REVIEW LINEUP** (Caleb's ask: "put them in one view window so i can review them all")
      → `assets\models\units\REVIEW_LINEUP.blend`: all figures appended in a row 1.5m apart,
      armed from the armory, feet on z=0, + both mounts, ground plane + light, live viewport
      framed 3/4 front on the whole row, durable render at `production\review_lineup.png`,
      and `REVIEW_LINEUP.md` listing tris/scale/sheet/weapon/open items per figure. **DO LAST.**
- [ ] (goblin joins when horde roster starts — orc proves the hunch first)

**LAW (Caleb 8/18): every model ships with a bone rig.** No unrigged deliverables anywhere
in the program — weapons excepted (props), but every creature/character is skinned to an
armature before it counts as done.

**Then (original R7 depth, per MVP cut):**
- [ ] Human roster from template (sword, sword+shield, archer, crossbow, musket, crew)
- [ ] **HORSE** — critical path: ur-donor for wolf/boar/bone-horse/drake
- [ ] Human cavalry riders · undead knight · goblin melee/archer + wolf rider · skink + drake rider
- [ ] Sprite turntable script (8 dir × 13 frames, 64×128, magenta key) — after D1 ruling
- [ ] Contact-fix pass over shared grip poses per horde body (budgeted, R2)

## ARMORY — DONE 8/18 (`D:\Projects\Asset COllector\armory\`)
20 weapons, 2,058 tris total, 175KB of GLB, **zero embedded images** (wave1 is untextured flat
materials; palette extended rather than introducing a texture pipeline — no texture debts).
Hero four exported first: human spear 84 · undead rusted_sword 84 · horde choppa 84 · lizard
bone_spear 84. Full: human 6 (spear, arming_sword, longbow, crossbow, musket, lance) · undead 5
(rusted_sword, rusted_spear, rotted_shield, necromancer_staff, war_standard) · horde 4 (choppa,
crude_spear, goblin_shortbow, crude_round_shield) · lizard 4 (bone_spear, macuahuitl, javelin,
blowpipe) · shared round_shield.
**Convention (measured off CoG wave1, not invented): business end +Y, edges face ±X, up +Z,
origin at the natural hold point** (sword at crossguard, spear at forward hand); shields in XZ
with normal ±Y. Weapons carry 2–4 materials each, not one.
Musket donor: `CatacombsOfGore\assets\weapons\musket\ps1_musket_tp.obj` (already existed, better
than the Mosin edit) — its `MARKER_*` boxes are grip datums, documented in the README.
Verified by `tools/export_verify.py` + `tools/reimport_check.py`, 0 failures, donors untouched.
**Second pass DONE — 21 items · 2,184 tris · 188KB GLB · 0 embedded images · rebuilds clean
from empty via `tools/`.** Heater shield 60 tris (CC0 Quaternius via plain HTTP, headless — no
MCP; local donors genuinely had no heater silhouette; donor was 27 shells and decimating them
together stabbed slivers through the face, so only the body island was kept). Necromancer staff
150 tris with a real skull finial — **the zombie head was tried and REJECTED on the render:
PSX character heads carry the face in a TEXTURE, so the geometry is a featureless ovoid with no
sockets or jaw; it dies in a flat-colour library.** Replaced with a CC0 anatomical skull whose
sockets are geometry. Mandible deliberately dropped (tore loose in decimation; jawless cranium
reads correctly). War standard 0.23→0.50m with an asymmetric out-of-plane hang.
Provenance in `armory\donors_cc0\SOURCE.txt`; donor textures deliberately NOT copied (the skull
pack's PNGs are 4.6/2.8/1.7MB and would each breach the 1MB law).
**Open swap decision:** the spearman currently carries the Mosin-derived improvised spear from
his own build; the armory `spear.glb` is now the canonical asset. Swap when convenient.

## CLIP LIBRARY — DONE 8/18 (`D:\Projects\Asset COllector\mixamo_clips\`)
50 clips, all verified non-truncated, catalog at `CLIP_LIBRARY.md`. universal 22 · brute 8 ·
goblin 7 · lizard 5 · caster 5 · undead 3 **+ 21 reused from RECON** (that 21-clip zombie set —
idle a–e, walk, run, attack, crawl, death, dying, stand_up a–c, stumbling, turn, reaction_hit,
agonizing, scratch_idle — was deliberately NOT re-downloaded). Params uniform: FBX, no skin,
30fps, in-place ON where offered (only traveling clips have that checkbox).
**Every race proof is armed with idle + march + attack.**
**THE SPEAR GAP: Mixamo has NO spear/polearm/halberd/pike clip at all.** Stand-in downloaded:
`Bayonet Stab` (`bayonet_stab_SPEAR_THRUST_STANDIN.fbx`) — a two-handed rifle-and-bayonet
forward thrust that IS structurally a spear thrust; swap prop for shaft, no re-timing.
One-handed alternate: `Standing Torch Melee Attack Stab`. A BRACED spear-vs-charge pose has no
donor anywhere and must be authored in Blender.
Other absent slots and their substitutes: no goblin clips → crouch family + Dwarf gait · no
lizard clips → Ninja family · orc has only `Orc Idle` natively → Mutant pack · no blowgun →
archery set with arms re-posed to mouth level. Catalog quirk: searching `magic` returns
nothing; the mage pack is only reachable via `spell`.

## HIS VERDICT ON THE LINEUP — 8/18
**"all the other basics for each model looks great"** → all five humanoids (human spearman,
revenant, skeleton warrior, orc bruiser, lizardman) are **ACCEPTED**. No new humanoid work;
only the value-lift and the human's flat-texel forearms remain.
**"horses undead and alive could do a better rework"** → mounts REJECTED, rework in flight:
- *"the real horse is flat as hell and looks awkward"* — the cow→horse deformation produced a
  slab-sided animal. Donor change AUTHORISED: pull a real low-poly CC0 horse (plain HTTP,
  headless — never the Sketchfab MCP, it imports into his live window), judge candidates on the
  SIDE-VIEW silhouette (neck arc, chest depth, croup slope, slim jointed legs).
- *"undead horses need to look like skeletons"* — painted ribs are not enough on a quadruped.
  A humanoid's silhouette carries the read; a horse's silhouette is a horse either way, so the
  skeletal read must be GEOMETRY: bone-shaft legs with knobby joints (the approved skeleton
  warrior's 0.50 shaft / 0.90 joint profile), belly hollowed UP to leave a visible gap between
  ribcage and spine (the hanging-spine void is the strongest cue), head reshaped to an equine
  SKULL with a real socket, few wide rib hoops, texture last.
Contract to preserve through the rework: 28-bone rig, 5 clips, rider seat (0.000,+0.071,+1.513),
atlas rows 5/6/7 reserved for wolf/boar/drake, origin at ground centre, forward −Y up +Z.

## PAUSED 8/18 ~19:00 at his request ("im going to leave soon but doing something else on my
## computer... ill tell you when im ready for you to resume"). Four agents stopped mid-run.
Where each stood at the stop, for a clean restart:
- **Undead retexture / skeleton chest ribbing** — last words *"Saved. Now render and look."*
  So the ribbing edit is likely ON DISK but NEVER VERIFIED BY RENDER. On resume: render first,
  don't assume it's good. Horse donor transplant (`horseskeleton.fbx`) not started.
- **Goblin** — stopped mid-repair of a REAL BUG it had just found: it ran step s7 after s6b, so
  **the spear UVs are in the old frame while the body's are in the new one.** `goblin_units.blend`
  may be inconsistent. On resume: re-run its chain in order and verify the spear texture before
  anything else.
- **Body skins (human/orc/lizard)** — human face row 3 matched to 1.1/255; was building the
  pipeline module. Human skin pass not finished; orc tusk-emergence fix not started.
- **Armour (5 tiers × 4 races)** — was at the reimport gate. Per-race tier renders for his phone
  not produced yet.
No stray Blender processes left running (only his own live window, PID from 10:58 AM, untouched).

## LANDED 8/18 night
- **ARMOUR: 163 pieces, 5 tiers × 5 races, 4,456 tris, 579KB total, 0 embedded images.** Every
  plate is that race's own body surface pushed along its normals and conformed back; standoffs
  8mm cloth → 21mm goblin ill-fitting. 163/163 pass the body gate, ≥4mm clearance from tail,
  snout, tusks, face. Goblin fit verified against its OWN body, not scaled from the orc.
  Per-race tier sheets at `Asset COllector\armor\race_<race>_tiers.png` — SENT TO HIS PHONE.
  His eye: goblin t4/t5 helms swallow the head · helms weakest read generally · t1 near-naked.
- **SKELETON LORD CHEST RIBBING: done and verified at 44px.** Ribcage front/back + pelvis +
  limb bones from `all skin sheets.png` §3 row 5. Sternum 0.5px off centre (1.2% of chest
  width); moiré ratio 0.610, well clear of 0.99. vhash `9ac4ce3b` UNCHANGED — approved
  silhouette untouched. Sheet 2,038,466 → 96,013 bytes (−95.3%), now inside the 1MB law.
  SENT TO HIS PHONE.
- **GOBLIN: finished and PROVEN.** The UV-ordering bug was already repaired before the pause;
  the agent re-ran the whole chain into a scratch blend and got byte-identical output
  (sha1 `6076e88b`), so the shipped unit is provably correct-order. Sheet 25,202 B (40× under
  the law). Tone delta worst 1.09/255. ~12× the value structure of a flat fill. Found and
  fixed two REAL chain defects: `s6_uv_mat.py` had no entry guard (re-entry left body in the
  compact frame while the image reverted to 1228×819 — the reported bug via a second doorway,
  and the assert fired three stages late naming the wrong culprit), and `s6b_compact.py` wrote
  the sheet BEFORE validating the UV remap.
- **HORSE DONOR IS STUDY-ONLY** — `lowpoly-horse-skeleton-rigged.zip` has no licence, no README,
  no attribution. Geometry cannot ship. It still paid for itself: measuring it OVERTURNED the
  skill's derived guess — thorax W/H is **0.845**, not 0.55–0.65, so lateral flattening is NOT
  the lever (it would make a fish). Real levers: **open underline = 23.9% of stature** and loin
  pinch 0.267. Undead horse being rebuilt to these. **ASK CALEB WHERE HE GOT IT** — with a
  licence we could ship it directly.

## INSTRUMENT BUG THAT INVALIDATED PROJECT-WIDE NUMBERS
`unit_lib.sheet_luminance()` applied linear→sRGB to `image.pixels`, which are ALREADY sRGB bytes
on an 8-bit image. Every luminance/contrast number ever printed was wrong — darks inflated,
contrast crushed. Fixed. Consequences: the "2.29:1 undead contrast" was fiction (really 5.12:1);
**structure was the defect, not value**. And the ORC now FAILS two value gates (mean 73.4 vs
floor 74.1; 30.7% of texels below L40 vs 20.2% ceiling) because his approved brightening was
tuned against corrupted numbers — modest re-lift authorised, flagged for his eye.
Also found: **the body faces −Y** (`LeftToeBase` 147mm along −Y of `LeftFoot`). An agent assumed
+Y and rendered a skeleton with its spine down its chest — **and every gate passed.** Only the
render caught it. Now `unit_lib.BODY_FRONT_AXIS`.

## HIS RULINGS, 8/18 evening
- **REVENANT CUT.** *"drop the revenant than... the other one, just skeleton lord guy looks
  good."* The half-rotted revenant leaves the roster — kept in the blend, unused (fossil law),
  removed from lineup/configs/exports. This also retires the "revenant and skeleton read as the
  same figure at distance" problem: he solved it by deleting one, which is the cheaper answer.
- **The SKELETON LORD is APPROVED** — silhouette, proportions and head are settled; no reshaping.
- **Outstanding on him: CHEST RIBBING.** *"you still didn't update the skeleton chest rigs with
  ribbing."* RIBCAGE FRONT / RIBCAGE BACK cells from `all skin sheets.png` §3, per-poly facing
  classification, sternum aligned to the rebuilt sternum ridge, contrast ≥5:1 (from 2.29:1),
  verified at 44 px. Watch rib pitch vs median triangle height — 0.99 ratio is what caused the
  horse moiré.

## TONIGHT'S STANDING ORDER (Caleb, 8/18 evening, before going out)
1. **Report to the Claude app on his PHONE when done** — this overrides the standing
   no-notifications rule for tonight only.
2. **Send image updates of the armour, per race** (proactive file sends, not just text).
3. **ONE RACE'S FULL ROSTER AT A TIME** (his ruling 8/18 eve: *"i would try to make one race
   full unit roster at a time before moving to the next"*) — supersedes the one-per-race wave.
   Order: **HUMAN EMPIRE first** (spearman approved, all 6 human weapons exist, helmet
   progression ruled), then undead, horde, lizardmen.
   Also his verdict: *"overall the model creation is coming out really good."*
4. **Build the UNIT VARIANTS on the finished race models** — the roster wave. Each race's
   accepted body becomes spearman / swordsman / sword+shield / archer / crossbow / crew, using
   `tools\blender\units\build_unit.py` + configs (this is exactly what the pipeline was built
   for: a variant should be a config + a render check, not an agent exploration).
   Musket stays HUMAN-EXCLUSIVE per D2; race substitutes are necromancers (undead),
   goblin-crewed Stone Hurler (horde), none for lizards (behemoth is their power pick).

## Sheets (all delivered, D:\Projects\Asset COllector\)
`unit skin sheets humans.png` · `other armies textures.png` (lizard/horde columns) ·
`undead specific.png` (beats shared for undead) · **`all skin sheets.png` (8/18 11:45 —
BODY SKINS: human skin ×6, lizard scale/belly/tail/crest, undead bone/limb/ribcage/rot,
orc-goblin greens + warpaint, MOUNT HIDES strip: horse/wolf/boar/skeletal-horse/drake).
All body-skin + mount gaps CLOSED.**

## Deferred by decree
1-bit alpha polish · SpringBone tail polish · monsters (troll/giant/behemoth/dragon/wyvern) ·
second cavalry tiers · generals (re-dress later) · fanatics spin clip · extra artillery crews

## Standing laws for builders
**TONE-MATCH LAW (Caleb 8/18, "important for any unit we make so they read right"):** every
unit's exposed body-surface tone MUST match its face-cell tone — skin to skin, bone to bone,
green to green. The base body carries ~70 degenerate single-pixel UV polys (hands, forearms,
neck) that silently sample an arbitrary texel; every new unit must deliberately repoint them
to material matching its face cell, and the verify pass compares mean RGB of face-cell
skin region vs body-skin texels before calling the unit done.
Sheet set identity = POSITION not printed label (labels garble) · race blends embed own
sheet/crop only, ≤1MB · clips bake in Blender, never retarget in Godot · tail bones
`tail_01..04` under mixamorig_Hips, never mixamorig-prefixed · uniform armature-object
scale is the only legal shrink · rest pose virgin for undead; horde hunch gated by R2.

## BODY-SKINS PASS — DONE 2026-08-18 evening (human, orc, lizardman)

**ROSTER GATE: PASS (5 units)** — was FAIL (5 units) at the start of this pass;
the orc was the only red one and he is fixed.

| unit | verify | body mean L | frac<L40 | sheet | blend |
|---|---|---|---|---|---|
| human_spearman | 18/18 | 90.0 | 0.157 | 1.86 → **0.028 MB** | 1.99 → 0.16 MB |
| orc_bruiser | 15/15 | 73.4 → **111.9** | 0.307 → **0.065** | 1.97 → **0.025 MB** | 5.20 → 1.13 MB |
| lizardman_spearman | 18/18 | 88.6 → **100.9** | 0.151 → **0.014** | 2.13 → **0.056 MB** | 4.43 → 0.25 MB |

Every sheet is now under the 1 MB texture-budget law, with **no UV moved** —
`shrink_unit_sheet.py` blanks unsampled texels instead of cropping. Item 4 of the
lizardmen README's open items is closed; the same debt is closed for human + horde.

* **Human** — §1 ARM & HAND / TORSO FRONT row **v3** on forearms, hands and neck;
  tone delta 0.07/255 against his face; arm contrast 1.94 → 2.87, 613 → 1586
  unique colours. He has no other exposed skin (measured: torso, upper arm and
  leg islands all land on clothing). **Full clone contract for the roster wave is
  in `assets/models/units/human_empire/README.md`.**
* **Orc** — bare-chested §4 v3 musculature + hide kilt + warpaint band; tusks
  re-rooted at the PAINTED mouth with an emergence assertion; head-side banding
  fixed (16.8×6.1 → 6.5×6.0 mm/texel). Details in the horde README.
* **Lizardman** — §2 v6 olive/earth: DORSAL on back/flanks/limbs/snout top,
  **BELLY PLATES on throat, chest, snout underside and tail underside**, TAIL
  STRIP on the tail. Contrast up on every rect (torso 2.44 → 3.64, tail
  underside 2.50 → 3.66). Head untouched and asserted bit-identical.

### Still open, for Caleb's eye
1. The orc reads **brighter than the human** (111.9 vs 90.0) because his own face
   art is painted much brighter than the human's; the TONE-MATCH LAW then drags
   the body up to it. Flagged deliberately — his eye outranks the gate.
2. Under a strict per-channel tone match, a **colourway choice only controls
   structure and local hue**; the average hue is pinned to the unit's head cell.
   A green or teal lizardman needs the HEAD recoloured too.
3. The human's **tunic and hose** are still one mushy grey-beige mass at 44 px.
   That is the clothing sheet's problem, not the skin pass's, and it is the
   strongest remaining win on the human.
4. 14 human **throat polys** sample near-degenerate texels inside his face cell,
   two of the three islands too dark for the face tone. The fix is a UV repoint
   that must be synced into four blends including one owned by another agent —
   deferred deliberately, recorded in the human README.

---

## 2026-08-19 DECREE — HUMAN ORDER OF BATTLE + UPGRADE LOOP
Full record: `production/war_room/synthesis.md`. Caleb's ask: *"establish the number of units the
empire human units that will exist... and the entire upgrade loop for all the units."*

**THREE NUMBERS, multiplying against DIFFERENT work — 6 animation idioms / 18 roster entries /
44 armour configurations.** Six is the one that touches the animation loop he prioritised:
polearm, sword, sword+shield, bow-crossbow, firearm, two-hander. Armour is bone-parented to an
unchanging rig, so every clip works on every tier of every unit for free.

- [x] Human order of battle NAMED — 13 foot buildable, 3 cavalry named+BLOCKED on the horse,
      wagon chassis (1 model / 4 barrels, replaces 5 filed ids), artillery set.
- [ ] **Six animation idioms** — his stated priority, blocked by nothing
- [ ] **Armour refit w/ MTW+Shogun reference** — PREREQUISITE to any tier geometry
- [ ] Faction-colour accent pass — fixes the blue reading as a leotard
- [ ] 44 tier configurations — ONLY after the refit passes his eye
- [ ] Horse from MEASUREMENT (donor has no licence = study-only) -> unblocks cavalry + Tegnar mount
- [ ] Siege inventory audit; ladders/towers later per his call

**Laws added:** equipment raises armor+defense ONLY (veterancy owns the rest, no double-dip) ·
equipment owns the SILHOUETTE, veterancy owns the CARD+BANNER (never per-man) · an upgrade
invisible at 44 px is not an upgrade · `equipment_tier` must ship with a gate that FAILS on unset
(nine stat-clones sat undetected until a table was printed today) · variants BAKED not
runtime-swapped · faction colour is an ACCENT, never the whole garment.

**Two questions waiting on Caleb:** (1) the nine stat-clones — demote to skins or give real stats?
(2) first pass 15 foot only, or all 18 with cavalry named but unbuilt?

### 8/19 amendments — his cavalry ruling + the stat-clone triage
**CALEB RULED:** *"i want to do the horses and calvary in this pass too but we need to make sure we
make the horse properly."* Cavalry moves from BLOCKED to IN SCOPE; the horse is promoted to #2 in
the order of work (it is the ur-donor for wolf/boar/bone-horse/drake AND the Tegnar mount, so it
is the highest-leverage single asset on the board). **Built from MEASUREMENT — the donor he
downloaded has no licence, so it is a study donor.** His rejection words are the acceptance gates:
*"the real horse is flat as hell"* -> barrel depth and chest/shoulder round are measured first.

**The "nine stat-clones" are THREE problems, not one** (printed from live .tres, decree §II-a):
- **A. numbers missing, role right (3):** peasant, vale9th, halberdiers -> just write stats
- **B. WRONG unit_type — a bug (4):** impcwag + mrtwag are war machines typed INFANTRY with
  weapon_class 0 (cannon wagons with no cannon) · mtdrks is cavalry typed INFANTRY at mass 1.0
  (charges like a man on foot) · bram is a named captain as a 40-man block while mccapt/veyran are
  HERO. **Fix regardless of any roster decision — four fields.**
- **C. HALF-CONFIGURED, the dangerous ones (2):** avengers A16/D14 but WS10 + armour 0, morale 80 ·
  hammers A14/D14 but WS10 + armour 0, morale 75. A default unit looks unfinished; a half-set one
  looks configured and passes every check.

Only `carlgrd`, `veyran` and the `mcsword` variants are demoted to skins. The rest are on the 18.

### 8/19 late — THE SCRUB EXECUTED + the full-kitted knight
**Data restructure DONE.** 29 human regiments renamed, retyped, statted and assigned a loyalty
bloc; `bloc`, `equipment_tier`, `equipment_tier_cap` added to `RegimentData` with **-1 meaning
NOBODY SET IT** so the gate fails instead of defaulting quietly. Crown 12 / provincial 13 / paid 4.
The four mistyped regiments are fixed (wagons were INFANTRY with no weapon; `mtdrks` was cavalry at
mass 1.0; `bram` was a hero as a 40-man block). `matchlock_regiment.tres` created — the musketeer
never had a game-side id at all. **NO WIZARDS** (his ruling): `ambwiz`/`briwiz`/`celwiz` + `dragon`
parked in `_unused/` (fossil law), and the two live references that would have broken —
`spell_test_controller.gd` and `debug/combat_debug_packet.gd` — were repointed.

**FULL-KITTED KNIGHT built** (`13_human_knight.json`, "Crown Lances"): the FULL t4 plate including
the cuisses every other t4 unit was missing, plus a real great helm and the armory lance. **The
library's t5 great helm is an open-sided box — the face shows straight through it**, confirming the
README's standing finding that library helms are its weakest read. Built the helm from the roster's
own donor instead: `skirt` with **`front_open: 0.0`** drops the rim evenly at every azimuth, which
the op's docstring calls a "balaclava" and treats as a bug for a coif — **for a great helm an
evenly-dropped ring IS the shape.**

**FACE ATLAS: all 259 cells snapped**, not just the five. 204 moved, 55 left alone (<3 px, which
keeps the approved spearman's cell exactly where it was), 0 refused. The knight's own cell was 8 px
adrift before it was ever built on — the drift would have bitten every future unit.

**TRAP RE-CONFIRMED THE HARD WAY:** running `shrink_unit_sheet.py` WITHOUT `--keep` swung the
tone-match gate to 2.04 against a 2.0 threshold with nothing rendered having changed — exactly the
3.4/channel swing the README documents. Always pass the 24 keep rects (face cells + arm/neck
strips).

`gates-all` **PASS, 13 units.** Sheet 0.165 MB. New tool `render_tier_lineup.py` lays the roster out
one row per equipment tier with a 44 px squint strip per row -> `production/human_tier_lineup.png`.

**Horse: NOT the blocker.** Pass 6 already replaced the reshaped-cow with a real CC0 Quaternius
horse donor untouched in shape, and pass 7 fixed the undead ribs; the 8/18 contact sheet Caleb never
saw is the confirmation he asked for. The living horse reads as a real animal. Remaining: seat a
rider on it (the knight is the rider body), and the undead horse still is not strongly skeletal in
side profile.

### 8/19 late-2 — CAVALRY SEATED, ACCENT LAW IMPLEMENTED, ROSTER TO 13
**Cavalry proved.** `tools/blender/units/build_cavalry.py` seats a built unit on the horse:
bones are AIMED at measured world directions, never Euler-guessed, and the result is checked
numerically (knees 243 mm outboard of a 235 mm barrel half-width, feet below the belly, hips
85 mm above the saddle). The lance is **couched by measurement** — the weapon's own long axis is
measured and rotated by exactly the delta to the target, then **slid along its own axis so the
grip sits at the rear quarter** (a 3.22 m lance held at its export origin trails 2 m of butt past
the tail; length is the armory's and is never touched, placement is ours).
-> `assets/models/units/human_empire/human_cavalry.blend`

**THE ACCENT LAW IS NOW CODE**, in `compose_human_sheet.py::desaturate_hose`. Measured cause of
his complaint: `set3_cw1` carries saturation 0.676 on the chest and **0.708 on the hose** — the
legs were the loudest thing on the man. **No cell in the atlas solves it**: the best vest-over-hose
saturation gap across all 40 garment cells is 0.038. So the sheet is a palette, not a constraint,
and the hose is desaturated in the unit's own copy. **First attempt failed instructively** —
desaturating at constant luminance put the hose on flesh tone and the swordsman read as
trouserless, so the hose is also tinted toward undyed wool (96,88,74) and dropped to L~72, below
the 90-120 skin band.

**Roster 9 -> 13**: village_levy, provincial_spears, provincial_swords, town_shieldmen added.
`gates-all` PASS (17 units), sheet 0.240 MB.

**Traps this pass paid for again:**
* `"human\arming_sword.glb"` in a non-raw Python string — **`\a` is the BELL character**. The
  import failed with Blender's unhelpful "Please select a file". Build paths with `chr(92)`.
* The face atlas rows 3+ sit UNDER the y700-796 skin-strip bands, so a new unit's face cell must
  come from rows 0-2 or the composer's collision gate fires (it did, twice, correctly).
* The warmth gate caught `face_r2_c30` at R-B 47.1 — a white-bearded face; arms tone-matched to a
  beard come out ashen.
* `set0_cw*` really is speckle: the levy on `set0_cw1` rendered cream with rainbow noise at the
  waist. Moved to `set1_cw4`, lift gamma 0.328 (above the 0.30 speckle floor).
* **Order matters**: compose -> build ALL -> tone -> shrink WITH --keep -> gates. Shrinking before
  a unit is built masks its texels and the dark-blob gate fires on the next build.

**ARMORY GAPS FOUND** (blocking two named roster entries): there is **no halberd and no
greatsword** in `exports/human/` — Hooked Polearms and Longblades cannot get their real weapon.
Also **the spear was lengthened 2.25 -> 2.72 m** by the armory rebuild, and the shipped spearman
still carries 2.25 because his config COPIES the weapon from a sibling instead of importing it.
New units assert 2.72 (the manifest). That drift needs a ruling.

### 8/19 late-3 — ARMORY GAPS CLOSED, ROSTER TO 15, MATCHLOCK
**Two weapons the roster named and the library did not have** are now built, by DUPLICATE-AND-EDIT
inside `bp_armory.blend` rather than by appending a fresh CC0 donor — a copy already carries valid
`wpn_atlas` UVs and the shared material, so no atlas re-solve is needed. Both hold 84 tris.
`tools/add_polearms.py`, re-runnable.
* **greatsword** 1.532 m — the arming sword with **both** the blade AND the grip lengthened; a
  greatsword is not a long arming sword, and the grip is what reads as two-handed at 44 px.
* **halberd** 2.230 m — the spear shortened to 0.82 with an asymmetric head: axe bit one side,
  hook the other. **Two corrections the render forced:** the first head was 0.16 m and rendered as
  a bare pole (too small to exist at 44 px), and the second was widened only in X, so from the
  side it was **edge-on and invisible** — the same flat-prop trap the roster render already knew
  about. It now carries thickness in Z and reads from any bearing.

**MATCHLOCK** (`tools/add_matchlock.py`) — his ask for a 1500s conquistador pattern. The generic
musket is kept unedited (fossil law) and a copy reshaped: a hard-dropped, widening Spanish butt
(the whole silhouette), a serpentine standing proud at the lock, a slimmer barrel with a muzzle
flare. 224 tris held. The musketeer is re-armed with it.

**Roster 13 -> 15**: `hooked_polearms` (t2) and `longblades` (t3) unblocked by the two new weapons.
**Musketeer tier reconciled** 4 -> 3 in BOTH the model config and `matchlock_regiment.tres`: he
wears a corselet — breastplate and gorget, no limb armour — so grouping him with the fully-plated
knight misread the rung.

`gates-all` **PASS (19 units)**; armory `export_verify` **failures: 0**.
Lineup: **`production/human_tier_lineup.png` — 15 units, 5 tiers, ready for his visual pass.**

**One more trap:** re-running an additive builder that removes only the OBJECT leaves an orphan
mesh datablock, so the next run makes `<name>_mesh.001` and the library's name-collision gate
fires. Purge the mesh too. (The gate caught it, which is the gate working.)

**STILL OPEN:** armour refit with MTW/Shogun reference — **it needs his eye and it gates the 44
tier variants** · the six animation idioms · the undead horse's skeletal read · the spear-length
drift (armory 2.72 vs the shipped spearman's 2.25).

### 8/19 late-4 — ANIMATION, AND THE GRIP BUG IT EXPOSED
**Four shared clips authored on PSXRig** (`tools/blender/units/author_anims.py`, re-runnable):
`HE_idle` 49f · `HE_walk` 25f · `HE_attack_polearm` 19f · `HE_attack_sword` 20f, 24 fps.
Hand-keyed, not retargeted: all fifteen units share ONE rig with identical bone names, so a clip
is a datablock every unit can be assigned — no retarget, no per-unit bake, and armour is
bone-parented so it follows for free. Measured travel: walk 527 mm stride / 302 mm arm swing,
sword cut 730 mm at the right hand, idle 32-39 mm.

**AXES WERE MEASURED FIRST, and they are not guessable:** legs swing on the bone's local X (+X
carries the knee forward), arms on local Z (LEFT +Z forward, RIGHT mirrored), arms raise/lower on
local X, spine leans on X. Getting one backwards is SILENT — the clip still plays, the man just
walks wrong, and no numeric gate sees it. Every clip is checked by measuring how far the ankles
and wrists actually travel; a clip that keys nothing plays perfectly and looks like a statue.

**THE GRIP BUG.** Every weapon's placement had been authored against the **T-POSE** — arms
horizontal, so a spear standing vertically through the hand looked right. The first animated
render showed the spearman carrying his spear at a 45 degree diagonal across his shins: the bone
parenting was doing exactly what it was told, but the orientation had been measured against a
pose no unit will ever hold. **`tools/blender/units/fit_grips.py`** re-seats every held weapon
against HE_idle frame 1 — a weapon's stored `matrix_basis` IS its grip socket, so solving it in
the resting pose makes every clip inherit a correct grip. Carry directions are per weapon CLASS
(poles and long guns butt-down vertical, blades point-down at the side, crossbow LEVEL because
stood up it reads as a crucifix), so a new unit carrying a known weapon needs no new numbers.
**14 weapons re-gripped: 85 deg wrong -> under 2 deg, every grip within 22 mm of the palm.**

Two corrections the renders forced, both worth keeping:
* **Orientation and position are separate fixes.** Rotating about the grip aimed the spear
  correctly and left it floating a foot to the man's right, held by nobody. The second error was
  only visible once the first was fixed.
* **The verification instrument was wrong, not the weapon.** Sign-correcting the measured axis
  without swapping the endpoints with it measures 22% from the TIP, and reported a
  correctly-placed spear as 1.26 m out of the hand.

Also fixed: `render_anim_strip.py` missed the blueprint spearman's weapon because a config can
name a held object under **three** different keys (`gear_import`, `gear`, `weapons`) and it only
read two — it rendered an unarmed man swinging at air.

**HIS HELMET NUDGES CAPTURED** — siege crew and village levy, measured off his live session and
written into their configs as `fit.world_delta`. Bone-space +Z maps to world **-Y**, so he pushed
those kettles FORWARD to stop the forehead poking out the front, not up.
**Stale object removed:** `he_knight_great_helm` survived the switch to the roster great helm, so
the knight was carrying two helmets; a sweep now finds any `he_<unit>_*` object no config owns.

**HALBERD REBUILT AS A TRANSPLANT** — the previous two attempts pushed the spear head's own verts
outward, and splaying a cone makes a TRUMPET, which is what Caleb saw. It now carries a real axe
blade transplanted from the `choppa` (a built library weapon, so valid atlas UVs come free), 98
tris. Joining needs the donor's transform aligned first or the weld lands 5.5 m away.

### 8/19 late-5 — MIXAMO SURVEY + THE HORSE RIG DIAGNOSED
**HIS CARRY RULES (8/19):** *"any long tip weapon on foot will be held like a rifle would be held,
and when they march they hold it in one hand and the spear against their shoulder. the crossbow is
held like a idle rifle pose and the bow and arrow will be a little interesting."*

**Mixamo has deep medieval/fantasy coverage** (browsing works unauthenticated; DOWNLOADING needs
Caleb signed in). Mapped to his rules:

| idiom | his carry | Mixamo source |
|---|---|---|
| polearm (spear, halberd) | held like a rifle | **Rifle pack** — `Rifle Idle` x5, `Walk With Rifle` x3, and **`Bayonet Stab` 104800901**, which IS a long-tip thrust from a rifle carry |
| sword / sword+shield | — | **Sword And Shield pack** — idle x5, block, crouch, kick, jump |
| two-hander | — | **Great Sword pack** — `Great Sword Idle` x5, blocking, crouching, sheath |
| crossbow | idle rifle pose | `Rifle Idle`, `Rifle Aiming Idle` |
| firearm (matchlock) | — | `Firing Rifle` x5 |
| bow | "a little interesting" | **a complete 81-clip ARCHER pack (127690xxx)** — draw, aim, overdraw, equip/disarm bow, aim-walk in four directions, deaths, hit reacts |

**NOT IN MIXAMO: the shouldered march.** There is no "shoulder arms" carry (searched shoulder /
carry / carrying — only box-carrying). That one gets hand-authored against the existing
`author_anims.py`.

**PLAN once he is logged in:** download FBX **without skin** on Mixamo's default skeleton rather
than uploading our character — the auto-rigger would re-rig PSXRig and we would lose the 41-bone
layout every unit and every armour piece is parented to. Our bones are already `mixamorig:*`, so
rotation channels transfer directly; only the Hips TRANSLATION needs the documented cm rescale.

**THE HORSE RIG: the mesh was replaced in pass 6 and the SKELETON WAS NOT.** Measured against the
CC0 donor's own armature, which is coherent (Neck head z 5.218 -> Head 6.217 -> muzzle; Tail1
4.786 descending 4.741 / 3.879 / 3.184). The shipped `horse_rig` has `Neck` at **z 0.389 — down
inside the chest** — `Tail1` running from the rump DOWN and FORWARD to z 0.353, `Head` as a 1.4 m
bone, and `Shoulders` diving from 1.132 to 0.389. The chain is self-consistent (each tail meets
the next head) so nothing errors and the skin still deforms — 24 of 28 bones carry weights — which
is why no gate caught it and only Caleb's eye did. `BackLeg.L/R`, `Tail3` and `root` carry NO
weights at all. **Fix: rebuild the rig from the donor armature under the same transform the mesh
got, instead of keeping the pre-pass-6 skeleton.**

### 8/19 late-6 — RECON'S CLIP LIBRARY LANDS ON BP WITH ZERO RETARGETING
Caleb: *"we have rifle animations from our recongame."* He was right, and it is better than Mixamo
for this: `RECONgame\assets\shared\anim_library.blend` holds **236 actions on an armature called
`PSXRig`**, and BP's unit rigs are `PSXRig_<unit>` with **41 of 41 bone names identical** — measured,
not assumed. An action binds to bone names, so the clips apply with **no retarget, no bake, no
proportion mismatch**, and they are already at PSX budget and already passed his eye once.

**19 clips imported** (`tools/blender/units/import_recon_anims.py`, re-runnable, gate: every channel
must address a bone this rig has): pole idle/walk/run/turn/stop, firearm fire + reload, unarmed
idle/walk/run, turns, walk-start, **four directional deaths**, hit react, kneel.
His carry rule — *"any long tip weapon on foot will be held like a rifle"* — means **the rifle
carry IS the polearm carry**, so RECON's rifle set covers spear, halberd, lance, musket, crossbow
and bow in one go.

**ROOT MOTION HAD TO GO, and the channel was not the obvious one.** RECON's clips travel because
that game does not move the character; an RTS does, so a travelling clip makes a man skate out of
his own formation — the first strip render had the walk and run literally leave the camera frame.
**Measured: the travel is entirely in `Hips[2]` (range 2.000 m on the walk, 2.500 m on the run)
while `Hips[0]`/`[1]` hold sway and bob at ~0.05 m.** The first fix pinned [0] and [1] and left [2]
free — it removed the bob and kept the skating, which is precisely backwards. Pin [2] only.

**GRIPS ARE NOW DERIVED FROM THE POSE.** For a two-handed carry the correct weapon axis is simply
the line from the right hand to the left hand — the pose already knows it, and measuring beats
declaring because it survives a change of carry clip. One-handed carries still declare a direction
(blade down at the side). Each class is fitted against the idle its unit will actually use, so a
swordsman is not posed holding an invisible rifle. **14 weapons, every grip within 13 mm of the
palm, worst angular residual 1.98 deg.**

**Mixamo is signed in and surveyed** — it still owns what RECON cannot give: sword / sword+shield /
great-sword swings, and the 81-clip archer pack for the bow. `Bayonet Stab` (104800901) is the
polearm thrust. **Nothing in Mixamo has the shouldered march** (searched shoulder/carry/carrying);
that one gets hand-authored.

### 8/19 late-7 — HIS WEAPON PLACEMENTS ARE NOW DATA, AND THE SOLVER IS LOCKED OUT
Caleb placed weapons by hand in his live session. Read back and baked.

**`matrix_basis` IS the grip socket** — it is the offset from the hand bone and is POSE-INDEPENDENT,
so a grip he sets on one unit transfers EXACTLY to any other unit carrying the same weapon (the rig
is identical on all fifteen). It does **not** transfer between different weapons: the basis encodes
where along the shaft the hand sits, so a 2.23 m halberd gripped at a 2.72 m spear's offset is held
by the wrong point. Only same-weapon propagation was done.

**He placed 6; 6 more inherited by class; 12 written into the configs as a `grip` block** and
**`fit_grips.py` now SKIPS anything listed there** and prints `LOCKED -- placed by hand`. A solver
that silently re-derives a hand placement is worse than no solver: the work vanishes with no error.

**I was wrong about one thing and the measurement caught it.** The spear read 577 mm from the palm
in his session and 746 mm in the rebuilt blend, so I suspected he had posed the arms and I had only
read the weapons. Diffed every bone of all five POSE_ME rigs against the baked reference:
**0 bones differ — he posed nothing, exactly as he said.** His placements measure sane —
sword 99 mm, sword+shield 64 mm, crossbow 66 mm, bow 177 mm from the grip bone — **but the SPEAR is
577 mm out in his own session**, i.e. unfinished. Rather than ship fifteen men gripping air, the
four spear grips were released back to the solver (12 mm / 19 mm / 1 mm / 9 mm from the palm) and
the exclusion is recorded in the configs. **The spear is the one placement still wanted from him.**

Rendered running: `production/anim_{spearman,swordsman,archer,crossbowman}.png`.
**The crossbow idle is exactly his brief** — shouldered and aimed like a rifle. The bow rides
vertical in the left hand and reads. Both carries degrade in the WALK clip, where the hands drop
and the weapon hangs diagonally: that is normal — a lowered march carry is a separate pose, and it
is the same gap as his shouldered march.

### 8/19 late-8 — HIS SPEAR RULING, AND A FIRST-PASS SHOULDER MARCH
**HIS RULING, overriding my gate:** *"that spear is exactly where it needs to be, itll read from
afar or even up close in a fps style game. it works."* The spear grip is RESTORED and LOCKED on all
four spear carriers. **The gate was the wrong instrument, not his placement** —
nearest-vertex-to-palm tests whether a weapon is GRIPPED IN THE FIST; a shouldered or carried pole
rests against the body and the hand steadies it further along the shaft, so a large palm distance
is the correct reading for that carry. **Never gate a carried weapon on grip distance.**

**`HE_pole_march` built** (`tools/blender/units/make_shoulder_march.py`) — 31 frames, legs/hips/left
arm straight from `HE_pole_walk`, only the weapon arm authored.

The constraint that shaped it: his grip is locked and a bone-parented weapon is RIGID to the hand,
so the spear cannot be moved onto the shoulder — the shaft's direction is a function of the ARM
pose. So the arm is solved instead: rotate about the shoulder joint to carry the spear's axis onto
the shouldered direction (arm and weapon move as one rigid body). Aiming turned out to be only half
of it — the correctly-aimed shaft passed a METRE from the shoulder, so a second pass sweeps the one
remaining degree of freedom, **twisting the arm about the spear's own axis**, which moves the hand
round a circle without changing where the spear points. 1042 mm -> 784 mm.

**The axis bug worth remembering:** `long_axis` takes the vertex farthest from the mesh centre, and
on a spear **that is the BUTT** — the butt end is longer from centre than the head. Aligning it
"up and back" aimed the butt over the shoulder and drove the point into the ground. The armory
models poles along **local +Y with the tip at max Y**, so `point_axis` reads the modelled direction
and needs no guessing.

**Handed to Caleb:** `PSXRig_spearman` holds march frame 1 as a STATIC pose with the action cleared,
so his edits survive. He fixes the ARM POSE only and it re-bakes across all 31 frames — the clip is
a static arm override laid over the walk, so one pose is the whole authoring surface. **What still
needs his hand: it is a TWO-handed carry and he asked for one hand on the shaft.** 784 mm from the
shoulder is as close as arm rotation alone can get with a single grip socket; a true shouldered
carry probably wants its own weapon offset, which is his call.

### 8/19 late-9 — HIS SHOULDERED POSE IS THE IDLE; THE MARCH IS A SPLICE
Caleb posed it himself: *"ok shouldered pose made. so you just have him idle like this, and he can
march where he swings his other arm and moves"* + *"all long arm weapons use this same animation"*.

**His pose is THREE bones** — RightForeArm 142.1 deg, RightArm 39.0, LeftArm 48.2 — **and a NEW
spear offset**. That last part is the important one: he moved the weapon from **711 mm out of the
palm (the rifle carry) to 31 mm**, which means the shouldered carry has **its own grip socket**.
A single per-weapon offset can never express two carries; he supplied the second one by hand.
The shouldered carry is now the DEFAULT, so this grip replaced the rifle grip on all four spears.

`tools/blender/units/make_shoulder_clips.py` builds both:
* **`HE_shoulder_idle`** — his pose, held.
* **`HE_shoulder_march`** — a SPLICE, not new animation: the weapon arm is FROZEN at his pose
  (a shouldered pole does not move), while legs, hips, spine and the FREE arm come from
  **`HE_unarmed_walk`**. Using `HE_pole_walk` would fight him — that is a two-handed rifle carry
  and its left arm is up holding a weapon that now sits on the man's shoulder. Gated on the free
  hand actually travelling (122 mm across the cycle); a splice that overwrites the swing produces
  a man marching at attention and nothing errors.

**Applies to all long-arm units** per his ruling: spearman, spearman_armoured, provincial_spears,
village_levy, hooked_polearms, knight, musketeer, archer, crossbowman. **NOTE: only the SPEARS got
his new grip** — halberd, lance, musket, longbow and crossbow still carry rifle-carry offsets, so
they wear the shouldered POSE with a grip set for a different carry. Each likely wants its own
march grip from him, the same way the spear did.

### 8/19 late-10 — EVERY UNIT NOW HAS AN ANIMATION SET
His two directives: *"update all the long arm units with the spear forward pose and the marching
idle pose"* and *"update all the people with the appropriate animations for their weapons you found
on maximo"*.

**Long arms shouldered, DERIVED from his beat** (`fit_shoulder_grips.py`). The animation transfers
free — it is a pose on a shared rig — but the GRIP does not, and the halberd wearing the spear's
offset was carried horizontally across both shoulders like a yoke. So two numbers are measured off
his approved spear in `HE_shoulder_idle`: the shaft's world DIRECTION, and how far along the weapon
the hand sits **as a FRACTION of its length**. A fraction, not a distance — a 2.23 m halberd and a
2.72 m spear gripped 0.6 m from the butt sit differently, gripped at the same proportion they read
the same. Halberd/lance/musket now sit 127-236 mm from the shoulder against his 222 mm.

**AXIS BUG, second variant:** `point_axis` assumed poles run along local +Y. **They do not all.**
A config's `rotation_deg` can be baked into the roster copy's MESH — the blueprint spearman's spear
runs along local **Z** while halberd, musket and lance run along **Y**. Trusting +Y measured that
spear as **0.03 m long** and aimed three weapons along world +X. Now the long axis is whichever
LOCAL axis has the greatest extent, tip at the far end (verified on all four by end cross-section).

**SIX MIXAMO CLIPS IMPORTED** (`import_mixamo_anims.py`) — sword idle/attack, two-hand idle/attack,
bow draw/aim. Also no retarget: an FBX downloaded **without skin** carries the standard
`mixamorig:*` skeleton and Mixamo's is a SUPERSET (65 bones to our 41), so channels for bones we do
not have are DROPPED, not solved. Downloading without skin matters twice over — uploading our
character to the auto-rigger would re-rig it and destroy the 41-bone layout every unit and every
armour piece is parented to.

**THE MIXAMO CENTIMETRE TRAP, measured:** imported raw, `HE_sword_idle` put the hips at world
**z -15.11 m** — underground — and `HE_twohand_attack` displaced them **14.27 m**. Hips translation
arrives in the source rig's CENTIMETRES; the rotation channels are unit-agnostic and fine. Scale
hips location by 0.01, THEN pin the travelling axis. After: hips 0.88-0.99 m, feet on the ground,
drift 0.00-0.15 m. **Which axis travels is per clip** — Hips[2] on three of the six, [0] on two,
[1] on one. Never assume it.

**All 15 units carry an `anim` block** naming their set by idiom: long arms get the shouldered idle
+ march with the rifle carry kept as `ready`; sword and sword+shield get the Mixamo sword pair;
longblades gets the two-hander pair; the siege crew gets the unarmed set; everyone gets four
directional deaths, hit react and turns. Renders: `production/anim_sword_shield.png` (a real
fighting stance — shield up, overhead slash) and `anim_longblades.png`.

### 8/19 late-11 — LOCKED: every weapon placement is Caleb's
*"it looks like everyones swords moved too from the t pose placements i put. i moved them into a
better spot and fixed the sheilds and some of the spearmens stuff. lock this in"*

**All 16 held objects now carry HIS hand placement**, written into the configs as a `grip` block.
Shield units were placed against the **PRIME GUARD**, everything else against its own idle.
`fit_grips.py` and `fit_shoulder_grips.py` both skip anything with a config grip.

**The prime guard is now a clip.** His words: *"the sheilds dont read either way how we place them
in the t pose rest. so put the swordsmen with sheilds in the prime stance with the left arm forward
and the sword held back."* Rather than invent a stance, all 181 frames of `HE_sword_idle` were
searched for the greatest forward-shield / back-sword separation: **frame 120, 475 mm** (left hand
y -0.318, right hand y +0.157). Saved as **`HE_sword_prime`** and added to both shield units'
anim sets. A shield judged in T-pose cannot read -- it needs a guard to be presented against.

**I diffed the POSES as well as the weapons this time** (last pass I read only weapons and wrongly
suspected he had posed the arms). Result: **0 bones differ from the baked stance on either shield
unit** -- this pass was purely weapon placement, and only the two shield rigs were on free poses.

**Greatsword idle swapped.** He said the great sword guy had no animation and he was right:
`HE_twohand_idle` moves the right hand **25 mm across 49 frames** -- a frozen stance. Variant
`HE_twohand_idle_b` moves **383 mm**, 15x livelier, and is now his idle.

**Mixamo set now 12 clips**, up from 6: added sword walk/run/block/death, great sword walk, and the
second great sword idle. **THIS IS STILL ONLY ~12 OF ~150 AVAILABLE** -- the Sword and Shield pack
alone has **50** clips, Great Sword ~20, and the Archer pack **81**. Still on the shelf: strafes,
180 turns, crouch sets, kicks, casting, **five slash variants per weapon** (attack variety matters
most -- forty men swinging in unison is what reads as cheap), impacts, and per-weapon directional
deaths.

### 8/19 late-12 — ATTACK VARIANTS, THE POLEARM THRUST, AND A CARRY RULE RECONCILED
*"yes to variants and everything"* + *"i want to see the archers and crossbow animations and the
spearmen long pole men weapon attacks animations"*.

**Mixamo set 12 -> 20 clips.** Added four more sword slashes, two more great-sword slashes, the
**polearm thrust**, and the **bow release**.

**ATTACK VARIANTS are now data.** `attack_variants` on each melee config: 5 for every sword unit,
3 for the greatsword. Pick one per man at spawn -- forty men swinging in perfect unison is the
single thing that reads as cheap in an RTS, and it costs nothing but a random index.

**The polearm thrust exists after all.** Mixamo has no spear clip, but **`Bayonet Stab`** is exactly
a long-tip thrust delivered from a rifle carry -- which IS Caleb's carry rule -- so it becomes
`HE_polearm_thrust` for all six pole units. Renders as a proper two-handed drive.

**ARCHER set complete**: draw (reaches over the shoulder, nocks) -> aim -> loose. The bow tracks
his hand placement through all three.

**A CARRY RULE CONTRADICTION, caught by the render.** His two statements pulled opposite ways:
*"the crossbow is held like a idle rifle pose"* (earlier) versus *"you just have him idle like
this"* about the shouldered spear. Shouldered, **the crossbow hangs out sideways like a signpost**
-- a crossbow is not a pole. Reconciled: **spear/halberd/lance idle SHOULDERED; crossbow and musket
idle in the RIFLE CARRY and only MARCH shouldered.** `HE_firearm_fire` is exactly the aimed pose he
described.

Roster state: 15 units, **47 clips loaded**, every weapon on his hand placement, shield units on
`HE_sword_prime`.

**Still on the shelf** (~130 of ~150 Mixamo clips unused): strafes, 180 turns, crouch sets, kicks,
jumps, casting, impacts, per-weapon directional deaths, and most of the 81-clip archer pack
(aim-walk in four directions, equip/disarm, its own deaths and hit reacts).

### 8/19 late-13 — LONG-ARM ATTACK PASS, and two propagation traps
*"i fixed a few of the long arm men — make the changes to everyone else"* and
*"i also moved some of the units arms to make their pose better"*.

**New tool `render_pose_row.py`** — several units frozen at the SAME beat, side by side. The strip
tool shows one unit across time; comparing how six men hold six different poles needs the opposite.
It is what caught both bugs below.

**TRAP 1: "same weapon" is not the same MESH ORIENTATION.** His fixed spear grip was copied to
`provincial_spears` and `village_levy` by raw `matrix_basis` -- and they came out DIAGONAL while
his two thrust level. The blueprint spearman's spear carries its import rotation in the MESH (long
axis local **Z**, 2.25 m) while those two use the armory GLB (long axis local **Y**, 2.72 m), so an
identical offset produces a different world direction. **Transfer the world RELATIONSHIP -- the
weapon's direction and the fraction of the shaft the hand holds -- and re-solve each target's own
basis.** 90 deg off -> 0.0 deg.

**TRAP 2: he changes POSES as well as weapons, and only a diff finds it.** Four units had their
support arm moved -- archer 23.6 deg, armoured spearman 49.5, knight 70.6, crossbowman 8.6 -- each
because their weapon is a different length and the off hand cannot sit in the same place. Diffing
every bone against the reference clip frame is the only way to see it; reading weapon transforms
alone would have silently dropped all four.

**Applied as a DELTA, not a frozen override.** Freezing `LeftArm` at his pose would kill the
support arm's motion for the whole swing. The delta `his * ref^-1` is measured at the frame he
judged and multiplied onto every keyframe -- his correction holds and the animation survives.
Produces four per-unit clips: `HE_polearm_thrust__spearman_armoured`, `..__knight`,
`HE_bow_aim__archer`, `HE_firearm_fire__crossbowman`. **51 clips total.**

Long-arm beats now settled: pole thrust at f31 (peak of the drive, both hands furthest forward),
firearm at f4 (moment of discharge), bow at `HE_bow_aim` f32 (anchored full draw -- found by
scoring bow-arm extension MINUS string-hand distance from the head, so it lands on a held aim
rather than the release, where the hands are 1203 mm apart but the shot is gone).

### 8/19 late-14 — ONE GRIP CANNOT SERVE TWO CARRIES (my error, and the fix)
Caleb: *"halberd is the only one whose shoulder resting pose is correct"* then *"what happened i
had them all placed before"*.

**WHAT HAPPENED.** He placed every weapon against the SHOULDERED IDLE and they were right. Then
the units were frozen at the mid-attack beat and he was asked to fix the holds THERE. **A weapon
has exactly one `matrix_basis`, so the attack placement silently overwrote the resting one.** The
halberd is correct only because he never re-placed it. This was foreseeable -- the note "a true
shouldered carry probably wants its own weapon offset" was written earlier in the same session and
then not acted on before asking him to re-place. **Ask for a second placement and you destroy the
first unless somewhere separate is ready to hold it.**

**NOTHING WAS LOST.** His shouldered set had been read out verbatim at the time, so all nine were
restored from that record rather than re-derived -- the halberd entry in it matches the halberd
still in the file, which is what proves the set is the shouldered one.

**Both holds are now stored per unit:** `grip` = his ATTACK hold, `grip_shoulder` = his RESTING
hold. **`tools/blender/units/apply_grip_state.py -- shoulder|attack`** switches the blend between
them, and prints which weapons have no hold stored for the requested state instead of silently
showing the wrong carry. In the engine the same data is an attachment offset chosen by animation
state.

**Still single-grip** (melee, never shouldered, so no second hold needed): the swords, both
shields, the greatsword.

### 8/19 late-15 — LIVERY: blue banned, bold colours, stripes
Caleb: *"anyone with blue as a cloth texture looks like they have blue jeans on. use easy to read
colors like, red, orange, green, black, gold etc bold colors only"* + *"or stripes of colors too"*.

**`compose_human_sheet.py::apply_livery`** imposes a bold hue on a garment cell while KEEPING its
shading: `out = target * (L / mean_L)`, so every fold and shadow in the art survives and only the
chroma is replaced. A flat fill reads as a paper cutout at any distance. Optional vertical bands
give the stripes -- parti-colour and striped hose are period, not a stylisation.

Assignments: swordsman RED · provincial_swords ORANGE · sword_shield GOLD · town_shieldmen GREEN ·
longblades BLACK/GOLD · archer GREEN · crossbowman RED · musketeer ORANGE/BLACK · knight RED/GOLD ·
hooked_polearms GOLD/BLACK · provincial_spears GREEN/CREAM · village_levy BROWN. The **approved
spearman and the siege crew are deliberately excluded** -- he signed off the gambeson, and a labour
crew in livery would lie about who they are.

**Four things the gates caught, in order:**
1. **Every unit failed its ARMOUR fit, including the liveryless siege crew.** Nothing to do with
   colour: the rigs had been left on animation actions, so the gates compared a POSED body against
   bone-parented armour that does not deform. New `rest_all_rigs.py`; **rest the rigs before any
   build.**
2. **Bold is not the same as dark.** A livery is imposed as `target * (L/mean)`, so the result's
   mean IS the target's own luminance -- anything under ~L80 cannot pass the dark-blob gate and a
   true black (L33) never can. Palette lifted; "black" ships at L71 and still reads black.
3. **Some darkness is in the CELL, not the colour.** The levy's patched smock held 21.5% of texels
   under L40 however far the hue was lifted. Added `SHADOW_FLOOR` (0.34) to compress the shadow end
   -- keeps the folds, stops the garment reading as a hole.
4. **THE SWORDSMAN GOT DARKER WHEN THE FLOOR WAS RAISED**, which made no sense until traced: the
   older ACCENT pass still ran after the livery and dimmed his hose to 0.78. Two passes stacked on
   one garment. **A unit with a livery no longer gets an accent** -- livery governs colour outright.

`gates-all` **PASS (19 units)**, sheet 0.270 MB. Lineup: `production/human_tier_lineup.png`.

### 8/19 end of session — HORSE ANIMATION: the clips exist, the RIG is what is broken
He asked: *"do we have horse rigging for walking, running and charging"*.

**Clips that exist** in `Asset COllector\mounts\bp_mounts.blend`, from the CC0 Quaternius donor,
plus an `undead_` set of each: **Walk 65f · WalkSlow 49f · Run 21f · Idle 151f · Death 27f.**
**There is NO charge/gallop-attack clip** -- `Run` is the closest thing and would have to serve, or
a charge gets authored.

**But they do not currently play correctly, and the measurement says why.** Driving the shipped
`horse_rig` with its own clips, the lowest hoof reaches **-0.620 m on Run**, -0.150 on WalkSlow and
-0.132 on Death -- the horse sinks up to 62 cm through the floor mid-stride. That is the same
defect diagnosed earlier: **pass 6 replaced the MESH with a real CC0 horse and kept the OLD
skeleton**, whose `Neck` sits at z 0.389 inside the chest while the donor's own armature is
coherent. The clips are fine; they are being applied to bones that do not match the animal.

**Fix, unchanged: rebuild the rig from the donor armature under the same transform the mesh got**,
then re-apply the donor's own clips -- they were authored for exactly that skeleton, so walk/run
come back for free. Only the charge needs authoring afterwards.

**Session end state:** 15 human units, 51 clips, `gates-all` PASS (19 units), sheet 0.270 MB,
livery applied, every weapon on a hand placement of Caleb's with separate `grip` (attack) and
`grip_shoulder` (rest). Live scene saved to `production/human_review_scene.blend`.

### 8/19 HANDOFF — where the overnight work stopped
His brief: *"make the knight and horse animations ... use the motioncapture pipeline to help fill
in gaps. and we should have knights with axes, swords and spears as the variants. light calvary and
heavy calvary"* + *"lock in all the locations of the weapons"* + *"lets scale up to make the other
teirs of units"*. **Only the first item was started. Everything below the horse is UNTOUCHED.**

**DONE: weapons locked.** All 16 held objects carry a config grip -- 16 attack grips, 9 shoulder
grips. The five melee units correctly have no shoulder hold (never shouldered). Nothing missing.

**THE HORSE RIG IS DIAGNOSED BUT NOT FIXED. Three attempts, all failed. Read this before retrying.**

The diagnosis is solid and measured:
* shipped `horse_rig` + its own Run -> lowest hoof **-0.620 m on a 1.911 m animal, 32% of height
  below the floor**
* the CC0 donor + the SAME clip -> **1.32%** (0.091 of 6.906 units)
* so **the clips are fine and the scale/placement step is what is broken**
* comparing the hoof dip AS A FRACTION OF HEIGHT is the right instrument -- it works across the
  donor's units and our 1.561 m contract

What was tried, in order, and exactly how each failed:
1. **Object scale on the armature with the mesh PARENTED under it, transform applied to the pair,
   then location F-curves scaled.** In-script this measured BEST -- Run 0.69%, Death 5.86%, both
   at or better than donor parity. **But the saved file reloads WRONG: 0.707 m tall and lying
   across X.** It measures correct inside the build session and is corrupt on reload, which is the
   nastiest shape a bug can take. The artifact was deleted rather than left to be mistaken for a
   working mount.
2. **Scaling the DATA instead** (vertex coords, edit-bone head/tail, F-curves, all by S). Feet
   landed at -0.14 m and Idle showed a NEGATIVE dip -- the offset fights the armature deform,
   because the offset was computed from the already-deformed mesh.
3. **Object scale applied to armature and mesh INDEPENDENTLY** (no parenting), then F-curves.
   Worst of the three: Walk 121% of height, Run 59.6%.

**What I would try next:** do not scale at all. Leave the donor at native size with a non-identity
object scale on the armature, and let the consumer scale the whole mount. The 1.561 m withers
contract is worth less than a rig that survives a reload. If the contract must hold, scale ONE
object (the armature) and leave the mesh unparented with only its Armature modifier -- and verify
by APPENDING INTO A FRESH SCENE, never by measuring inside the build session.

**Everything downstream is blocked on that:** `build_cavalry2.py` is written (rider bone-parented
to the horse's `Back` so the horse's clips carry him, with a gate that the hip-to-saddle gap must
not vary more than 20 mm across a gait) but cannot pass until the mount is sound.

**NOT STARTED:** the charge clip · knight axe/sword/spear variants (an axe does not exist in the
armory yet -- nearest is the `choppa` blade the halberd borrowed) · light vs heavy cavalry · the
mocap pipeline for gaps · the tier ladder scale-up.

**Disk state:** `bp_mounts.blend` untouched (Aug 18, the known state). Units blend: 127 objects,
51 clips, all rigs at rest. Live scene saved to `production/human_review_scene.blend`.


---

## 8/20 - THE HORSE IS FIXED, CAVALRY IS BUILT, THE ARMOUR IS LARGER

### 1. The horse rig - SHIPPED, at exact donor parity

`bp_mounts_rig4.blend` is the shipping mounts file; `bp_mounts.blend` is kept only as
the source the undead derivation reads. Run went **32% of the animal's height
underground -> 1.32%, the donor's own number**, and every clip now matches the donor
exactly. Full write-up, including the three traps it cost, in
`MOUNTS_README.md` under "2026-08-20".

The short version: **bake nothing**. Three earlier rebuilds all tried to write the
size into the data, and each desynchronised bones from mesh, or the pose `location`
curves from the new rest lengths. A uniform object scale on the armature with the
mesh parented under it is a pure change of units. The cost is a non-identity object
scale on `horse_rig`; consumers parent to it.

Two instruments were wrong before they were right, and both are worth remembering:
the **withers is not the tallest point** (the first build measured the EARS and made
a horse a hand and a half short), and **a build script cannot verify its own output**
-- attempt 1 read `Run 0.69%` in-session and reloaded as a 0.7 m horse lying across X.

**Undead horse: 27.50% -> 6.01%**, by searching the F-curve factor rather than
rebuilding (its rig is baked and his skeletal sculpt was made against it). The search
floors near 6% even at factor 0.0, so **the residual is in the ROTATION channels, not
translation** -- still open.

### 2. Cavalry - 8 mounted builds, all gated

| file | what |
|---|---|
| `human_cavalry_knight_lance.blend` | Crown Lances, heavy, parade carry |
| `human_cavalry_knight_lance_charge.blend` | couched, on the Charge gait |
| `human_cavalry_knight_spear.blend` / `_charge` | heavy spear |
| `human_cavalry_knight_horseman_axe.blend` | heavy axe |
| `human_cavalry_knight_arming_sword.blend` | heavy sword |
| `human_cavalry_provincial_swords.blend` | Road-Wardens, light |
| `human_cavalry_archer.blend` | light horse archer |

`build_cavalry2.py -- <unit> <weapon> <rest|charge>`. Lineup render:
`production/cavalry_lineup.png`.

**Caleb raised the rider 31 mm by hand** ("i moved the man up on the horse to fit
better") -- captured; the seat is now 116 mm, not the 85 mm the saddle measurement
produced. His number ships.

Four things the renders caught that the numbers did not:

* **Legs buried in the barrel.** A 20-degree thigh splay puts the knee 0.14 m off
  centreline, INSIDE a 0.211 m half-width barrel -- both legs vanished and only the
  boots showed at the chest. Over-correcting then splayed the shins outward ON TOP
  of the thighs (each bone is aimed in world space independently, so the components
  ADD) and put the boots 0.553 m out, doing the splits. The thigh goes out over the
  barrel; the shin comes back IN and hangs down its side.
* **The lance ran through the horse.** Standing a 3.22 m pole vertical about the HAND
  leaves half its length below it. Poles now slide down their own axis until the butt
  reaches the stirrup.
* **A bow is not a pole.** The 1.85 m longbow got stood up like a flagpole. Bows,
  crossbows, muskets and shields keep his placement untouched.
* **The weapon read low because of the ARM, not the weapon.** Three passes of
  re-aiming the blade did nothing; the difference against the Road-Wardens tile was
  always the arm. Mounted one-handers now raise the weapon arm -- the same licence
  the seated legs already take.

**A carried pole is not gated on the fist.** Copying his spear grip to the mounted
knight put the nearest vertex 710 mm from the palm and the build refused it -- which
is precisely the reading his ruling already overturned once (*"that spear is exactly
where it needs to be... it works"*). Poles are now judged on whether the SHAFT LINE
passes through the fist (lance 46 mm, spear 66 mm); only one-handers are judged on
the nearest vertex.

**More than one man holds a sword, and they do not hold it the same way.** The
swordsman's blade is forward at the attack beat, the town shieldman's is raised.
Mounted, the forward one vanishes behind the horse's neck. The builder now applies
every candidate grip he placed and keeps whichever points the weapon highest -- his
placements, chosen by measurement.

### 3. The horseman's axe - NEW, `exports/human/horseman_axe.glb`, 76 tris

The one weapon the variants needed and the library never had. Built the halberd's
way: duplicate a library weapon (inherits valid `wpn_atlas` UVs, no atlas re-solve)
and TRANSPLANT a real blade. **Three renders were needed** -- centring the choppa
blade on the shaft gave a mallet, pushing it to one side gave an adze, and
normalising it to axe proportions gave an axe-proportioned BOX, because the choppa's
blade crops to a 0.108 x 0.085 x 0.017 slab. The head is now shaped: narrow at the
eye, flaring to a bowed edge. Gates assert it is lopsided about the haft and that it
tapers (0.028 m at the eye -> 0.148 m at the edge).

### 4. Armour - 12% larger across the whole library, AWAITING HIS EYE

His ruling: *"maybe we need to make everyones armor a bit larger to make them fit
better ... before we do the next teirs of human empire units with more armor"*.

**There is no poke-through.** Every unit rendered with the body flat magenta under
the armour, five poses by three angles: **0.0% of every shell's silhouette** shows
bare body. Two geometric instruments failed before that one worked, both because a
PSX shell of a handful of faces has no interior -- `closest_point_on_mesh` from the
body reported 249 mm of shoulder outside a pauldron (an open cap returns its RIM),
and ray-casting inward from each shell face then reported a jerkin hem at 137 mm (the
legs continuing below the garment). Excluding boundary faces left fewer than four
faces on EVERY piece in the roster.

**The standoff was the wrong lever.** Raising all six `OFF_*` constants 45% moved
every piece 2% -- six more millimetres on a 420 mm cuirass. Standoff is how far a
plate floats off the skin, not how much of the man it covers.

The lever is now `BP_ARMOUR_GROWTH` on `build_armor.py`, applied through
`scale_about`; because `conform` runs afterwards and pushes any vertex that lands
inside the body back out, **growing a piece cannot make it clip**. At 1.12 the human
pieces came out at a median **x1.115** linear (range 1.082-1.134) with the tri budget
unchanged (884 -> 881). Before/after: `production/armour_growth_check.png`.

Units were refit with `refit_armour.py`, a narrow armour-only swap -- NOT
`build_unit.py -- build`, because the README's own rule is never to `build` a figure
he has signed off, and these carry his grips, poses and livery. Body fingerprints are
asserted unchanged through the swap. **`gates-all`: 0 failures, ROSTER GATE PASS (19
units).**

The other four races' GLBs are rebuilt at the same growth, but **no non-human unit
carries an armour block yet**, so nothing consumes them. They are ready for whenever
those rosters get built.

### 5. STOPPED HERE, DELIBERATELY

`ROSTER_PLAN_2026-08-19.md` PART 4 carries the decree's law: ***no tier geometry until
the armour refit passes his eye.*** The refit is built and gated but he has not seen
it. So the remaining tier ladder -- the ~44 armour configurations, the Lord Warden
(#4) and the Hired Captain (#15) -- is NOT started, rather than built on a base he may
want changed. One number (`BP_ARMOUR_GROWTH`) rebuilds all 163 pieces across all five
races and five tiers.

### Still open

* **The gallop's suspension phase.** `Charge` is Run driven harder (cadence x1.39,
  leg swing x1.18, dip 1.50%); it cannot invent the moment all four feet leave the
  ground. Needs footage through the mocap toolkit.
* **The undead horse's rotation channels** -- the last ~6%.
* **Deaths and hit reacts** are still RECON rifle-carry versions on every unit,
  swordsmen included.
* **~130 unused Mixamo clips.**
* **The Tegnar mount** -- bigger and stockier; the horse is the ur-donor for it.

## 8/22 - CAVALRY AT THE ATTACK BEAT (for his eye)

Caleb: *"put all the horse knight units in the mid moment animation of their attacks
so I can make sure the weapons are placed properly."*

`production/cavalry_attack_review.blend` - all eight mounted builds in one row, each
frozen at its attack apex, floor plane, each unit's name as a text object at its feet.
`production/cavalry_attack_check.png` - front and weapon-side per unit, nearest
filtering, labeled with the beat and the gate number.
Built by `tools/blender/units/build_cavalry_attack_review.py`, verified and rendered
from disk by `tools/blender/units/render_cavalry_attack_check.py`.

**NOTHING WAS REBUILT.** The eight shipped blends carry his grips, livery, seat and
the hand-tuned thigh/shin correction; `build_cavalry2.py` was not run. The review
scene APPENDS them and splices an attack pose onto the rider's upper body only.

**THE SPLICE.** `matrix_basis` is parent-relative, so the seated lower half and a
clip's upper half compose exactly: Hips and both leg chains stay as he left them,
spine/neck/head/arms come from the clip's apex. Hips never moves, so the seat is
bit-identical - asserted in the BACK-BONE FRAME (hip position relative to the horse
bone the rider hangs on), which is the only reading invariant to gait, frame and row
position. **Every unit: 0.0003 mm.**

**THE ATTACK HOLD, NOT THE PARADE CARRY.** The shipped files hold the MOUNTED CARRY -
pole stood vertical out of the stirrup, one-hander lifted to a guard. That is a
resting carry derived for the lineup. At the attack beat the hold that belongs is his
`grip`. Restored verbatim for the lance, the Road-Warden sword and the bow; the
knight's spear takes his `provincial_spears` hold (same 2.72 m armory GLB, so the raw
basis transfers); the axe and arming sword replay `build_cavalry2.py`'s own borrow /
most-raised derivation. **No stored grip was written or regenerated.**

### Gate table

| unit | clip @ beat | mount | gate | measured | tol | elbow | ext | arm raised | seat drift | fresh-scene |
|---|---|---|---|---|---|---|---|---|---|---|
| knight_lance | HE_polearm_thrust__knight f31 | Idle f75 | shaft | 59.2 mm | 140 | 71 deg | 0.58 | no | 0.0003 mm | yes |
| knight_lance_charge | - f- | Charge f11 | shaft | 59.2 mm | 140 | 79 deg | 0.64 | no | 0.0003 mm | yes |
| knight_spear | HE_polearm_thrust__knight f31 | Idle f75 | shaft | 8.2 mm | 140 | 71 deg | 0.58 | no | 0.0003 mm | yes |
| knight_spear_charge | - f- | Charge f11 | shaft | 61.7 mm | 140 | 79 deg | 0.64 | no | 0.0003 mm | yes |
| knight_arming_sword | HE_sword_attack f31 | Idle f75 | nearest | 76.6 mm | 120 | 94 deg | 0.73 | 23 deg | 0.0003 mm | yes |
| knight_horseman_axe | HE_sword_attack f13 | Idle f75 | nearest | 49.4 mm | 120 | 109 deg | 0.81 | no | 0.0003 mm | yes |
| provincial_swords | HE_sword_attack f34 | Idle f75 | nearest | 79.6 mm | 120 | 88 deg | 0.70 | 56 deg | 0.0003 mm | yes |
| archer | HE_bow_aim__archer f32 | Idle f75 | nearest | 127.5 mm | 160 | 166 deg | 0.99 | no | 0.0003 mm | yes |

`built` and `reload` agreed to 0.1 mm on every row; **0 failures**, head above hips on
all eight.

### Three instrument defects this pass found

* **THE SHAFT-LINE DATUM WAS UNSTABLE.** `build_cavalry2.py` anchors the shaft line on
  the extreme VERTEX along the axis, and that vertex sits on a ring up to half the
  shaft's cross-section off the centreline - so which one wins is decided by the last
  digit. A float32 keyframe round trip flipped it: the same spear read **17.9 mm
  in-session and 11.1 mm reloaded**, the same bow **97 -> 128**. The datum is now the
  mesh CENTROID, which is on the centreline by construction, and build and reload now
  agree exactly. The recorded 46 mm / 66 mm readings were taken on the old datum; the
  code's actual gate has always been 140 mm.
* **A BOW IS NOT A POLE - IN THE GATE EITHER.** The longbow is 1.85 m, so a bare length
  test sent it down the shaft-line branch and measured his fist against a line through
  the limb tips, which means nothing. Bows are judged in the fist now. Its 127.5 mm
  reads high because the datum is the WRIST (the hand bone's head) and a bow is gripped
  at the riser, a hand's width along - his placement is correct and untouched.
* **NEITHER OBVIOUS APEX SCORE FINDS A MID-SWING.** Maximum forward reach of the blade
  lands on the follow-through: elbow **173 deg, extension 1.00** - a locked-out
  mannequin. Capping extension at 0.97 then threw it to **f3, the wind-up**, blade
  0.23 m in front of the chest. The beat is now scored as the FASTEST BLADE in the
  forward half of the swing, which has a bent arm for free (measured 88-109 deg).

### The mounted one-hander raise is a DELTA here, not the guard pose

`build_cavalry2.py` raises a resting one-hander by re-aiming the arm onto a fixed
guard direction. Applied on top of a swing that would delete the swing. Here the raise
is ONE rotation about the shoulder joint carrying arm, forearm, hand and weapon as a
rigid body - elbow bend, wrist and grip untouched. It fires only when the clip leaves
the hand below the shoulder: 23 deg on the arming sword, 56 deg on the Road-Wardens,
and not at all on the axe, whose apex already puts the hand 0.21 m above the shoulder.

### NEXT ACTION IS HIS

Open `production/cavalry_attack_review.blend` and fix any hold that reads wrong. Every
weapon there is bone-parented and free to move; the rider's bones are keyed at frame 1
so nothing is volatile. **Weapon-placement sign-off at the attack beat is his call.**


## 8/22 late - THE SHIN ARMOUR WAS A BUILD-ORDER ARTIFACT, AND THE RIDING HAND IS NOW LAW

### 0. Armour growth: SIGNED OFF

Caleb on the 12% growth refit: *"all the other pieces of armor looks fine"*. The
`ROSTER_PLAN_2026-08-19.md` PART 4 block on the tier ladder -- *no tier geometry until
the armour refit passes his eye* -- is **released**.

### 1. His shin fix has no saved home, and the real defect was worse

*"i moved the shin armor forward on one of them. that needs to be adjusted for all of
the knights."* **There is no such edit on disk.** Every greave and cuisse in
`production/human_review_scene.blend` (8/20 18:06) matches `human_empire_units.blend`
bit for bit -- transform, parent bone and vertex hash. No blend anywhere in the project
was written between 8/20 18:06 and this session. His hand edit was in a live session
that was never saved, and that session is closed. **Nothing was guessed from it.**

Measuring instead found the actual fault, and it is bigger than a nudge. Greave
centroid forward of its own bone (body front -Y):

| file | mtime | greave L / R |
|---|---|---|
| `human_cavalry_knight_lance` | **17:47** | **+34.9 / +35.9 mm** |
| every other mounted build | 16:59-17:03 | **-35.9 / -36.8 mm** |

**Seven of the eight mounted files shipped with the shin guards on the BACK of the
calf** -- the exact defect he reported on 8/20 (*"you have all the riding knights shin
gaurds on the back part of their calves not their shins"*). `build_cavalry2.aim()` was
rewritten from a full re-orientation (which sets ROLL from the aim direction and throws
the rest roll away) to a SWING (roll inherited), and its `assert fwd > 0.004` gate is
correct -- **only the lance was rebuilt afterwards.** The other seven predate both.

`tools/blender/units/fix_cavalry_shin_roll.py -- --apply` re-aims the six leg bones in
those seven with the current swing `aim()` and the build's own THIGH/SHIN/FOOT
constants. **After: every file within 1.3 mm of the lance.** Render:
`production/shin_forward_check.png`.

| file | greave L | greave R | cuisse L | cuisse R | hip moved |
|---|---|---|---|---|---|
| lance (reference) | +34.9 | +35.9 | +52.1 | +48.0 | - |
| lance_charge | -36.5 -> **+35.5** | -36.7 -> **+35.8** | +16.7 -> **+50.8** | +28.9 -> **+48.1** | 0.00000 mm |
| spear | -35.9 -> **+34.3** | -36.8 -> **+36.5** | +11.3 -> **+52.2** | +32.3 -> **+47.9** | 0.00000 mm |
| spear_charge | -36.5 -> **+35.5** | -36.7 -> **+35.8** | +16.7 -> **+50.8** | +28.9 -> **+48.1** | 0.00000 mm |
| horseman_axe | -35.9 -> **+34.3** | -36.8 -> **+36.5** | +11.3 -> **+52.2** | +32.3 -> **+47.9** | 0.00000 mm |
| arming_sword | -35.9 -> **+34.3** | -36.8 -> **+36.5** | +11.3 -> **+52.2** | +32.3 -> **+47.9** | 0.00000 mm |
| provincial_swords / archer | no leg armour; legs re-aimed anyway (the roll twisted the calf mesh) | | | | 0.00000 mm |

Nothing else was touched: not the seat (his 31 mm lives in the armature's object
location and is asserted unchanged), not a grip, not a weapon, not the horse, not a
mesh, not an armour transform.

**AND `build_cavalry2.py`'S OWN LEG GATE IS WRONG.** It asserts `0.21 < |x| < 0.34` on
the knee and boot in WORLD x, but the rider does not sit on the centreline -- hip x is
+26 mm on the lance and +85 mm on the spear -- so the shipped lance's right boot at
x = -0.189 would fail it today. The honest check is the leg's geometry RELATIVE TO HIS
HIP, which is what the fix tool uses.

### 2. Parenting audit: 210 gear/body objects across 9 blends, 0 failures

Every armour, gear and weapon object is bone-parented to its rig with a real bone name;
every body carries an armature modifier and a parent. **0 scale drift**: no piece has a
different object scale in one blend than another. 15 pieces carry a deliberate non-unit
scale -- all of them helms, `1.05/1.05/1.10` on the open helms, `1.26/1.20/1.10` on the
knight's, `1.4031/1.2306/1.0736` on the archer/crossbow/swordsman group -- and all 15
survived every re-parenting intact. The helm-scale wipe recorded on 8/19 is not present
anywhere in the current human roster.

### 3. THE RIDING HAND LAW -- standing, from here on

Caleb: *"their free hands would ideally be helping them ride the horse, but not for the
archer. the left hands just need to be animated more not just floating off to the
side."*

**LAW: on every mounted unit except the archer, the free (left) hand holds REINS above
the pommel. It never floats off to the side. This applies to every future mounted pose
or animation pass, idle and charge alike.** The archer is exempt -- both his hands are
on the bow.

Applied to all seven non-archer builds in `production/cavalry_attack_review.blend`.
Solved as a two-link analytic reach baked to FK -- never an IK constraint, which reaches
through the clavicle into the spine -- with **the elbow costed, not just the hand**: the
swivel about the shoulder-to-hand axis is swept and scored on elbow height against the
hand, lateral flare off the chest, and being inside the animal.

**HOW FAR FORWARD IS SOLVED, NOT PICKED.** At the pommel proper (0.30 m forward of the
seat) the station sits 0.34 m from the shoulder and the elbow closes to **57 deg** -- a
folded arm tucked under the chin, not a man holding reins. Elbow angle is a pure
function of shoulder-to-hand distance, so the reach that gives a natural 100 deg is
solved for and the station walked forward along the horse's own topline until it is met.

| unit | palm miss | elbow | horse intersections |
|---|---|---|---|
| knight_lance | 0.0 mm | 101 deg | 0 |
| knight_lance_charge | 0.0 mm | 99 deg | 0 |
| knight_spear | 0.0 mm | 101 deg | 0 |
| knight_spear_charge | 0.0 mm | 99 deg | 0 |
| knight_arming_sword | 0.0 mm | 100 deg | 0 |
| knight_horseman_axe | 0.0 mm | 100 deg | 0 |
| provincial_swords | 0.0 mm | 99 deg | 0 |
| archer | exempt | - | - |

**`production/rein_grip_point.json` is written for the tack modeller** -- where the reins
must terminate, per unit and as one shared point, in the mount's own frame (horse at the
origin facing -Y). Shared point: **(0.140, -0.451, 1.686)**. The per-unit spread is up to
60 mm and it is all rider-off-centre plus the charge gait, not pose error.

### 4. His three weapon fixes: NOT HARVESTED, nothing to harvest

*"i fixed 2 spears and a sword."* No save of `production/cavalry_attack_review.blend`
exists newer than the 22:59 build, and no other blend in `production/` has been written
since. **Skipped rather than guessed.** The moment he saves, the two spears and the sword
can be diffed against the manifest in `production/cavalry_attack_review.json` and stored
back into the unit configs as LOCKED attack grips.

### 5. Mounts: he wants tack

*"and i want the horses to have mounts too"* -- saddle, bridle, reins, stirrups. Handed
to the tack modeller; `rein_grip_point.json` is the contract between that work and these
poses.

---

## 8/22 — HORSE FORELEG AUDIT (read-only, his ruling pending)

His ask: *"confirm the horse is rigged up properly im seeing the front legs might not
have a mid bend to them, its really a three part articulation of the horse legs in the
front, do some resaerch on this subject before changing them."*

**NOTHING WAS CHANGED.** `D:\Projects\Asset COllector\mounts\bp_mounts_rig4.blend` was
appended into a fresh headless scene and measured. Render:
`production/horse_foreleg_audit.png` (3624x1870, 4 poses wide + 4 front-leg close-ups,
bone chain drawn on, right-side legs masked so the near silhouette is unambiguous).

### The anatomy he is describing

Real foreleg, proximal to distal: scapula - **shoulder joint** - humerus - **elbow**
(sits high, inside the body silhouette) - radius/ulna fused ("forearm") - **carpus**, the
"knee", 7-8 small bones in two rows, the prominent MID-LEG break - cannon bone (3rd
metacarpal) - **fetlock** (metacarpophalangeal), which hyperextends and sinks under load -
pastern - **coffin joint** - hoof. Three visible articulations below the body:
**elbow, carpus, fetlock** - his "three part articulation".

Published kinematics: carpal flexion/extension ROM **62 +/- 7 deg at walk, 77 +/- 5 deg at
trot**; in trot the carpus does **15 +/- 6 deg in stance and 76 +/- 13 deg in swing**, i.e.
almost all of it in swing. Palmar fetlock angle **218 deg walking, 226 trotting, 240
galloping**. Sources: Veterian Key "The forelimb"; Mad Barn equine joint anatomy;
Hodson/Clayton 3D carpal + metacarpophalangeal kinematics (J Equine Vet Sci / Equine Vet J).

### What the rig actually is (measured, world metres, withers 1.561 m)

Front-left chain, 4 bones, 3 pivots below the body:

| bone | head z | length | what it is anatomically |
|---|---|---|---|
| `FrontLeg.L` | 0.795 | 0.153 | horizontal spacer, spine -> leg plane. **Not a joint.** |
| `FrontUpLeg.L` | 0.795 (51% of withers) | 0.377 | scapula + humerus + radius MERGED. Pivot = shoulder and elbow in one. Real elbow sits at 57%, so this is ~6 points low. |
| `FrontLowLeg.L` | **0.423 (27%)** | 0.404 | **the CARPUS. It exists.** Real carpus is at 30-32% of withers - the rig's is ~6 cm low but unmistakably the knee. Below it: cannon. |
| `FrontFoot.L` | **0.021 (1.3%)** | 0.255 | horizontal plate lying on the ground. A **ground pivot**, not a fetlock. Real fetlock is at 13% (~0.20 m). |

Hind is the same shape: `BackLowLeg.L` head at 0.571 (36.6%) = the hock (real 34%), then a
ground pivot. **Neither end of the horse has a fetlock.**

`FrontLowLeg.L/.R` and `BackLowLeg.L/.R` each carry an **IK constraint**. No clip keys the
UpLeg or LowLeg bones at all - every clip keys only `FrontLeg`/`FrontFoot` (and
`BackLeg`/`BackFoot`) and the IK solves the mid joint. That is why the carpus bends with no
carpus keys.

### Flex, measured bone-to-bone, front-left carpus vs hind-left hock

| clip | carpus ROM | hock ROM | real-horse target |
|---|---|---|---|
| Idle | **7 deg** | 2 deg | n/a (standing carpus IS straight) |
| Walk | **64 deg** | 62 deg | walk 62 +/- 7 |
| WalkSlow | **90 deg** | 55 deg | - |
| Run | **101 deg** | 44 deg | trot swing 76 +/- 13 |
| Charge | **101 deg** | 47 deg | - |
| Death | 66 deg | 57 deg | - |

**Peak fold is anatomically correct.** The defect is DURATION and AVERAGE:

| | front carpus | hind hock |
|---|---|---|
| Run: frames the joint is bent past 140 deg | **4 of 21** | **21 of 21** |
| Run: frames at a mathematically straight 180.0 deg | **13 of 21** | 0 |
| Charge: frames bent past 140 deg | 3 of 15 | 15 of 15 |
| Run: cycle-MEAN bulge of the mid joint off the straight shoulder-to-hoof line | **0.063 m** | **0.223 m** |
| Idle: same measure | 0.064 m | 0.134 m |

Leg span is 0.774 m front / 0.781 m hind, so those bulges compare like for like. **The hind
leg's break is 2.1x the front's standing and 3.5x through a gallop.** That ratio is exactly
what his eye read as "the front legs have no mid bend". On Run/Charge the front IK chain
also hits **full extension - 0.10 to 0.23 deg between the two bone axes, i.e. collinear** -
which is a locked-out mannequin limb by our own arm law.

### Skinning is NOT the problem

Three vertex rings bracket the carpus (world z 0.485, 0.423/0.407, 0.360) and the weights
blend **0.478 / 0.521** exactly on the joint. The Run f6 close-up in the render shows the
mesh folding into a clean V at the knee. `FrontLowLeg.L` covers z 0.000-0.506, 24 verts.
Nothing to fix here.

### SEPARATE DEFECT FOUND WHILE MEASURING - the Walk clip is half dead

Every f-curve in `Walk` stops keying at **frame 32**, but the action's `frame_range` is
**0..64**. Frames 33-64 are a frozen hold: the front carpus sits at exactly 154 deg for 32
consecutive frames. The cycle **closes perfectly at f32** (Body and all four feet return to
their f0 world position, delta 0.0000 m), so the back half carries no information at all.
`exports/horse.glb` ships Walk as f0..64, so any consumer that plays the whole clip walks
for 32 frames and then stands still for 32. (Those exports are also dated 2026-08-18, i.e.
BEFORE the rig4 unit fix - they still carry the 32%-underground Run hooves.)

### VERDICT

- **Structure:** the carpus is PRESENT, correctly placed and correctly driven. What is
  genuinely missing is the **fetlock/pastern** - the third part of his three-part chain -
  on all four legs. The elbow is also merged into the body pivot, which is normal and
  defensible at 690 tris because a real elbow lives inside the body silhouette.
- **Skinning:** correct. Not the cause.
- **Animation:** **this is the cause.** The joint exists and can fold 101 deg, but the donor
  clips hold the foreleg straight - dead straight, 180.0 deg - for most of every cycle,
  while the hind leg is never straight for a single frame.

### RECOMMENDED PATH (one, his to rule on)

**Fix the animation. Do not add a fetlock bone yet.**

1. Cap the front IK so the chain never reaches full extension - clamp the carpus to
   <= 168 deg. Cheapest lever: `FrontFoot.L/.R` location curves, the IK target. No mesh, no
   weights, no UVs, no atlas, no undead derivation touched.
2. Widen the swing window so the fold is held longer: Run/Charge should have the carpus
   bent past 140 deg for roughly a third of the cycle (real horses do ~76 deg of carpal
   flexion through the whole swing phase), not 4 frames of 21.
3. Trim `Walk` to f0..32, or key a second stride into 33..64. The cycle already closes at
   f32 so trimming is lossless; then re-export.
4. Re-export both GLBs from `bp_mounts_rig4.blend` - the current exports predate the rig fix.

**Cost of the path NOT taken (adding a fetlock), stated honestly so it is a decision and not
an oversight:** 4 new bones; a new vertex ring in each leg (the front leg has *no* geometry
at all between z 0.360 and z 0.111, a bare 0.25 m of cannon) which raises the 690-tri
budget; re-skin of the bottom 0.2 m of four legs; the leg column's cylindrical UV island is
an atlas contract shared by all 8 colourways and would have to be re-cut; the undead horse
is derived from the living mesh through a measured deformation field and would have to be
rebuilt, which throws away his approved skeletal sculpt; and **none of the 11 clips (Idle,
Walk, WalkSlow, Run, Death, Charge + the 5 undead copies) has a single key for the new bone**
- either every clip is re-authored or the pastern is re-parented into the IK chain and every
clip re-baked. That is a full pipeline re-run for a joint 0.2 m off the ground on a unit the
RTS camera sees at a distance. Worth doing only if a mount ever gets a close-up.

**Nothing proceeds without his ruling.**

### 8/22 addendum - HIS THREE WEAPON HOLDS FOUND AND STORED; THE LIVE WINDOW COULD NOT BE UPDATED

*"i fixed 2 spears and a sword"* -- **found, and they were already saved.** They are in
`production/human_review_scene.blend`, not in the attack review: `recent-files.txt` has
not been rewritten since 8/20 18:06, which proves his running Blender has never opened
`cavalry_attack_review.blend`. Three weapons in that file differ from anything the
pipeline produces, and they are exactly two poles and a sword:

| object | rig | shaft through fist |
|---|---|---|
| `he_knight_lance.002` | PSXRig_knight.003 | 153 mm (pipeline: 59) |
| `he_knight_spear.001` | PSXRig_knight.006 | 131 mm (pipeline: 62) |
| `he_provincial_swords_sword.001` | - | **0.1 mm**, nearest vertex 60 mm |

**Stored under a NEW key `grip_mounted`** in `13_human_knight.json` and
`16_human_provincial_swords.json`. 8/19 late-14 is explicit -- a weapon has one
`matrix_basis` and asking for a second placement destroys the first unless somewhere
separate is ready to hold it -- so `grip` (foot attack) and `grip_shoulder` (rest) were
asserted unchanged through the write.

**NOT applied to the attack review, deliberately.** These were placed against the 8/20
LINEUP carry, not the attack beat. Applying a parade hold to a mid-swing would be a
guess about which he meant. **Open question for him: are these his MOUNTED PARADE holds
(keep both, as stored), or does he want them to be the mounted ATTACK holds too?**

**The shin edit is still not recoverable.** `quit.blend` (8/20 18:06, the previous
session's exit state) has `he_knight_greave_l.004` at a different transform from the
saved file -- but measured, that state puts the greave **-35.9 mm, BEHIND** the leg,
while the saved file has it forward. So quit.blend is the PRE-fix state, not a rescued
edit. Nothing was written from it.

**HIS LIVE BLENDER COULD NOT BE UPDATED.** `blender.exe` PID 4380 is running with
`human_review_scene.blend` open, but the MCP addon is not listening (four connection
attempts refused). Its 23:09 autosave is identical to the file on disk across all 218
mesh objects and all 31 rigs' pose bones and object transforms -- **zero unsaved work in
that session**, so opening another file there loses nothing.

## 8/22 late-2 - HE WAS RIGHT, THE KNIGHTS HAD SHIFTED; AND THE SEAT IS NOW A MARKER

*"all the knights seem to have shifted on the horses."*

**HIS EYE BEAT THE GATE.** The shin-roll fix reported hip drift 0.00000 mm and I
reported it as clean. The gate watched the HIP. Measured against each file's
signed-off `.blend1`, relative to the horse's Back bone:

| bone | moved |
|---|---|
| hip, spine, head, both arms | **0.0 mm** |
| knee | **114.4 / 116.7 mm** |
| boot | **67.9 / 74.3 mm** |
| toe | **107.6 / 112.6 mm** |

A rider whose legs sit 11 cm differently on the barrel reads as having shifted at a
bit-identical hip. **A seat gate that measures only the hip is not a seat gate.**

**WHY.** Attempt 1 re-aimed all six leg bones with `build_cavalry2.aim()` to reproduce
the one file rebuilt after the roll fix. It does -- and it also throws away the
hand-tuned seated legs in the other seven. Category (b), collateral, never approved.

**THE FIX IS A ROLL, BECAUSE THE DEFECT WAS A ROLL.** The greave was never misplaced;
the bone under it was spun. So the correction is a pure TWIST ABOUT EACH BONE'S OWN
AXIS -- head and tail are fixed points of that rotation, so no joint can move -- with
every child restored to its saved armature-space matrix so the spin does not inherit.
Each file was reopened from its signed-off `.blend1`; the damaged version was never
read.

| | greave L | greave R | cuisse L | cuisse R | twist | worst joint drift |
|---|---|---|---|---|---|---|
| lance (reference, untouched) | +34.9 | +35.9 | +52.1 | +48.0 | - | - |
| lance_charge / spear_charge | **+36.6** | **+36.9** | **+53.2** | **+48.1** | -175/+174, +72/-53 deg | 0.0015 mm |
| spear / axe / arming_sword | **+36.7** | **+36.8** | **+54.4** | **+47.0** | -168/-179, +78/-47 deg | 0.0015 mm |
| provincial_swords / archer | no leg armour -- restored, nothing else done | | | | | 0.0000 mm |

**Verified from disk against the 8/20 baseline: every rider bone within 0.006 mm, 0
bones off by more than 0.05 mm.** Before/after: `production/knight_shift_check.png`.

### THE SEAT CONTRACT -- `build_seat_contract.py`

*"put a seat marker node and a butt node and make sure they dont move around or if
they do in an animation they return to the right spot"*.

The seat was the literal constant `0.116` inside `build_cavalry2.py`. A number in a
build script cannot be checked by anything downstream. Now:

* **`SEAT`** -- an empty in `bp_mounts_rig4.blend`, bone-parented to `Back` at
  `(+0.26555, +2.32355, -0.75502)` in that bone's frame. Added as surgery: one object,
  nothing else touched, every pose bone zeroed before saving, reloaded from a fresh
  scene and re-measured (0.0002 mm).
* **`BUTT`** -- an empty on each rider rig, bone-parented to `mixamorig:Hips` at the
  pelvis contact point. Added to all 8 mounted builds.
* **The marker IS the number.** A build snaps BUTT to SEAT.
* Published for the tack agent: `production/seat_contract.json`.

**Per-clip drift, every frame of every mount clip:**

| clip | frames | BUTT-to-SEAT drift | saddle gap | excursion | returns to |
|---|---|---|---|---|---|
| Idle | 151 | **0.0001 mm** | 116.7 mm | 0.0 mm | **0.0 mm** |
| Walk | 65 | **0.0001 mm** | 112.0-162.7 mm | 50.7 mm | **0.0 mm** |
| WalkSlow | 49 | **0.0001 mm** | 116.5-169.3 mm | 52.7 mm | **0.0 mm** |
| Run | 21 | **0.0003 mm** | 118.5-171.6 mm | 53.0 mm | **0.0 mm** |
| Charge | 15 | **0.0001 mm** | 115.0-168.1 mm | 53.1 mm | **1.0 mm** |
| Death | 27 | 0.0002 mm | instrument invalid during the collapse | - | - |

Exactly his ruling, measured: the rider **does not move** relative to the marker
(0.0003 mm worst case across 328 frames), and the real saddle gap **moves ~53 mm on
every stride and returns to within 1 mm** -- that is the horse's spine flexing under
him, not a broken parent.

**Two things recorded rather than papered over.** (1) `Death` drops the mount to the
ground and the saddle-gap probe's y-band starts sampling other body parts, so its
excursion number is meaningless there; the rigid offset still holds at 0.0002 mm.
(2) The signed-off hip position in the Back-bone frame spreads 235/497/191 mm across
the 8 builds, because each build captured its parent inverse against whatever gait the
horse was in. The physically meaningful invariant -- the saddle gap -- agrees to within
2 mm on all eight (104.9 / 115.1 / 116.7 mm). **The Back-bone-frame offset is
gait-contaminated and must not be used as the seat number; the marker plus the saddle
gap is.**

### 8/22 late-3 - THE SEAT SPREAD WAS MY OWN UNITS BUG, NOT A GAIT ARTEFACT

I flagged the 235 / 497 / 191 mm spread in the Back-bone-frame hip offsets as
"gait-contaminated" and it was greenlit to re-derive all eight parent inverses against
one common gait. **Tested before doing it, and the premise was wrong on both counts.**
`tools/blender/units/normalise_seat_bookkeeping.py`. **Nothing was moved.**

**1. The offset cannot depend on the gait.** A bone-parented object's world matrix is
`bone_frame(frame) @ matrix_basis`, so the offset expressed in that frame is a stored
constant. Sampled at **Idle f0, Idle f75, Run f10 and Charge f14** on all eight builds:
worst disagreement **0.0003 mm**. Re-deriving the parent inverses against Idle f0 is a
mathematical no-op, and forcing all eight onto one offset would MOVE riders he has
signed off. Not done.

**2. The spread was never in metres.** `horse_rig` ships with object scale **0.2546** --
the deliberate change of units from the mounts rebuild -- and the bone-parent frame
carries it, so its inverse multiplies every offset by **3.93**. In metres the spread is
**59.9 / 126.5 / 48.8 mm**, and `seat_contract.json` now carries both readings with the
units named.

**3. One real outlier, and it is the file I never touched.** Saddle gap at the common
gait (Idle f0), BUTT against the deforming back:

| unit | saddle gap |
|---|---|
| knight_lance | **102.87 mm** |
| knight_lance_charge / knight_spear_charge | 115.10 mm |
| spear / axe / arming_sword / provincial_swords / archer | 115.89 mm |

Seven of eight agree to **0.79 mm**. `knight_lance` sits **13.0 mm deeper** -- it is the
one rebuilt on 8/20 at 17:47 after the roll fix, so it took a fresh saddle measurement
the others never got. My earlier "all eight within 2 mm" was comparing readings taken
at each file's own frame; **the honest spread is 13.02 mm.**

**OPEN, NEEDS HIS CALL:** level `knight_lance` onto the other seven (a 13 mm lift), or
leave it. It moves a rider, so it is not mine to decide.

**Zero visual change asserted.** No unit blend was written by this pass. Every rider
bone re-measured from disk against the 8/20 signed-off baseline: worst **0.00596 mm**,
**0 bones over 0.05 mm**.

### 8/22 late-4 - THE LANCER IS BACK ON HIS RULED SEAT

`tools/blender/units/level_lance_seat.py -- --apply`.

His 8/20 ruling stands: he raised the rider by hand -- *"i moved the man up on the
horse to fit better"* -- and `build_cavalry2.py` carries **116 mm, not the 85 mm the
saddle measurement produced**. `human_cavalry_knight_lance` was rebuilt at 17:47 after
the roll fix and that rebuild took a FRESH measurement instead of his number, which is
why it alone sat 13.0 mm deeper. Lifting it enforces his ruling; it does not invent a
new seat.

**A whole-rider rigid lift, and only that.** The single thing written is the rider
armature's `matrix_basis` -- its offset from the horse bone it hangs on. Weapon, armour
and the BUTT node are all parented under that armature and ride along.

| check | result |
|---|---|
| saddle gap | 102.87 -> **115.89 mm** (the seven read 115.10-115.89) |
| pose bones bit-identical | **41 of 41** |
| parented objects' own transforms bit-identical | **15 of 15** (lance grip loc unchanged) |
| worst deviation from a pure +13.02 mm Z lift | **0.000491 mm** |
| fresh-scene verify (appended into an empty file) | **115.89 mm** |

**All eight builds now agree on the seat to 0.79 mm** (115.10 .. 115.89), down from a
13.02 mm spread.

Flagged for his eye in `production/cavalry_attack_check.png`: the header carries an
orange CHECK THIS line and the `knight_lance` tile is labelled `<-- LIFTED 13.0 mm`.
**He can veto on sight** -- reverting is the same script with the sign flipped, and
nothing else in that file was touched.

---

## 8/22 - HORSE TACK BUILT, AWAITING HIS EYE

His ruling: *"i want the horses to have mounts too"*. Both mounts now carry a saddle,
a livery caparison, a girth, a bridle with bit, reins and stirrups on straps; the
undead gets the rotted variant of the same set (parted noseband, snapped off-side
rein, mould-and-rust atlas row).

`D:\Projects\Asset COllector\mounts\bp_mounts_tack.blend` — **166 tris on the living
horse, 158 on the undead**, one material, one 256x128 atlas at 30 KB. Contact sheet
with both mounts x 4 angles, mid-Walk, mid-Run and the 44 px register strip:
`production\horse_tack_check.png`. Write-up and the five wrong instruments it cost:
`MOUNTS_README.md` under 2026-08-22.

**Nothing is integrated.** `bp_mounts_rig4.blend` and `bp_mounts.blend` are untouched
and the cavalry builds still append a bare horse. Integration is gated on his eye.

**Drift against the anchor bone is 0.000 mm on every clip** for the saddle, both
stirrups and the bridle — they are rigid on `Torso` and `Head` respectively, which is
what a saddle tree and a bridle actually are. Blanket and girth are skinned and
conform to the barrel (max 26.0 and 14.4 mm). The reins are a rope: `Head` to `Back`,
judged on their two terminals, which hold 21-35 mm on every frame of every clip.

**Two contracts consumed, one still open.**

* `rein_grip_point.json` landed while this was building and is used as the authority.
  The reins terminate at the shared station (0.14021, -0.45149, 1.686) and an empty
  named `REIN_GRIP` sits there, bone-parented to `Back` — the same `SEAT_BONE`
  `build_cavalry2.py` parents the rider to. The undead's is derived by the saddle-seat
  delta (0, -0.210, +0.146); re-derive from its own entry if undead cavalry is built.
* `seat_contract.json` was **not** published when this ran. `build_tack.py` reads it
  if present and slides the saddle, skirt and blanket to the marker. Until then the
  saddle seat surfaces are **horse (0.000, +0.020, 1.262)** and
  **undead (0.000, -0.190, 1.402)** in mount-local metres — reconcile the marker
  against those two numbers and re-run.

**Stirrup height came off the rider, not a guess.** `human_cavalry_knight_arming_sword`
puts both `ToeBase` bones at z 0.434, |x| 0.245 — the tread is at z 0.400-0.432 and
the boot lands in it. The iron therefore hangs below the belly line, because that is
where his feet are after he raised the rider 31 mm on 8/20.

Open, measured, and recorded rather than papered over: the girth's lowest vertex is
swallowed by the foreleg on Walk/Run/Charge (worst 77 mm). The girth belongs behind
the elbow and the elbow goes over it; the donor has no elbow shaping. The under-belly
span was removed because the camera never sees it, which halved the problem and saved
4 tris.

### FOUND WHILE BUILDING THE TACK — `bp_mounts_rig4.blend`'s LIVING HORSE HAS NO UVs

Not caused by this work, not fixed by this work, and it wants fixing before anything
else consumes the shipping mount.

```
bp_mounts.blend       (8/18)  horse         uv ['UVMap']  mats ['mount_mat']
                              undead_horse  uv ['UVMap']  mats ['mount_mat']
bp_mounts_rig4.blend  (8/20)  horse         uv []         mats ['Material.003', 'Material.006']
                              undead_horse  uv ['UVMap']  mats ['mount_mat']
exports/horse.glb     (8/18)  TEXCOORD_0 present, material mount_mat
```

The 8/20 rig4 rebuild goes back to the CC0 donor to get the units right — and the
donor's own flat-colour materials came with it. `Material.003` is base colour
(0.175, 0.074, 0.047) and `Material.006` is (0.020, 0.020, 0.020): the Quaternius
body brown and mane black. The 375 polygons are split 275 / 100 between them. There
is no image texture on either and **no UV layer on the mesh at all**.

Consequences, in order of how much they cost:

* the living horse **cannot be recoloured**. `mount_atlas.png`'s whole point is that a
  colourway swap is a pure V offset of 0.125; with no UVs, rows 0-3 (bay, black,
  dapple, white) are unreachable for the animal they were painted for.
* it renders as flat donor brown, not the composed coat. Pass 6 and pass 7 spent four
  rebuilds getting that cell to stop reading as varnished wood, and rig4 does not show
  it.
* `build_uv_mat.py`'s guards — *every UV inside the atlas, the living horse entirely
  inside row 0, unique-UV count reported* — are the exact tests that would have caught
  this, and the rig4 rebuild is not wired to run them. `rebuild_horse_rig4.py` should
  end by asserting a UV layer and `mount_mat` on **both** mounts, the way
  `build_ship.py` asserts identity transforms.

The undead is unaffected (UVMap present, `mount_mat`, v 0.378-0.497, correctly inside
row 4).

`bp_mounts_tack.blend` inherits the state of whatever it appends, so its living horse
has the same gap. **The tack's own UVs and material are unaffected** — every `tack_*`
object carries one UV layer inside its own atlas row, asserted on build and again on
append.

### 8/22 — KNIGHT MOCAP SET (awaiting his eye)
*"look at videos of knights and use the motion capture pipeline to make some more realistic
animations for them."*

**10 clips, `HE_mocap_*`, in `production/knight_mocap_review.blend`** — one PSXRig_knight per clip
in a labelled row, each action assigned and playable, ground plane under them, camera + video at
`production/knight_mocap_review.mp4` (1920x620, 9.3 s, nearest filtering). **Nothing has been
adopted into a unit. No unit blend and no armoury file was opened for writing.**

Takes, previews and the tooling: `C:\Users\caleb\mocap-toolkit\takes\knights\`,
footage and its NOTES.md at `C:\Users\caleb\mocap-toolkit\footage\knights\`.

#### Sources — real fighters, real footage, all MediaPipe (`commercial_use: true`)

| what | source | detection |
|---|---|---|
| longsword, 7 cuts + 1 thrust, solo, side profile | `youtu.be/AK1I1TeLV_w` | **0.997** |
| Lignitzer sword & buckler, *The Swordsman* | `youtu.be/a5Nc2qmfOV8` | **0.997** |
| Matt Galas, montante solo drill, 64 cuts | `youtu.be/vhNnwby--yQ` | **1.000** |
| JustinSwordFit, solo spear progression drill | `youtu.be/yRlOfo369DI` | **1.000** |
| Theatre IV basic stage falls (3 variants) | `youtu.be/vMrrnGW6hco` | 0.980 / 1.000 / 1.000 |
| Académie Duello spadone flow | `youtu.be/IQ1MQ3CJGIw` | **0.743 — REJECTED** |
| *Can You Move in Armour?* (Jaquet), running in plate | `youtu.be/q-bnM5SuQkI` | **0.845 — REJECTED** |
| same film, axe-chopping in plate | `youtu.be/q-bnM5SuQkI` | 0.964 detected, **REJECTED on form** |

#### The clips

| clip | frames | s | cut from | detection | ground | stance slide | source |
|---|---|---|---|---|---|---|---|
| `HE_mocap_sword_cut_a` | 33 | 1.10 | sword_7cuts f42-74 | 0.997 | -0.004 | 31.8 mm | AK1I1TeLV_w |
| `HE_mocap_sword_cut_b` | 45 | 1.50 | sword_7cuts f112-156 | 0.997 | -0.017 | 11.0 mm | AK1I1TeLV_w |
| `HE_mocap_sword_cut_c` | 51 | 1.70 | buckler_drill f208-258 | 0.997 | -0.019 | 32.4 mm | a5Nc2qmfOV8 |
| `HE_mocap_sword_thrust` | 45 | 1.50 | sword_7cuts f228-272 | 0.997 | -0.004 | 23.2 mm | AK1I1TeLV_w |
| `HE_mocap_greatsword_cut` | 55 | 1.83 | montante f58-112 | 1.000 | -0.006 | 43.3 mm | vhNnwby--yQ |
| `HE_mocap_spear_thrust` | 59 | 1.97 | spear f412-470 | 1.000 | -0.016 | 30.6 mm | yRlOfo369DI |
| `HE_mocap_death_front` | 67 | 2.23 | fall_front f0-66 | 0.980 | -0.008 | 22.4 mm | vMrrnGW6hco |
| `HE_mocap_death_back` | 57 | 1.90 | fall_back f0-56 | 1.000 | -0.006 | 32.5 mm | vMrrnGW6hco |
| `HE_mocap_death_side` | 69 | 2.30 | fall_side f10-78 | 1.000 | -0.005 | 43.9 mm | vMrrnGW6hco |
| `HE_mocap_hit_react` | 31 | 1.03 | **DERIVED** from fall_back | 1.000 | -0.003 | 32.5 mm | vMrrnGW6hco |

Segment frames were read off rendered silhouette strips, not guessed; the hand-speed beat frame for
each is recorded in `takes/knights/_clips.json`.

Verified by **appending into an empty file** (never in the file they were authored in): every clip
keys **all 41 bones, location and rotation, 0 unkeyed**; **0 frames of head-below-hips**; ground
penetration worst **-0.019 m** against a -0.04 gate.

#### Two gates were miscalibrated, and the shipped clips proved it

Running the same instrument over `HE_sword_attack`, `HE_twohand_attack`, `HE_death_front` etc:

* **Arm extension.** Every mocap clip peaks at 0.55-0.56 m against a 0.542 m "lock-out" limit — and
  so does `HE_sword_attack`, at **0.558 m, identical**. 0.5587 m is this rig's straight
  shoulder-to-hand length; a pure-FK Mixamo or mocap clip that straightens the arm hits it by
  construction. Not a defect.
* **Stance slide.** Shipped BP attacks measure **19.8-29.7 mm/frame** with the same low-and-slow
  detector. The mocap set measures 11.0-43.9. Eight of ten sit inside the shipped band;
  `HE_mocap_greatsword_cut` (43.3) and `HE_mocap_death_side` (43.9) are ~1.5x the worst shipped clip
  and are the two most likely to read as skating.

#### What would not track, and why

* **A man in plate armour defeats MediaPipe.** Running in harness came out at **0.845**. The
  axe-chop scored 0.964 but the render is a rag doll bent double — and the SOURCE take itself
  reaches **88 deg of trunk pitch**, so it is the solver, not the retarget. Both dropped.
  **The armoured march is therefore NOT delivered; the walk stays RECON's.** Getting one needs
  either footage of a man in harness shot side-on with a locked camera, or performing it ourselves.
* **No solo hit-react footage exists.** Every candidate has an opponent occluding the body, and the
  pipeline tracks one person. `HE_mocap_hit_react` is DERIVED — the strike and rock-back off the
  back fall, run out and eased home. Flagged as such in the review scene.
* **Melee bouts are unusable as capture** (buhurt, Battle of the Nations): ten armoured bodies
  interpenetrating. Kept as study reference only.
* **Wrists are guesswork on the far side.** Every take reports
  `JOINTS_NOT_RECONSTRUCTABLE: wrist_l, wrist_r`. Weapon direction will need hand-keying on top,
  which is exactly where his placements already live.
* **`MC_montante_profile` carries a `DEPTH_HEAVY` warning (46%)** even after re-cutting to a
  profile-only window. Its arcs are partly inferred.

#### Adoption is gated on his review

Nothing is wired to a unit. If the set passes, adoption is: append `HE_mocap_*` from
`takes/knights/knight_mocap_clips.blend`, add the sword variants to each sword unit's
`attack_variants` list (currently 5 Mixamo per sword unit, 3 for greatsword), and replace the RECON
rifle-carry deaths — **which is the roster's oldest open gap**. The per-unit grip deltas from
8/19 late-13 will have to be re-measured against these clips; they were solved against the Mixamo
beats and will not transfer unchanged.

---

## 2026-08-23 — SEAT RECONCILED, AND THE rig4 UV REGRESSION IS FIXED

### 1. The saddle now sits on the published SEAT marker

`production\seat_contract.json` landed. `build_tack.py` reads it, but **it does not
read the numbers in it** — the file publishes the offset in the BONE-PARENT FRAME and
that frame carries `horse_rig`'s object scale of 0.2546, so every raw figure is
3.9276x metres (the file says so itself, in `units_of_the_offset`). Instead the build
appends the **SEAT object** out of `bp_mounts_rig4.blend` and reads its world matrix,
which cannot carry a unit error because Blender resolved the frame.

SEAT measures world **(0.0599, −0.0038, 1.3679)** — z 1.368 against a topline of
1.2413 at the same station, so it is the rider's PELVIS, not the saddle surface. The
contract's own `saddle_gap_at_idle_f0_mm` is 115.7 mm averaged over the eight units,
so the seat surface goes that far directly below it.

| | before | after |
|---|---|---|
| horse saddle seat surface | (0.000, +0.020, 1.2620) | **(0.000, −0.0038, 1.2523)** |
| undead saddle seat surface | (0.000, −0.190, 1.4020) | **(0.000, −0.2138, 1.3923)** |
| distance to the marker in y/z | 25.8 mm | **0.00 mm** |

The slide is **dy −23.8 mm, dz −9.7 mm** — my ray-cast placement (the dip in the back)
and the rider-derived marker agreed to within 26 mm before either knew about the
other, which is the useful part of the result.

**x is deliberately not followed.** SEAT sits 59.9 mm off the centreline because the
riders are not centred on the horse — the contract says as much itself. A saddle
59.9 mm off a symmetric animal is a defect with two unequal stirrups, so the saddle
stays on the centreline and the 59.9 mm is reported instead.

Only the **saddle, its skirt and the blanket** move. The girth is buckled round the
barrel and the stirrups hang at the rider's measured foot height (z 0.434); dragging
those to a seat marker would trade one alignment for two misfits.

The undead has no SEAT of its own — no undead cavalry exists — so it takes the same
correction, because both saddles were placed by the same rule on each animal's own
back.

**Everything re-measured after the slide.** Saddle, both stirrups and bridle still
**0.000 mm** drift against their anchor bone on every clip. Blanket improved 26.0 →
19.4 mm. Rein terminals unchanged. Living-horse penetration **at rest improved from 2
of 190 to 0 of 190**.

New, and recorded rather than papered over: on **Run frame 10** a pommel rail is
buried 106.6 mm. The saddle is rigid on `Torso` while the withers it sits against are
skinned to `Shoulders`, which swings; the 9.7 mm the seat contract lowered it is
enough to put the rail inside at the extreme of the stride. Skinning the saddle to
`Shoulders` instead would be far worse (measured: 244 mm at the cantle on Charge). At
rest it is clean, and the pommel is under the rider's thigh.

### 2. `bp_mounts_rig4.blend`'s living horse: UVs and `mount_mat` restored

Applied by `tools/fix_rig4_uvs.py` (dry run by default, `-- --apply` to write).
Proof renders: `renders/rig4_uv_restore.png`.

**The count check said STOP, and it was right to.** rig4 had 375 polygons against the
8/18 mesh's 403 — 14 donor pentagons that stage 2 of the 8/18 pipeline triangulated
and the rebuild did not. Three things were measured before a loop was written:

* **connectivity identical** — 361 faces share a vertex-index set, the 14 pentagons
  are each exactly partitioned by three 8/18 triangles, 0 unmatched, and the subset
  search over-selects on 0 of the 14;
* **surface identical** — best-fit uniform similarity, scale 0.920076, residual
  **0.000000 m mean and max**. rig4's horse is the 8/18 horse at 92%;
* a UV is a per-loop attribute of the connectivity, not of vertex positions.

**And the transfer was still ambiguous, which only an assertion caught:**

```
pentagon [135, 138, 132, 311, 313]
  sub [138, 311, 313]   vertex 138 -> u 0.60646    atlas column 2  HEAD
  sub [313, 135, 138]   vertex 138 -> u 0.85646    atlas column 3  ACCENT
  sub [138, 132, 311]   vertex 138 -> u 0.10646    atlas column 0  BODY
```

**The 8/18 pipeline triangulates in stage 2 and unwraps in stage 3.** By the time the
seams were cut those three triangles were separate faces and went into three different
atlas islands. A single pentagon cannot be in three islands at once, so there is no
correct UV to give vertex 138 while it stays a pentagon.

The remedy was to adopt the source's own triangulation for those 14 faces first. That
is not a guess — this README's own contract is **"N-gons: 0 (14 donor n-gons
triangulated in stage 2)"**, so rig4 carrying 14 pentagons was a *second* live
regression from the same rebuild, and fixing it puts the mesh back on its spec.

| | before | after |
|---|---|---|
| UV layers | **none** | `UVMap`, 1496 loops, 470 unique UVs, u 0.006-0.994, v 0.878-0.997 — all inside row 0 |
| materials | `Material.003` (0.175,0.074,0.047), `Material.006` (0.020 x3), neither textured | **`mount_mat` -> `mount_atlas`**, one slot |
| polygons | 375 (74 tri / 287 quad / **14 pentagon**) | 403 (116 tri / 287 quad / **0 n-gon**) |
| triangles | 690 | **690** |
| vertices | 347 | **347**, positions bit-identical |

Asserted unchanged after reloading from disk: all 347 vertex positions, all 28 vertex
groups and every weight, all 28 bone rest matrices, all 11 actions with their frame
ranges, the SEAT world matrix, and the hoof dip per clip —
`Idle 0.031 · Walk 0.832 · WalkSlow 1.064 · Run 1.474 · Death 4.475 · Charge 1.486`,
identical to three decimals before and after.

**Recolour proven, which is the point of the whole thing.** Four renders, one per coat
row, each a pure V offset of 0.125 and nothing else: bay (v 0.878-0.997), black
(0.753-0.872), dapple (0.628-0.747), white (0.503-0.622). Before the fix the animal
rendered flat donor brown and rows 0-3 were unreachable.

**The guard is now in `rebuild_horse_rig4.py`**, immediately before it is allowed to
save: a UV layer must exist, more than one unique UV, every UV inside row 0, exactly
one material named `mount_mat`, that material must sample `mount_atlas`, and zero
n-gons. Those are the same gates `build_uv_mat.py` already carried — the rebuild
simply never ran them, and it shipped for three days.

*(`bp_mounts_rig4.blend1` on disk is dated 8/20 and predates both the SEAT node and
this fix. It is stale and misleading; left alone because it is not this job's file.)*

---

## 2026-08-24 — THE UNDEAD SKELETON WARRIOR IS ARMED (race program, unit 1)

His build-order ruling: *"make one of each race type first... and than well give each
one a weapon and start like that."* The skeleton lord's BODY was already built and
signed off on 8/18; what it never had was a weapon, a grip, an animation set or a
comparison against the human. All four landed today. **Nothing was reshaped** — the
approved silhouette is bit-identical (`vhash 9ac4ce3b`, `uvhash e930a874`,
fingerprint 263/262/958/34, all asserted end to end by the arming script).

**518 tris = 434 body + 84 rusted sword.** `gates-all` **PASS (33 units)**;
`2_undead_skeleton` went 22/22 -> **28/28 checks**.

`production/skeleton_warrior_check.png` — the warrior beside the human spearman at
one ortho scale on one ground line, REST front + REST side + IDLE 3/4, with the
96/64/44 px squint strip. **FOR HIS EYE.**

### The grip is HIS, transplanted, and the transplant was PROVEN not argued
`he_swordsman_sword` carries his own LOCKED placement (configs/6). It normally does
NOT transfer between different weapons because `matrix_basis` encodes where along the
shaft the hand sits. Two measurements say it does here:
* the skeleton's **41 rest-bone matrices are BIT-IDENTICAL to the human's, max delta
  0.000000** — so a pose-independent basis carries over exactly;
* `arming_sword` and `rusted_sword` are the **same weapon geometry** — 84 tris / 148
  verts each, pommel at local y −0.190, crossguard band y −0.09..+0.10, **origin at
  y = 0 inside the grip**.

**Surface-to-fist 9.02 mm**, by `BVHTree.find_nearest` from the RightHand bone's
MIDPOINT, against **13.76 mm** on his own arming sword measured the same way. Holds at
9.0 mm on every frame of every clip. **Nearest-vertex would have reported 11.17 mm** —
2.15 mm of pure PSX geometry artefact on a 148-vertex prop, which is exactly why his
floating-weapon ruling names the SURFACE.

### Clips apply with zero retarget — verified on the MESH, not the bones
`HE_sword_idle / _attack / _walk / HE_death_front`, sampled every 3rd frame in a
**clean-room append from disk into an empty file**:

| clip | edge stretch skel / human | gaze delta | fist | NaN |
|---|---|---|---|---|
| `HE_sword_idle` | 2.370× / 2.705× | +0.1° | 9.0 mm | 0 |
| `HE_sword_attack` | 2.055× / 2.239× | −0.2° | 9.0 mm | 0 |
| `HE_sword_walk` | 1.834× / 1.990× | −0.3° | 9.0 mm | 0 |
| `HE_death_front` | 2.721× / 2.635× | −0.3° | 9.0 mm | 0 |

The skeleton stretches LESS than the human on three of four — thinner limbs cannot
smear harder under identical bone transforms, and that is the point of comparing
against the figure he already accepted rather than against an absolute.

### Two instrument bugs this pass paid for, both caught by LOOKING
1. **A gaze probe that re-picks the "front-most head vertex" every frame measures
   WHICH VERTEX IS IN FRONT, not where the head points.** It reported the skeleton
   62° off the human on a rig whose rest matrices are bit-identical and whose REST
   gaze agreed to 0.23°. Pick the datum index once at rest; track that index.
2. **`animation_data.action = None` does NOT clear the pose** — RECIPE §3a silent
   no-op #2, and it bit the render script: the first sheet showed the skeleton in his
   sword idle in all three rows, *including the two labelled REST*. Write every
   channel back to identity explicitly and assert it took.
Also: **frame 1 of a 181-frame Mixamo idle is wherever the capture started.** The
first sheet caught him mid-lunge. The idle frame is now chosen by measurement — least
total bone travel over the middle 80% of the clip.

### New tools (all headless, re-runnable, dry-run by default where they write)
* `tools/blender/units/arm_undead_skeleton.py -- [--apply]` — arms the approved
  figure; asserts fingerprint/vhash/uvhash unchanged; refuses to save on a gate fail.
  **Not `build`** — `build` derives from the human donor and this figure must not be.
* `tools/blender/units/verify_undead_warrior.py` — clean-room: shipping state +
  texture budget, weapon-to-fist, limb proportion **measured live off the downloaded
  reference skeletons**, tone-match, and the clip suite.
* `tools/blender/units/verify_undead_clips.py` — the clip suite alone.
* `tools/blender/units/render_skeleton_warrior_check.py` — the comparison sheet.
* `assets/models/units/undead_army/README.md` — the race's clone contract + hashes.

### Limb proportion, ours against the real reference models (measured live, not quoted)
| limb | ours shaft/joint | LonesomeDucky PSX skeleton (CC-BY 4.0) |
|---|---|---|
| forearm | **0.508** | 0.559 |
| shin | **0.433** | 0.499 |
| femur | 0.403 | 0.312 |
| upper arm | 0.357 (contaminated by the deltoid cap) | 0.464 |
Reference band over 4 limbs **0.312 .. 0.559, mean 0.459**; the anatomical constant is
0.49 ± 0.08. Forearm and shin — the two that carry the bone read — are inside it.

### OPEN FOR HIS EYE — measured, and deliberately NOT fixed unilaterally
1. **Hands and feet read bright cream.** The `IVORY` atlas cell is **+75/255 on R**
   against the skull's own `FACE` cell; the other seven bone cells sit within 36.2.
   Cause: `build_undead_sheet.py`'s bone knee drives bone and cavity apart and `IVORY`
   is a flat pale swatch with no cavity in it. The fix is a per-cell gain — but the
   bone-contrast gate passes at **5.31:1 with 0.31 of margin** and `IVORY` is 2,414 of
   the sheet's brightest texels. **This sheet is approved and has been to his phone;
   re-toning it against a threshold I chose myself is the RECON face-atlas mistake.**
2. **The rusted sword is flat untextured rust-brown** — the armory's wave-1 state, not
   a defect in this unit. No crossguard/pommel value break survives to 44 px.
3. **In profile the ribcage reads as a herringbone** — `torso_side` samples the
   `RIBCAGE_FRONT` cell, so front ribs wrap onto the flank.
4. **The undead blend carries 4 MB of other figures' textures.** `he_spearman_*` +
   `PSXRig_spearman` are a **stale 8/18 copy of the human spearman**, referenced by
   nothing, dragging `human_units_sheet` (2.05 MB) into the undead file;
   `ud_units_sheet_legacy` (1.94 MB) is load-bearing for the CUT revenant under the
   fossil law. Removing the stale human copy drops ~2 MB and puts the blend back
   inside the "race blend embeds only its own crop" law — it changes what Godot
   imports from this .blend, so it wants his nod.

### One deviation from the brief, stated
The brief asked for a new race folder `assets/models/units/undead/`. **Not created.**
The established race blend is `assets/models/units/undead_army/undead_army_units.blend`
(the human's sibling is `human_empire/`), it is referenced by six tools, two configs
and a Godot `.import`, and a second live copy of `ud_skeleton_body` is precisely the
divergence the fingerprint law exists to prevent. The warrior was armed **in place**,
one source of truth. Item 4 above is the honest cost of that choice.

---

## 2026-08-24 — THE EQUIPMENT TIER LADDER IS BUILT (awaiting his eye)

Released by his 8/22 armour sign-off (*"all the other pieces of armor looks fine"*),
which lifted decree law 4. **`gates-all`: 33 configs, 0 failures, ROSTER GATE PASS.**
Lineup for review: **`production/human_tier_lineup.png`** (one row per tier, 29 human
configurations, each with its own 44 px squint strip).
44 px readability instrument: **`production/human_tier_read.png`**.

### What was built

**12 tier variants — REFIT, never rebuilt.** `build_tier_armour.py` only ever touches
objects named `he_<unit>_t<N>_*`; every base unit's own signed armour keeps its
unsuffixed names and was never opened. 62 pieces, **0 verts inside a body on every
one**, and all 17 human bodies asserted bit-identical (fingerprint + per-index vhash +
uvhash) through the pass.

| unit | bloc | born | caps | shipped | ADDED |
|---|---|---|---|---|---|
| village_levy | provincial | t1 | t2 | t1 | **t2** |
| provincial_spears | provincial | t1 | t3 | t2 | **t1, t3** |
| hooked_polearms | provincial | t2 | t3 | t2 | **t3** |
| provincial_swords | provincial | t2 | t3 | t3 | **t2** |
| town_shieldmen | provincial | t2 | t4 | t2 | **t3, t4** |
| longblades | provincial | t3 | t4 | t3 | **t4** |
| crossbowman | provincial | t1 | t2 | t2 | **t1** |
| musketeer | provincial | t2 | t3 | t3 | **t2** |
| archer | crown | t2 | t3 | t2 | **t3** |
| sword_shield | crown | t3 | t4 | t4 | **t3** |
| swordsman (Freebooters) | **paid** | — | — | t3 | none, by PART 4 rule |
| siege_crew | provincial | t1 | t1 | t1 | none |
| knight (Crown Lances) | crown | t4 | t4 | t4 | none (cavalry; carries his grips) |

**2 new units — fresh builds through the normal `build` path.**

* **`human_lord_warden`** (roster #4, crown, **t5 and t5 only** — decree section III:
  t5 is *NOT PURCHASABLE, Lord General only*). 903 tris. Full t5 harness + tabard +
  cloak + great helm, `set13_cw3` under **red/cream** livery.
* **`human_hired_captain`** (roster #15, paid sword, **t4 fixed**). 859 tris. Full t4
  plate, combed sallet (kettle donor: skirt + crown_raise + comb), `set11_cw4` under
  **black/orange** company colours.

Four-view renders of both were looked at, not just gated.

### Three conservative calls, flagged rather than buried

1. **The Hired Captain is t4, not t5.** PART 4 gives paid swords a fixed hire tier and
   the decree reserves t5 for the Lord Warden alone. A hired man in the crown's harness
   would break the one tier rule the decree marks absolute.
2. **`human_spearman_armoured` was NOT promoted to the Westervale Ninth (#1).** It is
   the with/without COMPARISON figure — its own config says so, and it carries no
   garment cell of its own. The crown polearm regiment has **no model yet**; turning the
   comparison figure into one would be inventing a unit. Same for the **Hedge-Wizard
   (#18)** and the two mounted entries, which are cavalry files this pass was told not
   to touch.
3. **t4 now carries the t3 bracers** (the knight's own precedent — the library has no
   t4 bracer). **`human_sword_shield` at t4 does not**, because it is a figure he signed
   off. It is therefore the one t4 man on the board without vambraces. One-line config
   fix, **his call**.

### Two defects the numbers did not see and the renders did

* **The library's `t5_tabard` and `t5_cloak` ship on flat grey `arm_cloth`.** The Lord
  Warden rendered as one grey slab from collar to knee, hiding the livery he was
  composed with — the exact inverse of decree law 7. Fixed by
  `livery_armour_cloth.py`, which assigns `arm_livery_<colour>` from the same
  `LIVERY_COLOURS` table the sheet composer uses.
* **`village_levy` t1 -> t2 is the weakest step on the ladder**: 4.1 % outline change and
  mean |dL| 6.9, brown livery under a brown leather jerkin. Every other step reads.
  **Open for him**: move the levy off `brown`, or accept that the poorest regiment's
  first upgrade is meant to be humble.

### Observed, not fixed

The Lord Warden's t5 tabard clips the t5 pauldron at the shoulder (both `oversized`; the
fit gate is armour-vs-BODY only and neither piece has a vertex inside the man). Invisible
at 44 px. Recorded rather than papered over.

### New tools

`tier_ladder.py` (the table, with its sources) · `gen_tier_configs.py` ·
`build_tier_armour.py` · `livery_armour_cloth.py` · `measure_tier_read.py` ·
`sheet_keep_rects.py`. `build_unit.py -- build` now **refuses** any config carrying
`variant_of`.

---

## 2026-08-24 · RACE WAVE 1 — THE TEGNAR IS BUILT, ARMED, GATED AND MOUNTED

Full record: `assets/models/units/tegnar/README.md`. Scripts:
`tools/blender/units/tegnar/`. **`ROSTER GATE: PASS (40 units)`.**

### Delivered
* `tg_umen_rider` (t2 Umen Rider) — **649 tris**, stature **2.4383 m** (8 ft 0 in
  from `armature_scale` 1.3547 alone), fingerprint 263/262/958/34 held, body
  `vhash e1409081` **bit-identical to the human spearman's**, 41 rest bones
  bit-identical (max delta 0.000000000). No rest surgery, so grip rung 1 and the
  armour region system both survive. `verify` **23/23 PASS**.
* `tg_units_sheet.png` 256×256 / **68 530 B**; `tg_units_atlas.json`.
* `tg_umen_rider_sabre` — a Tegnar war sabre re-cut from `human/greatsword.glb`,
  2.0751 m. **RACE MASTER GRIP** at
  `production/tegnar_grips/tegnar_war_sabre_grip.json`: surface-to-fist
  **17.62 mm** = **13.01 mm scale-normalised** against Caleb's 13.76 mm.
* `tegnar_heavy_horse.blend` — ×1.30 (rig scale 0.330989) + destrier
  reproportion, **mesh vertices only, nothing baked**. Barrel depth ×1.121
  relative, chest round ×1.404 absolute, hoof sink within **7.35 mm** of donor
  parity on all six gaits, SEAT contract measured, rider seated with 0.000 mm
  error.
* Three new `run_gates` rows — **gaze, torso-pitch, foot-slide/stride** — with
  every threshold calibrated off `tegnar/calibrate_new_gates.py` run over the
  whole roster FIRST. Additive: no existing row was renamed, reordered or
  re-thresholded.
* Renders: `production/tegnar_check.png`, `production/tegnar_horse_check.png`.

### THE FEASIBILITY AUDIT IS WRONG IN THREE PLACES, AND TWO OF THEM CHANGE THE PLAN
Measured, not argued — see `blender_notes.md` 2026-08-24 for the numbers.

1. **§2.3 "all 35 human armour pieces fit a Tegnar verbatim, for zero work" is
   FALSE.** `place_armour` writes a pure-translation world matrix, so the rig
   scale cancels: a 0.618 m piece lands at object world scale (1,1,1) on a
   2.4384 m body. **Any future oversized race needs its scale put into the world
   matrix explicitly, or its own cut pieces.** This affects the whole race-armour
   costing.
2. **§5 "a bone-parented weapon is already scaled by `arm.matrix_world`" is
   FALSE**, same mechanism. Oversized race weapons must be built at true size.
3. **§2.5's knee collision is right arithmetic on a wrong premise, twice.**
   "Barrel depth" is dorsoventral, not lateral; and the knee does not sit at the
   barrel's widest ring. The knee gate now exists and is swept: it first fires at
   **lateral ×1.30**, so the real headroom is **about ×1.20 relative**, not the
   "+7 %" the audit stated.

### OPEN — needs Caleb, or belongs to the game side
* **ENGINE: the RTS move speed for a Tegnar regiment must be raised by ×1.3547.**
  Measured: `HE_sword_walk` stride human 864.2 mm → tegnar 1170.8 mm, and
  1170.8 / 1.3547 = 864.2, matching to four significant figures. Correct
  behaviour; the `.tres` number is now derivable rather than guessed. Nothing in
  Blender can set it.
* **The 64×128 sprite cell still cannot hold a 2.44 m figure** at the human's
  px/metre (feasibility §2.4). D1 is deferred and nobody owns it; it is urgent
  now that Tegnar geometry exists.
* **Research 4.4's mount table is over-determined**: withers 2.08 m + depth ×1.15
  + leg ×0.90 cannot all hold, and it assumes a 1.60 m donor where no
  vertex-group measure on the shipped mesh exceeds **1.4364 m**. Built to ×1.30
  (the factor the decree and the audit both name); shoulder top lands at
  **1.8640 m**. His call whether to re-pin the target.
* **Not built: the t3 five-part lamellar barding** (chest, flank ×2, croup,
  forehead plate) — a t3 item, and this wave built t2.
* **Tegnar t1 (Outrider) and t3 (Standard-Sworn) are configs, not figures.** t3
  needs the horse-tail standard, which is the race's only accent (bone-white) and
  the only piece of new geometry the ladder still wants.
* **His eye on all of it.** Objective errors are fixed and measured; the look is
  his verdict.

### Reusable finds
* The **SWAMP DRAKE BELLY PLATES** cell (`all skin sheets.png`, x 1095–1144,
  y 656–741) is painted lamellar — overlapping horizontal plates with dark lacing
  lines, 16.5 px row pitch. Nothing on the roster samples it. It will serve any
  future banded or scaled armour without new art.
* **DIRE WOLF FUR** (grey / black / brown) and **MUZZLE STRIPS** in the same
  strip are the only painted fur in the project.
