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
