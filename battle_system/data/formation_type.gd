class_name FormationType
extends RefCounted

## Formation types for units.
## THIN compatibility shim: the enum stays here (consumers index by it), but
## formation DATA lives in FormationProfile resources (.tres) under
## battle_system/data/formations/. New eras add formations by authoring a
## .tres — no engine edit required.

enum Type {
	LINE,         # Default - wide, 2-3 ranks deep (all infantry/archers)
	COLUMN,       # Narrow, deep - fast travel, weak combat (all units)
	WEDGE,        # Triangle - breakthrough bonus (cavalry only)
	SQUARE,       # Hollow square - all-around defense (infantry, spearmen)
	LOOSE,        # Spread out - reduced missile casualties (skirmishers, archers)
	SHIELD_WALL,  # Tight, slow, frontal defense (heavy infantry only)
	SCHILTRON,    # Anti-cavalry braced position (pikemen only)
}

const FORMATION_DIR := "res://battle_system/data/formations/"

# Combat effectiveness multiplier DURING transition (vulnerable while reforming)
const TRANSITION_COMBAT_PENALTY := 0.5  # 50% effectiveness while reforming
const TRANSITION_DEFENSE_PENALTY := 0.6 # 40% defense penalty while reforming

# Type -> FormationProfile, filled by one directory scan on first access.
static var _profiles: Dictionary = {}
static var _loaded: bool = false


static func _ensure_loaded() -> void:
	if _loaded:
		return
	_loaded = true
	var dir := DirAccess.open(FORMATION_DIR)
	if not dir:
		push_error("FormationType: cannot open formation directory: " + FORMATION_DIR)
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
		var profile: FormationProfile = load(FORMATION_DIR + f) as FormationProfile
		if profile:
			_profiles[profile.formation_id as Type] = profile


## Registry access: the FormationProfile resource for a formation, or null.
static func get_profile(formation: Type) -> FormationProfile:
	_ensure_loaded()
	return _profiles.get(formation, null)


static func get_formation_name(formation: Type) -> String:
	var p: FormationProfile = get_profile(formation)
	return p.formation_name if p else "Unknown"


static func get_speed_modifier(formation: Type) -> float:
	var p: FormationProfile = get_profile(formation)
	return p.speed_modifier if p else 1.0


static func get_attack_modifier(formation: Type) -> float:
	var p: FormationProfile = get_profile(formation)
	return p.attack_modifier if p else 1.0


static func get_defense_modifier(formation: Type) -> float:
	var p: FormationProfile = get_profile(formation)
	return p.defense_modifier if p else 1.0


static func get_anti_cavalry_modifier(formation: Type) -> float:
	var p: FormationProfile = get_profile(formation)
	return p.anti_cavalry if p else 1.0


static func get_charge_modifier(formation: Type) -> float:
	var p: FormationProfile = get_profile(formation)
	return p.charge_modifier if p else 1.0


static func get_ranged_modifier(formation: Type) -> float:
	var p: FormationProfile = get_profile(formation)
	return p.ranged_modifier if p else 1.0


static func can_unit_use(formation: Type, unit_type: UnitType.Type) -> bool:
	var p: FormationProfile = get_profile(formation)
	if p == null:
		return false
	return int(unit_type) in p.allowed_units


static func get_hotkey(formation: Type) -> int:
	var p: FormationProfile = get_profile(formation)
	return p.hotkey if p else 0


## Ranks deep for a formation. 0 = special shape (wedge/square/schiltron) —
## consumers compute ranks dynamically from soldier count.
static func get_ranks(formation: Type, default: int = 3) -> int:
	var p: FormationProfile = get_profile(formation)
	return p.ranks if p else default


static func get_transition_time(formation: Type, unit_type: UnitType.Type = UnitType.Type.INFANTRY) -> float:
	## Get time to transition to this formation, adjusted by unit type.
	## Cavalry reform faster, infantry is baseline, artillery slowest.
	var p: FormationProfile = get_profile(formation)
	var base_time: float = p.transition_time if p else 2.0
	match unit_type:
		UnitType.Type.CAVALRY:
			return base_time * 0.6  # 40% faster
		UnitType.Type.RANGED:
			return base_time * 0.9  # 10% faster (lighter equipment)
		UnitType.Type.ARTILLERY:
			return base_time * 1.5  # 50% slower (heavy equipment)
		_:
			return base_time


static func get_transition_combat_penalty() -> float:
	return TRANSITION_COMBAT_PENALTY


static func get_transition_defense_penalty() -> float:
	return TRANSITION_DEFENSE_PENALTY


# === COHESION SCALING (Total War-style formation cohesion) ===
# Formation bonuses scale with cohesion:
# - 0.85+ = "Formed" - 100% formation bonuses
# - 0.50-0.85 = "Loose" - Linear interpolation of bonuses
# - <0.50 = "Broken" - 0% formation bonuses

const COHESION_FORMED: float = 0.85
const COHESION_LOOSE: float = 0.50


static func get_cohesion_scale_factor(cohesion: float) -> float:
	"""Get cohesion-based bonus scale factor (0.0-1.0).
	0.85+ = 1.0 (full bonus)
	0.50-0.85 = linear interpolation
	<0.50 = 0.0 (no bonus)"""
	if cohesion >= COHESION_FORMED:
		return 1.0
	elif cohesion < COHESION_LOOSE:
		return 0.0
	else:
		# Linear interpolation between LOOSE (0.0) and FORMED (1.0)
		return (cohesion - COHESION_LOOSE) / (COHESION_FORMED - COHESION_LOOSE)


static func get_attack_modifier_scaled(formation: Type, cohesion: float) -> float:
	"""Get attack modifier scaled by formation cohesion.
	Base modifier interpolates toward 1.0 as cohesion decreases."""
	var base: float = get_attack_modifier(formation)
	var scale: float = get_cohesion_scale_factor(cohesion)
	# Interpolate: at full cohesion = base modifier, at broken = 1.0 (neutral)
	return lerpf(1.0, base, scale)


static func get_defense_modifier_scaled(formation: Type, cohesion: float) -> float:
	"""Get defense modifier scaled by formation cohesion.
	Base modifier interpolates toward 1.0 as cohesion decreases."""
	var base: float = get_defense_modifier(formation)
	var scale: float = get_cohesion_scale_factor(cohesion)
	return lerpf(1.0, base, scale)


static func get_anti_cavalry_modifier_scaled(formation: Type, cohesion: float) -> float:
	"""Get anti-cavalry modifier scaled by formation cohesion."""
	var base: float = get_anti_cavalry_modifier(formation)
	var scale: float = get_cohesion_scale_factor(cohesion)
	return lerpf(1.0, base, scale)


static func get_charge_modifier_scaled(formation: Type, cohesion: float) -> float:
	"""Get charge modifier scaled by formation cohesion."""
	var base: float = get_charge_modifier(formation)
	var scale: float = get_cohesion_scale_factor(cohesion)
	return lerpf(1.0, base, scale)


static func get_ranged_modifier_scaled(formation: Type, cohesion: float) -> float:
	"""Get ranged modifier scaled by formation cohesion."""
	var base: float = get_ranged_modifier(formation)
	var scale: float = get_cohesion_scale_factor(cohesion)
	return lerpf(1.0, base, scale)


static func get_speed_modifier_scaled(formation: Type, cohesion: float) -> float:
	"""Get speed modifier scaled by formation cohesion.
	Note: Speed is less affected by cohesion - units can move even when loose."""
	var base: float = get_speed_modifier(formation)
	# Speed penalty is halved compared to combat penalties
	var scale: float = get_cohesion_scale_factor(cohesion)
	var half_scale: float = 0.5 + scale * 0.5  # Range: 0.5-1.0 instead of 0.0-1.0
	return lerpf(1.0, base, half_scale)
