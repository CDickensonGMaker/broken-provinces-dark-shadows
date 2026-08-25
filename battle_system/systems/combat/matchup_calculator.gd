class_name MatchupCalculator
extends RefCounted

## Rock-paper-scissors unit type matchup system.
## Provides damage multipliers based on attacker vs defender unit types.
## Inspired by Total War unit counter mechanics.

# Spear units get bonus vs cavalry (historical pike/lance effectiveness).
# Hoisted from BattleRules (battle_system/data/battle_rules.tres) once via
# _static_init() below — MatchupCalculator is never instantiated (pure static
# API, read by call sites as MatchupCalculatorScript.SPEAR_VS_CAVALRY_BONUS),
# so this follows the MoraleConstants "const-like static cache" pattern rather
# than an _init() instance fetch.
static var SPEAR_VS_CAVALRY_BONUS: float = 1.25

# Authored matchup data — the ruling copy of the matrices below.
const MATRIX_PATH := "res://battle_system/data/matchup_matrix.tres"

static var _matrix: UnitArchetypeMatrix = null
static var _matrix_checked: bool = false

# Built-in defaults, used only if the .tres is missing (headless probes must
# never null out). Same numbers as matchup_matrix.tres.
# Melee matchup table: attacker type -> defender type -> damage multiplier
# Values > 1.0 = attacker has advantage, < 1.0 = defender has advantage
const MELEE_MATCHUPS: Dictionary = {
	UnitType.Type.INFANTRY: {
		UnitType.Type.INFANTRY: 1.0,
		UnitType.Type.CAVALRY: 0.9,  # Infantry struggles vs cavalry unless spears
		UnitType.Type.RANGED: 1.15,
		UnitType.Type.ARTILLERY: 1.25,
		UnitType.Type.GENERAL: 0.75,  # Heroes are elite fighters
		UnitType.Type.MONSTER: 0.85
	},
	UnitType.Type.CAVALRY: {
		UnitType.Type.INFANTRY: 1.35,  # Cavalry dominates infantry without spears
		UnitType.Type.CAVALRY: 1.0,
		UnitType.Type.RANGED: 1.4,  # Cavalry devastates archers
		UnitType.Type.ARTILLERY: 1.25,
		UnitType.Type.GENERAL: 0.8,  # Heroes resist cavalry charges
		UnitType.Type.MONSTER: 0.7
	},
	UnitType.Type.RANGED: {
		UnitType.Type.INFANTRY: 0.85,
		UnitType.Type.CAVALRY: 0.75,
		UnitType.Type.RANGED: 0.9,
		UnitType.Type.ARTILLERY: 0.8,
		UnitType.Type.GENERAL: 0.6,  # Heroes close distance quickly
		UnitType.Type.MONSTER: 0.6
	},
	UnitType.Type.ARTILLERY: {
		UnitType.Type.INFANTRY: 0.5,
		UnitType.Type.CAVALRY: 0.4,
		UnitType.Type.RANGED: 0.6,
		UnitType.Type.ARTILLERY: 0.7,
		UnitType.Type.GENERAL: 0.5,
		UnitType.Type.MONSTER: 0.3
	},
	UnitType.Type.GENERAL: {
		UnitType.Type.INFANTRY: 1.5,   # Heroes are elite fighters vs common soldiers
		UnitType.Type.CAVALRY: 1.3,    # Heroes can unhorse riders
		UnitType.Type.RANGED: 1.4,     # Heroes close and destroy archers
		UnitType.Type.ARTILLERY: 1.3,
		UnitType.Type.GENERAL: 1.0,
		UnitType.Type.MONSTER: 1.0     # Heroes can fight monsters on equal terms
	},
	UnitType.Type.MONSTER: {
		UnitType.Type.INFANTRY: 1.5,
		UnitType.Type.CAVALRY: 1.7,
		UnitType.Type.RANGED: 1.5,
		UnitType.Type.ARTILLERY: 1.25,
		UnitType.Type.GENERAL: 0.95,  # Heroes can challenge monsters
		UnitType.Type.MONSTER: 1.0
	}
}

# Ranged matchup table: shooter type -> target type -> accuracy multiplier
# Only RANGED and ARTILLERY can shoot, other types default to 1.0
const RANGED_MATCHUPS: Dictionary = {
	UnitType.Type.RANGED: {
		UnitType.Type.INFANTRY: 1.0,
		UnitType.Type.CAVALRY: 1.1,
		UnitType.Type.RANGED: 1.0,
		UnitType.Type.ARTILLERY: 1.15,
		UnitType.Type.GENERAL: 0.85,
		UnitType.Type.MONSTER: 1.2
	},
	UnitType.Type.ARTILLERY: {
		UnitType.Type.INFANTRY: 1.3,
		UnitType.Type.CAVALRY: 1.15,
		UnitType.Type.RANGED: 1.2,
		UnitType.Type.ARTILLERY: 1.0,
		UnitType.Type.GENERAL: 0.8,
		UnitType.Type.MONSTER: 1.4
	}
}


## Runs once when this class is loaded, after the static var initializer
## above — overwrites the default with the BattleRules value (same number
## today; a .tres edit is what makes it diverge going forward).
static func _static_init() -> void:
	SPEAR_VS_CAVALRY_BONUS = BattleRules.rule_or(&"matchup.spear_vs_cavalry_bonus", SPEAR_VS_CAVALRY_BONUS)


## Lazy-load the authored matrix; null if the .tres is missing (fall back to
## the built-in const defaults so headless probes can never null out).
static func _get_matrix() -> UnitArchetypeMatrix:
	if not _matrix_checked:
		_matrix_checked = true
		if ResourceLoader.exists(MATRIX_PATH):
			_matrix = load(MATRIX_PATH) as UnitArchetypeMatrix
	return _matrix


## Get melee damage multiplier based on attacker and defender unit types.
## Returns 1.0 if either type is not found in the matchup table.
static func get_melee_matchup(attacker_type: UnitType.Type, defender_type: UnitType.Type) -> float:
	var matrix: UnitArchetypeMatrix = _get_matrix()
	if matrix:
		return matrix.get_melee(attacker_type, defender_type)
	if not MELEE_MATCHUPS.has(attacker_type):
		return 1.0
	var attacker_matchups: Dictionary = MELEE_MATCHUPS[attacker_type]
	if not attacker_matchups.has(defender_type):
		return 1.0
	return attacker_matchups[defender_type]


## Get ranged accuracy multiplier based on shooter and target unit types.
## Returns 1.0 if the shooter type has no ranged matchups defined.
static func get_ranged_matchup(shooter_type: UnitType.Type, target_type: UnitType.Type) -> float:
	var matrix: UnitArchetypeMatrix = _get_matrix()
	if matrix:
		return matrix.get_ranged(shooter_type, target_type)
	if not RANGED_MATCHUPS.has(shooter_type):
		return 1.0
	var shooter_matchups: Dictionary = RANGED_MATCHUPS[shooter_type]
	if not shooter_matchups.has(target_type):
		return 1.0
	return shooter_matchups[target_type]


## Check if a regiment is an anti-cavalry (spear/pike/halberd class) unit.
## Data-declared on RegimentData — the old name-substring sniff ("halb"/"pike"/
## "spear"/"lance") tied the engine to one roster's naming (2026-08-17).
static func is_spear_unit(data: RegimentData) -> bool:
	return data != null and data.anti_cavalry
