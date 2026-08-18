# INFANTRY REVIEW — all five units

**Look at `D:\Projects\BP_RTS_Dark_Shadows\production\infantry_check.png` first.**
Front row, three-quarter row, then the same five figures at 96 / 64 / 44 px — the
squint test. It is rendered from each race's **current** blend by
`tools\blender\units\render_infantry_check.py`; re-run that after any change
rather than trusting an older image.

`REVIEW_LINEUP.blend` beside this file is an **appended snapshot** and is now
stale — it predates the torso, value, UV and gear work below. Rebuild it from
the race blends before using it for anything.

## The row

| # | Figure | Tris | Armature scale | Texture sheet | Weapon | Rig |
|---|---|---|---|---|---|---|
| 1 | human spearman | **608** | 1.00 | `human_units_sheet.png` 1228×819 | spear, 2.25 m | 41 bones |
| 2 | skeleton warrior | **518** | 1.00 | `ud_units_sheet.png` 1228×819 | rusted sword (84) | 41 bones |
| 3 | half-rotted revenant | **518** | 1.00 | `ud_units_sheet.png` 1228×819 | rusted sword (84) | 41 bones |
| 4 | orc bruiser | **524** | **1.05** | `hd_units_sheet.png` **1228×903** | choppa (84) | 41 bones |
| 5 | lizardman spearman | **577** | 1.00 | `lz_units_sheet.png` 1228×1024 | bone spear, **2.25 m** | **45 bones** |

Body is 434 tris on every race (the shared blueprint). Additions: human helm 124 ·
orc tusks 6 · lizard snout 24 + tail 35.

**All five pass the full gate suite** — 95 checks, `ROSTER GATE: PASS`:

```
blender -b --factory-startup --python tools\blender\units\build_unit.py -- gates-all
```

## What changed in this pass

### The undead torso — "boobs, not rib cages" (Caleb)

Measured on `ud_skeleton_body`, body space, before → after:

| quantity | before | after | gate |
|---|---|---|---|
| front midline vs flanks, upper chest | **−5.1 mm** (flanks ahead of the sternum) | **+25.0 mm** | ≥ 0 |
| front midline vs flanks, lower chest | +3.4 mm | **+20.0 mm** | ≥ 0 |
| widest thorax ring, height up the band | **74.9 %** | **32.5 %** | 25 ± 10 % |
| upper chest width | 0.3091 (100 % of max — widest at the top) | **0.2070** (73.9 %) | ≤ 90 % |
| waist width | 0.1038 | **0.0880** | waist/thorax ≤ 0.35 → **0.314** |
| pelvis / thorax | 1.019 | **1.082** | 1.00–1.15 |
| D/W at the widest ring | 0.764 | **0.707** | 0.70 ± 0.10 |

Two off-centre forward maxima *is* the breast read. The fix pulls the flanking
chest verts **back** so the sternum leads, inverts the taper so the ribcage is
widest low, and deepens the waist pinch — ribcage bulge → waist pinch → pelvis
flare, the double flare a living body does not have because flesh fills it.
Applied identically to the skeleton and the revenant (the revenant's rot is in
its limbs and hips, so its torso and the skeleton's are deliberately the same
shape). 32 verts moved, max 71.2 mm. Fingerprint and UV hash unchanged.

The targets are **absolute body-space coordinates**, so re-running the builder
cannot double-pinch the waist.

### Value

Body-texel luminance, area-weighted, head polys excluded, measured on the image
**packed in the blend**:

| figure | mean | spread | frac below L40 |
|---|---|---|---|
| human spearman (benchmark) | 152.0 | 159.1 | 0.054 |
| skeleton warrior | 156.1 | 130.7 | 0.000 |
| revenant | 160.0 | 130.1 | 0.000 |
| orc bruiser | **139.3** | 115.8 | 0.000 |
| lizardman | 152.4 | 121.1 | 0.028 |

No figure collapses to a featureless silhouette at 44 px. The orc is the darkest
of the five and the one to watch.

### Other fixes

* **The human's forearm UV rebuild had landed in one file only.** The
  `he_spearman_body` copies inside the undead, horde and lizardman blends still
  carried **70 degenerate polys each**; all three are now synced (248 loops
  updated per file, 0 degenerate). This is the RECON VC/NVA divergence class and
  `gates-all` now catches it.
* **The orc face patch is off the lizard face atlas.** `hd_units_sheet.png` is the
  full three-army master and its lizard atlas had an orc face pasted at 2× across
  cells (40–119, 584–635), plus an orphan one-cell paste at (134–170, 555–577)
  that nothing sampled. The canvas was **extended 819 → 903 px** (the lizard-sheet
  precedent: extend, never re-flow), the patch moved to y 828, the lizard cells
  restored, and the orc's face UVs translated by exactly the same delta — the orc
  renders **pixel-identical** before and after. The orc's own face atlas is the
  right third of that sheet, x 820–1210, y 484–700.
* **Skeleton crown diamond fixed.** The 6 upward-facing skull polys were sampling
  the seam at the top of the pasted skull cell; re-projected by polygon normal
  onto the smooth cranium at (56, 594)–(70, 601). Both undead heads.
* **Orc tusks enlarged** — 1.75× longer, 1.9× thicker. They now read at 96 px.
* **Bone spear trimmed 2.570 → 2.250 m** to the armory convention, scaled along
  its own axis about the grip so no XY coordinate moved (verified: the world XY
  of all 148 verts is bit-identical before and after).

## OPEN — for Caleb's eye

1. **The undead torso silhouette is a judgement call.** It now meets every
   measured skeletal target, but a hard waist pinch under a flared pelvis reads
   *hourglass* in a front silhouette. If it still reads female to you, the lever
   is a **shallower waist** (raise waist/thorax from 0.314 toward 0.35) at the
   cost of the skeletal double-flare. Say which you want and it is a one-line
   change.
2. **Head sides are horizontally banded** on the skull and the orc — the head UV
   islands carry the front and top well and the side is stretched bands. Visible
   in the side views of both. Next head pass should classify and project the
   side of the cranium as its own island.
3. **Undead sheet contrast.** The value lift raised the mean but compressed the
   contrast ratio to 2.29:1 on body texels; the skeleton craft reference wants
   ≥ 5:1 for bone that must survive a shrink. It reads at 44 px today, so this is
   a "could be better", not a defect.
4. **Texture budget.** All four race sheets are 1.85–2.11 MB. Nothing exports to
   GLB yet so it is advisory, but every one of them blocks a GLB export the day
   one exists. `gates-all` warns now and blocks the moment a config sets
   `"exports_glb": true`.
5. **Grip metric disagreement.** The earlier lineup reported hand-to-weapon-axis
   0.0000 m on all five. Measuring the hand bone midpoint against the shaft's
   median XY gives **27.6 mm** on the bone spear. Unchanged by the trim — but the
   two measurements are not measuring the same thing and one of them should be
   retired.
6. Horse head slightly bovine; undead-horse rib chevron at the neck. Mounts are
   another agent's.
