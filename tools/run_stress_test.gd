extends SceneTree

## Single entry point for the automated combat harnesses.
##
##   godot --headless --script res://tools/run_stress_test.gd -- --mode=balance
##   godot --headless --script res://tools/run_stress_test.gd -- --mode=battles
##   godot --headless --script res://tools/run_stress_test.gd -- --mode=duel [--rounds=40]
##
## balance  Round-robin every unit against every unit, RUNS_PER_MATCHUP runs
##          each, and write the matchup matrix to tools/stress_test_results.txt.
## battles  Full battles through the real AI, combat, morale and stat systems.
## duel     Isolated 1v1 melee duels on real Regiment nodes, with rally cycles.

const StressTestRunnerScript = preload("res://battle_system/testing/stress_test_runner.gd")
const MeleeDuelRunnerScript = preload("res://battle_system/testing/melee_duel_runner.gd")

const DEFAULT_MODE: String = "balance"
const DEFAULT_DUEL_ROUNDS: int = 40


func _initialize() -> void:
	var args := _parse_args()
	var mode: String = args.get("mode", DEFAULT_MODE)

	match mode:
		"balance":
			_run_balance()
		"battles":
			_run_battles()
		"duel":
			_run_duel(int(args.get("rounds", DEFAULT_DUEL_ROUNDS)))
		_:
			print("Unknown mode '%s'. Expected: balance, battles or duel." % mode)
			quit(1)


func _parse_args() -> Dictionary:
	var parsed: Dictionary = {}
	for arg in OS.get_cmdline_user_args():
		if not arg.begins_with("--"):
			continue
		var body: String = arg.substr(2)
		var split: int = body.find("=")
		if split == -1:
			parsed[body] = true
		else:
			parsed[body.substr(0, split)] = body.substr(split + 1)
	return parsed


func _run_balance() -> void:
	var test := CombatStressTest.new()
	quit(test.run())


func _run_battles() -> void:
	var runner: Node = StressTestRunnerScript.new()
	runner.name = "StressTestRunner"
	root.add_child(runner)
	runner.finished.connect(func() -> void: quit(0))
	runner.start_stress_test()


func _run_duel(rounds: int) -> void:
	var runner: Node = MeleeDuelRunnerScript.new()
	runner.name = "MeleeDuelRunner"
	runner.TOTAL_DUELS = rounds
	runner.quit_when_done = true
	root.add_child(runner)
