# DECREE — THE FOUR NON-HUMAN ROSTERS + THE UPGRADE LOOP GAME-SIDE (2026-08-24)

Arbiter's weave of `analysis/{game_designer,systems_designer,writer,devils_advocate}.md`,
debate in `discussion.md`, query in `briefing.md`. Companion law: `race_armor_decree_2026-08-24.md`
(art side) and `ROSTER_PLAN_2026-08-19.md` (humans — untouched by this decree except errata §E).
**Names are ADOPTED-BY-DEFAULT** (the human convention): work proceeds on them, every one is
Caleb's to overrule, ids stay name-agnostic so a rename is text-only.

Same-day rulings folded in: five factions in scope (his supersession of the EA cut) · retire +
archive the Warhammer sprites (EXECUTED — see §A) · **"make sure in the game theres a way to
upgrade your units so the tiered versions of units were making have a reason to appear"** (§B).

Sister study: `analysis/ntw_mod_study.md` — adopted as follow-up work orders (§F).

---

## I. STRUCTURAL IDENTITIES (one gimmick per faction, from the bible)

| faction | the faction-select sentence | bloc-field value |
|---|---|---|
| Undead | **the leash** — a funeral court's claimed dead; kill the leadership and they melt | `court` / `vespera` |
| Horde | **the inversion** — goblins in dwarf gear that fits, orc mercenaries paid in crates of gear that doesn't | `goblin` / `orc` |
| Lizardmen | **iron is a rank** — defense without armor; the ladder tops out lighter than everyone's | `mist` / `fen` / `sun` |
| Tegnar | **one people, all mounted** — few, huge, fast; t3 is the ceiling | `horde` (single) |

Lore adopted (writer §1–4, extensions flagged in review row): undead = **the Barrow Court's
Eastern Levy** (twenty kingless years of lapsed funeral rites; Grave-Clerks claim the unrited
dead); horde = **Skarrag's Under-Hold** (orcs are deep-road mercenaries paid in crates of
plunder — the provenance of the inversion); lizardmen = **the Fen Kingdoms** (Mistfen ·
Dreadfen · the Eelmark) enforcing fen-truces that died with the king; Tegnar = **the
Far-Ridden**, a reconnaissance in force (invasion stays `[OPEN]`). **Spelling: Tegnar**
(alias `"tegner"` added so Caleb's typing resolves).

**NEW LAW — VOCABULARY FENCES** (the naming twin of the armour separation table): Risen/Barrow/
Grave/Pall/Cortege/Gibbet = undead · Crate/Hold/Span/Forge/Pit/Delve = horde · Fen/Mist/Mere/
Weir/Scale/Sun- = lizardmen · Outrider/Tugan/Standard-/Far- = Tegnar · Crown/Provincial/Ninth/
Warden-of-office = human. No race musters with another's words.

**FEAR ECONOMY (one currency, spent sparingly):** fear = undead line (skelwar, barrowward,
gravearch), ALL Tegnar (stature), fen_behemoth, troll, tusker-on-charge no—tusker none; terror =
graveknight, undead_general, tegnar_general, giant-if-ever-revived. Humans, horde, lizard foot,
and Vespera's wing cause NOTHING. Frenzied orcs (bruisers) are immune to fear by engine coupling
— accepted: rage beats dread.

**FACTION COLORS (five distinct hues at minimap size):** human blue (stands) · undead **bone
`Color(0.72,0.69,0.60)`** (purple is banned and dies everywhere — see §A2) · horde **rust-ochre
`Color(0.55,0.34,0.14)`** (one value; green-as-flag is the GW tell) · lizard teal
`Color(0.15,0.55,0.45)` (keeps) · Tegnar **oxblood `Color(0.45,0.11,0.09)`** (the standard's
color IS the flag). Verdigris stays the undead ART accent only.

---

## II. THE ROSTERS
Column key: `A D WS BS S Ar | men | mor/save | walk/run/charge (cb,csd) | mass turn | ammo@range | tier/cap`.
Every row tagged **REAL** (model ships) / **IOU** (parts exist or queued — named trigger) / **PARK**.
All rows ship explicit tier/cap — **no −1 anywhere**. `bloc` per §I. `kills_per_wound=1` except monsters.

### II-a. UNDEAD — the Barrow Court's Eastern Levy (faction/race "undead")
All: `immune_to_psychology=true`, `personality=DEATHLESS` (§C1), `crumbles=true` (§C2, heroes
exempt), faction_color bone. Slowest army on the board, deliberately. Rust underperforms the
human +2-armor-per-tier.

| id | display (was) | type | A D WS BS S Ar | men | mor/sv | speeds (cb,csd) | mass turn | ammo | tier/cap | flags / tag |
|---|---|---|---|---|---|---|---|---|---|---|
| `bandit` | **Gibbet-Risen** (Gravebound Marauders) | INF | 5 8 5 0 3 1 | 40 | 100/6 | 1.4/1.8/2.8 (1,10) | 1.0 3.0 | — | t1/1 | chaff tarpit · REAL (skeleton t1 body) |
| `skelwar` | **Barrow-Sworn** (Skeleton Warriors) | INF | 8 10 7 0 3 3 | 40 | 100/8 | 1.5/1.9/3.0 (2,15) | 1.0 3.0 | — | t1/3 | causes_fear · REAL (t1 Risen / t2 Barrow-Sworn skins) |
| `barrowward` | **Pallbearers** (Barrow Wardens) | INF | 12 12 10 0 4 6 | 24 | 100/10 | 1.5/1.9/3.0 (4,12) | 1.0 3.0 | — | t3/3 | causes_fear, is_elite, is_stubborn · REAL |
| `gravearch` | **Barrow Bows** (Skeleton Archers) | RANGED | 5 8 5 10 3 3 | 32 | 100/8 | 1.5/1.9/2.8 (1,10) | 1.0 3.0 | BOW 24@70 | t1/2 | causes_fear · IOU (bow prop on built body; undead armory) |
| `graveknight` | **The Cortege** (Barrow Knights) | CAV | 14 11 10 0 4 6 | 12 | 100/10 | 2.5/3.6/5.5 (14,20) | 2.2 2.0 | — | t2/3 | causes_terror · IOU (skeleton horse + rotted tack BUILT; seat wave queued) |
| NEW `gravclerk` | **Grave-Clerk's Aides** | RANGED | 7 8 6 13 4 2 | 18 | 100/8 | 1.5/1.8/2.8 (2,10) | 1.0 3.0 | MAGIC_MISSILE 12@75 | t1/2 | the D2 musket substitute; secondary leash node · IOU (no model — decreed) |
| NEW `vespera_risen` | **Vespera's Freed** | INF | 7 9 6 0 3 2 | 40 | 100/7 | 1.5/1.9/3.0 (1,10) | 1.0 3.0 | — | t1/2 | NO fear, off-leash · REAL (built + b) |
| NEW `vespera_shrouded` | **The Shrouded** | INF | 8 12 7 0 3 4 | 32 | 100/8 | 1.5/1.9/3.0 (2,10) | 1.0 3.0 | — | **t2/2 — her ceiling, ruled** | NO fear, off-leash · REAL (built + b) |
| NEW `vespera` | **Vespera** | GENERAL | 18 14 18 0 5 4 | 1 | 100/8 | 2.4/3.4/5.0 (10,15) | 1.5 3.0 | — | t2/2 | crumbles=false, aura r20 +4, no fear · IOU (elite skin of built body) |
| `undead_general` | **The Grave Marshal** (Deathless Lord) | GENERAL | 24 20 22 0 8 8 | 1 | 100/10 | 2.4/4.2/6.0 (18,22) | 3.0 2.0 | — | t3/3 | causes_terror, **has_aura=TRUE r30 +6 — THE LEASH NODE**, crumbles=false · REAL (t3 kit) |

Ruled here: **revenant stays CUT** (his 8/18 ruling stands; the mesh stays fossiled). Vespera's
wing: off the leash (her units neither benefit from nor need the Marshal), capped t2, fields no
clerks — her ideology as data.

### II-b. HORDE — Skarrag's Under-Hold (faction "horde"; race "orc"/"goblin" per row)
Inversion law: **goblin armor+defense = orc +2 at every shared tier; orcs carry A/WS/S/charge.**
Goblin tier→armor 3/4/6/8/10; orc 1/2/4/6/8. faction_color rust-ochre everywhere.

| id | display (was) | type | A D WS BS S Ar | men | mor/sv | speeds (cb,csd) | mass turn | ammo | tier/cap | flags / tag |
|---|---|---|---|---|---|---|---|---|---|---|
| `gloamgob` | **Gloamwood Goblins** (keep) | INF | 8 8 8 0 3 3 | 40 | 55/4 | 1.6/2.4/3.2 (2,10) | 1.0 3.0 | — | t1/5 | disc 7, race goblin · REAL (goblin t1–t3) |
| `orc_reavers` | **Gate-Breakers** (Orc Reavers) | INF | 13 9 11 0 5 2 | 32 | 70/5 | 1.7/2.1/3.4 (8,15) | 1.0 3.0 | — | t2/5 | race orc · REAL (orc t1–t2) |
| `bruisers` | **Span-Holders** (Orc Bruisers) | INF | 16 10 13 0 6 4 | 24 | 78/5 | 1.6/2.0/3.2 (10,12) | 1.0 3.0 | — | t3/5 | **is_frenzied** (must charge; immune to fear by coupling — accepted) · REAL |
| `ironback` | **Forge-Hold Orcs** (Ironback Veterans) | INF | 18 12 14 0 6 6 | 20 | 85/6 | 1.5/1.9/3.0 (10,12) | 1.0 3.0 | — | t4/5 | is_elite, is_stubborn, disc 12 · REAL (orc t4–t5) |
| NEW `gobguard` | **Devourer's Guard** | INF | 10 14 9 0 3 8 | 24 | 70/4 | 1.6/2.4/3.2 (4,10) | 1.0 3.0 | — | t4/5 | THE INVERSION SHOWCASE: best armor in the horde at 0.70 scale; race goblin · REAL (goblin t4–t5) |
| `tuskbow` | **Sinew-Bows** (Tuskbow Archers) | RANGED | 7 7 7 11 4 1 | 24 | 55/4 | 1.5/1.8/3.0 (2,15) | 1.0 3.0 | BOW 24@75 | t1/3 | race orc; gear-doesn't-fit armor 1 · IOU (bow prop) |
| `gobarch` | **Hold Crossbows** (Goblin Archers) | RANGED | 5 6 5 11 3 3 | 32 | 45/3 | 1.6/2.0/3.2 (0,15) | 1.0 3.0 | 24@70 (CROSSBOW class if enum exists, else BOW) | t1/3 | race goblin; dwarf mail fits · IOU |
| `wolfride` | **Gloamwood Riders** (Wolf Riders — GW literal, dies) | CAV | 13 8 11 0 4 3 | 16 | 70/4 | 3.4/4.1/6.2 (12,18) | 1.8 3.0 | — | t2/3 | race goblin · IOU (wolf = ur-donor clone, queued) |
| `tusker` | **Tusker Riders** (keep) | CAV | 16 10 12 0 6 4 | 12 | 70/5 | 2.9/3.5/5.5 (16,15) | 3.0 2.0 | — | t3/4 | race orc · IOU (boar clone queued) |
| `stonehurler` | **Kazan Stone-Thrower** (Stone Hurler) | ART | 6 6 5 13 8 2 | 10 | 45/3 | 0.75/1.0/1.5 (0,5) | 1.0 3.0 | MORTAR 10@150 | t2/3 | **race goblin (D2 fix; was orc)**; must not outrange crown mortar (165) · IOU (crew built, engine not) |
| `gobsham` | **Stone-Speaker** (Goblin Shaman) | GENERAL | 14 12 14 14 4 2 | 1 | 90/9 | 2.2/2.6/4.0 (10,15) | 1.0 3.0 | MAGIC_MISSILE 10@60 | t2/2 | aura r20 +4; the soulstone hook (canon Q3 stays open) · IOU |
| `ashgar` | **Warchief Karsk** (Warchief Ashgar — Azhag chain, dies) | GENERAL | 26 17 20 0 8 9 | 1 | 100/4 | 2.2/3.8/5.5 (20,18) | 3.5 1.8 | — | t5/5 | REBUILT on current schema; IMPETUOUS, hero_trait IMPATIENT, aura r25 +5, causes_fear=false (horde causes none — his §5 exception removed: horde generals get NO fear) · REAL (orc t5 kit) |
| `horde_general` | **Skarrag's Fist** (Horde Warchief) | GENERAL | 28 18 22 0 8 10 | 1 | 100/3 | 2.2/3.8/5.5 (22,18) | 4.0 1.8 | — | t5/5 | IMPETUOUS, **has_aura=TRUE r28 +6** · REAL |
| `troll` | **Trolls** (keep) | MONSTER | keep dice | — | — | — | — | — | t1/1 | causes_fear=true, race "troll" (was "horde") · IOU (no model, canon hook: the lower caves) |
| `cavehop` `fanatic` `giant` `wyvern` | — | — | — | — | — | — | — | — | — | **PARK in `_unused/`** (squig identity banned · GW name+concept · no hook, troll owns the slot · Warboss-on-Wyvern slot). Aliases removed with them. Fanatic's revival identity, if ever: **Stone-Touched**. |

Rung names (model ladder captions): Pit-Risen→**Pit-Born** · Crate-Kit · Forge-Hold · Slab-Lord ·
**Warboss→Span-Lord** · Delver · Hold-Guard · **Chief's Guard→Devourer's Guard**.

### II-c. LIZARDMEN — the Fen Kingdoms (faction/race "lizardman")
**ARMOR CEILING = 7, the general included** (also keeps every lizard out of the 8+ heavy-fatigue
band — no lizard ever pays the 1.5× stamina tax). Cold blood = DISCIPLINED. faction_color teal.

| id | display (was) | type | A D WS BS S Ar | men | mor/sv | speeds (cb,csd) | mass turn | ammo | tier/cap | flags / tag |
|---|---|---|---|---|---|---|---|---|---|---|
| `misthunter` | **Mistfen Hunters** (keep) | RANGED | 5 8 6 12 3 1 | 30 | 55/6 | 1.6/2.4/3.2 (0,15) | 1.0 3.0 | BOW 30@75 | t1/3 | zero-iron rung (armor 4→1) · REAL |
| `dreadfen_spears` | **Dreadfen Spears** (keep) | INF | 11 11 11 0 3 4 | 36 | 65/6 | 1.6/2.2/3.4 (6,15) | 1.0 3.0 | — | t2/3 | anti_cavalry, DISCIPLINED, disc 11 · REAL |
| `scaleguard` | **Scaleback Guard** (keep) | INF | 9 14 10 0 3 3 | 32 | 65/6 | 1.6/2.2/3.4 (4,12) | 1.0 3.0 | — | t2/3 | THE REGISTER SHOWCASE: defense 14 / armor 3 (was 8 — ceiling errata); DISCIPLINED · IOU (reed pavise = one prop on built spearman body) |
| `sunscale` | **Sunscale Vanguard** (keep) | INF | 15 14 13 0 5 7 | 24 | 88/6 | 1.5/2.0/3.0 (6,12) | 1.0 3.0 | — | t3/3 | armor 9→**7 THE CEILING**; is_elite, DISCIPLINED · REAL |
| `raptor_rider` | **Fen-Drake Riders** (Raptor Riders) | CAV | 15 10 12 0 5 4 | 12 | 70/6 | 2.8/3.4/5.2 (12,15) | 2.8 2.0 | — | t2/3 | causes_fear; id KEPT by the name-agnostic law · IOU (fen-drake quadruped decreed, horse-clone queued) |
| `fen_behemoth` | **Fen Behemoth** (keep) | MONSTER | keep 38/28/16, S16, Ar7 | 12 | 90/4 | keep | 4.0 1.5 | — | t1/1 | causes_fear ✓, kills_per_wound 3 ✓, race "behemoth"; **their entire D2 power pick — first monster built** · IOU |
| `lizard_general` | **The Fen-King** (Scale Lord) | GENERAL | 24 18 21 0 8 7 | 1 | 100/3 | 2.2/3.8/5.5 (22,18) | 3.5 1.8 | — | t3/3 | armor 10→7 (the ceiling binds the king), IMPETUOUS→DISCIPLINED, **has_aura=TRUE r25 +5**; the waaagh grant REMOVED (typing bug) · REAL |
| `fenrunner` | — | — | — | — | — | — | — | — | — | **PARK** (no model rung; misthunter owns skirmish; revives via the gimmick if playtests want a flanker) |

What they lack, deliberately: firearms (decreed), ALL artillery, heavy armor, heavy shock
cavalry. The behemoth is a faction's whole artillery budget on one model — cost it that way.

### II-d. TEGNAR — the Far-Ridden (faction/race "tegnar"; ALL ids NEW)
All: `is_large=true` (2.93 m), armor never ≥8 (no plate — the fence), **t3 is the ceiling —
cap 3 everywhere**, causes_fear (stature), reduced headcount at premium cost, kills_per_wound=1
(regulars, not specials — his doctrine). **Speeds are authored at HUMAN BASELINE with
`stride_scale` = 1.6256 (foot) / 1.56 (mounted)** — the engine multiplies once (§C3); a resize
veto changes one number per file. Baked equivalents shown in ( ) for reference. faction_color
oxblood. No firearms, no artillery, no siege — a Tegnar player starves or storms.

| id (NEW) | display | type | A D WS BS S Ar | men | mor/sv | base speeds ×scale (cb,csd) | mass turn | ammo | tier/cap | flags / tag |
|---|---|---|---|---|---|---|---|---|---|---|
| `tegnar_outrider` | **Tegnar Outriders** | RANGED | 10 9 9 13 4 2 | 10 | 70/5 | 3.3/4.0/6.0 ×1.56 (≈5.15/6.24/9.36) (6,12) | 2.6 1.8 | BOW 30@80 | t1/3 | horse archers; feigned-flight harass · IOU (mounted wave queued) |
| `tegnar_tugan` | **Tugan Riders** (was Umen Rider) | CAV | 15 11 13 0 5 4 | 10 | 80/5 | 3.3/4.0/6.0 ×1.56 (14,15) | 2.8 1.6 | — | t2/3 | the line of the tugan, sabres · IOU (rider + horse BUILT, seat queued) |
| `tegnar_sworn` | **Standard-Sworn** (keep — now means the oath) | CAV | 17 12 14 0 6 6 | 8 | 88/4 | 3.3/4.0/6.0 ×1.56 (18,**12**) | **3.2** 1.5 | — | t3/3 | is_elite, is_stubborn, DISCIPLINED; apex shock of the setting (impact ≈2× knights — caged by 8 men, csd 12, turn 1.5) · IOU (t3 barding + horse-tail standard not built) |
| `tegnar_footband` | **The Foot-Band** | INF | 13 11 12 0 5 2 | 16 | 75/5 | 1.75/2.0/3.5 ×1.6256 (≈2.84/3.25/5.69) (10,12) | 2.0 2.5 | — | t1/2 | dismounted riders — the siege answer; a walking man that hits like light cavalry · **REAL (the one fieldable-now entry: t1–t3 foot bodies shipped tonight)** |
| `tegnar_general` | **The Far-Rider** | GENERAL | 26 18 22 0 8 7 | 1 | 100/3 | 3.3/4.0/6.0 ×1.56 (22,15) | 4.0 1.5 | — | t3/3 | causes_terror, DISCIPLINED, **has_aura=TRUE r28 +6** · IOU (t3 kit built; mount queued) |

Tegnar's own terms: the horse-tail standard = the **tug**; riders sworn to one standard = a
**tugan**; subject peoples = **the Kept**. ("Umen" is Forstchen's word and dies; alternate
"tumen" recorded for Caleb.)

---

## III. WORK ORDERS

### §A — THE SCRUB EXECUTION (game data; THIS session, one logical change)
1. **A1 — Decouple the retired atlases** (retirement already executed to
   `C:\Users\caleb\_reference\BP_RTS\retired_unit_sprites_2026-08-24\`): strip the atlas
   `ext_resource` + `sprite_atlas =` line from **all** regiment `.tres` (65 live + `_unused`).
   Without this the load chain is dead end-to-end (DA SEV-A1).
2. **A2 — Kill purple everywhere**: recolor per §I in every undead `.tres` (five files carry it,
   not two) AND re-key `BoneDropManager.is_undead_unit()` on `faction/race == "undead"`, never
   color (DA SEV-A2 — the gravearch fleshy-corpse bug proves it). Sweep the four other purple
   sites (quick_battle FACTION_COLORS, settlement/region renderers, map editor data).
3. **A3 — Rewrite the 26 kept non-human `.tres`** to the §II tables (names, stats, flags, tiers,
   colors, race fields) + **create 10 new** (`gravclerk`, `vespera`, `vespera_risen`,
   `vespera_shrouded`, `gobguard`, 5× tegnar). Full schema, no pre-schema fields, no −1 tiers.
4. **A4 — Park** `cavehop`, `fanatic`, `giant`, `wyvern`, `fenrunner` → `battle_system/data/
   regiments/_unused/` (fossil law; files moved, never deleted); remove their ALIASES rows and
   any contract/scene reference (repoint to nearest kept id).
5. **A5 — Registry sweep**: `UnitCatalog` ALIASES (+`"tegner": "tegnar"` faction alias where
   applicable) · GENERALS += tegnar → `tegnar_general` · quick_battle FACTION_NAMES/COLORS +=
   Tegnar/oxblood · `combat_debug_packet.FACTIONS` refresh (5 factions, current ids) ·
   `hatred_calculator.FACTION_TO_RACE` += tegnar · UNIT_COSTS recost from the §II stat formula
   (delete stale pins) · unit_zoo lists · `melee_duel_runner` paths · contracts prose scrub
   ("Big 'Uns", "Greenskin Warband").
6. **A6 — `waaagh.tres` dies**: new id/file `war_bellow.tres`, display "Devourer's Bellow",
   granted to `horde_general` + `ashgar` only; the lizard_general grant is REMOVED (bug).
7. **A7 — Fossil the landmine**: `tools/regiment_data_generator.py` → `tools/_unused/` with a
   header note (it regenerates Warhammer .tres from retired atlases; one accidental run undoes
   this decree).

### §B — REFIT v2: the upgrade loop game-side (Caleb's directive — the tiers must have a reason)
The existing `refit_panel.gd` is a pre-decree hack: +1 armor / **+1 attack** meta bonuses —
the attack branch violates the 8/19 law (equipment raises armor+defense ONLY) and nothing
touches `equipment_tier`. Rebuild:
1. Refit reads `equipment_tier` / `equipment_tier_cap`; **−1 anywhere = push_error — the
   FAIL-on-unset gate is finally born** (it has been a comment since 8/19).
2. One purchase = +1 tier, gated: **Blacksmith → t2, Armoury → t3, Plate Forge → t4; t5 is
   NEVER purchasable** (Lord-General-only, 8/19 law). Cost scales with tier.
3. Effect = **armor +2, defense +1 per tier** (the measured human gradient) — never attack,
   never WS. Veterancy keeps everything else (no compounding — the 8/19 law).
4. Bloc rules: `paid` bloc = no upgrades (fixed at hire) · crown born high · provincial is the
   customer. Faction caps enforce themselves through `equipment_tier_cap` (Vespera 2, lizard 3,
   Tegnar 3, horde 5) — one mechanism, five identities.
5. **The visual hook**: the refit stores the tier on the regiment's campaign data and the spawn
   path reserves atlas key `<unit_id>_t<tier>` — the turntable bridge renders one atlas per
   tier rung (the model ladders shipped tonight are exactly these rungs). Until the bridge
   lands, the tier shows on the card + stat sheet.
6. AI armies spawn at tier by campaign progression (early t1–t2, late t3+, faction-capped) —
   one table, so the player meets upgraded enemies too.

### §C — ENGINE (small, named, all in this decree's scope)
1. **`Personality.DEATHLESS`** — can_rout()=false, NO stat mods (~4 lines). Kills the
   accidental FANATIC +10%A/−20%D riding on every skeleton.
2. **`crumbles: bool`** on RegimentData + ~20 lines in `UnitMorale`: where can_rout blocks the
   rout branch, broken-threshold breaches convert to standing casualties per morale tick;
   the general's aura slows the melt for free → **decapitation is the counterplay, and battles
   against undead END** (DA's annihilation complaint answered). Constants in MoraleConstants.
3. **`stride_scale: float = 1.0`** on RegimentData + one multiply in `Regiment._ready()`
   (3 lines). Tegnar ship 1.6256 (foot) / 1.56 (mounted). Charge impact inherits the scaled
   speed deliberately (priced in §II-d; if teghorse deletes lines, cut mass before speed).
4. **has_aura=TRUE on every faction general** — currently false on ALL generals, all five
   factions: auras, cascade resistance, AND battle_manager's general-finder are dead game-wide.
   Includes `human_general` (errata §E).
5. Tegnar faction registration across the six hardcoded dicts (§A5) + a NON-RIP placeholder
   emblem/banner for theme_pack (flat oxblood + tug glyph placeholder; never rip art).

### §E — HUMAN ERRATA (out of the four-faction scope, in this decree by necessity)
`human_general` has_aura=true · `mtdrks` cavalry speeds/mass (still infantry-typed numbers) ·
atlas strip covers all human .tres (§A1) · UNIT_COSTS recost touches humans too.

### §F — NTW STUDY: adopted follow-ups (priority order, not tonight)
1. **BattleRules** single name→float table (kv_rules pattern) replacing constants scattered
   across 4 files — incl. retiring the diverged-17× dead copy in battle_constants.gd.
2. Per-faction **morale profiles** (rout-contagion radius, flank penalties) — the five
   identities above become tunable data.
3. Per-faction **AIPersonality .tres** (impetuous horde, disciplined lizard/Tegnar, deathless
   undead press).
4. **Army-formation data table** for GeneralAI (LME's lesson: doctrine as data — the biggest
   "AI feels smarter" lever).
5. Cover-factor ladder activation (K&Z's lesson: the dormant system was a data patch away).
6. **Orc war-cry YELL AUDIO** (queued 8/24 from Caleb's animation-personality direction: orc
   attack = plant + war-cry — the model side ships the animation, the yell is game-side audio).
   Pair with the race personality layers landing model-side (undead shamble, goblin hop).

---

## IV. RISK REGISTER (survives the scope supersession — named, not hidden)
* **The turntable/renderer bridge still does not exist.** Nothing in §II renders in-game; after
  today's retirement, units render as NOTHING until it lands. It is the single point of failure
  and is now urgent (the 64×128 cell also cannot hold a 2.93 m Tegnar at human px/m — D1 owns
  both). This decree ships five factions of correct DATA, not five shippable factions.
* Balance QA is now ~15 faction matchups / ~1,800 unit pairs; the duel-runner population lists
  are refreshed in §A5 but the ledger campaign itself is unscheduled.
* Campaign saves serialize stats by value — restats reach new recruits only; existing armies
  keep old stats (accepted; the one clean surface per DA).
* Tegnar mounted rows are IOUs on a mounted wave + fifth animation family that has zero mounted
  clips today.
* Region files carry a third faction taxonomy ("orcs"/"dwarves" own regions); Dreadfen the
  region is orc-owned while Dreadfen Spears muster from it. Flagged, not flipped — campaign-map
  semantics are their own session.
* theme_pack emblems/banners are re-labeled RIP ART — same legal class as the retired atlases,
  outside today's retirement order. Flagged for Caleb (§C5 replaces only the Tegnar slot).

## V. FOR CALEB — the review row (everything here is adopted-by-default and running; say the word to reverse any)
1. **Undead crumble** (never rout → melt when broken; kill the Grave Marshal to speed it).
   ~24 lines of engine. The alternative was routable undead or annihilation-only battles.
2. **Faction flag colors** — undead BONE (verdigris demoted to art accent; minimap collision
   with lizard teal), horde rust-ochre, Tegnar oxblood.
3. **The horde's best-armored regiment is goblin** (Devourer's Guard) — your art inversion,
   now in the stats.
4. **Tegnar bows adopted** (recurve ≠ firearm; the fence bans firearms). D2 never covered
   Tegnar — this is the council extending it.
5. **Names**: Pallbearers · Gibbet-Risen · Grave-Clerk's Aides · Gate-Breakers · Span-Holders ·
   Warchief Karsk (Ashgar dies — Azhag chain) · Stone-Speaker · The Fen-King · **Tugan Riders**
   ("Umen" is a Lost Regiment lift; alternate: "Tumen") · spelling **Tegnar** over "Tegner".
6. **Parked**: cavehop (squigs), fanatic (revival identity reserved: Stone-Touched), giant,
   wyvern, fenrunner. **Kept as IOUs**: troll, tusker, fen_behemoth (first monster to build),
   scaleguard's pavise, all mounted rows.
7. **Lore extensions** (three sentences of new canon): the Barrow Court claims the unrited
   dead of the kingless east · orcs are deep-road mercenaries paid in crates of dwarf plunder ·
   the Fen Kingdoms enforce fen-truces that died with the king. Your bible, your veto.
8. **Tegnar headcount 8–16 at premium cost** — small-elite as economy.
9. **Still rip-tainted and NOT covered by today's retirement**: theme_pack emblems/banners.
   Retire those too?
