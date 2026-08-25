# Panel for managing reinforcement waves in pre-battle.
# Shows which units deploy first vs held as reinforcements.
class_name ReinforcementPanel
extends Control


signal deployment_order_changed(core_units: Array, reinforcements: Array)


const MAX_CORE_UNITS := 8  # First wave deployment limit
const CORE_COLOR := Color(0.4, 0.8, 0.4, 1.0)
const RESERVE_COLOR := DarkShadowsTheme.BRIGHT_BRASS

var battalion: Resource = null
var core_units: Array = []
var reserve_units: Array = []

var core_list: ItemList = null
var reserve_list: ItemList = null
var info_label: Label = null


func _ready() -> void:
	theme = DarkShadowsTheme.create_theme()
	_setup_ui()


func _setup_ui() -> void:
	var frame := PanelContainer.new()
	frame.name = "Frame"
	frame.add_theme_stylebox_override("panel", DarkShadowsTheme.make_frame_panel())
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(frame)

	var frame_vbox := VBoxContainer.new()
	frame_vbox.add_theme_constant_override("separation", 0)
	frame.add_child(frame_vbox)

	var header := Label.new()
	header.text = "DEPLOYMENT ORDER"
	header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	header.add_theme_stylebox_override("normal", DarkShadowsTheme.make_header_strip())
	header.add_theme_font_override("font", DarkShadowsTheme.cinzel_bold())
	header.add_theme_font_size_override("font_size", DarkShadowsTheme.FONT_SIZE_HEADER)
	header.add_theme_color_override("font_color", DarkShadowsTheme.BRIGHT_BRASS)
	frame_vbox.add_child(header)

	var content := PanelContainer.new()
	content.add_theme_stylebox_override("panel", DarkShadowsTheme.make_content_panel())
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame_vbox.add_child(content)

	var main_vbox := VBoxContainer.new()
	main_vbox.add_theme_constant_override("separation", 10)
	content.add_child(main_vbox)

	# Info text
	info_label = Label.new()
	info_label.text = "First %d units deploy at battle start. Others arrive as reinforcements." % MAX_CORE_UNITS
	info_label.autowrap_mode = TextServer.AUTOWRAP_WORD
	info_label.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
	info_label.add_theme_font_size_override("font_size", 12)
	main_vbox.add_child(info_label)

	# Two-column layout
	var hbox := HBoxContainer.new()
	hbox.size_flags_vertical = Control.SIZE_EXPAND_FILL
	hbox.add_theme_constant_override("separation", 10)
	main_vbox.add_child(hbox)

	# Core units (left side)
	var core_panel := _create_list_panel("CORE DEPLOYMENT", CORE_COLOR, true)
	core_list = core_panel.get_node("VBox/List")
	hbox.add_child(core_panel)

	# Transfer buttons (center)
	var button_vbox := VBoxContainer.new()
	button_vbox.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	button_vbox.add_theme_constant_override("separation", 5)
	hbox.add_child(button_vbox)

	var to_reserve_btn := Button.new()
	to_reserve_btn.text = ">>"
	to_reserve_btn.pressed.connect(_on_move_to_reserve)
	_attach_tooltip(to_reserve_btn, "TO RESERVES", "Move the selected core unit into the reinforcement wave.")
	button_vbox.add_child(to_reserve_btn)

	var to_core_btn := Button.new()
	to_core_btn.text = "<<"
	to_core_btn.pressed.connect(_on_move_to_core)
	_attach_tooltip(to_core_btn, "TO CORE", "Move the selected reinforcement into the first-wave deployment (max %d)." % MAX_CORE_UNITS)
	button_vbox.add_child(to_core_btn)

	var up_btn := Button.new()
	up_btn.text = "Up"
	up_btn.pressed.connect(_on_move_up)
	_attach_tooltip(up_btn, "MOVE UP", "Move the selected unit earlier in its deployment order.")
	button_vbox.add_child(up_btn)

	var down_btn := Button.new()
	down_btn.text = "Down"
	down_btn.pressed.connect(_on_move_down)
	_attach_tooltip(down_btn, "MOVE DOWN", "Move the selected unit later in its deployment order.")
	button_vbox.add_child(down_btn)

	# Reserve units (right side)
	var reserve_panel := _create_list_panel("REINFORCEMENTS", RESERVE_COLOR, false)
	reserve_list = reserve_panel.get_node("VBox/List")
	hbox.add_child(reserve_panel)

	# Reinforcement info
	var reinforce_info := Label.new()
	reinforce_info.text = "Reinforcements arrive when:\n- 40% of core units are casualties\n- Every 90 seconds during battle\n- Player manually requests (costs morale)"
	reinforce_info.autowrap_mode = TextServer.AUTOWRAP_WORD
	reinforce_info.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
	reinforce_info.add_theme_font_size_override("font_size", 11)
	main_vbox.add_child(reinforce_info)


## Stock tooltip_text is a one-line hover with no room for the two-tier
## pattern's stat grid — these icon buttons only need a clear header + one
## sentence of flavor/explanation, so DSTooltip.build is called with an empty
## stat_rows array.
func _attach_tooltip(button: Button, header: String, flavor: String) -> void:
	# tooltip_text must stay non-empty — Godot only invokes _make_custom_tooltip
	# when the resolved tooltip string is non-empty, then discards that string
	# in favor of whatever Control _make_custom_tooltip returns.
	button.tooltip_text = flavor
	button.set_meta("_ds_tooltip_header", header)
	button.set_meta("_ds_tooltip_flavor", flavor)
	button.set_script(preload("res://campaign_system/ui/_tooltip_button.gd"))


func _create_list_panel(title: String, color: Color, is_core: bool) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", DarkShadowsTheme.make_content_panel())
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	var vbox := VBoxContainer.new()
	vbox.name = "VBox"
	vbox.add_theme_constant_override("separation", 4)
	panel.add_child(vbox)

	var header := Label.new()
	header.text = title
	header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	header.add_theme_font_override("font", DarkShadowsTheme.cinzel_regular())
	header.add_theme_color_override("font_color", color)
	vbox.add_child(header)

	var count_label := Label.new()
	count_label.name = "Count"
	count_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	count_label.add_theme_font_override("font", DarkShadowsTheme.spectral_regular())
	count_label.add_theme_font_size_override("font_size", 12)
	vbox.add_child(count_label)

	var list := ItemList.new()
	list.name = "List"
	list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	list.select_mode = ItemList.SELECT_SINGLE
	vbox.add_child(list)

	return panel


func update_reinforcements(batt: Resource) -> void:
	battalion = batt

	if not battalion:
		return

	# Split regiments into core and reserve based on current order
	core_units.clear()
	reserve_units.clear()

	for i in range(battalion.regiments.size()):
		if i < MAX_CORE_UNITS:
			core_units.append(battalion.regiments[i])
		else:
			reserve_units.append(battalion.regiments[i])

	_refresh_lists()


func _refresh_lists() -> void:
	core_list.clear()
	reserve_list.clear()

	for regiment in core_units:
		var name: String = regiment.regiment_name if regiment.get("regiment_name") else regiment.get_meta("regiment_name", "Unknown")
		var soldiers: int = regiment.current_soldiers if regiment.get("current_soldiers") else regiment.get_meta("current_soldiers", 60)
		core_list.add_item("%s (%d)" % [name, soldiers])

	for regiment in reserve_units:
		var name: String = regiment.regiment_name if regiment.get("regiment_name") else regiment.get_meta("regiment_name", "Unknown")
		var soldiers: int = regiment.current_soldiers if regiment.get("current_soldiers") else regiment.get_meta("current_soldiers", 60)
		reserve_list.add_item("%s (%d)" % [name, soldiers])

	# Update count labels
	var core_panel: Control = core_list.get_parent().get_parent()
	var core_count: Label = core_panel.get_node("VBox/Count")
	if core_count:
		core_count.text = "(%d / %d)" % [core_units.size(), MAX_CORE_UNITS]

	var reserve_panel: Control = reserve_list.get_parent().get_parent()
	var reserve_count: Label = reserve_panel.get_node("VBox/Count")
	if reserve_count:
		reserve_count.text = "(%d units)" % reserve_units.size()


func _on_move_to_reserve() -> void:
	var selected := core_list.get_selected_items()
	if selected.is_empty():
		return

	var idx: int = selected[0]
	if idx < 0 or idx >= core_units.size():
		return

	var regiment := core_units[idx]
	core_units.remove_at(idx)
	reserve_units.push_front(regiment)

	_refresh_lists()
	_emit_change()


func _on_move_to_core() -> void:
	if core_units.size() >= MAX_CORE_UNITS:
		return

	var selected := reserve_list.get_selected_items()
	if selected.is_empty():
		return

	var idx: int = selected[0]
	if idx < 0 or idx >= reserve_units.size():
		return

	var regiment := reserve_units[idx]
	reserve_units.remove_at(idx)
	core_units.append(regiment)

	_refresh_lists()
	_emit_change()


func _on_move_up() -> void:
	# Check which list has selection
	var core_selected := core_list.get_selected_items()
	var reserve_selected := reserve_list.get_selected_items()

	if not core_selected.is_empty():
		var idx: int = core_selected[0]
		if idx > 0:
			var temp := core_units[idx]
			core_units[idx] = core_units[idx - 1]
			core_units[idx - 1] = temp
			_refresh_lists()
			core_list.select(idx - 1)
			_emit_change()
	elif not reserve_selected.is_empty():
		var idx: int = reserve_selected[0]
		if idx > 0:
			var temp := reserve_units[idx]
			reserve_units[idx] = reserve_units[idx - 1]
			reserve_units[idx - 1] = temp
			_refresh_lists()
			reserve_list.select(idx - 1)
			_emit_change()


func _on_move_down() -> void:
	var core_selected := core_list.get_selected_items()
	var reserve_selected := reserve_list.get_selected_items()

	if not core_selected.is_empty():
		var idx: int = core_selected[0]
		if idx < core_units.size() - 1:
			var temp := core_units[idx]
			core_units[idx] = core_units[idx + 1]
			core_units[idx + 1] = temp
			_refresh_lists()
			core_list.select(idx + 1)
			_emit_change()
	elif not reserve_selected.is_empty():
		var idx: int = reserve_selected[0]
		if idx < reserve_units.size() - 1:
			var temp := reserve_units[idx]
			reserve_units[idx] = reserve_units[idx + 1]
			reserve_units[idx + 1] = temp
			_refresh_lists()
			reserve_list.select(idx + 1)
			_emit_change()


func _emit_change() -> void:
	deployment_order_changed.emit(core_units, reserve_units)


func get_deployment_order() -> Dictionary:
	return {
		"core": core_units.duplicate(),
		"reinforcements": reserve_units.duplicate()
	}


func get_core_strength() -> int:
	var total := 0
	for regiment in core_units:
		var soldiers: int = regiment.current_soldiers if regiment.get("current_soldiers") else regiment.get_meta("current_soldiers", 0)
		total += soldiers
	return total


func get_reserve_strength() -> int:
	var total := 0
	for regiment in reserve_units:
		var soldiers: int = regiment.current_soldiers if regiment.get("current_soldiers") else regiment.get_meta("current_soldiers", 0)
		total += soldiers
	return total
