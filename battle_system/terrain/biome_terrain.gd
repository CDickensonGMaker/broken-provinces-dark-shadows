# Battle terrain surface driven by the res://terrain/ engine.
# Drop-in for DaggerfallTerrain: same group, same query methods, same nav contract.
class_name BiomeTerrain
extends Node3D

## Emitted once the mesh, collision and first navigation bake are all live. Consumers
## that need walkable ground must await this rather than guessing at a timer.
signal terrain_ready

@export var terrain_size: Vector2 = Vector2(200, 200)
## Authored request for mesh density. Snapped up to a 2^n+1 grid so the heightmap has no
## half-cell tail, and floored so the engine's relief survives the mesh it is sampled onto.
@export var terrain_resolution: int = 64
@export var height_scale: float = 15.0
## Key into BiomeProfiles.PROFILES. It is the ONLY authority on terrain shape, ground
## palette and dressing density - there is no second preset knob to disagree with it.
@export var biome: String = BiomeProfiles.DEFAULT_BIOME
@export var terrain_seed: int = -1

const MIN_CELLS: int = 65
const MAX_CELLS: int = 257

## Deployment happens in a strip at each end of the X axis (DeploymentManager splits the
## map at x = 0 and clamps each side inside the bounds). Regiments cannot hold formation
## on a ridge, so those strips are levelled toward their own mean before the mesh is built
## - moving the zones instead would leave the two armies looking at each other across a
## wall. The taper means the middle of the field keeps every metre of its relief.
const DEPLOY_BAND_FRACTION: float = 0.22
const DEPLOY_FLATTEN_STRENGTH: float = 0.75

## Thermal-erosion passes that shed material off any slope steeper than the agent can
## walk. Without this a high-relief map (cliff_edge authors 35 m over 220 m) grows a ridge
## the navigation mesh cannot cross, and the two armies get a beautiful field they can
## never reach each other across. The cost is that the sharpest ridges soften.
const TALUS_PASSES: int = 6
## Headroom below the nav bake's max slope, so a cell that only just survives the limiter
## is still comfortably walkable after the mesh is triangulated.
const TALUS_SLOPE_MARGIN_DEG: float = 6.0

## River channel carve. Water is a NAVMESH HOLE: the channel banks are cut steeper than
## MAX_WALKABLE_SLOPE so Recast drops the whole channel on its own - no NavigationLink3D,
## no cost grid. 3.0 m over a 2.0 m shoulder is ~56 deg on the mesh even when the channel
## runs diagonal to the cell grid. OWNER RULING 2026-08-17: "people shouldn't be able to
## cross the water without a bridge" - the channel carves to FULL depth end to end (no
## shallow ford grading anywhere), and every crossing site gets a wooden bridge instead.
const RIVER_CARVE_M: float = 3.0
const RIVER_SHOULDER_M: float = 2.0
## Hard ceiling on any single cell's carve, guarding the map's vertical budget.
const RIVER_CARVE_MAX_M: float = 3.0
## Approach terrain around a crossing is levelled toward the crossing's own height with
## the same lerp-and-taper idiom as _flatten_deployment_bands, so both banks meet the
## bridge aprons at near-equal height and the walk-downs stay under the walkable slope.
## Radius covers the apron tips (max half-span ~11 m) with real strength.
const CROSSING_GRADE_RADIUS_M: float = 16.0
const CROSSING_GRADE_STRENGTH: float = 0.85
## Fraction of a cell's carve that becomes standing water above the bed: full channel
## (3.0 m) holds ~2.16 m of water - past wading everywhere.
const WATER_DEPTH_RATIO: float = 0.72
## Water sheet seating, ported from RECONgame water_system.gd (post-d520cfa3 winding fix).
const CHANNEL_WATER_DEPTH_M: float = 2.0
const RIVER_RECESS_M: float = 0.1
## Metres of depth that map to full "deep" in the water shader's vertex-colour contract.
const DEPTH_COLOR_RANGE_M: float = 2.5
## Offsets into the terrain seed stream (engine uses +100..+400, +1000 internally).
## CROSSING_SEED_OFFSET keeps the old ford-placement stream so maps keep their sites.
const RIVER_SEED_OFFSET: int = 500
const CROSSING_SEED_OFFSET: int = 501

## Procedural PSX wooden bridge, one per crossing site. The DECK is the only collider:
## a box on layer 1 in "navigation_geometry", spawned during terrain build - so it is
## in the tree before BiomeTerrain's own first bake AND BattleTerrain's post-dressing
## rebake. Rails and posts are visual-only; a rail collider would erode the deck's
## walkable strip to nothing.
##
## DECK_WIDTH is the walking corridor (along the river). Recast erodes AGENT_RADIUS
## (3 m) from EACH free edge, so a 14 m deck leaves an 8 m walkable lane; the 6 m plank
## deck first sketched would erode to zero and the map would have no crossing at all.
const BRIDGE_DECK_WIDTH_M: float = 14.0
## Deck runs this far past the carve shoulder onto each bank, overlapping graded ground
## so bake voxels merge deck and bank into one region (gap always < AGENT_MAX_CLIMB).
const BRIDGE_APRON_M: float = 3.0
const BRIDGE_DECK_THICKNESS_M: float = 0.35
## Deck top sits this far above the higher bank end - a visible lip, well under climb.
const BRIDGE_DECK_LIP_M: float = 0.15
const BRIDGE_RAIL_HEIGHT_M: float = 0.9
const BRIDGE_RAIL_WIDTH_M: float = 0.25
const BRIDGE_POST_SIZE_M: float = 0.6
## Fraction of the half-span where the two support-post pairs stand (over the channel).
const BRIDGE_POST_SPAN_FRACTION: float = 0.45
## Plank pitch along the deck; alternating tint sells the plank read at zero texture cost.
const BRIDGE_PLANK_PITCH_M: float = 1.0
const BRIDGE_WOOD_A: Color = Color(0.33, 0.24, 0.15)
const BRIDGE_WOOD_B: Color = Color(0.28, 0.20, 0.12)
const BRIDGE_WOOD_RAIL: Color = Color(0.24, 0.17, 0.11)
const BRIDGE_WOOD_POST: Color = Color(0.20, 0.14, 0.09)

## Authored bridge GLBs are PREFERRED when present (deterministic pick by crossing
## ordinal); the procedural plank bridge is the fallback so a river map never ships
## bridgeless. GLB contract: origin at deck-centre midspan y = 0, +X = crossing
## direction, deck top arcs +1.2..+1.8 above origin, span ~14-20 m.
const BRIDGE_MODEL_DIR: String = "res://assets/models/bridges/"
const BRIDGE_MODEL_VARIANTS: Array[String] = [
	"bridge_wood_a.glb", "bridge_wood_b.glb", "bridge_wood_c.glb",
]
## Collider profile for an arched GLB deck: apron ends this high above the origin,
## midspan flat this high - three box segments track the arc so units walk ON the
## visible deck instead of through it.
const BRIDGE_GLB_END_TOP_M: float = 0.15
const BRIDGE_GLB_MID_TOP_M: float = 1.3

## Wet-bank vertex darkening for the ground shader: metres of standing water that read
## as fully wet, and how far (in cells) the damp stain climbs the banks.
const WETNESS_FULL_DEPTH_M: float = 1.0
const WETNESS_SPREAD_CELLS: int = 2

const WATER_SHADER: Shader = preload("res://terrain/water/water_static.gdshader")
const GROUND_SHADER: Shader = preload("res://terrain/ground_psx.gdshader")

var mesh_instance: MeshInstance3D
var collision_shape: CollisionShape3D
var static_body: StaticBody3D
var nav_region: NavigationRegion3D
var engine: TerrainEngine
var storage: HeightmapStorage
## Water surface visual only: NEVER a collider on layer 1 and NEVER in the
## "navigation_geometry" group, or the bake parses it and fills the channel hole back in.
var water_instance: MeshInstance3D

var _cells: int = 129
var _min_height: float = 0.0
var _max_height: float = 0.0
var _is_ready: bool = false
var _rivers: Array[BattleRiver] = []
## Per-cell standing-water depth in metres (0 = dry). Same layout as storage.data.
var _water_depth: PackedFloat32Array = PackedFloat32Array()
## Per-cell flag for carved river cells; the talus limiter must skip these or it shovels
## the deliberately over-steep banks back under the walkable slope.
var _river_mask: PackedByteArray = PackedByteArray()
## Per-cell wet-bank factor 0..1, dilated from _water_depth; baked into terrain vertex
## COLOR.r for the ground shader's dark wet-bank band. Empty when the map has no river.
var _wetness: PackedFloat32Array = PackedFloat32Array()
## Bridge roots (one per crossing), freed on regenerate. The deck StaticBody3D under
## each is on layer 1 + "navigation_geometry" so every bake sees it.
var _bridge_nodes: Array[Node3D] = []
## Cached heightmap texture for GPU ground snapping; cleared on regenerate.
var _height_texture: ImageTexture = null


func _ready() -> void:
	add_to_group("terrain")
	_generate_terrain()


## Peak-to-valley relief of the generated surface, in meters.
func get_relief() -> float:
	return _max_height - _min_height


func get_height_bounds() -> Vector2:
	return Vector2(_min_height, _max_height)


func is_terrain_ready() -> bool:
	return _is_ready


func _effective_height_scale() -> float:
	return TerrainConfig.clamp_height_scale(height_scale)


## Cells are derived from the map's own extent so metres-per-cell stays roughly constant
## across a 160 m village and a 600 m stress map; terrain_resolution only raises the floor.
func _resolve_cells() -> int:
	var target: int = int(maxf(terrain_size.x, terrain_size.y) / 2.0)
	target = maxi(target, terrain_resolution)
	var p: int = 64
	while p < target and p < MAX_CELLS - 1:
		p *= 2
	return clampi(p + 1, MIN_CELLS, MAX_CELLS)


func _generate_terrain() -> void:
	_cells = _resolve_cells()
	_build_heightmap()

	var mesh: ArrayMesh = _create_terrain_mesh()

	mesh_instance = MeshInstance3D.new()
	mesh_instance.name = "TerrainMesh"
	mesh_instance.mesh = mesh
	mesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(mesh_instance)

	_setup_collision(mesh)
	_setup_navigation()
	_apply_material()
	_build_water_surface()
	# Water must be carved OUT of the navmesh before any bake, or the riverbed
	# is walkable and armies wade across (his report 2026-08-19).
	_carve_water_from_navmesh()
	# Bridges spawn HERE, synchronously, so their deck colliders are in
	# "navigation_geometry" before _first_bake (deferred above) ever runs - and
	# BattleTerrain's post-dressing rebake picks them up again for free.
	_spawn_bridges()


func _build_heightmap() -> void:
	var profile: Dictionary = BiomeProfiles.get_profile(biome)

	if engine == null:
		engine = TerrainEngine.new()
	engine.terrain_size = _cells
	engine.set_preset(BiomeProfiles.preset_of(biome))
	for key: String in profile.get("params", {}):
		engine.params[key] = profile["params"][key]
	engine.target_relief = BiomeProfiles.relief_ratio_of(biome)
	engine.generate(terrain_seed)

	var scale_m: float = _effective_height_scale()
	storage = HeightmapStorage.new(_cells, maxf(terrain_size.x, terrain_size.y), scale_m)
	storage.data = engine.heightmap_data.duplicate()

	_flatten_deployment_bands()
	_carve_rivers()
	_apply_talus_limit()
	_measure_bounds()
	TerrainZoning.configure(_min_height, _max_height, profile.get("woods_bias", 0.0))


func _flatten_deployment_bands() -> void:
	var band: int = int(float(_cells) * DEPLOY_BAND_FRACTION)
	if band < 2:
		return

	for side in 2:
		var total: float = 0.0
		var count: int = 0
		for cz in range(_cells):
			for i in range(band):
				var cx: int = i if side == 0 else _cells - 1 - i
				total += storage.data[cz * _cells + cx]
				count += 1
		if count == 0:
			continue
		var mean: float = total / float(count)

		for cz in range(_cells):
			for i in range(band):
				var cx: int = i if side == 0 else _cells - 1 - i
				# Full strength at the map edge, nothing at the band's inner lip.
				var taper: float = 1.0 - smoothstep(0.0, float(band), float(i))
				var idx: int = cz * _cells + cx
				storage.data[idx] = lerpf(storage.data[idx], mean,
					taper * DEPLOY_FLATTEN_STRENGTH)


## Cut river channels into the heightmap. Runs BETWEEN _flatten_deployment_bands and
## _apply_talus_limit: the banks must be authored steeper than the walkable slope so the
## nav bake drops the channel by itself, and the talus limiter is masked off river cells
## so it cannot regrade them. Contributions from overlapping path-point discs combine by
## MAX, never sum - summing is how RECON's carve gouged 7.97 m from a 1.2 m constant.
func _carve_rivers() -> void:
	_rivers.clear()
	_water_depth = PackedFloat32Array()
	_river_mask = PackedByteArray()
	_wetness = PackedFloat32Array()

	var river_cfg: Dictionary = BiomeProfiles.river_of(biome)
	if river_cfg.is_empty():
		return

	var scale_m: float = _effective_height_scale()
	if scale_m <= 0.0:
		return

	var total: int = _cells * _cells
	_water_depth.resize(total)
	_water_depth.fill(0.0)
	_river_mask.resize(total)
	_river_mask.fill(0)

	var river_count: int = maxi(int(river_cfg.get("count", 1)), 1)
	for r in range(river_count):
		var river: BattleRiver = BattleRiver.trace(terrain_size,
			engine.seed_value + RIVER_SEED_OFFSET + r * 17, river_cfg)
		_place_crossings(river, int(river_cfg.get("crossings", 3)),
			engine.seed_value + CROSSING_SEED_OFFSET + r * 17)
		_carve_channel(river, scale_m)
		_rivers.append(river)
	_build_wetness_map()


## Bridge sites along the river, then approach grading: terrain near each crossing is
## levelled toward the crossing's own height with the _flatten_deployment_bands
## lerp-and-taper idiom, so the two banks meet the bridge aprons at near-equal height
## and every walk-down stays under the walkable slope. Runs BEFORE the carve, so the
## full-depth channel is then cut straight through the graded ground - the grading
## helps the BRIDGE ends, never the water.
func _place_crossings(river: BattleRiver, crossing_count: int, crossing_seed: int) -> void:
	river.place_crossings(crossing_count, crossing_seed)

	var step_x: float = terrain_size.x / float(_cells - 1)
	var step_z: float = terrain_size.y / float(_cells - 1)
	var half_x: float = terrain_size.x * 0.5
	var half_z: float = terrain_size.y * 0.5

	for fi in river.crossing_indices:
		var centre: Vector2 = river.points[fi]
		var anchor: float = _sample_storage_at(centre)
		var r_cells_x: int = int(ceil(CROSSING_GRADE_RADIUS_M / step_x)) + 1
		var r_cells_z: int = int(ceil(CROSSING_GRADE_RADIUS_M / step_z)) + 1
		var ccx: int = int(round((centre.x + half_x) / step_x))
		var ccz: int = int(round((centre.y + half_z) / step_z))

		for cz in range(maxi(ccz - r_cells_z, 0), mini(ccz + r_cells_z + 1, _cells)):
			for cx in range(maxi(ccx - r_cells_x, 0), mini(ccx + r_cells_x + 1, _cells)):
				var wx: float = cx * step_x - half_x
				var wz: float = cz * step_z - half_z
				var dist: float = Vector2(wx - centre.x, wz - centre.y).length()
				if dist > CROSSING_GRADE_RADIUS_M:
					continue
				var taper: float = 1.0 - smoothstep(0.0, CROSSING_GRADE_RADIUS_M, dist)
				var idx: int = cz * _cells + cx
				storage.data[idx] = lerpf(storage.data[idx], anchor,
					taper * CROSSING_GRADE_STRENGTH)


## Each cell takes its carve from the NEAREST path point only. Never max-of-full-discs
## and NEVER a sum: summed discs are RECON's 7.97 m gouge. Nearest-point keeps the bank
## profile crisp where the channel bends back on itself.
##
## FULL depth everywhere: the old ford shallowing is gone (owner ruling 2026-08-17).
## Bank slope over the walkable limit runs the whole channel, so the navmesh hole is
## continuous from map wall to map wall and the bridges are the only way over.
func _carve_channel(river: BattleRiver, scale_m: float) -> void:
	var step_x: float = terrain_size.x / float(_cells - 1)
	var step_z: float = terrain_size.y / float(_cells - 1)
	var half_x: float = terrain_size.x * 0.5
	var half_z: float = terrain_size.y * 0.5

	var total: int = _cells * _cells
	var best_dist: PackedFloat32Array = PackedFloat32Array()
	best_dist.resize(total)
	best_dist.fill(INF)
	var best_pi: PackedInt32Array = PackedInt32Array()
	best_pi.resize(total)
	best_pi.fill(-1)

	for pi in range(river.points.size()):
		var p: Vector2 = river.points[pi]
		var reach: float = river.widths[pi] * 0.5 + RIVER_SHOULDER_M

		var ccx: int = int(round((p.x + half_x) / step_x))
		var ccz: int = int(round((p.y + half_z) / step_z))
		var r_cells_x: int = int(ceil(reach / step_x)) + 1
		var r_cells_z: int = int(ceil(reach / step_z)) + 1

		for cz in range(maxi(ccz - r_cells_z, 0), mini(ccz + r_cells_z + 1, _cells)):
			for cx in range(maxi(ccx - r_cells_x, 0), mini(ccx + r_cells_x + 1, _cells)):
				var wx: float = cx * step_x - half_x
				var wz: float = cz * step_z - half_z
				var dist: float = Vector2(wx - p.x, wz - p.y).length()
				var idx: int = cz * _cells + cx
				if dist < best_dist[idx]:
					best_dist[idx] = dist
					best_pi[idx] = pi

	for idx in range(total):
		var pi: int = best_pi[idx]
		if pi < 0:
			continue
		var halfw_p: float = river.widths[pi] * 0.5
		var c_m: float = RIVER_CARVE_M * (1.0 - smoothstep(halfw_p,
			halfw_p + RIVER_SHOULDER_M, best_dist[idx]))
		c_m = minf(c_m, RIVER_CARVE_MAX_M)
		if c_m < 0.005:
			continue
		var pre: float = storage.data[idx]
		var post: float = maxf(pre - c_m / scale_m, 0.0)
		storage.data[idx] = post
		var actual_m: float = (pre - post) * scale_m
		_water_depth[idx] = maxf(_water_depth[idx], actual_m * WATER_DEPTH_RATIO)
		if actual_m > 0.02:
			_river_mask[idx] = 1


## Normalized storage height at a map-centered world XZ, bilinear.
func _sample_storage_at(world_xz: Vector2) -> float:
	var fx: float = clampf((world_xz.x + terrain_size.x * 0.5) / terrain_size.x, 0.0, 1.0) \
		* float(_cells - 1)
	var fz: float = clampf((world_xz.y + terrain_size.y * 0.5) / terrain_size.y, 0.0, 1.0) \
		* float(_cells - 1)
	return storage.sample_bilinear(fx, fz)


## Shed material downhill wherever a cell is steeper than a regiment can climb. Operates
## in normalized units, so the threshold is computed from the map's own metres-per-cell.
func _apply_talus_limit() -> void:
	var scale_m: float = _effective_height_scale()
	if scale_m <= 0.0:
		return

	var spacing: float = minf(terrain_size.x, terrain_size.y) / float(_cells - 1)
	var limit_deg: float = maxf(TerrainConfig.MAX_WALKABLE_SLOPE - TALUS_SLOPE_MARGIN_DEG, 5.0)
	var max_step: float = tan(deg_to_rad(limit_deg)) * spacing / scale_m
	if max_step <= 0.0:
		return

	var neighbours: Array[Vector2i] = [
		Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)
	]

	for pass_index in TALUS_PASSES:
		var moved: float = 0.0
		for cz in range(_cells):
			for cx in range(_cells):
				var idx: int = cz * _cells + cx
				var here: float = storage.data[idx]
				if not _river_mask.is_empty() and _river_mask[idx] != 0:
					continue
				for offset: Vector2i in neighbours:
					var nx: int = cx + offset.x
					var nz: int = cz + offset.y
					if nx < 0 or nx >= _cells or nz < 0 or nz >= _cells:
						continue
					var nidx: int = nz * _cells + nx
					if not _river_mask.is_empty() and _river_mask[nidx] != 0:
						continue
					var diff: float = here - storage.data[nidx]
					if diff <= max_step:
						continue
					var transfer: float = (diff - max_step) * 0.25
					storage.data[idx] -= transfer
					storage.data[nidx] += transfer
					here = storage.data[idx]
					moved += transfer
		if moved < 0.0001:
			break


func _measure_bounds() -> void:
	_min_height = INF
	_max_height = -INF
	var scale_m: float = _effective_height_scale()
	for h: float in storage.data:
		var m: float = (h - 0.5) * scale_m
		_min_height = minf(_min_height, m)
		_max_height = maxf(_max_height, m)
	if _min_height == INF:
		_min_height = 0.0
		_max_height = 0.0


## Normalized cell value -> meters, centered so the mid-band of the map sits at y = 0.
func _cell_height(cx: int, cz: int) -> float:
	cx = clampi(cx, 0, _cells - 1)
	cz = clampi(cz, 0, _cells - 1)
	return (storage.data[cz * _cells + cx] - 0.5) * _effective_height_scale()


func _create_terrain_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var step_x: float = terrain_size.x / float(_cells - 1)
	var step_z: float = terrain_size.y / float(_cells - 1)
	var half_x: float = terrain_size.x * 0.5
	var half_z: float = terrain_size.y * 0.5
	var uv_step: float = 1.0 / float(_cells - 1)

	for z in range(_cells - 1):
		for x in range(_cells - 1):
			var x0: float = x * step_x - half_x
			var x1: float = (x + 1) * step_x - half_x
			var z0: float = z * step_z - half_z
			var z1: float = (z + 1) * step_z - half_z

			var v0 := Vector3(x0, _cell_height(x, z), z0)
			var v1 := Vector3(x1, _cell_height(x + 1, z), z0)
			var v2 := Vector3(x0, _cell_height(x, z + 1), z1)
			var v3 := Vector3(x1, _cell_height(x + 1, z + 1), z1)

			var n1: Vector3 = (v1 - v0).cross(v2 - v0).normalized()
			var n2: Vector3 = (v2 - v3).cross(v1 - v3).normalized()

			var uv0 := Vector2(x * uv_step, z * uv_step)
			var uv1 := Vector2((x + 1) * uv_step, z * uv_step)
			var uv2 := Vector2(x * uv_step, (z + 1) * uv_step)
			var uv3 := Vector2((x + 1) * uv_step, (z + 1) * uv_step)

			# COLOR.r = wet-bank factor for the ground shader; 0 on riverless maps.
			var c0 := Color(_cell_wetness(x, z), 0.0, 0.0)
			var c1 := Color(_cell_wetness(x + 1, z), 0.0, 0.0)
			var c2 := Color(_cell_wetness(x, z + 1), 0.0, 0.0)
			var c3 := Color(_cell_wetness(x + 1, z + 1), 0.0, 0.0)

			st.set_normal(n1)
			st.set_uv(uv0)
			st.set_color(c0)
			st.add_vertex(v0)
			st.set_uv(uv1)
			st.set_color(c1)
			st.add_vertex(v1)
			st.set_uv(uv2)
			st.set_color(c2)
			st.add_vertex(v2)

			st.set_normal(n2)
			st.set_uv(uv1)
			st.set_color(c1)
			st.add_vertex(v1)
			st.set_uv(uv3)
			st.set_color(c3)
			st.add_vertex(v3)
			st.set_uv(uv2)
			st.set_color(c2)
			st.add_vertex(v2)

	st.generate_tangents()
	return st.commit()


func _cell_wetness(cx: int, cz: int) -> float:
	if _wetness.is_empty():
		return 0.0
	cx = clampi(cx, 0, _cells - 1)
	cz = clampi(cz, 0, _cells - 1)
	return _wetness[cz * _cells + cx]


## Dilate the carve's water record into a wet-bank stain: a wet cell wets itself fully
## (relative to WETNESS_FULL_DEPTH_M) and its banks at falling strength out to
## WETNESS_SPREAD_CELLS, so the channel rim reads damp and dark under the ground shader
## instead of dry grass running to the waterline.
func _build_wetness_map() -> void:
	_wetness = PackedFloat32Array()
	if _water_depth.is_empty():
		return

	var total: int = _cells * _cells
	_wetness.resize(total)
	_wetness.fill(0.0)

	var spread: int = WETNESS_SPREAD_CELLS
	for cz in range(_cells):
		for cx in range(_cells):
			var best: float = 0.0
			for dz in range(-spread, spread + 1):
				var nz: int = cz + dz
				if nz < 0 or nz >= _cells:
					continue
				for dx in range(-spread, spread + 1):
					var nx: int = cx + dx
					if nx < 0 or nx >= _cells:
						continue
					var d: float = _water_depth[nz * _cells + nx]
					if d <= 0.0:
						continue
					var ring: int = maxi(absi(dx), absi(dz))
					var fall: float = 1.0 - float(ring) / float(spread + 1)
					best = maxf(best, clampf(d / WETNESS_FULL_DEPTH_M, 0.0, 1.0) * fall)
			_wetness[cz * _cells + cx] = best


func _setup_collision(mesh: ArrayMesh) -> void:
	static_body = StaticBody3D.new()
	static_body.name = "TerrainBody"
	static_body.collision_layer = 1
	static_body.collision_mask = 0
	static_body.add_to_group("navigation_geometry")
	add_child(static_body)

	collision_shape = CollisionShape3D.new()
	collision_shape.shape = mesh.create_trimesh_shape()
	static_body.add_child(collision_shape)


func _setup_navigation() -> void:
	nav_region = NavigationRegion3D.new()
	nav_region.name = "TerrainNavRegion"
	add_child(nav_region)
	nav_region.navigation_mesh = _new_navigation_mesh()
	call_deferred("_first_bake")


func _new_navigation_mesh() -> NavigationMesh:
	var nav_mesh := NavigationMesh.new()
	nav_mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nav_mesh.geometry_collision_mask = 1
	nav_mesh.cell_size = TerrainConfig.NAV_CELL_SIZE
	nav_mesh.cell_height = TerrainConfig.NAV_CELL_HEIGHT
	nav_mesh.agent_height = TerrainConfig.AGENT_HEIGHT
	nav_mesh.agent_radius = TerrainConfig.AGENT_RADIUS
	nav_mesh.agent_max_climb = TerrainConfig.AGENT_MAX_CLIMB
	nav_mesh.agent_max_slope = TerrainConfig.MAX_WALKABLE_SLOPE
	nav_mesh.filter_baking_aabb = _bake_aabb()
	nav_mesh.geometry_source_geometry_mode = NavigationMesh.SOURCE_GEOMETRY_GROUPS_WITH_CHILDREN
	nav_mesh.geometry_source_group_name = "navigation_geometry"
	return nav_mesh


## Derived from the map, never hardcoded: a fixed AABB either clips a large map's corners
## off the nav mesh or wastes bake time on empty space around a small one.
func _bake_aabb() -> AABB:
	var margin: float = TerrainConfig.NAV_AABB_MARGIN
	var half_x: float = terrain_size.x * 0.5 + TerrainConfig.AGENT_RADIUS
	var half_z: float = terrain_size.y * 0.5 + TerrainConfig.AGENT_RADIUS
	var low_y: float = _min_height - margin
	var span_y: float = (_max_height + margin) - low_y
	return AABB(
		Vector3(-half_x, low_y, -half_z),
		Vector3(half_x * 2.0, span_y, half_z * 2.0)
	)


func _first_bake() -> void:
	bake_navigation()
	_is_ready = true
	terrain_ready.emit()


## Synchronous bake from the "navigation_geometry" group. Explicit parse + bake rather
## than NavigationRegion3D.bake_navigation_mesh() so a headless probe gets a finished
## mesh in the same call instead of a deferred one it cannot observe.
##
## The result goes into a FRESH NavigationMesh. Baking into the region's current one and
## assigning it back is a no-op setter - the region sees the same instance, never uploads
## the new polygons, and the map ends up empty while the resource looks correct.
func bake_navigation() -> void:
	if nav_region == null:
		return
	var nav_mesh: NavigationMesh = _new_navigation_mesh()

	var source := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(nav_mesh, source, self)
	NavigationServer3D.bake_from_source_geometry_data(nav_mesh, source)
	nav_region.navigation_mesh = nav_mesh


## Rebake to pick up props added to "navigation_geometry" after the terrain was built.
func rebake_navigation() -> void:
	bake_navigation()


## Ground look: the slope-splat PSX shader (terrain/ground_psx.gdshader) instead of the
## old single-texture StandardMaterial3D - that flat wallpaper was the owner's
## "daggerfall style terrain generator vibes" complaint (2026-08-17). Same biome
## textures, nearest-filtered in-shader; only the missing-texture fallback keeps the
## plain green StandardMaterial3D.
func _apply_material() -> void:
	var profile: Dictionary = BiomeProfiles.get_profile(biome)
	var flat_path: String = BiomeProfiles.ground_texture_path(biome)
	var steep_path: String = BiomeProfiles.ground_steep_texture_path(biome)

	var flat_tex: Texture2D = null
	if ResourceLoader.exists(flat_path):
		flat_tex = load(flat_path) as Texture2D

	if flat_tex == null:
		var fallback := StandardMaterial3D.new()
		fallback.albedo_color = Color(0.3, 0.5, 0.2)
		fallback.roughness = 0.9
		fallback.metallic = 0.0
		mesh_instance.material_override = fallback
		return

	var steep_tex: Texture2D = null
	if ResourceLoader.exists(steep_path):
		steep_tex = load(steep_path) as Texture2D

	var material := ShaderMaterial.new()
	material.shader = GROUND_SHADER
	material.set_shader_parameter("tex_flat", flat_tex)
	material.set_shader_parameter("tex_steep", steep_tex if steep_tex else flat_tex)
	material.set_shader_parameter("albedo_tint", profile.get("ground_tint", Color.WHITE))
	var uv_m: float = maxf(profile.get("uv_meters", 12.0), 1.0)
	material.set_shader_parameter("uv_tiles",
		Vector2(terrain_size.x / uv_m, terrain_size.y / uv_m))
	mesh_instance.material_override = material


## One combined ArrayMesh ribbon per map for every river - one draw call, one material.
## Ported from RECONgame water_system.gd with the d520cfa3 winding fix carried: the strip
## indices below are authored for cull_back, and the vertex-colour contract matches the
## shader (R shore, G depth, B flow heading).
func _build_water_surface() -> void:
	if _rivers.is_empty():
		return

	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()

	for river in _rivers:
		_append_river_strip(river, verts, normals, uvs, colors, indices)

	if verts.is_empty():
		return

	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices

	var array_mesh := ArrayMesh.new()
	array_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat := ShaderMaterial.new()
	mat.shader = WATER_SHADER
	array_mesh.surface_set_material(0, mat)

	water_instance = MeshInstance3D.new()
	water_instance.name = "RiverWater"
	water_instance.mesh = array_mesh
	water_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(water_instance)


func _append_river_strip(river: BattleRiver, verts: PackedVector3Array,
		normals: PackedVector3Array, uvs: PackedVector2Array, colors: PackedColorArray,
		indices: PackedInt32Array) -> void:
	var points: PackedVector2Array = river.points
	if points.size() < 2:
		return

	var base: int = verts.size()
	var run_len: float = 0.0
	for i in range(points.size()):
		var p: Vector2 = points[i]
		# Sheet reaches halfway up the shoulder so its rim tucks under the banks.
		var half: float = river.widths[i] * 0.5 + RIVER_SHOULDER_M * 0.5
		var perp: Vector2 = _path_perpendicular(points, i)
		var left: Vector2 = p - perp * half
		var right: Vector2 = p + perp * half
		if i > 0:
			run_len += points[i].distance_to(points[i - 1])

		var bed: float = get_height_at(Vector3(p.x, 0.0, p.y))
		var bank_l: float = get_height_at(Vector3(left.x, 0.0, left.y))
		var bank_r: float = get_height_at(Vector3(right.x, 0.0, right.y))
		# Seat the sheet IN the carved bed, never above the banks it runs between.
		var y: float = minf(bed + CHANNEL_WATER_DEPTH_M, minf(bank_l, bank_r) - RIVER_RECESS_M)
		y = maxf(y, bed + 0.05)

		# Downstream heading -> COLOR.b as angle/TAU, biased into 0.02..0.98 so
		# b == 0.0 stays the unambiguous "standing water" marker the shader tests.
		var tangent := Vector2(-perp.y, perp.x)
		var flow01: float = 0.02 + 0.96 * (fposmod(tangent.angle(), TAU) / TAU)

		var d_mid: float = clampf((y - bed) / DEPTH_COLOR_RANGE_M, 0.0, 1.0)
		var d_l: float = clampf((y - bank_l) / DEPTH_COLOR_RANGE_M, 0.0, 1.0)
		var d_r: float = clampf((y - bank_r) / DEPTH_COLOR_RANGE_M, 0.0, 1.0)

		verts.append(Vector3(left.x, y, left.y))
		normals.append(Vector3.UP)
		uvs.append(Vector2(0.0, run_len))
		colors.append(Color(0.0, d_l, flow01, 1.0))

		verts.append(Vector3(p.x, y, p.y))
		normals.append(Vector3.UP)
		uvs.append(Vector2(0.5, run_len))
		colors.append(Color(1.0, d_mid, flow01, 1.0))

		verts.append(Vector3(right.x, y, right.y))
		normals.append(Vector3.UP)
		uvs.append(Vector2(1.0, run_len))
		colors.append(Color(0.0, d_r, flow01, 1.0))

	for i in range(points.size() - 1):
		var l0: int = base + i * 3
		var c0: int = l0 + 1
		var r0: int = l0 + 2
		var l1: int = base + (i + 1) * 3
		var c1: int = l1 + 1
		var r1: int = l1 + 2
		indices.append_array([l0, c1, c0, l0, l1, c1])
		indices.append_array([c0, r1, r0, c0, c1, r1])


func _path_perpendicular(path: PackedVector2Array, index: int) -> Vector2:
	var direction: Vector2
	if index == 0:
		direction = (path[1] - path[0]).normalized()
	elif index == path.size() - 1:
		direction = (path[index] - path[index - 1]).normalized()
	else:
		var di: Vector2 = (path[index] - path[index - 1]).normalized()
		var d_out: Vector2 = (path[index + 1] - path[index]).normalized()
		direction = ((di + d_out) * 0.5).normalized()
	return Vector2(-direction.y, direction.x)


## One wooden bridge per crossing site - the ONLY way over the channel. Runs inside
## _generate_terrain, so the deck colliders exist before the first bake and before
## BattleTerrain's post-dressing rebake. Deterministic: sites come from the seeded
## river trace, the model variant from the crossing ordinal.
## Punch the river out of the navigation mesh, leaving a gap at every bridge.
##
## WHY THIS IS NEEDED. The navmesh bakes from the terrain's own collider, and
## the river is CARVED INTO that terrain — so the channel floor bakes as
## perfectly good walkable ground. Pathfinding then routes armies straight down
## the bank, along the riverbed and up the far side, and the bridges become
## decoration. That is exactly what he reported: "units are still having issues
## crossing the bridge, they go thru it or down in the river." The water-gated
## direct-move fallback added earlier only ever guarded the LEADER's beeline; it
## could not help, because the path itself was legal.
##
## NavigationObstacle3D with affect_navigation_mesh carves the baked mesh
## (Godot 4.3+, confirmed present in 4.7). One obstacle per river segment, with
## a run of segments skipped either side of each crossing so the bridge deck —
## which is its own navigation_geometry collider — is the only way over.
func _carve_water_from_navmesh() -> void:
	if _rivers.is_empty():
		return

	for river in _rivers:
		if river.points.size() < 2:
			continue

		# Segments to leave uncarved around each bridge, so the deck's own
		# walkable strip still joins bank to bank.
		var skip: Dictionary = {}
		var gap_points: int = maxi(2, int(ceil(
			BRIDGE_DECK_WIDTH_M / BattleRiver.POINT_SPACING_M)))
		for ci in river.crossing_indices:
			for d in range(-gap_points, gap_points + 1):
				skip[ci + d] = true

		for i in range(river.points.size() - 1):
			if skip.has(i):
				continue
			var a: Vector2 = river.points[i]
			var b: Vector2 = river.points[i + 1]
			# Widen slightly beyond the water so the bank lip is not walkable
			# either — men should not be able to stand in the shallows.
			var half_w: float = maxf(river.widths[i], river.widths[i + 1]) * 0.5 + 1.0
			var along: Vector2 = (b - a)
			if along.length_squared() < 0.001:
				continue
			var side: Vector2 = Vector2(-along.y, along.x).normalized() * half_w

			var obstacle := NavigationObstacle3D.new()
			obstacle.name = "WaterCarve_%d" % i
			obstacle.affect_navigation_mesh = true
			obstacle.carve_navigation_mesh = true
			# Tall enough that the bake cannot step over it.
			obstacle.height = maxf(_effective_height_scale(), 8.0)
			# Outline is LOCAL to the obstacle and in 3D (Y ignored for the
			# footprint), so build it around the segment midpoint.
			var mid: Vector2 = (a + b) * 0.5
			var p0: Vector2 = a + side - mid
			var p1: Vector2 = b + side - mid
			var p2: Vector2 = b - side - mid
			var p3: Vector2 = a - side - mid
			obstacle.vertices = PackedVector3Array([
				Vector3(p0.x, 0.0, p0.y), Vector3(p1.x, 0.0, p1.y),
				Vector3(p2.x, 0.0, p2.y), Vector3(p3.x, 0.0, p3.y),
			])
			# Sit the obstacle at the channel floor so its height spans the water.
			obstacle.position = Vector3(mid.x,
				get_height_at(Vector3(mid.x, 0.0, mid.y)) - 1.0, mid.y)
			add_child(obstacle)


func _spawn_bridges() -> void:
	if _rivers.is_empty():
		return

	var variants: Array[String] = []
	for file_name in BRIDGE_MODEL_VARIANTS:
		if ResourceLoader.exists(BRIDGE_MODEL_DIR + file_name):
			variants.append(BRIDGE_MODEL_DIR + file_name)

	var ordinal: int = 0
	for river in _rivers:
		for point_index in river.crossing_indices:
			_build_bridge(river, point_index, variants, ordinal)
			ordinal += 1


func _build_bridge(river: BattleRiver, point_index: int, variants: Array[String],
		ordinal: int) -> void:
	var p: Vector2 = river.points[point_index]
	var tang: Vector2 = river.tangent_at(point_index)
	var perp := Vector2(-tang.y, tang.x)

	## Deck reaches from apron tip to apron tip: waterline half-width + the carve
	## shoulder + BRIDGE_APRON_M of overlap onto graded bank ground on each side.
	var half_span: float = river.widths[point_index] * 0.5 + RIVER_SHOULDER_M \
		+ BRIDGE_APRON_M
	var end_a: Vector2 = p - perp * half_span
	var end_b: Vector2 = p + perp * half_span
	var h_a: float = get_height_at(Vector3(end_a.x, 0.0, end_a.y))
	var h_b: float = get_height_at(Vector3(end_b.x, 0.0, end_b.y))
	var deck_y: float = maxf(h_a, h_b) + BRIDGE_DECK_LIP_M

	var root := Node3D.new()
	root.name = "Bridge%d" % ordinal
	# Local +X spans the channel (the crossing direction, matching the GLB contract);
	# -Z runs downstream. z = -tangent keeps the basis right-handed (det +1), so the
	# authored winding and normals survive the transform.
	var x_axis := Vector3(perp.x, 0.0, perp.y)
	var z_axis := Vector3(-tang.x, 0.0, -tang.y)
	root.transform = Transform3D(Basis(x_axis, Vector3.UP, z_axis),
		Vector3(p.x, deck_y, p.y))
	add_child(root)
	_bridge_nodes.append(root)

	var used_glb: bool = false
	if not variants.is_empty():
		used_glb = _mount_bridge_glb(root, variants[ordinal % variants.size()], half_span)
	if not used_glb:
		_build_bridge_mesh(root, half_span, deck_y)
	_add_deck_collider(root, half_span, used_glb)


## Instance an authored bridge GLB under root, scaled so its span fills apron tip to
## apron tip and its deck is at least BRIDGE_DECK_WIDTH_M wide (the nav corridor the
## collider promises - a narrower visual would leave units walking on air beside it).
## The GLB's own physics bodies are neutered: the nav story runs entirely off the
## synthetic deck collider so every variant behaves identically.
func _mount_bridge_glb(root: Node3D, path: String, half_span: float) -> bool:
	var packed: PackedScene = load(path) as PackedScene
	if packed == null:
		return false
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return false

	_neuter_physics_bodies(inst)
	root.add_child(inst)

	var aabb: AABB = _combined_mesh_aabb(inst, Transform3D.IDENTITY)
	if aabb.size.x < 0.1:
		inst.queue_free()
		return false
	inst.scale = Vector3(
		(half_span * 2.0) / aabb.size.x,
		1.0,
		maxf(BRIDGE_DECK_WIDTH_M / maxf(aabb.size.z, 0.1), 1.0))
	return true


## Procedural PSX fallback: chunky flat-shaded boxes, vertex-colour wood, one
## StandardMaterial3D with no PBR shine. Plank deck + low side rails + two support
## post pairs reaching the bed.
func _build_bridge_mesh(root: Node3D, half_span: float, deck_y: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var span: float = half_span * 2.0
	var plank_count: int = maxi(int(ceil(BRIDGE_DECK_WIDTH_M / BRIDGE_PLANK_PITCH_M)), 1)
	var pitch: float = BRIDGE_DECK_WIDTH_M / float(plank_count)
	for i in range(plank_count):
		var zc: float = -BRIDGE_DECK_WIDTH_M * 0.5 + pitch * (float(i) + 0.5)
		var col: Color = BRIDGE_WOOD_A if i % 2 == 0 else BRIDGE_WOOD_B
		_add_box(st, Vector3(0.0, -BRIDGE_DECK_THICKNESS_M * 0.5, zc),
			Vector3(span, BRIDGE_DECK_THICKNESS_M, pitch * 0.94), col)

	for side in [-1.0, 1.0]:
		var zr: float = side * (BRIDGE_DECK_WIDTH_M * 0.5 - BRIDGE_RAIL_WIDTH_M * 0.5)
		_add_box(st, Vector3(0.0, BRIDGE_RAIL_HEIGHT_M * 0.5, zr),
			Vector3(span, BRIDGE_RAIL_HEIGHT_M, BRIDGE_RAIL_WIDTH_M), BRIDGE_WOOD_RAIL)

	for sx in [-1.0, 1.0]:
		var lx: float = sx * half_span * BRIDGE_POST_SPAN_FRACTION
		var world_at: Vector3 = root.transform * Vector3(lx, 0.0, 0.0)
		var bed: float = get_height_at(world_at)
		var bottom: float = bed - deck_y - 0.4
		var top: float = -BRIDGE_DECK_THICKNESS_M
		var h: float = maxf(top - bottom, 0.3)
		for sz in [-1.0, 1.0]:
			var zc: float = sz * (BRIDGE_DECK_WIDTH_M * 0.5 - BRIDGE_POST_SIZE_M)
			_add_box(st, Vector3(lx, top - h * 0.5, zc),
				Vector3(BRIDGE_POST_SIZE_M, h, BRIDGE_POST_SIZE_M), BRIDGE_WOOD_POST)

	var mesh: ArrayMesh = st.commit()
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 1.0
	mat.metallic = 0.0
	mesh.surface_set_material(0, mat)

	var mi := MeshInstance3D.new()
	mi.name = "BridgeMesh"
	mi.mesh = mesh
	root.add_child(mi)


## The nav-facing deck. ONE StaticBody3D on layer 1 in "navigation_geometry"; rails
## and posts never collide (a rail collider would erode the walkable strip to zero).
## Flat single box for the procedural deck; three segments (ramp-flat-ramp) tracking
## the authored arc for a GLB deck.
func _add_deck_collider(root: Node3D, half_span: float, arched: bool) -> void:
	var body := StaticBody3D.new()
	body.name = "BridgeDeckBody"
	body.collision_layer = 1
	body.collision_mask = 0
	body.add_to_group("navigation_geometry")
	root.add_child(body)

	if not arched:
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(half_span * 2.0, BRIDGE_DECK_THICKNESS_M, BRIDGE_DECK_WIDTH_M)
		shape.shape = box
		shape.position = Vector3(0.0, -BRIDGE_DECK_THICKNESS_M * 0.5, 0.0)
		body.add_child(shape)
		return

	var seg: float = half_span * 2.0 / 3.0
	var rise: float = BRIDGE_GLB_MID_TOP_M - 0.05 - BRIDGE_GLB_END_TOP_M
	var angle: float = atan2(rise, seg)

	var mid := CollisionShape3D.new()
	var mid_box := BoxShape3D.new()
	mid_box.size = Vector3(seg, BRIDGE_DECK_THICKNESS_M, BRIDGE_DECK_WIDTH_M)
	mid.shape = mid_box
	mid.position = Vector3(0.0, BRIDGE_GLB_MID_TOP_M - BRIDGE_DECK_THICKNESS_M * 0.5, 0.0)
	body.add_child(mid)

	for side in [-1.0, 1.0]:
		var ramp := CollisionShape3D.new()
		var ramp_box := BoxShape3D.new()
		ramp_box.size = Vector3(sqrt(seg * seg + rise * rise),
			BRIDGE_DECK_THICKNESS_M, BRIDGE_DECK_WIDTH_M)
		ramp.shape = ramp_box
		var mid_top_y: float = (BRIDGE_GLB_END_TOP_M + BRIDGE_GLB_MID_TOP_M - 0.05) * 0.5
		ramp.position = Vector3(side * (half_span - seg * 0.5),
			mid_top_y - BRIDGE_DECK_THICKNESS_M * 0.5, 0.0)
		# Positive Z-rotation raises the +X end; each ramp climbs toward midspan.
		ramp.rotation = Vector3(0.0, 0.0, -side * angle)
		body.add_child(ramp)


## Axis-aligned box as 6 flat-shaded quads, clockwise-front winding (Godot 4), one
## face normal each. size is full extents.
func _add_box(st: SurfaceTool, center: Vector3, size: Vector3, color: Color) -> void:
	var h: Vector3 = size * 0.5
	# For each face: outward normal n, screen-right u and screen-down v as seen from
	# OUTSIDE along -n; corners (-u,-v)(+u,-v)(+u,+v)(-u,+v) then wind clockwise.
	var faces: Array = [
		[Vector3.UP, Vector3.RIGHT, Vector3.BACK],
		[Vector3.DOWN, Vector3.RIGHT, Vector3.FORWARD],
		[Vector3.RIGHT, Vector3.FORWARD, Vector3.DOWN],
		[Vector3.LEFT, Vector3.BACK, Vector3.DOWN],
		[Vector3.BACK, Vector3.RIGHT, Vector3.DOWN],
		[Vector3.FORWARD, Vector3.LEFT, Vector3.DOWN],
	]
	for face: Array in faces:
		var n: Vector3 = face[0]
		var u: Vector3 = face[1]
		var v: Vector3 = face[2]
		var n_off := Vector3(n.x * h.x, n.y * h.y, n.z * h.z)
		var u_off := Vector3(u.x * h.x, u.y * h.y, u.z * h.z)
		var v_off := Vector3(v.x * h.x, v.y * h.y, v.z * h.z)
		var c0: Vector3 = center + n_off - u_off - v_off
		var c1: Vector3 = center + n_off + u_off - v_off
		var c2: Vector3 = center + n_off + u_off + v_off
		var c3: Vector3 = center + n_off - u_off + v_off
		st.set_normal(n)
		st.set_color(color)
		st.add_vertex(c0)
		st.add_vertex(c1)
		st.add_vertex(c2)
		st.add_vertex(c0)
		st.add_vertex(c2)
		st.add_vertex(c3)


## GLBs may ship their own -col bodies with unknown shapes; the bridge's nav and
## physics story must be the synthetic deck box alone, identical across variants.
func _neuter_physics_bodies(node: Node) -> void:
	if node is PhysicsBody3D:
		node.collision_layer = 0
		node.collision_mask = 0
	for child in node.get_children():
		_neuter_physics_bodies(child)


## Merged local-space AABB of every MeshInstance3D under node (node's own frame).
func _combined_mesh_aabb(node: Node, xform: Transform3D) -> AABB:
	var combined := AABB()
	var first: bool = true
	if node is MeshInstance3D and (node as MeshInstance3D).mesh:
		combined = xform * (node as MeshInstance3D).get_aabb()
		first = false
	for child in node.get_children():
		if child is not Node3D:
			continue
		var child_aabb: AABB = _combined_mesh_aabb(child,
			xform * (child as Node3D).transform)
		if child_aabb.size == Vector3.ZERO:
			continue
		if first:
			combined = child_aabb
			first = false
		else:
			combined = combined.merge(child_aabb)
	return combined


## Standing-water depth in metres at a world position; 0.0 = dry ground. Driven by the
## carve pass's per-cell record, so combat modifiers read the same water the carve cut.
func get_water_depth(world_pos: Vector3) -> float:
	if _water_depth.is_empty():
		return 0.0

	var fx: float = clampf((world_pos.x + terrain_size.x * 0.5) / terrain_size.x, 0.0, 1.0) \
		* float(_cells - 1)
	var fz: float = clampf((world_pos.z + terrain_size.y * 0.5) / terrain_size.y, 0.0, 1.0) \
		* float(_cells - 1)
	var x0: int = clampi(int(fx), 0, _cells - 2)
	var z0: int = clampi(int(fz), 0, _cells - 2)
	var tx: float = fx - float(x0)
	var tz: float = fz - float(z0)

	var d00: float = _water_depth[z0 * _cells + x0]
	var d10: float = _water_depth[z0 * _cells + x0 + 1]
	var d01: float = _water_depth[(z0 + 1) * _cells + x0]
	var d11: float = _water_depth[(z0 + 1) * _cells + x0 + 1]

	return lerpf(lerpf(d00, d10, tx), lerpf(d01, d11, tx), tz)


## Ground-cover class at a world position, for dressing spawners. Wet cells report ROCKY
## so tree/building spawners (WOODS/LOWLAND seekers) never prefer the riverbed.
func get_zone_at(world_pos: Vector3) -> int:
	if get_water_depth(world_pos) > 0.05:
		return TerrainZoning.ROCKY
	return TerrainZoning.classify(get_height_at(world_pos), get_slope_at(world_pos),
		world_pos.x, world_pos.z, engine.seed_value if engine else 0)


## Heightmap as a FORMAT_RF texture for GPU ground snapping (unit_sprite.gdshader).
## Built lazily from the SAME storage.data get_height_at() reads, so the render
## snap and every sim query agree by construction. All heightmap edits happen
## during generation, so a battle-long cache is safe; regenerate() clears it.
func get_height_texture() -> Texture2D:
	if not _is_ready or storage == null or storage.data.is_empty():
		return null
	if _height_texture == null:
		var img := Image.create_from_data(_cells, _cells, false, Image.FORMAT_RF,
			storage.data.to_byte_array())
		_height_texture = ImageTexture.create_from_image(img)
	return _height_texture


## Shader params paired with get_height_texture() — one dict so callers can't
## mix cell counts or scales from different systems. base_y stays 0 to match
## get_height_at(), which reads world XZ directly (terrain lives at origin).
func get_height_shader_params() -> Dictionary:
	return {
		"terrain_size": terrain_size,
		"terrain_cells": float(_cells),
		"terrain_height_scale": _effective_height_scale(),
		"terrain_base_y": 0.0,
	}


func get_height_at(world_pos: Vector3) -> float:
	if storage == null or storage.data.is_empty():
		return 0.0

	var u: float = (world_pos.x + terrain_size.x * 0.5) / terrain_size.x
	var v: float = (world_pos.z + terrain_size.y * 0.5) / terrain_size.y
	var fx: float = clampf(u, 0.0, 1.0) * float(_cells - 1)
	var fz: float = clampf(v, 0.0, 1.0) * float(_cells - 1)

	var x0: int = clampi(int(fx), 0, _cells - 2)
	var z0: int = clampi(int(fz), 0, _cells - 2)
	var tx: float = fx - float(x0)
	var tz: float = fz - float(z0)

	var h00: float = _cell_height(x0, z0)
	var h10: float = _cell_height(x0 + 1, z0)
	var h01: float = _cell_height(x0, z0 + 1)
	var h11: float = _cell_height(x0 + 1, z0 + 1)

	return lerpf(lerpf(h00, h10, tx), lerpf(h01, h11, tx), tz)


## Slope angle in degrees.
func get_slope_at(world_pos: Vector3) -> float:
	var sample_dist: float = 1.0
	var h_center: float = get_height_at(world_pos)
	var h_forward: float = get_height_at(world_pos + Vector3(0, 0, sample_dist))
	var h_right: float = get_height_at(world_pos + Vector3(sample_dist, 0, 0))
	var slope_z: float = (h_forward - h_center) / sample_dist
	var slope_x: float = (h_right - h_center) / sample_dist
	return rad_to_deg(atan(maxf(absf(slope_z), absf(slope_x))))


## Uphill direction at position, normalized. Zero on flat ground.
func get_height_direction_at(world_pos: Vector3) -> Vector3:
	var sample_dist: float = 1.0
	var h_forward: float = get_height_at(world_pos + Vector3(0, 0, sample_dist))
	var h_back: float = get_height_at(world_pos + Vector3(0, 0, -sample_dist))
	var h_right: float = get_height_at(world_pos + Vector3(sample_dist, 0, 0))
	var h_left: float = get_height_at(world_pos + Vector3(-sample_dist, 0, 0))
	var dir := Vector3(h_left - h_right, 0, h_back - h_forward)
	if dir.length_squared() < 0.0001:
		return Vector3.ZERO
	return dir.normalized()


func regenerate(new_seed: int = -1) -> void:
	terrain_seed = new_seed
	_is_ready = false

	if mesh_instance:
		mesh_instance.queue_free()
		mesh_instance = null
	if water_instance:
		water_instance.queue_free()
		water_instance = null
	if static_body:
		static_body.queue_free()
		static_body = null
	if nav_region:
		nav_region.queue_free()
		nav_region = null
	for bridge in _bridge_nodes:
		if is_instance_valid(bridge):
			bridge.queue_free()
	_bridge_nodes.clear()
	_height_texture = null

	await get_tree().process_frame
	_generate_terrain()
