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

var mesh_instance: MeshInstance3D
var collision_shape: CollisionShape3D
var static_body: StaticBody3D
var nav_region: NavigationRegion3D
var engine: TerrainEngine
var storage: HeightmapStorage

var _cells: int = 129
var _min_height: float = 0.0
var _max_height: float = 0.0
var _is_ready: bool = false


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
				for offset: Vector2i in neighbours:
					var nx: int = cx + offset.x
					var nz: int = cz + offset.y
					if nx < 0 or nx >= _cells or nz < 0 or nz >= _cells:
						continue
					var nidx: int = nz * _cells + nx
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


## Ground-cover class at a world position, for dressing spawners.
func get_zone_at(world_pos: Vector3) -> int:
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
	if static_body:
		static_body.queue_free()
		static_body = null
	if nav_region:
		nav_region.queue_free()
		nav_region = null

	await get_tree().process_frame
	_generate_terrain()
