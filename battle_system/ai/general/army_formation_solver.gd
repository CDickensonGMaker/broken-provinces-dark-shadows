class_name ArmyFormationSolver
extends RefCounted

## Deployment-time-only solver for ArmyFormation (§F4, ntw_mod_study.md APPLY#4).
## O(n) per army: classify once, walk each row's fill_categories once. No
## per-frame cost — called once per side at deployment, same as the hardcoded
## layout it replaces.

const CATEGORY_FRONT: String = "front"
const CATEGORY_MID: String = "mid"
const CATEGORY_REAR: String = "rear"
const CATEGORY_FLANK: String = "flank"
const CATEGORY_GENERAL: String = "general"

## Minimum lateral gap between two regiments sharing a row, meters (canonical
## 1200m-map scale — see ArmyFormationSlotRow). Once a row's lateral band
## can't fit one more unit at this spacing, the solver starts a new sub-line
## deeper within the row's own depth_offset_band instead of overlapping units.
const MIN_SPACING: float = 6.0


## Classification REUSED from the existing army-deployment code
## (scenes/battle_scene.gd:_deploy_army_by_archetype, pre-refactor lines
## 267-278: CAVALRY -> flank, ARTILLERY+GENERAL -> rear, RANGED -> mid, else
## front-unless-it-carries-a-ranged-weapon -> mid). The one deliberate
## deviation: GENERAL is split out of "rear" into its own "general" category
## so identity formations (undead leash, etc.) can plant the general
## independently of artillery — the original code never needed that
## distinction because it only ever built one combined rear row. Everything
## else is the same unit_type read, unchanged.
static func classify_regiment(rd: RegimentData) -> String:
	match rd.unit_type:
		UnitType.Type.CAVALRY:
			return CATEGORY_FLANK
		UnitType.Type.GENERAL:
			return CATEGORY_GENERAL
		UnitType.Type.ARTILLERY:
			return CATEGORY_REAR
		UnitType.Type.RANGED:
			return CATEGORY_MID
		_:
			if rd.ballistic_skill > 0 and rd.weapon_class != RegimentData.WeaponClass.NONE:
				return CATEGORY_MID
			return CATEGORY_FRONT


## Returns one local-space position (x=depth, z=lateral, y=0) per entry in
## `regiments`, in input order — parallel array, so positions[i] is always
## the slot for regiments[i]. Empty Array on any failure (null formation, no
## rows, empty army) — the caller's fail-soft path is a single is_empty()
## check against this return value.
static func solve(regiments: Array, formation: ArmyFormation) -> Array[Vector3]:
	var positions: Array[Vector3] = []
	if formation == null or formation.slot_rows.is_empty() or regiments.is_empty():
		return positions
	positions.resize(regiments.size())

	# Bucket by category, preserving input order so the same army always
	# fills the same way (deterministic, reproducible for tests/replays).
	var buckets: Dictionary = {
		CATEGORY_FRONT: [], CATEGORY_MID: [], CATEGORY_REAR: [],
		CATEGORY_FLANK: [], CATEGORY_GENERAL: [],
	}
	for i in regiments.size():
		var rd: RegimentData = regiments[i]
		buckets[classify_regiment(rd)].append(i)

	for row in formation.slot_rows:
		var filled: int = 0
		for category in row.fill_categories:
			var bucket: Array = buckets.get(category, [])
			while filled < row.max_units and not bucket.is_empty():
				var idx: int = bucket.pop_front()
				positions[idx] = _slot_position(row, filled)
				filled += 1
			if filled >= row.max_units:
				break

	# Overflow: anything no row claimed (category absent from every row) or
	# that exceeded every claiming row's max_units. Never silently dropped —
	# stacked behind the last row that lists its category.
	var overflow: Array = []
	for category in buckets:
		for idx in buckets[category]:
			overflow.append(idx)
	if not overflow.is_empty():
		var fallback_row: ArmyFormationSlotRow = _last_row_for_categories(formation, buckets.keys())
		if fallback_row == null:
			fallback_row = formation.slot_rows[formation.slot_rows.size() - 1]
		var extra_start: int = fallback_row.max_units
		for i in overflow.size():
			positions[overflow[i]] = _slot_position(fallback_row, extra_start + i)

	return positions


## Selects an ArmyFormation for `faction` from every .tres in FORMATIONS_DIR:
## filters by faction_whitelist (empty whitelist = eligible for any faction),
## keeps the highest priority, and breaks ties deterministically with
## seed_value so the same army+seed always resolves to the same formation.
## Returns null if the directory has no eligible formation (fail-soft caller
## then keeps today's hardcoded layout).
const FORMATIONS_DIR: String = "res://battle_system/ai/data/army_formations/"

static func select_formation(faction: String, seed_value: int) -> ArmyFormation:
	var dir := DirAccess.open(FORMATIONS_DIR)
	if dir == null:
		return null

	var candidates: Array[ArmyFormation] = []
	dir.list_dir_begin()
	var file_name: String = dir.get_next()
	while file_name != "":
		# Exported builds surface .tres as .tres.remap in some configs
		# (matches FormationType._ensure_loaded's handling of the same case).
		if not dir.current_is_dir():
			var base: String = file_name.trim_suffix(".remap")
			if base.ends_with(".tres"):
				var res: Resource = load(FORMATIONS_DIR + base)
				if res is ArmyFormation:
					var formation: ArmyFormation = res
					if formation.faction_whitelist.is_empty() or faction in formation.faction_whitelist:
						candidates.append(formation)
		file_name = dir.get_next()
	dir.list_dir_end()

	if candidates.is_empty():
		return null

	var best_priority: float = -INF
	for c in candidates:
		best_priority = maxf(best_priority, c.priority)

	var tied: Array[ArmyFormation] = candidates.filter(func(c): return c.priority == best_priority)
	if tied.size() == 1:
		return tied[0]

	# Stable order (by name) before the seeded pick, so tie-break only
	# depends on seed_value and not directory listing order.
	tied.sort_custom(func(a, b): return a.formation_name < b.formation_name)
	return tied[posmod(seed_value, tied.size())]


static func _slot_position(row: ArmyFormationSlotRow, slot_index: int) -> Vector3:
	var lat_min: float = row.lateral_offset_band.x
	var lat_max: float = row.lateral_offset_band.y
	var lat_width: float = lat_max - lat_min
	var per_line: int = maxi(1, int(lat_width / MIN_SPACING) + 1)

	var line: int = slot_index / per_line
	var col: int = slot_index % per_line

	var lateral: float
	if per_line > 1:
		var lat_step: float = lat_width / float(per_line - 1)
		lateral = lat_min + col * lat_step
	else:
		lateral = (lat_min + lat_max) * 0.5

	var depth_min: float = row.depth_offset_band.x
	var depth_max: float = row.depth_offset_band.y
	var depth_step: float = maxf(depth_max - depth_min, MIN_SPACING)
	var depth: float = depth_min + line * depth_step

	return Vector3(depth, 0.0, lateral)


static func _last_row_for_categories(formation: ArmyFormation, categories: Array) -> ArmyFormationSlotRow:
	for i in range(formation.slot_rows.size() - 1, -1, -1):
		var row: ArmyFormationSlotRow = formation.slot_rows[i]
		for c in row.fill_categories:
			if c in categories:
				return row
	return null
