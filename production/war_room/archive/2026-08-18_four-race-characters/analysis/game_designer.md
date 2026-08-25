# GAME DESIGNER — independent analysis
## War Room 2026-08-18: "what turns this prototype into a reusable engine"

My lens: what "reusable across eras" demands of the DESIGN, and what design depth
a AAA strategy engine has that this lacks. Everything below is read from the repo.

---

## THE ONE-LINE FINDING

**The engine owns the nouns. It should only own the verbs.**

A reusable strategy engine knows about *entities that can be ordered, that can shoot,
that can break, that can be spotted*. This engine knows about **CAVALRY**, **BOW**,
**TERROR**, **SCHILTRON** and **charge_bonus** — as compiled enums and hard constants
at the centre of every subsystem. Content was correctly pushed to `.tres` in three
places (formations, abilities, the matchup matrix). The **ID spaces those resources
are keyed by are still GDScript enums**, so a new era cannot add a noun without an
engine edit. That is the difference between "themeable" and "reusable".

---

## PART 1 — WHAT IS ALREADY ERA-NEUTRAL (do not touch)

| Asset | Evidence | Why it carries |
|---|---|---|
| Archetype matchup matrix | `battle_system/data/unit_archetype_matrix.gd:1-9` + `matchup_matrix.tres` | Rebalance an era by editing a resource. Correct shape. |
| Formation registry | `battle_system/data/formation_type.gd:20-55` — directory scan → `FormationProfile` | A WW2 "line abreast" is a `.tres`. |
| Ability registry | `battle_system/data/ability_type.gd:39-70` | Same pattern. |
| **Per-soldier morale** | `morale/morale_component.gd` (one per man), aggregated by `morale/unit_morale.gd:32` | This is the CM-lane's hardest requirement and it *already exists*. Genuinely rare in an indie prototype. |
| Suppression seam | `weapon_class_data.gd:17-19,107` (`FirePattern.CONTINUOUS`, `suppresses`), `morale_event.gd:115`, consumed at `combat_manager.gd:1254-1261` | Someone deliberately cut the WW1/WW2 seam. It is wired end to end. |
| Gunpowder round types | `weapon_class_data.gd:31-39` — grapeshot / shrapnel / solid shot / explosive / incendiary | Already past the medieval line. |
| Terrain / weather modifier tables | `terrain/terrain_combat_modifiers.gd:45-101` | Era-agnostic by construction. |
| Campaign shapes | `campaign_system/data/battalion_data.gd` (supply, replenishment, movement points), `contract_data.gd` | Merc contracts are a *genre* choice, not an *era* one. Reusable. |
| ThemePack | `battle_system/data/theme_pack.gd` | Right idea — see the caveat below. |

Two caveats on ThemePack: it covers **art paths only** (banners, emblems, audio dirs),
never rules; and **no theme resource has ever been authored** — `default_theme.tres`
does not exist on disk, so `get_active()` always falls through to the in-code
medieval defaults (`theme_pack.gd:79-85`). The abstraction has never once been
exercised. Untested abstractions are not abstractions.

---

## PART 2 — WHAT BREAKS WHEN THE ERA CHANGES

Ranked by how much it blocks reuse.

### B1. `UnitType.Type` — a 6-value enum is the spine of the whole sim
`battle_system/data/unit_type.gd:8-15` — INFANTRY, CAVALRY, RANGED, ARTILLERY,
GENERAL, MONSTER. Everything keys off it:

- matchup matrix rows/columns (`unit_archetype_matrix.gd:11-15`)
- spotting category (`los_system.gd:216-234` — `ARTILLERY → "large"`, `GENERAL → "cavalry" # Generals on horseback`)
- target-size accuracy (`ranged_resolver.gd:89-92` — "Cavalry slightly bigger target")
- formation legality (`formation_type.gd:98-102`), formation reform speed (`:117-130`)
- ability availability (`ability_type.gd:88-97`), banner art (`theme_pack.gd:32-37`)
- hero-weakness map (`regiment_data.gd:153-159`)
- morale modifiers per type (`morale_constants.gd:77-81`)

**What breaks:** a WW2 game needs ARMOR, MECH_INF, AT, RECON, AIR, ENGINEER. A CM
game needs SQUAD, TEAM, VEHICLE, CREW-SERVED. Neither is expressible. You would file
a Sherman under `CAVALRY` — and then it inherits "+10% morale (mobile, can flee)",
"reforms 40% faster", "slightly bigger target", and the cavalry column of the melee
matrix. The lie propagates into eight systems silently.

### B2. `RegimentData` is a god-resource with fantasy welded into it
`battle_system/data/regiment_data.gd` — 238 lines, one flat resource carrying the
Warhammer stat block (`weapon_skill`, `ballistic_skill`, `strength`, `armor`),
charge physics (`charge_bonus`, `mass`, `charge_speed_distance`), psychology
(`causes_fear`, `causes_terror`, `is_frenzied`, `hates_faction`, `immune_to_psychology`),
`granted_spells`, `breath_cooldown`, and hero-trait weaknesses — plus *sprite atlas
and artillery model fields* (`:114-138`), which also violates the visual-agnostic pillar.

A WW2 rifle platoon resource would carry ~20 dead fields. A CM squad needs fields
that do not exist at all: per-weapon ammo, mixed weapon composition (8 rifles + 1 LMG
in one unit), C2 link, cover state, buttoned/unbuttoned.

### B3. Melee is the primary loop; it is the loop the other two genres barely use
`melee_resolver.gd` is 579 lines of WHFB tabletop dice (`:16-34` to-hit / to-wound /
armour-save tables, `:42-51` front-rank limiting). `combat_manager.gd` is 2,315 lines,
melee-dominant. `charge_system.gd` is inseparable from `OrderType.CHARGE`.

**What breaks:** in WW1/WW2/modern, melee is a rounding error and "charge" is not a
verb — the equivalent verbs are *assault*, *bound*, *suppress-and-manoeuvre*. The
engine's deepest, best-tuned system is dead weight in two of the three target genres,
and the systems those genres live on (spotting, suppression, cover) are the thin ones.
That inversion is the core reuse problem, not any single missing feature.

### B4. Morale assumes a visible enemy at contact range
`morale_constants.gd`: `EVENT_CAVALRY_CHARGE -8`, `EVENT_INFANTRY_CHARGE -4`,
`EVENT_FLANK_ATTACK -5`, `FRIEND_KILLED_RADIUS 8.0`, `PANIC_CASCADE_RADIUS 20.0`,
`GENERAL_AURA_RADIUS 25.0`. Every dominant term is proximity-and-contact.

In WW1/WW2 the dominant morale input is **indirect fire from an enemy you cannot
see**. That input exists as exactly one constant — `EVENT_SUPPRESSION: -2.0`
(`morale_constants.gd:38`) — and **no `.tres` in the project sets `suppresses = true`**
(verified: zero hits for `suppresses` across all `.tres`). The seam is cut and never
fed. The 25m general aura is also an era assumption: a battalion CO's presence radius
in 1944 is a radio net, not 25 metres.

### B5. `WeaponClass` was the one ID space that never got the data treatment
`regiment_data.gd:26-38` — BOW, CROSSBOW, HANDGUN, THROWN, CANNON, MORTAR,
WAR_MACHINE, BREATH_FIRE, BREATH_POISON, MAGIC_MISSILE. Behaviour lives in a
**hardcoded static Dictionary built in code** (`weapon_class_data.gd:118-124`,
`DEFINITIONS` populated by `_init_*` functions), unlike formations and abilities
which scan a directory of `.tres`. Adding an MG42 or a PIAT is an engine edit in two
places. The inconsistency is the tell: the data-driven pass stopped one file short.

### B6. `Regiment.State` has no vocabulary for the wargame lane
`nodes/regiment.gd:206` — `IDLE, MARCHING, ENGAGING, ROUTING, RALLYING, DEAD`. No
SUPPRESSED, PINNED, PRONE, DUG_IN, MOUNTED, BUTTONED. Worse, the enum doubles as the
**animation map** (`:210-216`), so the sim's state vocabulary and the art contract are
the same object — adding a sim state obligates art in every theme pack.

### B7. The whole battlefield-information layer is dead code
This is the briefing's defect pattern at *system* scale, and it is the largest single
hole for the Combat Mission lane:

- `LOSSystem` is registered as an autoload (`project.godot`), but **`can_see()` has no
  caller anywhere in the project** — the only matches for `LOSSystem` in the entire
  repo are its own file header comment.
- `add_cover_zone()` is **never called** (`los_system.gd:143`), so `is_in_cover()`
  always returns false, so `COVER_MULTIPLIER` (`:26`) can never fire.
- **There is no geometry raycast for line of sight anywhere in combat.** The only LOS
  gates that actually run are a weather distance check (`ranged_resolver.gd:159`) and a
  probabilistic forest-concealment roll (`:172`). `CoverObject.blocks_line_of_sight`
  is read in exactly one place (`combat_manager.gd:2279`).
- Consequence: **both sides see everything, always.** No relative spotting, no fog of
  war in battle, no ambush, no reverse-slope defence, no `is_scouted` payoff even
  though `BattleSetupData:24` promises one.

### B8. There is no tuning surface — the documented one is a fiction
`battle_system/data/battle_constants.gd` opens with *"This file documents ALL game
balance values for easy tuning."* **It has zero consumers** (no `BattleConstants.`
reference exists in the codebase). The real values live duplicated in the systems:
`MELEE_DAMAGE_SCALE` is `0.4` in BattleConstants and **`0.13`** in
`combat_manager.gd:154`; `CHARGE_DECAY_DURATION` is redeclared in `charge_system.gd:16`;
the to-hit tables are redeclared in `melee_resolver.gd:18-22` — **and copied a third
and fourth time into `tools/combat_stress_test.gd:29` and
`debug/combat_debug_packet.gd:176`.** Your stress test and your debug overlay are
simulating a *different game* than the one that ships.

For an engine whose entire premise is "retune per era", the retuning surface does not
exist, and three of the four copies of it are already out of sync.

### B9. Scenarios are code, not content
`BattleSetupData` (`campaign_system/data/battle_setup_data.gd`) is a struct assembled
by `create_from_pre_battle()`, and battle maps are `.gd`+`.tscn` pairs
(`scenes/battle_scene_siege.gd`, `battle_scene_village.gd`, …). There is no authored
scenario/OOB format. A studio building three games on this would need designers
authoring battles without touching GDScript. Three test files exist for the whole
battle layer (`tests/`).

---

## PART 3 — THE THREE-GENRE DEMAND MATRIX

| Requirement | TW-style medieval | WW1/WW2/modern | Real-time Combat Mission | Exists today |
|---|---|---|---|---|
| Regiment-abstract melee dice | core | trivial | trivial | **yes, deep** |
| Charge / shock impact | core | absent | absent | **yes, deep** |
| Morale + rout + chain panic | core | core | core | **yes, per-soldier** |
| Formations & facing | core | reduced | squad-level only | **yes** |
| Suppression as a *state* | no | **core** | **core** | seam only, unfed |
| Relative spotting / ambush | mild | **core** | **core** | **dead code (B7)** |
| Geometry LOS + LOS tool | mild | **core** | **core** | **none** |
| Per-soldier cover state | no | mild | **core** | none (zone-only, unwired) |
| C2 / order delay | flavour | mild | **core** | none |
| Ammo & resupply economy | mild | core | **core** | `current_ammo` only, no resupply |
| Mixed-weapon unit composition | no | core | **core** | one weapon per regiment |
| Vehicles (facing armour, crew) | no | **core** | **core** | none |
| Indirect fire / off-map support | mild | **core** | **core** | artillery on-map only |

Read the "exists today" column against the "core" cells: **everything the medieval
game needs is deep; everything the other two genres uniquely need is either dead code
or absent.** The engine is not 80% of three games. It is 95% of one and ~25% of two.

---

## PART 4 — RECOMMENDATIONS, RANKED BY REUSE IMPACT

Each names its sacrifice. There are no free lunches.

**R1 — Re-key the four ID spaces from `enum` to `StringName`.**
`UnitType`, `WeaponClass` (and finish the `.tres` treatment on it), keeping the
already-good registry pattern from `formation_type.gd`/`ability_type.gd`. An era pack
then ships its own archetype and weapon ids. *This is the single change that decides
whether the engine is reusable at all* — B1/B2/B5 all collapse into it.
**Sacrificed:** compile-time safety and inspector dropdowns; typos become runtime
behaviour. That debt must be paid immediately with a load-time validator that
**push_error()s loudly** on an unknown id — which is precisely the "fail when not
connected" organ the briefing says is missing. Also: all 67 regiment `.tres` need
migration, and `matchup_matrix.tres` becomes dictionary-of-StringName.

**R2 — Split `RegimentData` into a core block plus optional trait modules.**
Core = identity, movement, morale, composition. Modules = `MeleeProfile`,
`RangedProfile`, `ChargeProfile`, `PsychologyProfile`, `MagicProfile`, later
`VehicleProfile`, `C2Profile`. A resource with no `ChargeProfile` simply cannot charge —
absence becomes meaningful instead of "a field left at default".
**Sacrificed:** deeper, clickier inspector; a migration pass over 67 files; and null
checks proliferate at every consumer unless you ship no-op default profiles.

**R3 — Resurrect the information layer and make it the sim's single source of "who
knows what".** `LOSSystem` becomes real (heightmap raymarch + `blocks_line_of_sight`
geometry), every targeting/AI query routes through it, and the CM LOS tool
(FIX_THE_GAME 6.1) falls out of the same raymarch nearly free. This is also the only
item that serves all three genres at once.
**Sacrificed:** performance at 40v40 (needs a visibility grid + cached per-regiment
results, not per-query rays) — and, more importantly, **it makes the medieval game
worse if left on**. TW players do not want relative spotting; they want to read the
whole field. So it must be a per-era rules-pack switch with the medieval pack shipping
it near-off. Building a switch you then disable feels like waste; it is the price of
the second market.

**R4 — Replace `BattleConstants` with a `BattleRules` resource, one per era pack, and
delete all duplicated copies of its values** (`combat_manager.gd:154`,
`charge_system.gd:16`, `melee_resolver.gd:18-34`, `tools/combat_stress_test.gd:29`,
`debug/combat_debug_packet.gd:176`). Add a startup assertion that no duplicate exists.
Until this lands, "tune the engine for WW2" means editing five files and hoping.
**Sacrificed:** a pure-refactor week with zero visible gameplay change — exactly the
work a solo dev is right to distrust. And const→resource lookups cost a little in the
melee inner loop; cache the rules object per battle, not per tick.

**R5 — Promote suppression from a morale event to a first-class unit STATE.**
Add `SUPPRESSED` / `PINNED` to `Regiment.State`, surface them on the unit card and
banner (FIX_THE_GAME 3.1/3.2), and set `suppresses = true` on at least one authored
weapon so the seam is *exercised*, even in the fantasy game (war machines, dragon
breath). An untested seam is a broken seam.
**Sacrificed:** `Regiment.State` is also the animation map (`regiment.gd:210`), so new
states obligate cower/prone animation in every theme pack. Decouple sim state from
animation state first, or accept placeholder art.

**R6 — Author one non-medieval "proof pack" before adding any more medieval depth.**
A single WW2 skirmish: 4 unit archetypes, 3 weapons, no magic, no charge, suppression
on. Not a game — a *test that the abstractions hold*. Every claim in Parts 1-2 above
becomes falsifiable in one afternoon of play.
**Sacrificed:** a week not spent on the fantasy game his eye is currently judging,
and it will produce something ugly and unshippable that he must not mistake for the
second product.

**R7 — The remaining AAA design depth, honestly named, in priority order:**
order queues / a plan layer · ammo & resupply economy · mixed-weapon unit composition ·
C2 hierarchy with order delay · an authored scenario/OOB file format (B9). All are
real gaps. **None of them belongs before R1-R4** — building them onto the current
noun-bound spine means building each one twice.

---

## PART 5 — WHAT NOT TO BUILD (design lens)

- **Not a generic ECS rewrite.** The two-tier movement architecture is right
  (FIX_THE_GAME's thesis holds). The problem is the *type system*, not the runtime.
- **Not more campaign.** Pillar 2 already says this, and the campaign layer's shapes
  (`battalion_data.gd`, `contract_data.gd`) are the most era-neutral code in the repo.
  It is not what is blocking reuse.
- **Not one game that spans all three genres.** The engine spans three; each *game*
  picks a rules pack and refuses the others' verbs. A medieval battle with an order-
  delay toggle and relative spotting is a worse Total War, not a better one.
- **Not `MONSTER` as the era escape hatch.** It is tempting to file tanks under
  MONSTER because `kills_per_wound` and `mass` already do roughly the right thing.
  That is how a 6-value enum survives three games and poisons all of them.

---

## THE TRADE I WOULD PUT TO THE ARBITER

R1 through R4 are roughly a month of work that produces **no new gameplay and no
visible improvement to the battle he is judging right now**. His eye is the arbiter on
feel, and none of this touches feel. If the honest priority is "ship the fantasy game",
say so, and take only **R4** (the tuning surface — it directly serves Phase 4 pacing
work) and **R5's card/banner half** (it is already in FIX_THE_GAME Phase 3/6).

But the query asked what makes it an *engine a studio builds several games on*. The
answer is R1: **stop compiling the nouns into the sim.** Everything else on this list
is either downstream of that, or a feature the second game will need anyway.
