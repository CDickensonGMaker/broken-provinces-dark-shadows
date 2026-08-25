class_name VatRegistry
extends RefCounted

## Static per-race VatLibrary cache (D1 migration, d1_renderer_decree_2026-08-24.md
## §V.3). Race delivery is incremental — only "human" exists today — so every
## regiment that shares a race shares ONE VatLibrary instance and its one
## texture upload, instead of each regiment re-decoding the same .bin (the
## vertical slice already proved one shared VatLibrary warms caches once; see
## tests/vat_slice/vat_slice.gd). Missing race files are a clean "not
## delivered" state — race_available() returns false, get_for_race() returns
## null, zero errors/warnings — VatLibrary.load_race() already carries that
## contract; this just remembers its result per race so a regiment spawn never
## re-reads a race's files from disk twice.
##
## MOUNTED / CAVALRY (gap closed 2026-08-25, same decree §V.3): a mounted
## unit's merged rider+mount rig is a DIFFERENT bone count than that race's
## infantry rig (human: 41 bones infantry vs. 69 bones cavalry) — it is baked
## to a separate file, "<race>_cavalry_vat.bin/.json" (VatLibrary.load_race()
## just appends "_vat.bin"/".json" to whatever name it's given, so passing it
## "<race>_cavalry" lands on exactly that pair with zero changes to
## vat_library.gd). Serving a mounted unit the infantry bin would skin a
## 69-bone mesh off a 41-bone matrix texture — garbage transforms, not a
## graceful degrade — so mounted and foot VAT are cached under separate keys
## and NEVER share a slot.

const VatLibraryScript = preload("res://battle_system/rendering/vat_library.gd")

static var _cache: Dictionary = {}    # cache_key:String -> VatLibraryScript (loaded)
static var _missing: Dictionary = {}  # cache_key:String -> true (load_race() returned false; don't retry every spawn)


static func _cache_key(race: String, mounted: bool) -> String:
	return (race + "_cavalry") if mounted else race


## True once a race's (or a race's cavalry) VAT files are on disk and loaded —
## never an error for a race/mount combo that hasn't been baked yet.
static func race_available(race: String, mounted: bool = false) -> bool:
	if race == "":
		return false
	var key: String = _cache_key(race, mounted)
	if _cache.has(key):
		return true
	if _missing.has(key):
		return false
	return _load(race, mounted) != null


## Shared VatLibrary for a race (its foot rig by default, its merged mounted
## rig when mounted=true), or null if that combination hasn't delivered its
## VAT files yet. Callers MUST null-check — regiment.gd falls back to the
## sprite path when this returns null (dual-support law, decree §V.3/§6.2).
static func get_for_race(race: String, mounted: bool = false) -> VatLibraryScript:
	if race == "":
		return null
	var key: String = _cache_key(race, mounted)
	if _cache.has(key):
		return _cache[key]
	if _missing.has(key):
		return null
	return _load(race, mounted)


static func _load(race: String, mounted: bool) -> VatLibraryScript:
	var key: String = _cache_key(race, mounted)
	var lib := VatLibraryScript.new()
	if lib.load_race(key):
		_cache[key] = lib
		return lib
	_missing[key] = true
	return null


## Test/tooling hook: seed the cache directly (e.g. with VatLibrary.make_synthetic()
## output) without touching disk. Not used by the battle scene.
static func inject_for_test(race: String, lib: VatLibraryScript, mounted: bool = false) -> void:
	var key: String = _cache_key(race, mounted)
	_cache[key] = lib
	_missing.erase(key)


## Test/tooling hook: drop all cached state between test runs.
static func clear_cache() -> void:
	_cache.clear()
	_missing.clear()
