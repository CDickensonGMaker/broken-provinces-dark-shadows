# D1 — GODOT SPECIALIST: 3D soldiers on the battlefield (concrete implementation)
**Council session 2026-08-24 · Godot 4.6 · Forward+ (project default, no `rendering_method` override in project.godot)**
**Caleb's ruling folded in: "i want this to be a 3d rts game" — 3D IS the game. Sprites are dead as the primary path.**

Ground truth this analysis is measured against (all read, not assumed):
- `battle_system/units/sprite_formation.gd` (1,833 lines) — the slot/cohesion/rally/obstacle machine. Root Node3D moves, men are LOCAL slots; transforms rewrite only on reform/consolidate/scatter/push. GPU ground-snap already armed via heightmap uniforms.
- `battle_system/nodes/regiment.gd` — `sprite_overlay` is duck-typed; `STATE_ANIMATIONS` {IDLE:idle, MARCHING:walk, ENGAGING:attack, ROUTING:walk, RALLYING:idle}; kills call `sprite_overlay.kill_soldiers(n)`; corpses go to `/root/CorpseField`, undead to `/root/BoneDropManager.spawn_bone_pile()`.
- `tools/blender/units/` — 434-tri shared body (263 verts / 262 polys / 958 loops / 34 vgroups, fingerprint LAW), 41-bone `PSXRig_*` with `mixamorig:*` names on EVERY race, one shared clip library per race blend (`HE_*` etc.), playable by every armature of that race with ZERO retarget (export_units_glb.py asserts the full clip set ships in each GLB). Whole figures 434–903 tris. Texture law: no embedded image > 1 MB.
- Shipped GLBs today: `horde/exports/goblin_spearman.glb`, `orc_bruiser.glb`, `undead_army/exports/undead_skeleton.glb` — the vertical slice does not wait on art.
- `camera/battle_camera.gd`: min_zoom **10**, max_zoom **80**, tilt −85°..−15°. These numbers decide the whole LOD question (§3).
- Rosters: synthesis.md §II — five factions, tiers t1–t5 with a/b/c looks, Tegnar `stride_scale` 1.6256 (foot) / 1.56 (mounted), mounts queued for undead/horde/lizard/tegnar.

---

## 1. THE CROWD: MultiMesh design

### 1.1 Topology: one MultiMeshInstance3D per REGIMENT, not per unit-type

The sprite system is one MultiMesh per regiment and every slot/cohesion/rally system assumes local-space slots under a moving regiment root. **Keep that.** A global per-unit-type batcher would force world-space instance transforms and a rewrite of every slot system for a draw-call win we do not need: a 40v40 battle is ~40–80 MultiMeshes = 40–80 draw calls of 434–903-tri meshes (+ same again for the shadow pass). Forward+ desktop headroom is ~2,000 draw calls. **Marching costs zero instance writes** — the root Node3D moves, exactly as today. That property is worth more than batching.

Node tree per regiment (replaces `_setup_sprite_overlay()`'s subtree):

```
Regiment (Node3D)                     # existing, moves/rotates — facing = root yaw, free
└── Formation3D (Node3D)              # new class, public surface duck-identical to SpriteFormation
    └── MultiMeshInstance3D           # built in code, like today
        multimesh: MultiMesh
          transform_format = TRANSFORM_3D
          use_custom_data  = true
          use_colors       = false          # team tint is a per-regiment material uniform — saves 4 floats/instance
          mesh             = <GLB ArrayMesh via UnitModelResolver>
          instance_count   = data.max_soldiers
          visible_instance_count = alive prefix (existing mechanism, keep verbatim)
        material_override  = ShaderMaterial(unit_crowd.gdshader)   # one per regiment (per-regiment uniforms)
        cast_shadow        = SHADOW_CASTING_SETTING_ON             # sprites were OFF; 3D men are the main casters
        gi_mode            = GI_MODE_DISABLED
        custom_aabb        = same TERRAIN_RELIEF_MARGIN box as today (shader owns Y → MUST keep, §1.5)
```

### 1.2 INSTANCE_CUSTOM layout (4 × float32 — full precision in Forward+; the Compatibility renderer packs custom data to 16-bit half, godotengine#96503 — **guard: this design requires Forward+/Mobile, and BP is Forward+**)

| chan | meaning | detail |
|---|---|---|
| `x` | clip index | 0..15, int in float. Per-man — attack variants are just different clip indices assigned per man at spawn (the config's own `anim_note` law: "forty men swinging in perfect unison reads as cheap") |
| `y` | clip start time | `game_time - stagger_offset` at the moment the clip was set. Shader phase = `(TIME - y) * fps`. float32 keeps ms precision past 2h battles |
| `z` | variant/tint bits | `float(variant_abc) + 4.0 * float(tint_index)` — variant a/b/c selects a UV x-offset or sub-rect if a tier ships multi-look on one mesh; tint_index reserved |
| `w` | flags | bit 0: one-shot clamp override; rest reserved (fear cower, rout head-down offset later) |

Set via `_multimesh.set_instance_custom_data(i, Color(x,y,z,w))` — same call pattern as today's `_update_instance_custom_data()`. Custom data changes only on state change / per-man clip assignment — rare, not per frame.

### 1.3 Transform update strategy + cost at 3,000 men

Unchanged from the sprite system, and that is the point:
- **March/idle/rout**: root moves → **0 instance writes/frame**.
- **Reform/consolidate/scatter/obstacle push**: per-dirty-man `set_instance_transform()`. Worst case (every man of 3,000 transitioning simultaneously) ≈ 3,000 GDScript server calls ≈ 1–3 ms for that frame — transitions are 1.5–2.5 s events on a subset of regiments, so amortized cost is near zero. This is today's measured-acceptable path.
- **Escape hatch if profiling disagrees**: per-regiment whole-buffer write, `RenderingServer.multimesh_set_buffer(mm_rid, buf)` with `buf: PackedFloat32Array` of `40 × 16` floats (12 transform row-major + 4 custom; no color block since use_colors=false). One call replaces 40. Buffer layout per instance: `transform3d float32[12] | custom float32[4]`. Do NOT adopt pre-emptively; `set_instance_transform` keeps the dirty-man granularity the obstacle-push loop depends on.
- **One 3D addition**: instance basis now carries per-man yaw jitter (±4°, set once at spawn) so ranks don't read as lathed clones. Basis = `Basis(Vector3.UP, jitter)`; men otherwise face regiment forward via root rotation — the entire camera-relative 8-direction sprite system (`_apply_camera_relative_direction`, `sprite_front_direction`, WorldCompass screen mapping) **is deleted, not ported**.

### 1.4 Shadows & culling
- `cast_shadow = ON`. Shadow pass re-runs the VAT vertex shader (×2 vertex cost — priced in §3's budget, still trivial). If the directional shadow pass ever blows budget: drop to ON for the N nearest regiments, OFF + blob decal beyond — a 10-line distance check in the existing `_update_lod_level()` slot. Do not build it until measured.
- `custom_aabb` stays mandatory: the VAT shader moves verts (death sprawl ~±1.2 m) and the ground-snap shader owns Y, so Godot's transform-derived AABB is a lie exactly as it was for billboards. Same `TERRAIN_RELIEF_MARGIN = 40.0` box.
- Corpse layer chunks get their own generous static AABB (they never move).

---

## 2. THE ANIMATION BAKE: bone-matrix VAT, argued with numbers

### 2.1 Per-vertex VAT vs bone VAT — the numbers

Clip set to bake (from the configs' `anim` block idioms; turns excluded — the root rotates): idle, ready, walk, march, run(=charge), attack, attack_var, hit, death_front/back/left/right = **12 clips**. At **15 fps** bake (PSX-correct, hard cuts allowed): idle 30 + ready 30 + walk 15 + march 15 + run 12 + attack 18×2 + hit 8 + death 23×4 = **~238 → 240 frames** total.

**Per-vertex VAT** (position+normal per vertex per frame):
- Exported vertex count after UV/normal splits ≈ 600 (263 mesh verts, 958 loops; PSX flat-ish shading splits hard).
- 600 verts × 240 frames × 8 B (RGBAH) = **1.10 MB positions + 1.10 MB normals = 2.2 MB per unique MESH**.
- ~70 shipped configs (tiers × variants are distinct merged meshes) → **~155 MB**, every clip edit re-bakes 70 textures, and it torches the 1 MB texture law per unit.

**Bone-matrix VAT** (skinning matrices per bone per frame, skin in the vertex shader):
- 41 bones × 3 texels (3×4 matrix rows) = 123 → width **128**. Height 240 frames.
- 128 × 240 × 8 B (RGBAH) = **245 KB per RACE** — because the rig is fingerprint-law invariant and each race has ONE shared clip library, one texture serves **every unit, tier, and a/b/c variant of that race**. 5 races ≈ **1.2 MB total** for all infantry animation in the game. A new tier variant costs **zero** new animation data.
- Cavalry (§5): merged rig ~75 bones → width 225→256, ~200 frames → **410 KB per race's cavalry**.

**Verdict: bone VAT, no contest.** Per-vertex is 130× the memory, per-mesh instead of per-race, and couples art iteration to a 70-way re-bake. Bone VAT's extra cost is 6 texelFetches + 2 mat4 mults per vertex — at 1.8 M visible verts that is noise (§3.1).

### 2.2 Skinning data into the shader (the one real trick)

Godot spatial shaders do not expose skeleton bone weights — so the baker writes them into vertex attributes the glTF pipeline already carries:

- **Limit to 2 bones/vertex** (Blender `Limit Total = 2` + normalize, applied to the EXPORT COPY only — the source blend's weights are gated law and are never touched; export_units_glb.py already works on never-saved opened copies, and the glTF-exporter-mutates-mesh trap means all verification measures the GLB, not the blend). PSX-rigid 41-bone bodies are effectively ≤2-bone almost everywhere; a Blender-side A/B render gate (render_anim_strip.py frames, RMS pixel diff < threshold) proves it per race before adoption.
- Encode in **COLOR_0**: `r = bone0/255, g = bone1/255, b = weight0, a = free`. Indices exact in 8-bit (≤255 bones), weight at 1/255 precision (invisible), `weight1 = 1 − weight0`. Godot imports COLOR_0 → the `COLOR` built-in in `vertex()`. No UV2 games, no custom importer.

### 2.3 Texture format & the no-Godot-binary delivery problem

Matrices exceed [0,1] so the texture must be float — but we cannot launch Godot 4.6 on this machine to babysit importer settings. Two deterministic options, primary first:

1. **Runtime-built texture (recommended)**: baker writes `<race>_vat.bin` (raw RGBAH bytes) + `<race>_vat.json` manifest `{width, height, fps, clips: {name: {row, len, loop}}}`. At load: `Image.create_from_data(w, h, false, Image.FORMAT_RGBAH, bytes)` → `ImageTexture.create_from_image(img)`. 245 KB decode is nothing; the .bin ships via export include filter (`*.bin` added to export_presets.cfg include). **Bypasses the importer entirely — zero .import authoring, zero editor round-trip.**
2. Fallback: 16-bit PNG, values mapped [−4, 4] → 0..65535 (0.12 mm quantization, better than half float), with a pre-authored `.import` (compress/mode=Lossless, detect_3d off) committed beside it. Only if option 1's export-filter step annoys.

Sampling is `texelFetch` with `filter_nearest, repeat_disable` hints — importer filtering is irrelevant in Godot 4 anyway (sampler hints live in the shader).

### 2.4 The Blender-side baker — `tools/blender/units/bake_bone_vat.py`

Headless, re-runnable, follows house law (`-b --factory-startup`, `save_version=0`, never saves a source blend, asserts source hashes unchanged at exit — copy the `assert_sources_unchanged` pattern from export_units_glb.py):

```
blender.exe -b --factory-startup --python bake_bone_vat.py -- bake <race>|bake-all|verify <race>
```

Per race: open race blend read-only → enumerate the shared clip library (the same runtime-computed set export_units_glb.py gates on) → for each clip, for each frame at 15 fps: set frame, read per-bone **object-space skinning matrix** `M(b,f) = pose_bone.matrix @ bone.matrix_local.inverted()` (this is exactly what the armature modifier applies; identity at rest by construction) → write 3 RGBAH texels per bone → emit `.bin` + `.json`. Bone column order = a canonical `mixamorig:*` list asserted identical across races (fingerprint law extended to bone order).
**Gate (`verify`)**: re-read the .bin, reconstruct 3 random verts per clip via the 2-bone weights, compare against Blender's own depsgraph-evaluated mesh — max error < 2 mm or exit 1. The bake is proven against the renderer's ground truth, not eyeballed.
Second job in the same script: `prep-glb` — the 2-bone limit + COLOR_0 packing pass on the export copy, chained into export_units_glb.py's object resolution (do not re-derive the object list; import it).

### 2.5 The crowd shader — `battle_system/shaders/unit_crowd.gdshader`

Spatial; hard cuts (RTS-legal, PSX-correct); ground snap chunk lifted verbatim from `unit_sprite.gdshader` (same heightmap uniforms `_try_arm_ground_snap` already sets — that function ports with `ground_anchor_offset = 0.0` since mesh origin is at the feet):

```glsl
shader_type spatial;
render_mode specular_disabled, vertex_lighting;   // PSX; drop vertex_lighting if it fights the look

uniform sampler2D bone_vat : filter_nearest, repeat_disable, hint_default_black;
uniform sampler2D albedo_tex : source_color, filter_nearest;
uniform float clip_fps = 15.0;
uniform int   clip_row[16];      // manifest-driven, set once per material from <race>_vat.json
uniform int   clip_len[16];
uniform int   clip_loop_mask;    // bit i = clip i loops
uniform vec4  team_tint : source_color = vec4(1.0);
// + terrain_heightmap / ground_snap uniforms — identical names to unit_sprite.gdshader

mat4 bone_mat(int b, int f) {
    vec4 r0 = texelFetch(bone_vat, ivec2(b * 3 + 0, f), 0);
    vec4 r1 = texelFetch(bone_vat, ivec2(b * 3 + 1, f), 0);
    vec4 r2 = texelFetch(bone_vat, ivec2(b * 3 + 2, f), 0);
    return mat4(vec4(r0.x, r1.x, r2.x, 0.0), vec4(r0.y, r1.y, r2.y, 0.0),
                vec4(r0.z, r1.z, r2.z, 0.0), vec4(r0.w, r1.w, r2.w, 1.0));
}

void vertex() {
    int  clip  = int(INSTANCE_CUSTOM.x + 0.5);
    float t    = (TIME - INSTANCE_CUSTOM.y) * clip_fps;
    int  len   = max(clip_len[clip], 1);
    bool loops = ((clip_loop_mask >> clip) & 1) == 1 && INSTANCE_CUSTOM.w < 0.5;
    int  f     = clip_row[clip] + (loops ? int(mod(t, float(len))) : min(int(t), len - 1));
    int  b0    = int(COLOR.r * 255.0 + 0.5);
    int  b1    = int(COLOR.g * 255.0 + 0.5);
    float w0   = COLOR.b;
    mat4 skin  = bone_mat(b0, f) * w0 + bone_mat(b1, f) * (1.0 - w0);
    VERTEX = (skin * vec4(VERTEX, 1.0)).xyz;
    NORMAL = normalize(mat3(skin) * NORMAL);
    // ...ground snap: same world-Y heightmap add as unit_sprite.gdshader...
}

void fragment() {
    ALBEDO = texture(albedo_tex, UV).rgb * team_tint.rgb;   // tint = regiment uniform, v1 = white
}
```

Blend/crossfade between clips: **not built**. Hard cuts at 15 fps ARE the aesthetic and Total War shipped decades on them at this camera height. If a cut ever reads badly, the cheap upgrade is a 2-frame shader lerp using `INSTANCE_CUSTOM.w` as prev-clip — leave the channel reserved, build nothing.

---

## 3. LOD — lead with the measurement

### 3.1 What the battle camera can actually see

`battle_camera.gd`: zoom 10–80 m boom, tilt −85..−15°, default fov 75° → visible frame height ≈ `1.53 × distance`; a 1.8 m man at slant distance d is ≈ `1267/d` px at 1080p:

| camera | slant dist | man height on screen |
|---|---|---|
| closest legal (zoom 10, tilt −85) | ~10 m | **~127 px** |
| default (zoom 30, tilt −45) | ~42 m | ~30 px |
| furthest (zoom 80, tilt −15) | ~80–113 m | **11–16 px** |

GPU load at worst case, all 3,000 men + ~1,000 corpses in frustum: 4,000 × ~600 verts × 2 (shadow pass) ≈ **4.8 M verts/frame**, each ~6 texelFetches from a cache-resident 245 KB texture + 2 mat4 muls. Any 2016+ discrete GPU clears 1 G+ verts/s; this is **< 2 ms GPU**, fragment cost negligible at 11–127 px figures. Draw calls ~160 with corpse chunks. **Conclusion: at THIS game's camera limits, no LOD rung is needed at all — neither promote-to-Skeleton3D up close nor impostors far out.** 127 px men animated at 15 fps hard-cut is the PSX look working as intended, and 16 px men in 3D cost near-nothing.

### 3.2 Close rung — promote-to-Skeleton3D (SPEC ONLY, do not build)

If a future cinematic/photo mode drops below 10 m: pool of 16 pre-instantiated GLB scenes (Skeleton3D + AnimationPlayer, the clips are already IN the GLBs by export gate). Promote the N nearest visible men of the nearest regiment: hide the MM instance (zero-scale basis), place the scene at the instance's world transform, `AnimationPlayer.play(clip)` with `seek((TIME - custom.y))` for phase match; demote by reversing. The seam is invisible because bone VAT and Skeleton3D play the *same clips from the same rig*. Trigger to build: a decree adds a sub-10 m camera. Not before.

### 3.3 Far rung — auto-generated billboard impostors (Caleb's "sprites for LOD?" — answered)

**Not warranted at current limits** — §3.1's numbers say the 3D crowd at 80 m costs less than the sprite system's own CPU direction churn did. The old sprite atlas contract stays dead. Build impostors ONLY if one of these fires: (a) unit caps rise ~4× (12,000+ men), (b) max_zoom is raised past ~150 m for a strategic view, (c) the vertical-slice bench (§7) measures crowd GPU > 4 ms on Caleb's actual card. If fired, the 4.6 mechanics are:
- **Capture is a pipeline byproduct, not hand art**: `render_anim_strip.py` already renders posed frames headless; a sibling `bake_impostor_sheet.py` renders each unit-tier at 4 yaws × 4 key frames (idle/walk×2/dead) into one ≤256² sheet per unit — regenerated whenever the GLB re-exports, never hand-touched.
- Runtime: per-regiment **second MultiMesh of quads reusing the corpse-layer chunk machinery** (same class, different mesh), shader = simplified unit_sprite.gdshader (yaw picked from camera angle in-shader — no CPU direction updates ever again).
- Crossfade at a distance band (e.g. 70→80 m): both MMs drawn, dithered `discard` by per-instance hash vs a smoothstep of camera distance — standard stipple LOD fade, zero blend sorting.

---

## 4. CORPSE LAYER, GIBS, CRUMBLE

### 4.1 CorpseField3D — the death anim IS the corpse

Key move: **the live crowd never plays deaths.** `kill_soldiers()` keeps today's exact bookkeeping (hide slot instantly, alive-first packing, `visible_instance_count` prefix) and hands the man to CorpseField3D **at kill time** with a death clip *starting now*:

```gdscript
CorpseField3D.add_corpse(model_path, world_xform, death_clip_idx, now)
```

Corpse instances run the SAME `unit_crowd.gdshader`; death clips are non-looping, so the shader's `min(int(t), len-1)` clamp means the corpse **plays its own fall and then holds the final frame forever**. No separate pose bake, no final-frame extraction — the clamp is the corpse pose. Death direction variety = the 4 baked death clips picked by hit bearing (data already flows: today's `add_corpse(world_pos, atlas, direction)`).

Mechanics:
- Autoload `CorpseField3D`; pools keyed by model path (a regiment's corpses must render that regiment's mesh/tier). Pool = list of MultiMeshInstance3D **chunks of 256** at world origin with big static custom_aabb; when full, add a chunk — never resize `instance_count` (resizing resets the buffer).
- Growth cap ~2,000 corpses battle-wide (≈1.2 M extra verts, fine). Past cap: ring-buffer — oldest corpse fades via a per-instance sink-into-ground offset driven by a "fade start" written into its custom `w`, then the slot is reused. Battles end before caps matter; sieges get the ring.
- Corpses are static after the fall: **zero per-frame CPU**, transforms written once.

### 4.2 Undead crumble → bone piles

`BoneDropManager.is_undead_unit(reg_data)` taxonomy check stays verbatim (the 8/24 §A2 law — never key on faction_color). Undead deaths skip CorpseField3D and call `spawn_bone_pile(world_pos, bearing)` exactly as today; the pile becomes a ~50-tri static mesh in a plain (no-VAT, StandardMaterial3D) chunked MultiMesh inside the same CorpseField3D chunk machinery — one code path, two meshes. If a crumble-down clip is later authored per skeleton rig, it drops into the corpse path unchanged (non-looping clip + clamp = pile).

### 4.3 Gib bursts

Pooled **GPUParticles3D**, pool of 8, `one_shot=true`, `explosiveness=1.0`, mesh passes = 2–3 bone-chunk meshes (the skeleton-and-gore-craft budget), `ParticleProcessMaterial` with cone velocity + gravity + collision off. Event-capped: max 4 bursts/s battle-wide, monster kills and artillery hits only. Rigid-body gibs are rejected — 3D physics on gore in a 3,000-man battle is exactly the kind of spend the fun-first pillar doesn't buy.

---

## 5. CAVALRY: one merged instance, decided

**Rider + mount = ONE merged mesh on ONE combined rig, one MultiMesh instance per cavalryman.** Justification:
- The seat contract is already Blender-side law (`build_seat_contract.py`, `cavalry_lib.py`, level_lance_seat) — rider pose is welded to the mount at author time; runtime sync of two instance sets would re-solve at runtime what Caleb's pipeline already solved at build time, and one frame of drift between two MultiMeshes (they update in different server calls) reads as the rider levitating.
- Two synced instances doubles every bookkeeping array in Formation3D for zero gain; there is no gameplay where mount and rider part company (no dismount mechanic in any roster row).
- Combined rig ≈ 41 rider + ~34 mount bones = **~75 bones** ≤ 255 index budget, VAT width 256 (§2.1). Clips authored as mount+rider pairs (they already are — cavalry clips pose both).
- Cost: cavalry tiers need their own merged meshes (already true — tier armour/barding differ) and cavalry VAT is a separate texture per race (~410 KB). Accepted.

Tegnar: models are BUILT at scale (grip law: variants inherit placements verbatim; 2.93 m figures come out of the blend at 2.93 m) — instance basis stays identity-scale, `stride_scale` remains the §C3 data-side speed multiply. No runtime scaling anywhere.

---

## 6. INTEGRATION MAP

### 6.1 What gets REPLACED vs PARALLELED vs DELETED

| sprite_formation.gd piece | fate |
|---|---|
| slot grid, `_apply_formation_layout`, transitions, stagger/jitter | **ported verbatim** (presentation-agnostic) |
| cohesion/tolerance/rally (4 Hz), obstacle push, artillery crew arcs | **ported verbatim** |
| `kill_soldiers` alive-first packing + `visible_instance_count` | ported; corpse handoff now passes clip+time (§4.1) |
| GPU ground snap (`_try_arm_ground_snap`, heightmap uniforms, CPU fallback path) | ported; `ground_anchor_offset = 0.0` (mesh origin at feet) |
| camera-relative 8-dir system, `sprite_front_direction`, WorldCompass screen mapping, atlas frame maps | **DELETED in Formation3D** (root yaw is facing) |
| billboard QuadMesh + unit_sprite.gdshader | replaced by resolver mesh + unit_crowd.gdshader |
| `play_animation_all/staggered` | same signatures; write clip idx + start times into custom data (staggered = randomized `y`) |

`regiment.gd` changes are **three sites only**: `_setup_sprite_overlay()` branches on soldier mode; the two corpse-handoff lines in the kill paths; nothing else — every other call (`play_animation_all`, `set_facing_angle`, `kill_soldiers`, cohesion signals, `set_artillery_crew_mode`) is duck-typed and Formation3D presents the identical surface, `soldiers` compat property included.

### 6.2 The resolver — no new .tres fields needed where the key derives

```gdscript
class_name UnitModelResolver
## <unit_id>_t<tier> → GLB. Data-driven by one JSON manifest the export
## pipeline regenerates (tools/blender/units/export_manifest.json), so game
## code never hardcodes race → directory.
static var _manifest: Dictionary = {}   # "goblin_spearman_t2b": "res://assets/models/units/horde/exports/..."

static func resolve(data: RegimentData) -> String:
    var key: String = data.model_key if data.model_key != "" \
        else "%s_t%d" % [data.resource_path.get_file().get_basename(), maxi(data.equipment_tier, 1)]
    for candidate in [key, key.left(key.length() - 1), key.get_slice("_t", 0)]:  # tier→variant→base fallback
        if _manifest.has(candidate):
            return _manifest[candidate]
    return ""   # caller falls back to sprite path — keep-bootable guarantee
```

One new optional `@export var model_key: String = ""` on RegimentData (empty = derived). `export_units_glb.py` grows a ten-line manifest emitter — the configs already ARE the key space. Empty resolve → regiment silently uses the existing sprite path: **the game boots at every commit of the migration.**

### 6.3 Formation3D sketch (project style, strict typing)

```gdscript
class_name Formation3D
extends Node3D
## MultiMesh 3D soldier crowd. Duck-type-identical to SpriteFormation.

signal formation_ready
signal soldiers_updated(count: int)
signal cohesion_changed(cohesion: float)
signal tolerance_mode_changed(mode: int)

@export var max_soldiers: int = 100
@export var rows: int = 10
@export var spacing: float = 1.2

var _mmi: MultiMeshInstance3D
var _multimesh: MultiMesh
var _material: ShaderMaterial
var _clip_ids: Dictionary = {}          # "idle" → int, from <race>_vat.json
var _soldier_clip: PackedInt32Array     # replaces _soldier_directions
var _soldier_clip_start: PackedFloat32Array

func setup(model_path: String, vat: UnitVatLibrary) -> void: ...  # mesh + material + manifest uniforms
func spawn_formation(count: int) -> void: ...                      # ported; + per-man yaw jitter basis
func play_animation_all(anim_name: String) -> void:
    var clip: int = _clip_ids.get(anim_name, 0)
    var now: float = _game_time()
    for i: int in max_soldiers:
        if _soldier_alive[i] > 0.5:
            _set_clip(i, _pick_variant(clip, i), now - _soldier_time_offsets[i] * 0.4)
func kill_soldiers(amount: int) -> void: ...   # ported; corpse handoff → CorpseField3D.add_corpse(...)
# set_facing_direction/angle: rotation.y only — no sprite direction table.
# cohesion / tolerance / rally / obstacle push / artillery crew: ported verbatim.
```

`UnitVatLibrary` (RefCounted, autoload-cached per race): loads `.bin`+`.json` once, exposes `texture: ImageTexture`, `clip_row/len/fps`, applies uniforms to a material.

### 6.4 Keep-bootable migration order

1. Land `bake_bone_vat.py` + `prep-glb` pass; bake horde + undead (GLBs exist tonight). Blender-side verify gate green. *(no game code touched)*
2. Land `UnitModelResolver` + manifest emitter + `UnitVatLibrary` + `unit_crowd.gdshader` + `Formation3D` + `CorpseField3D`. *(dead code, game identical)*
3. `regiment.gd`: branch `_setup_sprite_overlay()` — resolver hit + VAT present → Formation3D, else sprite path. Gated by one project setting `battle/use_3d_soldiers` default OFF.
4. Vertical slice scene (§7) reviewed; flip the setting ON for goblin_spearman only (per-.tres `model_key` present = eligible).
5. Roster-wide as races bake. Sprite path stays in-tree, unreferenced-when-off (fossil, not deleted).

---

## 7. VERTICAL SLICE TEST SCENE — `tests/vat_slice/`

**Scene** (`vat_slice.tscn`): flat ground + one heightmap terrain variant, DirectionalLight3D with shadows, battle_camera.gd, **one regiment of 40 goblin_spearman** (Formation3D direct, no full Regiment sim needed) + a `--bench` mode spawning **75 formations = 3,000 men**.
**Script phases** (10 s each, automated): idle → march (root translation) → formation change (WEDGE, transition storm) → attack staggered → kill 10/s until 500 corpses accumulate → hold (corpse persistence + idle survivors).
**Measurement** (in-scene, no external profiler): `RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)` then per-frame `viewport_get_measured_render_time_cpu()/gpu()`, plus `Performance.TIME_PROCESS` and `RENDER_TOTAL_DRAW_CALLS_IN_FRAME`; write p50/p95 per phase to `user://vat_bench.json`, hard-assert at exit:

| budget (3,000 men + 500 corpses, 1080p) | ceiling |
|---|---|
| GPU render time p95 | **4.0 ms** |
| script `_process` total p95 | **2.0 ms** |
| draw calls | **< 300** |
| transition-storm frame (all 3,000 reforming) | **< 8 ms total** |

**Running it on THIS machine: blocked — no Godot 4.6 binary in `_tools`.** ⚑ FLAG: everything above lands now and is exercise-ready; the bench executes the day a 4.6 binary lands (`_tools/godot-4.6/godot.exe --path . tests/vat_slice/vat_slice.tscn -- --bench`). Until then the numbers stand as §3.1's analytic bounds plus the Blender-side bake verify gate, which proves correctness (not perf) without Godot. Do not ship the roster flip before the bench has run green once on Caleb's card.

## 8. Risks, named
- **Compatibility renderer would silently break custom-data precision** (16-bit pack) — Forward+ is a hard prerequisite; assert `RenderingServer.get_current_rendering_method()` in Formation3D `_ready()` in debug.
- **2-bone weight limit** could dent a deliberate 3–4-bone blend (shoulders); the Blender A/B render gate catches it per race before any player does.
- **TIME-based phase** desyncs on pause: `TIME` keeps running when the tree pauses — feed the shader a `game_time` global uniform (`RenderingServer.global_shader_parameter_set("battle_time", t)`) instead of TIME if battle pause must freeze animation. One-line swap; note it in the shader header.
- **Half-float VAT precision** (~1 mm at ±2 m range): invisible at 11–127 px; the verify gate's 2 mm ceiling bounds it numerically anyway.
