## FlockingBehavior
## Boids-style flocking forces applied on top of NavigationAgent3D pathfinding.
## Provides separation, alignment, cohesion for smooth group movement.
## Inspired by Spring 1944 / StarCraft 2 group movement systems.
##
## Enhanced with research from:
## - jdxdev Boids for RTS (directional avoidance, priority system)
## - How to RTS Steering (side-locking, synchronized arrival)
class_name FlockingBehavior
extends RefCounted


# Force weights (tuneable) - balanced to work WITH NavigationAgent3D RVO avoidance
# RVO handles close-range collision avoidance, flocking handles group coordination
const SEPARATION_WEIGHT: float = 0.6   # Reduced - RVO handles close avoidance, this is backup
const ALIGNMENT_WEIGHT: float = 0.5    # Match velocity direction of neighbors
const COHESION_WEIGHT: float = 0.3     # Stay with the group center (gentle pull)
const HEAT_AVOIDANCE_WEIGHT: float = 0.4  # Steer away from congested areas
const PATH_FOLLOWING_WEIGHT: float = 2.5  # Navigation path is dominant (increased)

# Perception radii
const SEPARATION_RADIUS: float = 6.0   # Reduced - RVO covers close range with its neighbor_distance
const ALIGNMENT_RADIUS: float = 15.0   # Medium range - match velocity
const COHESION_RADIUS: float = 25.0    # Far range - stay with group (reduced for tighter formations)

# Neighbor cache for performance (avoid querying every frame)
const NEIGHBOR_CACHE_INTERVAL: float = 0.15  # Refresh every 150ms

# Synchronized arrival constants
const ARRIVAL_RADIUS: float = 3.0  # Distance to consider "arrived"
const NEIGHBOR_STOP_CHECK_RADIUS: float = 5.0  # Radius to check neighbor stop states

# Avoidance side-locking to prevent flickering
const AVOIDANCE_LOCK_DURATION: float = 0.5  # Lock side for 500ms

# Reference to owning regiment
var regiment: Node = null  # Regiment type, but use Node to avoid cyclic ref

# Cached data
var _cached_neighbors: Array = []
var _neighbor_cache_timer: float = 0.0

# Side-locking for avoidance (prevents flickering left/right)
var _avoidance_side: float = 0.0  # -1 = left, +1 = right, 0 = not locked
var _avoidance_lock_timer: float = 0.0

# Debug data for visualization
var _debug_separation: Vector3 = Vector3.ZERO
var _debug_alignment: Vector3 = Vector3.ZERO
var _debug_cohesion: Vector3 = Vector3.ZERO
var _debug_heat_avoidance: Vector3 = Vector3.ZERO


func _init(p_regiment: Node) -> void:
	regiment = p_regiment


## Calculate flocking-adjusted velocity.
## Called each frame from Regiment._process_march().
func calculate_flocking_velocity(desired_velocity: Vector3, delta: float) -> Vector3:
	if not regiment or not is_instance_valid(regiment):
		return desired_velocity

	# Skip flocking if velocity is negligible
	if desired_velocity.length_squared() < 0.01:
		return desired_velocity

	# Update avoidance lock timer
	if _avoidance_lock_timer > 0:
		_avoidance_lock_timer -= delta
		if _avoidance_lock_timer < 0:
			_avoidance_lock_timer = 0

	# Refresh neighbor cache periodically (performance optimization)
	_neighbor_cache_timer -= delta
	if _neighbor_cache_timer <= 0:
		_refresh_neighbor_cache()
		_neighbor_cache_timer = NEIGHBOR_CACHE_INTERVAL

	# If no neighbors, just return the path-following velocity
	if _cached_neighbors.is_empty():
		_debug_separation = Vector3.ZERO
		_debug_alignment = Vector3.ZERO
		_debug_cohesion = Vector3.ZERO
		_debug_heat_avoidance = Vector3.ZERO
		return desired_velocity

	# Calculate flocking forces
	var separation := _calculate_separation()
	var alignment := _calculate_alignment()
	var cohesion := _calculate_cohesion()
	var heat_avoidance := _calculate_heat_avoidance()

	# Store debug data
	_debug_separation = separation
	_debug_alignment = alignment
	_debug_cohesion = cohesion
	_debug_heat_avoidance = heat_avoidance

	# Combine forces with weights
	var flocking_force := Vector3.ZERO
	flocking_force += separation * SEPARATION_WEIGHT
	flocking_force += alignment * ALIGNMENT_WEIGHT
	flocking_force += cohesion * COHESION_WEIGHT
	flocking_force += heat_avoidance * HEAT_AVOIDANCE_WEIGHT

	# Blend with path-following velocity
	# Path following is dominant, flocking adjusts direction
	var result := desired_velocity * PATH_FOLLOWING_WEIGHT + flocking_force

	# Maintain original speed (only adjust direction, not speed)
	var target_speed := desired_velocity.length()
	if result.length_squared() > 0.01 and target_speed > 0.1:
		result = result.normalized() * target_speed

	return result


## Update cached list of nearby allied units.
func _refresh_neighbor_cache() -> void:
	_cached_neighbors.clear()

	if not AIAutoload or not AIAutoload.spatial_hash:
		return

	if not regiment or not is_instance_valid(regiment):
		return

	var my_faction: int = 0 if regiment.is_player_controlled else 1
	var nearby: Array = AIAutoload.query_allies(
		regiment.global_position,
		COHESION_RADIUS,
		my_faction
	)

	for other in nearby:
		if other == regiment:
			continue
		if not is_instance_valid(other):
			continue
		# Skip dead/routing units
		if other.has_method("get") and other.get("state") in [3, 4]:  # ROUTING=3, DEAD=4
			continue
		# Only track moving units for alignment (skip engaged units)
		_cached_neighbors.append(other)


## Separation: Steer AROUND nearby neighbors, not directly away.
## Uses perpendicular force relative to goal direction to prevent trapping.
## Also considers relative velocity (closing speed) for anticipatory avoidance.
func _calculate_separation() -> Vector3:
	var force := Vector3.ZERO

	# Get goal direction (where we're trying to go)
	var goal_direction := Vector3.ZERO
	if regiment.has_method("get") and regiment.get("leader"):
		var my_leader = regiment.get("leader")
		if my_leader and is_instance_valid(my_leader):
			var target = my_leader.target_position
			goal_direction = (target - regiment.global_position)
			goal_direction.y = 0
			if goal_direction.length_squared() > 0.01:
				goal_direction = goal_direction.normalized()

	# Get my velocity for closing speed calculation
	var my_velocity := Vector3.ZERO
	if regiment.has_method("get") and regiment.get("leader"):
		var my_leader = regiment.get("leader")
		if my_leader and is_instance_valid(my_leader):
			my_velocity = my_leader.current_velocity

	for other in _cached_neighbors:
		if not is_instance_valid(other):
			continue

		var diff: Vector3 = regiment.global_position - other.global_position
		diff.y = 0  # Keep horizontal
		var dist: float = diff.length()

		if dist > 0.1 and dist < SEPARATION_RADIUS:
			# Inverse distance weighting - closer units push harder
			var weight: float = (SEPARATION_RADIUS - dist) / SEPARATION_RADIUS
			weight = weight * weight  # Quadratic falloff for stronger close-range push

			# Calculate perpendicular avoidance direction (steer AROUND, not away)
			var avoidance_dir: Vector3
			if goal_direction.length_squared() > 0.01:
				# Choose perpendicular direction (left or right of goal direction)
				var perpendicular := Vector3(-goal_direction.z, 0, goal_direction.x)
				# Pick side based on which way the obstacle is (with side-locking)
				var side := _get_avoidance_side(diff, perpendicular)
				avoidance_dir = perpendicular * side
			else:
				# No goal direction - fall back to direct push
				avoidance_dir = diff.normalized()

			# Calculate closing speed for anticipatory avoidance
			var velocity_boost := 1.0
			if other.has_method("get") and other.get("leader"):
				var other_leader = other.get("leader")
				if other_leader and is_instance_valid(other_leader):
					var other_velocity: Vector3 = other_leader.current_velocity
					var relative_velocity: Vector3 = my_velocity - other_velocity

					# Closing speed: positive if approaching, negative if separating
					var closing_speed := -relative_velocity.dot(diff.normalized())

					# Boost weight if approaching each other (anticipate collision)
					if closing_speed > 0.5:
						velocity_boost = 1.0 + closing_speed * 0.5  # Up to 1.5x at high closing speed

			# Apply priority-based weight based on neighbor type
			var priority_weight := _get_neighbor_separation_weight(other)

			force += avoidance_dir * weight * velocity_boost * priority_weight

	return force


## Get avoidance side with locking to prevent flickering.
## Returns -1 (left), +1 (right) based on obstacle position and lock state.
func _get_avoidance_side(diff: Vector3, perpendicular: Vector3) -> float:
	# If locked, keep current side
	if _avoidance_lock_timer > 0:
		return _avoidance_side

	# Calculate natural side
	var natural_side := signf(diff.dot(perpendicular))
	if natural_side == 0:
		natural_side = 1.0

	# Lock if different from current (prevents flickering)
	if _avoidance_side != 0 and _avoidance_side != natural_side:
		# Keep current side
		return _avoidance_side

	# Update side and lock
	_avoidance_side = natural_side
	_avoidance_lock_timer = AVOIDANCE_LOCK_DURATION
	return _avoidance_side


## Get separation weight based on neighbor state/type.
## Higher weight = push harder to avoid.
func _get_neighbor_separation_weight(other: Node) -> float:
	# Enemies: strong avoidance
	if other.has_method("get"):
		var other_controlled = other.get("is_player_controlled")
		var my_controlled = regiment.is_player_controlled
		if other_controlled != null and other_controlled != my_controlled:
			return 2.0

	# Check if neighbor is stationary (holding position)
	if other.has_method("get") and other.get("leader"):
		var other_leader = other.get("leader")
		if other_leader and is_instance_valid(other_leader):
			var other_velocity: Vector3 = other_leader.current_velocity
			if other_velocity.length_squared() < 0.1:
				return 0.5  # Stationary ally - minimal avoidance

	# Moving ally - standard avoidance
	return 1.0


## Check if unit should stop based on neighbor states.
## Returns true if we should decelerate/stop collectively (synchronized arrival).
func should_synchronized_stop(my_position: Vector3, my_target: Vector3) -> bool:
	var dist_to_target := my_position.distance_to(my_target)

	# Only check near arrival
	if dist_to_target > ARRIVAL_RADIUS * 2:
		return false

	# Check if nearby neighbors are stopped
	var stopped_neighbors := 0
	var total_nearby := 0

	for other in _cached_neighbors:
		if not is_instance_valid(other):
			continue

		var other_pos: Vector3 = other.global_position
		var dist: float = my_position.distance_to(other_pos)

		if dist < NEIGHBOR_STOP_CHECK_RADIUS:
			total_nearby += 1
			# Check if neighbor is stopped (very low velocity)
			if other.has_method("get") and other.get("leader"):
				var other_leader = other.get("leader")
				if other_leader and is_instance_valid(other_leader):
					var other_velocity: Vector3 = other_leader.current_velocity
					if other_velocity.length_squared() < 0.1:
						stopped_neighbors += 1

	# If majority of neighbors are stopped and we're close to target, stop too
	if total_nearby > 0 and stopped_neighbors >= total_nearby * 0.5:
		return dist_to_target < ARRIVAL_RADIUS * 1.5

	return false


## Alignment: Steer toward average velocity of neighbors.
func _calculate_alignment() -> Vector3:
	var avg_velocity := Vector3.ZERO
	var count: int = 0

	for other in _cached_neighbors:
		if not is_instance_valid(other):
			continue

		var other_pos: Vector3 = other.global_position
		var dist: float = regiment.global_position.distance_to(other_pos)

		if dist < ALIGNMENT_RADIUS:
			# Get the other regiment's velocity if available
			if other.has_method("get") and other.get("leader"):
				var other_leader = other.get("leader")
				if other_leader and is_instance_valid(other_leader):
					var other_velocity: Vector3 = other_leader.current_velocity
					if other_velocity.length_squared() > 0.1:
						avg_velocity += other_velocity
						count += 1

	if count > 0:
		avg_velocity /= float(count)
		# Return the adjustment needed to align with average
		if regiment.has_method("get") and regiment.get("leader"):
			var my_velocity: Vector3 = regiment.get("leader").current_velocity
			return avg_velocity - my_velocity

	return Vector3.ZERO


## Cohesion: Steer toward center of mass of neighbor group.
func _calculate_cohesion() -> Vector3:
	var center := Vector3.ZERO
	var count: int = 0

	for other in _cached_neighbors:
		if not is_instance_valid(other):
			continue

		var other_pos: Vector3 = other.global_position
		var dist: float = regiment.global_position.distance_to(other_pos)

		if dist < COHESION_RADIUS:
			center += other_pos
			count += 1

	if count > 0:
		center /= float(count)
		var direction: Vector3 = center - regiment.global_position
		direction.y = 0
		if direction.length_squared() > 0.01:
			return direction.normalized()

	return Vector3.ZERO


## Heat Avoidance: Steer away from congested areas using threat heatmap.
## High friendly strength = congested area to avoid.
func _calculate_heat_avoidance() -> Vector3:
	if not AIAutoload or not AIAutoload.threat_heatmap:
		return Vector3.ZERO

	if not regiment or not is_instance_valid(regiment):
		return Vector3.ZERO

	var my_faction: int = 0 if regiment.is_player_controlled else 1
	var my_pos: Vector3 = regiment.global_position

	# Sample congestion in 4 cardinal directions
	var sample_dist: float = 10.0
	var directions: Array[Vector3] = [
		Vector3(0, 0, -1),  # North
		Vector3(0, 0, 1),   # South
		Vector3(-1, 0, 0),  # West
		Vector3(1, 0, 0),   # East
	]

	var best_direction := Vector3.ZERO
	var lowest_congestion: float = INF

	for dir in directions:
		var sample_pos: Vector3 = my_pos + dir * sample_dist
		# Congestion = allied strength in area (many friendlies = congested)
		var congestion: float = AIAutoload.threat_heatmap.get_my_strength_at(sample_pos, my_faction)

		if congestion < lowest_congestion:
			lowest_congestion = congestion
			best_direction = dir

	# Only apply if current area is congested and there's a better option
	var current_congestion: float = AIAutoload.threat_heatmap.get_my_strength_at(my_pos, my_faction)

	# Threshold: only avoid if congestion is significant and we found a better spot
	if current_congestion > 15.0 and lowest_congestion < current_congestion * 0.6:
		return best_direction

	return Vector3.ZERO


## Get debug info for visualization.
func get_debug_info() -> Dictionary:
	return {
		"separation": _debug_separation,
		"alignment": _debug_alignment,
		"cohesion": _debug_cohesion,
		"heat_avoidance": _debug_heat_avoidance,
		"neighbor_count": _cached_neighbors.size(),
		"avoidance_side": _avoidance_side,
		"avoidance_locked": _avoidance_lock_timer > 0,
	}
