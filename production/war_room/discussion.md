# THE DEBATE — Four Non-Human Rosters (2026-08-24)

Analyses: `analysis/game_designer.md` (GD) · `analysis/systems_designer.md` (SYS) ·
`analysis/writer.md` (WR) · `analysis/devils_advocate.md` (DA). Sister study:
`analysis/ntw_mod_study.md` (NTW).

## Where the council already agrees (no debate needed)
* One structural gimmick per faction, not a clone of the human blocs (GD; nobody contests).
* Undead identity = never rout, but CRUMBLE; leash counterplay; Vespera off-leash, t2 cap,
  no fear (GD design, SYS mechanism, DA names the engine gap — all three point at the same
  ~24-line UnitMorale change + `Personality.DEATHLESS` + `crumbles` flag).
* Horde inversion encoded in numbers: goblin armor/defense = orc +2 at every shared tier;
  orcs carry A/WS/S/charge (GD, SYS identical).
* Lizard armor ceiling = 7, general included; quilt/pavise live in `defense`; DISCIPLINED
  personality = cold blood (SYS; GD compatible).
* Tegnar: small-elite-fast, t3 ceiling, reduced headcount, `is_large`, no firearms/plate/
  artillery/siege; speed delivered via a new `stride_scale` field, never baked (SYS mechanism
  answers DA's "nowhere to live" and the decree's skating law simultaneously).
* Park: `cavehop` (banned squig identity), `fanatic` (GW name+concept, stat clone),
  `wyvern` (Warboss-on-Wyvern slot) — GD, WR, SYS, DA unanimous on these three.
* Keep statted awaiting model: `fen_behemoth`, `tusker`, `troll` — with psychology flags set
  NOW (DA's point) so no second pass.
* All of DA's SEV-A items are adopted as execution ORDER-OF-OPERATIONS, not debated:
  atlas decoupling in the same change as the retirement; BoneDropManager re-keyed on
  faction/race, not color; alias/GENERALS/UNIT_COSTS/debug-roster tables updated with the
  scrub; `regiment_data_generator.py` fossiled; `waaagh.tres` scrubbed.
* WR's vocabulary fences adopted as law by acclamation (nobody contests; DA's placeholder-
  sticking warning is *answered* by it — every name below is explicitly blessed-or-placeholder).
* NTW study accepted as follow-up work orders (kv-style BattleRules table, per-faction AI
  personalities, formation data) — not tonight's build; recorded in the decree.

## The six real conflicts, and how the Arbiter resolved them

1. **Undead faction_color: verdigris (GD, WR) vs bone (SYS).**
   SYS's collision argument is empirical — verdigris (0.36,0.50,0.44) and lizard teal
   (0.15,0.55,0.45) are near-neighbours at minimap size, and the faction color IS a minimap
   instrument. WR's "the color should be the accent" is the human precedent, but the human
   accent (blue) had no collision. **RESOLVED: bone `Color(0.72,0.69,0.60)`** as the flag;
   verdigris stays the ART accent. Five distinct hues: blue/bone/ochre/teal/oxblood.
   DA's re-key of BoneDropManager makes the color mechanically inert, which lowers the stakes.

2. **`revenant` as an optional 9th undead entry (GD).**
   OVERRULED without reaching Caleb: he CUT the revenant 8/18 in his own words ("drop the
   revenant... skeleton lord guy looks good"). A standing ruling is not re-derived because a
   model survives under the fossil law. The mesh stays in the blend; no roster entry.

3. **Lizard skirmish depth: GD keeps `scaleguard` + `fenrunner`; SYS parks both.**
   SPLIT RESOLVED: **`scaleguard` KEPT** as the register's showcase (defense-without-armor
   needs a unit that IS the statement; the pavise is one cheap prop on the built spearman
   body — an IOU, marked as such) with armor errata'd 8→3 under the ceiling law.
   **`fenrunner` PARKED** — no model rung, misthunter owns the skirmish layer, and roster
   discipline (GD's own §7 principle) beats GD's two-skirmisher preference. Revives via its
   structural gimmick if playtests want a flanker.

4. **Tegnar roster shape: GD (3 cavalry + 1 foot) vs SYS (2 foot + 2 mounted).**
   RESOLVED as a merge that tracks model reality (foot bodies BUILT tonight; mounted wave
   QUEUED on the human cavalry contracts): **foot band is the fieldable-now entry; the three
   mounted entries are IOUs on the queued wave.** Five entries: Outriders (horse archers,
   t1) · Tugan Riders (line cavalry, t2) · Standard-Sworn (shock cavalry, t3 ceiling) ·
   the Foot-Band (t1→t2 line infantry, dismounted riders) · The Far-Rider (general).
   SYS's computed rows re-map onto this shape; the elite-foot row folds into the foot band's
   t2 cap. **Tegnar bows ADOPTED** (BOW is not a firearm; the fence bans firearms; the
   recurve is the Genghis identity) — flagged to Caleb since D2 never covered Tegnar.

5. **`ashgar`: park (GD) vs rebuild as a hero (SYS).**
   RESOLVED: **rebuild on the current schema as Warchief Karsk** (WR's name, SYS's stat row).
   GD's park rationale was the pre-schema file, and a rewrite dissolves it; a second horde
   hero mirrors the human Hired Captain and costs one file. GENERALS registry still points
   at `horde_general` (Skarrag's Fist).

6. **`raptor_rider` id: keep (GD) vs new `fendrake` id (SYS).**
   RESOLVED: **KEEP the id** — DA's blast-radius table is the tiebreaker (file renames are
   the expensive operation; ids are name-agnostic BY LAW). Display becomes "Fen-Drake
   Riders". Recorded for a someday id-hygiene pass, alongside `tg_umen_rider` in the configs.

## Debate notes worth keeping
* SYS's band-table finding disciplines the whole ledger: S-vs-D and WS deltas move in
  THRESHOLD BANDS, so identity must be written across band boundaries, not in ±1 nudges that
  the resolver rounds away. Orc S5–6 breaking a band vs goblin/levy defense but NOT vs human
  line D10–11 is the humans' own identity defending itself — kept deliberately.
* DA's "melee-only honesty": every roster row in the decree is tagged REAL (model exists) /
  IOU (parts exist or queued, named trigger) / PARKED. The decree does not re-promise five
  shippable factions; it ships five factions of DATA. The EA schedule math survives the
  scope supersession and is restated in the decree's risk register.
* WR's "Umen must die" and DA's "Tumen is safer" agree on the kill, differ on the successor.
  Arbiter takes WR's **tugan** (invented from the tuğ, more ours than a historical spelling
  one letter from the source's), with **tumen** recorded as the alternate for Caleb.
* has_aura=false on EVERY general in the game (SYS #2) is promoted to a game-wide errata —
  it silently disables the aura system, cascade resistance, AND battle_manager's
  general-finder for all five factions including the shipped humans.
* Caleb's same-day directive ("make sure in the game theres a way to upgrade your units so
  the tiered versions have a reason to appear") lands here: the RefitPanel found in
  `campaign_system/ui/refit_panel.gd` is a pre-decree +1-armor/+1-attack meta hack — its
  weapon branch violates the 8/19 law (equipment raises armor+defense ONLY) and it never
  touches `equipment_tier`. Rebuilt as Refit v2 in the decree (§WORK ORDER B).
