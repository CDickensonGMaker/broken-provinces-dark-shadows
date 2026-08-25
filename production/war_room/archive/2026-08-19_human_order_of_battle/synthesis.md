# THE DECREE — Human Empire order of battle and the upgrade loop

**2026-08-19.** Binding until Caleb rules otherwise. Supersedes nothing; extends the four-race
character decree of 8/18.

---

## I. THREE NUMBERS, AND THEY MULTIPLY AGAINST DIFFERENT WORK

The council's central finding. Conflating these is how a roster becomes unshippable.

| number | what it counts | what it multiplies |
|---|---|---|
| **6** | weapon idioms | **the animation library** — Caleb's stated priority |
| **18** | roster entries | names, stats, cards, recruitment |
| **44** | armour configurations | geometry placement, gates, exports |

**Six is the number that touches the animation loop.** Eighteen units share six attack cycles:
polearm · sword · sword+shield · bow/crossbow · firearm · two-hander. Armour is bone-parented to a
rig that never changes, so **every clip authored works on every tier of every unit for free.**

## II. THE ORDER OF BATTLE — 18 entries

**Foot, buildable now (13):**

| # | unit | idiom | born at | caps at |
|---|---|---|---|---|
| 1 | Peasant Levy | polearm | t1 | t2 |
| 2 | Westervale 9th (spear) | polearm | t1 | t3 |
| 3 | Blackmere Halberdiers | polearm | t2 | t3 |
| 4 | Westervale Swordsmen | sword | t2 | t3 |
| 5 | Sellswords | sword | t2 | t3 |
| 6 | Blackmere Shieldmen | sword+shield | t2 | t4 |
| 7 | Greatswords | two-hander | t3 | t4 |
| 8 | Westervale Footguard | sword+shield | t3 | t4 |
| 9 | Crossbowmen | bow/crossbow | t1 | t2 |
| 10 | Blackwood Marksmen | bow/crossbow | t2 | t3 |
| 11 | Westervale Musketeers | firearm | t2 | t3 |
| 12 | Siege Crew | (none — crews guns) | t1 | t1 |
| 13 | Lord General | sword | **t5** | t5 |

**Cavalry, IN SCOPE THIS PASS (3):** Border Horse · Blackmere Knights · Ironhoof Lancers.

> **CALEB'S RULING 2026-08-19, overriding the council's "blocked":** *"i want to do the horses and
> calvary in this pass too but we need to make sure we make the horse properly."*

The Devil's Advocate's objection is answered, not dismissed: cavalry is in, **and the horse is
built properly or not at all.** "Properly" has a measured definition here, because the last one
was rejected on sight —

* **Modelled from MEASUREMENT, never transplanted.** Caleb confirmed he downloaded the low-poly
  skeleton donor himself; it has no licence and no README, so it is a **study donor**. Measure it,
  match its proportions, build our own geometry. Same rule as the reference-models law.
* **The rejection reasons are the acceptance gates.** *"the real horse is flat as hell and looks
  awkward"* — the cow-to-horse deformation produced a slab-sided animal. Barrel depth and the
  chest/shoulder round are the numbers that failed; they are measured against the study donor
  before anything else is judged.
* **The horse is the mount UR-DONOR.** Wolf, boar, bone-horse and fen-drake are clones of it, and
  the **Tegnar mount** (larger, stockier — for the beast-ape hordes of the southern deserts) is a
  reproportion of this same animal. Getting it wrong costs five animals, not one.
* **A rider is nearly free; the mount is the whole cost.** The rider is a human-rig variant that
  the roster already produces. Cavalry's schedule IS the horse's schedule.

**Machines (2):** the **war wagon chassis** (one model, four barrel props — replaces the five
filed wagon ids) and the **artillery set** (Great Cannon, Mortar, Volley Gun), crewed by unit 12.

**Demoted to skins, not deleted** (fossil law): `carlgrd`, `veyran`, and the `mcsword` flavour
variants. They keep their ids, names and recruitability; they stop being separate models and
become a garment cell on a canon body.

### II-a. THE NINE "STAT-CLONES" ARE THREE DIFFERENT PROBLEMS

Printed from the live `.tres` on 8/19. Calling them one bucket was the council's own sloppiness.

**A. Placeholder numbers, role is correct — just needs stats (3).**
`peasant` · `vale9th` · `halberdiers`. All three are canon roster entries. `halberdiers` already
has `anti_cavalry = true` set correctly, so only the numbers are missing.

**B. WRONG `unit_type` — a data bug, not a design gap (4).**

| id | name | typed as | what it should be | consequence |
|---|---|---|---|---|
| `impcwag` | Cannon Wagon | INFANTRY, 40 men | machine | `weapon_class 0`, range 0 — **a cannon wagon with no cannon** |
| `mrtwag` | Mortar Wagon | INFANTRY, 40 men | machine | same |
| `mtdrks` | Mounted Sellswords | INFANTRY, mass 1.0 | CAV, mass 2.0-2.5 | mass drives charge impact — **charges like a man on foot** |
| `bram` | Captain Bram | INFANTRY, 40 men | HERO, 1 model | `mccapt` and `veyran` are both HERO; Bram is the odd one out |

**Fix these regardless of any roster decision.** Four fields.

**C. HALF-CONFIGURED — the dangerous ones (2).**
`avengers` A16 D14 but **WS10, armour 0**, morale 80 (clearly meant to be elite).
`hammers` A14 D14 but **WS10, armour 0**, morale 75 — a *guard* unit with no armour.

Someone set the attack values and walked away. **A fully-default unit looks unfinished; a
half-set one looks configured and passes every check.** C is worse than A, and it is the same
failure class as the nine that sat undetected: *a system that accepts anything reports success.*

## III. THE UPGRADE LOOP

```
RECRUIT   settlement + building gate WHAT you may field and at WHICH tier
   |
FIGHT     XP: kills / battle survived / enemy routed / charge held
   |      -> Recruit -> Regular -> Veteran -> Elite     [AUTOMATIC, STAT ONLY]
   |
REFIT     at a settlement, between battles
   |      -> replenish (dilutes XP by new-blood share)
   |      -> BUY EQUIPMENT TIER: coin + building, capped by unit class
   |
RETIRE / MERGE
```

**Two axes. One is earned and invisible on the man; one is bought and visible from across the
field.**

| tier | pieces | building gate |
|---|---|---|
| t1 | smock, belt | — |
| t2 | jerkin, belt, bracers | Blacksmith |
| t3 | mail shirt, pauldrons, bracers | Armoury |
| t4 | cuirass, greaves, tasset, gorget | Plate Forge |
| t5 | tabard, cloak, great helm, gold gorget | **NOT PURCHASABLE — Lord General only** |

**Two purchasable steps maximum per unit.** A peasant can never become a knight.

## IV. THE LAWS THIS DECREE ADDS

1. **Equipment raises `armor` and `defense` ONLY. Veterancy raises everything else.** No unit may
   compound both multipliers on the same stat — the combat ledger was tuned on paired runs and
   will not survive it.
2. **Equipment owns the SILHOUETTE. Veterancy owns the CARD and the BANNER.** Never a per-man
   change for veterancy: 40 men x 4 levels is a combinatorial trap for a signal the player reads
   off the card.
3. **An upgrade the player cannot see at 44 px is not an upgrade.** Every tier step must change
   outline or value. A texture-only change does not qualify — two cells that passed every value
   gate still read as the same man on 8/19.
4. **No tier variant is BUILT until the armour refit passes Caleb's eye.** The ladder is design and
   is decreed now; the geometry waits. Building 44 configurations on armour he has just called
   ill-fitting is 44 things to redo.
5. **`equipment_tier` ships with a gate that FAILS on any unit that never set it.** No silent
   defaults. Nine stat-clones sat undetected until a table was printed today; a field with a
   sensible default reproduces that failure at scale.
6. **Equipment variants are BAKED, never runtime-swapped.** Pick a set at spawn. This keeps the
   assets engine-agnostic per Caleb's standing ruling and does not wake the deferred D1 fence.
7. **Faction colour is an ACCENT, not a garment.** Tabard, sash, shield device, banner — never the
   whole leg. This is the answer to the blue reading badly, and it is how Medieval 2 and Shogun 2
   both do it.

## V. ORDER OF WORK

1. **Six animation idioms** — Caleb's priority, blocked by nothing, pays off across all four races.
2. **The horse, modelled from measurement** — promoted by his 8/19 ruling. It is the mount ur-donor
   for wolf/boar/bone-horse/drake AND the Tegnar mount, so it is the highest-leverage single asset
   on the board. Its acceptance gates are his own rejection words.
3. **Armour refit** with fresh reference (MTW/Shogun study) — prerequisite to any tier geometry.
4. **The three cavalry riders** — human-rig variants, nearly free once the horse lands.
5. **Faction-colour pass** — fixes the blue; lands on the same units.
6. **Tier geometry**, 44 configurations, only after the refit passes his eye.
7. `unit_type` bug fix on the four mistyped regiments (II-a B) — four fields, do it any time.
8. Siege inventory audit; ladders and towers later, as he said.

## VI. TWO QUESTIONS THE COUNCIL COULD NOT SETTLE

1. **The nine stat-clones — demote to skins, or give them real stats?** A content-volume call only
   Caleb can price.
2. ~~First roster pass: 15 foot only, or all 18?~~ **RULED 8/19: all 18, cavalry included, and
   the horse gets built properly.**
