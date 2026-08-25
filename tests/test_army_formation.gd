## Army Formation Test - Probes ArmyFormationSolver against a synthetic army.
## Verifies: every regiment gets a unique deployment position, categories land
## in a slot row that actually claims them, faction whitelist filtering picks
## the identity formation, and the fail-soft paths return empty cleanly.
## Run with: godot --headless --script res://tests/test_army_formation.gd
extends SceneTree

const BASELINE_PATH: String = "res://battle_system/ai/data/army_formations/line_and_reserve.tres"

var tests_passed: int = 0
var tests_failed: int = 0


func _init():
	print("\n" + "=".repeat(70))
	print("  ARMY FORMATION TEST")
	print("=".repeat(70) + "\n")

	_test_classification()
	_test_solve_baseline_positions()
	_test_fail_soft()
	_test_faction_selection()

	_print_report()
	quit()


func _make_regiment(unit_type: int, ballistic_skill: int = 0, weapon_class: int = 0) -> RegimentData:
	var rd := RegimentData.new()
	rd.unit_type = unit_type
	rd.ballistic_skill = ballistic_skill
	rd.weapon_class = weapon_class
	return rd


## Mixed synthetic army: 2 melee foot, 1 ranged-capable foot (mid via the
## ballistic_skill/weapon_class branch, not the RANGED unit_type branch), 2
## RANGED, 1 ARTILLERY, 1 GENERAL, 2 CAVALRY.
func _make_army() -> Array:
	return [
		_make_regiment(UnitType.Type.INFANTRY),
		_make_regiment(UnitType.Type.INFANTRY),
		_make_regiment(UnitType.Type.INFANTRY, 12, RegimentData.WeaponClass.HANDGUN),
		_make_regiment(UnitType.Type.RANGED, 12, RegimentData.WeaponClass.BOW),
		_make_regiment(UnitType.Type.RANGED, 12, RegimentData.WeaponClass.BOW),
		_make_regiment(UnitType.Type.ARTILLERY),
		_make_regiment(UnitType.Type.GENERAL),
		_make_regiment(UnitType.Type.CAVALRY),
		_make_regiment(UnitType.Type.CAVALRY),
	]


func _test_classification() -> void:
	print("[TEST 1] classify_regiment matches expected category per unit")
	var army := _make_army()
	var expected: Array[String] = [
		ArmyFormationSolver.CATEGORY_FRONT, ArmyFormationSolver.CATEGORY_FRONT,
		ArmyFormationSolver.CATEGORY_MID, ArmyFormationSolver.CATEGORY_MID, ArmyFormationSolver.CATEGORY_MID,
		ArmyFormationSolver.CATEGORY_REAR, ArmyFormationSolver.CATEGORY_GENERAL,
		ArmyFormationSolver.CATEGORY_FLANK, ArmyFormationSolver.CATEGORY_FLANK,
	]
	var ok := true
	for i in army.size():
		var got: String = ArmyFormationSolver.classify_regiment(army[i])
		if got != expected[i]:
			print("  FAIL: regiment %d expected '%s' got '%s'" % [i, expected[i], got])
			ok = false
	_report(ok, "classification")


func _test_solve_baseline_positions() -> void:
	print("[TEST 2] solve() against the baseline formation")
	var army := _make_army()
	var formation: ArmyFormation = load(BASELINE_PATH)
	var positions: Array[Vector3] = ArmyFormationSolver.solve(army, formation)

	var ok := true
	if positions.size() != army.size():
		print("  FAIL: expected %d positions, got %d" % [army.size(), positions.size()])
		ok = false

	# Every regiment gets a unique position.
	for i in positions.size():
		for j in range(i + 1, positions.size()):
			if positions[i].is_equal_approx(positions[j]):
				print("  FAIL: regiments %d and %d share position %s" % [i, j, positions[i]])
				ok = false

	# Categories land in a row that actually lists them, within that row's bands.
	for i in army.size():
		var category: String = ArmyFormationSolver.classify_regiment(army[i])
		var pos: Vector3 = positions[i]
		var matched := false
		for row in formation.slot_rows:
			if category in row.fill_categories:
				var lat_ok: bool = pos.z >= row.lateral_offset_band.x - 0.01 and pos.z <= row.lateral_offset_band.y + 0.01
				var depth_ok: bool = pos.x >= row.depth_offset_band.x - 0.01
				if lat_ok and depth_ok:
					matched = true
					break
		if not matched:
			print("  FAIL: regiment %d (category '%s') at %s matched no eligible row band" % [i, category, pos])
			ok = false

	_report(ok, "solve() positions")


func _test_fail_soft() -> void:
	print("[TEST 3] fail-soft paths return empty cleanly")
	var army := _make_army()
	var formation: ArmyFormation = load(BASELINE_PATH)
	var ok := true

	if not ArmyFormationSolver.solve(army, null).is_empty():
		print("  FAIL: solve(army, null) should be empty")
		ok = false

	if not ArmyFormationSolver.solve([], formation).is_empty():
		print("  FAIL: solve([], formation) should be empty")
		ok = false

	var empty_formation := ArmyFormation.new()
	empty_formation.formation_name = "Empty"
	if not ArmyFormationSolver.solve(army, empty_formation).is_empty():
		print("  FAIL: solve(army, formation_with_no_rows) should be empty")
		ok = false

	if ArmyFormationSolver.select_formation("no_such_faction_xyz", 0) == null:
		print("  FAIL: select_formation for an unknown faction should still match the empty-whitelist baseline")
		ok = false

	_report(ok, "fail-soft")


func _test_faction_selection() -> void:
	print("[TEST 4] faction whitelist filtering picks the identity formation")
	var ok := true
	var expectations := {
		"human": "Line and Reserve",
		"undead": "Undead Deep Column",
		"horde": "Horde Wide Rush",
		"lizardman": "Lizardman Defensive Block",
		"tegnar": "Tegnar Cavalry Envelopment",
	}
	for faction in expectations:
		var formation: ArmyFormation = ArmyFormationSolver.select_formation(faction, 0)
		var got_name: String = formation.formation_name if formation else "null"
		if got_name != expectations[faction]:
			print("  FAIL: faction '%s' expected '%s' got '%s'" % [faction, expectations[faction], got_name])
			ok = false
	_report(ok, "faction selection")


func _report(ok: bool, label: String) -> void:
	if ok:
		print("  PASS: %s\n" % label)
		tests_passed += 1
	else:
		print("  FAIL: %s\n" % label)
		tests_failed += 1


func _print_report() -> void:
	print("=".repeat(70))
	print("  ARMY FORMATION TEST REPORT")
	print("=".repeat(70))
	print("  Passed: %d" % tests_passed)
	print("  Failed: %d" % tests_failed)
	if tests_failed == 0:
		print("  OVERALL: PASS")
	else:
		print("  OVERALL: FAIL")
	print("=".repeat(70) + "\n")
