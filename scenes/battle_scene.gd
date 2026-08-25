extends Node3D

# Preload for initial facing setup (Bug C fix)
const WorldCompassScript = preload("res://battle_system/data/world_compass.gd")

@onready var battle_terrain: Node3D = $BattleTerrain

var player_regiments: Array[Regiment] = []
var enemy_regiments: Array[Regiment] = []

# =============================================================================
# STRESS TEST CONFIGURATION
# =============================================================================
# Set to true to spawn units on each side for performance testing.
# Default is FALSE: only the dedicated stress scenes opt in. A true default here
# silently discards campaign/quick-battle armies on every one of the 33 maps.
@export var stress_test_mode: bool = false
@export var stress_test_units_per_side: int = 20
@export var enable_dynamic_weather: bool = true
@export var auto_start_battle: bool = false  # Auto-start battle after 2s for AI testing
@export var siege_defense_mode: bool = false  # Spawn defenders at capture points

# Regiment data for stress testing - Player: Melee front, Ranged middle, Artillery back
# ORDER MATTERS: First units spawn in FRONT row, last units spawn in BACK
const STRESS_TEST_PLAYER_REGIMENTS: Array[String] = [
	# === FRONT LINE: Melee Infantry (10 units) ===
	"res://battle_system/data/regiments/grtsword_regiment.tres",  # Greatswords
	"res://battle_system/data/regiments/empsword_regiment.tres",  # Westervale Swordsmen
	"res://battle_system/data/regiments/mcsword_regiment.tres",   # Sellswords
	"res://battle_system/data/regiments/bodygrd_regiment.tres",   # Westervale Footguard
	"res://battle_system/data/regiments/carlgrd_regiment.tres",   # Blackmere Greatswords
	"res://battle_system/data/regiments/halberdiers_regiment.tres",    # Halberdiers
	"res://battle_system/data/regiments/scaleguard_regiment.tres",  # Scaleback Guard
	"res://battle_system/data/regiments/dreadfen_spears_regiment.tres",  # Dreadfen Spears
	"res://battle_system/data/regiments/hammers_regiment.tres",   # Hammer Guard
	"res://battle_system/data/regiments/avengers_regiment.tres",  # Avengers
	# === SECOND LINE: Ranged Infantry (6 units) ===
	"res://battle_system/data/regiments/misthunter_regiment.tres",  # Mistfen Hunters
	"res://battle_system/data/regiments/mercxbow_regiment.tres",  # Blackwood Marksmen
	"res://battle_system/data/regiments/xbow_regiment.tres",      # Crossbowmen
	"res://battle_system/data/regiments/gravearch_regiment.tres",  # Skeleton Archers
	"res://battle_system/data/regiments/mercxbow_regiment.tres",  # Blackwood Marksmen 2
	"res://battle_system/data/regiments/misthunter_regiment.tres",  # Mistfen Hunters 2
	# === BACK LINE: Cavalry & Artillery (4 units) ===
	"res://battle_system/data/regiments/knights_regiment.tres",      # Blackmere Knights
	"res://battle_system/data/regiments/keelers_regiment.tres",   # Ironhoof Lancers
	"res://battle_system/data/regiments/impcanon_regiment.tres",  # Imperial Cannon
	"res://battle_system/data/regiments/grtcanon_regiment.tres",  # Great Cannon
]

# Enemy: Monsters and foot troops - Melee front, ranged back
# ORDER MATTERS: First units spawn in FRONT row, last units spawn in BACK
const STRESS_TEST_ENEMY_REGIMENTS: Array[String] = [
	# === FRONT LINE: Elite Infantry & Monsters (10 units) ===
	"res://battle_system/data/regiments/ironback_regiment.tres",  # Ironback Veterans
	"res://battle_system/data/regiments/bruisers_regiment.tres",    # Orc Bruisers
	"res://battle_system/data/regiments/troll_regiment.tres",     # Trolls (was giant — parked 2026-08-24)
	"res://battle_system/data/regiments/troll_regiment.tres",     # Trolls
	"res://battle_system/data/regiments/fen_behemoth_regiment.tres",  # Fen Behemoth
	"res://battle_system/data/regiments/sunscale_regiment.tres",  # Sunscale Vanguard
	"res://battle_system/data/regiments/misthunter_regiment.tres",  # Mistfen Hunters (was fenrunner — parked 2026-08-24)
	"res://battle_system/data/regiments/orc_reavers_regiment.tres",   # Orc Reavers
	"res://battle_system/data/regiments/orc_reavers_regiment.tres",   # Orc Reavers 2
	"res://battle_system/data/regiments/skelwar_regiment.tres",  # Skeleton Warriors
	# === SECOND LINE: Light Infantry (6 units) ===
	"res://battle_system/data/regiments/gloamgob_regiment.tres",  # Gloamwood Goblins
	"res://battle_system/data/regiments/gloamgob_regiment.tres",  # Gloamwood Goblins 2
	"res://battle_system/data/regiments/skelwar_regiment.tres",  # Skeleton Warriors 2
	"res://battle_system/data/regiments/gloamgob_regiment.tres",   # Gloamwood Goblins (was fanatic — parked 2026-08-24)
	"res://battle_system/data/regiments/orc_reavers_regiment.tres",   # Orc Reavers 3
	"res://battle_system/data/regiments/barrowward_regiment.tres",  # Barrow Wardens
	# === BACK LINE: Cavalry & Ranged (4 units) ===
	"res://battle_system/data/regiments/tusker_regiment.tres",  # Tusker Riders
	"res://battle_system/data/regiments/wolfride_regiment.tres",  # Wolf Riders
	"res://battle_system/data/regiments/tuskbow_regiment.tres",  # Tuskbow Archers
	"res://battle_system/data/regiments/gobarch_regiment.tres",   # Goblin Archers
]


## The 33 generated battle maps are parameter stubs (BattleScene + BattleTerrain +
## BattleOverScreen) with no camera, HUD, light or environment — without this they can
## never leave the deployment phase because the start button lives in the HUD.
## Injecting the rig here fixes every map through the one script they already share;
## scenes that carry their own rig (battle_scene.tscn, blender stress map) are left alone.
func _ensure_battle_rig() -> void:
	if get_node_or_null("BattleCamera") == null:
		var camera := Camera3D.new()
		camera.name = "BattleCamera"
		camera.set_script(load("res://camera/battle_camera.gd"))
		camera.fov = 60.0
		# The camera must look ALONG the deployment axis, which is X:
		# DeploymentManager splits the field at x = 0 with the player on
		# negative X (deployment_manager.gd:17,157). The camera used to sit at
		# +Z looking down -Z, so the player's army was off to the LEFT of screen
		# and the enemy to the right — and on river maps the channel (traced
		# along Z, battle_river.gd:57) appeared to run away from the viewer
		# instead of across his front. His report: "the battlefield is split the
		# wrong way with the water going down the middle instead of across it."
		#
		# Standing behind the player's line looking toward the enemy puts your
		# army at the bottom of the screen and the river across your front,
		# which is the Total War framing and what the deployment code always
		# intended.
		camera.position = Vector3(-40, 30, 0)
		camera.rotation_degrees = Vector3(-45, -90, 0)
		var half := Vector2(300, 300)
		var terrain := get_node_or_null("BattleTerrain")
		if terrain != null and "terrain_size" in terrain:
			half = terrain.terrain_size * 0.5
		camera.map_bounds_min = Vector3(-half.x - 100.0, 0, -half.y - 100.0)
		camera.map_bounds_max = Vector3(half.x + 100.0, 120, half.y + 100.0)
		add_child(camera)
		camera.make_current()

	if get_node_or_null("WorldEnvironment") == null:
		var env := Environment.new()
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0.45, 0.6, 0.75)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.9, 0.9, 0.95)
		env.ambient_light_energy = 0.7
		var world_env := WorldEnvironment.new()
		world_env.name = "WorldEnvironment"
		world_env.environment = env
		add_child(world_env)

	if get_node_or_null("DirectionalLight3D") == null:
		var light := DirectionalLight3D.new()
		light.name = "DirectionalLight3D"
		light.position = Vector3(0, 20, 0)
		light.rotation_degrees = Vector3(-50, -30, 0)
		light.light_energy = 1.2
		light.shadow_enabled = true
		add_child(light)

	if get_node_or_null("BattleHUD") == null:
		var hud := CanvasLayer.new()
		hud.name = "BattleHUD"
		hud.set_script(load("res://battle_system/ui/battle_hud.gd"))
		add_child(hud)

	if get_node_or_null("SelectionBoxOverlay") == null:
		var selection := CanvasLayer.new()
		selection.name = "SelectionBoxOverlay"
		selection.layer = 10
		selection.set_script(load("res://battle_system/ui/selection_box_overlay.gd"))
		add_child(selection)

	if get_node_or_null("BattleOverScreen") == null:
		var over := CanvasLayer.new()
		over.name = "BattleOverScreen"
		over.set_script(load("res://battle_system/ui/battle_over_screen.gd"))
		add_child(over)


## Units may only be placed once the ground and its props exist and navigation is baked.
## Falls back to a short timer only for maps whose terrain node predates the signal.
func _await_terrain() -> void:
	for node in get_children():
		if node is BattleTerrain:
			await (node as BattleTerrain).terrain_dressed
			return
	await get_tree().create_timer(0.6).timeout


func _ready():
	_ensure_battle_rig()

	# BattleHUD is a code-built CanvasLayer (no theme property of its own) — the
	# theme is set on the root Window so it cascades to every Control the HUD
	# builds. main_menu.gd sets its own theme locally, so this does not disturb it.
	get_tree().root.theme = DarkShadowsTheme.create_theme()

	# Add freeze debugger for stress testing
	if stress_test_mode:
		var freeze_debugger_script = load("res://battle_system/debug/freeze_debugger.gd")
		if freeze_debugger_script:
			var debugger = Node.new()
			debugger.set_script(freeze_debugger_script)
			debugger.name = "FreezeDebugger"
			add_child(debugger)
			print("[BattleScene] Freeze debugger ENABLED")

	# Add formation debug overlay (F5 to toggle - shows facing arrows and melee boxes)
	var formation_overlay_scene = load("res://battle_system/debug/formation_debug_overlay.tscn")
	if formation_overlay_scene:
		var overlay = formation_overlay_scene.instantiate()
		add_child(overlay)
		print("[BattleScene] Formation debug overlay available (F5 to toggle)")

	await _await_terrain()

	# Safety check - scene might be freed during await
	if not is_instance_valid(self):
		return

	# STRESS TEST MODE: Spawn units on each side
	if stress_test_mode:
		print("[STRESS TEST] Spawning %d units per side..." % stress_test_units_per_side)
		_setup_stress_test()
		# Enable dynamic weather for stress test
		if enable_dynamic_weather:
			_enable_dynamic_weather()
	# Check if coming from campaign with pre-defined regiments
	# Use has_node to safely check for autoload
	elif get_node_or_null("/root/BattleTransition") and get_node_or_null("/root/BattleTransition").has_battle_data():
		_setup_from_campaign()
	else:
		# Find all regiments (standalone mode)
		_gather_regiments()

	# Position regiments on terrain
	for regiment in player_regiments + enemy_regiments:
		_position_regiment_on_terrain(regiment)

	# Pull back along the deployment axis (X), not Z — same reason as
	# _ensure_battle_rig: armies split left/right of x = 0, so the viewer has to
	# stand behind his own line to see the field the way it is laid out.
	var camera = get_node_or_null("BattleCamera")
	if camera:
		camera.position = Vector3(-70, 55, 0)
		camera.rotation_degrees = Vector3(-45, -90, 0)

	# Don't auto-start battle - let deployment phase run first
	# Player clicks "CLICK TO START" button in BattleHUD to begin combat
	# The deployment_panel in battle_hud.gd handles this via _on_start_battle_pressed()

	if stress_test_mode:
		print("[STRESS TEST] Setup complete. %d player + %d enemy = %d total regiments" % [
			player_regiments.size(), enemy_regiments.size(),
			player_regiments.size() + enemy_regiments.size()
		])
		_print_army_composition()

		# Auto-start battle for AI testing
		if auto_start_battle:
			print("[STRESS TEST] Auto-starting battle in 2 seconds...")
			await get_tree().create_timer(2.0).timeout
			if is_instance_valid(self) and DeploymentManager:
				print("[STRESS TEST] Calling DeploymentManager.start_battle()")
				DeploymentManager.start_battle()
				# AI vs AI: BattleManager only builds a GeneralAI for the enemy
				# faction. Without one for faction 0 the player army is a statue
				# and an unattended battle can never happen. 1.5s delay lands
				# after BattleManager's own 1.0s enemy setup.
				get_tree().create_timer(1.5).timeout.connect(_setup_player_general_ai)


func _setup_from_campaign() -> void:
	# Get regiment data from campaign
	var player_data: Array = BattleTransition.get_player_regiments()
	var enemy_data: Array = BattleTransition.get_enemy_regiments()

	# Both sides deploy by archetype (melee front, ranged mid, artillery rear,
	# cavalry on the flanks) instead of the old single naive column — this IS
	# the AI pre-deployment for campaign battles (2026-08-17).
	_deploy_army_by_archetype(player_data, true, -1.0)
	_deploy_army_by_archetype(enemy_data, false, 1.0)

	# Wire up reinforcement system (Bug 3 fix)
	_setup_reinforcements()


## side_sign: -1 = west/player half, +1 = east/enemy half.
## Army-level formation (§F4, production/war_room/analysis/ntw_mod_study.md
## APPLY#4): tries an authored ArmyFormation first (faction whitelist +
## priority + a deterministic seed tie-break), and only falls back to the
## original hardcoded archetype rows if no formation is found or the solver
## returns nothing to place — so a missing/malformed .tres never blocks
## deployment, it just loses the identity layout for that battle.
func _deploy_army_by_archetype(army: Array, is_player: bool, side_sign: float) -> void:
	if army.is_empty():
		return

	var army_faction: String = (army[0] as RegimentData).faction
	var seed_value: int = hash(army_faction) + army.size()
	var formation: ArmyFormation = ArmyFormationSolver.select_formation(army_faction, seed_value)
	var local_positions: Array[Vector3] = ArmyFormationSolver.solve(army, formation) if formation else []

	if not local_positions.is_empty():
		var spawn_scale: float = _stress_spawn_scale()
		var front_x: float = side_sign * 60.0 * spawn_scale
		var facing: Vector3 = WorldCompassScript.EAST if side_sign < 0 else WorldCompassScript.WEST
		for i in army.size():
			var regiment := _spawn_regiment_from_data(army[i], is_player)
			var local_pos: Vector3 = local_positions[i]
			regiment.position = Vector3(
				front_x + side_sign * local_pos.x * spawn_scale, 0,
				local_pos.z * spawn_scale)
			regiment.set_initial_facing(facing)
			(player_regiments if is_player else enemy_regiments).append(regiment)
		return

	if formation != null:
		push_warning("[BattleScene] ArmyFormationSolver found formation '%s' for faction '%s' but produced no positions — falling back to hardcoded archetype layout" % [formation.formation_name, army_faction])
	_deploy_army_by_archetype_fallback(army, is_player, side_sign)


## Today's original hardcoded archetype layout (front/mid/rear+general row,
## cavalry split across both flanks), unchanged except that bucketing now
## calls the single reused classifier (ArmyFormationSolver.classify_regiment)
## instead of a second copy of the same match statement.
func _deploy_army_by_archetype_fallback(army: Array, is_player: bool, side_sign: float) -> void:
	var front: Array = []    # melee infantry + monsters
	var mid: Array = []      # ranged foot
	var rear: Array = []     # artillery + generals
	var flank: Array = []    # cavalry
	for regiment_data in army:
		var rd: RegimentData = regiment_data
		match ArmyFormationSolver.classify_regiment(rd):
			ArmyFormationSolver.CATEGORY_FLANK:
				flank.append(rd)
			ArmyFormationSolver.CATEGORY_REAR, ArmyFormationSolver.CATEGORY_GENERAL:
				rear.append(rd)
			ArmyFormationSolver.CATEGORY_MID:
				mid.append(rd)
			_:
				front.append(rd)

	var spawn_scale: float = _stress_spawn_scale()
	var col_spacing: float = 20.0 * spawn_scale
	var row_spacing: float = 25.0 * spawn_scale
	var front_x: float = side_sign * 60.0 * spawn_scale
	var facing: Vector3 = WorldCompassScript.EAST if side_sign < 0 else WorldCompassScript.WEST

	var rows: Array = [front, mid, rear]
	for row_idx in rows.size():
		var row: Array = rows[row_idx]
		var start_z: float = -(row.size() - 1) * col_spacing * 0.5
		for i in row.size():
			var regiment := _spawn_regiment_from_data(row[i], is_player)
			regiment.position = Vector3(
				front_x + side_sign * row_idx * row_spacing, 0,
				start_z + i * col_spacing)
			regiment.set_initial_facing(facing)
			(player_regiments if is_player else enemy_regiments).append(regiment)

	# Cavalry splits across both flanks, level with the mid row
	var flank_x: float = front_x + side_sign * row_spacing
	var flank_z: float = (front.size() + 1) * col_spacing * 0.5 + col_spacing
	for i in flank.size():
		var regiment := _spawn_regiment_from_data(flank[i], is_player)
		var z_side: float = 1.0 if i % 2 == 0 else -1.0
		regiment.position = Vector3(
			flank_x, 0, z_side * (flank_z + float(i / 2) * col_spacing * 0.6))
		regiment.set_initial_facing(facing)
		(player_regiments if is_player else enemy_regiments).append(regiment)


func _setup_reinforcements() -> void:
	# Set up reinforcement manager from campaign data
	if not ReinforcementManager:
		return

	var battle_data: Dictionary = BattleTransition.battle_data

	# Check if pre-battle screen provided explicit deployment order
	var core_data: Array = battle_data.get("core_regiments", [])
	var reinforcement_data: Array = battle_data.get("reinforcement_regiments", [])

	if core_data.size() > 0 or reinforcement_data.size() > 0:
		# Use pre-battle deployment - create a setup resource
		var setup := Resource.new()
		setup.set_meta("core_regiments", core_data)
		setup.set_meta("reinforcement_regiments", reinforcement_data)
		# ReinforcementManager expects these as properties, so set them
		if setup.has_method("set"):
			setup.set("core_regiments", core_data)
			setup.set("reinforcement_regiments", reinforcement_data)
		# Fallback: set up from regiment arrays directly
		ReinforcementManager.core_regiments = core_data.duplicate()
		ReinforcementManager.reinforcement_queue = reinforcement_data.duplicate()
		ReinforcementManager.all_regiments = core_data + reinforcement_data
		ReinforcementManager.original_core_strength = ReinforcementManager._calculate_strength(core_data)
		ReinforcementManager.current_wave = 0
		ReinforcementManager.reinforcements_spawned = 0
		ReinforcementManager.time_since_last_wave = 0.0
		print("[BattleScene] Reinforcements wired: %d core, %d in reserve" % [core_data.size(), reinforcement_data.size()])
	else:
		# No pre-battle screen - check for battalion data to use auto-split
		# This happens when using start_battle_from_campaign() directly
		var battalion_id: String = battle_data.get("battalion_id", "")
		if not battalion_id.is_empty() and CampaignManager:
			for battalion in CampaignManager.battalions:
				if battalion.battalion_id == battalion_id:
					ReinforcementManager.setup_from_battalion(battalion)
					print("[BattleScene] Reinforcements wired from battalion: %d core, %d reserve" % [
						ReinforcementManager.core_regiments.size(),
						ReinforcementManager.reinforcement_queue.size()
					])
					return

		# Final fallback: use player_regiments directly (first 8 core, rest reserve)
		var player_data: Array = battle_data.get("player_regiments", [])
		if player_data.size() > 0:
			ReinforcementManager.core_regiments.clear()
			ReinforcementManager.reinforcement_queue.clear()
			for i in range(player_data.size()):
				if i < ReinforcementManager.MAX_CORE_UNITS:
					ReinforcementManager.core_regiments.append(player_data[i])
				else:
					ReinforcementManager.reinforcement_queue.append(player_data[i])
			ReinforcementManager.all_regiments = player_data.duplicate()
			ReinforcementManager.original_core_strength = ReinforcementManager._calculate_strength(ReinforcementManager.core_regiments)
			print("[BattleScene] Reinforcements wired from player data: %d core, %d reserve" % [
				ReinforcementManager.core_regiments.size(),
				ReinforcementManager.reinforcement_queue.size()
			])


func _spawn_regiment_from_data(data: RegimentData, is_player: bool) -> Regiment:
	# Load regiment scene
	var regiment_scene := preload("res://battle_system/nodes/regiment.tscn")
	var regiment: Regiment = regiment_scene.instantiate()

	# Apply data
	regiment.data = data.duplicate()
	regiment.is_player_controlled = is_player

	# Use campaign's current_soldiers (may be wounded from previous battle)
	# Fall back to max_soldiers if not set
	var starting_soldiers: int = data.current_soldiers if data.current_soldiers > 0 else data.max_soldiers
	regiment.current_soldiers = starting_soldiers

	# Store starting count for casualty reporting (Bug 2 fix)
	regiment.set_meta("starting_soldiers", starting_soldiers)

	# Force sprite-based soldiers only (no 3D models)
	regiment.use_sprite_soldiers = true

	# Add to scene and groups
	add_child(regiment)
	regiment.add_to_group("all_regiments")
	if is_player:
		regiment.add_to_group("player_regiments")
	else:
		regiment.add_to_group("enemy_regiments")

	return regiment


func _gather_regiments():
	player_regiments.clear()
	enemy_regiments.clear()

	# Find all children that are regiments
	for child in get_children():
		if child is Regiment:
			# Check if player or enemy by naming convention or explicit setting
			if child.name.begins_with("Player") or child.is_player_controlled:
				child.is_player_controlled = true
				player_regiments.append(child)
			elif child.name.begins_with("Enemy") or not child.is_player_controlled:
				child.is_player_controlled = false
				enemy_regiments.append(child)

	# Also check nested regiments
	for regiment in get_tree().get_nodes_in_group("player_regiments"):
		if regiment is Regiment and regiment not in player_regiments:
			player_regiments.append(regiment)

	for regiment in get_tree().get_nodes_in_group("enemy_regiments"):
		if regiment is Regiment and regiment not in enemy_regiments:
			enemy_regiments.append(regiment)


func _position_regiment_on_terrain(regiment: Regiment):
	if battle_terrain and battle_terrain.terrain:
		var height = battle_terrain.terrain.get_height_at(regiment.global_position)
		regiment.global_position.y = height + 0.5


# =============================================================================
# STRESS TEST SPAWNING
# =============================================================================

func _setup_stress_test() -> void:
	## Spawn many units for performance stress testing.
	## Removes existing scene regiments and spawns fresh ones in grid formation.

	# First, remove existing regiments from scene (the ones defined in .tscn)
	for child in get_children():
		if child is Regiment:
			child.queue_free()

	player_regiments.clear()
	enemy_regiments.clear()

	# Load regiment data resources
	var player_regiment_resources: Array = []
	for path in STRESS_TEST_PLAYER_REGIMENTS:
		var res = load(path)
		if res:
			player_regiment_resources.append(res)

	var enemy_regiment_resources: Array = []
	for path in STRESS_TEST_ENEMY_REGIMENTS:
		var res = load(path)
		if res:
			enemy_regiment_resources.append(res)

	if player_regiment_resources.is_empty() or enemy_regiment_resources.is_empty():
		push_error("[STRESS TEST] Failed to load regiment resources!")
		return

	# Calculate grid layout - ROWS go across (Z direction), units side by side (X direction)
	# 10 units per row = front line of melee, then archers, then cavalry/artillery
	#
	# The reference constants are authored for the 1200x1200 sandbox. They MUST scale
	# with the actual map: on a 180m map the raw +/-320 start lines put both armies
	# 230m OUTSIDE the terrain (off the navmesh - nothing can move, nothing fights).
	var units_per_row: int = 10
	var spawn_scale: float = _stress_spawn_scale()
	var row_spacing: float = 40.0 * spawn_scale  # X spacing between rows (depth)
	var col_spacing: float = 20.0 * spawn_scale  # Z spacing between units in a row

	# Spawn player units on LEFT side
	var player_start_x: float = -320.0 * spawn_scale
	var player_start_z: float = -90.0 * spawn_scale

	for i in range(stress_test_units_per_side):
		var row: int = i / units_per_row   # 0 = front line, 1 = second line, etc.
		var col: int = i % units_per_row   # Position within the row (side by side)

		# ROWS layout: X = depth (row pushes back), Z = width (col spreads sideways)
		var pos := Vector3(
			player_start_x - row * row_spacing,  # Front row at start_x, back rows behind
			10.0,
			player_start_z + col * col_spacing   # Units spread across Z axis
		)

		# Cycle through regiment types
		var regiment_data: RegimentData = player_regiment_resources[i % player_regiment_resources.size()]
		var regiment := _spawn_regiment_from_data(regiment_data.duplicate(), true)
		regiment.name = "PlayerUnit_%d" % i
		regiment.global_position = pos
		regiment.set_initial_facing(WorldCompassScript.EAST)  # Face enemy (to the right)
		player_regiments.append(regiment)

	# Spawn enemy units
	if siege_defense_mode:
		# SIEGE MODE: Spawn defenders at capture points
		var capture_points: Array = get_tree().get_nodes_in_group("capture_points")
		if capture_points.is_empty():
			push_warning("[STRESS TEST] Siege mode but no capture points found, using normal spawn")
			_spawn_enemy_units_normal(enemy_regiment_resources, units_per_row, col_spacing, row_spacing)
		else:
			_spawn_enemy_units_at_capture_points(enemy_regiment_resources, capture_points)
	else:
		# Normal mode: Spawn on RIGHT side
		_spawn_enemy_units_normal(enemy_regiment_resources, units_per_row, col_spacing, row_spacing)

	print("[STRESS TEST] Spawned %d player units and %d enemy units" % [
		player_regiments.size(), enemy_regiments.size()
	])


var _player_general_ai: GeneralAI = null


## Stress/auto battles are AI vs AI: give the player faction (0) the same
## GeneralAI treatment BattleManager gives the enemy (1). Mirrors the pattern
## proven in unit_zoo_controller.gd.
func _setup_player_general_ai() -> void:
	if not is_instance_valid(self) or _player_general_ai != null:
		return
	_player_general_ai = GeneralAI.new(0)
	var linked: int = 0
	for regiment in player_regiments:
		if not is_instance_valid(regiment):
			continue
		if not regiment.ai_controller:
			regiment._setup_ai_controller()
		if regiment.ai_controller:
			_player_general_ai.register_commander(regiment, regiment.ai_controller)
			linked += 1
	AIAutoload.register_general_ai(_player_general_ai, 0)
	print("[STRESS TEST] Player GeneralAI activated: %d regiments linked" % linked)
	if linked > 0:
		_player_general_ai.tick()


func _exit_tree() -> void:
	if _player_general_ai != null and AIAutoload:
		AIAutoload.unregister_general_ai(0)
		_player_general_ai = null


## Reference spawn constants assume a 1200m-wide map; scale them down for smaller
## fields so both armies land ON the terrain with room to close. Never scale up.
func _stress_spawn_scale() -> float:
	var map_width := 1200.0
	var terrain := get_node_or_null("BattleTerrain")
	if terrain != null and "terrain_size" in terrain:
		map_width = terrain.terrain_size.x
	return clampf(map_width / 1200.0, 0.05, 1.0)


func _spawn_enemy_units_normal(regiment_resources: Array, units_per_row: int, col_spacing: float, row_spacing: float) -> void:
	## Spawn enemy units on the right side (normal battle layout)
	var spawn_scale: float = _stress_spawn_scale()
	var enemy_start_x: float = 320.0 * spawn_scale
	var enemy_start_z: float = -90.0 * spawn_scale

	for i in range(stress_test_units_per_side):
		var row: int = i / units_per_row   # 0 = front line, 1 = second line, etc.
		var col: int = i % units_per_row   # Position within the row (side by side)

		# ROWS layout: X = depth (row pushes back), Z = width (col spreads sideways)
		var pos := Vector3(
			enemy_start_x + row * row_spacing,  # Front row at start_x, back rows behind
			10.0,
			enemy_start_z + col * col_spacing   # Units spread across Z axis
		)

		# Cycle through regiment types
		var regiment_data: RegimentData = regiment_resources[i % regiment_resources.size()]
		var regiment := _spawn_regiment_from_data(regiment_data.duplicate(), false)
		regiment.name = "EnemyUnit_%d" % i
		regiment.global_position = pos
		regiment.set_initial_facing(WorldCompassScript.WEST)  # Face player (to the left)
		enemy_regiments.append(regiment)


func _spawn_enemy_units_at_capture_points(regiment_resources: Array, capture_points: Array) -> void:
	## Spawn enemy units distributed across capture points for siege defense.
	## More units at higher-value points.

	# Sort capture points by value (highest first)
	capture_points.sort_custom(func(a, b): return a.get_point_value() > b.get_point_value())

	# Calculate total value for proportional distribution
	var total_value: int = 0
	for point in capture_points:
		total_value += point.get_point_value()

	if total_value == 0:
		total_value = capture_points.size()  # Fallback to equal distribution

	# Assign units proportionally to each capture point
	var unit_index: int = 0
	var point_assignments: Dictionary = {}  # CapturePoint -> count

	for point in capture_points:
		var proportion: float = float(point.get_point_value()) / float(total_value)
		var count: int = maxi(1, int(stress_test_units_per_side * proportion))
		point_assignments[point] = count

	# Spawn units at each capture point
	for point in capture_points:
		var count: int = point_assignments[point]
		var point_pos: Vector3 = point.global_position
		var radius: float = point.capture_radius * 0.6  # Spawn inside the capture radius

		for i in range(count):
			if unit_index >= stress_test_units_per_side:
				break

			# Position in a circle around the capture point
			var angle: float = (float(i) / float(count)) * TAU
			var offset: Vector3 = Vector3(cos(angle), 0, sin(angle)) * radius * (0.5 + randf() * 0.5)
			var pos: Vector3 = point_pos + offset
			pos.y = 10.0  # Will be snapped to terrain later

			# Cycle through regiment types
			var regiment_data: RegimentData = regiment_resources[unit_index % regiment_resources.size()]
			var regiment := _spawn_regiment_from_data(regiment_data.duplicate(), false)
			regiment.name = "EnemyUnit_%d" % unit_index
			regiment.global_position = pos
			regiment.set_initial_facing(WorldCompassScript.WEST)  # Bug C fix: face player
			enemy_regiments.append(regiment)
			unit_index += 1

		print("[STRESS TEST] Assigned %d defenders to %s (value=%d)" % [
			count, point.point_name, point.get_point_value()
		])


func _enable_dynamic_weather() -> void:
	## Enable dynamic weather cycling for stress test.
	var weather_controller := get_node_or_null("/root/WeatherController")
	if weather_controller:
		weather_controller.auto_weather_enabled = true
		weather_controller.auto_weather_min_interval = 45.0  # Change every 45-90 seconds
		weather_controller.auto_weather_max_interval = 90.0
		# Auto weather will cycle through presets automatically
		print("[STRESS TEST] Dynamic weather ENABLED")
		print("[STRESS TEST] Weather will cycle every 45-90 seconds")
	else:
		push_warning("[STRESS TEST] WeatherController not found - weather disabled")


func _print_army_composition() -> void:
	## Print detailed army composition for debugging.
	print("\n========== ARMY COMPOSITION ==========")
	print("--- PLAYER ARMY (%d units) ---" % player_regiments.size())
	var player_total_soldiers: int = 0
	for reg in player_regiments:
		if is_instance_valid(reg) and reg.data:
			print("  %s: %d soldiers (BS=%d, STR=%d, range=%d)" % [
				reg.data.regiment_name, reg.current_soldiers,
				reg.data.ballistic_skill, reg.data.strength,
				reg.data.range_distance
			])
			player_total_soldiers += reg.current_soldiers

	print("\n--- ENEMY ARMY (%d units) ---" % enemy_regiments.size())
	var enemy_total_soldiers: int = 0
	for reg in enemy_regiments:
		if is_instance_valid(reg) and reg.data:
			print("  %s: %d soldiers (ATK=%d, DEF=%d, STR=%d)" % [
				reg.data.regiment_name, reg.current_soldiers,
				reg.data.attack, reg.data.defense,
				reg.data.strength
			])
			enemy_total_soldiers += reg.current_soldiers

	print("\n--- TOTALS ---")
	print("Player: %d regiments, %d total soldiers" % [player_regiments.size(), player_total_soldiers])
	print("Enemy:  %d regiments, %d total soldiers" % [enemy_regiments.size(), enemy_total_soldiers])
	print("========================================\n")
