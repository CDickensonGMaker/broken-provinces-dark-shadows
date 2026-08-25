class_name Formation3D
extends Node3D

## MultiMesh 3D soldier crowd — the VAT-driven replacement for SpriteFormation
## (production/war_room/d1_renderer_decree_2026-08-24.md, analysis/d1_godot_specialist.md).
## Public surface is duck-type-identical to battle_system/units/sprite_formation.gd
## everywhere a 3D crowd can mean the same thing: slot grid, cohesion/tolerance,
## rally reformation, obstacle push, GPU ground snap, artillery crew arcs, kill/
## consolidate/front-rank reassignment, dramatic scatter all port with the same
## method names and behaviour (decree §V.1, §6.1).
##
## NOT ported — sprite-only concepts with no 3D meaning, per decree §I.7/§6.1
## ("the entire camera-relative 8-direction sprite system... is deleted, not
## ported"). Flagged here rather than silently dropped:
##   atlas                    -> replaced by setup(model_path, vat, family)
##   sprite_scale              -> mesh carries its own authored world scale
##   sprite_front_direction    -> facing is root yaw only, no atlas row remap
##   set_facing_direction/angle -> still present, but ONLY rotate the node now;
##                                 no per-direction sprite-frame side effect
##   debug_set_direction        -> no direction index exists to set
##   get_current_direction_index -> no direction index exists to read (its only
##                                 caller, scenes/unit_zoo_controller.gd, is a
##                                 dev tool outside this migration wave)
## direction_from_vector-equivalent facing helper (decree §V.2), for
## combat_manager.gd:102 / combat_audio.gd:166 to re-point to in a LATER wave —
## NOT wired into either caller this wave: see get_facing_direction_index().

const TerrainHelperScript = preload("res://battle_system/terrain/terrain_helper.gd")
const WorldCompassScript = preload("res://battle_system/data/world_compass.gd")
const FormationTypeScript = preload("res://battle_system/data/formation_type.gd")
const VatLibraryScript = preload("res://battle_system/rendering/vat_library.gd")
const CrowdShader: Shader = preload("res://assets/shaders/vat_crowd.gdshader")

## pelvis_yaw_deg is baked in EXPORT SPACE: degrees, +CCW around +Z, first
## frame vs rest facing. glTF's +Z-up/-Y-forward -> Godot's +Y-up/-Z-forward
## conversion carries that rotation through as a yaw around Godot's +Y axis;
## this sign is what maps "the pelvis was baked CCW by N degrees" onto "spin
## the instance basis by this many radians to counter it."
## SIGN IS BENCH-VERIFIED-PENDING: headless has no way to see the render.
## Caleb's next visual look either confirms this or flips this one constant —
## nothing else in the counter-rotation math should need to change either way.
const PELVIS_YAW_SIGN: float = -1.0

signal formation_ready
signal soldiers_updated(count: int)
signal cohesion_changed(cohesion: float)
signal tolerance_mode_changed(mode: int)

## Maximum number of soldiers in formation.
@export var max_soldiers: int = 100

## Grid layout (defaults, overridden by formation type).
@export var rows: int = 10
@export var spacing: float = 1.2
@export var row_offset: float = 0.3  # Stagger rows for natural look

## Height offset above ground. Mesh origin is already at the feet (export
## convention, GLB_EXPORT_HANDOFF §2.7) so this stays 0 unless a unit flies —
## same law as SpriteFormation.height_offset, ported verbatim.
@export var height_offset: float = 0.0

## Faction color tint — drives the shader's team_tint uniform (a per-regiment
## material uniform, not per-instance data; decree §I.4).
@export var faction_color: Color = Color.WHITE

## One-time per-man basis yaw jitter so ranks don't read as lathed clones
## (specialist §1.3). Applied once at spawn, not per frame.
@export var yaw_jitter_degrees: float = 4.0

## Parent regiment reference for formation changes.
var _parent_regiment: Node = null

var _vat: VatLibraryScript = null
var _model_path: String = ""

## Weapon family for VatLibrary.resolve_verb()/clips_for_verb() lookups (e.g.
## "sword", "shoulder", "sabre") — set via setup()'s optional `family` arg.
## Empty means "no family preference," which still resolves fine as long as
## the race only ships one weapon family per verb.
var clip_family: String = ""
var _mmi: MultiMeshInstance3D
var _multimesh: MultiMesh
var _material: ShaderMaterial

## Formation3D tracks its own clock instead of reading TIME, so clip playback
## freezes for free under SceneTree pause (decree §8 risk note: "TIME keeps
## running when the tree pauses" — this sidesteps that without a global shader
## parameter or any project-settings registration).
var _battle_time: float = 0.0

var alive_count: int = 0
var _soldier_positions: PackedVector3Array  # Local positions of each soldier
var _soldier_alive: PackedFloat32Array      # 1.0 = alive, 0.0 = hidden
var _soldier_dead: PackedFloat32Array       # 0.0 = alive, 1.0 = dead (corpse handed off)
var _soldier_yaw_jitter: PackedFloat32Array # radians, set once at spawn
var _soldier_time_offsets: PackedFloat32Array  # 0..1 stagger fraction (same role as sprite version)
var _soldier_clip: PackedInt32Array         # current VAT clip index per man, -1 = none assigned
var _soldier_clip_start: PackedFloat32Array # _battle_time each man's current clip began
## Radians, set once per clip ASSIGNMENT (not per frame): counter-rotates the
## instance basis by the newly-assigned clip's baked pelvis yaw so the
## rendered facing stays continuous across a clip switch instead of snapping.
var _soldier_clip_yaw: PackedFloat32Array

var _terrain_update_timer: float = 0.0
const TERRAIN_UPDATE_INTERVAL: float = 0.1  # Update terrain positions 10x/sec

# Smooth terrain height interpolation (prevents jittering)
var _soldier_target_heights: PackedFloat32Array
var _soldier_current_heights: PackedFloat32Array
var _heights_initialized: bool = false

# GPU ground snap — ported verbatim from SpriteFormation (§ vat_crowd.gdshader
# header for the vertex-space adaptation). Armed once per formation; terrains
# without a heightmap keep the CPU path.
var _ground_snap_armed: bool = false
var _ground_snap_checked: bool = false
const SOLDIER_HEIGHT_LERP_SPEED: float = 15.0
const SOLDIER_HEIGHT_SNAP_THRESHOLD: float = 2.0
## Vertical half-extent of the formation's custom AABB, in metres. The VAT
## shader owns Y via ground snap AND per-clip vertex displacement (death
## sprawl), so Godot's transform-derived AABB is a lie exactly as it was for
## billboards (sprite_formation.gd comment, ported verbatim).
const TERRAIN_RELIEF_MARGIN: float = 40.0

var _lod_level: int = 0
const LOD_DISTANCE_MEDIUM: float = 80.0
const LOD_DISTANCE_LOW: float = 150.0
var _lod_check_timer: float = 0.0
const LOD_CHECK_INTERVAL: float = 0.5

# === OBSTACLE DEFORMATION — ported verbatim from sprite_formation.gd ===
var _obstacle_centers: PackedVector3Array = PackedVector3Array()
var _obstacle_radii: PackedFloat32Array = PackedFloat32Array()
var _obstacle_refresh_timer: float = 0.0
const OBSTACLE_REFRESH_INTERVAL: float = 0.5
const OBSTACLE_SCAN_RADIUS: float = 45.0
const OBSTACLE_CLEARANCE: float = 1.1
var _soldier_push: PackedVector3Array = PackedVector3Array()
var _soldier_push_target: PackedVector3Array = PackedVector3Array()
const PUSH_LERP_SPEED: float = 6.0
var _has_active_push: bool = false
var _push_settled: bool = true

# Animation state
var _current_animation: String = "idle"

# Formation transition state
var _target_positions: PackedVector3Array
var _start_positions: PackedVector3Array
var _is_transitioning: bool = false
var _transition_time: float = 0.0
var _transition_duration: float = 1.5
const DEFAULT_TRANSITION_DURATION: float = 1.5
const MIN_TRANSITION_SPEED: float = 2.0

var _soldier_start_delays: PackedFloat32Array
var _soldier_speed_jitter: PackedFloat32Array

var _is_recovering_from_scatter: bool = false
var _scatter_recovery_timer: float = 0.0

# === COHESION & TOLERANCE SYSTEM — ported verbatim ===
enum SlotToleranceMode { LOCKED, TOLERANT, SUSPENDED }

const TOLERANCE_LOCKED: float = 0.3
const TOLERANCE_TOLERANT: float = 1.5
const TOLERANCE_RALLY_WIDE: float = 3.0

const COHESION_FORMED: float = 0.85
const COHESION_LOOSE: float = 0.50
const COHESION_UPDATE_INTERVAL: float = 0.25

var _tolerance_mode: SlotToleranceMode = SlotToleranceMode.LOCKED
var _current_tolerance: float = TOLERANCE_LOCKED
var _cohesion: float = 1.0
var _cohesion_update_timer: float = 0.0
var _soldier_slot_deviation: PackedFloat32Array
var _last_emitted_cohesion: float = 1.0

var _is_rally_reforming: bool = false
var _rally_phase: int = 0
var _rally_centroid: Vector3 = Vector3.ZERO
const RALLY_PHASE_STOP: int = 0
const RALLY_PHASE_CENTROID: int = 1
const RALLY_PHASE_FLOWBACK: int = 2
const RALLY_PHASE_TIGHTENING: int = 3
const RALLY_FLOWBACK_DURATION: float = 2.5

# === ARTILLERY CREW MODE — ported verbatim ===
var artillery_crew_mode: bool = false
var artillery_piece_positions: Array[Vector3] = []
var _crew_per_piece: int = 6


func _ready() -> void:
	_assert_forward_plus()
	_setup_shader()
	_setup_multimesh()  # applies any mesh/vat queued by an earlier setup() call, or a bare placeholder
	spawn_formation(max_soldiers)
	call_deferred("_find_parent_regiment")


## Forward+ is a hard prerequisite (decree §I.4): the Compatibility renderer
## packs INSTANCE_CUSTOM to 16-bit half (godotengine#96503), which corrupts
## clip_start's millisecond precision over a multi-hour battle. Assert loud,
## don't corrupt silently.
func _assert_forward_plus() -> void:
	var method: String = RenderingServer.get_current_rendering_method()
	if method != "forward_plus":
		push_error("Formation3D: rendering method is '%s', not Forward+. VAT clip timing (INSTANCE_CUSTOM float32) is only guaranteed under Forward+ — see decree §I.4, godotengine#96503." % method)


func _find_parent_regiment() -> void:
	var parent := get_parent()
	while parent:
		if parent.has_method("get_facing_direction") and parent.get("data") != null:
			_parent_regiment = parent
			if _parent_regiment.current_formation != FormationTypeScript.Type.LINE:
				_apply_formation_layout(_parent_regiment.current_formation)
			break
		parent = parent.get_parent()


## Assign the resolved GLB mesh + a race's VatLibrary. Call before OR after
## add_child(); if the formation is already spawned this rebuilds and respawns.
## Empty model_path or an unloaded vat both degrade gracefully to a placeholder
## — the keep-bootable law (decree §V.4 / §6.2): a hole in the manifest must
## never crash or spam errors, just render nothing useful yet.
func setup(model_path: String, vat: VatLibraryScript, family: String = "") -> void:
	_model_path = model_path
	_vat = vat
	clip_family = family
	var loaded: Dictionary = _load_resolved_mesh(model_path)
	var mesh: Mesh = loaded.get("mesh")
	if mesh != null:
		mesh_source_label = "REAL GLB (%s)" % model_path.get_file()
		mesh_has_color0 = bool(loaded.get("has_color0", false))
		_pending_albedo_texture = loaded.get("albedo_texture")
	else:
		mesh = _build_placeholder_mesh(vat)
		mesh_source_label = "PLACEHOLDER BOX"
		mesh_has_color0 = true  # the placeholder bakes its own COLOR_0 (see _placeholder_box)
		_pending_albedo_texture = null
	if _mmi == null:
		_mesh_pending = mesh
		return
	_apply_mesh_and_material(mesh)
	if is_inside_tree():
		spawn_formation(max_soldiers)


var _mesh_pending: Mesh = null
var _pending_albedo_texture: Texture2D = null

## What the currently-assigned mesh actually is, for on-screen/debug display —
## "REAL GLB (<filename>)" or "PLACEHOLDER BOX". Set by setup(); never guess
## from _model_path alone, since a missing/broken GLB silently falls back to
## the placeholder and the label needs to say so.
var mesh_source_label: String = "PLACEHOLDER BOX"

## True when the currently-assigned mesh's surface actually carries
## ARRAY_FORMAT_COLOR (COLOR_0) — the 2-bone skin data vat_crowd.gdshader
## reads. The placeholder always does (it's baked in by _placeholder_box());
## a real GLB is checked at import-read time in _load_resolved_mesh(). If
## this is ever false for a real GLB, the mesh will render UNPOSED — a
## contract-breaking importer/export problem, not a shader bug.
var mesh_has_color0: bool = true


## CorpseField3D pools one mesh per key (decree §4.1: "must render that
## regiment's mesh/tier"). model_path is the real key once GLBs exist; the
## placeholder path (no GLB delivered yet) still needs a STABLE key so two
## formations of different races don't share one pool and render each
## other's corpses with the wrong VAT.
func _corpse_pool_key() -> String:
	if _model_path != "":
		return _model_path
	var race: String = _vat.race if _vat != null else "none"
	var bones: int = _vat.bone_count if _vat != null else 0
	return "placeholder:%s:%d" % [race, bones]


## Extracts the mesh, its baked albedo texture, and a COLOR_0-survived flag
## from an imported GLB scene. The GLB embeds its own atlas (GLB_EXPORT_HANDOFF
## §2.5: "ONE material and ONE embedded image per GLB") — Formation3D still
## renders through vat_crowd.gdshader as material_override (the crowd shader
## owns skinning + team tint), so the source StandardMaterial3D itself is
## never assigned; only its albedo_texture is pulled out and fed to the
## shader's own "albedo_tex" uniform in _apply_mesh_and_material(). Returns
## {"mesh": null, ...} (all null/false) on any failure — setup() falls back
## to the placeholder, never a crash or an error spammed for a missing file.
func _load_resolved_mesh(model_path: String) -> Dictionary:
	var result: Dictionary = {"mesh": null, "albedo_texture": null, "has_color0": false}
	if model_path == "" or not ResourceLoader.exists(model_path):
		return result
	var scene: PackedScene = load(model_path) as PackedScene
	if scene == null:
		return result
	var root: Node = scene.instantiate()
	var mesh_instance: MeshInstance3D = null
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
			mesh_instance = node as MeshInstance3D
			break
		for child in node.get_children():
			stack.append(child)

	if mesh_instance != null:
		var mesh: Mesh = mesh_instance.mesh
		result["mesh"] = mesh
		if mesh.get_surface_count() > 0:
			var fmt: int = mesh.surface_get_format(0)
			result["has_color0"] = (fmt & Mesh.ARRAY_FORMAT_COLOR) != 0
			if not result["has_color0"]:
				push_error(("Formation3D: %s surface 0 has NO ARRAY_FORMAT_COLOR (COLOR_0) — " +
					"the importer stripped it or the export never had it. This mesh will render " +
					"UNPOSED (2-bone skin data is missing). Contract-breaking, report immediately.") % model_path)
		var active_mat: Material = mesh_instance.get_active_material(0)
		if active_mat is BaseMaterial3D:
			result["albedo_texture"] = (active_mat as BaseMaterial3D).albedo_texture

	root.free()
	return result


## A soldier-sized stand-in mesh with COLOR_0 already packed for a 2-bone skin,
## used whenever no GLB has been delivered yet (decree §I.6: the slice must
## idle gracefully with zero VAT/GLB files on disk). Lower half rides bone 0
## (identity in the synthetic VAT), upper half rides min(1, bone_count-1) — so
## VatLibrary.make_synthetic()'s sine bob is visibly exercised end to end.
func _build_placeholder_mesh(vat: VatLibraryScript) -> ArrayMesh:
	var bone_count: int = vat.bone_count if vat != null else 1
	var upper_bone: int = 0 if bone_count < 2 else 1

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_placeholder_box(st, Vector3(-0.25, 0.0, -0.15), Vector3(0.25, 1.0, 0.15), 0, upper_bone, 0.0)
	_placeholder_box(st, Vector3(-0.2, 1.0, -0.12), Vector3(0.2, 1.75, 0.12), 0, upper_bone, 1.0)
	st.generate_normals()
	return st.commit()


## Emits one box (12 tris) with a per-vertex COLOR_0-style skin blend between
## bone 0 and bone `upper_bone`, weighted by `upper_weight` (0 = fully bone 0,
## 1 = fully bone `upper_bone`) — matches GLB_EXPORT_HANDOFF §2.4's packing:
## R=idx0/255, G=w0, B=idx1/255, A=w1.
func _placeholder_box(st: SurfaceTool, lo: Vector3, hi: Vector3, bone0: int, bone1: int, upper_weight: float) -> void:
	var w0: float = 1.0 - upper_weight
	var w1: float = upper_weight
	var skin_color := Color(float(bone0) / 255.0, w0, float(bone1) / 255.0, w1)
	var corners: Array[Vector3] = [
		Vector3(lo.x, lo.y, lo.z), Vector3(hi.x, lo.y, lo.z), Vector3(hi.x, hi.y, lo.z), Vector3(lo.x, hi.y, lo.z),
		Vector3(lo.x, lo.y, hi.z), Vector3(hi.x, lo.y, hi.z), Vector3(hi.x, hi.y, hi.z), Vector3(lo.x, hi.y, hi.z),
	]
	var faces: Array = [
		[0, 1, 2, 3], [5, 4, 7, 6], [4, 0, 3, 7], [1, 5, 6, 2], [3, 2, 6, 7], [4, 5, 1, 0],
	]
	for face in faces:
		var a: Vector3 = corners[face[0]]
		var b: Vector3 = corners[face[1]]
		var c: Vector3 = corners[face[2]]
		var d: Vector3 = corners[face[3]]
		st.set_color(skin_color)
		st.add_vertex(a)
		st.set_color(skin_color)
		st.add_vertex(b)
		st.set_color(skin_color)
		st.add_vertex(c)
		st.set_color(skin_color)
		st.add_vertex(a)
		st.set_color(skin_color)
		st.add_vertex(c)
		st.set_color(skin_color)
		st.add_vertex(d)


func _setup_shader() -> void:
	_material = ShaderMaterial.new()
	_material.shader = CrowdShader
	_material.set_shader_parameter("team_tint", faction_color)


func _apply_mesh_and_material(mesh: Mesh) -> void:
	_multimesh.mesh = mesh
	if _pending_albedo_texture != null:
		_material.set_shader_parameter("albedo_tex", _pending_albedo_texture)
	if _vat != null and _vat.is_loaded():
		var params: Dictionary = _vat.build_shader_params()
		for key in params:
			_material.set_shader_parameter(key, params[key])
		_material.set_shader_parameter("bone_vat", _vat.texture)
		# NOT calling _set_animation_params("idle") here: soldier arrays aren't
		# sized until spawn_formation() runs, which already sets "idle" on every
		# man once they exist. Doing it here too would index empty arrays
		# whenever setup() runs before the first spawn (the normal call order).
	_mesh_pending = null


func _setup_multimesh() -> void:
	_multimesh = MultiMesh.new()
	_multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_multimesh.use_custom_data = true
	_multimesh.use_colors = false  # team tint is a material uniform, not per-instance (decree §I.4)
	_multimesh.mesh = _mesh_pending if _mesh_pending != null else _build_placeholder_mesh(_vat)
	_multimesh.instance_count = max_soldiers

	_mmi = MultiMeshInstance3D.new()
	_mmi.multimesh = _multimesh
	_mmi.material_override = _material
	_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON  # 3D men are the main casters (specialist §1.4)
	_mmi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	var extent: float = maxf(spacing * 12.0, 24.0)
	_mmi.custom_aabb = AABB(
		Vector3(-extent, -TERRAIN_RELIEF_MARGIN, -extent),
		Vector3(extent * 2.0, TERRAIN_RELIEF_MARGIN * 2.0, extent * 2.0))
	add_child(_mmi)
	if _mesh_pending != null:
		_apply_mesh_and_material(_mesh_pending)


func spawn_formation(count: int) -> void:
	count = mini(count, max_soldiers)
	alive_count = count

	_soldier_positions.resize(max_soldiers)
	_target_positions.resize(max_soldiers)
	_soldier_alive.resize(max_soldiers)
	_soldier_dead.resize(max_soldiers)
	_soldier_yaw_jitter.resize(max_soldiers)
	_soldier_time_offsets.resize(max_soldiers)
	_soldier_clip.resize(max_soldiers)
	_soldier_clip_start.resize(max_soldiers)
	_soldier_clip_yaw.resize(max_soldiers)
	_soldier_clip_yaw.fill(0.0)
	_soldier_slot_deviation.resize(max_soldiers)
	_soldier_target_heights.resize(max_soldiers)
	_soldier_current_heights.resize(max_soldiers)
	_soldier_target_heights.fill(0.0)
	_soldier_current_heights.fill(0.0)
	_soldier_push.resize(max_soldiers)
	_soldier_push_target.resize(max_soldiers)
	_soldier_push.fill(Vector3.ZERO)
	_soldier_push_target.fill(Vector3.ZERO)
	_heights_initialized = false

	var jitter_rad: float = deg_to_rad(yaw_jitter_degrees)
	var cols := ceili(float(count) / float(rows))

	for i in max_soldiers:
		var is_alive := i < count
		if is_alive:
			var row := i / cols
			var col := i % cols
			var x := (float(col) - cols / 2.0) * spacing + randf_range(-0.1, 0.1)
			var z := (float(row) - rows / 2.0) * spacing + randf_range(-0.1, 0.1)
			if row % 2 == 1:
				x += row_offset
			_soldier_positions[i] = Vector3(x, height_offset, z)
		else:
			_soldier_positions[i] = Vector3.ZERO

		_soldier_alive[i] = 1.0 if is_alive else 0.0
		_soldier_dead[i] = 0.0
		_soldier_yaw_jitter[i] = randf_range(-jitter_rad, jitter_rad)
		_soldier_time_offsets[i] = randf()
		_soldier_clip[i] = -1
		_soldier_clip_start[i] = 0.0
		_target_positions[i] = _soldier_positions[i]
		_soldier_slot_deviation[i] = 0.0

		_update_instance(i)

	_cohesion = 1.0
	_last_emitted_cohesion = 1.0
	_update_visible_instance_count()
	play_animation_all("idle")
	formation_ready.emit()
	soldiers_updated.emit(alive_count)


func clear_formation() -> void:
	alive_count = 0
	for i in max_soldiers:
		_soldier_alive[i] = 0.0
		_update_instance_custom_data(i)


func _apply_formation_layout(formation_type: int, duration: float = -1.0) -> void:
	_transition_duration = duration if duration > 0.0 else DEFAULT_TRANSITION_DURATION

	_start_positions.resize(max_soldiers)
	_soldier_start_delays.resize(max_soldiers)
	_soldier_speed_jitter.resize(max_soldiers)

	var max_delay: float = _transition_duration * 0.35

	var layout := _get_formation_layout(formation_type, alive_count)
	var new_rows: int = layout.rows
	var new_spacing: float = layout.spacing
	var cols := ceili(float(alive_count) / float(new_rows))

	var alive_idx := 0
	for i in max_soldiers:
		_start_positions[i] = _soldier_positions[i]

		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			_target_positions[i] = _soldier_positions[i]
			_soldier_start_delays[i] = 0.0
			_soldier_speed_jitter[i] = 1.0
			continue

		var row := alive_idx / cols
		var col := alive_idx % cols
		var x := (float(col) - cols / 2.0) * new_spacing
		var z := (float(row) - new_rows / 2.0) * new_spacing

		match formation_type:
			FormationTypeScript.Type.WEDGE:
				var wedge_offset := float(row) * 0.3
				x = x * (1.0 + wedge_offset * 0.2)
			FormationTypeScript.Type.COLUMN:
				x *= 0.7
			FormationTypeScript.Type.LOOSE:
				x *= 1.3
				z *= 1.3
			FormationTypeScript.Type.SQUARE:
				if row % 2 == 1:
					x += row_offset * 0.5
			FormationTypeScript.Type.SHIELD_WALL:
				x *= 0.6
				z *= 0.8
			FormationTypeScript.Type.SCHILTRON:
				var angle := float(alive_idx) / float(alive_count) * TAU
				var radius := new_spacing * sqrt(float(alive_count)) * 0.3
				x = cos(angle) * radius
				z = sin(angle) * radius

		var current_y := _soldier_positions[i].y
		_target_positions[i] = Vector3(x, current_y, z)

		var distance_from_center: float = _soldier_positions[i].length()
		var distance_factor: float = clampf(distance_from_center / 8.0, 0.0, 1.0)
		_soldier_start_delays[i] = distance_factor * max_delay + randf_range(0.0, 0.15)
		_soldier_speed_jitter[i] = randf_range(0.85, 1.15)

		alive_idx += 1

	_is_transitioning = true
	_transition_time = 0.0


func set_formation_type(formation_type: int, animate: bool = true, duration: float = -1.0) -> void:
	if animate:
		_apply_formation_layout(formation_type, duration)
	else:
		var layout := _get_formation_layout(formation_type, alive_count)
		var new_rows: int = layout.rows
		var new_spacing: float = layout.spacing
		var cols := ceili(float(alive_count) / float(new_rows))

		var alive_idx := 0
		for i in max_soldiers:
			if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
				continue
			var row := alive_idx / cols
			var col := alive_idx % cols
			var x := (float(col) - cols / 2.0) * new_spacing
			var z := (float(row) - new_rows / 2.0) * new_spacing
			_soldier_positions[i].x = x
			_soldier_positions[i].z = z
			_target_positions[i] = _soldier_positions[i]
			_write_instance_transform(i)
			alive_idx += 1


func set_formation_width(file_count: int, animate: bool = true) -> void:
	if alive_count < 2:
		return
	var max_width: int = maxi(2, alive_count / 2)
	file_count = clampi(file_count, 2, max_width)
	rows = ceili(float(alive_count) / float(file_count))

	var formation_type: int = FormationTypeScript.Type.LINE
	if _parent_regiment:
		formation_type = _parent_regiment.current_formation

	if animate:
		_apply_formation_layout(formation_type, _transition_duration)
	else:
		set_formation_type(formation_type, false, -1.0)


func _on_formation_type_changed(regiment: Node, _old_formation: int, new_formation: int) -> void:
	if regiment != _parent_regiment:
		return
	_apply_formation_layout(new_formation)


func _process(delta: float) -> void:
	_battle_time += delta
	if _material != null:
		_material.set_shader_parameter("battle_time", _battle_time)

	_lod_check_timer += delta
	if _lod_check_timer >= LOD_CHECK_INTERVAL:
		_lod_check_timer = 0.0
		_update_lod_level()

	var terrain_interval: float = TERRAIN_UPDATE_INTERVAL * (1.0 + float(_lod_level))

	_obstacle_refresh_timer += delta
	if _obstacle_refresh_timer >= OBSTACLE_REFRESH_INTERVAL:
		_obstacle_refresh_timer = 0.0
		_refresh_obstacle_cache()
		_update_obstacle_push()
		if _has_active_push:
			_push_settled = false
	if not _push_settled:
		_apply_obstacle_push(delta)

	_terrain_update_timer += delta
	if _terrain_update_timer >= terrain_interval:
		_terrain_update_timer = 0.0
		_update_soldier_terrain_positions()
	elif not _ground_snap_armed:
		_apply_ground_heights()

	if _is_transitioning:
		_update_formation_transition(delta)

	if _is_recovering_from_scatter:
		_scatter_recovery_timer -= delta
		if _scatter_recovery_timer <= 0.0:
			_is_recovering_from_scatter = false
			set_tolerance_mode(SlotToleranceMode.TOLERANT)
			if _parent_regiment:
				_apply_formation_layout(_parent_regiment.current_formation, 2.0)

	_update_cohesion(delta)

	if _is_rally_reforming:
		_update_rally_reformation(delta)


func _update_lod_level() -> void:
	var camera := get_viewport().get_camera_3d()
	if not camera:
		_lod_level = 0
		return
	var dist: float = camera.global_position.distance_to(global_position)
	if dist > LOD_DISTANCE_LOW:
		_lod_level = 2
	elif dist > LOD_DISTANCE_MEDIUM:
		_lod_level = 1
	else:
		_lod_level = 0


func _update_formation_transition(delta: float) -> void:
	_transition_time += delta
	var all_done: bool = true

	for i in max_soldiers:
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			continue

		var personal_elapsed: float = _transition_time - _soldier_start_delays[i]
		if personal_elapsed <= 0.0:
			all_done = false
			continue

		var personal_duration: float = _transition_duration * (1.0 / _soldier_speed_jitter[i])
		var t: float = clampf(personal_elapsed / personal_duration, 0.0, 1.0)
		if t < 1.0:
			all_done = false

		var eased_t: float = _ease_in_out_cubic(t)
		var start_pos := _start_positions[i]
		var target := _target_positions[i]
		var base_pos: Vector3 = start_pos.lerp(target, eased_t)

		var travel: Vector3 = target - start_pos
		travel.y = 0.0
		var sway: Vector3 = Vector3.ZERO
		if travel.length_squared() > 0.5:
			var perp: Vector3 = Vector3(-travel.z, 0, travel.x).normalized()
			sway = perp * sin(t * PI) * 0.15

		base_pos.y = _soldier_positions[i].y
		_soldier_positions[i] = base_pos + sway
		_write_instance_transform(i)

	if all_done and _transition_time >= _transition_duration + 0.5:
		_is_transitioning = false
		for i in max_soldiers:
			if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
				_soldier_positions[i].x = _target_positions[i].x
				_soldier_positions[i].z = _target_positions[i].z
				_write_instance_transform(i)
		_restore_state_animation()


func _restore_state_animation() -> void:
	if _parent_regiment == null or not is_instance_valid(_parent_regiment):
		play_animation_all("idle")
		return
	var wanted: String = _parent_regiment.STATE_ANIMATIONS.get(_parent_regiment.state, "idle")
	play_animation_all(String(wanted).to_lower())


func _ease_in_out_cubic(t: float) -> float:
	if t < 0.5:
		return 4.0 * t * t * t
	var f: float = -2.0 * t + 2.0
	return 1.0 - f * f * f / 2.0


# === COHESION — ported verbatim ===

func _calculate_cohesion() -> float:
	if alive_count <= 0:
		return 1.0
	var within_tolerance: int = 0
	var tolerance_sq: float = _current_tolerance * _current_tolerance
	for i in max_soldiers:
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			continue
		var deviation: Vector3 = _soldier_positions[i] - _target_positions[i]
		deviation.y = 0.0
		var deviation_sq: float = deviation.length_squared()
		_soldier_slot_deviation[i] = sqrt(deviation_sq)
		if deviation_sq <= tolerance_sq:
			within_tolerance += 1
	return float(within_tolerance) / float(alive_count)


func _update_cohesion(delta: float) -> void:
	_cohesion_update_timer += delta
	if _cohesion_update_timer < COHESION_UPDATE_INTERVAL:
		return
	_cohesion_update_timer = 0.0
	var new_cohesion: float = _calculate_cohesion()
	_cohesion = new_cohesion
	if absf(new_cohesion - _last_emitted_cohesion) > 0.05:
		_last_emitted_cohesion = new_cohesion
		cohesion_changed.emit(new_cohesion)


func get_cohesion() -> float:
	return _cohesion


func get_cohesion_state() -> String:
	if _cohesion >= COHESION_FORMED:
		return "Formed"
	elif _cohesion >= COHESION_LOOSE:
		return "Loose"
	else:
		return "Broken"


# === TOLERANCE MODE — ported verbatim ===

func set_tolerance_mode(mode: SlotToleranceMode) -> void:
	if mode == _tolerance_mode:
		return
	_tolerance_mode = mode
	match mode:
		SlotToleranceMode.LOCKED:
			_current_tolerance = TOLERANCE_LOCKED
		SlotToleranceMode.TOLERANT:
			_current_tolerance = TOLERANCE_TOLERANT
		SlotToleranceMode.SUSPENDED:
			_current_tolerance = 999.0
	tolerance_mode_changed.emit(mode)


func set_tolerance_radius(radius: float) -> void:
	_current_tolerance = radius


func get_tolerance_mode() -> SlotToleranceMode:
	return _tolerance_mode


func get_tolerance_radius() -> float:
	return _current_tolerance


# === RALLY REFORMATION — ported verbatim ===

func begin_rally_reformation() -> void:
	_is_rally_reforming = true
	_rally_phase = RALLY_PHASE_STOP
	set_tolerance_radius(TOLERANCE_RALLY_WIDE)
	set_tolerance_mode(SlotToleranceMode.TOLERANT)


func advance_rally_phase(current_morale: float) -> void:
	if not _is_rally_reforming:
		return
	match _rally_phase:
		RALLY_PHASE_STOP:
			if current_morale >= 35.0:
				_rally_phase = RALLY_PHASE_CENTROID
				_rally_centroid = compute_rally_centroid()
				_recompute_slots_around_centroid(_rally_centroid)
		RALLY_PHASE_CENTROID:
			if current_morale >= 38.0:
				_rally_phase = RALLY_PHASE_FLOWBACK
				_start_rally_flowback()
		RALLY_PHASE_FLOWBACK:
			if current_morale >= 40.0 and not _is_transitioning:
				_rally_phase = RALLY_PHASE_TIGHTENING
				set_tolerance_radius(TOLERANCE_TOLERANT)
				_start_final_tightening()
		RALLY_PHASE_TIGHTENING:
			if _cohesion >= COHESION_FORMED and not _is_transitioning:
				complete_rally_reformation()


func _update_rally_reformation(_delta: float) -> void:
	pass  # phase advancement is driven by regiment.gd calling advance_rally_phase()


func compute_rally_centroid() -> Vector3:
	if alive_count == 0:
		return global_position
	var sum := Vector3.ZERO
	var count := 0
	for i in max_soldiers:
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			sum += _soldier_positions[i]
			count += 1
	if count == 0:
		return global_position
	return sum / float(count)


func _recompute_slots_around_centroid(centroid: Vector3) -> void:
	var formation_type: int = FormationTypeScript.Type.LINE
	if _parent_regiment:
		formation_type = _parent_regiment.current_formation
	var layout := _get_formation_layout(formation_type, alive_count)
	var target_rows: int = layout.rows
	var target_spacing: float = layout.spacing
	var cols := ceili(float(alive_count) / float(target_rows))

	var alive_idx := 0
	for i in max_soldiers:
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			continue
		var row := alive_idx / cols
		var col := alive_idx % cols
		var x := (float(col) - cols / 2.0) * target_spacing + centroid.x
		var z := (float(row) - target_rows / 2.0) * target_spacing + centroid.z
		_target_positions[i] = Vector3(x, _soldier_positions[i].y, z)
		alive_idx += 1


func _start_rally_flowback() -> void:
	_start_positions.resize(max_soldiers)
	_soldier_start_delays.resize(max_soldiers)
	_soldier_speed_jitter.resize(max_soldiers)

	var max_delay: float = RALLY_FLOWBACK_DURATION * 0.2

	for i in max_soldiers:
		_start_positions[i] = _soldier_positions[i]
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			_soldier_start_delays[i] = randf_range(0.0, max_delay)
			_soldier_speed_jitter[i] = randf_range(0.85, 1.15)
		else:
			_soldier_start_delays[i] = 0.0
			_soldier_speed_jitter[i] = 1.0

	_is_transitioning = true
	_transition_time = 0.0
	_transition_duration = RALLY_FLOWBACK_DURATION


func _start_final_tightening() -> void:
	if _parent_regiment:
		_apply_formation_layout(_parent_regiment.current_formation, 1.0)


func complete_rally_reformation() -> void:
	_is_rally_reforming = false
	_rally_phase = 0
	set_tolerance_mode(SlotToleranceMode.LOCKED)


func is_rally_reforming() -> bool:
	return _is_rally_reforming


func get_rally_phase() -> int:
	return _rally_phase


func _get_formation_layout(formation_type: int, soldier_count: int) -> Dictionary:
	match formation_type:
		FormationTypeScript.Type.LINE:
			return {"rows": maxi(2, soldier_count / 8), "spacing": spacing}
		FormationTypeScript.Type.COLUMN:
			return {"rows": maxi(8, soldier_count / 3), "spacing": spacing * 0.9}
		FormationTypeScript.Type.WEDGE:
			return {"rows": maxi(4, soldier_count / 5), "spacing": spacing}
		FormationTypeScript.Type.SQUARE:
			var side := ceili(sqrt(float(soldier_count)))
			return {"rows": side, "spacing": spacing}
		FormationTypeScript.Type.LOOSE:
			return {"rows": maxi(3, soldier_count / 6), "spacing": spacing * 1.5}
		FormationTypeScript.Type.SHIELD_WALL:
			return {"rows": 2, "spacing": spacing * 0.7}
		FormationTypeScript.Type.SCHILTRON:
			return {"rows": soldier_count, "spacing": spacing}
		_:
			return {"rows": rows, "spacing": spacing}


func set_soldier_count(count: int) -> void:
	count = clampi(count, 0, max_soldiers)
	for i in max_soldiers:
		_soldier_alive[i] = 1.0 if i < count else 0.0
		_update_instance_custom_data(i)
	alive_count = count
	_update_visible_instance_count()
	soldiers_updated.emit(alive_count)


## Prefix-cut, ported verbatim (sprite_formation.gd's comment on why this
## exists still applies: slots are packed alive-first, kills take from the
## back). Interior dead slots (front-rank promotion leaves gaps below the
## prefix) are handled by the shader's "hidden" flag bit, not by this cut.
func _update_visible_instance_count() -> void:
	if not _multimesh:
		return
	var highest_live: int = 0
	for i in max_soldiers:
		if _soldier_alive[i] > 0.5:
			highest_live = i + 1
	_multimesh.visible_instance_count = highest_live


func kill_soldiers(amount: int) -> void:
	if _soldier_alive.is_empty() or _soldier_dead.is_empty():
		return

	var killed := 0
	var front_rank_deaths: Array[int] = []

	for i in range(max_soldiers - 1, -1, -1):
		if killed >= amount:
			break
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			var was_front_rank: bool = _is_front_rank_soldier(i)

			var world_pos: Vector3 = global_transform * Vector3(
				_soldier_positions[i].x, 0.0, _soldier_positions[i].z)
			var terrain := TerrainHelperScript.get_terrain(get_tree())
			if terrain:
				world_pos.y = terrain.get_height_at(world_pos)
			else:
				world_pos.y = global_position.y - height_offset

			var bone_manager := get_node_or_null("/root/BoneDropManager")
			var reg_data: Variant = _parent_regiment.data if _parent_regiment else null
			if bone_manager and reg_data != null and bone_manager.is_undead_unit(reg_data):
				bone_manager.spawn_bone_pile(world_pos, 0)
			else:
				var corpse_field := get_node_or_null("/root/CorpseField3D")
				if corpse_field and _vat != null and _vat.is_loaded():
					var death_clip: String = _pick_death_clip()
					var clip_index: int = _vat.get_clip_index(death_clip)
					if clip_index >= 0:
						# Same counter-rotation _set_animation_params() applies on
						# a live clip switch — a corpse plays the same clip's
						# first frame at hand-off, so it needs the same yaw or
						# the mesh visibly snaps facing at the instant of death.
						var death_yaw: float = _pelvis_yaw_counter_rotation(death_clip)
						var world_xform := Transform3D(
							Basis(Vector3.UP, _soldier_yaw_jitter[i] + rotation.y + death_yaw), world_pos)
						corpse_field.add_corpse(_corpse_pool_key(), _multimesh.mesh, _material,
							world_xform, clip_index, _battle_time)

			_soldier_dead[i] = 1.0
			_soldier_alive[i] = 0.0
			_update_instance(i)
			killed += 1
			alive_count -= 1

			if was_front_rank:
				front_rank_deaths.append(i)

	for dead_idx in front_rank_deaths:
		_reassign_front_rank_slot(dead_idx)

	_update_visible_instance_count()
	soldiers_updated.emit(alive_count)

	if killed > 0:
		_consolidate_formation()


## Death direction variety (decree §III: "4 baked death clips picked by hit
## bearing") needs an attack-bearing input this generic formation doesn't have
## — kill_soldiers() ports the sprite version's signature exactly (amount only),
## so this picks uniformly among whatever numbered death clips VatLibrary
## resolves for this formation's weapon family (e.g. HE_sword_death,
## HE_sword_death2, ...; the naming ruling retired the old directional-suffix
## scheme in favor of numbered variants — see vat_library.gd's resolve_verb()
## header). FLAG: bearing-aware death clip selection is still not wired —
## kill_soldiers would need a bearing parameter, which would break duck-type
## parity with the sprite version's callers. Left for the wave that re-points
## those call sites.
func _pick_death_clip() -> String:
	var candidates: Array[String] = _vat.clips_for_verb("death", clip_family)
	if not candidates.is_empty():
		return candidates[randi() % candidates.size()]

	# Fallback for a manifest that hasn't adopted the prefixed/familied naming
	# ruling yet — the pre-ruling exact names this formation used to check.
	var legacy: Array[String] = []
	for clip_name in ["death", "death_front", "death_back", "death_left", "death_right"]:
		if _vat.has_clip(clip_name):
			legacy.append(clip_name)
	if legacy.is_empty():
		return "death"
	return legacy[randi() % legacy.size()]


func _consolidate_formation() -> void:
	if alive_count < 2:
		return

	var formation_type: int = FormationTypeScript.Type.LINE
	if _parent_regiment:
		formation_type = _parent_regiment.current_formation

	var layout := _get_formation_layout(formation_type, alive_count)
	var target_rows: int = layout.rows
	var target_spacing: float = layout.spacing
	var cols := ceili(float(alive_count) / float(target_rows))

	var living_indices: Array[int] = []
	for i in max_soldiers:
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			living_indices.append(i)
	if living_indices.is_empty():
		return

	_start_positions.resize(max_soldiers)
	_target_positions.resize(max_soldiers)
	_soldier_start_delays.resize(max_soldiers)
	_soldier_speed_jitter.resize(max_soldiers)

	for slot_idx in range(living_indices.size()):
		var soldier_idx: int = living_indices[slot_idx]
		var row := slot_idx / cols
		var col := slot_idx % cols
		var x := (float(col) - cols / 2.0) * target_spacing
		var z := (float(row) - target_rows / 2.0) * target_spacing

		match formation_type:
			FormationTypeScript.Type.WEDGE:
				var wedge_offset := float(row) * 0.3
				x = x * (1.0 + wedge_offset * 0.2)
			FormationTypeScript.Type.COLUMN:
				x *= 0.7
			FormationTypeScript.Type.LOOSE:
				x *= 1.3
				z *= 1.3
			FormationTypeScript.Type.SQUARE:
				if row % 2 == 1:
					x += row_offset * 0.5
			FormationTypeScript.Type.SHIELD_WALL:
				x *= 0.6
				z *= 0.8
			FormationTypeScript.Type.SCHILTRON:
				var angle := float(slot_idx) / float(alive_count) * TAU
				var radius := target_spacing * sqrt(float(alive_count)) * 0.3
				x = cos(angle) * radius
				z = sin(angle) * radius

		_start_positions[soldier_idx] = _soldier_positions[soldier_idx]
		_target_positions[soldier_idx] = Vector3(x, _soldier_positions[soldier_idx].y, z)
		_soldier_start_delays[soldier_idx] = randf_range(0.0, 0.3)
		_soldier_speed_jitter[soldier_idx] = randf_range(0.9, 1.1)

	_is_transitioning = true
	_transition_time = 0.0
	_transition_duration = 2.5


# === FRONT-RANK SLOT REASSIGNMENT — ported verbatim ===

func _is_front_rank_soldier(idx: int) -> bool:
	if idx < 0 or idx >= max_soldiers:
		return false
	if _soldier_alive[idx] < 0.5 or _soldier_dead[idx] > 0.5:
		return false

	var formation_type: int = FormationTypeScript.Type.LINE
	if _parent_regiment:
		formation_type = _parent_regiment.current_formation

	var layout := _get_formation_layout(formation_type, alive_count + 1)
	var target_rows: int = layout.rows
	var target_spacing: float = layout.spacing

	var front_rank_z: float = -(float(target_rows - 1) / 2.0) * target_spacing
	var soldier_z: float = _target_positions[idx].z
	return soldier_z <= front_rank_z + target_spacing * 0.5


func _get_soldier_file(idx: int) -> int:
	if idx < 0 or idx >= max_soldiers:
		return -1
	var formation_type: int = FormationTypeScript.Type.LINE
	if _parent_regiment:
		formation_type = _parent_regiment.current_formation
	var layout := _get_formation_layout(formation_type, alive_count)
	var target_spacing: float = layout.spacing
	var soldier_x: float = _target_positions[idx].x
	return int(round(soldier_x / target_spacing))


func _find_soldier_behind(dead_idx: int) -> int:
	var dead_file: int = _get_soldier_file(dead_idx)
	var dead_z: float = _target_positions[dead_idx].z

	var best_idx: int = -1
	var best_z: float = INF

	for i in max_soldiers:
		if i == dead_idx:
			continue
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			continue
		var soldier_file: int = _get_soldier_file(i)
		if soldier_file != dead_file:
			continue
		var soldier_z: float = _target_positions[i].z
		if soldier_z > dead_z and soldier_z < best_z:
			best_z = soldier_z
			best_idx = i

	return best_idx


func _reassign_front_rank_slot(dead_idx: int) -> void:
	var replacement_idx: int = _find_soldier_behind(dead_idx)
	if replacement_idx < 0:
		return

	var old_target: Vector3 = _target_positions[dead_idx]
	_target_positions[replacement_idx] = old_target
	_soldier_positions[replacement_idx] = old_target
	_write_instance_transform(replacement_idx)


func play_animation_all(anim_name: String) -> void:
	_current_animation = anim_name
	_set_animation_params(anim_name)


func play_animation_staggered(anim_name: String, _stagger_time: float = 0.05) -> void:
	# Stagger is automatic via _soldier_time_offsets, same as the sprite version.
	_current_animation = anim_name
	_set_animation_params(anim_name)


## Facing helper (decree §V.2). NOT wired into combat_manager.gd:102 or
## combat_audio.gd:166 this wave — those callers currently ask
## SpriteUnitAtlasScript.direction_from_vector() for an 8-way index (muzzle
## flash direction, footstep variant). Re-pointing them to this method is a
## rename for a future wave, not a redesign: same input, same 0-7 output.
func get_facing_direction_index(dir: Vector3) -> int:
	return WorldCompassScript.direction_from_vector(dir)


func set_facing_direction(direction: Vector3) -> void:
	if direction.length_squared() < 0.001:
		return
	var dir_index := WorldCompassScript.direction_from_vector(direction)
	rotation.y = WorldCompassScript.angle_from_direction(dir_index)


func set_facing_angle(angle_rad: float) -> void:
	rotation.y = angle_rad


func get_formation_bounds() -> AABB:
	if alive_count == 0:
		return AABB()
	var min_pos := Vector3.INF
	var max_pos := -Vector3.INF
	for i in max_soldiers:
		if _soldier_alive[i] > 0.5:
			min_pos = min_pos.min(_soldier_positions[i])
			max_pos = max_pos.max(_soldier_positions[i])
	return AABB(min_pos, max_pos - min_pos)


func apply_dramatic_scatter(direction: Vector3, scatter_amount: float, is_monster: bool) -> void:
	var perpendicular: Vector3 = Vector3(-direction.z, 0, direction.x)
	set_tolerance_mode(SlotToleranceMode.SUSPENDED)

	for i in range(_soldier_positions.size()):
		if _soldier_alive[i] > 0.5:
			var throw_angle: float = randf_range(-PI * 0.7, PI * 0.7)
			var throw_distance: float = randf_range(0.3, 1.0) * scatter_amount
			if is_monster:
				throw_distance *= randf_range(1.2, 2.0)
			var throw_dir: Vector3 = direction.rotated(Vector3.UP, throw_angle)
			var offset: Vector3 = throw_dir * throw_distance
			offset += perpendicular * randf_range(-1.0, 1.0) * throw_distance * 0.5
			_soldier_positions[i] += offset
			_write_instance_transform(i)

	_is_recovering_from_scatter = true
	_scatter_recovery_timer = 1.5


# --- INTERNAL: clip application, instance writes ---

## `anim_name` is a VERB ("walk", "death"), never a raw clip name — real
## manifests are race-prefixed and weapon-familied (HE_sword_walk,
## UD_sword_death3, ...), so this resolves through VatLibrary.resolve_verb()
## before touching the exact-match APIs (get_clip_index/get_clip_stride/
## get_clip_fps/get_clip_frames all still take the resolved, literal name —
## they're unaware of verbs by design, see vat_library.gd).
##
## is_locomotion_clip() is checked against `resolved_name`, not the original
## verb: VatLibrary.is_locomotion_clip() is now segment-based (same rule as
## resolve_verb()), so it classifies "HE_sword_walk" correctly on its own —
## classifying the RESOLVED name here keeps this check aligned with exactly
## what build_shader_params() classified when it built clip_locomotion_mask
## for the shader (that function only ever sees resolved manifest names, never
## verbs). Before the segment-based rewrite this had to read `anim_name`
## instead, because is_locomotion_clip() only matched a bare "walk" — that
## workaround is gone now that the classifier itself understands prefixed
## names.
func _set_animation_params(anim_name: String) -> void:
	if _vat == null or not _vat.is_loaded():
		return
	var resolved_name: String = _vat.resolve_verb(anim_name, clip_family)
	if resolved_name == "":
		return  # manifest doesn't have this clip — hold last pose, no error spam
	var clip_index: int = _vat.get_clip_index(resolved_name)
	if clip_index < 0:
		return
	var stride: float = _vat.get_clip_stride(resolved_name)
	if stride > 0.0 and _vat.is_locomotion_clip(resolved_name):
		_apply_locomotion_rate(stride, _vat.get_clip_fps(resolved_name), _vat.get_clip_frames(resolved_name))
	# Read once per clip ASSIGNMENT, not per frame — every man getting this
	# same clip shares the same counter-rotation.
	var clip_yaw: float = _pelvis_yaw_counter_rotation(resolved_name)
	for i in max_soldiers:
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			_soldier_clip[i] = clip_index
			# Same per-soldier stagger role as sprite_formation's time_offset.
			_soldier_clip_start[i] = _battle_time - _soldier_time_offsets[i] * 0.4
			_soldier_clip_yaw[i] = clip_yaw
			_update_instance_custom_data(i)
			_write_instance_transform(i)


## Radians to add to an instance's yaw so its pelvis reads at rest facing
## despite this clip's baked first-frame twist (see PELVIS_YAW_SIGN header
## comment for the space conversion this encodes). 0.0 for a null/unloaded
## vat or a clip the manifest didn't tag — a silent no-op, not an error.
func _pelvis_yaw_counter_rotation(resolved_clip_name: String) -> float:
	if _vat == null or not _vat.is_loaded():
		return 0.0
	return deg_to_rad(_vat.get_clip_pelvis_yaw(resolved_clip_name)) * PELVIS_YAW_SIGN


## Anti-foot-slide law (decree §I.7): playback rate = current velocity / the
## speed the clip was baked at (stride length / clip duration). Regiment root
## velocity isn't tracked inside Formation3D (only the parent Regiment knows
## its own move speed), so this reads _parent_regiment's current speed when
## present and otherwise leaves the rate at 1.0 (clip plays at its baked pace
## — correct for the standalone vertical slice, where nothing is marching).
func _apply_locomotion_rate(stride: float, clip_fps: float, clip_frames: int) -> void:
	if _material == null or stride <= 0.0 or clip_frames <= 0:
		return
	var baked_speed: float = stride / (float(clip_frames) / maxf(clip_fps, 0.001))
	var current_speed: float = 0.0
	if _parent_regiment and _parent_regiment.has_method("get_current_speed"):
		current_speed = float(_parent_regiment.get_current_speed())
	var rate: float = 1.0 if current_speed <= 0.0 else current_speed / maxf(baked_speed, 0.001)
	_material.set_shader_parameter("locomotion_rate_scale", rate)


func _update_instance(index: int) -> void:
	_write_instance_transform(index)
	_update_instance_custom_data(index)


func _write_instance_transform(index: int) -> void:
	if not _multimesh:
		return
	var basis := Basis(Vector3.UP, _soldier_yaw_jitter[index] + _soldier_clip_yaw[index])
	var xform := Transform3D(basis, _soldier_positions[index])
	_multimesh.set_instance_transform(index, xform)


## INSTANCE_CUSTOM layout (decree §1.2): x=clip index, y=clip start time,
## z=variant/tint bits (peppering, reserved beyond 0 today), w=flags.
func _update_instance_custom_data(index: int) -> void:
	if not _multimesh:
		return
	var clip: int = maxi(_soldier_clip[index], 0)
	var flags: int = 0
	var is_interior_dead: bool = _soldier_alive[index] < 0.5 and index < _multimesh.visible_instance_count
	if is_interior_dead:
		flags |= 2  # hidden bit — see vat_crowd.gdshader header
	var custom := Color(float(clip), _soldier_clip_start[index], 0.0, float(flags))
	_multimesh.set_instance_custom_data(index, custom)


func _update_soldier_terrain_positions() -> void:
	var terrain := TerrainHelperScript.get_terrain(get_tree())
	if not terrain:
		return

	if not _ground_snap_checked:
		_try_arm_ground_snap(terrain)

	if _ground_snap_armed:
		return  # shader owns Y now; this CPU resample is dead work (ported reasoning)

	var delta: float = get_process_delta_time()

	for i in max_soldiers:
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			var local := _soldier_positions[i]
			var world_pos: Vector3 = global_transform * Vector3(local.x, 0.0, local.z)
			var target_y: float = terrain.get_height_at(world_pos) + height_offset

			_soldier_target_heights[i] = target_y
			if not _heights_initialized:
				_soldier_current_heights[i] = target_y
			else:
				var height_diff: float = absf(_soldier_current_heights[i] - target_y)
				if height_diff > SOLDIER_HEIGHT_SNAP_THRESHOLD:
					_soldier_current_heights[i] = target_y
				else:
					_soldier_current_heights[i] = lerpf(
						_soldier_current_heights[i], target_y,
						SOLDIER_HEIGHT_LERP_SPEED * delta)

	_heights_initialized = true
	if not _ground_snap_armed:
		_apply_ground_heights()


func _refresh_obstacle_cache() -> void:
	_obstacle_centers.clear()
	_obstacle_radii.clear()

	var here: Vector3 = global_position
	var scan_sq: float = OBSTACLE_SCAN_RADIUS * OBSTACLE_SCAN_RADIUS
	for body in get_tree().get_nodes_in_group("navigation_geometry"):
		if body is not Node3D:
			continue
		var node3d := body as Node3D
		var to_body: Vector3 = node3d.global_position - here
		to_body.y = 0.0
		if to_body.length_squared() > scan_sq:
			continue
		if node3d.is_in_group("bridge_deck"):
			continue
		var radius: float = _footprint_radius(node3d)
		if radius <= 0.1:
			continue
		_obstacle_centers.append(node3d.global_position)
		_obstacle_radii.append(radius)


func _footprint_radius(body: Node3D) -> float:
	for child in body.get_children():
		if child is not CollisionShape3D:
			continue
		var shape: Shape3D = (child as CollisionShape3D).shape
		if shape is BoxShape3D:
			var s: Vector3 = (shape as BoxShape3D).size * 0.5
			var sc: Vector3 = body.global_transform.basis.get_scale()
			return maxf(s.x * absf(sc.x), s.z * absf(sc.z))
		elif shape is SphereShape3D:
			return (shape as SphereShape3D).radius
		elif shape is CylinderShape3D:
			return (shape as CylinderShape3D).radius
	return 0.0


func _update_obstacle_push() -> void:
	_has_active_push = false
	if _obstacle_centers.is_empty():
		for i in max_soldiers:
			_soldier_push_target[i] = Vector3.ZERO
		return

	var xform: Transform3D = global_transform
	for i in max_soldiers:
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			_soldier_push_target[i] = Vector3.ZERO
			continue
		var local := _soldier_positions[i]
		var world: Vector3 = xform * Vector3(local.x, 0.0, local.z)
		var push := Vector3.ZERO
		for o in _obstacle_centers.size():
			var center: Vector3 = _obstacle_centers[o]
			var need: float = _obstacle_radii[o] + OBSTACLE_CLEARANCE
			var away: Vector3 = world - center
			away.y = 0.0
			var dist: float = away.length()
			if dist >= need:
				continue
			if dist < 0.01:
				away = Vector3(cos(float(i)), 0.0, sin(float(i)))
				dist = 1.0
			push += away.normalized() * (need - dist)
		if push.length_squared() > 0.0001:
			_has_active_push = true
		_soldier_push_target[i] = push


func _apply_obstacle_push(delta: float) -> void:
	if not _multimesh:
		return
	var basis_inv: Basis = global_transform.basis.inverse()
	var t: float = clampf(PUSH_LERP_SPEED * delta, 0.0, 1.0)
	var still_moving: bool = false
	for i in max_soldiers:
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			continue
		var cur: Vector3 = _soldier_push[i]
		var tgt: Vector3 = _soldier_push_target[i]
		if cur.distance_squared_to(tgt) > 0.0001:
			cur = cur.lerp(tgt, t)
			_soldier_push[i] = cur
			still_moving = true
		if cur.length_squared() < 0.0001:
			continue
		var local_push: Vector3 = basis_inv * cur
		var pos: Vector3 = _soldier_positions[i] + Vector3(local_push.x, 0.0, local_push.z)
		var basis := Basis(Vector3.UP, _soldier_yaw_jitter[i] + _soldier_clip_yaw[i])
		_multimesh.set_instance_transform(i, Transform3D(basis, pos))
	if not still_moving and not _has_active_push:
		for i in max_soldiers:
			_soldier_push[i] = Vector3.ZERO
		_push_settled = true


## Hands soldier Y to the vertex shader once the terrain can supply a
## heightmap. Ported verbatim from sprite_formation.gd's _try_arm_ground_snap
## (decree §I.7, non-negotiable day-one law), adapted only for the mesh's own
## feet-at-origin convention (ground_anchor_offset = height_offset, not
## sprite_scale.y * 0.5 + height_offset).
func _try_arm_ground_snap(terrain: Node) -> void:
	if _material == null:
		return
	if not terrain.has_method("get_height_texture"):
		_ground_snap_checked = true
		return
	var tex: Texture2D = terrain.get_height_texture()
	if tex == null:
		return
	var params: Dictionary = terrain.get_height_shader_params()
	for key in params:
		_material.set_shader_parameter(key, params[key])
	_material.set_shader_parameter("terrain_heightmap", tex)
	_material.set_shader_parameter("ground_anchor_offset", height_offset)
	_material.set_shader_parameter("ground_snap_enabled", true)
	_ground_snap_checked = true
	_ground_snap_armed = true

	for i in max_soldiers:
		_soldier_positions[i].y = height_offset
		if _soldier_alive[i] > 0.5:
			_write_instance_transform(i)


func _apply_ground_heights() -> void:
	if not _heights_initialized or not _multimesh:
		return
	var root_y: float = global_position.y
	for i in max_soldiers:
		if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
			var local_y: float = _soldier_current_heights[i] - root_y
			if absf(_soldier_positions[i].y - local_y) > 0.005:
				_soldier_positions[i].y = local_y
				_write_instance_transform(i)


# === ARTILLERY CREW POSITIONING — ported verbatim ===

func set_artillery_crew_mode(piece_positions: Array[Vector3]) -> void:
	artillery_crew_mode = true
	artillery_piece_positions = piece_positions
	if piece_positions.size() > 0:
		_crew_per_piece = ceili(float(alive_count) / float(piece_positions.size()))
	_recalculate_artillery_crew_positions()


func _recalculate_artillery_crew_positions() -> void:
	if not artillery_crew_mode or artillery_piece_positions.is_empty():
		return

	var pieces_count := artillery_piece_positions.size()
	var alive_idx := 0
	for i in max_soldiers:
		if _soldier_alive[i] < 0.5 or _soldier_dead[i] > 0.5:
			continue
		var new_pos := _calculate_artillery_crew_position(alive_idx, pieces_count)
		_target_positions[i] = new_pos
		_soldier_positions[i] = new_pos
		_write_instance_transform(i)
		alive_idx += 1


func _calculate_artillery_crew_position(crew_index: int, pieces_count: int) -> Vector3:
	var crew_per_piece := ceili(float(alive_count) / float(pieces_count))
	var piece_index := mini(crew_index / crew_per_piece, pieces_count - 1)
	var local_index := crew_index % crew_per_piece

	var piece_pos := artillery_piece_positions[piece_index]

	var min_angle := PI * 0.25
	var max_angle := PI * 1.75
	var angle_range := max_angle - min_angle

	var base_angle := min_angle + (float(local_index) / float(crew_per_piece)) * angle_range
	var angle := base_angle + randf_range(-0.26, 0.26)

	var min_radius := 1.8
	var max_radius := 3.5
	var radius: float
	if local_index % 2 == 0:
		radius = randf_range(min_radius, min_radius + 0.6)
	else:
		radius = randf_range(max_radius - 0.6, max_radius)

	var offset := Vector3(sin(angle), 0, cos(angle)) * radius

	var local_x := piece_pos.x + offset.x
	var local_z := piece_pos.z + offset.z

	var y_pos := height_offset
	var terrain := TerrainHelperScript.get_terrain(get_tree())
	if terrain:
		var world_pos := Vector3(global_position.x + local_x, 0, global_position.z + local_z)
		var terrain_height: float = terrain.get_height_at(world_pos)
		y_pos = terrain_height - global_position.y + height_offset

	return Vector3(local_x, y_pos, local_z)


func update_artillery_piece_positions(piece_positions: Array[Vector3]) -> void:
	if not artillery_crew_mode:
		return
	artillery_piece_positions = piece_positions
	_recalculate_artillery_crew_positions()


# --- COMPATIBILITY METHODS ---

## Dummy property for interface compatibility with callers that duck-type
## the formation (sprite version's exact comment/behaviour).
var soldiers: Array[Node3D]:
	get:
		return []


func die() -> void:
	kill_soldiers(1)


# --- DEBUG METHODS ---
# debug_set_direction has no port — there is no direction index in 3D
# (facing is continuous root yaw). get_current_direction_index is dropped for
# the same reason; its only caller, scenes/unit_zoo_controller.gd, is a dev
# tool outside this migration wave.

func debug_cycle_animation() -> void:
	if _vat == null or not _vat.is_loaded():
		print("Formation3D: no VAT loaded, nothing to cycle")
		return
	var anims: Array[String] = ["idle", "walk", "attack", "death"]
	var current_index := anims.find(_current_animation)
	var next_index := (current_index + 1) % anims.size()
	var next_anim: String = anims[next_index]
	print("Formation3D: cycling to animation: ", next_anim)
	play_animation_all(next_anim)


func debug_get_status() -> Dictionary:
	var dead_count := 0
	var visible_count := 0
	for i in max_soldiers:
		if _soldier_dead[i] > 0.5:
			dead_count += 1
		if _soldier_alive[i] > 0.5:
			visible_count += 1
	return {
		"alive_count": alive_count,
		"dead_count": dead_count,
		"visible_count": visible_count,
		"max_soldiers": max_soldiers,
		"current_animation": _current_animation,
		"vat_loaded": _vat != null and _vat.is_loaded(),
		"vat_race": _vat.race if _vat != null else "",
	}
