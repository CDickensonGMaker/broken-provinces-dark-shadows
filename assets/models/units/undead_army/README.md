# Undead army — race blend

`undead_army_units.blend`. Configs: `tools/blender/units/configs/` numbers
**2** (skeleton warrior), **3** (the CUT revenant, fossil), **34–38** (the depth
slice added 2026-08-24).

## What ships

| object | tris | notes |
|---|---|---|
| `ud_skeleton_body` | 434 | THE SKELETON WARRIOR. Approved by Caleb 2026-08-18 — "skeleton lord guy looks good". Silhouette, proportions and head are **FROZEN**. |
| `ud_skeleton_sword` | 84 | armory `undead/rusted_sword.glb`, 0.958 m, bone-parented to `mixamorig:RightHand`. Added 2026-08-24. |
| `PSXRig_skeleton` | — | 41 bones, `mixamorig:*` colon naming, identity pose. |

**Whole man: 518 tris**, against the human spearman blueprint's 608.

## THE DEPTH SLICE — five more figures, 2026-08-24, AWAITING HIS EYE

Built by `tools/blender/units/arm_undead_depth.py -- --apply`. **Zero new
geometry**: every plate is one of the **34 undead pieces that already existed in
`D:\Projects\Asset COllector\armor` and had never been attached to anybody**, and
both new bodies are duplicates of figures already in this file. Armour language:
`production/war_room/analysis/race_armor_research.md` §1.

| config | figure | body | tris | armour | weapon | gates |
|---|---|---|---|---|---|---|
| 34 | **t1 Risen** | `ud_skeleton_body` (shared) | **551** | 2 pieces / 33 tris — grave wrap + cord belt, bare skull | shares `ud_skeleton_sword` | 38/38 |
| 35 | **t2 Barrow-Sworn** | `ud_skeleton_body` (shared) | **691** | 7 pieces / 173 tris — rust-shell cuirass, gorget, open helm, tasset, rerebraces, belt | shares `ud_skeleton_sword` | 63/63 |
| 36 | **Barrow Warden** | `ud_barrowward_body` (new) | **832** | 9 pieces / 214 tris — bone plaques, femur pauldron shelf, skull poleyns, plaque skirt, verdigris gorget | `ud_barrowward_sword` 84 + `ud_barrowward_shield` 100 | 79/79 |
| 37 | **Vespera t1 Risen** | `ud_vespera_body` (new) | **467** | 2 pieces / 33 tris, pale linen | none — empty-handed by design | 32/32 |
| 38 | **Vespera t2 Shrouded** | `ud_vespera_body` (shared) | **482** | 3 pieces / 48 tris — wrap, cloak, belt, all pale linen | none | 37/37 |

Whole register **434 → 832**, inside the human roster's own 434 → 903.

## THE REGIMENT VARIANTS — 8 more looks + the arrows, 2026-08-24

Caleb: undead tiers are *"more rag tag rusty armor and maybe some arrows sticking
out of them"* · *"make variants of each type of unit ... so its not visually too
boring"*. Built by
`tools/blender/units/build_undead_variants.py -- --apply`; the table is
`tools/blender/units/undead_ladder.py`; configs **39–46**.

**Zero new bodies, zero new rigs, zero new weapons, and that is a LAW, not
thrift.** `grip_law.require_variant_inheritance` refuses a variant that owns a
weapon object or a grip block; one weapon datablock can only be bone-parented to
one armature; so a variant may not have its own rig, therefore not its own body,
therefore not its own UVs. **That is why there is no face-cell rotation here** —
and measured on top of it, `ud_units_sheet` carries exactly ONE face cell
(`FACE`, 25×37 px at 68,156) which all 30 skull polys sample. There are no "rows
0–2" on this atlas; that is the human face-grid convention.

| config | variant | pieces | rust L | arrows | tris | gates |
|---|---|---|---|---|---|---|
| 34 | **t1a Risen** (shipped) | wrap + cord belt | — | 0 | 551 | 38/38 |
| 39 | **t1b Stripped** | loose wrap ×1.14, 1 bracer_r, 1 pauldron_l | 73 | 0 | 587 | 48/48 |
| 40 | **t1c Corded** | wrap ×1.20, belt, strap harness | 70 | 1 | 590 | 48/48 |
| 35 | **t2a Barrow-Sworn** (shipped) | 7 pieces, helm, gorget, tasset | 65 | 0 | 682 | 63/63 |
| 41 | **t2b Unhelmed** | NO HELM, 1 rerebrace_l, pauldron_l | 70 | 1 | 689 | 63/63 |
| 42 | **t2c Gutted** | helm (shared), NO tasset/gorget, 1 rerebrace_r | 60 | 2 | 690 | 53/53 |
| 36 | **t3a Barrow Warden** (shipped) | 9 bone pieces + crest helm | 65 | 0 | 914 | 79/79 |
| 43 | **t3b Bare-Skulled** | NO CREST, 1 poleyn, 1 rust rerebrace | 60 | 2 | 860 | 84/84 |
| 44 | **t3c One-Shouldered** | ONE pauldron, rib overlay, cloak, crest | 56 | 3 | 977 | 94/94 |
| 37 | **v1a Vespera Risen** (shipped) | linen wrap + cord | — | 0 | 467 | 32/32 |
| 45 | **v1b Unbound** | wrap ×1.12 only, linen L132 | — | 0 | 451 | 32/32 |
| 38 | **v2a Shrouded** (shipped) | wrap, cord, cloak | — | 0 | 482 | 37/37 |
| 46 | **v2b Bound** | wrap ×1.08, cloak ×1.12, winding bands | — | 0 | 487 | 42/42 |

Variant **a** of every rung is the shipped figure and was **not re-toned or
re-fitted**, so Caleb's existing review of it still stands.

### The rust register — "rust tones deepening down-ladder"

Research §1.3 permits **one** dark step, sRGB **L 55–75**, and forbids a second.
So the ladder is a walk down that single band and never out of it. Values live
in `tone_armour_materials.TARGET_L`, hue is `arm_rust_shell`'s ochre throughout
(only V moves, so a re-tone converges):

| rung | a | b | c | rung mean |
|---|---|---|---|---|
| t1 | — (no metal) | 73 `arm_rust_pale` | 70 `arm_rust_worn` | **71.5** |
| t2 | 65 `arm_rust_shell` | 70 `arm_rust_worn` | 60 `arm_rust_dark` | **65.0** |
| t3 | 65 `arm_rust_shell` | 60 `arm_rust_dark` | 56 `arm_rust_deep` | **60.3** |

Bone stays the brightest read: every rust value is below `arm_bone_grey` (104)
and far below `arm_bone` (134). Asserted by `verify_undead_variants.py`.

### The arrow — ONE mesh, 18 tris, instanced nine times

`ud_arrow_mesh`, **17 verts / 11 polys / 18 tris / 0 n-gons / 0 loose verts**,
duplicate-edited off **`he_spearman_spear`** (the donor's own hash and
fingerprint are asserted unchanged): the spear's 4-sided BLADE becomes the bodkin
point and the tapering shaft, two of its ten shaft quads — *measured* to share no
vertex — become the crossed flights, everything else is deleted, and vertices are
moved. No primitive is created (2026-08-04 no-procedural-geometry ruling).

Dimensions are the Mary Rose / Westminster war arrow: 9 mm shaft (Westminster
measures 10.7 mm under the socket, 7.6 at the nock), 117 × 36 mm flights (Mary
Rose goose fletching runs 185 mm long), 450 mm object of which 8–90 mm is buried.
Materials `arm_rust_dark` (L 60, inside the one permitted dark step) and
`arm_fletch` (L 100, `arm_rag`'s exact value, its own datablock only so it can be
**double-sided** — two crossed single-sided quads lose both flights over a
quarter of the eight sprite facings). **The arrows add no colour to the palette.**

| arrow | in | bone | tip inside | proud | skull clearance |
|---|---|---|---|---|---|
| `ud_skel_t1c_arrow_1` | body, left ribs | Spine2 | 63.3 mm | 380 mm | 224.9 mm |
| `ud_skel_t2b_arrow_1` | cuirass | Spine1 | 79.7 mm | 360 mm | 328.7 mm |
| `ud_skel_t2c_arrow_1` | body, left thigh | LeftUpLeg | 73.7 mm | 374 mm | 692.1 mm |
| `ud_skel_t2c_arrow_2` | body, upper back | Spine1 | 84.8 mm | 360 mm | 313.3 mm |
| `ud_bward_b_arrow_1` | shield face | LeftForeArm | 4.3 mm | 442 mm | 501.4 mm |
| `ud_bward_b_arrow_2` | left femur pauldron | LeftArm | 5.0 mm | 442 mm | 211.0 mm |
| `ud_bward_c_arrow_1` | shield face | LeftForeArm | 4.5 mm | 442 mm | 421.3 mm |
| `ud_bward_c_arrow_2` | chest rib plate | Spine1 | 41.7 mm | 360 mm | 362.9 mm |
| `ud_bward_c_arrow_3` | body, right thigh | RightUpLeg | 50.4 mm | 398 mm | 762.8 mm |

**Which bone an arrow takes is a rule with two clauses, and both were paid for:**

* an arrow in a **PLATE** takes THAT PLATE's bone, so the two are rigid to each
  other. `ud_bward_c_arrow_1`'s nearest bone is `LeftArm`; the shield it stands
  in hangs off `LeftForeArm`; following "nearest" would have shorn it.
* an arrow in the **BODY** takes the bone the SKIN THERE FOLLOWS — argmax vertex
  weight on the nearest face, not the nearest bone — and the buried run is
  clamped to that bone's weight region, because 90 mm in from an outer shoulder
  is halfway across a chest that `Spine2` governs.

**THE SHOULDER IS NOT A VIABLE SITE for a rigid decoration on this rig**, proven
three ways (nearest bone: 4.1 mm out at the top of `HE_sword_attack`; dominant
bone: 44.4 mm out; region-clamped: 35.7 mm out). The arm raises overhead and the
skin there is a 44/56 blend of two bones. That arrow moved to the left thigh.

### What reads at 44 px, and what does not

`render_undead_tier_lineup.py` writes `production/undead_tier_lineup.png` and
measures each step over **four facings** (azim 40/130/220/310) rather than the
single three-quarter `measure_tier_read.py` uses — this ladder's register is
asymmetry and the units ship into an 8-direction atlas.

| step | silhouette (mean / best facing) | mean \|dL\| |
|---|---|---|
| TIER t1a → t2a | 18.3 % / 20.8 % | 14.68 |
| TIER t2a → t3a | 44.1 % / 48.4 % | 31.83 |
| TIER v1a → v2a | 13.0 % / 14.1 % | 10.21 |
| VAR t1a → t1b | 3.7 % / 4.6 % | 3.87 |
| VAR t1a → t1c | 3.1 % / 4.5 % | 2.53 |
| VAR t2a → t2b | 15.2 % / 18.2 % | 9.44 |
| VAR t2a → t2c | 3.8 % / 7.0 % | 4.75 |
| VAR t3a → t3b | 25.3 % / 27.5 % | 18.73 |
| VAR t3a → t3c | 12.7 % / 13.6 % | 10.04 |
| VAR v1a → v1b | 1.9 % / 3.8 % | 3.49 |
| VAR v2a → v2b | 3.8 % / 4.3 % | 4.77 |

**The finding worth keeping: at 44 px only things that break the PROFILE move the
silhouette.** The crest alone is 25 %; dropping the Barrow Warden's right femur
pauldron — a proud 36-tri plate, and Caleb's own named example — moved **1.9 %**,
because at that size a pauldron is almost entirely interior to the arm's outline.
Three design numbers were re-cut on that measurement: t1b gained a pauldron and a
looser rag, t1c a looser rag, t3c a grave-cloth cloak, v1b/v2b an oversized wrap
and cloak. **And the arrows are worth ~2 px each at 44 px** — they are a
mid-distance and close-range flavour, exactly as Caleb framed them, and they are
not a tier lever.

### The two new bodies are duplicates, and each duplicate is asserted

| object | vhash | uvhash | what it is |
|---|---|---|---|
| `ud_barrowward_body` | **`642da34d`** | **`e930a874`** | the CUT revenant's MASS with the SKELETON's approved wrap, copied loop-for-loop |
| `ud_vespera_body` | **`9ac4ce3b`** | **`e930a874`** | the signed skeleton, bit for bit |

`ud_revenant_body` and `PSXRig_revenant` are **not touched, not renamed, not
deleted**, and `3_undead_revenant.json` still ships and still gates the cut figure
(22/22). The barrow warden is a duplicate, so Caleb's half-rotted mass survives
while the figure he cut stays cut. Its UV layer is the skeleton's, which is what
keeps it on the compact 256×256 atlas and **off the 1.94 MB legacy sheet the cut
revenant still addresses**.

### The §1 palette, in this blend only (the library is read-only)

| material | sRGB L | why that number |
|---|---|---|
| `arm_bone` | **134** | plaque armour. At 150 it out-shone every bone cell on the atlas (skull cap 122.4, leg 135.4) and the ARMOUR became "the brightest thing on the field" instead of the bone |
| `arm_bone_grey` | **104** | the duller grave-goods, a step under the skull's own `FACE` cell at 106.8 |
| `arm_rust_shell` | **65**, hue sRGB (128, 78, 46) | §1's ONE dark step, inside its stated 55–75 band. **Ochre, not black** — the library ships these pieces on `arm_blacked_iron` and blue-black harness is the Vampire-Counts register §1.4 bans by name |
| `arm_rag` | **100** | Viktor's grave-cloth |
| `arm_linen_pale` | **140** | Vespera's linen, inside her stated 130–150 |
| `arm_verdigris` | **119.2**, hue sRGB (92, 128, 112) | the race's ONLY chroma, on FITTINGS never garments — it appears on exactly one piece per armoured figure, the gorget |

Values live in `tone_armour_materials.TARGET_L` and are ABSOLUTE, so the pass is
idempotent; hues are set once by `arm_undead_depth.py` and that tool only ever
moves V.

### Three placement levers, and which geometry each is legal on

The library cut every undead plate against the **skeleton** body. The barrow
warden wears them on the **revenant's**, which differs by 32 verts and up to
25.1 mm *in the limbs and hips* — so four plates poked and `run_gates` caught all
four. Each was corrected with the lever its geometry admits:

| lever | legal where | why |
|---|---|---|
| `oversize` (XY scale about the attach bone head) | torso/hips only — `Spine`, `Spine1`, `Hips` heads sit on the body's central axis | a true radial widening. Z pinned at 1.0: a **uniform** 1.09 on the cuirass put 5 verts in the belly, because scaling about a point above the hem drags the hem down as well as out |
| `push_mm` (translate along the body's mean outward normal under the plate) | limbs | "off the thigh" is a direction no scale about a hip joint 400 mm away can express |
| `drop_mm` (hang the plate lower) | belt-hung skirts | the last resort and the physically true one. The two remaining verts sat within 12 mm of the `Hips` bone AXIS, where a scale has no leverage and a wrapping plate's mean normal points at its own back |

Solve them with `arm_undead_depth.py -- --solve`, which PRINTS and does not save;
the numbers are pasted into the configs so a run is deterministic and a future
library rebuild **fails the gate** instead of being silently absorbed.

### Grips

| weapon | rung | source | surface-to-bone-midpoint |
|---|---|---|---|
| `ud_skeleton_sword` | 1, verbatim | `he_swordsman_sword` (his hand) | **9.02 mm** |
| `ud_barrowward_sword` | 1, verbatim | `he_swordsman_sword` (his hand) | **9.02 mm** — identical, as it must be |
| `ud_barrowward_shield` | 1 basis + translation-only snap | `he_town_shieldmen_shield` (his hand) | 6.17 → **16.83 mm** against his own 16.66 |

**`race_build_feasibility.md` §5 is wrong about the shields and it matters.** It
states "all three race shields are the SAME mesh as the human's, so one shield
placement from Caleb solves undead, horde and shared." Measured off the GLBs:
`rotted_shield` / `crude_round_shield` / shared `round_shield` are one mesh
(100 tris, 179 verts, 0.804 × 0.115 × 0.804) — but **no human unit holds it.**
Both shipped human shields are the HEATER, 158 tris / 398 verts / 0.5418 × 0.1126
× 0.6927. There is no rung-1 donor for a round shield. What *is* transferable was
measured: both shields put their origin at the disc centre in X/Z, i.e. on the
boss, so his `LeftForeArm` basis addresses the same point on both. The basis is
taken verbatim and the only correction is a translation-only slide along the
shield's **shortest** local axis — the boss normal, measured not assumed, because
sliding a shield along its LONG axis drags it across the arm instead of onto it.
**Flagged for his hand: if he places a round shield once, this becomes rung 1
outright.**

Deliberately **bare-skulled**: a helm hides the palest identifying element on the
figure. Rusted nasal helms go to the undead LINE tier instead.

## Fingerprints — record these, drift is a bug

| quantity | value |
|---|---|
| fingerprint (verts / polys / loops / vgroups) | **263 / 262 / 958 / 34** — invariant on every race |
| `vhash` (vertex positions) | **`9ac4ce3b`** |
| `uvhash` (UV loops) | **`e930a874`** |
| raw X span (T-pose arm) | 1.6111 |
| stature | 1.7988 m |

A count that drifts is a bug; a position that moves is the design. 205 of the 263
verts carry approved limb work — **never rebuild this figure from the human donor.**

## Textures

`ud_units_sheet` — **256×256, 96,013 B (0.092 MB)**, inside the 1 MB budget law.
Compact atlas of only the cells the body samples, built by
`tools/blender/units/build_undead_sheet.py` from `all skin sheets.png` §3 row 5.
Mapping in `assets/textures/units/ud_units_atlas.json` — the sheet and the mapping
are generated from one source so they cannot drift apart.

`weapon_atlas` — 256×256, 26,158 B, comes in with the armory GLB.

**The blend also carries images belonging to other figures in it** —
`ud_units_sheet_legacy` **1.94 MB** (the CUT revenant's, and over the budget law) and
`human_units_sheet` **0.29 MB** (a stale copy of the human spearman's). Neither is the
warrior's; see OPEN ITEMS and the side-effect note at the end.

## The weapon — Caleb's grip, transplanted, not solved

`matrix_basis` loc `(0.00033, -0.04608, -0.01952)`, quat
`(0.78616, -0.25377, 0.02749, -0.56285)` — his own LOCKED placement of
`he_swordsman_sword` (configs/6).

Two measured grounds make the transplant legitimate:
* the skeleton's **41 rest-bone matrices are BIT-IDENTICAL** to the human's, max
  delta 0.000000, so a pose-independent basis carries over exactly;
* `arming_sword` and `rusted_sword` are the **same weapon geometry** — both 84 tris
  / 148 verts, pommel at local y −0.190, crossguard band y −0.09..+0.10, **origin at
  y = 0 in the grip** — so the basis addresses the same point on the shaft.

**Surface-to-fist 9.02 mm**, measured by `BVHTree.find_nearest` from the RightHand
bone's MIDPOINT, against 13.76 mm on Caleb's own arming sword. Holds at 9.0 mm on
every frame of every clip tested. Nearest-vertex would have reported 11.17 mm —
2.15 mm of pure PSX geometry artefact, which is why his floating-weapon ruling
names the surface and not a vertex.

## Animation

The **sword idiom, unmodified from the human set**. Clip datablocks live in
`human_empire_units.blend`; an action binds by bone name and this rig's 41 names
and rest matrices are bit-identical to the human's, so there is **no retarget and
no bake**. Verified on the evaluated MESH, not the bones:

| clip | edge stretch (skel / human) | gaze delta vs human | sword at fist |
|---|---|---|---|
| `HE_sword_idle` | 2.370× / 2.705× | +0.1° | 9.0 mm |
| `HE_sword_attack` | 2.055× / 2.239× | −0.2° | 9.0 mm |
| `HE_sword_walk` | 1.834× / 1.990× | −0.3° | 9.0 mm |
| `HE_death_front` | 2.721× / 2.635× | −0.3° | 9.0 mm |

0 NaN frames. The shamble/gait layer the 8/18 decree calls for is a **later
animation pass** — undead posture is rest-pose-virgin (standing law), so a shamble
is additive animation, never a rest-pose edit.

## Tools

```
python tools/blender/units/undead_ladder.py [--write]          # the variant table
blender -b --factory-startup --python tools/blender/units/build_undead_variants.py -- [--solve|--apply]
blender -b --factory-startup --python tools/blender/units/verify_undead_variants.py
blender -b --factory-startup --python tools/blender/units/render_undead_tier_lineup.py
blender -b --factory-startup --python tools/blender/units/render_undead_arrow_check.py
blender -b --factory-startup --python tools/blender/units/arm_undead_skeleton.py -- --apply
blender -b --factory-startup --python tools/blender/units/arm_undead_depth.py -- [--solve|--apply]
blender -b --factory-startup --python tools/blender/units/verify_undead_warrior.py
blender -b --factory-startup --python tools/blender/units/render_skeleton_warrior_check.py
blender -b --factory-startup --python tools/blender/units/render_undead_army_check.py
blender -b --factory-startup --python tools/blender/units/build_unit.py -- verify 2_undead_skeleton
```

**RUN ORDER MATTERS, and it is not alphabetical.**
`arm_undead_depth.py` → `redesign_race_helms.py` → `build_undead_variants.py`.
The depth pass re-imports `ud_skel_t2_open_helm` as a plain library piece and
would wipe the rebuilt spangenhelm; the variant pass then RECORDS both rebuilt
helms' mesh hash and basis before it runs and asserts them bit-identical after,
because variants `t2c` and `t3c` borrow them BY NAME and "borrow" must never
quietly become "re-import".

`arm_undead_depth.py` builds all five depth figures in one pass and is the only
thing that should write them. **Do not run `build_unit.py -- retexture
2_undead_skeleton` again**: its `park_legacy` block looks the sheet up by the name
`ud_units_sheet`, which is now the 256×256 compact atlas, so a second run would
rename the COMPACT sheet to `_legacy` and then assert it is 1228×819. That
retexture is a one-shot and the file has already had it.

`arm_undead_skeleton.py` is dry-run by default and asserts the body's fingerprint,
`vhash` and `uvhash` are bit-identical end to end — if arming a man moved a vertex,
that is a bug.

## OPEN ITEMS — for Caleb's eye, measured, deliberately not fixed unilaterally

1. **Hands and feet read bright cream.** The `IVORY` atlas cell measures
   **+75/255 on R** against the skull's own `FACE` cell; the other seven bone cells
   sit within 36.2. Cause is `build_undead_sheet.py`'s bone knee, which drives bone
   and cavity apart — and `IVORY` is a flat pale swatch with no cavity in it, so all
   of it lifts. The fix is a per-cell gain, but the bone-contrast gate passes at
   **5.31:1 with only 0.31 of margin** and `IVORY` is 2,414 of the sheet's brightest
   texels, so dimming it could push contrast under. **This sheet is approved and has
   been to his phone; his eye outranks the check.**
2. **The rusted sword is flat-shaded untextured rust-brown.** That is the armory's
   wave-1 state (zero embedded images, by design), not a defect in this unit. No
   crossguard or pommel value break survives to 44 px.
3. **From the side the ribcage reads as a herringbone.** The `torso_side` island
   samples the `RIBCAGE_FRONT` cell, so front ribs wrap onto the flank. Invisible
   head-on, visible in profile.
4. **The blend still carries other figures.** `he_spearman_*` + `PSXRig_spearman` are
   a **stale 8/18 copy of the human spearman** left behind by the derive — the human
   roster has moved on many passes since and nothing references this copy. It brings
   `human_units_sheet` with it (now 0.29 MB, see the side-effect note). The one image
   still over the 1 MB budget law is **`ud_units_sheet_legacy`, 1.94 MB**, which is
   load-bearing for the CUT revenant under the fossil law — it is the only thing
   keeping this blend outside "race blend embeds only its own crop, <= 1 MB".
   Both removals change what Godot imports from this .blend, so they want his nod.

## OPEN ITEMS FROM THE DEPTH SLICE (2026-08-24) — measured, his call

5. **The Barrow Warden is built on the body he CUT.** His reason on 8/18 was that
   it "read as the same unit as the skeleton at battlefield distance" and he
   solved it by deleting one rather than differentiating it. This figure is the
   differentiation: a 214-tri bone-plaque harness, two library-oversized femur
   pauldrons giving the horizontal shoulder shelf §1.3 calls one of "the two most
   legible additions available at this size", and an 804 mm round shield.
   Measured separation from the bare skeleton: flat mean L 121.0 → 109.5, chest
   depth 220 → 231 mm, 999 px of plate-to-bone gap over 49 rows. **If he still
   reads them as one unit, the harness is what to change, not the body** — and if
   he wants the cut to stand, delete the five `ud_barrowward_*` objects and
   config 36; nothing else in the file depends on them.
6. **§1's CREST has no geometry and this build did not invent any.** §1.3's t3
   asks for a "crested band helm"; the only crest-like piece in the library is
   `undead_t5_spiked_crown` (74 tris, radial spikes, 445 mm across), and a spiked
   crown on a 24-man line regiment is both the wrong rank and the exact
   "scythe-and-crown wight-king" §1.4 fences off. Wave 0 is zero-new-geometry by
   decree, so the barrow warden's outline is carried by the pauldron shelf alone.
   **A crest is a modelling job for a later wave.**
7. **Vespera's t1 → t2 step is nearly invisible from the FRONT at 44 px.** Her
   only outline change is `t5_tattered_cloak`, which hangs down the back:
   front-view width and chest depth are identical between her rungs, and the
   step only shows in the side silhouette (135 → 158 px of area at 44 px, +17 %).
   In an 8-direction sprite atlas five of the eight facings see it; the head-on
   facing does not. Within her t2 cap there is no pale front-facing cloth piece
   in the library to fix it with.
8. **The round shield is the darkest mass on the board.** It arrives on the
   armory's `wpn_atlas` (its wave-1 state, same as the rusted sword's flat
   rust-brown) and it is a large dark disc on a race whose identity is "a pale
   figure on a dark board". The bone gate still passes (barrow warden flat mean
   L 109.5, floor 100), so it is a look question, not a defect.
9. **`skelwar_regiment.tres` and `barrowward_regiment.tres` both carry
   `faction_color = Color(0.3, 0.1, 0.4)` — PURPLE**, which §1.4 bans from this
   race outright ("purple is banned from this race's palette, because it is the
   single fastest tell"). That is an engine-side data field, not model work, and
   it was left alone; naming it here so it is not rediscovered.

## One unintended side effect, recorded rather than papered over (2026-08-24)

Saving this blend to add the sword dropped it from **4,442,224 to 2,631,304 bytes**.
Cause, traced: `assets/textures/units/human_units_sheet.png` was rewritten on disk at
**00:21:58** by another process (a concurrent human-roster pass — a Blender window,
PID 4380, has been open since 8/22), and this file was saved at **00:22:16**, so its
packed copy of that image refreshed from the new file: **2,147,037 -> 306,487 bytes**.

**The skeleton warrior is untouched by it.** `ud_units_sheet` is byte-identical at
96,013 B, `ud_bone_mat` still samples it, and the body's fingerprint, `vhash` and
`uvhash` were asserted unchanged end to end. The only figure affected is the stale
8/18 copy of the human spearman that lives here (OPEN ITEM 4), which now carries the
CURRENT human sheet rather than a five-day-old one — less stale and 1.8 MB lighter,
but it was not the intent of this pass, so it is written down.
