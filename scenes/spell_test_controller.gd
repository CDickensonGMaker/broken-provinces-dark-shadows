# Spell Test Range - Interactive testing for spell-casting units
# Click to select caster, right-click to fire at target
# M key toggles between melee and spell mode
class_name SpellTestController
extends Node3D

# === CASTER REFERENCES ===
var casters: Dictionary = {}  # {name: Node3D (Regiment or marker)}
var caster_regiments: Dictionary = {}  # {name: Regiment} - actual Regiment nodes

# === SELECTION SYSTEM ===
var selected_caster: String = ""
var selection_indicator: MeshInstance3D

# === COMBAT MODE ===
enum CombatMode { MELEE, SPELL }
var combat_mode: CombatMode = CombatMode.SPELL

# === MANA UI ===
var mana_bar: ProgressBar = null
var mana_label: Label = null
var mode_label: Label = null

# === REGIMENT DATA PATHS ===
const CASTER_REGIMENT_MAP: Dictionary = {
	"AmberWizard": "res://battle_system/data/regiments/_unused/ambwiz_regiment.tres",
	"BrightWizard": "res://battle_system/data/regiments/_unused/briwiz_regiment.tres",
	"CelestialWizard": "res://battle_system/data/regiments/_unused/celwiz_regiment.tres",
	"Dragon": "res://battle_system/data/regiments/_unused/dragon_regiment.tres",
	"Wyvern": "res://battle_system/data/regiments/_unused/wyvern_regiment.tres",
	"EmpireGeneral": "res://battle_system/data/regiments/human_general_regiment.tres",
	"DwarfGeneral": "res://battle_system/data/regiments/lizard_general_regiment.tres",
	"OrcGeneral": "res://battle_system/data/regiments/horde_general_regiment.tres",
	"UndeadGeneral": "res://battle_system/data/regiments/undead_general_regiment.tres",
}

# === SPELL DATA PATHS ===
# Maps casters to their signature spell (beam/projectile attacks)
const CASTER_SPELL_MAP: Dictionary = {
	"AmberWizard": "res://battle_system/data/spells/death_ray.tres",  # Necromancy beam (green)
	"BrightWizard": "res://battle_system/data/spells/flame_ray.tres",  # Fire beam (orange)
	"CelestialWizard": "res://battle_system/data/spells/lightning_bolt.tres",  # Lightning beam (blue)
	"Dragon": "res://battle_system/data/spells/dragon_breath.tres",  # Fire breath
	"Wyvern": "res://battle_system/data/spells/fireball.tres",  # Poison breath (fire visual)
}

# Maps casters to their ground hazard spell (lasting AOE for 30 seconds)
const CASTER_HAZARD_MAP: Dictionary = {
	"AmberWizard": "res://battle_system/data/spells/corpse_mire.tres",  # Green necromancy pool
	"BrightWizard": "res://battle_system/data/spells/inferno_pool.tres",  # Fire ground hazard
	"CelestialWizard": "res://battle_system/data/spells/storm_field.tres",  # Lightning field
	"Dragon": "res://battle_system/data/spells/inferno_pool.tres",  # Fire ground hazard
	"Wyvern": "res://battle_system/data/spells/inferno_pool.tres",  # Fire ground hazard
}

# Loaded spell data cache
var caster_spells: Dictionary = {}  # {caster_name: SpellData} - Primary spell
var caster_hazard_spells: Dictionary = {}  # {caster_name: SpellData} - Ground hazard spell
var use_hazard_spell: bool = false  # Toggle with H key

# Regiment scene for spawning
var regiment_scene: PackedScene

# === CASTER CONFIGURATION ===
# Maps caster name to: [hotkey, projectile_type, speed, arc_height, max_range, display_name]
# Ranges: Wizards=40, Dragon=25, Wyvern=18, Generals=0
# NOTE: arc_height = 0.0 for straight-line spell trajectories (not arrows)
var CASTER_FIRE_CONFIG: Dictionary = {
	"AmberWizard": [1, Projectile.ProjectileType.MAGIC, 50.0, 0.0, 40, "Amber Wizard"],
	"BrightWizard": [2, Projectile.ProjectileType.FLAME, 55.0, 0.0, 40, "Bright Wizard"],
	"CelestialWizard": [3, Projectile.ProjectileType.MAGIC, 60.0, 0.0, 40, "Celestial Wizard"],
	"Dragon": [4, Projectile.ProjectileType.FLAME, 45.0, 0.0, 25, "Dragon"],
	"Wyvern": [5, Projectile.ProjectileType.FLAME, 40.0, 0.0, 18, "Wyvern"],
	"EmpireGeneral": [6, Projectile.ProjectileType.MAGIC, 0.0, 0.0, 0, "Empire General (Melee)"],
	"DwarfGeneral": [7, Projectile.ProjectileType.MAGIC, 0.0, 0.0, 0, "Dwarf General (Melee)"],
	"OrcGeneral": [8, Projectile.ProjectileType.MAGIC, 0.0, 0.0, 0, "Orc General (Melee)"],
	"UndeadGeneral": [9, Projectile.ProjectileType.MAGIC, 0.0, 0.0, 0, "Undead General (Melee)"],
}

# Projectile scale per caster type
const PROJECTILE_SCALE_CONFIG: Dictionary = {
	"AmberWizard": 1.0,
	"BrightWizard": 1.2,
	"CelestialWizard": 1.0,
	"Dragon": 2.0,
	"Wyvern": 1.5,
}

# Damage type mapping for spell visuals (determines sprite atlas)
# 0=FIRE, 1=ICE, 2=LIGHTNING, 3=HOLY, 4=DARK, 5=PHYSICAL
const CASTER_DAMAGE_TYPE: Dictionary = {
	"AmberWizard": 4,      # DARK (necromancy - green death ray)
	"BrightWizard": 0,     # FIRE (orange flame ray)
	"CelestialWizard": 2,  # LIGHTNING (blue bolt)
	"Dragon": 0,           # FIRE (breath)
	"Wyvern": 0,           # FIRE (fire breath)
}

# === FIRING SYSTEM ===
var projectile_scene: PackedScene
var hit_stats_label: Label3D
var total_hits: int = 0
var shots_fired: int = 0
var selected_target_idx: int = 0

# Range target configuration - matches actual spell/breath ranges
const RANGE_DISTANCES: Array[int] = [18, 25, 40]  # Wyvern, Dragon, Wizards
const CASTER_START_Z: float = 5.0  # Casters are positioned at z=5
var range_targets: Dictionary = {}

# Track active projectiles
var _active_projectiles: Array = []

# UI
var ui_container: Control


func _ready():
	print("[SpellTest] ============ SPELL TEST STARTING ============")

	# Preload regiment scene for spawning sprite-based units
	regiment_scene = preload("res://battle_system/nodes/regiment.tscn")

	# Find caster nodes and spawn Regiment sprites
	_find_casters()

	# Create selection indicator
	_create_selection_indicator()

	# Setup firing system
	_setup_firing_system()

	# Create UI
	_create_ui()

	# Set initial camera zoom
	var battle_camera = get_node_or_null("BattleCamera")
	if battle_camera:
		battle_camera.current_zoom = 50.0

	# Select first ranged caster by default
	if casters.has("AmberWizard"):
		_select_caster("AmberWizard")

	print("[SpellTest] Scene loaded successfully!")
	print("  Keys 1-9: Select caster")
	print("  LMB: Click to select caster")
	print("  RMB: Fire spell at target (SPELL mode) / Attack target (MELEE mode)")
	print("  M: Toggle MELEE/SPELL mode")
	print("  H: Toggle BEAM/HAZARD spell (30s ground effect)")
	print("  Q/E: Change target distance")
	print("  R: Reset stats")
	print("  Current mode: SPELL [BEAM]")


func _find_casters():
	for caster_name in CASTER_FIRE_CONFIG.keys():
		var marker_node = get_node_or_null(caster_name)
		if not marker_node:
			push_warning("[SpellTest] Could not find marker: " + caster_name)
			continue

		# Hide the CSG cylinder marker
		var csg_marker = marker_node.get_node_or_null("Marker")
		if csg_marker:
			csg_marker.visible = false

		# Try to spawn a Regiment with proper sprites
		var regiment = _spawn_regiment_for_caster(caster_name, marker_node.global_position)
		if regiment:
			casters[caster_name] = regiment
			caster_regiments[caster_name] = regiment
			print("[SpellTest] Spawned Regiment: %s (Range: %d)" % [caster_name, int(regiment.data.range_distance)])
		else:
			# Fallback to marker node if regiment spawning fails
			casters[caster_name] = marker_node
			print("[SpellTest] Using marker (no regiment): ", caster_name)

		# Load spell data for this caster
		_load_caster_spell(caster_name)


func _load_caster_spell(caster_name: String) -> void:
	var regiment: Regiment = caster_regiments.get(caster_name)

	# Load primary spell (beam/projectile)
	var spell_path: String = CASTER_SPELL_MAP.get(caster_name, "")
	if not spell_path.is_empty():
		var spell_data: SpellData = load(spell_path)
		if spell_data:
			caster_spells[caster_name] = spell_data
			if regiment and regiment.abilities:
				regiment.abilities.add_spell(spell_data)
				print("[SpellTest] Loaded primary spell for %s: %s (Mana: %.0f)" % [
					caster_name, spell_data.display_name, spell_data.mana_cost
				])

	# Load ground hazard spell (lasting AOE)
	var hazard_path: String = CASTER_HAZARD_MAP.get(caster_name, "")
	if not hazard_path.is_empty():
		var hazard_data: SpellData = load(hazard_path)
		if hazard_data:
			caster_hazard_spells[caster_name] = hazard_data
			if regiment and regiment.abilities:
				regiment.abilities.add_spell(hazard_data)
				print("[SpellTest] Loaded hazard spell for %s: %s (Duration: %.0fs)" % [
					caster_name, hazard_data.display_name, hazard_data.hazard_duration
				])


func _spawn_regiment_for_caster(caster_name: String, spawn_pos: Vector3) -> Regiment:
	if not regiment_scene:
		push_warning("[SpellTest] Regiment scene not loaded")
		return null

	var regiment_data_path: String = CASTER_REGIMENT_MAP.get(caster_name, "")
	if regiment_data_path.is_empty():
		push_warning("[SpellTest] No regiment data path for: " + caster_name)
		return null

	# Load regiment data
	var regiment_data: RegimentData = load(regiment_data_path)
	if not regiment_data:
		push_warning("[SpellTest] Failed to load regiment data: " + regiment_data_path)
		return null

	# Instantiate regiment
	var regiment: Regiment = regiment_scene.instantiate()
	regiment.name = "Regiment_" + caster_name
	regiment.data = regiment_data
	regiment.use_sprite_soldiers = true
	regiment.is_player_controlled = false  # Static display, no AI
	add_child(regiment)

	# Position at spawn location
	regiment.global_position = spawn_pos

	# Update CASTER_FIRE_CONFIG with actual range from data (for dynamic verification)
	var config = CASTER_FIRE_CONFIG.get(caster_name)
	if config:
		var actual_range: int = int(regiment_data.range_distance)
		if config[4] != actual_range:
			print("[SpellTest] Range mismatch for %s: Config=%d, Data=%d - using data value" % [
				caster_name, config[4], actual_range
			])
			# Note: We don't modify the config here to preserve projectile settings
			# but we log the discrepancy for debugging

	return regiment


func _create_selection_indicator():
	selection_indicator = MeshInstance3D.new()
	selection_indicator.name = "SelectionIndicator"

	# Create torus mesh for ring effect
	var torus = TorusMesh.new()
	torus.inner_radius = 2.0
	torus.outer_radius = 2.5
	torus.rings = 16
	torus.ring_segments = 32
	selection_indicator.mesh = torus

	# Glowing purple material (magical)
	var mat = StandardMaterial3D.new()
	mat.albedo_color = Color(0.6, 0.2, 1.0, 0.8)
	mat.emission_enabled = true
	mat.emission = Color(0.5, 0.1, 0.8)
	mat.emission_energy_multiplier = 2.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	selection_indicator.material_override = mat

	# Position flat on ground
	selection_indicator.rotation_degrees.x = 90
	selection_indicator.visible = false
	add_child(selection_indicator)


func _select_caster(caster_name: String):
	if not casters.has(caster_name):
		return

	selected_caster = caster_name
	var caster = casters[caster_name]

	# Move selection indicator to caster
	selection_indicator.global_position = caster.global_position + Vector3(0, 0.1, 0)
	selection_indicator.visible = true

	var config = CASTER_FIRE_CONFIG[caster_name]
	var display_name: String = config[5]

	# Get ACTUAL range from RegimentData, not hardcoded config
	var regiment: Regiment = caster_regiments.get(caster_name)
	var max_range: float = 0.0
	if regiment and regiment.data:
		max_range = regiment.data.range_distance
	else:
		max_range = config[4]  # Fallback to config

	# Build status message with mana info
	var status_msg: String = ""
	var status_color: Color = Color(0.5, 0.3, 1.0)

	if regiment and regiment.mana:
		var spell: SpellData = caster_spells.get(caster_name)
		var spell_cost: float = spell.mana_cost if spell else 0.0
		status_msg = "Selected: %s (Mana: %.0f, Cost: %.0f)" % [display_name, regiment.mana.current_mana, spell_cost]
	elif max_range > 0:
		status_msg = "Selected: %s (Range: %.0f)" % [display_name, max_range]
	else:
		status_msg = "Selected: %s (MELEE ONLY)" % display_name
		status_color = Color(1.0, 0.5, 0.5)

	_show_status(status_msg, status_color)

	# Update mana display
	_update_mana_display()

	print("[SpellTest] Selected: %s (Range: %.0f, Has Mana: %s)" % [
		caster_name, max_range, "Yes" if regiment and regiment.mana else "No"
	])


# =============================================================================
# FIRING SYSTEM
# =============================================================================

func _setup_firing_system():
	# Load projectile scene
	projectile_scene = preload("res://battle_system/nodes/projectile.tscn")
	if not projectile_scene:
		push_warning("[SpellTest] Could not load projectile scene!")
		return

	# Get hit stats label
	hit_stats_label = get_node_or_null("HitStats")

	# Create range targets
	_create_range_targets()

	# Create range markers on ground
	_create_range_markers()

	# Select first target by default
	_select_target(0)


func _create_range_targets():
	var targets_parent = get_node_or_null("RangeTargets")
	if not targets_parent:
		targets_parent = Node3D.new()
		targets_parent.name = "RangeTargets"
		add_child(targets_parent)

	for i in range(RANGE_DISTANCES.size()):
		var dist: int = RANGE_DISTANCES[i]
		var target_data = _create_single_target(targets_parent, dist, i)
		range_targets[dist] = target_data


func _create_single_target(parent: Node3D, distance: int, index: int) -> Dictionary:
	# Create target container
	# Position targets so they're actually 'distance' units from casters (who are at z=5)
	var target = Node3D.new()
	target.name = "Target_%d" % distance
	var target_z: float = CASTER_START_Z - float(distance)  # e.g., 5 - 18 = -13
	target.position = Vector3(0, 4, target_z)
	parent.add_child(target)

	# Create target board (CSGBox)
	var board = CSGBox3D.new()
	board.name = "Board"
	board.size = Vector3(10, 8, 0.5)
	target.add_child(board)

	# Create colored material - purple/magical theme
	var mat = StandardMaterial3D.new()
	var hue = 0.75 + float(index) / float(RANGE_DISTANCES.size()) * 0.15  # Purple to pink
	mat.albedo_color = Color.from_hsv(hue, 0.7, 0.8)
	board.material = mat

	# Create bullseye rings
	_create_bullseye(target)

	# Create distance label above target
	var dist_label = Label3D.new()
	dist_label.name = "DistLabel"
	dist_label.position = Vector3(0, 6, 0)
	dist_label.text = "%d units" % distance
	dist_label.font_size = 72
	dist_label.outline_size = 8
	dist_label.modulate = Color.WHITE
	target.add_child(dist_label)

	# Create hits label below target
	var hits_label = Label3D.new()
	hits_label.name = "HitsLabel"
	hits_label.position = Vector3(0, -5, 0)
	hits_label.text = "Hits: 0"
	hits_label.font_size = 48
	hits_label.modulate = Color(0.5, 1.0, 0.5)
	target.add_child(hits_label)

	# Create support post
	var post = CSGBox3D.new()
	post.name = "Post"
	post.size = Vector3(0.5, 8, 0.5)
	post.position = Vector3(0, -4, 0)
	var post_mat = StandardMaterial3D.new()
	post_mat.albedo_color = Color(0.3, 0.2, 0.4)
	post.material = post_mat
	target.add_child(post)

	return {
		"node": target,
		"board": board,
		"hits": 0,
		"label": hits_label,
		"distance": distance
	}


func _create_bullseye(target: Node3D):
	var ring_sizes = [4.0, 2.5, 1.0]
	var ring_colors = [Color(0.8, 0.6, 1.0), Color(0.5, 0.2, 0.8), Color(1.0, 1.0, 1.0)]

	for i in range(ring_sizes.size()):
		var ring = CSGCylinder3D.new()
		ring.name = "Ring_%d" % i
		ring.radius = ring_sizes[i]
		ring.height = 0.1
		ring.rotation_degrees.x = 90
		ring.position.z = -0.3 - (i * 0.05)

		var ring_mat = StandardMaterial3D.new()
		ring_mat.albedo_color = ring_colors[i]
		ring.material = ring_mat
		target.add_child(ring)


func _create_range_markers():
	for dist in RANGE_DISTANCES:
		# Calculate z position relative to caster start position
		var marker_z: float = CASTER_START_Z - float(dist)

		# Distance marker line
		var line = CSGBox3D.new()
		line.name = "RangeLine_%d" % dist
		line.size = Vector3(80, 0.1, 0.3)
		line.position = Vector3(0, 0.05, marker_z)

		var line_mat = StandardMaterial3D.new()
		line_mat.albedo_color = Color(0.6, 0.4, 0.8, 0.8)
		line.material = line_mat
		add_child(line)

		# Distance number on ground (left side)
		var ground_label = Label3D.new()
		ground_label.name = "GroundLabel_%d" % dist
		ground_label.position = Vector3(-45, 0.5, marker_z)
		ground_label.text = "%d" % dist
		ground_label.font_size = 96
		ground_label.rotation_degrees.x = -90
		ground_label.modulate = Color(0.7, 0.5, 1.0)
		add_child(ground_label)

		# Right side marker
		var ground_label_r = Label3D.new()
		ground_label_r.name = "GroundLabelR_%d" % dist
		ground_label_r.position = Vector3(45, 0.5, marker_z)
		ground_label_r.text = "%d" % dist
		ground_label_r.font_size = 96
		ground_label_r.rotation_degrees.x = -90
		ground_label_r.modulate = Color(0.7, 0.5, 1.0)
		add_child(ground_label_r)


func _select_target(index: int):
	selected_target_idx = clampi(index, 0, RANGE_DISTANCES.size() - 1)
	var selected_dist = RANGE_DISTANCES[selected_target_idx]

	# Update target visuals - highlight selected
	for dist in range_targets.keys():
		var data = range_targets[dist]
		var board = data["board"] as CSGBox3D
		if board and board.material:
			var mat = board.material as StandardMaterial3D
			if dist == selected_dist:
				mat.emission_enabled = true
				mat.emission = Color(0.8, 0.5, 1.0)
				mat.emission_energy_multiplier = 0.5
			else:
				mat.emission_enabled = false

	_update_stats_display()
	print("[SpellTest] Selected target: %d units" % selected_dist)


func _input(event):
	# Handle mouse clicks for selection and firing
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_handle_left_click(event.position)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			_handle_right_click(event.position)
		return

	if not (event is InputEventKey and event.pressed and not event.echo):
		return

	# Handle caster selection hotkeys (1-9)
	var key_index: int = -1
	match event.keycode:
		KEY_1: key_index = 1
		KEY_2: key_index = 2
		KEY_3: key_index = 3
		KEY_4: key_index = 4
		KEY_5: key_index = 5
		KEY_6: key_index = 6
		KEY_7: key_index = 7
		KEY_8: key_index = 8
		KEY_9: key_index = 9
		KEY_Q:
			_select_target(selected_target_idx - 1)
			return
		KEY_E:
			_select_target(selected_target_idx + 1)
			return
		KEY_R:
			_reset_stats()
			return
		KEY_M:
			_toggle_combat_mode()
			return
		KEY_H:
			_toggle_hazard_mode()
			return

	if key_index > 0:
		# Find caster with this hotkey
		for caster_name in CASTER_FIRE_CONFIG.keys():
			if CASTER_FIRE_CONFIG[caster_name][0] == key_index:
				_select_caster(caster_name)
				break


func _handle_left_click(screen_pos: Vector2):
	var camera = get_viewport().get_camera_3d()
	if not camera:
		return

	var from = camera.project_ray_origin(screen_pos)
	var to = from + camera.project_ray_normal(screen_pos) * 200.0

	var best_caster: String = ""
	var best_dist: float = INF

	for caster_name in casters.keys():
		var caster = casters[caster_name]
		var caster_pos = caster.global_position

		var closest_point = _closest_point_on_ray(from, to, caster_pos)
		var dist_to_caster = closest_point.distance_to(caster_pos)

		if dist_to_caster < 4.0:
			var dist_to_camera = from.distance_to(caster_pos)
			if dist_to_camera < best_dist:
				best_dist = dist_to_camera
				best_caster = caster_name

	if best_caster != "":
		_select_caster(best_caster)


func _handle_right_click(screen_pos: Vector2):
	if selected_caster == "":
		_show_status("Select a caster first (left-click or 1-9)", Color.YELLOW)
		return

	# Check if unit can perform the action based on combat mode
	var config = CASTER_FIRE_CONFIG.get(selected_caster, [])
	var regiment: Regiment = caster_regiments.get(selected_caster)

	if combat_mode == CombatMode.SPELL:
		# In spell mode, check if unit has spells/mana
		if not caster_spells.has(selected_caster):
			_show_status("This unit has no spells! Press M for MELEE mode", Color.RED)
			return
		if regiment and not regiment.mana:
			_show_status("This unit has no mana pool! Press M for MELEE mode", Color.RED)
			return

	var camera = get_viewport().get_camera_3d()
	if not camera:
		return

	# Raycast to find ground position
	var from = camera.project_ray_origin(screen_pos)
	var dir = camera.project_ray_normal(screen_pos)

	if abs(dir.y) < 0.001:
		return

	var t = -from.y / dir.y
	if t < 0:
		return

	var ground_pos = from + dir * t

	# Execute action based on mode
	_fire_at_position(ground_pos)


func _closest_point_on_ray(ray_origin: Vector3, ray_end: Vector3, point: Vector3) -> Vector3:
	var ray_dir = (ray_end - ray_origin).normalized()
	var ray_len = ray_origin.distance_to(ray_end)
	var to_point = point - ray_origin
	var projection = to_point.dot(ray_dir)
	projection = clampf(projection, 0, ray_len)
	return ray_origin + ray_dir * projection


func _toggle_combat_mode():
	## Toggle between MELEE and SPELL combat modes.
	if combat_mode == CombatMode.SPELL:
		combat_mode = CombatMode.MELEE
		_show_status("Combat Mode: MELEE - Right-click to attack", Color(1.0, 0.5, 0.3))
	else:
		combat_mode = CombatMode.SPELL
		_show_status("Combat Mode: SPELL - Right-click to cast spells", Color(0.5, 0.3, 1.0))

	_update_mode_display()
	print("[SpellTest] Combat mode: %s" % ("MELEE" if combat_mode == CombatMode.MELEE else "SPELL"))


func _toggle_hazard_mode():
	## Toggle between beam spells and ground hazard spells.
	use_hazard_spell = not use_hazard_spell
	var spell_type: String = "HAZARD (30s ground)" if use_hazard_spell else "BEAM (direct)"
	var color: Color = Color(1.0, 0.5, 0.1) if use_hazard_spell else Color(0.5, 0.3, 1.0)
	_show_status("Spell Type: %s (H to toggle)" % spell_type, color)
	_update_mode_display()
	print("[SpellTest] Spell type: %s" % spell_type)


func _update_mode_display():
	## Update the mode label in the UI.
	if mode_label:
		if combat_mode == CombatMode.MELEE:
			mode_label.text = "MODE: MELEE (M to toggle)"
			mode_label.modulate = Color(1.0, 0.5, 0.3)
		else:
			var spell_type: String = "HAZARD" if use_hazard_spell else "BEAM"
			mode_label.text = "MODE: SPELL [%s] (M/H)" % spell_type
			mode_label.modulate = Color(1.0, 0.5, 0.1) if use_hazard_spell else Color(0.5, 0.3, 1.0)


func _fire_at_position(target_pos: Vector3):
	if selected_caster == "":
		return

	var regiment: Regiment = caster_regiments.get(selected_caster)
	if not regiment:
		_show_status("No regiment for this caster!", Color.RED)
		return

	# Handle MELEE mode - just show status since we don't have enemies
	if combat_mode == CombatMode.MELEE:
		_show_status("MELEE mode: Would attack at (%.0f, %.0f)" % [target_pos.x, target_pos.z], Color(1.0, 0.5, 0.3))
		return

	# SPELL mode - use the regiment's spell system
	# Choose spell based on hazard toggle (H key)
	var spell_data: SpellData = null
	if use_hazard_spell and caster_hazard_spells.has(selected_caster):
		spell_data = caster_hazard_spells.get(selected_caster)
	else:
		spell_data = caster_spells.get(selected_caster)

	if not spell_data:
		_show_status("No spell available for this caster!", Color.RED)
		return

	# Check if caster has mana system
	if regiment.mana == null:
		_show_status("This unit has no mana pool!", Color.RED)
		return

	# Check mana cost
	if spell_data.mana_cost > 0.0 and not regiment.mana.can_cast(spell_data.mana_cost):
		_show_status("Not enough mana! (%.0f/%.0f needed)" % [regiment.mana.current_mana, spell_data.mana_cost], Color.RED)
		return

	# Check range
	var dist = regiment.global_position.distance_to(target_pos)
	var spell_range: float = spell_data.range_distance
	if dist > spell_range:
		_show_status("Out of range! (%.0f > %.0f)" % [dist, spell_range], Color.RED)
		return

	# Use the regiment's spell system to cast
	var success: bool = regiment.cast_spell(spell_data, target_pos)

	if success:
		shots_fired += 1
		_update_stats_display()
		_update_mana_display()
		_show_status("Cast %s at (%.0f, %.0f) - Mana: %.0f/%.0f" % [
			spell_data.display_name, target_pos.x, target_pos.z,
			regiment.mana.current_mana, regiment.mana.MAX_MANA
		], Color(0.6, 0.3, 1.0))
		print("[SpellTest] Cast %s from %s - Mana: %.0f/%.0f" % [
			spell_data.display_name, selected_caster,
			regiment.mana.current_mana, regiment.mana.MAX_MANA
		])
	else:
		_show_status("Spell failed to cast! Check cooldown/mana", Color.RED)


func _on_projectile_returned(projectile: Projectile):
	_active_projectiles.erase(projectile)
	if is_instance_valid(projectile):
		projectile.queue_free()


func _register_hit(distance: int):
	if range_targets.has(distance):
		range_targets[distance]["hits"] += 1
		var label = range_targets[distance]["label"] as Label3D
		if label:
			label.text = "Hits: %d" % range_targets[distance]["hits"]

	total_hits += 1
	_update_stats_display()
	print("[SpellTest] HIT at %d units! Total: %d/%d" % [distance, total_hits, shots_fired])


func _reset_stats():
	total_hits = 0
	shots_fired = 0
	for dist in range_targets.keys():
		range_targets[dist]["hits"] = 0
		var label = range_targets[dist]["label"] as Label3D
		if label:
			label.text = "Hits: 0"

	# Reset mana for all casters
	for caster_name in caster_regiments.keys():
		var regiment: Regiment = caster_regiments[caster_name]
		if regiment and regiment.mana:
			regiment.mana.reset()

	# Reset spell cooldowns
	for caster_name in caster_regiments.keys():
		var regiment: Regiment = caster_regiments[caster_name]
		if regiment and regiment.abilities and regiment.abilities.spell_manager:
			regiment.abilities.spell_manager.reset_cooldowns()

	_update_stats_display()
	_update_mana_display()
	_show_status("Stats & Mana reset!", Color(0.5, 1.0, 0.5))


func _update_stats_display():
	if not hit_stats_label:
		return

	var accuracy: float = 0.0
	if shots_fired > 0:
		accuracy = (float(total_hits) / float(shots_fired)) * 100.0

	var selected_dist = RANGE_DISTANCES[selected_target_idx]

	hit_stats_label.text = "Target: %d units\nHits: %d | Shots: %d\nAccuracy: %.1f%%" % [
		selected_dist, total_hits, shots_fired, accuracy
	]


func _update_mana_display():
	## Update the mana bar UI based on selected caster.
	if not mana_bar or not mana_label:
		return

	var regiment: Regiment = caster_regiments.get(selected_caster)
	if not regiment or not regiment.mana:
		mana_bar.visible = false
		mana_label.text = "No Mana Pool"
		mana_label.modulate = Color(0.5, 0.5, 0.5)
		return

	mana_bar.visible = true
	mana_bar.value = regiment.mana.get_ratio() * 100.0

	# Color the bar based on mana level
	var mana_ratio: float = regiment.mana.get_ratio()
	if mana_ratio < 0.25:
		mana_bar.modulate = Color(1.0, 0.3, 0.3)  # Red - low
	elif mana_ratio < 0.5:
		mana_bar.modulate = Color(1.0, 0.7, 0.3)  # Orange - medium
	else:
		mana_bar.modulate = Color(0.3, 0.5, 1.0)  # Blue - good

	# Get spell cost for context
	var spell: SpellData = caster_spells.get(selected_caster)
	var spell_cost: float = spell.mana_cost if spell else 0.0
	var casts_remaining: int = int(regiment.mana.current_mana / spell_cost) if spell_cost > 0.0 else 0

	mana_label.text = "Mana: %.0f/%.0f (%d casts)" % [
		regiment.mana.current_mana, regiment.mana.MAX_MANA, casts_remaining
	]
	mana_label.modulate = Color(0.4, 0.6, 1.0)


func _spawn_impact_effect(impact_pos: Vector3, damage_type: int, aoe_radius: float = 8.0):
	# Try using SpellEffects autoload if available
	var spell_effects = get_node_or_null("/root/SpellEffects")
	if spell_effects and spell_effects.has_method("spawn_impact_burst"):
		spell_effects.spawn_impact_burst(impact_pos, damage_type, aoe_radius, self)

	# Always create our own AOE explosion effect for visibility
	_spawn_aoe_explosion(impact_pos, damage_type, aoe_radius)


func _spawn_aoe_explosion(impact_pos: Vector3, damage_type: int, aoe_radius: float):
	## Create a visually impressive AOE explosion effect

	# Get color based on damage type
	var primary_color: Color
	var secondary_color: Color
	match damage_type:
		0:  # FIRE
			primary_color = Color(1.0, 0.5, 0.1)
			secondary_color = Color(1.0, 0.2, 0.0)
		1:  # ICE
			primary_color = Color(0.4, 0.7, 1.0)
			secondary_color = Color(0.2, 0.4, 0.9)
		2:  # LIGHTNING
			primary_color = Color(0.8, 0.9, 1.0)
			secondary_color = Color(0.3, 0.6, 1.0)
		3:  # HOLY
			primary_color = Color(1.0, 0.95, 0.7)
			secondary_color = Color(1.0, 0.8, 0.4)
		4:  # DARK
			primary_color = Color(0.5, 0.2, 0.8)
			secondary_color = Color(0.3, 0.1, 0.5)
		5:  # PHYSICAL
			primary_color = Color(0.8, 0.6, 0.4)
			secondary_color = Color(0.6, 0.4, 0.2)
		_:
			primary_color = Color(0.6, 0.3, 1.0)
			secondary_color = Color(0.4, 0.2, 0.8)

	# Create explosion container
	var explosion_root = Node3D.new()
	explosion_root.name = "AOE_Explosion"
	add_child(explosion_root)
	explosion_root.global_position = impact_pos

	# 1. Central flash (bright sphere that expands then fades)
	var flash = _create_explosion_flash(primary_color, aoe_radius)
	explosion_root.add_child(flash)

	# 2. Expanding ring on ground (shows AOE radius)
	var ring = _create_aoe_ring(primary_color, aoe_radius)
	explosion_root.add_child(ring)

	# 3. Particle burst (debris/sparks flying outward)
	var particles = _create_explosion_particles(primary_color, secondary_color, aoe_radius)
	explosion_root.add_child(particles)

	# 4. Rising smoke/energy column
	var column = _create_energy_column(primary_color, aoe_radius)
	explosion_root.add_child(column)

	# Animate and cleanup
	_animate_explosion(explosion_root, flash, ring, aoe_radius)


func _create_explosion_flash(color: Color, radius: float) -> MeshInstance3D:
	var flash = MeshInstance3D.new()
	var sphere = SphereMesh.new()
	sphere.radius = radius * 0.3
	sphere.height = radius * 0.6
	sphere.radial_segments = 16
	sphere.rings = 8
	flash.mesh = sphere

	var mat = StandardMaterial3D.new()
	mat.albedo_color = color
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = 5.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flash.material_override = mat

	return flash


func _create_aoe_ring(color: Color, radius: float) -> MeshInstance3D:
	var ring = MeshInstance3D.new()
	var torus = TorusMesh.new()
	torus.inner_radius = radius * 0.85
	torus.outer_radius = radius
	torus.rings = 32
	torus.ring_segments = 32
	ring.mesh = torus

	var mat = StandardMaterial3D.new()
	mat.albedo_color = Color(color.r, color.g, color.b, 0.8)
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = 3.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = mat

	# Lay flat on ground
	ring.rotation_degrees.x = 90
	ring.position.y = 0.1
	ring.scale = Vector3(0.1, 0.1, 0.1)  # Start small, will expand

	return ring


func _create_explosion_particles(primary: Color, secondary: Color, radius: float) -> GPUParticles3D:
	var particles = GPUParticles3D.new()
	particles.emitting = true
	particles.one_shot = true
	particles.explosiveness = 0.95
	particles.amount = int(48 * (radius / 8.0))  # More particles for bigger explosions
	particles.lifetime = 1.2

	var mat = ParticleProcessMaterial.new()
	mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	mat.emission_sphere_radius = radius * 0.2
	mat.direction = Vector3(0, 1, 0)
	mat.spread = 180.0
	mat.initial_velocity_min = radius * 2.0
	mat.initial_velocity_max = radius * 4.0
	mat.gravity = Vector3(0, -15, 0)
	mat.damping_min = 2.0
	mat.damping_max = 5.0
	mat.scale_min = 0.3
	mat.scale_max = 0.8 * (radius / 8.0)

	# Color gradient from primary to secondary
	var gradient = Gradient.new()
	gradient.add_point(0.0, primary)
	gradient.add_point(0.5, secondary)
	gradient.add_point(1.0, Color(secondary.r, secondary.g, secondary.b, 0.0))
	var grad_tex = GradientTexture1D.new()
	grad_tex.gradient = gradient
	mat.color_ramp = grad_tex

	particles.process_material = mat

	# Particle mesh
	var mesh = SphereMesh.new()
	mesh.radius = 0.2
	mesh.height = 0.4
	particles.draw_pass_1 = mesh

	return particles


func _create_energy_column(color: Color, radius: float) -> GPUParticles3D:
	var column = GPUParticles3D.new()
	column.emitting = true
	column.one_shot = true
	column.explosiveness = 0.3
	column.amount = 24
	column.lifetime = 1.5

	var mat = ParticleProcessMaterial.new()
	mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	mat.emission_ring_radius = radius * 0.3
	mat.emission_ring_inner_radius = 0.0
	mat.emission_ring_height = 0.5
	mat.emission_ring_axis = Vector3(0, 1, 0)
	mat.direction = Vector3(0, 1, 0)
	mat.spread = 15.0
	mat.initial_velocity_min = 8.0
	mat.initial_velocity_max = 15.0
	mat.gravity = Vector3(0, 2, 0)  # Rise upward
	mat.scale_min = 0.5
	mat.scale_max = 1.5

	# Fade out
	var alpha_curve = Curve.new()
	alpha_curve.add_point(Vector2(0.0, 1.0))
	alpha_curve.add_point(Vector2(0.5, 0.8))
	alpha_curve.add_point(Vector2(1.0, 0.0))
	var alpha_tex = CurveTexture.new()
	alpha_tex.curve = alpha_curve
	mat.alpha_curve = alpha_tex

	mat.color = Color(color.r, color.g, color.b, 0.6)
	column.process_material = mat

	var mesh = SphereMesh.new()
	mesh.radius = 0.3
	mesh.height = 0.6
	column.draw_pass_1 = mesh

	return column


func _animate_explosion(root: Node3D, flash: MeshInstance3D, ring: MeshInstance3D, radius: float):
	# Animate flash expanding then fading
	var flash_tween = create_tween()
	flash_tween.set_parallel(true)
	flash_tween.tween_property(flash, "scale", Vector3(3.0, 3.0, 3.0), 0.15)
	flash_tween.tween_property(flash.material_override, "albedo_color:a", 0.0, 0.4)
	flash_tween.tween_property(flash.material_override, "emission_energy_multiplier", 0.0, 0.4)

	# Animate ring expanding to show AOE radius
	var ring_tween = create_tween()
	ring_tween.set_parallel(true)
	ring_tween.tween_property(ring, "scale", Vector3(1.0, 1.0, 1.0), 0.3).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	ring_tween.tween_property(ring.material_override, "albedo_color:a", 0.0, 0.8).set_delay(0.2)

	# Cleanup after effects finish
	get_tree().create_timer(2.0).timeout.connect(func():
		if is_instance_valid(root):
			root.queue_free()
	)


func _process(delta):
	# Update mana for all caster regiments (they regenerate mana)
	for caster_name in caster_regiments.keys():
		var regiment: Regiment = caster_regiments[caster_name]
		if regiment and regiment.mana:
			regiment.mana.update(delta)

	# Update mana display if a caster is selected
	if selected_caster != "":
		_update_mana_display()

	# Check projectiles for target collision
	var to_remove: Array = []

	for proj in _active_projectiles:
		if not is_instance_valid(proj) or not proj.is_active:
			to_remove.append(proj)
			continue

		for dist in range_targets.keys():
			var target_data = range_targets[dist]
			var target_node = target_data["node"] as Node3D
			if not target_node:
				continue

			var target_pos = target_node.global_position
			var proj_dist = proj.global_position.distance_to(target_pos)

			var hit_radius: float = 6.0

			if proj_dist < hit_radius:
				# Get damage type and AOE radius from spell data
				var impact_damage_type: int = proj.damage_type if "damage_type" in proj else -1
				var aoe_radius: float = 8.0  # Default

				# Get caster name from projectile metadata (if stored)
				var proj_caster: String = proj.get_meta("caster_name", selected_caster)
				if caster_spells.has(proj_caster):
					var spell: SpellData = caster_spells[proj_caster]
					aoe_radius = spell.aoe_radius
					impact_damage_type = spell.damage_type

				# Spawn AOE impact effect at projectile position
				_spawn_impact_effect(proj.global_position, impact_damage_type, aoe_radius)

				# Play impact sound based on damage type
				_play_impact_sound(impact_damage_type, proj.global_position)

				_register_hit(dist)
				proj.deactivate()
				to_remove.append(proj)
				break

	for proj in to_remove:
		_active_projectiles.erase(proj)
		if is_instance_valid(proj):
			proj.queue_free()


func _play_impact_sound(damage_type: int, impact_pos: Vector3):
	if not AudioManager or not AudioManager.has_method("play_sfx_random"):
		return

	# Choose sound based on damage type
	match damage_type:
		0:  # FIRE
			AudioManager.play_sfx_random("explosion", 3, impact_pos)
		1:  # ICE
			AudioManager.play_sfx_random("magic_missile", 2, impact_pos)
		2:  # LIGHTNING
			AudioManager.play_sfx_random("magic_missile", 2, impact_pos)
		_:
			AudioManager.play_sfx_random("magic_missile", 2, impact_pos)


# =============================================================================
# UI
# =============================================================================

func _create_ui():
	var canvas = CanvasLayer.new()
	canvas.name = "SpellUI"
	add_child(canvas)

	ui_container = PanelContainer.new()
	ui_container.name = "InfoPanel"
	ui_container.anchor_left = 0
	ui_container.anchor_top = 0
	ui_container.offset_left = 10
	ui_container.offset_top = 10
	ui_container.offset_right = 350
	ui_container.offset_bottom = 480
	canvas.add_child(ui_container)

	# Style the panel
	var style = StyleBoxFlat.new()
	style.bg_color = Color(0.1, 0.05, 0.15, 0.9)
	style.border_color = Color(0.5, 0.3, 0.7)
	style.set_border_width_all(2)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(10)
	ui_container.add_theme_stylebox_override("panel", style)

	var vbox = VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	ui_container.add_child(vbox)

	# Title
	var title = Label.new()
	title.text = "Spell Test Range"
	title.add_theme_font_size_override("font_size", 20)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_color_override("font_color", Color(0.8, 0.6, 1.0))
	vbox.add_child(title)

	vbox.add_child(HSeparator.new())

	# Combat Mode Toggle
	mode_label = Label.new()
	mode_label.name = "ModeLabel"
	mode_label.text = "MODE: SPELL (M to toggle)"
	mode_label.add_theme_font_size_override("font_size", 14)
	mode_label.modulate = Color(0.5, 0.3, 1.0)
	mode_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(mode_label)

	vbox.add_child(HSeparator.new())

	# Mana Bar Section
	var mana_section = VBoxContainer.new()
	mana_section.add_theme_constant_override("separation", 4)
	vbox.add_child(mana_section)

	mana_label = Label.new()
	mana_label.name = "ManaLabel"
	mana_label.text = "Mana: --/--"
	mana_label.add_theme_font_size_override("font_size", 13)
	mana_label.modulate = Color(0.4, 0.6, 1.0)
	mana_section.add_child(mana_label)

	mana_bar = ProgressBar.new()
	mana_bar.name = "ManaBar"
	mana_bar.min_value = 0
	mana_bar.max_value = 100
	mana_bar.value = 100
	mana_bar.show_percentage = false
	mana_bar.custom_minimum_size = Vector2(0, 16)
	mana_bar.modulate = Color(0.3, 0.5, 1.0)

	# Style the mana bar
	var bar_bg = StyleBoxFlat.new()
	bar_bg.bg_color = Color(0.1, 0.1, 0.2, 0.8)
	bar_bg.set_corner_radius_all(4)
	mana_bar.add_theme_stylebox_override("background", bar_bg)

	var bar_fill = StyleBoxFlat.new()
	bar_fill.bg_color = Color(0.2, 0.4, 0.9, 1.0)
	bar_fill.set_corner_radius_all(4)
	mana_bar.add_theme_stylebox_override("fill", bar_fill)

	mana_section.add_child(mana_bar)

	vbox.add_child(HSeparator.new())

	# Caster list
	for caster_name in CASTER_FIRE_CONFIG.keys():
		var config = CASTER_FIRE_CONFIG[caster_name]
		var hotkey: int = config[0]
		var display_name: String = config[5]

		# Get ACTUAL range from RegimentData if available
		var regiment: Regiment = caster_regiments.get(caster_name)
		var max_range: float = 0.0
		var has_mana: bool = false
		if regiment and regiment.data:
			max_range = regiment.data.range_distance
			has_mana = regiment.mana != null
		else:
			max_range = config[4]  # Fallback to config

		var label = Label.new()
		if has_mana:
			label.text = "%d: %s (Mana)" % [hotkey, display_name]
			label.add_theme_color_override("font_color", Color(0.5, 0.7, 1.0))
		elif max_range > 0:
			label.text = "%d: %s (Range: %.0f)" % [hotkey, display_name, max_range]
			label.add_theme_color_override("font_color", Color(0.7, 0.9, 0.7))
		else:
			label.text = "%d: %s" % [hotkey, display_name]
			label.add_theme_color_override("font_color", Color(1.0, 0.6, 0.6))
		label.add_theme_font_size_override("font_size", 13)
		vbox.add_child(label)

	vbox.add_child(HSeparator.new())

	# Instructions
	var instructions = Label.new()
	instructions.text = "LMB: Select caster\nRMB: Cast spell / Attack\nM: Toggle MELEE/SPELL\nH: Toggle BEAM/HAZARD\n1-9: Select caster\nQ/E: Change target\nR: Reset stats"
	instructions.add_theme_font_size_override("font_size", 11)
	instructions.modulate = Color(0.6, 0.6, 0.7)
	vbox.add_child(instructions)

	# Status label
	var status = Label.new()
	status.name = "StatusLabel"
	status.text = ""
	status.add_theme_font_size_override("font_size", 12)
	status.modulate = Color(0.5, 1.0, 0.5)
	vbox.add_child(status)


func _show_status(msg: String, color: Color = Color(0.5, 1.0, 0.5)):
	if not ui_container:
		return

	var status_label: Label = null
	for child in ui_container.get_children():
		if child is VBoxContainer:
			status_label = child.get_node_or_null("StatusLabel")
			break

	if status_label:
		status_label.text = msg
		status_label.modulate = color
		# Clear after 3 seconds
		get_tree().create_timer(3.0).timeout.connect(func():
			if is_instance_valid(status_label):
				status_label.text = ""
		)
