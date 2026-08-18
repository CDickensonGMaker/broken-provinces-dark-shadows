# The leader is a hidden node that does all the actual pathfinding.
# Soldiers in the regiment follow offsets from the leader's position.
# This keeps formation shape while navigating around obstacles.

class_name RegimentLeader
extends Node3D

# Preload to avoid parse-order issues with class_name
const TerrainHelperScript = preload("res://battle_system/terrain/terrain_helper.gd")

@onready var nav_agent: NavigationAgent3D = $NavigationAgent3D
var target_position: Vector3

# Base speeds (set from RegimentData in Regiment._ready)
var walk_speed: float = 1.75    # Normal marching pace (50% of old)
var run_speed: float = 2.0      # Slightly faster (running)
var charge_speed: float = 3.5   # Fast burst for charges (old infantry speed)
var charge_speed_distance: float = 15.0  # Distance charge speed lasts

# Speed modifier from parent regiment (fatigue, formation, etc.)
# Updated each frame by Regiment - DEI-inspired fatigue system
var speed_modifier: float = 1.0

# Movement mode (set by Regiment based on orders)
enum MoveMode { WALK, RUN, CHARGE }
var move_mode: MoveMode = MoveMode.WALK

# Charge burst tracking
var _charge_start_pos: Vector3 = Vector3.ZERO
var _charge_distance_used: float = 0.0

# Stuck detection (spring1944-inspired)
var _last_position: Vector3 = Vector3.ZERO
var _stuck_time: float = 0.0
const STUCK_THRESHOLD: float = 3.0  # Allow more time before declaring stuck (was 1.5 - too aggressive)
const STUCK_MOVE_THRESHOLD: float = 0.3  # Must move more than this to not be stuck (reduced tolerance)

# === VELOCITY-BASED MOVEMENT (Fix for rubberbanding) ===
# Leader computes velocity, Regiment applies it. This breaks the feedback loop
# where both Regiment (parent) and Leader (child) were writing to global_position.
var current_velocity: Vector3 = Vector3.ZERO  # Published for Regiment to read

# Avoidance system - stores safe velocity from NavigationAgent3D callback
var _safe_velocity: Vector3 = Vector3.ZERO
var _avoidance_velocity_computed: bool = false

# Debug data for pathfinding visualization (exposed for debug overlay)
var _debug_desired_velocity: Vector3 = Vector3.ZERO
var _debug_safe_velocity: Vector3 = Vector3.ZERO

# Smooth terrain height tracking (prevents jittering on terrain changes)
var _target_height: float = 0.0
var _current_height: float = 0.0
var _height_initialized: bool = false
const HEIGHT_LERP_SPEED: float = 12.0  # Higher = snappier, lower = smoother
const HEIGHT_SNAP_THRESHOLD: float = 3.0  # Instant snap if difference > this


## Get debug desired velocity (before avoidance) for visualization
func get_debug_desired_velocity() -> Vector3:
	return _debug_desired_velocity


## Get debug safe velocity (after avoidance) for visualization
func get_debug_safe_velocity() -> Vector3:
	return _debug_safe_velocity


## Get the effective movement speed based on mode and charge distance
func get_effective_speed() -> float:
	var base_speed: float

	match move_mode:
		MoveMode.CHARGE:
			# Charge speed only lasts for charge_speed_distance, then drops to run
			if _charge_distance_used < charge_speed_distance:
				base_speed = charge_speed
			else:
				base_speed = run_speed  # Slow down after charge burst expires
		MoveMode.RUN:
			base_speed = run_speed
		_:  # WALK
			base_speed = walk_speed

	return base_speed * speed_modifier


## Start a charge burst - resets charge distance tracking
func start_charge() -> void:
	move_mode = MoveMode.CHARGE
	_charge_start_pos = global_position
	_charge_distance_used = 0.0


## Set movement mode (called by Regiment)
func set_move_mode(mode: MoveMode) -> void:
	if move_mode != mode:
		move_mode = mode
		if mode == MoveMode.CHARGE:
			start_charge()


## Reset charge state when combat ends or order changes
func reset_charge_burst() -> void:
	_charge_distance_used = 0.0
	_charge_start_pos = global_position


func _ready():
	# Initialize target to current position to prevent spurious movement
	target_position = global_position
	current_velocity = Vector3.ZERO
	if nav_agent:
		nav_agent.target_position = global_position
		# Enable avoidance so units steer around each other
		nav_agent.avoidance_enabled = true
		# Tuned RVO parameters - must work WITH flocking, not against it
		nav_agent.neighbor_distance = 15.0   # Reduced - let flocking handle wider coordination
		nav_agent.max_neighbors = 8          # Reduced to avoid over-steering
		nav_agent.time_horizon_agents = 0.8  # Shorter prediction - flocking handles longer-term
		nav_agent.time_horizon_obstacles = 1.2  # Increased for better building avoidance
		nav_agent.radius = 3.0               # Must match nav_mesh.agent_radius exactly
		nav_agent.avoidance_priority = 0.5   # Default priority (adjusted per unit type)
		nav_agent.path_desired_distance = 2.0  # How close before moving to next waypoint
		nav_agent.target_desired_distance = 1.5  # How close to target = arrived
		# Connect to velocity_computed signal for proper avoidance
		nav_agent.velocity_computed.connect(_on_velocity_computed)


## Base RVO priority per unit type. Godot semantics: an agent only adjusts its
## velocity for agents of HIGHER OR EQUAL priority — so HIGH priority pushes
## through and LOW priority yields. The old table had this backwards (generals
## at 0.2 yielded to everyone, parked artillery at 0.8 plowed through the
## line) — one of the "mutual-yield mush" roots named in the 2026-08-18 RTS
## research pass.
var _base_avoidance_priority: float = 0.5
## Moving regiments get precedence over idle ones (idle yields, movers cut
## through) — kills the both-sides-yield deadlock in front of melees.
const PRIORITY_MOVING_BOOST: float = 0.15


func set_avoidance_priority_from_type(unit_type: int) -> void:
	if not nav_agent:
		return
	match unit_type:
		UnitType.Type.GENERAL:
			_base_avoidance_priority = 0.8   # Generals push through - important units
		UnitType.Type.CAVALRY:
			_base_avoidance_priority = 0.7   # Fast units yield little
		UnitType.Type.MONSTER:
			_base_avoidance_priority = 0.65  # Big units push through
		UnitType.Type.INFANTRY:
			_base_avoidance_priority = 0.5   # Standard priority
		UnitType.Type.RANGED:
			_base_avoidance_priority = 0.45  # Ranged yields slightly more
		UnitType.Type.ARTILLERY:
			_base_avoidance_priority = 0.2   # Artillery stationary, yields most
		_:
			_base_avoidance_priority = 0.5   # Default
	nav_agent.avoidance_priority = _base_avoidance_priority


func _get_terrain() -> Node3D:
	## Get terrain via centralized helper (Phase 6.4 deduplication)
	return TerrainHelperScript.get_terrain(get_tree())


func stop_movement():
	## Stop all movement immediately - for combat engagement
	target_position = global_position
	nav_agent.target_position = global_position
	nav_agent.set_velocity(Vector3.ZERO)  # Force velocity stop to prevent rubberbanding
	current_velocity = Vector3.ZERO  # Clear published velocity


const ARENA_MARGIN: float = 5.0  # Stay this far inside arena bounds


func move_to(pos: Vector3):
	# Clamp to arena bounds with safety margin (Phase 9.2)
	var map_bound: float = 90.0
	if AIAutoload:
		map_bound = AIAutoload.get_map_bounds()
	var safe_bound: float = map_bound - ARENA_MARGIN
	pos.x = clampf(pos.x, -safe_bound, safe_bound)
	pos.z = clampf(pos.z, -safe_bound, safe_bound)

	target_position = pos
	# Adjust target height to terrain (Phase 6.4: use helper)
	var terrain := _get_terrain()
	if terrain:
		pos.y = terrain.get_height_at(pos)

	# Check if navigation map is available
	var nav_map = nav_agent.get_navigation_map()
	var _nav_available = NavigationServer3D.map_get_iteration_id(nav_map) > 0

	nav_agent.target_position = pos


func _physics_process(delta):
	# === VELOCITY-BASED MOVEMENT WITH AVOIDANCE ===
	# Leader computes desired velocity, passes it through NavigationAgent3D avoidance,
	# then publishes the safe velocity for Regiment to apply.

	if nav_agent.is_navigation_finished():
		_stuck_time = 0.0  # Reset stuck timer when navigation complete
		current_velocity = Vector3.ZERO
		nav_agent.set_velocity(Vector3.ZERO)
		# Idle: yield to anyone still marching.
		nav_agent.avoidance_priority = maxf(0.05,
			_base_avoidance_priority - PRIORITY_MOVING_BOOST)
		return

	# DISABLED: Synchronized arrival was causing units to stop prematurely in congested areas
	# The flocking separation forces now handle spacing better without forced stopping
	# var regiment_node = get_parent()
	# if regiment_node and regiment_node.has_method("get") and regiment_node.get("flocking"):
	# 	var flocking = regiment_node.get("flocking")
	# 	if flocking and flocking.should_synchronized_stop(global_position, target_position):
	# 		current_velocity = current_velocity * 0.8
	# 		if current_velocity.length_squared() < 0.1:
	# 			current_velocity = Vector3.ZERO
	# 			nav_agent.set_velocity(Vector3.ZERO)
	# 			return

	# Stuck detection (spring1944-inspired)
	_check_stuck(delta)

	# Check if nav map is available
	var nav_map = nav_agent.get_navigation_map()
	var nav_available = nav_map != RID() and NavigationServer3D.map_get_iteration_id(nav_map) > 0

	var next: Vector3
	var dist_to_target = global_position.distance_to(nav_agent.target_position)

	if nav_available:
		next = nav_agent.get_next_path_position()
	else:
		# No navigation available - move directly towards target
		next = nav_agent.target_position

	var dist_to_next = global_position.distance_to(next)

	# Check if we've arrived at target
	if dist_to_target < 1.0:
		current_velocity = Vector3.ZERO
		nav_agent.set_velocity(Vector3.ZERO)
		return

	# Calculate direction to move
	var direction: Vector3

	# If next position is basically our current position but we're not at target, move directly
	# This handles: nav mesh not ready, position outside nav mesh, or nav stuck
	if dist_to_next < 0.5 and dist_to_target > 1.0:
		# Navigation is stuck or unavailable - move directly towards target.
		# THE BEELINE MUST RESPECT WATER: this fallback ignores the navmesh, so
		# on river maps it marched whole regiments straight through the channel
		# (and through the bridge posts) — HIS live report 2026-08-18. If the
		# next stride lands in deep water, stand at the bank instead; the nav
		# path (via the bridge) resumes when the corridor frees up.
		var dir_to_target = (nav_agent.target_position - global_position)
		dir_to_target.y = 0
		if dir_to_target.length() > 0.1:
			direction = dir_to_target.normalized()
			var terrain := _get_terrain()
			if terrain and terrain.has_method("get_water_depth"):
				var step_probe: Vector3 = global_position + direction * 2.0
				if terrain.get_water_depth(step_probe) > 0.6:
					current_velocity = Vector3.ZERO
					nav_agent.set_velocity(Vector3.ZERO)
					return
		else:
			current_velocity = Vector3.ZERO
			nav_agent.set_velocity(Vector3.ZERO)
			return
	else:
		direction = (next - global_position).normalized()
		direction.y = 0  # Keep movement horizontal

	if direction.length_squared() < 0.01:
		current_velocity = Vector3.ZERO
		nav_agent.set_velocity(Vector3.ZERO)
		return

	# Get speed based on movement mode (walk/run/charge)
	var effective_speed: float = get_effective_speed()

	# Track charge distance used
	if move_mode == MoveMode.CHARGE:
		_charge_distance_used += effective_speed * delta

	# Compute desired velocity
	var desired_velocity: Vector3 = direction * effective_speed

	# Fold flocking into the DESIRED velocity BEFORE the RVO solve. ORCA's
	# no-collision guarantee only holds when its output is applied verbatim;
	# the old order (solve, then perturb in Regiment._process_march)
	# reintroduced the very overlaps RVO existed to prevent — the #1 miswire
	# named by the 2026-08-18 engine audit. Flocking preserves speed, so this
	# only bends the request, never breaks the solve.
	var reg := get_parent()
	if reg and reg.get("flocking") != null:
		desired_velocity = reg.flocking.calculate_flocking_velocity(desired_velocity, delta)

	# Store for debug visualization
	_debug_desired_velocity = desired_velocity

	# Marching: take precedence over idle agents so movers cut through.
	nav_agent.avoidance_priority = minf(1.0,
		_base_avoidance_priority + PRIORITY_MOVING_BOOST)

	# Pass through NavigationAgent3D avoidance system
	# The velocity_computed callback will update current_velocity with the safe velocity
	if nav_agent.avoidance_enabled:
		nav_agent.set_velocity(desired_velocity)
		# current_velocity is set in _on_velocity_computed callback
	else:
		# No avoidance - use desired velocity directly
		current_velocity = desired_velocity
		_debug_safe_velocity = desired_velocity

	# Update facing based on velocity direction (rotation is fine to set here)
	if direction.length() > 0.01:
		var look_target = global_position + direction
		look_at(look_target, Vector3.UP)


## Callback from NavigationAgent3D avoidance system
## Receives the computed safe velocity that avoids other agents
func _on_velocity_computed(safe_velocity: Vector3) -> void:
	current_velocity = safe_velocity
	_debug_safe_velocity = safe_velocity  # Store for debug visualization


func _apply_terrain_height():
	## Smooth terrain height following (prevents jittering on terrain changes)
	var terrain := _get_terrain()
	if not terrain:
		return

	var terrain_height: float = terrain.get_height_at(global_position)
	_target_height = terrain_height

	# First time initialization - snap immediately
	if not _height_initialized:
		_current_height = terrain_height
		_height_initialized = true
		global_position.y = _current_height
		return

	# Snap instantly if very far off (teleport, spawn, large jump)
	var height_diff: float = absf(_current_height - _target_height)
	if height_diff > HEIGHT_SNAP_THRESHOLD:
		_current_height = _target_height
	else:
		# Smooth lerp toward target height
		# Faster movement = faster height adjustment
		var speed: float = current_velocity.length()
		var speed_factor: float = clampf(speed / 5.0, 0.5, 2.0)
		var delta: float = get_process_delta_time()
		_current_height = lerpf(_current_height, _target_height, HEIGHT_LERP_SPEED * speed_factor * delta)

	global_position.y = _current_height


func _enforce_arena_bounds() -> void:
	## Per-frame safety net: clamp position to arena bounds (Phase 9.3).
	## Catches edge cases where units drift outside via terrain push, formation reform, etc.
	var map_bound: float = 90.0
	if AIAutoload:
		map_bound = AIAutoload.get_map_bounds()
	var hard_limit: float = map_bound - 1.0  # 1 unit inside actual edge

	var clamped: bool = false
	if absf(global_position.x) > hard_limit:
		global_position.x = signf(global_position.x) * hard_limit
		clamped = true
	if absf(global_position.z) > hard_limit:
		global_position.z = signf(global_position.z) * hard_limit
		clamped = true

	if clamped and OS.is_debug_build():
		var parent_name: String = get_parent().name if get_parent() else "?"
		push_warning("RegimentLeader %s clamped to arena bounds at %s" % [parent_name, global_position])


func get_terrain_height(pos: Vector3) -> float:
	## Get terrain height at a position (Phase 6.4: use helper)
	return TerrainHelperScript.get_height_at(get_tree(), pos)


func get_terrain_slope() -> float:
	## Get slope angle at current position (in degrees) (Phase 6.4: use helper)
	return TerrainHelperScript.get_slope_at(get_tree(), global_position)


func _check_stuck(delta: float) -> void:
	## Check if unit is stuck and attempt recovery (spring1944-inspired).
	var moved_dist: float = global_position.distance_to(_last_position)

	if moved_dist < STUCK_MOVE_THRESHOLD:
		# Haven't moved much, might be stuck
		_stuck_time += delta
		if _stuck_time >= STUCK_THRESHOLD:
			_attempt_unstuck()
			_stuck_time = 0.0  # Reset timer after attempt
	else:
		# Moving normally, reset stuck timer
		_stuck_time = 0.0

	_last_position = global_position


func _attempt_unstuck() -> void:
	## Try to find a valid nearby position and nudge there.
	## Keep original destination so unstuck recovery doesn't cancel the user's order.

	var map_bound: float = 90.0
	if AIAutoload:
		map_bound = AIAutoload.get_map_bounds()
	var safe_bound: float = map_bound - ARENA_MARGIN

	# Expanded search radii for better unstuck recovery (Phase 9.1 + steering improvements)
	var search_radii := [3.0, 6.0, 10.0, 15.0]
	var angles := [0.0, PI/4, PI/2, 3*PI/4, PI, 5*PI/4, 3*PI/2, 7*PI/4]

	var best_pos: Vector3 = Vector3.INF
	var best_score: float = INF

	for radius in search_radii:
		for angle in angles:
			var test_offset := Vector3(cos(angle) * radius, 0, sin(angle) * radius)
			var test_pos := global_position + test_offset

			# Skip positions outside safe arena bounds
			if absf(test_pos.x) > safe_bound or absf(test_pos.z) > safe_bound:
				continue

			if not _is_valid_position(test_pos):
				continue

			# Prefer positions closer to original target (don't flee sideways)
			var score: float = test_pos.distance_to(target_position)
			if score < best_score:
				best_score = score
				best_pos = test_pos

	if best_pos == Vector3.INF:
		return  # No valid recovery - retry in 3 seconds

	# Nudge to nearby valid position and continue toward existing target.
	global_position = best_pos
	var terrain := _get_terrain()
	if terrain:
		global_position.y = terrain.get_height_at(global_position)
	nav_agent.target_position = target_position
	_last_position = global_position  # Prevent immediate re-stuck detection
	# Unstuck is a TELEPORT — drop the interpolation history or the leader
	# visibly slides from its old spot to the recovery point.
	reset_physics_interpolation()
	var reg := get_parent()
	if reg is Node3D:
		(reg as Node3D).reset_physics_interpolation()


func _is_valid_position(pos: Vector3) -> bool:
	## Check if a position is valid for movement.
	## Uses navigation map query if available, otherwise terrain check.

	# Check nav map if available
	var nav_map := nav_agent.get_navigation_map()
	if nav_map != RID() and NavigationServer3D.map_get_iteration_id(nav_map) > 0:
		var closest := NavigationServer3D.map_get_closest_point(nav_map, pos)
		var dist_to_closest := pos.distance_to(closest)
		return dist_to_closest < 1.5  # Tighter threshold - land ON the nav mesh

	# Fallback: just check terrain height is reasonable (Phase 6.4: use helper)
	var terrain := _get_terrain()
	if terrain:
		var height: float = terrain.get_height_at(pos)
		return height > -100.0  # Not below water/void

	return true  # Assume valid if no checks possible
