class_name ArmyFormationSlotRow
extends Resource

## One row of an ArmyFormation (see army_formation.gd). A row is a band of
## deployment slots filled front-to-back by ArmyFormationSolver, in
## fill_categories order, until max_units is reached or the category runs out.

## Perpendicular-to-facing offset band, meters, in the "canonical" 1200m-map
## scale the existing hardcoded layout uses (scenes/battle_scene.gd's
## front_x/col_spacing/row_spacing) — the integration point multiplies by the
## same spawn_scale so authored numbers stay comparable to that code's own.
@export var lateral_offset_band: Vector2 = Vector2(-40.0, 40.0)

## Depth offset band behind the deployment line (0 = frontmost), same scale.
## A row deeper than min_units*MIN_SPACING wide gets extra sub-lines stacked
## between depth_offset_band.x and .y (see ArmyFormationSolver._slot_position).
@export var depth_offset_band: Vector2 = Vector2(0.0, 0.0)

## Fill order for this row: ArmyFormationSolver category ids ("front", "mid",
## "rear", "flank", "general" — see ArmyFormationSolver.classify_regiment).
@export var fill_categories: Array[String] = []

## Advisory only — the solver has a fixed army to place and cannot invent
## units to satisfy a minimum; kept for authoring/QA reference.
@export var min_units: int = 0
@export var max_units: int = 999
