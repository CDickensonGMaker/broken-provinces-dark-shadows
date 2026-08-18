shader_type spatial;
render_mode cull_back, depth_draw_always;

// Adapted from RECONgame terrain/water/water_static.gdshader (post-d520cfa3: authored
// for cull_back against the river strip winding BiomeTerrain._append_river_strip emits),
// then PSX-ified 2026-08-17 per owner ruling: "the modern water we have with the old 90s
// ground textures don't seem to match up." Everything smooth is now stepped:
//   - sample coords snap to a coarse world grid (chunky noise texels)
//   - ripple phase advances in discrete ticks, so the surface "ticks" like 90s water
//   - the ripple normal is snapped to a coarse direction lattice (faceted glint)
//   - fresnel and the final colour are posterized into hard bands, ordered-dithered
// No material in code sets any uniform - the defaults ARE the look.
//
// Vertex COLOR contract, baked by biome_terrain.gd:
//   R = shore proximity (0 at the waterline, 1 mid-channel)
//   G = depth, 0..1 over DEPTH_COLOR_RANGE_M
//   B = 0 standing water | 0.02..0.98 flow heading as angle/TAU
// The mesh carries NO ARRAY_TANGENT, so this writes NORMAL directly and never
// NORMAL_MAP - a tangent-space normal would resolve against a zero tangent.
uniform vec3 col_shallow : source_color = vec3(0.24, 0.30, 0.28);
uniform vec3 col_deep : source_color = vec3(0.05, 0.09, 0.10);
uniform vec3 col_silt : source_color = vec3(0.25, 0.22, 0.14);
uniform vec3 col_sky : source_color = vec3(0.62, 0.68, 0.74);
uniform vec3 col_foam : source_color = vec3(0.72, 0.73, 0.68);

uniform float alpha_shallow : hint_range(0.0, 1.0) = 0.55;
uniform float alpha_deep : hint_range(0.0, 1.0) = 0.93;
uniform float sky_strength : hint_range(0.0, 1.0) = 0.30;
uniform float silt_show : hint_range(0.0, 1.0) = 0.50;

// Raised from 0.12/0.28: a mirror-smooth lobe is the "modern" read. The glint survives
// as blocky facets off the quantized normal instead.
uniform float rough_calm : hint_range(0.0, 1.0) = 0.35;
uniform float rough_murky : hint_range(0.0, 1.0) = 0.50;

uniform float ripple_scale : hint_range(0.05, 2.0) = 0.45;
uniform float ripple_steepness : hint_range(0.0, 3.0) = 0.85;
uniform float flow_speed : hint_range(0.0, 1.0) = 0.30;
uniform float still_speed : hint_range(0.0, 0.5) = 0.05;
uniform vec2 still_drift = vec2(1.0, 0.3);

uniform float foam_strength : hint_range(0.0, 1.0) = 0.55;
uniform float shore_fade : hint_range(0.02, 1.0) = 0.30;
uniform float murk_scale : hint_range(0.5, 12.0) = 1.2;
uniform float world_uv_scale = 0.05;

// PSX controls. uv_grid = virtual texels per metre (3 -> ~33 cm chunks); tick_hz =
// animation steps per second; color_bands = posterize levels; normal_steps = ripple
// normal lattice; fresnel_bands = rim steps.
uniform float uv_grid : hint_range(1.0, 16.0) = 3.0;
uniform float tick_hz : hint_range(1.0, 30.0) = 8.0;
uniform float color_bands : hint_range(2.0, 16.0) = 4.0;
uniform float normal_steps : hint_range(1.0, 16.0) = 4.0;
uniform float fresnel_bands : hint_range(1.0, 8.0) = 3.0;

varying vec3 v_world;
varying float v_depth;
varying float v_shore;
varying float v_flow;

float water_hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float water_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = water_hash(i);
	float b = water_hash(i + vec2(1.0, 0.0));
	float c = water_hash(i + vec2(0.0, 1.0));
	float d = water_hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float water_fbm(vec2 p, int octaves) {
	float value = 0.0;
	float amplitude = 0.5;
	float frequency = 1.0;
	for (int i = 0; i < octaves; i++) {
		value += amplitude * water_noise(p * frequency);
		amplitude *= 0.5;
		frequency *= 2.0;
	}
	return value;
}

// 4x4 Bayer matrix, 0..1. Breaks the posterize bands into the classic ordered
// screen-door instead of clean contour lines.
float bayer4(vec2 frag) {
	int x = int(mod(frag.x, 4.0));
	int y = int(mod(frag.y, 4.0));
	int idx = y * 4 + x;
	int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return float(m[idx]) / 16.0;
}

// Three crossing sine trains with analytic derivatives -> a world-space normal, then
// the gradient is SNAPPED to a coarse lattice so the surface reads as tilted facets.
vec3 water_ripple_normal(vec2 p, vec2 flow, float t, float steep, float steps) {
	vec2 d1 = normalize(flow + vec2(0.35, -0.20));
	vec2 d2 = normalize(flow + vec2(-0.55, 0.40));
	vec2 d3 = normalize(vec2(flow.y, -flow.x) + flow * 0.25);

	float p1 = dot(p, d1) * 1.90 + t * 1.10;
	float p2 = dot(p, d2) * 3.70 + t * 1.75;
	float p3 = dot(p, d3) * 0.85 + t * 0.45;

	vec2 grad = d1 * (0.55 * 1.90 * cos(p1))
			+ d2 * (0.26 * 3.70 * cos(p2))
			+ d3 * (0.80 * 0.85 * cos(p3));

	grad = floor(grad * steps + 0.5) / steps;

	return normalize(vec3(-grad.x * steep, 1.0, -grad.y * steep));
}

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_shore = COLOR.r;
	v_depth = COLOR.g;
	v_flow = COLOR.b;
}

void fragment() {
	// Channels carry their own downstream heading; standing water drifts globally.
	float is_channel = step(0.001, v_flow);
	float ang = (v_flow - 0.02) / 0.96 * TAU;
	vec2 flow = mix(normalize(still_drift), vec2(cos(ang), sin(ang)), is_channel);
	float speed = mix(still_speed, flow_speed, is_channel);

	// Coarse world grid + stepped time: the two quantizations that make it read 90s.
	vec2 wuv = floor(v_world.xz * uv_grid) / uv_grid;
	float t_tick = floor(TIME * tick_hz) / tick_hz;
	float dither = bayer4(FRAGCOORD.xy) - 0.5;

	vec3 n_world = water_ripple_normal(wuv * ripple_scale, flow,
			t_tick * speed * 6.0, ripple_steepness, normal_steps);
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	vec2 uv1 = wuv * world_uv_scale + flow * t_tick * speed * 0.15;
	vec2 uv2 = wuv * world_uv_scale + flow * t_tick * speed * 0.105 + vec2(0.37, 0.17);
	float murk = (water_fbm(uv1 * murk_scale, 2) + water_fbm(uv2 * murk_scale, 2)) * 0.5;

	float d = clamp(v_depth, 0.0, 1.0);
	vec3 body = mix(col_shallow, col_deep, d);
	body = mix(body, col_silt, (1.0 - d) * silt_show * murk);
	body *= mix(0.88, 1.08, murk);

	// Rim light in hard steps, not the smooth pow(1-NdotV, 5) mirror ramp.
	float fres = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	fres = floor(fres * fres * fresnel_bands + dither) / fresnel_bands;
	fres = clamp(fres, 0.0, 1.0);
	body = mix(body, col_sky, fres * sky_strength);

	// Foam as a hard-edged stepped band along the shore.
	float edge = 1.0 - smoothstep(0.0, shore_fade, v_shore);
	float fnoise = water_fbm(wuv * 0.55 + flow * (t_tick * speed * 0.6), 2);
	float foam = step(0.62, edge * (0.55 + fnoise * 0.9)) * foam_strength;
	body = mix(body, col_foam, foam);

	// Posterize AFTER all mixes so the bands cut across depth, murk, rim and foam at
	// once - one palette, ordered-dithered at the band seams.
	body = clamp(floor(body * color_bands + dither) / color_bands, vec3(0.0), vec3(1.0));

	float a = mix(alpha_shallow, alpha_deep, d);
	a = mix(a, 1.0, fres * 0.5);
	a = max(a, foam * 0.9);
	a *= smoothstep(0.0, shore_fade, v_shore);
	a = floor(a * 8.0 + dither) / 8.0;

	ALBEDO = body;
	ALPHA = clamp(a, 0.0, 1.0);
	ROUGHNESS = clamp(mix(rough_calm, rough_murky, murk) + foam * 0.5, 0.0, 1.0);
	SPECULAR = 0.4;
	METALLIC = 0.0;
}
