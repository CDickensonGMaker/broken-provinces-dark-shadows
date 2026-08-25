class_name DSTooltip
extends RefCounted

## Two-tier tooltip per the UI design language
## (production/war_room/ui_polish_2026-08-25/research_tw_controls_and_design_language.md
## §Tooltip content pattern): Cinzel small-caps header, a stat grid in tabular
## numerals, a hairline rule, then one italic flavour line.
##
## Callers hand the result back from `_make_custom_tooltip(for_text)`.
## `stat_rows` entries are either a String (spans both columns) or a two-element
## Array [label, value]; a value tinted BLOOD_EMBER reads as a penalty, so pass a
## third element `true` to mark a row negative.

const Theme_ := preload("res://ui/themes/dark_shadows_theme.gd")

const MIN_WIDTH := 220.0
const MAX_WIDTH := 380.0


static func build(header: String, stat_rows: Array, flavor: String = "", subtitle: String = "") -> Control:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Theme_.make_tooltip_panel())
	panel.custom_minimum_size.x = MIN_WIDTH

	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 4)
	panel.add_child(col)

	col.add_child(_header_label(header))
	if subtitle != "":
		col.add_child(_subtitle_label(subtitle))

	if not stat_rows.is_empty():
		col.add_child(_rule())
		col.add_child(_stat_grid(stat_rows))

	if flavor != "":
		col.add_child(_rule())
		col.add_child(_flavor_label(flavor))

	return panel


static func _header_label(text: String) -> Label:
	var l := Label.new()
	l.text = text.to_upper()
	l.add_theme_font_override("font", Theme_.cinzel_bold())
	l.add_theme_font_size_override("font_size", Theme_.FONT_SIZE_HEADER)
	l.add_theme_color_override("font_color", Theme_.BRIGHT_BRASS)
	return l


static func _subtitle_label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", Theme_.eb_garamond_regular())
	l.add_theme_font_size_override("font_size", Theme_.FONT_SIZE_SMALL)
	l.add_theme_color_override("font_color", Theme_.OILED_STEEL)
	return l


static func _flavor_label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = MIN_WIDTH
	l.add_theme_font_override("font", Theme_.eb_garamond_italic())
	l.add_theme_font_size_override("font_size", Theme_.FONT_SIZE_SMALL)
	l.add_theme_color_override("font_color", Color(Theme_.BONE_PARCHMENT, 0.72))
	return l


## 1px brass hairline. A ColorRect keeps it exact at any DPI; a stylebox border
## would round with the panel's corner radius.
static func _rule() -> Control:
	var line := ColorRect.new()
	line.color = Color(Theme_.AGED_BRASS, 0.55)
	line.custom_minimum_size.y = 1
	line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return line


static func _stat_grid(rows: Array) -> Control:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 2)

	for row: Variant in rows:
		if row is String:
			var span := _stat_label(String(row), Theme_.BONE_PARCHMENT)
			span.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			grid.add_child(span)
			grid.add_child(Control.new())
			continue
		if not (row is Array) or (row as Array).size() < 2:
			continue
		var pair: Array = row
		grid.add_child(_stat_label(String(pair[0]), Theme_.OILED_STEEL))
		var negative: bool = pair.size() > 2 and bool(pair[2])
		var value := _stat_label(String(pair[1]), Theme_.BLOOD_EMBER if negative else Theme_.BONE_PARCHMENT)
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		value.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(value)

	return grid


static func _stat_label(text: String, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", Theme_.spectral_regular())
	l.add_theme_font_size_override("font_size", Theme_.FONT_SIZE_STAT)
	l.add_theme_color_override("font_color", color)
	return l
