# CURSOR HOTSPOT BENCH — his tool for setting cursor click points (2026-08-18).
#
#   godot --path . tools/cursor_bench.tscn      (windowed)
#
# Left: every sliced cursor from assets/ui/cursors/. Middle: the selected
# cursor at 8x zoom — CLICK ON IT to set the hotspot (the click point),
# marked with a red crosshair. Right: which Godot cursor shape it maps to,
# APPLY LIVE (your actual mouse cursor changes so you can feel the click
# point immediately — click around this window to test), SAVE writes
# assets/ui/cursors/hotspots.json which the game loads at boot.
extends Control

const CURSOR_DIR := "res://assets/ui/cursors/"
const HOTSPOTS_PATH := CURSOR_DIR + "hotspots.json"
const ZOOM := 8

const SHAPE_NAMES: Array[String] = [
	"arrow", "pointing_hand", "forbidden", "wait", "busy", "move", "cross",
	"can_drop", "drag", "help", "ibeam", "vsize", "hsize",
]

var _files: Array[String] = []
var _hotspots: Dictionary = {}      # file -> Vector2i
var _shape_map: Dictionary = {}     # shape_name -> file
var _selected_file: String = ""

var _list: ItemList
var _zoom_rect: TextureRect
var _marker: Control
var _shape_option: OptionButton
var _status: Label
var _assign_label: Label


func _ready() -> void:
	get_window().title = "Cursor Hotspot Bench"
	get_window().size = Vector2i(1100, 700)
	_load_state()
	_build_ui()
	_refresh_list()


func _load_state() -> void:
	_files.clear()
	var dir := DirAccess.open(CURSOR_DIR)
	if dir:
		for f in dir.get_files():
			var name := f.trim_suffix(".remap").trim_suffix(".import")
			if name.begins_with("cursor_") and name.ends_with(".png") and not _files.has(name):
				_files.append(name)
	_files.sort()

	if FileAccess.file_exists(HOTSPOTS_PATH):
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(HOTSPOTS_PATH))
		if data is Dictionary and data.has("shapes"):
			for shape_name in data["shapes"]:
				var entry: Dictionary = data["shapes"][shape_name]
				var file: String = entry.get("file", "")
				var hs: Array = entry.get("hotspot", [0, 0])
				if file != "":
					_shape_map[shape_name] = file
					_hotspots[file] = Vector2i(int(hs[0]), int(hs[1]))


func _build_ui() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.09, 0.08, 0.07)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var root := HBoxContainer.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_theme_constant_override("separation", 12)
	add_child(root)

	_list = ItemList.new()
	_list.custom_minimum_size = Vector2(240, 0)
	_list.fixed_icon_size = Vector2i(40, 40)
	_list.item_selected.connect(_on_item_selected)
	root.add_child(_list)

	var mid := VBoxContainer.new()
	mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	root.add_child(mid)

	var hint := Label.new()
	hint.text = "Click ON the cursor to set its click point (red cross)."
	mid.add_child(hint)

	var zoom_holder := Control.new()
	zoom_holder.custom_minimum_size = Vector2(64 * ZOOM, 64 * ZOOM)
	mid.add_child(zoom_holder)

	_zoom_rect = TextureRect.new()
	_zoom_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_zoom_rect.stretch_mode = TextureRect.STRETCH_SCALE
	_zoom_rect.custom_minimum_size = Vector2(64 * ZOOM, 64 * ZOOM)
	_zoom_rect.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	_zoom_rect.size = Vector2(64 * ZOOM, 64 * ZOOM)
	_zoom_rect.gui_input.connect(_on_zoom_input)
	zoom_holder.add_child(_zoom_rect)

	_marker = Control.new()
	_marker.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_marker.draw.connect(_draw_marker)
	_zoom_rect.add_child(_marker)

	var side := VBoxContainer.new()
	side.custom_minimum_size = Vector2(260, 0)
	side.add_theme_constant_override("separation", 10)
	root.add_child(side)

	side.add_child(_label("Assign to cursor shape:"))
	_shape_option = OptionButton.new()
	for s in SHAPE_NAMES:
		_shape_option.add_item(s)
	side.add_child(_shape_option)

	var assign := Button.new()
	assign.text = "Assign selected cursor to shape"
	assign.pressed.connect(_on_assign)
	side.add_child(assign)

	_assign_label = Label.new()
	_assign_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	side.add_child(_assign_label)

	var apply := Button.new()
	apply.text = "APPLY LIVE (feel it now)"
	apply.pressed.connect(_on_apply_live)
	side.add_child(apply)

	var save := Button.new()
	save.text = "SAVE hotspots.json"
	save.pressed.connect(_on_save)
	side.add_child(save)

	_status = Label.new()
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	side.add_child(_status)
	_refresh_assign_label()


func _label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	return l


func _refresh_list() -> void:
	_list.clear()
	for f in _files:
		var tex: Texture2D = load(CURSOR_DIR + f)
		_list.add_item(f, tex)
	if _files.size() > 0:
		_list.select(0)
		_on_item_selected(0)


func _on_item_selected(idx: int) -> void:
	_selected_file = _files[idx]
	_zoom_rect.texture = load(CURSOR_DIR + _selected_file)
	_marker.queue_redraw()
	_refresh_assign_label()


func _on_zoom_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT and _selected_file != "":
		var px := Vector2i((event.position / float(ZOOM)).floor())
		px = px.clamp(Vector2i.ZERO, Vector2i(63, 63))
		_hotspots[_selected_file] = px
		_marker.queue_redraw()
		_status.text = "%s hotspot = %s (unsaved)" % [_selected_file, px]


func _draw_marker() -> void:
	if not _hotspots.has(_selected_file):
		return
	var hs: Vector2i = _hotspots[_selected_file]
	var c := (Vector2(hs) + Vector2(0.5, 0.5)) * float(ZOOM)
	_marker.draw_line(c - Vector2(16, 0), c + Vector2(16, 0), Color.RED, 2.0)
	_marker.draw_line(c - Vector2(0, 16), c + Vector2(0, 16), Color.RED, 2.0)
	_marker.draw_circle(c, 3.0, Color.RED)


func _refresh_assign_label() -> void:
	var lines: Array[String] = []
	for shape_name in _shape_map:
		var mark: String = "  <-- selected" if _shape_map[shape_name] == _selected_file else ""
		lines.append("%s = %s%s" % [shape_name, _shape_map[shape_name], mark])
	lines.sort()
	_assign_label.text = "\n".join(lines) if lines.size() > 0 else "(nothing assigned yet)"


func _on_assign() -> void:
	if _selected_file == "":
		return
	var shape_name: String = SHAPE_NAMES[_shape_option.selected]
	_shape_map[shape_name] = _selected_file
	if not _hotspots.has(_selected_file):
		_hotspots[_selected_file] = Vector2i(0, 0)
	_refresh_assign_label()
	_status.text = "%s -> %s (unsaved)" % [shape_name, _selected_file]


func _on_apply_live() -> void:
	if _selected_file == "" or not _hotspots.has(_selected_file):
		_status.text = "Set a hotspot first (click the zoomed cursor)."
		return
	var shape_name: String = SHAPE_NAMES[_shape_option.selected]
	var shape: int = CursorSetup.SHAPE_IDS.get(shape_name, Input.CURSOR_ARROW)
	Input.set_custom_mouse_cursor(load(CURSOR_DIR + _selected_file), shape,
		Vector2(_hotspots[_selected_file]))
	_status.text = "Applied %s as %s — move the mouse, click things, feel the point." % [
		_selected_file, shape_name]


func _on_save() -> void:
	var shapes := {}
	for shape_name in _shape_map:
		var file: String = _shape_map[shape_name]
		var hs: Vector2i = _hotspots.get(file, Vector2i.ZERO)
		shapes[shape_name] = {"file": file, "hotspot": [hs.x, hs.y]}
	var data := {
		"comment": "Authored with tools/cursor_bench.tscn. The game applies this at boot (ui/cursor_setup.gd).",
		"shapes": shapes,
	}
	var f := FileAccess.open(HOTSPOTS_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(data, " "))
		f.close()
		CursorSetup.apply()
		_status.text = "SAVED %d shapes + applied to this session." % shapes.size()
	else:
		_status.text = "Could not write " + HOTSPOTS_PATH
