# Archive

Code kept for reference only. This folder carries a `.gdignore`, so Godot does
not import or parse anything here.

## units/

The 3D-block soldier visual system (`SoldierFormation` + `Soldier` +
`SoldierBlock`). Superseded by `battle_system/units/sprite_formation.gd`, the
MultiMesh billboard system that every live scene uses.

## testing/

Superseded combat harnesses. The surviving pair is
`tools/combat_stress_test.gd` (round-robin balance matrix) and
`battle_system/testing/stress_test_runner.gd` (real-system battles), both
reached through `tools/run_stress_test.gd`, alongside
`battle_system/testing/melee_duel_runner.gd`, which the Unit Zoo also drives
directly.

- `battle_simulator.gd` — 5,000 dictionary-unit battles, never referenced.
- `combat_simulator.gd` — earlier 1v1 matchup script, superseded by
  `combat_stress_test.gd`.
- `combat_stress_test_runner.gd` + `combat_stress_test.tscn` — editor-inspector
  copy of the round-robin.
- `run_stress_test.gd` + `stress_test_scene.tscn` — old scene entry point.
