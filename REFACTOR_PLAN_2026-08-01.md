# Refactor Day Plan — 2026-08-01 (BP_RTS track)
*Companion plan lives at `CatacombsOfGore\docs\audits\REFACTOR_PLAN_2026-08-01.md`. Shared Phase 0 (safety commits both repos + moving the misfiled RECON playtest notes) runs first.*

Source: `AUDIT_2026-08-01_full.md`.

## OPEN DECISION THAT SHAPES THIS TRACK

BP is a Warhammer fan remake (ripped SotHR sprites, Dark Omen roster) — commercially unshippable as-is. Depth of refactor depends on its fate:
- **Path R (revive/re-skin):** full refactor below (~3–4 h).
- **Path A (archive as pattern quarry):** Phases 0–1 + an `ARCHIVED.md` index of what to mine (~1.5 h), skip Phase 2–3.

## PHASE 0 — SAFETY ~25 min

1. Commit the 98 dirty files (the entire uncommitted artillery/war-wagon + spells wave: `artillery_targeting.gd`, `ammo_selector.gd`, `mana_system.gd`, `flocking_behavior.gd`, 5 spells, test ranges). Push.
2. Move `First Playtest since our new update.txt` → `RECONgame\production\playtests\` (it's RECONgame playtest notes, misfiled).

## PHASE 1 — REPO HYGIENE ~30 min

1. Delete `battle_system.zip` (stale snapshot).
2. Move `sothr_sprites_labeled\` (28 MB, ripped-IP reference) and `coc_chars\` (CatacombsOfGore characters) out of the repo tree.
3. `.gitignore` audit: ensure `.godot/` (319 MB cache) is ignored.
4. **No history rewrite** of the 424 MB `.git` today — only worth it if the repo is ever published; note it and move on.

## PHASE 2 — CODE REFACTOR (Path R only) ~3 h

Priority order:
1. **Kill the duplicate soldier-visual system.** `sprite_formation.gd` (1,546, MultiMesh sprites) is the live direction; `soldier_formation.gd` (684, 3D blocks) is the abandoned transition. Remove references from `regiment.gd`, move the file to an `archive/` folder (per CoG's archive discipline — don't leave it wired). Boot a quick battle after: soldiers render, move, die.
2. **Split `regiment.gd` (2,536).** Extract: (a) the state machine → `regiment_state.gd`; (b) the string-based scene lookup (`find_child("PlayerDeployment", ...)` at :2205) → replace with a group or exported NodePath, honoring the project's own no-direct-references law. Movement/combat glue stays until a second pass.
3. **Gate autoload ticking.** 45 `_process/_physics_process` impls, many autoloads ticking with no battle active — add a `battle_active` check (BattleSignals already exists to drive it) with `set_process(false)` when idle.
4. **Consolidate the 5 stress harnesses** into one entry-point script with modes (duel / regiment / siege), archive the rest. Keep `tools\stress_test_results.txt` generation working — the round-robin balance matrix is one of this repo's crown jewels.
5. **Strip hot-path debug prints** (`[MELEE STATUS]` every 120 frames in `combat_manager.gd`), keep the `[PERF_WARN]` self-instrumentation.

## PHASE 2-ALT — ARCHIVE (Path A only) ~45 min

Write `ARCHIVED.md` at root: status, why (IP ceiling), and a mining index with file paths —
bible format (`WIP\dark_shadows_bible.md`), `WIP\implementation_status.md` tracker pattern, `battle_system\ai\spatial_hash.gd`, bucketed combat in `combat_manager.gd:_process`, two-tier movement (`regiment_leader.gd` + formation solvers), balance round-robin (`tools\`), `battle_constants.gd`, world-compass convention (CLAUDE.md). Final commit, push, done — repo becomes read-only reference.

## VERIFICATION RULES

- BP is **Godot 4.6** — confirm binary version before opening; never let a different editor touch `project.godot`.
- Real `--headless --quit` boot after each phase (not `--check-only`), commit per phase.
- Path R final gate is Caleb's: quick battle from the menu, deploy, fight, rout — by eyes.

## OUT OF SCOPE TODAY

Re-skin/original-IP asset work, typed-return backfill on old files, campaign-loop completion (M5/M6), git history rewrite.
