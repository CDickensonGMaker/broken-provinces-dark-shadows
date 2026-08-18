class_name BattleRiver
extends RefCounted

## One battle-scale river: a meandering polyline roughly along Z through x ~ 0, so it
## crosses the deployment line (DeploymentManager splits armies at x = 0) - the classic
## river-battle layout. Pure data + deterministic tracing; the carve/mesh/bridge passes
## live in BiomeTerrain. All randomness derives from the seed passed in, never from time.
##
## OWNER RULING 2026-08-17: "people shouldn't be able to cross the water without a
## bridge." Crossing sites no longer shallow the carve - the channel is full depth
## end to end (a continuous navmesh hole) and each site gets a wooden bridge instead.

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
## Bridge sites: indices into `points`. Placed by place_crossings().
var crossing_indices: PackedInt32Array = PackedInt32Array()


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


## Pick `crossing_count` bridge sites spread along the channel, away from the Z edges.
## Deterministic from the seed; jitter keeps the spacing from reading as a metronome.
func place_crossings(crossing_count: int, rng_seed: int) -> void:
	crossing_indices.clear()
	if points.size() < 4 or crossing_count <= 0:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed

	var total: float = length()
	for f in range(crossing_count):
		var frac: float = lerpf(0.18, 0.82, (float(f) + 0.5) / float(crossing_count))
		frac += rng.randf_range(-0.04, 0.04)
		var target: float = clampf(frac, 0.12, 0.88) * total
		crossing_indices.append(_index_at_arc(target))


func _index_at_arc(target: float) -> int:
	for i in range(arc.size()):
		if arc[i] >= target:
			return i
	return arc.size() - 1


## Downstream heading at a point, unit XZ. Bridges span the channel along its
## perpendicular so the deck meets both banks square-on.
func tangent_at(point_index: int) -> Vector2:
	var i: int = clampi(point_index, 0, points.size() - 1)
	if points.size() < 2:
		return Vector2(0.0, 1.0)
	if i == 0:
		return (points[1] - points[0]).normalized()
	if i == points.size() - 1:
		return (points[i] - points[i - 1]).normalized()
	var d_in: Vector2 = (points[i] - points[i - 1]).normalized()
	var d_out: Vector2 = (points[i + 1] - points[i]).normalized()
	return ((d_in + d_out) * 0.5).normalized()
