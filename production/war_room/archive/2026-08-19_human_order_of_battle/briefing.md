# BRIEFING — The Human Empire order of battle and its upgrade loop

**Summoned** 2026-08-19 by Caleb.

> *"I think we need to establish the number of units the empire human units that will exist,
> since theres what looks like the basic forms of everyone here, and as the player upgrades
> units well have them look different. so we need to establish the entire upgrade loop for
> all the units."*

## The question

1. **How many Human Empire units exist?** A fixed, named order of battle — not a folder that grows.
2. **What does the upgrade loop look like**, end to end, for every one of them?
3. **How does an upgraded unit LOOK different**, given the model pipeline we actually have?

## Standing rulings that bind this council

* **"one race full unit roster at a time before moving to the next"** (8/18). Human first.
* **"why dont we make one of each race type first... that way we prove the workflow pipeline"**
  (8/18) — the race-proof lineup came first and is done; roster depth is now unblocked.
* **"proving the full loop of animations for the human empire is the most important because it
  pays off the most"** (8/19). Every race derives from the human. **This roster decision is
  upstream of that animation work** — you cannot animate a roster you have not named.
* **"dont worry about the game side... these models will be used either way"** (8/18) — build
  engine-agnostic. No step here may be gated on a Godot import contract.
* **"dont let the texture sheet dictate anything"** (8/18) — design from reference and fiction.
* **D1 renderer fence DEFERRED** ("just make the models for now"). The ~300-skeleton ceiling and
  the VAT/sprite question are real but are NOT this council's business.
* **The spearman is APPROVED and is not to be edited.** Helmets are approved as of 8/19.

## The facts on the ground (measured, not remembered)

**The game already fields 33 human regiments** as `.tres` in
`battle_system/data/regiments/`, scanned at startup by `UnitCatalog`. **Eight models exist.**

Of the 33, **nine are stat-clones** carrying the default line 10/10/10, 40 men, 0 armour —
`peasant`, `halberdiers`, `hammers`, `vale9th`, `bram`, `mtdrks`, `impcwag`, `mrtwag`, plus
`avengers` on a partial. They were never designed; they were filed.

| bucket | count | ids |
|---|---|---|
| Line infantry | 9 | peasant, vale9th, halberdiers, empsword, mcsword, hammers, avengers, grtsword, carlgrd |
| Elite foot | 2 | bodygrd, keelers(foot?) |
| Ranged foot | 2 | xbow, mercxbow |
| Cavalry | 3 | brdhrs, knights, keelers |
| Artillery / machines | 8 | grtcanon, impcanon, mortar, voleygun, war_wagon, grtcnwag, impcwag/mrtwag/vollywag (wagons) |
| Heroes / casters | 7 | human_general, mccapt, bram, veyran, ambwiz, briwiz, celwiz |
| Monster | 1 | dragon |

Names were restructured to original IP on 8/17 (Westervale, Blackmere, Blackwood, Ironhoof).
`UnitCatalog.ALIASES` still maps the old ids; that is content compatibility, not canon.

**What the model pipeline can already give a variant, for free-ish:**

* A body that is bit-identical across the race (`vhash e1409081`); a variant is a **UV
  translation**, never a re-unwrap.
* **Armour library t1–t5**, attaching by one translation on any figure of the race.
  **t5 — tabard, cloak, great helm, gold gorget — is BUILT AND UNUSED.** There is no hero unit
  on the roster yet to wear it.
* **Helm progression** by vertex-edit of one 124-tri donor: kettle levy · nasal+coif line ·
  coif archer · morion musket · sallet/great helm knight.
* A per-unit garment cell, **and two units may not share one** (the composer asserts it).
* 259 face cells; 38 per atlas row.
* Current cost: **574–895 tris**, 41 bones, one 0.142 MB sheet for the whole roster.

**What the game already has for progression:** `VeterancySystem` — four levels
(Recruit / Regular / Veteran / Elite) at XP 0 / ? / 300 / 600, with `level_for_xp()` as the single
source of truth. Campaign side has `battalion_data`, `refit_panel`, `building_manager`.
**Veterancy is currently invisible on the battlefield.** Nothing in the model pipeline reads it.

## The constraint nobody may wish away

A roster of N units × M upgrade states is N×M model variants to build, texture, gate and animate.
At 33 units × 4 veterancy levels that is 132. **The council must name a number that a solo
developer can actually finish**, and say what is sacrificed to get it.
