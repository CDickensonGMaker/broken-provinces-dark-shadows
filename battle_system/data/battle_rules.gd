class_name BattleRules
extends Resource

## Flat rule_name -> float balance table (Total War kv_rules/kv_morale/kv_fatigue
## pattern; see production/war_room/analysis/ntw_mod_study.md sections 9-10).
## Backing data lives in battle_rules.tres. Systems fetch each value ONCE at
## load/init and cache it locally — never call rule()/rule_or() per frame.
##
## A missing key is a bug, not a balance choice: it fails LOUD via push_error.
## rule() returns 0.0 on a miss; rule_or() returns the caller's default —
## either way the miss is never silent.

const RULES_PATH: String = "res://battle_system/data/battle_rules.tres"

## rule_name -> float
@export var rules: Dictionary = {}

static var _table: BattleRules = null
static var _checked: bool = false


static func _get_table() -> BattleRules:
	if not _checked:
		_checked = true
		if ResourceLoader.exists(RULES_PATH):
			_table = load(RULES_PATH) as BattleRules
		if _table == null:
			push_error("BattleRules: failed to load rule table at %s" % RULES_PATH)
	return _table


## Fetch a named rule. Missing key: push_error, returns 0.0.
static func rule(name: StringName) -> float:
	var table: BattleRules = _get_table()
	if table == null or not table.rules.has(name):
		push_error("BattleRules: unknown rule '%s' — returning 0.0" % name)
		return 0.0
	return float(table.rules[name])


## Fetch a named rule, falling back to `default` (not 0.0) on a miss. Still
## fails loud — a missing key is always a bug to fix, never a default to rely on.
static func rule_or(name: StringName, default: float) -> float:
	var table: BattleRules = _get_table()
	if table == null or not table.rules.has(name):
		push_error("BattleRules: unknown rule '%s' — using default %s" % [name, default])
		return default
	return float(table.rules[name])
