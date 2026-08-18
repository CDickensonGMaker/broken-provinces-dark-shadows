# REVIEW LINEUP — six infantry + two mounts

**Look at `D:\Projects\BP_RTS_Dark_Shadows\production\review_lineup.png`.** It is a fresh
Workbench render (2200×760, textured, sun + shadows) of `REVIEW_LINEUP.blend`, made
2026-08-18 18:2x from the **current** race blends — after the torso rebuild, the UV sync,
the `hd_units_sheet` patch relocation, the crown fix, the tusk enlargement and the bone-spear
trim. Every earlier lineup image predates at least one of those.

Caleb's live Blender window is open on this same file, framed three-quarter front, solid
shading with textures, overlays off, nothing selected, armatures hidden so only shipping
geometry reads.

`REVIEW_LINEUP.blend` is an **appended snapshot**, never a source. The race blends are the
truth; rebuild the snapshot after any change rather than editing it.

## The row — left to right, 1.8 m apart, feet at z = 0, all facing −Y

| # | Figure | Tris (with gear) | Armature scale | Standing height | Texture sheet | Weapon | Open item |
|---|---|---|---|---|---|---|---|
| 1 | human spearman | **608** (434 body + 124 helm + 50 spear) | 1.00 | 1.800 m | `human_units_sheet.png` 1228×819 | spear **2.250 m** | kettle hat vs the sheet's nasal helms is a taste call |
| 2 | half-rotted revenant | **518** (434 + 84 sword) | 1.00 | 1.799 m | `ud_units_sheet.png` 1228×819 | rusted sword **0.959 m** | reads very close to the skeleton at row distance |
| 3 | skeleton warrior | **518** (434 + 84 sword) | 1.00 | 1.799 m | `ud_units_sheet.png` 1228×819 | rusted sword **0.959 m** | waist-pinch taste call (below) |
| 4 | orc bruiser | **524** (434 + 84 choppa + 6 tusks) | **1.05** | 1.871 m | `hd_units_sheet.png` **1228×903** | choppa **0.836 m** | darkest figure of the six (L 139.3) |
| 5 | goblin spearman | **544** (434 + 26 face + 84 spear) | **0.70** | 1.324 m | `gb_units_sheet.png` | crude spear **2.050 m** | spear is 1.55× his height (human's is 1.25×) — see below |
| 6 | lizardman spearman | **577** (434 + 24 snout + 35 tail + 84 spear) | 1.00 | 1.800 m | `lz_units_sheet.png` 1228×1024 | bone spear **2.250 m** | 45 bones (tail chain) |

Body is 434 tris on every race — the shared blueprint, counts invariant (263 verts / 262 polys /
958 loops / 34 vgroups). The scale spread (1.05 orc / 1.00 line / 0.70 goblin) is deliberate and
is preserved in the lineup; do not normalise it.

### Mounts, placed behind the row

| Mount | Tris | Height | Atlas | Position |
|---|---|---|---|---|
| horse | **690** | 1.945 m | `mount_atlas` (packed) | x −2.4, y +5.2 |
| undead horse | **690** | 1.780 m | `mount_atlas` variant | x +3.6, y +5.2 |

Both were reworked from a CC0 Quaternius donor; the skeletal read on the undead one is carried by
geometry plus alpha-clipped rib slots, not by texture alone.

### Weapon attachment — measured, not assumed

Every weapon is bone-parented to `mixamorig:RightHand` by the matrix technique
(`UNIT_BUILD_RECIPE.md` §2 — `bpy.ops.object.parent_set` poll-fails over the MCP bridge).
Surface distance from the hand-bone head to the weapon mesh, `closest_point_on_mesh` in the
weapon's local space:

| weapon | distance to hand |
|---|---|
| human spear | 13 mm |
| lizard bone spear | 11 mm |
| goblin crude spear | 5 mm |
| skeleton / revenant rusted sword | 14 mm |
| orc choppa | 73 mm nearest vertex (haft passes the palm) |

(The old "hand-to-shaft-axis 0.0000 m" metric and the "27.6 mm median-XY" metric measure
different things; this surface-distance figure is the one to keep.)

## Armour

`D:\Projects\Asset COllector\armor\` exists (5 tiers × 4 races, `bp_armor.blend`, `exports\`,
`manifest.json`, `fit_report.json`). **Nothing is fitted or attached in this lineup** — the row
shows bare units so the body work is what gets judged. Armour is a separate review.

## OPEN — for Caleb's eye

1. **Undead torso is now a taste call.** It passes every skeletal number (midline leads the
   flanks by +25.0 mm upper / +20.0 mm lower, widest thorax ring at 32.5 % of the band, upper
   chest 73.9 % of max, waist 0.088, pelvis/thorax 1.082). But a hard waist pinch under a flared
   pelvis can still read *hourglass* front-on. If it does to you, the lever is a shallower waist
   (waist/thorax 0.314 → 0.35), trading away some of the skeletal double-flare. One line.
2. **Head sides are horizontally banded** on the skull and the orc — the head UV islands carry
   the front and the top, so the sides stretch. Needs a head pass that projects the side of the
   cranium as its own island.
3. **Undead body-texel contrast is 2.29:1**; the bone reference wants ≥ 5:1. It still reads at
   44 px, so this is a "could be better", not a defect.
4. **Texture budget.** All four race sheets are 1.85–2.11 MB. Nothing exports to GLB yet, but
   every one of them blocks a GLB export under the ≤ 1 MB embedded-image law the day one exists.
5. **`assets\models\units\textures\` is a stale mirror** of the ud/human sheets — different bytes
   from `assets\textures\units\`. Only `hd_units_sheet.png` was synced; the rest needs
   reconciling before anything reads from the wrong copy.
6. **Undead-horse head is a gaunt skull rather than a bare cranium**, and mount atlas rows 5/6/7
   (wolf / boar / drake) are composed but have never been rendered on a mesh.
7. **Goblin proportions, new observation from this lineup.** The goblin stands 1.324 m (0.70
   armature scale) but carries a 2.050 m crude spear — 1.55× his height, where the human's spear
   is 1.25× his. Either that is the intended comedic/skirmisher read or the spear wants trimming
   to ~1.7 m. The goblin was still being built headless when this lineup was assembled; treat its
   numbers as of 18:16.
8. **Revenant vs skeleton legibility.** At row distance the two undead read as near-identical
   silhouettes — the revenant's rot is in limbs and hips and its torso is deliberately the
   skeleton's shape. If they need to be told apart on a battlefield, the difference has to move
   into the silhouette (hanging flesh, a rag, an asymmetric limb), not the texture.

Resolved since the previous version of this file: the `hd_units_sheet.png` orc-face-patch-inside-
the-lizard-atlas defect (canvas extended to 903 px, patch relocated, orc UVs translated by the
same delta, orc renders pixel-identical); the lizard bone spear length (2.570 → 2.250 m); the
skeleton/revenant crown diamond; the orc tusk size; and the 70 degenerate UV polys in the
`he_spearman_body` copies inside the undead, horde and lizardman blends (all synced to 0).
