# THE PLAN — scrub the Warhammer, build the Human Empire's own army

**2026-08-19.** Caleb: *"the original dark shadows project we made was taking warhammer units and
names so really need to scrub alot of that and start with fresh unit names/rosters and make the
units unique to themselves etc"* and *"so lets plan this all out now before we move forward."*

Companion to `war_room/synthesis.md` (the order-of-battle decree of the same day). Where they
conflict, **this document wins** — it was written after his scrub ruling.

---

## PART 1 — THE AUDIT: what is actually derived

The 8/17 restructure renamed things. It did not change what they **are**. Printed from the live
`.tres` files.

### Human — the heaviest, and the three worst offenders are the wizards

| id | ships as | what it is |
|---|---|---|
| `ambwiz` `briwiz` `celwiz` | Wild / Fire / Storm Mage | **Amber, Bright and Celestial Wizards — the Colleges of Magic.** The ids are the tell. |
| `carlgrd` | Blackmere Greatswords | **Carroburg** Greatswords |
| `grtsword` | Greatswords | Empire Greatswords, verbatim |
| `halberdiers` | Blackmere Halberdiers | Empire Halberdiers, verbatim |
| `hammers` | Hammer Guard | **Hammerers — a DWARF unit** |
| `impcanon` | Imperial Cannon | still literally "Imperial" |
| `grtcanon` `mortar` `voleygun` `war_wagon` | the artillery park | Great Cannon / Mortar / Helblaster / War Wagon, the Empire park entire |
| `mcsword` `knights` `mtdrks` | Sellswords / Knights / Mounted Sellswords | Free Company / Reiksguard / Mounted Duellists |
| `human_general` `mccapt` | Lord General / Mercenary Captain | Empire Lord / Captain |

### The other three factions are not clean either

`UnitCatalog.ALIASES` is a confession: `biguns`->bruisers, `blackorc`->ironback,
`arraboyz`->tuskbow, `squigs`->cavehop, `rocklob`->stonehurler, `graveguard`->barrowward,
`vanheims`->skelwar, `reik`->knights. **The horde is Orcs & Goblins one-for-one.** The undead are
Vampire Counts renamed. The lizardmen came out best — Dreadfen / Sunscale / Mistfen already read
as original.

**Scope ruling: this plan scrubs the HUMANS.** They are the race being built, every other race
derives from them, and a four-faction scrub in one pass is how nothing ships. The others get the
same treatment when their roster comes up. **The audit above is the record so nobody has to
rediscover it.**

---

## PART 2 — WHAT THE HUMANS ARE INSTEAD

From the world bible, not invented: a **crumbling empire in the far east**, the **king missing
~20 years**, the throne empty, an elven claimant working a boy toward it at **Falkenhaften**,
bandits organised enough to ambush merchant roads, a mountain pass collapsed and a ruined fortress
guarding the way.

The Warhammer Empire has an Emperor. **Ours has an empty chair, and has had for twenty years.**
That is the entire identity, and it is not a rename — it changes what regiments exist and why.

### The army is three loyalty blocs, and they behave differently

**I. CROWN REGIMENTS** — the king's own standing regiments. Still mustering, still drilling, still
wearing his colours, for a man who has not come back in twenty years. Numbered, not named
(`vale9th`, the Westervale 9th, is already exactly this and nobody noticed).

* **FINITE. You cannot recruit them.** There are as many as there are, and every man lost is gone.
* Highest discipline on the board; already well-equipped, so they barely use the coin ladder.
* **This is what makes the empty throne mechanical.** Veterancy matters most here because
  replacement is impossible. Losing a crown regiment is losing a piece of the old kingdom.

**II. PROVINCIAL LEVIES** — with no crown to muster them, each province fields its own. Cheap,
plentiful, rivalrous, badly equipped. **This is the bulk of the army and the entire customer for
the equipment ladder.** Recruited from settlements; a province's regiments improve as its
buildings do.

**III. PAID SWORDS** — freebooters, road-wardens, and the organised bandits the bible already puts
on the merchant roads, hired rather than raised.

* Bought with **coin, not settlements** — available anywhere, which is their whole point.
* Arrive **pre-equipped at a fixed tier** and never upgrade; what you hire is what you get.
* **Can desert.** Unpaid or badly beaten, they leave.

### What this kills, and it should be killed

* **The three Colleges of Magic go.** The bible makes human magic *rare* — the main quest turns on
  "a wizard friend earned through earlier side quests," and the elves are the keepers of arcane
  knowledge, not an academy in the capital. **One rare battle-mage archetype**, not three
  colour-coded professors. This is a scrub and a lore fix in the same stroke.
* **The artillery park stops being a park.** No king for twenty years means no new foundries. The
  guns are **inherited crown ordnance, aging and unreliable** — which is an identity *and* a
  mechanic (misfire), and it is nothing Warhammer's Empire does.
* **"Imperial" leaves the vocabulary.** There is no Emperor. The register is **provincial and
  royal-in-absence**: the Crown's, the province's, or the purse's.

---

## PART 3 — THE ROSTER, 18 ENTRIES, BY BLOC

**Names below are ADOPTED-BY-DEFAULT** so work can proceed — the same convention the world bible
uses. Caleb overrules any of them at any time; **ids stay name-agnostic** so a rename is text-only.

### Crown regiments (finite, unrecruitable) — 4

| # | proposed | idiom | replaces | note |
|---|---|---|---|---|
| 1 | **The Westervale Ninth** | polearm | `vale9th` (kept — it was already right) | the last full-strength crown regiment |
| 2 | **The Ninth's Shieldwall** | sword+shield | `bodygrd` | the anvil; guards the general |
| 3 | **Crown Marksmen** | bow/crossbow | `mercxbow` | old royal shot, the best on the field |
| 4 | **The Lord Warden** | sword | `human_general` | commands in the king's absence; **t5** |

### Provincial levies (recruited, the ladder's customers) — 8

| # | proposed | idiom | replaces |
|---|---|---|---|
| 5 | **Village Levy** | polearm | `peasant` |
| 6 | **Provincial Spears** | polearm | (new — the workhorse) |
| 7 | **Hooked Polearms** | polearm | `halberdiers` (anti-cav kept) |
| 8 | **Provincial Swords** | sword | `empsword` |
| 9 | **Town Shieldmen** | sword+shield | (promote the built sword&shield model) |
| 10 | **Longblades** | two-hander | `grtsword` + `carlgrd` merged |
| 11 | **Provincial Crossbows** | bow/crossbow | `xbow` |
| 12 | **Matchlock Company** | firearm | musketeer — **human-exclusive per the D2 ruling** |

### Paid swords (coin, pre-equipped, can desert) — 3

| # | proposed | idiom | replaces |
|---|---|---|---|
| 13 | **Freebooters** | sword | `mcsword` + `avengers` + `hammers` merged |
| 14 | **Road-Wardens** | light horse | `brdhrs` |
| 15 | **The Hired Captain** | sword | `mccapt` + `bram` + `veyran` merged |

### Horse (Caleb's 8/19 ruling — in this pass) — 2

| # | proposed | idiom | replaces |
|---|---|---|---|
| 16 | **Crown Lances** | lance | `knights` — crown bloc, finite |
| 17 | **Provincial Riders** | lance | `keelers` — provincial bloc |

### Rare — 1

| # | proposed | note |
|---|---|---|
| 18 | **The Hedge-Wizard** | ONE battle-mage. Replaces all three colleges. Rare, earned, not recruited. |

**Plus, not roster entries:** the **siege crew** (already built) and the **old crown ordnance** —
one gun carriage, three barrels (field gun, mortar, ribault), replacing the five wagon ids and the
four separate artillery pieces. Misfire is their flavour.

**Demoted to skins under the fossil law, ids kept:** `carlgrd`, `avengers`, `hammers`, `bram`,
`veyran`, `mtdrks`, `impcwag`, `mrtwag`, `vollywag`, `grtcnwag`, `impcanon`.

**Cut outright, needing Caleb's sign-off:** `dragon` (nobody's rig, no lore hook stated).

---

## PART 4 — THE UPGRADE LOOP, NOW BLOC-AWARE

The two axes from the decree stand — **veterancy is earned, automatic and stat-only; equipment is
bought, capped, and visible in the silhouette.** The blocs change who uses which axis:

| bloc | veterancy | equipment ladder | why |
|---|---|---|---|
| **Crown** | **the main axis** — irreplaceable men get very good | barely moves; born at t3-t4 | you cannot buy more of them, so you protect what you have |
| **Provincial** | normal | **the whole point** — t1 -> t3 via Blacksmith/Armoury | cheap men, bought competence |
| **Paid swords** | normal, but they may leave | **none** — fixed at hire tier | what you hire is what you get |

Tiers, gates and the t5 rule are unchanged from the decree. **Equipment raises `armor` and
`defense` only.** All seven laws in decree §IV still bind, including *an upgrade invisible at
44 px is not an upgrade* and *no tier geometry until the armour refit passes his eye*.

---

## PART 5 — THE HORSE, AND THE TEGNAR MOUNT

Per his ruling, cavalry is in this pass and **the horse gets built properly.**

* **Model from MEASUREMENT.** The low-poly skeleton donor he downloaded has no licence — study
  donor only. Measure its proportions, build our own geometry.
* **His rejection words are the acceptance gates.** *"the real horse is flat as hell and looks
  awkward"* — the cow-to-horse deformation made a slab-sided animal, so **barrel depth and the
  chest/shoulder round are measured before anything is shown.**
* **It is the ur-donor.** Wolf, boar, bone-horse and fen-drake are clones. So is the **Tegnar
  mount** — bigger and stockier, for eight-foot bear-men out of The Lost Regiment and the Genghis
  hordes. Getting the horse wrong costs five animals.
* **The rider is nearly free; the mount is the whole cost.** Cavalry's schedule IS the horse's.

---

## PART 6 — THE SIX ANIMATION IDIOMS (his stated priority)

Eighteen units, **six attack cycles**: polearm · sword · sword+shield · bow/crossbow · firearm ·
two-hander. Plus the shared locomotion/idle/death set every unit already needs, and a mounted set
once the horse lands.

Armour is bone-parented to a rig that never changes, so **every clip works on every tier of every
unit, and on every future race, for free.** This is why he is right that it pays off most, and why
it is blocked by nothing on this list.

---

## PART 7 — THE OPEN ART WORK HE HAS NAMED

* **Armour refit** with fresh MTW/Shogun reference — **prerequisite** to any tier geometry.
* **Faction colour is an ACCENT** (tabard, sash, shield device, banner), never the whole garment.
  This is why the blue reads as a leotard: the sword&shield wears blue hose *and* carries a blue
  shield. Body goes to wool, leather and undyed linen; the colour concentrates.
* **The musket** — remodel toward a 1500s conquistador matchlock, which also fits "Matchlock
  Company" better than "musketeer" ever did.
* **Siege**: audit what the armory actually holds before promising three guns. Ladders and towers
  are later, as he said.

---

## PART 8 — ORDER OF WORK

1. **The six animation idioms.** His priority. Blocked by nothing. Pays off across all four races.
2. **The horse, from measurement.** Highest-leverage single asset — five animals depend on it.
3. **Armour refit** with reference. Prerequisite to tier geometry.
4. **Cavalry riders** — nearly free once the horse lands.
5. **Faction-colour accent pass** — fixes the blue.
6. **Tier geometry**, ~44 configurations, only after 3 passes his eye.
7. **The data scrub**: rename to the adopted defaults, merge the demoted ids, fix the four
   mistyped regiments (`impcwag`/`mrtwag` machines typed INFANTRY with no weapon, `mtdrks` cavalry
   at mass 1.0, `bram` a hero as a 40-man block), and write real stats for the units that never
   got any.
8. Siege audit; ladders and towers later.

---

## WHAT NEEDS CALEB

1. **The bloc structure** — crown/provincial/paid, with crown regiments **finite and
   unrecruitable**. This is the biggest idea in the plan and it is a campaign-design commitment,
   not just a naming scheme.
2. **The names.** Adopted by default so work proceeds; every one is his to overrule.
3. **Kill the three wizard colleges down to one hedge-wizard?** Recommended, and it fits the
   bible's "wizard friend earned through side quests".
4. **`dragon` — cut, or keep?** No lore hook has been stated for it.
5. **Old crown ordnance as unreliable** (misfire chance) — flavour with teeth, or an annoyance?
