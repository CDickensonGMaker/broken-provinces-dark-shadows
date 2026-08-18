class_name CursorSetup
extends RefCounted

## Applies the game's custom cursor set (his atlas, sliced to
## assets/ui/cursors/) from hotspots.json — authored with
## tools/cursor_bench.tscn. Input cursors are global; call once at boot.
## Falls back to the old Catacombs sword pair if the json is absent.

const CURSOR_DIR := "res://assets/ui/cursors/"
const HOTSPOTS_PATH := CURSOR_DIR + "hotspots.json"

const SHAPE_IDS := {
	"arrow": Input.CURSOR_ARROW,
	"pointing_hand": Input.CURSOR_POINTING_HAND,
	"forbidden": Input.CURSOR_FORBIDDEN,
	"wait": Input.CURSOR_WAIT,
	"busy": Input.CURSOR_BUSY,
	"move": Input.CURSOR_MOVE,
	"cross": Input.CURSOR_CROSS,
	"can_drop": Input.CURSOR_CAN_DROP,
	"drag": Input.CURSOR_DRAG,
	"help": Input.CURSOR_HELP,
	"ibeam": Input.CURSOR_IBEAM,
	"vsize": Input.CURSOR_VSIZE,
	"hsize": Input.CURSOR_HSIZE,
}


static func apply() -> void:
	if not FileAccess.file_exists(HOTSPOTS_PATH):
		_apply_legacy_sword()
		return
	var text := FileAccess.get_file_as_string(HOTSPOTS_PATH)
	var data: Variant = JSON.parse_string(text)
	if not (data is Dictionary) or not data.has("shapes"):
		_apply_legacy_sword()
		return
	for shape_name in data["shapes"]:
		if not SHAPE_IDS.has(shape_name):
			continue
		var entry: Dictionary = data["shapes"][shape_name]
		var path: String = CURSOR_DIR + entry.get("file", "")
		if not ResourceLoader.exists(path):
			continue
		var tex: Texture2D = load(path)
		var hs: Array = entry.get("hotspot", [0, 0])
		Input.set_custom_mouse_cursor(tex, SHAPE_IDS[shape_name],
			Vector2(float(hs[0]), float(hs[1])))


static func _apply_legacy_sword() -> void:
	var sword_path := "res://assets/ui/custom_cursor.png"
	if ResourceLoader.exists(sword_path):
		Input.set_custom_mouse_cursor(load(sword_path), Input.CURSOR_ARROW, Vector2(4, 4))
	var hand_path := "res://assets/ui/menu_cursor.png"
	if ResourceLoader.exists(hand_path):
		Input.set_custom_mouse_cursor(load(hand_path), Input.CURSOR_POINTING_HAND, Vector2(4, 4))
