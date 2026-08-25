## Probe for UnitModelResolver (D1 migration). Two halves: the manifest-absent
## state (today's real state — assets/models/units/export/manifest.json does
## not exist yet) and a synthetic manifest written to user:// so the resolve/
## leader/variant/scale/mount paths can be checked without waiting on the
## Blender window's delivery.
## Run with: godot --headless --script res://tests/test_unit_model_resolver.gd
extends SceneTree

const ResolverScript := preload("res://battle_system/rendering/unit_model_resolver.gd")

const SYNTHETIC_MANIFEST_PATH: String = "user://test_unit_model_manifest.json"

var _pass_count: int = 0
var _fail_count: int = 0


func _init() -> void:
	print("\n========================================")
	print("  UNIT MODEL RESOLVER PROBE")
	print("========================================\n")

	_test_manifest_absent()
	_write_synthetic_manifest()
	_test_synthetic_manifest()
	_cleanup_synthetic_manifest()

	print("\n========================================")
	print("  %d PASS / %d FAIL" % [_pass_count, _fail_count])
	print("========================================\n")

	quit(0 if _fail_count == 0 else 1)


func _check(label: String, condition: bool) -> void:
	if condition:
		_pass_count += 1
		print("  PASS  %s" % label)
	else:
		_fail_count += 1
		print("  FAIL  %s" % label)


## Absent-manifest behavior: "no races delivered", never an error, warn at
## most once per unit_id. Uses a deliberately nonexistent path — the default
## path carries the real delivered manifest once deliveries begin.
func _test_manifest_absent() -> void:
	print("[GROUP] manifest absent (nonexistent path)")
	var resolver := ResolverScript.new("res://assets/models/units/export/__no_such_manifest__.json")

	_check("resolve() empty when manifest absent",
		resolver.resolve("skelwar", 1) == "")
	_check("resolve() with variant empty when manifest absent",
		resolver.resolve("skelwar", 1, "b") == "")
	_check("resolve_leader() empty when manifest absent",
		resolver.resolve_leader("skelwar", 1) == "")
	_check("engine_glb() empty when manifest absent",
		resolver.engine_glb("stonehurler") == "")
	_check("race_delivered() false for any race when manifest absent",
		not resolver.race_delivered("undead") and not resolver.race_delivered("human"))
	_check("armature_scale() defaults to 1.0 when manifest absent",
		is_equal_approx(resolver.armature_scale("skelwar"), 1.0))
	_check("is_mounted() defaults to false when manifest absent",
		resolver.is_mounted("skelwar") == false)

	# Warn-once-per-unit_id (seen-set), not per-lookup: three repeat lookups
	# against the same never-before-seen unit_id must add exactly one entry.
	var size_before: int = resolver._warned_unit_ids.size()
	resolver.resolve("ghost_unit", 1)
	resolver.resolve("ghost_unit", 2)
	resolver.resolve("ghost_unit", 1, "b")
	_check("warn-once seen-set gains exactly one entry after 3 repeat lookups",
		resolver._warned_unit_ids.size() == size_before + 1
		and resolver._warned_unit_ids.has("ghost_unit"))
	print("")


func _write_synthetic_manifest() -> void:
	var manifest: Dictionary = {
		"units": {
			"skelwar": {
				"race": "undead",
				"armature_scale": 1.0,
				"mount": false,
				"models": {
					"skelwar_t1": "res://assets/models/units/export/undead/skelwar_t1.glb",
					"skelwar_t1_b": "res://assets/models/units/export/undead/skelwar_t1_b.glb",
					"skelwar_t1_c": "res://assets/models/units/export/undead/skelwar_t1_c.glb",
					"skelwar_t2": "res://assets/models/units/export/undead/skelwar_t2.glb",
				},
			},
			"tegnar_tugan": {
				"race": "tegnar",
				"armature_scale": 1.6256,
				"mount": true,
				"models": {
					"tegnar_tugan_t1": "res://assets/models/units/export/tegnar/tegnar_tugan_t1.glb",
				},
			},
			"stonehurler": {
				"race": "human",
				"engine_glb": "res://assets/models/units/export/siege/human/stonehurler.glb",
			},
			# Tier-clamp fixture (manifest_notes.json tier_coverage, 2026-08-25):
			# t1 has all three variants, nothing at t2/t3, t4 base only. Exercises
			# both clamp directions: clamp DOWN from t2/t3 to t1 (variant
			# preserved), clamp UP from a below-everything request to t4.
			"clamp_test": {
				"race": "undead",
				"armature_scale": 1.0,
				"mount": false,
				"models": {
					"clamp_test_t1": "res://assets/models/units/export/undead/clamp_test_t1.glb",
					"clamp_test_t1_b": "res://assets/models/units/export/undead/clamp_test_t1_b.glb",
					"clamp_test_t1_c": "res://assets/models/units/export/undead/clamp_test_t1_c.glb",
					"clamp_test_t4": "res://assets/models/units/export/undead/clamp_test_t4.glb",
				},
			},
		},
	}
	var file := FileAccess.open(SYNTHETIC_MANIFEST_PATH, FileAccess.WRITE)
	file.store_string(JSON.stringify(manifest))
	file.close()


func _test_synthetic_manifest() -> void:
	print("[GROUP] synthetic manifest at user://")
	var resolver := ResolverScript.new(SYNTHETIC_MANIFEST_PATH)

	_check("resolve() EXACT HIT base variant t1",
		resolver.resolve("skelwar", 1) == "res://assets/models/units/export/undead/skelwar_t1.glb")
	_check("resolve() EXACT HIT variant b",
		resolver.resolve("skelwar", 1, "b") == "res://assets/models/units/export/undead/skelwar_t1_b.glb")
	_check("resolve() EXACT HIT variant c",
		resolver.resolve("skelwar", 1, "c") == "res://assets/models/units/export/undead/skelwar_t1_c.glb")
	_check("resolve() CLAMP-DOWN: missing tier 3 clamps to delivered tier 2 (was '', tier-clamp fix 2026-08-25)",
		resolver.resolve("skelwar", 3) == "res://assets/models/units/export/undead/skelwar_t2.glb")

	_check("resolve_leader() promotes t1 -> t2 (cap discovered from manifest)",
		resolver.resolve_leader("skelwar", 1) == "res://assets/models/units/export/undead/skelwar_t2.glb")
	_check("resolve_leader() clamps at cap (t2 -> t2, no t3 delivered)",
		resolver.resolve_leader("skelwar", 2) == "res://assets/models/units/export/undead/skelwar_t2.glb")

	# --- TIER-CLAMP: exact hit, clamp-down, clamp-down preserving variant, total miss ---
	print("  [subgroup] tier-clamp (clamp_test: t1 full variants, t4 base only, nothing at t2/t3)")
	_check("clamp EXACT HIT at t1",
		resolver.resolve("clamp_test", 1) == "res://assets/models/units/export/undead/clamp_test_t1.glb")
	_check("clamp CLAMP-DOWN: t2 request (no t2) clamps to t1 base",
		resolver.resolve("clamp_test", 2) == "res://assets/models/units/export/undead/clamp_test_t1.glb")
	_check("clamp CLAMP-DOWN PRESERVING VARIANT: t3 request for variant 'b' clamps to t1 AND keeps 'b'",
		resolver.resolve("clamp_test", 3, "b") == "res://assets/models/units/export/undead/clamp_test_t1_b.glb")
	_check("clamp CLAMP-DOWN PRESERVING VARIANT (t2 miss, not t3): t2 request for 'b' clamps to t1 and keeps 'b'",
		resolver.resolve("clamp_test", 2, "b") == "res://assets/models/units/export/undead/clamp_test_t1_b.glb")
	_check("clamp t4 exact hit, no variant preserved (t4 has no 'b') falls to t4 base",
		resolver.resolve("clamp_test", 4, "b") == "res://assets/models/units/export/undead/clamp_test_t4.glb")
	_check("clamp TOTAL MISS: unit_id with zero models (engine-only) returns ''",
		resolver.resolve("stonehurler", 1) == "")

	var tier_warn_size_before: int = resolver._warned_unit_tiers.size()
	resolver.resolve("clamp_test", 2)  # already warned once above (line ~148) -- repeat must NOT add a second entry
	resolver.resolve("clamp_test", 2)
	resolver.resolve("clamp_test", 3, "b")  # different tier, same unit -- distinct gap, but already warned above too
	_check("tier-miss warn-once seen-set gains no new entries on repeat (unit,tier) misses already seen",
		resolver._warned_unit_tiers.size() == tier_warn_size_before
		and resolver._warned_unit_tiers.has("clamp_test|2")
		and resolver._warned_unit_tiers.has("clamp_test|3"))
	print("")

	print("  [subgroup] clamp-UP: unit delivered only ABOVE the requested tier (ironback-shape: t4/t5, nothing t1-3)")
	var high_tier_manifest := {
		"units": {
			"high_tier_only": {
				"race": "horde", "armature_scale": 1.0, "mount": false,
				"models": {
					"high_tier_only_t4": "res://assets/models/units/export/horde/high_tier_only_t4.glb",
					"high_tier_only_t5": "res://assets/models/units/export/horde/high_tier_only_t5.glb",
				},
			},
		},
	}
	var high_tier_path: String = "user://test_unit_model_manifest_high_tier.json"
	var high_file := FileAccess.open(high_tier_path, FileAccess.WRITE)
	high_file.store_string(JSON.stringify(high_tier_manifest))
	high_file.close()
	var high_resolver := ResolverScript.new(high_tier_path)
	_check("clamp-UP: request t1 (nothing at or below) falls to highest delivered tier 5",
		high_resolver.resolve("high_tier_only", 1) == "res://assets/models/units/export/horde/high_tier_only_t5.glb")
	_check("clamp-UP: request t4 (exact) still hits directly, not clamped",
		high_resolver.resolve("high_tier_only", 4) == "res://assets/models/units/export/horde/high_tier_only_t4.glb")
	DirAccess.remove_absolute(high_tier_path)
	print("")

	_check("engine_glb() resolves siege prop",
		resolver.engine_glb("stonehurler") == "res://assets/models/units/export/siege/human/stonehurler.glb")
	_check("engine_glb() empty for a non-engine unit",
		resolver.engine_glb("skelwar") == "")

	_check("race_delivered() true for a race with an infantry entry",
		resolver.race_delivered("undead") == true)
	_check("race_delivered() true for a race with only an engine entry",
		resolver.race_delivered("human") == true)
	_check("race_delivered() false for a race with no entries",
		resolver.race_delivered("horde") == false)

	_check("armature_scale() reads the race scale off the manifest",
		is_equal_approx(resolver.armature_scale("tegnar_tugan"), 1.6256))
	_check("armature_scale() defaults to 1.0 for an unknown unit_id",
		is_equal_approx(resolver.armature_scale("unknown_unit"), 1.0))

	_check("is_mounted() true for the merged rider+mount entry",
		resolver.is_mounted("tegnar_tugan") == true)
	_check("is_mounted() false for plain infantry",
		resolver.is_mounted("skelwar") == false)
	print("")


func _cleanup_synthetic_manifest() -> void:
	if FileAccess.file_exists(SYNTHETIC_MANIFEST_PATH):
		DirAccess.remove_absolute(SYNTHETIC_MANIFEST_PATH)
