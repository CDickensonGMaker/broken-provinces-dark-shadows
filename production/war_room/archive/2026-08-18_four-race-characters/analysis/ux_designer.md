# UX Designer — Independent Analysis
War Room 2026-08-18 · Query: *what turns this prototype into a reusable engine?*

## What I actually read

`battle_system/ui/*` (10 scripts), `campaign_system/ui/*` (13 scripts),
`ui/main_menu/*`, `ui/themes/dark_shadows_theme.gd`, `ui/cursor_setup.gd`,
`battle_system/systems/formation_drag_handler.gd`,
`battle_system/data/{theme_pack,stance_type,formation_type,ability_type,unit_type}.gd`,
`project.godot`.

Counts I verified, not estimated:

| Measure | Value |
|---|---|
| Theme `.tres` / `.theme` resources in the whole project | **0** (of 545 `.tres` files, none is a Theme) |
| `StyleBoxFlat.new()` calls in `.gd` | **68**, across 18 files |
| `add_theme_*_override()` calls | 97 in `battle_hud.gd`, 46 in `unit_card.gd`, 45 in `battle_over_screen.gd`, 38 in `quick_battle_menu.gd`, 37 in `settlement_panel.gd` |
| `battle_hud.gd` | 1846 LOC · `unit_card.gd` 1313 LOC |
| Total UI LOC (`battle_system/ui` + `campaign_system/ui` + `ui`) | **10,744** — 12.8% of the 84,082-LOC project |
| `.tscn` files under `battle_system/ui/` | **0** — the entire battle HUD is `Node.new()` in `_ready()` |
| InputMap actions in `project.godot` | **7**, five of them Godot's own `ui_*` defaults |
| Raw `KEY_*` comparisons in `battle_system/` + `camera/` | **48** |
| `tr()` calls / translation CSVs / locale config | **0 / 0 / 0** |
| Tooltips in the entire battle HUD | **14** (`battle_hud` 8, `unit_card` 5, `compass` 1) |
| Tutorial / encyclopedia / help files | **0** |
| Automated tests touching UI | **0** (3 tests exist: melee resolver, AI brain, full loop) |

## Verdict

The *presentation* is further along than the briefing implies. The unit card
already does almost everything the Total War convention in
`reference_game_feel_research.md` §E asks for — morale bar with threshold
notches and a cap shade, ammo bar with low/empty warning, veterancy chevrons,
damage flash at ~4 Hz, grey-out on rout, per-unit-type edge colour, artillery
reload bar, throttled to 4 Hz for non-critical fields. `formation_drag_handler`
already ships §A item 1 (drag-paint with ghost ranks and facing pips), the
destination pulse rings, double-right-click run, and a contextual attack cursor
polled at 14 Hz. Four of the research doc's Top 5 are done or in flight.

**The gap is not polish. It is that none of it is addressable from outside the
code.** There is no theme resource, no scene file, no input map, no string
table, no UI data schema. A second game built on this engine does not
*configure* the HUD — it forks 10,744 lines of GDScript. That is the thing a
studio would refuse to ship, and it is invisible in a playtest, which is
exactly why it has survived.

Below, strictly separated as asked.

---

# (C) MISSING UI ARCHITECTURE — blocks engine reuse

Ranked. These are the ones that matter to this query.

### C1. Zero Theme resources — the look is welded to the logic
68 `StyleBoxFlat.new()` calls and ~350 `add_theme_*_override()` calls hardcode
the grim-medieval palette into behaviour scripts. `battle_hud.gd` alone
redeclares its own `COLOR_PANEL_BG`, `COLOR_GOLD`, `COLOR_BTN_ACTIVE` (lines
111–121) — a *fourth* copy of a palette that also exists in
`dark_shadows_theme.gd`, `unit_card.gd`, `battle_log.gd`, and
`battle_over_screen.gd`, each with slightly different values.

Worse: `DarkShadowsTheme.create_theme()` — 302 LOC, a competent full Theme
covering Button/Panel/LineEdit/ItemList/OptionButton/Slider/ScrollBar/Tab —
has exactly **one consumer**, `main_menu.gd:23`. The battle HUD, the campaign
UI, and every panel the player spends 99% of their time in ignore it. A theme
system was built, is correct, and was never connected. *That is the briefing's
defect shape, in the UI layer.*

A WW2 skin today means editing 18 `.gd` files. It should mean assigning one
`.tres`.

### C2. `ThemePack` — the era seam exists, is empty, and stops at the world edge
`battle_system/data/theme_pack.gd` (85 LOC) is the right idea: a `Resource`
holding banner paths, hero emblems, and seven audio directory roots, with
`set_active()` / `get_active()`.

- **Zero `ThemePack` `.tres` instances exist in the repo.**
- **`ThemePack.set_active()` has zero call sites.**
- `get_active()` therefore always falls through to `ThemePack.new()` and its
  hardcoded medieval field defaults (lines 78–85).
- Only 3 consumers: `audio_manager`, `regiment_banner`, `hero_emblem`.

So the advertised era-swap seam is a no-op that no game could use, and it
covers *nothing in the HUD* — no palette, no font, no unit-card layout, no
stance/formation labels, no cursor set, no icon atlas. Everything a WW2 game
would need to change lives outside it.

### C3. No InputMap — controls are architecturally unrebindable
Seven actions in `project.godot`, five of them Godot's built-in `ui_*`. All
real battle control is 48 raw `KEY_*` comparisons — 25 in
`selection_manager.gd`, 7 in `rts_camera.gd`, 4 in `battle_camera.gd`, 4 in
`stance_type.gd`'s `HOTKEYS` dict, 3 in `formation_drag_handler.gd`.

Consequences: key rebinding is impossible without touching every input site;
no controller path; no localised keyboard support (a QWERTY `Z/X/C/V` stance
row is unreachable on AZERTY); and a WW2 game inherits the medieval hotkey
layout as source code. Rebindable controls are table stakes for a shipped
strategy title and a hard accessibility requirement in several storefronts.

### C4. UI reads enums, not data — and drops content on the floor
Formations and abilities were correctly migrated to `.tres` registries
(`FormationProfile`, `AbilityData`), but the *enum* remains the index space and
the HUD iterates a **hand-written array**, not the registry:

- `_create_stance_buttons()` (line 1487) lists 4 of 5 stances. `GUARD` is only
  reachable via right-click-on-ally in `selection_manager.gd:464` — undiscoverable.
- `_create_formation_buttons()` (line 1509) lists 4 of 7 formations.
  **`LOOSE` and `SCHILTRON` have live combat consumers** —
  `melee_resolver.gd:157,161`, `artillery_targeting.gd:194–198`,
  `ranged_resolver.gd:119` — **and no button anywhere.** `SHIELD_WALL` is
  reachable only as an ability side effect (`ability_manager.gd:198`).

Three formations with real, tuned combat effects are unreachable by the player.
Same shape as the nine defects in the briefing: built, correct, never
connected, nothing noticed. And it means adding a WW2 formation ("prone",
"foxhole") requires an enum edit *and* an edit to a literal array in a
1846-line HUD script — the `.tres` migration bought nothing at the UI layer.

`unit_card.gd` compounds it: `UNIT_TYPE_LETTERS` is a hardcoded `I/C/R/A`
(lines 64–70), `UNIT_TYPE_COLORS` a hardcoded four-entry palette, morale bands
hardcoded at 70/40/20. A modern-era card needs different letters, different
bands, and a suppression state — all of which are code edits.

### C5. No localisation layer at all
Zero `tr()` calls, no CSV, no locale config. Every player-facing string is an
inline literal inside a behaviour script — `"VICTORY!"`, `"Battle Duration:"`,
`"YOUR FORCES"`, `"The enemy has been vanquished!"`. Retrofitting i18n across
10,744 LOC of imperative UI later is dramatically more expensive than routing
strings through a table now, and no studio ships a strategy game English-only.

### C6. Two competing end-of-battle screens, both live
`battle_over_screen.gd` (420 LOC) connects to `BattleSignals.battle_ended` at
its line 45 and is instantiated by `scenes/battle_scene.gd:136`.
`battle_hud.gd::_on_battle_ended_autopause()` builds a *second* after-action
panel on the same signal. Two independently-maintained victory screens with
divergent content, no owner. This is what "UI built without an architecture"
produces, and it is the single clearest tell to an outside reviewer.

### C7. All UI is imperative, so none of it is testable or inspectable
Zero `.tscn` under `battle_system/ui/`. The HUD cannot be opened in the editor,
cannot be laid out visually, cannot be diffed meaningfully, and cannot be
smoke-tested. There is no test that asserts "every formation in the registry
has a button" — which is precisely the assertion that would have caught C4,
and precisely the class of guard the briefing says this project lacks.

---

# (B) MISSING PLAYER-COMMUNICATION — makes the game unlearnable

Real, but a tier below C for *this* query.

| Gap | Evidence |
|---|---|
| **No tutorial, no encyclopedia, no help overlay** | 0 files. A new player is never told that right-click-drag paints a formation — the best feature in the build is invisible. |
| **No hotkey reference** | Hotkeys exist in `StanceType.HOTKEYS` and 48 raw key checks; nothing displays them except 14 tooltips. |
| **No ESC pause menu in battle** | `KEY_ESCAPE` appears once in the whole project, in `campaign_system/ui/settlement_panel.gd:311`. Mid-battle there is no way to reach options or quit. |
| **Suppression is invisible** | `MoraleEvent.SUPPRESSION` and `weapon_class_data.suppresses` exist. `unit_card`'s status icons cover braced/charging/inspired/hold-fire/running/shaken/aiming/shooting/reloading — **no suppressed**. Research §F names suppression-as-visible-state as the thing the wargame audience pays for. |
| **No unit-vs-unit comparison** | Hover shows name, soldiers, morale, and (enemy only) flat Atk/Def (`battle_hud.gd:885–908`). The matchup matrix (`matchup_matrix.tres`) that actually decides the fight is never shown. The player cannot learn *why* cavalry lost to spears. |
| **No order queue, no plan overlay** | No `KEY_SPACE` destination overlay, no shift-queued waypoints, no ALT group move (research §A items 2–4). The AI has waypoints (`play_pin_and_flank.gd`); the player does not. |
| **No LOS tool** | Research §F calls it the most-praised wargame UI element and one raymarch to build. Absent. |
| **Options menu is 6 settings** | master/music/sfx volume, fullscreen, vsync, camera speed. No resolution, no graphics preset, no keybinds, no HUD scale, no colourblind palette, no text size. |

The owner's complaints ("orders feel clunky", "units don't interact") are order
*feedback* complaints, and the recent drum-ack / destination-ring / front-rank-turn
work is the correct fix. The remaining feel debt is **plan visibility**: the
player can issue an order but cannot see the standing orders of their army.

---

# (A) MISSING POLISH — cosmetic, lowest priority

Stance and formation buttons are single letters and 3-letter truncations
(`"Aggressive".substr(0,1)`, `"Column".substr(0,3)`) — `StanceType.ICONS`
points at five placeholder PNG paths that go unused. The compass, minimap and
control-group bar have one tooltip between them. No UI animation or easing
anywhere. No HUD sound on button press. Cursors, notably, are the *one*
data-driven asset system in the UI (`hotspots.json` + `cursor_bench.tscn`) —
that is the pattern the rest of the UI should copy.

---

# Ranked recommendations

Ordered by "distance from prototype to shipped product per unit of work."

| # | Do this | Cost | Buys | **Sacrificed** |
|---|---|---|---|---|
| 1 | **Author one real `Theme` `.tres`**, generated once from `DarkShadowsTheme`, assign at the root of every UI tree, delete the ~350 overrides that duplicate it. | 1–2 days, mostly deletion | A second game reskins by swapping one file. Kills 4 divergent palettes. Shrinks the two biggest UI files. | Per-widget micro-tweaking gets harder; a few deliberate one-off looks must become named theme variations instead of inline colours. |
| 2 | **Registry-drive the stance/formation/ability bars.** Iterate `FormationType` / `AbilityType` registries instead of literal arrays; add a startup assertion that every registered entry has a control. | Half a day | Immediately unlocks LOOSE + SCHILTRON, which are already tuned and already cost you combat code. Makes the bar era-agnostic by construction. Is a *loud failure* guard of exactly the kind the briefing demands. | The bar's button count becomes content-driven, so a content author can overflow it — needs a scroll/overflow rule and a `ui_order` field on the profiles. |
| 3 | **Build the InputMap.** Move all 48 `KEY_*` sites to named actions; add a rebind screen. | 2–3 days | Rebindable controls (ship requirement), controller path opens, non-QWERTY works, and a WW2 game redefines controls in `project.godot` instead of in source. | Touches `selection_manager.gd` and both cameras — real regression risk in the most feel-sensitive code, right after the feel work landed. Do it in one pass, not piecemeal. |
| 4 | **Extend `ThemePack` to own the HUD, and actually ship a `.tres` + a `set_active()` call.** Palette, font, unit-type letters/colours, card field list, cursor set, string-table id. | 2 days | The era seam becomes real instead of nominal. Turns "reusable across eras" from a claim into something demonstrable. | `ThemePack` grows into a god-resource; needs splitting into `VisualPack` / `AudioPack` / `TermPack` before it does, or you have replaced one monolith with another. |
| 5 | **Kill one of the two victory screens.** | Hours | Removes the most obvious "nobody owns this" signal; one place to add post-battle content. | `BattleOverScreen` has the nicer layout, the HUD panel has the per-unit breakdown — merging means a short rewrite, not a delete. |
| 6 | **Route strings through a translation table.** Even English-only, `tr("VICTORY")` + one CSV. | 1–2 days | Localisation becomes a content job later instead of a refactor. Side benefit: all player-facing text becomes greppable in one file — an era swap can rename "regiment" to "squad" without touching code. | Reading the code gets slightly worse (ids instead of prose). Discipline cost: every new string must go through the table or the table rots. |
| 7 | **Plan-visibility pass**: hold-Space destination + path overlay for the whole army; shift-queued waypoints with chained arrows; ALT group move. | 3–4 days | Directly answers "orders feel clunky" for the *army*, not the unit. Research §A ranks these 2–4. The pulse rings already prove the rendering pattern. | The most expensive item here and the only one that is a *feature*, not architecture. It makes the game better and the engine no more reusable — if time is short, this is the one to defer. |
| 8 | **Suppressed status icon + banner state**, reusing the existing status-icon machinery. | Hours | Makes the wargame lane legible; surfaces a morale system that already runs invisibly. | One more hardcoded icon unless done *after* #4, in which case it is free. |
| 9 | **In-battle ESC menu** (resume / options / quit) and a hotkey overlay on `F1`. | 1 day | The two things every reviewer tries in the first minute. | None worth naming. |

## What I would NOT build

- **A tutorial.** Expensive, and it hard-codes today's control scheme —
  guaranteed rework while #3 and #7 are still moving. An `F1` hotkey card
  buys 80% of it for 5% of the cost.
- **An encyclopedia.** It is content, and the pillar says engine before
  content. A hover panel that shows the *matchup* result is the cheap version
  and teaches the thing players actually need.
- **A visual rebuild of the HUD into `.tscn`.** Tempting, but the imperative
  HUD works and his eye has already tuned it. Convert to scenes only for
  *new* panels; converting the existing ones spends days to change nothing
  the player sees.

## The one-line version

Four of the five feel items from the reference research are already done — the
prototype-to-engine gap in my lane is not what the HUD *shows*, it is that the
HUD is **10,744 lines of imperative GDScript with no theme, no input map, no
string table, and a formation bar that silently omits three working formations**.
Fix the addressability (#1, #2, #4) and this becomes a UI a second game can be
built on. Fix only the feel and you get a better prototype.
