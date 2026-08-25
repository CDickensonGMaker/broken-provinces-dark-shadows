# SYSTEMS-DESIGNER — Stat Lines for the Four Non-Human Rosters (2026-08-24)

Read: briefing.md, regiment_data.gd, unit_type.gd, all 65 `.tres`, melee_resolver.gd, morale_system.gd,
unit_morale.gd, regiment.gd, charge_system.gd, stamina_system.gd, ranged_resolver.gd, unit_catalog.gd,
undead_ladder.py, horde_tier_ladder.py, lizard_ladder.py, tegnar_tier_manifest.json.

---

## 1. WHAT THE ENGINE ACTUALLY CONSUMES (field liveness audit)

| Field | Status | Where / how |
|---|---|---|
| weapon_skill | **LIVE, dominant** | To-hit is a THRESHOLD table on att_WS − def_WS: ≥+4 / ≥+1 / 0 / −1..−3 / ≤−4 bands (melee_resolver:111). One point can drop a whole band. WS is both sword-arm AND parry. |
| strength vs defense | **LIVE, band-based** | To-wound on S − D: ≥+3 / ≥+1 / 0 / −1..−2 / ≤−3. **S3 vs D10 and S6 vs D10 are the SAME band** — small S bumps do nothing against line defense; S only bites when it closes to D−2. |
| armor | **LIVE ×2** | Save ≈ 3.3%/pt (10→33%, 15→50%); AND fatigue bands: 0–3 light 1.0×, 4–7 medium 1.25×, **8+ heavy 1.5×** stamina drain. Armor is not free. |
| charge_bonus | LIVE | Half to WS, half to S on charge tick. |
| mass | LIVE | Charge impact = mass × charge_speed × 2 (regiment.gd:2247); mass_ratio in charge_system:98. |
| kills_per_wound | LIVE | >1 = "special" en-masse killer (his doctrine: regulars stay 1). |
| discipline | LIVE | Disengage roll (disc+d10 vs enemy WS+d10, regiment.gd:1035) and rally_ability. |
| morale_save | LIVE, deterministic at 10 | d10 roll < save → morale damage HALVED. save 10 = always halves. |
| base_morale | **DEAD in battle** | regiment.gd:226 — everyone starts at 100; cap comes from campaign meta. Only campaign UI / merc shop read it. Author it honestly anyway. |
| attack | **NOT in the melee dice** | AI strength estimate, threat score (attack/20), HUD hover only. Still must be authored — it steers the AI. |
| personality | LIVE | FANATIC: can_rout()=false, **+10% att-WS, −20% def-WS**. DISCIPLINED: −25% morale damage, no pursuit. IMPETUOUS: ±10%. |
| fear/terror/immune/stubborn/frenzied/hates | LIVE | combat_manager:2234 (immune OR frenzied blocks fear/terror), −8/−20 morale on engage; stubborn kills flank/rear morale events; frenzied +1 att winning, must charge; hates = re-roll misses. |
| aura_* | LIVE but **globally switched off** | morale tick, cascade resistance, casualty threshold, AND battle_manager:281 finds "the general" via has_aura. **Every general in the game ships has_aura=false → no faction has a findable general, no aura ever fires.** Bug class, all five factions. |
| equipment_tier / cap | **Schema only** | Zero consumers in code today. The −1-fails gate is a campaign-side promise; ship explicit values everywhere so the gate lands on clean data. |
| bloc | Campaign-side, human-only | "" for all four factions here. |
| anti_cavalry, is_large | LIVE | matchup_calculator; ammo_selector (large targets eat ball). |

**"Crumble" today, measured on skelwar:** base_morale 100 = dead; morale_save 10 = every morale hit
permanently halved; personality FANATIC = UnitMorale never routs or shatters it (can_rout gates both,
unit_morale:449/453/464/623). Net: skeletons fight at 0 morale forever with **zero consequence** and a
+10% attack bonus. That is "cannot lose heart", not "crumble" — and the FANATIC attack bonus is
backwards for shamblers. Fix in §6.

---

## 2. MEASURED HUMAN BASELINE (the 8/19 calibrated population)

| Band | Exemplar | WS | Def | S | Armor | Men | Save | Disc | Speeds w/r/c | CB | Mass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t1 levy | peasant | 6 | 6 | 3 | 0 | 40 | 6 | 6 | 1.75/2.0/3.5 | 4 | 1.0 |
| t1–t2 line | avengers/empsword/halberdiers | 9–12 | 10–11 | 3–4 | 2–5 | 36–40 | 5 | 9–11 | 1.75/2.0/3.5 | 6–8 | 1.0 |
| t2 heavy | hammers | 11 | 14 | 3 | 7 | 36 | 4 | 11 | 1.75/2.0/3.5 | 6 | 1.0 |
| t3 | grtsword/vale9th | 13 | 11–14 | 3–4 | 6 | 24–40 | 4 | 12–16 | 1.6–1.75/2.0/3.2–3.5 | 8–10 | 1.0 |
| t4 elite | carlgrd/bodygrd | 14–15 | 13–17 | 3–4 | 8–11 | 20–24 | 3 | 15–16 | 1.4–1.5/1.9–2.0/2.8–3.0 | 6–10 | 1.0 |
| cav line | keelers/brdhrs | 11–12 | 9–10 | 3–4 | 3–5 | 16 | 4–6 | 10 | 3.3/4.0/6.0 | 14–16 | 2.0–2.2 |
| cav shock | knights t4 | 15 | 16 | 4 | 12 | 12 | 3 | 16 | 2.5/4.0/6.0 | 20 | 2.5 |
| ranged | xbow/matchlock/mercxbow | 7–10 | 7–10 | BS 13–16 | 3–6 | 24–30 | 4–5 | 9–15 | 1.5/1.8/3.0 | 4 | 1.0 |
| ranged ammo | — | — | — | — | — | — | — | — | **12–20 shots**, range 75–90 | — | — |
| artillery | grtcanon/mortar | 6 | 6 | BS 14–16 | 2 | 12–18 | 6 | 8–10 | 0.6–0.75/... | 0 | 1.0 |
| general | human_general | 25 | 22 | 5 | 12 | 1 | 2 | 18 | 2.5/4.0/6.0 | 12 | 3.5 |

Human equipment→armor gradient (measured): roughly **+2 armor and +1 defense per tier**; t4/t5 = armor 8–12.
Every number below is placed against this table, not against feel.

---

## 3. PROPOSED STAT LINES

Column key: `Type | A(tk) D(ef) WS BS S Ar | Men | Mor/Sv | walk/run/charge (cb, csd) | Mass Turn | WC ammo@range | tier/cap | flags`.
All four factions: `bloc=""`, `kills_per_wound=1` except monsters (his doctrine). All rows ship explicit tier/cap — no −1 anywhere.
Fields not listed keep schema defaults. `current_soldiers=max_soldiers`, `current_ammo=max_ammo`.

### 3a. UNDEAD (faction "undead", race "undead") — *don't rout, crumble*

Identity in numbers: **immune_to_psychology=true** (the field's own doc comment names Undead; today it is false
on every undead file), **personality DEATHLESS** (new, §6 — no rout, no stat mods; until it lands, FANATIC with
WS authored −1/+2 to pre-compensate its +10/−20%), **crumbles=true** (new, §6), morale_save 8–10 as the
crumble-resistance lever, low WS (they fight badly, they just don't leave), slow speeds, armor ≤7 (rust never
reaches the heavy fatigue band — bones don't tire, but until fatigue-immunity exists don't tax them).

| id | Type | A D WS BS S Ar | Men | Mor/Sv | Speeds (cb, csd) | Mass Turn | WC | tier/cap | flags |
|---|---|---|---|---|---|---|---|---|---|
| bandit → **repurpose "Risen chaff"** | INF | 5 8 5 0 3 1 | 40 | 100/6 | 1.4/1.8/2.8 (1, 10) | 1.0 3.0 | — | t1/1 | immune, DEATHLESS, crumbles |
| skelwar (line, Risen→Barrow-Sworn skins) | INF | 8 10 7 0 3 3 | 40 | 100/8 | 1.5/1.9/3.0 (2, 15) | 1.0 3.0 | — | t1/3 | immune, DEATHLESS, crumbles |
| barrowward (Barrow Warden) | INF | 12 12 10 0 4 6 | 24 | 100/10 | 1.5/1.9/3.0 (4, 12) | 1.0 3.0 | — | t3/3 | immune, DEATHLESS, crumbles, **causes_fear**, is_elite |
| gravearch | RANGED | 5 8 5 **10** 3 3 | 32 | 100/8 | 1.5/1.9/2.8 (1, 10) | 1.0 3.0 | BOW **24**@70 | t1/2 | immune, DEATHLESS, crumbles |
| graveknight (skeleton horse + rotted tack) | CAV | 14 11 10 0 4 6 | 12 | 100/10 | 2.5/3.6/5.5 (14, 20) | **2.2** 2.0 | — | t2/3 | immune, DEATHLESS, crumbles, causes_fear |
| **NEW** necraide (D2 musket substitute, "Necromancer's Aides") | RANGED | 7 8 6 **13** 4 2 | 18 | 100/8 | 1.5/1.8/2.8 (2, 10) | 1.0 3.0 | **MAGIC_MISSILE(10)** 12@75, reload_override ≈ matchlock cadence | t1/2 | immune, DEATHLESS, crumbles |
| **NEW** vespera (capped t2 by ideology) | GENERAL | 18 14 18 0 5 4 | 1 | 100/8 | 2.4/3.4/5.0 (10, 15) | 1.5 3.0 | — | **t2/2** | immune, DEATHLESS, crumbles=false (heroes exempt), has_aura r20 +4 |
| undead_general (Deathless Lord) | GENERAL | 24 20 22 0 8 8 | 1 | 100/10 | 2.4/4.2/6.0 (18, 22) | 3.0 2.0 | — | t3/3 | immune, DEATHLESS, **causes_terror**, **has_aura=TRUE** r30 +6 |

Rationale vs baseline: line WS 7 vs human t2 WS 12 = −5 → both to-hit directions sit in the extreme bands
(they miss, they get hit). 40 bodies + never-rout + save-8 halving = the tarpit that loses the ledger but
holds the ground until it crumbles. Bow BS 10 vs human 13–16: dead archers are worse shots. Cavalry mass 2.2
(bone horse < barded destrier 2.5). Tier→armor: t1=3, t2=5, t3=6 — rusted gear underperforms the human +2/tier
(the rust register in undead_ladder.py deepens DOWN the ladder; armor follows).

### 3b. ORC & GOBLIN HORDE (faction "horde") — *inversion encoded: goblin armor/def = orc +2 at same tier; orcs carry attack + strength*

| id | Type | A D WS BS S Ar | Men | Mor/Sv | Speeds (cb, csd) | Mass Turn | WC | tier/cap | flags |
|---|---|---|---|---|---|---|---|---|---|
| gloamgob (gob line t1, race goblin) | INF | 8 8 8 0 3 **3** | 40 | 55/4 | 1.6/2.4/3.2 (2, 10) | 1.0 3.0 | — | t1/5 | disc 7 |
| orc_reavers (orc line t2, race orc) | INF | 13 9 11 0 **5** **2** | 32 | 70/5 | 1.7/2.1/3.4 (8, 15) | 1.0 3.0 | — | t2/5 | disc 8 |
| bruisers (orc t3) | INF | 16 10 13 0 **6** 4 | 24 | 78/5 | 1.6/2.0/3.2 (10, 12) | 1.0 3.0 | — | t3/5 | **is_frenzied** (must charge; note: frenzy also blocks fear — accepted, they're too angry) |
| ironback (orc t4 elite) | INF | 18 12 14 0 6 **6** | 20 | 85/6 | 1.5/1.9/3.0 (10, 12) | 1.0 3.0 | — | t4/5 | is_elite, **is_stubborn**, disc 12 |
| **NEW** gobguard (Chief's Guard t4, race goblin — the inversion showcase) | INF | 10 **14** 9 0 3 **8** | 24 | 70/4 | 1.6/2.4/3.2 (4, 10) | 1.0 3.0 | — | t4/5 | disc 8. Better-armoured than ironback (8 vs 6, def 14 vs 12), far worse fighter (WS 9 vs 14, S3 vs 6). Approved knowingly. |
| tuskbow (orc archers) | RANGED | 7 7 7 **11** 4 **1** | 24 | 55/4 | 1.5/1.8/3.0 (2, 15) | 1.0 3.0 | BOW **24**@75 | t1/3 | orc gear doesn't fit: armor 1 vs gobarch 3 |
| gobarch (gob archers) | RANGED | 5 6 5 **11** 3 **3** | 32 | 45/3 | 1.6/2.0/3.2 (0, 15) | 1.0 3.0 | BOW **24**@70 | t1/3 | dwarf mail on a goblin fits |
| wolfride (gob wolf cav — model queued, keep) | CAV | 13 8 11 0 4 3 | **16** | 70/4 | 3.4/4.1/6.2 (12, 18) | **1.8** 3.0 | — | t2/3 | wolves faster + lighter than horses |
| tusker (orc boar cav — model deferred, **keep with stats**) | CAV | 16 10 12 0 6 4 | 12 | 70/5 | 2.9/3.5/5.5 (16, 15) | **3.0** 2.0 | — | t3/4 | boars are dense; cb 16 |
| stonehurler (D2 substitute — **goblin-crewed by decree**) | ART | 6 6 5 **13** 8 2 | 10 | 45/3 | 0.75/1.0/1.5 (0, 5) | 1.0 3.0 | MORTAR **10**@**150** | t2/3 | race → **"goblin"** (was orc); ammo 48→10, range 200→150 (must not outrange the crown mortar's 165) |
| gobsham (goblin shaman hero) | GENERAL | 14 12 14 **14** 4 2 | 1 | 90/9 | 2.2/2.6/4.0 (10, 15) | 1.0 3.0 | **MAGIC_MISSILE(10)** 10@60 | t2/2 | has_aura r20 +4 (it's a shaman — give it the ranged class it lacks) |
| ashgar (**FIX: was INFANTRY 10/10/10 clone**) | **GENERAL** | 26 17 20 0 8 9 | 1 | 100/4 | 2.2/3.8/5.5 (20, 18) | 3.5 1.8 | — | t5/5 | IMPETUOUS, causes_fear, **has_aura=TRUE** r25 +5, hero_trait IMPATIENT |
| horde_general (Warchief) | GENERAL | 28 18 22 0 8 10 | 1 | 100/3 | 2.2/3.8/5.5 (22, 18) | 4.0 1.8 | — | t5/5 | IMPETUOUS ✓ (keep), causes_fear, **has_aura=TRUE** r28 +6 |
| troll / giant / wyvern (**keep with stats, model-deferred**) | MONSTER | keep current dice | — | — | — | — | — | **t1/1** | race → "troll"/"giant"/"wyvern" (was "horde"); **causes_fear=true all three, causes_terror=true on giant**; kills_per_wound stays 3/4/3 |
| cavehop (squig alias), fanatic | — | — | — | — | — | — | — | — | **PARK in _unused/**: both are 10/10/10 never-designed clones AND GW concepts (squig, ball-and-chain fanatic); no model rung fields them |

Rationale: orc S5–6 matters exactly where it should — vs goblin/levy defense 6–8 it climbs a wound band; vs
human line D10–11 it stays in the same band as S3 (the band table caps orc scariness against formed infantry —
that is the humans' identity defending). Goblin tier→armor: t1=3, t2=4, t3=6, t4=8, t5=10; orc: 1/2/4/6/8 —
always −2, matched by +2 goblin defense; orcs get it back in A, WS, S. Rung names (Pit-Risen…Warboss /
Delver…Chief's Guard) are the model ladder's placeholders — writer owns display names.

### 3c. LIZARDMEN (faction "lizardman", race "lizardman") — *"iron is a rank": armor ceiling = 7*

**Named ceiling: max lizard armor = 7, general included.** Human t4/t5 runs 8–12; 7 keeps every lizard below
that AND permanently out of the 8+ heavy-fatigue band — the balance statement doubles as a swamp-mobility
statement: no lizard ever pays the 1.5× stamina tax. Cold blood = DISCIPLINED personality (−25% morale
damage, holds formation, never pursues).

| id | Type | A D WS BS S Ar | Men | Mor/Sv | Speeds (cb, csd) | Mass Turn | WC | tier/cap | flags |
|---|---|---|---|---|---|---|---|---|---|
| misthunter (t1, zero-iron rung) | RANGED | 5 8 6 **12** 3 **1** | 30 | 55/6 | 1.6/2.4/3.2 (0, 15) | 1.0 3.0 | BOW **30**@75 | t1/3 | armor 4→1 (decree: fibre cord, bare torso) |
| dreadfen_spears (t2 line) | INF | 11 11 11 0 3 4 | 36 | 65/6 | 1.6/2.2/3.4 (6, 15) | 1.0 3.0 | — | t2/3 | anti_cavalry ✓, **DISCIPLINED**, disc 11 |
| sunscale (t3 elite) | INF | 15 14 13 0 5 **7** | 24 | 88/6 | 1.5/2.0/3.0 (6, 12) | 1.0 3.0 | — | t3/3 | armor 9→**7 (THE CEILING)**, is_elite, DISCIPLINED |
| **NEW** fendrake (quadruped monitor mount; replaces raptor_rider) | CAV | 15 10 12 0 5 4 | 12 | 70/6 | 2.8/3.4/5.2 (12, 15) | **2.8** 2.0 | — | t2/3 | causes_fear; low-slung lope < horse 6.0, but heavy — impact 2.8×5.2 ≈ keelers' 2.2×6.0 |
| lizard_general (Scale Lord) | GENERAL | 24 18 21 0 8 **7** | 1 | 100/3 | 2.2/3.8/5.5 (22, 18) | 3.5 1.8 | — | t3/3 | armor 10→7 (ceiling binds the lord too), IMPETUOUS→**DISCIPLINED** (cold-blooded), **has_aura=TRUE** r25 +5 |
| fen_behemoth (**keep with stats, model-deferred** — their D2 power pick) | MONSTER | keep 38/28/16, S16, Ar 7 ✓ | 12 | 90/4 | keep | 4.0 1.5 | — | **t1/1** | causes_fear ✓; kills_per_wound 3 ✓; race → "behemoth" |
| scaleguard | — | — | — | — | — | — | — | — | **PARK**: armor 8 violates the ceiling, no model rung, sunscale owns elite |
| fenrunner | — | — | — | — | — | — | — | — | **PARK**: no model rung, misthunter owns skirmish |
| raptor_rider | — | — | — | — | — | — | — | — | **PARK**: mount rejected 8/24, id is name-bearing and wrong twice |

### 3d. TEGNAR (faction "tegnar", race "tegnar") — *few, huge, fast; t3 is the ceiling; no plate; no firearms*

Computed speeds (decree: ×1.6256 rider armature vs human, stride-verified 1404.9 mm = 864.2 × 1.6256):
**foot** = human infantry 1.75/2.0/3.5 × 1.6256 = **2.84 / 3.25 / 5.69**; **horse** = human cav 3.3/4.0/6.0 ×
1.56 (withers factor) = **5.15 / 6.24 / 9.36**. The resize is pending his veto — **PARAMETERIZE via
`stride_scale` (§6), authoring human-baseline speeds + the factor, not baked products.** Numbers below are the
baked equivalents for reference. All Tegnar bodies: `is_large=true` (2.93 m — artillery correctly prefers
ball at them), armor caps at the medium band (no plate → never ≥8), soldiers-per-regiment LOW, kills_per_wound
stays 1 (they are regulars, not specials — his doctrine; their mass and stats carry the size, not en-masse kills).

| id (all NEW) | Type | A D WS BS S Ar | Men | Mor/Sv | Speeds (cb, csd) | Mass Turn | WC | tier/cap | flags |
|---|---|---|---|---|---|---|---|---|---|
| teghorde (foot line, "Outrider" rung) | INF | 13 11 12 0 **5** 2 | **16** | 75/5 | 2.84/3.25/5.69 (10, 12) | **2.0** 2.5 | — | t1/3 | is_large. Impact 2.0×5.69×2=22.8 ≈ light cavalry — a walking man that hits like a horse |
| tegsworn (elite foot, "Standard-Sworn") | INF | 16 13 14 0 **6** **6** | **12** | 88/4 | 2.84/3.25/5.69 (12, 12) | 2.2 2.5 | — | t3/3 | is_large, is_elite, **is_stubborn** (sworn to the standard), armor 6 = their lamellar ceiling |
| tegbow (horse archers — **flag: needs its own ruling**, Tegnar absent from the D2 decree; BOW is not a firearm and is the Genghis identity) | RANGED | 10 9 9 **13** 4 2 | 10 | 70/5 | 5.15/6.24/9.36 (6, 12) | 2.6 1.8 | BOW **30**@80 | t1/3 | is_large |
| teghorse (heavy horse, ×1.56 withers 2.24 m) | CAV | 17 12 14 0 6 5 | **8** | 85/5 | 5.15/6.24/9.36 (18, **12**) | **3.2** 1.5 | — | t2/3 | is_large, **causes_fear**. Impact 3.2×9.36×2 ≈ 60 vs knights' 30 — apex shock of the setting, deliberately; csd 12 (vs knights 20) cages the burst. Tradeoff named in §7. |
| tegnar_general (Khan) | GENERAL | 26 18 22 0 8 **7** | 1 | 100/3 | 5.15/6.24/9.36 (22, 15) | 4.0 1.5 | — | t3/3 | is_large, causes_fear, **has_aura=TRUE** r28 +6, no-plate armor 7 |

Tier→armor: t1=2, t2=4–5, t3=6–7. No t4/t5 exists for Tegnar model-side — cap 3 everywhere, and the −1 gate
means nobody can quietly hand them one later. Spelling: **Tegnar** (Caleb types "Tegner" — flagged, use Tegnar).

---

## 4. TYPING-BUG FIX LIST (same disease the humans had)

1. **ashgar**: hero filed as `unit_type=0` INFANTRY, default 10/10/10 stat-clone, file missing armor/speeds/mass/flags entirely. → GENERAL, full line in §3b.
2. **has_aura=false on every general in the game** (all five factions, human included): aura ticks, cascade resistance, casualty-threshold bonus AND battle_manager's general-finder (battle_manager.gd:281) are all dead. Human file is out of my scope — flagged to the Arbiter; the four non-human generals are fixed in §3.
3. **immune_to_psychology=false on all six undead files** — the field's own doc comment names Undead as its reason to exist.
4. Undead ship **personality=FANATIC** → +10% attack, −20% defense. Never-rout is right; the attack bonus is backwards for WS-7 shamblers. → DEATHLESS (§6) or pre-compensated WS.
5. **cavehop, fanatic**: 10/10/10 never-designed clones, GW concepts, no model rung → PARK.
6. **stonehurler**: race "orc" contra the goblin-crew decree; ammo 48 and range 200 out of family (crown mortar: 10 @ 165).
7. **Bow ammo 80–96** on gobarch/gravearch/tuskbow/misthunter vs the calibrated human 12–20 shots → 24–30 across the board.
8. **Armor-ceiling violations**: sunscale 9, scaleguard 8, lizard_general 10 — all break "iron is a rank" (ceiling 7).
9. misthunter armor 4 at the zero-iron t1 rung → 1.
10. **raptor_rider**: id itself is name-bearing and the mount was rejected → park, new id `fendrake`.
11. troll/giant/wyvern **race="horde"** (race is the hatred taxonomy — species, not faction) and **no fear/terror flags on any monster** except behemoth.
12. wolfride 20 men as cavalry (human cav 12–16) → 16.
13. bandit id statted as a barrowward-ish clone (12/12/12 S4 A6) with no model → repurpose as the Risen chaff row.
14. Default-grey `Color(0.5,0.5,0.5)` on tuskbow (+ human mtdrks/veyran/peasant/mrtwag) — the "never designed" tell; every §3 row gets its faction color.
15. Out-of-scope but observed: human mtdrks (Border Riders) is CAVALRY with infantry speeds 1.75/2.0/3.5 and mass 2.0 — flag to the Arbiter for the human roster's errata.

---

## 5. FACTION COLORS

| Faction | Current | Proposal | Why |
|---|---|---|---|
| undead | `Color(0.3,0.1,0.4)` purple — **BANNED** (VC tell); gravearch near-black | **Bone `Color(0.72, 0.69, 0.60)`** on all undead files | Matches the pale-bone models. Verdigris stays the ART accent only: as a faction color it collides with lizardman teal on the minimap. |
| horde | four different greens + near-black + default grey | **Rust-iron ochre `Color(0.55, 0.34, 0.14)`**, one value everywhere | Scavenged-dwarf-iron identity; green-as-flag is the GW greenskin tell. If the models keep green skin and writer objects, fallback moss-drab `Color(0.35, 0.42, 0.18)` — still one value. |
| lizardman | `Color(0.15, 0.55, 0.45)` teal, consistent | **Keep** | Fits fen/bitumen language, already consistent, no collision once undead leaves purple. |
| tegnar | none | **Oxblood `Color(0.45, 0.11, 0.09)`** | The decree restricts oxblood to cloak + standard — the faction color IS the standard. Bone-white is their rim accent, already spoken for by undead as a flag. |

Bone / ochre / teal / oxblood / human blue are five distinct hues at minimap size.

---

## 6. FIELDS TO ADD + ENGINE-GAPS (each with minimal mechanic + cost)

1. **`Personality.DEATHLESS`** — can_rout()=false, NO stat modifiers. regiment_data.gd only: 1 enum value + 2 match-arm no-ops (~4 lines). Kills bug #4 cleanly. Fallback if refused: keep FANATIC and author undead WS pre-compensated (att −1, def-relevant WS +2) — ugly, works today.
2. **`@export var crumbles: bool = false`** — ENGINE-GAP: *undead crumble does not exist.* Minimal mechanic: in `UnitMorale._check_unit_state()` where `can_unit_rout=false` currently blocks the rout branch, if `data.crumbles` and broken_ratio ≥ UNIT_ROUT_BROKEN_RATIO, inflict casualties instead of routing — 1 soldier per morale-check tick (0.5 s) per 25% broken above the threshold (constants into MoraleConstants). The regiment melts where it stands; the general's aura (morale bonus + cascade resistance) slows the melt, which makes killing the Deathless Lord the correct counterplay with **zero extra code**. Cost: 1 field + ~20 lines in one file + 2 constants.
3. **`@export var stride_scale: float = 1.0`** — Tegnar decree says speed must scale by the armature factor engine-side or they skate, and the resize is pending veto: author human-baseline speeds + `stride_scale=1.6256` (foot) / `1.56` (horse) and multiply the three speeds once in `Regiment._ready()` (3 lines). A veto changes one number per file instead of fifteen baked speeds.
4. **equipment_tier gate** — ENGINE-GAP: nothing consumes equipment_tier yet; the −1-fails contract only fires once the campaign gate exists. Not this council's build, but the decree should name the owner so five factions of clean tier data don't sit on a gate that never lands.
5. *(Optional, defer)* undead fatigue immunity — skeletons drain stamina like the living. Cheap flag later; §3a keeps all undead armor ≤7 so none pay the heavy tax meanwhile.
6. **No new fields needed for anything else** — fear/terror/stubborn/frenzied/hates, is_large, kills_per_wound, aura block, weapon overrides already express every ruled identity. Desertion is a human "paid"-bloc concern, out of scope here.

---

## 7. TRADEOFFS NAMED

- **Goblin inversion costs goblin lethality**: gobguard at def 14/armor 8 is a wall that cannot push — horde offense lives entirely in the orc rows and the player must combine them. Accepted knowingly per decree.
- **Lizard ceiling 7** means lizards lose straight attrition into human t4 steel; their compensation is DISCIPLINED morale economy + the behemoth power pick. If playtests show t3-vs-t4 collapse, the lever is morale_save, not armor.
- **Teghorse impact ≈ 2× knights** (60 vs 30) is deliberate villain-apex; caged by 8-man regiments, csd 12, turn 1.5 and a t3 gear ceiling. If it still deletes lines, cut mass 3.2→2.6 before touching decreed speed.
- **Bruiser frenzy blocks fear** (engine couples them at combat_manager:2234) — frenzied orcs cannot be terror-checked by the undead. Accepted: rage beats dread; barrowward fear still lands on every other horde row.
- **Crumble makes undead unable to give ground voluntarily** — no feigned retreats; they are the anvil faction by construction.
- Monsters kept-with-stats (troll/giant/wyvern/tusker/behemoth) carry zero model risk (they simply don't spawn until models land) but keep tuned kills_per_wound alive; parking them re-derives this later for nothing.
- base_morale is authored honestly on every row although battle ignores it — it is live in campaign UI; leaving it garbage would ship lies to the recruit screen.
