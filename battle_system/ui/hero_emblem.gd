class_name HeroEmblem
extends Sprite3D

## Floating emblem displayed above hero units for battlefield identification.
## Billboards toward camera and pulses subtly to draw attention.

# Emblem textures by faction/type come from ThemePack.hero_emblem_paths
# (faction string -> texture path, "default" is the fallback key)

# Visual settings
@export var float_height: float = 6.0  # Height above regiment center (lower for smaller heroes)
@export var emblem_size: float = 2.0   # World-space size (smaller to match hero size)
@export var pulse_speed: float = 2.0   # Pulse animation speed
@export var pulse_amount: float = 0.15 # Scale pulse intensity (±15%)
@export var bob_speed: float = 1.5     # Vertical bob speed
@export var bob_amount: float = 0.3    # Vertical bob distance

var _base_scale: Vector3
var _time: float = 0.0
var _target_regiment: Node = null


func _ready() -> void:
	# Billboard toward camera
	billboard = BaseMaterial3D.BILLBOARD_ENABLED

	# Set up rendering
	shaded = false
	transparent = true
	no_depth_test = false  # Render behind terrain/units when occluded

	# Base scale from emblem_size
	_base_scale = Vector3(emblem_size, emblem_size, emblem_size)
	scale = _base_scale

	# Position above parent
	position.y = float_height


func _process(delta: float) -> void:
	_time += delta

	# Subtle pulse effect
	var pulse: float = 1.0 + sin(_time * pulse_speed) * pulse_amount
	scale = _base_scale * pulse

	# Gentle vertical bob
	var bob: float = sin(_time * bob_speed) * bob_amount
	position.y = float_height + bob


func set_emblem_texture(faction: String) -> void:
	"""Set emblem texture based on faction name."""
	var emblem_paths: Dictionary = ThemePack.get_active().hero_emblem_paths
	var default_path: String = emblem_paths.get("default", "")
	var path: String = emblem_paths.get(faction.to_lower(), default_path)

	if ResourceLoader.exists(path):
		texture = load(path)
	else:
		# Fallback - try default
		if ResourceLoader.exists(default_path):
			texture = load(default_path)
		else:
			push_warning("HeroEmblem: No emblem texture found for faction '%s'" % faction)


func set_custom_texture(tex: Texture2D) -> void:
	"""Set a custom emblem texture directly."""
	texture = tex


static func create_for_regiment(regiment: Node) -> Sprite3D:
	"""Factory method to create and attach emblem to a regiment."""
	# Must load script explicitly in static functions (can't use class name directly)
	var script: GDScript = load("res://battle_system/ui/hero_emblem.gd")
	var emblem: Sprite3D = script.new()
	emblem.name = "HeroEmblem"
	emblem._target_regiment = regiment

	# Determine faction from regiment data
	var faction_str: String = "default"
	if regiment.data and regiment.data.faction:
		faction_str = regiment.data.faction

	regiment.add_child(emblem)
	emblem.set_emblem_texture(faction_str)

	return emblem
