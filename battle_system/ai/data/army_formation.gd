class_name ArmyFormation
extends Resource

## Army-level deployment layout, authored as data (§F4 of the adopted NTW
## follow-ups — production/war_room/analysis/ntw_mod_study.md §6/§9/APPLY#4).
## Mirrors FormationProfile (unit-level formations, battle_system/data/
## formation_profile.gd) one level up: where a regiment's own rank/file shape
## is a .tres, this is the WHOLE ARMY's deployment shape — which slot rows
## exist, what fills them, and which factions may use it. Authored .tres
## tables live in battle_system/ai/data/army_formations/. Consumed by
## ArmyFormationSolver (battle_system/ai/general/army_formation_solver.gd)
## and selected/applied in scenes/battle_scene.gd:_deploy_army_by_archetype.

@export var formation_name: String = ""

## Faction id strings ("human", "undead", "horde", "lizardman", "tegnar") —
## matches RegimentData.faction. Empty = usable by any faction.
@export var faction_whitelist: Array[String] = []

## Selection weight among formations eligible for a faction. Highest wins;
## ties broken by a deterministic seed in ArmyFormationSolver.select_formation.
@export var priority: float = 1.0

## Ordered rows, front-to-back. See ArmyFormationSlotRow.
@export var slot_rows: Array[ArmyFormationSlotRow] = []

@export_multiline var notes: String = ""
