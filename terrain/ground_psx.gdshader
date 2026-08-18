shader_type spatial;
render_mode cull_back;

// PSX-flavoured terrain surface, replacing the single-texture StandardMaterial3D that
// read as "old daggerfall style terrain generator" (owner ruling 2026-08-17). Three
// cheap moves, every blend quantized into hard bands - no smooth gradients:
//   1. Two-way splat by SLOPE: flat ground wears the biome floor, steep ground the
//      biome's rock/dirt sheet. The blend snaps to 4 levels.
//   2. A large-scale value-noise TINT (~tint_period_m period, +/-tint_amount
//      luminance, 3 bands) breaks the wallpaper tiling without new textures.
//   3. Per-vertex river-bank darkening (COLOR.r, baked by biome_terrain from the
//      carve's water record) - wet banks and a dark bed under the water sheet.
// Textures come from the existing biome set, nearest-filtered; uniforms are fed by
// BiomeTerrain._apply_material().

uniform sampler2D tex_flat : source_color, filter_nearest, repeat_enable;
uniform sampler2D tex_steep : source_color, filter_nearest, repeat_enable;
uniform vec4 albedo_tint : source_color = vec4(1.0);
// Texture repeats across the whole 0..1 terrain UV sheet; terrain_size / uv_meters.
uniform vec2 uv_tiles = vec2(16.0, 16.0);

// Slope proxy is (1 - world_normal.y): 0.08 ~ 23 deg, 0.22 ~ 38 deg. Between them the
// splat steps from floor to rock in quarters.
uniform float steep_start : hint_range(0.0, 1.0) = 0.08;
uniform float steep_full : hint_range(0.0, 1.0) = 0.22;
uniform float splat_bands : hint_range(1.0, 8.0) = 3.0;

uniform float tint_period_m : hint_range(10.0, 200.0) = 48.0;
uniform float tint_amount : hint_range(0.0, 0.5) = 0.10;

uniform float wet_darken : hint_range(0.0, 1.0) = 0.45;

varying vec3 v_world;
varying float v_slope;
varying float v_wet;

float ground_hash(vec2 p) {
	return fract(sin(dot(p, vec2(157.3, 269.5))) * 43758.5453);
}

float ground_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = ground_hash(i);
	float b = ground_hash(i + vec2(1.0, 0.0));
	float c = ground_hash(i + vec2(0.0, 1.0));
	float d = ground_hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_slope = 1.0 - clamp(wn.y, 0.0, 1.0);
	v_wet = COLOR.r;
}

void fragment() {
	vec2 uv = UV * uv_tiles;
	vec3 floor_col = texture(tex_flat, uv).rgb;
	vec3 steep_col = texture(tex_steep, uv).rgb;

	// Banded slope splat: quantized so the rock breaks out in hard terraces, the way a
	// 90s engine switched tiles, not a modern smooth splatmap ramp.
	float w = smoothstep(steep_start, steep_full, v_slope);
	w = floor(w * splat_bands + 0.5) / splat_bands;
	vec3 albedo = mix(floor_col, steep_col, w) * albedo_tint.rgb;

	// Large-scale luminance patchwork, 3 hard bands - kills the tiling read at range.
	float n = ground_noise(v_world.xz / tint_period_m);
	float n_band = floor(n * 3.0) / 2.0;
	albedo *= 1.0 + (n_band - 0.5) * 2.0 * tint_amount;

	// Wet river banks / bed, in bands. COLOR.r is 0 on dry ground.
	float wet = floor(clamp(v_wet, 0.0, 1.0) * 3.0 + 0.5) / 3.0;
	albedo *= mix(1.0, 1.0 - wet_darken, wet);

	ALBEDO = albedo;
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	SPECULAR = 0.1;
}
