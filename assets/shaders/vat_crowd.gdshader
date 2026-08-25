shader_type spatial;
render_mode specular_disabled, vertex_lighting, cull_back;

// D1 decree (production/war_room/d1_renderer_decree_2026-08-24.md §I.3-4, §I.7) +
// GLB_EXPORT_HANDOFF_2026-08-24.md §2.4/§3. One MultiMeshInstance3D per regiment,
// bone-matrix VAT (3 texels/bone, row-major 3x4 affine matrix per bone per frame),
// 2-bone skinning read from COLOR_0, ground snap ported from unit_sprite.gdshader.
//
// COLOR_0 packing is the GLB_EXPORT_HANDOFF §2.4 contract, NOT the godot_specialist
// analysis (§2.2) — the two disagree on channel order and the handoff doc is the
// live Blender export contract, so it wins per the decree-over-analysis rule:
//   R = idx0/255, G = w0, B = idx1/255, A = w1  (top-2 weights, pre-normalized)

uniform sampler2D bone_vat : filter_nearest, repeat_disable, hint_default_black;
uniform sampler2D albedo_tex : source_color, filter_nearest;
uniform int bone_vat_width = 3;   // bone_count * 3, informational (fetch is clamped by height)
uniform int bone_vat_height = 1;  // total baked frame rows across every clip

// Manifest-driven, set once per material from <race>_vat.json (VatLibrary.build_shader_params()).
// Sized to VatLibrary.MAX_SHADER_CLIPS (64) — keep these two in lock-step;
// VatLibrary REFUSES (push_error, drops the overflow clips rather than
// silently aliasing them into slot 63) any race with more clips than this.
uniform float clip_fps = 15.0;
uniform int clip_row[64];
uniform int clip_len[64];
uniform int clip_loop_mask = 0;        // bit i set => clip i loops
uniform int clip_locomotion_mask = 0;  // bit i set => clip i is a locomotion clip (walk/march/run/charge)

// Anti-foot-slide law (decree §I.7): Formation3D drives this from real regiment
// velocity / the clip's manifest stride each tick. 1.0 = clip plays at its baked
// speed. Only applied to clips flagged in clip_locomotion_mask.
uniform float locomotion_rate_scale = 1.0;

// Per-regiment uniform, not per-instance (decree §I.4) — saves 4 floats/instance.
uniform vec4 team_tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);

// Variant a/b/c UV strip selection (INSTANCE_CUSTOM.z, low 2 bits). One sheet can
// carry N variants side by side; variant_uv_count=1 (default) means no split.
uniform int variant_uv_count = 1;

// battle_time replaces TIME so battle pause can freeze clip playback (decree §8
// risk note: "TIME keeps running when the tree pauses"). Formation3D writes
// this every frame via material.set_shader_parameter("battle_time", ...) from
// its own _process(delta) accumulator — a regular per-material uniform, not a
// `global uniform` — so it naturally stops advancing when Formation3D's own
// processing is paused, with no project-settings registration required.
uniform float battle_time = 0.0;

// INSTANCE_CUSTOM.w (flags) bit layout:
//   bit 0 (1): one-shot clamp override — force non-looping regardless of the
//              manifest's loop flag for this clip (corpse hand-off sets this).
//   bit 1 (2): hidden — an interior dead-but-not-yet-consolidated slot. The
//              sprite system relied on a dedicated visibility channel plus
//              visible_instance_count's prefix cut; VAT's 4 channels are fully
//              committed by the decree (clip/start/variant/flags), so hidden
//              slots inside the live prefix are discarded here instead.
//   bits 2-7: reserved (fear cower, rout head-down offset — decree §1.2).

// --- GPU ground snap, ported from unit_sprite.gdshader (decree §I.7, non-negotiable) ---
// Same heightmap decode math and uniform names as the sprite shader. Adaptation,
// not a byte-identical port: the sprite shader snaps a billboard's WORLD position
// directly (it builds POSITION itself); a skinned mesh must instead nudge VERTEX
// in OBJECT space, converted through the model's Y-scale, since MODEL_MATRIX has
// already been applied conceptually by the time VERTEX reaches the vertex stage.
// Regiments only ever yaw (rotate about world Y), so the object Y axis stays
// parallel to world Y and this conversion is exact, not approximate.
uniform bool ground_snap_enabled = false;
uniform sampler2D terrain_heightmap : hint_default_black, filter_linear, repeat_disable;
uniform vec2 terrain_size = vec2(200.0, 200.0);
uniform float terrain_cells = 129.0;
uniform float terrain_height_scale = 15.0;
uniform float terrain_base_y = 0.0;
uniform float ground_anchor_offset = 0.0;  // mesh origin is already at the feet (export convention)

varying flat float v_visible;

// Reconstruct one bone's object-space skinning matrix at frame f from 3 RGBAH
// texels. Each texel is one row of a row-major 3x4 affine matrix; texel.w is
// that row's translation component. See vat_library.gd's header comment for the
// exact byte layout the Blender baker must match.
mat4 bone_mat(int b, int f) {
	vec4 r0 = texelFetch(bone_vat, ivec2(b * 3 + 0, f), 0);
	vec4 r1 = texelFetch(bone_vat, ivec2(b * 3 + 1, f), 0);
	vec4 r2 = texelFetch(bone_vat, ivec2(b * 3 + 2, f), 0);
	return mat4(
		vec4(r0.x, r1.x, r2.x, 0.0),
		vec4(r0.y, r1.y, r2.y, 0.0),
		vec4(r0.z, r1.z, r2.z, 0.0),
		vec4(r0.w, r1.w, r2.w, 1.0));
}

void vertex() {
	int clip = clamp(int(INSTANCE_CUSTOM.x + 0.5), 0, 63);
	float clip_start = INSTANCE_CUSTOM.y;
	float variant_bits = INSTANCE_CUSTOM.z;
	int flags = int(INSTANCE_CUSTOM.w + 0.5);

	bool one_shot_clamp = (flags & 1) == 1;
	bool hidden = (flags & 2) == 2;
	v_visible = hidden ? 0.0 : 1.0;

	bool is_locomotion = ((clip_locomotion_mask >> clip) & 1) == 1;
	float rate = is_locomotion ? max(locomotion_rate_scale, 0.0) : 1.0;

	int len = max(clip_len[clip], 1);
	float t = (battle_time - clip_start) * clip_fps * rate;
	bool loops = (((clip_loop_mask >> clip) & 1) == 1) && !one_shot_clamp;
	int frame_in_clip = loops ? int(mod(t, float(len))) : min(max(int(t), 0), len - 1);
	int f = clamp(clip_row[clip] + frame_in_clip, 0, max(bone_vat_height - 1, 0));

	int b0 = int(COLOR.r * 255.0 + 0.5);
	int b1 = int(COLOR.b * 255.0 + 0.5);
	float w0 = COLOR.g;
	float w1 = COLOR.a;

	mat4 skin = bone_mat(b0, f) * w0 + bone_mat(b1, f) * w1;
	vec4 skinned = skin * vec4(VERTEX, 1.0);
	VERTEX = skinned.xyz;
	NORMAL = normalize(mat3(skin) * NORMAL);

	UV.x += float(int(mod(variant_bits, float(max(variant_uv_count, 1))))) / float(max(variant_uv_count, 1));

	if (ground_snap_enabled) {
		vec4 world_origin = MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0);
		vec2 norm = clamp((world_origin.xz + terrain_size * 0.5) / terrain_size, 0.0, 1.0);
		vec2 uv = (norm * (terrain_cells - 1.0) + 0.5) / terrain_cells;
		float h = textureLod(terrain_heightmap, uv, 0.0).r;
		float ground_y = terrain_base_y + (h - 0.5) * terrain_height_scale;
		float scale_y = length(MODEL_MATRIX[1].xyz);
		if (scale_y > 0.0001) {
			VERTEX.y += (ground_y + ground_anchor_offset - world_origin.y) / scale_y;
		}
	}
}

void fragment() {
	if (v_visible < 0.5) {
		discard;
	}
	vec4 tex_color = texture(albedo_tex, UV);
	if (tex_color.a < 0.5) {
		discard;
	}
	ALBEDO = tex_color.rgb * team_tint.rgb;
}
