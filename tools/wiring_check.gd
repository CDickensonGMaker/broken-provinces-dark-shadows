extends SceneTree
## WIRING CHECK — the organ that screams when a system is orphaned.
##
## Run: godot --headless --path . --script tools/wiring_check.gd
## Exit code 0 = clean, 1 = orphan found. Safe to use as a commit gate.
##
## WHY THIS EXISTS
## The project's dominant failure mode is not broken logic — it is code that is
## correct, complete, and NEVER CALLED, with nothing anywhere noticing. Fifteen
## confirmed cases by 2026-08-18: an autoloaded line-of-sight system with zero
## callers, campaign replenishment that never ran, three of four veterancy XP
## sources unwired, a general-trait unlock that only printed, a balance-constants
## file read by nothing and 17x diverged from the live values.
##
## A unit test cannot catch any of that. A test asks "does this return the right
## answer"; every one of those defects was a function nobody ever asked. This
## checks REACHABILITY instead, statically, in about a second.
##
## It deliberately reports two ways:
##   MANIFEST  — named systems that MUST stay wired. Regression alarm.
##   SWEEP     — every autoload, scanned generically. Catches orphans nobody
##               thought to list, which is how most of the fifteen got in.
##
## Anything intentionally dormant goes in ALLOWLIST *with a reason*. An empty
## reason is itself a failure — dormancy has to be a decision someone defended,
## not a shrug.

const SCAN_DIRS: Array[String] = [
	"res://battle_system", "res://campaign_system", "res://ui",
	"res://scenes", "res://camera", "res://terrain",
]

## Symbols that must remain reachable, and what breaks if they are not.
## Format: { symbol, defined_in, why }
const MANIFEST: Array[Dictionary] = [
	# --- combat doctrine (his rulings) ---
	{"symbol": "kills_per_wound", "defined_in": "regiment_data.gd",
	 "why": "ONE WOUND = ONE MAN doctrine; specials (trolls/dragons) kill en masse"},
	{"symbol": "on_battle_survived", "defined_in": "veterancy_system.gd",
	 "why": "veterancy for surviving a battle (had zero call sites until 8/18)"},
	{"symbol": "on_routed_enemy", "defined_in": "veterancy_system.gd",
	 "why": "veterancy for breaking an enemy (had zero call sites until 8/18)"},
	{"symbol": "on_charge_survived", "defined_in": "veterancy_system.gd",
	 "why": "veterancy for holding a charge (had zero call sites until 8/18)"},
	{"symbol": "level_for_xp", "defined_in": "veterancy_system.gd",
	 "why": "single source of truth for rank; drift between level and XP WAS the dilution bug"},
	# --- campaign economy ---
	{"symbol": "apply_replenishment", "defined_in": "battalion_data.gd",
	 "why": "armies recover between battles; ~50 settlement .tres feed it (was dead until 8/18)"},
	{"symbol": "unlock_trait", "defined_in": "trait_manager.gd",
	 "why": "generals earn traits; results were only print()ed until 8/18"},
	{"symbol": "record_battle", "defined_in": "general_profile.gd",
	 "why": "commander rank progression"},
	# --- engine seams ---
	{"symbol": "get_height_texture", "defined_in": "biome_terrain.gd",
	 "why": "GPU ground snap; without it every soldier floats (his oldest bug)"},
	{"symbol": "get_water_depth", "defined_in": "biome_terrain.gd",
	 "why": "bridges are the only river crossing"},
]

## Intentionally dormant. Every entry needs a REASON that survives being read
## aloud. Dormant-with-a-reason is a decision; dormant-by-accident is defect #16.
const ALLOWLIST: Dictionary = {
	"AmbientBattlefield": "Decreed dormant 8/18: atmosphere layer, not wired to the battle loop yet. Revisit with the VFX pass.",
	"LOSSystem": "Decreed dormant 8/18: no line-of-sight in combat at all. Resurrection is a design ruling (fog of war changes the whole game), NOT an oversight to quietly fix.",
	"BuildingManager": "Decreed dormant 8/18: settlement construction unreachable (register_settlement never called). Deferred with the campaign layer.",
	"WeatherScheduler": "Campaign-side weather rolls; battle reads WeatherSystem instead.",
	"SpellEffects": "Data-driven spell VFX; reached via SpellCaster resource paths, not by symbol.",
	"AbilityEffects": "Same as SpellEffects — resource-driven dispatch.",
	"SpriteEffectPool": "Pooled VFX; reached through CombatEffects.",
	"DebugFlags": "Read everywhere as a gate; presence is the point.",
}

var _sources: Dictionary = {}   # path -> text
var _failures: Array[String] = []
var _warnings: Array[String] = []


func _init() -> void:
	_load_sources()
	print("[wiring] scanned %d GDScript files" % _sources.size())
	_check_manifest()
	_check_autoloads()
	_report()


func _load_sources() -> void:
	for dir in SCAN_DIRS:
		_scan_dir(dir)


func _scan_dir(path: String) -> void:
	var dir := DirAccess.open(path)
	if not dir:
		return
	dir.list_dir_begin()
	var entry := dir.get_next()
	while entry != "":
		var full := path.path_join(entry)
		if dir.current_is_dir():
			if not entry.begins_with("."):
				_scan_dir(full)
		elif entry.ends_with(".gd"):
			var f := FileAccess.open(full, FileAccess.READ)
			if f:
				_sources[full] = f.get_as_text()
		entry = dir.get_next()
	dir.list_dir_end()


## Count references to a symbol OUTSIDE the file that defines it.
func _external_refs(symbol: String, defining_file: String) -> int:
	var count := 0
	for path in _sources:
		if path.ends_with(defining_file):
			continue
		if symbol in _sources[path]:
			count += 1
	return count


func _check_manifest() -> void:
	for entry in MANIFEST:
		var refs := _external_refs(entry["symbol"], entry["defined_in"])
		if refs == 0:
			_failures.append("ORPHANED: %s (%s) — %s" % [
				entry["symbol"], entry["defined_in"], entry["why"]])


## Generic sweep: every autoload must be referenced by something other than
## itself. This is the check that would have caught LOSSystem, AmbientBattlefield
## and BuildingManager without anyone knowing to look for them.
func _check_autoloads() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("res://project.godot") != OK:
		_warnings.append("could not read project.godot; autoload sweep skipped")
		return
	if not cfg.has_section("autoload"):
		return

	for name in cfg.get_section_keys("autoload"):
		var script_path: String = str(cfg.get_value("autoload", name)).trim_prefix("*")
		var refs := 0
		for path in _sources:
			if path == script_path:
				continue
			if name in _sources[path]:
				refs += 1
		if refs > 0:
			continue
		if ALLOWLIST.has(name):
			var reason: String = ALLOWLIST[name]
			if reason.strip_edges().is_empty():
				_failures.append("ALLOWLISTED WITHOUT REASON: %s" % name)
			else:
				_warnings.append("dormant (allowed): %s — %s" % [name, reason])
		else:
			_failures.append("ORPHANED AUTOLOAD: %s (%s) is loaded into every "
				% [name, script_path] + "run and referenced by nothing. Wire it, "
				+ "delete it, or allowlist it with a reason.")


func _report() -> void:
	print("")
	if not _warnings.is_empty():
		print("[wiring] %d dormant-by-decision:" % _warnings.size())
		for w in _warnings:
			print("   - %s" % w)
		print("")
	if _failures.is_empty():
		print("[wiring] PASS — every manifest symbol and autoload is reachable.")
		quit(0)
		return
	print("[wiring] FAIL — %d orphaned:" % _failures.size())
	for f in _failures:
		print("   ! %s" % f)
	print("")
	print("[wiring] An orphan is code that is correct and never called. That is")
	print("         this project's most common defect. Fix, delete, or allowlist.")
	quit(1)
