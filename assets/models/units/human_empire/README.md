# Human Empire units — the roster template

`human_empire_units.blend` · verified `build_unit.py -- verify 1_human_spearman.json` **18/18 PASS**
(2026-08-18 evening, after the body-skins pass).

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
