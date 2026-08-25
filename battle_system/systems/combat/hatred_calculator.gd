class_name HatredCalculator
extends RefCounted

## Calculates hatred attack bonuses based on general traits and target race/faction.
## Extracted from CombatManager for single responsibility.
##
## 2026-08-17 de-Warhammer pass: race comes from RegimentData.race (with a
## faction fallback), NOT from sniffing regiment-name substrings. The old
## 39-keyword table ("gob"->orc, "reik"->human, "dw"->dwarf...) ran in the
## combat hot path and hard-wired the Warhammer roster into the engine.
## Name matching now happens exactly once, offline, in tools/migrate_taxonomy.gd.

## Faction ids -> race ids, used only when RegimentData.race is empty
## (unmigrated content). Data-keyed, not name-sniffed.
## 4-race taxonomy (2026-08-17): human / undead / horde / lizardman.
## The legacy pre-restructure ids are kept as fallbacks for stray old content;
## retire them once every .tres declares race.
const FACTION_TO_RACE: Dictionary = {
	# current taxonomy
	"human": "human",
	"undead": "undead",
	"horde": "orc",
	"lizardman": "lizardman",
	"tegnar": "tegnar",
	# legacy ids (pre-2026-08-17 content)
	"empire": "human",
	"greenskin": "orc",
}


## Get hatred attack bonus for attacker against target based on general traits.
## Returns 0.0 if no hatred applies, or the bonus multiplier (e.g. 0.25 for +25%).
func get_hatred_bonus(is_player: bool, target: Node) -> float:
	if not BattleModifiers or not BattleModifiers.is_active():
		return 0.0

	var race_type: String = detect_race_type(target)
	if race_type.is_empty():
		return 0.0

	return BattleModifiers.get_hatred_attack_bonus(is_player, race_type)


## Extra morale pressure a hated foe suffers when this army lands a blow on it.
## hatred_morale_bonus was a dead export — human_hatred advertised it and
## nothing ever read the value — so a grudge cost the enemy blood but never
## nerve, which is backwards for a Warhammer-style hatred rule.
func get_hatred_morale_bonus(is_player: bool, target: Node) -> float:
	if not BattleModifiers or not BattleModifiers.is_active():
		return 0.0

	var race_type: String = detect_race_type(target)
	if race_type.is_empty():
		return 0.0

	return BattleModifiers.get_hatred_morale_bonus(is_player, race_type)


## The race/faction taxonomy id of a regiment, from its DATA.
## Returns "" when the regiment declares no race and its faction is unknown.
func detect_race_type(regiment: Node) -> String:
	if not is_instance_valid(regiment) or not regiment.data:
		return ""
	var declared: String = regiment.data.race if "race" in regiment.data else ""
	if not declared.is_empty():
		return declared
	return FACTION_TO_RACE.get(regiment.data.faction, "")


## Check if attacker has hatred bonus against target.
func has_hatred_against(is_player: bool, target: Node) -> bool:
	return get_hatred_bonus(is_player, target) > 0.0


## Get a human-readable hatred description for tooltips.
## Returns empty string if no hatred applies.
func get_hatred_tooltip(is_player: bool, target: Node) -> String:
	var bonus: float = get_hatred_bonus(is_player, target)
	if bonus <= 0.0:
		return ""

	var race_type: String = detect_race_type(target)
	if race_type.is_empty():
		return ""

	var attacker_race: String = "your forces" if is_player else "enemy forces"
	return "+%.0f%% damage (hatred: %s hate %s)" % [bonus * 100.0, attacker_race, race_type]
