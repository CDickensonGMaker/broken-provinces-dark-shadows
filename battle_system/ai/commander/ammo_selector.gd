class_name AmmoSelector
extends RefCounted

## Selects optimal round type based on target characteristics.
## AI artillery will automatically choose the best ammunition for the situation.
##
## Selection criteria (Total War inspired):
## - GRAPESHOT: Close range + dense infantry formations
## - CHAIN_SHOT: Cavalry and large beasts
## - SOLID_SHOT: High armor targets, fortifications
## - EXPLOSIVE: Large formations, area denial
## - INCENDIARY: Buildings, forests, morale warfare
## - SHRAPNEL: Light infantry, exposed targets

const WeaponClassDataScript = preload("res://battle_system/data/weapon_class_data.gd")

# Distance thresholds (as ratio of max range)
const CLOSE_RANGE_RATIO: float = 0.4    # 40% of max range = close
const MID_RANGE_RATIO: float = 0.7      # 70% of max range = mid

# Target size thresholds
const LARGE_FORMATION_COUNT: int = 30   # 30+ soldiers = large formation
const SMALL_FORMATION_COUNT: int = 15   # Under 15 = small formation

# Armor thresholds
const HIGH_ARMOR_THRESHOLD: int = 8     # 8+ armor = heavily armored
const LOW_ARMOR_THRESHOLD: int = 3      # Under 3 = lightly armored


## Select the optimal round type for the given attacker and target.
## Returns WeaponClassData.RoundType enum value.
static func select_round_type(attacker: Regiment, target: Regiment) -> int:
	if not attacker or not attacker.data or not target or not target.data:
		return WeaponClassDataScript.RoundType.STANDARD

	# Check what rounds are available to this artillery
	var available_rounds: Array = _get_available_rounds(attacker)
	if available_rounds.is_empty():
		return WeaponClassDataScript.RoundType.STANDARD

	var target_type: int = target.data.unit_type
	var distance: float = attacker.global_position.distance_to(target.global_position)
	var max_range: float = attacker.data.range_distance
	var range_ratio: float = distance / max_range if max_range > 0 else 1.0
	var soldier_count: int = target.current_soldiers
	var target_armor: int = target.data.armor if target.data else 0

	# === CLOSE RANGE DECISION ===
	if range_ratio < CLOSE_RANGE_RATIO:
		# Grapeshot is devastating at close range against infantry
		if target_type == UnitType.Type.INFANTRY and soldier_count > 20:
			if WeaponClassDataScript.RoundType.GRAPESHOT in available_rounds:
				return WeaponClassDataScript.RoundType.GRAPESHOT

	# === CAVALRY / LARGE TARGETS ===
	if target_type == UnitType.Type.CAVALRY or _is_large_target(target):
		if WeaponClassDataScript.RoundType.CHAIN_SHOT in available_rounds:
			return WeaponClassDataScript.RoundType.CHAIN_SHOT

	# === HIGH ARMOR TARGETS ===
	if target_armor >= HIGH_ARMOR_THRESHOLD:
		if WeaponClassDataScript.RoundType.SOLID_SHOT in available_rounds:
			return WeaponClassDataScript.RoundType.SOLID_SHOT

	# === LARGE FORMATIONS ===
	if soldier_count > LARGE_FORMATION_COUNT:
		if WeaponClassDataScript.RoundType.EXPLOSIVE in available_rounds:
			return WeaponClassDataScript.RoundType.EXPLOSIVE
		if WeaponClassDataScript.RoundType.SHRAPNEL in available_rounds:
			return WeaponClassDataScript.RoundType.SHRAPNEL

	# === LIGHT INFANTRY / EXPOSED ===
	if target_armor < LOW_ARMOR_THRESHOLD and target_type == UnitType.Type.INFANTRY:
		if WeaponClassDataScript.RoundType.SHRAPNEL in available_rounds:
			return WeaponClassDataScript.RoundType.SHRAPNEL

	# === DEFAULT ===
	return WeaponClassDataScript.RoundType.STANDARD


## Get list of available round types for this artillery regiment.
## Based on weapon class and potentially upgrade/supply state.
static func _get_available_rounds(attacker: Regiment) -> Array:
	var weapon_class: int = attacker.data.weapon_class if attacker.data else 0

	# Different artillery types have different ammo options
	match weapon_class:
		RegimentData.WeaponClass.CANNON:
			return [
				WeaponClassDataScript.RoundType.STANDARD,
				WeaponClassDataScript.RoundType.SOLID_SHOT,
				WeaponClassDataScript.RoundType.GRAPESHOT,
				WeaponClassDataScript.RoundType.CHAIN_SHOT,
			]
		RegimentData.WeaponClass.MORTAR:
			return [
				WeaponClassDataScript.RoundType.STANDARD,
				WeaponClassDataScript.RoundType.EXPLOSIVE,
				WeaponClassDataScript.RoundType.INCENDIARY,
				WeaponClassDataScript.RoundType.SHRAPNEL,
			]
		RegimentData.WeaponClass.WAR_MACHINE:
			return [
				WeaponClassDataScript.RoundType.STANDARD,
				WeaponClassDataScript.RoundType.EXPLOSIVE,
			]
		_:
			return [WeaponClassDataScript.RoundType.STANDARD]


## Check if target is a large unit (monster, war machine, etc.)
static func _is_large_target(target: Regiment) -> bool:
	if not target.data:
		return false

	# Check unit type for large units
	if target.data.unit_type == UnitType.Type.MONSTER:
		return true

	# Check for special large unit keywords in name
	var name_lower: String = target.data.regiment_name.to_lower() if target.data.regiment_name else ""
	var large_keywords: Array[String] = ["giant", "dragon", "treeman", "troll", "ogre", "mammoth", "hydra"]
	for keyword in large_keywords:
		if keyword in name_lower:
			return true

	return false


## Debug utility: Get ammo selection reasoning for display.
static func get_selection_reasoning(attacker: Regiment, target: Regiment) -> Dictionary:
	if not attacker or not attacker.data or not target or not target.data:
		return {"selected": "STANDARD", "reason": "Invalid input"}

	var target_type: int = target.data.unit_type
	var distance: float = attacker.global_position.distance_to(target.global_position)
	var max_range: float = attacker.data.range_distance
	var range_ratio: float = distance / max_range if max_range > 0 else 1.0
	var soldier_count: int = target.current_soldiers
	var target_armor: int = target.data.armor if target.data else 0

	var selected: int = select_round_type(attacker, target)
	var selected_name: String = WeaponClassDataScript.RoundType.keys()[selected] if selected < WeaponClassDataScript.RoundType.size() else "UNKNOWN"

	var reason: String = ""
	match selected:
		WeaponClassDataScript.RoundType.GRAPESHOT:
			reason = "Close range (%.0f%%) + infantry (%d soldiers)" % [range_ratio * 100, soldier_count]
		WeaponClassDataScript.RoundType.CHAIN_SHOT:
			reason = "Cavalry/Large target"
		WeaponClassDataScript.RoundType.SOLID_SHOT:
			reason = "High armor target (armor=%d)" % target_armor
		WeaponClassDataScript.RoundType.EXPLOSIVE:
			reason = "Large formation (%d soldiers)" % soldier_count
		WeaponClassDataScript.RoundType.SHRAPNEL:
			reason = "Light infantry (armor=%d)" % target_armor
		WeaponClassDataScript.RoundType.INCENDIARY:
			reason = "Morale/area denial"
		_:
			reason = "Default selection"

	return {
		"selected": selected_name,
		"selected_id": selected,
		"reason": reason,
		"distance": distance,
		"range_ratio": range_ratio,
		"soldier_count": soldier_count,
		"target_armor": target_armor,
		"target_type": UnitType.Type.keys()[target_type] if target_type < UnitType.Type.size() else "UNKNOWN"
	}
