# RACE BUILD — FEASIBILITY AND COST

**Technical Director + Devil's Advocate, written independently. 2026-08-24.**
Rerun of the analysis that died on an API failure at the start.

Every number below was measured off the files today — GLB accessors parsed directly, PNG headers
read, manifests summed, configs globbed — or quoted from a README that states it was measured.
Where a source doc and a file disagree, the file wins and the disagreement is named.

**Independence disclosure.** `analysis/race_armor_research.md` was NOT read. One grep for `tegnar`
across `production/**/*.md` returned ~20 lines from it before I could exclude it; those lines named
a ×1.30 mount factor and a 2.08 m withers. I have derived my own mount factor below from the
measured horse and the measured rider and state where it lands. Nothing else from that file
entered this analysis.

---

## 0. THE HEADLINE, BEFORE THE DETAIL

**Caleb ordered "all race variants built with unique per-race armor." For four of the five races
that armour already exists and has never been put on anybody.**

`D:\Projects\Asset COllector\armor\manifest.json` + `ARMOR_README.md`: **163 pieces, 5 tiers ×
5 races, 4,456 tris, ~580 KB of GLB, zero embedded images, 163/163 passing fit, export and
reimport verification.** Every plate is that race's *own* body surface pushed along its own
normals and conformed back — nothing is scaled from another race.

| race | pieces | tris | attached to a unit today |
|---|---|---|---|
| human | 35 | 884 | **28 of 35** (t5 + `t1_loinwrap` unused) |
| undead | 34 | 908 | **0** |
| orc | 29 | 973 | **0** |
| goblin | 29 | 840 | **0** |
| lizard | 36 | 851 | **0** |
| **non-human total** | **128** | **3,572** | **0** |

So the order splits cleanly in two:

* **Undead / orc / goblin / lizardman — a WIRING job.** 128 unique, race-cut, gate-passing pieces
  are sitting in `exports/<race>/` and no config references them. The `armour` block already exists
  in the config schema and `build_unit.py` already resolves it against the library manifest. This
  is configuration plus a `tone_armour_materials.py` pass per blend, not modelling.
* **Tegnar — the only genuinely new build,** and the only race with *zero* asset support anywhere:
  no body, no sheet column, no face atlas, no weapon, no mount.

Any plan that treats all five as equal-cost is wrong by roughly an order of magnitude.

---

## 1. PER-RACE BUILD COST

### 1.0 The invariant everything hangs on

Every race body in this program is the same mesh: **263 verts / 262 polys / 958 loops /
34 vertex groups, 434 tris, X span 1.6111**. Race treatment moves *positions*, never counts.
That is why the armour region system works at all: regions are bone-axis bands ∩ vertex-weight
part sets, and **all five bodies return identical part sets — torso 44 polys, head 30, arms 47/49,
legs 39/38.**

**A sixth race that holds 263/262/958/34 gets the entire 5-tier armour ladder for one command
(`--races tegnar`). A race that breaks it breaks the region system.** This is the single most
valuable law in the program and it is cheap to obey, because every race so far obeyed it by
putting its new geometry in a *separate object*:

| race | additive object(s) | tris | body invariant |
|---|---|---|---|
| orc | `or_bruiser_tusks` | 6 | HELD |
| goblin | `gb_spearman_face` (nose + 2 ear fins) | 26 | HELD |
| lizardman | `lz_spearman_snout` 24 + `lz_spearman_tail` 35 | 59 | HELD |

### 1.1 Tri register — measured, and the brief's upper bound is not on disk

Parsed straight out of the shipped GLBs today:

| unit | tris | verts | bones | meshes |
|---|---|---|---|---|
| body invariant (all races) | **434** | 263 | 41 | 1 |
| `undead_skeleton.glb` | **434** (+84 sword in-blend = 518) | 571 | 41 | 1 |
| `orc_bruiser.glb` | **440** (434 + 6 tusks) | 438 | 41 | 2 |
| `goblin_spearman.glb` | **544** (434 + 26 face + 84 spear) | 668 | 41 | 3 |
| `lizardman_spearman.glb` | **577** (434 + 24 + 35 + 84) | 788 | **45** | 4 |
| `human_spearman.glb` | **608** (434 + 124 helm + 50 spear) | 675 | 41 | 3 |
| `human_musketeer.glb` | **849** | 1,157 | 41 | 5 |
| human roster range (README) | **574** siege crew … **895** sword+shield | | | |
| human tier pass (8/24) | `human_lord_warden` **903**, `human_hired_captain` **859** | | | |

**The brief's "434–1017" upper bound does not appear in any file I measured.** The highest human
figure recorded anywhere is **903** (Lord Warden, t5). The register is **434 → 903**. If 1017 is a
target it is unbudgeted; if it is a memory of a tier stack that no longer exists, the ladder pass
of 8/24 superseded it.

Consequence for the race program: **a fully-armoured race unit lands at roughly 434 + 40 (race
additions) + 84 (weapon) + 250–310 (t4 armour) ≈ 810–870 tris.** That sits inside the human band
already shipping. Tri budget is not a constraint on any race except Tegnar (§2).

### 1.2 Undead — depth is the cheapest work on the board

**State:** body approved 8/18 and FROZEN ("skeleton lord guy looks good"). Armed 8/24 —
`rusted_sword` 84 tris, surface-to-fist **9.02 mm**, holding at 9.0 mm on every frame of every
clip, `gates-all` 28/28. Sheet `ud_units_sheet` **256×256, 96,013 B**.

**Rest pose: VIRGIN. 41 rest-bone matrices bit-identical to the human's, max delta 0.000000.**
This is the highest-value fact in the whole race program (see §5) and it is a *standing law*, not
an accident — a shamble must be additive animation.

| cost line | value |
|---|---|
| new meshes | **0** — depth is garment/armour re-dress on one frozen body |
| clones | every depth unit is a config + a render check |
| rest-pose surgery risk | **none.** Law forbids it |
| retarget gate | **already passed.** 4 clips verified on the evaluated mesh, clean-room append: edge stretch 1.834–2.721× vs the human's 1.990–2.705×, gaze delta ≤0.3°, 0 NaN |
| tri register | 518 armed; +250–310 at t4 |
| tooling | `arm_undead_skeleton.py` (11 KB) + `verify_undead_warrior.py` (15.9 KB) + `verify_undead_clips.py` (10.6 KB) already exist and are the template for the other three races |
| **armour** | **34 pieces / 908 tris BUILT, 0 attached** |

**Open and unresolved:** `IVORY` cell +75/255 on R against the skull's `FACE` cell (hands/feet read
cream); ribcage reads herringbone in profile; the blend still carries ~2 MB of a stale human
spearman copy that removing changes what Godot imports — **his nod wanted.**

Undead depth is: pick garment sets from `undead specific.png` (which is a FULL-WIDTH race sheet
with 16 sets and a **SHIELDS / STAVES / STANDARDS strip the shared sheet does not have**), attach
t1–t5, render. Estimate **one config per unit**.

### 1.3 Orc — built and accepted, but it forfeited the grip law

**State:** `or_bruiser` 440 tris, 231/263 verts moved max 132.5 mm, shoulder mass **1.336×** the
human, height **1.871 m**, armature object scale **1.05**. Sheet `hd_units_sheet` 1228×903,
0.025 MB. Accepted by Caleb 8/18.

**Rest pose: SURGICALLY ALTERED and BAKED** — Spine +8° / Spine1 +6° / Spine2 +4° = **18°
cumulative**, Neck −6°, Head −4°, shoulders +5°, by the §3a method (pose → bake mesh → Apply Pose
as Rest Pose). Verified to hold +16° on every frame with zero new foot slide.

**The cost nobody wrote down:** `armature_apply` rewrites the rest matrices, so **the orc's 41 rest
bones are NOT bit-identical to the human's.** The grips-inherit law of 8/24 is proven exactly on
the condition of bit-identity — that is what made the skeleton's sword transplant legitimate. The
orc therefore cannot take a Caleb placement verbatim, and the measurement agrees:
**orc choppa 73 mm nearest-vertex from the hand, the worst weapon fit of the six figures** (human
spear 13, lizard bone spear 11, goblin crude spear 5, rusted sword 14).

| cost line | value |
|---|---|
| new meshes | 0 for the bruiser; depth is re-dress |
| rest-pose surgery risk | **already paid, and it is not reversible without redoing the body** |
| retarget gate | passed 8/18, but by an ad-hoc harness (§4) |
| tri register | 524 with choppa; +973/29 at full armour |
| tooling | `apply_skin_orc.py`, `fix_orc_tusks.py`, `fix_orc_head_sides.py`, `fix_horde_sheet.py` — a 4-script fork on top of one 850 B config |
| **armour** | **29 pieces / 973 tris BUILT, 0 attached.** Pauldrons 1.25→2.00× up the ladder |
| open | brighter than the human (body mean 111.9 vs 90.0) by the tone-match law; warpaint reads as a band across both forearms and cannot be one-armed |

### 1.4 Goblin — the true price of a race fork, and it is 1,578 lines

**State:** `gb_spearman_body` 434 + `gb_spearman_face` 26 + spear 84 = **544 tris**. Height
**1.325 m** = 0.736× human. Armature object scale **0.70** uniform. 261/263 verts moved, max
138.5 mm. **21° cumulative baked hunch** (deeper than the orc's 18°). Sheet **256×128, 25,202 B —
40× under the 1 MB law, the smallest in the project.** Worst tone delta 1.09/255.

**This unit is the evidence for what a race fork costs today.**
`tools/blender/units/goblin/` is **15 files, 1,578 lines, ~77.5 KB, and not one of them imports
`unit_lib` or `skin_lib`.** It re-implements, function for function: `vhash`/`uvhash` (as SHA-1,
where `unit_lib` uses MD5-8 — **the two hash families cannot be compared**), `fingerprint`,
`duplicate_unit`, `bake_posture`, `scale_region` (open-coded three different ways),
`make_material`, `uv_project_by_facing`, `translate_uv_island`, `bone_parent_by_matrix`,
`set_weapon_length`, `import_gear`, the sheet composer, the shrink path, the render harness and the
44 px squint band.

**And it has no JSON config.** Verified today: `configs/` holds 33 files — 31 human, 2 undead, 1
orc, 1 lizardman, **0 goblin**. So the goblin is invisible to `gates-all`, to `verify`, to
`render_roster.py` and to `dump_roster_facts.py`, and `export_units_glb.py` had to hand-write a
`GOBLIN_UNIT` dict against object names documented only in prose.

| cost line | value |
|---|---|
| new meshes | 0 for the spearman; variants are colourway swaps (Skulkers set 9, Scrappers set 5, Crude Leathers set 0) |
| rest-pose surgery risk | **already paid** — same rest-bone divergence as the orc |
| retarget gate | passed by measurement, but the instrument is broken today (§4) |
| tri register | 544; +840/29 at full armour |
| tooling | **needs the fork RETIRED, not extended** — write the missing config first |
| **armour** | **29 pieces / 840 tris BUILT, cut from the goblin's OWN body at 0.7, not scaled from the orc.** Helms deliberately oversized 1.30→1.70× |
| open | Caleb's eye: *"goblin t4/t5 helms swallow the head"* — one `scale` number per helm |

### 1.5 Lizardman — the least-altered body, and the only 45-bone rig

**State:** `lz_spearman_body` 434 + snout 24 + tail 35 + spear 84 = **577 tris**. Height 1.7999 m,
X span 1.6111, armature scale 1.00. Sheet `lz_units_sheet` 1228×**1024** — canvas *extended*
downward so every original cell kept its coordinates — 0.056 MB.

**Only 15 body verts moved, max 27 mm.** The race read comes almost entirely from two additive
objects. Rest pose effectively virgin; **no hunch, no armature scale change.** This makes the
lizardman, not the skeleton, the cheapest *shape* derivation in the program.

**The one structural deviation: 45 bones**, being the stock 41 plus `tail_01 → tail_02 → tail_03 →
tail_04` chained under `mixamorig:Hips`, deliberately WITHOUT the `mixamorig` prefix so no retarget
tool maps them. `CLIP_tail_sway` is 48 frames keying only those four, frames 1 and 49
bit-identical.

| cost line | value |
|---|---|
| new meshes | 0 for the spearman; skink tier is a shortened clone |
| rest-pose surgery risk | **lowest of any race** — 15 verts |
| retarget gate | **the 41 human bones are untouched, so human clips apply; only the tail is ours.** Its base layer is an authored 2 s sway |
| tri register | 577; +851/36 at full armour |
| tooling | `apply_skin_lizard.py` + one 850 B config |
| **armour** | **36 pieces / 851 tris BUILT — the largest set — open-crown helms only, and no closed hip armour because the tail runs +Y out of the hips** |
| open | snout paint streaks lengthways; weapon brings 2 extra materials so the unit is 3 materials not 1; **no CREST geometry exists** though the sheet cell is composed |

**A caveat the lizard README states and every race inherits:** *under a strict per-channel tone
match, a colourway controls structure and local hue only — the average hue is pinned to the head
cell.* Making lizardmen read GREEN rather than olive-tan requires the approved HEAD cell to move.

### 1.6 Tegnar — the only race that is a build, not a wiring job

Nothing exists. Measured, across all four master sheets:

* **no Tegnar column** on `other armies textures.png` (its three columns are LIZARD MEN / UNDEAD
  ARMY / **ORC & GOBLIN UNIFIED**);
* **no bear-man body skin** on `all skin sheets.png` (its four sections are human / lizard scale
  hide / undead bone & rot / orc & goblin skin);
* **no fur torso, no lamellar band row, no Tegnar face atlas, no child faces;**
* **no bear or heavy-horse hide** in the MOUNT HIDES strip (horse coats ×4 + mane, dire wolf ×3,
  boar, skeletal horse, swamp drake/raptor);
* **no Tegnar weapons** — the armory manifest holds 25 items across human 11 / undead 5 / horde 4 /
  lizard 4 / shared 1, total **2,930 tris**. Zero Tegnar.

Full costing in §2.

### 1.7 What carries and what needs a fork — the honest tooling table

| capability | generic today | forks per race |
|---|---|---|
| `build_unit.py` build / verify / render / gates-all | **yes**, race is a config field | — |
| armour library `--races <name>` | **yes** | flavour rules only |
| `render_roster.py`, `render_tier_lineup.py`, `sheet_keep_rects.py`, `dump_roster_facts.py` | **yes**, race from `argv` | — |
| `shrink_unit_sheet.py`, `sync_uv.py`, `repack_sheet.py`, `tone_armour_materials.py` | **yes** | must be re-run per blend |
| **sheet composer** | **NO** | human 22 KB · undead 11.6 KB · goblin 2 files. **Three programs doing one job** |
| **`skin_lib.COL_X` cell bands** | **NO** | covers **HUMAN, LIZARD, ORC only.** No UNDEAD block, no GOBLIN block |
| **face atlas machinery** | **NO** | `human_sheet_cells.json` (41,607 B, 259 faces with per-face tone) is human-only; the orc's atlas rect lives in a config `notes` string |
| grip tools (`fit_grips`, `fit_shoulder_grips`, `apply_grip_state`, `audit_grips`, `grip_law`) | **NO** | every one filters on a name starting `human`/`he_` |
| armour fit/cover measurement, `refit_armour.py` | **NO** | same human-name filter |
| `build_cavalry2.py` | **NO** | armory path pinned to `exports\human\` |

**The cost of one new race in tooling is therefore: a `COL_X`/`ROW_Y` block, a sheet composer
(~12–22 KB), a cell-rect table, and lifting the `human` name-filter out of six grip/armour tools.**
That is real but bounded. **The cost of NOT doing it is another 1,578-line goblin.**

---

## 2. TEGNAR AT ~1.33× — WHAT ACTUALLY BREAKS

### 2.1 Pick the number by measurement

Human unit stature, measured off the shipped GLB: **1.7999 m** (call it 1.800).
Eight feet = **2.4384 m**. Ratio = **1.3547**, not 1.33. At 1.33 he is 2.394 m = 7 ft 10 in.

**Recommendation: 1.3547, expressed as `armature_scale` on the armature OBJECT and nothing else.**
That is the standing law — *uniform armature-object scale is the only legal shrink* — and it is
already proven in both directions: orc 1.05, goblin 0.70.

### 2.2 Clip retarget — this is FREE, and the intuition that it isn't is wrong

The Mixamo cm rescale ×**0.010022** (`unit_lib.MIXAMO_HIPS_RESCALE`) is applied **at import**, to
the shared action datablocks, once. It is already baked into the 47-clip library.

A clip binds to bone NAMES. A Tegnar rig is `PSXRig_tegnar` with the same 41 `mixamorig:*` bones.
`arm.scale = 1.3547` is on the armature OBJECT, so `arm.matrix_world` carries it and **every
rotation channel and the already-rescaled Hips translation are scaled correctly and automatically.**
Nothing needs re-importing, re-baking or re-scaling. **The goblin at 0.70 is the existence proof.**

**What does break, and no gate sees it:** the human `HE_walk` measures a **527 mm stride**. At
1.3547 the Tegnar's stride is **714 mm** per step at the same cadence, so he covers 35 % more
ground per second than a human playing the same clip. If the RTS move speed for the Tegnar
regiment is not raised by the same factor, **his feet skate** — and `run_gates` contains no
foot-slide check. This is an engine-side `.tres` number, and it is exactly the class of thing this
project's own decree calls its dominant failure mode: built, never connected, nothing notices.

### 2.3 Armour reuse — the counter-intuitive result, and the trap inside it

Armour is bone-parented **by matrix**:

```
obj.matrix_basis = (arm.matrix_world @ pose_bone.matrix @ Translation((0, bone.length, 0))).inverted() @ world
```

`arm.matrix_world` carries the object scale. So **a human armour piece parented onto a Tegnar rig
at scale 1.3547 is rendered at 1.3547× and fits a 1.3547× body exactly.** If the Tegnar is a pure
uniform scale of the human body, **all 35 human pieces fit verbatim, for zero work.**

That is technically true and it is a trap. A Tegnar wearing scaled human plate is a giant human,
which is precisely what "unique per-race armor" forbids. So the answer to *"armor reuse — likely
none fits"* is:

> **It all fits, and none of it should be used.** The constraint on Tegnar armour is identity, not
> geometry. Budget the library build.

Cost of that build, from the system's own observed range: **29–36 pieces, ~840–973 tris, ~110 KB of
GLB, zero new textures** (`donors_cc0/` is empty by design and the builder asserts zero image
datablocks), **one command**, provided the body holds 263/262/958/34.

**One number needs a decision:** the standoff registers are absolute — 8 mm cloth, 10 leather,
12 mail, 14 plate, 18 lashed, 21 goblin ill-fitting. On a 1.3547× body those read **26 % tighter in
proportion**. Either scale the registers with the race (→ 19 mm plate) or accept that Tegnar plate
hugs. It is one dict.

### 2.4 The 44 px read — and the one place scale genuinely hurts

At RTS distance the Tegnar is an *advantage*: rendered in the same frame as a 44 px human he is
**59.6 px**, and "tallest figure on the board" is free.

**The break is the sprite cell.** The R6 atlas contract is **8 directions × 13 frames at 64×128,
magenta-keyed**. A 2.4384 m figure at the human's px/metre needs **~1.35× the cell height**. Two
outcomes, both bad, and D1 is deferred so neither has been priced:

* grow the cell for Tegnar → the atlas stops having one uniform cell size, and every consumer that
  assumes 64×128 has to learn a per-race size;
* render Tegnar at a smaller px/metre → he loses detail *exactly* where his identity is supposed to
  live (horizontal lacing bands), and he stops reading as taller, which was the whole point.

**And a second, sharper one that the mounts already taught us.** If the Tegnar's read is five to
seven horizontal bands across a torso, then at 59.6 px total height the torso is ~24 px and each
band is **3.4–4.8 px**. The undead-horse rework found that *equal-width pale/dark bands are a zebra
at any tone* — the defect was **duty cycle, not contrast** — and the horse moiré was caused by rib
pitch landing at **0.99 of the median triangle height**. A banded Tegnar torso is the same
instrument pointed at the same failure. **Measure band pitch against median triangle height before
painting a single row**, and give the band-rims ~25 % of the area, not 50 %.

### 2.5 The Tegnar mount — a bigger horse is one float, and one collision

Measured from `horse.glb` today: bbox **0.7111 × 1.9109 × 2.5556 m** (W × H × L), 690 tris,
28 bones, 5 clips. Withers 1.561 m (docs). `undead_horse.glb` measures **770 tris** — note the
READMEs say 690/796 in different places; the GLB is the truth.

`horse_rig` ships at **object scale 0.2546**. A larger clone is **a different uniform object scale.
Bake nothing.**

| factor | rig object scale | height | length | width | withers |
|---|---|---|---|---|---|
| ×1.30 | **0.33098** | 2.484 | 3.322 | 0.924 | 2.029 |
| ×1.3547 (rider-matched) | **0.34491** | 2.589 | 3.462 | 0.963 | 2.115 |

**The SEAT contract survives a uniform rescale for free, and this is provable from the contract's
own text.** `SEAT` is bone-parented to `Back` with `offset_in_bone_frame` `[0.26555, 2.32355,
-0.75502]`, and the file itself records `horse_rig_object_scale: 0.2546, inflation: 3.9276` — the
raw offset is 3.93× metres *because* the bone-parent frame carries the object scale. Change the
scale to 0.33098 and the same stored offset resolves 1.30× further out in world space,
automatically. **The rider's BUTT snaps to SEAT by translation, which works at any mount scale.**
Same for `REIN_GRIP`, same for every rigid `tack_*` object (saddle and bridle measure **0.000 mm**
drift against their anchor bones on every clip).

**Now the collision, computed from the two numbers the cavalry build already measured:**

> `build_cavalry2.py` verified **knees 243 mm outboard of a 235 mm barrel half-width** — the human
> rider clears the human horse by **8 mm.**

| pairing | rider knee | barrel half-width | clearance |
|---|---|---|---|
| human 1.000 on horse 1.000 | 243.0 | 235.0 | **+8.0 mm** |
| Tegnar 1.3547 on mount ×1.30 | 329.2 | 305.5 | **+23.7 mm** |
| Tegnar 1.3547 on mount ×1.3547 | 329.2 | 318.4 | **+10.9 mm** |
| Tegnar 1.3547 on mount ×1.30 **+15 % barrel** | 329.2 | 351.3 | **−22.1 mm — legs inside the horse** |

**A pure uniform scale is safe. Any "stockier / deeper barrel" reproportion beyond about +7 % puts
the rider's knees through the animal, and nothing in `run_gates` measures rider-vs-barrel — the
8 mm figure exists because one build script printed it once.** If Caleb wants a heavy, thick
Tegnar mount, the width has to be bought somewhere other than the barrel at knee height: shoulder
and croup mass, a bigger head, shorter legs. That is also the more truthful shape — the corrective
is that real steppe horses are *small* and the read the design wants is **large head, short legs**,
not a wider ribcage.

**Also note the mount atlas is FULL.** `mount_atlas.png` is 256×512 = **8 rows at a 0.125 V
offset**, and all eight are spoken for: 0 bay, 1 black, 2 dapple, 3 white, 4 skeletal horse,
5 wolf, 6 boar, 7 drake. A Tegnar heavy horse reuses rows 0–3 (it is a horse). **The ninth mount
type has nowhere to live** without a taller atlas or a second image.

---

## 3. MOUNTS — PER-CLONE COST AGAINST THE SEAT/BUTT + TACK CONTRACT

What transfers on any clone that keeps the 28-bone rig and changes only uniform object scale:

| contract | transfers | why |
|---|---|---|
| **SEAT → BUTT snap** | **free** | offset stored in the bone-parent frame, which carries object scale |
| **`REIN_GRIP`** shared station (0.14021, −0.45149, 1.686) | **free** | same mechanism, bone-parented to `Back` |
| **5 clips** (Idle/Walk/WalkSlow/Run/Death) + Charge | **free** | bind by bone name on the shared 28-bone rig |
| **Rigid tack** — saddle, both stirrups, bridle | **free**, 0.000 mm drift on every clip | rigid on `Torso` / `Head`, which is what a saddle tree and a bridle actually are |
| **Skinned tack** — blanket, girth | **re-solves** | conform to the barrel; measured 19.4 / 14.4 mm now, and the girth is already swallowed by the foreleg up to 77 mm on Walk/Run/Charge |
| **Reins** | **re-solves cheaply** | a rope judged on two terminals, 21–35 mm on every frame |
| **Coat recolour** | **free** | pure V offset of 0.125 — *proven only after the rig4 UV regression was fixed on 8/23* |

### Per-clone costing

| clone | base | scale | new geometry | what re-solves | risk |
|---|---|---|---|---|---|
| **bone horse** (exists) | horse | 1.0 | already built, 770 tris | — | undead read is still not strongly skeletal in side profile — **his open note** |
| **Tegnar heavy horse** | horse | **0.2546 → 0.33098** | none if pure scale; head/leg reproportion is the identity work | girth + blanket only | **rider knee vs barrel (§2.5) — ungated** |
| **fen drake** (lizardmen) | horse | 1.0 | wedge head + tail tube, on the horse's existing `Tail1..4` chain | girth/blanket; a drake probably wears no tack at all, which *removes* work | **atlas row 7 is already composed** (SWAMP DRAKE/RAPTOR: scale hide, belly plates, head crest) — the paint exists and has **never been rendered on a mesh** |

**Cheapest ordering among mounts: fen drake before Tegnar heavy horse.** The drake reuses an atlas
row that is already painted, needs no rider-scale reconciliation (a skink is ≤1.0× human), and
proves the head-transplant method on an animal nobody has signed off yet — whereas the Tegnar mount
is the one most exposed to repeating *"the real horse is flat as hell"*, because the dimensions it
amplifies are precisely the two that failed the first time.

**One live defect to clear before ANY clone:** `bp_mounts_tack.blend` inherits the state of what it
appends, and the tack has never been integrated — `bp_mounts_rig4.blend` and `bp_mounts.blend` are
untouched and the cavalry builds still append a bare horse. **Cloning now clones an un-integrated
animal.**

---

## 4. SEQUENCING — CHEAPEST PATH TO ONE ARMED / GATED / RENDERED UNIT PER RACE

The 8/24 skeleton warrior is the template and it cost four things the other three bodies do not
have: a weapon, a grip, an animation set, and a comparison render against the human. All three
remaining bodies are already **ACCEPTED by Caleb** (8/18: *"all the other basics for each model
looks great"*), so **no body work is in this path at all.**

Current clip state, measured off the GLBs: orc carries 3 `CLIP_*`, goblin 4, lizardman 1, against
the human's 38 `HE_*`. That gap is the work.

### WAVE 0 — wiring only, zero new geometry

| # | step | cost | unblocks |
|---|---|---|---|
| **1** | **Write `configs/N_goblin_spearman.json`.** The goblin is the only race body with no config; it is invisible to `gates-all`, `verify`, `render_roster` and `dump_roster_facts`, and `export_units_glb.py` hand-writes a dict for it. | ~1 KB + whatever gates it fails | everything downstream, and it retires the 1,578-line fork |
| **2** | **Arm + grip + clip + render the ORC**, on the `arm_undead_skeleton.py` template. Fix the 73 mm choppa by the fraction-of-length rule (§5), not by copying a basis. | one script run | orc roster |
| **3** | **Same for the LIZARDMAN.** Cheapest of the three — 41 stock bones untouched, so every `HE_*` clip applies; only the tail needs its own layer. | one script run | lizard roster |
| **4** | **Same for the GOBLIN**, now that it has a config. | one script run | horde roster |
| **5** | **ATTACH THE ARMOUR THAT ALREADY EXISTS** — 128 pieces / 3,572 tris across four races, currently worn by nobody. Config `armour` blocks + `tone_armour_materials.py` per blend (the library ships `arm_steel` at sRGB L194.5 against a body benchmark of L89.1 — unretoned it reads as a white slab). | 4 blends | **this is Caleb's actual order, and four fifths of it is already paid for** |

**After Wave 0 the order "all race variants with unique per-race armor" is satisfied for four of
five races, with no modelling.**

### WAVE 1 — Tegnar, the only real build

| # | step | note |
|---|---|---|
| 6 | **Tegnar body = human body, `armature_scale` 1.3547, NO rest-pose surgery.** Bears are plantigrade and stand upright; a hunch is not required, and the hunch is precisely what cost the horde rung-1 grip inheritance (§5). Race features (muzzle, fur ruff/hem) go in **separate objects** so 263/262/958/34 holds. | preserves grip inheritance, keeps the armour region system |
| 7 | **Tegnar sheet** — Caleb generates a full-width 1228×819 in the `undead specific.png` pattern. Then: a `skin_lib.COL_X` block, a cell-rect table, a composer (~12–22 KB — there is no generic one). | his time, then ours |
| 8 | **Tegnar armour** — `--races tegnar`. ~29–36 pieces, ~840–973 tris, ~110 KB, zero textures, one command. Decide whether standoff registers scale with the race. | conditional on step 6 holding the invariant |
| 9 | **Tegnar mount** — horse clone, object scale 0.2546 → 0.33098, bake nothing. Gate rider knee vs barrel half-width **before** any reproportion. | |
| 10 | **Fen drake** — atlas row 7 is already painted and has never been on a mesh. | |

### Texture budget is a non-issue, measured

All five shipped race sheets together: human 0.144 + undead 0.092 + orc 0.025 + goblin 0.025 +
lizard 0.056 = **0.342 MB.** A sixth race adds ~0.03–0.10 MB. The 1 MB-per-image law is not close
to binding.

---

## 5. THE GRIPS-INHERIT LAW, EXTENDED TO FIVE RACES

The 8/24 ruling in substance: `matrix_basis` **is** the grip socket; it is pose-independent; it
transfers **exactly** between rigs whose 41 rest-bone matrices are bit-identical **and** between
weapons that are the same geometry. Both conditions were measured before the skeleton's sword was
transplanted (rest delta 0.000000; `arming_sword` ≡ `rusted_sword` at 84 tris / 148 verts, pommel
local y −0.190, origin y = 0 inside the grip). Result: 9.02 mm surface-to-fist against Caleb's own
13.76 mm.

### Rest-bone bit-identity, per race — this is the gate on rung 1

| race | rest bones vs human | rung 1 available |
|---|---|---|
| human | — | — |
| **undead** | **bit-identical, max delta 0.000000** | **YES** |
| **lizardman** | 41 stock bones untouched (+4 tail) | **YES** |
| **orc** | **`armature_apply` rewrote them** (18° hunch) | **NO** |
| **goblin** | **`armature_apply` rewrote them** (21° hunch) | **NO** |
| **Tegnar** | **YES if built by uniform scale with no rest surgery — his to keep or spend** | **his call, and it is worth keeping** |

The measured consequence is already on the board: the two rigs that lost bit-identity carry the two
worst weapon fits, and the orc's choppa sits **73 mm** from the palm.

### PROPOSED RULE — three rungs, and scale is not one of them

> **RUNG 1 — VERBATIM.** Identical weapon geometry **and** bit-identical rest bones → copy
> `matrix_basis` unchanged.
> Qualifies today: `rusted_sword` ← `arming_sword` (**proven**). And **all three shields** —
> `rotted_shield`, `crude_round_shield` and shared `round_shield` measure **0.804 × 0.115 × 0.804,
> 100 tris / 68 verts, identical** — so **one shield placement from Caleb solves undead, horde and
> shared in one stroke.**
>
> **RUNG 2 — FRACTIONAL.** Same class, different length → transfer the **world relationship**: the
> weapon's own long axis direction, and the hand's position as a **FRACTION of the weapon's
> length**. Re-solve each target's own basis. **Never copy a raw basis across lengths** — that is
> the trap that carried the halberd across both shoulders like a yoke, and that made two spearmen
> hold theirs diagonally at 90° off.
> Qualifies: every polearm (human 2.72 · undead rusted 2.708, Δ 0.44 % · lizard bone 2.57 or the
> trimmed 2.25 · horde crude 2.40), every blade (human arming 0.99 · undead rusted 0.958 · lizard
> macuahuitl 0.85 · horde choppa 0.795), every bow (human longbow 1.85 · goblin shortbow 0.978,
> both modelled along local Z).
>
> **RUNG 3 — HIS HAND, once per class.** A new weapon class, or any rig that lost rest bit-identity.
> Then rung 2 propagates it to the rest of that class.
> Needs him: **orc and goblin** (rest rewritten — every weapon they carry), the **blowpipe** (a
> mouth pose, and the library has no donor: the note on file is *"no blowgun → archery set with
> arms re-posed to mouth level"*), `necromancer_staff`, `war_standard`, and every Tegnar weapon.
>
> **SCALE IS NOT A RUNG — and this is the Tegnar rule.** A bone-parented weapon is already scaled
> by `arm.matrix_world`, so on a Tegnar rig at 1.3547 the human's 2.72 m spear becomes **3.69 m and
> is gripped correctly, with no new number.** Oversized Tegnar weapons therefore *do* inherit — but
> what they inherit is a scaled human weapon, which is the same identity failure as scaled human
> plate. **So: a Tegnar weapon inherits its GRIP by rung 2 (fraction of its own length) and never
> its GEOMETRY by scale.** The armory holds zero Tegnar items; that is the gap, not the grip maths.
>
> **And the standing amendment that already cost us once:** never gate a *carried* weapon on grip
> distance. Nearest-vertex-to-palm tests whether a weapon is gripped in the fist; a shouldered pole
> rests against the body and the hand steadies it further along the shaft, so a large palm distance
> is the correct reading. Measure the **surface**, from the bone MIDPOINT — nearest-vertex reported
> 11.17 mm against the surface's 9.02 on a 148-vertex prop, 2.15 mm of pure PSX artefact.

---

## 6. THE SINGLE RISKIEST ITEM

> **The pipeline's race-derivation stages are dead code, no race in this project was ever built
> through them, and `run_gates` contains no instrument that can tell a correct race from a broken
> one.**

Verified today, not inferred:

* `build_unit.py` implements `posture`, `region_scale` and `vertex_targets` as first-class build
  stages. **Zero of the 33 configs use any of them.** Grepped: no match in `configs/`.
* The orc's 18° hunch exists only as prose in `4_orc_bruiser.json`'s `notes`. The goblin's 21°
  hunch exists only in `goblin/s3_hunch.py`, which re-implements `bake_posture` rather than calling
  it.
* `run_gates` checks fingerprint, degenerate UVs, weight sums, bone count, `pose_position`, object
  naming, filtering/packing, texture budget, tone rows, gear parenting, helm tris, and armour fit.
  **It has no gaze check, no torso-pitch check and no foot-slide check.** The +16.29° / 0-new-slide
  / 3.5 % grip-span evidence that unblocked the horde came from ad-hoc harnesses that are not part
  of `gates-all`.
* **Those harnesses are broken now.** `goblin/s4_clips.py` line 53 does `import measure`.
  `measure.py` does not exist in `tools/blender/units/goblin/` — I listed the folder: 15 files, no
  `measure.py`. **The goblin's only posture-persistence instrument is un-runnable, so the +12.17°
  hunch numbers in `GOBLIN_README.md` cannot be reproduced by anything on disk.**
* The goblin's hashes are SHA-1 while `unit_lib`'s are MD5-8. **The two race pipelines produce
  hashes that cannot be compared to each other.**
* And the project has already been bitten by exactly this: an agent assumed the body faces +Y,
  **rendered a skeleton with its spine down its chest, and every gate passed.** Only the render
  caught it.

**Where it silently fails on Tegnar.** A Tegnar built at `armature_scale` 1.3547 will pass every
single gate — the fingerprint holds, the weights hold, the bone count holds, the UV hash holds, the
texture budget holds, the armour fits — while walking a 714 mm stride against an RTS move speed
nobody changed. He skates. Nothing errors. Nothing prints. The only instrument that can see it is
somebody looking at a render at RTS distance, which is the instrument this program keeps proving is
the only one that works.

**What is sacrificed, both ways — there is no free lunch here.**

* **Keep going bespoke** (write a Tegnar fork the way the goblin was written): fastest to a first
  render, and it costs ~1,578 lines, a fourth incompatible hash family, a fourth sheet composer,
  and one more race invisible to `gates-all`. Four races × that is how the tooling becomes
  unmaintainable, and it is the same *built-but-never-connected* failure the 8/18 engine decree
  named as this project's dominant one — applied to the art pipeline instead of the code.
* **Stop and generalise first** (drive `posture`/`region_scale` from config, add gaze/pitch/slide
  to `run_gates`, unify the hash family, lift the `human` name-filter out of the six grip and
  armour tools): correct, and it is a refactor executed against three bodies Caleb has already
  signed off, whose fingerprints and vhashes must not move by a single bit. That is exactly the
  situation in which a "harmless" refactor destroys approved work.

**The Arbiter's call is his, but the cheap middle exists and I recommend it:** do Wave 0 with **no
pipeline changes at all** — it is pure configuration against tools that already work — and spend the
generalisation budget once, on the Tegnar, where there is no approved figure to break. Then add the
three missing gates (gaze delta vs the human at rest, torso pitch persistence across a clip, ankle
travel during stance phase) as **new** rows, so the existing five figures are measured for the
first time rather than rebuilt.

---

## 7. THE OPEN QUESTIONS THIS ANALYSIS CANNOT SETTLE

1. **Tegnar height: 1.33 (2.394 m) or 1.3547 (a true 8 ft, 2.4384 m)?** It is one float and it
   propagates to the mount, the sprite cell and the move speed.
2. **Does the Tegnar keep rest-pose bit-identity?** Keeping it buys grip inheritance rung 1 and the
   armour region system for free. Spending it on a hunched, shaggy posture is a legitimate design
   choice — but it must be spent knowingly, because the horde already spent it by accident and the
   73 mm choppa is the receipt.
3. **The 64×128 sprite cell versus an 8-ft figure.** D1 is deferred, so nobody owns this. It
   becomes urgent the moment Tegnar geometry exists.
4. **Do the armour standoff registers scale with the race** (8/10/12/14/18/21 mm), or does Tegnar
   plate hug 26 % tighter in proportion?
5. **Orc and goblin share ONE garment column** on `other armies textures.png`. Unique-armour-per-race
   is satisfied in *geometry* (29 pieces each, cut from their own bodies) but not in *garment
   paint*. Extending the sheet is his generation prompt, not our work — but somebody has to ask for
   it.
6. **The undead blend's ~2 MB stale human spearman.** Removing it changes what Godot imports.
   Flagged 8/24, still wants his nod.
