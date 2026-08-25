class_name MeleeResolver
extends RefCounted

## Handles melee damage calculations - Warhammer Tabletop Style.
## 1. To Hit: Weapon Skill vs Weapon Skill
## 2. To Wound: Strength vs Defense (Toughness)
## 3. Armor Save: Roll to block wound
## Includes terrain modifiers for height, cover, and terrain type.

# Preload helper systems
const FlankingCalculatorScript = preload("res://battle_system/systems/combat/flanking_calculator.gd")
const ChargeSystemScript = preload("res://battle_system/systems/combat/charge_system.gd")
const TerrainCombatModifiersScript = preload("res://battle_system/terrain/terrain_combat_modifiers.gd")
const MatchupCalculatorScript = preload("res://battle_system/systems/combat/matchup_calculator.gd")

# To Hit table (attacker WS vs defender WS)
# Difference -> hit chance
# Values below are hoisted from BattleRules (battle_system/data/
# battle_rules.tres) once in _init() — fetched once per resolver instance,
# never per-attack.
var TO_HIT_EQUAL: float = 0.50       # WS equal: 4+ (50%)
var TO_HIT_HIGHER: float = 0.66      # WS 1-3 higher: 3+ (66%)
var TO_HIT_MUCH_HIGHER: float = 0.83 # WS 4+ higher: 2+ (83%)
var TO_HIT_LOWER: float = 0.33       # WS 1-3 lower: 5+ (33%)
var TO_HIT_MUCH_LOWER: float = 0.17  # WS 4+ lower: 6+ (17%)

# To Wound table (Strength vs Defense/Toughness)
var TO_WOUND_EQUAL: float = 0.50       # S = D: 4+ (50%)
var TO_WOUND_HIGHER: float = 0.66      # S > D by 1-2: 3+ (66%)
var TO_WOUND_MUCH_HIGHER: float = 0.83 # S > D by 3+: 2+ (83%)
var TO_WOUND_LOWER: float = 0.33       # S < D by 1-2: 5+ (33%)
var TO_WOUND_MUCH_LOWER: float = 0.17  # S < D by 3+: 6+ (17%)

# Armor Save table
var ARMOR_SAVE_PER_POINT: float = 0.033  # ~3.3% per armor point
var ARMOR_SAVE_BASE: float = 0.0         # Armor 0 = no save
var MAX_ARMOR_SAVE: float = 0.66         # Max 66% save (3+)

# Height modifiers
var MELEE_HEIGHT_BONUS: float = 0.15
var MELEE_HEIGHT_PENALTY: float = 0.15
var HEIGHT_ADVANTAGE_THRESHOLD: float = 1.5
var SLOPE_WS_BONUS: int = 2  # +2 effective WS when defending uphill

# === FRONT RANK COMBAT LIMITING (Historical melee realism) ===
# Only soldiers who can physically reach the enemy can fight.
# This dramatically slows combat and creates tactical depth.
# DEFAULT_FILES_PER_RANK is declared but unread anywhere in the codebase
# (get_front_rank_size() derives ranks from FormationType instead) — left as
# a plain const, out of the BattleRules hoist since it drives no behavior.
const DEFAULT_FILES_PER_RANK: int = 8  # Default front rank width
var SUPPORT_RANK_MULTIPLIER: float = 0.5  # Second rank fights at 50% effectiveness

# === GENERAL COMBAT MULTIPLIER ===
# Generals are single units that fight with the strength of many soldiers.
# Balanced to be powerful but not invincible (roughly one strong front rank).
var GENERAL_EFFECTIVE_SOLDIERS: int = 10  # General fights like 10 elite soldiers

# References to helper systems
var flanking  # FlankingCalculator
var charge    # ChargeSystem


func _init() -> void:
	flanking = FlankingCalculatorScript.new()
	charge = ChargeSystemScript.new()
	_load_battle_rules()


## Hoist Warhammer-table combat feel numbers from BattleRules once per
## resolver instance — never re-fetched inside calculate_to_hit/to_wound.
func _load_battle_rules() -> void:
	TO_HIT_EQUAL = BattleRules.rule_or(&"melee_resolver.to_hit_equal", TO_HIT_EQUAL)
	TO_HIT_HIGHER = BattleRules.rule_or(&"melee_resolver.to_hit_higher", TO_HIT_HIGHER)
	TO_HIT_MUCH_HIGHER = BattleRules.rule_or(&"melee_resolver.to_hit_much_higher", TO_HIT_MUCH_HIGHER)
	TO_HIT_LOWER = BattleRules.rule_or(&"melee_resolver.to_hit_lower", TO_HIT_LOWER)
	TO_HIT_MUCH_LOWER = BattleRules.rule_or(&"melee_resolver.to_hit_much_lower", TO_HIT_MUCH_LOWER)

	TO_WOUND_EQUAL = BattleRules.rule_or(&"melee_resolver.to_wound_equal", TO_WOUND_EQUAL)
	TO_WOUND_HIGHER = BattleRules.rule_or(&"melee_resolver.to_wound_higher", TO_WOUND_HIGHER)
	TO_WOUND_MUCH_HIGHER = BattleRules.rule_or(&"melee_resolver.to_wound_much_higher", TO_WOUND_MUCH_HIGHER)
	TO_WOUND_LOWER = BattleRules.rule_or(&"melee_resolver.to_wound_lower", TO_WOUND_LOWER)
	TO_WOUND_MUCH_LOWER = BattleRules.rule_or(&"melee_resolver.to_wound_much_lower", TO_WOUND_MUCH_LOWER)

	ARMOR_SAVE_PER_POINT = BattleRules.rule_or(&"melee_resolver.armor_save_per_point", ARMOR_SAVE_PER_POINT)
	ARMOR_SAVE_BASE = BattleRules.rule_or(&"melee_resolver.armor_save_base", ARMOR_SAVE_BASE)
	MAX_ARMOR_SAVE = BattleRules.rule_or(&"melee_resolver.max_armor_save", MAX_ARMOR_SAVE)

	MELEE_HEIGHT_BONUS = BattleRules.rule_or(&"melee_resolver.melee_height_bonus", MELEE_HEIGHT_BONUS)
	MELEE_HEIGHT_PENALTY = BattleRules.rule_or(&"melee_resolver.melee_height_penalty", MELEE_HEIGHT_PENALTY)
	HEIGHT_ADVANTAGE_THRESHOLD = BattleRules.rule_or(&"melee_resolver.height_advantage_threshold", HEIGHT_ADVANTAGE_THRESHOLD)
	SLOPE_WS_BONUS = int(BattleRules.rule_or(&"melee_resolver.slope_ws_bonus", float(SLOPE_WS_BONUS)))

	SUPPORT_RANK_MULTIPLIER = BattleRules.rule_or(&"melee_resolver.support_rank_multiplier", SUPPORT_RANK_MULTIPLIER)
	GENERAL_EFFECTIVE_SOLDIERS = int(BattleRules.rule_or(&"melee_resolver.general_effective_soldiers", float(GENERAL_EFFECTIVE_SOLDIERS)))


## Get the number of soldiers that can fight in the front rank.
## BUG #2 FIX: Use current_formation (always exists on Regiment) instead of checking
## formation.rows which may be null or missing.
func get_front_rank_size(regiment: Node) -> int:
	var total_soldiers: int = 20
	if "current_soldiers" in regiment:
		total_soldiers = regiment.current_soldiers

	# Get ranks from the formation's FormationProfile
	var ranks: int = 3  # Default LINE formation
	if "current_formation" in regiment:
		var formation_type = regiment.current_formation
		ranks = FormationType.get_ranks(formation_type)
		# Special formations (0) use dynamic calculation
		if ranks == 0:
			# Wedge/Square/Schiltron: estimate based on soldier count
			ranks = maxi(2, ceili(sqrt(float(total_soldiers)) / 2.0))

	# Files = soldiers / ranks (how many in front rank)
	return ceili(float(total_soldiers) / float(maxi(ranks, 1)))


## Calculate effective number of attacks based on front rank limiting.
## Only front rank attacks at full strength, support rank at 50%.
## Generals are special: they fight as if they were GENERAL_EFFECTIVE_SOLDIERS.
func calculate_effective_attacks(regiment: Node) -> int:
	# Check if this is a General unit - they fight with the strength of many
	if "data" in regiment and regiment.data and regiment.data.unit_type == UnitType.Type.GENERAL:
		return GENERAL_EFFECTIVE_SOLDIERS

	var total_soldiers: int = 20
	if "current_soldiers" in regiment:
		total_soldiers = regiment.current_soldiers

	var front_rank_size: int = get_front_rank_size(regiment)

	# Front rank: min(files, soldiers) at full effectiveness
	var front_attacks: int = mini(front_rank_size, total_soldiers)

	# Support rank: min(files, remaining) at half effectiveness
	var remaining: int = maxi(total_soldiers - front_attacks, 0)
	var support_soldiers: int = mini(front_rank_size, remaining)
	var support_attacks: int = int(float(support_soldiers) * SUPPORT_RANK_MULTIPLIER)

	return front_attacks + support_attacks


## Calculate To Hit chance based on Weapon Skill comparison.
func calculate_to_hit(attacker_ws: int, defender_ws: int) -> float:
	var diff: int = attacker_ws - defender_ws

	if diff >= 4:
		return TO_HIT_MUCH_HIGHER
	elif diff >= 1:
		return TO_HIT_HIGHER
	elif diff >= -3:
		if diff == 0:
			return TO_HIT_EQUAL
		else:
			return TO_HIT_LOWER
	else:
		return TO_HIT_MUCH_LOWER


## Calculate To Wound chance based on Strength vs Defense.
func calculate_to_wound(strength: int, defense: int) -> float:
	var diff: int = strength - defense

	if diff >= 3:
		return TO_WOUND_MUCH_HIGHER
	elif diff >= 1:
		return TO_WOUND_HIGHER
	elif diff >= -2:
		if diff == 0:
			return TO_WOUND_EQUAL
		else:
			return TO_WOUND_LOWER
	else:
		return TO_WOUND_MUCH_LOWER


## Calculate Armor Save chance.
func calculate_armor_save(armor: int, formation_bonus: float = 0.0) -> float:
	# Armor 0 = 0%, Armor 10 = 33%, Armor 15 = 50%, Armor 20 = 66%
	var save: float = ARMOR_SAVE_BASE + (float(armor) * ARMOR_SAVE_PER_POINT) + formation_bonus
	return clampf(save, 0.0, MAX_ARMOR_SAVE)


## Get formation armor bonus.
func get_formation_armor_bonus(defender: Node) -> float:
	if not defender.has_method("get") or not "current_formation" in defender:
		return 0.0

	match defender.current_formation:
		FormationType.Type.SHIELD_WALL:
			return 0.15  # +15% save
		FormationType.Type.SQUARE:
			return 0.10  # +10% save
		FormationType.Type.SCHILTRON:
			return 0.12  # +12% save
		_:
			return 0.0


## Calculate height modifier for melee combat.
func get_height_modifier(attacker: Node, defender: Node) -> float:
	var height_diff: float = attacker.global_position.y - defender.global_position.y

	if height_diff > HEIGHT_ADVANTAGE_THRESHOLD:
		return 1.0 + MELEE_HEIGHT_BONUS
	elif height_diff < -HEIGHT_ADVANTAGE_THRESHOLD:
		return 1.0 - MELEE_HEIGHT_PENALTY
	return 1.0


## Calculate slope WS bonus for defender on high ground.
func get_slope_ws_bonus(defender: Node, attacker: Node) -> int:
	var height_diff: float = defender.global_position.y - attacker.global_position.y
	if height_diff > HEIGHT_ADVANTAGE_THRESHOLD:
		return SLOPE_WS_BONUS
	return 0


## Resolve a single melee attack - Warhammer style.
## Returns Dictionary with hit/wound/blocked/casualties info.
func resolve_melee_attack(attacker: Node, defender: Node, charge_time: float = 0.0, charge_negated: bool = false) -> Dictionary:
	var result: Dictionary = {
		"hit": false,
		"wounded": false,
		"blocked": false,
		"casualties": 0,
		"flank_mod": 1.0,
		"flank_morale_mod": 1.0,
		"height_mod": 1.0,
		"is_flank": false,
		"is_rear": false,
		"debug_info": {}
	}

	# Get attacker's weapon skill with modifiers
	var att_ws: int = attacker.data.weapon_skill if attacker.data else 10
	var att_ws_mod: float = attacker.get_attack_modifier() if attacker.has_method("get_attack_modifier") else 1.0
	att_ws = int(float(att_ws) * att_ws_mod)

	# Apply charge bonus to WS if applicable
	if not charge_negated and attacker.data.charge_bonus > 0:
		var charge_bonus: int = charge.get_charge_damage_bonus(attacker, charge_time)
		att_ws += charge_bonus / 2  # Half charge bonus goes to WS

	# Get defender's weapon skill with modifiers and slope bonus
	var def_ws: int = defender.data.weapon_skill if defender.data else 10
	var def_ws_mod: float = defender.get_defense_modifier() if defender.has_method("get_defense_modifier") else 1.0
	def_ws = int(float(def_ws) * def_ws_mod) + get_slope_ws_bonus(defender, attacker)

	# Step 1: To Hit roll
	var to_hit_chance: float = calculate_to_hit(att_ws, def_ws)
	if randf() > to_hit_chance:
		result.debug_info = {"step": "miss", "to_hit": to_hit_chance, "att_ws": att_ws, "def_ws": def_ws}
		return result

	result.hit = true

	# Get strength with charge bonus
	var att_strength: int = attacker.data.strength if attacker.data else 3
	if not charge_negated and attacker.data.charge_bonus > 0:
		var charge_bonus: int = charge.get_charge_damage_bonus(attacker, charge_time)
		att_strength += charge_bonus / 2  # Half charge bonus goes to strength

	# Get defender's defense (toughness equivalent)
	var def_defense: int = defender.data.defense if defender.data else 10

	# Step 2: To Wound roll
	var to_wound_chance: float = calculate_to_wound(att_strength, def_defense)
	if randf() > to_wound_chance:
		result.debug_info = {"step": "no_wound", "to_hit": to_hit_chance, "to_wound": to_wound_chance}
		return result

	result.wounded = true

	# Get armor with formation bonus
	var def_armor: int = defender.data.armor if defender.data else 0
	var formation_bonus: float = get_formation_armor_bonus(defender)

	# Step 3: Armor Save roll
	var armor_save: float = calculate_armor_save(def_armor, formation_bonus)
	if randf() < armor_save:
		result.blocked = true
		result.debug_info = {"step": "blocked", "to_hit": to_hit_chance, "to_wound": to_wound_chance, "armor_save": armor_save}
		return result

	# Wound got through! Calculate casualties
	result.height_mod = get_height_modifier(attacker, defender)
	result.flank_mod = flanking.get_damage_modifier(attacker, defender)
	result.flank_morale_mod = flanking.get_morale_modifier(attacker, defender)
	result.is_flank = flanking.is_flank_attack(attacker, defender)
	result.is_rear = flanking.is_rear_attack(attacker, defender)

	# Base casualties = 1 per wound, modified by flanking/height
	var base_casualties: int = 1
	result.casualties = maxi(1, int(float(base_casualties) * result.height_mod * result.flank_mod))

	result.debug_info = {
		"step": "wound",
		"to_hit": to_hit_chance,
		"to_wound": to_wound_chance,
		"armor_save": armor_save,
		"casualties": result.casualties
	}

	return result


## Resolve bidirectional melee combat (attacker AND defender counter-attack).
## Warhammer style with multiple attack rolls based on unit size.
## Includes terrain modifiers for defense, cover, and charge blocking.
func resolve_bidirectional_melee(
	attacker: Node,
	defender: Node,
	charge_time: float = 0.0,
	charge_negated: bool = false,
	ai_multiplier: float = 1.0,
	counter_ai_multiplier: float = 1.0,
	weather_charge_modifier: float = 1.0,
	formation_charge_modifier: float = 1.0
) -> Dictionary:
	var result: Dictionary = {
		"attacker": _empty_combat_result(),
		"defender_counter": _empty_combat_result(),
		"charge_blocked_by_terrain": false,
		"debug_info": {}
	}

	# Get terrain modifiers for defender's position
	var tree: SceneTree = attacker.get_tree() if attacker.has_method("get_tree") else null
	var terrain_defense_mod: float = 1.0
	var terrain_can_charge: bool = true

	if tree:
		terrain_defense_mod = TerrainCombatModifiersScript.get_total_defense_modifier(tree, attacker, defender, false)
		terrain_can_charge = TerrainCombatModifiersScript.can_charge_at(tree, defender.global_position)

	# Check if charge is blocked by terrain (forest, mud, water, rocky)
	if not terrain_can_charge and charge_time < 1.0:
		# Charge bonus negated by terrain
		charge_negated = true
		result.charge_blocked_by_terrain = true

	# Number of attacks LIMITED BY FRONT RANK (historical melee realism)
	# Only soldiers who can physically reach the enemy can fight.
	# Front rank attacks at full strength, support rank at 50%.
	var att_attacks: int = calculate_effective_attacks(attacker)
	var def_attacks: int = calculate_effective_attacks(defender)

	# Frenzy grants +50% attacks (simulates +1 attack per model in Warhammer)
	var attacker_is_frenzied: bool = attacker.data and attacker.data.is_frenzied
	var defender_is_frenzied: bool = defender.data and defender.data.is_frenzied
	if attacker_is_frenzied:
		att_attacks = int(float(att_attacks) * 1.5)
	if defender_is_frenzied:
		def_attacks = int(float(def_attacks) * 1.5)

	# === ATTACKER'S ATTACKS ===
	var att_total_casualties: int = 0
	var att_any_hit: bool = false

	# Get attacker stats.
	#
	# Every modifier is gathered as a FLOAT and applied once at the end.
	# This used to truncate to int after each step —
	#     att_ws = int(att_ws * unit_mod); att_ws = int(att_ws * terrain);
	#     att_ws = int(att_ws * matchup)
	# — and int() always rounds DOWN, so each step silently shaved a fraction
	# off. With three modifiers slightly below 1.0 a weapon skill of 10 landed
	# on 7 where the true product is 7.29, and the losses compound against
	# exactly the units already at a disadvantage. Weapon skill feeds a
	# THRESHOLD table, so a single point lost can drop a unit a whole band
	# (e.g. 0.50 to 0.33 to-hit).
	var att_ws_base: float = float(attacker.data.weapon_skill) if attacker.data else 10.0
	var att_ws_scale: float = attacker.get_attack_modifier() if attacker.has_method("get_attack_modifier") else 1.0

	# Apply terrain attack modifier (uphill penalty)
	if tree:
		att_ws_scale *= TerrainCombatModifiersScript.get_total_attack_modifier(tree, attacker, defender, false)

	# Apply unit type matchup bonus (rock-paper-scissors system)
	var matchup_bonus: float = MatchupCalculatorScript.get_melee_matchup(attacker.data.unit_type, defender.data.unit_type)
	if MatchupCalculatorScript.is_spear_unit(attacker.data) and defender.data.unit_type == UnitType.Type.CAVALRY:
		matchup_bonus *= MatchupCalculatorScript.SPEAR_VS_CAVALRY_BONUS
	# Apply hero trait weakness penalty (heroes have personal weaknesses)
	if attacker.data.unit_type == UnitType.Type.GENERAL:
		matchup_bonus *= attacker.data.get_weakness_penalty_vs(defender.data.unit_type)
	att_ws_scale *= matchup_bonus

	var att_ws: int = int(round(att_ws_base * att_ws_scale))

	var att_strength: int = attacker.data.strength if attacker.data else 3
	# BUG #3 FIX: Save base strength before charge bonus for damage-per-wound calculation.
	# Charge bonus should affect To Wound rolls, not damage scaling.
	var att_base_strength: int = att_strength

	# Apply charge bonus
	var effective_charge_bonus: int = 0
	if not charge_negated and attacker.data.charge_bonus > 0:
		var charge_decay: float = charge.get_charge_bonus_decay(charge_time)
		if charge_decay > 0.0:
			effective_charge_bonus = int(
				float(attacker.data.charge_bonus) *
				weather_charge_modifier *
				formation_charge_modifier *
				charge_decay
			)
			att_ws += effective_charge_bonus / 2
			att_strength += effective_charge_bonus / 2

	# Get defender stats with terrain defense bonus (single truncation, as above)
	var def_ws_base: float = float(defender.data.weapon_skill) if defender.data else 10.0
	var def_ws_mod: float = defender.get_defense_modifier() if defender.has_method("get_defense_modifier") else 1.0
	var def_ws: int = int(round(def_ws_base * def_ws_mod * terrain_defense_mod)) \
		+ get_slope_ws_bonus(defender, attacker)
	var def_defense_base: float = float(defender.data.defense) if defender.data else 10.0
	# Terrain adds effective defense (forest, cover, etc.)
	var def_defense: int = int(round(def_defense_base * terrain_defense_mod))
	var def_armor: int = defender.data.armor if defender.data else 0
	var def_formation_bonus: float = get_formation_armor_bonus(defender)

	# Roll each attack
	var to_hit_chance: float = calculate_to_hit(att_ws, def_ws)
	var to_wound_chance: float = calculate_to_wound(att_strength, def_defense)
	var armor_save: float = calculate_armor_save(def_armor, def_formation_bonus)

	# ONE WOUND = ONE MAN for regular units (his combat doctrine, 2026-08-18):
	# each failed save is one soldier dying to his dice roll; the unit dies
	# when the last man does. En-masse killing is reserved for SPECIAL units
	# via RegimentData.kills_per_wound (trolls, giants, dragons — artillery and
	# wizards get theirs through blasts/spells). The old strength/3 multiplier
	# gave EVERYONE chunk kills.
	var att_damage_per_wound: int = maxi(1, attacker.data.kills_per_wound if attacker.data else 1)

	# Check for Hatred (Warhammer-style re-roll failed hits)
	var attacker_has_hatred: bool = _check_hatred(attacker, defender)

	for i in att_attacks:
		# To Hit (with Hatred re-roll)
		var hit: bool = randf() <= to_hit_chance
		if not hit and attacker_has_hatred:
			hit = randf() <= to_hit_chance  # Re-roll failed hit
		if not hit:
			continue
		att_any_hit = true

		# To Wound
		if randf() > to_wound_chance:
			continue

		# Armor Save
		if randf() < armor_save:
			continue

		# Wound got through - deal strength-based damage
		att_total_casualties += att_damage_per_wound

	if att_any_hit:
		result.attacker.hit = true
		result.attacker.height_mod = get_height_modifier(attacker, defender)
		result.attacker.flank_mod = flanking.get_damage_modifier(attacker, defender)
		result.attacker.flank_morale_mod = flanking.get_morale_modifier(attacker, defender)
		result.attacker.is_flank = flanking.is_flank_attack(attacker, defender)
		result.attacker.is_rear = flanking.is_rear_attack(attacker, defender)

		# Apply modifiers to total casualties
		result.attacker.casualties = maxi(0, int(
			float(att_total_casualties) *
			result.attacker.height_mod *
			result.attacker.flank_mod *
			ai_multiplier
		))

	result.debug_info["attacker"] = {
		"attacks": att_attacks,
		"to_hit": to_hit_chance,
		"to_wound": to_wound_chance,
		"armor_save": armor_save,
		"wounds": att_total_casualties
	}

	# === DEFENDER'S COUNTER-ATTACKS ===
	var def_total_casualties: int = 0
	var def_any_hit: bool = false

	# FLANKING FIX: compute disorder multipliers FIRST. Must happen before
	# counter_matchup is baked into def_att_ws below, otherwise the matchup
	# disorder is applied too late to affect anything.
	var defender_is_flanked: bool = result.attacker.get("is_flank", false)
	var defender_is_rear: bool = result.attacker.get("is_rear", false)
	var disorder_attack_mult: float = 1.0
	var disorder_matchup_mult: float = 1.0
	if defender_is_rear:
		disorder_attack_mult = 0.4    # 60% counter-attack reduction from rear
		disorder_matchup_mult = 0.3   # spear-vs-cav advantage almost gone
	elif defender_is_flanked:
		disorder_attack_mult = 0.65   # 35% counter-attack reduction from flank
		disorder_matchup_mult = 0.6   # spear-vs-cav advantage halved

	# Get defender attack stats (they attack back) — single truncation, as above
	var def_att_base: float = float(defender.data.weapon_skill) if defender.data else 10.0
	var def_att_scale: float = defender.get_attack_modifier() if defender.has_method("get_attack_modifier") else 1.0

	# Apply unit type matchup bonus for counter-attack (defender attacking attacker)
	var counter_matchup: float = MatchupCalculatorScript.get_melee_matchup(defender.data.unit_type, attacker.data.unit_type)
	if MatchupCalculatorScript.is_spear_unit(defender.data) and attacker.data.unit_type == UnitType.Type.CAVALRY:
		counter_matchup *= MatchupCalculatorScript.SPEAR_VS_CAVALRY_BONUS
	# Apply hero trait weakness penalty for counter-attack
	if defender.data.unit_type == UnitType.Type.GENERAL:
		counter_matchup *= defender.data.get_weakness_penalty_vs(attacker.data.unit_type)
	# FLANKING FIX: apply disorder to matchup before it's baked into def_att_ws
	counter_matchup *= disorder_matchup_mult
	def_att_scale *= counter_matchup
	var def_att_ws: int = int(round(def_att_base * def_att_scale))

	var def_strength: int = defender.data.strength if defender.data else 3

	# Get attacker's defensive stats (as counter-attack target)
	var att_def_base: float = float(attacker.data.weapon_skill) if attacker.data else 10.0
	var att_def_mod: float = attacker.get_defense_modifier() if attacker.has_method("get_defense_modifier") else 1.0
	var att_def_ws: int = int(round(att_def_base * att_def_mod)) \
		+ get_slope_ws_bonus(attacker, defender)
	var att_defense: int = attacker.data.defense if attacker.data else 10
	var att_armor: int = attacker.data.armor if attacker.data else 0
	var att_formation_bonus: float = get_formation_armor_bonus(attacker)

	# Roll each counter-attack
	var counter_hit_chance: float = calculate_to_hit(def_att_ws, att_def_ws)
	var counter_wound_chance: float = calculate_to_wound(def_strength, att_defense)
	var counter_armor_save: float = calculate_armor_save(att_armor, att_formation_bonus)

	# ONE WOUND = ONE MAN unless the defender is a special unit (see attacker side)
	var def_damage_per_wound: int = maxi(1, defender.data.kills_per_wound if defender.data else 1)

	# Check for Hatred (Warhammer-style re-roll failed hits)
	var defender_has_hatred: bool = _check_hatred(defender, attacker)

	for i in def_attacks:
		# To Hit (with Hatred re-roll)
		var hit: bool = randf() <= counter_hit_chance
		if not hit and defender_has_hatred:
			hit = randf() <= counter_hit_chance  # Re-roll failed hit
		if not hit:
			continue
		def_any_hit = true

		# To Wound
		if randf() > counter_wound_chance:
			continue

		# Armor Save
		if randf() < counter_armor_save:
			continue

		# Wound got through - deal strength-based damage
		def_total_casualties += def_damage_per_wound

	if def_any_hit:
		result.defender_counter.hit = true
		result.defender_counter.height_mod = get_height_modifier(defender, attacker)
		result.defender_counter.flank_mod = flanking.get_damage_modifier(defender, attacker)
		result.defender_counter.flank_morale_mod = flanking.get_morale_modifier(defender, attacker)
		result.defender_counter.is_flank = flanking.is_flank_attack(defender, attacker)
		result.defender_counter.is_rear = flanking.is_rear_attack(defender, attacker)

		# Apply modifiers to total casualties
		# FLANKING FIX: disorder_attack_mult reduces counter-attack when defender is flanked
		result.defender_counter.casualties = maxi(0, int(
			float(def_total_casualties) *
			result.defender_counter.height_mod *
			result.defender_counter.flank_mod *
			disorder_attack_mult *
			counter_ai_multiplier
		))

	result.debug_info["defender_counter"] = {
		"attacks": def_attacks,
		"to_hit": counter_hit_chance,
		"to_wound": counter_wound_chance,
		"armor_save": counter_armor_save,
		"wounds": def_total_casualties
	}

	return result


## Create an empty combat result structure.
func _empty_combat_result() -> Dictionary:
	return {
		"hit": false,
		"wounded": false,
		"blocked": false,
		"casualties": 0,
		"flank_mod": 1.0,
		"flank_morale_mod": 1.0,
		"height_mod": 1.0,
		"is_flank": false,
		"is_rear": false
	}


## Check if attacker has Hatred against defender (Warhammer-style re-roll).
## Hatred is faction-based: e.g., Dwarfs hate "greenskin", Elves hate "chaos".
func _check_hatred(attacker: Regiment, defender: Regiment) -> bool:
	if not attacker.data or not defender.data:
		return false

	var hated_faction: String = attacker.data.hates_faction
	if hated_faction.is_empty():
		return false

	# Case-insensitive faction match
	return defender.data.faction.to_lower() == hated_faction.to_lower()
