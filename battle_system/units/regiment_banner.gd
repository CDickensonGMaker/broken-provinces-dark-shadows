# Floating war banner displayed above a regiment.
# Shows unit type for player (sword, archer, spear, cavalry)
# Shows faction for enemies (orc, undead, dwarf, empire)
class_name RegimentBanner
extends Node3D


# Banner height above the regiment
@export var banner_height: float = 8.0

# Banner scale (world units)
@export var banner_scale: float = 0.025

# Subtle bob animation
@export var bob_enabled: bool = true
@export var bob_amount: float = 0.3
@export var bob_speed: float = 1.5

# Banner texture paths come from ThemePack (unit_type_banner_paths,
# faction_banner_paths, special_unit_banner_paths)

var banner_sprite: Sprite3D
var regiment: Node = null  # Parent Regiment
var base_y: float = 0.0

# In-world state encoding (research_tw_controls_and_design_language.md Part 1
# item 10). All driven from signals that already fire elsewhere — never
# per-frame polling. Rout takes priority over selection over strength tier;
# the three never need to display at once.
var _is_selected: bool = false
var _is_routing: bool = false
var _strength_tier: int = 0  # 0=healthy .. 3=critical; index into STRENGTH_TIER_TINTS
const SELECTION_LIFT: float = 1.4
const SELECTED_TINT := Color(1.25, 1.15, 0.75, 1.0)  # warm brighten, Bright-Brass-ish lift
const ROUT_TINT := Color(0.45, 0.45, 0.45, 0.8)       # desaturated + faded
const STRENGTH_TIER_TINTS: Array[Color] = [
	Color(1.0, 1.0, 1.0, 1.0),   # >75% — healthy
	Color(1.0, 0.9, 0.7, 1.0),   # 40-75% — depleted
	Color(1.0, 0.72, 0.5, 1.0),  # 15-40% — heavy losses
	Color(0.86, 0.32, 0.28, 1.0), # <=15% — critical (Blood Ember family, lightened for legibility at banner scale)
]


func _ready() -> void:
	_create_banner_sprite()
	if BattleSignals:
		BattleSignals.regiment_selected.connect(_on_regiment_selected)
		BattleSignals.regiment_deselected.connect(_on_regiment_deselected)
		BattleSignals.regiment_routing.connect(_on_regiment_routing)
		BattleSignals.regiment_rallied.connect(_on_regiment_rallied)
		BattleSignals.casualty_tracked.connect(_on_casualty_tracked)


func _create_banner_sprite() -> void:
	banner_sprite = Sprite3D.new()
	banner_sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	banner_sprite.transparent = true
	banner_sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_OPAQUE_PREPASS
	banner_sprite.no_depth_test = false
	banner_sprite.render_priority = 10  # Render above soldiers
	banner_sprite.pixel_size = banner_scale
	banner_sprite.position.y = banner_height
	base_y = banner_height
	add_child(banner_sprite)


# Selection lift offset, cached by _update_visual_state() from signal
# handlers below — _process only applies the already-known value each frame
# alongside the existing bob, it does not re-derive selection state itself.
var _lift_offset: float = 0.0


func _process(delta: float) -> void:
	if bob_enabled and banner_sprite:
		var bob_offset: float = sin(Time.get_ticks_msec() * 0.001 * bob_speed) * bob_amount
		banner_sprite.position.y = base_y + bob_offset + _lift_offset


func setup_for_regiment(reg: Node) -> void:
	## Setup banner based on regiment data
	regiment = reg

	if not regiment or not "data" in regiment or not regiment.data:
		return

	var texture_path: String = ""

	# Determine which banner to use
	if regiment.is_player_controlled:
		# Player unit: use unit type banner
		texture_path = _get_player_unit_banner(regiment)
	else:
		# Enemy unit: use faction banner
		texture_path = _get_enemy_faction_banner(regiment)

	# Load and apply texture
	if texture_path != "" and ResourceLoader.exists(texture_path):
		var tex: Texture2D = load(texture_path)
		if tex and banner_sprite:
			banner_sprite.texture = tex
	else:
		# Fallback: try loading from absolute path
		var abs_path := ProjectSettings.globalize_path(texture_path)
		if FileAccess.file_exists(abs_path):
			var image := Image.new()
			var err := image.load(abs_path)
			if err == OK and banner_sprite:
				banner_sprite.texture = ImageTexture.create_from_image(image)

	# Initial strength read — subsequent updates arrive via casualty_tracked.
	_update_strength_tier()


# === IN-WORLD STATE ENCODING ===
# Selection, rough strength and rout, each driven by a signal that already
# fires elsewhere (see _ready()) rather than by polling this node.

func _on_regiment_selected(reg: Node) -> void:
	if reg == regiment:
		_is_selected = true
		_update_visual_state()


func _on_regiment_deselected(reg: Node) -> void:
	if reg == regiment:
		_is_selected = false
		_update_visual_state()


func _on_regiment_routing(reg: Node) -> void:
	if reg == regiment:
		_is_routing = true
		_update_visual_state()


func _on_regiment_rallied(reg: Node) -> void:
	if reg == regiment:
		_is_routing = false
		_update_visual_state()


## casualty_tracked is a global broadcast (is_player_kill, count — no
## regiment reference), so every banner re-checks its OWN regiment's current
## strength on each event rather than being told directly. Still
## event-driven, not per-frame: this only runs once per casualty tick
## anywhere in the battle, not once per frame.
func _on_casualty_tracked(_is_player_kill: bool, _count: int) -> void:
	_update_strength_tier()


func _update_strength_tier() -> void:
	if not regiment or not is_instance_valid(regiment) or not ("data" in regiment) or not regiment.data:
		return
	var max_soldiers: int = regiment.data.max_soldiers
	if max_soldiers <= 0:
		return
	var ratio: float = float(regiment.current_soldiers) / float(max_soldiers)
	var tier: int
	if ratio > 0.75:
		tier = 0
	elif ratio > 0.4:
		tier = 1
	elif ratio > 0.15:
		tier = 2
	else:
		tier = 3
	if tier != _strength_tier:
		_strength_tier = tier
		_update_visual_state()


## Rout beats selection beats strength tier — the three states never need to
## show at once, so this just picks the highest-priority tint/lift.
func _update_visual_state() -> void:
	if not banner_sprite:
		return
	if _is_routing:
		banner_sprite.modulate = ROUT_TINT
		_lift_offset = 0.0
	elif _is_selected:
		banner_sprite.modulate = SELECTED_TINT
		_lift_offset = SELECTION_LIFT
	else:
		banner_sprite.modulate = STRENGTH_TIER_TINTS[_strength_tier]
		_lift_offset = 0.0


func _get_player_unit_banner(reg: Node) -> String:
	var data = reg.data
	var theme_pack: ThemePack = ThemePack.get_active()

	# Check for special unit name overrides first
	var unit_name: String = data.unit_name.to_lower() if "unit_name" in data else ""
	for keyword in theme_pack.special_unit_banner_paths.keys():
		if keyword in unit_name:
			return theme_pack.special_unit_banner_paths[keyword]

	# Fall back to unit type
	var unit_type: int = data.unit_type if "unit_type" in data else UnitType.Type.INFANTRY
	return theme_pack.unit_type_banner_paths.get(
		unit_type, theme_pack.unit_type_banner_paths.get(UnitType.Type.INFANTRY, ""))


func _get_enemy_faction_banner(reg: Node) -> String:
	var data = reg.data
	var faction_banners: Dictionary = ThemePack.get_active().faction_banner_paths

	# Try to get faction from regiment data
	var faction_name: String = ""

	if "faction_name" in data:
		faction_name = data.faction_name.to_lower()
	elif "faction_id" in data:
		faction_name = str(data.faction_id).to_lower()
	elif "unit_name" in data:
		# Try to infer faction from unit name
		var unit_name: String = data.unit_name.to_lower()
		for faction in faction_banners.keys():
			if faction in unit_name:
				faction_name = faction
				break

	# Look up faction banner
	if faction_name in faction_banners:
		return faction_banners[faction_name]

	# Fallback: empire banner for generic enemies
	return faction_banners.get("empire", "")


func set_banner_visible(visible: bool) -> void:
	if banner_sprite:
		banner_sprite.visible = visible


func set_banner_height(height: float) -> void:
	banner_height = height
	base_y = height
	if banner_sprite:
		banner_sprite.position.y = height


func set_banner_scale(scale: float) -> void:
	banner_scale = scale
	if banner_sprite:
		banner_sprite.pixel_size = scale


# Static factory method
static func attach_to_regiment(reg: Node) -> RegimentBanner:
	## Create and attach a banner to a regiment
	var banner := RegimentBanner.new()
	reg.add_child(banner)
	banner.setup_for_regiment(reg)
	return banner
