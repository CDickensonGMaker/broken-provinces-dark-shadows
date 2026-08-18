class_name UnitArchetypeMatrix
extends Resource

## Archetype-vs-archetype matchup matrix. Mirrors the old 6x6 const dicts in
## MatchupCalculator; authored as battle_system/data/matchup_matrix.tres.
## Keys are UnitType.Type ints: attacker -> { defender -> multiplier }.
## New eras re-balance by editing the .tres — no engine edit required.
## MatchupCalculator keeps its static API and reads through this resource.

## Melee damage multipliers: attacker type -> { defender type -> multiplier }.
@export var melee_matchups: Dictionary = {}

## Ranged accuracy multipliers: shooter type -> { target type -> multiplier }.
## Types with no row cannot shoot and resolve to 1.0.
@export var ranged_matchups: Dictionary = {}


func get_melee(attacker_type: int, defender_type: int) -> float:
	if not melee_matchups.has(attacker_type):
		return 1.0
	var row: Dictionary = melee_matchups[attacker_type]
	if not row.has(defender_type):
		return 1.0
	return row[defender_type]


func get_ranged(shooter_type: int, target_type: int) -> float:
	if not ranged_matchups.has(shooter_type):
		return 1.0
	var row: Dictionary = ranged_matchups[shooter_type]
	if not row.has(target_type):
		return 1.0
	return row[target_type]
