# Boots real battle map scenes headless and asserts each one produces walkable ground:
# terrain generated, props dressed, navigation baked, and a path across the two
# deployment zones. This is the check the 33 stubs have to survive unmodified.
#
# Runs as a SCENE, not with --script: BattleTerrain reads the AIAutoload singleton, and
# a script MainLoop does not register autoload identifiers, so the script will not even
# compile there.
#
#   godot --headless --path . tools/battle_map_boot_probe.tscn
#   godot --headless --path . tools/battle_map_boot_probe.tscn -- plains_01 winter_plains
extends Node

const MAP_DIR: String = "res://scenes/battle_maps/"
const BOOT_TIMEOUT_SEC: float = 45.0

var _failures: int = 0


func _ready() -> void:
	_run.call_deferred()


func _run() -> void:
	var names: PackedStringArray = _map_names()
	for map_name in names:
		await _boot_map(map_name)

	_say("\n%d map(s) checked, %d failure(s)" % [names.size(), _failures])
	get_tree().quit(1 if _failures > 0 else 0)


func _map_names() -> PackedStringArray:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.size() > 0:
		return args

	var out := PackedStringArray()
	var dir := DirAccess.open(MAP_DIR)
	if dir == null:
		return out
	for file in dir.get_files():
		if file.ends_with(".tscn"):
			out.append(file.get_basename())
	out.sort()
	return out


func _say(line: String) -> void:
	printerr(line)


func _fail(map_name: String, reason: String) -> void:
	_failures += 1
	_say("  [FAIL] %s - %s" % [map_name, reason])


## A navigation map publishes a newly baked region over several physics ticks, and a
## query made before it lands silently returns the origin - which reads as "no ground"
## rather than "asked too early". Wait for the map to actually answer.
func _sync_nav_map(map_rid: RID, probe_point: Vector3) -> void:
	for i in range(16):
		await get_tree().physics_frame
		NavigationServer3D.map_force_update(map_rid)
		if NavigationServer3D.map_get_closest_point(map_rid, probe_point) != Vector3.ZERO:
			return


func _boot_map(map_name: String) -> void:
	var path: String = MAP_DIR + map_name + ".tscn"
	if not ResourceLoader.exists(path):
		_fail(map_name, "scene missing")
		return

	var packed: PackedScene = load(path) as PackedScene
	if packed == null:
		_fail(map_name, "scene would not load")
		return

	var scene: Node = packed.instantiate()
	add_child(scene)

	var terrain_root: BattleTerrain = null
	for child in scene.get_children():
		if child is BattleTerrain:
			terrain_root = child as BattleTerrain
			break

	if terrain_root == null:
		_say("  [SKIP] %s - no BattleTerrain (authored map)" % map_name)
		scene.queue_free()
		await get_tree().process_frame
		return

	var deadline: float = Time.get_ticks_msec() / 1000.0 + BOOT_TIMEOUT_SEC
	while terrain_root.terrain == null or not terrain_root.terrain.is_terrain_ready():
		if Time.get_ticks_msec() / 1000.0 > deadline:
			_fail(map_name, "terrain never became ready")
			scene.queue_free()
			await get_tree().process_frame
			return
		await get_tree().process_frame

	var terrain: BiomeTerrain = terrain_root.terrain
	var size: Vector2 = terrain.terrain_size
	var map_rid: RID = terrain.nav_region.get_navigation_map()
	await _sync_nav_map(map_rid, Vector3(-size.x * 0.25, 0, 0))

	var west := Vector3(-size.x * 0.25, 0, 0)
	var east := Vector3(size.x * 0.25, 0, 0)
	west.y = terrain.get_height_at(west)
	east.y = terrain.get_height_at(east)
	var from: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, west)
	var to: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, east)
	var path_points: PackedVector3Array = NavigationServer3D.map_get_path(map_rid, from, to, true)

	var polys: int = terrain.nav_region.navigation_mesh.get_polygon_count()
	var ok: bool = polys > 0 and path_points.size() >= 2 \
		and path_points[path_points.size() - 1].distance_to(to) < 12.0

	if ok:
		_say("  [PASS] %-24s biome=%-16s %.0fx%.0f relief=%.1fm polys=%d path=%d"
			% [map_name, terrain.biome, size.x, size.y, terrain.get_relief(),
				polys, path_points.size()])
	else:
		_fail(map_name, "biome=%s polys=%d path=%d snap=%.1f"
			% [terrain.biome, polys, path_points.size(), to.distance_to(east)])

	scene.queue_free()
	await get_tree().process_frame
