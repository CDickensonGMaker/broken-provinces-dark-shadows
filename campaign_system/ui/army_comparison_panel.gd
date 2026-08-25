# Panel displaying side-by-side comparison of player vs enemy army strength.
# Shows total soldiers, unit breakdown, morale, and supply status.
class_name ArmyComparisonPanel
extends Control


# UI References (set these in the scene or create dynamically)
@onready var player_panel: Control = $Frame/Content/HBoxContainer/PlayerPanel
@onready var enemy_panel: Control = $Frame/Content/HBoxContainer/EnemyPanel
@onready var vs_label: Label = $Frame/Content/HBoxContainer/VSLabel

# Player side labels
@onready var player_title: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/Title
@onready var player_total: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/TotalSoldiers
@onready var player_infantry: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/Infantry
@onready var player_ranged: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/Ranged
@onready var player_cavalry: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/Cavalry
@onready var player_morale: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/Morale
@onready var player_supply: Label = $Frame/Content/HBoxContainer/PlayerPanel/VBox/Supply

# Enemy side labels
@onready var enemy_title: Label = $Frame/Content/HBoxContainer/EnemyPanel/VBox/Title
@onready var enemy_total: Label = $Frame/Content/HBoxContainer/EnemyPanel/VBox/TotalSoldiers
@onready var enemy_infantry: Label = $Frame/Content/HBoxContainer/EnemyPanel/VBox/Infantry
@onready var enemy_ranged: Label = $Frame/Content/HBoxContainer/EnemyPanel/VBox/Ranged
@onready var enemy_cavalry: Label = $Frame/Content/HBoxContainer/EnemyPanel/VBox/Cavalry
@onready var enemy_morale: Label = $Frame/Content/HBoxContainer/EnemyPanel/VBox/Morale

# Strength bar (visual comparison)
@onready var strength_bar: ProgressBar = $Frame/Content/StrengthBar

# Colors — advantage/disadvantage read as green/red status, not part of the
# gold/iron chrome; disadvantage and unknown map onto the theme's negative
# and dim tokens so there is still only one "muted"/one "danger" value
# project-wide (research §Palette).
const COLOR_ADVANTAGE := Color(0.35, 0.68, 0.35, 1.0)
const COLOR_DISADVANTAGE := DarkShadowsTheme.BLOOD_EMBER
const COLOR_NEUTRAL := DarkShadowsTheme.BONE_PARCHMENT
const COLOR_UNKNOWN := DarkShadowsTheme.OILED_STEEL


func _ready() -> void:
	theme = DarkShadowsTheme.create_theme()
	_setup_ui()


func _setup_ui() -> void:
	# Create UI if not set up in scene
	if not has_node("Frame"):
		_create_comparison_ui()


func _create_comparison_ui() -> void:
	# Outer frame + inner content panel (research §Panel recipe).
	var frame := PanelContainer.new()
	frame.name = "Frame"
	frame.add_theme_stylebox_override("panel", DarkShadowsTheme.make_frame_panel())
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(frame)

	var frame_vbox := VBoxContainer.new()
	frame_vbox.add_theme_constant_override("separation", 0)
	frame.add_child(frame_vbox)

	var header := Label.new()
	header.text = "ARMY COMPARISON"
	header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	header.add_theme_stylebox_override("normal", DarkShadowsTheme.make_header_strip())
	header.add_theme_font_override("font", DarkShadowsTheme.cinzel_bold())
	header.add_theme_font_size_override("font_size", DarkShadowsTheme.FONT_SIZE_HEADER)
	header.add_theme_color_override("font_color", DarkShadowsTheme.BRIGHT_BRASS)
	frame_vbox.add_child(header)

	var content := PanelContainer.new()
	content.name = "Content"
	content.add_theme_stylebox_override("panel", DarkShadowsTheme.make_content_panel())
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame_vbox.add_child(content)

	var content_vbox := VBoxContainer.new()
	content_vbox.add_theme_constant_override("separation", 8)
	content.add_child(content_vbox)

	# Dynamically create the comparison UI
	var hbox := HBoxContainer.new()
	hbox.name = "HBoxContainer"
	hbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hbox.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content_vbox.add_child(hbox)

	# Player panel
	player_panel = _create_army_panel("YOUR FORCES", true)
	hbox.add_child(player_panel)

	# VS label
	vs_label = Label.new()
	vs_label.name = "VSLabel"
	vs_label.text = "VS"
	vs_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vs_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	vs_label.custom_minimum_size = Vector2(60, 0)
	vs_label.add_theme_font_override("font", DarkShadowsTheme.cinzel_regular())
	vs_label.add_theme_color_override("font_color", DarkShadowsTheme.AGED_BRASS)
	hbox.add_child(vs_label)

	# Enemy panel
	enemy_panel = _create_army_panel("ENEMY FORCES", false)
	hbox.add_child(enemy_panel)

	# Strength bar
	strength_bar = ProgressBar.new()
	strength_bar.name = "StrengthBar"
	strength_bar.min_value = 0
	strength_bar.max_value = 100
	strength_bar.value = 50
	strength_bar.show_percentage = false
	strength_bar.custom_minimum_size = Vector2(0, 20)
	content_vbox.add_child(strength_bar)


func _create_army_panel(title: String, is_player: bool) -> Control:
	var panel := PanelContainer.new()
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	var vbox := VBoxContainer.new()
	vbox.name = "VBox"
	vbox.add_theme_constant_override("separation", 4)
	panel.add_child(vbox)

	# Title
	var title_label := Label.new()
	title_label.name = "Title"
	title_label.text = title
	title_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_label.add_theme_font_override("font", DarkShadowsTheme.cinzel_regular())
	title_label.add_theme_color_override("font_color", DarkShadowsTheme.BONE_PARCHMENT)
	vbox.add_child(title_label)

	# Separator
	var sep := HSeparator.new()
	sep.modulate = DarkShadowsTheme.AGED_BRASS
	vbox.add_child(sep)

	# Stats
	var stats := ["TotalSoldiers", "Infantry", "Ranged", "Cavalry", "Morale", "Supply"]
	for stat in stats:
		var label := Label.new()
		label.name = stat
		label.text = "%s: ---" % stat
		label.add_theme_font_override("font", DarkShadowsTheme.spectral_regular())
		label.add_theme_font_size_override("font_size", DarkShadowsTheme.FONT_SIZE_STAT)
		vbox.add_child(label)

		# Store reference
		if is_player:
			match stat:
				"TotalSoldiers": player_total = label
				"Infantry": player_infantry = label
				"Ranged": player_ranged = label
				"Cavalry": player_cavalry = label
				"Morale": player_morale = label
				"Supply": player_supply = label
		else:
			match stat:
				"TotalSoldiers": enemy_total = label
				"Infantry": enemy_infantry = label
				"Ranged": enemy_ranged = label
				"Cavalry": enemy_cavalry = label
				"Morale": enemy_morale = label

	if is_player:
		player_title = vbox.get_node("Title")
	else:
		enemy_title = vbox.get_node("Title")

	return panel


func update_comparison(player_battalion: Resource, enemy_data: Dictionary) -> void:
	_update_player_side(player_battalion)
	_update_enemy_side(enemy_data)
	_update_strength_bar(player_battalion, enemy_data)


func _update_player_side(battalion: Resource) -> void:
	if not battalion:
		return

	var strength := battalion.get_strength_summary()

	if player_total:
		player_total.text = "Total: %d soldiers" % strength.total
	if player_infantry:
		player_infantry.text = "Infantry: %d" % strength.infantry
	if player_ranged:
		player_ranged.text = "Ranged: %d" % strength.ranged
	if player_cavalry:
		player_cavalry.text = "Cavalry: %d" % strength.cavalry

	# Morale status
	if player_morale:
		var avg_morale := _get_average_morale(battalion)
		player_morale.text = "Morale: %s" % _morale_to_text(avg_morale)

	# Supply status
	if player_supply:
		player_supply.text = "Supply: %d%%" % int(battalion.supply_status)
		if battalion.supply_status < 50:
			player_supply.add_theme_color_override("font_color", COLOR_DISADVANTAGE)
		else:
			player_supply.add_theme_color_override("font_color", COLOR_NEUTRAL)


func _update_enemy_side(enemy_data: Dictionary) -> void:
	var scouted: bool = enemy_data.get("scouted", false)

	if enemy_total:
		var total: int = enemy_data.get("estimated_soldiers", 0)
		if scouted:
			enemy_total.text = "Total: %d soldiers" % total
		else:
			enemy_total.text = "Total: ~%d soldiers" % total

	if enemy_infantry:
		if scouted:
			enemy_infantry.text = "Infantry: %d" % enemy_data.get("infantry", 0)
		else:
			enemy_infantry.text = "Infantry: ???"

	if enemy_ranged:
		if scouted:
			enemy_ranged.text = "Ranged: %d" % enemy_data.get("ranged", 0)
		else:
			enemy_ranged.text = "Ranged: ???"

	if enemy_cavalry:
		if scouted:
			enemy_cavalry.text = "Cavalry: %d" % enemy_data.get("cavalry", 0)
		else:
			enemy_cavalry.text = "Cavalry: ???"

	if enemy_morale:
		if scouted:
			enemy_morale.text = "Morale: %s" % enemy_data.get("morale_text", "Unknown")
		else:
			enemy_morale.text = "Morale: Unknown"
			enemy_morale.add_theme_color_override("font_color", COLOR_UNKNOWN)


func _update_strength_bar(battalion: Resource, enemy_data: Dictionary) -> void:
	if not strength_bar:
		return

	var player_strength: int = battalion.get_total_soldiers()
	var enemy_strength: int = enemy_data.get("estimated_soldiers", 1)

	var total := player_strength + enemy_strength
	if total == 0:
		total = 1

	var player_percent := (float(player_strength) / total) * 100.0
	strength_bar.value = player_percent

	# Color based on advantage
	var fill := StyleBoxFlat.new()
	fill.set_corner_radius_all(2)
	if player_percent > 55:
		fill.bg_color = COLOR_ADVANTAGE
	elif player_percent < 45:
		fill.bg_color = COLOR_DISADVANTAGE
	else:
		fill.bg_color = COLOR_NEUTRAL
	strength_bar.add_theme_stylebox_override("fill", fill)


func _get_average_morale(battalion: Resource) -> float:
	var total_morale := 0.0
	var count := 0

	for regiment in battalion.regiments:
		if regiment.has_meta("base_morale"):
			total_morale += regiment.get_meta("base_morale")
			count += 1
		else:
			total_morale += 70.0  # Default
			count += 1

	if count == 0:
		return 70.0

	return total_morale / count


func _morale_to_text(morale: float) -> String:
	if morale >= 90:
		return "Excellent"
	elif morale >= 75:
		return "High"
	elif morale >= 60:
		return "Steady"
	elif morale >= 45:
		return "Wavering"
	elif morale >= 30:
		return "Shaken"
	else:
		return "Broken"


func get_strength_assessment() -> String:
	if not strength_bar:
		return "Unknown"

	var value: float = strength_bar.value
	if value > 65:
		return "Strong Advantage"
	elif value > 55:
		return "Slight Advantage"
	elif value > 45:
		return "Even Match"
	elif value > 35:
		return "Slight Disadvantage"
	else:
		return "Strong Disadvantage"
