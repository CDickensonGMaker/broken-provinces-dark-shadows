# RECON zombie asset survey — measured, 2026-08-18

Read-only headless survey. `blender.exe --background <file> --python <script>`, Blender 5.0.1.
Nothing was written to, saved over, or opened in the live session. Source file untouched.

Files surveyed:
- `C:\Users\caleb\RECONgame\assets\zombies\characters\zombies.blend` (28 MB, 2026-08-06)
- `D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\human_empire\human_empire_units.blend`
- `D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\undead_army\undead_army_units.blend`
- RECON tooling: `tools/make_zombies.py`, `tools/export_zombies.py`, `tools/make_zombie_atlas.py`,
  `scripts/visuals/zombie_dresser.gd`, `scripts/visuals/zombie_randomizer.gd`,
  `scripts/combat/gib_system.gd`, `assets/zombies/characters/zombie_manifest.json`

---

## VERDICT 1 — the hybrid: there is nothing to build. It is already one body.

**The RECON zombie body and the BP human unit body are the same 263 vertices, bit-identical.**

I assembled all 8 `zed_cult_body_*` pieces into world space and compared the point set against
`he_spearman_body` from the BP human blend:

| | verts | polys | loops | tris | vgroups | X span | Z range |
|---|---|---|---|---|---|---|---|
| `zed_*` body (8 pieces assembled) | 263 | 262 | 958 | 434 | 34 | 1.6111 | −0.0001 → 1.7999 |
| BP `he_spearman_body` | 263 | 262 | 958 | 434 | 34 | 1.6111 | −0.0001 → 1.7999 |
| BP `ud_skeleton_body` | 263 | 262 | 958 | 434 | 34 | 1.6111 | −0.0001 → 1.8219 |

- **zed vs BP spearman: 263 / 263 vertices match exactly** (sorted point sets equal; nearest-neighbour
  distance 0.00000 for every vertex). Not "similar" — identical.
- BP's `ud_skeleton_body` is the same donor with a race treatment applied: after removing its 1.5 m
  lineup X offset, 104 of 263 verts are untouched, 149 moved >5 mm, max deviation **95 mm**.
- Both rigs: `PSXRig` family, **41 bones, `mixamorig:` COLON naming**, 34 deform vertex groups,
  7 leaf bones carrying no group (`HeadTop_End`, `Left/RightHandThumb4`, `Left/RightHandIndex4`,
  `Left/RightToe_End`). Object scale 1.0.
- Both descend from the same source: `C:\Users\caleb\RECONgame\assets\us\characters\us_base_v3.blend`.
  BP's own `UNIT_BUILD_RECIPE.md` names it as the donor; RECON's `make_zombies.py` clones it too.

### What is shareable, and what must fork

| Layer | Verdict |
|---|---|
| **Rig (41-bone PSXRig)** | **SHARED, already.** Same bones, same names, same rest transforms. Any Mixamo clip retargets to both with no bone map. |
| **Body topology / vertex data** | **SHARED, bit-identical.** A hybrid "dead humanoid" needs no new mesh — it is this mesh. |
| **8-piece gib split + 8 gore caps** | **SHARED and free to BP.** The split is a name/parenting arrangement over the same 263 verts; carrying it costs 42 extra tris (the caps). BP can ignore it (joined draw) and still have it available the day undead need to come apart. |
| **Skinning weights** | **SHARED.** 34 groups, sums exactly 1.0000 min and max, 0 unweighted verts, 0 orphan groups, on all 96 meshes. Zero defects measured. |
| **UV layout — body** | **MUST FORK.** The zombie body UVs are the US grunt's fatigue layout sampling per-variant cloth/skin tiles. BP's units sample cell rects of `human_units_sheet` / `ud_units_sheet` (1228×819). Different sheets, different islands. Nothing to reuse. |
| **UV layout — head** | **SHARED IN SHAPE.** The head island sits inside one cell of a 10×7 atlas and the dresser slides `uv1_offset` by (col/10, row/7). BP could adopt the identical trick against a BP face sheet with zero UV work. |
| **Face atlas image (70 zombie faces)** | **DIRECTLY USABLE for BP ghouls/revenants/risen-flesh.** Not for bare skulls. See §9. |
| **Clothing silhouette** | **MUST FORK.** Modern hospital gowns, scrubs, guard uniforms, plaid. Nothing medieval. The garment shape is not modelled anyway — it is texture on the grunt's fitted body plus a hem/scale tweak that lives in `make_zombies.py`, not in this file. |
| **Proportions** | **NO FORK NEEDED.** 1.7055 m standing height measured, scale 1.0. Same as US grunt (1.706) and same as BP's unit. |
| **Gore-cap texture** | Useful to BP if undead ever gib — a real painted wound cross-section (10,420 colours). |
| **Rig stance / pose channels** | 34 non-identity pose channels carry a hunched, arms-forward stance (see render). BP wants REST==POSE==T-pose per `UNIT_BUILD_RECIPE.md` §1 — **clear the channels on arrival**. |
| **Undead animation** | **SHARED — but it is not in this .blend.** 19 `zombie_*.fbx` clips (+ `stumble_hit`, `wounded_crawl`) sit in `RECONgame/assets/shared/mixamo_clips/` and retarget to the same 41-bone rig with no bone map. The blend's own 438 actions are US soldier locomotion and overlap the zombie set by **zero**. See §5. |

**Practical consequence.** A shared "dead humanoid" donor is a naming and material decision, not a
modelling job. The only genuinely new work for a BP undead regiment is: a BP-side UV rebuild by
facing classification (BP's own recipe §2.5), a face-sheet decision, and — if BP wants dismemberment —
carrying the 8 pieces + 8 caps across, which is a copy, not a build.

---

## VERDICT 2 — re-export readiness: YES, but NOT from `zombies.blend`

`zombies.blend` is **not** the source the 12 missing GLBs came from. The real source chain survives
intact and is reproducible from scratch.

### The real chain (all parts present on disk today)

```
assets/us/characters/us_base_v3.blend        67 MB, 2026-08-04   PRESENT
  -> tools/make_zombies.py                   13 KB, 2026-08-05   PRESENT
       writes 12x assets/zombies/characters/zed_*.blend          ** MISSING (deleted) **
       writes assets/zombies/characters/zombie_manifest.json     PRESENT, 12 units
  -> tools/export_zombies.py                 3.9 KB, 2026-08-05  PRESENT
       writes 12x zed_*.glb                                      ** MISSING (deleted) **
assets/zombies/characters/zombie_face_atlas_v1.png  1.28 MB      PRESENT
tools/make_zombie_atlas.py                                       PRESENT
```

**Two commands rebuild all 12 GLBs:**

```
blender -b -P tools/make_zombies.py        # rebuilds the 12 per-unit .blend
blender -b -P tools/export_zombies.py      # rebuilds the 12 .glb
```

I did **not** run either (survey job, read-only). What I verified: both scripts exist and are
readable, `us_base_v3.blend` and the atlas exist at the paths `recon_paths.py` resolves, and the
manifest already lists exactly the 12 unit names the 12 orphaned `.import` sidecars expect
(`zed_{patient,staff,security,farmer,cult,rotted}` and each `_b`).

### The BARE-NAME trap — where it does and does not apply

- **In the `make_zombies.py` chain it does NOT bite.** That chain clones `us_base_v3.blend`, which
  already carries bare `grunt_head` / `grunt_forearm_l` / `cap_head` etc., and neither script renames
  anything. `gib_system.gd`'s `find_child()` lookups (`grunt_head`, `cap_head`, `grunt_forearm_l`…)
  resolve. Bone lookups are `mixamorig_Neck` with an underscore because Godot sanitises the `:` out
  of `mixamorig:Neck` on import — the in-blend colon form is correct and must not be "fixed".
- **In `zombies.blend` it bites hard.** Actual in-file names, measured:

  | gib contract wants | `zombies.blend` has |
  |---|---|
  | `grunt_head` | `zed_cult_body_head` |
  | `grunt_forearm_l` | `zed_cult_body_forearm_l` |
  | `grunt_leg_r` | `zed_cult_body_leg_r` |
  | `cap_head` | `zed_cult_cap_head` |
  | `PSXRig` | `ZedRig_cult` |

  Every one prefixed per variant. Exporting this file without a rename pass gives 12 zombies that
  **silently never gib**.

### Three further blockers if anyone tries to export `zombies.blend` directly

1. `export_zombies.py` does `bpy.data.objects["PSXRig"]` → **KeyError**. The rigs are `ZedRig_*`.
2. Its `_body_bbox()` only measures meshes ending `_joined`. **`zombies.blend` contains no joined
   body at all** — the man is drawn as 8 split pieces. It would print `NO BODY MESH - skipped`.
3. It globs `zed_*.blend` in `ZOMBIE_DIR`; `zombies.blend` does not match that pattern.

**Recommendation: rebuild from `make_zombies.py`. Treat `zombies.blend` as a separate artefact.**
It is the only copy of a distinct 2026-08-06 consolidation pass (six archetypes, one rig each, one
file — per the skill's §6 "all variants of a family in ONE .blend"), not a stale duplicate of the
export chain. Two earlier naming schemes are recorded in
`RECONgame/production/zed_cult_rename_log.json` and `zed_all_rename_log.json`
(`ZedRig_cult_01..11`, `zed_cult_01_cap_forearm_l`) — a **third** scheme again, so this family has
been renamed at least twice. Do not assume any one log describes `zombies.blend`.

---

## 1. Inventory

**102 objects total. 6 armatures + 96 meshes. No empties, no cameras, no lights, no stray
`Icosphere`. Zero collections — every object sits directly in the Scene Collection.**

Six characters, one rig each, laid out along world X:

| Character | Rig | Rig X | Meshes | Body pieces | Caps | `head_frag_*` |
|---|---|---|---|---|---|---|
| cult | `ZedRig_cult` | 0.0 | 16 | 8 | 8 | 0 |
| patient | `ZedRig_patient` | 2.5 | 16 | 8 | 8 | 0 |
| staff | `ZedRig_staff` | 5.0 | 16 | 8 | 8 | 0 |
| security | `ZedRig_security` | 7.5 | 16 | 8 | 8 | 0 |
| farmer | `ZedRig_farmer` | 10.0 | 16 | 8 | 8 | 0 |
| rotted | `ZedRig_rotted` | 12.5 | 16 | 8 | 8 | 0 |

**Six complete characters — not twelve.** The `_b` dye-lot variants that make up the other six GLBs
are defined only in `make_zombies.py`'s `_VARIANTS` table and do not exist in this file in any form
(no `_b` objects, no `_b` materials, no `_b` images). Their textures survive on disk as orphans.

Naming: `zed_<variant>_body_{head,torso,uparm_l,uparm_r,forearm_l,forearm_r,leg_l,leg_r}` and
`zed_<variant>_cap_{head,torso,uparm_l,uparm_r,forearm_l,forearm_r,leg_l,leg_r}`. All 96 meshes are
parented to their rig and carry an armature modifier.

---

## 2. Per character — fingerprint and visibility

Body totals, **identical for all six**:

| | verts | polys | loops | tris |
|---|---|---|---|---|
| 8 body pieces | 263 | 262 | 958 | **434** |
| 8 gore caps | 66 | 12 | 66 | **42** |
| **character total** | **329** | **274** | **1024** | **476** |

Per-piece (identical across all six variants — **vertex hashes are bit-identical, verified with an
MD5 over per-index coordinates, not span comparison**):

| piece | v | p | l | tris | vgroups |
|---|---|---|---|---|---|
| head | 33 | 30 | 116 | 56 | 34 |
| torso | 67 | 61 | 231 | 109 | 34 |
| uparm_l | 13 | 13 | 43 | 17 | 34 |
| uparm_r | 17 | 18 | 58 | 22 | 34 |
| forearm_l | 27 | 33 | 114 | 48 | 34 |
| forearm_r | 26 | 31 | 108 | 46 | 34 |
| leg_l | 44 | 40 | 150 | 70 | 34 |
| leg_r | 36 | 36 | 138 | 66 | 34 |
| cap_head | 8 | 1 | 8 | 6 | 1 |
| cap_torso | 29 | 4 | 29 | 21 | 34 |
| cap_uparm_l | 9 | 2 | 9 | 5 | 1 |
| cap_uparm_r / cap_leg_l / cap_leg_r / cap_forearm_l | 4 | 1 | 4 | 2 | 1 |
| cap_forearm_r | 4 | 1 | 4 | 2 | **34** |

No n-gons. Standing height measured from evaluated meshes: **1.7055 m** (Z 0.0118 → 1.7173),
matching the US grunt's 1.706 and the ruled scale-1.0 stature.

### FAILURE MODE 9 check — the file FAILS it, in an unusual way

| | expected healthy | measured |
|---|---|---|
| joined body visible | 1 / 1 | **0 / 0 — there is no joined body** |
| split `grunt_*` hidden | 0 / 8 visible | **8 / 8 visible** |
| `cap_*` hidden | 0 / 8 visible | **8 / 8 visible** |
| `head_frag_*` hidden | 0 / 7 visible | 0 / 0 — none present |

All 96 meshes have `hide_viewport = False` and `hide_get() = False`. The six *armature objects* carry
`hide_viewport = True` (display only; the meshes still evaluate).

**This is not simply the recovered-from-GLB signature.** With no joined body present, drawing the 8
split pieces is the only way this file can render a man — that part is intentional. **The caps are
the defect.** I rendered it to confirm rather than infer: the gore caps show as bright red wedges at
both shoulders and at the neck on every intact character, and the neck cap protrudes above the
collar. Renders (scratchpad, not shown to Caleb):
`zed_lineup_front.png`, `zed_lineup_back.png`, `zed_cult_head.png`.

Also visible in the head render: **the sides and back of the skull are solid black.** The head island
sits in one atlas cell and the non-face polygons sample that cell's black background — the known
donor issue (the grunt always wore a helmet; BP's recipe §2.3 records the same defect and its fix).

---

## 3. Rigs

All six identical:

| property | value |
|---|---|
| bones | **41** |
| naming | **`mixamorig:` COLON** (`mixamorig:Hips`, `mixamorig:LeftForeArm`, …) |
| `pose_position` | **`POSE`** on all six |
| non-identity pose channels | **34 posed / 7 identity** — exactly the expected split; the 7 are the leaf bones |
| object scale | 1.0, 1.0, 1.0 |
| object rotation | identity |
| assigned action | **None** on all six (the stance lives in raw pose channels, unkeyed) |

**Same PSXRig family as BP's units** — `PSXRig_spearman` and `PSXRig_skeleton` are also 41 bones,
colon naming, scale 1.0. The one difference: BP's rigs sit at **0 posed channels (clean T-pose)**;
these carry a 34-channel hunched stance. The rendered silhouette is a good zombie shamble idle
(knees bent, torso pitched forward, arms raised in front) — worth keeping as a reference pose, but
it must be cleared for a BP unit per `UNIT_BUILD_RECIPE.md` §1.

**Warning: the stance is unkeyed.** It exists only as live pose-channel values in this one file. If
anything evaluates or reloads that rig without keying it first, the stance is gone and there is no
second copy.

---

## 4. Materials and textures

14 materials, 14 images. **Every image is BOTH packed and present on disk** — no packed-only orphans
(FAILURE MODE 6 clean). 12 point at absolute paths in `RECONgame\assets\zombies\characters\`; two
(`zombie_face_atlas_v1.png`, `zed_rotted_recovered_gore_tex.png`) use `//` relative paths that also
resolve. All texture nodes are on `Closest` interpolation, as the PSX register requires.

| image | dims | bytes | used by |
|---|---|---|---|
| **`zombie_face_atlas_v1.png`** | 960×896 | **1,314,776 — OVER THE 1 MB LAW** | `zed_face_mat` (all 6 heads) |
| `zed_farmer_zed_farmer_cloth_tex.png` | 512×512 | 282,781 | farmer torso/legs/uparms |
| `zed_cult_cloth_tex.png` | 512×512 | 282,397 | cult |
| `zed_patient_zed_patient_cloth_tex.png` | 512×512 | 264,502 | patient |
| `zed_security_zed_security_cloth_tex.png` | 512×512 | 259,704 | security |
| `zed_rotted_zed_rotted_cloth_tex.png` | 512×512 | 251,658 | rotted |
| `zed_staff_zed_staff_cloth_tex.png` | 512×512 | 250,491 | staff |
| `zed_rotted_recovered_gore_tex.png` | 128×128 | 28,415 | **`gore_cap_mat` — all 48 caps** |
| `zed_*_skin_tex.png` (6) | 128×128 | 17,020–18,083 | forearms (hands/exposed flesh) |

Material layout per character: `zed_<v>_cloth_mat` (torso, both uparms, both legs), `zed_<v>_skin_mat`
(both forearms), `zed_face_mat` (head — shared by all six), `gore_cap_mat` (all caps — shared).
One material per surface class, no `.001` collisions anywhere.

### Texture budget law

**One violation: `zombie_face_atlas_v1.png` at 1.28 MB.** It is shared by all six heads, so every GLB
exported from this file — or from the `make_zombies.py` chain, which packs the same sheet — carries
its own 1.28 MB copy. Twelve GLBs = **15.8 MB of duplicated face sheet**. Halving it to 480×448
(48×64 per face cell, still generous for PSX) brings it to ~330 KB. Do it in the source, or run
`python tools/shrink_oversized_textures.py --apply` after export.

### 49 orphan PNGs on disk (~19 MB)

63 PNGs sit in `assets/zombies/characters/`; the blend references 14. The other 49 are unpack residue
from the deleted 12-GLB build — including **12 separate 1.28 MB copies of the face atlas**
(`zed_cult_zombie_face_atlas_v1.png`, `zed_cult_b_zombie_face_atlas_v1.png`, …), 12 copies of a
green canvas swatch (`*_recovered_canvas_od.png`, 256×256, referenced by nothing), and the 12 `_b`
cloth/skin tiles whose materials no longer exist anywhere. They are git-tracked. Cleanup candidate
for RECON, not urgent.

---

## 5. Animations — nothing zombie-specific

**438 actions. Zero are zombie motion.**

They are the US grunt library at **73 unique names × 6 duplicate copies** (`walk_backward`,
`walk_backward.001` … `.005` — one copy per variant, dragged in by whatever duplicated the rigs).
Breakdown by keyword: walk 102, run 60, idle 54, death 36, plus cover/crouch/sneak/turn sets
(`cover_sneak_left`, `cover_to_stand`, `crouched_sneaking_right`, `crouching_turn_90_left`,
`death_crouching_headshot_front`, `death_from_back_headshot`, `idle_aiming_fixed`…).

**No shamble, no lunge, no rise, no crawl, no bite, no claw, no feed, no stagger, no stumble.**
Searched all 20 terms; zero hits.

No action is assigned to any rig. This confirms `make_zombies.py`'s design note: zombies were meant to
animate from the shared `anim_library`, and the header comment says these clips "hitchhike" from the
donor — BP's own recipe already lists "strip the 73 hitchhiking actions" as an arrival step.

**Nothing in this .blend helps a BP undead regiment animate.** The 6× duplication is also pure file
bloat — a meaningful slice of the 28 MB.

### Cross-reference against RECON's shared clip folder — the useful clips are NOT in the blend

`C:\Users\caleb\RECONgame\assets\shared\mixamo_clips\` holds **62 `.fbx` clips, of which 19 are named
`zombie_*`** (counted, with byte sizes):

| clip | bytes | clip | bytes |
|---|---|---|---|
| `zombie_idle.fbx` | 349,632 | `zombie_attack.fbx` | 324,096 |
| `zombie_idle_b.fbx` | 427,536 | `zombie_crawl.fbx` | 446,480 |
| `zombie_idle_c.fbx` | 378,320 | `zombie_walk.fbx` | 384,688 |
| `zombie_idle_d.fbx` | 344,848 | `zombie_run.fbx` | 185,648 |
| `zombie_idle_e.fbx` | 395,600 | `zombie_turn.fbx` | 321,072 |
| `zombie_scratch_idle.fbx` | 386,752 | `zombie_stumbling.fbx` | 379,216 |
| `zombie_stand_up.fbx` | 489,536 | `zombie_reaction_hit.fbx` | 285,440 |
| `zombie_stand_up_b.fbx` | 368,416 | `zombie_death.fbx` | 357,472 |
| `zombie_stand_up_c.fbx` | 478,944 | `zombie_dying.fbx` | 384,800 |
| | | `zombie_agonizing.fbx` | 690,416 |

Two further clips in the same folder are undead-usable without being named `zombie_*`:
**`stumble_hit.fbx`** and **`wounded_crawl.fbx`** — that is almost certainly the sibling agent's
count of 21.

**The blend adds nothing to that set. The overlap is zero.** All 73 unique actions inside
`zombies.blend` are US grunt soldier locomotion (cover sneak, crouch turns, aimed idles, headshot
deaths); not one is a zombie clip, and not one of the 19 FBX clips is present in the blend.

The rise/shamble/lunge motion BP's undead want already exists as FBX on disk and retargets straight
onto the shared 41-bone `mixamorig:` rig with no bone map — the same rig BP's `PSXRig_spearman` and
`PSXRig_skeleton` use. The three `zombie_stand_up*` clips map directly to a BP "rise from the ground"
summon beat; five `zombie_idle*` plus `zombie_scratch_idle` give a regiment enough idle variety not to
read as a spawner; `zombie_attack` / `walk` / `run` / `turn` / `reaction_hit` / `death` cover a full
RTS unit state machine.

**Action for BP: take the 19 (21) FBX clips from `assets/shared/mixamo_clips/`. Ignore the blend's
438 actions entirely — and strip them on any transplant, per `UNIT_BUILD_RECIPE.md` §1.**

---

## 6. Skinning health — clean, no defects

Measured across all 96 skinned meshes:

- **Weight sums: minimum 1.00000, maximum 1.00000** on every mesh.
- **Unweighted vertices: 0** across all 96.
- **Vertex groups with no matching bone: 0** across all 96.
- Two consistent patterns and nothing else: 60 meshes with 34 groups (the 8 body pieces + `cap_torso`
  + `cap_forearm_r` per character), 36 meshes with 1 group (the remaining rigid caps).
- 7 bones carry no vertex group on any mesh — the leaf bones (`HeadTop_End`, `Left/RightHandThumb4`,
  `Left/RightHandIndex4`, `Left/RightToe_End`). Correct, and it matches BP's 34-group body exactly.

The one oddity: `cap_forearm_r` carries 34 groups where its five siblings carry 1. Weights still sum
to 1.0 and nothing is unweighted, so it is cosmetic asymmetry, not a defect — worth a note, not a fix.

**This is the healthiest part of the asset. Preserve it verbatim on any transplant.**

---

## 7. Re-export readiness

Covered in VERDICT 2 above. Summary answers:

- **Can the 12 GLBs be restored?** Yes — `make_zombies.py` then `export_zombies.py`. Everything they
  read is on disk. Not attempted here.
- **What would need to happen?** Nothing but running them, plus the texture-budget shrink afterwards.
- **In-file naming?** `zombies.blend` is prefixed (`zed_cult_body_head`, `ZedRig_cult`) and would
  need a rename pass to bare `grunt_*` / `cap_*` / `PSXRig`. The `make_zombies.py` chain is already
  bare-named and needs no rename.
- **Anything else the restore should verify?** After export, confirm per GLB: `grunt_head` and
  `cap_head` resolve by bare name, bone `mixamorig_Neck` exists post-Godot-import, no embedded image
  over 1 MB, and the split/cap donors are hidden (a GLB round-trip turns them all back on).

---

## 8. Hybrid assessment

Answered in VERDICT 1. The short form:

**Shared already, at zero cost:** the rig (41 bones, colon naming), the 263-vertex body (bit-identical),
the 34-group skinning, the 8-piece gib split, the 8 gore caps, the standing height, the head-island-in-
one-atlas-cell trick.

**Must fork:** body UV islands (RECON grunt-fatigue layout vs BP's `*_units_sheet` cell rects),
clothing/kit, face sheet content, and the rig stance (RECON carries a 34-channel shamble; BP wants
identity T-pose).

**Not a modelling job.** A "dead humanoid serving both" is the mesh BP already ships as
`he_spearman_body` / `ud_skeleton_body`, plus RECON's split/cap arrangement over the same vertices.
The build work is UVs and textures, both of which fork anyway.

**One caution.** BP's `ud_skeleton_body` has already diverged from the shared donor by up to 95 mm
(149 of 263 verts moved). If a single shared donor is the goal, decide now whether the skeletal
treatment lives in the donor or as a per-race pass on top of it — otherwise the RECON/BP split
becomes a third fingerprint, which is exactly the 2026-08-08 VC/NVA divergence repeating.

---

## 9. Gore and rot textures — what is actually usable

I opened each and measured mean / standard deviation / unique colour count.

| texture | dims | mean RGB | stddev | unique colours | what it actually is | use for BP undead? |
|---|---|---|---|---|---|---|
| `zombie_face_atlas_v1.png` | 960×896 | (26,23,17) | 31/27/23 | **54,956** | **10×7 = 70 painted faces, ~96×128 each.** Rows 0–4 (50): fresh dead — grey-brown flesh, sunken eyes, blood runs from mouth and nose, torn cheeks with exposed bone, matted hair, open jaws. Rows 5–6 (20): advanced decay — desaturated green-grey, mummified, hair mostly gone, hollow orbits. | **YES — the single most valuable asset here.** Rows 5–6 are already the palette for BP revenants/ghouls. Rows 0–4 suit fresher risen. Not for bare skulls. Shrink before shipping. |
| `zed_rotted_recovered_gore_tex.png` | 128×128 | (76,27,29) | 42/27/27 | **10,420** | A 5×5 grid of circular **wound cross-sections** — dark red muscle with pale marbled fat/bone. Genuinely painted. | **YES if BP undead ever dismember.** A ready-made severed-limb interior. Only 28 KB. |
| `zed_*_cloth_tex.png` ×6 | 512×512 | see below | ~11 | **40** | Mottled dyed-fabric noise plus a few thin scratch lines. **No pockets, no seams, no folds, no painted detail.** | **NO.** This is the FAILURE MODE 8 flat-fill signature, measured: stddev ~11 and 40 unique colours on 512×512. Palette reference only. |
| `zed_*_skin_tex.png` ×6 | 128×128 | see below | 9–33 | **28** | Flat flesh noise with a couple of dark blemish dots. | **Mostly no** — except `zed_rotted`'s, which is the only necrotic one (mean 112,118,84 green-grey, stddev 19/33/28). |
| `zed_*_recovered_canvas_od.png` ×12 | 256×256 | (77,89,48) | 4/5/3 | 68 | Plain OD-green canvas weave. Referenced by nothing. | **NO.** Orphan. |

Cloth means (LINEAR-ish sRGB): cult (57,23,23) dark oxblood robe · farmer (117,89,49) tan homespun ·
patient (195,196,190) off-white gown · rotted (62,68,50) drab olive rags · security (44,52,39) near-
black uniform · staff (209,213,205) white coat.

Skin means: cult (148,126,108) · farmer (178,138,98) · patient (205,190,175) · **rotted (112,118,84)** ·
security (158,130,106) · staff (196,170,148).

**Defect worth reporting to RECON:** five of six characters have **living flesh tones** on the exposed
hands, contradicting `make_zombies.py`'s stated `SKIN_DEAD = (0.30, 0.30, 0.25)` necrotic grey-green.
Only `zed_rotted` is actually dead-coloured. A rotted face on a living man's hands is visible at
gameplay range.

**Bottom line for a BP decay palette:** take the face atlas and the gore-cap sheet. Leave the cloth
and skin tiles — they carry no painted information a BP artist would want, and BP's own sheets
(1228×819 `ud_units_sheet`) already do that job better.

---

## Ledger — what this survey learned

- **A split-piece body with no joined mesh is a legitimate architecture, and the FAILURE MODE 9 check
  reads it as broken.** The check must be `joined visible OR split visible, never both` — plus caps
  always hidden. Here the caps being visible was the real defect and the split-count alone would have
  buried it under a false positive.
- **`zombies.blend` is not what its name implies.** It is a third, hand-made naming scheme, unrelated
  to the `make_zombies.py` export chain that produced the missing GLBs. A file named after a family
  is not necessarily that family's source — check for the builder script before assuming a `.blend`
  is irreplaceable.
- **A 40-unique-colour count on a 512×512 is the flat-fill tell, and it is cheap to measure.** PIL
  `getcolors()` + `ImageStat.stddev` takes one line and catches FAILURE MODE 8 before a render does.
- **Blender 5.0.1 EEVEE enum is `BLENDER_EEVEE`, not `BLENDER_EEVEE_NEXT`** (that name was 4.2–4.5).
- **World-space point dumps need the object's lineup offset removed before comparison.** Comparing
  `ud_skeleton_body` to `he_spearman_body` in raw world space reported a 1.5 m median deviation and
  looked like total divergence; it was a lineup X offset, and the real deviation is 95 mm max.
