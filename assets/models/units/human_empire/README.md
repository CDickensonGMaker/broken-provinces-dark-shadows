# Human Empire units — the roster

`human_empire_units.blend` · **8 units**, `build_unit.py -- gates-all` **ROSTER GATE: PASS
(12 units, 391 checks)** across all four race blends, 2026-08-19.

Sections 1–6 are the CLONE CONTRACT (the spearman blueprint, unchanged). Section 7 is the
roster built from it. **Section 8 is the armour pass** — the headline change of 2026-08-19.

---

## 0. The roster

Every unit is the same 434-tri body on the same 41-bone rig, wearing a different garment cell,
a different face, a differently edited helm, different gear and **its own armour tier**.
`verify` result is per unit.

| # | unit | gate | tier | helm (124 tris) | weapon(s) | garment cell | face cell | total tris | vhash | uvhash | x |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **spearman** | 22/22 | — | kettle hat (donor) | spear 2.25 m (own, on-sheet) | `set8_cw0` cream gambeson | `face_r0_c0` | **608** | `e1409081` | `4d5bdf63` | 0.0 |
| 2 | **swordsman** | 52/52 | **t3** | nasal helm + coif | `arming_sword` 0.99 m | `set3_cw1` red livery | `face_r0_c26` | **808** | `e1409081` | `e2d5854d` | 2.2 |
| 3 | **sword & shield** | 60/60 | **t4** | nasal helm + coif | `arming_sword` + `heater_shield` 0.703 m | `set8_cw4` blue hose | `face_r1_c12` | **895** | `e1409081` | `f469468e` | 4.4 |
| 4 | **archer** | 42/42 | **t2** | coif, no brim | `longbow` 1.85 m | `set2_cw1` cream-tan | `face_r1_c17` | **824** | `e1409081` | `3d464496` | 6.6 |
| 5 | **crossbowman** | 42/42 | **t2** | coif, crown +8 % | `crossbow` 0.70 m | `set10_cw3` olive jerkin | `face_r0_c22` | **848** | `e1409081` | `4dee533f` | 8.8 |
| 6 | **musketeer** | 32/32 | **corselet** | broad-brim morion + comb | `musket` 1.455 m | `set13_cw2` green merchant coat | `face_r4_c36` | **745** | `e1409081` | `a6e16122` | 11.0 |
| 7 | **siege crew** | 24/24 | **t1** | kettle hat (donor) | **none — hands empty** | `set1_cw1` patched smock | `face_r3_c26` | **574** | `e1409081` | `392eaf11` | 13.2 |
| 8 | **spearman (armoured)** | 40/40 | **t2** | kettle hat (donor) | spear 2.25 m | *inherits unit 1 exactly* | *inherits* | **688** | `e1409081` | `4d5bdf63` | 15.4 |

**The vertex hash is identical on all eight.** That is the fingerprint law working: the body is
bit-identical, the UV hash is what a variant moves, and any future divergence is one `gates-all`
away from being loud. Objects are named `he_<unit>_{body,helm,<weapon>,<armour piece>}` on
`PSXRig_<unit>`; position is on the ARMATURE OBJECT (`x` above), never in vertex data.

**Unit 8 is a comparison figure, not a replacement.** Caleb approved the bare spearman, so the
armoured version is a separate object set standing beside him: same body, same UVs (`uvhash`
`4d5bdf63`, identical to unit 1), same garment cell, same face, same helm, same spear, plus the
t2 set. Unit 1 was not edited at all. **Which of the two ships is Caleb's call.**

Renders: `production/human_roster.png` — three-quarter (40° azimuth, **20° elevation**, the RTS
angle) over front, plus the 44 px squint strip.

## 0a. How to rebuild the whole roster from nothing

```
python  tools/blender/units/build_human_sheet_cells.py            # measure the master's grid
blender -b --factory-startup --python tools/blender/units/probe_clothing_footprint.py
python  tools/blender/units/compose_human_sheet.py                # master + 7 skin strips + value lift
blender -b --factory-startup --python tools/blender/units/build_unit.py -- build <cfg>   # x6
blender -b --factory-startup --python tools/blender/units/shrink_unit_sheet.py -- \
        assets/textures/units/human_units_sheet.png <5 blends> --keep <21 rects>
blender -b --factory-startup --python tools/blender/units/repack_sheet.py -- ...
blender -b --factory-startup --python tools/blender/units/build_unit.py -- gates-all
blender -b --factory-startup --python tools/blender/units/render_roster.py -- human production/human_roster.png
```

`build` refuses to save if a gate fails, and it removes a previous attempt at the same unit
first, so every step is re-runnable against the family file it writes into.

---

Everything below is MEASURED, not remembered. A roster variant that reproduces these numbers
is a sibling; one that does not has drifted and the gates will say so.

---

## 1. The clone contract — `he_spearman_body`

| | value |
|---|---|
| fingerprint (verts/polys/loops/vgroups) | **263 / 262 / 958 / 34** |
| vertex hash (`unit_lib.vhash`) | **`e1409081`** |
| UV hash (`unit_lib.uvhash`) | **`4d5bdf63`** (unchanged by the skin pass — texels were repainted, no UV moved) |
| tris | **434** (whole man 608: 434 body + 124 kettle helm + 50 spear) |
| raw X span | **1.6111** (T-pose arm span) |
| raw Z range | −0.0001 … 1.7999 |
| weights | sum 1.0000 min AND max · 0 unweighted · 0 orphan groups |
| material | **`he_units_mat`** — Principled, spec 0.00 / rough 1.00 / metal 0.00, `DITHERED` |
| image | **`human_units_sheet`** 1228×819, `Closest`, packed **and** on disk |
| sheet path | `assets/textures/units/human_units_sheet.png` |

`he_spearman_body` is ALSO copied into `horde_units.blend`, `goblin_units.blend`,
`lizardmen_units.blend` and `undead_army_units.blend` as a scale reference. **A UV edit here has
to be pushed to all four** (`sync_uv.py`) — which is why the skin pass repainted texels under an
unchanged wrap instead. Repainting improves every copy at once and cannot desync anything.

## 2. Rig and gear — reproduce exactly

* `PSXRig_spearman`: **41 bones**, `mixamorig:*` **COLON** naming in-blend, object scale **1.0**,
  location (0,0,0), `pose_position = 'POSE'`.
* Body is parented to the rig at OBJECT level and deformed by an `ARMATURE` modifier. Nothing else.
* Gear is **bone-parented by matrix, with NO armature modifier** (`bpy.ops.object.parent_set`
  poll-fails headless/over MCP; and a modifier plus a bone parent is the double-transform shear):

  ```
  obj.matrix_basis = (arm.matrix_world @ pose_bone.matrix
                      @ Matrix.Translation((0, bone.length, 0))).inverted() @ world
  ```

| object | tris | parent bone | `matrix_basis` translation | world |
|---|---|---|---|---|
| `he_spearman_helm` | 124 | `mixamorig:Head` | (0.0, −0.1206, 0.0072) | (0.0, −0.02, 1.678) |
| `he_spearman_spear` | 50 | `mixamorig:RightHand` | (0.4023, 0.5315, 0.8942) | (−0.6384, 0.0141, 0.0) |

Spear length **2.25 m** (footman's spear — 15th-c pikes at 3.5–5.5 m read absurd on an RTS unit).
Helmet by tier per `UNIT_BUILD_RECIPE.md` §4c; the spearman wears the kettle hat.

## 3. Texture footprint — every rect this unit samples

Pixel rects on the 1228×819 sheet, **PIL convention (top-left origin, x0,y0,x1,y1)**. Blender's
`image.pixels` row 0 is the BOTTOM; convert with `y_px = (1 − v) · h`.

| surface | rect | size | source |
|---|---|---|---|
| face (head island) | (49, 591)–(76, 622) | 27×31 | human sheet face cell — **approved, do not re-unwrap** |
| hair mass (scalp island) | (67, 597)–(76, 619) | 9×22 | cylindrical unwrap of the 14 scalp polys onto the cell's hair |
| **forearm + hand, left** | (41, 700)–(133, 743) | 92×43 | §1 HUMAN SKIN **ARM & HAND row v3**, folded |
| **forearm + hand, right** | (44, 701)–(135, 743) | 91×42 | same painted strip |
| painted strip rect (what the script writes) | (40, 700)–(136, 744) | 96×44 | `apply_skin_human.py` `ARM_PX` |
| **neck / collar** | (151, 700)–(178, 723) | 27×23 | §1 HUMAN **TORSO FRONT v3**, top 10.5 % (neck+clavicle), folded |
| painted neck rect | (150, 700)–(182, 724) | 32×24 | `apply_skin_human.py` `NECK_PX` |
| tunic (torso + upper arm) | (47, 270)–(83, 311) | 36×41 | human clothing sheet — **unchanged by the skin pass** |
| tunic flank strip | (78, 280)–(83, 311) | 5×31 | clothing |
| hose + boot, left | (44, 314)–(62, 356) | 18×42 | clothing |
| hose + boot, right | (66, 314)–(85, 356) | 19×42 | clothing |
| kettle helm | (36, 506)–(51, 526) | 15×20 | steel |
| spear (shaft + head islands) | (43, 513)–(859, 532) | bbox | wood + steel |

Total sampled area across body + helm + spear = **10 345 texels = 1.03 % of the canvas.**

## 4. The body-skins pass (2026-08-18) — what changed and why

Caleb: *"we should be using the skin sheet for the skeletons and stuff… as well as good textures
for all the different races."*

The forearm/hand and neck islands were previously filled by `paint_human_arm_islands.py` with
`base_colour × sin(πu)^0.6` — one flat tone times a gradient, **p95/p5 = 1.94:1**. That is
psx-npc-pipeline FAILURE MODE 8, the grey-mannequin defect. They now carry the painted
musculature from `D:\Projects\Asset COllector\all skin sheets.png` §1 HUMAN SKIN.

**Tone row chosen by measurement, not by eye** (max channel delta of the cell's painted mean vs
this unit's own face-cell skin tone (118.4, 80.9, 51.3), n=375 texels):

| row | ARM & HAND painted mean | max Δ |
|---|---|---|
| v1 | (127.1, 88.2, 57.9) | 8.79 |
| v2 | (124.2, 85.3, 54.1) | 5.82 |
| **v3** | **(118.7, 80.5, 50.1)** | **1.15** ← chosen |
| v4 | (104.0, 64.4, 34.8) | 16.55 |
| v5 | (82.8, 49.8, 27.7) | 35.52 |
| v6 | (79.1, 45.8, 23.7) | 39.28 |

**HUMAN EMPIRE TONE ROW = §1 v3.** Every human variant uses it, or the roster stops matching.

Result, TONE-MATCH LAW:

| island | mean RGB | Δ vs face (max channel) | contrast p95/p5 | unique colours |
|---|---|---|---|---|
| arm+hand before | (117.8, 80.4, 50.8) | 0.57 | 1.94 → *(as first painted: flat)* | 613 |
| **arm+hand after** | **(118.3, 80.9, 51.3)** | **0.07** | **2.87** | **1 586** |
| **neck after** | **(118.4, 80.9, 51.3)** | **0.00** | **2.44** | 208 |

Tone gain applied to the master cell: (1.027, 1.037, 1.055) — **multiplicative on purpose**, a
gain preserves every ratio so the painted musculature and the contrast survive; an additive
offset would flatten it.

Skin contrast is deliberately ~2.9:1, not the 5:1 the undead bone gate wants. Real skin is a
low-contrast surface; the read comes from *structure* (forearm taper, knuckle shadow, the wrist
landmark) not from range. The wrist is landmarked, not assumed: the cell's own wrist sits at
0.573 of the painted cell and is mapped to 0.496 of the strip, which is where the model's hand
loops actually start (forearm loops stop at |x| 0.5362, hand loops start at 0.6446).

The human spearman has **no other exposed skin** — measured, not assumed: the torso, upper-arm
and leg islands all land on clothing cells. §1 TORSO FRONT/BACK and LEG & FOOT are therefore
*recorded here for bare-limbed variants* rather than applied to this man.

### §1 HUMAN SKIN master cell rects (all six rows, measured with PIL on the 1228×819 master)

| column | v1 | v2 | **v3** | v4 | v5 | v6 |
|---|---|---|---|---|---|---|
| TORSO FRONT | (18,59,76,139) | (18,144,76,222) | **(18,228,76,305)** | (18,311,76,387) | (18,394,76,469) | (19,476,76,552) |
| TORSO BACK | (76,59,136,139) | (76,144,136,222) | **(76,228,136,305)** | (76,311,135,387) | (76,394,135,469) | (76,476,133,552) |
| ARM & HAND | (146,60,170,137) | (146,144,170,221) | **(146,228,170,304)** | (146,311,170,386) | (146,394,170,468) | (146,476,169,551) |
| LEG & FOOT | (186,59,233,139) | (187,144,233,222) | **(187,228,233,305)** | (187,311,233,387) | (187,394,233,469) | (188,476,233,552) |

Painted means / contrast for v3: torso front (126.9, 83.7, 48.4) 2.99 · torso back (118.7, 77.5,
45.6) 2.63 · arm & hand (118.7, 80.5, 50.1) 2.79 · leg & foot (102.6, 67.9, 40.3) 3.20.
Means are over **painted texels only** (L > 25); the cells sit on black and including the
surround drags a mean 20–30 % dark, which makes a tone comparison compare two different things.

## 5. Sheet size — 1.86 MB → 0.028 MB, zero UV change

The 1 MB texture-budget law blocks GLB export. A literal crop was rejected: it renumbers every
texel and `he_spearman_body` is copied into four other blends, one of them owned by another agent
today. `shrink_unit_sheet.py` instead **keeps the canvas and blanks every texel no mesh samples**,
taking the union of coverage across *all five* blends that reference the sheet.

* coverage identical in all five files (262 body + 386 helm + 407 spear polys each)
* 1.86 MB → **0.028 MB** (1.5 %), saving **1.83 MB**; RGBA→RGB (alpha was uniformly 255)
* **proof it took nothing**: the full render sheet before and after is bit-identical, maxdiff 0
* blend 1.99 MB → **0.16 MB**

Full pre-mask sheet kept at `production/skin_pass/sheet_backups/human_units_sheet_full_premask.png`.
**New cells come from the READ-ONLY master in `Asset COllector`, composed into this sheet copy** —
never the reverse. Sourcing a master to patch a re-composited unit sheet is what painted the sheet
legend text "41280" across the orc's and the skeleton's chests on 2026-08-18.

## 6. Known debt

* **14 throat polys** sample three near-degenerate islands *inside the face cell* — (61,605)-(63,607)
  L116.8 (fine), (64,614)-(65,616) L41.5 and (64,614)-(66,615) L46.8 (**too dark for the face tone
  of L≈85**). The clean fix is repointing them onto the neck strip at (151,700)-(178,723), which is
  a UV edit and therefore needs `sync_uv.py` into four blends including one owned by another agent.
  Deferred deliberately, not missed. It is 14 of 262 polys, under the chin.
* The tunic and hose read as one mushy grey-beige mass at 44 px. That is the **clothing** sheet's
  problem, not the skin pass's, and it is the strongest remaining win on this figure.

## 7. Cloning a variant

1. Copy `configs/1_human_spearman.json`, set `derive_from: "1_human_spearman"`.
2. `build_unit.py -- build <cfg>` — it refuses to save if a gate fails.
3. Skin: nothing to do. The arm/neck strips are already painted and every variant inherits them
   through the shared UV wrap. Only a **bare-limbed** variant needs new work — take §1 v3
   TORSO/LEG cells, run them through `skin_lib.cylinder_strip`, gain-match to (118.4, 80.9, 51.3),
   paste into free sheet space, repoint that island, and sync the UV.
4. `render_unit_check.py` — full size answers "is the skin painted", the 96/64/44 strip answers
   "does it still read".
5. `build_unit.py -- gates-all` before calling it done.

---

## 7. The roster wave (2026-08-18 night) — what was built and what it cost

Caleb: *"i would try to make one race full unit roster at a time before moving to the next."*
Human Empire first, and deliberately **config-driven**: everything below is expressed in
`tools/blender/units/configs/*.json` and regenerated by script, because the same wave runs three
more times for undead, horde and lizardmen.

### 7.1 Per-unit texture footprint

Rects are PIL boxes (top-left origin) on the 1228×819 sheet. Every unit has its **own** painted
arm and neck strip; the garment and face cells come straight from the master's grid, measured by
`build_human_sheet_cells.py` (339 cells: 16 sets × 5 colourways, 7 × 37 = 259 faces).

| unit | face cell rect | arm strip | neck strip | garment cell rect | garment value lift |
|---|---|---|---|---|---|
| spearman | (49,591)-(76,622) | (40,700)-(136,744) | (150,700)-(182,724) | (43,268)-(92,359) | — (benchmark) |
| swordsman | (876,591)-(903,622) | (200,752)-(296,796) | (298,752)-(330,776) | (1012,268)-(1061,359) | γ 0.476, L34.6→91.2 |
| sword & shield | (431,623)-(458,654) | (340,752)-(436,796) | (438,752)-(470,776) | (1113,268)-(1162,359) | γ 0.361, L29.5→100.5 |
| archer | (590,623)-(617,654) | (480,752)-(576,796) | (578,752)-(610,776) | (755,268)-(804,359) | γ 0.582, L48.3→91.2 |
| crossbowman | (749,591)-(776,622) | (620,752)-(716,796) | (718,752)-(750,776) | (804,268)-(853,359) | γ 0.514, L40.0→91.2 |
| musketeer | (1195,720)-(1222,751) | (760,752)-(856,796) | (858,752)-(890,776) | (442,385)-(491,476) | γ 0.502, L36.7→91.1 |
| siege crew | (876,688)-(903,719) | (900,752)-(996,796) | (998,752)-(1030,776) | (141,268)-(190,359) | γ 0.540, L43.8→91.2 |

The six new arm/neck strips occupy **face atlas rows 5 and 6, x 200–1030**. Those faces are
consumed and unavailable; rows 0–4 (outside x 40–182, which the spearman's own strips already
ate) are what a later human unit picks from. The composer asserts this rather than trusting it —
a strip that would land on any unit's face or garment cell fails the build.

### 7.2 TONE-MATCH LAW, per unit — measured on the sheet PACKED IN THE BLEND

Face tone by `skin_lib.face_tone` (brighter 45 % of the cell, warm texels); strip tone by
`skin_lib.skin_mean` (L>25). Both over the whole rect, which is the population
`skin_lib.tone_match` solves the gain against.

| unit | face cell tone | arm strip | Δ max | neck strip | Δ max | arm contrast |
|---|---|---|---|---|---|---|
| spearman | (118.4, 80.9, 51.3) | (118.3, 80.9, 51.3) | **0.07** | (118.4, 80.9, 51.3) | **0.00** | 2.87 |
| swordsman | (114.9, 81.2, 53.8) | (114.5, 80.9, 53.4) | **0.38** | (114.5, 80.8, 53.4) | **0.39** | 2.88 |
| sword & shield | (114.5, 80.2, 52.0) | (114.3, 79.9, 51.6) | **0.35** | (114.2, 79.8, 51.6) | **0.39** | 2.87 |
| archer | (115.0, 83.8, 58.2) | (115.0, 83.7, 58.0) | **0.21** | (115.0, 83.7, 58.0) | **0.20** | 2.90 |
| crossbowman | (115.0, 82.0, 55.4) | (115.0, 81.9, 55.2) | **0.14** | (115.0, 81.9, 55.2) | **0.13** | 2.88 |
| musketeer | (140.7, 99.7, 68.9) | (140.2, 99.2, 68.4) | **0.51** | (140.2, 99.2, 68.3) | **0.52** | 2.97 |
| siege crew | (136.9, 103.5, 76.2) | (136.4, 103.0, 75.7) | **0.51** | (136.4, 103.0, 75.7) | **0.52** | 3.00 |

Ceiling is 2.0 per channel; the worst on the roster is 0.52. Contrast stays 2.87–3.00, well clear
of the 2.4 flat-mannequin floor (psx-npc-pipeline FAILURE MODE 8).

**Why per-unit strips exist at all**: only **3 of the atlas's 259 faces** sit within 2/channel of
the spearman's. A single shared strip forces either six identical men or a broken law. A strip is
4 224 texels; seven of them cost 0.6 % of the canvas and the mask discards the rest.

**Faces are chosen with a warmth floor of R−B ≥ 55.** `face_tone` takes the brighter warm half of
a cell, and on a white-bearded face that half IS the beard: `face_r2_c32` measures
(138.0, 112.8, 91.8), R−B 46 against an atlas norm near 62, and gain-matching arms to it paints
the man ashen hands — obedient to the law and wrong on the model. It was the first musketeer face
and it was replaced with `face_r4_c36`.

### 7.3 Body value, per unit (the dark-blob gate)

Measured on the packed sheet, area-weighted over the texels the mesh samples, head excluded.
Reference is the human benchmark, mean **89.1** / frac-below-L40 **0.162**; the gate is
mean ≥ 74.1 and frac ≤ 0.202.

| unit | body mean L | frac < L40 |
|---|---|---|
| spearman | 89.1 | 0.162 |
| swordsman | 89.5 | 0.122 |
| sword & shield | 97.6 | 0.158 |
| archer | 89.6 | 0.134 |
| crossbowman | 89.6 | 0.140 |
| musketeer | 91.8 | 0.075 |
| siege crew | 92.2 | 0.124 |

**Only 8 of the 40 garment cells in bands 2–3 clear this gate unaided, and every one of the eight
is cream or white.** Obeying the sheet would have shipped seven soldiers in the same off-white
smock. UNIT_BUILD_RECIPE §4b is Caleb's ruling that the sheet is a palette, not a constraint, so
each unit's cell is value-lifted into this sheet copy (the master is never written).

The lift went through three versions and only the third was right:

1. **Linear gain to a painted-cell mean.** Swordsman body L41.0 → L71.7, still failing: it lifted
   the tabard's lit face and left the near-black mail sleeves alone, and the flank and sleeve
   polys sample exactly those. Frac-below-L40 0.238 against a 0.202 ceiling.
2. **Gamma per channel, judged on the cell.** Value on target, but cell statistics do not predict
   the gate — two tabard colourways at an identical cell mean built out at 77.8 / 0.147 (pass)
   and 67.3 / 0.272 (fail). Fixed by `probe_clothing_footprint.py`: the 150 clothing polys' own
   area-weighted texel footprint, measured once with the gate's sampling scheme, predicts the
   built body to within 2.5 L and 0.03 of shadow fraction on all seven units. It is the same
   footprint for every unit because a variant's garment is a pure translation of one wrap.
3. **Gamma the LUMINANCE, scale the PIXEL.** A per-channel exponent crushes channel ratios, and
   ratio is saturation: at the exponents this needs (0.36–0.58) the red tabard came out salmon
   and the blue one pale grey — the roster's whole colour identity bleached, with value dead on
   target and no gate able to say so. Scaling a pixel's RGB by one scalar moves V and leaves H
   and S untouched. **Caught by looking at the render, not by a number.**

### 7.4 Gear — from the shared armory, unchanged

`D:\Projects\Asset COllector\armory\exports\human\*.glb`. Imported, the contact-sheet X offset
baked out, materials de-duplicated back onto their canonical names, bone-parented BY MATRIX with
no armature modifier. The armory is deliberately texture-free (flat Principled colours, zero
embedded images), so gear costs the texture budget nothing.

| unit | object | tris | length | bone | materials |
|---|---|---|---|---|---|
| swordsman | `he_swordsman_sword` | 84 | 0.9900 m | `mixamorig:RightHand` | steel / dark_steel / leather |
| sword & shield | `he_sword_shield_sword` | 84 | 0.9900 m | `mixamorig:RightHand` | steel / dark_steel / leather |
| sword & shield | `he_sword_shield_shield` | 60 | 0.7033 m | `mixamorig:LeftForeArm` | wood / shield_band |
| archer | `he_archer_longbow` | 186 | 1.8500 m | `mixamorig:LeftHand` | wood / string |
| crossbowman | `he_crossbowman_crossbow` | 210 | 0.7000 m | `mixamorig:RightHand` | wood / string |
| musketeer | `he_musketeer_musket` | 120 | 1.4550 m | `mixamorig:RightHand` | steel / dark_steel / wood |

House placement: the armory convention is business end **+Y**, edges ±X, up +Z, origin at the
hold point, so a weapon is rotated **+90° about X** to stand it vertically through the hand
exactly as the approved spear does, which also turns the blade's flat to camera — the wide read at
RTS distance. **The crossbow is the exception**: stood up, its prod and stock cross at the hand
and the silhouette reads as a crucifix, so it is carried level, muzzle forward (−Y). Weapon
lengths are the armory's own and are **not** rescaled; the gate asserts them.

### 7.5 Helmets — one donor, five silhouettes, 124 tris every time

RECIPE §4c: duplicate-and-edit the kettle hat, never a new model. Every op in
`unit_lib.edit_helm` moves vertices only, expressed in the DONOR's coordinates, so the tri count
is invariant and a re-run cannot double-apply.

| kind | ops | units |
|---|---|---|
| `kettle` | none — the donor | spearman, siege crew |
| `coif` | `skirt` r→0.098, drop −0.050 | archer; crossbowman (+ `crown_raise` ×1.08) |
| `nasal_coif` | `skirt`, `crown_raise` ×1.35, `nasal` (8 verts → y −0.115, z −0.105) | swordsman, sword & shield |
| `morion` | `brim_scale` ×1.12, `brim_sweep` lift 0.055, `crown_raise` ×1.25, `comb` lift 0.045 | musketeer |

**The coif must be OPEN AT THE FRONT.** Dropping the whole brim ring evenly turned the helm into a
balaclava: the coif reached world z 1.628 and the face island spans 1.559–1.785, so it covered two
thirds of the man's face and the first render came back with a featureless black head. The drop is
now scaled by azimuth — zero at the front (−Y is the front, `BODY_FRONT_AXIS`), full at the back —
which leaves the front rim at the donor's z=0, world 1.678, exactly the brow line a nasal helm's
rim sits on.

### 7.6 Sheet size

`compose_human_sheet.py` writes 1.652 MB pre-mask; `shrink_unit_sheet.py` across **all five**
blends that reference the sheet leaves **0.144 MB** — 8.7 %, saving 1.51 MB, an order of magnitude
under the 1 MB law. Coverage is 7.03 % of the canvas (70 675 texels), of which 67 588 are
genuinely sampled and 3 087 are protected by `--keep`. Blend: 0.36 MB.

**Why `--keep` exists.** The TONE-MATCH LAW is defined over a WHOLE face cell against a WHOLE
painted strip, and `tone_match` solves the gain against exactly those two populations. Blanking
the unsampled texels inside them moves both means and broke the gate on three roster units — and
on the approved spearman, whose skin pass is signed off at Δ 0.07 — **without one rendered texel
changing**. The mask-invariant repair (restricting both sides to sampled texels) measures a
different quantity and also failed the benchmark, at 2.93. A gate the accepted benchmark fails is
a mis-calibrated gate, so the law keeps its definition and the mask keeps its rects.

### 7.7 Known debt carried forward

* The **§6 throat polys** (14 of 262) are unchanged and now apply to all seven bodies.
* **Weapons are flat-colour** against textured men. That is the armory's deliberate design (no
  textures anywhere in it, which is why every GLB is 2.6–14 KB with zero embedded images), but the
  heater shield in particular reads as a plain tan pentagon next to a painted tabard. Fixing it
  means giving the armory a texture pipeline — an armory decision, not a roster one.
* The **spearman still carries his own 50-tri on-sheet spear**, not the armory's 84-tri 2.72 m
  one. He is the approved blueprint and was not touched. If the roster should be uniform on armory
  gear that is a one-line config change and a re-gate.
* **Face atlas rows 5–6 between x 200 and 1030 are gone**, overwritten by skin strips.
* Band 3 garment cells (sets 12–15) are drawn 2 px shorter than band 2's, so a band-3 garment
  (the musketeer's coat) registers exactly at the collar and loses 2 px at the hem.

---

## 8. The armour pass (2026-08-19)

Caleb: *"not everyones clothes are looking right… and no one really has on armor either."*

He was right on both, and the second was a gap, not an opinion: **163 armour pieces existed in
`D:\Projects\Asset COllector\armor\` and not one of them was on a unit.** A "swordsman in mail"
was a man in a painted red tabard.

### 8.1 Tier and pieces per unit

Every piece comes from the shared library unchanged. A config names only `race` + piece keys;
**tier, bone, tri count, material and the `oversized` flag are read from the library's own
`manifest.json` at build time and never typed into a config** — a hand-written list is a memory
test, and the pieces that ship wrong are by definition the ones nobody thought about.

| unit | tier | pieces (bone) | armour tris |
|---|---|---|---|
| siege crew | **t1** | `belt` (Spine) | **16** |
| archer | **t2** | `jerkin` (Spine1) · `belt` (Spine) · `bracer_l/r` (Left/RightForeArm) | **80** |
| crossbowman | **t2** | same | **80** |
| spearman (armoured) | **t2** | same | **80** |
| swordsman | **t3** | `mail_shirt` (Spine1) · `belt` (Spine) · `pauldron_l/r` (Left/RightArm) · `bracer_l/r` (ForeArm) | **166** |
| sword & shield | **t4** | `cuirass` (Spine1) · `gorget` (Neck) · `pauldron_l/r` (Arm) · `tasset` (Hips) · `greave_l/r` (Leg) | **193** |
| musketeer | **corselet** | `t4 cuirass` (Spine1) · `t4 gorget` (Neck) | **67** |

**The musketeer is a deliberate deviation.** The brief said t3 for the period seam and t3 is a
MAIL shirt — mail under a morion is two centuries out. The period-correct answer for a man with a
matchlock is the **corselet**: breast-and-back plus gorget over the coat, no limb armour. Those
are t4 pieces on the library's ladder but they are the *lightest* loadout that reads right on
him. **Open for Caleb** if the tier number matters more than the silhouette.

### 8.2 Attachment — one translation, nothing else

Every plate in the library is the body's own surface pushed out along its own normals, and each
piece was exported with its **origin on the attach bone's head**. So the whole placement is

```python
world = Matrix.Translation(rig.matrix_world @ rig.data.bones[bone].head_local)
bone_parent_by_matrix(piece, rig, bone, world)      # no armature modifier, ever
```

`unit_lib.place_armour` does exactly that and calls `view_layer.update()` first, which is what
makes it correct for a roster figure whose armature has just been moved along X. **Armour is
always separate objects** — merging it into the body would break 263/262/958/34, the law the
whole roster hangs on.

### 8.3 Verified on the posed roster figure, not inherited from the library

The library's own gate proved the fit **in the library's file**. `run_gates` re-measures it here,
per piece, against the EVALUATED body, signed by the body's surface normal, in world metres, with
a 0.20 m proximity filter:

| | result |
|---|---|
| pieces attached across the roster | **28**, on 7 units (the library holds 35 human pieces; t5 and `t1_loinwrap` are unused) |
| vertices inside a body | **0**, on every piece |
| every armour vertex within 200 mm of the body | **yes** — nothing floats off |
| measured standoff, fitted pieces | 7.8 mm (belt) – 16.9 mm (gorget) |
| measured standoff, deliberately proud | mail shirt 24.6, pauldrons 22.5–31.9 mm (`oversized` in the manifest) |
| tri count vs the library manifest | exact match on all 28 |

A dry run of the same test across **all 35** human pieces on this body, before any of them was
committed to a unit, returned **0/35 with a vertex inside** and every vertex within 200 mm — so the
placement rule is proven for the tiers this roster does not yet use.

The float half of the gate is exempted **only** by the library's own `oversized` flag, so a piece
cannot become exempt by being renamed.

### 8.4 THE HELM CONFLICT — decided by rendering it

The roster carries 124-tri helms that are vertex edits of one kettle-hat donor and are TEXTURED
off the unit sheet. The library carries its own helms at 36–52 tris, flat-coloured. Both cannot
ship, so all three were rendered on the same head at front / three-quarter / side:

| | verdict |
|---|---|
| **A · roster `nasal_coif`, 124 tris, textured** | **SHIPS.** Domed crown, brow rim, nasal bar, coif skirt down the neck, face reads from every angle |
| B · library `t4_sallet`, 52 tris, flat | a flat-sided **box with a slot**; from the side it is a cube with a visible gap at the neck |
| C · library `t2_kettle_hat`, 36 tris, flat | a wide flat disc over a black void — **the face never reads** |

**Roster helms on every unit; no library helm ships.** The library's own README predicted this
("helms are the weakest read… angular caps rather than shaped headgear"), and this is the render
that confirms it. If the library ever rebuilds its helms at a higher budget the choice is worth
re-taking — until then this is settled, with evidence.

### 8.5 The armour palette had to be re-toned for this roster

The library is deliberately texture-free (17 flat `arm_*` materials, zero images — which is why
every GLB is 2.6–14 KB and it costs the texture budget nothing). Its palette was authored and
reviewed **against a flat grey stage body**, so nothing in that process could catch how it sits on
a painted man. Measured on the first armoured render, sRGB luminance:

| material | as shipped by the library | re-toned here | the roster's body benchmark |
|---|---|---|---|
| `arm_steel` | **194.5** | **130.0** | 89.1 |
| `arm_mail` | 158.3 | 105.0 | |
| `arm_leather` | 127.7 | 92.0 | |
| `arm_leather_dk` | 98.3 | 74.0 | |

At 2.2× the value of everything it is worn over, a 48-tri cuirass stopped being armour and became
a blank white slab stuck to a chest — it was the loudest thing on every figure and it flattened
the two units whose clothing had just been fixed. `tools/blender/units/tone_armour_materials.py`
solves **one scalar per material on the linear base colour** to an absolute sRGB target (one
scalar moves V and leaves H and S alone — the lesson the garment lift paid for), writes
`diffuse_color` to match because Workbench reads the viewport colour for an untextured slot, and
is idempotent: a second run reports scale 1.000.

**This edits the roster's copy of the materials, not the read-only library.** The proper home for
these numbers is the library itself, or the shared armoury atlas the weapons pass is deciding on —
see §8.7.

### 8.6 Rebuilding the armour

Nothing new to run. `build_unit.py -- build <cfg>` does clothes, helm, gear **and** armour in one
pass and refuses to save if any gate fails. After a rebuild, re-run the palette tone (it is
absolute, so running it twice is free):

```
blender -b --factory-startup --python tools/blender/units/tone_armour_materials.py -- \
        assets/models/units/human_empire/human_empire_units.blend
```

### 8.7 Debt this pass leaves

* **The armour is untextured against textured men.** That is the library's deliberate design, not
  a defect in this pass, and the re-tone above makes it sit correctly in value — but a flat plate
  next to a painted gambeson is still the weakest read on the figure. The fix is the shared
  armoury texture approach the weapons agent is deciding this session; **extend theirs, do not
  build a second texture pipeline.** When it lands, `tone_armour_materials.py` becomes obsolete
  and its targets become the atlas's value spec.
* **The re-tone lives in the unit blend, so it is per-blend.** The undead, horde and lizard
  rosters will each need it when they get armour. Push the numbers upstream into the library the
  first time a second race is armoured, rather than copying the tool's table around.
* **Bracers barely read at RTS distance** — leather at L92 on a bare arm at ~L100 is a faint band.
  They are correct and they cost 24 tris a man; whether they earn it is a taste call.
* **Tri counts rose.** Sword & shield is now **895** against a 702 baseline, and the growth is
  mostly the 144-tri sword+shield pair, not the 193 tris of plate. If a hard ceiling is wanted for
  the elite line unit, the cheapest 90 tris are the two greaves (28) and the tasset (18) plus
  dropping one pauldron detail — but the greaves are what makes him read as armoured at 44 px.
* **`t1_loinwrap` and every t5 piece are unused.** t5 (tabard, cloak, great helm, gold gorget) is
  the champion/hero tier and there is no hero unit on this roster yet; it is ready when there is.

---

## 9. The clothing pass (2026-08-19) — four garment cells moved

Caleb: *"not everyones clothes are looking right."* All seven were judged from a fresh render
before anything was changed; four were convicted, three were left alone.

### 9.1 The defect was structural, not tonal

Every unit already passed the dark-blob value gate, so value was never it. Two things were:

1. **`set11` is a TABARD set.** Its cell paints ONE full-length gown, so the body's LEG islands
   land on the lower half of the same garment and the man comes out a single unbroken block of
   colour from collar to ankle. The swordsman and sword-and-shield both wore it — that is exactly
   why they read as a red leotard and a blue leotard next to the spearman's gambeson. `set3`,
   `set8`, `set2` and `set1` are **vest-plus-hose** cells with a real break at the waist.
2. **The value lift costs structure, and how much depends on the cell.** The lift is a gamma
   below 1 and a gamma below 1 compresses RATIOS. Measured through the clothing islands' own
   texel footprint AFTER the lift (which is what the man actually wears), against the spearman,
   who takes no lift and is the accepted benchmark:

| unit | `rel_sd` = sd/mean | `contrast` = p95/p5 | verdict |
|---|---|---|---|
| **spearman — benchmark** | **0.472** | **9.35** | — |
| swordsman `set11_cw1` | 0.398 | **5.16** | convicted |
| archer `set10_cw2` | 0.408 | **6.49** | convicted |
| crossbowman `set10_cw3` | 0.415 | 5.43 | left alone — reads well, see below |
| siege crew `set8_cw2` | 0.433 | 11.85 | convicted on the *pair*, below |
| sword & shield `set11_cw3` | 0.489 | 12.93 | numbers fine, **the gown was the defect** |
| musketeer `set13_cw2` | 0.341 | **3.31** | **left alone — the numbers are wrong about him** |

**The musketeer is the honest catch here.** He scores worst on both structure numbers and he
reads best of the seven — his cell is a full-length coat with gold trim and 1 580 unique colours,
the most painted detail on the roster. A long coat legitimately has no waist break, which is what
the numbers are punishing. Changing him because of a statistic would have made the roster worse.
Same for the crossbowman, whose green jerkin separates cleanly by hue.

### 9.2 What changed

| unit | before | after | `rel_sd` | `contrast` | lift gamma |
|---|---|---|---|---|---|
| swordsman | `set11_cw1` red gown | **`set3_cw1`** red vest + belt + hose | 0.398 → **0.483** | 5.16 → **13.06** | 0.476 → 0.341 |
| sword & shield | `set11_cw3` blue gown | **`set8_cw4`** blue vest + hose | 0.489 → 0.474 | 12.93 → 12.86 | 0.361 → **0.463** |
| archer | `set10_cw2` mid-brown | **`set2_cw1`** cream-tan jerkin | 0.408 → **0.475** | 6.49 → **14.00** | 0.582 → **0.621** |
| siege crew | `set8_cw2` mid-brown | **`set1_cw1`** patched labourer smock | 0.433 → **0.476** | 11.85 → **13.34** | 0.540 → 0.479 |

Before/after of the exact texels: **`production/skin_pass/human_garment_before_after.png`**.

**The archer and the siege crew were the same man.** Measured post-lift footprint means:
archer (123, 90, 54) against siege crew (121, 90, 62) — within 8 per channel. That is what
"muddy and samey" was. They are now a cream-tan jerkin over a brown leather t2 shell and a pale
patched smock with nothing but a belt: different value, different hue, different mass.

**Two cells no unit wears any more**: `set11_cw1` and `set11_cw3`. They are still on the master
and still available; nothing was destroyed.

### 9.3 One guard worth knowing about

A cell whose solved lift gamma falls below **~0.30** is being lifted out of near-black, and the
result is colour speckle — single red and blue texels pulled out of the cell's dark surround.
`set0_cw0/1/2/3` all solve to gamma 0.026–0.255 and all show it. They rank at the very top of
every structure statistic *because of the speckle*. **A gamma floor is the cheap tell**; the
picture is the confirmation, and the four cells chosen here solve to 0.341–0.621.
