# DEVIL'S ADVOCATE — "reusable engine from a triple-A company"

Everything below was verified against the repo on 2026-08-18. Counts are mine,
not quoted from other docs.

---

## 0. The one number that frames this whole council

- 230 GDScript files, **84,082 lines**, 536 `.tres`, 33 battle maps, 6 editor
  addons, 31 autoloads.
- First commit **2026-05-02**. 56 commits. **Nothing has shipped.**
- Repo on disk: **2.7 GB**, of which `.git` is **840 MB**, and 817 of the 2,619
  tracked files are the *Free Fantasy SFX Pack* (451 MB) — a repo that by pillar
  5 can never be pushed anyway.

Three and a half months, 84k lines, no build in anyone's hands. The query asks
how to make this *more* like an engine. The honest first question is whether the
engine framing is what produced the 84k lines with nothing at the end of them.

---

## 1. "Reusable engine" is the most seductive procrastination available here

The strongest case against the engine goal is not philosophical. It is that
**this repo already contains a large, finished, unused engine, and it did not
help.** Grep found, in five minutes:

| Thing | Size | Consumers |
|---|---|---|
| `battle_system/systems/los_system.gd` (autoload `LOSSystem`) | 259 lines | **ZERO.** Only reference in the entire repo is its own header comment and the autoload line in `project.godot`. |
| `battle_system/effects/ambient_battlefield.gd` (autoload `AmbientBattlefield`) | 175 lines | **ZERO.** |
| `campaign_system/systems/building_manager.gd` (autoload `BuildingManager`) | 296 lines | **ONE**, and it is null-guarded: `contract_manager.gd:295`. |

A Line-of-Sight system is loaded into memory in every single battle and **not one
line of code asks it anything**. That is defect #10, #11 and #12 of the same
shape as the briefing's nine — and they are *still live right now*, in a session
whose entire premise is that nine of them were just fixed.

This matters more than the nine. The nine were found by a day of hunting. These
three were found by `grep -rn NAME . | wc -l`. The class of bug the Council is
about to build infrastructure against is **already detectable with a one-line
shell command that nobody runs.**

Behind them, the same shape at larger scale:

- **The settlement/building layer**: `building_manager.gd` (296) +
  `settlement_panel.gd` (313) + `settlement_renderer.gd` (288) +
  `settlement_data.gd` (200) + `building_data.gd` (174) = **1,271 lines**.
  `WIP/implementation_status.md` marks it `data ✅ / reachable ❌ — "the audit's
  illusion layer"`. Built, documented as unreachable, still in the tree.
- **The 3D campaign map**: `campaign_map_3d.gd` (705) + `campaign_terrain_3d.gd`
  (519) + `fog_of_war_3d.gd` (375) + `map_battalion_3d.gd` (297) +
  `map_enemy_army_3d.gd` (206) + `campaign_camera_3d.gd` (181) = **2,283 lines**
  with exactly **one** reference anywhere. Status doc: *"3D map orphaned."* Note
  it is a full parallel of a 2D stack that also exists (`campaign_map.gd` 631,
  `fog_of_war.gd` 307, `map_battalion.gd` 128, `campaign_camera.gd` 83).
- **Dead scene scripts with zero references, not even a `.tscn`**:
  `scenes/battle_scene_city.gd`, `battle_scene_siege.gd`,
  `battle_scene_village.gd`, `scenes/sprite_test_controller.gd`.
- **Test-bed controllers**: `unit_zoo_controller.gd` (3,476 — the single largest
  file in the project), `artillery_test_controller.gd` (2,137),
  `spell_test_controller.gd` (1,259). **6,872 lines of scaffolding — larger than
  any shipping system in the game.** `regiment.gd`, the heart of the sim, is 2,548.
- **Editor addons**: 8,165 lines across six plugins
  (`campaign_map_editor` 2,071, `battle_scene_editor` 1,581, `sky_3d` 2,536,
  `dynamic_weather` 823, `model_viewer` 796, `battle_map_viewer` 358).
- **Sprite pipeline tooling**: `sprite_atlas_definer.gd` (1,359) +
  `atlas_calibrator.gd` (775) + `formation_viewer.gd` (859) + three generators —
  all serving a 2D art path that pillar 3 says **is not decided yet.**

Add it up: **roughly 20,000 lines — about a quarter of the codebase — is
tooling, orphans, duplicated visual stacks, and layers the project's own status
doc marks unreachable.** Every one of those lines was written in "engine" mode.
None is in a battle anyone has played.

**The adversarial reading:** "reusable engine" has been the operating mode since
May, and its measured output is a codebase where a quarter of the work has no
consumer and where an entire LOS system can sit unused in the autoload list
without anyone noticing. Making the engine goal *more* explicit is prescribing
more of the medicine that produced the symptom.

**Where I concede.** The pillar is not wrong in kind. The two-tier movement
architecture is genuinely right (per `FIX_THE_GAME_PLAN`'s three studies), the
data layer is genuinely done (536 `.tres`, "byte-identical numbers"), and the
campaign loop genuinely closes (28/28 probe). This is *not* a prototype needing a
rewrite. The correction is not "abandon the engine goal" — it is **"the engine is
already ahead of the game; stop widening it and start closing it."** Everything
that follows is in service of that.

---

## 2. The obvious recommendations that will cost more than they return

The other four architects will recommend some subset of: a test suite, CI,
data-driven everything, an ECS pass, editor tooling, a theme system. Ranked by
how badly each would hurt a team of one.

**A comprehensive unit-test suite — REFUSE.** This project already has
`tests/test_melee_resolver.gd` (190), `test_ai_general_brain.gd` (577),
`test_full_game_loop.gd` (571) — **1,338 lines of tests that caught exactly zero
of the twelve defects.** They could not have. Every one of the nine was a
*missing call*, and a unit test of a function you never call passes beautifully.
Adding more tests of this shape buys maintenance cost and false confidence.
Sacrificed if you skip it: nothing you currently have.

**CI — REFUSE, for now.** One developer, one machine, no collaborators, and a
repo that is 2.7 GB and forbidden from being pushed. There is no remote to run CI
against. This is infrastructure for a coordination problem you do not have.

**ECS / architecture rewrite — REFUSE, hard.** The one thing all three research
studies in `production/research/` agree on is *"the architecture is right; the
ingredients are miswired."* An ECS pass would rewrite the correct part and
preserve the wiring problem in a new idiom.

**More editor tooling — REFUSE.** 8,165 lines of addons already exist. The
project's problem is not authoring speed.

**A ThemePack / asset-path indirection layer (Wave 2) — DEFER.** ~45 hard-coded
paths abstracted into a resource, for a game with *one* theme, whose visual
target (2D sprite vs PSX 3D) is explicitly undecided. You would be designing the
abstraction blind. Hard-coded paths cost one afternoon to swap when a second
theme actually exists; the abstraction costs a week now and will be wrong.

**Data-driven "everything" (Wave 2 enums→resources) — PARTIAL.** Abilities and
matchups: already done and worth it. Formation profiles and archetypes: fine.
But note the trap the nine defects prove — **making a value data-driven does not
make it consumed.** The briefing's own row nine: *13 exported trait modifiers,
~half with no consumer.* Data-driving a system is how you *create* dead links,
not how you catch them. Every new exported field is a new unpulled thread.

**What I would actually spend the money on** is in section 3.

---

## 3. The nine dead links do NOT teach "build testing infrastructure"

They teach one thing: **the project has no way to notice a thing that is never
called.** That is not a testing problem. Testing checks that code you invoke
behaves. This is code nobody invokes.

Hard evidence for how cheap the real fix is:

- **`assert(` appears 0 times in 84,082 lines of `battle_system` +
  `campaign_system`.** Zero. There is not one executable claim about the world
  anywhere in the sim.
- `print(` appears **620 times**; `push_error`/`push_warning` **87**. The project
  narrates constantly and asserts never — which is exactly the failure mode of
  the general-traits row: *"results only `print()`ed."*
- I found three more dead autoloads with `grep | wc -l`.

Three interventions, in cost order, all cheaper than a test suite and all
catching the actual bug class:

1. **A dead-link grep, run as a script, ~40 lines of Python.** For every
   `class_name`, autoload, `signal`, and `func unlock_*/gain_*/apply_*`, count
   references outside its own file. Zero → print it. Run it weekly. This would
   have caught: `unlock_trait()` never called, the three XP sources with no call
   sites, the unconsumed trait modifiers, LOSSystem, AmbientBattlefield,
   BuildingManager. **Six of the twelve, plus three still-live ones, for one
   afternoon of work.**
2. **Asserts and range-guards on the reachability of state, not the correctness
   of math.** `assert(MAX_TRAITS > STARTING_TRAITS)` kills row four. An assert
   that each of the 4 commander ranks and 4 XP sources is reached at least once
   per stress battle kills rows one and five. This is the *"something that fails
   loudly"* the briefing asks for — and it is one line each, not a framework.
3. **A per-battle coverage counter in the existing probes.** You already have
   `combat_integrity_probe`, `battle_map_boot_probe`, `campaign_loop_probe`,
   `run_stress_test`. They are the right instrument. Add one dictionary that
   increments a counter every time a named system does its job, dump it at the
   end, and **fail the probe on any zero**. Artillery firing zero shots, two of
   four ranks at zero, one unit card lit instead of four — all of that is a zero
   in a table. Marginal cost: maybe 200 lines inside probes that already run.

That is the whole answer to the briefing's central question, and it is roughly
three days. Anything more expensive than this that claims to address the nine
dead links is the Council rationalising a rewrite.

---

## 4. The multi-era ambition — what specifically breaks

Pillar 4 asks one engine to carry medieval fantasy → WW1/WW2/modern → a
real-time Combat Mission. Naming precisely what breaks:

**Time and space scale is not a theme, it is the simulation.** Medieval melee is
a 40-man block at 20m contact; Combat Mission is a squad at 800m, with the
*absence* of contact as the primary state. `sprite_formation.gd` (1,810 lines)
and the whole slot-solver assume the block. Combat Mission's core loop —
suppression, spotting, cover states, sub-squad dispersion — is a different sim,
not a different `.tres`.

**Fire semantics.** `FirePattern.CONTINUOUS` already exists with branches in five
places in `regiment_firing.gd` and one in `combat_manager.gd:1753` — and the
status doc marks it *"dormant by design; no weapon sets it until an era pack
does."* **This is the multi-era tax already being paid, in advance, in the
hottest code path in the game.** Six live branches in the firing loop that no
weapon in the shipping game can ever take. Multiply that by scatter, suppression,
LOS, cover, indirect fire, morale-under-fire, and you get a combat resolver where
half the branches serve hypothetical games.

**The bigger cost is the one nobody will name: it makes the fantasy game worse.**
Fear/terror/frenzy/hatred are queued in Wave 2 to become *"an optional module flag
path, not baked fields"* — i.e. the four psychological systems that make the
*actual first game* distinctive get abstracted into a flag so a WW2 game that
does not exist can turn them off. Every era-neutrality decision is a small tax on
the specificity of game #1. Total War Warhammer is good *because* the engine bent
to fantasy, not despite it.

**And the honest risk assessment:** an engine that serves fantasy + WW2 + Combat
Mission is what a 40-person studio builds over five years with three shipping
titles funding the generalisation. Generalising from **zero** shipped games is
guessing at the axes of variation. You will generalise along the wrong ones and
still rewrite.

**Cheaper equivalent:** keep the *code hygiene* that makes reuse possible — the
engine/content folder split, killing the six name-sniffing sites, no GW strings —
because those are cheap and are just "don't write bad code." **Refuse everything
whose only justification is a future era.** Delete the CONTINUOUS branches until
a weapon sets the flag; the git history keeps them.

---

## 5. CUT or DEFER — the specific list

**CUT now** (delete; git history is the archive — do not "keep it, it might be
useful"):

1. `battle_system/systems/los_system.gd` + its autoload line — 259 lines, zero
   consumers, loaded into every battle.
2. `battle_system/effects/ambient_battlefield.gd` + autoload — 175 lines, zero
   consumers.
3. `scenes/battle_scene_city.gd`, `battle_scene_siege.gd`,
   `battle_scene_village.gd`, `scenes/sprite_test_controller.gd` — zero refs, no
   scene files.
4. The `FirePattern.CONTINUOUS` branches (6 sites) until a weapon sets the flag.
5. `archive/` (7 scripts, 2.5 MB) — it is duplicating what git already stores.

**DEFER — freeze, do not improve, do not delete:**

6. **The entire 3D campaign map stack — 2,283 lines, orphaned.** The 2D map is
   the live one. Do not port it, do not maintain it, do not let the 2D/3D
   duplication grow to `fog_of_war` #3.
7. **The settlement/building layer — 1,271 lines, unreachable.** The status doc
   already calls it an illusion layer. Either wire `settlement_panel` this week
   or accept it is campaign-phase work and stop touching it.
8. **`BuildingManager` autoload** — demote from autoload until it has more than
   one null-guarded caller.
9. **All sprite-atlas tooling** (~3,000 lines) — frozen until the 2D-vs-3D ruling
   lands. Building more of it *is* pre-deciding the ruling.
10. **Wave 2's ThemePack, and Waves 5/6 (terrain water/bridges, towns 9→51
    buildings)** — these are content-production waves wearing engine clothes.
11. **Editor addons** — no new plugin work. 8,165 lines is already more tool than
    a solo dev needs.
12. **The 33 battle maps.** Thirty-three maps for a game whose first battle
    nobody outside this room has played. Pick five, prove those, ignore the rest.

**The one thing to CUT that is not code:** the *plan surface itself.*
`production/` and `WIP/` hold **ENGINE_100_BACKLOG (6 waves)**,
**FIX_THE_GAME_PLAN (129 lines, phases 1–3+)**, **CORE_FEEL_PLAN (workstreams
A–F)**, `OVERNIGHT_PLAN`, `REFACTOR_PLAN_2026-08-01`, `TERRAIN_PORT_PLAN`,
`AUDIT_2026-08-01_full`, plus 13 WIP docs including a 632-line UI plan marked
complete in May and a 1,056-line bible. **Four simultaneously-live master plans,
none of which is finished, all of which the same one person must execute.** That
is not a documentation problem; it is the scope-expansion pattern made visible.
Collapse them to one file with one ordered list. That is worth more than any
architecture change on this page.

---

## 6. What I would say if the Summoner only reads one paragraph

Do not build engine infrastructure. Build the three-day defect net (dead-link
grep, asserts on reachability, zero-counters in the probes you already have),
delete the ~4,000 lines with no consumers, freeze the 2D/3D duplication and the
sprite tooling until the visual ruling lands, and then **spend every remaining
hour making one medieval fantasy battle feel good enough that someone who is not
you will play it twice.** The engine's reusability is not proven by abstraction
layers. It is proven by a second game — and you have not finished the first.

**What this sacrifices, named honestly:** if the WW2/Combat Mission ambition is
real and near, some of the deferred abstraction work will be redone later at
higher cost, and the deleted CONTINUOUS branches will be retyped. That is a real
price. It is smaller than the price of a fourth month of 84k-line engine work
with nothing playable at the end of it.
