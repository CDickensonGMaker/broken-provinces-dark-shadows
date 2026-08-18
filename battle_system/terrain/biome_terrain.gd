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

			st.set_normal(n1)
			st.set_uv(uv0)
			st.add_vertex(v0)
			st.set_uv(uv1)
			st.add_vertex(v1)
			st.set_uv(uv2)
			st.add_vertex(v2)

			st.set_normal(n2)
			st.set_uv(uv1)
			st.add_vertex(v1)
			st.set_uv(uv3)
			st.add_vertex(v3)
			st.set_uv(uv2)
			st.add_vertex(v2)

	st.generate_tangents()
	return st.commit()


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


func _apply_material() -> void:
	var profile: Dictionary = BiomeProfiles.get_profile(biome)
	var material := StandardMaterial3D.new()
	var albedo_path: String = BiomeProfiles.ground_texture_path(biome)

	if ResourceLoader.exists(albedo_path):
		var tex: Texture2D = load(albedo_path) as Texture2D
		if tex:
			material.albedo_texture = tex
			material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
			material.albedo_color = profile.get("ground_tint", Color.WHITE)
			var uv_m: float = maxf(profile.get("uv_meters", 12.0), 1.0)
			material.uv1_scale = Vector3(terrain_size.x / uv_m, terrain_size.y / uv_m, 1.0)
	else:
		material.albedo_color = Color(0.3, 0.5, 0.2)

	material.roughness = 0.9
	material.metallic = 0.0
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

	await get_tree().process_frame
	_generate_terrain()
