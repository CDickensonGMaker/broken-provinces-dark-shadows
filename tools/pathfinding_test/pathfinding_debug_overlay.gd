## 2D Debug Overlay for Pathfinding Visualization
## Draws vectors, waypoints, and labels on screen space.
## Works with Control node, uses _draw() for canvas rendering.
extends Control

# Colors for different debug elements
const COLOR_DESIRED_VELOCITY := Color.RED
const COLOR_SAFE_VELOCITY := Color.GREEN
const COLOR_SEPARATION := Color.ORANGE
const COLOR_WAYPOINT := Color.CYAN
const COLOR_STUCK := Color(1.0, 0.2, 0.2, 0.8)
const COLOR_SPATIAL_HASH_LOW := Color(0.2, 0.2, 0.8, 0.3)
const COLOR_SPATIAL_HASH_HIGH := Color(0.8, 0.2, 0.2, 0.5)

# Reference to camera for world-to-screen projection
var camera: Camera3D = null

# Cached data for drawing (updated each frame)
var _unit_data: Array[Dictionary] = []
var _waypoint_data: Array[Dictionary] = []
var _spatial_hash_cells: Array[Dictionary] = []

# Animation for stuck highlight
var _stuck_pulse_time: float = 0.0


func _ready() -> void:
	# Find camera
	await get_tree().process_frame
	camera = get_viewport().get_camera_3d()

	# Set to draw over everything
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _process(delta: float) -> void:
	if not camera:
		camera = get_viewport().get_camera_3d()
		return

	_stuck_pulse_time += delta * 4.0  # Pulse speed

	# Gather debug data from units
	_gather_unit_data()
	_gather_waypoint_data()
	_gather_spatial_hash_data()

	# Trigger redraw
	queue_redraw()


func _gather_unit_data() -> void:
	_unit_data.clear()

	var units := get_tree().get_nodes_in_group("all_regiments")
	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue

		var entry := {}
		entry["position"] = unit.global_position
		entry["is_stuck"] = unit.leader._stuck_time > 0.5

		# Get debug velocities from leader if exposed
		if unit.leader.has_method("get_debug_desired_velocity"):
			entry["desired_velocity"] = unit.leader.get_debug_desired_velocity()
		else:
			# Fallback: use current_velocity direction scaled up
			entry["desired_velocity"] = unit.leader.current_velocity.normalized() * 3.0

		if unit.leader.has_method("get_debug_safe_velocity"):
			entry["safe_velocity"] = unit.leader.get_debug_safe_velocity()
		else:
			entry["safe_velocity"] = unit.leader.current_velocity

		# Get separation force if exposed
		if unit.has_method("get_debug_separation_force"):
			entry["separation_force"] = unit.get_debug_separation_force()
		else:
			entry["separation_force"] = Vector3.ZERO

		_unit_data.append(entry)


func _gather_waypoint_data() -> void:
	_waypoint_data.clear()

	if not DebugFlags or not DebugFlags.pathfinding_waypoints:
		return

	var units := get_tree().get_nodes_in_group("all_regiments")
	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue

		# Get navigation path from leader's nav agent
		var nav_agent: NavigationAgent3D = unit.leader.nav_agent
		if nav_agent:
			var path := nav_agent.get_current_navigation_path()
			for point in path:
				_waypoint_data.append({
					"position": point,
					"is_next": point == nav_agent.get_next_path_position()
				})


func _gather_spatial_hash_data() -> void:
	_spatial_hash_cells.clear()

	if not DebugFlags or not DebugFlags.pathfinding_spatial_hash:
		return

	if not AIAutoload or not AIAutoload.spatial_hash:
		return

	var hash_ref = AIAutoload.spatial_hash
	if not hash_ref.has_method("get_cell_data"):
		return

	var cell_data = hash_ref.get_cell_data()
	for cell in cell_data:
		_spatial_hash_cells.append(cell)


func _draw() -> void:
	if not camera:
		return

	# Draw spatial hash grid first (background)
	if DebugFlags and DebugFlags.pathfinding_spatial_hash:
		_draw_spatial_hash()

	# Draw waypoints
	if DebugFlags and DebugFlags.pathfinding_waypoints:
		_draw_waypoints()

	# Draw per-unit debug info
	for unit_data in _unit_data:
		var screen_pos := _world_to_screen(unit_data["position"])
		if not _is_on_screen(screen_pos):
			continue

		# Draw stuck highlight
		if DebugFlags and DebugFlags.pathfinding_stuck and unit_data["is_stuck"]:
			_draw_stuck_indicator(screen_pos)

		# Draw avoidance vectors
		if DebugFlags and DebugFlags.pathfinding_avoidance:
			_draw_velocity_arrow(screen_pos, unit_data["desired_velocity"], COLOR_DESIRED_VELOCITY, "desired")
			_draw_velocity_arrow(screen_pos, unit_data["safe_velocity"], COLOR_SAFE_VELOCITY, "safe")

		# Draw separation force
		if DebugFlags and DebugFlags.pathfinding_separation:
			var sep_force: Vector3 = unit_data["separation_force"]
			if sep_force.length_squared() > 0.01:
				_draw_velocity_arrow(screen_pos, sep_force, COLOR_SEPARATION, "sep")


func _draw_velocity_arrow(origin: Vector2, velocity: Vector3, color: Color, label: String) -> void:
	if velocity.length_squared() < 0.01:
		return

	# Project velocity endpoint to screen
	var world_origin: Vector3 = Vector3.ZERO
	# Find world position from any unit at this screen position
	for data in _unit_data:
		var test_pos := _world_to_screen(data["position"])
		if test_pos.distance_to(origin) < 5.0:
			world_origin = data["position"]
			break

	if world_origin == Vector3.ZERO:
		return

	var world_end := world_origin + velocity * 5.0  # Scale for visibility
	var screen_end := _world_to_screen(world_end)

	# Draw arrow line
	draw_line(origin, screen_end, color, 2.0)

	# Draw arrowhead
	var dir := (screen_end - origin).normalized()
	var perp := Vector2(-dir.y, dir.x)
	var arrow_size := 8.0
	var arrow_p1 := screen_end - dir * arrow_size + perp * arrow_size * 0.5
	var arrow_p2 := screen_end - dir * arrow_size - perp * arrow_size * 0.5
	draw_polygon([screen_end, arrow_p1, arrow_p2], [color])


func _draw_stuck_indicator(screen_pos: Vector2) -> void:
	# Pulsing red circle
	var pulse := (sin(_stuck_pulse_time) + 1.0) * 0.5
	var radius := 20.0 + pulse * 10.0
	var alpha := 0.3 + pulse * 0.4
	var color := Color(COLOR_STUCK.r, COLOR_STUCK.g, COLOR_STUCK.b, alpha)

	draw_arc(screen_pos, radius, 0, TAU, 32, color, 3.0)

	# "STUCK" label
	var font := ThemeDB.fallback_font
	var text := "STUCK"
	var text_size := font.get_string_size(text, HORIZONTAL_ALIGNMENT_CENTER, -1, 12)
	draw_string(font, screen_pos - Vector2(text_size.x * 0.5, -25), text, HORIZONTAL_ALIGNMENT_CENTER, -1, 12, COLOR_STUCK)


func _draw_waypoints() -> void:
	for wp in _waypoint_data:
		var screen_pos := _world_to_screen(wp["position"])
		if not _is_on_screen(screen_pos):
			continue

		var radius := 6.0 if wp["is_next"] else 4.0
		var color := Color.WHITE if wp["is_next"] else COLOR_WAYPOINT

		draw_circle(screen_pos, radius, color)


func _draw_spatial_hash() -> void:
	for cell in _spatial_hash_cells:
		var world_min: Vector3 = cell["min"]
		var world_max: Vector3 = cell["max"]
		var count: int = cell["count"]

		# Project cell corners to screen
		var corners := [
			_world_to_screen(Vector3(world_min.x, 0, world_min.z)),
			_world_to_screen(Vector3(world_max.x, 0, world_min.z)),
			_world_to_screen(Vector3(world_max.x, 0, world_max.z)),
			_world_to_screen(Vector3(world_min.x, 0, world_max.z)),
		]

		# Check if any corner is on screen
		var any_visible := false
		for corner in corners:
			if _is_on_screen(corner):
				any_visible = true
				break

		if not any_visible:
			continue

		# Color based on density (0-10+ units)
		var t := clampf(float(count) / 10.0, 0.0, 1.0)
		var color := COLOR_SPATIAL_HASH_LOW.lerp(COLOR_SPATIAL_HASH_HIGH, t)

		# Draw cell outline
		if count > 0:
			draw_polygon(corners, [color])

		# Draw cell edges
		var edge_color := color
		edge_color.a = 0.6
		for i in range(4):
			draw_line(corners[i], corners[(i + 1) % 4], edge_color, 1.0)

		# Draw count label if units present
		if count > 0:
			var center: Vector2 = (corners[0] + corners[2]) * 0.5
			var font := ThemeDB.fallback_font
			draw_string(font, center - Vector2(5, -5), str(count), HORIZONTAL_ALIGNMENT_CENTER, -1, 14, Color.WHITE)


func _world_to_screen(world_pos: Vector3) -> Vector2:
	if not camera:
		return Vector2.ZERO

	if camera.is_position_behind(world_pos):
		return Vector2(-1000, -1000)  # Off screen

	return camera.unproject_position(world_pos)


func _is_on_screen(screen_pos: Vector2) -> bool:
	var viewport_size := get_viewport_rect().size
	return screen_pos.x >= -50 and screen_pos.x <= viewport_size.x + 50 \
		and screen_pos.y >= -50 and screen_pos.y <= viewport_size.y + 50
