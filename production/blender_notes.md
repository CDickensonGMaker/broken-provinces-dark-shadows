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
