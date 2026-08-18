# Measures whether regiments actually FIGHT at scale — built for Caleb's 8/17 playtest
# report: "units not really interacting with each other properly on the larger battle
# scenes." Boots a real battle map in stress mode at several army sizes and records,
# per regiment: time from battle start to first damage event, and every stretch where
# an enemy stands inside engagement reach while neither side lands a hit
# ("adjacent-idle" — the reported defect, made countable).
#
# Runs as a SCENE (autoloads are required, --script mode has none):
#   godot --headless --path . tools/combat_integrity_probe.tscn
#   godot --headless --path . tools/combat_integrity_probe.tscn -- sizes=5,20,40 map=plains_01 time_scale=2
#
# Informational exit: always 0 unless the harness itself breaks. The numbers are the
# product — compare runs before/after a fix, don't gate on a threshold nobody has set.
extends Node

const MAP_DIR := "res://scenes/battle_maps/"
const RUN_SECONDS := 90.0          # measured in scaled (game) seconds per size
const SETTLE_TIMEOUT := 60.0       # terrain gen + deployment + auto-start allowance
const ENGAGE_RANGE := 25.0         # capsule melee reach (8) x2 + closing margin
const IDLE_FLAG_SECONDS := 10.0    # enemy in reach this long with no damage = defect

var _sizes: PackedInt32Array = PackedInt32Array([5, 20, 40])
var _map_name := "plains_01"
var _time_scale := 2.0

# Per-run bookkeeping, reset each size
var _battle_start_msec := 0
var _first_damage: Dictionary = {}     # Regiment -> seconds after battle start
var _damage_events: Dictionary = {}    # Regiment -> count (as attacker or defender)
var _damage_dealt: Dictionary = {}     # Regiment -> total damage dealt
var _deaths: Array[String] = []
var _routs: Array[String] = []
var _charges := 0
var _projectiles := 0
var _idle_streak: Dictionary = {}      # Regiment -> seconds of adjacent-idle so far
var _idle_flagged: Dictionary = {}     # Regiment -> worst adjacent-idle streak seconds
var _last_positions: Dictionary = {}   # Regiment -> position at battle start
var _never_moved: Array[String] = []


func _ready() -> void:
	_parse_args()
	_run_all.call_deferred()


func _parse_args() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=")
		if parts.size() != 2:
			continue
		match parts[0]:
			"sizes":
				var sizes := PackedInt32Array()
				for s in parts[1].split(","):
					sizes.append(int(s))
				if sizes.size() > 0:
					_sizes = sizes
			"map":
				_map_name = parts[1]
			"time_scale":
				_time_scale = maxf(1.0, float(parts[1]))
			"debug":
				# Turns on gated tracing for a run (combat + AI + movement)
				var on: bool = parts[1] == "1"
				DebugFlags.combat = on
				DebugFlags.ai_general = on
				DebugFlags.ai_commander = on
				DebugFlags.movement = on
				DebugFlags.ai_firing = on


func _say(line: String) -> void:
	printerr(line)


func _run_all() -> void:
	Engine.time_scale = _time_scale
	for size in _sizes:
		await _run_size(size)
	Engine.time_scale = 1.0
	_say("\n[PROBE] done")
	get_tree().quit(0)


func _run_size(units_per_side: int) -> void:
	_say("\n===== COMBAT INTEGRITY: %s at %dv%d (%.0fs game time) =====" % [
		_map_name, units_per_side, units_per_side, RUN_SECONDS])

	var path := MAP_DIR + _map_name + ".tscn"
	if not ResourceLoader.exists(path):
		_say("  [PROBE-ERROR] no such map: " + path)
		return
	var scene: Node = (load(path) as PackedScene).instantiate()
	scene.set("stress_test_mode", true)
	scene.set("stress_test_units_per_side", units_per_side)
	scene.set("auto_start_battle", true)
	scene.set("enable_dynamic_weather", false)

	_reset_books()
	_connect_bus()
	add_child(scene)

	var started := await _await_battle_start()
	if not started:
		_say("  [PROBE-ERROR] battle never started within %.0fs — deployment/auto-start broken at this scale" % SETTLE_TIMEOUT)
		_disconnect_bus()
		scene.queue_free()
		await get_tree().process_frame
		return

	_battle_start_msec = Time.get_ticks_msec()
	_snapshot_positions(scene)

	var elapsed := 0.0
	while elapsed < RUN_SECONDS:
		await get_tree().create_timer(1.0).timeout  # scaled by Engine.time_scale
		elapsed += 1.0
		_tick_adjacency(scene)
		if int(elapsed) == 20:
			_diagnostic_snapshot(scene)

	_check_movement(scene)
	_report(units_per_side, scene)

	_disconnect_bus()
	scene.queue_free()
	# Wait until the old battle has FULLY torn down (regiment count hits zero →
	# scope reset fires) before the next size spawns. Interleaving teardown
	# with the next spawn makes the reset wipe the NEW battle's AI registries —
	# a probe artifact real scene changes don't have (2026-08-18).
	var waited := 0.0
	while waited < 10.0 and get_tree().get_nodes_in_group("player_regiments").size() > 0:
		await get_tree().process_frame
		waited += get_process_delta_time()
	await get_tree().physics_frame
	await get_tree().process_frame


func _reset_books() -> void:
	_first_damage.clear()
	_damage_events.clear()
	_damage_dealt.clear()
	_deaths.clear()
	_routs.clear()
	_charges = 0
	_projectiles = 0
	_idle_streak.clear()
	_idle_flagged.clear()
	_last_positions.clear()
	_never_moved.clear()


func _connect_bus() -> void:
	BattleSignals.regiment_attacked.connect(_on_attacked)
	BattleSignals.charge_impact.connect(_on_charge)
	BattleSignals.projectile_fired.connect(_on_projectile)
	BattleSignals.regiment_dead.connect(_on_dead)
	BattleSignals.regiment_routing.connect(_on_routing)


func _disconnect_bus() -> void:
	BattleSignals.regiment_attacked.disconnect(_on_attacked)
	BattleSignals.charge_impact.disconnect(_on_charge)
	BattleSignals.projectile_fired.disconnect(_on_projectile)
	BattleSignals.regiment_dead.disconnect(_on_dead)
	BattleSignals.regiment_routing.disconnect(_on_routing)


func _await_battle_start() -> bool:
	var waited := 0.0
	var started := {"v": false}
	var mark := func() -> void: started.v = true
	BattleSignals.battle_started.connect(mark, CONNECT_ONE_SHOT)
	while not started.v and waited < SETTLE_TIMEOUT:
		await get_tree().create_timer(0.5).timeout
		waited += 0.5
	if BattleSignals.battle_started.is_connected(mark):
		BattleSignals.battle_started.disconnect(mark)
	return started.v


func _seconds_since_start() -> float:
	return float(Time.get_ticks_msec() - _battle_start_msec) / 1000.0 * _time_scale


func _on_attacked(attacker: Regiment, defender: Regiment, damage: int) -> void:
	for reg in [attacker, defender]:
		if is_instance_valid(reg) and not _first_damage.has(reg):
			_first_damage[reg] = _seconds_since_start()
		if is_instance_valid(reg):
			_damage_events[reg] = _damage_events.get(reg, 0) + 1
			_idle_streak[reg] = 0.0
	if is_instance_valid(attacker):
		_damage_dealt[attacker] = _damage_dealt.get(attacker, 0) + damage


func _on_charge(_charger: Regiment, _target: Regiment, _braced: bool) -> void:
	_charges += 1


func _on_projectile(from: Regiment, _target: Regiment) -> void:
	_projectiles += 1
	if is_instance_valid(from):
		_idle_streak[from] = 0.0
		if not _first_damage.has(from):
			_first_damage[from] = _seconds_since_start()


func _on_dead(regiment: Regiment) -> void:
	if is_instance_valid(regiment):
		_deaths.append(_name_of(regiment))


func _on_routing(regiment: Regiment) -> void:
	if is_instance_valid(regiment):
		_routs.append(_name_of(regiment))


func _name_of(reg: Regiment) -> String:
	if reg.data != null and reg.data.regiment_name != "":
		return "%s(%s)" % [reg.name, reg.data.regiment_name]
	return String(reg.name)


func _live_regiments(scene: Node) -> Array[Regiment]:
	var out: Array[Regiment] = []
	for child in scene.get_children():
		if child is Regiment and is_instance_valid(child):
			out.append(child)
	return out


func _snapshot_positions(scene: Node) -> void:
	for reg in _live_regiments(scene):
		_last_positions[reg] = reg.global_position


## Once per (scaled) second: any regiment with a living enemy inside ENGAGE_RANGE that
## has produced zero damage events grows an idle streak. Streaks past IDLE_FLAG_SECONDS
## are the reported defect, counted with their worst duration.
func _tick_adjacency(scene: Node) -> void:
	var regs := _live_regiments(scene)
	for reg in regs:
		var nearest := INF
		for other in regs:
			if other == reg or other.is_player_controlled == reg.is_player_controlled:
				continue
			nearest = minf(nearest, reg.global_position.distance_to(other.global_position))
		if nearest <= ENGAGE_RANGE:
			_idle_streak[reg] = _idle_streak.get(reg, 0.0) + 1.0
			if _idle_streak[reg] >= IDLE_FLAG_SECONDS:
				_idle_flagged[reg] = maxf(_idle_flagged.get(reg, 0.0), _idle_streak[reg])
		else:
			_idle_streak[reg] = 0.0


## One mid-run snapshot of the AI plumbing, for diagnosing dead battles.
func _diagnostic_snapshot(scene: Node) -> void:
	_say("  [DIAG t=20] commanders=%d generals=%d ai_enabled=%s processing=%s" % [
		AIAutoload._commander_ais.size(), AIAutoload._general_ais.size(),
		AIAutoload.is_ai_enabled, AIAutoload.is_processing()])
	var world_map: RID = get_tree().root.world_3d.navigation_map
	_say("  [DIAG-MAP] rvo_agents=%d regions=%d" % [
		NavigationServer3D.map_get_agents(world_map).size(),
		NavigationServer3D.map_get_regions(world_map).size()])
	# GROUNDING (his top bug): worst soldier-feet-to-ground gap across sampled
	# regiments. Feet = instance world Y - half sprite height. Target < 0.5m.
	var worst_gap := 0.0
	var worst_reg := ""
	var terrain_node: Node = scene.get_node_or_null("BattleTerrain")
	var terrain: Node = terrain_node.get_node_or_null("BiomeTerrain") if terrain_node else null
	if terrain == null and terrain_node:
		for child in terrain_node.get_children():
			if child.has_method("get_height_at"):
				terrain = child
				break
	if terrain:
		var snap_armed := 0
		var snap_total := 0
		for reg in _live_regiments(scene):
			var overlay: Node = reg.get("sprite_overlay")
			if overlay == null or overlay.get("_soldier_positions") == null:
				continue
			snap_total += 1
			if overlay.get("_ground_snap_armed") == true:
				snap_armed += 1
			var positions: Array = overlay._soldier_positions
			var alive: PackedFloat32Array = overlay._soldier_alive
			var half_h: float = overlay.sprite_scale.y * 0.5
			for i in mini(positions.size(), alive.size()):
				if alive[i] < 0.5:
					continue
				var world: Vector3 = overlay.global_transform * positions[i]
				var gap: float = absf((world.y - half_h) - terrain.get_height_at(world))
				if gap > worst_gap:
					worst_gap = gap
					worst_reg = _name_of(reg)
		# With the GPU snap armed the vertex shader replaces Y with the exact
		# get_height_at() surface, so the VISUAL gap is 0 by construction; the
		# CPU number then only measures the sim-side bookkeeping.
		# OBSTACLE DEFORMATION: how many formations are currently bending men
		# around world objects, and the largest push in metres. Zero on open
		# maps is correct; zero on a map WITH buildings means the feature is
		# not reaching the men.
		var deforming := 0
		var worst_push := 0.0
		for reg in _live_regiments(scene):
			var ov: Node = reg.get("sprite_overlay")
			if ov == null or ov.get("_soldier_push") == null:
				continue
			var pushes: PackedVector3Array = ov._soldier_push
			var any := false
			for p in pushes:
				var mag: float = p.length()
				if mag > 0.01:
					any = true
				if mag > worst_push:
					worst_push = mag
			if any:
				deforming += 1
		if deforming > 0:
			_say("  [DIAG-OBSTACLE] %d formation(s) deforming around world objects, max push %.2fm" % [
				deforming, worst_push])

		if snap_armed == snap_total and snap_total > 0:
			_say("  [DIAG-GROUND] GPU snap armed on %d/%d formations — visual gap 0 by construction (cpu sim gap %.2fm, %s)" % [
				snap_armed, snap_total, worst_gap, worst_reg])
		else:
			_say("  [DIAG-GROUND] worst soldier-feet gap = %.2fm (%s)  [target < 0.5] (GPU snap %d/%d)" % [
				worst_gap, worst_reg, snap_armed, snap_total])

	var regs := _live_regiments(scene)
	for i in mini(3, regs.size()):
		var reg := regs[i]
		var moved: float = reg.global_position.distance_to(_last_positions.get(reg, reg.global_position))
		_say("  [DIAG] %s state=%s order=%d ai=%s moved=%.1fm" % [
			_name_of(reg), _state_name(reg), reg.current_order,
			"yes" if reg.ai_controller else "NO", moved])
		var lead: Node = reg.leader
		if lead and lead.nav_agent:
			var map_rid: RID = lead.nav_agent.get_navigation_map()
			_say("  [DIAG-NAV] iter=%d closest=%s tgt=%s fin=%s vel=%s avoid=%s" % [
				NavigationServer3D.map_get_iteration_id(map_rid),
				str(NavigationServer3D.map_get_closest_point(map_rid, reg.global_position).round()),
				str(lead.nav_agent.target_position.round()),
				str(lead.nav_agent.is_navigation_finished()),
				str(lead.current_velocity.round()),
				str(lead.nav_agent.avoidance_enabled)])


func _check_movement(scene: Node) -> void:
	for reg in _live_regiments(scene):
		if _last_positions.has(reg):
			if reg.global_position.distance_to(_last_positions[reg]) < 2.0 \
					and not _damage_events.has(reg):
				_never_moved.append(_name_of(reg))


func _report(units_per_side: int, scene: Node) -> void:
	var regs := _live_regiments(scene)
	var engaged := _first_damage.size()
	var latencies: Array[float] = []
	for reg in _first_damage:
		latencies.append(_first_damage[reg])
	latencies.sort()
	var median := latencies[latencies.size() / 2] if latencies.size() > 0 else -1.0

	_say("  regiments alive at end: %d | ever-engaged: %d | deaths: %d | routs: %d" % [
		regs.size(), engaged, _deaths.size(), _routs.size()])
	_say("  damage events: %d | projectiles: %d | charges: %d | median first-engagement: %.1fs" % [
		_total_damage_events(), _projectiles, _charges, median])

	# Split the adjacent-idle roll by state. A ROUTING regiment standing near an
	# enemy and dealing no damage is CORRECT — it is fleeing, not fighting — and
	# counting those buried the real signal in noise. A regiment sitting in
	# ENGAGING with zero damage is the actual defect: it believes it is locked
	# in melee and nothing is resolving.
	if _idle_flagged.size() > 0:
		var engaged_idle: Array = []
		var other_idle: Array = []
		for reg in _idle_flagged:
			if not is_instance_valid(reg):
				continue
			if _state_name(reg) == "ROUTING":
				continue  # fleeing by design, not a defect
			if _state_name(reg) == "ENGAGING":
				engaged_idle.append(reg)
			else:
				other_idle.append(reg)

		if engaged_idle.size() > 0:
			_say("  [DEFECT] ENGAGING but dealing zero damage (%d) — melee registered but not resolving:" % engaged_idle.size())
			for reg in engaged_idle:
				_say("    - %s  worst streak %.0fs" % [_name_of(reg), _idle_flagged[reg]])
		if other_idle.size() > 0:
			_say("  [INFO] closing/idle near enemy >=%.0fs (not yet engaged): %d" % [
				IDLE_FLAG_SECONDS, other_idle.size()])
			for reg in other_idle:
				_say("    - %s  worst streak %.0fs  state=%s" % [
					_name_of(reg), _idle_flagged[reg], _state_name(reg)])
		if engaged_idle.is_empty() and other_idle.is_empty():
			_say("  adjacent-idle regiments: 0 (routers excluded)")
	else:
		_say("  adjacent-idle regiments: 0")

	# STATE/REGISTRY DESYNC: regiments that think they are ENGAGING while the
	# CombatManager has no melee for them. This is the shape a "standing around
	# doing nothing" unit actually takes, and it is invisible from the outside.
	var desynced: Array = []
	for reg in _live_regiments(scene):
		if _state_name(reg) != "ENGAGING":
			continue
		var found := false
		for m in CombatManager.active_melees:
			if not (m is Dictionary) or m.is_empty():
				continue
			if m.get("attacker") == reg or m.get("defender") == reg:
				found = true
				break
		if not found:
			desynced.append(reg)
	if desynced.size() > 0:
		_say("  [DEFECT] ENGAGING with NO melee entry (%d) — state/registry desync:" % desynced.size())
		for reg in desynced:
			_say("    - %s" % _name_of(reg))
	else:
		_say("  engaging/melee-registry desync: 0")

	if _never_moved.size() > 0:
		_say("  [DEFECT] never moved AND never fought (%d): %s" % [
			_never_moved.size(), ", ".join(_never_moved)])

	var silent: Array[String] = []
	for reg in regs:
		if not _damage_events.has(reg):
			silent.append(_name_of(reg))
	if silent.size() > 0:
		_say("  regiments with ZERO damage events all run (%d/%d): %s" % [
			silent.size(), regs.size() + _deaths.size(), ", ".join(silent)])


func _total_damage_events() -> int:
	var total := 0
	for reg in _damage_events:
		total += _damage_events[reg]
	return total / 2  # each event counted for attacker and defender


func _state_name(reg: Regiment) -> String:
	var keys: Array = Regiment.State.keys()
	var idx: int = int(reg.state)
	if idx >= 0 and idx < keys.size():
		return String(keys[idx])
	return str(idx)
