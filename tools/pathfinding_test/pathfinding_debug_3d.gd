## 3D Debug Visualization for Pathfinding
## Draws arrows, spheres, and grid in 3D world space using ImmediateMesh.
## Better for spatial understanding than 2D overlay.
extends Node3D

# Materials for different debug elements
var mat_desired: StandardMaterial3D
var mat_safe: StandardMaterial3D
var mat_separation: StandardMaterial3D
var mat_waypoint: StandardMaterial3D
var mat_stuck: StandardMaterial3D
var mat_navmesh: StandardMaterial3D

# Mesh instance for drawing
var mesh_instance: MeshInstance3D
var immediate_mesh: ImmediateMesh

# Waypoint sphere mesh (reused)
var waypoint_multimesh: MultiMeshInstance3D
var waypoint_mm: MultiMesh

# Nav mesh visualization
var navmesh_instance: MeshInstance3D
var navmesh_mesh: ImmediateMesh


func _ready() -> void:
	_setup_materials()
	_setup_mesh_instance()
	_setup_waypoint_multimesh()
	_setup_navmesh_instance()


func _setup_materials() -> void:
	# Desired velocity (red)
	mat_desired = StandardMaterial3D.new()
	mat_desired.albedo_color = Color.RED
	mat_desired.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_desired.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat_desired.no_depth_test = true

	# Safe velocity (green)
	mat_safe = StandardMaterial3D.new()
	mat_safe.albedo_color = Color.GREEN
	mat_safe.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_safe.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat_safe.no_depth_test = true

	# Separation force (orange)
	mat_separation = StandardMaterial3D.new()
	mat_separation.albedo_color = Color.ORANGE
	mat_separation.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_separation.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat_separation.no_depth_test = true

	# Waypoints (cyan)
	mat_waypoint = StandardMaterial3D.new()
	mat_waypoint.albedo_color = Color.CYAN
	mat_waypoint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_waypoint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA

	# Stuck indicator (pulsing red)
	mat_stuck = StandardMaterial3D.new()
	mat_stuck.albedo_color = Color(1, 0.2, 0.2, 0.6)
	mat_stuck.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_stuck.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat_stuck.no_depth_test = true

	# Nav mesh edges (blue wireframe)
	mat_navmesh = StandardMaterial3D.new()
	mat_navmesh.albedo_color = Color(0.3, 0.5, 1.0, 0.5)
	mat_navmesh.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_navmesh.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA


func _setup_mesh_instance() -> void:
	mesh_instance = MeshInstance3D.new()
	immediate_mesh = ImmediateMesh.new()
	mesh_instance.mesh = immediate_mesh
	mesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mesh_instance)


func _setup_waypoint_multimesh() -> void:
	# Create sphere mesh for waypoints
	var sphere := SphereMesh.new()
	sphere.radius = 0.3
	sphere.height = 0.6
	sphere.radial_segments = 8
	sphere.rings = 4
	sphere.material = mat_waypoint

	# MultiMesh for efficient drawing
	waypoint_mm = MultiMesh.new()
	waypoint_mm.transform_format = MultiMesh.TRANSFORM_3D
	waypoint_mm.mesh = sphere
	waypoint_mm.instance_count = 0

	waypoint_multimesh = MultiMeshInstance3D.new()
	waypoint_multimesh.multimesh = waypoint_mm
	waypoint_multimesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(waypoint_multimesh)


func _setup_navmesh_instance() -> void:
	navmesh_instance = MeshInstance3D.new()
	navmesh_mesh = ImmediateMesh.new()
	navmesh_instance.mesh = navmesh_mesh
	navmesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(navmesh_instance)


func _process(_delta: float) -> void:
	# Clear previous frame
	immediate_mesh.clear_surfaces()
	navmesh_mesh.clear_surfaces()

	# Gather and draw debug data
	if DebugFlags:
		if DebugFlags.pathfinding_avoidance or DebugFlags.pathfinding_separation:
			_draw_unit_vectors()

		if DebugFlags.pathfinding_waypoints:
			_draw_waypoints()

		if DebugFlags.pathfinding_stuck:
			_draw_stuck_indicators()

		if DebugFlags.pathfinding_navmesh:
			_draw_navmesh_edges()


func _draw_unit_vectors() -> void:
	var units := get_tree().get_nodes_in_group("all_regiments")

	immediate_mesh.surface_begin(Mesh.PRIMITIVE_LINES)

	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue

		var pos := unit.global_position + Vector3.UP * 1.0  # Raise above ground

		# Desired velocity (red) - F7
		if DebugFlags.pathfinding_avoidance:
			var desired: Vector3
			if unit.leader.has_method("get_debug_desired_velocity"):
				desired = unit.leader.get_debug_desired_velocity()
			else:
				desired = unit.leader.current_velocity.normalized() * 3.0

			if desired.length_squared() > 0.01:
				_add_arrow(pos, pos + desired * 3.0, Color.RED)

			# Safe velocity (green)
			var safe: Vector3
			if unit.leader.has_method("get_debug_safe_velocity"):
				safe = unit.leader.get_debug_safe_velocity()
			else:
				safe = unit.leader.current_velocity

			if safe.length_squared() > 0.01:
				_add_arrow(pos + Vector3.UP * 0.2, pos + Vector3.UP * 0.2 + safe * 3.0, Color.GREEN)

		# Separation force (orange) - F8
		if DebugFlags.pathfinding_separation:
			var sep_force: Vector3
			if unit.has_method("get_debug_separation_force"):
				sep_force = unit.get_debug_separation_force()
			else:
				sep_force = Vector3.ZERO

			if sep_force.length_squared() > 0.01:
				_add_arrow(pos + Vector3.UP * 0.4, pos + Vector3.UP * 0.4 + sep_force * 5.0, Color.ORANGE)

	immediate_mesh.surface_end()


func _add_arrow(from: Vector3, to: Vector3, color: Color) -> void:
	# Main line
	immediate_mesh.surface_set_color(color)
	immediate_mesh.surface_add_vertex(from)
	immediate_mesh.surface_add_vertex(to)

	# Arrowhead
	var dir := (to - from).normalized()
	var arrow_len := 0.5
	var arrow_width := 0.2

	# Find perpendicular vectors
	var up := Vector3.UP
	if absf(dir.dot(up)) > 0.9:
		up = Vector3.RIGHT
	var right := dir.cross(up).normalized()
	var fwd := right.cross(dir).normalized()

	var arrow_base := to - dir * arrow_len
	var p1 := arrow_base + right * arrow_width
	var p2 := arrow_base - right * arrow_width
	var p3 := arrow_base + fwd * arrow_width
	var p4 := arrow_base - fwd * arrow_width

	# Draw arrowhead lines
	immediate_mesh.surface_add_vertex(to)
	immediate_mesh.surface_add_vertex(p1)
	immediate_mesh.surface_add_vertex(to)
	immediate_mesh.surface_add_vertex(p2)
	immediate_mesh.surface_add_vertex(to)
	immediate_mesh.surface_add_vertex(p3)
	immediate_mesh.surface_add_vertex(to)
	immediate_mesh.surface_add_vertex(p4)


func _draw_waypoints() -> void:
	var waypoints: Array[Vector3] = []

	var units := get_tree().get_nodes_in_group("all_regiments")
	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue

		var nav_agent: NavigationAgent3D = unit.leader.nav_agent
		if nav_agent:
			var path := nav_agent.get_current_navigation_path()
			for point in path:
				waypoints.append(point + Vector3.UP * 0.5)

	# Update multimesh
	waypoint_mm.instance_count = waypoints.size()
	for i in range(waypoints.size()):
		var t := Transform3D.IDENTITY
		t.origin = waypoints[i]
		waypoint_mm.set_instance_transform(i, t)


func _draw_stuck_indicators() -> void:
	var units := get_tree().get_nodes_in_group("all_regiments")

	immediate_mesh.surface_begin(Mesh.PRIMITIVE_LINES, mat_stuck)

	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue

		# Check if stuck
		if unit.leader._stuck_time > 0.5:
			var pos := unit.global_position + Vector3.UP * 0.5
			var radius := 3.0

			# Draw circle around stuck unit
			var segments := 16
			for i in range(segments):
				var angle1 := float(i) / segments * TAU
				var angle2 := float(i + 1) / segments * TAU
				var p1 := pos + Vector3(cos(angle1) * radius, 0, sin(angle1) * radius)
				var p2 := pos + Vector3(cos(angle2) * radius, 0, sin(angle2) * radius)
				immediate_mesh.surface_set_color(mat_stuck.albedo_color)
				immediate_mesh.surface_add_vertex(p1)
				immediate_mesh.surface_add_vertex(p2)

			# Draw X above unit
			var x_size := 1.5
			var x_height := 4.0
			var x_pos := pos + Vector3.UP * x_height
			immediate_mesh.surface_add_vertex(x_pos + Vector3(-x_size, 0, -x_size))
			immediate_mesh.surface_add_vertex(x_pos + Vector3(x_size, 0, x_size))
			immediate_mesh.surface_add_vertex(x_pos + Vector3(-x_size, 0, x_size))
			immediate_mesh.surface_add_vertex(x_pos + Vector3(x_size, 0, -x_size))

	immediate_mesh.surface_end()


func _draw_navmesh_edges() -> void:
	# Find NavigationRegion3D in parent scene
	var nav_region: NavigationRegion3D = null
	var parent := get_parent()
	if parent:
		nav_region = parent.get_node_or_null("NavigationRegion3D")

	if not nav_region or not nav_region.navigation_mesh:
		return

	var navmesh: NavigationMesh = nav_region.navigation_mesh

	navmesh_mesh.surface_begin(Mesh.PRIMITIVE_LINES, mat_navmesh)

	# Get polygon data and draw edges
	var vertices := navmesh.get_vertices()
	var polygon_count := navmesh.get_polygon_count()

	for i in range(polygon_count):
		var polygon := navmesh.get_polygon(i)
		var vert_count := polygon.size()

		for j in range(vert_count):
			var idx1 := polygon[j]
			var idx2 := polygon[(j + 1) % vert_count]

			if idx1 < vertices.size() and idx2 < vertices.size():
				var v1 := nav_region.global_transform * vertices[idx1] + Vector3.UP * 0.1
				var v2 := nav_region.global_transform * vertices[idx2] + Vector3.UP * 0.1

				navmesh_mesh.surface_set_color(mat_navmesh.albedo_color)
				navmesh_mesh.surface_add_vertex(v1)
				navmesh_mesh.surface_add_vertex(v2)

	navmesh_mesh.surface_end()
