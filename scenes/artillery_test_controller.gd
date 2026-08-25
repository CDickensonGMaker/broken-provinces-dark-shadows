# Artillery Test Range - Interactive scaling and positioning tool for siege weapons
# Also provides firing test functionality with hotkeys 1-5 and click-to-fire
class_name ArtilleryTestController
extends Node3D

# References to siege weapon nodes (set in _ready)
var siege_weapons: Dictionary = {}
var crew_figures: Dictionary = {}

# Config file path for saving/loading values
const CONFIG_PATH = "res://battle_system/data/siege_weapon_config.json"

# === SELECTION SYSTEM ===
var selected_weapon: String = ""  # Currently selected weapon name
var selection_indicator: MeshInstance3D  # Visual ring under selected weapon

# === REGIMENT DATA MAPPING ===
# Maps Model Zoo weapon names to regiment .tres files
const WEAPON_REGIMENT_MAP: Dictionary = {
	"Catapult": "res://battle_system/data/regiments/stonehurler_regiment.tres",
	"MedievalMortar": "res://battle_system/data/regiments/mortar_regiment.tres",
	"GreatCannon": "res://battle_system/data/regiments/grtcanon_regiment.tres",
	"VolleyGunWagon": "res://battle_system/data/regiments/vollywag_regiment.tres",
	"WarWagon": "res://battle_system/data/regiments/war_wagon_regiment.tres",
}

# Loaded regiment data for range editing
var regiment_data_cache: Dictionary = {}  # weapon_name -> RegimentData

# Runtime weapon ranges (mutable version of WEAPON_FIRE_CONFIG ranges)
var weapon_ranges: Dictionary = {}  # weapon_name -> range

# === FIRING SYSTEM ===
var projectile_scene: PackedScene
var hit_stats_label: Label3D
var total_hits: int = 0
var shots_fired: int = 0
var selected_target_idx: int = 0  # Currently selected target distance

# Range target configuration
const RANGE_DISTANCES: Array[int] = [25, 50, 75, 100, 125, 150]
var range_targets: Dictionary = {}  # {distance: {node, hits, label}}

# Weapon reference point - all range distances are measured FROM this Z position
# Weapons are positioned at Z=0 in the scene, so markers at Z=-25 are 25 units away
const WEAPON_BASELINE_Z: float = 0.0

# Weapon firing configuration: {key_index: [weapon_name, projectile_type, speed, arc_height, max_range]}
const WEAPON_FIRE_CONFIG: Dictionary = {
	1: ["Catapult", Projectile.ProjectileType.CATAPULT_STONE, 28.0, 18.0, 80],
	2: ["MedievalMortar", Projectile.ProjectileType.CANNONBALL, 32.0, 20.0, 100],  # Mortar uses cannonball, high arc
	3: ["GreatCannon", Projectile.ProjectileType.CANNONBALL, 65.0, 7.0, 150],  # Slight arc for realism
	4: ["VolleyGunWagon", Projectile.ProjectileType.CANNONBALL, 65.0, 3.0, 80],  # Volley gun base config
	5: ["WarWagon", Projectile.ProjectileType.CANNONBALL, 70.0, 5.0, 120],
}

# Projectile scale per weapon type (mortar ball is larger, cannon ball is hefty)
const PROJECTILE_SCALE_CONFIG: Dictionary = {
	"Catapult": 1.2,          # Large rock
	"MedievalMortar": 1.5,    # Big mortar ball
	"GreatCannon": 1.3,       # Hefty cannonball
	"VolleyGunWagon": 0.5,    # Small shots
	"WarWagon": 1.1,          # Standard cannonball
}

# Volley gun fires multiple smaller projectiles
# Effective at close range, spread becomes too wide at distance
# BALANCED: Reduced from 8 balls to prevent AOE stacking that was killing 3 ranks per volley
const VOLLEY_GUN_PROJECTILE_COUNT: int = 5       # Was 8 - fewer balls = less stacking
const VOLLEY_GUN_BASE_SPREAD: float = 4.0        # Was 2.0 - wider spread at close range
const VOLLEY_GUN_SPREAD_PER_DISTANCE: float = 0.20  # Was 0.15 - more spread per distance
const VOLLEY_GUN_MAX_EFFECTIVE_RANGE: float = 35.0  # Was 40.0 - shorter effective range
const VOLLEY_GUN_DAMAGE_MULTIPLIER: float = 0.12    # Was 0.20 - lower per-ball damage

# Track active projectiles for hit detection
var _active_projectiles: Array[Projectile] = []

# Default scales for each weapon type
var default_scales: Dictionary = {
	"Catapult": 0.7,
	"MedievalMortar": 0.8,
	"GreatCannon": 0.8,
	"VolleyGunWagon": 1.0,
	"WarWagon": 0.8,
}

# Default Y offsets
var default_y_offsets: Dictionary = {
	"Catapult": 0.0,
	"MedievalMortar": 0.0,
	"GreatCannon": 0.0,
	"VolleyGunWagon": 0.0,
	"WarWagon": 0.0,
}

# Current values
var current_scales: Dictionary = {}
var current_y_offsets: Dictionary = {}
var base_positions: Dictionary = {}  # Store original X,Z positions

# UI elements
var ui_container: Control
var scale_sliders: Dictionary = {}
var scale_labels: Dictionary = {}
var y_sliders: Dictionary = {}
var y_labels: Dictionary = {}
var range_sliders: Dictionary = {}
var range_labels: Dictionary = {}

# Crew sprite settings
# Crew sprite atlas retired with the unit sprites (2026-08-24 decree A1);
# empty path = crew markers render untextured until the new sprite pipeline lands.
const CREW_SPRITE_PATH = ""
const CREW_SPRITE_SIZE: float = 1.8  # Height in world units
const SPRITE_FRAMES_H: int = 8  # Columns in atlas (directions)
const SPRITE_FRAMES_V: int = 4  # Rows in atlas (animations)

# === LIVE TARGET SYSTEM ===
var use_live_targets: bool = false
var target_regiments: Dictionary = {}  # {distance: Regiment}
var regiment_scene: PackedScene
var dummy_attacker_regiment: Regiment = null  # Dummy regiment for damage origin

# Target regiment configuration: {distance: regiment_path}
const TARGET_REGIMENT_CONFIG: Dictionary = {
	25: "res://battle_system/data/regiments/grtsword_regiment.tres",   # Heavy infantry, high armor
	50: "res://battle_system/data/regiments/misthunter_regiment.tres",     # Ranged unit, medium armor
	75: "res://battle_system/data/regiments/halberdiers_regiment.tres",     # Light infantry (halberdiers)
	100: "res://battle_system/data/regiments/brdhrs_regiment.tres",    # Cavalry, high armor + speed
	125: "res://battle_system/data/regiments/peasant_regiment.tres",   # Peasants, no armor - max damage test
	150: "res://battle_system/data/regiments/scaleguard_regiment.tres",  # Dwarfs, max armor - armor test
}

# Damage tracking for stats panel
var damage_stats: Dictionary = {}  # {distance: {damage: int, kills: int, starting: int}}
var stats_panel: PanelContainer = null
var stats_labels: Dictionary = {}  # {distance: Label}
var total_stats_label: Label = null
var live_toggle_button: Button = null

# === MOVING TARGET (RAIL) SYSTEM ===
var targets_moving: bool = false
var patrol_speed: float = 4.0  # Units per second
var patrol_range: float = 20.0  # How far left/right they move
var target_patrol_directions: Dictionary = {}  # {distance: 1 or -1}
var target_base_positions: Dictionary = {}  # {distance: Vector3} - center of patrol

# === ARTILLERY SCATTER SYSTEM ===
var artillery_scatter_enabled: bool = true
const SCATTER_BASE: float = 2.0  # Base scatter in units
const SCATTER_PER_DISTANCE: float = 0.08  # Additional scatter per unit of distance

# === AI TARGETING SYSTEM ===
var use_ai_targeting: bool = true  # Toggle with 'A' key - uses ArtilleryTargeting for lead/scatter
const ArtilleryTargetingScript = preload("res://battle_system/systems/artillery_targeting.gd")


func _ready():
	# Initialize current values from defaults
	current_scales = default_scales.duplicate()
	current_y_offsets = default_y_offsets.duplicate()

	# Find siege weapon nodes
	_find_siege_weapons()

	# Try to load saved config
	_load_config()

	# Load regiment data for range editing
	_load_regiment_data()

	# Create selection indicator
	_create_selection_indicator()

	# Create crew figures
	_spawn_crew_figures()

	# Create UI
	_create_ui()

	# Apply initial values
	_apply_all_values()

	# === FIRING SYSTEM SETUP ===
	_setup_firing_system()

	# === LIVE TARGET SYSTEM SETUP ===
	_setup_live_target_system()

	# Set initial camera zoom for artillery range view
	var battle_camera = get_node_or_null("BattleCamera")
	if battle_camera:
		battle_camera.current_zoom = 40.0

	# Select first weapon by default
	if siege_weapons.size() > 0:
		_select_weapon(siege_weapons.keys()[0])


func _find_siege_weapons():
	for weapon_name in default_scales.keys():
		var node = get_node_or_null(weapon_name)
		if node:
			siege_weapons[weapon_name] = node
			# Store original position
			base_positions[weapon_name] = node.position
			print("[ModelZoo] Found: ", weapon_name)
		else:
			push_warning("[ModelZoo] Could not find: " + weapon_name)


func _load_regiment_data():
	"""Load regiment data resources for range editing."""
	for weapon_name in WEAPON_REGIMENT_MAP.keys():
		var path = WEAPON_REGIMENT_MAP[weapon_name]
		var data = load(path)
		if data:
			regiment_data_cache[weapon_name] = data
			# Store range in mutable dictionary
			weapon_ranges[weapon_name] = int(data.range_distance)
			print("[ModelZoo] Loaded regiment data: %s (range: %.0f)" % [weapon_name, data.range_distance])
		else:
			push_warning("[ModelZoo] Could not load regiment: " + path)


func _create_selection_indicator():
	"""Create a glowing ring to show selected weapon."""
	selection_indicator = MeshInstance3D.new()
	selection_indicator.name = "SelectionIndicator"

	# Create torus mesh for ring effect
	var torus = TorusMesh.new()
	torus.inner_radius = 3.0
	torus.outer_radius = 3.5
	torus.rings = 16
	torus.ring_segments = 32
	selection_indicator.mesh = torus

	# Glowing green material
	var mat = StandardMaterial3D.new()
	mat.albedo_color = Color(0.2, 1.0, 0.3, 0.8)
	mat.emission_enabled = true
	mat.emission = Color(0.2, 1.0, 0.3)
	mat.emission_energy_multiplier = 2.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	selection_indicator.material_override = mat

	# Position flat on ground
	selection_indicator.rotation_degrees.x = 90
	selection_indicator.visible = false
	add_child(selection_indicator)


func _select_weapon(weapon_name: String):
	"""Select a weapon for firing."""
	if not siege_weapons.has(weapon_name):
		return

	selected_weapon = weapon_name
	var weapon = siege_weapons[weapon_name]

	# Move selection indicator to weapon
	selection_indicator.global_position = weapon.global_position + Vector3(0, 0.1, 0)
	selection_indicator.visible = true

	# Update UI if range slider exists
	if range_sliders.has(weapon_name):
		# Highlight this weapon's controls
		pass

	_show_status("Selected: %s" % _format_weapon_name(weapon_name), Color(0.3, 1.0, 0.5))
	print("[ModelZoo] Selected: %s" % weapon_name)


# =============================================================================
# FIRING SYSTEM
# =============================================================================

func _setup_firing_system():
	# Load projectile scene
	projectile_scene = preload("res://battle_system/nodes/projectile.tscn")
	if not projectile_scene:
		push_warning("[ModelZoo] Could not load projectile scene!")
		return

	# Get hit stats label
	hit_stats_label = get_node_or_null("HitStats")

	# Create range targets
	_create_range_targets()

	# Create range markers on ground
	_create_range_markers()

	# Select first target by default
	_select_target(0)

	print("[ModelZoo] Artillery Range initialized.")
	print("  Keys 1-5: Fire weapons")
	print("  Q/E: Select target distance")
	print("  R: Reset stats")

	# Verify weapon positions and distances
	_verify_range_distances()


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
	var target = Node3D.new()
	target.name = "Target_%d" % distance
	# Position at exact distance from weapon baseline (weapons at Z=0)
	target.position = Vector3(0, 4, WEAPON_BASELINE_Z - distance)  # Elevated for visibility
	parent.add_child(target)

	# Create target board (CSGBox)
	var board = CSGBox3D.new()
	board.name = "Board"
	board.size = Vector3(10, 8, 0.5)
	target.add_child(board)

	# Create colored material based on distance
	var mat = StandardMaterial3D.new()
	var hue = float(index) / float(RANGE_DISTANCES.size()) * 0.3  # Red to yellow range
	mat.albedo_color = Color.from_hsv(hue, 0.8, 0.9)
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
	hits_label.modulate = Color.GREEN
	target.add_child(hits_label)

	# Create support post
	var post = CSGBox3D.new()
	post.name = "Post"
	post.size = Vector3(0.5, 8, 0.5)
	post.position = Vector3(0, -4, 0)
	var post_mat = StandardMaterial3D.new()
	post_mat.albedo_color = Color(0.4, 0.25, 0.1)  # Wood brown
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
	# Create concentric rings for bullseye effect
	var ring_sizes = [4.0, 2.5, 1.0]
	var ring_colors = [Color.WHITE, Color.RED, Color.WHITE]

	for i in range(ring_sizes.size()):
		var ring = CSGCylinder3D.new()
		ring.name = "Ring_%d" % i
		ring.radius = ring_sizes[i]
		ring.height = 0.1
		ring.rotation_degrees.x = 90  # Face forward
		ring.position.z = -0.3 - (i * 0.05)  # Stack slightly forward

		var ring_mat = StandardMaterial3D.new()
		ring_mat.albedo_color = ring_colors[i]
		ring.material = ring_mat
		target.add_child(ring)


func _create_range_markers():
	# Create ground markers at each distance FROM the weapon baseline
	for dist in RANGE_DISTANCES:
		# Distance marker line - placed at exact distance from weapons (Z=0)
		var line = CSGBox3D.new()
		line.name = "RangeLine_%d" % dist
		line.size = Vector3(60, 0.1, 0.3)
		line.position = Vector3(0, 0.05, WEAPON_BASELINE_Z - dist)

		var line_mat = StandardMaterial3D.new()
		line_mat.albedo_color = Color(0.8, 0.8, 0.2, 0.8)  # Yellow
		line.material = line_mat
		add_child(line)

		# Distance number on ground (left side)
		var ground_label = Label3D.new()
		ground_label.name = "GroundLabel_%d" % dist
		ground_label.position = Vector3(-35, 0.5, WEAPON_BASELINE_Z - dist)
		ground_label.text = "%dm" % dist  # Show "m" for meters/units
		ground_label.font_size = 96
		ground_label.rotation_degrees.x = -90  # Flat on ground
		ground_label.modulate = Color.YELLOW
		add_child(ground_label)

		# Right side marker
		var ground_label_r = Label3D.new()
		ground_label_r.name = "GroundLabelR_%d" % dist
		ground_label_r.position = Vector3(35, 0.5, WEAPON_BASELINE_Z - dist)
		ground_label_r.text = "%dm" % dist  # Show "m" for meters/units
		ground_label_r.font_size = 96
		ground_label_r.rotation_degrees.x = -90
		ground_label_r.modulate = Color.YELLOW
		add_child(ground_label_r)


func _verify_range_distances():
	"""Debug function to verify range markers match actual distances from weapons."""
	print("[ModelZoo] === RANGE VERIFICATION ===")
	print("[ModelZoo] Weapon baseline Z: %.1f" % WEAPON_BASELINE_Z)

	# Find average weapon Z position
	var total_z: float = 0.0
	var count: int = 0
	for weapon_name in siege_weapons.keys():
		var weapon = siege_weapons[weapon_name]
		var pos = weapon.global_position
		print("[ModelZoo]   %s at position: (%.1f, %.1f, %.1f)" % [weapon_name, pos.x, pos.y, pos.z])
		total_z += pos.z
		count += 1

	if count > 0:
		var avg_z = total_z / count
		print("[ModelZoo] Average weapon Z: %.1f (expected: %.1f)" % [avg_z, WEAPON_BASELINE_Z])

		if abs(avg_z - WEAPON_BASELINE_Z) > 1.0:
			push_warning("[ModelZoo] WARNING: Weapon positions don't match WEAPON_BASELINE_Z! Adjust the constant.")

	# Verify marker distances
	for dist in RANGE_DISTANCES:
		var marker_z: float = WEAPON_BASELINE_Z - dist
		var actual_dist_from_baseline: float = abs(marker_z - WEAPON_BASELINE_Z)
		print("[ModelZoo]   %dm marker at Z=%.1f (distance from baseline: %.1f)" % [dist, marker_z, actual_dist_from_baseline])

	print("[ModelZoo] === END VERIFICATION ===")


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
				# Highlight selected target
				mat.emission_enabled = true
				mat.emission = Color.YELLOW
				mat.emission_energy_multiplier = 0.5
			else:
				mat.emission_enabled = false

	_update_stats_display()
	print("[ModelZoo] Selected target: %d units" % selected_dist)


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

	# Handle firing hotkeys (1-5)
	var key_index: int = -1
	match event.keycode:
		KEY_1: key_index = 1
		KEY_2: key_index = 2
		KEY_3: key_index = 3
		KEY_4: key_index = 4
		KEY_5: key_index = 5
		KEY_Q:
			_select_target(selected_target_idx - 1)
			return
		KEY_E:
			_select_target(selected_target_idx + 1)
			return
		KEY_R:
			_reset_stats()
			return
		KEY_T:
			_toggle_target_mode()
			return
		KEY_U:
			_reset_target_regiments()
			return
		KEY_M:
			_toggle_target_movement()
			return
		KEY_G:
			_toggle_scatter()
			return
		KEY_A:
			_toggle_ai_targeting()
			return

	if key_index > 0 and WEAPON_FIRE_CONFIG.has(key_index):
		_fire_weapon(key_index)


func _toggle_target_movement():
	"""Toggle moving targets on/off."""
	targets_moving = !targets_moving
	if targets_moving:
		_show_status("Targets MOVING (rail patrol)", Color(1.0, 0.8, 0.3))
	else:
		_show_status("Targets STATIONARY", Color(0.5, 1.0, 0.5))
	print("[ModelZoo] Target movement: %s" % ("ON" if targets_moving else "OFF"))


func _toggle_scatter():
	"""Toggle artillery scatter/inaccuracy on/off."""
	artillery_scatter_enabled = !artillery_scatter_enabled
	if artillery_scatter_enabled:
		_show_status("Scatter ENABLED (realistic)", Color(1.0, 0.8, 0.3))
	else:
		_show_status("Scatter DISABLED (laser aim)", Color(0.5, 1.0, 0.5))
	print("[ModelZoo] Artillery scatter: %s" % ("ON" if artillery_scatter_enabled else "OFF"))


func _toggle_ai_targeting():
	"""Toggle AI targeting mode on/off."""
	use_ai_targeting = !use_ai_targeting
	if use_ai_targeting:
		_show_status("AI TARGETING enabled (lead + scatter + accuracy)", Color(0.3, 1.0, 0.8))
	else:
		_show_status("AI TARGETING disabled (manual aim)", Color(1.0, 0.5, 0.5))
	print("[ModelZoo] AI targeting: %s" % ("ON" if use_ai_targeting else "OFF"))
	print("[ModelZoo] Artillery scatter: %s" % ("ON" if artillery_scatter_enabled else "OFF"))


func _handle_left_click(screen_pos: Vector2):
	"""Handle left click - select weapon if clicking on one."""
	var camera = get_viewport().get_camera_3d()
	if not camera:
		return

	# Ray from camera through click point
	var from = camera.project_ray_origin(screen_pos)
	var to = from + camera.project_ray_normal(screen_pos) * 200.0

	# Check each weapon for intersection (simple AABB)
	var best_weapon: String = ""
	var best_dist: float = INF

	for weapon_name in siege_weapons.keys():
		var weapon = siege_weapons[weapon_name]
		var weapon_pos = weapon.global_position

		# Check if ray passes near weapon (within 4 units)
		var closest_point = _closest_point_on_ray(from, to, weapon_pos)
		var dist_to_weapon = closest_point.distance_to(weapon_pos)

		if dist_to_weapon < 4.0:
			var dist_to_camera = from.distance_to(weapon_pos)
			if dist_to_camera < best_dist:
				best_dist = dist_to_camera
				best_weapon = weapon_name

	if best_weapon != "":
		_select_weapon(best_weapon)


func _handle_right_click(screen_pos: Vector2):
	"""Handle right click - fire selected weapon at clicked position or target regiment."""
	if selected_weapon == "":
		_show_status("Select a weapon first (left-click)", Color.YELLOW)
		return

	var camera = get_viewport().get_camera_3d()
	if not camera:
		return

	# Raycast to find ground position
	var from = camera.project_ray_origin(screen_pos)
	var dir = camera.project_ray_normal(screen_pos)

	# Simple ground plane intersection (Y = 0)
	if abs(dir.y) < 0.001:
		return  # Ray parallel to ground

	var t = -from.y / dir.y
	if t < 0:
		return  # Ground is behind camera

	var ground_pos = from + dir * t

	# When live targets enabled, check if clicking near a regiment
	if use_live_targets and use_ai_targeting:
		var clicked_regiment: Regiment = _get_regiment_near_position(ground_pos)
		if clicked_regiment:
			_fire_at_target_regiment(clicked_regiment)
			return

	# Fire at this position (direct aiming)
	_fire_at_position(ground_pos)


func _get_regiment_near_position(world_pos: Vector3) -> Regiment:
	"""Find a target regiment near the given world position."""
	var closest_regiment: Regiment = null
	var closest_dist: float = 15.0  # Max click distance to detect regiment

	for dist in target_regiments.keys():
		var regiment = target_regiments[dist]
		if not is_instance_valid(regiment) or regiment.state == Regiment.State.DEAD:
			continue

		var regiment_dist: float = world_pos.distance_to(regiment.global_position)
		if regiment_dist < closest_dist:
			closest_dist = regiment_dist
			closest_regiment = regiment

	return closest_regiment


func _fire_at_target_regiment(target: Regiment):
	"""Fire at a target regiment using AI targeting (lead prediction + scatter + accuracy)."""
	if not dummy_attacker_regiment or not is_instance_valid(target):
		_fire_at_position(target.global_position)
		return

	# Position dummy attacker at the selected weapon for proper range/angle calculations
	var weapon = siege_weapons.get(selected_weapon)
	if weapon:
		dummy_attacker_regiment.global_position = weapon.global_position

	# Get weapon configuration
	var weapon_config: Dictionary = _get_ai_weapon_config()

	if use_ai_targeting:
		# AI calculates aim point with lead, scatter, and accuracy
		var aim_point: Vector3 = ArtilleryTargetingScript.calculate_aim_point(
			dummy_attacker_regiment, target, weapon_config
		)

		# Show debug info
		var accuracy_info: Dictionary = ArtilleryTargetingScript.get_accuracy_breakdown(dummy_attacker_regiment, target)
		print("[AI TARGETING] %s -> %s: accuracy=%.1f%%, aim=(%.1f, %.1f, %.1f)" % [
			selected_weapon,
			target.data.regiment_name if target.data else "?",
			accuracy_info.get("final_accuracy", 0) * 100,
			aim_point.x, aim_point.y, aim_point.z
		])

		_fire_at_position(aim_point)
		_show_status("AI aimed at %s (%.0f%% accuracy)" % [
			target.data.regiment_name if target.data else "target",
			accuracy_info.get("final_accuracy", 0) * 100
		], Color(0.3, 1.0, 0.8))
	else:
		# Direct fire at regiment center (old behavior)
		_fire_at_position(target.global_position)
		_show_status("Direct fire at %s" % (target.data.regiment_name if target.data else "target"), Color.GREEN)


func _get_ai_weapon_config() -> Dictionary:
	"""Get weapon configuration for AI targeting calculations."""
	var weapon_config: Array = []
	for key in WEAPON_FIRE_CONFIG.keys():
		if WEAPON_FIRE_CONFIG[key][0] == selected_weapon:
			weapon_config = WEAPON_FIRE_CONFIG[key]
			break

	if weapon_config.is_empty():
		return {"speed": 50.0, "arc_height": 10.0}

	return {
		"speed": weapon_config[2],
		"arc_height": weapon_config[3],
		"max_range": weapon_ranges.get(selected_weapon, weapon_config[4])
	}


func _closest_point_on_ray(ray_origin: Vector3, ray_end: Vector3, point: Vector3) -> Vector3:
	"""Find closest point on ray segment to a given point."""
	var ray_dir = (ray_end - ray_origin).normalized()
	var ray_len = ray_origin.distance_to(ray_end)
	var to_point = point - ray_origin
	var projection = to_point.dot(ray_dir)
	projection = clampf(projection, 0, ray_len)
	return ray_origin + ray_dir * projection


func _fire_at_position(target_pos: Vector3):
	"""Fire the selected weapon at a specific world position."""
	if not projectile_scene or selected_weapon == "":
		return

	# Find weapon config
	var weapon_config: Array = []
	for key in WEAPON_FIRE_CONFIG.keys():
		if WEAPON_FIRE_CONFIG[key][0] == selected_weapon:
			weapon_config = WEAPON_FIRE_CONFIG[key]
			break

	if weapon_config.is_empty():
		push_warning("[ModelZoo] No fire config for: " + selected_weapon)
		return

	var weapon = siege_weapons.get(selected_weapon)
	if not weapon:
		return

	var proj_type: Projectile.ProjectileType = weapon_config[1]
	var speed: float = weapon_config[2]
	var arc_height: float = weapon_config[3]
	# Use mutable weapon_ranges instead of const
	var max_range: int = weapon_ranges.get(selected_weapon, weapon_config[4])

	# Check range
	var dist = weapon.global_position.distance_to(target_pos)
	if dist > max_range:
		_show_status("Out of range! (%.0f > %d)" % [dist, max_range], Color.RED)
		print("[ModelZoo] %s cannot reach %.0f units (max: %d)" % [selected_weapon, dist, max_range])
		return

	# Volley gun fires a burst of 8 smaller projectiles
	if selected_weapon == "VolleyGunWagon":
		var impact_pos = Vector3(target_pos.x, target_pos.y + 2.0, target_pos.z)
		_fire_volley_gun_burst(weapon, impact_pos, speed, arc_height)
		_update_stats_display()
		_show_status("Volley fired %d shots at (%.0f, %.0f)!" % [VOLLEY_GUN_PROJECTILE_COUNT, target_pos.x, target_pos.z], Color.GREEN)
		return

	# Spawn projectile
	var projectile: Projectile = projectile_scene.instantiate()
	add_child(projectile)

	# Configure projectile
	projectile.projectile_type = proj_type
	projectile.speed = speed
	projectile.arc_height = arc_height
	projectile.lifetime = 8.0

	# Set origin for damage calculation (required for CombatManager)
	if dummy_attacker_regiment:
		projectile.origin = dummy_attacker_regiment

	# Set spawn position (above weapon, slightly forward based on weapon facing)
	var spawn_pos = weapon.global_position + Vector3(0, 2.5, -1.5)
	projectile.global_position = spawn_pos

	# Adjust target Y for reasonable impact
	var impact_pos = Vector3(target_pos.x, target_pos.y + 2.0, target_pos.z)

	# Apply artillery scatter (inaccuracy increases with distance)
	if artillery_scatter_enabled:
		var scatter_amount: float = SCATTER_BASE + (dist * SCATTER_PER_DISTANCE)
		impact_pos.x += randf_range(-scatter_amount, scatter_amount)
		impact_pos.z += randf_range(-scatter_amount * 0.5, scatter_amount * 0.5)

	projectile._start_position = spawn_pos
	projectile._target_position = impact_pos
	projectile._total_distance = spawn_pos.distance_to(impact_pos)
	projectile.direction = (impact_pos - spawn_pos).normalized()

	# Use proper 3D projectile visuals (not debug red boxes)
	projectile.debug_arrow_placeholder = false

	# Apply projectile scale based on weapon type
	var proj_scale: float = PROJECTILE_SCALE_CONFIG.get(selected_weapon, 1.0)
	projectile.scale = Vector3(proj_scale, proj_scale, proj_scale)

	# Activate projectile
	projectile.activate()

	# Track projectile and stats
	_active_projectiles.append(projectile)
	shots_fired += 1

	# Connect cleanup handler
	projectile.returned_to_pool.connect(_on_projectile_returned.bind(projectile))

	# Play cannon boom audio
	if AudioManager and AudioManager.has_method("play_cannon_boom"):
		AudioManager.play_cannon_boom(weapon.global_position)

	# Trigger camera shake
	if BattleSignals:
		BattleSignals.projectile_fired.emit(null, null)

	_update_stats_display()
	_show_status("Fired at (%.0f, %.0f) - %.0f units" % [target_pos.x, target_pos.z, dist], Color.GREEN)
	print("[ModelZoo] Fired %s at position (%.1f, %.1f, %.1f) - %.0f units" % [
		selected_weapon, target_pos.x, target_pos.y, target_pos.z, dist
	])


func _fire_volley_gun_burst(weapon: Node3D, target_pos: Vector3, speed: float, arc_height: float):
	"""Fire a burst of smaller projectiles in a spread pattern.
	Spread increases dramatically with distance - devastating up close, scattered at range."""
	var spawn_base = weapon.global_position + Vector3(0, 2.5, 0)
	var to_target = (target_pos - spawn_base).normalized()
	var distance: float = spawn_base.distance_to(target_pos)

	# Calculate perpendicular spread direction (horizontal)
	var right = to_target.cross(Vector3.UP).normalized()

	# DISTANCE-BASED SPREAD: Tight at close range, very wide at distance
	# At 20m: ~5 degree spread (tight cone, deadly)
	# At 40m: ~8 degree spread (moderate, some misses)
	# At 80m: ~14 degree spread (very scattered, mostly misses)
	var spread_angle: float = VOLLEY_GUN_BASE_SPREAD + (distance * VOLLEY_GUN_SPREAD_PER_DISTANCE)

	# Convert to actual spread radius at target distance
	var spread_radius: float = tan(deg_to_rad(spread_angle)) * distance

	# Effectiveness warning for long range
	if distance > VOLLEY_GUN_MAX_EFFECTIVE_RANGE:
		var effectiveness: float = VOLLEY_GUN_MAX_EFFECTIVE_RANGE / distance
		print("[VOLLEY GUN] Long range shot (%.0fm) - spread=%.1f°, effectiveness=%.0f%%" % [
			distance, spread_angle, effectiveness * 100
		])

	for i in range(VOLLEY_GUN_PROJECTILE_COUNT):
		var projectile: Projectile = projectile_scene.instantiate()
		add_child(projectile)

		# Configure smaller projectile
		projectile.projectile_type = Projectile.ProjectileType.CANNONBALL
		projectile.speed = speed + randf_range(-5.0, 5.0)  # Slight speed variation
		projectile.arc_height = arc_height + randf_range(-0.5, 0.5)
		projectile.lifetime = 8.0

		# CRITICAL: Set small AOE radius for damage detection on impact
		# BALANCED: Reduced AOE to prevent overlap stacking that was killing entire formations
		projectile.aoe_radius = 0.8  # Was 2.0 - smaller AOE prevents overlap
		projectile.aoe_damage_falloff = true
		projectile.aoe_min_damage_mult = 0.15  # Was 0.5 - sharper falloff at edges

		# Set origin for damage calculation
		if dummy_attacker_regiment:
			projectile.origin = dummy_attacker_regiment

		# Calculate spread offset - fan pattern that widens with distance
		var spread_factor = (float(i) - float(VOLLEY_GUN_PROJECTILE_COUNT - 1) / 2.0)
		var base_spread_offset = right * spread_factor * (spread_radius / float(VOLLEY_GUN_PROJECTILE_COUNT))

		# Add random scatter that also increases with distance
		# Close range: tight grouping, Long range: wild scatter
		var scatter_scale: float = 1.0 + (distance * 0.05)  # More scatter at range
		var scatter = Vector3(
			randf_range(-1.0, 1.0) * scatter_scale,
			randf_range(-0.3, 0.3) * scatter_scale,
			randf_range(-1.0, 1.0) * scatter_scale
		)

		var adjusted_target = target_pos + base_spread_offset + scatter

		# Stagger spawn positions slightly along the weapon
		var spawn_offset = right * spread_factor * 0.3
		var spawn_pos = spawn_base + spawn_offset

		projectile.global_position = spawn_pos
		projectile._start_position = spawn_pos
		projectile._target_position = adjusted_target
		projectile._total_distance = spawn_pos.distance_to(adjusted_target)
		projectile.direction = (adjusted_target - spawn_pos).normalized()

		# Use proper 3D projectile visuals for volley gun shots
		projectile.debug_arrow_placeholder = false

		# Scale down the projectile visually (if it has a mesh)
		projectile.scale = Vector3(0.5, 0.5, 0.5)

		projectile.activate()
		_active_projectiles.append(projectile)
		projectile.returned_to_pool.connect(_on_projectile_returned.bind(projectile))

	# All shots count as one firing event for stats
	shots_fired += 1

	# Play cannon boom audio
	if AudioManager and AudioManager.has_method("play_cannon_boom"):
		AudioManager.play_cannon_boom(weapon.global_position)

	# Trigger camera shake
	if BattleSignals:
		BattleSignals.projectile_fired.emit(null, null)

	print("[ModelZoo] Volley Gun fired %d projectiles!" % VOLLEY_GUN_PROJECTILE_COUNT)


func _fire_weapon(key_index: int):
	if not projectile_scene:
		return

	var config: Array = WEAPON_FIRE_CONFIG[key_index]
	var weapon_name: String = config[0]
	var proj_type: Projectile.ProjectileType = config[1]
	var speed: float = config[2]
	var arc_height: float = config[3]
	# Use mutable weapon_ranges, fallback to const config
	var max_range: int = weapon_ranges.get(weapon_name, config[4])

	# Get selected target distance
	var target_dist: int = RANGE_DISTANCES[selected_target_idx]

	# Check if weapon can reach target
	if target_dist > max_range:
		print("[ModelZoo] %s cannot reach %d units (max range: %d)" % [weapon_name, target_dist, max_range])
		_show_status("Out of range! Max: %d" % max_range, Color.RED)
		return

	# Get weapon node
	var weapon = siege_weapons.get(weapon_name)
	if not weapon:
		push_warning("[ModelZoo] Weapon not found: " + weapon_name)
		return

	# Volley gun fires a burst of 8 smaller projectiles
	if weapon_name == "VolleyGunWagon":
		var target_pos = Vector3(0, 4, -target_dist)  # Target center
		_fire_volley_gun_burst(weapon, target_pos, speed, arc_height)
		_update_stats_display()
		_show_status("Volley fired %d shots at %d units!" % [VOLLEY_GUN_PROJECTILE_COUNT, target_dist], Color.GREEN)
		return

	# Spawn projectile
	var projectile: Projectile = projectile_scene.instantiate()
	add_child(projectile)

	# Configure projectile
	projectile.projectile_type = proj_type
	projectile.speed = speed
	projectile.arc_height = arc_height
	projectile.lifetime = 8.0  # Longer for distant targets

	# Set origin for damage calculation (required for CombatManager)
	if dummy_attacker_regiment:
		projectile.origin = dummy_attacker_regiment

	# Set spawn position (above weapon, slightly forward)
	var spawn_pos = weapon.global_position + Vector3(0, 2.5, -1.5)
	projectile.global_position = spawn_pos

	# Calculate target position with optional scatter
	var target_pos = Vector3(0, 4, -target_dist)  # Target center

	# Apply artillery scatter (inaccuracy increases with distance)
	if artillery_scatter_enabled:
		var scatter_amount: float = SCATTER_BASE + (float(target_dist) * SCATTER_PER_DISTANCE)
		target_pos.x += randf_range(-scatter_amount, scatter_amount)
		target_pos.z += randf_range(-scatter_amount * 0.5, scatter_amount * 0.5)  # Less Z scatter

	projectile._start_position = spawn_pos
	projectile._target_position = target_pos
	projectile._total_distance = spawn_pos.distance_to(target_pos)
	projectile.direction = (target_pos - spawn_pos).normalized()

	# Store target distance for hit detection
	projectile.set_meta("target_distance", target_dist)

	# Use proper 3D projectile visuals (not debug red boxes)
	projectile.debug_arrow_placeholder = false

	# Apply projectile scale based on weapon type
	var proj_scale: float = PROJECTILE_SCALE_CONFIG.get(weapon_name, 1.0)
	projectile.scale = Vector3(proj_scale, proj_scale, proj_scale)

	# Activate projectile
	projectile.activate()

	# Track projectile and stats
	_active_projectiles.append(projectile)
	shots_fired += 1

	# Connect cleanup handler
	projectile.returned_to_pool.connect(_on_projectile_returned.bind(projectile))

	# Play cannon boom audio
	if AudioManager and AudioManager.has_method("play_cannon_boom"):
		AudioManager.play_cannon_boom(weapon.global_position)

	# Trigger camera shake via BattleSignals if available
	if BattleSignals:
		BattleSignals.projectile_fired.emit(null, null)

	_update_stats_display()
	print("[ModelZoo] Fired %s from %s at %d units" % [
		Projectile.ProjectileType.keys()[proj_type], weapon_name, target_dist
	])


func _on_projectile_returned(projectile: Projectile):
	# Clean up projectile when it returns to pool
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
	print("[ModelZoo] HIT at %d units! Total: %d/%d" % [distance, total_hits, shots_fired])


func _reset_stats():
	total_hits = 0
	shots_fired = 0
	for dist in range_targets.keys():
		range_targets[dist]["hits"] = 0
		var label = range_targets[dist]["label"] as Label3D
		if label:
			label.text = "Hits: 0"
	_update_stats_display()
	_show_status("Stats reset!")
	print("[ModelZoo] Stats reset")


func _update_stats_display():
	if not hit_stats_label:
		return

	var accuracy: float = 0.0
	if shots_fired > 0:
		accuracy = (float(total_hits) / float(shots_fired)) * 100.0

	var selected_dist = RANGE_DISTANCES[selected_target_idx]
	var target_hits = 0
	if range_targets.has(selected_dist):
		target_hits = range_targets[selected_dist]["hits"]

	hit_stats_label.text = "Target: %d units\nHits: %d | Shots: %d\nAccuracy: %.1f%%" % [
		selected_dist, total_hits, shots_fired, accuracy
	]


func _process(delta):
	# === MOVING TARGET PATROL ===
	if targets_moving and use_live_targets:
		for dist in target_regiments.keys():
			var regiment = target_regiments[dist]
			if not is_instance_valid(regiment) or regiment.state == Regiment.State.DEAD:
				continue

			var base_pos: Vector3 = target_base_positions.get(dist, Vector3(0, 0, -dist))
			var direction: int = target_patrol_directions.get(dist, 1)

			# Move the regiment
			var current_x: float = regiment.global_position.x
			var new_x: float = current_x + direction * patrol_speed * delta

			# Bounce at patrol limits
			if new_x > base_pos.x + patrol_range:
				new_x = base_pos.x + patrol_range
				target_patrol_directions[dist] = -1
			elif new_x < base_pos.x - patrol_range:
				new_x = base_pos.x - patrol_range
				target_patrol_directions[dist] = 1

			regiment.global_position.x = new_x

	# Check all active projectiles for target collision
	var to_remove: Array[Projectile] = []

	for proj in _active_projectiles:
		if not is_instance_valid(proj) or not proj.is_active:
			to_remove.append(proj)
			continue

		var hit_detected: bool = false

		# === LIVE TARGET MODE: Check against live regiments ===
		if use_live_targets:
			for dist in target_regiments.keys():
				var regiment = target_regiments[dist]
				if not is_instance_valid(regiment) or regiment.state == Regiment.State.DEAD:
					continue

				# Check regiment center and account for formation spread
				var regiment_pos = regiment.global_position + Vector3(0, 1.5, 0)
				var proj_dist = proj.global_position.distance_to(regiment_pos)

				# Use projectile's AOE radius for hit detection, with minimum for formation coverage
				# Volley gun balls have small AOE (0.8), cannons have larger (4.0+)
				var hit_radius: float = maxf(proj.aoe_radius + 8.0, 10.0)  # AOE + formation spread

				if proj_dist < hit_radius:
					# Check if projectile is a volley gun ball (small scale = volley gun)
					var is_volley_ball: bool = proj.scale.x < 0.6

					# Calculate damage based on projectile type
					var base_damage: int = 10 + randi() % 6  # 10-15 base
					var artillery_damage: int = base_damage

					if is_volley_ball:
						# Volley gun: apply damage multiplier AND distance falloff
						var damage_mult: float = VOLLEY_GUN_DAMAGE_MULTIPLIER  # 0.12

						# Apply distance falloff within AOE
						if proj.aoe_damage_falloff and proj.aoe_radius > 0:
							var falloff_ratio: float = clampf(proj_dist / (proj.aoe_radius + 8.0), 0.0, 1.0)
							damage_mult *= lerpf(1.0, proj.aoe_min_damage_mult, falloff_ratio)

						artillery_damage = maxi(1, int(base_damage * damage_mult))

					print("[ArtilleryTest] HIT at %d units! proj_dist=%.1f dmg=%d (volley=%s)" % [
						dist, proj_dist, artillery_damage, is_volley_ball])

					# Apply damage
					regiment.take_casualties(artillery_damage)

					# Play explosion audio (not sword clanging!)
					if AudioManager and AudioManager.has_method("play_sfx_random"):
						AudioManager.play_sfx_random("explosion", 3, regiment.global_position)

					# Emit signal for stats tracking
					if BattleSignals:
						BattleSignals.regiment_attacked.emit(dummy_attacker_regiment, regiment, artillery_damage)

					# Update local stats immediately
					var old_soldiers = damage_stats[dist]["current"]
					var new_soldiers = regiment.current_soldiers
					damage_stats[dist]["damage"] += artillery_damage
					damage_stats[dist]["kills"] += max(0, old_soldiers - new_soldiers)
					damage_stats[dist]["current"] = new_soldiers
					_update_damage_stats_display()

					proj.deactivate()
					to_remove.append(proj)
					hit_detected = true
					break

		# === STATIC TARGET MODE: Check against static boards ===
		if not hit_detected and not use_live_targets:
			for dist in range_targets.keys():
				var target_data = range_targets[dist]
				var target_node_local = target_data["node"] as Node3D
				if not target_node_local:
					continue

				var target_pos = target_node_local.global_position
				var proj_dist = proj.global_position.distance_to(target_pos)

				# Hit detection radius based on target size (10x8 board)
				var hit_radius: float = 6.0

				if proj_dist < hit_radius:
					_register_hit(dist)
					proj.deactivate()
					to_remove.append(proj)
					break  # Only hit one target

	# Clean up
	for proj in to_remove:
		_active_projectiles.erase(proj)
		if is_instance_valid(proj):
			proj.queue_free()


func _spawn_crew_figures():
	# Crew positions relative to each weapon (in local weapon space)
	var crew_positions: Dictionary = {
		"Catapult": [Vector3(-2, 0, 1.5), Vector3(2, 0, 1.5), Vector3(0, 0, -2)],
		"MedievalMortar": [Vector3(-1.5, 0, 1), Vector3(1.5, 0, 1)],
		"GreatCannon": [Vector3(-1.5, 0, 1.5), Vector3(1.5, 0, 1.5), Vector3(0, 0, -1.5)],
		"VolleyGunWagon": [Vector3(-2.5, 0, 0), Vector3(2.5, 0, 0), Vector3(0, 0, 2)],
		"WarWagon": [Vector3(-2, 0, 1.5), Vector3(2, 0, 1.5)],
	}

	for weapon_name in siege_weapons.keys():
		if not crew_positions.has(weapon_name):
			continue

		var weapon = siege_weapons[weapon_name]
		var crew_list: Array[Node3D] = []

		for i in range(crew_positions[weapon_name].size()):
			var local_pos = crew_positions[weapon_name][i]
			var crew = _create_crew_sprite()
			crew.name = "Crew_" + str(i)
			# Add as sibling to weapon, not child (so scaling doesn't affect crew)
			add_child(crew)
			# Position relative to weapon's world position
			crew.position = weapon.position + local_pos * weapon.scale.x
			crew_list.append(crew)

		crew_figures[weapon_name] = crew_list


func _create_crew_sprite() -> Sprite3D:
	var sprite = Sprite3D.new()

	# Load the crew atlas texture (retired -> empty path loads nothing)
	var texture = load(CREW_SPRITE_PATH) if CREW_SPRITE_PATH != "" else null
	if texture:
		sprite.texture = texture
		# Set up atlas region (use first frame - south facing, idle)
		sprite.region_enabled = true
		var frame_w = texture.get_width() / SPRITE_FRAMES_H
		var frame_h = texture.get_height() / SPRITE_FRAMES_V
		sprite.region_rect = Rect2(0, 0, frame_w, frame_h)

		# Scale sprite to be approximately human height
		var pixel_scale = CREW_SPRITE_SIZE / frame_h
		sprite.pixel_size = pixel_scale
	else:
		push_warning("[ModelZoo] Could not load crew sprite: " + CREW_SPRITE_PATH)

	# Billboard so sprite always faces camera
	sprite.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y

	# Offset to stand on ground
	sprite.offset.y = sprite.texture.get_height() / SPRITE_FRAMES_V / 2.0 if sprite.texture else 32

	return sprite


func _create_ui():
	# Create CanvasLayer for UI
	var canvas = CanvasLayer.new()
	canvas.name = "ZooUI"
	add_child(canvas)

	# Main container - make it scrollable
	var scroll = ScrollContainer.new()
	scroll.anchor_left = 0
	scroll.anchor_top = 0
	scroll.offset_left = 10
	scroll.offset_top = 10
	scroll.offset_right = 380
	scroll.offset_bottom = 650
	canvas.add_child(scroll)

	ui_container = PanelContainer.new()
	ui_container.name = "ScalePanel"
	ui_container.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(ui_container)

	# Style the panel
	var style = StyleBoxFlat.new()
	style.bg_color = Color(0.1, 0.1, 0.1, 0.9)
	style.border_color = Color(0.4, 0.4, 0.4)
	style.set_border_width_all(2)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(10)
	ui_container.add_theme_stylebox_override("panel", style)

	# VBox for content
	var vbox = VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	ui_container.add_child(vbox)

	# Title
	var title = Label.new()
	title.text = "Siege Weapon Editor"
	title.add_theme_font_size_override("font_size", 20)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(title)

	# Separator
	vbox.add_child(HSeparator.new())

	# Create controls for each weapon
	for weapon_name in default_scales.keys():
		# Weapon header
		var header = Label.new()
		header.text = _format_weapon_name(weapon_name)
		header.add_theme_font_size_override("font_size", 14)
		header.add_theme_color_override("font_color", Color(0.9, 0.8, 0.5))
		vbox.add_child(header)

		# Scale row
		var scale_hbox = HBoxContainer.new()
		vbox.add_child(scale_hbox)

		var scale_lbl = Label.new()
		scale_lbl.text = "Scale:"
		scale_lbl.custom_minimum_size.x = 60
		scale_hbox.add_child(scale_lbl)

		var scale_slider = HSlider.new()
		scale_slider.min_value = 0.1
		scale_slider.max_value = 2.0
		scale_slider.step = 0.05
		scale_slider.value = current_scales.get(weapon_name, 1.0)
		scale_slider.custom_minimum_size.x = 180
		scale_slider.value_changed.connect(_on_scale_changed.bind(weapon_name))
		scale_hbox.add_child(scale_slider)
		scale_sliders[weapon_name] = scale_slider

		var scale_value = Label.new()
		scale_value.text = "%.2fx" % scale_slider.value
		scale_value.custom_minimum_size.x = 55
		scale_hbox.add_child(scale_value)
		scale_labels[weapon_name] = scale_value

		# Y Position row
		var y_hbox = HBoxContainer.new()
		vbox.add_child(y_hbox)

		var y_lbl = Label.new()
		y_lbl.text = "Height:"
		y_lbl.custom_minimum_size.x = 60
		y_hbox.add_child(y_lbl)

		var y_slider = HSlider.new()
		y_slider.min_value = -2.0
		y_slider.max_value = 2.0
		y_slider.step = 0.05
		y_slider.value = current_y_offsets.get(weapon_name, 0.0)
		y_slider.custom_minimum_size.x = 180
		y_slider.value_changed.connect(_on_y_changed.bind(weapon_name))
		y_hbox.add_child(y_slider)
		y_sliders[weapon_name] = y_slider

		var y_value = Label.new()
		y_value.text = "%+.2f" % y_slider.value
		y_value.custom_minimum_size.x = 55
		y_hbox.add_child(y_value)
		y_labels[weapon_name] = y_value

		# Range row (edits actual regiment data!)
		if regiment_data_cache.has(weapon_name):
			var range_hbox = HBoxContainer.new()
			vbox.add_child(range_hbox)

			var range_lbl = Label.new()
			range_lbl.text = "Range:"
			range_lbl.custom_minimum_size.x = 60
			range_hbox.add_child(range_lbl)

			var range_slider = HSlider.new()
			range_slider.min_value = 20.0
			range_slider.max_value = 200.0
			range_slider.step = 5.0
			range_slider.value = regiment_data_cache[weapon_name].range_distance
			range_slider.custom_minimum_size.x = 180
			range_slider.value_changed.connect(_on_range_changed.bind(weapon_name))
			range_hbox.add_child(range_slider)
			range_sliders[weapon_name] = range_slider

			var range_value = Label.new()
			range_value.text = "%.0f" % range_slider.value
			range_value.custom_minimum_size.x = 55
			range_hbox.add_child(range_value)
			range_labels[weapon_name] = range_value

		# Small separator between weapons
		var small_sep = HSeparator.new()
		small_sep.modulate = Color(1, 1, 1, 0.3)
		vbox.add_child(small_sep)

	# Separator
	vbox.add_child(HSeparator.new())

	# Buttons
	var btn_hbox = HBoxContainer.new()
	btn_hbox.add_theme_constant_override("separation", 10)
	vbox.add_child(btn_hbox)

	var save_btn = Button.new()
	save_btn.text = "Save Config"
	save_btn.pressed.connect(_save_config)
	btn_hbox.add_child(save_btn)

	var load_btn = Button.new()
	load_btn.text = "Load Config"
	load_btn.pressed.connect(_load_and_apply_config)
	btn_hbox.add_child(load_btn)

	var reset_btn = Button.new()
	reset_btn.text = "Reset"
	reset_btn.pressed.connect(_reset_all_values)
	btn_hbox.add_child(reset_btn)

	# Save Ranges button (saves to actual .tres files!)
	var save_ranges_btn = Button.new()
	save_ranges_btn.text = "Save Ranges to Game"
	save_ranges_btn.add_theme_color_override("font_color", Color(1, 0.9, 0.3))
	save_ranges_btn.pressed.connect(_save_all_regiment_data)
	vbox.add_child(save_ranges_btn)

	# Copy button
	var copy_btn = Button.new()
	copy_btn.text = "Copy to Clipboard"
	copy_btn.pressed.connect(_copy_values)
	vbox.add_child(copy_btn)

	# Crew toggle
	var crew_toggle = CheckButton.new()
	crew_toggle.text = "Show Crew Figures"
	crew_toggle.button_pressed = true
	crew_toggle.toggled.connect(_toggle_crew_visibility)
	vbox.add_child(crew_toggle)

	# === LIVE TARGET CONTROLS ===
	vbox.add_child(HSeparator.new())

	var target_header = Label.new()
	target_header.text = "Target Mode"
	target_header.add_theme_font_size_override("font_size", 14)
	target_header.add_theme_color_override("font_color", Color(1.0, 0.6, 0.6))
	vbox.add_child(target_header)

	live_toggle_button = Button.new()
	live_toggle_button.text = "Live Units"
	live_toggle_button.add_theme_color_override("font_color", Color(1.0, 0.8, 0.5))
	live_toggle_button.pressed.connect(_toggle_target_mode)
	vbox.add_child(live_toggle_button)

	# Instructions
	var instructions = Label.new()
	instructions.text = "LMB: Select | RMB: Fire at target\n1-5: Fire weapon | Q/E: Target | R: Reset\nT: Toggle targets | U: Reset units\nM: Toggle movement | G: Toggle scatter\nA: Toggle AI targeting | WASD: Move"
	instructions.add_theme_font_size_override("font_size", 11)
	instructions.modulate = Color(0.6, 0.6, 0.6)
	vbox.add_child(instructions)

	# Status label
	var status = Label.new()
	status.name = "StatusLabel"
	status.text = ""
	status.add_theme_font_size_override("font_size", 11)
	status.modulate = Color(0.5, 1.0, 0.5)
	vbox.add_child(status)

	# Create the stats panel (on right side)
	_create_stats_panel()


func _format_weapon_name(weapon_name: String) -> String:
	# Convert CamelCase to readable name
	var result = ""
	for c in weapon_name:
		if c == c.to_upper() and result.length() > 0:
			result += " "
		result += c
	return result


func _on_scale_changed(value: float, weapon_name: String):
	current_scales[weapon_name] = value
	_apply_weapon_transform(weapon_name)

	# Update label
	if scale_labels.has(weapon_name):
		scale_labels[weapon_name].text = "%.2fx" % value


func _on_y_changed(value: float, weapon_name: String):
	current_y_offsets[weapon_name] = value
	_apply_weapon_transform(weapon_name)

	# Update label
	if y_labels.has(weapon_name):
		y_labels[weapon_name].text = "%+.2f" % value


func _apply_weapon_transform(weapon_name: String):
	if siege_weapons.has(weapon_name):
		var weapon = siege_weapons[weapon_name]
		var scale_val = current_scales.get(weapon_name, 1.0)
		var y_offset = current_y_offsets.get(weapon_name, 0.0)

		weapon.scale = Vector3.ONE * scale_val

		# Apply Y offset while keeping original X,Z
		if base_positions.has(weapon_name):
			var base_pos = base_positions[weapon_name]
			weapon.position = Vector3(base_pos.x, base_pos.y + y_offset, base_pos.z)

		# Update label in scene
		_update_scene_label(weapon_name)


func _update_scene_label(weapon_name: String):
	var label_node = get_node_or_null("Label_" + weapon_name.replace("Medieval", "").replace("Great", "").replace("Wagon", ""))
	if not label_node:
		label_node = get_node_or_null("Label_" + weapon_name)
	if label_node:
		var scale_val = current_scales.get(weapon_name, 1.0)
		var y_val = current_y_offsets.get(weapon_name, 0.0)
		label_node.text = "%s (%.2fx, Y:%+.1f)" % [_format_weapon_name(weapon_name), scale_val, y_val]


func _apply_all_values():
	for weapon_name in current_scales.keys():
		_apply_weapon_transform(weapon_name)


func _reset_all_values():
	current_scales = default_scales.duplicate()
	current_y_offsets = default_y_offsets.duplicate()

	for weapon_name in scale_sliders.keys():
		scale_sliders[weapon_name].value = default_scales.get(weapon_name, 1.0)
		y_sliders[weapon_name].value = default_y_offsets.get(weapon_name, 0.0)

	_apply_all_values()
	_show_status("Reset to defaults")


func _save_config():
	var config = {
		"scales": current_scales,
		"y_offsets": current_y_offsets,
	}

	var json_string = JSON.stringify(config, "\t")
	var file = FileAccess.open(CONFIG_PATH, FileAccess.WRITE)
	if file:
		file.store_string(json_string)
		file.close()
		print("[ModelZoo] Config saved to: ", CONFIG_PATH)
		_show_status("Saved to " + CONFIG_PATH)
	else:
		push_error("[ModelZoo] Failed to save config!")
		_show_status("Save failed!", Color(1, 0.5, 0.5))


func _load_config() -> bool:
	if not FileAccess.file_exists(CONFIG_PATH):
		return false

	var file = FileAccess.open(CONFIG_PATH, FileAccess.READ)
	if not file:
		return false

	var json_string = file.get_as_text()
	file.close()

	var json = JSON.new()
	var error = json.parse(json_string)
	if error != OK:
		push_error("[ModelZoo] Failed to parse config: ", json.get_error_message())
		return false

	var config = json.get_data()
	if config.has("scales"):
		for key in config.scales.keys():
			if current_scales.has(key):
				current_scales[key] = config.scales[key]

	if config.has("y_offsets"):
		for key in config.y_offsets.keys():
			if current_y_offsets.has(key):
				current_y_offsets[key] = config.y_offsets[key]

	print("[ModelZoo] Config loaded from: ", CONFIG_PATH)
	return true


func _load_and_apply_config():
	if _load_config():
		# Update UI sliders
		for weapon_name in scale_sliders.keys():
			scale_sliders[weapon_name].value = current_scales.get(weapon_name, 1.0)
			y_sliders[weapon_name].value = current_y_offsets.get(weapon_name, 0.0)
		_apply_all_values()
		_show_status("Config loaded!")
	else:
		_show_status("No config file found", Color(1, 0.8, 0.5))


func _copy_values():
	var text = "# Siege Weapon Config:\n"
	for weapon_name in current_scales.keys():
		text += "%s: scale=%.2f, y_offset=%.2f\n" % [weapon_name, current_scales[weapon_name], current_y_offsets[weapon_name]]
	DisplayServer.clipboard_set(text)
	_show_status("Copied to clipboard!")


func _toggle_crew_visibility(is_visible: bool):
	for weapon_name in crew_figures.keys():
		for crew in crew_figures[weapon_name]:
			crew.visible = is_visible


func _show_status(msg: String, color: Color = Color(0.5, 1.0, 0.5)):
	var status_label = ui_container.get_node_or_null("VBoxContainer/StatusLabel")
	if not status_label:
		# Try to find it differently
		for child in ui_container.get_children():
			if child is VBoxContainer:
				status_label = child.get_node_or_null("StatusLabel")
				break

	if status_label:
		status_label.text = msg
		status_label.modulate = color
		# Clear after 3 seconds
		get_tree().create_timer(3.0).timeout.connect(func(): status_label.text = "")


# =============================================================================
# RANGE EDITING
# =============================================================================

func _on_range_changed(value: float, weapon_name: String):
	"""Update range_distance in regiment data and runtime config."""
	if not regiment_data_cache.has(weapon_name):
		return

	# Update cached regiment data
	regiment_data_cache[weapon_name].range_distance = value

	# Update mutable weapon_ranges dictionary
	weapon_ranges[weapon_name] = int(value)

	# Update label
	if range_labels.has(weapon_name):
		range_labels[weapon_name].text = "%.0f" % value

	# Update scene label
	var label_mappings: Dictionary = {
		"Catapult": "Label_Catapult",
		"MedievalMortar": "Label_Mortar",
		"GreatCannon": "Label_Cannon",
		"VolleyGunWagon": "Label_Volley",
		"WarWagon": "Label_WarWagon",
	}
	if label_mappings.has(weapon_name):
		var label_node = get_node_or_null(label_mappings[weapon_name])
		if label_node:
			var key_num = 0
			for k in WEAPON_FIRE_CONFIG.keys():
				if WEAPON_FIRE_CONFIG[k][0] == weapon_name:
					key_num = k
					break
			label_node.text = "%d: %s\nRange: %.0f" % [key_num, _format_weapon_name(weapon_name), value]

	print("[ModelZoo] Range changed: %s = %.0f" % [weapon_name, value])


func _save_regiment_data(weapon_name: String):
	"""Save regiment data back to .tres file."""
	if not regiment_data_cache.has(weapon_name):
		return false

	if not WEAPON_REGIMENT_MAP.has(weapon_name):
		return false

	var path = WEAPON_REGIMENT_MAP[weapon_name]
	var data = regiment_data_cache[weapon_name]

	var result = ResourceSaver.save(data, path)
	if result == OK:
		print("[ModelZoo] Saved regiment: %s (range: %.0f)" % [path, data.range_distance])
		return true
	else:
		push_error("[ModelZoo] Failed to save regiment: %s (error: %d)" % [path, result])
		return false


func _save_all_regiment_data():
	"""Save all modified regiment data to their .tres files."""
	var saved_count = 0
	for weapon_name in regiment_data_cache.keys():
		if _save_regiment_data(weapon_name):
			saved_count += 1

	if saved_count > 0:
		_show_status("Saved %d regiment files!" % saved_count, Color(0.3, 1.0, 0.5))
	else:
		_show_status("Nothing to save", Color.YELLOW)


# =============================================================================
# LIVE TARGET SYSTEM
# =============================================================================

func _setup_live_target_system():
	"""Initialize the live target system with regiment scene and signal connections."""
	# Load regiment scene
	regiment_scene = preload("res://battle_system/nodes/regiment.tscn")
	if not regiment_scene:
		push_warning("[ModelZoo] Could not load regiment scene!")
		return

	# Initialize damage stats for each distance
	for dist in RANGE_DISTANCES:
		damage_stats[dist] = {
			"damage": 0,
			"kills": 0,
			"starting": 0,
			"current": 0
		}

	# Connect to damage signal
	if BattleSignals:
		BattleSignals.regiment_attacked.connect(_on_regiment_attacked)

	# Create dummy attacker regiment for damage origin
	_create_dummy_attacker()

	print("[ModelZoo] Live Target System initialized.")
	print("  T: Toggle target mode (static/live)")
	print("  U: Reset units (respawn all)")


func _create_dummy_attacker():
	"""Create an invisible dummy regiment to act as damage origin for projectiles."""
	if dummy_attacker_regiment:
		return

	# Load a basic regiment data for the dummy
	var dummy_data: RegimentData = load("res://battle_system/data/regiments/grtcanon_regiment.tres")
	if not dummy_data:
		push_warning("[ModelZoo] Could not load regiment data for dummy attacker!")
		return

	dummy_attacker_regiment = regiment_scene.instantiate()
	dummy_attacker_regiment.data = dummy_data.duplicate()
	dummy_attacker_regiment.is_player_controlled = true
	dummy_attacker_regiment.current_soldiers = 4
	dummy_attacker_regiment.use_sprite_soldiers = false
	dummy_attacker_regiment.name = "DummyAttacker"
	add_child(dummy_attacker_regiment)

	# Hide it
	dummy_attacker_regiment.visible = false
	dummy_attacker_regiment.position = Vector3(0, -100, 0)  # Underground

	# Prevent AI processing
	dummy_attacker_regiment.add_to_group("player_regiments")

	print("[ModelZoo] Created dummy attacker regiment for damage origin")


func _toggle_target_mode():
	"""Toggle between static targets and live regiment targets."""
	use_live_targets = !use_live_targets

	if use_live_targets:
		# Hide static targets
		_set_static_targets_visible(false)
		# Spawn live regiments
		_spawn_all_target_regiments()
		_show_status("LIVE TARGETS enabled", Color(1.0, 0.5, 0.5))
	else:
		# Free live regiments
		_free_all_target_regiments()
		# Show static targets
		_set_static_targets_visible(true)
		_show_status("STATIC TARGETS enabled", Color(0.5, 1.0, 0.5))

	# Update button text
	if live_toggle_button:
		live_toggle_button.text = "Live Units" if not use_live_targets else "Static Targets"

	# Update stats panel visibility
	if stats_panel:
		stats_panel.visible = use_live_targets

	_update_damage_stats_display()


func _set_static_targets_visible(vis: bool):
	"""Show/hide static target boards."""
	for dist in range_targets.keys():
		var data = range_targets[dist]
		if data.has("node") and is_instance_valid(data["node"]):
			data["node"].visible = vis


func _spawn_all_target_regiments():
	"""Spawn target regiments at each distance."""
	for dist in TARGET_REGIMENT_CONFIG.keys():
		var regiment_path: String = TARGET_REGIMENT_CONFIG[dist]
		var regiment = _spawn_target_regiment(dist, regiment_path)
		if regiment:
			target_regiments[dist] = regiment
			# Initialize stats
			damage_stats[dist] = {
				"damage": 0,
				"kills": 0,
				"starting": regiment.current_soldiers,
				"current": regiment.current_soldiers
			}

	_update_damage_stats_display()
	print("[ModelZoo] Spawned %d target regiments" % target_regiments.size())


func _spawn_target_regiment(distance: int, regiment_path: String) -> Regiment:
	"""Spawn a single target regiment at the specified distance."""
	var data: RegimentData = load(regiment_path)
	if not data:
		push_warning("[ModelZoo] Could not load regiment: " + regiment_path)
		return null

	var regiment: Regiment = regiment_scene.instantiate()
	regiment.data = data.duplicate()
	regiment.is_player_controlled = false
	regiment.current_soldiers = data.max_soldiers
	regiment.use_sprite_soldiers = true
	regiment.name = "Target_%d_%s" % [distance, data.regiment_name.replace(" ", "_")]
	add_child(regiment)

	# Position at exact distance from weapon baseline (weapons at Z=0)
	var target_z: float = WEAPON_BASELINE_Z - distance
	regiment.global_position = Vector3(0, 0, target_z)

	# Face south (toward the weapons)
	regiment.set_initial_facing(Vector3(0, 0, 1))

	# Initialize patrol data for moving targets
	target_base_positions[distance] = Vector3(0, 0, target_z)
	target_patrol_directions[distance] = 1 if randi() % 2 == 0 else -1  # Random starting direction

	# Add to enemy group for damage detection
	regiment.add_to_group("enemy_regiments")
	regiment.add_to_group("all_regiments")
	regiment.add_to_group("target_regiments")

	# Connect to death signal
	regiment.tree_exiting.connect(_on_target_regiment_destroyed.bind(distance))

	print("[ModelZoo] Spawned %s at %d units" % [data.regiment_name, distance])
	return regiment


func _free_all_target_regiments():
	"""Free all spawned target regiments."""
	for dist in target_regiments.keys():
		var regiment = target_regiments[dist]
		if is_instance_valid(regiment):
			regiment.queue_free()

	target_regiments.clear()
	print("[ModelZoo] Freed all target regiments")


func _reset_target_regiments():
	"""Reset (respawn) all target regiments with full health."""
	if not use_live_targets:
		return

	_free_all_target_regiments()

	# Reset damage stats
	for dist in RANGE_DISTANCES:
		damage_stats[dist] = {
			"damage": 0,
			"kills": 0,
			"starting": 0,
			"current": 0
		}
	shots_fired = 0

	# Respawn
	_spawn_all_target_regiments()
	_show_status("Units reset!", Color.GREEN)


func _on_regiment_attacked(attacker: Regiment, defender: Regiment, damage: int):
	"""Handle damage dealt to target regiments - update stats panel."""
	if not use_live_targets:
		return

	# Find which distance this regiment belongs to
	for dist in target_regiments.keys():
		var regiment = target_regiments[dist]
		if regiment == defender:
			# Update damage stats
			var old_soldiers = damage_stats[dist]["current"]
			var new_soldiers = regiment.current_soldiers
			var casualties = old_soldiers - new_soldiers

			damage_stats[dist]["damage"] += damage
			damage_stats[dist]["kills"] += casualties
			damage_stats[dist]["current"] = new_soldiers

			_update_damage_stats_display()
			print("[ModelZoo] Hit at %d: damage=%d, casualties=%d, remaining=%d/%d" % [
				dist, damage, casualties, new_soldiers, damage_stats[dist]["starting"]
			])
			break


func _on_target_regiment_destroyed(distance: int):
	"""Handle when a target regiment is destroyed."""
	print("[ModelZoo] Target at %d units destroyed!" % distance)
	if target_regiments.has(distance):
		target_regiments.erase(distance)


# =============================================================================
# STATS PANEL UI
# =============================================================================

func _create_stats_panel():
	"""Create the damage stats panel on the right side of the screen."""
	var canvas = get_node_or_null("ZooUI")
	if not canvas:
		return

	# Create right-side panel
	stats_panel = PanelContainer.new()
	stats_panel.name = "StatsPanel"
	stats_panel.anchor_left = 1.0
	stats_panel.anchor_right = 1.0
	stats_panel.anchor_top = 0
	stats_panel.offset_left = -320
	stats_panel.offset_top = 10
	stats_panel.offset_right = -10
	stats_panel.offset_bottom = 500
	stats_panel.visible = false  # Hidden by default (static targets mode)
	canvas.add_child(stats_panel)

	# Style
	var style = StyleBoxFlat.new()
	style.bg_color = Color(0.1, 0.05, 0.05, 0.9)
	style.border_color = Color(0.6, 0.3, 0.3)
	style.set_border_width_all(2)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(10)
	stats_panel.add_theme_stylebox_override("panel", style)

	# Content VBox
	var vbox = VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 4)
	stats_panel.add_child(vbox)

	# Title
	var title = Label.new()
	title.text = "DAMAGE STATS"
	title.add_theme_font_size_override("font_size", 18)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_color_override("font_color", Color(1.0, 0.7, 0.7))
	vbox.add_child(title)

	vbox.add_child(HSeparator.new())

	# Stats labels for each distance
	for dist in RANGE_DISTANCES:
		var dist_container = VBoxContainer.new()
		dist_container.add_theme_constant_override("separation", 2)
		vbox.add_child(dist_container)

		# Distance header
		var header = Label.new()
		var regiment_name = _get_target_regiment_name(dist)
		header.text = "%du: %s" % [dist, regiment_name]
		header.add_theme_font_size_override("font_size", 13)
		header.add_theme_color_override("font_color", Color(0.9, 0.8, 0.5))
		dist_container.add_child(header)

		# Stats line
		var stats_label = Label.new()
		stats_label.name = "Stats_%d" % dist
		stats_label.text = "  Soldiers: --/-- | Dmg: 0 | Kills: 0"
		stats_label.add_theme_font_size_override("font_size", 11)
		stats_label.add_theme_color_override("font_color", Color(0.7, 0.7, 0.7))
		dist_container.add_child(stats_label)
		stats_labels[dist] = stats_label

		# Small separator
		var sep = HSeparator.new()
		sep.modulate = Color(1, 1, 1, 0.3)
		vbox.add_child(sep)

	# Totals section
	var totals_header = Label.new()
	totals_header.text = "TOTALS"
	totals_header.add_theme_font_size_override("font_size", 14)
	totals_header.add_theme_color_override("font_color", Color(1.0, 1.0, 0.7))
	vbox.add_child(totals_header)

	total_stats_label = Label.new()
	total_stats_label.text = "Damage: 0 | Kills: 0 | Shots: 0"
	total_stats_label.add_theme_font_size_override("font_size", 12)
	vbox.add_child(total_stats_label)

	vbox.add_child(HSeparator.new())

	# Control buttons
	var btn_hbox = HBoxContainer.new()
	btn_hbox.add_theme_constant_override("separation", 8)
	vbox.add_child(btn_hbox)

	var reset_btn = Button.new()
	reset_btn.text = "Reset Units"
	reset_btn.pressed.connect(_reset_target_regiments)
	btn_hbox.add_child(reset_btn)

	var reform_btn = Button.new()
	reform_btn.text = "Reformation Demo"
	reform_btn.pressed.connect(_run_reformation_demo)
	btn_hbox.add_child(reform_btn)


func _get_target_regiment_name(distance: int) -> String:
	"""Get the regiment name for a given distance from config."""
	if not TARGET_REGIMENT_CONFIG.has(distance):
		return "Unknown"

	var path: String = TARGET_REGIMENT_CONFIG[distance]
	var data: RegimentData = load(path)
	if data:
		return data.regiment_name
	return "Unknown"


func _update_damage_stats_display():
	"""Update all stats labels with current damage data."""
	if not stats_panel:
		return

	var total_damage: int = 0
	var total_kills: int = 0

	for dist in RANGE_DISTANCES:
		if not stats_labels.has(dist):
			continue

		var label: Label = stats_labels[dist]
		var stats = damage_stats.get(dist, {"damage": 0, "kills": 0, "starting": 0, "current": 0})

		var current = stats.get("current", 0)
		var starting = stats.get("starting", 0)
		var damage = stats.get("damage", 0)
		var kills = stats.get("kills", 0)

		if starting > 0:
			label.text = "  Soldiers: %d/%d | Dmg: %d | Kills: %d" % [current, starting, damage, kills]
			# Color based on casualties
			var ratio = float(current) / float(starting)
			if ratio > 0.8:
				label.add_theme_color_override("font_color", Color(0.5, 1.0, 0.5))
			elif ratio > 0.5:
				label.add_theme_color_override("font_color", Color(1.0, 1.0, 0.5))
			elif ratio > 0.2:
				label.add_theme_color_override("font_color", Color(1.0, 0.7, 0.3))
			else:
				label.add_theme_color_override("font_color", Color(1.0, 0.3, 0.3))
		else:
			label.text = "  Soldiers: --/-- | Dmg: 0 | Kills: 0"
			label.add_theme_color_override("font_color", Color(0.5, 0.5, 0.5))

		total_damage += damage
		total_kills += kills

	# Update totals
	if total_stats_label:
		total_stats_label.text = "Damage: %d | Kills: %d | Shots: %d" % [total_damage, total_kills, shots_fired]


# =============================================================================
# REFORMATION SPEED DEMO
# =============================================================================

func _run_reformation_demo():
	"""Demonstrate formation reformation speed after casualties."""
	if not use_live_targets:
		_show_status("Enable Live Targets first!", Color.YELLOW)
		return

	# Find a regiment at 50 units (or closest available)
	var demo_regiment: Regiment = null
	var demo_distance: int = 50

	if target_regiments.has(demo_distance):
		demo_regiment = target_regiments[demo_distance]
	else:
		# Try other distances
		for dist in target_regiments.keys():
			demo_regiment = target_regiments[dist]
			demo_distance = dist
			break

	if not demo_regiment or not is_instance_valid(demo_regiment):
		_show_status("No regiment available for demo!", Color.RED)
		return

	# Apply 10 casualties
	var casualties_to_apply: int = 10
	var starting_soldiers = demo_regiment.current_soldiers

	_show_status("Applying %d casualties to %s..." % [casualties_to_apply, demo_regiment.data.regiment_name], Color.YELLOW)

	# Apply damage
	demo_regiment.take_casualties(casualties_to_apply)

	# Update stats
	damage_stats[demo_distance]["damage"] += casualties_to_apply * 3  # Estimated damage
	damage_stats[demo_distance]["kills"] += casualties_to_apply
	damage_stats[demo_distance]["current"] = demo_regiment.current_soldiers
	_update_damage_stats_display()

	# Show reformation timing info
	await get_tree().create_timer(0.5).timeout
	_show_status("Reformation: 0.8s base + stagger (watch formation consolidate)", Color.GREEN)

	# Display timing values in console
	print("\n=== REFORMATION SPEED DEMO ===")
	print("Regiment: %s at %d units" % [demo_regiment.data.regiment_name, demo_distance])
	print("Casualties applied: %d (%d -> %d soldiers)" % [casualties_to_apply, starting_soldiers, demo_regiment.current_soldiers])
	print("\nKey timing values:")
	print("  LINE formation: 2.0s base (infantry 1.0x)")
	print("  SQUARE formation: 4.0s base (infantry 1.0x)")
	print("  Cavalry multiplier: 0.6x (faster)")
	print("  Stagger: up to 35% added for outer soldiers")
	print("  Consolidation delay: 0.8s before reform starts")
	print("==============================\n")
