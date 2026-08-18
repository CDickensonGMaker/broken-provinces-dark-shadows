class_name AbilityType
extends RefCounted

## Active abilities that units can use.
## THIN compatibility shim: the enum stays here (UIs index by it), but ability
## DATA lives in AbilityData resources (.tres) under battle_system/data/abilities/.
## New eras add abilities by authoring a .tres — no engine edit required.

enum Type {
	NONE,
	# Cavalry
	CHARGE,           # Speed boost + damage spike
	WEDGE_CHARGE,     # Devastating wedge formation charge

	# Infantry
	BRACE,            # Plant against incoming charge
	SHIELD_WALL,      # Form defensive wall

	# Ranged
	VOLLEY_FIRE,      # Synchronized volley (more morale damage)
	FIRE_AT_WILL,     # Toggle automatic firing
	HOLD_FIRE,        # Stop firing (conserve ammo)

	# General/Hero
	WAR_CRY,          # +morale to nearby units
	RALLY,            # Recover routing units
	INSPIRE,          # Temporary combat boost
}

enum TargetMode {
	NONE,             # No targeting needed
	SELF,             # Affects this unit only
	ALLY,             # Target friendly unit
	ENEMY,            # Target enemy unit
	POSITION,         # Target ground position
	DIRECTION,        # Target direction (for charges)
}

const ABILITY_DIR := "res://battle_system/data/abilities/"

# Type -> AbilityData, filled by one directory scan on first access.
static var _registry: Dictionary = {}
static var _loaded: bool = false


static func _ensure_loaded() -> void:
	if _loaded:
		return
	_loaded = true
	var dir := DirAccess.open(ABILITY_DIR)
	if not dir:
		push_error("AbilityType: cannot open ability directory: " + ABILITY_DIR)
		return
	var files: Array[String] = []
	dir.list_dir_begin()
	var file_name := dir.get_next()
	while file_name != "":
		if not dir.current_is_dir():
			# Exported builds surface .tres as .tres.remap in some configs
			var base := file_name.trim_suffix(".remap")
			if base.ends_with(".tres"):
				files.append(base)
		file_name = dir.get_next()
	dir.list_dir_end()
	files.sort()
	for f in files:
		var data: AbilityData = load(ABILITY_DIR + f) as AbilityData
		if data:
			_registry[data.ability_type as Type] = data


## Registry access: the AbilityData resource for an ability, or null.
static func get_ability(ability: Type) -> AbilityData:
	_ensure_loaded()
	return _registry.get(ability, null)


static func get_name(ability: Type) -> String:
	var data: AbilityData = get_ability(ability)
	return data.ability_name if data else "Unknown"


static func get_cooldown(ability: Type) -> float:
	var data: AbilityData = get_ability(ability)
	return data.cooldown if data else 0.0


static func get_abilities_for_unit_type(unit_type: UnitType.Type) -> Array[Type]:
	_ensure_loaded()
	var result: Array[Type] = []
	for ability_type in _registry.keys():
		var data: AbilityData = _registry[ability_type]
		if int(unit_type) in data.unit_types:
			result.append(ability_type)
	# The old const dict iterated in enum order — keep that order for UI slots.
	result.sort()
	return result
