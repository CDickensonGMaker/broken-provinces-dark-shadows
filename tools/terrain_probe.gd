# Headless terrain probe: generates every biome at battle size and asserts the duck
# contract, relief bounds, determinism, a non-empty nav mesh, and that a regiment can
# path between the two deployment-zone centroids.
#
#   godot --headless --path . --script tools/terrain_probe.gd
extends SceneTree

const MAX_UNWALKABLE_FRACTION: float = 0.25

const MAP_SIZE := Vector2(200, 200)
const HEIGHT_SCALE: float = 20.0
const PROBE_SEED: int = 424242

var _failures: int = 0
var _lines: PackedStringArray = PackedStringArray()


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	for biome_name: String in BiomeProfiles.names():
		await _probe_biome(biome_name)

	print("\n================ TERRAIN PROBE ================")
	for line in _lines:
		print(line)
	print("==============================================")
	if _failures > 0:
		printerr("PROBE FAILED: %d check(s)" % _failures)
	else:
		print("PROBE PASSED: all biomes")
	quit(1 if _failures > 0 else 0)


func _check(label: String, ok: bool, detail: String) -> void:
	if not ok:
		_failures += 1
	_log("  [%s] %s %s" % ["PASS" if ok else "FAIL", label, detail])


## Progress goes to stderr because stdout is block-buffered when redirected, and a probe
## whose output only appears at exit is indistinguishable from a probe that hung.
func _log(line: String) -> void:
	_lines.append(line)
	printerr(line)


## A navigation map publishes a newly baked region over several physics ticks, and a
## query made before it lands silently returns the origin - which reads as "no ground"
## rather than "asked too early". Wait for the map to actually answer.
func _sync_nav_map(map_rid: RID, probe_point: Vector3) -> void:
	for i in range(16):
		await physics_frame
		NavigationServer3D.map_force_update(map_rid)
		if NavigationServer3D.map_get_closest_point(map_rid, probe_point) != Vector3.ZERO:
			return


func _probe_biome(biome_name: String) -> void:
	_log("\n--- %s (preset %s) ---"
		% [biome_name, TerrainConfig.Preset.keys()[BiomeProfiles.preset_of(biome_name)]])

	var holder := Node3D.new()
	root.add_child(holder)

	var terrain := BiomeTerrain.new()
	terrain.biome = biome_name
	terrain.terrain_size = MAP_SIZE
	terrain.height_scale = HEIGHT_SCALE
	terrain.terrain_seed = PROBE_SEED
	holder.add_child(terrain)

	if not terrain.is_terrain_ready():
		await terrain.terrain_ready

	_check("ground_texture", ResourceLoader.exists(
		BiomeProfiles.ground_texture_path(biome_name)),
		BiomeProfiles.ground_texture_path(biome_name).get_file())
	_check("tree_models", BiomeProfiles.tree_paths(biome_name).size() > 0,
		str(BiomeProfiles.tree_paths(biome_name).size()))

	# Duck contract
	_check("group", terrain.is_in_group("terrain"), "")
	_check("terrain_size", terrain.terrain_size == MAP_SIZE, str(terrain.terrain_size))
	_check("nav_region", terrain.nav_region != null, "")
	_check("agent_radius", terrain.nav_region != null
			and is_equal_approx(terrain.nav_region.navigation_mesh.agent_radius,
				TerrainConfig.AGENT_RADIUS),
		"=%.1f" % (terrain.nav_region.navigation_mesh.agent_radius if terrain.nav_region else -1.0))
	_check("static_body_layer1", terrain.static_body != null
			and terrain.static_body.collision_layer == 1
			and terrain.static_body.is_in_group("navigation_geometry"), "")

	# Relief bounds
	var relief: float = terrain.get_relief()
	var ratio: float = relief / HEIGHT_SCALE
	var want: float = BiomeProfiles.relief_ratio_of(biome_name)
	_check("relief", relief > 0.5 and ratio <= 1.05,
		"%.2f m = %.0f%% of budget (biome wants %.0f%%)"
			% [relief, ratio * 100.0, want * 100.0])

	# Slope sanity across the field
	var max_slope: float = 0.0
	var samples: int = 0
	var steep: int = 0
	for i in range(40):
		for j in range(40):
			var p := Vector3(
				-MAP_SIZE.x * 0.5 + MAP_SIZE.x * float(i) / 39.0,
				0.0,
				-MAP_SIZE.y * 0.5 + MAP_SIZE.y * float(j) / 39.0)
			var s: float = terrain.get_slope_at(p)
			max_slope = maxf(max_slope, s)
			samples += 1
			if s > TerrainConfig.MAX_WALKABLE_SLOPE:
				steep += 1
	var unwalkable: float = float(steep) / float(samples)
	_check("walkable_ground", unwalkable <= MAX_UNWALKABLE_FRACTION,
		"max_slope=%.1f deg, unwalkable=%.1f%%" % [max_slope, unwalkable * 100.0])

	# get_height_direction_at returns a usable uphill vector somewhere on the map
	var has_dir: bool = false
	for i in range(20):
		var p := Vector3(randf_range(-80, 80), 0, randf_range(-80, 80))
		if terrain.get_height_direction_at(p).length_squared() > 0.5:
			has_dir = true
			break
	_check("height_direction", has_dir, "")

	# Navigation
	var poly_count: int = 0
	if terrain.nav_region and terrain.nav_region.navigation_mesh:
		poly_count = terrain.nav_region.navigation_mesh.get_polygon_count()
	_check("nav_polygons", poly_count > 0, "=%d" % poly_count)

	var map_rid: RID = terrain.nav_region.get_navigation_map()
	await _sync_nav_map(map_rid, Vector3(-MAP_SIZE.x * 0.25, 0, 0))
	var regions: Array[RID] = NavigationServer3D.map_get_regions(map_rid)
	_check("map_regions", regions.size() > 0, "=%d" % regions.size())

	# Regiment pathing: the two deployment-zone centroids (west vs east of the centre line)
	var west := Vector3(-MAP_SIZE.x * 0.25, 0, 0)
	var east := Vector3(MAP_SIZE.x * 0.25, 0, 0)
	west.y = terrain.get_height_at(west)
	east.y = terrain.get_height_at(east)
	var from: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, west)
	var to: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, east)
	var path: PackedVector3Array = NavigationServer3D.map_get_path(map_rid, from, to, true)
	var reached: bool = path.size() >= 2 and path[path.size() - 1].distance_to(to) < 12.0
	_check("deployment_path", reached,
		"%d waypoints, snap err W=%.1f E=%.1f" % [path.size(),
			from.distance_to(west), to.distance_to(east)])

	# Determinism: the same seed must rebuild the same heightmap, cell for cell.
	var twin := TerrainEngine.new()
	twin.terrain_size = terrain.engine.terrain_size
	twin.set_preset(BiomeProfiles.preset_of(biome_name))
	for key: String in BiomeProfiles.get_profile(biome_name).get("params", {}):
		twin.params[key] = BiomeProfiles.get_profile(biome_name)["params"][key]
	twin.target_relief = BiomeProfiles.relief_ratio_of(biome_name)
	twin.generate(PROBE_SEED)

	var max_delta: float = 0.0
	var reference: PackedFloat32Array = terrain.engine.heightmap_data
	if reference.size() != twin.heightmap_data.size():
		max_delta = INF
	else:
		for i in range(reference.size()):
			max_delta = maxf(max_delta, absf(reference[i] - twin.heightmap_data[i]))
	_check("deterministic", max_delta < 0.000001, "max delta %.9f (normalized)" % max_delta)

	holder.queue_free()
	await process_frame
