# HANDOFF — EA push, session of 2026-08-19/20

Paused at Caleb's request to preserve tokens. **No half-applied source edits.** The tree is
clean apart from one new file (`export_presets.cfg`) and build output (gitignored).

Approved plan: `C:\Users\caleb\.claude\plans\make-a-plan-to-melodic-diffie.md`
Audit behind it: `production/EA_SCOPE_AUDIT_2026-08-19.md`

## HIS RULINGS THIS SESSION (binding)
1. **Renderer NOT decided** — *"i want to see how the 3d models look themsleves and than ill
   decide."* Phase 0 exists to give him that look. Do not re-litigate 2D vs 3D; build the bench.
2. **All four races ship.** (Overruled the audit's Human+Undead cut.)
3. **The equipment tier ladder ships in full.** (Overruled the audit's cut.)
4. **~12 verified maps**; siege + stress/demo maps cut.
5. **Sound design is in scope** — trumpets, more battle noises.

## DONE THIS SESSION

**Phase 1.1 — the project has been exported for the first time. It works.**
* `export_presets.cfg` written (Windows Desktop, x86_64, 4.7 templates confirmed installed).
* Build: `build/windows/BPRTSDarkShadows.exe` + `.pck` — **310 MB from a 1.9 GB tree**; the
  exclude filter (TomMusic pack, tools/, archive/, production/, WIP/, test scenes, *.blend)
  works.
* Boots headless clean: `BPRTSDarkShadows.exe --headless --quit-after 600`.

**Phase 1.3 — rip-art inventory measured.** 39 atlases referenced by live regiments, 65 `.tres`
on disk, **26 orphaned**. Per-atlas usage table was printed to the session; regenerate with the
one-liner in the audit if needed. Worth knowing: `mercxbow_atlas` serves **10** human regiments,
and the lizardmen borrow `ntgoblin` / `nlnhlb` / `troll` / `ironbrks` — they render as **night
goblins and trolls**, not merely "orcs" as the audit first said.

## THE BIG FIND — AND IT IS NOT FIXED YET

**The exported build's campaign is broken, and it took four minutes of exporting to find it.**
First headless boot printed:

```
[TraitManager]    Loaded 0 traits total          (108 in the editor)
[ContractManager] Loaded 0 contract templates    (campaign cannot start)
```

**Mechanism, confirmed:** these loaders do `DirAccess.open("res://…")` +
`if file_name.ends_with(".tres")`. In an exported build every resource is stored as
`foo.tres.remap` (visible in the export log), so the filter matches **nothing** and the loop
loads zero. Editor: fine. Export: empty.

**The fix already exists in this repo and was never propagated.** `battle_system/data/unit_catalog.gd:78`
carries the comment *"Exported builds surface .tres as .tres.remap in some configs"* and does
`var base := file_name.trim_suffix(".remap")`. The battle side is hardened
(`unit_catalog.gd`, `ability_type.gd`, `formation_type.gd` all correct). **The campaign side
never was.**

### STILL BROKEN — apply the `trim_suffix(".remap")` idiom to each (load via `base`, not `file_name`)

| file | line | what dies in the export |
|---|---|---|
| `campaign_system/systems/contract_manager.gd` | ~57 | **all contracts — campaign cannot start. CRITICAL** |
| `campaign_system/map/campaign_map.gd` | ~138 | **all regions — the live 2D campaign map is empty. CRITICAL** |
| `campaign_system/systems/trait_manager.gd` | ~42 | 108 general traits → 0 |
| `campaign_system/systems/building_manager.gd` | ~227 | building definitions |
| `campaign_system/map/settlement_renderer.gd` | ~46 | settlements |
| `campaign_system/terrain/campaign_terrain_3d.gd` | ~418 | settlements (3D map — orphaned, fix anyway, one line) |
| `campaign_system/map/campaign_map_3d.gd` | ~371 | settlement pick (orphaned, same) |

**Verification after fixing:** re-export, then
`build/windows/BPRTSDarkShadows.exe --headless --quit-after 600` and confirm the trait and
contract counts are non-zero. That command is the regression test for this whole bug class —
it is cheap and it should be run after every export.

**Worth doing while in there:** add an export-mode assertion to `tools/wiring_check.gd` so a
loader that returns zero in a PCK fails loudly. This is the same "wired but starving" class the
gate was built for.

## IN FLIGHT — STOPPED MID-RUN, DO NOT TRUST ITS OUTPUT

A `blender-modeler` agent was exporting units to GLB (Phase 0.1) and **was killed mid-run**, so
its work is UNVERIFIED and INCOMPLETE.

* It wrote `tools/blender/units/export_units_glb.py` (16.7 KB) — **unreviewed.**
* It produced **6 GLBs** before it stopped, of ~19 expected:
  `human_spearman`, `human_musketeer`, `orc_bruiser`, `goblin_spearman`,
  `lizardman_spearman`, `undead_skeleton`.
* **Only 2 of 15 human units exported.** It was about to start the non-human batch when stopped.
* **RED FLAG:** the two human GLBs are **2.2 MB each** against 143–433 KB for the others. That
  smells like the embedded-texture budget (1 MB law) being breached, or the whole human sheet
  being embedded per unit. **Measure before trusting.**
* Its reimport/clip-list verification never ran. The action-leakage trap (`use_selection` limits
  objects, NOT actions — shared bone names) is therefore **unchecked**: any of these may carry
  another unit's clips.

**On resume:** re-read the script, re-run the full export, and run its verification gates before
believing any number. Blender work goes through the Blender agents (his standing law); his live
Blender window was open (PID 14076) and was never touched — all work was headless.

## NEXT THREE THINGS
1. **Fix the 7 campaign `.remap` loaders, re-export, confirm non-zero counts.** Highest value on
   the board: it is a confirmed progression blocker in the shipping artifact, and it is a
   one-line change per file with a proven in-repo pattern.
2. **Finish Phase 0.1** (the GLB export, verified) and build the Phase 0.3 look bench so he can
   make the renderer ruling that gates everything else.
3. **Phase 1.2 provenance sweep → `LICENSES.md`.** Note already found: the TomMusic pack's
   `ReadMe.txt` contains **no licence terms at all**, only a thank-you note — terms must be
   retrieved from its itch.io / gamedevmarket page before any of it ships.

## NOT STARTED
Phases 2 (art bridge / turntable), 3 (four-race rosters), 4 (tier ladder), 5 (engine+campaign
blockers beyond the find above), 5b (sound design), 6 (ship).
