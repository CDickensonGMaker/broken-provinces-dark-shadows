class_name FormationProfile
extends Resource

## Data resource for ONE formation's full profile. Mirrors the old parallel
## const-dict farms in FormationType (speed/attack/defense/anti-cavalry/charge/
## ranged modifiers, allowed units, ranks, transition time). Authored as .tres
## files in battle_system/data/formations/. New eras add formations by
## authoring a .tres — no engine edit required.
## Registry/loader lives in FormationType (battle_system/data/formation_type.gd).

## FormationType.Type value this resource defines (registry key). Plain int to
## avoid a script cycle with the FormationType shim.
@export var formation_id: int = 0

@export var formation_name: String = ""

## Key scancode for the formation hotkey (0 = none).
@export var hotkey: int = 0

## Movement speed multiplier.
@export var speed_modifier: float = 1.0

## Attack multiplier.
@export var attack_modifier: float = 1.0

## Defense multiplier.
@export var defense_modifier: float = 1.0

## Multiplier vs cavalry charge.
@export var anti_cavalry: float = 1.0

## Multiplier to charge bonus.
@export var charge_modifier: float = 1.0

## Ranged accuracy/damage multiplier.
@export var ranged_modifier: float = 1.0

## UnitType.Type values that may adopt this formation.
@export var allowed_units: Array[int] = []

## Ranks deep. 0 = special shape (wedge/square/schiltron) — consumers compute
## ranks dynamically from soldier count.
@export var ranks: int = 3

## Seconds to transition TO this formation (infantry baseline).
@export var transition_time: float = 2.0
