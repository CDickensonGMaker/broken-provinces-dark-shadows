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

### Clips held in this file
`CLIP_walk` (Mutant Walking), `CLIP_idle` (Mutant Idle), `CLIP_attack` (Mutant Swiping), fake-user
flagged. Hips location fcurves rescaled ×0.010022 (source rig is in cm, ours in metres).
