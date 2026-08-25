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
| bridge_wood_b | 740 | 1332 | -9.000, -3.000, -3.500 | 9.000, 3.000, 2.696 |
| bridge_wood_c | 744 | 1488 | -12.000, -3.000, -3.500 | 12.000, 3.000, 2.250 |

### OWNER RULING 2026-08-18: low-poly is not stepped-blocky

The first `bridge_wood_b` built its arch as seven flat plank slabs at stepped heights and
was **rejected**: *"isn't good as a bridge at all... make a solid object that bends over the
bridge instead of just staggered rectangles."* A and C were accepted as-is.

The standing rule that came out of it: **a curved form is ONE continuous solid whose
vertices are shared along the curve, never a chain of independent boxes.** Quantising a
curve into offset rectangles is not a PSX signature, it is just a broken curve — the era's
own assets bent their geometry and simply used few segments.

`Builder.strip(nodes, y0, y1, thick, mat_side, mat_top)` is the tool for this. It lofts a
rectangular cross-section along sampled curve points, sharing ring vertices between
segments, with vertical end caps so the X extents stay exact. `mat_top` accepts a
callable(segment_index), so **plank tone can alternate along a run without cutting the
geometry** — that is how B keeps its board read on a single unbroken surface. It is also
cheaper than boxes: B's deck is 14 segments of smooth arc for 116 tris where 7 separate
slabs cost 84, and the whole model dropped 1512 verts to 1332 at the same tri count.

`arc_z(x)` / `arc_nodes(n)` give the true circular arc (R = (h²+s²)/2h). Deck, stringers
and rails all sample the SAME function, so they cannot drift apart.

### Checks

`build_bridges.py` re-runs from an empty scene and self-verifies. Its checks — keep them,
extend them, do not delete them:

one mesh object · root named the file stem · tris in 200-800 · X/Y/Z extents to +-0.2 m ·
origin centred in X and Y to 0.02 m · object transform identity · no n-gons · no loose
verts · **Y-mirror symmetry of the raw vertex set** (catches an off-by-one in any
`for s in (-1, 1)` loop, which no extents check can see) · no zero-area polys ·
3 materials all used · buried coincident face-pair count reported.

Plus, for `bridge_wood_b`, the guard for the ruling above: **57 rays dropped onto the deck
centreline** must all hit, must sit on `arc_z` within 0.02 m, must show no vertical step
above 0.05 m between adjacent samples, and must crest at 1.80. The rejected stepped build
showed ~0.20 m jumps here; the delivered one measures 0.0032 m arc error and a 0.0400 m max
step, which is the arc's own slope. Any future curved asset gets the same ray-sweep guard.

## Reference used for the bridges

Timber trestle construction: bents of battered legs (~1 in/ft outward lean) under a cap
beam, sills tying the legs, sway X-bracing between them, longitudinal stringers carrying a
crosswise plank deck, raised parapet lips at the edges.
Sources: <https://en.wikipedia.org/wiki/Trestle_bridge>,
<https://familygardentrains.com/primer/bridges/trestle/trestle.htm>,
<https://romansinscotland.com/roman-bridge-building/>,
<https://www.swedishwood.com/building-with-wood/construction/a_variety_of_wooden_structures/wooden_bridges/>.


## 2026-08-18 - mounts library seeded (horse + undead horse)

`D:\Projects\Asset COllector\mounts\` - `bp_mounts.blend`, `exports/*.glb`,
`mount_atlas.png`, `contact_sheet.png`, `MOUNTS_README.md`, `tools/` (full re-runnable
pipeline). Read the README before touching any of it; the conventions below are binding on
the wolf, boar and fen drake, which are meant to derive from the horse.

* **Donor:** Quaternius *Ultimate Animated Animals* cow (CC0), already in
  `C:\Users\caleb\RECONgame\assets\world\animals\cow.glb`. Mesh + 28-bone quadruped rig +
  5 kept clips (Idle/Walk/WalkSlow/Run/Death). No geometry generated - a measured
  deformation field is applied to verts, to the rest bones AND to the baked location
  channels through the field's local Jacobian, which is what lets the CC0 clips survive
  turning a cow into a horse. That machinery is the reusable part.
* **Conventions:** metres; forward **-Y**, up **+Z** in Blender (forward **+Z**, up **+Y**
  in the GLB); origin at ground level centred between the feet; identity transforms on all
  four objects; flat shading; one material; nearest filtering.
* **Rider seat: (0.000, +0.071, +1.513)** - identical on both mounts, so a staged rider
  swaps between them with no re-fit.
* **Atlas contract:** 256x512, 4 cols x 8 rows of 64 px. col0 barrel (incl. shoulder),
  col1 legs, col2 head+neck, col3 dark accent. Row = colourway; **a swap is a pure V offset
  of 0.125 and nothing else.** Rows 5/6/7 are reserved for dire_wolf / boar / drake - a new
  species should be a new ROW, never a new sheet.
* **Numbers:** 796 tris each, 400 verts, 0 n-gons, 0 unweighted verts, weight sums exactly
  1.0. Withers 1.561 m, nose-to-tail 2.356 m, belly 0.865 m (horse) / 0.932 m (undead).
  GLBs 618/621 KB, embedded atlas 228 KB (texture budget law: nothing over 1 MB).
* **The shoulder belongs to the BARREL, not to head/neck.** The donor's `Shoulders` group
  was being sent to the head UV column, which laid the undead's cervical-vertebra bands
  across the forehand and read as a barcode. Any derived species must keep `SHLD` in
  `BODYREG` in `build_uv_mat.py`.
* Open soft spots, in priority order: the head is slab-sided and reads bovine head-on; chest
  depth is 0.71 m against a real ~0.78 m; the undead's ribs chevron where the barrel meets
  the neck (worth a UV tweak before the drake reuses the layout).

## 2026-08-18 — race proof #4 (lizardman) + REVIEW_LINEUP

### New files
- `assets/models/units/lizardmen/lizardmen_units.blend` (+ `README.md`, 5 renders)
- `assets/models/units/REVIEW_LINEUP.blend` (+ `REVIEW_LINEUP.md`)
- `production/review_lineup.png`
- `assets/textures/units/lz_units_sheet.png` — **1228×1024**, the only race sheet that is not
  1228×819. The canvas was EXTENDED downward so every original lizard cell keeps its pixel
  coordinates; the new strip lives at y 828–903.

### Conventions established here
- **Additive race parts go on their own mesh object**, so the body keeps 263/262/958/34.
  Lizard: `lz_spearman_snout` (16v/13p/24t, rigid 100% `mixamorig:Head`) and
  `lz_spearman_tail` (21v/20p/35t). The invariant did NOT have to bend.
- **Extra bones use clean names with NO `mixamorig` prefix** (`tail_01..04` under
  `mixamorig:Hips`). Mixamo clips key only `mixamorig:*`, so they stay drop-in and the
  additions hold rest. Lizard rig is 45 bones; every other race is 41.
- **Per-race sway clips** key only the added bones (`CLIP_tail_sway`, 48 frames @ 24 fps,
  `use_fake_user=True`, action unassigned and pose zeroed so the file opens at rest).
- **Head UVs are built by polygon-normal classification, never bbox-fit.** This is now the
  house method for all four races — see the lesson entry; it fixed the lizard, orc and undead
  heads in one pass.
- **Weapons are bone-parented by matrix** (recipe §2) and verified by measuring
  hand-to-weapon-axis distance; the gate is **0.0000 m** and all five figures meet it.

### Sheets — known-bad, do not trust blindly
- **`hd_units_sheet.png` (HORDE) contains the LIZARD face atlas**, not the orc one, plus a
  hand-pasted orc patch that straddled two atlas rows. The orc bruiser's head has been moved
  onto a proper orc face pasted at (44,588)–(118,636) from `other armies textures.png` cell
  r5c3 of the ORC & GOBLIN atlas. **Any future horde unit reaching for a face cell on that
  sheet will get a lizard.** The sheet wants a clean rebuild.
- Face atlases labelled "100 FACES (10×10)" are actually **9 rows × 10** — recipe §2 trap 4
  (sheet labels lie) confirmed again on the lizard atlas.
- Lizard atlas grid, measured: x0=23, pitch 37.1; y0=484, pitch 23.6; 9 rows.
  Orc atlas grid: x0=836, pitch 37.1; y0=487, pitch 23.6.
- `all skin sheets.png` §2 LIZARD SCALE HIDE grid: rows 61/146/229/312/395/477 (+~75 tall);
  columns dorsal 250–302, belly 308–357, tail 368–393, crest 412–473.

### Colour/value gate worth automating
Race cells measured **28–48 mean luminance against the shipped human's 85–104** and rendered as
a black blob. Every new race sheet should be checked against the human's cell luminance and
lifted by a solved per-cell **gamma** (not a multiply — a multiply blows highlights). For faces
where sockets must stay black, use a **levels stretch** instead so the dark end is preserved.

### Undead stature correction (Caleb, this session)
Both undead heads were **1.117 W / 1.153 D / 1.108 H** vs the human (the MediEvil oversize
rule). He ruled that too big. Scaled 0.91 about the neck joint → **1.008–1.05**; the shrunken
0.6 neck carries the ratio instead. Applied to skeleton AND revenant together.

---

## 2026-08-18 — mounts pass 6 + undead torso, and a WARNING about concurrent edits

**Scope note.** This agent began with the whole review-lineup defect list and was narrowed
mid-task to the MOUNTS ONLY, after a parallel agent was spawned for the humanoids. Work on
the humanoids had already been completed and SAVED before the narrowing. Anything the other
agent does must be reconciled against the following, which is already on disk:

| file | what was already changed, and when |
|---|---|
| `assets\textures\units\ud_units_sheet.png` | level-lifted (lift 0.10, gamma 0.70). `.orig` beside it is the pristine copy, recovered bit-identically from REVIEW_LINEUP.blend's packed image. |
| `assets\textures\units\hd_units_sheet.png` | level-lifted (lift 0.06, gamma 0.78), same `.orig` arrangement. |
| `assets\textures\units\human_units_sheet.png` | arm + hand + neck skin islands painted into free space at px (40,700)-(136,744) and (150,700)-(182,724). |
| `undead_army\undead_army_units.blend` | skeleton AND revenant: torso ring schedule, D/W, sternum, torso-front UV re-projection. Saved. |
| `horde\horde_units.blend` | sheet reloaded + repacked. Saved. |
| `human_empire\human_empire_units.blend` | 70 degenerate-UV polys re-mapped to real cylindrical islands. Saved. |

**Tools written (all re-runnable, `tools\blender\units\`):**
`lift_unit_sheets.py` (PIL) · `paint_human_arm_islands.py` (PIL) · `fix_human_arms.py` ·
`fix_undead_ribcage.py` · `build_review_lineup.py` (**written, NOT run** — untested).
All are idempotent; re-running them converges rather than compounding.

### Measured numbers, so nobody re-derives them

Body-texel mean luminance (area-weighted, sRGB, sampling each poly's UV centroid AND its
corners; `HEAD` = z>1.55, `ARM` = |x|>0.24):

| unit | BODY before | BODY after | frac(L<40) before → after |
|---|---|---|---|
| human (accepted benchmark) | 133.5 | 133.5 (untouched) | 0.12 |
| skeleton | 84.5 | **141.9** | 0.27 → **0.00** |
| revenant | 86.9 | **143.5** | 0.26 → **0.00** |
| orc | 96.7 | **134.1** | 0.10 → **0.00** |
| lizard | 139.0 | untouched — already above the human | 0.03 |

Undead torso, half-width in X (metres), against `skeleton-and-gore-craft` §9:

| | before | after | gate |
|---|---|---|---|
| pelvis | 0.1600 | 0.1575 | pelvis/thorax 1.00–1.15 → **1.05** |
| waist | 0.0883 | 0.0519 | waist/thorax ≤ 0.35 → **0.346** |
| thorax low | 0.1350 | 0.1500 | must be the WIDEST ring → yes |
| thorax up | 0.1699 | 0.1125 | up/low ≤ 0.80 → **0.750** |
| chest D/W | 0.651 | **0.700** | 0.70 ± 0.10 |
| sternum lead | +48.5 mm | **+29.9 mm** | 10–20% of depth → **0.142** |

**The instruction that had to be overruled by measurement.** A mid-task brief said the
ribcage is widest HIGH and narrows downward. The skill's reference measurements (two
independent models, agreeing) say the opposite: the bony thorax is widest ~25% up from the
thorax bottom and tapers to 39% at the inlet. Built to the measurement. A living male chest
IS widest high, at the pectoral line — inverting that taper is half the reason a shrunken
human donor reads as a woman.

**Do not rebuild the undead limbs.** 169/263 verts already carry the approved shrink
schedule; the reference shaft/joint ratio is 0.487 against Caleb's 0.50/0.90. His eye was
right. A span-based comparison (max−min) cannot see radial thinning and will tell you the
skeleton is identical to the human — that is `psx-npc-pipeline` FAILURE MODE 2, and it was
asserted out loud during this session on exactly this mesh.

### Still open on the humanoids (handed over, not done)

- `hd_units_sheet.png` is the FULL three-army master (lizard | undead | orc-goblin columns),
  not a horde sheet. It carries a pasted orc face patch sitting inside the LIZARD face atlas
  region. Any future horde unit reaching for a face by position gets a lizard. The safe fix
  is to RELOCATE the patch to free space and translate the orc's face UVs by the same delta
  (pure translation, measurable), then restore the overwritten lizard cells from the master —
  NOT to rebuild the sheet, which breaks the orc's approved face.
- Lizard bone spear measures 2.57 m against the armory's 2.25 m footman's-spear convention.
- Orc tusk size and the skeleton crown diamond artifact remain Caleb's taste calls.
- The undead torso cell is 35×37 px stretched over the whole front; it is legible but mushy.
  That is the source cell's resolution, not the mapping.

## 2026-08-18 — the unit pipeline became a script (`tools/blender/units/`)

Read `tools/blender/units/README.md` before touching any unit. Units 1–5 were
exploration; everything after runs through `build_unit.py`.

* `unit_lib.py` — the measured laws, the reusable ops, the gate suite. Import it;
  never copy its numbers into a new script.
* `build_unit.py -- gates-all` — 95 checks across the five shipped units. **Run
  it after any change to a unit blend, a sheet, or a tool in that folder.**
  Currently `ROSTER GATE: PASS`.
* `build_unit.py -- build <cfg>` derives a NEW unit from an approved sibling
  (recipe §4 step 1) and **refuses to save if a gate fails**.
* `render_infantry_check.py` → `production/infantry_check.png`, the five-figure
  comparison plus the 96/64/44 px squint test.
* `sync_uv.py` — pushes one blend's UV layer onto same-named copies elsewhere.
* `fix_undead_ribcage.py` is **SUPERSEDED, do not re-run** — its band-based ring
  membership disagrees with `unit_lib.SKELETAL_TORSO_TARGETS` and it takes no
  filepath on `save_mainfile`.

### Lessons that cost real time this session

1. **A race treatment must be an ABSOLUTE target table, not a relative scale.**
   Two agents each applied "pinch the waist" to the same file. Because the second
   pass wrote absolute body-space coordinates it converged instead of compounding;
   a `×0.85` would have halved the waist twice with no way to tell from the file.
   `SKELETAL_TORSO_TARGETS` is the pattern.
2. **Blender 5 renders through AgX by default and it crushes flat PSX textures by
   about a stop.** A first look at the skeleton through AgX said "this figure is
   a near-black blob"; the packed sheet actually measured mean L 156 against the
   human's 152. Always set `view_transform = 'Standard'` before judging a value
   pass. `unit_lib.RENDER_VIEW_TRANSFORM` exists so nobody forgets.
3. **Measure the image PACKED IN THE BLEND, not the file on disk.** There are two
   copies of every sheet (`assets/textures/units/` and
   `assets/models/units/textures/`) and they were not identical. What renders is
   the packed one.
4. **`obj.dimensions` is the LOCAL bounding box × object scale, not world**, and
   it is **cached from the evaluated depsgraph** — it does not update when you
   write vertex coordinates. Reading it as a world axis scaled a spear's
   cross-section by 56× and the assertion that should have caught it re-measured
   the stale value and passed. Re-measure from raw verts.
5. **Bone data is armature-local; vertex data is body-local**, and these bodies
   carry a non-uniform (1, 1.13, 1) object scale plus a parent inverse. Mixing
   the two spaces in a radial limb scale sheared every limb it touched — obvious
   in one render, invisible to every span check.
6. **A hard `weight > 0.5` group membership tears a limb** at the group boundary:
   the boundary ring moves and its neighbour does not. Blend the scale by the
   vertex's own weight so it fades out across the seam.
7. **Every race blend carries its own copy of `he_spearman_body`.** Fixing the
   human in `human_empire_units.blend` left three stale copies with 70 degenerate
   UV polys each. Fix a shared body once and `sync_uv.py` the copies, or gate for
   it — this is the RECON VC/NVA divergence class.
8. **`ortho_scale` applies to the LARGER pixel dimension.** A 420×760 portrait
   frame at ortho 2.10 shows 1.16 m of width and cuts the hands off a 1.611 m
   T-pose.
9. `Image.save()` on a path ending `.orig` raises `unknown file extension` —
   pass `format="PNG"` explicitly.

### Sheet facts established

* `hd_units_sheet.png` is the **full three-army master** (LIZARD | UNDEAD | ORC &
  GOBLIN, each with its own 100-face atlas). That is correct, not a defect. The
  ORC face atlas is the **right third: x 820–1210, y 484–700**. Reach there, not
  into the left third.
* The per-race unit sheets are all copies of one master with race-specific pastes
  and a per-race value lift. `hd_units_sheet.png.orig` and `lz_units_sheet.png`
  are bit-identical outside the three orc pastes, which is what made the lizard
  cells recoverable.
* The value lift is a **pure per-channel LUT**, solvable from `<sheet>.orig` →
  `<sheet>`, so restored pixels can be pushed to the right brightness exactly.
* **Never source pixels from `D:\Projects\Asset COllector\` to patch a unit
  copy.** The unit sheets were re-composited; the master's legend text lands
  across the figures' chests. Respect the `.orig` guard.
* `hd_units_sheet.png` is now **1228×903** (extended downward, y 828–879 holds the
  orc face patch). Every original cell keeps its pixel coordinates — same
  precedent as the lizard sheet's 819 → 1024.

## 2026-08-18 · REVIEW_LINEUP.blend rebuilt from current race blends

`assets\models\units\REVIEW_LINEUP.blend` is an APPENDED SNAPSHOT, never a source.
It went stale within an hour last time (saved 16:25, sources moved to 18:16) and a
review off a stale snapshot is worse than no review. **Check source mtimes against
the snapshot before trusting it, and re-append rather than editing it.**

Rebuild recipe that works over the MCP bridge (`bpy.data.libraries.load` is a
silent no-op there — see the global ledger):

```python
d = blend_path + os.sep + "Object" + os.sep
bpy.ops.wm.append(directory=d, files=[{"name": n} for n in names], link=False)  # ALL names in ONE call
```

Per figure the names are: `PSXRig_<race>` plus every `<prefix>_*` mesh. Weapons for
the undead and the orc are NOT in the race blends — they were bone-parented in the
lineup and must be carried across by copying `parent_type` / `parent_bone` /
`matrix_basis` / `matrix_parent_inverse` onto the freshly appended rig.

Lineup layout (current): six figures at x = −4.5 −2.7 −0.9 +0.9 +2.7 +4.5, spacing
**1.8 m** (1.5 m let the skeleton's sword and the orc's fist touch), y = 0, feet at
z = 0, all rotated (90°, 0, 0) so they face **−Y**. Mounts behind at y = +5.2,
x −2.4 and +3.6 — at y +3.2 the undead horse's skull sat inside the orc's head
silhouette. Ground plane 18×14, one sun, Workbench + TEXTURE + shadows + cavity.

Live-window framing left for Caleb: SOLID/TEXTURE, overlays off, armatures hidden
(`hide_set`), nothing selected, `view_location (0.2, 1.4, 1.75)`, `view_distance 12.6`,
`space.lens 55`. Remember the viewport applies lens VERTICALLY — at lens 40 /
distance 15.9 the row filled only 39 % of the window.

Re-render the review image with the same camera: `LineupCam`, loc (−3.2, −14.0, 3.4),
lens 40, 2200×760 → `production\review_lineup.png`.

---

## 2026-08-18 — UNDEAD RIBBING PASS + the instrument defect it exposed

Caleb: *"we should be using the skin sheet for the skeletons and stuff."* He was right.

### What changed
* `ud_skeleton_body` now samples **painted bone**, not the clothing sheet. Source is
  `D:\Projects\Asset COllector\all skin sheets.png` §3 UNDEAD BONE & ROT, **row 5**
  (measured: row 5 has the highest ribcage-front contrast of the six colourways).
* New tool `tools/blender/units/build_undead_sheet.py` composes a **256×256** atlas of
  only the cells the unit samples. `ud_units_sheet.png` went **2,038,466 B → 96,255 B
  (−95.3%)** and the unit is now inside the 1 MB texture law instead of blocked by it.
  The cell table is written next to it as `ud_units_atlas.json`, so sheet and mapping
  are generated from one source and cannot drift.
* New command `build_unit.py -- retexture <cfg>`. `build` could not do this job: the
  skeleton is APPROVED and `build` would re-derive it from the human donor. `retexture`
  touches UVs and materials only and **asserts `vhash` is unchanged end to end**.
* The **revenant is CUT**. It stays in the blend under the fossil law, parked on
  `ud_units_sheet_legacy.png` (the old 1228×819 garment sheet, preserved on disk) with
  the old `ud_units_mat`. Its config stays in `configs/` on purpose so `gates-all` keeps
  proving the cut unit was not broken by the skeleton's retexture. It is out of
  `render_infantry_check.py`.

### THE INSTRUMENT WAS BROKEN — read this before trusting any older luminance number
`sheet_luminance()` applied a linear→sRGB transfer to `image.pixels`, which for a BYTE
image is **already sRGB** (`byte/255`). Every luminance number this pipeline printed
before 2026-08-18 was wrong in the same direction: darks inflated, contrast crushed.
The tell was a p5 of exactly `88.197` returned for every region on two different sheets.
Corrected, the roster reads:

| unit | mean | p5 | p95 | spread | contrast | frac<40 |
|---|---|---|---|---|---|---|
| human spearman (**the benchmark**) | 90.0 | 4.7 | 144.0 | 139.3 | 8.97:1 | 0.157 |
| skeleton lord — BEFORE | 93.5 | 25.0 | 180.6 | 155.6 | **5.12:1** | 0.159 |
| skeleton lord — AFTER | **118.6** | 25.0 | 200.6 | **175.6** | **5.31:1** | 0.335 |
| revenant (cut) | 97.9 | 25.0 | 179.5 | 154.5 | 5.09:1 | 0.141 |
| orc bruiser | **73.4** | 20.5 | 140.8 | 120.3 | 4.62:1 | **0.307** |
| lizardman | 88.6 | 22.0 | 152.0 | 130.0 | 4.74:1 | 0.151 |

The old "2.29:1" undead figure was an artefact of the broken transfer. **Contrast was
never the real defect — structure was.** The chest was wearing a garment cell; now it
wears a ribcage.

`luminance_ref` is therefore recalibrated to **89.1**, the human's corrected mean, in all
five configs, and the frac-below-L40 ceiling is derived from the benchmark's own 0.162
rather than a made-up 0.15 (a gate the accepted benchmark fails is a mis-calibrated gate).

### OPEN FOR CALEB — the orc now fails two value gates
`orc_bruiser` measures mean **73.4** against the roster floor of 74.1, and **30.7%** of
its body texels below L40 against a ceiling of 20.2%. This is **pre-existing and was
always true** — it only became visible when the instrument was fixed, and its lift in
`lift_unit_sheets.py` was tuned against the corrupted numbers. It is a one-command fix
(re-lift `hd_units_sheet` from its `.orig` with a stronger curve) but it **brightens an
approved unit**, so it is his call and has been left alone. `ROSTER GATE: FAIL (5 units)`
is entirely this.

### Bone texturing rules established here
* A **bone unit** is gated by skeleton-and-gore-craft §7 (contrast ≥5:1, spread ≥110,
  mean ≥100), not by the flesh benchmark. Set `"bone_texture": true` in the config.
  The flesh gate is arithmetically unsatisfiable by real bone art: a painted ribcage is
  ~50% cavity by area, so hitting a mean of 137 means lifting the cavity to ~L60 and
  flattening the value structure — the exact grey-mannequin defect the law forbids.
* Bone and cavity move in OPPOSITE directions, so the sheet's house lift curve is wrong
  for bone. `build_undead_sheet.py` uses a **knee**: compress below the knee into a
  narrow dark cavity band, gamma-lift above it into the pale.
* Crop limb-bone cells to the **shaft**, not to the printed cell. A limb's circumference
  is normalised across the whole cell width, so the painted black backdrop wraps the
  upper arm and reads as a hole through the deltoid.
* Mirrored islands (sternum, spine, pelvis) need `"symmetric_u": true`. A bbox fit put
  the painted sternum 13% of the chest width off-centre; symmetric registration took it
  to 0.50 px.

### THE BODY FACES −Y. Measured, recorded in `unit_lib.BODY_FRONT_AXIS`.
`LeftToeBase` is 147.0 mm along −Y of `LeftFoot` on every `us_base_v3` descendant, and
the face island lands on −Y. So `y-` polys are the CHEST. The first ribbing pass assumed
+Y and rendered a skeleton with the spine down its chest — **no gate caught it, a render
caught it in ten seconds**. Note `TORSO_RINGS` calls +Y "front", so `torso_gate`'s
front-midline row is really measuring the spine ridge. Both midlines protrude on this
figure (spine +20.0/+25.0 mm, sternum +30.3 mm) so it has never returned a wrong verdict,
but the names are inverted and the figure is frozen, so it is flagged, not swapped.

### Measured on the finished figure
* vhash `9ac4ce3b` **unchanged** (silhouette frozen, as approved) · uvhash `4dbbec71` → `e930a874`
* fingerprint 263/262/958/34 · weights 1.0000–1.0000 · 0 unweighted · 0 orphans · 0 degenerate UVs
* sternum registration **0.50 px** off cell centre (1.2% of cell width; 0.5 px is the quantisation limit at 42 px)
* rib pitch **9.80 texels = 56.7 mm** · median chest triangle height **16.07 texels** ·
  **moiré ratio 0.610** — clear of the 0.99 that produced the horse's beat pattern
* `retexture` re-run on the saved file leaves uvhash `e930a874` → `e930a874` (idempotent)

## 2026-08-18 — HORSE SKELETON DONOR: STUDY-ONLY
`horseskeleton.fbx` (28 anatomical parts, 13,316 tris, 105 bones, 2×2048² textures).
**The archive contains no licence, no README and no attribution.** Under the standing
rule that is study-only: measure it, port the proportions, do not ship its geometry.
Its measured proportions have been written into `skeleton-and-gore-craft` §6, which had
asked to be re-grounded the moment a real horse skeleton could be had. Headline: the old
derived guess of thorax **W/H 0.55–0.65 was wrong — the real value is 0.845.** The
silhouette levers are the open underline (23.9% of stature) and the loin pinch (0.267 ×
thorax), not lateral flattening.

## 2026-08-18 · Goblin unit — pipeline location and the re-entry rule

- Goblin build scripts now live at **`tools/blender/units/goblin/`** (lifted out of a session
  scratchpad, so they survive). Unit docs: `assets/models/units/horde/GOBLIN_README.md`.
- **`goblin_units.blend` owns only the goblin.** `horde_units.blend` in the same folder is the
  ORC and is a different owner's file. The human spearman rides along inside the goblin blend as
  a read-only comparison donor and is gated on its vertex hash — do not edit `he_*` objects.
- **The goblin chain restarts at `s1_build.py` or not at all.** `s6_uv_mat.py` works in the
  donor's 1228×819 UV frame; `s6b_compact.py` then rewrites every UV into the shipped 256×128
  frame. Re-entering at `s6`, or running `s7_spear.py` after `s6b_compact.py`, leaves part of
  the unit in the stale frame and it samples the wrong texels. Both stages now guard on the
  size of `gb_units_sheet` and abort with the restart instruction. Verified: full rebuild from
  `s1` reproduces all three UV hashes and a byte-identical `gb_units_sheet.png` (sha1
  `6076e88b…`, 25 202 B).
- **The compact unit-sheet approach is the answer to the 1 MB texture law here.** Crop the
  working sheet to only the cells the unit samples and translate the UVs onto the small canvas —
  a pure per-rect translation, so texel density is unchanged. Goblin ships at **25.2 kB** where
  the other unit sheets are 1.85–2.11 MB full-master copies that already block GLB export. Worth
  applying to the rest of the roster.
- **Masters in `D:\Projects\Asset COllector` are READ-ONLY.** Composite from them into a working
  sheet in the scratchpad; never source pixels from another unit's sheet to patch one. The
  `<sheet>.orig` guard exists because a prior pass rendered master legend text across unit
  chests. `hd_units_sheet.png` specifically is known to contain the LIZARD face atlas plus a
  mis-pasted orc patch — do not treat it as a source.
- **Race hue separation is a measured contract, not a vibe.** Goblin is on §4 ORC & GOBLIN SKIN
  **row 6** (lightest, most saturated); the orc is on a dark row of the same section. If either
  moves rows, re-measure the separation — it was 32.0° of hue at matched luminance.
- Useful checks now in `tools/blender/units/goblin/`: `inspect_unit_state.py` (objects, UV
  ranges in both candidate frames, weights, collisions), `verify_spear_texels.py` (does each
  weapon poly sample its own swatch, judged against the donor GLB's material split),
  `sheet_stats.py` (per-region contrast, dark-pixel fraction, tone-match deltas),
  `measure_master.py` (re-derives the master's cell grid by run-detection), `squint.py`
  (96/64/44 px downscales plus the value spread that survives).

## Body-skins conventions established 2026-08-18 (human / orc / lizardman)

* **Repaint texels under an UNCHANGED wrap wherever possible.** `he_spearman_body`
  is copied into four other race blends as a scale reference, so a UV edit in the
  human file costs a `sync_uv.py` run into all four — one of which usually belongs
  to another agent. Repainting improves every copy at once and cannot desync.
* **Every unit records its TONE ROW.** Human = `all skin sheets.png` §1 v3
  (chosen by measurement, max channel delta 1.15 against his face cell).
  Orc = §4 v3, the greenest row (hue 54.0°); goblin is on the yellower v5/v6 so
  the two horde bodies separate by hue. Lizardman = §2 v6, olive/earth, nearest
  in hue to his approved head cell.
* **Tone-match estimator: face-cell PAINTED MEAN vs body PAINTED MEAN**, like for
  like, threshold L > 25 so the cells' black surround does not vote. The human
  was matched to a bright-half estimator before this pass and therefore sits ~23 %
  above his own face-cell mean — legible as lit forearms against a helmet-shaded
  face, left alone because he is approved, but new units use the like-for-like
  number and report both.
* **Countershading is allowed and must be stated.** The lizardman's dorsal sits at
  0.88× and his belly at 1.12× the head tone.
* **Contrast may never fall.** Every skin pass asserts the repainted rect's p95/p5
  is at least as high as what it replaced (−0.6 tolerance) — a "tone-matched"
  repaint must not quietly flatten a surface into FAILURE MODE 8.
* **Sheets are shrunk by BLANKING unsampled texels, never cropped** — see
  `tools/blender/units/README.md`. All three of these races are now under 60 KB.
* **`or_bruiser_tusks` is deliberately asymmetric** (123.5 mm vs 114.3 mm, splay
  12.3° vs 10.0°). Never run a symmetry pass on it.

## 2026-08-18 night · HUMAN EMPIRE ROSTER — conventions the next three races inherit

Seven units in `human_empire_units.blend`, `gates-all` PASS across all four race blends.
Full record: `assets/models/units/human_empire/README.md` §0 and §7.

* **A roster variant is a UV TRANSLATION, never a re-unwrap.** Face, clothing, arm and neck
  islands each move as a pure pixel translation of the approved wrap. The five named rects
  partition the body exactly — 42 + 150 + 62 + 8 = 262 polys — and `probe_uv_partition.py` proves
  it. An unclaimed poly means the variant is still wearing part of the blueprint's coat.
* **`vhash` is identical on every unit of a race; `uvhash` is what varies.** Human roster: all
  seven at `e1409081`. Record both per unit; a `vhash` that moves is a bug.
* **Every unit gets its OWN painted skin strip.** Only 3 of the human atlas's 259 faces sit within
  2/channel of the blueprint's, so a shared strip forces either identical men or a broken
  TONE-MATCH LAW. A strip is 4 224 texels — cheap, and the mask discards the surroundings.
* **Face cells need a warmth floor, R−B ≥ 55.** `face_tone` takes the brighter warm half of a
  cell; on a white-bearded face that half IS the beard, and arms gain-matched to it come out
  ashen. Measured norm across the human atlas is R−B ≈ 62.
* **Garment cells are value-lifted per unit into the unit's own sheet copy** (the master in
  `Asset COllector` is never written). Only 8 of 40 cells in the useful bands clear the dark-blob
  gate unaided and all eight are cream — obeying the sheet means a monochrome army, and
  UNIT_BUILD_RECIPE §4b says the sheet is a palette, not a constraint. Lift by
  **gamma-on-luminance, scale-the-pixel** (a per-channel gamma desaturates), targeted through
  `clothing_footprint.json`, with the shadow fraction constrained explicitly.
* **Two units may not share a garment cell** — the lift is in place and would be applied twice.
  The composer asserts it.
* **Roster layout pitch is 2.2 m** on the armature object's X. The T-pose span is 1.611 m and a
  shield reaches x +0.913.
* **Weapons come from `Asset COllector\armory\exports\<race>\` unchanged**, flat-coloured, zero
  embedded images, lengths asserted against the armory manifest and never rescaled. House
  placement: rotate +90° about X to stand the weapon through the hand as the approved spear does.
  Exception: a crossbow stood up reads as a crucifix — carry it level, muzzle forward (−Y).
* **Helmets are vertex edits of one kettle donor** (`unit_lib.edit_helm`): `skirt`, `brim_scale`,
  `brim_sweep`, `crown_raise`, `comb`, `nasal`. 124 tris in, 124 tris out, every op absolute in
  the donor's coordinates so a re-run cannot double-apply. The coif skirt MUST be azimuth-scaled
  or it closes over the face.
* **`shrink_unit_sheet.py --keep <rect>`** exempts the TONE-MATCH LAW's own rects from the mask.
  Without it the gate swings by up to 3.4/channel with nothing rendered having changed. Human
  sheet: 21 rects, 3 087 texels, 0.3 % of the canvas, final size 0.144 MB.
* **Pillow now lives in `tools/blender/pylibs`**, not Blender's extensions `.local` — the
  extension system sweeps that path and Pillow vanished twice mid-session. `unit_lib` adds it to
  `sys.path`, so importing `unit_lib` first is enough.
* **`build` removes a previous attempt at the same unit before deriving**, so it is re-runnable
  against the family file it writes into instead of leaving `.001` corpses in the blend.
* **Roster render is 40° azimuth / 20° ELEVATION.** At elevation 0 every flat prop is edge-on: the
  crossbow rendered as a single line and the shield as an outline. 20° is also roughly the angle
  the RTS camera looks down at these men.

## 2026-08-19 · ARMOUR IS ON THE ROSTER — and what wearing it taught

Full record: `assets/models/units/human_empire/README.md` §8 (armour) and §9 (clothing).
`gates-all` **PASS, 12 units, 391 checks.**

### Attaching a library piece is one translation — but only because it was built that way
`D:\Projects\Asset COllector\armor\` exports every piece with its **origin on the attach bone's
head**, and every plate is the race body's own surface pushed out along its normals. So
`world = Translation(rig.matrix_world @ bone.head_local)` places it exactly, with no rotation and
no scale, on any figure of that race at any x. `unit_lib.place_armour` is that one line plus
`view_layer.update()` (the armature's `matrix_world` is cached, and a roster figure's armature has
just been moved). Verified before committing to it: **35/35 human pieces, 0 vertices inside the
body, every vertex within 200 mm** — measured on the roster's own posed body, not inherited.

* **The bone comes from the library manifest, never from a config.** A hand-typed attach list
  checks the author's memory; the pieces that ship wrong are the ones nobody thought about.
* **`oversized` is read from the manifest too**, so the "is it floating" gate can only be
  waived by the library's own flag — a piece cannot become exempt by being renamed.
* Armour is **separate objects, always**. Merging it into the body breaks 263/262/958/34.

### A LIBRARY REVIEWED ON A GREY MANNEQUIN CANNOT KNOW ITS OWN VALUE
The armour library's flat palette measured **`arm_steel` L194.5, `arm_mail` L158.3** against this
roster's body benchmark of **L89.1** — 2.2× the value of everything it is worn over. Every
cuirass rendered as a blank white slab and it flattened the two units whose clothing had just been
fixed. The library is not at fault and its own gates were right: `ARMOR_README` §9 says in as many
words that its review renders use a flat grey stage body. **Nothing in a library's own process can
see how its palette sits on a painted asset — that is the consumer's measurement to take.**
`tools/blender/units/tone_armour_materials.py` re-tones the roster's copy to absolute sRGB targets
(steel 130, mail 105, leather 92, leather_dk 74), one scalar per material on the LINEAR base
colour so H and S survive, `diffuse_color` written to match because Workbench reads the viewport
colour for an untextured slot. Absolute targets, so it is idempotent — a second run reports 1.000.

### The 124-tri roster helms beat the library's helms, and the render is the only reason we know
A · roster `nasal_coif` 124 tris textured — a helmet. B · library `t4_sallet` 52 tris — a box with
a slot, with a visible neck gap in profile. C · library `t2_kettle_hat` 36 tris — a flat disc over
a black void, the face never reads. **No library helm ships on any unit.** The library's own
README had already flagged its helms as the weakest read; this is the picture that settles it.
Re-take the decision if the library ever rebuilds them at a higher budget.

### The clothing defect was a GARMENT SET, not a colour
`set11` is a TABARD set: its cell paints one full-length gown, so the body's LEG islands land on
the lower half of the same garment and the man is one unbroken block of colour from collar to
ankle. That is the whole of "the red swordsman and blue sword-and-shield look like colour fills",
and no value or saturation number can see it — both cells passed every gate. Vest-plus-hose sets
(`set2`, `set3`, `set8`, `set1`) have a real break at the waist. **Check what a garment cell
DEPICTS before reading its statistics.**

Two further things this pass measured:
* **The value lift compresses ratios**, so a cell's post-lift `rel_sd` (sd/mean) and `p95/p5` are
  what predict a flat read — not its raw contrast. Benchmark is the spearman at 0.472 / 9.35.
* **A lift gamma below ~0.30 is lifting near-black into colour speckle.** `set0_cw0..3` solve to
  0.026–0.255 and rank top of every structure statistic *because of the speckle*. Gamma is the
  cheap tell; the picture is the confirmation.
* **The musketeer scores worst on both structure numbers (0.341 / 3.31) and reads best.** He wears
  a full-length coat, which legitimately has no waist break, and carries 1 580 unique colours.
  Changing him on the statistic would have made the roster worse. Left alone deliberately.

### One latent bug found and fixed
`build_unit.py`'s `gear` path (copy a weapon from a sibling rather than importing from the armory)
had **never run** — every shipped unit uses `gear_import`. `obj.copy()` carries the DONOR's bone
parenting, so `g.matrix_world` is the donor's world position on the PARENT unit's armature; without
adding this unit's `x_offset` the weapon stands where the donor is, a roster pitch away from its
owner's hand. Same class as the helm's `dx`, same fix. Found by using the path, not by reading it.

## 2026-08-19 · THE FACE ATLAS GRID DRIFTS, AND A HELM'S SCALE WAS BEING SILENTLY WIPED

Caleb: *"some of their faces arent set right and i resized a helmet to properly fit the head,
work on changing that for everyone."*  Two unrelated defects; the second was not the first's cause.

### The face rows are 38 faces at a drifting pitch, not 37 at a fixed 31.8
`build_human_sheet_cells.py` laid the face atlas out as a uniform grid.  The master's real
columns drift, so the error accumulates along a row: `c0` is right, `c12`/`c17` are **9 px** off
and `c22`/`c26` **8 px**.  A cell cut 8 px right of its face drags the black gutter onto the head,
and that gutter is what wrapped around the right side of five men's skulls — swordsman,
sword&shield, archer, crossbowman and siege crew all rendered with the face shoved to one edge
and the rest of the head a dark void.  The spearman and the musketeer read correctly for one
reason only: `c0` and `c36` happen to sit where the uniform grid predicted.

* **Detect the gutters, do not assume a pitch.**  Column-mean luminance over the row band, runs
  below L12 are gutters; 38 runs per band, widths 25-29.  Snap each named cell to the run its
  centre falls in.  Names are preserved, so a config that says `face_r1_c17` still means that man.
* **Measure on the MASTER, never the working sheet.**  `shrink_unit_sheet.py` blanks every texel
  no mesh samples, so on the shipped sheet only the cells already in use survive — run detection
  there finds 3 runs in a 38-face row and looks like a catastrophe instead of a crop.
* Width and aspect were fine (0.84-0.93 against the source island's 0.871).  The fix is a pure
  **translation**, which is what the roster's own law demands of a variant.
* The corrected rects are in `human_sheet_cells.json` with a `face_grid_note`.  Only the five
  broken cells were moved; `c0` and `c36` were left alone so the approved spearman is untouched
  (his composed strips diff by <= 1/channel against the shipped ones).

### `bone_parent_by_matrix` overwrites `matrix_basis` — so the donor's SCALE never survived
Every helm is `donor.copy()` of `he_spearman_helm`, which carries object scale **1.05/1.05/1.10**
in the blend.  The build then bone-parented it with a world matrix built from a bare
`Matrix.Translation`, and since the routine *assigns* `matrix_basis`, the scale was silently
discarded.  Every derived helm shipped 5-10 % smaller than the kettle hat Caleb approved, and no
gate could see it because tris, bone and clearance all still passed.  The world matrix now carries
`Matrix.Diagonal(scale)`; the siege crew and the armoured spearman land on the approved
spearman's numbers exactly (side 58.1, front 43.1, back 60.4, crown 30.4 mm).

### A helm fit is a SEAT, and the seat does not transfer between helm families
Caleb's own resize, measured off his live session: scale (1.4031, 1.2306, 1.0736) about the helm
origin, world delta (-0.001, -0.018, **-0.040**).  The -40 mm is the substance of it — the coif had
been perched **49 mm clear of the skull** and he sat it down.  Now a config `fit` block, so it
rebuilds.

* **The seat is per family.**  A coif has no `crown_raise`; his 40 mm drop put the archer's and
  crossbowman's helms **13 mm INSIDE the skull** (crown clearance -13.3).  Solved per unit to land
  on his own 21.9 mm: archer -5 mm, crossbowman -13 mm.  Both had been *intersecting the face*
  at -8.8 mm before any of this.
* `unit_lib.hold_front_rim` raises the front rim by the seat depth, azimuth-weighted exactly like
  the `skirt` op that cut the aperture, so seating a helm no longer closes it over the eyes.
* **The nasal+coif still reads as a fanged mask at close range and it is NOT the fit.**  Rendered
  at four seat depths (40/26/14/4 mm) the three triangular plates are identical — they are the
  `nasal` op's own geometry (verts driven to y -0.115, z -0.105), not the rim raise.  Fixing it is
  donor modelling, not a resize.  **Open for Caleb.**

### One stale gate was hiding a whole unit's fix
`[FAIL] he_crossbowman_crossbow armory length 0.7 m -> 0.7400 m`.  The armory rebuilt the crossbow
today (272 tris) and the config still asserted the old length, so `build` refused to save and the
crossbowman kept his broken face through two rebuilds while every other unit took the fix.
Weapons are never rescaled, so the **assertion** was what was wrong.  Lesson: a build loop that
greps only for `[PASS]` reports success while a unit silently never writes — count `[FAIL]`.

---

## 2026-08-22 · Horse tack — conventions this project now has

`D:\Projects\Asset COllector\mounts\bp_mounts_tack.blend`, built by
`mounts/tools/build_tack.py`, verified by `mounts/tools/verify_tack.py`.
Full write-up in `MOUNTS_README.md` under 2026-08-22.

**`tack_atlas.png` follows `mount_atlas.png`'s row contract.** 256x128, 4 columns
(leather / iron / cloth / dark) x 2 rows, and a variant swap is a **pure V offset of
0.5** — row 0 living, row 1 undead rotted. Do not invent a second rule for a second
sheet; the mount atlas already taught everyone this one. Same trap applies: image row
0 is the TOP of the sheet, which is UV v = 1.

**Tack colour is sampled, not chosen.** Leather and iron come from the BELTS and
HELMETS strips of `human_units_sheet.png`; the caparison is
`compose_human_sheet.py::LIVERY_COLOURS["red"]` with the `["gold"]` hem, because
`LIVERY["human_knight"]` is `("red", "gold")`. If a second cavalry livery is ever
tacked, add a ROW to `tack_atlas.png` rather than editing the colours.

**The gate that caught the first attempt:** `build_tack_atlas.py` asserts the leather
separates in luminance from BOTH the bay coat (meanL 77.0) and the black coat (54.2),
measured live off `mount_atlas.png`. There is no value that sits *between* those two
and clears both, so the tack goes brighter than either — russet, meanL 98.6. A dark
strap on a dark horse is invisible and the first pass shipped it at meanL 55.3.

**`SEAT_BONE` is `Back`.** `build_cavalry2.py` parents the rider there; `REIN_GRIP`
and the reins' hand end are now pinned to the same bone. Anything else that attaches
to a seated rider should use it too rather than picking "the nearest bone", which
resolved to `Torso` on the living horse and `Shoulders` on the undead — two different
contracts for one station.

**`TREE_BONES` = Torso / Hips / Back / Body.** Measured with
`mounts/tools/probe_flex.py`: carry a probe point through every clip on each candidate
bone and see which answers agree. On Charge the cantle point lands 86.7 mm from
consensus on Torso, 86.7 on Hips, 73.0 on Back and **244.0 on Shoulders**. Shoulders
swings with the forelimb and must never carry saddle, girth or blanket weight — and it
will try to, because the barrel's forward flanks are in its vertex group.

**The two mounts are NOT the same animal shifted.** The undead's skull is 0.30 m
longer, so its whole body sits forward in y, its neck sags and its loin is a 0.31 m rod
with the rib windows cut through it. Its flat back is `y -0.45..-0.05`; the living
horse's saddle station is `y -0.25..+0.28`. Anything fitted to one must be re-measured
on the other, never offset.

**Rider-derived numbers, so they stay in sync:** the stirrup tread is at z 0.400-0.432
because `human_cavalry_knight_arming_sword.blend` puts both `ToeBase` bones at
**z 0.434, |x| 0.245, y -0.21**. That follows from Caleb raising the rider 31 mm on
8/20. If the seat height changes, the stirrups move with it — they are not independent.

**`seat_contract.json` is read but was not published when the tack was built.**
`build_tack.py` will slide the saddle, skirt and blanket to it and nothing else — the
girth is buckled round the barrel and the stirrups hang at the rider's measured foot
height, and chasing a seat marker with those would trade one alignment for two
misfits. Current seat surfaces: **horse (0.000, +0.020, 1.262)**,
**undead (0.000, -0.190, 1.402)** mount-local.

**SEAT contract, and its units trap (8/23).** `seat_contract.json` publishes the
offset in the BONE-PARENT FRAME, which carries `horse_rig`'s object scale of 0.2546 --
every raw number in it is 3.9276x metres. Do not consume those numbers: append the
**SEAT object** from `bp_mounts_rig4.blend` and read its world matrix. SEAT is the
rider's PELVIS (world z 1.3679 against a topline of 1.2413), not the saddle surface;
the saddle seat goes `saddle_gap_at_idle_f0_mm` = 115.7 mm directly below it. Its x is
59.9 mm off the centreline because the RIDER is not centred -- follow y and z, never x.

**rig4's texture contract is now guarded (8/23).** `rebuild_horse_rig4.py` asserts,
before it may save: a UV layer exists, >1 unique UV, every UV inside atlas row 0,
exactly one material named `mount_mat`, that material samples `mount_atlas`, and zero
n-gons. The 8/20 run shipped a living horse with none of those for three days.
Restored by `mounts/tools/fix_rig4_uvs.py`; proof renders at
`mounts/renders/rig4_uv_restore.png`.

---

## 2026-08-24 — arming an APPROVED figure, and the two instruments that lied

**Never run `build_unit.py -- build` on a figure Caleb has signed off.** `build`
derives from the parent donor and throws away the per-race vertex work; the undead
skeleton carries approved limb work on 205 of its 263 verts. The gear equivalent of
`retexture` is what you want: touch one new object and **assert the body's
fingerprint, `vhash` and `uvhash` are bit-identical end to end**. If arming a man
moved a vertex, that is a bug. -> `tools/blender/units/arm_undead_skeleton.py`.

**A grip transplant between two DIFFERENT weapons is legitimate only when measured.**
`matrix_basis` is pose-independent and transfers exactly between units on this rig,
but it encodes WHERE ALONG THE SHAFT the hand sits, so it does not normally survive a
change of weapon. It survived arming_sword -> rusted_sword because both are 84 tris /
148 verts with the pommel at local y −0.190, the crossguard band at y −0.09..+0.10
and **the ORIGIN at y = 0 in the grip**. Print those numbers before transplanting;
"they look like the same sword" is not a reason.

**Floating-weapon law, and what the two forbidden instruments cost.** Surface-to-fist
by `BVHTree.find_nearest` from the hand bone's MIDPOINT: **9.02 mm**, against 13.76 mm
on Caleb's own arming sword. **Nearest-vertex reports 11.17 mm on the same object** —
2.15 mm of pure artefact, because a PSX weapon has ~150 verts and the nearest one is
not on the nearest surface. Point-to-axis is meaningless on a 0.96 m blade whose axis
runs through the man. Also: never gate a CARRIED (shouldered) pole on grip distance —
his 8/19 ruling, the gate was the wrong instrument, not his placement.

**BP unit blends hold a stale copy of their donor.** `undead_army_units.blend` still
contains the 8/18 `he_spearman_*` + `PSXRig_spearman` left by the derive, and with it
`human_units_sheet` at 2.05 MB. That is 2 MB of another race's texture inside a race
blend whose own atlas is 92 KB. Check `bpy.data.images` packed sizes on any race blend
before believing it meets the "own crop only, <= 1 MB" law.

**Choose an idle frame by MEASUREMENT.** Frame 1 of a 181-frame Mixamo idle is
wherever the capture started — the first comparison sheet caught the skeleton
mid-lunge with his legs splayed. Pick the calmest frame (least total bone-head travel
against its neighbours) over the middle 80% of the clip.

**Both BP unit rigs ship on an identity pose**, so a REST row is a fair model
comparison — but assert it (`posed_bones(arm) == 0`) rather than assuming, and see the
`action = None` trap in the shared ledger.

## 2026-08-24 — the equipment tier ladder, and what it cost to build it safely

**A tier variant is a CONFIG, not a figure.** `war_room/analysis/systems_designer.md`
already ruled it — *"the model layer reads `equipment_tier` and swaps the armour object
set"* — so a tier configuration is one config file naming the SAME body, rig, helm and
weapon as its base unit, plus a different set of library armour objects under a
tier-suffixed prefix (`he_town_shieldmen_t4_*`). No new bodies, no new rigs, no new
clips. `tier_ladder.py` holds the table; `gen_tier_configs.py` writes the configs off
the base configs so the two cannot drift; `build_tier_armour.py` builds only
`he_<unit>_t<N>_*` and asserts every body's fingerprint AND per-index vhash AND uvhash
unchanged.

**`build_unit.py -- build` now REFUSES a config carrying `variant_of`.** Its first act
is to delete every object its config names — on a variant that is a signed body, rig,
helm and hand-placed weapon. The guard is three lines and it closes a hole that would
have destroyed a day's work the first time somebody ran the obvious command.

**A variant config must NOT carry `skin` / `garment_cell` / `uv_retarget`.**
`compose_human_sheet.py` refuses two units on one garment cell (the value lift is
applied IN PLACE, so a shared cell would be lifted twice and only the last unit would
be right), and `tone_report` correctly returns nothing without a `skin` block — the
tone-match law is a property of the BODY, and the body is the base unit's, gated by the
base unit's own config.

**The `--keep` rect list was a hand-typed 21 and is now generated.**
`sheet_keep_rects.py` reads them off the configs. Two units were added this pass; a
hand-typed list is a memory test that only fails after the sheet is already written.
48 rects / 16 units / 93 264 texels; sheet 1.63 MB pre-mask -> **0.306 MB**.

**THE LIBRARY SHIPS CLOTH ARMOUR GREY, AND THAT BREAKS THE ACCENT LAW.** `t5_tabard`
and `t5_cloak` come on flat `arm_cloth`, because the armour library reviews its work on
a grey stage body and cannot know who will wear a piece. Rendered on the Lord Warden
his whole torso was one grey slab from collar to knee and the livery he was composed
with was completely hidden — the exact inverse of decree law 7, which names the TABARD
as the first place faction colour goes. `livery_armour_cloth.py` assigns
`arm_livery_<colour>` from the SAME `LIVERY_COLOURS` table the sheet composer uses, so
a man's cloth armour and his painted coat cannot drift apart. **No numeric gate saw
this. Only the render did.**

**Decree law 3 is now an instrument.** `measure_tier_read.py` renders every adjacent
tier pair of every unit through ONE fixed camera (a per-tier fit rescales the figure
and then you are measuring the camera), downsamples to 44 px and reports silhouette
change as a fraction of the union mask plus mean |dL| over that mask. The weapon is
excluded — it is identical either side of every step and a 3.22 m lance divides every
number by the same large constant. Measured range: **2.8–8.0 % outline, 4.3–14.5 mean
|dL|**. Value, not outline, is what carries a PSX tier step: t2->t3 moves only 2.8 % of
the outline and still reads clearly, because a brown jerkin becomes a grey mail shirt.
The one step that measures weak AND looks weak is **village_levy t1->t2, brown livery
under a brown leather jerkin**.

## 2026-08-24 (later) — the GRIP LAW closed: manifest, guard, test, and a clean-room verify

**His hand-placed grips are MASTER DATA and the build path can no longer solve one.**
`build_unit.cmd_build` used to call `unit_lib.place_gear()` unconditionally for every
weapon, re-deriving a placement from the config's crude `location`/`rotation_deg` on every
run — including for weapons Caleb had placed by hand. It now goes through
`grip_law.place()`, which (1) applies the manifest master verbatim if one exists,
(2) **raises** naming the donor if a signed unit already masters that weapon CLASS, and
(3) **raises** for a genuinely new class unless `--bootstrap-new-weapon-class` is passed
explicitly. There is no silent fallback anywhere in the module.

Files: `production/WEAPON_GRIPS_MANIFEST.json` (17 weapons) · `tools/blender/units/
grip_law.py` (guard + `verify_objects()` gate) · `apply_master_grips.py` (the only writer)
· `audit_grips.py` (measures, never fixes) · `test_grip_law.py` (**refusal** tests, plain
CPython, no Blender).

**The gate now runs on the whole roster.** `cmd_verify` measures every weapon the config
names against the manifest, so `build_unit.py -- gates-all` enforces it: **ROSTER GATE
PASS (33 units)** with the grip rows included. `build_tier_armour.py` additionally records
every weapon's `matrix_basis` before its pass and asserts it bit-identical after — a tier
variant SHARES the base unit's weapon datablock, so anything that nudged a weapon there
would move it on the signed base unit too, silently and everywhere at once.

**Clean-room verify (fresh headless process, read from disk) — all clean:**
manifest vs blend 17/17 match (worst 0.0006 mm, which is the manifest storing loc to 5
decimals, not drift); 15/15 variant weapon references are the base unit's own datablock,
with **no `.001` duplicates anywhere**, so variant-vs-base delta is 0 *by identity* rather
than by copying; both new officers byte-identical to their donor
(`max|dloc| = max|dquat| = 0.000000000` vs `he_provincial_swords_sword`), fist **12.00 mm**
each.

**Split the fist register by hold or it means nothing.** Mixing carried poles with in-hand
grips gives "9.02 .. 177.25 mm", which gates nothing. In-hand only: **n=7, 9.02 .. 22.15 mm,
mean 13.02**. Carried/shouldered is informational (his 8/19 ruling).
**`he_longblades_greatsword` sits at 22.15 mm — outside the 9–14 mm register but inside the
tool's own 25 mm in-hand tolerance, which is why it was never snapped.** It is HIS hold
(0.0/0.0 against his own `grip` block) so it was left alone. **The register and the
tolerance disagree; that is his call, not the tooling's.**

**`audit_grips.py` mis-flags shouldered weapons and always will.** Its `expected_grip()`
reads only `cfg["grip"]`, so a weapon correctly sitting on `grip_shoulder` reports a large
"DEVIATES" delta while the same script's own state table shows it at `grip_shoulder`
0.0/0.0. **22 of its 32 rows are this artefact.** Read the state table, not the delta
column.

### Three shipped base units disagree with `tier_ladder.PIECES` — flagged, not changed
* `human_musketeer` is **t3 but wears only `t4_cuirass` + `t4_gorget`** — 2 pieces where
  t3 defines 6, and they are t4 pieces at that. No mail shirt, no belt, no pauldrons, no
  bracers. It staged with 5 objects where its t3 neighbours have 9–10, and it reads
  under-equipped beside them. **Undocumented anywhere until now; his call.**
* `human_sword_shield` t4 lacks `t3_bracer_l/r` — already flagged in `tier_ladder.py`.
* `human_knight` t4 carries 11 pieces incl. `t4_cuisse_l/r`, which t4 does not define.
  Signed cavalry figure; assumed deliberate.

### `human_review_scene.blend` carries 14 copies of the OLD sheet
`human_units_sheet.012`–`.025` are **1.6 MB each** (the pre-shrink sheet) while the
canonical `human_units_sheet` the new staging uses is **0.3 MB**. They are NOT
interchangeable — different generations with different keep-rects and UV packing — so his
older staged figures were left pointing at theirs. 8.0 MB of **0-user orphans** among them
was purged; the rest is ~13 MB of live duplication still in that file and is the reason it
is 16 MB. **Worth a dedicated pass; do not fix it by remapping, the UVs differ.**

### Staging convention for a tier review (`TierLadder_8_24`)
Unit = COLUMN, tier = ROW, 1.9 m pitch (an A-pose figure spans ~1.61 m; measured minimum
body gap 0.289 m). Ladder grid = the 10 units that actually have a ladder, t1–t4 at
y = −8/−11/−14/−17; the fixed-tier men (blueprint, siege crew, comparison figure, paid
sword, knight, + the two new officers) get their own row at y = −21. Alphabetical rows are
useless — a unit lands in a different column each row and the ladder cannot be read
vertically. Everything staged at **y ≤ −8**, giving 5.55 m clearance to his nearest work
(his roster + cavalry occupy y ∈ [−2.31, +1.52], x ∈ [−0.34, 56]).

**The mounts live in the ARMORY, not the project:** `D:\Projects\Asset COllector\mounts\
bp_mounts_tack.blend` holds the complete set — living horse (rig scale **0.2546**), undead
horse (**rig scale 1.0**) and both tack sets. `bp_mounts_rig4.blend` has the horses but no
tack. The undead horse + worn tack is **928 tris**, 2.62 m nose-to-tail, 1.86 m to the
ears. Nothing was baked.

---

## 2026-08-24 — WAVE 0, HORDE HALF: orc bruiser + goblin spearman armed, armoured, gated

**Shipped.** `4_orc_bruiser.json` extended and `34_goblin_spearman.json` written
(the goblin's first config ever — it was invisible to `gates-all`, `verify`,
`render_roster.py` and `dump_roster_facts.py` until today). `gates-all` **PASS,
39 units**, orc 46/46, goblin 68/68.

### New tools, all re-runnable from an empty scene, all dry-run by default
| file | job |
|---|---|
| `tools/blender/units/arm_horde.py` | arms + armours + tones both horde units. `-- [orc\|goblin\|both] [--apply]` |
| `tools/blender/units/verify_horde_clips.py` | clean-room clip binding, smear, weapon-in-fist and **hunch survival**, both figures appended from disk beside the human |
| `tools/blender/units/verify_horde_units.py` | clean-room structural verify of the four things `run_gates` cannot see |
| `tools/blender/units/render_horde_check.py` | the two check sheets + squint strips + the iron value ladder |

### Conventions this pass established, and why
* **Horde armour tone lives in the config as `armour_tone`, not in
  `tone_armour_materials.py`.** That tool's `TARGET_L` covers six `arm_*`
  materials and NOT ONE is a horde material (`arm_hide`, `arm_crude_iron`,
  `arm_pitted_iron`, `arm_rag`), so run against a horde blend it trips its own
  `assert rows` — loud, not silent, but it cannot do the job. Targets are
  ABSOLUTE and therefore idempotent. **Iron is shared across the horde at
  68 / 50 (one dwarf quartermaster, two bodies); leather is NOT — orc 56 to match
  his own painted kilt, goblin 100 for the miner's habit.**
* **`armour_head_fit` is now a required block for any piece on `mixamorig:Head`.**
  `arm_horde.py` refuses to run if a head piece has no rule. The library builds
  race helms deliberately oversized (goblin 1.30-1.70x) and his eye has already
  rejected that once. Modes: `broad` (w/d/h all to his kettle-hat ratios — the
  goblin's brim) and `flatten` (height and rim only — the orc keeps a tight cap,
  because the separation table forbids giving both horde bodies a brim).
* **Grips: rung 2 = his quaternion verbatim + a re-solved translation.** The
  basis is expressed in the bone-parent frame, so the QUATERNION *is* the
  hand-to-weapon rotation and survives a rest-bone rotation of the hand; only the
  translation has to move, and it moves to put the hand at the same FRACTION of
  the target weapon's own long axis. Measured rest divergence vs the human:
  **orc RightHand 9.288 deg / 59.28 mm, goblin 10.856 deg / 71.91 mm** — rung 1
  is genuinely unavailable and `arm_horde.py` asserts the divergence is non-zero
  so a rebuilt body cannot silently drop to a worse rung.
* **A unit inherits every hold STATE its donor records.** The goblin carries both
  `grip` (his attack) and `grip_shoulder` (his carry) and ships on the carry, as
  the human spearman does. `ships_on` in the config names which.

### Traps found in this project's own files
* **`he_spearman_spear` in `human_empire_units.blend` sits on `grip_shoulder`,
  not on `grip`** — 436.6 mm and 49.8 deg apart. Any tool that measures "the
  donor's hold" by reading whatever is loaded gets the wrong one. Put the object
  ON the hold you mean to measure first.
* **His signed spear ATTACK hold measures 29.24 mm surface-to-fist** with the hand
  just past the butt cap (axial fraction -0.0103). That is a correct rear-hand
  thrust, NOT a floating weapon — do not gate a non-fist hold on fist distance.
* **The human spearman copies inside `horde_units.blend` and `goblin_units.blend`
  carry a STALE spear basis** — mid-shaft, f = 0.502, 14.30 mm — pre-dating the
  8/19 grip lock. They are reference furniture, not the master; the check sheets
  render the human from `human_empire_units.blend` instead. Left alone.
* **`gb_spearman_spear` must never be re-imported from the armory.** The fork
  re-UV'd it onto `gb_units_sheet` so the goblin stays one material / one image;
  a `gear_import` would restore the GLB's own two flat materials. It is declared
  under `extra_meshes` + `weapons`, the pattern `1_human_spearman.json` uses.

### Open, flagged to Caleb, NOT fixed unilaterally
1. **How dark is the iron?** Shipped at L 68; the sheets carry a four-value ladder
   (45 / 68 / 95 / 125) at 96 and 44 px. One config number when he picks.
2. **Bright-iron edge-wear (L 160-190) and the brass/latten accent cannot be
   delivered in Wave 0.** The armour library is texture-free by design — 17 flat
   materials, zero images — so there is no surface for a rim and cutting one is
   geometry. Needs an armour atlas or edging geometry.
3. **The goblin body is DARKER than the orc's (L 88.9 vs 111.9)**, so research
   sec 2.3's "goblins run lighter overall" is not satisfiable at the body without
   moving an approved sheet.
4. **The choppa is 0.835 m on a 1.871 m orc = 0.45x his height** against the
   human's 0.55x. Nothing was rescaled; `set_weapon_length` edits verts.
5. **The orc's spear-hand fingers smear on his own clips** — edge 337
   (RightHandIndex1/Index2) stretches 2.427x where the human's SAME edge does
   1.096x, plus three more. Pre-existing: vhash `bc91f049` and uvhash `36b2bb0b`
   are bit-identical to 8/18, so arming did not cause it. The goblin has none.
   Repairing it means touching a signed body. **Reported, not repaired.**
6. **Foot slide during stance phase is still measured by nothing** — not
   `run_gates`, not either new harness. Same gap the feasibility audit named.

---

## UNDEAD DEPTH SLICE — 2026-08-24 (arm_undead_depth.py)

Five figures into `undead_army_units.blend`, **zero new geometry**: configs 34–38,
all green, roster gate PASS at 39 units. Build/solve/render commands are in
`assets/models/units/undead_army/README.md`, which carries the full record.

### Conventions this slice established for the race programme
* **`arm_undead_depth.py` is the undead's `build_tier_armour.py`.** A race blend
  gets its own pass; `build_unit.py -- build` may not be pointed at any config
  naming a signed body, and `build_tier_armour.py` is pinned to the human blend.
* **`build_tier_armour.py` now filters variant configs BY BLEND.** Before this it
  globbed every config carrying `variant_of` and then did
  `bpy.data.objects[cfg["armature"]]` in the human file — the first non-human
  variant config would have taken the human tier pass down with a `KeyError`, and
  Wave 0 is a wave of non-human variant configs. Two lines; it prints `[skip]`.
* **New config keys, all consumed by `arm_undead_depth.py` only:**
  `armour.materials` (piece key → material name, per-unit override of the
  library's), `armour.oversize` (scalar or `[x,y,z]` scale about the attach bone
  head), `armour.push_mm` (translate along the body's outward normal),
  `armour.drop_mm` (hang lower), `uv_from` (copy another body's UV layer
  loop-for-loop). `run_gates` is untouched and still measures the result.
* **Solve, then paste.** `-- --solve` prints the clearance numbers and does not
  save them; they go into the config by hand. A solver that silently absorbs a
  changed fit turns a design number into whatever the geometry needed that day.
* **A race variant that carries a different WEAPON SET from its base cannot be a
  `variant_of`** — `grip_law.require_variant_inheritance` refuses it, correctly.
  Vespera is empty-handed, so she is her own object set derived from the signed
  skeleton, not a rung on Viktor's ladder. That is also the truthful design.

### Measured facts worth not rediscovering
* `PSXRig_spearman` in `human_empire_units.blend`, its copy in the undead blend,
  and `PSXRig_skeleton` and `PSXRig_revenant` are **all bit-identical in rest
  bones, max delta 0.000000000**, and `he_spearman_body` is byte-identical
  (`vhash e1409081`, `uvhash 4d5bdf63`) between the two files. The undead blend's
  "stale 8/18 human spearman copy" is a duplicate, not a divergence — today.
* **`race_build_feasibility.md` §5 is wrong about the shields.** The three race
  round shields are one mesh, but **no human unit holds one** — both shipped human
  shields are the HEATER (158 tris / 398 verts). There is no rung-1 round-shield
  donor and none can be argued into existence. What transfers is that both put
  their origin on the boss, so his `LeftForeArm` basis addresses the same point.
* **`build_unit.py -- retexture 2_undead_skeleton` is a ONE-SHOT and is no longer
  re-runnable.** Its `park_legacy` block finds the sheet by the name
  `ud_units_sheet`, which is now the 256×256 compact atlas; a second run renames
  the COMPACT sheet to `_legacy` and then asserts it is 1228×819. Not fixed —
  fixing it means touching an approved figure's config for no live benefit — but
  do not run it.
* The undead atlas's `IVORY` cell is **+75.0/255 on R** against the skull's `FACE`
  cell; the other seven bone cells sit within 36.2. Pre-existing 8/24 open item,
  re-measured and unchanged by this pass.
* `skelwar_regiment.tres` and `barrowward_regiment.tres` both ship
  `faction_color = Color(0.3, 0.1, 0.4)` — **purple, which research §1.4 bans from
  this race outright.** Engine data, not model work; flagged, not changed.

### Non-conforming things in this blend that must not be copied
* `ud_units_sheet_legacy` **1.94 MB** — over the 1 MB law, load-bearing for the
  CUT revenant under fossil law. New work must stay off it; the depth slice does,
  by copying the skeleton's UV layer onto the barrow warden.
* `3_undead_revenant.json` is a CUT unit kept in `configs/` on purpose. Do not
  treat it as a template and do not delete it.

---

## 2026-08-24 — HORDE IRON L 95 + THE ORC FINGER SMEAR REPAIRED (two rulings, Caleb)

### 1. Iron is L 95. Applied, gated, and the sheets no longer ask the question.
`arm_crude_iron` **68.0 -> 95.0** in BOTH horde blends (3 orc pieces, 6 goblin pieces).
`arm_pitted_iron` **50.0 -> 69.9** in `goblin_units.blend` — see below, it is a
decision. The unchanged materials (`arm_hide` 56/100, `arm_rag` 100) re-solved to
scale **1.000**, which is the idempotency proof: absolute targets converge.

**`arm_pitted_iron` is the one judgement call and it is flagged, not buried.** He picked
ONE rung and the goblin carries TWO irons. Both to 95 collapses a deliberate two-step
into one value and loses the piece; pitted left at 50 while crude climbs to 95 makes
`gb_spearman_tasset` a 45 L hole on the thigh against a body of L 88.9 — the dark-blob
read research sec 2.3 warns about. So pitted took the **same lift, not the same value**:
95/68 = 1.397 applied to 50 = 69.9, holding the measured 0.735 ratio between the two
irons exactly. **If he wants both at 95 it is one number in
`configs/34_goblin_spearman.json` plus a re-run** — targets are absolute, nothing has to
be undone first.

**On the orc, iron at 95 widens the iron-vs-hide value break from 12 L to 39 L.** That
break is what carries corruption rules 3 and 4 (iron pauldron left, hide bracer right).
It reads LOUDER now. Still below the orc's own body at L 111.9, so it is not the white
slab `tone_armour_materials.py` exists to prevent. His eye.

**New tool: `tools/blender/units/apply_horde_tone.py`** — reads a config's
`armour_tone` and applies it, dry by default. It is `arm_horde.py`'s tone stage lifted
out verbatim. Retoning is a one-number change; re-running the whole arming pass to
deliver it would put the choppa import, the grip solve and ten armour placements back in
the blast radius of a base-colour edit.

### 2. The orc finger smear: the work order's hypothesis was WRONG, and measuring it took two minutes
The order supposed "hand-vertex weights assigned to the wrong finger bones". Measured:

    or_bruiser_body vs he_spearman_body   0 of 263 vertices differ in weights
    gb_spearman_body vs he_spearman_body  0 of 263 vertices differ in weights
    every hand bone is the SAME rest length on all three rigs (ratio 1.000)

**The defect is the BIND.** Skinning is `sum_i w_i * (Pose_i @ Rest_i^-1) @ v`, so what
sets a vertex's swing is `Rest_i^-1 @ v` — where it sits in its bone's REST frame. In
armature data space, mean over the vertices each bone dominates (mm):

    bone                 human      orc  orc/hum   goblin  gob/hum
    RightHandThumb2      21.73    76.66    3.528    21.73    1.000
    RightHandIndex2      37.30   129.17    3.463    37.30    1.000
    RightHandIndex1      40.70   107.54    2.642    40.70    1.000
    RightHand            37.33    87.71    2.350    37.33    1.000
    RightForeArm         92.13   148.55    1.613    92.13    1.000
    Hips / legs / feet                    ~1.00             1.000

**The goblin is the control and it is at EXACTLY 1.000 on every bone.** Same clone, same
clips, zero smears. That flat constant is what makes the orc's 2.4-3.5x a defect rather
than a race treatment.

**The cause is in the SIGNS, not the magnitudes.** Orc-minus-human displacement, mesh
centroid against bone rest head, armature data space:

    RightHand         mesh ( -33.2, -53.3, -44.3)   bone ( +31.4, -36.8, -34.3)  67.4 mm apart
    RightHandIndex2   mesh ( -46.2, -76.5, -73.8)   bone ( +38.2, -41.5, -59.4)  92.5 mm
    RightFoot         mesh (   0.0,   0.0,   0.0)   bone (   0.0,  -0.0,  -0.0)   0.0 mm
    GOBLIN RightHand  mesh ( +39.1, -38.7, -47.0)   bone ( +38.1, -42.0, -44.2)   4.5 mm

**Opposite signs in x.** The right arm lives at negative x, so the width race treatment
(`xspan_preserved: false`, x span 1.7023 against the human's 1.6111) moved the arm MESH
outward and left the arm BONES behind. Error is 0.0 at the feet and grows monotonically
outward. The goblin's own bake carried its rig along; the orc's did not.

**Fixed by moving 16 BONES, and NOT ONE VERTEX.** `vhash bc91f049` / `uvhash 36b2bb0b` /
fingerprint 263/262/958/34 are bit-identical, so the body Caleb signed on 8/18 is
untouched and the fingerprint law has nothing to record. **At rest
`pose_bone.matrix == bone.matrix_local`, so the skinning term is `M @ M^-1 = I` for
every bone whatever M is — moving rest bones cannot move the rest mesh.** Asserted on
the EVALUATED mesh anyway: 0.000298 mm, which is the float32 round-trip of an EditBone
head, not motion. **Do not set that gate at 1e-6 mm; no correct run can pass it.**

**The solve.** Per hand, least-squares affine `orc_vert = A @ human_vert + t` on that
hand's 20 vertices — residual **2.28 mm mean / 5.49 max**, against the goblin's own
3.48 mm for the same fit, so it is at the noise floor of what a PSX hand can express.
Each finger bone rebuilt as `head' = A @ head_human + t`, same for the tail, roll
aligned to `R @ z_human` where R is the polar rotation of A. Head/tail take the full
affine so joints land on the mesh's own knuckles; the roll takes the orthonormal part
because a roll is an angle and cannot carry a shear. A single phalanx owns ONE vertex —
you cannot fit a rotation per bone, which is why the fit is per HAND.

**Smear is scale-invariant**, which is why "restore the human's bind" is right even
though the orc's hand is 1.16x the human's: the gate is a ratio of deformed to rest edge
length and both scale together. The goblin proves it — flat 1/0.70 bind, human's stretch.

### The harness was hiding the size of the defect
`verify_horde_clips.py` prints the worst-differential edge PER CLIP, so it reported
"edge 337 plus three more". Ranking EVERY edge by (orc minus human) over all four clips:
**28 edges failed its own rule, 26 of them finger/thumb.** After the fix: **6**, and all
6 are ARM edges. Rank the whole set before scoping a fix.

    edge 337 (RightHandIndex1-Index2)   2.427x vs human 1.096x  ->  0.995x vs 0.995x  (+0.000)
    edge 294 (LeftHandThumb2-Index1)    2.521x vs human 1.132x  ->  0.714x vs 0.731x  (-0.017)
    edge 282 (LeftHandIndex3-Index2)    2.686x vs human 1.350x  ->  1.356x vs 1.350x  (+0.005)
    edge 339 (RightHandIndex2-Index3)   2.423x vs human 1.287x  ->  1.291x vs 1.287x  (+0.004)
    worst whole-figure stretch, CLIP_idle  2.427x -> 1.824x against the human's 1.818x

### DELIBERATELY NOT FIXED — his call, and the numbers are here so it is a choice
Normalised bind (1.000 = correct) after the pass: **RightHand 2.014, LeftHand 2.026,
RightForeArm 1.382, LeftForeArm 1.409, RightArm 1.060, LeftArm 1.097.**
* `RightHand` carries the choppa's grip basis and is `use_connect = 1` to RightForeArm.
  Moving it slides his locked weapon ~50 mm in world. A finger fix does not get to take
  his approved figure with it.
* The arm bones set the posed silhouette he has already seen.
* **This is why smear edges 259 and 248 survive** (LeftArm/LeftForeArm 1.507x vs the
  human's 0.493x; RightForeArm/RightArm 1.086x vs 0.184x). Note the HUMAN's own elbow
  crease collapses to 0.16-0.49x on those edges — both figures are ugly there, in
  opposite directions. A separate decision.

**AND A CONSEQUENCE OF THE SAME DEFECT, measured, not fixed:** the grip law gates fist
distance from the RightHand BONE midpoint, and on the orc that bone sits **50.48 mm from
his hand-mesh centroid** (the human's is 23.93 mm). So the choppa reads **7.36 mm from
the bone and 29.44 mm from the visible palm**, where the human's spear reads 9.63 and
10.36. The weapon is not floating — nearest palm vertex is 2.83 mm — but **the gate is
measuring a bone that is not in the hand.** Fixing the hand bone would fix this too.

### New / changed files
| file | job |
|---|---|
| `tools/blender/units/fix_orc_finger_bind.py` | the bone fix, dry by default, all gates in-process |
| `tools/blender/units/apply_horde_tone.py` | config `armour_tone` -> blend, dry by default, idempotent |
| `tools/blender/units/render_orc_hand_check.py` | `production/orc_hand_check.png` — both hands beside the human's on the same clip/frame/camera, rig scale divided out |
| `configs/4_orc_bruiser.json` | iron 95, `rig_fix` block with provenance "finger fix ordered by Caleb 8/24", `rig_head_hash 3e4d3e32`. **Re-serialised by `json.dump` so the whole file is now indent-2 with expanded arrays — content unchanged, diff is large.** |
| `configs/34_goblin_spearman.json` | iron 95 / pitted 69.9 + the `iron_ruling` note |
| `render_horde_check.py` | the ladder caption records his ruling instead of still asking |

### Gates
`build_unit.py -- gates-all` **ROSTER GATE PASS (40 units)**. `verify_horde_units.py`
**PASS 38/38**, independently re-measuring L 95.0 / 69.9 in both the node tree and the
viewport colour. `verify_horde_clips.py` from disk **HORDE CLIP + HUNCH PASS** — hunch
drift, fist (7.36 / 5.99 mm) and bind all unchanged.

### His live window
`production/human_review_scene.blend` held its own APPENDED copies: `arm_crude_iron`
(orc, u=3) and `arm_crude_iron.001` (goblin, u=6), `arm_pitted_iron`, and its own
`PSXRig_orc_data`. **None of those materials touch a non-horde object in that file**, so
the retone could not reach his roster. Before writing, the 25 bones the fix does NOT
touch were proven identical to the source to **0.0000005 mm** and `or_bruiser_body`'s
hashes proven identical — so the 16 fixed bones were pasted VERBATIM rather than
re-solved, and the result is identical by construction, not by a second fit. **No mesh
swap was needed.** Rig visibility (`hide_viewport`/`hide_render` True), selection and
active object all restored; saved compressed. Re-read from disk: all six materials and
all 41 bones match the sources.

**Pre-existing and NOT touched:** that scene still carries 9 packed
`human_units_sheet.0NN` at 1.64 MB each — the 14-copies-of-the-old-sheet problem already
recorded above. It is a .blend, not a shipped GLB, so the texture budget law does not
bite, but it is still ~15 MB of duplication and the reason the file is 17.75 MB.

---

## 2026-08-24 — LIZARDMEN, WAVE 0: the t2 spearman and the fen-drake

Built to `war_room/race_armor_decree_2026-08-24.md` and `analysis/race_armor_research.md` §3.
No pipeline refactor; three new sibling scripts and one additive dict entry.

| what | where |
|---|---|
| lizard spearman build | `tools/blender/units/arm_lizard_spearman.py` (dry-run default, `-- --apply`) |
| its render | `tools/blender/units/render_lizard_spearman_check.py` → `production/lizard_spearman_check.png` |
| its config | `tools/blender/units/configs/5_lizardman_spearman.json` |
| fen-drake build | `D:\Projects\Asset COllector\mounts\tools\build_drake.py` |
| fen-drake verify | `…\mounts\tools\verify_drake.py` (clean-room reload) |
| its render | `tools/blender/units/render_fen_drake_check.py` → `production/fen_drake_check.png` |

### The armour language is a GATE, not decoration

The library's lizard t4/t5 pieces are `jade_*`, `golden_*` and `plume_cape`.
**§3.6 bans gold, turquoise and feathers outright — ours are FEN, not JUNGLE.**
Those pieces were cut before that fence existed. They are NOT attached to
anything, and attaching them later without re-cutting them would put the exact
Seraphon register the scrub exists to remove onto the board. The t1–t3 pieces
(fibre, scale, bone, obsidian) are on-language and were used.

### `arm_bone` is contested between two races, and one key cannot serve both

`tone_armour_materials.py` pins `arm_bone` at L150 for the undead, with a stated
reason (*"never out-shout the skull"*). The lizard's light step is a different
register — tooth and jaw at L175–200 (§3.4) — worn over a mid-olive body, not
over bone. `arm_lizard_spearman.py` renames the lizard blend's copy to
`arm_bone_tooth` on import so both numbers can be right at once. If a third race
lands on `arm_bone`, do the same rather than moving the number.

### Traps this pass paid for

**A SIGNED `matrix_basis` IS POSE-INDEPENDENT; THE RELATIONSHIP IT ENCODES IS NOT.**
Caleb's shield placement was authored on a `LeftForeArm` held across the body in
`HE_sword_prime`. Copied verbatim onto a forearm that HANGS, it laid the pavise
out flat like a table — every number agreed and the render caught it. What rung 2
has to carry is the WORLD relationship, measured in the pose he placed it in
(normal forward-and-outboard, long axis 15.2° off vertical, centre 182 mm from
the forearm) and rebuilt in the target unit's OWN shipping idle. His own grip note
already said so: *"the shield units against the PRIME GUARD, the rest against
their own idle."*

**A SIGNED TEST AGAINST AN OPEN SHEET LIES.** `unit_lib.armour_fit` signs a vertex
by the nearest face's normal, which only means anything against a closed shell.
`lz_spearman_snout` is an open 13-poly sheet, so it reported **30 of 84** circlet
verts penetrating by up to 13.3 mm. `BVHTree.overlap` says **0 intersections at a
5.99 mm minimum clearance**. Use the triangle test whenever one side is open.

**WORKBENCH'S STUDIO SPECULAR MANUFACTURES A FALSE DEFECT ON FLAT PSX ART.**
The pavise measured **L 35.6 face-on and L 105.0 in the three-quarter row** — a 3×
lift purely from the studiolight's specular lobe, which turned a bitumen-black
board into a mid-grey one. These assets ship to a flat shader, so the highlight
depicts nothing. `show_specular_highlight = False` in any render Caleb judges.

### Open, for his eye

* The lizard blend still carries a stale `he_spearman_*` copy, `PSXRig_spearman`
  and the 306 KB `human_units_sheet` — the same hitchhiker the undead blend has.
  Removing it changes what Godot imports, so it waits for his nod, exactly as
  that one does.
* The pavise is a flat bitumen field inside a bone rim; §3.4's "bone edge" is
  carried by the rim, the bracers and the circlet. There is no reed banding on the
  face because that needs an atlas cell, not geometry.
* The drake ships at 678 tris against §3.5's 574 target, and its `Death` clip
  needs replacing. Both are in `MOUNTS_README.md` with the numbers.

## 2026-08-24 · TEGNAR (race wave 1) — and the three gates the pipeline never had

Full record: `assets/models/units/tegnar/README.md`. Scripts in
`tools/blender/units/tegnar/`. `ROSTER GATE: PASS (40 units)`.

### A DESIGN DOCUMENT'S ARITHMETIC IS NOT A MEASUREMENT, AND THIS ONE WAS WRONG THREE TIMES
`war_room/analysis/race_build_feasibility.md` is careful, numerate work and it
still shipped three claims that the file contradicts. All three were load-bearing
for the whole race-armour plan, and all three took one measurement to settle.

1. **"A human armour piece bone-parented onto a Tegnar rig at 1.3547 is rendered
   at 1.3547x ... all 35 human pieces fit verbatim, for zero work"** (§2.3).
   **False.** `unit_lib.place_armour` builds `world = Translation(rig.matrix_world
   @ bone.head_local)` — a PURE TRANSLATION — and `bone_parent_by_matrix` then
   solves `matrix_basis` so the object's final world matrix IS that translation.
   The rig scale cancels. Measured: `human_t3_mail_shirt` on the 1.3547 rig lands
   at object world scale **(1.0, 1.0, 1.0)**, 0.618 m tall on a 2.4384 m body.
   Put the scale in the world matrix explicitly if you want it.
2. **"A bone-parented weapon is already scaled by `arm.matrix_world`, so the
   human's 2.72 m spear becomes 3.69 m"** (§5). **False, same mechanism.**
   Measured: the sabre delivers a 2.0751 m WORLD length at object world scale
   1.0 on a 1.3547 rig. A Tegnar weapon has to be built at its true size.
3. **The rider-knee collision** (§2.5). Right arithmetic, wrong premise, twice —
   see below.

### "BARREL DEPTH" IS DORSOVENTRAL. THE KNEE CLEARS THE LATERAL HALF-WIDTH.
The audit read research 4.4's "barrel depth x1.15 relative" as a width and
concluded that any deep-chest reproportion past about +7 % puts the rider's knees
22 mm inside the animal. In horse anatomy barrel depth is the withers-to-sternum
girth measurement, and research 4.4's own note on that row says the deep chest
*"drops the belly line toward the ground"* — a belly line cannot be dropped by a
lateral number. Applied in Z it costs **zero** knee clearance.

Second premise error, found by building the gate: the audit compared the knee
against the barrel's **widest ring anywhere**. The knee is nowhere near it.
Measured at the knee's own station the barrel is 276.7 mm against a maximum of
390.5. A +15 % lateral variant therefore PASSES at +23.7 mm — so the first
version of the "prove it both ways" test proved nothing. Swept instead: the gate
first fires at **lateral x1.30**, so the real headroom is about **x1.20
relative**, not +7 %.

**New rule: a clearance test measures both quantities at the SAME station, with a
proximity window.** A half-width taken over a whole animal is a different number
about a different place.

### THE THREE MISSING GATES — CALIBRATE BEFORE YOU THRESHOLD
`gaze`, `torso-pitch` and `foot-slide` are now rows in `run_gates`
(`unit_lib.gaze_vector`, `torso_pitch_report`, `foot_slide_report`). Every
threshold came off `tegnar/calibrate_new_gates.py`, which measured all shipped
configs BEFORE the gates existed. Two instrument failures were caught that way
and neither would have been caught by reading the code:

* **The first foot-slide instrument failed 15 of 39 units including the APPROVED
  human spearman**, at 33-64 % leg asymmetry. It windowed each foot's travel to
  its own stance, detected as "toe within 20 % of that foot's own vertical travel
  of its own minimum" — a per-foot, self-relative threshold, so a foot whose toe
  barely lifts gets a stance window covering most of the cycle. **An instrument
  that fails the accepted benchmark is measuring itself.**
* **The clips are IN-PLACE, so ankle travel during stance IS the stride**, by
  construction, on a correct clip. An absolute slide threshold would have failed
  all 40 units for a property they are supposed to have. What is checkable is
  `stride / armature_scale == the human's stride for the SAME clip` — which makes
  the engine's move-speed multiplier derivable instead of guessed.

Measured spans, for anyone re-tuning: gaze |yaw| 0.000-0.000° · gaze pitch -8.000
… 0.000° · torso rest pitch -2.923 … +12.849° · torso clip drift 0.000-22.948°.
**The horde's documented 18°/21° hunch is CUMULATIVE PER-BONE ROTATION, not chain
pitch**: the Spine→Spine2 rest pitch measures +10.78° (orc) and +12.85° (goblin)
against the human's -2.92°.

### `animation_data.action = None` DOES NOT RESET A POSE
The pose channels keep whatever the last evaluated frame wrote. The horse's
`SEAT` marker is bone-parented to `Back`, so a rig left silently posed after a
hoof-sink sweep leaves SEAT displaced — and the rider seated onto it came out
with **both knees behind his own hips** (knee y +0.731 against hips at +0.232 on
an animal that faces -Y). Zero `location` / `rotation_quaternion` /
`rotation_euler` / `scale` on every pose bone explicitly.

### A DONOR'S WORLD X IS A ROSTER LAYOUT ARTEFACT — STRIP THE TRANSLATION, KEEP THE SCALE
`lz_spearman_snout` appends carrying `matrix_world` translation (1.5, 0, 0), the
lizardman's place in his own roster row. Baking the full matrix into the vertices
put every muzzle vertex at x 1.44-1.56, and the next step — a symmetric ring
rescale normalised by max|x| — collapsed the whole muzzle onto ONE SIDE of the
head. Nothing about that reads as an offset; it reads as a half-built mesh.
`unit_lib.import_gear` already drops the armory's contact-sheet offset for the
same reason. Also: **`bpy.ops.wm.append` drags the object's PARENT in with it** —
asking for one snout brought `PSXRig_lizard` too.

### DERIVING FROM THE HUMAN BLEND CARRIES 5.8 MB OF CLIPS, AND AN ORPHAN PURGE KEEPS THEM
All 51 `HE_*` actions carry `use_fake_user`, so the usual `users == 0` sweep
leaves every one. The first saved Tegnar blend was **5,894,829 B for a 649-tri
figure with a 68 kB sheet**; clearing the fake-user flag first took it to
**232,164 B (-96 %)**. This is the same defect the undead blend is already
flagged for, arriving by the same mechanism. The clips belong in
`human_empire_units.blend`; the clean-room clip proof appends them from there,
which is stronger than reading a local copy.

### FOUR RENDER-ONLY DEFECTS, ON A FIGURE WHOSE EVERY NUMBER PASSED
Every one of these passed fingerprint, weights, UV, moiré, fit and tone.

* **The muzzle was a flat pale BOX at eye level** — a constant-height,
  barely-tapering tube. A bear's muzzle narrows AND shortens AND angles down.
* **The ears were two flat wooden TABS.** The reference ear is a quarter of head
  width; these were 62 mm on a 162 mm head, and mid-skull instead of top-rear.
* **An 11-texel brow band on a 48-texel FACE cell read as a VISOR SLOT** — the
  figure looked like a knight in a great helm, which is the one thing a bear-man
  must not. A quarter of the head is not a brow. Cut to 5 texels at 0.40 blend.
* **The fur mantle read as hard angular PAULDRONS at 44 px** — the exact piece
  research 4.3 bans this race from having. It looked like fur at full size; at
  RTS distance the silhouette is all there is and a straight outboard edge is a
  plate.

Plus, on the horse: **"head length x1.15" applied to length ALONE made a snake's
head.** "A large head" means mass — scaled on all three axes about the poll it
reads as the hammer the research describes.

### A GAP MEASURED TO THE NEAREST VERTEX IS A NEAREST-PAIR SEARCH, AND THE PAIR SWAPS
Three versions of one instrument, in `verify_tegnar_clips.py`:
v1 min-over-part-verts of min-over-skull-verts every frame — reported 8-16 mm of
"slide" on a part that had not moved. v2 the same with the pair fixed at rest —
stable, still wrong: skull vertices are BLENDED between `Head` and `Neck`, so
they move relative to a part rigid on `Head` by construction, on every race.
Chasing that number moved the muzzle 20 mm into the skull and made the reading
worse, which is the tell. v3 asks the real question — **is the part rigid in the
HEAD BONE's frame?** Transform the evaluated vertices by the inverse of the Head
pose-bone world matrix and compare against rest. Tegnar muzzle and ears:
**0.0005 mm**, identical to the shipped lizard snout's 0.0005 mm.

### FUR NEEDS LIFT-THEN-GAMMA WITH A KNEE, AND THE KNEE IS FOR THE BOTTOM FEW PER CENT
Four failed value passes on one cell, all recorded in `build_tegnar_sheet.py`:
a plain gamma to mean 82 took contrast to 2.16:1 and **lifted the black nose pad
from p5 20.1 to 89.1** — the single strongest 44 px cue on the race, gone, with
no gate able to see it. A knee at L26 caught 60 % of the cell and pinned the
solver at its floor. And the knee's continuity rescale, implemented as "run the
gamma over 0..255 then rescale [curve(knee), 255] onto [ohi, 255]", **crushed the
entire upper range** — at gamma 0.31 an L16 knee lands at L141, so 114 units of
highlight were squashed into 229. Three cells reported an unreachable target and
it looked like the source art was too dark. It was not; the curve was.
Correct: normalise ABOVE the knee first, then gamma that range.
`solve_gamma` now **refuses to return a bisection answer pinned to a bound** —
the first fur pass reported a "solved" gamma of 0.1000 at mean 53.6 against a
target of 82.

### SHEET LABELS LIE — CONFIRMED AGAIN
`all skin sheets.png`'s MOUNT HIDES strip prints three names over the SWAMP DRAKE
group and there are FOUR columns (scale hide / brown scale / belly plates / head
crest). The rects were measured by gutter-run detection.

**The find worth reusing: the drake BELLY PLATES cell (x 1095-1144, y 656-741) is
a stack of overlapping horizontal plates with dark lacing lines — painted lamellar,
measured at 16.5 px row pitch and a 0.211 dark duty cycle.** Nothing on the roster
samples it. Recoloured it is the Tegnar's banded cuirass, and it would serve any
future scale/plate/banded armour without new art.

---

# TEGNAR BLACK BEAST-MAN REWORK — 2026-08-24 (supersedes the bear-man pass above)

Caleb, verbatim: *"the Tegner just looks like a bear man which isnt quite what we
want ... a mix of a frank frazzeta beasty man, waering barbarian helmets and
cloth. think like ultra ripped black skinned beast man that almost looks like how
the orc does but black and not green."*

### THE ORC HAS NO HEAD MESH, AND THE BRIEF THAT SAID "REBUILD FROM IT" DID NOT KNOW
Measured on `horde_units.blend`: `or_bruiser_body` is **434 t / 263 v with the
human's own fingerprint** — it IS `he_spearman_body`. The orc's whole beast read
is `or_bruiser_tusks` (6 t / 8 v) plus green face paint. So "the orc's head" is
the shared human head, and rebuilding from it means duplicating **the head's own
front-facing polygons**. That patch is already curved like a skull and already
registered to it, which is why the brow shelf lands on the brow instead of being
flown there. It is strictly better than the lizard snout the first pass used.

**Head donor map, all `dup_polys` out of the body:**
the front group is six quads in three bands, separable by POLYGON NORMAL —
forehead `normal.z +0.62`, **mid-face `+-0.01`**, chin `-0.29`. The mid-face pair
is the face mask's donor; the polys above `HELM.rim_z - 0.030` are the helm
shell's. Never select these by index.

### HEAD STATIONS ARE IN BODY SPACE. WORN CLOTH IS NOT. THIS IS THE COSTLIEST TRAP HERE
Two different spaces, and a number written in the wrong one still looks plausible:
* **`skin_to_bone` parts** (muzzle, ears, tusks, helm) copy `body.matrix_basis`,
  so they live in BODY space: x and z are unscaled metres, **y must be divided by
  1.13**, and the rig's 1.3547 arrives through the parent.
* **`attach_scaled` parts** (yoke, cloak, apron, belt) are BONE-parented through a
  world matrix that is a translation plus a uniform 1.3547. They **never see the
  body's 1.13**. Dividing by it there — copied across from the head code — shrank
  every cloak y station by 11 % and left the cloak behind the man when it had
  been aimed at his flank.
* And measure the head in **body-local**, not `matrix_world`: the latter carries
  1.3547 and the first run reported a 314.5 mm skull.

### THE HELM RIM IS NOT AT CALEB'S 47 % ON THIS FACE
His kettle-hat ratio (rim at 47 % up the head, crown +30 mm) is correct for the
human's own face atlas. On the Tegnar's face cell the painted eyes derive to
**z ~1.698** and a 47 % rim lands at 1.6768 — 21 mm BELOW them. The helm swallowed
the eyes and the brow, and the head read as a knight. The brief's own line
resolves it: *"the helm rim sits directly on the brow; there is no forehead to
show."* Rim seated at 64 %, on the brow shelf, and the clearance **measured**
against the derived mouth (94.7 mm shipped) and eye lines rather than inherited as
a percentage from a different face.

**Derive the mouth line, do not guess it:** the FACE cell pastes the face painting
between 0.16 and 0.78 of its own height and the painting's mouth sits ~0.78 down
it; convert that row to a v-fraction and back through the head island's own z
range. That number gates the helm rim, the cheek crescents and the tusks.

### THE BLACK-SKIN RECIPE, AND WHAT THE BODY GATE ACTUALLY MEASURES
`unit_lib.sheet_luminance` measures **the BODY mesh only** (head excluded at
z >= 1.56). The cloak, apron, yoke and helm are separate objects and contribute
NOTHING to it — so "let the cloth carry the gate" only works for cloth painted
into the BODY's own cells (the arm and shin bindings). The hide has to clear the
floor essentially alone.

**The four-step value ladder does it, by AREA RANK.** Each pixel's percentile
inside the cell picks its plateau, so the area shares are exact by construction
and cannot drift with the source art — which is the fix for the bisected-gamma
solver that pinned at its bound three times in the previous pass.
Steps `43.0 / 69.7 / 114.4 / 160.4` at **0.40 / 0.30 / 0.19 / 0.11** (the brief's
own 35/30/23/12 measured mean 81.4 and read warm GREY-BROWN, not black; the brief
sanctions re-balancing the areas, and the step values were left alone).
Realised: shares 0.400/0.300/0.190/0.110, means 42.9/69.7/114.4/160.4.
**Shipped body figure: mean 83.4, frac<L40 0.069, spread 130.2, contrast 3.51:1**
against gates 74.1 / 0.202 / 60.

**Source:** `all skin sheets.png` group 1 HUMAN SKIN row 3 (y 228-305) — TORSO
FRONT (36,228,85,305), TORSO BACK (87,...,134), ARM & HAND (146,...,170), LEG &
FOOT (186,...,215). Genuinely painted anatomy: pec shelf, pec split, serratus,
rectus blocks, oblique, deltoid cap, forearm flexor belly. The ORC uses group 4
of the same painting family in green — taking group 1 to warm charcoal is *"like
the orc but black and not green"* in the only place that delivers it at 44 px.
Bone-white linen: `unit skin sheets humans.png` set 2 ROUGH LINEN, **mid-body
weave only** (660,44,698,74) — the printed cell includes a collar. Oxblood: set 14
CULTIST WRAPS cw1 (710,390,750,450). Helm: the HELMETS/HEADS strip **crown band
only** (91,504,115,522) — every helmet on it has a nasal and a painted face.

### A GATE ROW THAT PRINTS "NOT MEASURED" AND COUNTS AS A PASS IS INERT
Two of the three rows added on 8/24 — torso-pitch-across-a-clip and foot-slide —
had nothing to evaluate on the Tegnar, because that blend deliberately carries
ZERO actions (an action binds by BONE NAME; copying the 51 `HE_*` clips in costs
5.8 MB for nothing). Both printed *"no idle clip in this file - not measured"* and
scored as PASS. **On exactly the unit they were written for.**
`build_unit.cmd_verify` now appends the config's named actions from
`derive_from.blend` when the config sets **`verify_borrows_clips`**. Live numbers:
torso drift 0.00 deg, stride 1170.8 mm / 1.3547 = 864.2 mm = the human's own.
**It is OPT-IN because doing it unconditionally CRASHES Blender on
`36_undead_barrowward`** — `EXCEPTION_ACCESS_VIOLATION` inside `wm.append`, every
time, on the blend that still carries the 8/18 `he_spearman_*` duplicate. That
blend verifies 84/84 the moment the borrow is skipped. Clean the duplicate and
the flag can go global.

---

## 2026-08-24 · THE THREE RACE HELMETS — orc / goblin / undead

Caleb: *"the helmets on the orcs, goblins and undead dont really look right nor fit
the asthetic."* Directions: `production/war_room/analysis/tegnar_frazetta_brief.md`
§8; languages: `race_armor_research.md` §1 (undead grave-goods) and §2 (looted
dwarf plate).

### New tools
* `tools/blender/units/redesign_race_helms.py` — the build. Re-runnable from the
  saved blends, `-- all --save --render`. Duplicate-and-edit only.
* `tools/blender/units/render_race_helms_check.py` — panels, in-session so a
  render can never depict a state that was never on disk.
* `tools/blender/units/render_helms_before_from_review.py` — the BEFORE panels,
  read-only, from `production/human_review_scene.blend` (see below).
* `tools/blender/units/compose_race_helmets_check.py` — sheet →
  `production/race_helmets_check.png`. **Run it with the SYSTEM python**;
  `tools/blender/pylibs` holds a Pillow built against Blender's interpreter.
* `production/race_helmets_report.json` — every measurement, written each run.

### The rule that changed
**A rim contract is per FAMILY, and the kettle's 47.5 % only works on a BRIM.**
Measured painted eye rows: orc z 1.7500–1.7690 (55.7–62.7 % of head height),
skeleton 1.6750–1.6820 (47–50 %, sockets run 1.665–1.694), human 1.6840–1.6980.
His approved kettle rim sits at 1.6780 — *below* his own eyes — and reads because
the brim flares away. So:

* head-fit mode **`broad`** (brimmed) keeps the kettle contract, unchanged;
* head-fit mode **`browbox`** (brimless) seats the rim at *measured eye-run top
  + 12 mm* and `arm_horde.fit_head_piece` leaves it alone;
* **both** are then judged by `redesign_race_helms.eye_visibility()` — rays at
  the painted eye row — and `verify_horde_units.py` now carries that as
  *"a camera can see the painted eye row (NO HELM MAY BURY A FACE)"*, floor 90 %.

### Config contract
Each affected config gained a **`helm_rebuild`** block: tool, objects, donor,
design, and every measurement. `unit_lib.run_gates` reads it — a piece listed
there is checked against the config's recorded tri count instead of the library
manifest's. **ORDER MATTERS: `arm_horde.py` / `build_unit.py -- build` re-import
the library piece and overwrite these helms, so `redesign_race_helms.py` must be
re-run after either.** The Barrow Warden's helm is deliberately NOT in
`armour.pieces` — `unit_lib.armour_pieces` resolves that list against the library
manifest and would raise on a piece the library has never had.

### What each helm is, and what it cost
| unit | object | tris | fit | eye visible |
|---|---|---|---|---|
| orc bruiser | `or_bruiser_crude_cap` | 42 → **178** (man 806/903) | rim z 1.781 = 67.0 %, crown +50.6 mm, 1.14 w × 1.15 d × 0.52 h | 67.9 % → **100 %** |
| goblin spearman | `gb_spearman_pot_helm` | 36 → **73** (man 855/903) | his kettle exactly: 1.7165 w / 1.5021 d / 0.6485 h, rim 47.5 %, crown +30.4 mm | 92.6 % → **100 %** |
| skeleton t2 | `ud_skel_t2_open_helm` | 48 → **39** (man 682) | rim z 1.694 = 55.3 % (was **−0.7 %**, i.e. below the jaw), h 1.07 → **0.725** | 88.9 % |
| Barrow Warden t3 | `ud_barrowward_crest_helm` **NEW** | **82** (man 914) | rim 55.3 %, h 0.797, crest 39.8 mm = 0.17 head | 100 % |

* Orc tusk clearance **52.9 mm** against the accepted `t3_crude_cap`'s 50.1 mm;
  rim 1.781 is well clear of the 1.716 floor. 0 verts inside the body on all four.
* Two new materials, absolute sRGB targets, recorded in the configs:
  **`arm_bright_iron` L 165** (research §2.3 rule 6 bright-iron wear-through, paid
  in GEOMETRY at last — 9.1 % of the orc helm's area, 13.7 % of the goblin's) and
  **`arm_linen_white` L 176** (the Erzgebirge Fahrhaube hood edge, 14.5 %).
  Crude iron stays at Caleb's **L 95 on both horde bodies** — one quartermaster's
  stores, two bodies, and that is the joke.
* Verdigris stays on FITTINGS only: 12.9 % of the warden's helm, the brow band.

### DONOR FACTS worth not rediscovering
* **`undead_t4_open_helm` is the wrong base for a spangenhelm** and this was tried
  first because the brief asks for it. It is a thick shell *with a face aperture*:
  cut above the brow, the aperture opens the front of the crown, and reshaped into
  four panels it renders as a lopsided wedge off the back of the skull. Twice.
* **The winning cap donor is Caleb's kettle CROWN** — `he_spearman_helm`, brim
  removed by radius (test **any vertex**, not the face centre, or the crown-to-brim
  triangles hang as a fringe), apex fan merged: **59 tris, or 45 with the merge.**
  Closed, symmetric, signed. That is what buys the Barrow Warden a helm at all
  inside a 903-tri register when he stands at 832 before he wears one.
* **His kettle is a DOUBLE SHELL.** Its inner surface's apex sat 36 mm inside the
  goblin's skull — buried, invisible, and convicted by `armour_fit`. Stripping the
  inward-facing set fixes it, takes 124 → 73 tris, and makes the ear clearance
  measurable at all.
* `orc_t4_crude_helm`'s crown above the brow sits **84 mm behind** the orc's
  forehead (at z 1.84 it reaches y −0.198 against a head front of −0.282) — the
  part of that helm which came forward was the skirt, and the skirt had to go. Box
  its plan onto the wearer's own ray-sampled cross-section, and take the RAW head
  vertices in the band as a floor: an 8 mm ray clearance still left the brow
  2.1 mm through the front wall, visible as a green diamond and invisible to every
  number.

### The goblin's ears
They sweep up and out through exactly the band a kettle brim occupies. A
nearest-surface sign test says 5 of 22 ear verts are "behind" the shell and that
is simply what a hat looks like from underneath — it cannot tell *under* from
*through*, and it swung from 2 to 6 when one buried vertex moved. **The gate is
lateral: the ear tips must stand proud of the brim edge**, measured 13.4 mm each
side. The sweep amplitude is SOLVED (0.20 chosen from a 7-row table, recorded in
the config) rather than corrected afterwards — correcting afterwards cascaded and
moved 54 of 129 vertices.

### The review scene is the only surviving BEFORE
`production/human_review_scene.blend` holds an appended snapshot of the shipped
state, so once a build tool re-saves a source blend it is the *only* place the old
helm still exists. Shoot before-panels from it read-only, and **isolate by RIG,
not by name prefix** — it holds `PSXRig_skeleton`, `.001` and `.002` all carrying
a `ud_skeleton_body*` mesh, and a prefix filter renders three figures on top of
each other. It was updated live over MCP this session (compress=True, nothing
selected, 0 orphans) and its four helms measure identically to the headless build.

### Two gate failures that are NOT this work
* `or_bruiser_choppa surface-to-fist 42.60 mm` against a 25 mm gate. That number
  is recorded verbatim in the config as `bonemid_to_surface_mm 42.597` by the
  8/24 **palm-frame grip re-match, Caleb's own ruling** — the 25 mm ceiling
  predates it and is measuring from the hand BONE, which is the very datum that
  ruling rejected. Grips are sacrosanct; the gate is what is stale.
* `weapon tg_umen_rider_sabre present — MISSING` belongs to the Tegnar rebuild
  running in parallel.

**Live-window swap trap, same session:** `bpy.ops.wm.append` on a bone-parented
helm pulls its ARMATURE across as well. Two passes over the review scene left
eight orphan `PSXRig_orc/goblin/barrowward/skeleton.00x` rigs; they were swept and
the file re-saved. Diff `set(bpy.data.objects)` around the append and remove every
new object, not just the mesh you asked for, then purge orphan armatures. The
review scene's LEGITIMATE `.00x` armatures are `PSXRig_archer.001`,
`PSXRig_knight.001–.006`, `PSXRig_provincial_swords.001`, `PSXRig_skeleton.001`
and `.002` — anything else with a numeric suffix is a stray.

---

## 2026-08-24 — THE HORDE TIER LADDER + INTRA-REGIMENT VARIANTS, AND ONE GATE RE-POINTED

**Shipped.** 28 armour configurations across the two horde units — 5 equipment
rungs x 2-3 look variants per rung, per race — built into
`assets/models/units/horde/horde_units.blend` (+0.06 MB) and `goblin_units.blend`
(+0.05 MB). 26 new configs (`configs/40..65_*`). `gates-all` **PASS on 73 of 74
units**; the one failure is `tegnar_umen_rider` (`tg_umen_rider_sabre` MISSING +
its stride row) which is the Tegnar rebuild running in parallel and was already
recorded here as not-this-work. `verify_horde_units.py` **PASS 81/81**.

### New tools, all re-runnable, all dry-run by default
| file | job |
|---|---|
| `horde_tier_ladder.py` | the two ladders + variants as DATA, with `check_grammar()` — the orc rule "never a matched pair" and the goblin rule "never an odd piece" are assertions, not prose. `python horde_tier_ladder.py` prints both tables and the tri arithmetic. |
| `gen_horde_tier_configs.py` | writes the 26 variant configs; also extends the two SIGNED base configs' `armour_tone` (forced — see below) |
| `build_horde_tiers.py` | builds them. `-- [orc\|goblin] [--apply]` |
| `build_horde_tier_helms.py` | derives the orc t2 cap from the APPROVED cap's own recipe |
| `render_horde_tier_lineup.py` | `production/horde_tier_lineup.png` + the 44 px step and spread numbers |
| `prove_palm_fist_gate.py` | sweeps the re-pointed grip gate both ways; read-only |
| `stage_horde_ladder_live.py` | stages all 28 into `human_review_scene.blend` |

### THE TRI REGISTER IS NOW PER-RUNG, AND THAT IS STRICTER NOT LOOSER
`434 <= whole man <= 903` is a register of the LINE TROOPERS that existed when it
was written (893 = human town shieldmen t4, + 10). It cannot bound a five-rung
ladder in either direction: it would let a t1 pit-risen orc balloon by 300 tris
unnoticed, and it refuses a t5 warboss for existing. Replaced by
`horde_tier_ladder.RUNG_CEILING` — **t1 620 / t2 780 / t3 850 / t4 930 / t5 1000**
— plus an EXACT accounting row (whole man == body + extras + weapon + the actual
armour objects), which convicts a doubled import that no range can see. t5 sits at
the project's own existing hero-prop ceiling of 1000 (`verify_undead_warrior.py`
line 75), a precedent in this repo rather than a number invented to pass.
Measured worst rung: orc t5a **978**, goblin t5a/t5b **886**. The two SIGNED
figures are unchanged at 806 and 855.

### THE FIST GATE NOW MEASURES FROM THE PALM (his 8/24 ruling), and it is PROVEN
The row that read `or_bruiser_choppa surface-to-fist 42.60 mm` against a 25 mm
ceiling measured from the hand BONE — the datum his palm ruling rejected — and was
already flagged here as stale. Re-pointed to `palm_frame` + `PALM_GRIPS_MASTER`:
the standard is now **agreement with HIS scaled placement**, not a distance
ceiling, in two rows that need each other:

* `palm -> weapon SURFACE` within 5 mm of his (orc **7.98 vs his 7.98**, goblin
  **4.97 vs 4.97**);
* `palm-frame residual DIRECTION` within 5 deg of his (**0.01 deg / 0.00 deg**).

The bone number is still PRINTED as a diagnostic, because every earlier report
used it and the two disagree by 35 mm on the orc.

**Why two rows.** `prove_palm_fist_gate.py` sweeps each weapon +-30 mm off the
palm along the palm normal and tabulates both instruments. Verdicts:

* new gate passes his placements (0.00 mm / 0.00 deg on both);
* new gate refuses every lift of 20 mm or more (24 probes);
* the OLD gate **convicted his approved orc grip** (42.60 against a 25 mm ceiling);
* the OLD gate had a **26-probe blind band on the goblin** — floats from -30 to
  +26 mm that it called fine, because the bone sits 16.75 mm from the palm and a
  lift out of the visible hand moves the weapon TOWARDS the bone.

The stand-off row ALONE is not enough, and that is measured too: on the choppa the
stand-off went 7.98 -> 0.40 -> 4.52 mm across the sweep as the blade came round
behind the haft, so three swept floats read as perfect stand-offs. The residual
direction is monotone (0 -> 42 -> 96 deg) and cannot alias.
**The residual's LENGTH is not comparable and a gate must not compare it** —
`palm_frame.transfer` deliberately solves the magnitude to reproduce his
stand-off (a haft's thickness does not scale with a hand). A length gate read
6.37 mm / 14.91 mm off on two placements that are correct to four decimals.

### `run_gates` WAS MEASURING ARMOUR ON A MAN MID-STRIDE
Fixed in `unit_lib`: `pose_snapshot()` / `pose_restore()` around the two clip
reports. Clearing `animation_data.action` does NOT clear a pose — the fcurves have
already written into the pose bones, and a later `frame_set` with no action
re-evaluates nothing. So every unit gated AFTER THE FIRST in a session had its
plate measured against the last frame of the previous unit's walk cycle: 19 of 80
verts "inside the body" on a chest plate that is 0 inside at rest, 100 mm of
"float" on one that stands 40 mm off. It never showed on the shipped roster
because `gates-all` re-opens a blend per unit; a batch of fourteen figures in one
session lit it up on the second. There is now also a WARN row naming the posed
bones. **`build_tier_armour.py` warns about this hazard in prose; this was that
hazard arriving from inside the gate itself.**

### THE TONE TABLE IS NOW PER-BLEND, NOT PER-MAN, AND THAT IS FORCED
Both tone gates (`arm_horde.py`, `verify_horde_units.py`) iterate
`bpy.data.materials` — they are blend-wide. The ladder puts `arm_pitted_iron` into
the orc blend (his t4 tasset and t5 warboss pauldrons are pitted) and six
tone-rung siblings into each, so without the whole table in the SIGNED configs,
arming the signed man fails on a material he does not wear. `4_orc_bruiser.json`'s
note that "arm_pitted_iron must not be listed" is superseded and says so.
**The tone rung**: variant a canonical, b x0.905, c x1.095 — ONE factor on the
luminance TARGET, so every measured ratio survives by construction, including the
0.735 crude:pitted ratio his L 95 ruling preserved (69.9 / 95.0 = 0.7358).
`arm_bright_iron` (165) and `arm_linen_white` (176) are NOT jittered: they are the
RIM values that carry the race's light end.

### THE HELM MESH IS SHARED, AND THAT ALMOST RETONED HIS HELMET
Every rung from t2 up gets its own helm OBJECT with the SIGNED helm's mesh
DATABLOCK linked — so a variant helm cannot drift from Caleb's, by construction
rather than by gate. The trap: **material slots live on the MESH.** The first run
tone-swapped a variant helm and retoned `gb_spearman_pot_helm` — his own kettle —
on every figure in the file at once, and every geometric assert passed because
they watch vertices. `build_horde_tiers.py` now snapshots every pre-existing
mesh's material list and asserts it unchanged, and helms keep the canonical tone
(which is also the right read: the head is crate stock).

### THE ORC t2 HELM IS DERIVED FROM THE APPROVED ONE, BY ITS OWN RECIPE
`or_bruiser_plain_cap`: `redesign_race_helms.build_orc` steps 1-4 verbatim from
the same donor at the same measured planes, stopping before step 5 (the lapped
left plate). Research sec 2.3's t2 word is *featureless bar-slit head*; the
asymmetric plate is a t3 arrival. **104 tris against the approved 178**, rim
identical to 0.0 mm, crown 5.5 mm lower (the plate is the approved cap's highest
point), centroid bias 24.78 mm vs 37.55 — asserted MORE symmetric, or the plate
was not actually omitted. Nothing is un-extruded off a finished mesh; a sibling
built by a deterministic recipe is provably a sibling.

**No goblin tier helm, deliberately.** Research sec 2.3 gives goblins a broad pot
from t2 and keeps the same brim at t3, and proposes no enclosed helm at any tier;
his eye already rejected that family ("goblin t4/t5 helms swallow the head"). So
`t3_big_helm`, `t4_bucket_helm` and `t5_chief_helm` stay unused and every goblin
rung from t2 up shares the one signed kettle.

### LIBRARY FACTS WORTH NOT REDISCOVERING
* **`orc_t5_pauldron_l` is unusable on this figure.** 5 of its 152 verts sit more
  than 200 mm from the body, so `armour_fit`'s `near == verts` half fails and
  `run_gates` calls it floating. Its right-hand twin is fine. Every orc rung now
  tops out at `t4_pauldron_l`.
* **The orc library has NO `bracer_l` at any tier** — the one-bracer asymmetry is
  enforced by the stores themselves, not by the ladder.
* **The goblin's t4 and t5 pieces differ by a few millimetres.** Swapping tiers is
  a VALUE variant, not an outline one: an all-t5-substitution t4 variant measured
  **0.8 % silhouette** against its t4 sibling. Outline variety on the goblin has
  to come from a piece being ABSENT (bare shins, no cape), not from a tier swap.
* **The goblin cape does not read at the RTS azimuth**: two t5 variants differing
  only by the cape measured **0.0 % silhouette** at 44 px because it hangs behind
  him. Flagged for his eye, not corrected.

### 44 px NUMBERS (`production/horde_tier_lineup.json`)
Rung steps, variant a to variant a, weapon excluded (it is identical in every cell
of a race, and including it divides every number by the same large constant):
orc **4.7 / 1.9 / 6.8 / 12.5 %** silhouette and **14.59 / 6.41 / 6.82 / 8.52** dL;
goblin **8.2 / 8.5 / 9.4 / 9.3 %** and **8.73 / 6.69 / 5.70 / 9.89**.
The orc t2->t3 step was **1.1 % / 2.80** on the first build — an upgrade the player
cannot see, which decree law 3 says is not an upgrade. The signed t3 set cannot
move, so the rung BELOW it did: the iron chest plane is now the thing t3 buys and
t2a's chest is hide. Variant b still wears the iron plate, because one man in a
regiment getting the good plate out of the crate is exactly the look the variants
exist for.

### THE LIVE WINDOW
`HordeLadder_8_24`, 291 objects, all named `HL_<race>_t<rung><var>_*`.
**Orc row y = 19.0, goblin row y = 21.3, x = 0 .. 39.0 at a 3.0 m pitch.**
Not y = 18 / 20: **an armed orc figure is 2.10 m DEEP** (the choppa is held out
behind him), so a rig at y = 18 reaches back to 16.13 and interpenetrates his own
orc at y = 16, whose kit reaches forward to 16.23. Every rig sat exactly where the
plan said and two figures were still inside each other. The measured free band in
that file is **16.3 (his goblin's front) to 22.65 (the fen-drake's tail)**; the
lizard block is at y = 24 and the Tegnar at y = 32, which is also why the ladder is
two long rows and not ten short ones.

The staging asserts **every staged figure's world AABB against all 540 meshes that
are not mine** — 0 overlaps — and is idempotent: three consecutive runs all end at
935 objects / 563 meshes / 86 materials, because `clear()` sweeps the orphaned
datablocks as well as the objects (without that the file gained 15 materials per
re-run and the next load arrived as `.002`, `.003`).
**`bpy.data.libraries.load` drags the ARMATURE across exactly as `wm.append` does**
— the trap recorded above is not append-specific and switching API does not dodge
it. Diff and sweep, and read `parent_bone` into strings BEFORE removing the rig,
because removing a parent clears it off the children.
Per-race material sets are kept SEPARATE on purpose (this scene already had
`arm_crude_iron` for the orc and `.001` for the goblin): orc hide is L 56 against
the goblin's 100, and merging by name would retone one race with the other's
leather. All 24 materials on the 28 staged figures re-measured at their exact
targets. Nothing selected, no active object, saved compressed at 17.34 MB.

### NOT DELIVERED, and the reason is a law
**Face-paint cell rotation.** The orc's face is painted into `or_bruiser_body`'s
own UVs, and every variant shares that signed body — rotating the cell means
editing `uvhash`, which the refit-only law forbids. There is also no second cell
to rotate TO: `hd_units_sheet` (1228x903) carries exactly ONE orc face cell at
x 40-119, y 828-879, and about 85 % of that canvas is empty. The route, costed
rather than dropped: paint 2 alternate face cells into the free canvas and give
each variant its OWN duplicated body object with the face island retargeted —
+263 verts / 434 tris per variant in the blend and a per-variant `body` field in
the config. His call. The goblin is cheaper (his face is a separate 26-tri object,
`gb_spearman_face`, with its own island at x 131-157, y 1-27 of a 256x128 sheet)
but the same "give the variant its own copy" step is still needed. Variety is
currently carried by piece permutation, helm presence/type and the tone rung, all
of which are measured above.

## 2026-08-24 · LIZARDMAN TIER LADDER + regiment variants

Caleb: *"lizard men have boney scaley armor they make from other dead animals"* and
*"make variants of each type of unit ... so its not visually too boring"*.

**Source of truth: `tools/blender/units/lizard_ladder.py`** (ladder table, per-piece
dead-animal provenance, re-cut ops, tone strips; `--write` emits configs 60-67).
Built by `build_lizard_ladder.py -- --apply`, gated by `verify_lizard_ladder.py`
(133 fen-specific checks), rendered by `render_lizard_lineup.py` ->
`production/lizard_tier_lineup.png`.

### The structural ruling this pass had to make
`grip_law.require_variant_inheritance` refuses a variant that owns its own weapon
object, and one weapon datablock bone-parents to one armature — so **a variant may
not own a body, a rig, a snout or a tail.** Research SEC.3.4 gives t1 NO shield and
makes the pavise t2's whole 44-px job, so **t1 and t3 are UNITS** (own rig, body,
snout, tail, weapons) and each rung carries a/b/c variants that differ only in
armour piece presence and material. The undead ladder reached the opposite
conclusion for the opposite reason (its rungs share one sword and shield).

Consequence, and it is the same one the undead ladder recorded: **an intra-regiment
face/skin cell rotation is not available.** Independently confirmed by measurement
here — `lz_units_sheet.png` has been shrunk to ONE live strip, x 10-507 / y 828-902,
and all 9 rows of the lizard face atlas measure mean L 0.0. Skin variety therefore
lands on the UNIT axis: each rung owns a tone strip.

### Tone strips (`assets/textures/units/lz_units_strips.json` is the index)
Shipped strip copied into blank canvas, hue-rotated then gained, UVs moved by a pure
`dv`: mistfen dy −80 (hue −9 deg, gain 0.97, dv 0.078125), sunscale dy −160
(hue +5 deg, gain 1.07, dv 0.156250). Sheet 0.056 -> **0.178 MB**, shipped strip
asserted byte-identical (149 400 B compared). Rules learned: renormalise the hue
rotation to the source mean before the gain; use a GAIN not a gamma or the contrast
law fires; count only NEWLY clipped channels.

### New fen materials (values in `tone_armour_materials.TARGET_L`, as always)
`arm_shell` 150 (turtle carapace — keratin, must never out-shout tooth at 185),
`arm_bog_iron` 78 (below the body's 89 so it is the dark mass above the pale belly),
`arm_ochre_rust` 107.6 (research SEC.3.4's own RGB 168/96/44 — sun-disc and shield
boss ONLY). `arm_jade` and `arm_obsidian` were dragged in by donor imports and are
removed with zero users by the builder's fence step.

### Re-cuts: banned stock is DONOR GEOMETRY, never a shipped name or register
`jade_cuirass -> bog_scale`, `jade_tasset -> tooth_tasset`,
`obsidian_gorget -> plastron_gorget`, `plume_cape -> shell_backboard`, plus three
head pieces cut from one `bone_circlet` donor and the two undead `skull_poleyn`s
conformed onto this body. No op changes topology, so the library tri count still
convicts a drifted re-cut, and `verify_lizard_ladder.py` asserts it.

### Numbers
Whole shipped figure 643-906 tris. 44-px steps (weapon excluded / with the shield):
t1->t2 **3.6% silhouette, dL 12.7** / 24.6% and 19.1; t2->t3 **3.5%, dL 11.3** /
1.2% and 6.7. Every piece 0 verts inside the body. `build_unit.py -- gates-all`:
all nine lizard configurations PASS (423 checks); the only roster FAIL is
`tegnar_umen_rider`, another owner's in-flight unit, failing before this pass too.

### Two OPEN items, measured and deliberately not fixed
1. **`lz_spearman_fiber_belt` cuts `lz_spearman_tail`** — 4 triangle pairs, the
   belt's rear-bottom edge (world y 0.085-0.123, z 1.049-1.054) through the tail's
   upper surface at the root (tail top vertex y 0.075, z 1.1027). Pre-existing,
   imported unedited from the library, inherited by every rung. One-line fix: raise
   that rear edge ~20 mm or notch it.
2. **The pavise reads as a canted platter on this unit's shipping idle** — 50.4 deg
   off vertical against his own 15.2. His palm-frame grip was authored on the
   human's PRIME GUARD (forearm across the body); this unit ships on
   `HE_shoulder_idle`, where the forearm hangs. Grips are master data: reported,
   not touched.

### Review scene
`production/human_review_scene.blend`, LIZARDMEN block extended: rows y = 26 (t1),
28 (t2), 30 (t3), columns x = 0 / 2.5 / 5.0, everything prefixed **`LL_`** (104
objects, own `LL_*` material copies so the existing y=24 pair is untouched).
Column pitch is 2.5 m and that is measured: 2.2 m left a 30 mm overlap between
neighbouring spans; 2.5 m leaves 97-274 mm.


## 2026-08-24 · UNDEAD REGIMENT VARIANTS -- conventions this project now has

**Tools.** `tools/blender/units/undead_ladder.py` is the table (plain CPython;
`--write` regenerates configs 39-46). `build_undead_variants.py -- [--solve]
[--apply]` builds. `verify_undead_variants.py` re-measures from disk INCLUDING
under animation. `render_undead_tier_lineup.py` writes
`production/undead_tier_lineup.png`. `render_undead_arrow_check.py` is the
four-way close-up floater hunt.

**Naming.** Variant armour objects are `<prefix>_<piece>` with a tier+letter
prefix (`ud_skel_t2b_*`, `ud_bward_c_*`, `ud_vespera_t1b_*`). Staged copies in
`production/human_review_scene.blend` are `UL_<key>_<original stem>` inside the
collection `UndeadLadder_8_24`, so one call deletes the lot.

**Review-scene block map (2026-08-24).** Undead owns y = 8 (the shipped line,
x 0/3/6/9/12 plus the horse at 18), y = 10 (t1b, t1c, t2b, t2c at x 0/3/6/9) and
y = 13 (t3b, t3c, v1b, v2b at x 0/3/6/9). Horde starts at y = 16. **Row pitch of
2 m makes two rows overlap in an ortho three-quarter read; 3 m does not.**

**Appending into the live review scene bloats it unless you dedupe.** `wm.append`
copies every material and image the object set references. Remap each appended
material onto the scene's same-named one ONLY after proving the base colours
match to within 1/255, then purge the zero-user `.00N` orphans -- restricted to
the names your own ladder uses, so the purge cannot reach another agent's block.
This pass added 75 objects for +329 KB; without the dedupe it would have added 8
more copies of `ud_units_sheet` and ~40 duplicate materials.

**Run order for the undead blend is NOT alphabetical**:
`arm_undead_depth.py` -> `redesign_race_helms.py` -> `build_undead_variants.py`.
The depth pass re-imports `ud_skel_t2_open_helm` as a plain library piece and
would wipe the rebuilt spangenhelm. The variant pass records both rebuilt helms'
mesh hash AND basis before it runs and asserts them bit-identical after, because
variants borrow them by name.

**A rebuilt helm can be invisible to every renderer.**
`ud_barrowward_crest_helm` is named ONLY in config 36's `helm_rebuild` block --
not in `armour.pieces`, not in `extra_meshes` -- so every tool that walks those
two lists had been rendering the Barrow Warden bare-headed since the crest was
built, and its 82 tris were missing from every tri register. Any object-list
helper in this project must also read `helm_rebuild.objects`.

**The undead rust register.** Research SEC.1.3 allows ONE dark step, sRGB L 55-75.
Five materials now walk that band -- `arm_rust_pale` 73, `arm_rust_worn` 70,
`arm_rust_shell` 65, `arm_rust_dark` 60, `arm_rust_deep` 56 -- all on
`arm_rust_shell`'s ochre hue, values in `tone_armour_materials.TARGET_L` (the one
place they are written). Plus `arm_linen_dim` 132 and `arm_fletch` 100. Rung
means descend 71.5 -> 65.0 -> 60.3 and every value stays below `arm_bone_grey`
(104), which is what keeps the BONE the brightest read.

**`arm_fletch` is the project's first deliberately DOUBLE-SIDED material.**
`use_backface_culling = False`, because two crossed single-sided quads lose both
flights over a quarter of the eight sprite facings. It exists as its own
datablock at `arm_rag`'s exact value only so grave-cloth does not become
double-sided with it.

**The undead atlas has ONE face cell.** `FACE`, 25x37 px at (68,156); all 30
skull polys sample it. There is no row grid to rotate through -- that is the
human sheet's convention. Do not promise per-variant faces on this race without
building new units.

---

# 2026-08-24 · TEGNAR pass 3 — the face he rejected, +20 % size, the tier ladder, and HIS weapon placements

Three rulings landed during one job and each superseded something already written
down. All three are in the config (`configs/34_tegnar_umen_rider.json`) and in
`production/tegnar_tier_manifest.json`; the panels are
`production/tegnar_tier_lineup.png` and `production/tegnar_grip_check.png`.

| his words | what it superseded |
|---|---|
| *"still kinda have a dog face and it looks like they have abs on their face"* | the 8/24 beast-face mask |
| *"the tegners horses and maybe them need to be liek 20 percent bigger too"* | stature 2.4384 m, mount x1.30 |
| *"the tegner sword placements need to match the human empire placements too... all these races have the same animations and weapon placements as the original... that scales with the units sizes"* | **the race decree's "Tegnar exception" and the LOCKED grip master** |

## THE PLACEMENT LAW, and it binds every race on this roster

> **EVERY RACE SHARES THE HUMAN ANIMATION LIBRARY AND HIS WEAPON PLACEMENTS,
> SCALE-NORMALISED BY THAT RACE'S SIZE FACTOR. No race gets a private grip
> convention.**

The 8/24 decree carved out *"Tegnar exception: oversized weapons cannot inherit
unscaled, so Tegnar grips are placed fresh ONCE and become that race's master
data"*, and `tegnar_war_sabre_grip.json` was written `"LOCKED": true` under it.
That file is now rewritten to his palm-frame placement with the old solved values
kept verbatim in a `superseded` block — they were a correct measurement of a
convention he then removed, and a future reader has to be able to tell those two
things apart.

* the Tegnar is now a row in `rematch_race_grips.RACE`, so `gate_palm_grips.py`
  covers it like every other race;
* `arm_tegnar.py` applies the transfer **itself** instead of leaving it to a
  second tool — *"run X then Y"* is the ordering trap this project has already
  paid for twice (`redesign_race_helms` after `arm_horde`, and `arm_tegnar` after
  `build_tegnar`);
* delivered: long axis **0.000°**, roll **0.000°**, fist at his own 0.17187 of the
  weapon's own length, palm-to-surface **12.36 mm** against his 7.604 × 1.6256 =
  12.36 mm, error **−0.00 mm** on a 5.0 mm tolerance.

### THREE INSTRUMENT FAILURES THE TRANSFER COST, all now fixed in `palm_frame.py`
1. **A curved blade's bbox centreline is not its haft.** The sabre sweeps to local
   x +0.299 while its grip sits at x ≈ 0, so the shaft line ran **115 mm beside the
   fist**; the stand-off solver bisected to 1.2e-13 mm and delivered 95.7 mm.
   `long_axis(haft=True)` takes the BUTT slab's lateral centroid for both ends.
   **OPT-IN** — as a default it moves `or_bruiser_choppa` 12.1 mm and
   `gb_spearman_spear` 11.2 mm, both already on his placement; all thirteen of his
   own straight weapons shift 0.00 mm either way, which is what makes the flag
   safe. Taking the TIP centroid at the far end instead gives a diagonal and is
   worse (24.9 mm).
2. **The stand-off bisection assumes its slide direction crosses the shaft.** His
   residual is perpendicular to HIS shaft; in this figure's palm frame it landed
   nearly ALONG this one, the palm stayed inside the haft for the whole weapon and
   the solver returned a 1.8 m offset with a 1846 mm datum — internally consistent
   throughout. The along-axis component is now projected out under `haft`.
3. **The sabre's grip was the same quantity scaled twice.** `GRIP_RADIUS_REL` was
   an implicit ×1.55 "for a hand 1.3547× a man's"; the hand already scales with the
   rig and so does the weapon, and the solver could then only reach 20.02 mm
   because it cannot pull a palm inside a haft 1.62× too thick. Now 0.96 of the
   donor = his haft at this weapon's own scale.

**Known and accepted:** 6 sabre verts sit inside the body, deepest 100.2 mm
against his own sword's 24.4 mm. That is a consequence of HIS hold on a 2.49 m
blade; the palm gate's own ceiling for it is his figure × the race scale (469.7).

## THE FACE — what was wrong, measured, and what stayed

`tegnar_spec.py` now holds the race's numbers in ONE place; six files carried
`1.3547` as a literal and five of them agreeing is a rig, a horse and a grip that
disagree while every gate passes.

* **the muzzle stood 103.5 mm proud = 44.6 % of head height**, making the head
  309.7 mm deep against 232.2 tall (ratio 1.334). The covers measure a skull as
  deep as it is tall (1.00) with the nose leading the brow by 2.9 % of head
  height. The old build printed **58.3 mm** for the same thing — computed off the
  station table, missing the centre-lead, the solidify offset and the `/1.13`.
* **the FACE cell rect was mis-registered by 7 px** (it straddled two rows of the
  ORC & GOBLIN grid) and was then pasted into a fixed 0.62 band whatever its shape:
  a **1.97× vertical stretch**. The grid was re-measured off column/row luminance
  minima (columns pitch 38.1 from x 826, rows pitch 23.6 from y 509) → the cell is
  `(1055, 533, 1093, 557)`, the paste preserves aspect (1.004×, asserted) and is
  positioned so the painted eye row lands on the geometry's eye station.
* **the "abs" were literal**: the mask's lit polys sampled `HIDE` and its dark
  polys `HIDE_DK`, both crops of `all skin sheets.png` TORSO FRONT. New
  `FACE_LIT` / `FACE_DK` / `SKULL` cells are cut from the FACE painting's own brow
  band, socket band and cranium, on the same four step values, and
  `build_tegnar_sheet.py` gates them on **row-mean SD** against the torso cells it
  measures in the same run (ceiling = half the quietest torso cell).
* **and the mask went.** With it on vs off, the face patch at 26×33 and 11×14 px
  measures sd 25.84 → 23.63 and grad-x 10.03 → 7.79: it **cost 22 % of the face's
  own horizontal structure**, because it covered 70 % of the painted face. The orc
  settles the argument — `or_bruiser_body` IS `he_spearman_body`, so the orc has
  no head geometry at all and its signed beast read is 6 tris of tusk plus paint.
  What survives is the BROW SHELF alone: 20 t, 14.0 mm proud, 122.8 mm wide
  (wide-to-proud 8.77), covering 7.5 % of the head island, its lip 10.2 mm above
  the painted eye row.
* the head island is now **two** disjoint UV islands (front → FACE, cranium →
  SKULL). That also fixes a silent register bug: the whole head used to project
  over its own bbox (±0.0811) while `face_subrect` computed the mask's sub-rect
  against the FRONT FACET's (±0.0614) — 24 % out.

**Three new gate rows in `unit_lib.run_gates`**, opt-in via a `face_contract`
block, so this class cannot come back on a race that has not read the config:
wide-to-proud ≥ 1.60, island cover ≤ 15 %, head depth ≤ 1.06 × height.

## +20 %, AND WHAT DID NOT HAVE TO CHANGE

`SCALE 1.3547 → 1.6256`, stature **2.9261 m**; heavy horse `×1.30 → ×1.56`, object
scale `0.330989 → 0.397187`, withers **2.2377 m** measured (research 4.4's spec
said 2.08 for the ×1.30 build; the file measured 1.4364 m at the withers, so that
spec was already 12 % optimistic — the measurement wins, as it did on 8/24).
`race_build_feasibility.md` had independently derived **×1.58** for this mount from
the cube law of an eight-foot rider's mass, so his eye landed 1.3 % off a number
the research already had.

**BAKE NOTHING.** Body bit-identical (263/262/958/34, vhash `e1409081`), 41 rest
bones bit-identical, clip proof PASS clean-room with head parts rigid to ≤
0.0008 mm in the Head frame and gaze delta 0.000°. Engine handoff unchanged in
kind: move speed **×1.6256** or his feet skate.

## THE TIER LADDER — and why "oversize" had to become a solved ratio

`build_tegnar_tiers.py`. t1 Outrider (no helm, bone-white head wrap cut from the
head's own crown polys) / t2 Umen Rider (shipped) / t3 Standard-Sworn (matched
oversize shoulder slabs + bracers, wide belt, lamellar chest band). 3 look
variants each, sharing 2 extra vertex-identical bodies (`tg_body_b/c`, only the
`uvhash` differs, asserted).

* **`OVERSIZE` as a multiplier on the race scale does not survive contact with the
  library.** The pieces are not unit-scaled to each other (`t3_bracer_l` is 293 mm
  in its own file, `t3_pauldron_l` 241 mm), so one factor delivered 1.26× on one
  shoulder, 1.33× on the other and **3.97× on a forearm**. It is now a TARGET RATIO
  against the wearer's own girth at that bone, solved iteratively about the piece's
  own centroid and asserted.
* **matched pairs need ONE reference girth.** The human body's left and right arm
  vertex groups are NOT symmetric — LeftArm girth 263.6 mm against RightArm
  363.1 mm — so per-side solving produced a 385 mm slab on one shoulder and a
  530 mm one on the other. That is the ORC's story (looted, mismatched) and the
  exact thing this race must never be. Both sides take the larger reference and
  the delivered pair is asserted equal.
* **oversize is not the same as intersecting.** `attach_scaled` scales about the
  BONE HEAD, so a piece that grows outward at its rim grows inward at its root.
  `clear_outward` slides slabs outboard / grows rings until `armour_fit` reports
  zero inside, and prints the amount.
* **the slabs must break the YOKE's outline or the tier cannot be seen.** Fitted to
  girth alone they did not, and t3's kit width came out identical to t2's — 0.00 px
  of tier at 44 px on the pieces he asked to be massive. `PAULDRON_PROUD_M = 0.055`
  is now solved against the yoke's own measured edge.
* delivered rungs: t1→t2 **+1.78 px** of head top (the comb), t2→t3 **+1.29 px** of
  kit width, both at a 44 px figure.

**Trade stated, not smuggled:** t3 gets no cuirass. The decree fence is *"no plate
cuirass, ever"* and his own 8/24 direction is *"ultra ripped"*, which a covered
torso cannot say. The bands-vs-slab separation from the orc is carried by MATCHED
PAIRS plus a horizontal lamellar chest BAND instead. The t3 horse-tail STANDARD is
**not built** — t3a is 873 tris against a 903 ceiling — and the bone-white accent
the decree puts on the standard is carried by the pauldron and chest-band rims.
That substitution is in the manifest's `not_built`.

**A find used for the first time:** the drake BELLY PLATES cell
(`all skin sheets.png` 1095,656–1144,741) — painted lamellar, 16.5 px row pitch —
was recorded on 8/24 as *"nothing on the roster samples it"*. It is the Tegnar's
`BANDS` cell now.

## Run order (in the config as `run_order`)

`build_tegnar_sheet.py` → `build_tegnar.py` → `arm_tegnar.py` →
`build_tegnar_tiers.py` → `build_tegnar_horse.py`. The first two delete and
re-create objects the third and fourth add to.

## Gates

`ROSTER GATE: PASS (82 units)`, `tegnar_umen_rider: PASS (27/27)` including the
three new face rows. `gate_palm_grips.py` clean-room on all five race blends:
**0 FAILED**, and the choppa/goblin/lizard/skeleton numbers are bit-unchanged by
the `palm_frame` edits, which is the point of the opt-in.

## Open, for his eye

* the head at 44 px is a dark blob with a pale face patch. That is what a
  black-skinned race looks like at that size and it is what `crop_dd.png` says
  happens to the Death Dealer too — but he has not seen it at 44 px before.
* the t3 standard is missing (tri ceiling), flagged above.
* `render_tegnar_check.py` prints a `ratio tegnar/human` line that now measures the
  WEAPONS' bounding boxes, not the figures — his sword hold puts the sabre
  horizontal, so the number reads 1.098 where the figures are 1.6256 apart. The
  panel header states both statures; the line itself is stale and harmless.

# 2026-08-25 · The Tegnar mounted sabre was never broken — the palm instrument was

A sweep of `production/race_cavalry_report.json` read the tegnar cavalry rider's
`tg_umen_rider_sabre` as catastrophically misplaced: `resid_mm 1308.5`,
`palm_to_surface_mm 769.6` against a 12.36 mm target, 68.84 mm of blade in the
body. **The grip is bit-exact on his 8/24 hand placement and always was.** No
blend was modified by this job.

## THE CAUSE — a freshly appended child's `matrix_world` is parent-relative

`build_race_cavalry.palm_at_rest()` re-opened the source blend, appended the
body / rig / weapons into an empty file, and measured — with **no
`view_layer.update()` between the append and the measurement**.

`palm_frame.palm_frame()` takes the palm centroid through `body.matrix_world` and
the bone landmarks through `arm.matrix_world`. The armature is a ROOT object, so
its matrix was already right; the body is parented to it, so its verts were read
in **armature-local space** — the race scale and the roster row offset present in
one half of the measurement and missing from the other. On the Tegnar that is a
factor of exactly 1.6256:

| | published | true (same code, one `view_layer.update()` added) |
|---|---|---|
| palm centroid | −0.645363, 0.020879, 1.138333 | −1.049103, 0.038353, 1.850473 |
| bone mid → centroid | 1600.163 mm | 38.896 mm ( = 23.93 × 1.6256, exact) |
| resid | 1308.547 mm | 126.492 mm |
| palm → surface | 769.582 mm | 103.906 mm |

Reproduced bit-for-bit in a scratch script before anything was changed: with the
update suppressed it prints `769.582 / 1308.547 / 1600.163` and the identical
`frame_vs_bone_deg [38.937, 75.26, 75.701]` the report published.

**The tell was in the file the whole time.** The undead entry and the tegnar entry
were published with the *identical* palm centroid to six decimals and the
identical 1600.163 mm bone-to-centroid — two different figures at two different
scales cannot agree to six decimals. Identical values across regions mean a
broken instrument, never agreement. Every race's `palm` block in that report is
affected; only the tegnar one was in this job's scope and has been re-measured.

Fixed at `tools/blender/units/build_race_cavalry.py:palm_at_rest`, with an assert
that the palm centroid lands within 8× the scaled human 23.93 mm of the hand bone
— the broken run reads 1600 mm against a 311 mm ceiling and now dies loudly.

## THE SECOND BAD NUMBER — `body_overlap` in a raised-arm pose

`palm_frame.body_overlap()` calls a point inside the body when
`(p − nearest_surface_point) · normal < 0`. On a mounted rider with the weapon arm
up that is a false-positive machine: on the shipping tegnar blend it calls **85 of
the sabre's 148 verts "inside the body", deepest 362.9 mm — and 57 of those 85 lie
outside the body's own bounding box**, the worst at y +0.825 where the body ends at
y +0.539, i.e. 286 mm *behind* the rider. The already-accepted undead mounted
skeleton reads the same way (93 of 148, 69 of them outside the bbox). The real
figure is the at-rest 6 verts / 68.84 mm, and all four rendered angles show the
blade clearing the head and the torso. Trust this instrument only as a *relative*
number against a reference, exactly as its own docstring says.

## What a bone-parented grip actually guarantees, measured

A bone-parented weapon's `matrix_basis` is pose-invariant, so the mounted rider's
grip datum must equal the foot unit's to the digit. Measured off the **evaluated
(deformed)** hand mesh — the only palm instrument valid on a posed figure — it
does, on both files opened cold from disk:

    f 0.161079   resid 126.492 mm   palm→surface 103.906 mm

and the object's channels are `max |delta| = 0.0` against
`tegnar_grips/tegnar_war_sabre_grip.json`'s hand placement. Re-inheriting or
re-solving the grip would only have moved his hand off itself.

## `race_cavalry_report.json` now carries a verdict

The report had no pass/fail field, which is how a 769 mm number shipped unseen.
`render_race_cavalry_check.py` — the tool that already opens every mounted blend
from disk the way a consumer does — now measures a `grip` block (evaluated-palm
datum, nearest hand vertex, and the raw transform channels so a byte diff against
a master needs no Blender session) and prints and stores an explicit `verdict`
with every gate row. All four mounted blends: **PASS**.

## Open, for his eye — NOT touched, because a grip is master data

On the same instrument the nearest **hand vertex** sits **50.85 mm** from the
sabre surface, where his lizard spear reads 0.09 mm and his skeleton sword
3.44 mm (5.59 mm scaled to 1.6256). His own 8/24 hand placement holds this 2.49 m
sabre about 45 mm further out of the fist than his other holds do. Invisible at
the 44 px read. His call whether to re-place it — nothing here re-solved it.

Related and stale: `production/palm_gate_tegnar_units.json` (21:11) records
`stand-off 12.36 mm vs his 12.36 — PASS` for a placement his own hand replaced at
21:17 and `propagate_sabre_master.py` wrote into the blend at 21:35. The gate's
reference for this weapon is the human master × 1.6256 = 12.36 mm; his hand
delivers 103.906 mm. Re-running `gate_palm_grips.py` today would report a FAIL
that is really "his hand supersedes the machine target and the gate has not been
re-baselined to it". Left alone deliberately.

# 2026-08-25 · THE UNDEAD PERSONALITY LAYER — his recipe, and the two instruments that lied on the way

His recipe, 8/24, binding: **(1)** *"mix zombie animations into how the undead
walk … add the undead shambles"* — but *"keep the arms and upper torso like the
human empires"* and *"slow them down"*. **(2)** undead *"carry their weapons
with more weight … swings and attacks a bit more clumsy"*. And the amendment
that governs both: *"dont break any of the animations! the human empire
animations should be treated as truth."*

Tools: `tools/blender/units/build_undead_personality.py` (`-- cav` for the
mounted beat), `verify_undead_personality.py` (`-- cav`),
`render_undead_personality_check.py`. Numbers:
`production/undead_personality_report.json`. Sheet:
`production/undead_personality_check.png`.

**24 clips: 23 `UD_*` on the foot roster + `UD_CAV_BEAT_undead_skeleton_rider`.**
`undead_army_units.blend` held **zero actions** before this — the undead were
exporting with no clip set at all, because `export_units_glb.py` asserts a
non-human race against *the exact set present in its own blend*.

## ZERO RETARGET IS A MEASUREMENT, AND IT CAME BACK EXACT

RECON's `PSXRig`, BP's `PSXRig_skeleton/_barrowward/_revenant/_vespera` and BP's
human rigs: **41 of 41 bone names identical, and every bone's `matrix_local`
differs by EXACTLY 0** — not "close", zero. The 19 `zombie_*` clips are already
inside `RECONgame/assets/shared/anim_library.blend` as actions on `PSXRig`; the
FBX in `assets/shared/mixamo_clips/` never had to be touched.

## WHO OWNS THE HIPS — stated, because a hips fight reads as a broken spine

**The zombie owns the whole pelvis and everything below it** — `Hips` rotation
AND location, both legs, feet, toes, verbatim. **The human owns the carriage** —
`Neck`, `Head`, both arms, both hands, every finger, `matrix_basis` verbatim.
**The three spine joints are the ADAPTER**: they carry his own local channels
plus an equal third each of the correction that puts `Spine2` at exactly the
armature-space rotation the human clip gives it.

Taking the pelvis whole is what keeps foot contact. Splitting hips rotation off
to the human would have swung the entire leg assembly by the difference —
**measured 22.2 deg of mean hips rotation between the two walks, which on a
0.9 m leg is ~0.34 m of foot displacement.** Spreading the adapter over three
joints rather than kinking one matters because the correction is not small:
**40.2 deg peak, 25.4 deg mean on the walk.**

Result, from a clean room: **chest world-rotation error 0.000 deg on every
shamble clip**, upper-body `matrix_basis` within **4.8e-07** of his clip, lower
body within **5.3e-07** of the zombie's.

## TRAVEL: THE HUMAN CONVENTION IS THE WRONG ONE HERE, AND THE NUMBER SAYS SO

`import_recon_anims.strip_root_motion` FLATTENS the human clips' travelling axis
(it writes every key to the frame-one value, so `HE_*` hips fore-aft range is
exactly 0.000). The zombie clips **do not travel** — measured net hips drift
0.000 m on `zombie_walk`, 2.6e-05 m on `zombie_run`. So this build pins
**nothing**: flattening a curve that carries the pelvis's fore-aft surge would
slide the stance foot by the surge. Zero-drift is asserted per clip, not assumed.

## THE CLUMSY SWING: RETIME + AN OVERSHOOT THE ELBOW GETS A VOTE ON

His arc is a POSE PATH; a monotonic reparameterisation with exact endpoints
leaves it untouched and only changes the speed along it. Strike beat found as
the fastest right-hand frame, pushed 10% later (`WINDUP_SHIFT`), windup eased
`u^1.55` into the beat and the recovery `1-(1-x)^1.55` out of it — laborious in,
dragging out. Then a damped `(1-t)e^{-2.5t}sin(2.5*pi*t)` overshoot on
`RightArm`/`RightForeArm` about **the axis the swing itself turned on**, so it
continues his arc instead of inventing a direction.

**THE AMPLITUDE IS SEARCHED, NOT SET.** The first build shipped a constant 8 deg
and `UD_sword_attack_c` came back with the elbow **18 mm above** where his own
clip puts it. The builder now steps the amplitude down (1.0, 0.85, 0.7, …) until
the overshot arm puts the elbow no higher, the arm no straighter and the hand no
further behind the chest than HIS clip already does at the same warped times.
Five swings kept the full 8 deg; `UD_sword_attack_c` took **0.40** and the
mounted beat took **0.55** (it was one frame over on hand-behind-chest).

## TWO INSTRUMENTS LIED, AND BOTH ARE WORTH KEEPING

**1. AN APPENDED ARMATURE ARRIVES `hide_viewport=True`, WHICH TAKES IT OUT OF
THE DEPSGRAPH.** The action assigns, the slot binds, `fcurve.evaluate()` returns
the right numbers — and every pose bone reads dead rest. A whole measurement
pass came back as a table of `0.00`s that looked like a legitimate finding
("both pelvises are identical"). The tell is that it was *exactly* zero. An
earlier probe had survived only because it happened to also append the BODY,
whose armature modifier drags the rig back into the depsgraph.

**2. A POSE BONE'S `head` IS IN ARMATURE SPACE, AND ON THIS RIG ARMATURE SPACE
IS Y-UP / +Z-FORWARD** while the armature OBJECT carries the quarter turn that
makes the world Z-up. Dotting a pose bone against a world axis therefore
measures a different axis in silence: the first build's gait-phase datum picked
the frame the toe was *lowest*, not the frame it was furthest *forward*, and
every number it printed was plausible. `rig_axes()` now reads both axes off the
skeleton — up = Head above Hips, forward = the toe ahead of its own ankle — and
two independent instruments now agree on the phases (0.231 human / 0.083 zombie).

## THE GATE HAD TO STOP USING ABSOLUTES

Three house thresholds failed on clips that are *his, unchanged*:

* **"arm extension < 0.97 of reach"** — rest is a **T-pose**, so `reach` IS the
  maximum and his own approved sword cut reaches **1.000**. A cut straightens
  the arm; that is what a cut is.
* **"nothing below the ground plane"** — a DEATH clip lays a body down.
  `HE_death_left` already goes **0.195 m** under.
* **"edge stretch"** — meaningless without the figure it is judged against, per
  the precedent already in `verify_undead_clips.py`.

Every craft number is now measured on the SAME body with the SAME instrument for
the derived clip and for its human source, and gated on the difference. On the
retime-only clips the two are identical to four decimals — `UD_sword_prime` sink
0.1372 vs his 0.1372, ext 0.9744 vs 0.9744, stretch 2.041 vs 2.041 — which is
exactly what a pure reparameterisation should produce, and is itself the proof
that the retime did not re-pose anything.

**And a per-frame slide number cannot be compared between clips of different
length.** The derived walk packs the zombie's 122-frame cycle into 40 frames, so
its per-frame foot travel is ~3x the source's *by arithmetic alone*. The gate is
now slide **per cycle**: `UD_sword_walk` **8735 mm** against `zombie_walk`'s
**9590**, R **2308** against **2440**. Contact was not broken; it improved
slightly, because sampling loses a little of the source's worst frame.

## WHAT THE SHAMBLE ACTUALLY IS, IN NUMBERS — for his eye

| | hips lateral sway | foot track | leg travel/cycle | stride |
|---|---|---|---|---|
| `HE_sword_walk` | 0.055 m | 0.291–0.454 m | 288 deg | — |
| `zombie_walk` | 0.397 m | 0.360–0.665 m | 448 deg | 1.126 m |
| `UD_sword_walk` | **0.397 m** | **0.366–0.661 m** | 410 deg | **1.102 m** |

The waddle is the RECON zombie clip's own, transferred whole — the derived
figures match the source to 6 mm. **Dead-zone 0% of the cycle** on all three
(the render strip's second half *looks* static at 8 samples; the trace says the
right leg swings from −0.471 to +0.517 between phase 0.54 and 0.77). If it reads
drunk rather than dead, the lever is one scalar on the zombie hips lateral
channel — not a re-author.

## THE MOUNTED BEAT: THE SEAT SURVIVES BY CONSTRUCTION, AND WAS MEASURED ANYWAY

`PSXRig_skeleton` is BONE-parented to the horse's `Back`, so the mount carries
the rider; a reparameterisation of the rider's own channels samples the same
poses at different times and cannot move his butt off the marker. Measured
against `cavalry_lib.seat_error_mm`: **source max 0.00019 mm, derived max
0.00019 mm, worst per-sample difference 0.000000 mm.** The rider clip carries
**scale** channels, so the bake keys location + rotation + scale — **41/41 bones
fully keyed**; dropping scale would have left the clip leaning on unkeyed pose
state.

## HOUSE LAWS HONOURED, WITH THE PROOF

* `human_empire_units.blend` and RECON's `anim_library.blend` are **sha256
  unchanged** by the whole run — asserted at the end of build and of verify.
* Source actions are appended, used, and **swept**; the blend is asserted to
  contain only `UD_*` afterwards, and the object count is asserted unchanged
  (**91 → 91**, cav **14 → 14**) because an append drags armatures.
* Every rig on disk is at **identity pose, max deviation 0.000e+00** — clearing
  an action does not clear the pose.
* Every action carries a fake user; zero-user datablocks are not written.
* Saved compressed, `save_version = 0`, no `.blend` backups.
  `undead_army_units.blend` 2.71 → 6.03 MB, cav 0.48 → 0.54 MB.
* Verified from a **fresh empty file**, appending from what was saved.

## Open, for his eye and for the next window

1. **Naming divergence, cross-agent.** This layer ships `UD_sword_walk` — race
   token swapped for race token, mirroring `HE_sword_walk`. The lizard layer
   built in parallel uses `LZ_` + the FULL source name (`LZ_HE_sword_walk`,
   `lizard_tail_layer.py:180`). One of the two should give way before the VAT
   manifest is written; the engine's clip table is easier if every race uses the
   same suffix.
2. **The tempo anchor.** The two sources disagree on cadence by 4.5x (human 27
   frames/stride, zombie 122). This build anchors on the HUMAN cadence x1.50 =
   40 frames, which keeps his arm swing legible; anchoring on the zombie gives a
   122-frame stride and near-frozen arms. The engine re-times from velocity, so
   this is a preview rate — but it is the rate the sheet shows.
3. **`UD_sword_prime` floats 0.137 m off the ground** — inherited from
   `HE_sword_prime`, measured identical. Not touched: the human library is truth.
4. **No `UD_pole_*` / `UD_bow_*`** — no undead pole or bow model exists. The foot
   roster is sword (skeleton, barrowward) plus unarmed (vespera).
5. **Review-scene staging DEFERRED** — the horde agent owns
   `human_review_scene.blend` this wave. Staging the undead personality set into
   it belongs to the showcase pass.
6. **These clips are the VAT baker's first undead input.** `bake_bone_vat.py`
   does not exist yet (`GLB_EXPORT_HANDOFF_2026-08-24.md` §3); the stride numbers
   above are what its manifest needs.


## 2026-08-25 · LIZARDMAN PERSONALITY LAYER — the tail wiggle

Caleb, 8/24: *"tails wiggle when they do things"*. An ADDITIVE travelling wave on
`tail_01..tail_04`, written into a race-prefixed DERIVED COPY of every clip the
lizard roster plays. `human_empire_units.blend` was opened read-only and its
SHA-256 is byte-identical before and after
(`0da330038228485893c72c26f517e5f544386cc479a745e7a4bd898f85235f23`).

### Files

| what | where |
|---|---|
| the wave, as numbers (plain CPython, no `bpy`) | `tools/blender/units/lizard_tail_layer.py` |
| the builder (dry-run default, `-- --apply`) | `tools/blender/units/build_lizard_tail_layer.py` |
| clean-room verifier, reads from disk | `tools/blender/units/verify_lizard_tail_layer.py` |
| the strip + the 44 px measurement | `tools/blender/units/render_lizard_tail_check.py` |
| build log | `production/lizard_tail_layer_build.json` |
| gate report | `production/lizard_personality_report.json` |
| the strip | `production/lizard_tail_check.png` |

### 14 clips built

`lizardmen_units.blend` (13): `LZ_shoulder_idle` `LZ_shoulder_march`
`LZ_pole_idle` `LZ_pole_walk` `LZ_pole_run` `LZ_polearm_thrust`
`LZ_death_front` `LZ_death_back` `LZ_death_left` `LZ_death_right`
`LZ_hit_react` `LZ_turn_left` `LZ_turn_right`. Both cavalry blends (1 each):
`LZ_CAV_BEAT_lizardman_spearman_rider`.

Naming follows the coordinator's 2026-08-25 ruling — the derived clip REPLACES
the `HE_` race token rather than prepending to the whole name, mirroring the
undead layer's `UD_sword_walk`. `derived_name()` is the single point that
implements it (`lizard_tail_layer.py`), so a future race token is a one-line add.

### THE FOOTAGE CAME FIRST, and every constant points back at a frame

* `youtube.com/watch?v=28FzV5OHqMU` — Komodo dragon walking, BBC, sampled 8 fps
  into a 6x6 sheet. It shows four things and each one bought a constant:
  the tail PARKS to one side for 4-6 sampled frames then sweeps across in 2
  (**`H3 = 0.18`**, a THIRD harmonic — odd, so no side bias; a second harmonic
  would read as a permanent lean); the base leads and the tip trails, C at the
  extremes and S in transit (**`LAG_DEG = 50` per segment**); the tail lifts at
  each extreme and drops through centre, twice per lateral cycle
  (**`PITCH_RATIO = 0.35` at DOUBLE frequency, `-cos 2x`**); excursion grows
  distally and the base barely bends (**`SHAPE = 0.32/0.55/0.80/1.00`**).
* `youtube.com/watch?v=Hf9tTZS8xYc` — lateral undulation top-down. The wave
  TRAVELS caudally; a bit under one wavelength spans the visible length. 50 deg
  x 4 bones = 150 deg = 0.42 of a wavelength over the tail: one travelling C.
* `youtube.com/watch?v=tNt-EG4rTVY` — savannah monitor at rest. A resting
  lizard's tail is STILL. This is why the idle sits at the FLOOR of the band.

**50 deg is also the project's own precedent**: the shipped `CLIP_tail_sway`
measures **52 deg** of lag `tail_01` to `tail_02`. This layer keeps it and
extends it down the chain.

Documented reptile locomotion supplies the frequency law: axial undulation runs
at ONE cycle per STRIDE. So on any clip whose feet give a clean stride signal the
tail's period IS the stride period. A tail beating against the legs is worse than
no tail.

### AMPLITUDE IS SOLVED, NOT TYPED

The authored quantity is the tail TIP's peak-to-peak LATERAL excursion in world
millimetres — measured in the HIPS' frame so the body's own travel and turn are
divided out. `SHAPE` fixes the distribution; one scalar is solved per clip
against a target set by the clip's own measured ENERGY:

    target_mm = 75 + 125 * clamp(E_rel / 2.5, 0, 1) ** 0.6

`E_rel` = RMS per-frame mean bone-head speed / `HE_pole_walk`'s 0.020806 m/frame.
The band's ends are derived, not felt: 51 mm/px at the measured 44-px framing, so
75 mm is ~1.5 px (the smallest excursion that can move an outline pixel) and
200 mm is ~4 px (past which a 44 px figure reads as a wagging dog).

| clip | E_rel | cycles | s/cycle | tip mm | tail_01..04 peak deg |
|---|---|---|---|---|---|
| `LZ_shoulder_idle` | 0.00 | 1 | 1.63 | 74.6 | 1.31 / 2.25 / 3.27 / 4.09 |
| `LZ_pole_idle` | 0.02 | 2 | 1.31 | 82.2 | 1.27 / 2.18 / 3.17 / 3.97 |
| `LZ_pole_walk` | 1.00 | 1 **gait** | 1.25 | 145.8 | 2.34 / 4.02 / 5.85 / 7.32 |
| `LZ_shoulder_march` | 1.33 | 1 **gait** | 1.29 | 161.2 | 2.65 / 4.55 / 6.62 / 8.28 |
| `LZ_polearm_thrust` | 1.38 | 3 | 1.08 | 160.4 | 1.57 / 2.71 / 3.94 / 4.92 |
| `LZ_pole_run` | 2.33 | 1 **gait** | 0.63 | 191.8 | 3.49 / 5.99 / 8.71 / 10.89 |
| `LZ_hit_react` | 3.76 | 2 **gait** | 0.73 | 196.2 | 2.77 / 4.76 / 6.92 / 8.65 |
| `LZ_death_front/back/left/right` | 1.35-2.53 | 2.3-3.4 | 1.25 | 157-197 | up to 5.48 / 9.42 / 13.70 / 17.12 |
| `LZ_turn_left/right` | 0.97-1.27 | 1.0 | 1.25 | 141.9 / 154.1 | up to 4.39 / 7.55 / 10.98 / 13.72 |
| `LZ_CAV_BEAT_..._rider` | 0.19 | 2 | 0.98 | 100.2 | 1.25 / 2.14 / 3.12 / 3.89 |

Solve residual 0.02-4.29 mm (worst 2.9 % of target). **The shipping idle,
`HE_shoulder_idle`, has energy EXACTLY 0.0 — it is a static held pose.** The tail
is the only thing on that figure that moves at all, which is the whole point.

Non-gait clips beat at 30 frames, and 30 is not invented: it is `HE_pole_walk`'s
own stride period, so an idling lizardman's tail beats at the tempo he walks at.

### GATES — all from a clean empty file, appending what was SAVED

| gate | result |
|---|---|
| `human_empire_units.blend` SHA before/after | **identical**, 51 actions fingerprinted key-by-key |
| non-tail channels bit-identical to source (co, both handles, both handle types, interp, easing, amplitude, back, period, extrapolation, mute, modifiers) | **13/13 PASS** |
| curve counts | source + 28 = 4 bones x (4 quat + 3 loc) on every clip |
| **additivity**: every non-tail bone's world head, source clip vs derived, every frame | **0.0 mm on all 13 clips** |
| loop closure, 7 looping clips: tail quaternion f0 vs f1 | worst **0.056 deg** (acos noise floor is 0.040) |
| loop closure: tail TIP world position f0 vs f1 | worst **0.159 mm** |
| rider SEAT/BUTT vs the LOCKED `mounted_riding_pose.json` | **0.00036 mm**, source and derived identical, both blends |
| rider hips travel under the wiggle | **0.0 mm** — the layer is downstream of Hips by construction |
| every pose bone QUATERNION, all 4 armatures x 3 blends | PASS, zero euler |
| every blend opens at rest (`matrix_basis` vs identity) | **0.000e+00** |
| `use_fake_user` on every derived clip | PASS |
| `.blend1` backups | none — `save_version = 0` |

Sizes: `lizardmen_units.blend` 0.71 to 2.25 MB (13 derived copies of the human
channel tables is what the immutable-library law costs), cavalry 0.51 to 0.57 MB.

### CONTACT — the belt defect is NOT worsened

Overlapping triangle PAIRS, tail vs body and vs every bone-parented piece within
0.30 m of the tail at rest, every frame, all three unit families, measured under
the SOURCE clip as well as the derived one.

* `lz_spearman_fiber_belt` (and `_b`, `_c`, and the mistfen/sunscale belts) sit
  at **4 pairs at rest** — the recorded 2026-08-24 defect, reproduced exactly.
  **12 of 13 clips: derived == source, 4 pairs, unchanged.** The `SHAPE[0]=0.32`
  root is what bought this.
* The cavalry clip: `fen_drake` 7 pairs and `lz_spearman_pavise` 17 pairs, both
  pre-existing, both **unchanged** by the layer.
* **`LZ_hit_react` is the ONE exception**: belt 5 to 6 (+1), `lz_spearman_pavise`
  15 to 22 (+7), `lz_spearman_bone_bracer_l` 15 to 17 (+2). All three are already
  non-zero in the SOURCE clip — `HE_hit_react` staggers the man and swings his
  1.05 m pavise back THROUGH the tail before this layer exists. See open item 1.
* `lz_*_body` vs the tail runs 6-8 pairs at rest and is **not** a defect: the
  tail is a separate 21-vertex mesh that PLUGS INTO the body at the root, same
  material, opaque. It is excluded from the cap criterion by name.

### DOES IT READ AT 44 PX? — measured, both ways round

`measure_tier_read.py`'s camera formula verbatim, ortho solved once on the IDLE
body so the shipping stance lands at the squint height, spear excluded from the
solve and the mask (its 2.25 m haft is most of the frame) and kept in the strip.
Run at azim 40 (the canonical RTS angle — a FRONT three-quarter, and this unit's
tail is BEHIND him) AND at azim 220 (the same rig turned, tail to camera).
Judging a tail only from the one angle that cannot see it would be a rigged test.

**`tail-only` is derived clip vs SOURCE clip at the SAME frame** — it subtracts
the body's own motion and leaves only what this layer added.

| view | tail tip | silhouette change | TAIL-ONLY, binary | TAIL-ONLY, coverage |
|---|---|---|---|---|
| idle, front | 0.82 px | 0.36 % | 1 px | 5 px change >10 %, worst 47 % |
| idle, rear | 0.82 px | 2.67 % | 8 px | **24 px change >10 %, 17 px >25 %, worst 88 %** |
| attack, front | 1.60 px | 36.98 % | 8 px | 22 px >10 %, worst 52 % |
| attack, rear | 2.58 px | 44.37 % | 11 px | 32 px >10 %, worst 66 % |

**Answer: YES from the rear and three-quarter-rear, MARGINALLY from the front.**
On the shipping idle seen from behind, the tail alone moves 2.67 % of the
silhouette — against the **3.6 %** this same unit's whole t1 to t2 armour step
measures (recorded 8/24). A tail wiggle is three-quarters of an armour tier's
worth of read, on a clip that is otherwise a frozen pose. From the front the
body occludes it and it reads as a 1-pixel flicker at the hip, not an arc.

### A MEASUREMENT THAT LOOKED FINE AND WAS NOT — record this one

The first read said `tail_only = 0.0 %` in **all four views**, which would have
meant the layer was invisible. It was the INSTRUMENT: the 44 px mask thresholds
alpha at 0.5, and at that size the tail is a sliver covering 20-40 % of a pixel,
so `> 0.5` discards it in BOTH images and the difference of two zeros is zero.
Nothing on screen thresholds — a 30 %-covered pixel is DRAWN 30 % dark and moving
it reads. Both numbers are now reported: binary (comparable to the tier ladder)
and coverage (what the eye gets). **A silhouette gate at 44 px will silently
erase anything thinner than half a pixel.**

### TWO BUGS THIS BUILD MADE AND FIXED, both worth the ledger

1. **A LOOP HAS n SAMPLES FOR n-1 DISTINCT POSITIONS.** The energy envelope was
   circular-smoothed over the full n-frame array, which gives frame f0 and frame
   f1 — the SAME loop position — different neighbourhoods and therefore different
   envelope values. Measured cost before the fix: **4.8 mm of tail-tip jump on
   `HE_pole_run`, 4.2 mm on `HE_pole_idle`**, once per cycle, forever. Smooth the
   n-1 distinct samples and mirror the first onto the last: worst is now
   0.159 mm.
2. **PENETRATION DEPTH BY `find_nearest` SIGN IS INVALID ON OPEN SHELLS.** Used
   as an amplitude-cap criterion it reported the 21-vertex tail **1548 mm inside
   `lz_spearman_pavise`** and **1075 mm inside `lz_spearman_b_bone_plates`** —
   because those props are a slab and a 28-vertex open tube, not closed meshes,
   and the nearest face's normal points away from a distant vertex. The cap it
   drove slammed EVERY clip to its 0.377 floor and took the shipping idle from
   75 mm of tip travel down to 28. Overlapping triangle PAIRS need no sign test.

Also recorded: **a stride only means something in a cycle.** Gait detection by
FFT bin on `(LeftToe - RightToe)` reported bin 1 "dominant" on `HE_death_front` —
the feet drift apart exactly once as the man goes down — and locked that clip to
a **4.3 SECOND** tail cycle. Gait lock now requires the clip to loop.

### Open, for his eye and for the next window

1. **`HE_hit_react` swings the pavise through the tail in the SOURCE**, 15
   triangle pairs, before this layer exists; the wiggle adds 7 more. The
   amplitude cap ladder was run and **rejected**: its best rung, 0.44, took the
   residue from 15 pairs to 12 while halving the tail, for three pairs invisible
   at 44 px inside a shield that is already buried. The rule the builder now
   follows is *a cap is accepted only if it clears the worsening entirely*.
   The real fix is the pavise's placement on that clip, which is HIS master grip
   data — reported, not touched.
2. **`CLIP_tail_sway` is now superseded and is still wired up.** All nine lizard
   configs name it as `anim.tail` (`configs/5_lizardman_spearman.json` and
   `configs/6[0-7]_*.json`). If the engine plays it as a second track on top of
   an `LZ_*` clip the tail gets the wiggle TWICE. The configs are the build
   window's data and were not edited: **someone must decide whether `anim.tail`
   is dropped or `CLIP_tail_sway` is deleted.**
3. **The deaths do not go limp.** The tail lashes and then stops at its REST
   orientation, because the energy envelope decays to zero. A real tail flops
   down and stays down. That wants an authored settle offset and the ground is
   right there — needs a measurement pass and his nod, not a guess.
4. **`lz_spearman_tail` reads as a scythe blade at 44 px** on the attack rows of
   the strip (a long tapering dark hook off the hip). That is the mesh's own
   silhouette, not the layer. Flagged for his eye — if it reads as a second
   weapon that is a modelling note, not an animation one.
5. **The layer is not staged in `human_review_scene.blend`** — that file belongs
   to the showcase pass, per the queue.
6. **These 14 clips are the lizard's VAT input.** The per-clip frame ranges,
   cycle counts and stride locks in `production/lizard_tail_layer_build.json` are
   what a manifest needs.

---

## 2026-08-25 · GLB EXPORT + VAT PIPELINE (human half of the 10-bake battle)

Contract: `GLB_EXPORT_HANDOFF_2026-08-24.md`, decree `war_room/d1_renderer_decree_2026-08-24.md`.
New tools, all headless, re-runnable, **dry-run by default**, hash-asserted:

| tool | what it is |
|---|---|
| `tools/blender/units/export_lib.py` | the merge / atlas / COLOR_0 / temp-copy layer, shared by the two below so they cannot drift into different spaces |
| `tools/blender/units/export_glb.py` | `build_unit.py -- export-glb export [--apply]` — one GLB per unit-tier-variant |
| `tools/blender/units/bake_bone_vat.py` | `bake-all [--apply]` — per-race bone-matrix VAT + the reconstruction gate |
| `tools/blender/units/render_export_check.py` | renders the SHIPPED GLBs, reimported from disk |

Delivered: `assets/models/units/export/human/{spearman_t2,swordsman_t3,sword_shield_t3,archer_t2,knight_t4}.glb`,
`export/vat/human_vat.{bin,json}` + `human_vat_probe.json`, `export/vat/human_cavalry_vat.*`,
`export/manifest.json` (+ `manifest_notes.json`), `export/EXPORT_REPORT.json`.

### Design decisions worth not re-deriving

* **ONE material and ONE image per GLB**, so one MultiMesh is one draw call (the decree budgets
  ~80 for 40v40; keeping 6 material slots would have made it ~480). The unit's own sheet is the
  base canvas, **EXTENDED DOWNWARD** — the lizard/horde precedent, so every original texel keeps
  its pixel coordinates and the primary UVs are a pure `v` rescale. The weapon atlas is pasted
  into the new strip and every FLAT material becomes a 16x16 swatch. Then `shrink_unit_sheet.py`'s
  mask is applied in memory: 1.2-5.9 % of the canvas survives, and the cavalry blend's **1.64 MB
  packed sheet ships as a 65 kB embedded PNG** without touching a source.
* **Race scale is NOT inherited from the node transform** — handoff rule 2.6 says it is; measured,
  it is not. For a SKINNED mesh glTF ignores the node transform, so Blender bakes the armature
  object's rotation AND scale into the exported vertex data. Humans are 1.0 so nothing bit this
  wave; goblin 0.70 and Tegnar 1.6256 will. `manifest_notes.json` publishes
  `scale_baked_into_vertices: true`.
* **The VAT lives in the same baked space as the GLB vertices** — that is what makes it a
  ready-to-multiply transform for a bare ArrayMesh in a MultiMesh.
* `manifest.json` is pinned to the shape at the top of `battle_system/rendering/unit_model_resolver.gd`
  and contains `units` and nothing else. Everything this window wants to publish is in
  `manifest_notes.json` beside it. **The resolver derives a unit's leader-art cap as the highest
  tier present**, so a tier above the balance cap silently promotes leaders — never emit one.

### Measured facts (all established by parsing the GLB's own accessors, never assumed)

* **A `BYTE_COLOR` colour attribute DOES NOT SURVIVE the glTF exporter.** A known payload came back
  `(1,1,1,1)` on every loop. A **`FLOAT_COLOR`** attribute survives EXACTLY — written as normalized
  UNSIGNED_SHORT, values bit-for-bit (round-trip error 7.6e-06 across all five units). Skin data
  must go in FLOAT_COLOR. And the Blender IMPORTER converts COLOR_0 back to BYTE_COLOR on reimport,
  so **never measure COLOR_0 through a Blender round-trip** — parse the accessor.
* `export_all_vertex_colors=True` emits COLOR_1..n, and a colour attribute already on a source mesh
  (the cavalry `horse` carries one) can take the COLOR_0 slot. Delete every colour attribute on the
  copy; export `export_vertex_color='ACTIVE'`, `export_all_vertex_colors=False`.
* Exported skinned-mesh positions are the Blender WORLD rest positions with `(x, z, -y)` applied.
  Verified to 0.00e+00 worst-axis deviation on all five.
* **Every source mesh in this roster carries CUSTOM SPLIT NORMALS.** A merge that ignores them
  re-shades the whole figure. Carried per loop through the normal matrix; worst re-measured
  deviation 0.036 deg.
* The `horse` is skinned with **Preserve Volume (dual quaternion)**. glTF and the crowd shader are
  linear blend, so DQS is switched off on the export copy — otherwise the gate measures Blender
  against a skinning model that will never ship. **The DQS->LBS cost on the human horse is up to
  35.8 mm at Charge**; that fidelity is lost the moment the animal enters a linear-blend engine.
* Horse vertex weights do **not** sum to 1 (min 0.011, max 1.880, 212 of 347 verts under 1.0).
  Blender's armature modifier normalises; anything reproducing it must too. Reconstructing with
  raw weights was 947 mm out.
* `mesh.color_attributes.default_color` does not exist — it is `default_color_name` /
  `active_color_name`.

### THE DEFECT THAT NEARLY SHIPPED, and the gate that caught it

The merged cavalry knight came out **seated from the waist down with the body in T-pose**:
bone-parented plates read their POSED `matrix_world` and landed on the seated man, while the body
was read from `obj.data`, which is the undeformed mesh — a rider's seat lives in the ARMATURE POSE,
not in his mesh. `verify_rest_bind` returned **0.0004 mm on that broken figure**, because it
compares the merged mesh to itself through a bind that is identity at rest: a clean answer for the
wrong reason. Only the VAT reconstruction gate saw it (1193 mm). Fix: geometry is now always taken
from the **depsgraph-evaluated** object.

### `mounted_riding_pose.json` HAS NEVER BEEN WIRED INTO THE CAVALRY BLENDS

Its own `TODO_WIRE_INTO_THE_BUILD` field says so: *"THIS IS A SCENE-ONLY FIX UNTIL WIRED. The next
run of build_cavalry2.py WIPES IT."* Its `applied_to` list is the six `PSXRig_knight.00N` copies in
`production/human_review_scene.blend` — **not** the per-weapon cavalry blends, which were last saved
2026-08-22, the day before he placed it. Measured: in `human_cavalry_knight_lance.blend` today
`LeftArm`, `LeftForeArm`, `RightArm` and `RightForeArm` all carry an IDENTITY `matrix_basis`, and a
render of the source blend shows the T-pose arms.

`export_lib.apply_riding_pose` now applies the LOCKED master's three propagated bones (Spine,
LeftArm, LeftForeArm) to the export COPY, gated on his own signature: rein elbow **125.2854 deg**
(measured 125.29 after, 180.00 before) and BUTT-node drift **< 0.01 mm**. The right arm chain is
`NOT_propagated` (per-weapon) and is left alone. **`build_cavalry2.py` still needs wiring** — this
fixes the export, not the source.

### Numbers delivered

| GLB | tris | merged verts | bones | GLB | embedded PNG | atlas kept |
|---|---|---|---|---|---|---|
| spearman_t2 | 688 | 599 | 41 | 110 kB | 40 376 B | 1.16 % |
| swordsman_t3 | 808 | 930 | 41 | 151 kB | 62 289 B | 5.87 % |
| sword_shield_t3 | 966 | 1328 | 41 | 176 kB | 63 594 B | 5.87 % |
| archer_t2 | 824 | 867 | 41 | 151 kB | 62 610 B | 5.83 % |
| knight_t4 (cav) | 1582 | 1451 | 69 | 264 kB | 64 960 B | 5.86 % |

26 checks per GLB, 130/130 PASS. Rest-bind <= 0.0005 mm; normals <= 0.036 deg; feet |z| <= 0.111 mm;
COLOR_0 round-trip <= 7.7e-06; sources byte-unchanged; no `animations` block; 1 mesh, 1 primitive,
1 material, 1 image each.

VAT: `human` 123x1463 RGBAHalf 1.44 MB, 41 clips @ 15 fps — **gate PASS, worst 1.238 mm**.
`human_cavalry` 207x203 RGBAHalf 336 kB, 6 clips — **gate FAIL, worst 2.623 mm** (see below).
Clip set is the union of every `anim` block in every config on that blend, not every action in the
file: baking all 51 cost 1745 rows for 10 clips no config names.

### Two open items handed back, not filed

1. **The 2-bone COLOR_0 limit costs 11-45 mm on the human infantry and 5-71 mm on the cavalry.**
   The handoff assumes "PSX rigs are near-rigid"; measured, 49 of 599 body verts drop >0.05 of their
   weight, worst 0.411. A third bone would take the human worst to 17.5 mm and the cavalry's to
   41.3 mm. This is the decree's own 2-bone decision being priced, not a bake error — reported
   separately in `VAT_REPORT.json` (`skin2_mm` / `skin3_mm`) so nobody blames the baker.
2. **The cavalry VAT misses the 2 mm gate at 2.623 mm on `Death` only** (all five other clips
   <= 1.03 mm). What it is NOT, each ruled out by measurement, so nobody re-walks this:
   **quantisation** (re-baking at float32 moved it 0.026 mm, so RGBAHalf stays); **dual-quaternion
   skinning** (fixed — it was worth 35.8 mm at Charge); **un-normalised weights** (normalising the
   copy changed the evaluated deform by exactly nothing once the mesh was `update_tag`-ed, so
   Blender was already normalising — and note that writing `VertexGroupElement.weight` through RNA
   does NOT tag the mesh, which reads exactly like "my change had no effect"); **a stale pose read**
   (switching to `evaluated_get(depsgraph).pose.bones[]` moved it 0.000 mm); bone envelopes,
   non-deform bones, shape keys and modifier mask groups (all absent). What correlates perfectly:
   the horse's `FrontLowLeg.L/R` and `BackLowLeg.L/R` carry **IK constraints**, and every worst
   vertex in every sample sits on one of them. Either accept 2.6 mm — 0.11 % of a 2.35 m animal,
   and 27x smaller than the 2-bone error already accepted on the same clip — or have the mount
   library bake the IK out of the horse's clips into plain FK channels.

### The stale-config guard (engine window's ask, same day)

`bake_bone_vat.py` picks a race's clip set from the union of every `anim` block in every config on
that race's blend. That is right for the human configs and WRONG for the other races today: the nine
lizard configs still name `CLIP_tail_sway` (superseded — the derived `LZ_*` clips bake the tail in,
so playing both doubles the wiggle) and the undead/horde configs predate the `UD_*` / `OR_*` / `GB_*`
sets. Several race blends also carry a copy of the `HE_*` library, so a stale config would bake a
HUMAN clip into a race VAT **silently** — a complete-looking bake of the wrong animation.

Both guards chosen, not one: (1) a config naming a clip absent from the blend already asserts; (2) a
config naming a clip that does not carry the race's own `clip_prefix` now asserts too, overridable
only with `--allow-foreign-clips`. And `RACES` is an explicit allow-list — a race that is not
declared there cannot be baked at all, so only `human` and `human_cavalry` are bakeable this wave.

### VAT row order, stated rather than assumed

Frame 0 of a clip is the FIRST row of the `.bin`: `texelFetch y = clips[name].row + frame_in_clip`,
counting UP from `y = 0`. Byte 0 of the file is texel (0, 0). **The baker applies no vertical flip
anywhere** — if the loader needs one, it is the loader's to apply. `<race>_vat_probe.json` beside
each bin carries 9 decoded matrices (first/middle/last row of clip 0 x bone 0 / middle / last) with
their byte offsets, so a loader can be asserted bit-equal before anything is debugged visually.

### One more thing the renderer window should look at

Decoded straight out of `human_vat.bin`: **31 of 41 human clips yaw the pelvis 34-91 deg away from
the rest facing at their first frame** (`HE_bow_aim__archer` -91.2, `HE_pole_idle` -53.8,
`HE_pole_walk` -39.8). The archer's 91 deg is correct archery form; the rest mean a regiment's men
do not face where the regiment points, and the amount differs per clip, so a clip switch snaps the
facing. Pre-existing clip-library content, not introduced here. Sanity check on the same sweep:
worst `|det(R)| - 1` = 0.00072, which is half-float and nothing else.

## 2026-08-25 · THE HORDE CARRIAGE REBAKE + orc and goblin personality layers

**Shipped.** Caleb's hand-placed orc carriage is now the horde base posture,
carried by nine derived clips across `horde/horde_units.blend`,
`horde/goblin_units.blend` and the 28 `HL_*` ladder figures in
`production/human_review_scene.blend`. **101 build gates, 0 FAIL; 50 clean-room
gates read back from DISK, 0 FAIL.** His pose reproduces at **0.000000 deg**
per bone against a 0.5 deg threshold, and every swing arc is preserved to
**0.0006 mm**. `human_empire_units.blend` was never opened for writing and every
source action is sha256-identical before and after.

New tools, all re-runnable, all dry-run by default:
`extract_horde_carriage.py` · `horde_carriage.py` (the library) ·
`build_horde_carriage.py` · `verify_horde_carriage.py` ·
`stage_horde_carriage_live.py` · `render_horde_carriage_check.py`.
Data: `production/horde_carriage_delta.json` (the datum),
`horde_carriage_rebake_report.json`, `horde_carriage_verify.json`,
`horde_carriage_stage.json`. Sheets: `horde_carriage_check.png`,
`horde_personality_check.png`.

### HIS SNAPSHOT IS 41 BONES AND ONLY SIX OF THEM ARE HIS

`orc_carriage_master.json` records `"frame": 19` and nothing about WHAT it is
frame 19 of. Treated as an edit list it is a full pose, and copying all 41 bones
onto a swing imports his legs and destroys the swing. So the source was
**searched for, not guessed**: every action in the human library, both horde
blends and the review scene, at every frame of each — 3299 candidate poses —
scored by mean per-bone angle. Winner **`HE_sword_idle_orc` frame 19**, mean
10.31 deg; it is also the argmin frame within its own clip, and the nearest
genuinely different clip (`HE_sword_prime`) is 6.2 deg worse. Subtracting it
leaves exactly:

| bone | his edit |
|---|---|
| `Spine` | 19.514 deg |
| `Spine2` | 36.237 deg |
| `LeftArm` | 106.640 deg |
| `LeftForeArm` | 88.708 deg |
| `LeftHand` | 44.885 deg |
| `LeftHandIndex1` | 126.927 deg |
| `Hips` **location** | 0.099545 rig-units (0.1045 m at orc scale) |

Every other bone measures **0.000 deg**. "Back hunched over" is the two spine
bones plus the pelvis shift; "arm" is the **SHIELD** arm — both races carry the
shield LEFT (`or_bruiser_shield`, `gb_spearman_shield` on `mixamorig:LeftHand`)
and the weapon RIGHT, so his edit never touches the swing arm at all.

### THE COMPOSITION IS A REST-FRAME PRE-MULTIPLY, AND THAT IS NOT A STYLE CHOICE

`new[b](f) = D[b] @ src[b](f)` with `D[b] = C[b] @ P(f19)[b]^-1`. Three
properties the alternative (post-multiply, a rotation in the bone's already-posed
frame) loses:

1. `new(19) == C` bit-exactly on the source clip;
2. **for the 34 bones he never touched `D[b]` IS identity**, so the source
   passes through unchanged — the carriage cannot leak into the legs even in
   principle. It is not a filtered bone list a later edit can widen;
3. a constant pre-multiply is a RIGID rotation of that bone's whole arc in its
   parent's frame — the swing keeps its shape and its sweep and is only
   re-aimed. A post-multiply rotates about an axis that travels with the swing
   and distorts it, which is the thing his ruling forbids.

### THE ARC GATE HAD A FALSE INVARIANT AND FIRED ON ITSELF

First version compared the weapon hand's path length **in the pelvis frame** and
demanded 2 %. It read -5.03 % and -5.97 % and failed clips whose per-bone algebra
was exact to 0.000000 deg. The invariant is FALSE: `Spine` and `Spine2` are two
fixed rotations at two DIFFERENT joints and they do not compose into a rigid
motion of the hand about the hips.

The true invariant: **every carriage delta sits at or above `Spine2`, or on the
other arm, so the weapon hand's position in `Spine2`'s OWN MOVING FRAME is
preserved exactly.** Re-pointed there it reads **0.0005-0.0006 mm** on all nine
clips. The pelvis-frame number is kept as a labelled diagnostic of how far the
hunch RE-AIMS the swing (orc idle -5.97 %, orc attack -5.03 %, goblin scurry
+19.2 %) — that re-aim is what he asked for, not a defect.

Same class of error twice more, both fixed by moving the instrument into the
body's own frame or referencing it to his own approved geometry:

* **"elbow above hand" measured in world Z convicted an UNTOUCHED arm.** The
  right arm's geometry is bit-identical and the count still went 47 -> 52 of 81
  frames, because the whole torso is now pitched 36 deg. Measured along
  `Spine2`'s up axis it reads **26 of 81 vs 26 of 81** — exact parity — and it
  now proves the swing arm is untouched instead of measuring the lean.
* **The absolute elbow law convicts HIS OWN LOCKED CARRIAGE.** "Never crosses
  the midline" fired on 158 of 181 frames of the untouched source idle and on
  his own pose, whose entire point is a shield arm pulled in across a hunched
  chest. His placement is master data; a gate that fails it is the broken thing.
  Re-pointed to torso-axis clearance, differential, tolerance
  `max(5 mm x rig scale, 10 % of source)` — the 10 % term because a 36 deg hunch
  closes the arm-to-torso gap BY CONSTRUCTION.

### AN INSIDE/OUTSIDE TEST ON A PSX BODY IS A RULER WITH NO ZERO

The prop-clipping gate first used `closest_point_on_mesh` + normal dot ("how deep
inside the body is this vertex"). It reported **0.35 m of penetration on the
untouched source clip** — these bodies are open shells and a signed distance on
an open shell is meaningless. Replaced with `BVHTree.overlap`, a true
triangle-vs-triangle test. That still read 95-127 pairs on untouched clips
because **a weapon in a fist intersects the fist** and a shield strapped to a
forearm intersects the forearm; body triangles within `0.16 m x rig scale` of
the elbow-to-hand segment are now dropped, leaving the only question worth
asking — does the prop go through the TORSO.

### THE SHIELD ARM IS HELD, NOT OFFSET, AND THE CLIP DECIDES

Composed as a per-frame OFFSET, his 107 deg rides on top of whatever the source
clip's left arm is doing, and the shield goes further into the chest than he ever
approved. Held ABSOLUTE it sits where his hands put it. Measured, max shield-vs-
torso triangle pairs:

| clip | source | offset | hold |
|---|---|---|---|
| orc idle | 55 | 67 | **49** |
| orc walk | 56 | 75 | **54** |
| orc attack | 90 | 75 | **79** |
| goblin idle | 30 | — | **6** |
| goblin scurry | 4 | 76 | 75 |

**Hold never makes any clip worse than its own source; offset fails two.** It
also reads his words more literally — "take those poses i made" is a POSE for the
arm he posed, while "have the sword swing stay the same" is the RIGHT arm, which
neither mode touches. Named cost: the left arm no longer swings in the walk.

The goblin's crouched scurry defeats **both** forms (75 / 76 against a source of
4) — it folds the body down onto a shield held at standing height. Torso-only
still measured 42. So the chooser has four rungs, `hold -> offset -> torso-only
-> none`, takes the first that is no worse than the source, and **records which
per clip**. `GB_spear_scurry` came out `none`: a straight copy, because the
crouch already carries a hunch and adding his drives the shield through the
chest. That is a measured exception, in the report, not a silent one.

### CROSS-RACE TRANSFER IS A CONJUGATION, AND THE DIVERGENCE IS REAL

Measured orc-vs-goblin rest: `Head` 5.00 deg, `LeftUpLeg`/`RightUpLeg`/`Spine2`
3.00 deg, thumbs ~2.8 deg, hand bone LENGTHS up to **x1.1717**. A pose-bone
quaternion lives in that bone's own rest frame, so copying it literally applies a
rotation about a different world axis. `D_gob = K @ D_orc @ K^-1` with
`K = M_gob^-1 @ M_orc` (rotation parts of `bone.matrix_local`); the hips vector
gets `K @ v`. Measured axis movement on the six bones: **0.079 to 5.79 deg**,
magnitudes unchanged to 4 dp. The hips translation stays in RIG-LOCAL units on
purpose, so it scales with the object — 0.1045 m on the orc, 0.0697 m on the
goblin. A 10 cm shift on a 2.5 m orc is not a 10 cm shift on a 1.2 m goblin.

### THE PLANT FRAME NEEDS A PELVIS TERM AND IT CAME FROM THE WRONG CLIP

"Plant themselves" was first implemented by freezing the pelvis and both leg
chains on the most-planted frame of the ATTACK clip, scored "feet lowest, stance
widest". That picked frame 43 of a mocap swipe — a deep lunge with the pelvis
dropped and the choppa already overhead — and the war cry built on it **read as a
swan dive** (the render caught it; no number would have). Two fixes: the plant
comes from the STANDING idle, and the score rewards a HIGH pelvis
(`3*max_foot_z - hips_z - 0.25*stance_width`). Then, among the frames that
qualify as planted (best sixth by stance), the one with the **highest weapon
hand** is taken, so the war cry is a deliberate raised-weapon bellow rather than
whatever the sort returned first. Landed on f87 of `OR_sword_idle`, weapon hand
at z=1.593 m. Planted-foot drift is then **0.000000 mm/frame by construction**,
not by tuning.

### SOLVE AN AXIS SIGN AGAINST THE BASE POSE, NOT ITS ABSOLUTE

`author_anims.py` measured the HUMAN rig's spine as leaning forward on local +X,
but the orc and goblin rests diverge from the human by up to 21 deg, so the
war-cry direction is solved at build time. First version compared the absolute
dot of the skull axis against the body's back vector and read **+0.53 for one
sign and +0.95 for the other — both positive**, because the hunched base already
leans; picking the larger was a coin toss dressed as a measurement. Comparing the
CHANGE from the un-rotated base gives -0.249 / +0.152 and a real answer (-1).

### THE HOP: WORLD UP IS NOT THE BONE'S UP, AND SIN(PI*x) IS ZERO AT THE BEAT

Two bugs the apex gate caught, both silent:

* `rest["Hips"].inverted() @ Vector((0,0,1))` skips the OBJECT rotation. These
  rigs carry a 90 deg X object rotation, so the hop went sideways and the apex
  read **35 mm of a commanded 75**. World up -> armature space -> bone space.
* the profile `sin(pi*(1 - d/HALF))` is **zero at d == 0** — the hop peaked
  either side of the strike. `sin(pi/2 * (1 - d/HALF))**0.85` peaks at the beat.

Beat found by local maxima of the weapon hand's reach from the pelvis: one beat
at f16 of 99. Half-window 5 frames (a 75 mm hop is 0.124 s of rise at 1 g = 3
frames at 24 fps; 5 is the smallest that still reads at RTS speed). Measured
apex **0.1096 m** on the LOWEST foot against the source clip's own ground datum,
against a 0.040 m floor; 9 of 99 frames airborne, the other 90 carry no lift.

### NUMBERS

* clips: `OR_sword_idle/walk/attack` + `OR_sword_attack_warcry` (18-frame intro
  + 81 = 99); `GB_spear_idle/walk/scurry/attack` + `GB_spear_attack_hop`.
* naming follows the 2026-08-25 cross-agent ruling — the `HE_` token is REPLACED
  by the race token (`UD_*` shipped on this scheme; the VAT manifest keys on it).
  **The carriage is the BASE, not a variant**, so the plain names carry it and
  there is no `_carriage` suffix. The two older scene actions
  `HE_sword_idle_orc` / `HE_shoulder_idle_goblin` are left alone, pattern not
  extended.
* file growth: `horde_units.blend` 1.53 -> 2.29 MB, `goblin_units.blend`
  2.42 -> 3.63 MB. The derived clips are DENSE (one key per frame) because every
  source clip already is (median keys == frame count), which makes the rebake
  exact. Orc derived keyframes 106,764 against the sources' 107,670 — the
  derived set keys rotation+location on all 41 bones and skips scale.
* review scene: 28 `HL_*` rigs re-pointed to `OR_sword_idle` / `GB_spear_idle`,
  **0 AABB overlaps** sampled at 4 frames across the clip against all other
  meshes, material lists unchanged on all 702 meshes, `libraries.load` dragged
  nothing, saved compressed at 21.14 MB. Max figure depth is now **1.217 m**
  (the ledger's 2.10 m armed-orc depth is why the rows sit at y=19.0 / 21.3);
  the carriage SHRANK the footprint, so the row pitch has margin it did not have.

### DELIBERATELY NOT TOUCHED

`PSXRig_orc` at y=16 carries his hand-placed carriage as a POSE with no action —
it is the master artefact and the only BEFORE left in the file. `PSXRig_goblin`
beside it still plays `HE_shoulder_idle_goblin`. Standing those two next to the
ladder wearing the derived clips is the comparison, so neither was re-pointed.

### OPEN, FOR HIS EYE — measured, not fixed

1. **The hunch is severe at 44 px.** His carriage is faithful to 0.000000 deg,
   but applied as a constant to every frame the orc reads as a hunched mass with
   the helm crown facing camera and no face. `horde_carriage_check.png` puts his
   own LOCKED pose next to the rebased idle at the same angle. If it is too much,
   the dial is a scalar on `D` in `horde_carriage_delta.json` — say 0.7 of the
   spine terms — and everything re-gates unchanged.
2. **The shield already clipped the torso before this work.** Source clips
   measure 55 / 56 / 90 / 30 / 78 / 79 overlapping triangle pairs; his own pose
   is the cleanest thing measured at **37** (orc) and **5** (goblin). The rebase
   improves 8 of 9 clips and worsens none, but nothing here CURES it — the fix
   is a re-authored shield-arm channel or a smaller shield, and that is a
   modelling call.
3. **`GB_spear_scurry` carries no carriage at all** (see above). If he wants the
   hunch on the scurry too, the shield needs to move, not the composition.
4. **The orc walk's left arm no longer swings** — the price of holding the shield
   where he placed it.
5. **YELL AUDIO IS GAME-SIDE.** `OR_sword_attack_warcry` frames 1-18 are the
   intro beat; the shout is a sound cue for the roster/audio window to fire on
   frame 1 of that clip. Flagged in `horde_carriage_rebake_report.json`
   (`summary.yell_audio`), no audio asset was authored here.
6. **The horde's shipping clips and the review scene's clips disagreed before
   this pass** and now agree: the GLB export ships whatever is in the unit blend
   (`CLIP_*`, now plus `OR_*`/`GB_*`), while the ladder had been staged on
   `HE_sword_idle_orc`, a human-derived retarget that never ships. The ladder now
   wears the shipping clips.

## 2026-08-25 — the LOCKED riding pose is wired into `build_cavalry2.py`, and proved from disk

`mounted_riding_pose.json:TODO_WIRE_INTO_THE_BUILD` and the 8/24 note above both said the wiring
had never landed. **Half of that was already stale**: `build_cavalry2.py` (mtime 8/23 18:35) already
read the master, wrote his three propagated bones bone-local, and solved the seat off the SEAT
marker — the `+0.116 m` saddle-vertex fudge was already demoted to a diagnostic print. What had
never happened was a RUN. Measured first thing today: the tool **crashed before saving**, so no
cavalry blend had ever been produced with the wiring in it, and nobody could tell the difference
between "not wired" and "wired but never executed".

**What actually stopped it** (`build_cavalry2.py:428`): the donor sweep buckets every `grip` block in
every config by weapon-name suffix and reads `g["loc"]`. Since the wiring was written, two config
shapes appeared — `69_undead_gibbet_risen_b.json` publishes a grip of `{"bone", "law", "source"}`
that INHERITS its placement and has no `loc` (**`KeyError: 'loc'`**, build dead), and the undead and
lizard configs now publish `*_sword` grips of their own, so the "most raised sword" vote was one
config away from handing a human knight an undead skeleton's basis. The donor pool is now restricted
to `he_*` grips carrying both `loc` and `quat` — which is exactly the pool that existed when the
eight shipped blends were built, so it restores that outcome rather than changing it.

**Gates added, all inside the tool** — the failure mode being closed is a build that silently ships
the superseded seat or a T-posed rider:

| gate | was | now | measured on a temp build |
|---|---|---|---|
| master missing / not `LOCKED` | `assert` | `raise SystemExit` (an assert is compiled out under `-O`) | n/a |
| rein elbow vs his 125.2854 deg | at write time only | at write **and** immediately before save | **125.2853 deg**, delta 0.0001 |
| propagated-bone quaternion drift | not checked | < 0.05 deg per bone, in the state that is SAVED | **0.00000 deg** |
| `rotation_mode` on those bones | not checked | must be QUATERNION (euler ignores the channels outright) | pass |
| BUTT-to-SEAT drift, parent step | < 1 mm | **< 0.01 mm** | **0.0000 mm** |
| BUTT-to-SEAT drift, per gait frame | < 5 mm | **< 0.01 mm** | 0.0000 / 0.0000 / **0.0002 mm** (Idle/Walk/Run) |
| BUTT-to-SEAT drift at save | not checked | < 0.01 mm | **0.00002 mm** |

The old 1 mm / 5 mm ceilings would have passed a rider a visible centimetre out of his saddle. The
new ones are 50x headroom on what the arithmetic actually delivers, because the seat is a pure
translation on a rigid parent chain and is exact by construction.

**Proved by temp build, then read back in a clean room** (`blender -b --factory-startup`, fresh
scene, opening the file off disk and measuring without touching the builder's code):

| temp build | arm bones at IDENTITY | left elbow | bone drift | BUTT drift, all gaits | anatomy |
|---|---|---|---|---|---|
| knight + arming_sword, rest | **none** | 125.2853 | 0.000000 deg | max **0.00021 mm** / 44 frames | 0 bad |
| knight + lance, rest | RightArm, RightForeArm | 125.2853 | 0.000000 deg | max 0.00021 mm | 0 bad |
| archer, native (EXEMPT) | all four | — (exempt) | — | max 0.00021 mm | 0 bad |

All three temp blends were deleted. **The eight shipped human cavalry blends were NOT rebuilt and
are byte-untouched** (still 8/20 and 8/22 mtimes): writing his pose back into those sources is an
offer standing since 8/23 and it is **his word to give**, and `export_lib.apply_riding_pose` already
puts the pose on the export COPY, so nothing ships T-posed meanwhile.

The archer exemption is now POSITIVE rather than silent: the build prints `[gate] archer EXEMPT`
with the law quoted and the weapon named, so an archer that had quietly lost his bow could not slip
through as "exempt". The test remains what he is CARRYING, not what he is called.

### Three defects found while proving it, none of them the riding pose, none fixed here

1. **`STATE=charge` cannot build a lance today.** `the couched lance barely reaches past him` —
   measured **−0.94 m** of point ahead of the fist on a 3.22 m lance, i.e. the whole weapon sits
   behind the hand. The couch slides the pole by `0.20 * length − (hand − butt distance)`; that goes
   strongly negative once the fist sits far up the haft, and `he_knight_lance`'s grip block has been
   rewritten since the 8/22 build. There is one lance donor in the whole config set, so this is not
   the new donor filter. `rest` with the same lance passes and saves.
2. **`STATE=attack` cannot build at all**: `append(UNITS, ...)` takes objects and no actions, so the
   attack clip is never in the file and `no attack clip to pose against` fires first. Noted in the
   code with the second half of the trap — a full-body clip keys `Hips`, so the bake slides the BUTT
   off a seat that was solved *before* it. The 0.01 mm gates will now fail such a build, correctly.
   **Do not loosen them to make `attack` pass**; re-seat after the bake, as the rein arm already is.
3. **A pole-carrying rider's RIGHT arm is still a T-pose, and always was.** Read off disk: the foot
   source `PSXRig_knight` in `human_empire_units.blend` carries an IDENTITY `matrix_basis` on Spine,
   both arms and both forearms, and so does the shipped `human_cavalry_knight_lance.blend`. The
   master is explicit that the right arm chain is `NOT_propagated` (per-weapon), the weapon-arm raise
   only fires for one-handers, and the couch only fires in `charge` — so in `rest` nothing poses it.
   This wiring fixes the spine and the rein arm; the lance arm is a content gap awaiting his
   placement, not a bug in the pose.

## 2026-08-25 · THE FOUR HUMAN SIEGE ENGINES — decimation to the hero-prop ceiling, and four instruments that lied

Decree `war_room/siege_weapons_decree_2026-08-25.md` (HUMAN item) · contract
`GLB_EXPORT_HANDOFF_2026-08-24.md` §6a. Headless, Blender 5.0.1, factory startup.
Tools: `tools/blender/siege/{siege_spec,build_human_siege,verify_human_siege}.py`.
Both re-runnable from an empty scene; the second reads only what the first wrote to disk.

### THE FOUR NUMBERS (measured before anything was touched)

| engine_id | .tres | source GLB | tris before | tris after | ceiling |
|---|---|---|---|---|---|
| `mortar` | mortar_regiment.tres | medieval_mortar.glb | **1,256** | **580** | 1,000 |
| `grtcanon` | grtcanon_regiment.tres | great_cannon.glb | **1,754** | **918** | 1,000 |
| `vollywag` | vollywag_regiment.tres | volley_gun_wagon.glb | **2,432** | **896** | 1,000 |
| `war_wagon` | war_wagon_regiment.tres | war_wagon.glb | **3,136** | **958** | 1,000 |

**The decree's "three of four exceed the ceiling" is wrong: ALL FOUR do.** That
line inherited a table from `analysis/siege_weapons_feasibility.md` in which the
under-ceiling entry (great_catapult, 372) is the HORDE's stonehurler, not one of
the human four. Nothing was left untouched.

### WIRING DEFECT, MEASURED — `vollywag` renders the wrong prop today

`vollywag_regiment.tres` (Ribault Wagon) points at `artillery_great_cannon.tscn`
at `artillery_model_scale 0.5` — so the Ribault Wagon and the Crown Field Gun are
**the same cannon at two sizes**, and `volley_gun_wagon.glb` is wired to nothing.
The feasibility analysis asserted it pointed at the volley wagon; it does not.
`vollywag.glb` here is built from `volley_gun_wagon.glb` (the regiment's name, and
the decree, both describe a volley gun). `battle_system/` was read-only for this
job — the one-line .tres fix is engine-side and is recorded in
`SIEGE_EXPORT_REPORT.json.wiring_defects`.

### WHY THESE PROPS ARE CHEAP TO CUT — the cost was radial resolution, not detail

Parametric "Model Zoo" geometry: 23-105 separate primitives per prop, every vertex
SPLIT (a 152-tri ring carries 436 verts, 2.9 verts/tri). Collapse decimation cannot
touch un-welded geometry at all, so every part is welded at 1e-4 first — that alone
changes **zero** triangles and removes 2,326-2,808 verts per prop. The tris then
sat in 36-48-segment rings on parts 2-19 px across at the RTS read.

**The reduction rule, and it is arithmetic, not taste:** the project's squint
register is 44 px for a 1.7 m man = **25.88 px/m**. A circle of screen radius
`r_px` drawn with `n` segments sags `r_px x (1 - cos(pi/n))`. Every target in
`siege_spec.py` keeps that sag **under ~0.4 px**. A 0.74 m wagon rim is 9.6 px
radius, so 12 segments (0.33 px sag) is already past the resolution of the read —
it went 192 → 48 tris. Culls are parts under ~3 px that are not on the silhouette
boundary (0.02 m proud strapping, floor planks lying on the wagon bed, chassis
beams UNDER the bed, chain hooks, shield bosses), each with its reason recorded.

### FOUR INSTRUMENTS LIED. ALL FOUR ARE THE LESSON.

1. **A relative bbox tolerance is the wrong gate for a thin part.** The first run
   REFUSED to decimate every torus, reporting a 17% bbox slip. That 17% was the
   0.0346 m tube profile of a decorative band flattening by 0.006 m — **0.15 px**,
   nothing. The same 17% on a 0.74 m rim would have been 3.3 px, everything. The
   gate is now absolute: `max(0.4 px, 3% of the dimension)`, and it reports the
   axis, the metres AND the pixels. With that one change every part reduced and
   the worst slip on any part in any prop is **0.56 px**.
2. **`rotation_euler` is a NO-OP on a glTF-imported object.** The importer leaves
   every object in `rotation_mode='QUATERNION'`. The assignment succeeds,
   `transform_apply` returns `{'FINISHED'}`, and the prop never turns. Nothing
   errors. The only tell is a bounding box that did not move.
3. **…and that quaternion IS the importer's Y-up→Z-up conversion.** Switching
   `rotation_mode` to `'XYZ'` and then overwriting `rotation_euler` destroys the
   conversion and lays the prop on its side (base z went to −0.331). The safe
   order is **bake whatever the importer put on the object first, then turn a
   clean identity object.** `build_human_siege.py` now asserts the bbox actually
   moved and dies if it did not.
4. **A silhouette diff must compare in ONE frame.** Lifting the source and the
   decimated copy each to base-z=0 independently pushed them 0.078 m (2 px) apart
   — the source sinks 0.060 m below its own origin, the decimated copy rises
   0.018 m — and reported a **20% silhouette delta for two shapes that differ by
   1%**. The gate now un-lifts the shipped prop back into the source's vertical
   frame; the contract z-lift is reported separately as the deliberate move it is.
   The mask AREAS matching (1486 vs 1487 px) while the XOR screamed was the tell.

### THE GATE, AND WHAT IT MEASURED

`production/human_siege_check.png` — four engines x four yaws (front / three-quarter /
side / rear) at the RTS tilt (−45°, orthographic), before | after, 4x panel over the
44 px register strip. Silhouette delta = XOR(before, after) / area(before), tol 2%:

| engine | worst delta @44 px | worst @4x | worst part slip |
|---|---|---|---|
| mortar | 0.77% | 0.87% | 0.28 px |
| grtcanon | 1.03% | 1.10% | 0.32 px |
| vollywag | 1.06% | 1.11% | 0.49 px |
| war_wagon | 0.97% | 2.30% (side) | 0.56 px |

The war wagon's 2.30% at 4x is the wheel rims at 12 segments, visible only well
inside the RTS read; at the register it is 0.97%. Every GLB re-imported from disk
in a fresh scene: 1 mesh object, 0 armatures, 0 actions, 0 skins, 0 COLOR_0,
0 images, 0 n-gons, 0 loose verts, base z = 0.0, material names and per-face
assignment bit-identical to the source.

### WHAT §6a PROVED WRONG IN PRACTICE — three clauses for the roster window

1. **"sheet-painted" cannot be met by these sources.** All four props carry a
   `UVMap` in which EVERY part is unwrapped over the whole 0-1 square: measured
   whole-prop UV overlap **0.988-1.000 BEFORE any edit**. They are unpaintable
   until someone re-unwraps and packs them. Decimation left the overlap unchanged
   or slightly lower (0.988 → 0.972 on the mortar), so the "no overlap introduced"
   gate passes — but it passes over a layout that was already degenerate. The
   ≤1 MB texture clause passes **trivially and vacuously**: embedded texture bytes
   are **0** on all four, because these props have no images at all, only flat
   Principled base colours. The decree's "paint into existing sheet headroom" is
   therefore a separate, unstarted job, not part of a decimation pass.
2. **"forward −Y" contradicts the live engine.** `artillery_formation.gd:127-129`
   adds `PI` to every piece, so the legacy props effectively face **+Y**. These
   exports are turned to face −Y per the contract (mortar/grtcanon/war_wagon yaw
   180°, vollywag 90° — its 7 barrels ran −X while the war wagon's guns ran +Y;
   the source pack is not self-consistent). **A consumer of `engine_glb` must NOT
   re-apply the legacy +PI.** The war wagon's forward is taken as where its six
   broadside gun ports point, not where its draught tongue points.
3. **§6a caps triangles but says nothing about draw calls.** Each source is 23-105
   separate primitive objects — one war wagon was **105 mesh nodes**. Each export
   is ONE mesh object with 2-3 material slots (2-3 glTF primitives, 1 node). Worth
   writing into the contract before the other races' engines are built.

Also measured and NOT fixed (materials were a gate): `war_wagon` and
`volley_gun_wagon` both use `Wood` and `Metal` at base colour **0.8/0.8/0.8** —
untinted grey, both materials identical. Those two props render as grey plastic
in game today. The mortar and cannon carry real bronze/dark-wood/iron values.

### OUTPUTS

* `assets/models/units/export/siege/human/{mortar,grtcanon,vollywag,war_wagon}.glb`
  (51-84 KB each) + `SIEGE_EXPORT_REPORT.json` (per-engine tris before/after,
  texture bytes, silhouette deltas, per-part decimation table with slip in pixels,
  gates, and a `manifest_patch` block shaped to merge mechanically).
  **`export/manifest.json` was NOT written** — the export-tooling window owns it.
* Working blends, shipping state, one per engine:
  `assets/models/siege/human/{mortar,grtcanon,vollywag,war_wagon}.blend`
  (`save_version = 0`, no `.blend1`).
* Sources hash-asserted unchanged; every export ran off a temp copy and the kept
  object's mesh fingerprint (verts + face indices + material index + UVs) was
  re-checked bit-for-bit after each run.

# 2026-08-25 · The other three palm blocks, and a gate that would have failed his own hand

Follow-up to the mounted-sabre entry above. **No blend was written by this job** —
every source was opened read-only and every mtime is unchanged. Tools:
`tools/blender/units/remeasure_cavalry_palms.py` (new),
`gate_palm_grips.py` + `rematch_race_grips.py` (re-baselined),
`cavalry_lib.py:palm_bone_for` (new), `render_race_cavalry_check.py` (tag filter,
shipping-state render, seated-pose gate).

## The stale palm blocks: both defects reproduced bit-for-bit before anything moved

| | published (broken) | re-measured (fixed) |
|---|---|---|
| `ud_skeleton_sword` palm→surf | 1395.999 mm | **7.604 mm** |
| `lz_spearman_spear` palm→surf | 1351.514 mm | **7.095 mm** |
| `lz_spearman_pavise` palm→surf | 166.967 mm | **76.959 mm** |
| bone_mid→centroid (all three) | 1600.163 / 90.400 mm | **23.927 / 22.039 mm** |

Every broken figure reprinted **BIT-EXACT** with the defect re-armed, so the
diagnosis is a measurement and not a story. Defect 1 is the missing
`view_layer.update()` already documented above. **Defect 2 is new: `palm_at_rest`
passed the weapon's PARENT BONE to `palm_frame()`, and `lz_spearman_pavise` is
bone-parented to `mixamorig:LeftForeArm`** — a forearm vertex cloud is not a
palm. That is the whole 166.97 vs 76.96 mm gap: two numbers off two different
bones, nothing moved. Fixed at `cavalry_lib.py:palm_bone_for` (parent bone if it
is a hand, else that side's hand) and used by both `palm_at_rest` and the new
tool. Also explains why the pavise block escaped defect 1: `surface_mm` evaluates
the depsgraph, so the FIRST weapon measured is the only one read in the wrong
space.

**No grip is off his master. All three read `max |delta| = 0.0`** against the
placement recorded in `palm_rematch_{undead_army,lizardmen}_units.json`, and the
re-measured stand-offs land on the numbers those records published themselves
(7.6045 / 7.0949 / 76.9586 mm). The pavise's shield landmarks vs his human
master: hold point in-plane **0.0000 mm**, back face **+0.0001 mm**. Nothing was
re-solved.

## THE GATE WAS BASELINED ON A PLACEMENT HIS OWN HAND HAD REPLACED

`palm_gate_tegnar_units.json` (8/24 21:11) recorded `stand-off 12.36 mm vs his
12.36 — PASS` for the machine transfer (his human 7.604 mm × 1.6256). He
re-placed the sabre at 21:17; that master delivers **103.906 mm**. Run today
against the derived target the gate would have reported a 91.5 mm FAIL on a grip
that is bit-exact on his own file.

Re-baselined: `rematch_race_grips.RACE` now carries `master_json`, and
`locked_master()` / `master_delta()` / `master_standoff_mm()` **read his file
every run** — and read the **TRANSFORM**, not the file's own
`palm_to_surface_mm`. Where a locked hand-placed master exists the gate's
standard IS that file: the check is a byte diff, and the derived number is
printed beside it as context. New tegnar row: `max |d| 5.96e-08`, stand-off
103.91 vs the 103.91 his own matrix delivers, **PASS**. `lizardmen_units.blend`
re-run clean-room: **bit-unchanged, 2/2 PASS** — the re-baseline touched only the
locked path.

The same guard went into `rematch_race_grips.run()`: an `-- apply` on
`tegnar_units.blend` would otherwise have measured 91.5 mm of "error" and solved
his 8/24 hand away.

Measured while there: **his hand correction was PURE TRANSLATION.** Rotation 3×3
identical to the machine transfer to `max |d| = 0.0`; the origin moved 67.69 mm,
and that is the whole 12.36 → 103.91 mm stand-off.

**Left alone, needs his call:** `tegnar_war_sabre_grip.json` still carries
`palm_to_surface_mm: 12.361` / `bonemid_to_surface_mm: 10.132` beside his hand's
matrix under `"LOCKED": true`. Those scalars are the superseded machine
placement's; the true figures are 103.906 / 74.717. Not edited — it is master
data — but any tool that believes that field instead of the matrix inherits the
same bug this entry fixed.

## AND A REGRESSION THE RE-RUN CAUGHT: THE RIDERS LOST HIS SEATED POSE

`undead_cavalry_skeleton.blend` (saved 01:29) and both `lizard_cavalry_drake*`
(01:40) now ship **with the rider at IDENTITY**: no action assigned, every
`mounted_riding_pose.json` bone at `[1,0,0,0]` (worst |d| 1.3167 on
`LeftForeArm`), rein elbow **179.0840** against his 125.2854, both knees inside
the animal. Writing his master back in-session restores **125.2853 exactly**, so
the master is intact and the FILES lost it.
`tegnar_cavalry_umen_rider.blend`, untouched since 8/24 22:00, still carries it
at **|d| 0.0** — so this is not the instrument. It arrived with the
personality-layer re-saves that own those two files (both now carry the new
`UD_`/`LZ_` `CAV_BEAT` actions). **Not repaired here** — this job saves no blend
and does not own those builders. Verdicts in `race_cavalry_report.json` and
`race_cavalry_verify.json`: undead FAIL, both lizards FAIL, tegnar PASS.

**AND THE PANELS HID IT.** `render_race_cavalry_check.py` plays the beat and then
writes the riding pose back *before* it renders, so all four angles showed a
correctly seated rider for a file that stores an unseated one. Now it renders
`cav_<tag>_asopened.png` FIRST, from the file's own pose — and that picture is a
skeleton standing straight through the horse. A render that does not show what
the file holds is not evidence. There is also a gate for it now: *"his seated
pose is IN THE FILE: worst bone quat |d| <= 1e-4"*.


---

# 2026-08-25 · THE TWO RECON ZOMBIES JOIN THE UNDEAD ARMY — and three instruments that lied

His order, 8/24: *"add the already made zombie models to the undead army rooster,
but give them some more medieval looking textures... take two of them that we
already made before."*

Tools, all re-runnable from the shipped state and all dry-run capable:
`zombie_dressing.py` (the table + config writer, plain CPython),
`paint_zombie_faces.py` (PIL, the two new sheet cells),
`build_undead_zombies.py`, `verify_undead_zombies.py`,
`render_undead_zombies_check.py`. Numbers:
`production/undead_zombies_report.json`, `undead_zombies_build.json`,
`undead_zombie_cells.json`. Sheet: `production/undead_zombies_check.png`.
Configs **68 `undead_gibbet_risen`** and **69 `undead_gibbet_risen_b`**.

## WHICH TWO IS NOT A GEOMETRY CHOICE, AND THE SURVEY'S OWN HEADLINE IS THE REASON

`zombies.blend`'s six zombies have **bit-identical bodies** — to each other and to
BP's `he_spearman_body`. Re-measured this pass by assembling the eight split
shells and taking a nearest-neighbour distance against the human: **0.000000 m**,
every vertex. The six differ ONLY in which cell of `zombie_face_atlas_v1.png`
their head island samples, plus two flat-fill tiles (512x512 at 40 unique
colours) that carry no painted information. So "which two" is **which two faces**.

Taken: **farmer** (gaunt, hollow-eyed, the highest-contrast pale head) and
**rotted** (green-grey advanced decay, and the only one of the six whose exposed
flesh tile is genuinely necrotic — the other five are living skin, a defect RECON
still has). Rejected on the record: patient / staff / security carry their modern
era **in the face cell** (clinical bald head, white coat, guard collar), so no
re-texture can remove it; `cult` is the first reserve.

**MY OWN FIRST MEASUREMENT SAID 20.8 mm AND WAS WRONG.** I subtracted the parent
armature's LOCATION to get local space, and the parent also carries a 90 deg X
rotation. Subtracting a parent's translation does not undo its rotation, and the
number it produces is plausible, stable and reproducible — all three variants
returned exactly 0.020775. Take the inverse matrix or take nothing.

## `animation_data.action = None` IS NOT THE HALF OF IT — THE RECON RIGS CARRY AN NLA REEL

The 8/18 survey read `action: None` on all six rigs, concluded the 34-channel
hunched stance was raw unkeyed pose values, and warned it would be lost forever
if anything re-evaluated the rig. Both halves are wrong:

```
arm.animation_data.action = None      -> no effect (the pose is NLA output)
pb.matrix_basis = Identity            -> reads 0.000 immediately ...
bpy.context.view_layer.update()       -> ... and 1.532 again straight after
```

Every RECON zed rig has **one NLA track `rifle_reel` with 73 strips and
`use_nla = True`**. The stance is perfectly reproducible (it is strip output at
the current frame) and it cannot be cleared by clearing the action. Only
`animation_data_clear()` sticks. **A cleared pose that has not survived a
`view_layer.update()` is not cleared** — assert it after the update, which is now
what `clear_pose` does. Side benefit: clearing the reel is what makes the 73
hitchhiking actions zero-user so the sweep can remove them (146 swept, 73 x 2).

## THE SAME LESSON BIT AGAIN 40 LINES LATER, IN THE VERIFIER

`verify_undead_zombies.py` ran its clip-bind test before its armour-fit test and
cleared the action afterwards — which left the rig **standing in the last frame of
its walk**. The re-cut rows then reported `ud_gibbet_rag_shroud` 2 verts inside
and the noose 52.1 mm off, against 0 and 14.4 mm at build time. What identified it
was that `run_gates` had run BEFORE the clips and agreed with the build. Two
readings of one quantity that disagree mean the ORDER is the variable. The clip
test now restores identity explicitly and asserts it.

## `image.pixels` ARE ALREADY sRGB — AND A SECOND INSTRUMENT IS WHAT PROVED IT

My first cell-tone reader decoded linear->sRGB on top of pixels that were already
sRGB, read the shipped skull FACE cell at **L 159.6 against PIL's 100.3**, and
fired the "bone stays the brightest read" assertion on two figures that were
perfectly in register. This is the project's own pre-8/18 double-transfer defect,
re-created from scratch. The fix that matters is not the arithmetic — it is
`assert_agrees_with_pil()`: the cells are generated and measured with PIL off the
PNG and re-measured off the PACKED pixels, and the two must agree to **< 1/255**.
They now agree to **0.00/255**. One instrument cannot catch its own bias.

## THE RECON FACE ISLAND IS 55 % LARGER THAN THE ART INSIDE IT

This is the cause of the survey's unexplained *"the sides and back of the skull
are solid black"*. The head island's UV bbox is **82 x 114 px**; the painted face
is **53 x 93**, hard against the top-left. The rest is the atlas grid line plus
dark background. And the RECON projection is misregistered against its own art:
the face is painted in the left 65 % of the cell while the head's FRONT plane
samples the middle 40 %, so a faithful whole-island transfer puts painted face
across one cheek and background across the other — measured on the first build as
the head's seven `x+` polys sampling RGB **[16,32,0] / [13,40,0] / [0,24,0]**.

**A CONTENT BOX IS FOUND BY VARIANCE, NEVER BY BRIGHTNESS.** A brightness rule
finds the bright grid line and stops (that was pass one: 72 x 93, still black on
the right), and vertically it is worse than useless — the eye-and-nose band is
DARKER than the empty rows above the head, so a mean threshold cuts the face off
at the brow. Background has almost no variance; a face line has a lot. The widest
contiguous run of lines at >= 40 % of the cell's strongest stddev gives
**rows 0-92, cols 0-52**, and the two cells return that box **independently** —
which is what says it is the atlas's real geometry and not a fit to one picture.

Fix, both halves: content-box the source, and put the face on the **face plane
only** (6 `y-` polys). The other 24 skull polys project into the flesh cell. **A
render is what caught this and no numeric gate could have** — every count, weight,
tone and fit row was green on the black-headed build.

## WHAT THE RE-DRESS ACTUALLY IS

The modern clothing was never modelled — it is texture on the same fitted body —
so stripping it is a UV rebuild, not a mesh edit, and every Vietnam-era and
hospital texel leaves with it. The garment comes back as GEOMETRY cut from donors
already in this blend, on the undead's own flat `arm_*` materials.

* Bodies sample the sheet's **own shipped rot cells**: `ROT_BROWN` (warm, fresher)
  and `ROT_PALE` (green-grey, older). `ROT_PURPLE` is on that sheet and is NOT
  used — purple is banned from this race outright (research SEC.1.4).
* **`tone_armour_materials.TARGET_L` is UNCHANGED and that is deliberate.**
  SEC.1.3 permits one dark step and one chroma; the race already ships `arm_rag`
  100 and the rust band under it, and a "peasant homespun" at L~88 would have been
  a fourth cloth value indistinguishable from `arm_rag` at 44 px. Both figures
  dress in `arm_rag`, so `arm_bone_grey` 104 stays the non-bone ceiling.
* **Two new sheet cells, free canvas only**: `ZED_FACE_RISEN` [150,154,185,216]
  and `ZED_FACE_ROTTED` [189,154,224,216], 36x63. Overlap against every shipped
  rect is asserted before a pixel is written, and **0 pixels change outside the
  new rects**. Sheet 95,684 -> 96,842 bytes, far under the 1 MB law.
* Tone-match law, measured: face hue (G/R, B/R) **[0.799, 0.573]** against its
  flesh cell's **[0.798, 0.599]**; the green-grey pair **[1.004, 0.734]** against
  **[1.005, 0.805]**. Value is toned to the shipped skull FACE cell's own mean
  (L 100.3) so a head on this sheet has one register.

## THE LIBRARY'S UNDEAD PIECES ARE CUT FOR THE SKELETON, AND THIS BODY IS THE UNSHRUNKEN ONE

`ud_skeleton_body` sits up to **95.3 mm inside** this body (182 of 263 verts
moved), so a grave-wrap that fits the skeleton is buried in this man's hip —
measured worst-in **-83.7 mm** on the belt. Every piece is re-conformed with
`build_lizard_ladder.conform_op`'s instrument (positions move, topology does not,
so the library tri count still convicts drift). Pieces are duplicated from the
**in-blend** copies, never imported from the library GLBs, which is what keeps
`arm_leather` / `arm_cloth` and their images out of an undead file.

**ONE CONFORM PASS CANNOT ALWAYS CONVERGE, AND RE-RUNNING IT IS NOT THE FIX.**
`ud_gibbet_noose` came out with one vertex still inside; six full passes moved
155 vertices and the count stayed at **1**. That is an oscillation, not slow
convergence — the vertex sits in the jaw/neck concavity, where pushing it to the
nearest surface + 8 mm along that polygon's normal puts it inside a different
polygon whose nearest point is where it started. `escape_inside()` grows the
offset for the **stubborn vertices only** (it cleared at 11.2 mm). Growing it in
the bulk pass instead re-moves every vertex already sitting at exactly `off` and
inflates the whole piece by 40 % of the standoff per pass — which is how a fit
gate gets satisfied by making the armour bigger.

## NUMBERS

| | body | pieces | weapon | whole man |
|---|---|---|---|---|
| `undead_gibbet_risen` | 434 | 67 (wrap 17, belt 16, noose 19, shroud 15) | — | **501** |
| `undead_gibbet_risen_b` | 434 | 73 (wrap 17, belt 16, harness 21, noose 19) | 84 | **591** |

Fingerprint 263/262/958/34 and raw X span 1.6111 on both; the per-figure body
vertex hashes are in `undead_zombies_build.json`. They differ from
`he_spearman_body`'s `e1409081` only because a join re-orders indices — the point
sets are identical, which is the whole finding above. Body texels: risen mean
**87.7**, spread 82.0, frac<40 **0.042**; risen_b mean **109.3**, spread 109.8,
frac<40 **0.035** (the human benchmark is 89.1 / 0.162). Every added piece **0
verts inside the body**. Oversized pieces measured against their own donors
rather than argued about: `rag_shroud` 147.0 mm vs the donor's 144.6 on the
barrowward; `grave_wrap` 72.0 vs 68.8 on the skeleton — both are the donor's own
drape, +2 to +3 mm from the re-conform.

Clip bind, from a clean room, off the EVALUATED MESH: `UD_unarmed_walk` 1044 mm
of travel, `UD_sword_walk` 986 mm, idles and attacks 1138-1369 mm, slot bound on
every one. **Zero retarget**: the actions are the shamble layer's own, unmodified.

Gates: `build_unit.py -- verify` — gibbet_risen **31/31**, gibbet_risen_b
**39/39**, and the four pre-existing undead configs still 33/33, 84/84, 37/37,
42/42 after the sheet edit. Blend 6.03 -> 6.05 MB, 91 -> 104 objects, 23 `UD_*`
actions untouched, all five shipped body vertex hashes unchanged, RECON's
`zombies.blend` sha256 asserted unchanged by the run.

## OPEN, FOR HIS EYE

1. **The cloth reads as flat pale slabs against mottled flesh.** `arm_rag` at
   L 100 is the race's own texture-free language and is in register, but on a
   fully textured rot body the wrap/shroud/harness are the only untextured
   surfaces on the figure and they take the eye. Deliberately not "fixed" — it
   would mean a new cloth value, and the value fence is his.
2. **The re-conform widens the grave-wrap into a skirt.** It has to grow ~45-84 mm
   to clear a body the library never measured; the silhouette cost is real and
   visible in the front view. A narrower read means editing the piece, not the
   conform.
3. **`undead_gibbet_risen` is empty-handed** (chaff claws) and `_b` carries the
   rusted grave sword inherited from `ud_skeleton_sword` at **basis delta 0.0**.
   If the roster wants both armed, `_b`'s sword copies onto the base figure with
   the same verbatim basis and no grip is solved.
4. **The roster slot is not mine.** Decree row `bandit` = **Gibbet-Risen
   (Gravebound Marauders)**, t1 chaff tarpit, currently borrowing the skeleton t1
   body. These two are built to serve it as base + regiment variant; that mapping
   is the roster window's call, not this one's.

# 2026-08-25 · The three riders got his seated pose back, and the beat is what authors it

Repair of the regression the entry above names. Three blends rewritten, nothing
else in them touched: `assets/models/units/undead_army/undead_cavalry_skeleton.blend`,
`assets/models/units/lizardmen/lizard_cavalry_drake.blend` and
`..._spearonly.blend`. `tegnar_cavalry_umen_rider.blend` was opened READ-ONLY as
the control and its mtime is unchanged.

## THE RECIPE WAS PROVED ON THE ONE FILE THAT STILL HELD THE POSE, BEFORE ANY WRITE

Two candidates, both replayed **from a zeroed pose** on the untouched tegnar:

| recipe | bones differing from what that file stores |
|---|---|
| A: `aim_legs(THIGH)` + `write_riding_pose` + `carry()`'s arm-raise | **9** (worst 2.000) |
| B: play `CAV_BEAT_*` to its last frame, clear the action, `write_riding_pose` | **0** |

Recipe B is `build_race_cavalry.build()` lines 581-601 verbatim, and it is exact.
A is not wrong about the *pose* — its knee clearance agrees with the stored file
to **0.001 mm** — it is wrong about the *representation*: quaternion double-cover
sign flips (±2.000 on `RightUpLeg`, `RightArm`, `LeftUpLeg`) and negated unit
scales, so it would have rewritten channels that did not need rewriting.
**The beat authors every channel except his three.** That is the thing to know
about these files: the shipping pose is not a pose anybody set by hand, it is
*the last frame of the attack beat with `mounted_riding_pose.json` written over
the top of it*, and the legs and the weapon arm come from the CLIP.

## BEFORE / AFTER, from disk, `render_race_cavalry_check.py`

| blend | rein elbow | worst riding-pose \|d\| | knee L / R (mm) | seat err |
|---|---|---|---|---|
| undead_cavalry_skeleton | 179.0840 → **125.2853** | 1.316727 → **0.0** | −116.4/−25.8 → **−24.1 / +66.4** | 0.00021 mm, unchanged |
| lizard_cavalry_drake | 179.0840 → **125.2853** | 1.316727 → **0.0** | −113.4/−70.2 → **+52.9 / +96.0** | 0.00026 mm, unchanged |
| lizard_..._spearonly | 179.0840 → **125.2853** | 1.316727 → **0.0** | −113.4/−70.2 → **+52.9 / +96.0** | 0.00026 mm, unchanged |

Every after-figure reproduces what `race_cavalry_report.json` published when the
blends were BUILT (−24.1135/+66.4478 and +52.8964/+96.046) to the last digit, so
the files are back to their build state and not to some new state that merely
passes. All three now **PASS** every gate including the new
*"his seated pose is IN THE FILE"* one; `cav_*_asopened.png` shows a seated rider.

## PRESERVATION IS A MEASUREMENT, NOT A PROMISE

Fingerprinted every datablock before and after (`sha1` over verts + face indices
+ material index + UVs + vertex-group weights for meshes; over every fcurve's
data path, array index, extrapolation and every keyframe's co/handles/
interpolation/easing for actions):

* **all 23 actions bit-identical**, including the personality wave's new
  `UD_CAV_BEAT_undead_skeleton_rider` (410 curves / 27,470 keys) and
  `LZ_CAV_BEAT_lizardman_spearman_rider` (438 curves / 20,472 keys, with the
  four `tail_*` bones);
* meshes, materials, images, collections identical;
* every object's parent / `parent_bone` / `matrix_parent_inverse` /
  `matrix_basis` / modifiers / vertex groups / visibility identical;
* the rider OBJECT did not move — max \|d\| on its 4×4 is **0.0** — which is why
  the seat error is unchanged to the digit. Only bone-parented children of the
  re-posed rider changed world position, which is what a pose IS.

Saved `compress=True`, `save_version=0`; no `.blend1` exists for any of the three.

## AND AN INSTRUMENT DEFECT FOUND WHILE GATING

`render_race_cavalry_check.py:266` took the mount as `next(o for o in
bpy.data.objects if o.type == 'MESH' and o.parent == mrig)`. `bpy.data.objects`
is ALPHABETICAL, and on the undead file the first mesh on the horse rig is
**`tack_blanket_undead`** — the knee-vs-barrel gate was measuring the rider's
knee against a **saddle blanket** (−5.1 / +29.2 mm) instead of the horse
(−24.1 / +66.4 mm, which is what `build_race_cavalry.py` measured and published).
Both verdicts happen to agree today; a gate that reads the wrong object is still
not a gate. Fixed to the largest mesh on the mount rig. The drake and the tegnar
horse carry one mesh each, so no other number moved.

## TWO THINGS MEASURED, NOT MINE TO CHANGE — his eye

Neither was introduced by this repair: the pose restored is bit-identical to what
the builder saved (recipe B, proved on the control), and the pavise's world
z-extent as shipped is **[0.8246, 1.8746]**, the very figure `sling_on_back`
published when it authored the carry.

1. **`race_cavalry_report.json` describes the lizard's spear as "stood vertical,
   butt slid to the stirrup", butt z 0.2226 / tip z 2.4726. The file ships it
   COUCHED at 6.7° above horizontal.** Both are true of different moments: the
   pole carry is solved BEFORE the beat is played, and the beat then overwrites
   the whole right arm. Measured in the pre-beat pose the spear reads exactly
   0.2226 / 2.4726 / 89.9° — so the report is honest about the state it measured
   and that state was overwritten 20 lines later. A couched lance on a charging
   drake may be exactly right; it is a look call, not a defect, and zero of the
   spear's 148 verts are inside the animal.
2. **The pavise's bottom edge is 59.1 mm inside the drake** (10 of 180 verts,
   ray-parity, instrument validated on this mesh: probe inside → True at 178.3 mm,
   5 m above → False). `sling_on_back` gates its stand-off against the rider's
   own BODY (`verts_in_body 0`) and never against the MOUNT. At the 44-px read
   that is about 1.5 px.

Elbows, all four riders: **zero millimetres inside the animal**, rein elbow
125.29° at extension 0.889 (his signature exactly), weapon elbow 71.44° on the
sword riders — the same figure the accepted tegnar carries.

---

# CONFIG RE-POINT: undead / lizard / horde `anim` maps -> the derived clip sets (2026-08-25)

`tools/blender/units/configs/*.json`, **25 configs**, `anim` and `anim_note` the
only keys touched (asserted per file). **No `.blend` written.** tegnar and human
configs untouched. Report: `production/config_repoint_report.json`.

## WHAT THE MAPS SAID vs WHAT IS IN THE BLENDS

Read READ-ONLY from the four foot blends, and this is the finding that mattered:
**the `HE_*` library is not in any of them.** `undead_army_units.blend` holds 23
actions, all `UD_*`; `lizardmen_units.blend` holds 13 `LZ_*` + `CLIP_tail_sway`;
`horde_units.blend` 3 `CLIP_*` + 4 `OR_*`; `goblin_units.blend` 4 `CLIP_*` + 5
`GB_*`. So the stale undead and lizard configs were not "silently baking a human
clip" — they named clips that **do not exist**, and would have tripped the
baker's missing-clip assert (`bake_bone_vat.py:134`) outright.

| race | configs | map |
|---|---|---|
| undead | 14 | `HE_* -> UD_*` 1:1, 18 names incl. the 5 `attack_variants` |
| lizard | 9 | `HE_* -> LZ_*` 1:1, 13 verbs; **`tail` key DROPPED** |
| orc | 1 | `CLIP_idle/walk/attack -> OR_sword_*` |
| goblin | 1 | `CLIP_idle/walk/scurry/attack -> GB_spear_*` |

`CLIP_tail_sway` is superseded, not deleted — the `LZ_*` clips bake the tail in,
so the additive sway underneath doubled the wiggle. The **action stays in the
blend** under fossil law; only the config stops naming it, which also clears the
foreign-prefix guard since it carries no `LZ_` prefix.

## THE GATE THAT WAS NOT A GATE

`unit_lib.py:1148` — *"a gate that cannot be measured REPORTS and PASSES"* — and
`torso_pitch_report`/`foot_slide_report` (`unit_lib.py:1306`, `:1349`) return
early when the named clip is absent. Because every undead and lizard config named
a clip that was not in its blend, **42 gate rows across 23 configs read "no idle
clip in this file - not measured" and passed vacuously.** The re-point replaced
them with **71 rows that measure something.** Those two numbers are the whole
value of this pass.

Corroboration worth keeping: the lizard's `LZ_shoulder_idle` torso drift is
**0.00 deg** and its `LZ_pole_walk` stride **978.1 / 1065.4 mm** — the human
source's figures to the digit (`1_human_spearman`, same instrument). The tail
layer really is additive; it touched no spine channel.

## GATES

* `build_unit.cmd_verify` x 27 configs (25 edited + `68`/`69`, already conformant):
  **before 27/27 PASS / 1449 rows; after 26/27 PASS / 1494 rows.**
* `bake_bone_vat.race_clip_set()` called directly with a synthetic per-race spec
  — the real guard code path, not a re-implementation — **4/4 FAIL before,
  4/4 PASS after.**
* `verify_undead_personality.py` **PASS** (23 clips) · `verify_horde_units.py`
  **PASS 81/81** · `verify_lizard_tail_layer.py` foot sections **PASS**
  (human library sha unchanged, all 13 clips bit-identical off-tail, zero
  `fake_user` off, zero non-QUATERNION bones).
* `verify_lizard_tail_layer.py:475-476` **cavalry sections SKIPPED** — those two
  blends were being written by another agent (mtime 02:27) and the tool's
  `main()` would have overwritten that agent's sections of
  `lizard_personality_report.json`. Foot checks run from a scratch driver instead.
* The four foot blends' sha256 re-checked after the whole pass: **bit-identical.**

## ONE FAIL, AND IT IS HIS CALL

`4_orc_bruiser.json` — *torso pitch persists across `OR_sword_idle` (drift <= 30
deg)*: **rest +10.78 -> clip mean +57.86, drift 47.08** (was 22.95 on `CLIP_idle`).
Not a config error and not introduced here: this is his own requested *"arm and
back hunched over pose"* being measured for the first time. The 30 deg threshold
predates the carriage wave. Re-cut the threshold for the orc, or ease the hunch —
**his eye**. The goblin drifts 24.30 on the same instrument and passes.

## ALSO MEASURED, NOT FIXED

* **`UD_idle` is orphaned** — named by no config, will not bake. Left unnamed
  rather than invented a use for.
* **`UD_sword_walk` stride 1048.2 mm vs the human `HE_sword_walk` 864.2 mm it
  replaced, +21.3%** — the shamble's zombie lower body, by design. The engine's
  undead move-speed figure must come from 1048.2 or the feet skate by that ratio.
  Lizard / orc / goblin strides are unchanged by the re-point.
* **Neither horde blend holds any death, hit or turn clip**, and the orc has no
  run. Those verbs have nothing to point at and stay absent. Not invented.
* **`attack_variants` added to both horde configs** to carry
  `OR_sword_attack_warcry` and `GB_spear_attack_hop`. Unnamed they are baker
  orphans (`bake_bone_vat.py:151`) and the wave's two personality beats would
  never reach the game. Flagged because it changes what the engine may pick.


# 2026-08-25 · THE HORDE MOUNTED WAVE — a dire wolf, a war boar, and two riders

Caleb, 8/24: *"riding units for them as well"*. Two new mounts derived from the
shipping horse and two riders seated on them by `build_race_cavalry.build()` —
the same function that produced the undead, lizard and tegnar riders, driven with
two more entries in the same shape of spec. Nothing in the mechanism is new. The
report is `production/horde_cavalry_report.json` (NOT `race_cavalry_report.json`,
which another window owns tonight).

| | tool | out |
|---|---|---|
| mounts | `Asset COllector/mounts/tools/build_horde_mount.py` | `bp_mounts_wolf.blend`, `bp_mounts_boar.blend`, `exports/dire_wolf.glb`, `exports/boar.glb`, `wolf_seat.json`, `boar_seat.json` |
| mount gate | `mounts/tools/verify_horde_mount.py` | `mounts/horde_mounts_verify.json` — both **PASS** |
| riders | `tools/blender/units/build_horde_cavalry.py` | `assets/models/units/horde/goblin_cavalry_wolf.blend`, `horde_cavalry_boar.blend` |
| rider gate + renders | `tools/blender/units/render_horde_cavalry_check.py` | `production/cav_horde_*_{front,side,rts,back,rts352,asopened}.png` — both **PASS** |

`bp_mounts_rig4.blend` is appended from and never written; `bp_mounts.blend` is
not opened at all. `horde_units.blend` / `goblin_units.blend` are read-only
appends. `mount_atlas.png` untouched.

## THE REFERENCE CAME FIRST, AND IT SAID SOMETHING I DID NOT EXPECT

Every factor in `SPECS` is a **ratio of ratios** — the real species' proportion
divided by a REAL HORSE's — so the donor's own recorded stylisation survives
instead of being quietly normalised away (`MOUNTS_README`: *"the living horse's
barrel is 0.711 m wide against a real horse's ~0.50 m ... recorded so nobody
'fixes' it"*). Sources: dimensions.com gray-wolf and wild-boar, nwf.org, the SDZG
gray wolf fact sheet, wildlifeonline.me.uk.

**A wolf's length-to-height ratio is only 6% over a horse's** (1.60 against
1.52). The "long low body" impression is almost none of it length. Measured, the
canid tells are a chest 19% shallower for its height, a loin tuck a horse does
not have, a head carried level, a **short thick neck**, a bigger blunter skull and
a narrower track.

**The legs were left at K = 1.0 on both animals and that is the best decision in
the file.** The belly line is bought entirely from the BARREL stage, so the leg
`location` F-curves are still the donor's own — where the drake shortened its
legs to 0.62 and had to buy that back with a Jacobian correction on every leg
curve plus a five-family amplitude search. Hoof dip started at donor parity
instead of having to be recovered to it.

## FIVE MEASUREMENTS WERE WRONG BEFORE ONE WAS RIGHT, AND FOUR ARE ONE BUG

The expensive class on this job was **two different populations compared and
called a change**. It recurred four times and each time every other number in the
run agreed with itself:

1. **`build_drake.anatomy`'s withers is the NECK CREST.** It reads at 0.325 of
   nose-to-croup, which on this donor returns **1.6261 m** where MOUNTS_README
   publishes **1.561 m**. Self-consistent between two animals, so the drake's
   ratios were fine — but it is not the withers, and the station DRIFTS the
   moment the trunk is stretched (the stretch zone starts behind the shoulder, so
   0.325 of a longer body lands on the BACK). It put the first wolf's "withers"
   78 mm low and inflated every ratio taken against it by 5%. Replaced by
   `withers_at()`: a **ray-cast down the centreline at the `Neck` bone's own
   head y**. Bone-anchored, so it cannot drift; a ray either hits or it does not.
   *(It reads 1.5901 against the README's vertex-band 1.561 — a vertex max
   under-reads a SURFACE by up to half a triangle. Same feature, better
   instrument.)*
2. **`Tail1` IS THE RUMP.** The donor's `Tail1` vertex group spans y 0.692-0.941,
   z 0.900-1.358 and reaches **|x| 0.326 — the widest point on the whole
   animal**. Routing everything with tail weight through the rigid tail transform
   rotated the buttock 19 deg and scaled it by the tail's 1.27, and the wolf came
   out **0.690 m wide in shape space against the donor's 0.654 — WIDER, on a
   build whose two width factors are 0.845 and 0.80**. Fixed by a POSITIONAL
   `tailness()` (projection along the donor's own chain, ramped over its first
   8%), and again by `w_trunk += w_tail * (1 - tailness)` — because with tail
   excluded a rump vertex has `w_trunk = 0` and every body stage skips it.
3. **The same group broke the tail's own cross-section solve, twice.** Filtering
   by chain projection at 0.15 and then 0.45 of the chain STILL held buttock
   vertices, so it "measured the tail" at a 0.331 m half-extent and solved a
   x0.31 factor that shrank the brush to a pencil. Correct filter: dominant group
   in `Tail2/3/4`.
4. **A girth station at a fixed fraction of the fore-to-hind joint span slides
   out from under the trunk stretch.** The donor's window held the shoulder blade
   at |x| 0.286; the boar's held mid-barrel. A build with `k_width = 1.19`
   measured a chest-width change of **+0.5%**. Replaced by `barrel()` — 2*max|x|
   and min z over **trunk-dominant vertices only**. Station-free: the same
   population on every clone, whatever the stretch does to where it sits.
5. **A bbox width is whatever the widest thing on the animal is**, and on this
   donor that is the rump and the haunch, not the body.

Two more worth keeping:

* **The topline dump must be a RAY-CAST, not a vertex band.** The boar's dump
  read **0.37** at mid-barrel — a 60% dent in a topline that has no dent in it —
  purely because that slab has no top vertex. This donor's barrel is a coarse
  tube with rings at y -0.30, -0.20 and 0.00 and nothing between.
* **A uniform perpendicular factor cannot round a flat tail.** The donor's tail
  is a horse's: a flat plane, aspect 0.50. Scaling that section by 1.7 made a
  bigger flap and the render came back with a black paddle on a wolf. The two
  perpendicular axes now get their own factors, both SOLVED from the donor's
  measured half-extents to a target thickness.

## RENDERS BEAT NUMBERS, TWICE, AND THE SECOND TIME REVERSED A FACTOR

Pass 1 hit every reference ratio inside 7% and **both animals rendered as
horses** — a grey horse and a brown horse. Carriage angle alone does not buy a
canid: levelling the neck perfectly just points a horse's neck forwards. What was
missing was never in the ratio table:

* **the NECK.** A horse's is long and thin and holds the head out at the end of
  it; a wolf's and a boar's are short and thick (*"the neck is short and thick"*
  is the boar reference's own words). `s_neckshort` compresses it along its own
  axis about the shoulder end and the head rides that RIGIDLY — a head scaled by
  its neck's factor is a shrunken head, not a closer one.
* **LEG THICKNESS.** A horse's leg is a long thin column and it is the second
  loudest horse tell after the neck.
* **HEAD DEPTH and MASS.** The donor's skull is long, narrow and SHALLOW. Scaling
  only its length and width leaves a thin blade that reads equine at any size.

And pass 2 **reversed a factor that the reference had appeared to justify**.
"Head length / stature: wolf 0.373 against horse 0.335" was read as *make the
muzzle longer*, and `k_headlen 1.45` made the donor's already-long horse face
longer still — the render came back with a horse wearing wolf ears. A wolf's head
is bigger by **MASS** and its muzzle is **short for that mass**. Those are two
different factors: `k_headlen` went to **0.85** and `k_headscale` carries the
size. A ratio that is true can still be applied to the wrong axis.

## DELIVERED DIMENSIONS

| | horse donor | dire wolf | boar |
|---|---|---|---|
| withers (bone-anchored ray) | 1.590 m | **1.200 m** | **1.150 m** |
| W x L x H | 0.654 x 2.351 x 1.758 | 0.435 x 2.220 x 1.364 | 0.480 x 2.156 x 1.217 |
| uniform object scale | 0.254607 | **0.189512** | **0.176967** |
| nose-to-croup / withers | 1.306 | **1.631** (ref 1.640, -0.6%) | **1.786** (ref 1.810, -1.3%) |
| body width / withers | 0.373 | **0.318** (ref 0.315) | **0.416** (ref 0.444) |
| underside / withers | 0.411 | **0.478** (ref 0.497) | **0.295** (ref 0.292) |
| neck carriage | +47.4 deg | **0.0** | **-15.0** |
| head carriage | -33.2 deg | **-10.0** | **-25.0** |
| triangles | 690 | **678** | **678** |
| species geometry | — | 2 prick ears, 8 tris | 2 tusks, 8 tris |

`k_bodylen` is SOLVED, not typed — levelling the neck carries the head forward
and lengthens the animal by itself (measured: nose-to-croup/withers goes 1.330 to
1.495 with the trunk stretch at exactly 1.0), so a factor typed from the
reference double-counts the carriage and overshot by 13% on the first pass. One
probe pass at k = 1.0, one secant step, residual reported.

## THE SEAT CONTRACT, RE-DERIVED — the drake's finding reproduced twice

The MECHANISM transfers for free (the bone-parent frame carries the object
scale). The VALUE does not, on a reproportioned clone:

| | horse | dire wolf | boar |
|---|---|---|---|
| SEAT above its own back, unchanged offset | +145.4 mm | +131.4 | +56.8 |
| donor-equivalent at this clone's k | — | **+114.2** | **+106.5** |
| SEAT re-derived to | — | +114.2 mm | +106.5 mm |
| SEAT drift, build vs reload from disk | — | **0.04 mm** | **0.05 mm** |

## REIN_GRIP WAS DERIVED FROM THE WRONG QUANTITY, AND THE FIX IS AN EXACT TELL

First version: `rein_grip_point.json`'s WORLD station minus the horse's world
SEAT, scaled by the MOUNT's k. Wrong twice — the difference is a world vector and
a reproportioned clone's `Back` bone points somewhere else, and it scales by the
mount's factor where the hand is placed by the RIDER's. The built riders' rein
hands came out **285 mm** (goblin) and **225 mm** (orc) from the marker.

`cavalry_lib` already publishes the right quantity: **HIS rein hand expressed in
the SEAT frame**, `(0.08383, 0.24032, -0.11689)`, identical on every signed sword
rider. Rotated through the mount's *normalised* SEAT frame and scaled by the
RIDER's factor, `rein_hand_to_grip_mm` now equals `rein_hand_vs_his_mm` **to
0.01 mm on both units** — which is the proof the marker is on his station and the
whole residual is something else. It is the carriage, below.

## THE HORDE CARRIAGE ON A SEATED FIGURE — one of seven bones taken, and why

`horde_carriage_delta.json` is his hand-placed orc hunch. On foot it drives seven
bones. Mounted:

| bone | verdict |
|---|---|
| `Spine2` (36.24 deg) | **TAKEN** — the hunch itself, absent from the locked riding pose |
| `Spine` (19.51 deg) | REFUSED — `mounted_riding_pose.json` LOCKS it; it is his own seated curvature |
| `Left{Arm,ForeArm,Hand,HandIndex1}` | REFUSED — the REIN arm; the rein-hand law and the locked pose own it |
| `Hips` (0.0995) | **REFUSED BY MEASUREMENT** — see below |

**The hips term is a pure LATERAL slide** (identity rotation, and its rest 3x3 on
`PSXRig_orc` is the identity, so `(0.0995, 0, 0)` resolves to +X in armature
space). At rest it is invisible — `snap_to_seat` translates the whole rider and
absorbs it, seat error 0.0003 mm either way. **The BEAT is where it shows:**

    with the hips term      beat seat error max  104.52 mm
    without it              beat seat error max    0.00033 mm

The beat clip keys `Hips` location itself, so from frame 1 the constant is no
longer absorbed and the rider slides 10 cm off his seat and stays there.
`seat_contract.json` requires a rider to **RETURN** to the marker; a constant
offset never returns.

**AN INFERENCE THAT SURVIVES ITS OWN FIX IS NOT A DIAGNOSIS.** The first reason
given for refusing the hips term was the orc's asymmetric knee clearance
(+65.4 mm left against +150.0 mm right). Removing the term changed those two
numbers by **zero**. The asymmetry is Caleb's own — his seat offset has
`x = -0.082 m` and `seat_contract.json` says so in as many words, and
`build_race_cavalry`'s docstring quotes his signed charge riders at
**-37.7 / +149.6 mm**. The real reason was found only by measuring the beat.

**The conjugation self-checks.** `K_deg` is **0.000 on the orc** (identity on its
own rig) and **3.000 on the goblin** — which is exactly the orc-vs-goblin
`Spine2` rest divergence blender_notes published on the foot rebake. The angle
magnitude is unchanged at 36.2372 deg on both, axis conjugated.

**What it costs, measured by building each unit twice** (`-- --nocarriage` exists
for this and is not a shipping mode): rein hand vs his scaled station,
**69.1 -> 231.6 mm** on the wolf rider and **153.2 -> 381.1 mm** on the boar rider.
The elbow ANGLE is exact either way — it is the arm's STATION that moves, because
the hunch swings the whole upper body and the rein arm hangs off it. Shipped WITH
the carriage; it breaks no gate. **For his eye** — one line in `CARRIAGE_BONES`
reverses it.

## GATES — all from a clean file opened the way a consumer opens it

| | dire wolf | boar | goblin wolf rider | orc boar rider |
|---|---|---|---|---|
| verdict | PASS | PASS | **PASS** | **PASS** |
| tris | 678 | 678 | 1533 total | 1484 total |
| seat error | — | — | **0.00008 mm** | **0.00033 mm** |
| beat seat error max | — | — | **0.00008 mm** | **0.00033 mm** |
| rein elbow (his 125.2854) | — | — | **125.2853** | **125.2853** |
| his seated pose in the file, worst quat delta | — | — | **0.000000** | **0.000000** |
| anatomy bad frames | — | — | **0** | **0** |
| knee clearance | — | — | +46.0 / +66.2 mm | +65.4 / +150.0 mm |
| rider bone inside the animal (ray parity) | — | — | **0.0 mm, all 8** | **0.0 mm, all 8** |
| palm to weapon surface | — | — | 4.97 mm | 7.98 mm |
| hoof dip worst (gate) | 1.72% / 1.79% | 2.09% / 2.48% | — | — |
| largest embedded image | 70 KB | 70 KB | 71.8 KB | 71.8 KB |
| 44 px silhouette area | — | — | 147 px | 226 px |

Mount integrity, both: closed shell, 0 non-manifold, 0 n-gons, 0 loose, 0
unweighted, weight sums 1.000000, <= 4 influences, one `mount_mat`, every UV
inside its own atlas row (wolf v 0.2529-0.3721 in [0.250, 0.375]; boar
0.1279-0.2471 in [0.125, 0.250]), 28 bones, 6 clips, feet on z = 0 to 0.2 mm,
GLB round-trips at 678 tris.

## A SHARED TOOL COULD NOT BE IMPORTED, AND IT COST FOUR RE-RENDERS

`render_race_cavalry_check.py` called **`main()` at module scope with no
`if __name__ == "__main__"` guard**. `render_horde_cavalry_check.py` imports it —
the entire point being that ONE clean-room instrument judges every mounted unit —
and the import alone re-rendered all four RACE cavalry blends and rewrote
`production/race_cavalry_verify.json`, on a night when another window owns that
wave. Regeneration only: the file still parses and all four race units still
verdict PASS, and `race_cavalry_report.json` was NOT written (mtime 02:32; this
job's runs were 02:5x). It could as easily have raced with that window's write.
**The guard is now in and the command line is unchanged.**

Also fixed, in the derived blends only: `or_bruiser_tusks` ships from
`horde_units.blend` (read-only, untouched) with `rotation_mode XYZ` and a
non-identity `matrix_parent_inverse` whose translation column carries the config's
own `x_offset` of -1.5 — the roster row layout, absorbed into the parent inverse.
`normalise_horde_cavalry_children.py` folds the inverse into the basis and
asserts the world matrix unchanged: measured **0.000169 mm** of movement.

## DELIBERATELY NOT DONE

* **No crude horde tack.** `bp_mounts_tack.blend`'s fourteen `tack_*` objects are
  authored to the HORSE's measured topline and to a knight's measured foot height
  (stirrup tread z 0.400-0.432 from `ToeBase` 0.434); none of it transfers to a
  reproportioned 1.20 m animal ridden by a goblin. Both riders ship BAREBACK and
  `REIN_GRIP` is correctly stationed on both mounts, so a rope-and-hide pass has
  its anchor waiting.
* **No re-solve of any grip.** `or_bruiser_choppa` has 18 verts 19.39 mm inside
  the orc's body at rest **on the source figure** — reported, not touched. Grips
  are master data.
* **mount_atlas rows 5/6 not recomposed.** Doing so re-runs `build_atlas.py`,
  which regenerates rows 0-4 and would touch the shipping horse.

## OPEN, FOR HIS EYE

1. **The wolf still reads part-horse in three-quarter view.** Its 44-px
   silhouette reads canid — blunt short muzzle, big prick ears, deep chest, long
   body — but the LEGS are still the donor's straight unguligrade columns with no
   hock angulation, and the TAIL is still a flat plane of horse hair rather than a
   round brush. Both need geometry, not a scalar field: the leg wants a rest-pose
   re-aim of `BackLowLeg` (which the hoof-dip gate then has to be re-tuned for)
   and the tail wants a new tube. Renders:
   `Asset COllector/mounts/renders/horde_mounts_check.png`.
2. **Goblin on wolf is grey on grey** at 44 px; the green skin is the only
   separator. `MOUNTS_README` already warns rows 5/6/7 are untested tone. Row 6
   (brown boar) against the green orc reads cleanly, so it is row 5 specifically.
3. **The orc's `ToeBase` sits 94 mm off the ground** on the boar (the goblin has
   479 mm on the wolf). Correct by the seat contract; whether a big man on a small
   animal is the intent is his call.
4. **The carriage's 231.6 / 381.1 mm rein-hand displacement**, above.

---

# 2026-08-25 — THE TEGNAR PERSONALITY LAYER (the last of the five races)

Tool `tools/blender/units/tegnar/build_tegnar_personality.py`, verifier
`tools/blender/units/tegnar/verify_tegnar_personality.py`, sheet
`tools/blender/units/tegnar/render_tegnar_personality_check.py`.
Report `production/tegnar_personality_report.json`, render
`production/tegnar_personality_check.png`.
**357 gate rows, 0 fails** (200 build + 32 mounted + 125 clean-room).

His spec: Tegnar are *"very similar to the orcs but much larger and also
excellent with horsemenship"*.

## 21 clips

`tegnar_units.blend` (254 kB -> 2.79 MB) gains 18 `TG_*`: shoulder_idle,
shoulder_march, sword_idle, sword_walk, sword_run, sword_attack{,_b,_c,_d,_e},
sword_block, sword_death, death_back/left/right, hit_react, turn_left/right.
`tegnar_cavalry_umen_rider.blend` (429 kB -> 907 kB) gains 3: `TG_cav_carry`,
`TG_cav_carry_b`, `TG_CAV_BEAT_tegnar_umen_rider_rider`.

## Reused verbatim from the orc pass, and rescaled

REUSED: the plant mechanism (freeze `Hips` + both leg chains on ONE pose, so
foot drift is 0.000000 mm **by construction**); the rule that the plant comes
from a STANDING beat and never from the swing; the stance score
`3*max(toe.z) - hips.z - 0.25*span`; the chest-frame arc gate at 0.05 mm; the
differential elbow / prop-overlap / foot-sink instruments; the undead pass's
monotone endpoint-exact reparameterisation shape.

RESCALED / DELETED: **no carriage delta at all** — the orc hunch is orc-specific
and his "ultra ripped" upright redirect supersedes it, and the 41 rest bones are
bit-identical to the human's, so the arc gate reads 0.0007 mm on every clip.
No war cry (orc-specific). No overshoot wobble (undead-specific "clumsy").
Plant tie-break widest-stance instead of weapon-highest (that was the war cry's
motive). Contact and sink thresholds multiplied by the rig scale — the orc pass
used bare metres on a scaled rig. `WIND_EXP` 1.55 -> 1.45, `REC_EXP` 1.55 -> 1.30
(a Tegnar recovers under control; the undead DRAGS). `WINDUP_SHIFT` 0.10 kept.

**The retime is derived, not tasted.** `MASS_RETIME = sqrt(SCALE) =
sqrt(1.6256) = 1.2750` — dynamic similarity: every timescale of a figure scaled
by *s* goes as sqrt(*s*).

## Four defects this pass paid for, each now a gate

1. **A FROZEN STANCE THAT FLOATS PASSES THE SINK GATE.** The first
   contact-filtered plant stood 60 mm above the floor for all 52 frames and the
   "foot sink below ground > -0.04 m" row read **+0.0603 m and PASSED**, because
   a float is a positive number. New row *"planted stance stands ON the floor"*,
   plus `level_plant()`, which slides the frozen `Hips` down onto z = 0 (world up
   -> armature space -> hips bone space; a pure translation moves the figure
   rigidly and so cannot disturb the blade-vs-body result the search just took).
   Donors stood 65-74 mm up; all five now read `-0.000000 m`.
2. **A SEARCH WHOSE INSTRUMENT IS COARSER THAN ITS GATE IS NOT A SEARCH.** Hit
   twice. The plant search sampled 8 uniform source frames while the gate sampled
   every 16th frame of the WARPED clip: the search declared a stance clear and the
   gate found 22 tri pairs on a frame the search never looked at. The mounted
   low-carry search sampled 10 sway phases against the gate's 16 and shipped
   4 tri pairs of blade inside the horse at f141. Both now sample a STRICT
   SUPERSET of the gate's frames (`power_plan()` is one definition used by search,
   bake and gate; the sway search steps `m//32` against the gate's `m//16`).
3. **FREEZING THE PELVIS RE-AIMS THE UPPER BODY, AND ON A 2.49 m BLADE THAT BURIES
   IT IN A THIGH.** The guard idle's stances (the obvious plant donor) added 14
   tri pairs of sabre-in-body on `HE_sword_attack_c` against his clip's 0, on
   every one of its 19 in-contact frames. The plant is now solved PER CLIP,
   widest-first, over three donors, with a hard gate: a stance that adds
   intersection anywhere is rejected before it can become a clip. All five landed
   on `TG_sword_block`'s brace and every one is now equal or BETTER than his own
   clip (0/0, 6/13, 31/65, 22/24, 0/0).
4. **THE CEILING FOR A SHOULDERED BLADE IS NOT ZERO.** A weapon resting on a
   shoulder intersects the shoulder — 52 tri pairs on the mounted carry. That is
   what shouldering IS, and it is the shipping foot idle of this very figure
   (`TG_shoulder_march` measures 55). A gate demanding zero convicts his own
   approved pose. Same for the strike beat vs the animal: its ceiling is his own
   `CAV_BEAT` at the same warped times (31 vs 31). The foot pass now PUBLISHES
   `sabre_vs_torso_max` per clip so the mounted pass can read the ceiling as data
   instead of re-deriving it — a gate string is not data.

## The mounted layer, and the locked pose

His bones — `Spine`, `LeftArm`, `LeftForeArm` from
`mounted_riding_pose.json:propagated_bones` — are NEVER written: worst |dq|
**4.4e-10** over every frame of every clip. `Hips` and both leg chains are the
seat contract and are equally untouched, so seat error is the file's own
**0.000152 mm** on every frame and the rein elbow is his **125.2853 deg** exactly.
Personality lives only in the bones he did not place: the sabre arm
(`RightShoulder/Arm/ForeArm/Hand` + right fingers) and `Spine1/Spine2/Neck/Head`.

The sway is composed as a **DEVIATION from the source clip's own mean**, not as
an absolute pose: the clip's mean IS his pose exactly, so the layer adds a breath
and a look and cannot re-aim his torso. Measured chest excursion **2.21 deg**.

**The file is saved with the pose it was opened with.** The whole pose is
snapshotted at open and written back verbatim; `zero_pose` is never the last
thing that touches the rig. `render_race_cavalry_check.py`'s as-opened gate,
re-run from disk after the save: **VERDICT PASS**, seated pose in the file with
worst quat |d| **0.000000**, sabre grip f 0.161079 / resid 126.492 mm /
palm->surface 103.906 mm — bit-identical to before the pass.

## THE PERTURBATION TEST — the strongest clean-room instrument this project has

Every clip is evaluated twice: from identity, and from a deliberately WRONG pose
(a deterministic rotation AND translation on all 41 bones). Worst disagreement
across all 21 clips: **0.000000000 mm**. That is what proves a clip carries its
own pose rather than leaning on unkeyed state — and it is the reason the mounted
carries may be *composed* from his locked pose at all: they key every bone, so
the finished clip owns its pose outright and does not need the file to still hold
his. Adopt this in every future clip pass; it is cheap and it catches the exact
failure that kills a clip in a clean file.

Also measured so it did not have to be assumed: **all 18 human sources have unit
scale channels to 2.4e-7**, so the foot clips key rotation + location only. The
mounted clips DO key scale — the rider's locked pose carries genuine uniform -1
scales (point inversions) on `RightArm` and both `UpLeg`s.

## The engine number CHANGED

Stride goes x1.6256 and DURATION goes x1.2750, so the RTS move-speed multiplier
for the `TG_*` clips is **1.6256 / 1.2750 = 1.2750 = sqrt(1.6256)**, not the flat
1.6256 that was right for the un-retimed `HE_*` clips this config used to name.
Using the old number against a retimed walk skates the feet by 27 %.
`34_tegnar_umen_rider.json:engine_note` is rewritten with the measured figures:
`TG_sword_walk` 1.39809 m / 1.3750 s = 1.0168 m/s (stride/scale 0.86004 m against
unit_lib's published 0.8642, -0.48 %).

### Addendum, same pass — a FIFTH defect, and the one that nearly shipped

**FREEZING `Hips` FREEZES ITS YAW, AND THE WHOLE MAN TURNS WITH IT.** The plant
was correct on feet, floor and blade and every one of the 200 gates passed — and
the five attacks were facing **-67.7 deg** when their own sources start at
-54.4 / -54.4 / -46.6 / -38.8 / **-11.5**. Up to **56 degrees** of facing change,
with the CHEST following to within 0.3 deg, so it was the figure that turned and
not just the pelvis. Every unplanted clip measured 0.000. In game that is a
13 deg snap on idle -> attack and a 56 deg snap on `attack_e`.

Nothing in the gate set could see it: a plant is *supposed* to replace the pelvis,
so every foot, blade, elbow and anatomy row was measuring a legitimately different
pose. The only instrument that finds it is an explicit comparison of the derived
clip's frame-0 heading against its own source's.

`aim_plant()` now turns each frozen stance back onto its source's frame-0 heading
before levelling (a yaw about world up through the hips' head is a rigid rotation
of the whole figure, so it cannot disturb any prop-vs-body count or foot height
already measured). Turned back by 13.30 / 13.48 / 21.05 / 28.85 / **56.13** deg.
New row *"facing: frame-0 yaw matches the source clip"*: hips **0.0000 deg** on
all five, chest within 0.70 deg (the residual the plant's pelvis PITCH and ROLL
leave in the chest's projected yaw — that part IS the plant).

Final: **218 build + 32 mounted + 125 clean-room = 375 rows, 0 fails.**


## 2026-08-25 - THE SHOWCASE: all five armies animated at once in the review scene

Caleb: *"id rather see them after you add the personality layer too"*.  The five
personality layers (UD_ / LZ_ / TG_ / OR_ / GB_) and six mounted units are now
PLAYING in `production/human_review_scene.blend`, frame range **1-300 at 24 fps**.
**141 of 141 rigs carry an action AND an action_slot** (Blender 5.0 evaluates
nothing without the slot).  File **20.164 -> 24.827 MB**, no `.blend1`.

| tool | job |
|---|---|
| `tools/blender/units/stage_showcase_live.py` | the whole staging pass; dry-run by default, `-- --apply` saves |
| `tools/blender/units/render_showcase.py` | `production/showcase_check.png` + `showcase_44px.png`; never writes the blend |
| `production/showcase_stage_report.json` | every number below, per rig and per pair |
| `production/orc_carriage_master_pose_backup.json` | his hand-placed orc carriage, captured before it was keyed |

### WHAT IS STAGED

* **Undead** 16 rigs.  Roster line y=8 gets a verb each (`UD_sword_idle`,
  `UD_unarmed_idle`, `UD_idle`, `UD_sword_prime`, `UD_unarmed_walk`); the two
  **Gibbet-Risen** join it at **x=15** (`ZB_PSXRig_gibbet`, `UD_unarmed_run`) and
  **x=21** (`ZB_PSXRig_gibbet_b`, `UD_sword_walk`); the barrow horse at x=18, in
  the file since 8/24 and never animated, now plays `undead_Idle`.  Ladder row
  y=10 is the ATTACK family (`UD_sword_attack` / `_b` / `_c` / `_d`), row y=13 the
  MOVEMENT family.
* **Lizardmen** 11 rigs on the `LZ_*` tail layer, **Tegnar** 11 on `TG_*`,
  **humans** 61 on their `HE_*` base clips (which ARE the human personality).
* **Horde** VERIFIED, NOT re-pointed: 14 `HL_orc_*` on `OR_sword_idle`, 14
  `HL_goblin_*` on `GB_spear_idle`, exactly as the horde agent left them.
* **Mounted rank** `ShowcaseCavalry_8_25`, prefix `CR_`, **y = -28.0**, x pitch
  4.0: human knight / undead skeleton / lizard drake / tegnar heavy horse /
  goblin wolf / orc boar.  Riders on their race beat where one exists
  (`UD_`/`LZ_`/`TG_CAV_BEAT_*`), on the base `CAV_BEAT_*` where it does not
  (human, goblin, orc).

### THE FREE-BAND MAP, measured fresh before staging

The field occupies **y -21.893 .. 38.476** in 14 bands with 13 interior gaps.
The two usable interior gaps are **-7.302 .. -2.133 (5.17 m)** and
**1.519 .. 6.254 (4.74 m)**, and BOTH are too short for this rank: the fen-drake
measures **5.59 m nose-to-tail** and the Tegnar heavy horse 3.74 m.  Hence the
open band at y = -28.0, which leaves **6.11 m** to the field's front edge.

### AN AABB GATE ALONE WOULD HAVE REFUSED THE WHOLE SHOWCASE

"0 AABB overlaps" cannot be met in this file and never could: **10 figure pairs
already overlap in AABB with no clip playing at all**, because the Tegnar block
sits at a 2.0 m row pitch carrying figures **2.5 m deep** (`TG_tegnar_t1a` vs
`t2a` overlap **0.508 m at rest**) and the lizard block at 2.5 m columns carrying
2.25 m spears.  So the instrument had to get better, not the threshold looser:

1. **baseline first** - every pair's worst AABB overlap is measured BEFORE the
   tool edits anything, so "new" and "deepened" mean something;
2. **a true contact test** - evaluated vertex-cloud minimum distance for every
   overlapping pair, every sampled frame.  A clip is refused only when two skins
   come within **50 mm**.

The difference is the whole result.  Nine pairs overlap in AABB that did not
before; their **skins are 0.136 to 1.435 m apart**.  A box-only gate would have
demoted nine lively clips to idles to fix nothing.  **Final: 0 pairs closer than
50 mm, anywhere, at 13 sampled frames.**  The sample frames are deliberately
uneven (1, 17, 41, 67, 89, 113, 139, 163, 191, 211, 239, 263, 293) because clip
lengths in play include 16, 24, 32, 48, 64 and 150 - an even step of 25 or 50
samples several of them at the same phase every time and calls a swinging figure
static.

### THREE BUGS THIS BUILD MADE AND FIXED, all three worth the ledger

1. **MEASURE THE ANIMATION YOU ARE GOING TO SHIP.**  The first fitted run
   assigned clips, ran the contact fitter, and added cyclic extrapolation
   AFTERWARDS.  With `action_extrapolation = HOLD` every clip is frozen on its
   last pose past its own length, so the fitter scored 13 frames of statues,
   passed, and the looped result then closed `TG_tegnar_t1b` to **8 mm** on the
   heavy horse.  Cyclic is now applied inside `assign()`, in the same call.
2. **"NEW PAIRS ONLY" IS THE WRONG FILTER FOR A CONTACT TEST.**  That same 8 mm
   was invisible for one more run because the pair's BOXES already overlapped at
   rest, so a new-pairs-only candidate list never looked at it.  Boxes
   overlapping at rest says nothing about skins touching under a clip: test
   every overlapping pair.
3. **PUTTING BACK WHAT YOU BORROWED IS PART OF BEING IDEMPOTENT.**  `clear_mine()`
   deleted its own phase copies, and deleting an action clears it off its users -
   correct for the rigs this tool re-assigns, a silent disaster for the **32
   human rigs it does not own**, which the second `--apply` left with no action
   at all.  A phase copy `X__phNN` is by construction a copy of `X`, so the base
   clip is always the right restore.  Three consecutive runs now converge exactly:
   1334 objects / 783 meshes / 108 materials / 45 images / 145 actions / 83
   armatures, 24.827 MB.

### THE OFFSET SCHEME, and why it is mostly not a frame offset

**Blender 5.0 `AnimData` has no frame offset** - the RNA is `action`,
`action_slot`, `action_extrapolation`, `action_blend_type`, `action_influence`
and nothing else - and an NLA strip offset costs the active-action assignment the
review needs.  So:

* **desync comes from CLIP CHOICE first.**  A ladder ROW holds one verb FAMILY so
  the armour rungs stay comparable; the COLUMNS inside it draw different members
  of that family (`UD_sword_attack` / `_b` / `_c` / `_d`), which are 57 / 120 /
  83 / 48 frames long and therefore never beat together.  Zero bytes.
* **a real phase offset only where it is cheap.**  A copy is allowed at
  **<= 2000 keyframes**; 33 copies were made (19 of `HE_shoulder_idle` at 328
  keys, 6 of `HE_sword_prime`, 7 of the horse `Idle`, 1 of `LZ_shoulder_idle`).
  The shift is `key.co.x += n` with NO wrap and NO resample - with cyclic
  extrapolation that IS a phase offset, and wrapping would break the bezier
  handles at the seam while resampling would turn a 328-key sparse clip into a
  6560-key dense one.  `HE_sword_idle` (38 930 keys), `OR_sword_idle` (45 920)
  and `GB_spear_idle` (85 813) are over the ceiling and stay in phase; that is
  named in the report, not hidden.

### CLIPS REFUSED, each by a measurement

`UD/LZ/TG_death_*` root-drift **0.80-1.44 m** and loop seam **103-118 deg**;
`*_turn_left/right` seam exactly **90 deg** (a turn ENDS facing elsewhere, so
cycling it spins the figure out of its row); `*_sword_block` seam 67 deg, drift
0.123 m; `UD/TG_sword_attack_e` seam 63-67 deg; `OR_sword_attack_warcry` seam
77.7 deg (frames 1-18 are an intro beat).  Everything kept measures drift
<= 0.037 m and seam <= 2.98 deg.  **Every walk, run and march in the library is
in place (drift 0.000)**, which is why a marching block does not leave formation.

### HIS ORC CARRIAGE IS NOW DATA INSTEAD OF UNKEYED POSE

`PSXRig_orc` at y=16 x=0 held his hand-placed carriage as a POSE WITH NO ACTION -
the only BEFORE left in the file and, being unkeyed, the most volatile thing in
it.  Its 41 bones were written to
`production/orc_carriage_master_pose_backup.json` first, then keyed at frame 1
into `OR_carriage_master_hold`.  The figure still stands exactly as he placed it
and still reads as the held BEFORE; the pose now survives anything that
re-evaluates the rig.  `PSXRig_goblin` beside it keeps `HE_shoulder_idle_goblin`
and was not touched.

### DEDUPE: the 1/255 proof earned its keep

72 materials remapped onto the scene's own, 11 images remapped - and
`arm_hide.002` **REFUSED**, base colour off by **0.1248 (> 1/255)**, which is the
recorded per-race law arriving on its own: orc hide is L 56 against the goblin's
L 100 and merging by name would have retoned one race with the other's leather.
The image sweep is scoped to images THIS tool appended: an unscoped first version
took the file from 38 images to 27 by deduping eleven that were here before it
ran, and the ~13 MB of duplicate `human_units_sheet` copies (9 packed copies at
1.562 MB each, still 14 MB of the 24.8 MB file) is a recorded item for his eye,
not this pass's job.  Images in the saved file: **38 before, 38 after**.

### OPEN, FOR HIS EYE - measured, not fixed

1. **The older human cavalry clips do not key every bone, and the race layers do.**
   Clean-room (wipe every pose to identity, then evaluate): **18 of 141 rigs
   move**.  All 18 are human cavalry - `PSXRig_knight.001-.006`,
   `PSXRig_provincial_swords.001`, `PSXRig_archer.001` at **39-59 mm** on
   finger/toe-END bones, and the nine `horse_rig*` at **15-21 mm on Tail2**, which
   is a DEFORMING bone.  `CAV_BEAT_*_rider` and the horse `Idle` leave them
   unkeyed.  **The five race cavalry beats are clean** - the undead layer's
   "41/41 bones fully keyed" is exactly the invariant the human clips miss.  The
   `CR_human_*` unit inherits it because it plays those same clips; a clip nine
   other figures share was not rewritten in a staging pass.  The fix is to bake
   the missing channels into `CAV_BEAT_knight_arming_sword_rider` and the mount
   `Idle`.
2. **The lizard and Tegnar blocks are pitched too tight to animate.**  Staged for
   figures standing still: lizard 2.5 m columns / 2.0 m rows around a 1.63 m-deep
   figure with a 2.25 m spear, Tegnar 3.6 m columns / 2.0 m rows around a figure
   **2.99 m wide and 2.5 m deep**.  Three clips had to be demoted to fit
   (`LL_lizard_t3b` thrust -> walk, `TG_tegnar_t1b` sword-idle -> shoulder-idle,
   `tg_heavy_horse_rig` walk -> idle).  **3.0 m rows and 4.5 m columns** would let
   the full verb set play.  Not moved: the brief keeps the foot ladders where they
   are.
3. **`TG_sword_idle` yaws the figure 54 deg** (`pelvis_yaw_deg_frame0 -54.3715`,
   recorded 8/25).  That is what put the Tegnar into his own horse, and it is why
   a 3.6 m column pitch is not enough for it.
4. **`TG_tegnar_t1a` and `t1b` now both play `TG_shoulder_idle`, in phase** (t1b
   was demoted twice and the clip is 14 637 keys, over the copy ceiling).  It is
   the one visible lockstep pair in the field.
5. **The Tegnar rider is nearly as tall as his heavy horse** at 2.93 m - visible
   in the mounted rank close-up.  Stature is his ruling; flagged, not touched.
6. **The two horde ladder rows are 14-wide in exact phase** by decision, not
   accident: a tier ladder's job is comparing armour and that needs one pose.


# 2026-08-25 - THE FULL-RACE GLB + VAT EXPORT WAVE (67 new GLBs, 10 new VAT bins)

Tools: `tools/blender/units/export_targets.py` (NEW - the target table and its cap
gate), `export_glb.py`, `export_lib.py`, `bake_bone_vat.py`, `unit_lib.py`
(torso-pitch row re-cut).  Reports:
`assets/models/units/export/EXPORT_REPORT.json`, `.../vat/VAT_REPORT.json`,
`.../manifest.json` + `manifest_notes.json`.

**72 GLB rows exported and verified clean, 1872/1872 export gate rows, 0 fails.
12 VAT races baked, all shippable.  84/84 configs PASS the roster gate, 4482/4482
rows.  Every source blend byte-unchanged (sha256 re-checked against the config
re-point pass's own recorded inventory, not just within the run).**

| race | foot GLBs | mounted | manifest models | VAT bins |
|---|---|---|---|---|
| undead | 15 | 1 (`graveknight_t2`) | 16 | `undead`, `undead_cavalry` |
| lizardman | 9 | 2 (`raptor_rider_t2`, `_b`) | 11 | `lizardmen`, `lizard_cavalry` |
| horde (orc) | 14 | 1 (`tusker_t3`) | 15 | `horde`, `horde_cavalry` |
| horde (goblin) | 14 | 1 (`wolfride_t2`) | 15 | `goblin`, `goblin_cavalry` |
| tegnar | 9 (3 withheld) | 1 (`tegnar_tugan_t2`) | 7 | `tegnar`, `tegnar_cavalry` |
| human | unchanged, byte-identical | | 5 | `human`, `human_cavalry` (BOTH RE-BAKED, below) |

Manifest: **28 units, 69 models, 4 siege `engine_glb` rows** folded in from
`siege/human/SIEGE_EXPORT_REPORT.json`'s `manifest_patch` by the emitter.  Max
embedded image **204 KB** (limit 1 MB), max GLB 403 KB, tris 451-1582.

## THE DEFECT THAT WAS ALREADY SHIPPED: A VAT BAKE THAT DEPENDED ON CLIP ORDER

`unit_lib.pose_snapshot` has carried the warning since 8/24 - *"clearing
`animation_data.action` does NOT clear the pose"* - and the VAT baker did exactly
that between clips.  It matters because **a clip does not have to key every
bone**, measured: `HE_firearm_reload` and `HE_firearm_fire` key **28 of 41**;
`HE_sword_walk` / `HE_sword_idle` key 34; the human horse's `Idle` keys **19 of
28** and its `Walk` 17.  Every unkeyed bone baked whatever the PREVIOUS clip left
standing, alphabetically.

Re-baked from a restored snapshot the bins change: `human_vat.bin` on **5 clips,
140 of 1463 rows, worst matrix element 0.966** (about a metre of translation on
`HE_firearm_reload`); `human_cavalry_vat.bin` on **4 clips, 184 of 203 rows,
worst 0.060**.  `HE_shoulder_idle` and `HE_sword_prime` key all 41 bones and
still moved 0.17 / 0.16 - because keying a bone's ROTATION does not key its
LOCATION, so coverage has to be read per CHANNEL, not per bone.

**Both shipped human bins are replaced.**  The GLBs are untouched and were proved
so: re-exporting all five human targets produces files **bit-identical** to the
delivered ones (md5 per file), which is also the determinism proof for the whole
exporter.  Re-running `bake-all --apply` twice now yields 12/12 bit-identical
bins.

## THREE NUMBERS, BECAUSE THERE WERE THREE FAULTS WEARING ONE

The old gate had `vat_mm` (baked reconstruction vs the source depsgraph) and no
way to say WHY it breached.  It now measures the same thing three ways:

* `vat_mm`   - the handoff's headline.
* `exact_mm` - the identical reconstruction with FULL-PRECISION matrices computed
  live.  Whatever survives here was never the bake's to fix.
* `bake_mm`  - worst `|baked - exact|`.  **This is the bake's own fidelity and it
  is gated at 2 mm with no waiver of any kind.**

That split turned a 135 mm mystery into two named, evidenced causes in one run.

## CAVALRY RE-BIND: MEASURED, NAMED, AND NOT THIS WINDOW'S TO FIX

A merged cavalry GLB ships the assembly **at its evaluated rest** - the rider in
his seated pose (handoff 1, "the seat ships baked") and the mount with its IK
solved - so the VAT stores `pose * evaluated_rest^-1`, while the SOURCE mesh is
bound at the BONE rest.  On a one-influence vertex the two are identical.  On a
multi-influence vertex they are not: **a linear blend does not commute with a
change of bind pose.**

MEASURED, evaluated rest vs bone rest, worst bone per mount: human horse `Tail2`
**80.3 mm** / `BackLowLeg` 19.0, undead horse `FrontLowLeg.L` **21.1**, fen drake
**36.5**, dire wolf **24.6**, boar **34.2**, Tegnar heavy horse **19.0**.  *Every
mount in this project carries IK on all four low legs and it is ACTIVE at rest* -
no cavalry assembly anywhere is bound at its bone rest.  The rider adds his
seated pose on top, which is why the worst number in the wave is the Tegnar sabre
carry at **134.7 mm** on a 4-bone shoulder vertex (RightArm 0.40 / Spine2 0.25 /
RightShoulder 0.20 / Spine1 0.14) - his seated `RightArm` carries a uniform -1
scale, a point inversion, the largest possible departure from a bone rest.

Per-clip `exact_mm` across the six mounted races: human 2.6 - goblin 12.8 -
lizard 9.6 - orc 62.0 - undead 61.0 - tegnar 134.7 mm.

**The discriminator that makes the waiver rigorous, and it held on every waived
clip: ZERO single-bone vertices over the gate.**  A change of bind pose is
exactly invertible on a one-influence vertex, so a single-bone breach would be
proof of a different fault.  A waiver needs all three: `bake_mm` inside the gate,
no single-bone breach, and a named cause (`ik_chain` / `cavalry_rebind_*`).

The only exact fixes are to ship the assembly UNPOSED and let the VAT seat it -
forbidden in as many words by the 2026-08-25 brief ("the riders' seated pose is
IN the files, export must preserve it"), and it would invalidate the byte-proven
knight - or to re-skin every mount off its IK.  **Published, not decided.**

## THE IK CLOSURE WAS WRONG TWICE, AND THE SECOND TIME IS THE INTERESTING ONE

The documented cavalry-Death waiver has to name the bones that breach.  Version 1
held only CONSTRAINED bones and refused the human's own waiver, because the
vertices that breach are on `BackFoot.R`.  Version 2 added descendants and STILL
refused it: **on this donor rig the feet are not descendants of the legs.**  The
breadth-first walk puts `FrontFoot.R` at depth 1, right after `root` - they are
the IK TARGETS, parented to root, driving the legs rather than hanging off them.
The closure is now the constrained bone, its `chain_count` ancestors, the
constraint's subtarget, and the descendants of both ends.

## THE FORMAT ESCALATION THE BAKER PROMISED IN A COMMENT, FINALLY TRIGGERED

`TG_cav_idle_b` measured **2.413 mm of PURE BAKE ERROR** at RGBAHalf - half
carries ~4.9e-4 RELATIVE precision and a 2.9 m rider on a 1.6 m horse has
metre-long translation columns.  The baker now does what its own comment said:
half first, full float only where half cannot hold the gate, and it publishes the
choice.  `tegnar_cavalry` ships **RGBAFloat** (1.76 MB, bake error 0.0000 mm);
the other eleven stay half.  Total VAT payload 7.74 MB.

## TWO GATES RE-CUT, BOTH SO THAT HUMANS ARE BIT-UNCHANGED

1. **Torso pitch, per the brief.**  The absolute 30 deg convicted Caleb's own
   LOCKED orc carriage: `4_orc_bruiser` rest +10.78 -> `OR_sword_idle` mean
   +57.86, drift **47.08**.  The tolerance is NOT raised - the REFERENCE moves.
   `carriage_pitch_deg()` applies the race's approved master
   (`horde_carriage_delta.json`) to the rig in hand, conjugated with
   `horde_carriage.transfer_delta`'s own formula, and MEASURES what it adds:
   **+24.71 deg on the orc, +24.56 on the goblin** (its own rig, conjugated).
   Drift is then taken against whichever approved carriage the clip is nearer -
   rest, or rest plus his delta.  Orc **47.08 -> 22.37, PASS**.  Goblin 24.30 ->
   0.26.  A race with no master returns 0.0, which makes the arithmetic AND the
   row's printed text byte-identical to before: human, undead, lizard and Tegnar
   rows are unchanged to the digit.
2. **Origin at ground centre was scale-blind.**  Tegnar's ground footprint sits
   at y **-91.16 mm** - which is the human blueprint's own **-56.08 mm times
   1.6256 to five figures**.  Same figure, same stance, 1.63x larger, and a fixed
   60 mm tolerance failed it for being big.  The tolerance is now the same
   FRACTION of the figure: `0.06 m * armature_scale`.  Humans (1.0) unchanged;
   the goblin's tightens to 42 mm as its stance shrinks.

## THE UNDEAD HORSE WAS 437 mm OUT OF ITS OWN SLOT

Measured on the merged assembly: the `undead_horse` mesh sits **437.6 mm
forward** of its rig origin and **6.4 mm below z = 0** (the hoof sink
MOUNTS_README records as unfixable by any scalar).  The human horse measures
-0.7 / -0.7 mm and +0.02 mm, so this is that one derived blend.
`export_lib.ground_assembly()` puts every race cavalry assembly on the floor and
on its own centre line with a **rigid translation of the root armature**, and the
VAT bake applies the identical translation - which is safe, and is the only move
here that is: translate the root by `T` and every bone gets `D' = T D T^-1` while
the vertices become `T v`, so `D' v' = T (D v)` exactly.  Translating the MESH
alone is the version that silently breaks the VAT.  All six mounted rows now read
0.0 mm origin and 0.0 mm feet.

Two more measurement traps closed while doing it: the origin reference for a
mount is the **largest mesh on the mount rig**, not the first by name (the undead
horse comes with seven `tack_*` meshes and the first alphabetically is a saddle
BLANKET); and a mount's mesh set is read **off the blend**, not from a unit
config, because the undead rider wears no armour at all and one of the two drake
blends drops the pavise.

## HIS SEATED POSE IS CHECKED, NEVER WRITTEN

`apply_riding_pose` exists because the human knight's blend LOST the locked pose
on 8/22.  Writing it onto the five race riders would be a no-op if they are right
and a **silent repair** if they are not.  So `check_riding_pose` measures instead:
worst quaternion delta against `mounted_riding_pose.json` is **0.000000 on all
six riders**, rein elbow **125.2853** against his 125.2854, and anything over
1e-4 fails the export loudly.  The as-opened gate now lives inside the exporter.

## WHAT WENT IN THE MANIFEST, WHAT DID NOT, AND WHY

The manifest emitter used to write only when ALL targets ran and ALL passed -
which on a 72-row wave means one bad row silently deletes 71 good ones from the
game.  It now emits every PASSING row the merged report knows about and names
every hole in `manifest_notes`.  Per the roster window: *"the engine window wires
against honest partial manifests, never padded ones."*

* **Tier ceilings are gated BEFORE any geometry** from the regiment `.tres`
  files' own `equipment_tier_cap`.  24 unit ids, 0 violations.
* **3 GLBs withheld on purpose**: `tegnar_footband_t3[_b|_c]`.  The `.tres` caps
  footband at t2 while synthesis II-d says the t1-t3 foot bodies are its art and
  its own header says "cap 3 everywhere" - the decree disagrees with itself, and
  `resolve_leader` reads the cap off the manifest, so admitting t3 promotes his
  leaders into a tier the balance data forbids.  The GLBs ship; raising the cap is
  a one-line change and needs no re-export.
* **6 unit ids have no `<id>_regiment.tres`**, and five of them are PRE-EXISTING:
  `spearman` / `swordsman` / `sword_shield` / `archer` / `knight` have been in the
  shipped manifest since wave 1, and the roster's ids for those regiments are
  `vale9th` / `grtsword` / `keelers` / `xbow` / `knights`.
  **`UnitModelResolver.resolve("knights", 4)` returns "" today.**  Found by the
  new cap gate, reported, NOT silently re-keyed - re-keying breaks a delivery the
  engine has byte-proven.  The sixth is `undead_gibbet_risen`, emitted verbatim
  under the roster window's explicit 2026-08-25 ruling; synthesis II-a carries the
  same unit as `bandit`.
* **12 units have delivered art BELOW their balance cap** (`tier_coverage` in the
  notes).  `resolve()` has no clamp to the highest delivered tier and the sprite
  fallback is dead, so a REFITTED regiment resolves to "" and renders nothing.
  Published as data; not padded with another unit's art to hide it.

## MOUNTED CLIP KEYS, AND THE ONE COLLISION

Mounted clips publish as `<RACE>_cav_<verb>`, mapped at emit, source action names
untouched, each clip carrying its own `source_action` and `drives`
(`foot|mount|rider`) read off the action's OWN CHANNELS rather than its name.
Tegnar's published map (`tegnar_personality_report.json`
`handoff.manifest_keys_mounted`) gives `TG_cav_idle` to the RIDER's sabre carry,
and the mount has an `Idle` too - the rider clip keeps the plain name and the
mount's becomes **`TG_cav_mount_idle`**, recorded in `clip_key_collisions`.  An
action the mapper cannot classify FAILS the bake; nothing is dropped quietly.

`driver_for()` is not cosmetic: the first version played every clip on the mount,
and a rider clip assigned to the mount matches no bone at all - the rig stays at
rest and the bake records a horse standing still with nothing wrong on any gate.

## NEW PER-CLIP FIELDS, AND A STRIDE FIGURE THAT NEEDS RECONCILING

`pelvis_yaw_deg` (first-frame pelvis yaw vs that bone's rest facing, about world
up, zero = rest facing, positive = counter-clockwise seen from above, taken from
`pose*rest^-1` and projected flat so pitch and roll cannot leak in),
`pelvis_bone`, `drives`, `duration_s`, `implied_speed_mps`, `source_action`, and
`stride_m` on every LOCOMOTION clip.

The yaw instrument cross-checks against the Tegnar personality pass to **0.1
deg**: it reads `TG_sword_attack*` at -54.46 / -54.40 / -46.72 / -38.89 / -11.64
where that pass published -54.4 / -54.4 / -46.6 / -38.8 / -11.5 for the same
sources.  Two independent instruments, same answer.

**`UD_sword_walk` starts at +38.10 deg of pelvis yaw** and `UD_unarmed_walk` at
+37.35 - the undead shamble was authored with the pelvis turned a third of a
right angle off the rest facing.  Every other race's walk is within 7 deg.
Flagged for the engine, not touched.

**STRIDE READS ~1 % LOW AGAINST `unit_lib`, and both numbers are right.**  This
one samples at the BAKE fps (15) so a stride's extreme usually falls between two
samples; `foot_slide_report` walks every source frame.  Measured on the same
clips: `UD_sword_walk` 1032.6 here vs 1048.2 there (-1.5 %), `TG_sword_walk`
1382.3 vs 1398.1 (-1.1 %), `LZ_pole_walk` 1060.4 vs 1065.4 (-0.5 %),
`HE_sword_walk` 855.5 vs 864.2 (-1.0 %).  The VAT's figure is the distance the
BAKED ROWS actually cover, so it is the right one for playback rate; use
`unit_lib`'s when comparing a race against the human library.  Nothing was
retuned - Caleb's flat 1.6256 stands.

## ONE VAT PER RACE IS LEGAL, AND IT WAS MEASURED BEFORE IT WAS ASSUMED

Every armature in every race blend, bone order and rest signature: undead 7 rigs
`8c28697260c2` / `99df6d5fc38d`, lizard 3 rigs `5e73d53189d2` / `e7a92745be2a`
(45 bones), orc `0585327acea6` at scale 1.05, goblin `ad72a5d34d01` at 0.70,
tegnar `99df6d5fc38d` at 1.6256 - identical WITHIN each race, so one table serves
all of it.  The world rest differs only by each rig's roster-row `x_offset`, which
`infantry_state` zeroes.  Where a race has more than one rig the gate now runs on
a DIFFERENT rig from the bake ON PURPOSE (undead bakes on the skeleton and gates
on the barrow warden; lizard bakes on the spearman and gates on the sunscale) and
asserts the rest signatures match - the transfer measured, not asserted in prose.

## OPEN, FOR HIS EYE / THE ENGINE WINDOW

1. **The cavalry re-bind cost**, above: 2.6 to 134.7 mm depending on the mount,
   worst on the Tegnar sabre carry.  Fixable only by un-posing the assembly,
   which the brief forbids.
2. **`resolve()` has no clamp to the highest delivered tier**, and 12 units can
   be refitted past their art.  One `mini(tier, cap)` in the resolver closes it.
3. **The five human wave-1 unit ids resolve to no regiment.**
4. **`undead_gibbet_risen` vs `bandit`** - one line settles which id ships.
5. **`UD_sword_walk`'s 38 deg of authored pelvis yaw.**
6. **`tegnar_footband` caps at t2 but its t3 kit is built and exported.**


## Addendum, same night - THE TEGNAR t3 UN-WITHHOLDING AND TWO MORE HUMAN EXPORTS

The engine window raised `tegnar_footband_regiment.tres` `equipment_tier_cap`
2 -> 3 and confirmed two more human models.  Final state: **75 rows exported and
verified clean, 1950/1950 export gate rows, 0 fails; 30 units / 75 models / 4
siege `engine_glb` rows in the manifest; 13 VAT races.**  The five wave-1 human
GLBs are still byte-identical to the delivered files.

**A hardcoded flag would have needed a human to remember it.**  The Tegnar
withhold was `tier > 2`, typed.  It is now `tier > cap`, read from the `.tres` at
import time, so the cap change un-withheld all three t3 rows by itself - and a
cap change in the OTHER direction would re-withhold them just as quietly instead
of shipping an illegal promotion.  `tres_caps()` had to move above the table,
because the table now reads it.

**A manifest re-emit is a first-class command now** (`export_glb.py -- manifest
--apply`): re-runs the cap gate and rebuilds `manifest.json` +
`manifest_notes.json` from the EXPORT_REPORT on disk without opening a blend.
Re-exporting 75 meshes to flip one boolean would be the slow way to risk a
byte-proven delivery for nothing.  It re-resolves `withhold_from_manifest` from
the CURRENT table rather than trusting the stored row - the stored row records
what was true when the GLB was written, which is exactly what is no longer true.

**And the re-emit immediately lost a published fact, which is the lesson.**
`riding_pose_as_opened` / `_applied` came from module globals populated by
OPENING BLENDS, so a command that opens none silently dropped them from the
notes.  They are now rebuilt from `facts.riding_pose` in the report, with the
globals merged in only for rows predating the field.  **A report that is only
correct when the whole pipeline runs is not a report.**

### EVERY HUMAN CAVALRY BLEND IS STILL A-POSED, AND ALL FIVE BY THE SAME AMOUNT

Pre-verification before building anything, and it found the blocker the brief
predicted.  `human_cavalry`, `_archer`, `_provincial_swords`,
`_knight_arming_sword` and `_knight_lance` ALL read rein elbow **179.0845 deg**
against his signature 125.2854 - both arms straight out sideways - with worst
|dq| **0.828276** on `mixamorig:LeftForeArm`, *identical to six decimal places on
all five*, because all five were saved the day before he placed the pose.  That
is not a blocker, it is the documented knight path: `cavalry_state_auto` gained
`pose_mode="check"|"apply"`, the race blends keep "check" (measure, never write),
and the human blends get "apply" (repair on the COPY).  `road_wardens_t2`
exported at elbow 179.0838 -> **125.2853**, seat drift **0.000000 mm**.

### THE LIGHT HORSE NEEDED ITS OWN VAT, AND THE GATE PROVES IT RATHER THAN THE PROSE

`road_wardens` cannot borrow `human_cavalry`'s bin: a merged rig's rest IS the
seated assembly, and this is a different rider armature seated separately.
Measured - rest signature **4f7be7bd3939** against the knight's **1d5ea83c75aa**.
Its blend also carries **no `Charge`** (5 clips against the lance blend's 6).
`human_light_cavalry` ships RGBAHalf, 69 bones, worst VAT 2.630 mm on `HE_cav_death`
with the same `ik_chain` waiver the knight's Death carries (3 vertices, all
`BackFoot.R`), bake fidelity **0.515 mm**.  Grounded, unlike `human_cavalry`,
because there is no byte-proven artefact here to protect - measured shift
0.72 / 0.69 / -0.02 mm.

### A MODEL ID CAN HAVE A CEILING WITHOUT HAVING A REGIMENT

Neither new id is a regiment id, so each names the regiments whose cap BINDS it
and `check_caps` gates against the **minimum**:

* `crossbowman` <- `xbow` (Provincial Crossbows, t1/**2**).  `tier_ladder.py:87`
  gives `human_crossbowman` that exact ladder, both rungs exist, both ship
  (`_t1` from config 28, `_t2` from config 9).  All 13 clips its config names were
  already in the baked `human` VAT, so no re-bake.
* `road_wardens` <- `brdhrs` (Road-Wardens, t2/**2**) AND shared to `keelers`
  (Provincial Riders, t2/3).  **The manifest's art cap is a property of the MODEL
  and `resolve_leader` cannot tell two consumers apart**, so emitting t3 would be
  legal for keelers and an illegal promotion for every Road-Warden leader on the
  field.  Emitted at **t2**, the lower of the two; keelers' one-tier shortfall is
  published in `tier_coverage.road_wardens.consumers_above_delivered`.

**The kit is richer than the key**: `human_cavalry_provincial_swords.blend`
carries the **t3** provincial mail (mail shirt, both pauldrons, both bracers,
belt, helm, sword) because it was built from `16_human_provincial_swords`.
Measured, not assumed - a dedicated t2 kit would reconcile the two, and until
then the model reads one rung above its key.

Correction worth recording: `ROSTER_PLAN_2026-08-19.md` PART 4 gives
**Road-Wardens = `brdhrs`** (paid swords, light horse) and **`keelers` =
Provincial Riders** (provincial bloc, lance) - two different rows, one shared
model for now, which is the engine window's call and is recorded as theirs.

## 2026-08-25 · THE GIBBET FRAME — the undead engine, built entirely from donors, ON HOLD

Decree `war_room/siege_weapons_decree_2026-08-25.md` (UNDEAD) + `analysis/
siege_weapons_design.md`. Headless, Blender 5.0.1, factory startup. Tools:
`tools/blender/siege/{gibbet_spec,build_gibbet_frame,verify_gibbet_frame}.py`
+ `compose_gibbet_check.py`. Each stage re-runnable from an empty scene; the
verifier reads only what the builder wrote to disk.

**CALEB'S HOLD IS HONOURED IN THE TOOLS, not just in this note.** No GLB was
exported, `export/manifest.json` was not opened, and no `manifest_patch` block
exists anywhere in the two reports. `ud_units_sheet.png` was not written — flat
tones were chosen instead of sheet cells, which is what the brief permits for a
for-his-eye build. Outputs: `assets/models/siege/undead/gibbet_frame.blend`
(120 KB, compressed, `save_version = 0`, no `.blend1`) + two JSON reports +
`production/gibbet_frame_check.png`.

### THE NUMBERS
653 tris / 1,000 ceiling · 416 verts · 38 members · 3.30 x 2.90 x **5.65 m** ·
h/w 1.712 · base z exactly 0.0 · 5 materials · 0 images · 0 UV layers ·
0 loose verts · 0 non-manifold edges · 0 n-gons · 41 boundary edges, all
inherited from the four open-shell donors (sling cup rim, skull, two bones).

### DONORS — every member named, nothing procedural
| donor file | part | used as |
|---|---|---|
| `buildings_joined/gallows.glb` | 0.30x0.30x4.0 upright | the two posts |
| " | 2.50x0.20x0.20 crossbeam | head beam (the T-bar) + gibbet arm |
| " | 3.0x3.0x0.3 scaffold block | the two ground sills |
| " | 1.2x0.5x0.2 step | two cross sills + the pivot axle |
| " | 1.30x1.22x0.45 stair stringer | four knee braces |
| " | 0.052x0.06x1.80 rope | the hanging rope |
| " | 0.35x0.05x0.35 noose loop (64 tris) | the noose |
| `3d units/great_catapult.glb` | ThrowingArm | the one rigid throwing arm |
| " | Spoon.001 (56) | the sling cup |
| " | Projectile (36) | the loaded cairn shot |
| " | StopBar (Metal) | 16 iron members: bands, collars, the whole cage, arm strap |
| `undead_army/undead_army_units.blend` | `ud_gibbet_body` head island (56) | the head in the cage |
| " | its two upper-arm islands (22 / 17) | the decree's BONE STRUTS, at the beam |
| " | upper-arm island (22) | a long bone in the cage floor |

`gallows.glb` is fully vertex-split: weld at 1e-4 (228 tris unchanged, 312 verts
gone) and 14 real members fall out as loose parts. **It also carries DOUBLED
posts** — a 0.25 m box nested inside the 0.30 m box, twice. Take one. Members
are matched by bbox SIGNATURE, never by name; the names are import-order
artefacts and change between the split and welded states.

### REFERENCE, gathered before modelling
Sierra County Sheriff's Gallows 1885: **14.5 ft = 4.42 m**, 3.2 x 3.5 m plan ·
a gallows rebuilt 1886: **12x12 in posts (0.30 m)**, 11x9 in crossbeam ·
Gibbet of Montfaucon: 4-6 m · counterweight trebuchet: long:short **4:1 to 6:1**,
pivot must exceed short arm + the weight's depth. This build: 3.60 / 0.70 =
**5.14 : 1**, pivot 4.30 m vs 2.00 m of arm+cage. The gallows donor was chosen
BECAUSE it already sits inside the historic band.

### THE REGISTER (5 materials, flat tones)
`arm_bone` 134 · `arm_bone_grey` 104 · `arm_rag` 100 · **`ud_grave_timber` 82**
· `arm_rust_dark` 60. The four `arm_*` rgb values are copied BIT-IDENTICAL out
of `undead_army_units.blend`, so the engine and its crew are one palette by
construction. `ud_grave_timber` is the only new material: L 82.0 is the catapult
family's own `Wood_Main` value (measured 82.3) with the chroma pulled to
grey-brown, so the undead frame separates by HUE and by bone accents and does
not add the second dark step research sec 1.3 forbids. Bone brightest, nothing
non-bone over 104, one dark step at 60 — all three gated.

### THE SILHOUETTE CLAIM, MEASURED (17 of 18 gates)
T-ratio = widest bar in the top 40% / median trunk width (45-90% band).
| yaw (45 deg RTS tilt) | gibbet | horde Kazan | human gun |
|---|---|---|---|
| front | **2.09** | 0.98 | 1.53 |
| rear | **2.09** | 1.15 | 1.76 |
| three-quarter | **1.21** | 1.08 | 1.08 |
| side | **1.35** | 1.02 | 1.00 |
| flat front elevation | **2.14** | 0.87 | — |
| flat side elevation | **1.71** | 0.52 | — |
Worst pairwise IoU of any two silhouettes fitted into one 44 px box: **0.496**.
The one FAIL is `T_read_side` (1.35 against a 1.6 bar): at a dead-on side view
the head beam is edge-on. It is still the widest bar-over-trunk of the three at
that yaw, and the flat side elevation reads 1.71. The threshold was NOT moved.

**Rivals must come from `units/export/`, not from `3d units/`.** The horde
Kazan re-dress landed at 05:19 the same morning and scaled that catapult 2.4x
(0.594 -> 1.301 m). The first run of this comparison used the stock prop and was
about to publish "the horde engine is knee-high" about something already fixed.

### FOUR INSTRUMENTS/HABITS THAT LIED HERE
1. Donor mesh datablocks are freed by the next `read_factory_settings` /
   `open_mainfile`; the ReferenceError surfaces far from the cause. One session,
   `wm.append` for .blend donors, `use_fake_user=True`, then purge and ASSERT
   `bpy.data.materials` is empty before authoring `arm_bone` (or yours becomes
   `arm_bone.001` and the donor's silently wins).
2. `join()` leaves the object at the FIRST operand's location. A world-space
   shift written into local coords followed by `location=(0,0,0)` dropped the
   whole engine 2.645 m through the floor with no error. `transform_apply` FIRST.
3. Workbench MATERIAL / Solid viewport read `material.diffuse_color`, NOT the
   Principled node. Set both or every tone render is identical grey plastic.
   **`siege/horde/stonehurler` has this today** — it renders pale in any
   Workbench MATERIAL shot; harmless in Godot, misleading in a check sheet.
4. `tilt_deg = 0` in a `(tilt, 0, yaw)` camera is a PLAN view. An elevation is
   90. And a "top 15% of the mask" bar metric is meaningless under a tilted
   camera, because the farthest feature projects highest.

### PIL IS NOT IN THIS BLENDER
`blender.exe` 5.0.1 here has numpy but **no PIL** — `verify_human_siege.py`'s
`from PIL import Image` cannot ever have run inside Blender. Check sheets are
composed by `compose_gibbet_check.py` under the SYSTEM interpreter, which has
PIL 12.2.0. The Blender half writes tiles + JSON only.

### OPEN, FOR HIS EYE
1. **Height.** 5.65 m = 3.32 crewmen = 146 px at the register, against the
   shipping horde engine's 33.7 px and the human gun's 22.0 px — 4.3x and 6.7x.
   Real counterweight trebuchets are that much bigger than a field gun; the
   brief asked for "~2 stories". His call, not mine.
2. **The projecting gibbet arm** (12 tris). Measured: it changes the T-ratio at
   NO yaw and changes the side silhouette not at all. What it does is put a mast
   above the crossbeam at the RTS tilt, so the engine reads as a CROSS rather
   than a bare T — and it is what the noose hangs from. Rendered both ways in
   panel 5 of the check sheet.
3. **No wheels, no cart.** The design analysis says "on a cart"; wheels widen
   the base and pull the silhouette toward the human carriage read, so this is
   sill-founded. One word from him puts a cart under it.
4. **No sheet cells were painted.** If this ever ships it needs a UV pass —
   the untextured-asset material contract emits no UVs, which is the same open
   item the four human engines carry.
