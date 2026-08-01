## Pathfinding Test Scene Controller
## Debug scene for testing unit pathfinding around obstacles and each other.
## Features: Unit spawning, test cases, debug visualization toggles, metrics.
extends Node3D

# Preloads
const RegimentScene := preload("res://battle_system/nodes/regiment.tscn")
const RegimentDataScript := preload("res://battle_system/data/regiment_data.gd")
const BuildingCollisionHelper := preload("res://battle_system/terrain/building_collision_helper.gd")
const HouseSmallScene := preload("res://assets/models/buildings/house_small.glb")

# Spawn locations (world coordinates)
const SPAWN_A := Vector3(-60.0, 0.0, -60.0)
const SPAWN_B := Vector3(60.0, 0.0, -60.0)
const TARGET_A := Vector3(-60.0, 0.0, 60.0)
const TARGET_B := Vector3(60.0, 0.0, 60.0)
const CENTER := Vector3.ZERO

# Node references
@onready var units_container: Node3D = $UnitsContainer
@onready var test_camera: Camera3D = $TestCamera
@onready var debug_overlay: CanvasLayer = $PathfindingDebugOverlay
@onready var debug_3d: Node3D = $PathfindingDebug3D
@onready var metrics: Node = $PathfindingMetrics
@onready var test_ui: CanvasLayer = $TestUI
@onready var nav_region: NavigationRegion3D = $NavigationRegion3D

# Camera control
var camera_pivot: Vector3 = Vector3.ZERO
var camera_distance: float = 100.0
var camera_angle: float = -PI / 4.0  # 45 degrees from vertical
var camera_yaw: float = 0.0
var camera_speed: float = 50.0
var camera_zoom_speed: float = 10.0
var camera_rotate_speed: float = 2.0

# Spawn settings
var spawn_count: int = 20
enum SpawnMode { SINGLE_POINT, SPREAD, LINE }
var spawn_mode: SpawnMode = SpawnMode.SINGLE_POINT
var spawn_faction_player: bool = true
var spawn_faction_enemy: bool = false

# Test case tracking
var current_test: String = ""
var test_running: bool = false
var test_start_time: float = 0.0

# Game speed control
var game_speed: float = 1.0

# Active units list
var spawned_units: Array[Regiment] = []


func _ready() -> void:
	# Initialize camera position
	_update_camera()

	# Add collisions to buildings so nav mesh can carve them out
	_setup_building_collisions()

	# Bake the navigation mesh to carve out obstacles
	_bake_navigation_mesh()

	# Setup debug toggle hotkeys
	print("[PathfindingTest] Ready. Press F7-F12 for debug toggles.")
	print("[PathfindingTest] Use spawn controls in UI or press 1-5 for quick spawn counts.")
	print("[PathfindingTest] Press +/- to adjust game speed (%.1fx)." % game_speed)


func _bake_navigation_mesh() -> void:
	## Bakes the navigation mesh at runtime to include obstacle cutouts.
	if nav_region and nav_region.navigation_mesh:
		print("[PathfindingTest] Baking navigation mesh...")
		nav_region.bake_navigation_mesh()
		await nav_region.bake_finished
		print("[PathfindingTest] Navigation mesh baked successfully.")


func _setup_building_collisions() -> void:
	## Add box collisions to all buildings so nav mesh carves them out.
	var obstacles := $NavigationRegion3D/TestTerrain/Obstacles
	if not obstacles:
		push_warning("[PathfindingTest] Obstacles node not found")
		return

	var count := 0
	for child in obstacles.get_children():
		if child is Node3D:
			BuildingCollisionHelper.replace_with_box_collision(child)
			count += 1

	print("[PathfindingTest] Added box collisions to %d buildings." % count)


func _process(delta: float) -> void:
	_handle_camera_input(delta)
	_handle_debug_toggles()
	_handle_quick_spawns()
	_handle_speed_input()


func _handle_camera_input(delta: float) -> void:
	# WASD / Arrow keys for panning
	var pan := Vector3.ZERO
	if Input.is_action_pressed("ui_up") or Input.is_key_pressed(KEY_W):
		pan.z -= 1.0
	if Input.is_action_pressed("ui_down") or Input.is_key_pressed(KEY_S):
		pan.z += 1.0
	if Input.is_action_pressed("ui_left") or Input.is_key_pressed(KEY_A):
		pan.x -= 1.0
	if Input.is_action_pressed("ui_right") or Input.is_key_pressed(KEY_D):
		pan.x += 1.0

	# Apply camera yaw rotation to pan direction
	pan = pan.rotated(Vector3.UP, camera_yaw)
	camera_pivot += pan * camera_speed * delta

	# Clamp camera to test area
	camera_pivot.x = clampf(camera_pivot.x, -100.0, 100.0)
	camera_pivot.z = clampf(camera_pivot.z, -100.0, 100.0)

	# Q/E for rotation
	if Input.is_key_pressed(KEY_Q):
		camera_yaw += camera_rotate_speed * delta
	if Input.is_key_pressed(KEY_E):
		camera_yaw -= camera_rotate_speed * delta

	_update_camera()


func _input(event: InputEvent) -> void:
	# Mouse wheel for zoom
	if event is InputEventMouseButton:
		var mouse_event := event as InputEventMouseButton
		if mouse_event.button_index == MOUSE_BUTTON_WHEEL_UP:
			camera_distance = maxf(20.0, camera_distance - camera_zoom_speed)
			_update_camera()
		elif mouse_event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			camera_distance = minf(200.0, camera_distance + camera_zoom_speed)
			_update_camera()
		elif mouse_event.button_index == MOUSE_BUTTON_RIGHT and mouse_event.pressed:
			_handle_right_click(mouse_event.position)


func _handle_right_click(screen_pos: Vector2) -> void:
	# Raycast from camera to find click position
	var from := test_camera.project_ray_origin(screen_pos)
	var to := from + test_camera.project_ray_normal(screen_pos) * 500.0

	var space_state := get_world_3d().direct_space_state
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.collision_mask = 1  # Terrain layer
	var result := space_state.intersect_ray(query)

	if result:
		var target_pos: Vector3 = result.position
		_move_all_units_to(target_pos)


func _move_all_units_to(target: Vector3) -> void:
	for unit in spawned_units:
		if is_instance_valid(unit) and unit.state != Regiment.State.DEAD:
			unit.leader.move_to(target)
			unit.state = Regiment.State.MARCHING
			unit.current_order = OrderType.Type.MOVE


func _update_camera() -> void:
	if not test_camera:
		return

	# Calculate camera position from pivot, yaw, angle, and distance
	var offset := Vector3.ZERO
	offset.z = cos(camera_angle) * camera_distance
	offset.y = sin(-camera_angle) * camera_distance
	offset = offset.rotated(Vector3.UP, camera_yaw)

	test_camera.global_position = camera_pivot + offset
	test_camera.look_at(camera_pivot, Vector3.UP)


func _handle_debug_toggles() -> void:
	if not DebugFlags:
		return

	# F7: Avoidance vectors
	if Input.is_key_pressed(KEY_F7) and not Input.is_action_pressed("ui_accept"):
		if not get_tree().get_meta("f7_held", false):
			DebugFlags.pathfinding_avoidance = not DebugFlags.pathfinding_avoidance
			print("[Debug] Avoidance vectors: %s" % ("ON" if DebugFlags.pathfinding_avoidance else "OFF"))
			get_tree().set_meta("f7_held", true)
	else:
		get_tree().set_meta("f7_held", false)

	# F8: Separation forces
	if Input.is_key_pressed(KEY_F8):
		if not get_tree().get_meta("f8_held", false):
			DebugFlags.pathfinding_separation = not DebugFlags.pathfinding_separation
			print("[Debug] Separation forces: %s" % ("ON" if DebugFlags.pathfinding_separation else "OFF"))
			get_tree().set_meta("f8_held", true)
	else:
		get_tree().set_meta("f8_held", false)

	# F9: Path waypoints
	if Input.is_key_pressed(KEY_F9):
		if not get_tree().get_meta("f9_held", false):
			DebugFlags.pathfinding_waypoints = not DebugFlags.pathfinding_waypoints
			print("[Debug] Path waypoints: %s" % ("ON" if DebugFlags.pathfinding_waypoints else "OFF"))
			get_tree().set_meta("f9_held", true)
	else:
		get_tree().set_meta("f9_held", false)

	# F10: Stuck highlight
	if Input.is_key_pressed(KEY_F10):
		if not get_tree().get_meta("f10_held", false):
			DebugFlags.pathfinding_stuck = not DebugFlags.pathfinding_stuck
			print("[Debug] Stuck highlight: %s" % ("ON" if DebugFlags.pathfinding_stuck else "OFF"))
			get_tree().set_meta("f10_held", true)
	else:
		get_tree().set_meta("f10_held", false)

	# F11: Spatial hash grid
	if Input.is_key_pressed(KEY_F11):
		if not get_tree().get_meta("f11_held", false):
			DebugFlags.pathfinding_spatial_hash = not DebugFlags.pathfinding_spatial_hash
			print("[Debug] Spatial hash grid: %s" % ("ON" if DebugFlags.pathfinding_spatial_hash else "OFF"))
			get_tree().set_meta("f11_held", true)
	else:
		get_tree().set_meta("f11_held", false)

	# F12: Nav mesh edges
	if Input.is_key_pressed(KEY_F12):
		if not get_tree().get_meta("f12_held", false):
			DebugFlags.pathfinding_navmesh = not DebugFlags.pathfinding_navmesh
			print("[Debug] Nav mesh edges: %s" % ("ON" if DebugFlags.pathfinding_navmesh else "OFF"))
			get_tree().set_meta("f12_held", true)
	else:
		get_tree().set_meta("f12_held", false)


func _handle_quick_spawns() -> void:
	# Number keys 1-5 for quick spawn counts
	if Input.is_key_pressed(KEY_1):
		if not get_tree().get_meta("key1_held", false):
			spawn_count = 5
			get_tree().set_meta("key1_held", true)
	else:
		get_tree().set_meta("key1_held", false)

	if Input.is_key_pressed(KEY_2):
		if not get_tree().get_meta("key2_held", false):
			spawn_count = 10
			get_tree().set_meta("key2_held", true)
	else:
		get_tree().set_meta("key2_held", false)

	if Input.is_key_pressed(KEY_3):
		if not get_tree().get_meta("key3_held", false):
			spawn_count = 20
			get_tree().set_meta("key3_held", true)
	else:
		get_tree().set_meta("key3_held", false)

	if Input.is_key_pressed(KEY_4):
		if not get_tree().get_meta("key4_held", false):
			spawn_count = 50
			get_tree().set_meta("key4_held", true)
	else:
		get_tree().set_meta("key4_held", false)

	if Input.is_key_pressed(KEY_5):
		if not get_tree().get_meta("key5_held", false):
			spawn_count = 100
			get_tree().set_meta("key5_held", true)
	else:
		get_tree().set_meta("key5_held", false)


func _handle_speed_input() -> void:
	# +/= keys for speed up
	if Input.is_key_pressed(KEY_EQUAL) or Input.is_key_pressed(KEY_KP_ADD):
		if not get_tree().get_meta("speed_up_held", false):
			game_speed = minf(game_speed + 0.5, 5.0)
			Engine.time_scale = game_speed
			print("[Speed] %.1fx" % game_speed)
			get_tree().set_meta("speed_up_held", true)
	else:
		get_tree().set_meta("speed_up_held", false)

	# - keys for speed down
	if Input.is_key_pressed(KEY_MINUS) or Input.is_key_pressed(KEY_KP_SUBTRACT):
		if not get_tree().get_meta("speed_down_held", false):
			game_speed = maxf(game_speed - 0.5, 0.5)
			Engine.time_scale = game_speed
			print("[Speed] %.1fx" % game_speed)
			get_tree().set_meta("speed_down_held", true)
	else:
		get_tree().set_meta("speed_down_held", false)


# =============================================================================
# SPAWNING
# =============================================================================

func spawn_units_at(position: Vector3, count: int, is_player: bool) -> void:
	for i in range(count):
		var unit := _create_test_regiment(is_player)
		units_container.add_child(unit)

		var spawn_pos := position
		match spawn_mode:
			SpawnMode.SPREAD:
				# Spread in a circle
				var angle := (float(i) / float(count)) * TAU
				var radius := 5.0 + (i / 10) * 3.0
				spawn_pos += Vector3(cos(angle) * radius, 0, sin(angle) * radius)
			SpawnMode.LINE:
				# Line formation
				var row := i / 10
				var col := i % 10
				spawn_pos += Vector3(col * 3.0 - 15.0, 0, row * 3.0)

		unit.global_position = spawn_pos
		unit.leader.global_position = spawn_pos
		spawned_units.append(unit)

	print("[PathfindingTest] Spawned %d units at %s" % [count, position])


func _create_test_regiment(is_player: bool) -> Regiment:
	var unit: Regiment = RegimentScene.instantiate()

	# Load existing regiment data (has proper sprite atlas and all settings)
	var regiment_path: String
	if is_player:
		regiment_path = "res://battle_system/data/regiments/grtsword_regiment.tres"
	else:
		regiment_path = "res://battle_system/data/regiments/orcboyz_regiment.tres"

	var data: RegimentData = load(regiment_path)
	if not data:
		push_error("[PathfindingTest] Failed to load regiment data: %s" % regiment_path)
		return null

	# Duplicate so each unit has its own copy
	data = data.duplicate()
	data.faction_color = Color.BLUE if is_player else Color.RED

	unit.data = data
	unit.is_player_controlled = is_player
	unit.use_3d_soldiers = false
	unit.use_sprite_soldiers = true

	return unit


func clear_all_units() -> void:
	for unit in spawned_units:
		if is_instance_valid(unit):
			unit.queue_free()
	spawned_units.clear()
	print("[PathfindingTest] Cleared all units")


# =============================================================================
# TEST CASES
# =============================================================================

func run_test_single_obstacle() -> void:
	## Test 1: Single unit navigating around buildings
	clear_all_units()
	current_test = "Single Unit Obstacle"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.SINGLE_POINT
	spawn_units_at(SPAWN_A, 1, true)

	await get_tree().create_timer(0.5).timeout
	_move_all_units_to(TARGET_B)

	print("[Test] Running: %s" % current_test)


func run_test_head_on() -> void:
	## Test 2: Two units moving toward each other
	clear_all_units()
	current_test = "Head-On Collision"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.SINGLE_POINT
	spawn_units_at(Vector3(-30, 0, 0), 1, true)
	spawn_units_at(Vector3(30, 0, 0), 1, false)

	await get_tree().create_timer(0.5).timeout

	# Move player unit right, enemy unit left
	for unit in spawned_units:
		if unit.is_player_controlled:
			unit.leader.move_to(Vector3(30, 0, 0))
		else:
			unit.leader.move_to(Vector3(-30, 0, 0))
		unit.state = Regiment.State.MARCHING

	print("[Test] Running: %s" % current_test)


func run_test_narrow_passage() -> void:
	## Test 3: 20 units through 4-unit corridor
	clear_all_units()
	current_test = "Narrow Passage"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.SPREAD
	spawn_units_at(Vector3(-60, 0, 0), 20, true)

	await get_tree().create_timer(0.5).timeout
	_move_all_units_to(Vector3(60, 0, 0))

	print("[Test] Running: %s" % current_test)


func run_test_formation_corner() -> void:
	## Test 4: Formation moving around building corner
	clear_all_units()
	current_test = "Formation Corner"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.LINE
	spawn_units_at(Vector3(-40, 0, -40), 10, true)

	await get_tree().create_timer(0.5).timeout
	_move_all_units_to(Vector3(40, 0, 40))

	print("[Test] Running: %s" % current_test)


func run_test_convergence() -> void:
	## Test 5: 50 units to single point
	clear_all_units()
	current_test = "Convergence"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.SPREAD
	spawn_units_at(SPAWN_A, 25, true)
	spawn_units_at(SPAWN_B, 25, true)

	await get_tree().create_timer(0.5).timeout
	_move_all_units_to(CENTER)

	print("[Test] Running: %s" % current_test)


func run_test_criss_cross() -> void:
	## Test 6: Two groups passing through each other
	clear_all_units()
	current_test = "Criss-Cross"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.LINE
	spawn_units_at(Vector3(-50, 0, -20), 15, true)
	spawn_units_at(Vector3(50, 0, 20), 15, false)

	await get_tree().create_timer(0.5).timeout

	# Cross paths
	for unit in spawned_units:
		if unit.is_player_controlled:
			unit.leader.move_to(Vector3(50, 0, -20))
		else:
			unit.leader.move_to(Vector3(-50, 0, 20))
		unit.state = Regiment.State.MARCHING

	print("[Test] Running: %s" % current_test)


func run_test_stress() -> void:
	## Test 7: 100 units, all moving
	clear_all_units()
	current_test = "Stress Test"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	spawn_mode = SpawnMode.SPREAD
	spawn_units_at(SPAWN_A, 50, true)
	spawn_units_at(SPAWN_B, 50, false)

	await get_tree().create_timer(0.5).timeout

	# All units converge on center, then scatter
	_move_all_units_to(CENTER)

	print("[Test] Running: %s" % current_test)


func run_test_building_maze() -> void:
	## Test 8: Navigate through a dense building grid
	clear_all_units()
	clear_grid_buildings()
	current_test = "Building Maze"
	test_running = true
	test_start_time = Time.get_ticks_msec() / 1000.0

	# Spawn 4x4 grid of buildings in the center
	spawn_building_grid(4, 4, 15.0, Vector3(-30, 0, -30))

	await get_tree().create_timer(1.0).timeout

	spawn_mode = SpawnMode.SPREAD
	spawn_units_at(Vector3(-60, 0, -60), 20, true)

	await get_tree().create_timer(0.5).timeout
	_move_all_units_to(Vector3(60, 0, 60))

	print("[Test] Running: %s" % current_test)


func spawn_building_grid(rows: int, cols: int, spacing: float, offset: Vector3) -> void:
	## Spawn a grid of buildings for pathfinding tests.
	var obstacles := $NavigationRegion3D/TestTerrain/Obstacles
	if not obstacles:
		push_warning("[PathfindingTest] Obstacles node not found")
		return

	for row in range(rows):
		for col in range(cols):
			var building: Node3D = HouseSmallScene.instantiate()
			var pos := offset + Vector3(col * spacing, 0, row * spacing)
			building.transform.origin = pos
			building.name = "GridBuilding_%d_%d" % [row, col]
			obstacles.add_child(building)
			BuildingCollisionHelper.replace_with_box_collision(building)

	# Rebake nav mesh
	await get_tree().process_frame
	_bake_navigation_mesh()
	print("[PathfindingTest] Spawned %dx%d building grid" % [rows, cols])


func clear_grid_buildings() -> void:
	## Remove all dynamically spawned grid buildings.
	var obstacles := $NavigationRegion3D/TestTerrain/Obstacles
	if not obstacles:
		return

	for child in obstacles.get_children():
		if child.name.begins_with("GridBuilding_"):
			child.queue_free()

	await get_tree().process_frame
	_bake_navigation_mesh()


func stop_test() -> void:
	test_running = false
	current_test = ""
	print("[Test] Stopped")


func run_all_tests() -> void:
	## Run all test cases sequentially
	print("[Test] Running all tests...")

	await run_test_single_obstacle()
	await get_tree().create_timer(10.0).timeout

	await run_test_head_on()
	await get_tree().create_timer(10.0).timeout

	await run_test_narrow_passage()
	await get_tree().create_timer(15.0).timeout

	await run_test_formation_corner()
	await get_tree().create_timer(15.0).timeout

	await run_test_convergence()
	await get_tree().create_timer(15.0).timeout

	await run_test_criss_cross()
	await get_tree().create_timer(15.0).timeout

	await run_test_stress()
	await get_tree().create_timer(20.0).timeout

	await run_test_building_maze()
	await get_tree().create_timer(20.0).timeout

	print("[Test] All tests complete!")
	stop_test()


# =============================================================================
# UI CALLBACKS (connected from test_ui.tscn)
# =============================================================================

func _on_spawn_button_pressed() -> void:
	var pos := SPAWN_A if spawn_faction_player else SPAWN_B
	if spawn_faction_player and spawn_faction_enemy:
		spawn_units_at(SPAWN_A, spawn_count / 2, true)
		spawn_units_at(SPAWN_B, spawn_count / 2, false)
	elif spawn_faction_player:
		spawn_units_at(SPAWN_A, spawn_count, true)
	else:
		spawn_units_at(SPAWN_B, spawn_count, false)


func _on_clear_button_pressed() -> void:
	clear_all_units()


func _on_spawn_count_changed(value: float) -> void:
	spawn_count = int(value)


func _on_spawn_mode_changed(index: int) -> void:
	spawn_mode = index as SpawnMode


func _on_faction_player_toggled(pressed: bool) -> void:
	spawn_faction_player = pressed


func _on_faction_enemy_toggled(pressed: bool) -> void:
	spawn_faction_enemy = pressed


func _on_test_button_pressed(test_name: String) -> void:
	match test_name:
		"single_obstacle":
			run_test_single_obstacle()
		"head_on":
			run_test_head_on()
		"narrow_passage":
			run_test_narrow_passage()
		"formation_corner":
			run_test_formation_corner()
		"convergence":
			run_test_convergence()
		"criss_cross":
			run_test_criss_cross()
		"stress":
			run_test_stress()
		"building_maze":
			run_test_building_maze()
		"run_all":
			run_all_tests()
		"stop":
			stop_test()
