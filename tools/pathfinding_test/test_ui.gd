## Test UI Controller for Pathfinding Test Scene
## Handles spawn controls, test case buttons, debug toggles, and metrics display.
extends CanvasLayer

# UI references
@onready var spawn_count_slider: HSlider = $PanelContainer/MarginContainer/VBoxContainer/SpawnPanel/SpawnCountSlider
@onready var spawn_count_label: Label = $PanelContainer/MarginContainer/VBoxContainer/SpawnPanel/SpawnCountLabel
@onready var spawn_mode_option: OptionButton = $PanelContainer/MarginContainer/VBoxContainer/SpawnPanel/SpawnModeOption
@onready var faction_player_check: CheckBox = $PanelContainer/MarginContainer/VBoxContainer/SpawnPanel/FactionPlayer
@onready var faction_enemy_check: CheckBox = $PanelContainer/MarginContainer/VBoxContainer/SpawnPanel/FactionEnemy
@onready var metrics_label: Label = $MetricsPanel/MarginContainer/MetricsLabel
@onready var speed_label: Label = $SpeedPanel/MarginContainer/VBoxContainer/SpeedLabel

# Reference to parent scene controller
var scene_controller: Node = null
var metrics: Node = null


func _ready() -> void:
	# Get references
	await get_tree().process_frame
	scene_controller = get_parent()
	metrics = scene_controller.get_node_or_null("PathfindingMetrics")

	# Setup UI defaults
	spawn_count_slider.value = 20
	spawn_count_label.text = "20"
	faction_player_check.button_pressed = true
	faction_enemy_check.button_pressed = false

	# Populate spawn mode options
	spawn_mode_option.add_item("Single Point", 0)
	spawn_mode_option.add_item("Spread", 1)
	spawn_mode_option.add_item("Line", 2)


func _process(_delta: float) -> void:
	_update_metrics_display()


func _update_metrics_display() -> void:
	if metrics and metrics.has_method("get_summary_text"):
		metrics_label.text = metrics.get_summary_text()


# === SPAWN PANEL SIGNALS ===

func _on_spawn_count_slider_value_changed(value: float) -> void:
	spawn_count_label.text = str(int(value))
	if scene_controller:
		scene_controller._on_spawn_count_changed(value)


func _on_spawn_mode_option_item_selected(index: int) -> void:
	if scene_controller:
		scene_controller._on_spawn_mode_changed(index)


func _on_faction_player_toggled(pressed: bool) -> void:
	if scene_controller:
		scene_controller._on_faction_player_toggled(pressed)


func _on_faction_enemy_toggled(pressed: bool) -> void:
	if scene_controller:
		scene_controller._on_faction_enemy_toggled(pressed)


func _on_spawn_button_pressed() -> void:
	if scene_controller:
		scene_controller._on_spawn_button_pressed()


func _on_clear_button_pressed() -> void:
	if scene_controller:
		scene_controller._on_clear_button_pressed()


# === TEST CASE SIGNALS ===

func _on_test_single_obstacle_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("single_obstacle")


func _on_test_head_on_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("head_on")


func _on_test_narrow_passage_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("narrow_passage")


func _on_test_formation_corner_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("formation_corner")


func _on_test_convergence_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("convergence")


func _on_test_criss_cross_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("criss_cross")


func _on_test_stress_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("stress")


func _on_run_all_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("run_all")


func _on_stop_test_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("stop")


# === METRICS PANEL SIGNALS ===

func _on_export_results_pressed() -> void:
	if metrics and metrics.has_method("export_results"):
		metrics.export_results()


func _on_reset_metrics_pressed() -> void:
	if metrics and metrics.has_method("reset_metrics"):
		metrics.reset_metrics()


# === SPEED CONTROL SIGNALS ===

func _on_speed_down_pressed() -> void:
	if scene_controller:
		scene_controller.game_speed = maxf(scene_controller.game_speed - 0.5, 0.5)
		Engine.time_scale = scene_controller.game_speed
		_update_speed_label()


func _on_speed_up_pressed() -> void:
	if scene_controller:
		scene_controller.game_speed = minf(scene_controller.game_speed + 0.5, 5.0)
		Engine.time_scale = scene_controller.game_speed
		_update_speed_label()


func _on_speed_reset_pressed() -> void:
	if scene_controller:
		scene_controller.game_speed = 1.0
		Engine.time_scale = 1.0
		_update_speed_label()


func _update_speed_label() -> void:
	if speed_label and scene_controller:
		speed_label.text = "Speed: %.1fx" % scene_controller.game_speed


# === BUILDING MAZE BUTTON ===

func _on_test_building_maze_pressed() -> void:
	if scene_controller:
		scene_controller._on_test_button_pressed("building_maze")
