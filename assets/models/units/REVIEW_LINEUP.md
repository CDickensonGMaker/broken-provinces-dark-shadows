# REVIEW LINEUP — all five units together

`REVIEW_LINEUP.blend` beside this file. Durable render:
`D:\Projects\BP_RTS_Dark_Shadows\production\review_lineup.png`

Everything here is an **appended copy**. No source blend was moved or modified to build it.
The file is rebuilt by re-running the append script — do not hand-edit it, edit the race
blends and rebuild.

Row runs left to right, 1.5 m apart, all facing −Y, **every figure's feet measured at
z = −0.000**. Both mounts stand behind the row at y = +2.6.

## The row

| # | Figure | Tris | Armature scale | Texture sheet | Weapon | Rig |
|---|---|---|---|---|---|---|
| 1 | human spearman | **608** | 1.00 | `human_units_sheet.png` 1228×819 | `human/spear.glb` (50 tris, 2.25 m) | 41 bones |
| 2 | half-rotted revenant | **518** | 1.00 | `ud_units_sheet.png` 1228×819 | `undead/rusted_sword.glb` (84) | 41 bones |
| 3 | skeleton warrior | **518** | 1.00 | `ud_units_sheet.png` 1228×819 | `undead/rusted_sword.glb` (84) | 41 bones |
| 4 | orc bruiser | **524** | **1.05** | `hd_units_sheet.png` 1228×819 | `horde/choppa.glb` (84) | 41 bones |
| 5 | lizardman spearman | **577** | 1.00 | `lz_units_sheet.png` **1228×1024** | `lizard/bone_spear.glb` (84, 2.57 m) | **45 bones** (41 + 4 tail) |

Breakdown: body is **434 tris on every race** (the shared blueprint). Additions are
human helm 124 · orc tusks 6 · lizard snout 24 + tail 35.

Mounts: `horse` **796 tris** / `mount_atlas_horse` 256×512 · `undead_horse` **796 tris** /
`mount_atlas_undead` 256×512. Both 28-bone rigs, rider seat at (0.000, +0.071, +1.513).

Every weapon's grip was fitted by measurement, not by eye: **hand-to-weapon-axis distance is
0.0000 m on all five**.

## OPEN ITEMS FOR CALEB'S EYE

Carried forward from earlier builds:

1. **Human's forearms and hands are still one flat orange texel.** Measured: 92 polys on the
   human body carry degenerate single-pixel UVs. Most visible defect in the row — his bare
   arms read as smooth plastic against his textured tunic. (The lizardman's equivalent 92 were
   fixed; the human's were left alone so his file stays untouched.)
2. **Orc tusk size** — 6 tris, currently very small; barely reads at RTS distance.
3. **Skeleton crown diamond.**
4. **Horse head slightly bovine.**
5. **Undead-horse rib chevron at the neck** — the zig-zag reads as banding rather than ribs.

## FIXED THIS SESSION (all three were the same defect class)

All three heads failed for one reason: **a frontal portrait cell stretched over a 3D skull by
bbox-fit, instead of features placed where they belong.** All three were fixed the same way —
classify head polys by POLYGON NORMAL, then project each group planar onto the part of the
cell that feature actually occupies.

- **Lizardman face** — the first pass projected the whole frontal atlas cell over the
  crocodilian wedge and smeared into nothing. Rebuilt as feature islands in a purpose-made
  head layout: laterally-placed gold slit eye high on the skull, a mouth line running the
  **full length** of the wedge's side, nostrils at the tip, belly scutes under the jaw, crest
  fan on the skull top. Now legible from side, 3/4 and at RTS distance.
- **Orc eyes** — root cause found and it was not a weak cell. `hd_units_sheet.png` carries the
  **LIZARD** face atlas, not the orc one, plus a hand-pasted orc patch that straddled two
  atlas rows, so the eyes never landed on front-facing geometry. Caleb was right that the
  right faces already exist: the ORC & GOBLIN 100-face atlas in `other armies textures.png`.
  All 90 cells were ranked by measured eye contrast; **r5c3 won** (face p85 minus eye p10 =
  89.4, eye floor 2.4 — near-black sockets). It was pasted in at 2×, level-stretched
  (mean 33.6 → 68.9 with the sockets held at 1.6), and **recoloured to his measured skin tone**
  (arms are 60/72/38 green; the face was tan) per the tone-match law. Ears, brow, sockets and
  tusks now read at RTS distance.
- **Undead skull** — also not a weak cell; `ud_units_sheet.png`'s cell is an excellent classic
  skull with black sockets, nasal cavity and teeth. The island was stretched into horizontal
  bands so the sockets smeared into a stripe. Re-projected by facing. **Head size** also
  brought down: both undead heads measured **1.117 W / 1.153 D / 1.108 H** versus the human;
  scaled by 0.91 about the neck joint to land at **1.008–1.05**, letting the shrunken neck
  carry the ratio. Applied identically to skeleton and revenant so the undead line stays
  consistent. Both still 263/262/958/34.

## Still open

6. **Bone spear is 2.57 m** against the recipe's 2.25 m convention — armory asset, unedited.
7. **Sheet sizes**: four race sheets at 1.88–2.15 MB each. Over the 1 MB texture-budget law
   if any of these ever export to GLB. Debt is shared across all four races, not new here.
8. **Weapons bring their own materials** (`wpn_*`), so an armed figure is 2–4 materials, not 1.
9. **`hd_units_sheet.png` still carries the lizard face atlas** rather than the orc one. The
   orc's own head no longer depends on it, but any future horde unit that reaches for a face
   cell on that sheet will get a lizard. Worth a clean rebuild of that sheet.
10. Lizardman front-on: the snout is foreshortened and the wedge does not show — inherent to
    the view, not a defect.

## Scene notes

- Rigs, lights, camera and the glTF `Icosphere` bone-display furniture are hidden, so the
  viewport shows only the shipping set.
- No `.00x` name collisions. Two genuine near-duplicates were caught and handled: the two
  mount materials were briefly merged by a base-colour test that ignored their image nodes —
  which would have put the live horse's hide on the undead horse — and are now split as
  `mount_mat_horse` / `mount_mat_undead`.
- Ground plane and a single sun key so it renders sanely in Workbench/solid shading.
