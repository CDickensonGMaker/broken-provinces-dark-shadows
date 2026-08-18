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
