# SIEGE WEAPONS DECREE — 2026-08-25
**Query (Caleb, 8/24 night):** "than work on the other races unique siege weapons."
**Analyses:** `analysis/siege_weapons_design.md` (game-designer+writer) · `analysis/siege_weapons_feasibility.md` (technical-director). Both read the 8/24 five-faction decree, the regiments .tres, the GLB export contract, and the donor libraries. They CONVERGE; the debate record is thin because there was no disagreement to record.

## THE CONFLICT, NAMED FIRST
The same-day roster council ruled undead/lizardmen/Tegnar OUT of artillery ("any artillery
beyond the Aides" · "ALL artillery" absent by design · Tegnar "no siege — deliberate, never
bombard"). Caleb's order says "the other races." Law 1 (no decree violates a pillar) collides
with Law 3 (the Summoner holds final authority). This decree builds everything that does NOT
violate a pillar and puts the two true collisions to Caleb instead of guessing.

## THE WEAVE
1. **UNDEAD — GREENLIT, and it is not an exception.** The roster already carries the
   **Grave-Clerk's Aides** — undead's one decreed artillery allowance — as a crew with no
   designed engine. The design analyst's **GIBBET FRAME** (a gallows-turned-throwing-engine:
   vertical T silhouette that reads before color resolves; DEATHLESS crew on the existing
   human push/load/haul clips + the shamble layer now in flight; mortar-class AOE) is decreed
   as THE AIDES' ENGINE — it fills the decreed slot, it does not add a new artillery category.
   Name: **Gibbet Frame** (fence-checked; Grave-Weight and Pall Engine reserved as alternates).
   Its leash-aura reload hook (reload/accuracy gated by proximity to Marshal/Grave-Clerk aura)
   needs engine-side surface — see the roster-window flag below. Ship-as-reskin-first vs.
   wait-for-tether is CALL #1 for Caleb.
2. **HORDE — GREENLIT, zero new design.** The **Kazan Stone-Thrower** is already fully decreed
   as data (goblin-only, the faction's ONLY engine) and is currently the bare stock catapult —
   no goblin identity at all. The build is a retone/re-dress of the existing prop into the
   horde language (crude timber, wicker, war-paint cells already painted this wave) inside the
   measured ~85% free canvas of hd_units_sheet. Orcs get NO second engine (rejected — the
   inversion identity says the goblins run the machines).
3. **HUMAN — GREENLIT, mechanical.** Three of the four wired gun props exceed the 1,000-tri
   hero-prop ceiling; decimate to ceiling and paint into existing sheet headroom. No design work.
4. **LIZARDMEN — BARRED, stands.** "ALL artillery" absent is deliberate; the Fen Behemoth is
   priced as this budget line. The analyst's non-artillery "Weir-Breakers" sapper alternative
   is RECORDED, not decreed — it is CALL #2 for Caleb (with the observation that two of five
   factions being siege-incapable may be more overlap than he intends).
5. **TEGNAR — BARRED, stands.** Double-decreed ("no siege — deliberate"), zero donor
   vocabulary, highest risk. ONE PEOPLE ALL MOUNTED does not bombard; the Foot-Band is the
   decreed answer. Also part of CALL #2 if Caleb wants the ban reopened.

## ARCHITECTURE RULINGS (both analysts agree; adopted)
- **Crew = the work-point/arc pattern already implemented** for the human siege crew (crew arcs
  around a static gun, rendered through the normal infantry COLOR_0/VAT path). NOT a SEAT bake.
- **Static engines need no VAT bake.** Moving-arm animation, if any ships, is a later call —
  the stock ThrowingArm has never once rotated in-game; do not build motion nobody renders.
- **No procedural geometry.** Every new piece is cut from donors: skeleton-library bone struts
  for the Gibbet Frame, the stock catapult for the Kazan re-dress. Asset Collector has NO
  wheel/cart donor category — nothing in this decree requires one.

## TRADEOFFS NAMED (Law 2)
- Gibbet Frame without the leash-tether mechanic is a reskin wearing a gimmick's name — that is
  why its mechanic scope is Caleb's call, not smuggled in as "later."
- Keeping lizard/Tegnar barred preserves faction identity at the cost of siege-phase variety;
  reopening it buys variety at the cost of two deliberate pillar rulings.
- The human decimation trades already-working (oversized) props for register compliance.

## CONTRACT GAP → ROSTER WINDOW
`GLB_EXPORT_HANDOFF_2026-08-24.md` says nothing about siege props: no tri/texture ceiling for
the asset class, no statement of whether a static crewed engine carries the mount flag or a new
flag. Flagged to the caleb-d4 window to close explicitly.

## CALLS FOR CALEB (the Summoner rules; nothing below builds until he answers #2)
1. Gibbet Frame: ship as visual reskin NOW and add the leash-tether when the engine surface
   exists — or hold the model until the mechanic ships with it?
2. Lizardmen + Tegnar: does the artillery ban stand (recommended), or reopen for a lizard
   non-artillery sapper option ("Weir-Breakers") / a Tegnar exception?
3. (Minor) Undead engine shape: throwing-engine (recommended, decreed above) vs. the recorded
   DEATHLESS battering-ram alternate.

## ROSTER-WINDOW RETURNS (caleb-d4, 2026-08-25)
- **Contract gap CLOSED**: `GLB_EXPORT_HANDOFF_2026-08-24.md` §6a — siege path/name scheme,
  static-mesh-only (no rig/COLOR_0/actions/VAT), `engine_glb` manifest field (mount flag
  reserved for cavalry), ≤1,000 tris + ≤1 MB sheet, no crew empties (ArtilleryFormation
  places the arc procedurally — `regiment.gd:307-315,517`).
- **Leash-tether COSTED** (for CALL #1): ~80–100 lines, 3–4 files, ~half an agent-day, no new
  systems. RegimentData +2 fields · nearest-allied-aura distance helper cached at squad rate
  (general/aura infra landed 8/24) · accuracy = one multiplier in
  `ranged_resolver.gd calculate_accuracy` following the existing weather-mod pattern (`:47-51,
  107-111`) · reload = one cooldown multiplier at the artillery volley scheduler · one probe
  (in-aura vs out-of-aura differ). Priced consequence: "wait for the tether" delays the Gibbet
  Frame by at most half a day of engine work — reskin-first buys almost no calendar. His call
  stands, now priced.

## ACTIONABLES RECORDED
- BUILD QUEUE (after current wave frees the blends): Kazan Stone-Thrower goblin re-dress →
  human gun decimation → Gibbet Frame model (crewed by Grave-Clerk's Aides).
- Roster window: siege-prop export contract addendum; Gibbet Frame leash-tether surface
  (RegimentData/combat_manager) costed.
- The Model Zoo GLBs stay untouched (fossil law).
