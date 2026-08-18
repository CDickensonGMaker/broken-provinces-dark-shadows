# BP Unit Build Recipe — proven on the human spearman, 2026-08-18

The repeatable workflow for every Broken Provinces PSX unit. Written from what the spearman
build actually hit, so no later build rediscovers it. Decree: `war_room/synthesis.md`.
Tracker: `CHARACTER_PIPELINE_TODO.md`.

## 0. Sources of truth (never save over)
| What | Where |
|---|---|
| Rig + body donor | `C:\Users\caleb\RECONgame\assets\us\characters\us_base_v3.blend` (READ ONLY) |
| Proven human unit | `assets\models\units\human_empire\human_empire_units.blend` |
| Human sheet | `D:\Projects\Asset COllector\unit skin sheets humans.png` |
| Lizard + horde sheet | `D:\Projects\Asset COllector\other armies textures.png` |
| Undead sheet (beats shared) | `D:\Projects\Asset COllector\undead specific.png` |
| Body skins + mount hides | `D:\Projects\Asset COllector\all skin sheets.png` |
| Weapons | `D:\Projects\Asset COllector\armory\` |
| Mounts | `D:\Projects\Asset COllector\mounts\` |
| Clips | `D:\Projects\Asset COllector\mixamo_clips\` |

## 1. Measured facts about the donor body (spearman build, verified)
- `PSXRig`: 41 bones, **`mixamorig:*` COLON naming** in-blend (underscores are the post-GLB form).
- Body: 263 verts / 262 polys / **434 tris** / 34 vgroups, raw X span **1.6111**, Z 0→1.800.
- Weights sum 1.0000 min and max, 0 unweighted, 0 orphan groups. Preserve this.
- The donor rig arrives on `pose_position='REST'` carrying the **US grunt's idle stance**.
  For a medieval unit: set POSE *and* clear all 41 channels to identity so REST==POSE==T-pose.
  (Skill FAILURE MODE 5 does not apply — that trap is about *losing* a stance you wanted.)
- Strip on arrival: hitchhiking actions (73 of them), `us_grunt_mat`, `face_atlas_mat`,
  `face_atlas_v5`, `ref_factions`.

## 2. Traps that cost time once — don't pay twice
1. **`bpy.ops.object.parent_set` poll-fails over the MCP bridge**, even under a full
   `temp_override`. Bone-parent by matrix instead:
   `obj.matrix_basis = (arm.matrix_world @ pose_bone.matrix @ Matrix.Translation((0, bone.length, 0))).inverted() @ world`
   No armature modifier on bone-parented gear — that's FAILURE MODE 7 made impossible.
2. **~70 body polys carry degenerate single-pixel UVs** (hands, forearms, neck; scalp too until
   fixed). They silently sample whatever texel sits under that point. See the TONE-MATCH LAW.
3. **The scalp was never mapped** on the donor (the grunt always wore a helmet) — 14 polys
   collapsed to one pixel. Hair = cylindrical unwrap of exactly those polys onto the face cell's
   hair mass. Never re-unwrap the face island; translate/scale only.
4. **Sheet labels lie.** Legend rows say SLEEVES / EXTRA but many sets render only vest+pants
   thumbnails; generated set names garble ("SOBLLES6BOMBB"). **Set identity is grid POSITION.**
   Measure every cell rect in pixels with PIL; convert with V flipped from image rows.
5. **UV islands must be rebuilt by per-poly facing classification**, not bbox refit — a refit of
   the donor's US layout is what made the first pass "read crazy" (corners landing on the
   sheet's black background).

## 3. TONE-MATCH LAW (Caleb, 8/18 — applies to every unit)
Exposed body-surface tone must match the unit's face-cell tone: skin↔skin, bone↔bone,
green↔green, scale↔scale. Repoint the degenerate polys deliberately per unit; verify by
comparing mean RGB of the face cell's skin region against the body texels before calling done.

## 4. Per-unit sequence
1. Duplicate a finished unit (never rebuild). Place variants by moving the ARMATURE OBJECT.
2. Race treatment per decree R1 (loop shrink / width+hunch / snout+tail).
3. Measure sheet cell rects → build the material (Closest, spec 0, packed AND on disk).
4. Rebuild UVs by facing classification; seams on natural loops (waist ~z1.02, shoulder |x|0.20).
5. Repoint degenerate polys (TONE-MATCH LAW).
6. Gear: duplicate/transplant donors only, bone-parent by matrix.
7. Gates: weights 1.0 / 0 unweighted / 0 orphans · X span 1.6111 on unshrunk axes · UVs
   bit-identical across a loop-shrink (hash them) · no `.001` collisions · textures packed +
   on disk · render front/back/head — form is the verdict, numbers alone are not.
8. Save compress=True, tag_redraw, leave the viewport framed.

## 3a. THE HUNCH LAW — rest-pose rotation DOES NOT WORK (measured 8/18, orc gate)
The war room's `orc_goblin_architect.md` §3 prescription is **WRONG and is hereby superseded.**
Both variants were built and measured against the same 3 Mixamo clips on an unmodified human
rig, sampling the EVALUATED MESH every frame (98 samples), not the bones:

| method | walk | idle | attack |
|---|---|---|---|
| **A — rest-pose bone rotation only** (the §3 prescription) | +1.70° | +1.65° | +2.52° |
| **B — pose → bake mesh → Apply Pose as Rest Pose** | **+16.29°** | **+16.41°** | **+14.56°** |

(extra torso pitch vs the human, mean over clip)

**Why A fails:** mesh deformation is `pose @ rest⁻¹`. Changing the rest pose *conjugates* the
clip's rotation onto a re-oriented axis — it does not ADD to it. A controlled probe confirmed
composition itself is fine (a 20° local rotation adds +20.19° on all three rigs); it is the REST
that cannot contribute. A also drove gaze to −52.8°/−58.5°/−66.2° (staring at the ground) because
the head BONE rotated while the skull GEOMETRY stayed put — 13.9° of bone/mesh divergence, which
is the rig-smear class.

**LAW: any race posture (orc hunch, goblin scuttle, lizard crouch) is authored by
pose → bake the mesh → Apply Pose as Rest Pose.** Never by rotating rest bones alone.

Gate results for B, all clean: gaze −0.05/−7.75/−22.07° vs human −5.52/−13.67/−24.14 (LEVELER
than the human in walk and idle) · foot planting: stance-phase toe travel 507→532 mm = exactly
the 1.05 armature scale, contact height 0.0169→0.0177 also exactly 1.05, **zero new slide** ·
grip: two-handed span within −3.5%/+2.9%/+1.1% (absolute hand offset 122–150 mm is DESIGNED —
shoulder +46 mm, arm +4.5%, scale 1.05 — not drift) · silhouette legible at RTS and flat side.
**No clip needs fixing. Horde roster unblocked.**

### Three silent no-ops that each cost a full invalid measurement pass
1. Setting `pose_bone.rotation_mode = 'XYZ'` to author a hunch makes **every Mixamo quaternion
   channel a no-op on exactly those bones.** Nothing errors; the spine simply never animates.
2. `animation_data.action = None` does **NOT** clear the pose — a "rest baseline" taken that way
   measured 32.5° of spine pitch on the human.
3. Mixamo Hips translation is in the SOURCE rig's centimetres — rescale ×0.010022 or the root
   moves ~100×.

## 4a. THE FINGERPRINT LAW — topology is shared, positions are per-race
Proven 8/18 by the zombie survey: RECON's zombie body and BP's `he_spearman_body` are
**bit-identical** — 263/263 verts, nearest-neighbour distance 0.00000, same 262 polys / 958
loops / 434 tris / 34 vgroups / X span 1.6111. Every character in both projects descends from
`us_base_v3.blend`. The "skeleton/zombie hybrid" needs no building; it already IS one body.

The risk this creates: `ud_skeleton_body` has legitimately moved 149 of 263 verts by up to 95mm
(that's the race read). Left ungoverned, that becomes a third silent fingerprint — exactly the
2026-08-08 VC/NVA divergence that cost a week.

**RULING (Arbiter, 8/18): the race treatment is a PER-RACE PASS, never a new donor.**
- **Counts are invariant across every race**: 263 verts / 262 polys / 958 loops / 34 vgroups.
  Gate every new body against those four numbers before anything else. A count that drifts is a
  bug; a position that moves is the design.
- **Positions are race-specific and expected to differ** — never "fix" a race body back toward
  the human by copying vertices (that's FAILURE MODE 3, donor-copying spreads the wrong shape).
- **UV loops must stay bit-identical** across a race treatment (the skeleton proved this:
  hash `161af60b`, 0/958 loops differ). Loop-scaling moves verts, not UVs.
- Record each race's vertex hash in its blend's README so drift is detectable later.

## 4b. THE SHEET SERVES THE MODEL (Caleb, 8/18) — overrides the fit-check framing
**"dont let the texture sheet dictate anything."** Design decisions come from the real-world
reference and the fiction; the texture sheet is a palette to be sampled, adapted, recolored or
extended — never a constraint on what gets modeled. If the right helm is a kettle hat and the
sheet paints nasal helms, model the kettle hat and take steel pixels from wherever they read.
If a race needs a surface the sheets lack, recolor a crop into the unit's texture and note the
debt; do not bend the design to available cells. The war-room "fit check / sheet asks" sections
are demoted to *convenience notes*, not gates.

**Models are engine-agnostic** (his 8/18 note: "these models will be used either way; dont worry
about the game side"). Build them correct as ASSETS — right proportions, clean rig, clean UVs,
sane names — and let engine wiring (sprite render vs in-engine 3D, .tres fields, scene wrappers)
be a later, separate concern. No build step is gated on how Dark Shadows consumes them.

## 4c. HELMET PROGRESSION (Arbiter's call, delegated by Caleb 8/18)
Geometry-driven, by unit tier — not by which cells exist:
| Tier | Helm | Silhouette job |
|---|---|---|
| Levy / spear / siege crew | **kettle hat** (wide brim, domed crown) | reads "militia" — cheapest, widest |
| Line infantry (sword, sword+shield) | **nasal helm + mail coif** | vertical bar + neck mass = "soldier" |
| Archers / crossbow / skirmishers | coif or open cap, no brim | keeps the draw silhouette clean |
| Musketeers | broad-brimmed morion-ish | period seam with the imperial era |
| Knights / heavy cavalry | **sallet or great helm** | tall closed mass = "elite" at a glance |
Each is a duplicate-and-edit of the kettle-hat donor (brim scaled/deleted, crown raised, nasal
bar extruded from existing verts), so the whole progression costs edits, not new models.

## 5. Gear conventions established
- Spear: 2.25 m total (footman's spear; 15th-c pikes at 3.5–5.5 m read absurd on an RTS unit).
- Kettle helm: pith-helmet donor decimated 0.34 (365→124 tris). **Open call:** the human sheet's
  helmet row is nasal helms with aventails, not kettle hats — geometry vs sheet art mismatch is
  Caleb's taste call, and the fix is geometry, not UV.
- Whole man budget proven: **608 tris** (434 body + 124 helm + 50 spear), one material, one image.
