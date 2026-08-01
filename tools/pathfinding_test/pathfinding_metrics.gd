## Pathfinding Metrics Collection and Export
## Tracks stuck units, completion times, collision events, FPS.
## Can export results to JSON for analysis.
extends Node

# Metrics data
var stuck_count: int = 0
var stuck_events: Array[Dictionary] = []  # { time, unit_name, position, duration }
var completion_times: Array[float] = []
var collision_events_per_second: float = 0.0
var formation_cohesion: float = 100.0  # Percentage
var current_fps: float = 60.0

# Internal tracking
var _collision_event_count: int = 0
var _collision_sample_time: float = 0.0
var _test_start_time: float = 0.0
var _test_name: String = ""
var _units_at_start: int = 0
var _units_completed: int = 0

# Test results storage
var test_results: Array[Dictionary] = []


func _process(delta: float) -> void:
	_update_fps(delta)
	_update_stuck_count()
	_update_collision_rate(delta)
	_update_formation_cohesion()


func _update_fps(delta: float) -> void:
	if delta > 0:
		current_fps = 1.0 / delta


func _update_stuck_count() -> void:
	stuck_count = 0
	var units := get_tree().get_nodes_in_group("all_regiments")

	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue

		if unit.leader._stuck_time > 1.5:
			stuck_count += 1

			# Log stuck event if not already logged recently
			var already_logged := false
			for event in stuck_events:
				if event["unit_name"] == unit.name and Time.get_ticks_msec() / 1000.0 - event["time"] < 3.0:
					already_logged = true
					break

			if not already_logged:
				stuck_events.append({
					"time": Time.get_ticks_msec() / 1000.0,
					"unit_name": unit.name,
					"position": unit.global_position,
					"duration": unit.leader._stuck_time
				})


func _update_collision_rate(delta: float) -> void:
	_collision_sample_time += delta
	if _collision_sample_time >= 1.0:
		collision_events_per_second = _collision_event_count / _collision_sample_time
		_collision_event_count = 0
		_collision_sample_time = 0.0


func _update_formation_cohesion() -> void:
	# Calculate how well units maintain formation
	# Uses standard deviation of distances from centroid
	var units := get_tree().get_nodes_in_group("all_regiments")
	var positions: Array[Vector3] = []

	for node in units:
		var unit := node as Regiment
		if not is_instance_valid(unit) or unit.state == Regiment.State.DEAD:
			continue
		positions.append(unit.global_position)

	if positions.size() < 2:
		formation_cohesion = 100.0
		return

	# Calculate centroid
	var centroid := Vector3.ZERO
	for pos in positions:
		centroid += pos
	centroid /= positions.size()

	# Calculate average distance from centroid
	var avg_distance := 0.0
	for pos in positions:
		avg_distance += pos.distance_to(centroid)
	avg_distance /= positions.size()

	# Calculate variance
	var variance := 0.0
	for pos in positions:
		var diff := pos.distance_to(centroid) - avg_distance
		variance += diff * diff
	variance /= positions.size()

	# Standard deviation as cohesion metric (lower = better cohesion)
	var std_dev := sqrt(variance)

	# Convert to percentage (0 std_dev = 100% cohesion, 20+ std_dev = 0%)
	formation_cohesion = clampf(100.0 - std_dev * 5.0, 0.0, 100.0)


func record_collision_event() -> void:
	_collision_event_count += 1


func start_test(test_name: String, unit_count: int) -> void:
	_test_name = test_name
	_test_start_time = Time.get_ticks_msec() / 1000.0
	_units_at_start = unit_count
	_units_completed = 0
	stuck_events.clear()


func record_unit_completed() -> void:
	_units_completed += 1

	# Check if all units completed
	if _units_completed >= _units_at_start:
		var duration := Time.get_ticks_msec() / 1000.0 - _test_start_time
		completion_times.append(duration)
		_save_test_result()


func _save_test_result() -> void:
	var result := {
		"test_name": _test_name,
		"duration": Time.get_ticks_msec() / 1000.0 - _test_start_time,
		"units": _units_at_start,
		"stuck_count": stuck_count,
		"stuck_events": stuck_events.duplicate(),
		"avg_fps": current_fps,
		"formation_cohesion": formation_cohesion,
		"collision_rate": collision_events_per_second
	}
	test_results.append(result)


func get_average_completion_time() -> float:
	if completion_times.is_empty():
		return 0.0
	var total := 0.0
	for t in completion_times:
		total += t
	return total / completion_times.size()


func reset_metrics() -> void:
	stuck_count = 0
	stuck_events.clear()
	completion_times.clear()
	collision_events_per_second = 0.0
	formation_cohesion = 100.0
	_collision_event_count = 0
	_collision_sample_time = 0.0


func export_results(filepath: String = "") -> void:
	if filepath.is_empty():
		filepath = "user://pathfinding_test_results_%d.json" % Time.get_ticks_msec()

	var data := {
		"timestamp": Time.get_datetime_string_from_system(),
		"results": test_results,
		"summary": {
			"total_tests": test_results.size(),
			"avg_completion_time": get_average_completion_time(),
			"total_stuck_events": stuck_events.size()
		}
	}

	var file := FileAccess.open(filepath, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(data, "  "))
		file.close()
		print("[Metrics] Results exported to: %s" % filepath)
	else:
		push_error("[Metrics] Failed to export results to: %s" % filepath)


func get_summary_text() -> String:
	return """Pathfinding Metrics:
  FPS: %.1f
  Stuck Units: %d
  Collision/sec: %.1f
  Cohesion: %.1f%%
  Avg Completion: %.2fs
  Tests Run: %d""" % [
		current_fps,
		stuck_count,
		collision_events_per_second,
		formation_cohesion,
		get_average_completion_time(),
		test_results.size()
	]
