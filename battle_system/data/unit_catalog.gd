extends Node
## UnitCatalog autoload - do not add class_name as it conflicts with autoload

## Central registry of all available unit types and their data.
## Access via: UnitCatalog.get_regiment_data("grtsword")
##
## The registry is built by scanning REGIMENTS_DIR at startup: every
## *_regiment.tres becomes a unit whose id is the filename minus "_regiment".
## Subdirectories (e.g. _unused/, parked non-roster races) are skipped.
## Faction groupings come from each resource's `faction` field - the five
## playable races are human / undead / horde / lizardman / tegnar, plus neutral.

const REGIMENTS_DIR: String = "res://battle_system/data/regiments/"

## Legacy/short ids still used by callers and old content -> canonical id.
## Content-side compatibility only; new code should use the canonical ids.
const ALIASES: Dictionary = {
	# short ids
	"halb": "halberdiers",
	"gob1": "gloamgob",
	# pre-rename ids (2026-08-17 original-IP restructure)
	"nlnhlb": "halberdiers",
	"reik": "knights",
	"ceridan": "veyran",
	"gourard": "bram",
	"empire_general": "human_general",
	"leit9th": "vale9th",
	"vanheims": "skelwar",
	"graveguard": "barrowward",
	"arraboyz": "tuskbow",
	"biguns": "bruisers",
	"blackorc": "ironback",
	"boarboyz": "tusker",
	"ntgoblin": "gloamgob",
	"orc_general": "horde_general",
	"orcboyz": "orc_reavers",
	"rocklob": "stonehurler",
	"azgu": "ashgar",
}

## Faction-string aliases (2026-08-24 decree: canon spelling is "Tegnar";
## "tegner" is how Caleb types it, so it must resolve everywhere factions do).
const FACTION_ALIASES: Dictionary = {
	"tegner": "tegnar",
}

# Generals registry for quick access (faction id -> unit id)
const GENERALS: Dictionary = {
	"human": "human_general",
	"undead": "undead_general",
	"horde": "horde_general",
	"lizardman": "lizard_general",
	"tegnar": "tegnar_general",
}

# unit_id -> resource path (built by _scan_regiments)
var _units: Dictionary = {}
# faction id -> Array[unit_id]
var _factions: Dictionary = {}
# Loaded regiment data resources
var _regiment_cache: Dictionary = {}


func _init() -> void:
	# _init, not _ready: the old const registry was usable the moment the
	# autoload existed, so consumers may query before the scene tree is ready.
	_scan_regiments()


func _scan_regiments() -> void:
	_units.clear()
	_factions.clear()
	var dir := DirAccess.open(REGIMENTS_DIR)
	if not dir:
		push_error("UnitCatalog: cannot open regiments directory: " + REGIMENTS_DIR)
		return
	dir.list_dir_begin()
	var file_name := dir.get_next()
	while file_name != "":
		if not dir.current_is_dir():
			# Exported builds surface .tres as .tres.remap in some configs
			var base := file_name.trim_suffix(".remap")
			if base.ends_with("_regiment.tres"):
				var unit_id := base.trim_suffix(".tres").trim_suffix("_regiment")
				_units[unit_id] = REGIMENTS_DIR + base
		file_name = dir.get_next()
	dir.list_dir_end()


## Faction groupings come from each resource's `faction` field. Built lazily
## so startup does not force-load every regiment (and its sprite atlas).
func _ensure_factions() -> void:
	if not _factions.is_empty():
		return
	for unit_id in _units.keys():
		var data := get_regiment_data(unit_id)
		var faction: String = "neutral"
		if data and data.faction != "":
			faction = data.faction
		if faction not in _factions:
			_factions[faction] = []
		_factions[faction].append(unit_id)
	for faction in _factions.keys():
		_factions[faction].sort()


func resolve_unit_id(unit_id: String) -> String:
	"""Canonical id for a unit, resolving legacy aliases."""
	return ALIASES.get(unit_id, unit_id)


func resolve_faction(faction: String) -> String:
	"""Canonical faction id, resolving spelling aliases (e.g. "tegner" -> "tegnar")."""
	return FACTION_ALIASES.get(faction, faction)


func get_regiment_data(unit_id: String) -> RegimentData:
	"""Get RegimentData for a unit, loading and caching if needed."""
	var uid: String = resolve_unit_id(unit_id)
	if uid in _regiment_cache:
		return _regiment_cache[uid]

	if uid not in _units:
		push_error("Unknown unit: " + unit_id)
		return null

	var data = load(_units[uid]) as RegimentData
	if data:
		_regiment_cache[uid] = data
	return data


func get_faction_units(faction: String) -> Array:
	"""Get list of unit IDs for a faction."""
	_ensure_factions()
	return _factions.get(resolve_faction(faction), [])


func get_all_unit_ids() -> Array:
	"""Get all available unit IDs."""
	return _units.keys()


func get_zoo_unit_ids() -> Array:
	"""Get unit IDs available in Unit Zoo (full scanned roster)."""
	var ids: Array = _units.keys()
	ids.sort()
	return ids


func get_units_by_type(unit_type: UnitType.Type) -> Array:
	"""Get all unit IDs of a specific type."""
	var result = []
	for unit_id in _units.keys():
		var data = get_regiment_data(unit_id)
		if data and data.unit_type == unit_type:
			result.append(unit_id)
	return result


func get_filtered_zoo_units(faction_filter: String, type_filter: String) -> Array:
	"""Get zoo unit IDs filtered by faction and/or type."""
	var result = []
	for unit_id in get_zoo_unit_ids():
		var data = get_regiment_data(unit_id)
		if not data:
			continue

		# Faction filter
		if faction_filter != "All":
			var faction_lower: String = faction_filter.to_lower()
			var unit_faction: String = data.faction.to_lower() if data.faction else "neutral"
			if unit_faction != faction_lower:
				continue

		# Type filter
		if type_filter != "All":
			if not _matches_type_filter(data, type_filter):
				continue

		result.append(unit_id)

	return result


func _matches_type_filter(data: RegimentData, type_filter: String) -> bool:
	"""Check if a unit matches the type filter."""
	match type_filter:
		"Melee":
			# Infantry with no ranged
			return data.unit_type == UnitType.Type.INFANTRY and data.ballistic_skill == 0
		"Ranged":
			# Any unit with ranged capability
			return data.unit_type == UnitType.Type.RANGED or data.ballistic_skill > 0
		"Spear":
			# Anti-cavalry class is data-declared (no name sniffing; 2026-08-17)
			return data.anti_cavalry
		"Cavalry":
			return data.unit_type == UnitType.Type.CAVALRY
		"Artillery":
			return data.unit_type == UnitType.Type.ARTILLERY
		"Hero":
			return data.unit_type == UnitType.Type.GENERAL
		"Monster":
			return data.unit_type == UnitType.Type.MONSTER
		_:
			return true


func get_available_factions() -> Array:
	"""Get list of faction names for UI dropdown."""
	var names: Array = ["All", "Human", "Undead", "Horde", "Lizardman", "Tegnar"]
	_ensure_factions()
	if "neutral" in _factions:
		names.append("Neutral")
	return names


func get_available_types() -> Array:
	"""Get list of type filter names for UI dropdown."""
	return ["All", "Melee", "Ranged", "Spear", "Cavalry", "Artillery", "Hero", "Monster"]
