class_name AbilityData
extends Resource

## Data resource for ONE active ability. Mirrors an old AbilityType.ABILITIES
## const-dict entry; authored as .tres files in battle_system/data/abilities/.
## New eras add abilities by authoring a .tres — no engine edit required.
## Registry/loader lives in AbilityType (battle_system/data/ability_type.gd).

## AbilityType.Type value this resource defines (registry key). Plain int to
## avoid a script cycle with the AbilityType shim.
@export var ability_type: int = 0

@export var ability_name: String = ""

@export_multiline var description: String = ""

## Cooldown in seconds (0.0 = no cooldown).
@export var cooldown: float = 0.0

## Active duration in seconds. 0.0 = toggle or instant ability.
@export var duration: float = 0.0

## AbilityType.TargetMode value.
@export var target_mode: int = 0

## Key scancode for the ability hotkey (0 = none).
@export var hotkey: int = 0

## UnitType.Type values that may use this ability.
@export var unit_types: Array[int] = []

@export var stamina_cost: float = 0.0

## Ammo consumed on use (0 = none).
@export var ammo_cost: int = 0

## Radius for area effects (0.0 = not an area ability).
@export var effect_radius: float = 0.0

## Icon path — lazy-loaded via get_icon() so .tres files stay light.
@export var icon_path: String = ""

var _icon: Texture2D = null


func get_icon() -> Texture2D:
	if _icon == null and icon_path != "" and ResourceLoader.exists(icon_path):
		_icon = load(icon_path) as Texture2D
	return _icon
