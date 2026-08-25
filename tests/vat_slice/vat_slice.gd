extends Node3D

## D1 vertical slice (production/war_room/d1_renderer_decree_2026-08-24.md §VIII
## phase 3 / analysis/d1_godot_specialist.md §7). One 40-man Formation3D
## regiment cycling idle -> march -> reform -> attack -> kill-with-corpse-
## handoff -> hold, with a stress toggle up to ~3,000 men and an on-screen
## GPU/script frame-time readout. Must open and idle with zero VAT/GLB files
## on disk: falls back to VatLibrary.make_synthetic() and the placeholder box
## mesh behind a visible label, never crashes, never spams errors.
##
## Real content landed (2026-08-25): human_vat + spearman_t2.glb are on disk,
## and COLOR_0 was verified to survive Godot's glTF import (see
## tests/vat_slice/test_color0_import.gd). The main regiment now renders the
## REAL merged GLB mesh + its own embedded atlas when spearman_t2.glb is
## present, still falling back to the synthetic VAT + placeholder box when
## it's not — both paths stay live so the slice keeps proving itself with
## zero content, not just looking better once content exists.

const Formation3DScript = preload("res://battle_system/rendering/formation_3d.gd")
const CorpseField3DScript = preload("res://battle_system/rendering/corpse_field_3d.gd")
const VatLibraryScript = preload("res://battle_system/rendering/vat_library.gd")
const FlatTestTerrainScript = preload("res://tests/vat_slice/flat_test_terrain.gd")
const FormationTypeScript = preload("res://battle_system/data/formation_type.gd")
const BattleCameraScript = preload("res://camera/battle_camera.gd")

const SPEARMAN_GLB_PATH := "res://assets/models/units/export/human/spearman_t2.glb"
const KNIGHT_GLB_PATH := "res://assets/models/units/export/human/knight_t4.glb"
const CAVALRY_RACE_LABEL := "human_cavalry"
const CAVALRY_FAMILY := "cav"

## The race this slice loads. human_vat.bin/.json are on disk (2026-08-25) so
## this now loads the REAL 41-clip manifest; the SYNTHETIC fallback still
## covers any race without a delivered VAT (or if this export var is pointed
## at one that hasn't landed yet).
@export var race_name: String = "human"

## Weapon family passed to Formation3D.setup() -> VatLibrary.resolve_verb().
## "sword" matches the synthetic manifest's HE_sword_* clips (see
## VatLibrary.make_synthetic()'s header comment) so this slice proves the
## naming ruling's resolution order end to end even with zero GLB/VAT files
## on disk: HE_sword_idle/_walk/_attack/_death(2) resolve by suffix-segment +
## family preference, and the bare "walk" clip proves exact-match still wins.
@export var clip_family: String = "sword"

@export var main_regiment_size: int = 40
@export var cavalry_regiment_size: int = 20
@export var stress_formation_count: int = 75
@export var stress_formation_size: int = 40   # 75 x 40 = 3,000 (specialist §7)
@export var kill_batch_size: int = 2
@export var kill_interval_sec: float = 1.0
@export var phase_duration_sec: float = 8.0

enum Phase { IDLE, MARCH, REFORM, ATTACK, KILLING, HOLD }
const PHASE_NAMES: Dictionary = {
	Phase.IDLE: "idle", Phase.MARCH: "march", Phase.REFORM: "reform (WEDGE)",
	Phase.ATTACK: "attack", Phase.KILLING: "killing", Phase.HOLD: "hold",
}

var _vat: VatLibraryScript = null
var _vat_status_line: String = ""
var _forward_plus_ok: bool = true

var _corpse_field: CorpseField3DScript = null
var _terrain: FlatTestTerrainScript = null

var _main_formation: Formation3DScript = null
var _stress_formations: Array = []
var _stress_active: bool = false
var _t_key_was_down: bool = false

## Togglable second regiment (knight_t4.glb + human_cavalry VAT + family
## "cav") — built ONLY once, since COLOR_0 survives import for the delivered
## GLBs (verified: tests/vat_slice/test_color0_import.gd). _cavalry_vat loads
## lazily on first toggle so an unused toggle costs nothing.
var _cavalry_vat: VatLibraryScript = null
var _cavalry_formation: Formation3DScript = null
var _cavalry_active: bool = false
var _cavalry_unavailable_reason: String = ""
var _c_key_was_down: bool = false

var _phase: Phase = Phase.IDLE
var _phase_time: float = 0.0
var _kill_timer: float = 0.0

var _hud: Label = null
var _frame_times_ms: PackedFloat32Array = PackedFloat32Array()
const FRAME_SAMPLE_CAP: int = 240
var _hud_refresh_timer: float = 0.0


func _ready() -> void:
	_check_forward_plus()
	_build_environment()
	_build_terrain()
	_build_corpse_field()
	_load_or_synthesize_vat()
	_build_hud()
	_spawn_main_formation()

	var vp := get_viewport()
	RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)


func _check_forward_plus() -> void:
	var method: String = RenderingServer.get_current_rendering_method()
	_forward_plus_ok = method == "forward_plus"
	if not _forward_plus_ok:
		push_error("vat_slice: rendering method is '%s' — this scene is INVALID under Compatibility (decree §I.4: INSTANCE_CUSTOM float32 is a Forward+ guarantee, godotengine#96503)." % method)


func _build_environment() -> void:
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-55.0, -35.0, 0.0)
	light.shadow_enabled = true
	add_child(light)

	var camera := BattleCameraScript.new()
	camera.position = Vector3(0.0, 30.0, 20.0)
	camera.current = true
	add_child(camera)


func _build_terrain() -> void:
	_terrain = FlatTestTerrainScript.new()
	add_child(_terrain)


## CorpseField3D is a project.godot autoload; use it when present so the slice
## exercises the same node the battle scene does, and stand one up only when
## running against a project that has not registered it.
func _build_corpse_field() -> void:
	var existing := get_tree().root.get_node_or_null("CorpseField3D")
	if existing != null:
		_corpse_field = existing
		return
	_corpse_field = CorpseField3DScript.new()
	_corpse_field.name = "CorpseField3D"
	get_tree().root.add_child(_corpse_field)


func _load_or_synthesize_vat() -> void:
	var vat := VatLibraryScript.new()
	if vat.load_race(race_name):
		_vat = vat
		_vat_status_line = "VAT: race '%s' loaded from disk" % race_name
		return

	var synth: Dictionary = VatLibraryScript.make_synthetic(3, 30)
	if not vat.load_from_data(synth["bin"], synth["manifest"]):
		push_error("vat_slice: make_synthetic() produced data VatLibrary couldn't load — this is a real bug, not a missing-content state")
		_vat = null
		_vat_status_line = "VAT: FAILED (see error log)"
		return
	vat.race = race_name
	_vat = vat
	_vat_status_line = ("VAT: awaiting delivery for race '%s' — using SYNTHETIC fallback " +
		"(identity bones + sine bob, idle/walk/attack/death clips)") % race_name


func _spawn_main_formation() -> void:
	var model_path: String = SPEARMAN_GLB_PATH if ResourceLoader.exists(SPEARMAN_GLB_PATH) else ""
	_main_formation = _make_formation(main_regiment_size, model_path)
	_main_formation.position = Vector3.ZERO
	add_child(_main_formation)


## `model_path` empty (the default) or pointing at a missing file both land
## on Formation3D's own placeholder-box fallback — this function never
## decides that itself, it just passes through what it was given.
func _make_formation(count: int, model_path: String = "") -> Formation3DScript:
	var f: Formation3DScript = Formation3DScript.new()
	f.max_soldiers = count
	f.rows = ceili(sqrt(float(count)))
	f.spacing = 1.2
	f.height_offset = 0.0
	f.faction_color = Color(0.8, 0.2, 0.2)
	# setup() before add_child(): resolves the real GLB mesh (+ its embedded
	# atlas, pulled out and fed to the shader) when model_path exists on disk,
	# else the placeholder box — _ready()'s spawn_formation() runs after.
	f.setup(model_path, _vat, clip_family)
	return f


func _poll_cavalry_toggle() -> void:
	var down: bool = Input.is_physical_key_pressed(KEY_C)
	if down and not _c_key_was_down:
		_toggle_cavalry()
	_c_key_was_down = down


func _toggle_cavalry() -> void:
	if _main_formation == null or not _main_formation.mesh_has_color0:
		_cavalry_unavailable_reason = "main regiment's mesh has no COLOR_0 -- cavalry demo withheld"
		return
	_cavalry_active = not _cavalry_active
	if _cavalry_active:
		_spawn_cavalry_formation()
	else:
		_despawn_cavalry_formation()


## human_cavalry VAT + knight_t4.glb, family "cav" — the naming ruling's
## renamed <RACE>_cav_<verb> clips are what make this resolvable at all (the
## first delivery's bare "Charge"/"Death"/... PascalCase names never would
## have). Falls back to the placeholder box if knight_t4.glb is missing, and
## to a disabled toggle (no formation spawned) if the VAT itself isn't on disk.
func _spawn_cavalry_formation() -> void:
	if _cavalry_vat == null:
		var vat := VatLibraryScript.new()
		if not vat.load_race(CAVALRY_RACE_LABEL):
			_cavalry_unavailable_reason = "human_cavalry VAT not on disk"
			_cavalry_active = false
			return
		_cavalry_vat = vat

	var model_path: String = KNIGHT_GLB_PATH if ResourceLoader.exists(KNIGHT_GLB_PATH) else ""
	var f := Formation3DScript.new()
	f.max_soldiers = cavalry_regiment_size
	f.rows = ceili(sqrt(float(cavalry_regiment_size)))
	f.spacing = 2.2  # cavalry needs more room per man than infantry
	f.height_offset = 0.0
	f.faction_color = Color(0.2, 0.3, 0.85)
	f.setup(model_path, _cavalry_vat, CAVALRY_FAMILY)
	f.position = Vector3(main_regiment_size * 0.3 + 15.0, 0.0, 0.0)  # beside the main regiment
	add_child(f)
	_cavalry_formation = f
	_cavalry_unavailable_reason = ""


func _despawn_cavalry_formation() -> void:
	if _cavalry_formation != null and is_instance_valid(_cavalry_formation):
		_cavalry_formation.queue_free()
	_cavalry_formation = null


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	_hud = Label.new()
	_hud.position = Vector2(12, 12)
	_hud.add_theme_font_size_override("font_size", 14)
	layer.add_child(_hud)


func _process(delta: float) -> void:
	_advance_phase(delta)
	_poll_stress_toggle()
	_poll_cavalry_toggle()
	_record_frame_time(delta)

	_hud_refresh_timer += delta
	if _hud_refresh_timer >= 0.25:
		_hud_refresh_timer = 0.0
		_refresh_hud()


func _advance_phase(delta: float) -> void:
	_phase_time += delta
	match _phase:
		Phase.IDLE:
			if _phase_time >= phase_duration_sec:
				_enter_phase(Phase.MARCH)
		Phase.MARCH:
			_main_formation.position += Vector3(0.0, 0.0, -1.5) * delta
			for formation in _stress_formations:
				formation.position += Vector3(0.0, 0.0, -1.5) * delta
			if _phase_time >= phase_duration_sec:
				_enter_phase(Phase.REFORM)
		Phase.REFORM:
			if _phase_time >= phase_duration_sec:
				_enter_phase(Phase.ATTACK)
		Phase.ATTACK:
			if _phase_time >= phase_duration_sec:
				_enter_phase(Phase.KILLING)
		Phase.KILLING:
			_kill_timer += delta
			if _kill_timer >= kill_interval_sec:
				_kill_timer = 0.0
				if _main_formation.alive_count > 0:
					_main_formation.kill_soldiers(kill_batch_size)
			if _phase_time >= phase_duration_sec:
				_enter_phase(Phase.HOLD)
		Phase.HOLD:
			if _phase_time >= phase_duration_sec:
				# Loop: repopulate survivors, corpses already handed off stay
				# in CorpseField3D — each loop grows the corpse count toward
				# the cap, which is the point of leaving this running.
				_main_formation.spawn_formation(main_regiment_size)
				_enter_phase(Phase.IDLE)


func _enter_phase(next: Phase) -> void:
	_phase = next
	_phase_time = 0.0
	match next:
		Phase.IDLE:
			_main_formation.play_animation_all("idle")
		Phase.MARCH:
			_main_formation.play_animation_all("walk")
		Phase.REFORM:
			_main_formation.set_formation_type(FormationTypeScript.Type.WEDGE, true)
		Phase.ATTACK:
			_main_formation.play_animation_staggered("attack", 0.02)
		Phase.KILLING:
			pass
		Phase.HOLD:
			_main_formation.play_animation_all("idle")


func _poll_stress_toggle() -> void:
	var down: bool = Input.is_physical_key_pressed(KEY_T)
	if down and not _t_key_was_down:
		_toggle_stress()
	_t_key_was_down = down


func _toggle_stress() -> void:
	_stress_active = not _stress_active
	if _stress_active:
		_spawn_stress_formations()
	else:
		_despawn_stress_formations()


func _spawn_stress_formations() -> void:
	var per_row: int = ceili(sqrt(float(stress_formation_count)))
	var grid_spacing: float = 8.0
	for i in stress_formation_count:
		var f := _make_formation(stress_formation_size)
		var row: int = i / per_row
		var col: int = i % per_row
		f.position = Vector3(
			(float(col) - float(per_row) * 0.5) * grid_spacing,
			0.0,
			(float(row) - float(per_row) * 0.5) * grid_spacing - 15.0)
		add_child(f)
		_stress_formations.append(f)


func _despawn_stress_formations() -> void:
	for formation in _stress_formations:
		if is_instance_valid(formation):
			formation.queue_free()
	_stress_formations.clear()


func _record_frame_time(delta: float) -> void:
	_frame_times_ms.append(delta * 1000.0)
	if _frame_times_ms.size() > FRAME_SAMPLE_CAP:
		_frame_times_ms.remove_at(0)


func _p95_frame_time_ms() -> float:
	if _frame_times_ms.is_empty():
		return 0.0
	var sorted: PackedFloat32Array = _frame_times_ms.duplicate()
	sorted.sort()
	var idx: int = clampi(int(float(sorted.size()) * 0.95), 0, sorted.size() - 1)
	return sorted[idx]


func _refresh_hud() -> void:
	if _hud == null:
		return

	var vp := get_viewport()
	var cpu_ms: float = RenderingServer.viewport_get_measured_render_time_cpu(vp.get_viewport_rid())
	var gpu_ms: float = RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())
	var draw_calls: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)

	var total_men: int = (_main_formation.alive_count if _main_formation else 0)
	for formation in _stress_formations:
		if is_instance_valid(formation):
			total_men += formation.alive_count

	var lines: PackedStringArray = PackedStringArray()
	lines.append("Forward+: %s" % ("OK" if _forward_plus_ok else "INVALID — scene requires Forward+"))
	lines.append(_vat_status_line)
	if _main_formation != null:
		lines.append("Mesh: %s   COLOR_0: %s" % [
			_main_formation.mesh_source_label,
			"present" if _main_formation.mesh_has_color0 else "MISSING (unposed! contract break)"])
	lines.append("Phase: %s (%.1fs)" % [PHASE_NAMES.get(_phase, "?"), _phase_time])
	lines.append("Alive men: %d   Corpses: %d (pools: %d)" % [
		total_men,
		_corpse_field.get_total_corpse_count() if _corpse_field else 0,
		_corpse_field.get_pool_count() if _corpse_field else 0,
	])
	lines.append("Stress [T to toggle]: %s (%d formations x %d men)" % [
		"ON" if _stress_active else "OFF", stress_formation_count, stress_formation_size])
	if _cavalry_active and _cavalry_formation != null:
		lines.append("Cavalry [C to toggle]: ON — %s, VAT '%s' family '%s' (%d men)" % [
			_cavalry_formation.mesh_source_label, CAVALRY_RACE_LABEL, CAVALRY_FAMILY, cavalry_regiment_size])
	elif _cavalry_unavailable_reason != "":
		lines.append("Cavalry [C to toggle]: unavailable — %s" % _cavalry_unavailable_reason)
	else:
		lines.append("Cavalry [C to toggle]: OFF (knight_t4.glb + human_cavalry VAT, family 'cav')")
	if _vat != null and _vat.is_loaded():
		lines.append("Resolver: walk -> '%s'   death -> %s" % [
			_vat.resolve_verb("walk", clip_family), _vat.clips_for_verb("death", clip_family)])
	lines.append("CPU frame render: %.2f ms   GPU: %.2f ms   Draw calls: %d" % [cpu_ms, gpu_ms, draw_calls])
	lines.append("Script _process p95 (last %ds): %.2f ms" % [
		int(float(FRAME_SAMPLE_CAP) / 60.0), _p95_frame_time_ms()])

	_hud.text = "\n".join(lines)
