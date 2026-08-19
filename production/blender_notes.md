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
