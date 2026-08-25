# D1 — TECHNICAL DIRECTOR ANALYSIS: 3D SOLDIERS ON THE BATTLEFIELD (2026-08-24)

Caleb's ruling: "i want 3d models in the game" + mid-council reaffirmation "i want this to be a
3d rts game". D1 is decided: **3D is the game, not a mode. Sprites are dead.** This analysis is
HOW, with numbers. It replaces the renderer row of the 8/24 synthesis risk register (§IV) and
kills the M3–M5 turntable bridge of EA_SCOPE_AUDIT_2026-08-19.

Everything below was measured against the tree as it stands: `sprite_formation.gd` (1,833 lines),
`regiment.gd`, `archive/units/`, `assets/models/units/` + REVIEW_LINEUP.md, the 85 unit-tier
configs in `tools/blender/units/configs/`, `battle_system/ai/spatial_hash.gd`, `project.godot`.

---

## 0. THE FACTS THE ARCHITECTURE MUST FIT

| fact | number | source |
|---|---|---|
| body mesh, all five races | 434 tris / 263 verts / 958 loops / 34 vgroups, bit-identical vhash | REVIEW_LINEUP.md, human README §1 |
| armed man | 518–895 tris (spearman 608, sword&shield 895 worst) | human README §0 |
| rig | shared 41-bone PSXRig, `mixamorig:` names; lizardman 45 (tail +4) | REVIEW_LINEUP.md |
| clips | shared datablocks across race blends; Mixamo library (~50; 23 FBX in `assets/anim/mixamo/`) | tree |
| unit-tier variants | **85 configs** = build_unit.py JSON, one blend object set each; NO unit GLB exported yet | configs/ glob, models glob |
| scale spread | goblin 0.70 · human 1.00 · orc 1.05 · Tegnar 1.6256 — on the ARMATURE OBJECT, clips at human baseline | REVIEW_LINEUP, race decree |
| mounts | horse/undead horse 690 tris, own rig; wolf/boar/drake/heavy horse queued | REVIEW_LINEUP |
| battle scale | regiments 8–40 men, up to 40v40 regiments → **3,200 men worst case** | brief |
| texture law | ≤1 MB embedded per GLB; sheets already shrunk to 0.028–0.16 MB | human README §5–6 |
| current renderer | `SpriteFormation` MultiMesh quads — atlases RETIRED 8/24, **units render as NOTHING today** | synthesis §IV |
| engine | `project.godot` declares `config/features=("4.7", "Forward Plus")` — **NOT 4.6 as briefed; flag to Arbiter** | project.godot:19 |
| acceptance instrument | the 44 px read (RTS camera puts a man at ~44 px) | race decree, README renders |

The last two rows matter most: the game currently draws no soldiers at all, so migration cannot
break a working renderer — the floor is zero; and at 44 px on screen, per-man fidelity demands
are low and per-man COUNT demands are high. That combination points at exactly one architecture.

---

## 1. THE ALTERNATIVES, PRICED AT 3,000 MEN

### (c) Pure Skeleton3D + AnimationPlayer per man — DIES. The math:

- 3,000 × (Node3D + MeshInstance3D + Skeleton3D + AnimationPlayer) = **12,000 scene nodes**.
- Bone pose evaluation: 3,000 players × 41 bones × TRS interp ≈ 123,000 bone solves/frame.
  At an optimistic 150–250 ns/bone in C++ that is **18–31 ms/frame of animation CPU alone** —
  the entire 16.6 ms budget, twice, before one order is processed.
- Skinned meshes cannot instance-batch: **3,000 draw calls** ≈ 3–6 ms render-thread CPU.
- Aggressive culling does not save it: the RTS camera at max zoom legitimately frames the whole
  field; culling helps the best case and does nothing for the case that ships refunds.
- This is exactly the archived system (`archive/units/soldier.gd` = Node3D + find-AnimationPlayer
  + play per man; `soldier_block.gd` = the cube placeholder). **Salvage verdict: the INTERFACE
  vocabulary (play_animation/die/get_available_animations) is fine, the architecture is the one
  the 8/1 refactor archived for cause. Rebuild, don't restore.** Nothing else in `archive/units/`
  earns a second life.

### (a) Baked bone-animation-texture crowd on MultiMeshInstance3D — THE RECOMMENDATION

One MultiMesh per regiment (the shape the codebase already has), animation sampled in the vertex
shader from a baked texture, per-instance custom data driving clip/phase/tint.

**Per-bone bake beats per-vertex bake, decisively — compute both:**

| | per-BONE texture | per-VERTEX texture |
|---|---|---|
| texels/frame | 41 bones × 3 (3×4 matrix as 3 RGBA texels) = 123 (pad 48 bones → 144) | ~800 render-verts × 2 (pos+normal) = 1,600 |
| sharing | **one texture for EVERY unit on the shared rig** (clips are shared datablocks; the mesh differs, the rig doesn't) | one bake **per unit-tier mesh** × 85 configs |
| size, ~300 baked frames (≈10 clips @ 15 fps) | 256×512 RGBA16F = **0.5–1 MB total, whole army** | 1600×300 × 85 ≈ **326 MB. Dead on arrival** |
| race scales | free — clips at human baseline, goblin 0.70 / Tegnar 1.6256 ride the instance transform (the §C3 stride_scale law's twin) | re-bake per scale |
| GPU cost/vertex | 4 influences × 3 texelFetch = 12 fetches + blend | 2–4 fetches |

3,200 men × ~800 verts × 12 fetches ≈ 31M coherent texelFetches — cache-friendly, **~1–2 ms GPU
on a mid-range card**. Triangles: 3,200 × ~700 avg = **2.2 M tris**, trivial raster load at RTS
view. Draw calls: 80 regiment crowds + ~10 corpse pools + 1 gib pool + banners ≈ **~120** — noise
for Forward+. Instance buffers: 3,200 × 80 B (xform 48 + COLOR 16 + CUSTOM 16) = 256 KB.

Realistic camera: at combat zoom the frustum holds ~10–20 regiments ≈ 400–800 men (~0.5 ms);
the 2.2 M-tri figure is the max-zoom-out worst case and it still fits.

Bone padding: bake at a **48-bone padded layout** so the 41-bone humanoids and the 45-bone
lizardman share one texture format (144 texels → 256-wide). Mount rig gets its own texture, same
format. Two textures total until the mount family grows.

**Two costs to name (no free lunch):**
1. **Shadow passes multiply vertex work.** A DirectionalLight with 4 cascades re-runs the VAT
   vertex shader up to 4×. Mitigation: 2 cascades for battle scenes, and/or shadow-pass uses the
   decimated LOD mesh. Sprites had `cast_shadow OFF`; 3D men casting real shadows is a visible
   upgrade Caleb gets for one measured cost.
2. **No blending between clips** — a VAT clip switch is a cut, softened by per-instance phase
   offsets and a 2-frame shader crossfade (sample old clip + new clip, lerp over 0.15 s; costs a
   second set of fetches only during the fade). At 44 px this is invisible; it is priced anyway.

### (b) Hybrid — real Skeleton3D for nearest N, VAT beyond — NOT FOR V1

Cost: a promotion/demotion pool (~60 skeleton men), pop-swap artifacts, and **two pipelines that
must agree forever** (AnimationPlayer clips AND the bake — every clip edit done twice, every
drift a visible seam). Benefit at this game's camera: none — the camera never gets closer than
the 44 px band; there is no "nearest N" that a player can distinguish from the VAT crowd.
Verdict: **door stays open for free** (the GLB export contract below keeps skeleton + clips in
the file, so a cinematic/zoom mode can add the skeleton tier later), **build nothing now**.

### (d) The impostor question (Caleb: "but we need the sprites for LOD reasons too?")

Answer: **not as a hand-authored atlas, and probably not at all — but the rung is specified and
gated, not dismissed.**

- The cost impostors would save is vertex work at max zoom-out: 2.2 M tris → 4 verts/man. But at
  max zoom a man is <15 px; alpha-discarded quads at that density cost overdraw fill that claws
  back much of the saving, and the VAT worst case is already ~1–2 ms.
- The cheaper LOD rung comes FIRST and is nearly free: **a decimated ~250-tri mesh swap per
  formation** — `MultiMesh.mesh` swapped when the existing `_lod_level` timer (already in
  sprite_formation.gd, ported forward) passes 150 m. One mesh per unit-tier from the same export
  script (Blender decimate on the export copy), one line of GDScript. That cuts the worst case
  to ~0.8 M tris before any impostor exists.
- **If ever built, impostors are AUTO-GENERATED**: a Godot tool scene renders each unit-tier GLB
  at 4–8 yaws × 1 pitch into a small atlas as a build byproduct — never the old 13-frame
  hand-fed contract, no Blender turntable, no animation frames (extreme-zoom men don't need
  walk cycles, they need presence). ~0.5–1 day of tooling when triggered.
- **THE MEASUREMENT GATE (write it in the bench, not in anyone's memory):** in the 40v40 bench
  scene at maximum zoom-out on Caleb's GPU, if the crowd draw's GPU time
  (`RenderingServer.viewport_get_measured_render_time_gpu` + frame profiler) exceeds **4 ms**
  with the decimated-LOD rung active, the impostor tier gets built. Below 4 ms it does not
  exist. Default expectation at these budgets: it never triggers.

**RECOMMENDATION: (a) bone-VAT MultiMesh crowd, decimated-mesh far LOD, impostor tier gated
behind the 4 ms measurement, hybrid skeleton tier deferred indefinitely.**

---

## 2. THE PIPELINE

### 2.1 Export contract (Blender side — build_unit.py grows one subcommand)

`build_unit.py -- export-glb <cfg>` per unit-tier config, writing
`assets/models/units/export/<race>/<unit_id>_t<tier>[<variant>].glb`:

- **Export from a TEMP COPY, never the source objects** (glTF-exporter-mutates-source-mesh trap,
  and the 263/262/958/34 fingerprint law forbids touching the body). In the copy: apply armature-
  object scale into the export transform, JOIN body + helm + armour pieces + weapon into ONE
  mesh (bone-parented rigid gear becomes 1.0-weight skinning to its parent bone — same
  deformation, now instanceable), triangulate, keep the shrunk race sheet embedded (0.03–0.16 MB
  — passes the ≤1 MB law with 6× headroom).
- Contents: merged skinned mesh + the 48-slot-padded skeleton + NO animation tracks (clips ship
  in the bake, not in 85 GLBs). One `<unit_id>.glb` per tier rung — **the §B5 reserved key
  `<unit_id>_t<tier>` IS the filename**; RegimentData resolves it, falls back to `_t1`, and
  tier −1 hits the §B1 push_error gate.
- Also emitted per unit-tier: the ~250-tri decimated LOD mesh as a second mesh in the same GLB
  (`_lod1` suffix object).
- Gate rows (new, in the existing gate system): tri count within config budget · exactly one
  image ≤1 MB · vgroup names match the padded bone layout · scale applied (object scale == 1.0
  in file) · GLB loads and skins in the bench scene without error.

### 2.2 The bake (one script, one output for the whole army)

`tools/blender/units/bake_bone_vat.py` — opens the clip source (clips are shared datablocks; the
library lives once), samples each battlefield clip at **15 fps** (walk/run at 20 fps for foot
contact), writes each frame's 48 bone **skinning matrices (pose × inverse-bind, object space)**
as 3 RGBA texels/bone into one EXR:

- Layout: X = bone×3 (144 texels, padded to 256), Y = global frame index (~300–400 → 512).
- Format: RGBA16F first (0.5 MB); if half precision shows fingertip wobble at 44 px, RGBA32F
  costs 1 MB and the argument is over. EXR so Godot imports it lossless.
- Sidecar `vat_clips.json`: `{clip_name: {start_frame, frame_count, fps, loop}}` — becomes the
  shader's clip table (uniform arrays set from GDScript at material setup).
- Battlefield clip set v1 (from the Mixamo library, per weapon idiom later, ONE generic set
  first): idle, walk, run, charge, attack_a, attack_b, hit, death_a, death_b, rout_run ≈ 10
  clips ≈ 320 frames. Idiom-specific sets (spear vs sword vs bow) are ADDED ROWS in the same
  texture, not new textures.
- Mount rig: same script, second texture. Lizard tail bones live in slots 41–44 of the padding —
  one layout for everyone.

### 2.3 Godot import path

- GLBs import as scenes; an `EditorScenePostImport` script (one file,
  `tools/import/unit_glb_post_import.gd`) extracts the ArrayMesh and **repacks BONES/WEIGHTS
  into CUSTOM0/CUSTOM1 float4 attributes** (MultiMesh instances have no live skeleton; the
  shader needs the weights as plain vertex attributes). Saves a `.res` mesh next to the GLB.
  Keeping the skinned scene too costs nothing and keeps the hybrid door open.
- The VAT EXR imports with VRAM compression OFF, filter OFF (shader uses `texelFetch` — exact
  texel reads, no filtering, no mip).
- `MeshFormation` (below) loads mesh by variant key, assigns the shared per-race
  ShaderMaterial (one material per race sheet — future-proofs merging, though MultiMesh is one
  call regardless).

### 2.4 The shader (`battle_system/shaders/unit_vat.gdshader`)

Vertex: read INSTANCE_CUSTOM (r=clip_id, g=phase/time offset, b=variant flags, a=frozen flag for
corpses) → clip table → frame pair → 12 texelFetches → blend 4 influences → skin position+normal
→ **terrain heightmap ground snap ported VERBATIM from `unit_sprite.gdshader`** (the GPU snap
that killed HIS floating-men bug keeps working — same uniforms, same bilinear sample). Fragment:
sample race sheet (Closest filter, PSX look), MultiMesh COLOR channel multiplies a tint mask
(faction accent reserved — banner and sheets already carry race identity; whole-model tint is a
debug/team-color fallback). `custom_aabb` stays mandatory — VAT moves verts the transforms don't
know about (lesson already paid for at sprite_formation.gd:426).

Facing: per-instance basis yaw (formation facing + per-man jitter) — set once per facing change.
**The entire 8-direction camera-relative machinery (WorldCompass remaps, hysteresis, 20 Hz
direction updates) is deleted, not ported.** 3D men face where they face; the camera is free.

---

## 3. DEATH & GORE (Caleb's ask today)

RECON doctrine: body-swap on death, ledger-grade persistent corpses, capped bursts.

1. **Persistent corpse layer** — a `CorpseField3D` autoload (SAME public API as the existing
   sprite `CorpseField`: `add_corpse(world_pos, ...)` — callers don't change). Internally: one
   MultiMesh **per unit-tier present in the battle**, same VAT material with INSTANCE_CUSTOM.a
   = frozen at death-clip last frame (the bake already contains the death pose — zero extra
   assets). On kill, the crowd slot hides (existing `visible_instance_count` prefix packing keeps
   working) and one corpse instance appears in world space. Chunked growth, global cap 8,000
   corpses, ring-buffer the oldest into the ground fade. **Cost: ~1 extra draw call per
   unit-tier on the field, ZERO per-frame CPU, 640 KB of transforms at cap.** Corpses ARE the
   scoreboard-grade battlefield read Caleb wants.
2. **Gib bursts** — one pooled MultiMesh of 4–6 chunk meshes (skeleton-and-gore-craft budgets),
   **ballistics in the vertex shader**: spawn packs launch-velocity + spawn-time into custom
   data, the shader integrates `p = p0 + v·t + ½g·t²` — no CPU per gib, ever. Pool 512, cap
   fires on artillery/monster kills above a wound threshold, oldest slot recycled. Cost: 1 draw
   call, ~30 lines of shader.
3. **Undead crumble → bone piles** — `BoneDropManager.spawn_bone_pile()` keeps its signature
   (§A2 already re-keys it on race, not color), backed by a static MultiMesh of 2–3 bone-pile
   meshes (build once from the skeleton parts — the crumble mechanic §C2 lands game-side, this
   is its renderer). Cost: 1 draw call, same ring-buffer.

---

## 4. WHAT DIES, AND THE MIGRATION ORDER (bootable at every step)

**Dies with sprites:** the M3–M5 turntable bridge (never built — now never built), 13-frame
atlas contract, `SpriteUnitAtlas` + per-direction row/frame maps, `unit_sprite.gdshader`
(fragment half; the ground-snap vertex half is salvaged), `sprite_atlas_generator.py/.gd`,
`sprite_atlas_definer.gd`, `atlas_calibrator`, 8-direction camera-relative code,
`sprite_front_direction` fields, sprite `CorpseField` internals. Per fossil law: **files move to
`_unused/`, nothing is deleted.** `tools/regiment_data_generator.py` is already fossiled (§A7).

**What the EA audit promised that 3D must re-deliver:** legal art (SOLVED — the models are ours;
the rip-atlas blocker evaporates, which is the strategic win of this ruling) · idle/walk/attack/
death per unit (the bake) · corpses (§3) · tier visuals (§B5 key, now a GLB filename) · faction
tint (COLOR channel) · the 40v40 measurement M12 · export M8. The 30-day EA framing is the
Arbiter's problem, not this analysis's — but note the 3D path is CHEAPER than the turntable
bridge was (no 39-atlas regeneration, no 8-yaw × 13-frame render farm, no per-tier atlas).

**Migration order** — the game boots with invisible men TODAY (atlases retired), so the bar is
"never worse than now, visibly better each step":

| step | change | bootable proof |
|---|---|---|
| 0 | POC gate (§5) — editor in `_tools/`, vertical slice scene | game untouched |
| 1 | `MeshFormation` (new file) implementing SpriteFormation's exact public interface: spawn_formation, kill_soldiers, set_soldier_count, set_facing_direction/angle, play_animation_all, set_formation_type/width, cohesion/tolerance/rally, apply_dramatic_scatter, artillery crew mode, get_formation_bounds. Slot/cohesion/obstacle/transition logic COPIED from sprite_formation.gd (it is renderer-agnostic — ~60% of the file survives verbatim) | test scene only |
| 2 | `Regiment._setup_sprite_overlay()` branches: `data.model_variant_key` set → MeshFormation, else old path (which currently renders nothing). `sprite_overlay` var already duck-typed | boot, one human regiment 3D, rest invisible — strictly better |
| 3 | human roster exports (13 units, scripted), keys into the human `.tres` | human battles fully 3D |
| 4 | CorpseField3D + gibs + bone piles behind existing APIs | deaths read |
| 5 | undead/orc/goblin/lizard exports (the Wave-0 wiring decree feeds this — 85 configs are scripted builds), mounts when the seat wave lands | five factions 3D |
| 6 | 40v40 bench on Caleb's GPU → cap ruling (M12) + impostor gate verdict | measured |
| 7 | sprite files → `_unused/`, decimated-LOD rung wired | clean tree |

---

## 5. ENGINE-VERSION CARE + THE POC GATE

- **DISCREPANCY, for the Arbiter:** the brief says Godot 4.6; `project.godot:19` declares
  `("4.7", "Forward Plus")`. The POC must use the version the project file declares (4.7.x) or
  the file must be corrected first — a mismatch silently re-imports the whole 1.9 GB tree.
- Version-specific care: MultiMesh `use_custom_data` + `use_colors` together (80 B stride) ·
  bulk `RenderingServer.multimesh_set_buffer()` instead of 3,200 per-instance setter calls when
  a whole formation moves (the current code's per-man `set_instance_transform` churn is the one
  CPU habit that must NOT be ported — batch it) · `texelFetch` in spatial vertex shaders is
  Forward+-clean · EXR import flags (no VRAM compress, no filter) · `custom_aabb` on every VAT
  MultiMesh · EditorScenePostImport API current in 4.7.
- **THE NO-BINARY PROBLEM:** no Godot editor exists on this machine, and the standing laws say
  never launch his game and no headless tests while he codes. **The gate: download the matching
  Godot 4.7.x Windows editor zip into `D:\Projects\BP_RTS_Dark_Shadows\_tools\godot\` — THIS
  NEEDS CALEB'S NOD** (his machine, his disk, his session). Agents can then run the import +
  bench headless in agreed windows, but the vertical-slice ACCEPTANCE is his eye on his GPU —
  fresh-player law, and M12 was always his-GPU-only.

**Vertical slice definition (Phase 1 exit):** ONE regiment of 40 human spearmen in a flat test
scene — GLB exported by the new subcommand, bone-VAT bake, MeshFormation, idle→walk→attack→
death on keypress, corpses persist, 60 fps, and a 40-regiment stress toggle (1,600 men) with a
frame-time readout. Everything after that is replication.

## 6. PHASED EFFORT (agent-days, honest guesses ±50%)

| phase | work | effort |
|---|---|---|
| 0 | POC gate: editor to `_tools/` (Caleb's nod), bench scene skeleton | 0.5 |
| 1 | **Vertical slice**: export-glb subcommand, bake script, VAT shader, MeshFormation core | 2.5–3 |
| 2 | Regiment integration + interface parity (formations, scatter, artillery crew, rally) | 2 |
| 3 | Corpse layer + gibs + bone piles | 1.5 |
| 4 | Roster export wave (85 configs, scripted) + gates + clip-set fill from Mixamo library | 1.5–2 |
| 5 | 40v40 measure on his GPU, cap ruling, impostor-gate verdict, shadow-cascade tuning | 0.5 + his session |
| 6 | Sprite retirement to `_unused/`, decimated-LOD rung | 0.5 |
| | **total** | **~9–10 agent-days + two Caleb sessions (nod + bench eye)** |

Single biggest risk: the CUSTOM0/1 weight-repack import script (step 2.3) is the one piece with
no prior art in this tree — it is also the first thing the vertical slice proves or disproves,
which is why the slice is Phase 1 and not Phase 3.

— technical-director, D1 council, 2026-08-24
