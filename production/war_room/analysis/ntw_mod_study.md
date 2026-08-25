# NTW Mod Study — What Two Total-Conversion Mods Teach BP_RTS About Structure
2026-08-24. Source: binary inspection of the pack files on disk (PFH0 index parse + db table extraction), the mod switcher at `C:\Users\caleb\NTW_ModSwitch`, and web background. Read-only pass; nothing in the NTW install was touched.

---

## 1. What he has, where it lives

NTW install: `C:\Program Files (x86)\Steam\steamapps\common\Napoleon Total War\data\`

| Mod | Pack files | Size | Known for |
|---|---|---|---|
| **Khartoum & Zulu Mod** (colonial total conversion, 1879–1885) | `khartum.pack` (1.36 GB, type=mod, 2326 files) + movie packs `MOVIE1patch/MOVIE2patch/my_NAPloc` (parked in switcher when inactive) + own `boot.pack` | ~1.5 GB | Anglo-Zulu 1879 (custom battles) + Anglo-Sudan campaign. New units/animations (Gatling, camel riders, Martini-Henry), massed-charge combat feel |
| **LME4 / La Montée de l'Empire 4** (Napoleonic overhaul, 2012) | `LME4.pack` (381 MB, 6325 files) + 19 sibling packs: `LME4_Pdguru` (1.87 GB graphics), `LME4_graphics` (1.6 GB), `LME4_Music_Project`, `LME4_Camp1792/96/1805/07/12/13/15`, `LME4_USM/XFSM/BSM/WOS`, `LME4_Napoleons_Battles_Enabled`, `LME4_Text_UPC_based(1805)` (movie type) + own `boot.pack` + own launcher exe | ~5 GB | ~40 factions, 1000+ units, 9 campaigns, much better battle AI, realistic musketry (weak at range, murderous up close), longer attritional battles |

Campaign folders live loose under `data\campaigns\<name>\` — each campaign is just **`startpos.esf` + `scripting.lua` in a named folder**. Vanilla backups in `Vanilla_Boot_Pack_backup\`; original LME archive at `C:\Users\caleb\Downloads\LME4_NTW_Mod_Setup.rar`.

**Packaging lesson before anything else:** a Total War mod is a *layered override archive*. The pack index is just `(path, size)` pairs; a mod pack re-ships only the db tables/files it changes and load order decides the winner (`user.script.txt` = the load-order manifest; movie-type packs force-load). One mod = one file, install = copy, uninstall = delete. Two total conversions coexist on one install because *data never lives in code*.

---

## 2. How NTW factors the battle sim (the architecture map)

Everything below was read out of the actual packs. NTW splits what BP keeps in one `RegimentData` into orthogonal tables joined by string keys:

```
units_tables ──────────────── identity, recruitment cost/category (campaign-facing)
  └─ unit_stats_land ──────── battle numbers: accuracy, reload skill, melee attack/
     │                        defence, charge, morale, ammo — PLUS string refs to:
     ├─ battle_entities ───── the physical BODY: mass, run/walk speed, radius
     │                        (a man, a horse, a camel — shared across many units)
     ├─ gun_types ──────────► gun_type_to_projectiles ──► projectiles
     │                        (weapon → projectile chain; misfire class per lock type)
     ├─ drill sets ────────── drill_set_infantry_line / drill_set_cavalry / _artillery
     ├─ training level ────── trained / well_trained (firing-drill quality gate)
     ├─ entity slots ──────── officer / drummer / standard_bearer / flutist per unit
     └─ uniforms / warscape models (pure presentation tables)
_kv_rules ─────────────────── GLOBAL combat constants, one flat name→float table
_kv_morale ────────────────── GLOBAL morale rules, same shape (69 rows)
_kv_fatigue ───────────────── GLOBAL fatigue rules, same shape (36 rows)
groupformations.bin ───────── ARMY-level formations as data, per-faction lists
battle_personalities ──────── per-character-type battle behavior/outfit binding
campaign_ai_personalities / _managers / _behaviour_junctions ── campaign AI as data
cdir_unit_balances / _qualities ── what the AI RECRUITS (composition ratios) as data
animations\battleconfiguration\*_fragment.txt ── animation sets as plain-text data
```

Three structural principles fall out:

1. **Body vs skill vs weapon are different tables.** `battle_entities` (mass/speed of "a man on a horse") is shared; `unit_stats_land` (how well *this regiment* fights) references it; the weapon chain (`gun_types→projectiles`) is referenced by name. Khartum reuses `euroline`, `man_musket`, `horse_light` across dozens of units and only writes new stats rows.
2. **Global constants are a named-key data table, not code.** All three kv tables are literally `(string_name, float)` rows. Every situational morale modifier, fatigue cost, and combat divisor has a *name*. That is why two mods can retune the entire feel of the game — same 69/36/97 knobs, different values (Section 3).
3. **Composition over inheritance via string keys.** A unit row says `drill_set_infantry_line`, `well_trained`, `socket_bayonet`, `flintlock` — capability comes from what you reference, not what you subclass.

---

## 3. kv_morale — the morale rulebook, three ways

The full 69-rule vocabulary (all extracted; every one is a knob modders tune):

- **Casualty rules, three time-scales**: `recent_casualties_penalty_{6,10,15,33,50}` (rolling window shock), `extended_casualties_penalty_{10..80}` (sustained attrition), `total_casualties_penalty_{20..90}` (battle-long), plus `recent_casualties_shock_threshold`.
- **Situational modifiers, one namespace**: `ume_concerned_*` (attacked_by_artillery, attacked_by_projectile, exhausted, flanks_exposed_single/multiple, general_dead, general_died_recently, general_fled_recently, horses_frightened, panic, surprised, tired, very_tired, unit_frightened, army_destruction) and `ume_encouraged_*` (flanks_secure, fortification, fortification_compromised, inspired, on_the_hill, column_formation).
- **State bands with hysteresis**: `ums_{broken,wavering,shaken,steady,confident,eager,impetuous}_threshold_lower/upper` — each state is an *overlapping band*, so a unit doesn't flicker at a boundary.
- **Directional shock**: `was_attacked_in_front/flank/rear`; **contagion**: `routing_unit_effect_distance_front/flank`, `fear_effect_range`; **timers**: `waver_base_timeout`, `broken_finish_base_timeout`, `charge_timeout`, `surprise_timeout`; **kills feed morale**: `blood_bonus_{5,7,12}`.

Key values, vanilla → Khartoum&Zulu → LME4, with the design intent:

| Rule | Vanilla | K&Z | LME4 | Why |
|---|---|---|---|---|
| morale_base | 0 | 5 | 1 | K&Z: everyone steadier baseline (colonial masses don't evaporate) |
| charge_bonus | 5 | **15** | 3 | K&Z: the charge IS the game (Zulu impis); LME: charges don't carry morale by themselves |
| broken_finish_base_timeout | 600 | **100** | **850** | K&Z: broken units leave fast → decisive breaks. LME: routs are long → rally/pursuit gameplay, longer battles |
| routing_unit_effect_dist front/flank | 75/30 | **100/60** | **25/6** | K&Z: chain-routs, whole hordes collapse. LME: a rout stays local — no domino army collapse |
| fear_effect_range | 50 | 80 | 30 | same axis: how contagious is panic |
| ume_concerned_panic | -50 | -50 | **-15** | LME refuses one-event instant collapse |
| ume_concerned_army_destruction | -20 | -20 | **-5** | LME: losing the army elsewhere doesn't auto-break you |
| was_attacked_in_rear | -5 | **-18** | -6 | K&Z: facing discipline is life-or-death vs. fast flankers |
| was_attacked_in_front | 0 | 0 | **-3** | LME: even frontal contact is frightening — melee is a commitment |
| extended_casualties_penalty_80 | -15 | -18 | **-40** | LME: attrition eventually breaks anyone → battles END |
| recent_casualties_shock_threshold | 20 | **9** | 15 | K&Z: a Martini-Henry volley shatters a charge NOW |
| ume_encouraged_column_formation | 5 | **23** | 5 | K&Z: mass = courage (wave attacks stay cohesive) |
| ums_impetuous_threshold_lower | 50 | **0** | 40 | **K&Z makes native troops impetuous at zero morale margin — uncontrolled charging as a FACTION PERSONALITY, done purely through a threshold value** |
| ums_eager band | 24–50 | 14–22 | 20–40 | who self-escalates, and when |
| waver_base_timeout | 40 | 40 | 10 | LME: wavering resolves quickly, one way or the other |

**The meta-lesson:** neither mod added a morale *feature*. Both built entirely different games — decisive colonial shock vs. long attritional line battles — from the same 69 named scalars. The rule *vocabulary* is the engine; values are the design.

---

## 4. kv_fatigue — activity costs + a threshold ladder

Structure: ~25 activity costs per tick (`walking, running, charging, combat, reloading, reloading_artillery, shooting, limbering, working, tight_formation, under_fire_small_arms, under_fire_artillery, idle*` — idle values negative = recovery, weather variants `idle_rain/idle_snow`), terrain multipliers (`gradient_shallow/steep/very_steep` + movement multipliers), and a state ladder (`threshold_fresh/active/winded/tired/very_tired/exhausted/max`). One trait hook: `fatigue_resistant_delta`.

| Rule | Vanilla | K&Z | LME4 | Lesson |
|---|---|---|---|---|
| charging | 15 | **-1** | **28** | K&Z: charging *recovers* fatigue → endless Zulu waves. LME: a charge is a spent card. Same knob, opposite games |
| combat | 10 | **30** | 25 | Both mods: melee is exhausting → fights resolve by exhaustion, rotation matters |
| idle | -8 | **-15** | -10 | Faster recovery rewards pulling units out of line |
| running_cavalry | 0 | 4 | 6 | Vanilla free cavalry sprint = cavalry spam; both mods tax it |
| threshold_exhausted/max | 21600/28800 | same | **32000/36000** | LME stretches the endurance curve to match longer battles |

BP already drains stamina by armor weight (`get_armor_fatigue_multiplier`) — but the *activity-cost table + threshold-ladder* shape is the generalization: cost-per-state instead of scattered multipliers.

---

## 5. kv_rules — global combat constants (97 rows)

Vocabulary: armour/defence divisors split by damage class (`armour_melee_penetrating/piercing_divisor`, `defense_missile_*`), **directional melee weights** (`factor_attackdir_front/flankleft/flankright/rear`), matchup bonuses (`hnbonus_bayonet`, `hnbonus_melee_cavalry_v_infantry`, `_v_squareinfantry`), ranged model (`missile_distance_for_half_chance_hit`, `attackpower_long/extreme_range_multiplier`, `projectile_damage_distance_multiplier`, `projectile_calibration_target_area` per weapon family), **cover as a factor table** (`missile_cover_factor_none/slight/some/good/excellent`), misfire per lock type, firing-drill reload modifiers, melee shock physics (`melee_xholds_knockback/knockdown/stepback_0..4` keyed off `melee_hn_to_xholds_*` bands), fatigue/experience leverage in melee (`relative_melee_fatigue_multiplier`, `relative_melee_experience_multiplier`), height (`melee_height_delta_*`).

| Rule | Vanilla | K&Z | LME4 | Lesson |
|---|---|---|---|---|
| factor_attackdir F/L/R/Rear | 0/8/8/18 | 10/10/10/10 | **6/11/11/16** | Facing bonus in MELEE resolution, separate from the morale facing penalty. K&Z flattened it (mobs swirl); LME kept a graded wheel |
| hnbonus_melee_cavalry_v_infantry | 15 | 3 | **14** | LME: cavalry charge devastating; K&Z nerfed cav (wrong era) |
| hnbonus_melee_cavalry_v_squareinfantry | -25 | -3 | **-18** | The square actually works — counterplay as one scalar |
| missile_distance_for_half_chance_hit | 50 | 50 | **40** | + attackpower long/extreme 0.65/0.3 → 0.83/0.67: LME's famous "muskets weak far, murderous close" is THREE numbers |
| projectile_damage_distance_multiplier | 20 | 45 | 60 | ditto |
| misfire_musket_flintlock | 0 | 0.05 | **0.2** | LME: 1 in 5 shots fail — chaos and smoke as a knob |
| missile_cover_factor_* | all 0 | **0/1/3/5/8** | all 0 | K&Z switched ON the dormant cover system by filling a table — a whole feature activated by data |
| firing_drill_*_reload_modifier | (set) | 50–100 | **all 0** | LME deleted drill bonuses (equalize), K&Z leaned on them |
| melee_xholds knockback/down | (set) | **all 0** | kept + tuned | K&Z killed knockdown physics (mass melee readability); LME kept the spectacle |

---

## 6. groupformations.bin — army formations as data, per faction

Not unit formations — **whole-army deployment/battle layouts**, shipped as one data file both mods replaced:

- **Vanilla/K&Z (31 entries):** `Single Line Standard`, `Double Line Standard/Screened`, `Triple Line Standard / Integrated Artillery / Grand Battery`, `Column Infantry Vanguard`, `Ambush Column`, `Single Line Cavalry Left/Right Flank`, plus **culture-scoped sets** (`Middle Eastern Mixed/Cav Heavy/Line Inf`) tagged with the faction lists that may use them (`egy_bedouin`, `egy_mamelukes`, `ottomans`…), plus naval lines/crescents/screens.
- **LME4 (115 entries):** every playable faction name appears as a scoping list, and the modder ("THK") ADDED named AI doctrines: `THK French Ordre Mixte`, `THK French Assualt Columns`, `THK French Engagement Line and Flanking Column`, `THK Russian Arty Defence/Offense`, `THK EFFECTIVE COLUMN`, `THK Quintrix`, `THK Double line Screened`, plus `Single Line Standard AI/AI 2/AI 3` variants.

Inside each entry (community-documented format): slot lattice (relative positions/spacings), unit-category fill rules per slot (line infantry here, guns there, cavalry on wings), an AI purpose flag and a priority weight. **The much-praised "LME4 AI" is substantially this file**: the AI picks a formation entry by faction + priority and fills slots by unit category. National battle doctrine (French columns vs. Russian gun lines) is authored data, zero AI code.

---

## 7. Campaign AI as data (LME4 only)

LME4 overrides `campaign_ai_personalities` (rows: `default`, `eur_france`, `spa_spender`), `campaign_ai_managers` (10 rows, **per campaign-context**: `nap_eur_france`, `nap_eur_maintainance`, `nap_spa_full`…), `campaign_ai_manager_behaviour_junctions`, `campaign_ai_personality_junctions`, and the **campaign director recruitment tables** `cdir_unit_balances / cdir_unit_qualities / cdir_unit_balance_group_qualities / cdir_configs`. Structure: personality → junction table → weighted behaviours; army composition the AI recruits = category-ratio rows. LME also treats **diplomacy attitudes as tables** (`diplomatic_relations_attitudes/_government_type/_religion`). Everything a campaign AI "wants" is rows, per faction, per era-context — relevant the day BP's campaign layer needs an AI.

---

## 8. Design lessons stated as: NTW default → mod change → BP lesson

1. **Lethality-at-range down, up close** (LME): accuracy falloff knobs → volleys traded at range don't decide; closing does → *BP: put range-falloff scalars in weapon data, tune so first volley isn't the battle.*
2. **Battles lengthened via morale, not HP** (LME): softer panic/army-destruction, harsher long-attrition penalties, long rout timeout, tiny contagion radii → *the lever for battle length is the morale rulebook and rout contagion, not damage numbers.*
3. **Faction personality via thresholds, not code** (K&Z): `ums_impetuous_threshold_lower 50→0` makes native infantry self-charging → *BP's `Personality.IMPETUOUS` is a hardcoded enum branch; NTW does it with a per-faction morale band. A faction morale-profile table gets Caleb's races (frenzied greenskins, unbreakable undead) for free.*
4. **Counterplay is one scalar** (both): square-vs-cavalry, bayonet bonus, cover factors → *every rock-paper-scissors edge should be a named number in a table someone can find.*
5. **A dormant system switched on by data** (K&Z cover factors 0→1/3/5/8) → *ship systems with neutral values; activating them later is a data patch.*
6. **Army doctrine as formation data** (LME THK entries) → *AI "intelligence" players actually feel = better authored layouts, chosen per faction.*
7. **Same knobs, two games** (all of Sections 3–5) → *the vocabulary of named rules is the real engineering artifact; balance is content.*
8. **Charge economics define an era** (charging fatigue -1 vs 28) → *one activity-cost row separates wave-attack gameplay from commit-carefully gameplay. BP's era seam (fantasy hordes vs disciplined lines) can live in data.*

---

## 9. Where BP stands today (read against this)

- `battle_system\data\regiment_data.gd` — one Resource carrying identity + body (speeds/mass/turn) + skill (attack/defense/WS/BS) + morale + psychology + display. Fine at current scale; the NTW split worth stealing is **body vs skill**: speeds/mass/turn_rate duplicated across every .tres that shares a chassis (all human infantry) is drift waiting to happen — an `entity` sub-resource shared by reference kills it.
- `morale_constants.gd` + `casualty_tracker.gd` + live constants in `combat_manager.gd`/`melee_resolver.gd` — BP already HAS the NTW morale ideas (rolling window = `recent_casualties`, event magnitudes = `ume_*`, states = `ums_*` bands, elite delay). But they're `const` in four files, and **`battle_constants.gd` is a documented corpse whose values diverged 17x from the live game**. That file is the proof of what happens without a single named-rule table: NTW's kv pattern (one `battle_rules.tres`/JSON of name→float, everything reads it) is the direct cure, and makes A/B feel-tuning (a "K&Z profile" vs an "LME profile") a file swap.
- `ai\data\ai_personality.gd` — already a Resource with the right axes (aggression, pursuit, opportunism…) + difficulty. Missing only: **per-faction authored .tres presets** (greenskin vs empire vs undead) instead of code presets easy/medium/hard.
- `data\formations\*.tres` + `formation_profile.gd` — unit-level formations already data-driven (good; matches NTW). Missing the **army level**: GeneralAI plays are code (`ai\general\plays\`); NTW says deployment layouts + slot fill rules + per-faction availability + priority weight should be authored data the plays consume.
- `casualty_tracker.gd` thresholds (15/50/75) are const — belong in the same rule table.

---

## 10. APPLY — prioritized

1. **BattleRules table (kv_rules+kv_morale+kv_fatigue pattern).** One Resource/JSON: `rule_name → float` covering the scattered morale/combat/fatigue constants; systems fetch by name at load. Delete/redirect `battle_constants.gd` as part of it (kills the documented three-copies drift). Start by mechanically hoisting `morale_constants.gd` + `casualty_tracker` thresholds + the live `combat_manager`/`melee_resolver` numbers. **Effort: 1–2 days** (hoist + fetch shim), payoff immediately: tunable without recompi​le, printable as one balance sheet, era/difficulty profiles become file swaps.
2. **Faction morale profile** (the K&Z impetuous trick): per-faction overlay on BattleRules — state-band offsets, contagion radius, rout timeout. Replaces per-regiment `Personality` enum branches with data; gives frenzied/unbreakable races cleanly. **Effort: 1 day** on top of #1.
3. **Per-faction AIPersonality .tres presets** + choose by faction at battle start (the plumbing in `commander_ai.gd` already resolves general→personality). **Effort: half a day.**
4. **Army formation table** (groupformations): a Resource with slot lattice + unit-category fill rules + faction whitelist + priority; GeneralAI deployment and 2–3 plays select from it. This is the single highest "AI feels smarter" lever per LME's reputation. **Effort: 3–5 days** (data format + fill solver + deployment integration).
5. **Body/entity split in RegimentData**: shared `EntityProfile` sub-resource (walk/run/charge speeds, mass, turn_rate, is_large) referenced by regiments. **Effort: 1 day + .tres migration script** (mirror `tools/migrate_taxonomy.gd`).
6. **Cover-factor ladder** (none/slight/some/good/excellent as rule-table entries, even if all 0 today): reserves the terrain-cover system as a data activation later. **Effort: hours** once #1 exists.
7. **Later / campaign layer**: cdir-style recruitment weights per AI faction, diplomacy attitude tables. Note for when the campaign exists; zero battle-side work now.

Sources: pack binary inspection as above; mod background: [ModDB — Khartum & Zulu](https://www.moddb.com/mods/the-khartum-and-zulu-mod), [TWC Wiki — Khartum & Zulu](https://wiki.twcenter.net/index.php?title=The_Khartum_and_Zulu_Mod), [ModDB — LME4](https://www.moddb.com/games/napoleon-total-war/downloads/la-montee-de-lempire-lme4), [TWC Wiki — La montée de l'Empire](https://wiki.twcenter.net/index.php?title=La_mont%C3%A9e_de_l%27Empire).
