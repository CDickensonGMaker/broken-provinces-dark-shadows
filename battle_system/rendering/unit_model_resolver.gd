## Model-side lookup for the 3D battle renderer (D1 migration, GLB_EXPORT_HANDOFF
## 2026-08-24 §4 + d1_renderer_decree_2026-08-24.md §V). Maps a regiment's
## unit_id/tier/variant to a delivered GLB path via the Blender window's
## manifest.json. The manifest grows race-by-race; any unit_id it does not
## (yet) cover resolves to "" so the caller can fall back to the sprite path —
## never an error, per the decree's "every migration commit must boot" law.
##
## MANIFEST SHAPE (not literally specified by the handoff doc beyond "per
## unit_id -> race, tiers present, variants per tier, glb paths, armature
## scale, mount flag" — this is this file's concrete reading of that spec,
## flagged in the build report):
## {
##   "units": {
##     "<unit_id>": {
##       "race": "undead",
##       "armature_scale": 1.0,
##       "mount": false,
##       "models": { "<unit_id>_t<tier>[_b|_c]": "res://.../<file>.glb", ... },
##       "engine_glb": "res://.../<engine_id>.glb"   # siege props only (§6a)
##     }
##   }
## }
class_name UnitModelResolver
extends RefCounted


const DEFAULT_MANIFEST_PATH: String = "res://assets/models/units/export/manifest.json"

## Look-variant letters the peppering contract allows (GLB_EXPORT_HANDOFF §1).
## "" is the base look; runtime key omits the suffix for it.
const VARIANT_SUFFIXES: PackedStringArray = ["", "b", "c"]

## Generous ceiling for leader-cap discovery (t1..t5 ship today, t5 is
## Lord-Warden-only per the decree; headroom kept past 5 on purpose).
const MAX_TIER_SCAN: int = 6

var _manifest_path: String
var _manifest: Dictionary = {}
var _loaded: bool = false
var _warned_unit_ids: Dictionary = {}
var _warned_unit_tiers: Dictionary = {}  # "unit_id|tier" -> true, one warning per distinct miss


func _init(manifest_path: String = DEFAULT_MANIFEST_PATH) -> void:
	_manifest_path = manifest_path


## Runtime GLB path for a unit's tier/variant. TIER-CLAMP (manifest_notes.json
## tier_coverage, 2026-08-25): art delivery lags the balance cap for several
## units — a refit above the delivered tier used to resolve to "" (sprites are
## retired, so that's an INVISIBLE unit, not a graceful fallback). Order:
##   1. exact tier + variant hit
##   2. the highest delivered tier <= requested, for this unit_id (variant
##      preserved if delivered AT that tier, else that tier's base look)
##   3. still nothing at or below requested? the highest delivered tier at
##      all (a unit delivered ONLY above the requested tier, e.g. ironback's
##      t4/t5 with nothing at t1-3)
##   4. "" only when the unit_id has no delivered models whatsoever
## Every miss (steps 2-4) warns once per DISTINCT (unit_id, tier) via the
## seen-set — a design/balance concern worth surfacing once per gap, not once
## ever (different tiers of the same unit are different gaps) and never every
## frame.
func resolve(unit_id: String, tier: int, variant: String = "") -> String:
	_ensure_loaded()
	var exact: String = _lookup(unit_id, tier, variant)
	if exact != "":
		return exact

	var clamp_tier: int = _highest_tier_at_or_below(unit_id, tier)
	if clamp_tier <= 0:
		clamp_tier = _max_tier_present(unit_id)
	if clamp_tier <= 0:
		_warn_unresolved(unit_id)
		return ""

	_warn_tier_miss(unit_id, tier, clamp_tier)
	return _resolve_variant_or_base(unit_id, clamp_tier, variant)


## Leader rule (GLB_EXPORT_HANDOFF §1): a regiment's leader renders with the
## unit's min(tier+1, cap) GLB. Cap is the highest tier the manifest actually
## delivers for this unit_id (art delivery, not the balance-side
## RegimentData.equipment_tier_cap — the two should coincide, but this class
## only ever reads the manifest).
func resolve_leader(unit_id: String, tier: int) -> String:
	_ensure_loaded()
	var cap: int = _max_tier_present(unit_id)
	if cap <= 0:
		_warn_unresolved(unit_id)
		return ""
	return resolve(unit_id, mini(tier + 1, cap))


## Static-mesh siege engine GLB (§6a). No armature/COLOR_0/VAT — never routed
## through resolve()/the crowd shader.
## FACING: contract GLBs face -Y. The legacy +PI yaw in
## artillery_formation.gd:127-129 exists for the OLD props only — never apply
## it to an engine_glb mesh or every gun aims backwards.
func engine_glb(unit_id: String) -> String:
	_ensure_loaded()
	var entry: Dictionary = _manifest.get(unit_id, {})
	if entry.is_empty():
		_warn_unresolved(unit_id)
		return ""
	var path: String = String(entry.get("engine_glb", ""))
	if path == "":
		_warn_unresolved(unit_id)
	return path


## True once the manifest carries at least one delivered entry (infantry
## model or siege engine) for the given race id.
func race_delivered(race: String) -> bool:
	_ensure_loaded()
	for unit_id: String in _manifest.keys():
		var entry: Dictionary = _manifest[unit_id]
		if String(entry.get("race", "")) != race:
			continue
		var models: Dictionary = entry.get("models", {})
		if not models.is_empty():
			return true
		if String(entry.get("engine_glb", "")) != "":
			return true
	return false


## INFORMATIONAL ONLY (GLB_EXPORT_HANDOFF §2.6 correction, 2026-08-25):
## glTF bakes armature scale into skinned vertex data, so the mesh arrives
## already at world size — NEVER apply this to a node/instance transform.
## Defaults to 1.0 for an unresolved unit.
func armature_scale(unit_id: String) -> float:
	_ensure_loaded()
	var entry: Dictionary = _manifest.get(unit_id, {})
	return float(entry.get("armature_scale", 1.0))


## True for merged rider+mount VAT rigs. Never true for a siege engine
## (§6a: "NOT a mount" — engines carry engine_glb instead).
func is_mounted(unit_id: String) -> bool:
	_ensure_loaded()
	var entry: Dictionary = _manifest.get(unit_id, {})
	return bool(entry.get("mount", false))


func _lookup(unit_id: String, tier: int, variant: String) -> String:
	var entry: Dictionary = _manifest.get(unit_id, {})
	if entry.is_empty():
		return ""
	var models: Dictionary = entry.get("models", {})
	var key: String = _runtime_key(unit_id, tier, variant)
	return String(models.get(key, ""))


## Base-look path at `tier`, or "" if that unit_id has no delivered model at
## `tier` at all (base or any variant). Used by _highest_tier_at_or_below() /
## _max_tier_present() to test "is anything delivered at this tier" without
## caring which variant.
func _has_any_at_tier(unit_id: String, tier: int) -> bool:
	for suffix: String in VARIANT_SUFFIXES:
		if _lookup(unit_id, tier, suffix) != "":
			return true
	return false


## Preferred variant if delivered AT `tier`, else that tier's base look. Both
## resolve()'s clamp path and a direct base-tier hit go through this so a
## clamp never silently drops a variant that's actually there.
func _resolve_variant_or_base(unit_id: String, tier: int, variant: String) -> String:
	if variant != "":
		var with_variant: String = _lookup(unit_id, tier, variant)
		if with_variant != "":
			return with_variant
	return _lookup(unit_id, tier, "")


func _max_tier_present(unit_id: String) -> int:
	var entry: Dictionary = _manifest.get(unit_id, {})
	if entry.is_empty():
		return 0
	var max_tier: int = 0
	for t in range(1, MAX_TIER_SCAN + 1):
		if _has_any_at_tier(unit_id, t):
			max_tier = t
	return max_tier


## Highest delivered tier <= `max_tier` for this unit_id, or 0 if nothing is
## delivered at or below it (e.g. ironback ships only t4/t5 — requesting t1-3
## finds nothing here and resolve() falls through to _max_tier_present()).
func _highest_tier_at_or_below(unit_id: String, max_tier: int) -> int:
	var entry: Dictionary = _manifest.get(unit_id, {})
	if entry.is_empty():
		return 0
	var best: int = 0
	for t in range(1, mini(max_tier, MAX_TIER_SCAN) + 1):
		if _has_any_at_tier(unit_id, t):
			best = t
	return best


## The refit key exactly as the contract states: "<unit_id>_t<tier>[_b|_c]".
static func _runtime_key(unit_id: String, tier: int, variant: String) -> String:
	var suffix: String = ("_" + variant) if variant != "" else ""
	return "%s_t%d%s" % [unit_id, tier, suffix]


func _warn_unresolved(unit_id: String) -> void:
	if _warned_unit_ids.has(unit_id):
		return
	_warned_unit_ids[unit_id] = true
	push_warning("UnitModelResolver: no delivered model for unit_id '%s' — falling back to sprite path." % unit_id)


## Tier-clamp gap (manifest_notes.json tier_coverage): the requested tier
## isn't delivered but a lower (or, failing that, any) tier is. One warning
## per distinct (unit_id, tier) — different tiers of the same unit are
## different gaps, and this fires on every miss, not just a total one, so it
## must not spam every kill/refit tick.
func _warn_tier_miss(unit_id: String, tier: int, resolved_tier: int) -> void:
	var key: String = "%s|%d" % [unit_id, tier]
	if _warned_unit_tiers.has(key):
		return
	_warned_unit_tiers[key] = true
	push_warning("UnitModelResolver: unit_id '%s' tier %d not delivered — clamped to delivered tier %d." %
		[unit_id, tier, resolved_tier])


func _ensure_loaded() -> void:
	if _loaded:
		return
	_loaded = true
	_manifest = _load_manifest(_manifest_path)


## Manifest absence is the normal state today (races deliver over many waves)
## — return an empty table, zero errors, zero warnings. Only a resolve()/
## engine_glb() call against a specific unit_id warns, and only once.
func _load_manifest(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var text: String = file.get_as_text()
	file.close()
	if text.is_empty():
		return {}
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_warning("UnitModelResolver: manifest at '%s' did not parse as a JSON object — treating as absent." % path)
		return {}
	var units: Variant = (parsed as Dictionary).get("units", {})
	if typeof(units) != TYPE_DICTIONARY:
		return {}
	return units as Dictionary
