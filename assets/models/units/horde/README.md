# Horde units — fingerprint record

Per UNIT_BUILD_RECIPE §4a. Donor: `he_spearman_body` (human spearman), itself from `us_base_v3.blend`.

## or_bruiser (Orc Bruiser) — built 2026-08-18

| | |
|---|---|
| Counts (invariant) | **263 verts / 262 polys / 958 loops / 34 vgroups** — matches every race |
| Body tris | 434 (+6 tusks on a separate object) = **440** |
| Vertex hash | `52f5fec782ef2960af468e90ef1ef6686f8b65c4` |
| UV hash | `73a006a54988b3f8405f88e6726122262fdff52a` (diverged from `161af60b` — see below) |
| Donor vertex hash | `5038056055b392cf9dea6c8ac0e7936b01a37c46` (human, unchanged in this file) |
| Verts moved from donor | 231 / 263, max 132.5 mm |
| Rig | `PSXRig_orc`, 41 bones, `mixamorig:*` names untouched, **object scale 1.05** |
| Material / image | `hd_units_mat` / `hd_units_sheet` (1228×819, packed AND on disk) |
| Weights | sum 1.0000 min & max, 0 unweighted, 0 orphan groups |
| Standing height | 1.871 m (human 1.800). Shoulder-mass width ratio **1.336×** the human |

### UV divergence — deliberate
The bit-identical UV gate (`161af60b`) was a proof instrument and has served its purpose. The orc's
arms (both upper arm, forearm, hand, fingers) and neck-base ring were given **real cylindrical
islands** on a green ARM & HAND strip, replacing the donor's ~70 degenerate single-texel polys.
**Degenerate-UV polys: 0.** Torso / legs / face keep the donor layout.

### Rest pose — hunch is BAKED, not a bone-only edit
Spine +8°, Spine1 +6°, Spine2 +4° (18° cumulative), Neck −6°, Head −4°, both shoulders +5°
forward/down. Local X pitch only; rolls untouched. Applied as **pose → bake deformed mesh into
mesh data → Apply Pose as Rest Pose**. A bone-only rest edit does NOT work — see the gate below.

### Texture sheet map (`hd_units_sheet.png`, copy of `other armies textures.png`)
Composited into the pixel rects the donor UVs already sample. Overwrites part of the **lizard**
column, which is unused by horde units (the lizard race gets its own sheet copy).

| Rect (px) | Content | Source |
|---|---|---|
| x[44,85] y[271,299] | torso/vest | set **1 IRON SPIKE** vest, gamma 0.78 |
| x[44,85] y[299,356] | hips/legs/feet | set **1 IRON SPIKE** pants, gamma 0.78 |
| x[50,75] y[592,622] | face | orc adult atlas cell (1101,526), **recoloured green** |
| x[92,116] y[271,340] | bare arm skin | `all skin sheets.png` §4 ORC & GOBLIN ARM & HAND, recoloured green |
| x[92,102] y[345,355] | tusk ivory | §3 AGED IVORY |

**TONE-MATCH LAW:** arm-strip mean vs face-cell mean = **(−0.14, −0.07, −0.09)** per channel.
Orc green target `(84, 107, 60)` — the sheet's own orc cells are olive (R>G), recoloured under
Caleb's "the sheet dictates nothing" ruling.

---

## BODY-SKINS PASS + TUSK FIX — 2026-08-18 evening

Verified `build_unit.py -- verify 4_orc_bruiser.json` **15/15 PASS**
(was 13/15: he was the only reason the roster gate was red).

Current hashes, after this pass: **vhash `bc91f049`** · **uvhash `36b2bb0b`**
(was `44963da9`; the only UV change is the 12 head-side polys, below).
Sheet is now **1228×903**, not 819 — the earlier line in this file is stale.

### 1. He was wearing recoloured human clothing, and it read as a black mass

Measured with the corrected luminance instrument (the old one double-applied an
sRGB transfer and every number this project printed was wrong the same way):

| | before | after | gate |
|---|---|---|---|
| body-texel mean L | **73.4** | **111.9** | ≥ 74.1 |
| fraction below L40 | **0.307** | **0.065** | ≤ 0.202 |
| light/dark spread | 120.3 | 158.8 | ≥ 60 |

He now goes bare-chested in a hide kilt, painted from `all skin sheets.png` §4:

| rect (px, PIL top-left) | size | cell | tone |
|---|---|---|---|
| (47,269)-(84,312) | 37×43 | §4 ORC **TORSO FRONT v3** | skin |
| (92,272)-(117,341) | 25×69 | §4 ORC **ARM & HAND v3** + WARPAINT WHITE band | skin |
| (44,313)-(63,357) | 19×44 | §4 ORC **LEG & FOOT v3** | skin |
| (65,313)-(86,357) | 21×44 | §4 ORC **LEG & FOOT v3**, u mirrored | skin |
| (47,298)-(84,312) | 37×14 | §4 ORC **STITCHED SCAR HIDE v3** | kilt |
| (44,313)-(63,324) / (65,313)-(86,324) | 19×11 / 21×11 | same | kilt |
| (150,300)-(176,338) | 26×38 | §4 ORC TORSO BACK v3 | **new head-side patch** |
| face — **NOT TOUCHED** | (60,837)-(101,878) | orc face atlas | — |
| tusk ivory — not touched | (93,346)-(101,354) | §3 AGED IVORY | — |

**ROW v3 is the orc's row.** After a tone-match gain the row no longer controls
lightness (a gain preserves ratios), so what it still controls is HUE: v3 is the
greenest §4 row (hue 54.0°, blue 36.9/255) and the goblin is on the yellower
v5/v6 (hue 48.5/46.8, blue 17.5/11.8). The two horde bodies separate by hue.

**TONE-MATCH LAW: every skin rect lands on (123.3, 126.0, 80.7), max channel
delta 0.03** — his own face cell's painted mean. Contrast after: torso 3.95,
limbs 2.84, legs 2.74/2.77 (all were 3.3–4.1 on *clothing*, which is not the
same surface). The kilt is deliberately NOT tone-matched to skin: target is
face × (0.55, 0.42, 0.38) = (67.8, 52.9, 30.7), a dark leather.

**Estimator note.** The human was matched to a *bright-half* face estimator,
which reads 179.7/186.7/118.6 here — 45 % above the orc's face's actual painted
mean, because the human's face sits under a helmet brim and the orc's is fully
lit. Chasing it clipped the highlights and the gain could not converge (mean
landed 21/255 short). The orc is matched face-painted-mean to body-painted-mean,
like with like. `skin_lib.tone_match` now iterates the gain against the clipped
result so this fails loudly instead of silently.

The islands are **two-sided planar projections, not cylinders** — poly 30
(front normal) and poly 31 (back normal) occupy the same texels, u 56.5–65.5.
So front and back necessarily wear the same art, and `skin_lib.flat_strip` (new)
is the correct op. Folding a cell onto that layout puts the chest on the flank.

### 2. Tusks — Caleb: *"they don't look like they are coming out of the mouth"*

His mouth exists only in pixels, so the tusks had been placed from geometry and
landed on the jaw silhouette. The mouth was found by rendering the head under a
**calibrated ortho front camera** (`probe_head_render_map.py`, 0.26 m over
512 px = 0.5078 mm/px) and reading the feature back as arithmetic — not by
inverting the UV map, which is ambiguous here (the face island is a trapezoid
and the painted art does not fill it symmetrically).

| | measured |
|---|---|
| painted mouth, dark band | z **1.6589 – 1.6711**, centre 1.665 |
| painted mouth width | x 1.4535 – 1.5465 = centre **± 46 mm** |
| OLD tusk roots | x ±42–62 mm, z 1.617 — outboard of the mouth, 48 mm below its line |
| NEW roots | x ±34 mm, z 1.631/1.634, **24 mm behind the face surface** |
| NEW **emergence** (where it breaks the surface) | R (1.5406, −0.2430, 1.6646) = 40.6 mm off centre · L (1.4605, −0.2435, 1.6676) = 39.5 mm — **both inside the painted mouth** |
| root verts | all six **inside** the head shell, 4.2 – 16.5 mm clear |
| tips | outside by 35.7 / 40.3 mm |
| length | R **123.5 mm**, L **114.3 mm** |
| up-sweep | 48.1° / 48.0° · outward splay **12.3° / 10.0°** |

**The lesson worth keeping: a tusk rooted deep behind the face does not emerge
where it is rooted.** The first corrected attempt put the roots exactly on the
mouth line, buried 32 mm, and still read as cheek spikes because the axis broke
the surface 33 mm higher up. `fix_orc_tusks.py` now walks the axis, finds the
inside→outside flip, and **asserts the emergence point lands in the painted
mouth**. Roots sit just below the mouth line — the lower jaw, where a boar's
tusks actually grow.

**Left and right are deliberately different (9 mm of length, 2.3° of splay).
Never run a symmetry pass on `or_bruiser_tusks`.**

### 3. Head sides — horizontal banding

12 side polys shared an 8×35 island: 16.8 mm × 6.1 mm per texel, 2.7:1
anisotropy, so every texel was a wide streak. Re-projected planar along ±X onto
a new 26×38 patch → **6.5 × 6.0 mm/texel**. Exactly 12 polys moved, 0 degenerate,
front face untouched. The target patch was asserted against live UV coverage,
not against how dark its pixels looked — the sheet has no unpainted 26×38 rect
left anywhere.

### 4. Sheet: 1.97 MB → 0.025 MB, no UV moved

`shrink_unit_sheet.py` keeps the canvas and blanks every texel no mesh samples
(0.80 % of it is sampled), so no coordinate shifts. RGBA→RGB, alpha was
uniformly 255. Blend 5.20 MB → **1.13 MB**. Under the 1 MB texture-budget law.
Pre-mask sheet at `production/skin_pass/sheet_backups/hd_units_sheet_full_premask.png`;
the pristine `.orig` provenance file is untouched.

### Open / judgement calls for Caleb
* He is **brighter than the human** (body mean 111.9 vs 90.0). That is what
  matching his own face demands — his face art is painted much brighter than the
  human's. Flagged, not hidden; his eye outranks the gate.
* The **hide kilt** is a design decision, not a measurement: stripping the tunic
  left an unbroken 1.7 m column of one green.
* Warpaint reads as a pale band across the lower forearms. It cannot be one-armed
  in UV — left and right share those texels.

### Clips held in this file
`CLIP_walk` (Mutant Walking), `CLIP_idle` (Mutant Idle), `CLIP_attack` (Mutant Swiping), fake-user
flagged. Hips location fcurves rescaled ×0.010022 (source rig is in cm, ours in metres).
