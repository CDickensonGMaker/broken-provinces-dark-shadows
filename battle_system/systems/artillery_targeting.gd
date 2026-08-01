class_name ArtilleryTargeting
extends RefCounted

## Calculates realistic aim points for artillery based on:
## - Target prediction (leading moving targets)
## - Scatter based on ballistic_skill and distance
## - Weather effects
## - Crew experience/veterancy
##
## Total War-inspired artillery AI targeting system.
## Instead of player clicking exact impact point, AI calculates where to aim
## based on the target regiment with realistic scatter and lead prediction.

# Constants (Total War inspired)
const BASE_ACCURACY: float = 0.75           # 75% base accuracy
const SKILL_ACCURACY_BONUS: float = 0.015   # +1.5% per ballistic_skill point
const MAX_ACCURACY: float = 0.95            # Cap at 95%
const MIN_ACCURACY: float = 0.30            # Floor at 30%

const SCATTER_BASE_DEGREES: float = 3.0     # Base scatter angle
const SCATTER_DISTANCE_FACTOR: float = 0.02 # +2% scatter per unit distance
const SCATTER_MAX_DEGREES: float = 12.0     # Max scatter cap

# Formation spread constants
const FORMATION_SPREAD_FACTOR: float = 0.4  # Aim within 40% of formation bounds


## Calculate the AI-determined aim point for artillery firing at a target regiment.
## Returns a position vector where the projectile should be aimed.
static func calculate_aim_point(
	attacker: Regiment,
	target: Regiment,
	weapon_config: Dictionary
) -> Vector3:
	# 1. Get target center and predict future position
	var target_pos: Vector3 = _predict_target_position(attacker, target, weapon_config)

	# 2. Add formation spread (aim at random point in formation)
	target_pos = _add_formation_spread(target, target_pos)

	# 3. Calculate scatter based on accuracy
	var scatter: Vector3 = _calculate_scatter(attacker, target_pos, weapon_config)

	return target_pos + scatter


## Lead prediction: estimate where target will be when projectile arrives.
## Accounts for target velocity and estimated flight time.
static func _predict_target_position(
	attacker: Regiment,
	target: Regiment,
	config: Dictionary
) -> Vector3:
	var target_pos: Vector3 = target.global_position
	var distance: float = attacker.global_position.distance_to(target_pos)
	var projectile_speed: float = config.get("speed", 50.0)

	# Estimate flight time (simplified - doesn't account for arc)
	var flight_time: float = distance / projectile_speed

	# Get target velocity from regiment leader
	var target_velocity: Vector3 = Vector3.ZERO
	if target.leader and target.leader.get("current_velocity"):
		target_velocity = target.leader.current_velocity

	# Apply lead if target is moving
	if target_velocity.length() > 0.5:
		var predicted_offset: Vector3 = target_velocity * flight_time
		# Don't over-predict (cap at 50% of distance)
		if predicted_offset.length() > distance * 0.5:
			predicted_offset = predicted_offset.normalized() * distance * 0.5
		target_pos += predicted_offset

	return target_pos


## Add formation spread - aim at a random point within the target formation.
## This simulates artillery targeting specific parts of a unit.
static func _add_formation_spread(target: Regiment, center: Vector3) -> Vector3:
	# Calculate formation dimensions based on soldier count and spacing
	var formation_width: float = _get_formation_width(target)
	var formation_depth: float = _get_formation_depth(target)

	# Random offset within formation bounds (weighted toward center)
	var x_offset: float = randf_range(-formation_width * FORMATION_SPREAD_FACTOR, formation_width * FORMATION_SPREAD_FACTOR)
	var z_offset: float = randf_range(-formation_depth * FORMATION_SPREAD_FACTOR, formation_depth * FORMATION_SPREAD_FACTOR)

	return center + Vector3(x_offset, 0, z_offset)


## Calculate scatter based on accuracy factors.
## Lower accuracy = more scatter, creating realistic hit patterns.
static func _calculate_scatter(
	attacker: Regiment,
	target_pos: Vector3,
	config: Dictionary
) -> Vector3:
	var distance: float = attacker.global_position.distance_to(target_pos)
	var max_range: float = attacker.data.range_distance if attacker.data else 100.0

	# Base accuracy from ballistic skill
	var ballistic_skill: int = attacker.data.ballistic_skill if attacker.data else 30
	var accuracy: float = BASE_ACCURACY + (ballistic_skill * SKILL_ACCURACY_BONUS)

	# Range falloff (accuracy decreases beyond 50% range)
	var range_ratio: float = distance / max_range
	if range_ratio > 0.5:
		var falloff: float = (range_ratio - 0.5) * 2.0  # 0 at 50%, 1 at 100%
		accuracy *= lerpf(1.0, 0.6, falloff)

	# Weather modifier
	var weather_mod: float = _get_weather_accuracy_modifier()
	accuracy *= weather_mod

	# Veterancy bonus (+3% per rank, similar to Total War)
	var veterancy_level: int = _get_veterancy_level(attacker)
	accuracy += veterancy_level * 0.03

	# Clamp accuracy
	accuracy = clampf(accuracy, MIN_ACCURACY, MAX_ACCURACY)

	# Convert accuracy to scatter (lower accuracy = more scatter)
	var inaccuracy: float = 1.0 - accuracy
	var scatter_degrees: float = SCATTER_BASE_DEGREES + (inaccuracy * 10.0)
	scatter_degrees += distance * SCATTER_DISTANCE_FACTOR
	scatter_degrees = minf(scatter_degrees, SCATTER_MAX_DEGREES)

	# Apply scatter as random offset
	var scatter_radius: float = tan(deg_to_rad(scatter_degrees)) * distance
	var scatter_angle: float = randf() * TAU

	return Vector3(
		cos(scatter_angle) * scatter_radius * randf(),
		0,
		sin(scatter_angle) * scatter_radius * randf()
	)


## Get accuracy modifier from weather system.
static func _get_weather_accuracy_modifier() -> float:
	if WeatherSystem and WeatherSystem.has_method("get_ranged_accuracy_modifier"):
		return WeatherSystem.get_ranged_accuracy_modifier()
	return 1.0


## Get veterancy level from regiment's veterancy system.
static func _get_veterancy_level(regiment: Regiment) -> int:
	if regiment.veterancy and regiment.veterancy.has_method("get_current_level"):
		return regiment.veterancy.get_current_level()
	elif regiment.veterancy:
		# Try direct property access
		return regiment.veterancy.get("current_level") if regiment.veterancy.get("current_level") else 0
	return 0


## Calculate formation width based on soldier count and formation type.
## Uses actual soldier count and typical formation spacing.
static func _get_formation_width(regiment: Regiment) -> float:
	var soldier_count: int = regiment.current_soldiers
	if soldier_count <= 0:
		return 5.0  # Minimum default

	# Get formation-specific width calculation
	var ranks: int = _get_formation_ranks(regiment)
	var soldiers_per_rank: int = ceili(float(soldier_count) / float(ranks))
	var spacing: float = regiment.FORMATION_SPACING if regiment.get("FORMATION_SPACING") else 1.2

	return float(soldiers_per_rank) * spacing


## Calculate formation depth based on soldier count and formation type.
static func _get_formation_depth(regiment: Regiment) -> float:
	var soldier_count: int = regiment.current_soldiers
	if soldier_count <= 0:
		return 5.0  # Minimum default

	var ranks: int = _get_formation_ranks(regiment)
	var spacing: float = regiment.FORMATION_SPACING if regiment.get("FORMATION_SPACING") else 1.2

	return float(ranks) * spacing


## Get number of ranks based on formation type.
static func _get_formation_ranks(regiment: Regiment) -> int:
	match regiment.current_formation:
		FormationType.Type.LINE:
			return 2
		FormationType.Type.COLUMN:
			return maxi(4, regiment.current_soldiers / 4)
		FormationType.Type.WEDGE:
			return 3
		FormationType.Type.SQUARE:
			return ceili(sqrt(float(regiment.current_soldiers)))
		FormationType.Type.LOOSE:
			return 2
		FormationType.Type.SHIELD_WALL:
			return 3
		FormationType.Type.SCHILTRON:
			return ceili(sqrt(float(regiment.current_soldiers)))
		_:
			return 2


## Debug utility: Get accuracy calculation breakdown for display.
static func get_accuracy_breakdown(attacker: Regiment, target: Regiment) -> Dictionary:
	var distance: float = attacker.global_position.distance_to(target.global_position)
	var max_range: float = attacker.data.range_distance if attacker.data else 100.0
	var ballistic_skill: int = attacker.data.ballistic_skill if attacker.data else 30

	var base_acc: float = BASE_ACCURACY + (ballistic_skill * SKILL_ACCURACY_BONUS)
	var range_ratio: float = distance / max_range

	var range_modifier: float = 1.0
	if range_ratio > 0.5:
		range_modifier = lerpf(1.0, 0.6, (range_ratio - 0.5) * 2.0)

	var weather_mod: float = _get_weather_accuracy_modifier()
	var veterancy_level: int = _get_veterancy_level(attacker)
	var vet_bonus: float = veterancy_level * 0.03

	var final_acc: float = clampf((base_acc * range_modifier * weather_mod) + vet_bonus, MIN_ACCURACY, MAX_ACCURACY)

	return {
		"base_accuracy": base_acc,
		"ballistic_skill": ballistic_skill,
		"distance": distance,
		"max_range": max_range,
		"range_ratio": range_ratio,
		"range_modifier": range_modifier,
		"weather_modifier": weather_mod,
		"veterancy_level": veterancy_level,
		"veterancy_bonus": vet_bonus,
		"final_accuracy": final_acc
	}
