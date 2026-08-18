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
| `build_unit.py -- render <cfg> <outdir>` | front / three-quarter / side / back, flat, Standard view transform |
| `render_infantry_check.py` | the five-figure comparison + squint test → `production/infantry_check.png` |
| `sync_uv.py` | pushes one blend's UV layer onto same-named copies in other blends (see "the drift trap" below) |
| `fix_horde_sheet.py` | one-shot, already run: relocated the orc face patch off the lizard face atlas |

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
  `"exports_glb": true`, then a hard blocker. All four race sheets are currently
  1.85–2.11 MB and every one of them blocks GLB export today.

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
