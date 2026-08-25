# Lizardmen units — `lizardmen_units.blend`

Race proof #4 (decree R1, lizard). Built 2026-08-18 by duplicating the human spearman
body + rig. The human donor rides along in the file at x=0 for side-by-side comparison
and **must not be edited**.

## Roster in this file

| Object | Role | x |
|---|---|---|
| `PSXRig_spearman` + `he_spearman_*` | human donor, comparison only | 0.0 |
| `PSXRig_lizard` + `lz_spearman_body` / `_snout` / `_tail` / `_spear` | dreadfen spearman | +1.5 |

## Counts — how this race diverges, and why

The FINGERPRINT LAW (recipe §4a) fixes **263 verts / 262 polys / 958 loops / 34 vgroups**
on the body. The snout and tail necessarily ADD geometry, so the brief sanctioned an
exception. **It was not needed.** Both additions were put on their own mesh objects, so:

| Mesh | verts | polys | tris | vgroups | note |
|---|---|---|---|---|---|
| `lz_spearman_body` | **263** | **262** | 434 | **34** | invariant HELD, unchanged |
| `lz_spearman_snout` | 16 | 13 | 24 | 1 | separate object, 100% `mixamorig:Head` |
| `lz_spearman_tail` | 21 | 20 | 35 | 5 | separate object, tail bones + Hips weld ring |
| `lz_spearman_spear` | — | — | 84 | — | armory `lizard/bone_spear.glb` |
| **whole man** | | | **577** | | human spearman is 608 |

**Nothing diverges from the invariant.** The race read comes from 15 body verts MOVED
(max 27 mm — the flattened cranium and brow) plus two additive objects. Positions are
race-specific by design; counts are not.

The one cost of preserving the invariant: the body's 2 original face polys (4 tris) are
now **interior**, enclosed by the snout. They never draw with backface culling. Deleting
them would have broken the count, so they stay.

## Hashes (drift detection — recipe §4a)

| Mesh | vertex hash | UV hash |
|---|---|---|
| `lz_spearman_body` | `202b014a` | `451af700` |
| `lz_spearman_snout` | `b3f7547c` | `60d6b8f0` |
| `lz_spearman_tail` | `dd0aed73` | `78b6ade2` |
| `he_spearman_body` (donor, untouched) | `e1409081` | `4b951df9` |

UVs deliberately diverge from the human — a re-texture onto a different sheet, plus the
92 degenerate polys repointed (orc precedent, hash `73a006a5`).

## Geometry decisions

- **Snout** — extruded from the existing face-front ring (verts 91/74/77/96/97/93) twice
  into a crocodilian wedge, blunt 4-vert tip. **0.165 m long × 0.104 m tall = 1.59:1,
  longer than tall**, and 80% of skull depth (0.1825 local) — top of the ruled 60–80% band.
  Flat top, jaw line converging. Mouth is painted; no modelled teeth, no split jaw, no jaw bone.
- **Cranium** — flattened into a broad reptile skull plate so the head reads as one wedge
  rather than "human skull + attached box". Model height unchanged at 1.7999.
- **Tail** — 4 segments, 5-vert rings, 1.006 m, tip at world z 0.390 (mid-calf, measured:
  shin spans 0.272–0.511). Root **angled 6.2° UP** at rest so crouch/death clips do not drive
  it underground. Root ring (r=0.098) is buried inside the pelvis, so its open end never shows.
- **Plantigrade.** No digitigrade legs — they break Mixamo foot planting. Reptile legs are
  hinted with paint only.
- **No crest fin.** The crest is painted in the face cell; geometry fin is elite-tier only.

## Rig — `PSXRig_lizard`, 45 bones

41 stock `mixamorig:*` bones, untouched and unrenamed, **plus**
`tail_01 → tail_02 → tail_03 → tail_04` chained under **`mixamorig:Hips`** (not Spine — the
tail follows the pelvis, not torso lean). **No `mixamorig` prefix on the tail bones**, so no
retarget tool will ever try to map them. Mixamo clips key only `mixamorig:*` and stay drop-in.

Skinning: snout 100% `mixamorig:Head`; tail ring 0 is the weld ring at 50/50
`mixamorig:Hips`/`tail_01`, rings 1–3 and the tip 100% their own bone. Hand-assigned.

## Animation — `CLIP_tail_sway`

48-frame (2.0 s @ 24 fps) looping lazy S-wave keying **only** `tail_01..04`, so it layers
under any body clip without key collisions. Yaw ±8/11/14/16° down the chain with a 0.9 rad
phase lag, plus a 2/3/4/5° vertical settle at double frequency.

Measured: tip travels **±13.0 cm laterally, 9.8 cm vertically**; frame 1 and frame 49 are
bit-identical, so the loop closes. Yaw is authored about the **vertical axis inverse-mapped
into each bone's local space** — a fixed local axis is wrong here because the lower tail bones
pitch steeply downward.

The action is unassigned and the pose reset to identity, so the file opens at rest.
(`animation_data.action = None` does NOT clear a pose — the bones were zeroed explicitly.)

## Texture — `lz_units_sheet.png` (1228 × 1024, 2.1 MB)

Canvas **extended** from the 1228×819 source so every original lizard cell keeps its
coordinates, with a purpose-built strip added at y 828–903:

| Cell | px rect | source |
|---|---|---|
| TORSO | 11,829 – 49,901 | `other armies textures.png` set **4 Swamp Hunters** vest, 2× |
| PANTS | 59,829 – 97,899 | same set, pants, 2× |
| DORSAL | 107,829 – 157,902 | `all skin sheets.png` §2 LIZARD SCALE HIDE **row 6** dorsal |
| BELLY | 167,829 – 214,902 | §2 row 6 belly plates |
| TAIL | 225,829 – 248,902 | §2 row 6 tail strip |
| CREST | 258,829 – 319,902 | §2 row 6 crest / membrane |
| FACE | 141,556 – 165,578 | lizard 10×10 face atlas, cell **r3c3** |

**Tone-match law, measured not guessed.** All 90 face cells were compared against all 6
scale-hide rows by mean RGB; face r3c3 (68.5, 59.4, 40.5) against row 6 (54.6, 48.4, 32.9)
was the best pair in the sheet at distance 19.3. That pairing chose the colourway.

**The atlas is 9 rows × 10, not 10×10** — the "100 FACES" header overstates it. Recipe §2
trap 4 (sheet labels lie) again.

**Brightness lift.** The swamp cells measured 28–48 mean luminance against the shipped
human's 85–104 — he rendered as a black blob. Each cell was lifted by a solved per-cell
gamma (1.46–2.27) to land in the human's range; gamma rather than a multiply so highlights
survive. This is a deliberate recolour under recipe §4b (the sheet serves the model).

**All 92 degenerate single-texel polys were given real cylindrical islands** (the human
donor still has all 92). Projection is analytic — angle about the dominant bone's axis for u,
distance along the bone for v — with per-poly branch-consistency so no poly wraps the seam.
Hands/forearms/arms/neck land on DORSAL, feet/legs on PANTS. Zero degenerate polys remain.

Snout and tail UVs are classified **by polygon normal / true radial direction**, never by
vertex position: snout top → face-cell muzzle projected from front-above 45°, snout underside
→ BELLY; tail underside (radial·−Z > 0.60, 2 of 20 polys) → BELLY, rest → TAIL strip.

## Gates — all pass

body 263/262/958/34 · X span 1.6111 · weights 1.0000 min and max on all three meshes ·
0 unweighted · 0 orphan groups · 0 n-gons · 0 loose verts · no `.00x` collisions ·
sheet packed AND on disk · rig 45 bones on POSE · human donor still 41 bones and 263/262/958 ·
spear hand-to-shaft distance **0.0000 m** (grip 1.148 m from the butt, same as the human).

## Open items for Caleb's eye

1. **Snout paint streaks lengthways.** A small frontal face cell projected over a long wedge
   stretches. Invisible at RTS zoom, visible in a head close-up. Fix would be a painted
   lateral snout cell — a paint ask, not a model change.
2. **Bone spear is 2.57 m**, against the recipe's 2.25 m footman's-spear convention. It is
   the armory's authored asset and was attached as-is rather than edited.
3. **Weapon brings 2 extra materials** (`wpn_bone`, `wpn_wood_dark`) from the armory GLB, so
   the unit is 3 materials rather than 1. The human's spear shares the unit material instead.
4. **Sheet is 2.1 MB**, matching the other three races (1.88–2.15 MB) but over the 1 MB
   texture-budget law if these ever export to GLB. Debt is shared across all four races.
5. Hands/fingers read busy — 50-odd tiny polys each sampling dense scale texture.

---

## BODY-SKINS PASS — 2026-08-18 evening

Verified `build_unit.py -- verify 5_lizardman_spearman.json` **18/18 PASS**.
Hashes after this pass: **vhash `202b014a`** · **uvhash `4089cf8a`**
(uvhash UNCHANGED by this pass — texels were repainted under an unmoved wrap).

### What changed and why

His hide came from recoloured human clothing cells: smooth, no scale rows. A
lizardman with no rows reads as a green man. **Structure, not brightness, was
the defect** — the same conclusion the undead pass reached about the ribcage.

Repainted from `all skin sheets.png` §2 LIZARD MEN SCALE HIDE. **No UV changes**;
every rect below is an island the meshes already sample, so nothing can desync.

| rect (px, PIL top-left) | size | cell | surface |
|---|---|---|---|
| (11,828)-(17,902) | 6×74 | **DORSAL SCALES** | torso flank |
| (17,828)-(31,902) | 14×74 | **BELLY PLATES** | torso front/back (throat, chest, abdomen) |
| (58,828)-(99,902) | 41×74 | DORSAL SCALES | legs + feet |
| (106,828)-(158,903) | 52×75 | DORSAL SCALES | arms, hands, neck |
| (403,829)-(486,853) | 83×24 | DORSAL SCALES | snout sides |
| (403,853)-(486,873) | 83×20 | DORSAL SCALES | snout top |
| (403,873)-(486,893) | 83×20 | **BELLY PLATES** | snout underside |
| (488,834)-(508,846) | 20×12 | BELLY PLATES | snout front / nose |
| (225,828)-(234,903) | 9×75 | **BELLY PLATES** | tail underside |
| (176,828)-(187,867) | 11×39 | BELLY PLATES | tail underside, split-off island |
| (234,828)-(239,903) | 5×75 | **TAIL STRIP** | tail sides |
| (239,828)-(249,903) | 10×75 | TAIL STRIP | tail top |
| (340,829)-(400,892) | — | head — **NOT TOUCHED**, asserted bit-identical | approved face |

Belly plates on the throat, chest underside, snout underside and tail underside
are the point of the exercise: they are what makes a snout and a tail read in
profile, which is the silhouette an RTS actually shows.

**No CREST geometry exists** on this unit (`lz_spearman_snout` is 13 polys, all
muzzle; `lz_spearman_tail` is a 5×4 tube). §2 CREST/MEMBRANE is therefore
unused and recorded here for whenever a crest is modelled.

### Colourway: §2 **v6, the olive/earth family**

Chosen by measurement — his approved head cell sits at (112.2, 104.0, 82.5) and
v6 is the §2 row nearest it in hue, so the tone-match gain barely bends the
palette (≈1.65–1.72, versus a heavy blue push for the teal v3).

**An honest finding worth carrying to every race:** under a strict per-channel
tone match the colourway choice controls *structure and local hue variation
only* — the average hue is pinned to the head cell whatever row is used. If the
lizardmen should read GREEN or TEAL rather than olive-tan, the head cell has to
move too, and that is a change to an approved asset. One-line `ROW =` change in
`apply_skin_lizard.py` plus a head recolour.

### Countershading and measured result

Dorsal is matched to **0.88 ×** the head tone and belly to **1.12 ×**, so the two
read as top and underside of one animal. Both land within 2/255 of their target;
the spread against the face is therefore ±13.5 per channel, deliberate.

| | before | after |
|---|---|---|
| body-texel mean L | 88.6 | **100.9** |
| fraction below L40 | 0.151 | **0.014** |
| spread | 130.0 | 138.9 |
| torso contrast | 2.44 | **3.64** |
| legs | 3.50 | **3.53** |
| arms/hands | 2.95 | **3.55** |
| tail top | 2.96 | **3.80** |
| tail underside | 2.50 | **3.66** |
| snout underside | 2.47 | **3.77** |

The pass asserts contrast never falls by more than 0.6 on any rect, so a
"tone-matched" repaint cannot quietly flatten a surface.

### Sheet: 2.13 MB → 0.056 MB, no UV moved

`shrink_unit_sheet.py` keeps the 1228×1024 canvas and blanks every texel no mesh
samples (1.82 % is sampled). RGBA→RGB, alpha was uniformly 255. Blend 4.43 MB →
**0.25 MB**. Item 4 of "Open items" above is CLOSED for this race.
Pre-mask sheet kept at
`production/skin_pass/sheet_backups/lz_units_sheet_full_premask.png`.

---

## 2026-08-24 · THE TIER LADDER AND ITS REGIMENT VARIANTS

Nine configurations, three rungs x three intra-regiment looks.  Source of truth is
`tools/blender/units/lizard_ladder.py`; configs 60-67 are generated from it, so a
config and the build cannot drift.  Full write-up in `production/blender_notes.md`
under this date.  Gates: `verify_lizard_ladder.py` (133 fen checks, PASS) and
`build_unit.py -- gates-all` (all nine configurations PASS).

| rung | unit | rig / body | looks | armour tris | figure tris |
|---|---|---|---|---|---|
| t1 | Mistfen Hunters | `PSXRig_mistfen` / `lz_mistfen_body` | a b c | 66 / 78 / 90 | 643 / 655 / 667 |
| t2 | Dreadfen Line (**signed**) | `PSXRig_lizard` / `lz_spearman_body` | a b c | 120 / 131 / 168 | 797 / 808 / 845 |
| t3 | Sunscale Vanguard | `PSXRig_sunscale` / `lz_sunscale_body` | a b c | 218 / 229 / 213 | 895 / 906 / 890 |

**What each piece was harvested from** (the provenance is the flavour, and it is why
each piece has the silhouette and material it has):

| piece | donor | harvested from |
|---|---|---|
| `tooth_fillet` | `lizard_t2_bone_circlet` | marsh-hound canines on a hide browband |
| `jaw_fillet` | `lizard_t2_bone_circlet` | the lower jaw of a young fen-drake, split |
| `sun_browband` | `lizard_t2_bone_circlet` | **forged** bog iron + the ochre sun-disc |
| `fiber_belt` / `fiber_wrap` / `hip_wrap` | library, unedited or scaled | plaited reed cord; eel-hide wrap; crocodilian hide skirt |
| `scale_vest` (+ tooth hem) | `lizard_t2_scale_vest` | crocodilian hide plates, hem set with teeth |
| `bone_plates` | `lizard_t3_bone_plates` | a fen-drake calf's ribcage, laced over the quilt |
| `bone_pauldron_l/r` (domed) | `lizard_t3_bone_pauldron_*` | ONE marsh-turtle carapace scute per shoulder |
| `bone_bracer_l/r` | `lizard_t*_bone_bracer_*` | drake-rib splints |
| `tooth_tasset` | `lizard_t4_jade_tasset` | prey teeth strung on a hide apron |
| `plastron_gorget` | `lizard_t5_obsidian_gorget` | the plastron — a marsh turtle's belly plate |
| `skull_poleyn_l/r` | `undead_t3_skull_poleyn_*` | the skull of a fen deer, cupped over the knee |
| `bog_scale` | `lizard_t4_jade_cuirass` | bog iron, rationed — the rank itself |
| `shell_backboard` | `lizard_t5_plume_cape` | a split marsh-turtle carapace on a reed batten |

**The banned t4/t5 stock is used as DONOR GEOMETRY ONLY.**  `jade_*`, `golden_*`,
`plume_*` and `obsidian_*` never reach a shipped object name, material or register;
research SEC.3.6 fences off gold, jade/turquoise and feathers outright, and
`verify_lizard_ladder.py` asserts no object in the blend is named for or wears one.

**Open, measured, not fixed:** (1) `lz_spearman_fiber_belt` overlaps
`lz_spearman_tail` in 4 triangle pairs — pre-existing, library piece, inherited by
every rung; (2) the pavise sits 50.4 deg off vertical on `HE_shoulder_idle` because
his palm-frame grip was authored on the human's prime guard.  Grips are master data.
