# `tools/blender/units` — the PSX unit pipeline

Units 1–5 were exploration. Units 6 through ~70 run through this.

Everything here is **headless only**:

```
"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b --factory-startup --python <script>
```

Never attach to Caleb's live window. Never save a `.blend1` (every script sets
`save_version = 0`).

## The four entry points

| command | what it does |
|---|---|
| `build_unit.py -- gates-all` | runs **every** gate against **every** unit in `configs/`. Run it after any change to any unit blend, any sheet, or any tool here. Exit code 1 on failure. |
| `build_unit.py -- verify <cfg>` | the same, for one unit |
| `build_unit.py -- build <cfg>` | derives a NEW unit from an approved sibling, applies the race treatment from the config, runs the gates, and **refuses to save if any gate fails** |
| `build_unit.py -- retexture <cfg>` | re-maps an **existing, APPROVED** unit onto a new atlas, in its own blend. UVs and materials only: it asserts `vhash` is unchanged end to end, and it is idempotent. Use this — never `build` — on a figure Caleb has signed off. |
| `build_unit.py -- render <cfg> <outdir>` | front / three-quarter / side / back, flat, Standard view transform |
| `build_undead_sheet.py` | plain CPython + Pillow, no Blender. Composes the compact **256×256** undead bone atlas from `all skin sheets.png` §3/§1 plus the unit's own `.orig`, and writes `ud_units_atlas.json` beside it so the sheet and the mapping are generated from one source and cannot drift apart. |
| `render_infantry_check.py` | the four-figure comparison + squint test → `production/infantry_check.png` (the revenant is CUT and excluded) |
| `tone_armour_materials.py` | brings the shared armour library's flat `arm_*` palette into a roster's value band. Absolute sRGB luminance targets, one scalar per material on the LINEAR base colour, `diffuse_color` written to match. Idempotent. **Re-run after any `build` that imports armour.** |
| `sync_uv.py` | pushes one blend's UV layer onto same-named copies in other blends (see "the drift trap" below) |
| `fix_horde_sheet.py` | one-shot, already run: relocated the orc face patch off the lizard face atlas |
| `shrink_unit_sheet.py` | brings a sheet under the 1 MB budget **without moving a single UV** -- see below |
| `repack_sheet.py` | reload a sheet from disk and re-pack it into a blend; the PACKED image is what renders |
| `dump_unit_spec.py` | everything a roster builder needs to clone a unit: hashes, counts, gear parenting, material wiring |
| `build_human_sheet_cells.py` | plain CPython. Measures the human master's grid -> `human_sheet_cells.json` (16 sets x 5 colourways, 7 x 37 faces, each face's skin tone). Calibrated against the shipped spearman's own rects; refuses to write if it cannot rediscover them |
| `compose_human_sheet.py` | plain CPython. Rebuilds the whole human sheet from the READ-ONLY master: one gain-matched skin strip per unit + a value lift per garment cell. Refuses to write unless it reproduces the approved spearman's strips |
| `probe_clothing_footprint.py` | the area-weighted texel footprint the clothing islands cast on a garment cell -> `clothing_footprint.json`. This is what lets a sheet pass be judged BEFORE a build |
| `render_roster.py` | a whole race's roster in a row from the CONFIGS: 3/4 (40 az, 20 el) over front, plus the 44 px squint strip |
| `dump_roster_facts.py` | every number a roster README has to state, measured off the shipped blend |
| `apply_skin_human.py` / `apply_skin_orc.py` / `apply_skin_lizard.py` | repaint one unit's islands from `all skin sheets.png` **under an unchanged UV wrap** |
| `fix_orc_tusks.py` | roots the tusks in the PAINTED mouth and asserts where they emerge |
| `fix_orc_head_sides.py` | re-projects the 12 banded head-side polys onto a square-density patch |

### Probes -- read-only, and this is how the skin pass was measured

| probe | answers |
|---|---|
| `probe_uv_islands.py` | what UV ISLANDS a mesh has, each one's pixel rect, which body regions feed it, and what the sheet holds under it. A per-REGION bbox is useless: left and right limbs are separate islands, and one forearm legitimately spans a sleeve island and a bare-skin island. Merging them reported a 94x455 px "forearm rect" that exists nowhere. |
| `probe_island_layout.py` | **is an island a cylinder or a two-sided planar projection, and which way round?** Prints each poly's world azimuth against its u. This is the probe that stops you folding a painted chest onto a flank -- the orc's torso puts front-facing poly 30 and back-facing poly 31 on the SAME texels. |
| `probe_texel_to_world.py` | maps a sheet PIXEL back to the world position that samples it, by barycentric inversion of the UV triangles |
| `probe_head_render_map.py` | renders a head under a CALIBRATED ortho front camera so any painted feature converts back to world (x, z) by arithmetic. Use this, not UV inversion, to find a painted mouth: the face island is a trapezoid and the art does not fill it symmetrically. |
| `probe_uv_partition.py` | which named sheet rect every body poly samples from, and WHICH POLYS ARE UNCLAIMED. A roster variant retargets islands by translation, so the partition has to be exhaustive; an unclaimed poly keeps pointing at the parent unit's cell and the variant silently wears half the blueprint's coat |
| `probe_clothing_footprint.py` | the area-weighted texel footprint the clothing islands cast on a garment cell |
| `probe_human_blend.py` / `probe_rig_hold.py` | read-only surveys: what is in a race blend, and where the hands and head actually are for gear placement |
| `probe_body_uv.py` | quick per-region summary (mean, contrast, unique colours) of what each anatomical region wears |

`unit_lib.py` holds the measured constants, the reusable ops and the gate suite.
Import it; do not copy numbers out of it into a new script.

## Why `build` derives instead of rebuilding

`UNIT_BUILD_RECIPE.md` §4 step 1: **duplicate a finished unit, never rebuild.**
Rebuilding a race from the raw `us_base_v3` donor throws away interactive UV,
face-placement and tone work that has already been paid for, and the result is
reliably worse than the thing it replaces. `build` therefore starts from a named
parent unit and applies only what the config expresses.

A config is a description of a unit, not a recipe for one from nothing — which
is also why `verify` can run the same config against the shipped asset.

## The laws the gates enforce

Every one of these is in `unit_lib.py` with its source.

* **Fingerprint 263 / 262 / 958 / 34** on every body, every race. A count that
  drifts is a bug; a position that moves is the design.
* **Per-index vertex comparison, never spans.** A smear moves interior verts
  while the extremes stay pinned — two meshes can both report X span 1.6111 with
  188 of 263 verts different. `vhash()` exists for this.
* **Race treatments are ABSOLUTE targets, not relative scales.**
  `SKELETAL_TORSO_TARGETS` is a table of body-space coordinates, so re-running
  the builder cannot double-pinch a waist. Expressing a treatment as "×0.85 of
  whatever is in the file" is how a figure quietly gets treated twice.
* **Weights sum 1.0000, 0 unweighted, 0 orphan groups.**
* **0 degenerate UV polys.** A poly whose whole island collapses to a point
  samples whatever texel sits under it, and it looks perfect until someone
  repaints the sheet.
* **Nearest filtering, packed AND on disk.** A packed-only image with an empty
  filepath exists nowhere but inside the `.blend`.
* **Body-texel luminance vs the human benchmark**, with a spread floor and a cap
  on the fraction below L40. This is the "dark blob at RTS distance" gate and it
  is measured on the image **packed in the blend**, which is what actually
  renders — not whatever happens to sit on disk.
* **Skeletal torso** (`"skeletal_torso": true`): front midline ahead of the
  flanks, widest ring 25 ±10 % up the thorax, waist/thorax ≤ 0.35,
  pelvis/thorax 1.00–1.15, D/W 0.70 ±0.10.
* **Weapon length to the armory convention**, bone-parented, no armature
  modifier on bone-parented gear.
* **Texture budget**: no embedded image over 1 MB. Advisory until a unit sets
  `"exports_glb": true`, then a hard blocker. The human, horde and lizard sheets
  are still 1.86–2.11 MB and every one of them blocks GLB export today. The undead
  sheet is **fixed**: rebuilt as a 256×256 atlas of only the cells the body
  actually samples, **2,038,466 → 96,255 bytes (−95.3%)**. That is the pattern to
  copy for the other three.
* **Bone units** (`"bone_texture": true`) are judged by skeleton-and-gore-craft §7
  — contrast ≥ 5:1, spread ≥ 110, mean ≥ 100 — not by the flesh benchmark. A
  painted ribcage is ~50% cavity by area, so the flesh gate's mean is
  arithmetically unreachable without flattening the value structure into a grey
  mannequin, which is the defect the law exists to prevent.

## The instrument was wrong until 2026-08-18 — distrust older luminance numbers

`sheet_luminance()` applied a linear→sRGB transfer to `image.pixels`, which for a
BYTE image is **already** sRGB (`byte/255`). Every luminance number this pipeline
printed before that date was wrong in the same direction: darks inflated, contrast
crushed. **Do not compare against any luminance figure recorded before
2026-08-18.** `luminance_ref` is now **89.1**, the human benchmark's corrected
mean, and the frac-below-L40 ceiling is derived from the benchmark's own 0.162
rather than an invented 0.15 — a gate the accepted benchmark fails is a
mis-calibrated gate.

**The tell worth remembering:** the same p5, `88.197`, came back for every region
of a body on two entirely different sheets. A statistic that does not move when
the input changes is not measuring the input.

## Which way the body faces: **−Y**

Measured, and stored as `unit_lib.BODY_FRONT_AXIS`. `LeftToeBase` sits 147.0 mm
along −Y of `LeftFoot` on every `us_base_v3` descendant. A polygon whose normal is
`y-` is on the **chest**. The first undead ribbing pass assumed +Y and rendered a
skeleton with its spine down its chest; every gate passed. Only a render caught
it. Note `TORSO_RINGS` uses the opposite naming — see the comment on
`BODY_FRONT_AXIS` before you trust the word "front" in this codebase.

## The drift trap (`sync_uv.py`)

Every race blend carries its own **copy** of `he_spearman_body` as a scale
reference. When the human's forearm/hand UVs were rebuilt in
`human_empire_units.blend`, the three copies were left behind carrying 70
degenerate polys each — the same divergence class that cost a week on RECON's
VC/NVA rosters. `gates-all` now catches it, and `sync_uv.py` fixes it:

```
blender -b --factory-startup --python sync_uv.py -- \
  <source.blend> he_spearman_body <target1.blend>,<target2.blend>
```

It refuses to run unless the vertex hashes match, so it can never smear one
race's body onto another.

## Rendering

**Always set `view_transform = 'Standard'`.** Blender 5 defaults to AgX, which
crushes flat PSX textures by roughly a stop. Judging a value pass through AgX
tells you every figure is a dark blob, whatever the texture actually holds.

`ortho_scale` applies to the **larger** pixel dimension, so a portrait frame must
be wide enough for the 1.611 m T-pose arm span or every figure loses its hands.

## Adding a unit

1. Copy the nearest config in `configs/`, rename, set `derive_from` to the
   approved parent.
2. Express the race treatment as `region_scale` (per-bone `[shaft, joint]`
   radial, applied perpendicular to the bone and blended by vertex weight) and/or
   `vertex_targets` (absolute body-space coordinates).
3. `build`. If a gate fails it will not save — fix the config, not the gate.
4. `render`, and **look**. A script that ran without error proves only that it
   ran.
5. `gates-all` before you call it done.

## Shrinking a sheet without breaking four other blends

Every unit sheet was 1.85-2.13 MB, a hard blocker under the texture-budget law.
The obvious fix is a trap: a literal crop renumbers every texel, and
`he_spearman_body` is copied into FOUR other race blends as a scale reference --
one of which belongs to another agent on any given day.

`shrink_unit_sheet.py` keeps the canvas and **blanks every texel no mesh
samples**, taking the union of coverage across every blend that references the
sheet. Dimensions, and therefore every UV, are untouched; the discarded area is
flat black, which PNG stores for almost nothing.

| sheet | before | after | sampled | blend |
|---|---|---|---|---|
| `human_units_sheet` | 1.86 MB | **0.028 MB** | 1.03 % | 1.99 -> 0.16 MB |
| `hd_units_sheet` | 1.97 MB | **0.025 MB** | 0.80 % | 5.20 -> 1.13 MB |
| `lz_units_sheet` | 2.13 MB | **0.056 MB** | 1.82 % | 4.43 -> 0.25 MB |

Proof it took nothing: the human's full four-view + head + squint render sheet is
**bit-identical before and after, maxdiff 0**.

New cells for a later variant come from the READ-ONLY master in `Asset COllector`
and are composed into the unit's own sheet copy -- which is the pipeline rule
anyway. Full pre-mask copies are in `production/skin_pass/sheet_backups/`.

## Two environment traps paid for on 2026-08-18

1. **Pillow can vanish from Blender's Python.** `render_unit_check.py`,
   `shrink_unit_sheet.py` and the skin passes all import PIL inside Blender, and
   mid-session every one of them started failing with `No module named 'PIL'`.
   `pip install pillow` with Blender's own interpreter installs to the ROAMING
   user site-packages, which the embedded interpreter does not read, and a
   `--target` into `Program Files` fails silently. The location that works is
   Blender's extensions local path:
   `blender's python -m pip install --target "%APPDATA%/Blender Foundation/Blender/5.0/extensions/.local/lib/python3.11/site-packages" pillow`
2. **A single tone-match gain is only exact when nothing clips.** Gaining a §4
   orc cell 2.4x toward a bright face tone drove the top of the range into 255,
   so the measured mean landed 21/255 short of the target and the TONE-MATCH
   assertion fired on arithmetic that was itself correct. `skin_lib.tone_match`
   now iterates against the clipped result; if it still cannot converge, the
   target is too bright for the art, and that is worth knowing rather than
   papering over.

## Building a whole race roster (the human wave, 2026-08-18)

Six variants off one approved blueprint, all config-driven. What a roster config adds on top of
the race-treatment keys:

| key | what it does |
|---|---|
| `cell_table` | a generated `*_sheet_cells.json`; every `*_cell` name in the config is resolved to a pixel rect in `load_config`, so `verify` and `build` cannot disagree about where a cell is |
| `garment_cell` | which set/colourway this unit wears. The composer refuses two units on one cell -- the value lift is applied IN PLACE and a shared cell would be lifted twice |
| `skin` | `face_cell` + this unit's OWN `arm_px` / `neck_px` strip rects |
| `uv_retarget` | islands moved as pure PIXEL TRANSLATIONS of the approved wrap: face, clothing, arm, neck. Selection is by *where the UVs currently are*, so a second run is a no-op instead of a double move |
| `helm` | duplicate-and-edit of the kettle donor: `skirt` / `brim_scale` / `brim_sweep` / `crown_raise` / `comb` / `nasal`. Vertex moves only, so 124 tris in and 124 tris out |
| `gear_import` | an armory GLB, placed by world matrix, bone-parented, length asserted against the armory's own manifest |
| `armour` | `{race, tier, prefix, pieces:[...]}`. Piece keys only (`t3_mail_shirt`); **bone, tri count, material and the `oversized` flag come from the LIBRARY's `manifest.json`**, never from the config. Placement is one translation to the attach bone's head, because that is where the library put each piece's origin |

### Worn armour (`D:\Projects\Asset COllector\armor\`, read-only)

Every plate is the race body's own surface pushed out along its own normals, exported with its
origin on the attach bone's head. So attaching one is:

```python
world = Matrix.Translation(rig.matrix_world @ rig.data.bones[bone].head_local)
```

and nothing else — no rotation, no scale, correct on any figure of that race at any roster x.
`unit_lib.place_armour` calls `view_layer.update()` first (the armature matrix is cached and a
roster variant has just moved it). **Never an armature modifier on a bone-parented piece**, and
**never merge armour into the body** — that breaks 263/262/958/34.

`run_gates` re-measures the fit HERE, on the posed roster figure, rather than trusting the
library's own gate: per piece, signed by the body's surface normal, in world metres, with a 0.20 m
proximity filter, plus bone identity against the manifest and an exact tri-count match. The
"is it floating" half is waived **only** by the library's own `oversized` flag, so a piece cannot
become exempt by being renamed.

**The library's palette is brighter than a painted man** — `arm_steel` ships at sRGB L194.5
against this roster's L89.1 body benchmark, because the library reviews its work on a flat grey
stage body and nothing in that process can see the difference. Run `tone_armour_materials.py`
after any build that imports armour.

**No library helm ships.** Rendered side by side on one head, the 52-tri sallet is a box with a
slot and the 36-tri kettle hat hides the face entirely; the roster's own 124-tri textured helms
win from every angle. See the roster README §8.4.

The five named rects **partition the body exactly** -- 42 face + 150 clothing + 62 arm + 8 neck =
262 polys (`probe_uv_partition.py`). That is what makes retargeting by rect safe: an unclaimed
poly would silently keep pointing at the parent unit's cell and the variant would wear half the
blueprint's coat.

### Five things this wave paid for

1. **`arm.matrix_world` is cached.** A variant sets `arm.location.x` to stand the man in the row;
   `matrix_world` does not reflect it until the view layer is evaluated, so the parent inverse for
   bone-parented gear was computed against an identity armature. The swordsman's helm landed at
   x 4.4 with his head at x 2.2 -- exactly double -- and **every numeric gate passed**. Only the
   render caught it. `bone_parent_by_matrix` now calls `bpy.context.view_layer.update()` first.
2. **Cell statistics do not predict the value gate.** Two garment cells lifted to an identical
   cell mean and near-identical cell shadow fraction built out at body mean 77.8 (pass) and 67.3
   (fail). The gate measures the texels the MESH samples, so the sheet pass has to weight
   candidates through that same footprint -- `probe_clothing_footprint.py`. It then predicts the
   built body to within 2.5 L and 0.03 of shadow fraction on all seven units.
3. **A per-channel gamma is a desaturator.** Value landed exactly on target and the roster's
   colours bleached -- red tabard to salmon, blue to pale grey. Gamma the LUMINANCE and scale the
   PIXEL by the ratio: one scalar per pixel moves V and leaves H and S alone. No number could
   have reported this; the render did.
4. **A mask changes what a whole-rect measurement means.** `shrink_unit_sheet.py` blanks
   unsampled texels, and the TONE-MATCH gate -- defined over a whole face cell against a whole
   painted strip -- swung by up to 3.4/channel with not one rendered texel changed. The
   mask-invariant repair (restrict to sampled texels) measures a different quantity and failed the
   approved benchmark at 2.93. Answer: `--keep` those rects out of the mask. 21 rects, 3 087
   texels, 0.3 % of the canvas.
5. **Pillow disappears from Blender's user site-packages.** The extension system garbage-collects
   anything it did not install into `.local`, sweeping it into `.local/.~stale~`; Pillow vanished
   twice in one session mid-roster. It now lives in `tools/blender/pylibs` and `unit_lib` puts
   that on `sys.path`, so nothing Blender manages can take it away:
   `blender's python -m pip install --target tools/blender/pylibs pillow`
