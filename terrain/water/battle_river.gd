class_name BattleRiver
extends RefCounted

## One battle-scale river: a meandering polyline roughly along Z through x ~ 0, so it
## crosses the deployment line (DeploymentManager splits armies at x = 0) - the classic
## river-battle layout. Pure data + deterministic tracing; the carve/mesh passes live in
## BiomeTerrain. All randomness derives from the seed passed in, never from time.

## Along-channel half-length of a ford's full-shallow section. 9 m each way gives an
## 18 m shallow corridor; Recast erodes agent_radius (3 m) off each steep neighbour,
## leaving >= 12 m of walkable crossing - comfortably over 3x agent radius.
const FORD_HALF_LEN_M: float = 9.0
## Along-channel run over which a ford's shallow bed drops to full channel depth.
## DELIBERATELY SHORT: ~2.3 m of extra depth over 2 m is ~60 deg, so the ford bed and
## the deep bed never connect on the navmesh - otherwise regiments would path down a
## ford and march the riverbed underwater to the next crossing.
const FORD_TAPER_M: float = 2.0

## Fraction of the map's shorter side the meander may push the river off centre.
## 0.15 keeps the whole channel outside the deployment bands (inner lip at 0.28).
const MAX_OFFSET_FRACTION: float = 0.15

## World-space metres between successive polyline points.
const POINT_SPACING_M: float = 3.0
## The trace overshoots the Z edges so the boundary heightmap rows get the full carve
## and the channel hole reaches the map wall instead of leaving a walkable end-run.
const EDGE_OVERSHOOT_M: float = 6.0

var points: PackedVector2Array = PackedVector2Array()
var widths: PackedFloat32Array = PackedFloat32Array()
## Cumulative arc length per point, metres from the first point.
var arc: PackedFloat32Array = PackedFloat32Array()
var ford_point_indices: PackedInt32Array = PackedInt32Array()
var ford_arcs: PackedFloat32Array = PackedFloat32Array()


static func trace(terrain_size: Vector2, rng_seed: int, cfg: Dictionary) -> BattleRiver:
	var river := BattleRiver.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed

	var width_min: float = cfg.get("width_min", 6.0)
	var width_max: float = cfg.get("width_max", 12.0)

	var half_z: float = terrain_size.y * 0.5 + EDGE_OVERSHOOT_M
	var max_off: float = minf(terrain_size.x, terrain_size.y) * MAX_OFFSET_FRACTION
	var base_off: float = rng.randf_range(-0.35, 0.35) * max_off

	var amp1: float = max_off * rng.randf_range(0.55, 0.85)
	var amp2: float = max_off * 0.30
	var k1: float = rng.randf_range(0.6, 1.1)
	var k2: float = rng.randf_range(1.7, 2.6)
	var p1: float = rng.randf() * TAU
	var p2: float = rng.randf() * TAU
	var wk: float = rng.randf_range(1.5, 3.0)
	var wp: float = rng.randf() * TAU

	var span: float = half_z * 2.0
	var count: int = maxi(int(span / POINT_SPACING_M) + 1, 8)
	var run: float = 0.0
	for i in range(count):
		var t: float = float(i) / float(count - 1)
		var z: float = -half_z + span * t
		var x: float = base_off + amp1 * sin(TAU * (k1 * t) + p1) + amp2 * sin(TAU * (k2 * t) + p2)
		x = clampf(x, -max_off, max_off)
		var w: float = lerpf(width_min, width_max, 0.5 + 0.5 * sin(TAU * wk * t + wp))
		var p := Vector2(x, z)
		if i > 0:
			run += p.distance_to(river.points[i - 1])
		river.points.append(p)
		river.widths.append(w)
		river.arc.append(run)
	return river


func length() -> float:
	if arc.is_empty():
		return 0.0
	return arc[arc.size() - 1]


## Pick `ford_count` crossing sites spread along the channel, away from the Z edges.
## Deterministic from the seed; jitter keeps the spacing from reading as a metronome.
func place_fords(ford_count: int, rng_seed: int) -> void:
	ford_point_indices.clear()
	ford_arcs.clear()
	if points.size() < 4 or ford_count <= 0:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed

	var total: float = length()
	for f in range(ford_count):
		var frac: float = lerpf(0.18, 0.82, (float(f) + 0.5) / float(ford_count))
		frac += rng.randf_range(-0.04, 0.04)
		var target: float = clampf(frac, 0.12, 0.88) * total
		ford_point_indices.append(_index_at_arc(target))
		ford_arcs.append(target)


func _index_at_arc(target: float) -> int:
	for i in range(arc.size()):
		if arc[i] >= target:
			return i
	return arc.size() - 1


## 1.0 at a ford centre, 0.0 in full channel; smooth taper between. Drives how the
## carve pass shallows and widens the crossing.
func ford_factor(point_index: int) -> float:
	if ford_arcs.is_empty():
		return 0.0
	var s: float = arc[point_index]
	var best: float = 0.0
	for fa in ford_arcs:
		var d: float = absf(s - fa)
		best = maxf(best, 1.0 - smoothstep(FORD_HALF_LEN_M, FORD_HALF_LEN_M + FORD_TAPER_M, d))
	return best
