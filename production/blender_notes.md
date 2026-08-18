# Blender notes — Broken Provinces: Dark Shadows

Project-local modelling conventions. Blender-universal lessons live in
`~/.claude/architect_knowledge/blender_lessons.md`.

## Blender

- Blender 5.0.1 at `C:\Program Files\Blender Foundation\Blender 5.0\blender.exe`.
- **Headless only** unless the owner asks otherwise:
  `blender.exe -b --factory-startup --python <script>`. Never attach to an open window.
- No `.blend` files and no `.blend1` backups are saved for generated assets. The build
  script IS the source; the `.glb` is the artefact.

## Axis / scale contract

- Blender build space: **X = length, Y = width, Z = up**. The glTF exporter's default
  `export_yup=True` maps Blender X -> glTF X and Blender Z -> glTF Y, so a model built
  "long along Blender +X" arrives in Godot long along +X with +Y up. No manual rotation.
- 1 Blender unit = 1 m, and the game is at real-ish scale but chunky: the shipped building
  kit has 12 m guild houses and a 62 x 75 x 48 m castle keep. Do not shrink props to
  "realistic" size to match a reference photo — match the kit.

## Measured density of the existing kit (`assets/models/buildings_joined/`)

| file | tris | verts | objects | materials | UV layers | dims (X,Y,Z) |
|---|---|---|---|---|---|---|
| MAGE_guildglb.glb | 72 | 146 | 1 | 2 | 1 | 12.60, 10.98, 13.00 |
| Mercenary_guild.glb | 72 | 146 | 1 | 2 | 1 | 12.60, 10.98, 13.00 |
| bank.glb | 152 | 314 | 1 | 2 | 1 | 12.00, 11.30, 11.00 |
| blacksmith.glb | 166 | 334 | 1 | 3 | 1 | 11.60, 9.60, 9.00 |
| castle_keep.glb | 583 | 1197 | 1 | 1 | 1 | 62.00, 75.29, 48.00 |

Conventions read off that table and followed since:

- **One mesh object per file, named the file stem.** Non-negotiable; the game addresses
  models by that name.
- **2-3 materials per asset** is the house norm. A single material is not required.
- Extremely low tri counts. 400-800 is the top of the range and belongs to hero-scale
  set pieces only.
- The kit is texture-atlas based (`<stem>_houses.png` etc). Untextured assets ship with
  base-colour-only materials instead — see below.

## Material contract for untextured assets

Principled BSDF, **base colour only**, roughness 1.0, metallic 0.0, specular 0. Exports as
a glTF `baseColorFactor` and lands in Godot as a `StandardMaterial3D` with `albedo_color`
set — no texture, no import step, no atlas slot consumed.

No UVs are emitted for these. **Risk:** if an untextured asset is later atlassed it needs
a UV pass, which the build script does not currently do.

There is also a vertex-colour path in the project (`assets/models/vertex_color.gdshader`,
`vertex_color_material.tres`, `ALBEDO = COLOR.rgb`). It is NOT used by the bridges: glTF
`COLOR_0` multiplies `baseColorFactor` and needs `vertex_color_use_as_albedo` on the Godot
side, which is one more thing to get wrong. Per-material base colours are unambiguous.

Wood palette in use (linear, dark aged):

| material | base colour |
|---|---|
| WoodBeam | 0.150, 0.108, 0.072 |
| WoodPlank | 0.235, 0.170, 0.110 |
| WoodPlankAlt | 0.315, 0.235, 0.155 |

## Bridges (`tools/build_bridges.py` -> `assets/models/bridges/`)

Game contract, re-stated because it is easy to break on edit:

- Origin = **deck-centre midspan at y=0** (the water surface). The game places by origin
  and yaws to face across the channel.
- **Length along +X.** Deck 6.0 m wide, deck top +1.2 m at BOTH ends of every variant.
- Support posts reach y=-3.5 m (sunk into the riverbed). 2 m end aprons ramp deck top to 0.
- **The game builds a box collider from the AABB.** The AABB is therefore a hard spec, not
  a by-product: keep every member inside +-3.0 in Y and at or above -3.5 in Z. Battered
  posts are the trap — see lesson 32/33.

Built values (verified by fresh re-import of the written GLB):

| file | tris | verts | AABB min | AABB max |
|---|---|---|---|---|
| bridge_wood_a | 444 | 888 | -9.000, -3.000, -3.500 | 9.000, 3.000, 2.200 |
| bridge_wood_b | 756 | 1512 | -9.000, -3.000, -3.500 | 9.000, 3.000, 2.610 |
| bridge_wood_c | 744 | 1488 | -12.000, -3.000, -3.500 | 12.000, 3.000, 2.250 |

`build_bridges.py` re-runs from an empty scene and self-verifies. Its checks — keep them,
extend them, do not delete them:

one mesh object · root named the file stem · tris in 200-800 · X/Y/Z extents to +-0.2 m ·
origin centred in X and Y to 0.02 m · object transform identity · no n-gons · no loose
verts · **Y-mirror symmetry of the raw vertex set** (catches an off-by-one in any
`for s in (-1, 1)` loop, which no extents check can see) · no zero-area polys ·
3 materials all used · buried coincident face-pair count reported.

## Reference used for the bridges

Timber trestle construction: bents of battered legs (~1 in/ft outward lean) under a cap
beam, sills tying the legs, sway X-bracing between them, longitudinal stringers carrying a
crosswise plank deck, raised parapet lips at the edges.
Sources: <https://en.wikipedia.org/wiki/Trestle_bridge>,
<https://familygardentrains.com/primer/bridges/trestle/trestle.htm>,
<https://romansinscotland.com/roman-bridge-building/>,
<https://www.swedishwood.com/building-with-wood/construction/a_variety_of_wooden_structures/wooden_bridges/>.
