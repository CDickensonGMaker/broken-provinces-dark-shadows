# Persistent battalion state for campaign map.
# Tracks position, movement, and regiment roster.
class_name BattalionData
extends Resource


@export var battalion_id: String = ""
@export var battalion_name: String = "Unnamed Battalion"

# Position on campaign map
@export var map_position: Vector2 = Vector2.ZERO

# Movement
@export var movement_points: float = 100.0
@export var max_movement_points: float = 100.0
@export var queued_path: Array = []  # Waypoints to final destination

# Regiments in this battalion
@export var regiments: Array = []  # Array of RegimentData
@export var max_regiments: int = 6  # Upgradeable to 10

# Supply wagons (max 2 per army stack)
@export var supply_wagons: int = 0
const MAX_SUPPLY_WAGONS: int = 2

# Supply status (DEI/Napoleon style)
@export var supply_status: float = 100.0  # 0-100%
@export var in_friendly_territory: bool = true
@export var replenishment_cooldown: int = 0  # Turns since last battle

# Visual
@export var banner_texture: Texture2D
@export var battalion_color: Color = Color.BLUE


func get_total_soldiers() -> int:
	var total := 0
	for regiment in regiments:
		total += regiment.current_soldiers
	return total


func get_total_upkeep() -> int:
	var total := 0
	for regiment in regiments:
		# Use meta or default value
		var upkeep: int = regiment.get_meta("upkeep_cost", 10)
		total += upkeep
	return total


func can_move(distance: float) -> bool:
	return movement_points >= distance


func spend_movement(amount: float) -> void:
	movement_points = maxf(0.0, movement_points - amount)


func refresh_movement() -> void:
	## The general's army_speed_mod is applied here, at the start of each turn.
	## Before this, army_speed_mod was a dead export: traits advertised faster
	## marching and nothing ever read the value, so "+5% march speed" was pure
	## flavour text. BattalionData is only ever constructed for the player's
	## armies (CampaignManager and faction select), so the player general's
	## modifier is the right one; is_active() is false when no profile exists.
	var speed_mod: float = 0.0
	if BattleModifiers and BattleModifiers.is_active():
		speed_mod = BattleModifiers.get_army_speed_mod(true)
	movement_points = max_movement_points * (1.0 + speed_mod)


func apply_battle_casualties(casualty_report: Dictionary) -> void:
	# A battalion that has just fought does not recover this turn — the field
	# is the one place an army cannot rebuild. Nothing set this cooldown before
	# (nor read it, since replenishment itself never ran).
	replenishment_cooldown = 1

	# Casualty report has player_unit_stats nested dict with regiment names as keys
	var player_stats: Dictionary = casualty_report.get("player_unit_stats", {})

	for regiment in regiments:
		if not player_stats.has(regiment.regiment_name):
			continue

		var stat: Dictionary = player_stats[regiment.regiment_name]
		# Use survived count directly - authoritative from battle
		regiment.current_soldiers = stat.get("survived", regiment.current_soldiers)

		# Veterancy carries home (never DOWN — replenishment dilution is the
		# only thing that lowers it, in apply_replenishment)
		var earned_level: int = int(stat.get("veterancy_level", 0))
		var earned_xp: int = int(stat.get("veterancy_xp", 0))
		if earned_level > int(regiment.get_meta("veterancy_level", 0)):
			regiment.set_meta("veterancy_level", earned_level)
		if earned_xp > int(regiment.get_meta("veterancy_xp", 0)):
			regiment.set_meta("veterancy_xp", earned_xp)


# Path queue methods for multi-turn movement
func has_queued_path() -> bool:
	return queued_path.size() > 0


func clear_queued_path() -> void:
	queued_path.clear()


func set_queued_path(path: Array) -> void:
	queued_path = path.duplicate()


func get_next_waypoint() -> Vector2:
	if queued_path.size() > 0:
		return queued_path[0]
	return Vector2.ZERO


func consume_waypoint() -> void:
	if queued_path.size() > 0:
		queued_path.remove_at(0)


# =============================================================================
# Supply System (DEI/Napoleon style)
# =============================================================================

const SUPPLY_INFANTRY := 1.0
const SUPPLY_CAVALRY := 2.0
const SUPPLY_MONSTER := 4.0

func get_supply_consumption() -> float:
	var total := 0.0
	for regiment in regiments:
		# Check unit category for supply cost multiplier
		var multiplier := SUPPLY_INFANTRY
		if regiment.has_meta("supply_cost"):
			multiplier = regiment.get_meta("supply_cost")
		elif _is_cavalry_type(regiment):
			multiplier = SUPPLY_CAVALRY
		elif regiment.has_meta("unit_category") and regiment.get_meta("unit_category") == "monster":
			multiplier = SUPPLY_MONSTER
		total += multiplier
	return total


func _is_cavalry_type(regiment: Resource) -> bool:
	# Check meta first, then unit_type enum
	if regiment.has_meta("unit_category"):
		return regiment.get_meta("unit_category") == "cavalry"
	# UnitType.Type.CAVALRY = 2 in the enum
	if "unit_type" in regiment:
		return regiment.unit_type == UnitType.Type.CAVALRY
	return false


func apply_replenishment(rate: float) -> void:
	# Napoleon TW style - free replenishment based on location
	for regiment in regiments:
		if regiment.current_soldiers >= regiment.max_soldiers:
			continue

		var max_replenish := int(regiment.max_soldiers * rate)
		var actual := mini(max_replenish, regiment.max_soldiers - regiment.current_soldiers)

		if actual > 0:
			regiment.current_soldiers += actual
			_dilute_veterancy(regiment, actual)


## Fresh recruits water down a veteran regiment — the Napoleon: Total War rule.
##
## THIS USED TO BE A NO-OP. The old code decremented the "veterancy_level" meta
## only, but a regiment seeds its next battle from "veterancy_xp"
## (Regiment._setup_veterancy) and VeterancySystem recomputes the level from
## that XP. The demoted level was therefore overwritten by the untouched XP the
## instant the next battle loaded, so veterancy was a ONE-WAY RATCHET: every
## regiment that survived long enough climbed to Elite and could never fall
## back, which removes the whole reason to protect a veteran unit.
##
## XP now scales by the share of the regiment that is new blood, which is also
## truer than a flat one-level drop: topping up four men costs a veteran
## regiment almost nothing, while rebuilding it from a remnant costs most of
## its experience.
func _dilute_veterancy(regiment: Resource, replacements: int) -> void:
	if not regiment.has_meta("veterancy_xp"):
		return
	var carried_xp: int = int(regiment.get_meta("veterancy_xp", 0))
	if carried_xp <= 0:
		return

	# Share of the post-replenishment unit that has never seen a fight.
	var strength: int = maxi(1, regiment.current_soldiers)
	var green_ratio: float = clampf(float(replacements) / float(strength), 0.0, 1.0)
	if green_ratio <= 0.05:
		return  # a handful of replacements is not a dilution

	var kept_xp: int = int(round(float(carried_xp) * (1.0 - green_ratio)))
	regiment.set_meta("veterancy_xp", kept_xp)
	regiment.set_meta("veterancy_level", VeterancySystem.level_for_xp(kept_xp))


func apply_attrition(damage_percent: float) -> int:
	# Apply attrition losses to all regiments
	var total_losses := 0
	for regiment in regiments:
		var losses := int(regiment.current_soldiers * damage_percent)
		losses = mini(losses, regiment.current_soldiers - 1)  # Keep at least 1
		regiment.current_soldiers -= losses
		total_losses += losses
	return total_losses


func can_add_regiment() -> bool:
	return regiments.size() < max_regiments


# =============================================================================
# Supply Wagon Management (Max 2 per army stack)
# =============================================================================

func can_add_supply_wagon() -> bool:
	return supply_wagons < MAX_SUPPLY_WAGONS


func add_supply_wagon() -> bool:
	if can_add_supply_wagon():
		supply_wagons += 1
		return true
	return false


func remove_supply_wagon() -> bool:
	if supply_wagons > 0:
		supply_wagons -= 1
		return true
	return false


func get_supply_wagon_count() -> int:
	return supply_wagons


func get_strength_summary() -> Dictionary:
	var infantry := 0
	var ranged := 0
	var cavalry := 0
	var special := 0

	for regiment in regiments:
		var category := _get_regiment_category(regiment)
		match category:
			"infantry":
				infantry += regiment.current_soldiers
			"ranged":
				ranged += regiment.current_soldiers
			"cavalry":
				cavalry += regiment.current_soldiers
			_:
				special += regiment.current_soldiers

	return {
		"total": get_total_soldiers(),
		"infantry": infantry,
		"ranged": ranged,
		"cavalry": cavalry,
		"special": special,
		"regiments": regiments.size()
	}


func _get_regiment_category(regiment: Resource) -> String:
	# Check meta first
	if regiment.has_meta("unit_category"):
		return regiment.get_meta("unit_category")
	# Fall back to unit_type enum
	if "unit_type" in regiment:
		match regiment.unit_type:
			UnitType.Type.INFANTRY:
				return "infantry"
			UnitType.Type.RANGED:
				return "ranged"
			UnitType.Type.CAVALRY:
				return "cavalry"
			_:
				return "special"
	return "infantry"
