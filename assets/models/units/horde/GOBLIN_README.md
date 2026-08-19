# Goblin units — `goblin_units.blend`

Race proof #6 (horde, second body). Built 2026-08-18 by duplicating the human spearman body
+ rig out of `human_empire_units.blend`. The human donor rides along in this file at x=0 for
side-by-side comparison and **must not be edited** (its vertex hash is gated below).

The horde is a **two-body faction**: orc heavies (`horde_units.blend`, owned separately) and
goblin chaff (this file). The orc-next-to-goblin size contrast is the faction's read.

## Roster in this file

| Object | Role | x |
|---|---|---|
| `PSXRig_spearman` + `he_spearman_body` / `_helm` / `_spear` | human donor, comparison only | 0.0 |
| `PSXRig_goblin` + `gb_spearman_body` / `_face` / `_spear` | Gloamwood-style goblin spear chaff | +1.5 |

## Counts — FINGERPRINT LAW (recipe §4a)

| Mesh | verts | polys | loops | tris | vgroups | note |
|---|---|---|---|---|---|---|
| `gb_spearman_body` | **263** | **262** | **958** | 434 | **34** | invariant HELD |
| `gb_spearman_face` | 22 | 16 | — | 26 | 1 | nose + 2 ear fins, separate object, 100% `mixamorig:Head` |
| `gb_spearman_spear` | 148 | — | — | 84 | — | armory `horde/crude_spear.glb`, bone-parented |
| **whole man** | | | | **544** | | human spearman 608 · orc 440 body+tusks |

**Nothing diverges from the invariant.** The nose and ears ADD geometry, so they went on their
own mesh object — the orc-tusk / lizard-snout precedent. The race read is 261 of 263 body verts
MOVED (max 138.5 mm), which is design, not drift.

## Hashes (drift detection)

| Mesh | vertex hash | UV hash |
|---|---|---|
| `gb_spearman_body` | `0c1899a21907a605bbcb7693dea0b9b1f834eb63` | `36ba09eec95d2e957df12b7e2ee32b7e772c2404` |
| `gb_spearman_face` | `ba6a8e792bc468486af8f559391b9768f1da392b` | `55ad51a9b48b824ec7b50700284f272401a24057` |
| `gb_spearman_spear` | — | `f2c33485eec186795af348c32bc89b9c94b0e379` |
| `he_spearman_body` (donor, **must stay**) | `5038056055b392cf9dea6c8ac0e7936b01a37c46` | unchanged |

### Per-index vertex comparison vs the human donor (never by span — FAILURE MODE 2)

| band | verts | moved | max mm |
|---|---|---|---|
| head z>1.60 | 25 | 25 | 138.5 |
| torso 1.02–1.60 | 82 | 80 | 114.5 |
| arms \|x\|>0.20 | 62 | 62 | 111.8 |
| legs z<1.02 | 94 | 94 | 118.5 |
| **total** | **263** | **261** | **138.5** (mean of moved 55.3) |

Symmetry gate: 8 verts without a mirror partner — **identical to the untouched donor's own
baseline of 8**, so the race pass introduced no new asymmetry.

## Scale and posture

| | |
|---|---|
| Armature object scale | **0.7 uniform** on `PSXRig_goblin` (bone lengths untouched) |
| Standing height, evaluated | **1.325 m** vs human **1.800 m** (0.736×) and orc **1.871 m** (0.708×) |
| Rig | 41 bones, `mixamorig:*` COLON naming, `pose_position='POSE'`, all pose channels identity |

Uniform ARMATURE OBJECT scale carries bones, mesh and root-motion translation together, so
Mixamo clips play with zero foot slide and zero retarget maths. Never bone-length edits, never
non-uniform scale. (RECON's VC faction ships at 0.952 on the same principle.)

### The hunch is BAKED (RECIPE §3a method B)

Authored as **pose → bake the deformed mesh into mesh data → Apply Pose as Rest Pose**, on BOTH
the body and the nose/ears object. A rest-bone rotation alone adds only +1.7° and wrecks gaze.

Spine +9°, Spine1 +7°, Spine2 +5° (**21° cumulative**, deeper than the orc's 18°),
Neck −11°, Head −7° counter-rotation, both shoulders +6° forward, knees +5° pre-bend,
UpLegs −3° counter. Local X pitch only via quaternions; bone rolls untouched.

> `pose_bone.rotation_mode` is left on **QUATERNION**. Setting it to `'XYZ'` to author a hunch
> silently makes every Mixamo quaternion channel a no-op on exactly the bones you posed.

### Hunch persistence — measured on the EVALUATED MESH every frame, goblin vs human

Torso pitch = hip-centroid → shoulder-centroid, same vertex indices on both bodies.

| clip | frames | human torso | goblin torso | **extra hunch** | range | gaze goblin − human |
|---|---|---|---|---|---|---|
| `CLIP_walk` | 32 | +3.44° | +15.62° | **+12.17°** | [+12.13, +12.20] | +6.5° |
| `CLIP_idle` | 299 | +1.01° | +13.33° | **+12.32°** | [+12.24, +12.39] | +6.6° |
| `CLIP_attack` | 99 | +21.05° | +32.53° | **+11.47°** | [+9.46, +12.29] | +5.5° |
| `CLIP_scurry` | 24 | +44.37° | +56.84° | **+12.47°** | [+12.28, +12.66] | +5.2° |

The hunch survives every clip. **Gaze is more upright than the human's in all four** — no
ground-staring (the failure signature of the rest-bone method, which drove it to −52°).

> A "rest baseline" taken by setting `animation_data.action = None` reads +46.7° on the HUMAN.
> That is RECIPE §3a silent no-op #2 — clearing the action does not clear the pose. Ignore any
> such row; only the clip rows above are valid.

## Geometry decisions

- **Cranium** — loops above the brow inflated with a smoothstep falloff: X 1.40×, Y 1.30×,
  Z 1.35× about (0, −0.020, 1.640), biased **+20 mm back and +18 mm up**. 25 verts, max 83.8 mm.
- **Head scale 1.12×** about the neck joint (z 1.600) on top of that — the WC3 "head sunk into
  the shoulders" read. Net skull width 0.254 local × 0.7 = **0.178 m absolute vs the human's
  0.162 m**, i.e. the head is *bigger than a human's* on a body 0.74× the height. That inversion
  is the goblin.
- **Jaw** — narrowed to 0.88× and the chin receded +20 mm over z 1.60–1.69, so the big cranium
  dominates a small face.
- **Limbs** — 0.85 radial about a fitted axis, smooth ramp, **hands and feet left stock size**
  (slightly-big hands at 0.7 read as long bony fingers for free). The donor's rest is not a true
  T-pose: the arms slope **36.1° down**, and the arm axis was fitted to that, not assumed.
- **Nose** — 6 verts / 6 tris extruded wedge, root diamond buried 15 mm inside the face so its
  open ring never shows. 0.114 local long → **0.090 m absolute**, drooping **15.2°**.
- **Ears** — trapezoidal swept-back fin, 8 verts / 10 tris each, thin closed wedge (both sides
  face out, so backface culling cannot make them vanish). Span 0.475 local against a 0.254 skull
  — the tips nearly double the head's width and rise above the crown.

> Limb/leg selection is **mirrored-geometric, not dominant-bone**. The donor's dominant-bone
> assignment is asymmetric (LeftArm 12 verts vs RightArm 19) and would have thinned the two arms
> by different amounts. Also: `abs(x) >= 0.18` alone catches the FEET and TOES (|x| up to 0.23),
> which flipped the fitted arm axis 62° the wrong way on the first pass. Gate arms on `z > 1.05`.

## Texture — `assets/textures/units/gb_units_sheet.png`, **256 × 128, 25.2 kB**

Built by cropping a working sheet down to only the cells this unit samples. The other unit
sheets are 1.85–2.11 MB full-master copies, which already breaks the 1 MB embedded-texture law
on GLB export; this one is 74× under it. The crop is a pure **translation** per rect, so texel
density is bit-for-bit unchanged from the working layout.

**Sources are the Asset COllector masters only** (opened read-only, never written). Nothing was
taken from `hd_units_sheet.png` — that file was found today to contain the LIZARD face atlas
plus a mis-pasted orc patch.

### Cell rects on the shipped sheet

| content | source (master, px) | shipped rect (px) |
|---|---|---|
| arms + hands | `all skin sheets.png` §4 **ARM & HAND** row 6, x[1034,1056] y[481,548] | x[0,96] y[0,46] |
| neck ring | §4 **TORSO FRONT** row 6, x[920,974] y[481,548] | x[98,128] y[0,26] |
| skin swatch (repointed polys, nose, ears) | §4 **TORSO FRONT** row 6 | x[130,158] y[0,28] |
| spear shaft (wood) | `other armies textures.png` MISC row, crude round shield x[1198,1212] y[424,444] | x[160,180] y[0,22] |
| spear head (iron) | HELMETS row, steel helm cheek x[834,842] y[425,437] | x[182,202] y[0,22] |
| vest | ORC & GOBLIN set **10 NIGHT HOWLERS**, red colorway, x[1041,1070] y[220,259] | x[0,40] y[48,92] |
| breeches + bare shins/feet | Night Howlers pants x[1041,1070] y[258,298] · §4 **LEG & FOOT** row 6 x[1068,1091] | x[42,87] y[48,93] |
| face | **CHILD FACES 5×5** block, orc/goblin column, cell r1c2, x[1008,1036] y[744,767] | x[89,118] y[48,82] |

### §4 ORC & GOBLIN SKIN grid — measured with PIL, never eyeballed

Tone rows (y): 1 (61,139) · 2 (147,222) · 3 (230,306) · 4 (312,388) · 5 (395,470) · **6 (477,552)**
Columns (x): TORSO FRONT (920,974) · TORSO BACK (975,1029) · ARM & HAND (1034,1056) · LEG & FOOT (1068,1091)

**Re-measured independently 2026-08-18** by luminance run-detection on the master
(`tools/blender/units/goblin/measure_master.py`), rather than trusting the numbers above.
Detected rows (60,139) (146,222) (229,306) (312,388) (394,470) (476,552) — **every row within
1 px** of the recorded value. Two notes on the columns:

- TORSO FRONT and TORSO BACK have **no black gutter between them**; detection sees one run
  (920,1029). The split at 974/975 is a judgement call, not a measured edge. It is a good one —
  both halves are torso skin — but do not treat it as measured.
- ARM & HAND content actually **ends at x≈1050**, so the recorded crop to 1056 pulls ~6 columns
  of mostly-black padding. Checked on the shipped sheet and it does **not** survive: the
  recolour clamps its luminance gain at 0.18 of target and the tone solve lifts it again, so the
  arms island measures **0.0 % pixels below luminance 25** and has no dark band. Left as-is
  because tightening the crop would change the UVs of an approved unit for no visible gain.

Row 6 confirmed **the lightest of the six** (mean luminance 83.4, against row 1's 65.3) and the
most saturated (ARM & HAND blue channel 15.0, the lowest on the column). Note that by *hue
angle* row 6 is 48.3°, slightly less yellow than rows 2–3 at ~54°; "yellowest" in the build
notes means most saturated yellow-green, not the highest hue angle. Its job — a light, warm
greenskin that separates from the orc's dark war-green — it does.

**Row 6 taken for the goblin** — the yellowest of the six (ARM & HAND mean R 87.4 G 70.5 B 11.2
against row 1's 59.4/54.8/23.7). The orc is on a dark row of the same section.

Measured on the finished three-way render (not on the sheets): goblin skin hue **48.0°**,
saturation 0.40 · orc skin hue **80.1°**, saturation 0.20 → **32.0° of hue separation** and 2×
the saturation, at matched luminance. The two horde bodies separate by hue as well as by size.

### CHILD FACES grid

Cell (r,c) = x[841 + 78.3·c, 887 + 78.3·c] y[715 + 23·r, 738 + 23·r]. Cell **r1 c2** chosen —
clean green, heavy brow, snub nose, tusklets. Only the **skull core** x[1008,1036] is cropped:
the painted ear fins are excluded because the ears are MODELLED and would double up. A thin
band of plain skin sits above the face in the tile for the domed forehead.

**Verified before committing** that the cell sampled is genuinely a greenskin face, not a
lizard or human cell.

### TONE-MATCH LAW — every exposed surface solved onto one reference

Every skin crop is gain-solved onto a single reference (ARM & HAND row 6, mean 154.7/164.6/61.2),
and the comparison is **skin pixels vs skin pixels** — eye sockets, nostrils, mouth shadow and
the black padding around each master cell are excluded by a luminance percentile first.
Comparing whole-cell means put the delta 11–12 per channel out on the first pass.

| exposed surface | delta vs face-cell skin, per channel | max abs | |
|---|---|---|---|
| arms + hands | (+1.01, +1.09, +0.71) | 1.09 | PASS |
| neck | (−0.41, −0.37, −0.15) | 0.41 | PASS |
| skin swatch (nose, ears, repointed polys) | (−0.15, −0.09, −0.01) | 0.15 | PASS |
| bare shins + feet | (+0.28, +0.32, +0.06) | 0.32 | PASS |

**Worst delta anywhere on exposed skin: 1.09 / 255 per channel**, against the ~2 budget.
Re-measured 2026-08-18 straight off the shipped PNG in PIL (`sheet_stats.py`), independently of
the build script that produced it — same numbers to two decimals.

> Trap when re-measuring: the shins are the **lower part** of the breeches island, not the whole
> of it. The knee line sits at compact y = 71 (working-frame y 336 inside old rect y[313,358]).
> Sampling from y 79 pulls eight rows of dark breeches into the "skin" mean and reports a −9.7
> per-channel FAIL on a sheet that is fine. The seam is visible in the data — the row
> dark-fraction profile drops 99 % → 0 % between rows 22 and 23 — so measure it, do not eyeball
> the knee.

### Value / internal contrast

Answering the "near-black muddy mass at distance" note. Mean luminance:
**arms 89.2 · vest 79.2 · breeches 36.5 · shins 88.1**. Three tiers, with a light region at the
top (head, arms) AND a second light region at the bottom (bare shins and feet), separated by the
dark breeches. Squint-tested against the human and the orc at **96 / 64 / 44 px** — he does not
collapse; the yellow-green head and the warm torso stay legible at 44 px.

**Before/after, measured** (`tools/blender/units/goblin/sheet_stats.py`). The "before" is the
failure this pass exists to escape — PSX-NPC-pipeline FAILURE MODE 8, a flat colour with a
little noise, which reads as a grey mannequin. There was no earlier goblin sheet on disk to
diff against, so the counterfactual is constructed explicitly: the same `GOB_GREEN`
(124, 137, 68) as a flat fill, and again with ±6 per-channel noise, over the same pixel count.

| region | painted std | flat fill std | flat + noise std | painted p5–p95 span |
|---|---|---|---|---|
| arms + hands | **47.81** | 0.00 | 4.06 | 145.6 |
| bare shins + feet | **47.55** | 0.00 | 3.88 | 137.7 |
| face | **51.98** | 0.00 | 3.96 | 137.2 |

**~12× the value structure of a flat-fill-plus-noise body**, and a p5–p95 luminance span over
half the full range on every exposed-skin region. That is the skin sheet earning its place.

Per-region statistics on the shipped sheet, for drift detection:

| region | mean RGB | lum | std | RMS contrast | dark (<25) | hue | sat |
|---|---|---|---|---|---|---|---|
| arms+hands | 108.1 115.4 44.0 | 105.1 | 47.8 | 0.455 | 0.0 % | 66.2° | 0.62 |
| neck | 113.9 121.4 44.6 | 110.4 | 40.6 | 0.368 | 0.0 % | 65.9° | 0.63 |
| skin swatch | 113.9 121.4 44.6 | 110.4 | 40.8 | 0.369 | 0.0 % | 65.9° | 0.63 |
| face | 101.8 108.6 40.0 | 98.7 | 50.2 | 0.508 | 0.0 % | 66.0° | 0.63 |
| vest | 111.0 74.2 52.5 | 82.7 | 52.1 | 0.630 | 18.9 % | 22.2° | 0.53 |
| breeches+shins | 78.5 73.4 33.1 | 70.4 | 50.4 | 0.716 | 19.0 % | 53.3° | 0.58 |
| spear shaft (wood) | 109.4 88.1 63.1 | 91.6 | 41.5 | 0.453 | 2.0 % | 32.4° | 0.42 |
| spear head (iron) | 97.1 90.5 78.1 | 91.0 | 65.2 | 0.716 | 18.2 % | 39.2° | 0.20 |

Every exposed-skin region is **0.0 % dark pixels** — no black padding leaked in from the master
cells. Iron is the only near-neutral region (saturation 0.20), so it reads as metal beside skin.

### Degenerate UVs

**0 degenerate-UV polys on every mesh.** The 14 the donor still carried (the neck/upper-chest
ring, collapsed onto a single face-cell texel) were given a real cylindrical island on the green
skin swatch. The nose/ears object carries 22 distinct UV coordinates — not a single texel.

## Weapon

`crude_spear.glb` from `Asset COllector/armory/exports/horde/`. Chosen over `goblin_shortbow`:
the donor is the spearman, the horde roster puts goblin spear chaff on this body, and a spear
reads in a static lineup where a bow does not.

- **Bone-parented** to `mixamorig:RightHand` by field + matrix. `bpy.ops.object.parent_set`
  poll-fails over the MCP bridge (RECIPE §2); setting `parent` / `parent_type` / `parent_bone`
  plus `matrix_basis` is deterministic and works headless. **No armature modifier** (FAILURE MODE 7).
- Shaft cross-section thickened **1.55×** on a smoothstep ramp over local radius 0.016→0.024,
  so only the shaft fattens (length untouched). The head (r up to 0.034) and the butt are left
  alone — fattening those turned the point into a blob. At 0.063 m across the shaft was a
  hairline once the man is 1.33 m tall.
- Its two GLB materials (`wpn_crude_iron`, `wpn_wood_dark`) were dropped and its polys re-UV'd
  onto the sheet's wood/iron swatches, so the whole man is **one material, one image**.
- **2.026 m tall in world = 1.53× the goblin's height**, against the human's 2.25 m spear at
  1.25×. Deliberately oversized — on-genre for a goblin — and left for Caleb's eye.

## Clips held in this file

`CLIP_walk` (universal/walking), `CLIP_idle` (breathing_idle),
`CLIP_attack` (bayonet_stab spear-thrust stand-in), `CLIP_scurry` (goblin/crouched_run_scurry).
Fake-user flagged. Hips location fcurves rescaled ×0.010022 (the source rig is in centimetres).

> Blender 5 actions are **slotted**: `action.fcurves` no longer exists. They live under
> `action.layers[].strips[].channelbags[].fcurves`, and an action needs a slot bound to
> `animation_data.action_slot` or nothing plays.

## Gates — all pass

Weights sum 1.0000 min and max · 0 unweighted · 0 orphan vertex groups · 0 degenerate-UV polys ·
all UVs inside 0–1 · one material `gb_units_mat`, `Closest` interpolation, specular 0 ·
image packed AND on disk (packed-vs-disk mean absolute difference **0.000**) · no `.00x` name
collisions · no stray meshes · 41 bones · armature scale 0.7 · pose channels identity ·
human donor mesh hash unchanged · sheet **25 202 B**, 40× under the 1 MB embedded-texture law.

Re-confirmed 2026-08-18 on the file as it sits on disk, by `inspect_unit_state.py` and
`verify_spear_texels.py`, not from the build log. 63 of 63 gate keys reproduce.

## Re-running the build — and the one thing you must not do

Scripts live in **`tools/blender/units/goblin/`** (lifted out of the scratchpad 2026-08-18 so
they survive the session).

```
python s5_sheet.py                       # composites _gb_work_sheet.png from the masters
blender -b human_empire_units.blend --python s1_build.py
blender -b goblin_units.blend --python s2_features.py     # nose + ears
blender -b goblin_units.blend --python s3_hunch.py
blender -b goblin_units.blend --python s4_clips.py
blender -b goblin_units.blend --python s6_uv_mat.py       # 1228x819 working frame
blender -b goblin_units.blend --python s7_spear.py        # MUST precede s6b
blender -b goblin_units.blend --python s6b_compact.py     # crops to 256x128, remaps ALL UVs
blender -b goblin_units.blend --python s9_gates.py
```

> **THE CHAIN IS NOT RE-ENTERABLE AT `s6_uv_mat.py`. It restarts at `s1_build.py` or not at
> all.** This is the ordering bug, stated exactly. `s6` works in the donor's 1228×819 UV frame
> and `s6b` then rewrites every UV into the shipped 256×128 frame. `s6` does **not** remap the
> body — it only repairs degenerate polys and the face object — so running it against an
> already-finished unit leaves the body's UVs in the compact frame while the material's image
> becomes 1228×819. Half the man then reads the wrong texels. The same applies to running
> `s7_spear.py` after `s6b_compact.py`: the spear's fresh UVs are authored in the 1228 frame
> and nothing afterwards moves them, so the weapon alone samples the wrong swatch.
>
> Both stages now carry a **guard on the image size**, which is the cheap tell — `gb_units_sheet`
> is absent on a fresh run, 1228×819 mid-chain, and 256×128 only once the UVs are compacted.
> Each aborts with the restart instruction instead of producing a mixed-frame unit.
> `s6b_compact.py` also now writes the sheet **after** the UV remap succeeds, not before, so a
> failed run can no longer leave a new sheet on disk beside UVs that never moved onto it.

### Verified end-to-end, 2026-08-18

The whole chain was re-run in order from `s1_build.py` into a scratch blend and compared
against the shipped files:

| check | result |
|---|---|
| `gb_spearman_body` UV hash | `36ba09ee…` — **identical** to shipped |
| `gb_spearman_face` UV hash | `55ad51a9…` — **identical** |
| `gb_spearman_spear` UV hash | `f2c33485…` — **identical** |
| `gb_units_sheet.png` | sha1 `6076e88b…`, 25 202 B — **byte-identical** |
| `s9_gates.py`, 63 gate keys | 1 difference: `spear_z_extent` 2.026 → 2.027 (float rounding) |
| `s5_sheet.py` rerun | working sheet **byte-identical**, so the sheet build is deterministic |

So the shipped unit is provably the product of the chain in the correct order. Both guards were
also confirmed to fire when deliberately mis-ordered.

### Spear texture, verified explicitly

`tools/blender/units/goblin/verify_spear_texels.py` re-imports `crude_spear.glb`, reads its
**own** `wpn_crude_iron` / `wpn_wood_dark` assignment per poly index, and checks the rect each
poly now samples on the packed sheet:

```
donor spear head  -> lands on spear head    60 polys  mean RGB [112.8 108.7  96.6]   OK
donor spear shaft -> lands on spear shaft   24 polys  mean RGB [117.5 101.3  80.3]   OK
VERDICT: PASS - every poly on its own swatch
```

Iron reads near-neutral (chroma spread 15.5), wood warm (40.7). Packed image vs the file on
disk: mean absolute difference **0.000**.

> Two ways this test lied before it was fixed, both worth knowing:
> **(1)** For an 8-bit image `Image.pixels` returns **sRGB bytes scaled to 0–1**, not linear
> light, even though `colorspace_settings.name` reads `'sRGB'`. "Correcting" it with a
> linear→sRGB encode shifted every sample ~20/channel and reported a false packed-vs-disk
> mismatch. Verified against a control image nobody had touched.
> **(2)** Classifying spear polys by geometry ("the head is the far end") reported wrong-swatch
> hits that were not real — the iron polys span the **whole** length, y −0.400 to 2.000, because
> the binding runs down the shaft. Only the donor's own material split answers the question.

## Renders

`goblin_renders/` — `gb_front` `gb_back` `gb_side` `gb_q34` `gb_head` at full size, each of
front/back/head also at `_p96` / `_p64` / `_p44`, and `_squint` tiles showing the three sizes
side by side at 4× nearest. Plus `lineup_trio_full` (goblin | human | orc) and that lineup at
`p96` / `p64` / `p44`. Regenerate with `render.py` then `squint.py`.

Value spread surviving the downscale (a grey mannequin collapses toward zero):

| shot | 96 px | 64 px | 44 px |
|---|---|---|---|
| front, luminance std | 39.00 | 34.95 | 30.97 |
| back, luminance std | 31.27 | 28.38 | 24.98 |
| head, luminance std | 48.86 | 47.34 | 44.62 |

At 44 px he is still three legible bands — yellow-green head, warm torso, dark breeches over
light shins.

## Open items for Caleb's eye

1. **Spear size.** 1.53× his height vs the human's 1.25×. On-genre oversized, but it is a taste
   call — `TARGET_LEN` in the spear stage is one number.
2. **Ear sweep.** They currently rise above the crown and read half ear, half horn at three
   quarters. Flatter/floppier is a one-line change if he wants less Warhammer, more Tolkien.
3. **Hue.** Goblin at hue 48° is a warm yellow-green. If the orc's final row lands warmer than
   the dark row it is on now, the 32° separation shrinks and this should be re-measured.
4. **No helmet.** Correct for chaff, but the HELMETS row of the ORC & GOBLIN column has crude
   spiked helms if he wants a sergeant/boss variant.
5. **Second and third goblin variants** (Skulkers set 9, Goblin Scrappers set 5, Crude Leathers
   set 0) are colorway swaps on the same body — cheap once he blesses this one.
