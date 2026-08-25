# WRITER — Names & Lore for the Four Non-Human Rosters (2026-08-24)

Independent analysis. Inputs read: briefing.md · world_story_bible.md · ROSTER_PLAN_2026-08-19 (PART 2–3, the
voice precedent) · race_armor_decree_2026-08-24 + race_armor_research (identity sections) · tegnar_frazetta_brief ·
undead/horde/lizard ladder scripts + tegnar_tier_manifest.json · all shipped `regiments/*.tres` · `unit_catalog.gd` ALIASES.

**The voice, restated as a test.** The human precedent names things by *function, place, or paymaster* — Hooked
Polearms, The Westervale Ninth, Road-Wardens, Village Levy. Every proposal below passed three gates: (1) would a
Warhammer player read it as a rename? (2) is it concrete — could a provincial clerk have written it in a muster
roll? (3) does it come FROM the bible or extend it by the smallest possible step?

**SPELLING RULING INPUT: use "Tegnar."** The bible, both decrees, the manifest, and every config already spell it
Tegnar; "Tegner" is a real Norwegian surname (Esaias Tegnér) and reads as a person, not a people. The -ar ending is
harder in the mouth, which suits them. Cost: zero — Caleb types "Tegner" in chat, so add `"tegner": "tegnar"` to
ALIASES so his typing always resolves. Flag it, adopt Tegnar.

---

## 1. THE UNDEAD — the Barrow Court's Eastern Levy

**Identity (bible-grounded).** The bible puts the undead on their own continent under Lord Baron Viktor and Isolde —
smart royalty, brainless mass, and Vespera growing her "no rank" third faction in the west. The armour decree makes
them a court of *ceremony*: rank made visible on bodies that have none. What the bible does NOT explain is why they
stand on eastern human fields — and the empty throne answers it, the same move that built the human army. **Twenty
kingless years means twenty years of lapsed funeral rites** — unwarded roads, unpaid priests, hanged men left on
gibbets, barrows unblessed. Viktor's court holds a doctrine: *the unrited dead are its subjects, wherever they lie.*
So the fielded army is not shipped from the wasteland — it is **the east's own dead, claimed and raised where the
kingdom stopped burying them properly**. The army of the kingdom with no king fights the kingdom's own neglected
dead. The raising is done not by living necromancers but by the court's lesser smart dead — clerks of a court old
enough to have paperwork (see the necromancer question, below). Their regiments are named the way a funeral is
organized: the procession, the bearers, the barrow.

### Naming table (ids never change; display names adopted-by-default)

| id | shipped name | GW parentage | PROPOSED | alternate | rationale |
|---|---|---|---|---|---|
| `skelwar` | Skeleton Warriors | vanheims (Vampire Counts skeleton line) | **Barrow-Sworn** | The Risen Line | the builder's t2 rung name is already right: sworn into service at the barrow. Promote it to the display name |
| `gravearch` | Skeleton Archers | VC skeleton archers | **Barrow Bows** | Knell Archers | function + place, human-register ("Provincial Crossbows"). "Skeleton X" is a species label, not a muster-roll entry |
| `barrowward` | Barrow Wardens | graveguard — Grave Guard, synonym-swapped (grave→barrow, guard→ward). **Fails the rename test** | **Pallbearers** | Grave-Goods Legion | the elite guard of a funeral court carries the honours. Concrete, unmistakably funerary, zero GW echo, and the plaque-scale + crest kit (research t3) is literally pall-bearer regalia |
| `graveknight` | Barrow Knights | Black Knights renamed | **The Cortege** | Cortege Lances | bone-horse cavalry as the funeral procession that rides. One word, worn, no GW read |
| `bandit` | Gravebound Marauders | (invented, but "Marauders" is epic-bombast) | **Gibbet-Risen** | Crossroads Dead | the crown hanged bandits at crossroads and left them unburied — the first dead the court's doctrine claims. A story in one word, and it explains why an undead army has an ex-bandit unit at all |
| `undead_general` | Deathless Lord | generic-epic (Wight King shape) | **The Grave Marshal** | The Barrow Envoy | office-title register matching "The Lord Warden". He is the court's legate in the east, not a lord of anything |
| (D2 ranged substitute) | "Necromancer's Aides" (decree placeholder) | — | **Grave-Clerk's Aides** | Bone-Callers | see the necromancer question below — the raiser is a clerk, and the name should say so |
| (builder `undead_vespera_risen`, v1) | Vespera's Risen | — | **Vespera's Freed** | The Unbound | her ideology is emancipation, not raising; "freed" states it. "Risen" also stays reserved for the t1 rung |
| (builder v2) | Vespera's Shrouded | — | **The Shrouded** (keep) | Vespera's Shrouded | the builder title is already correct — the transi register, no rank, no metal |

**The necromancer question, answered from the bible.** The bible's split — *mass armies brainless, royalty smart* —
already contains the answer: the animating will is the smart dead's. There are no living human necromancers in this
faction and there should be none (human magic is rare by the roster plan; the hedge-wizard is the human's ONE mage).
The court's raising officers are **Grave-Clerks** — lesser smart dead, the bureaucrats of a court that has ruled long
enough to have ceremony, who walk the lapsed barrows with ledgers and claim the unrited by name. This grounds the D2
ranged unit, gives the undead their "caster" without importing a Nagash figure, and extends the bible by one
sentence. Vespera's faction, by contrast, raises no one — she *frees* — which is why her wing caps at t2 and fields
no clerks. That asymmetry is the ideology made mechanical, and it is already ruled.

**Rung names judged:** t1 **Risen** — keep (plain, correct; but it becomes undead-exclusive, see horde t1 below).
t2 **Barrow-Sworn** — keep, promote to display. t3 **Barrow Warden** — replace with **Pallbearer** (Grave Guard
shadow, per the table). Vespera v1/v2 per the table.

**Colour input (addendum item):** the banned purple should be replaced by the verdigris the research already owns —
`Color(0.36, 0.5, 0.44)` (≈ RGB 92,128,112). Bone is the identity; verdigris is the accent; the faction colour
should be the accent, exactly as the human blocs use theirs.

---

## 2. THE HORDE — Skarrag's Under-Hold

**Identity (bible-grounded).** The bible gives the horde the best gift on the board: goblins came up through the
lower caves of Kazan-Dun, hold five of seven levels, want to feed the dwarf king to **Skarrag the Devourer**
(canon, adopted name), and covet the soulstone stash. The research turned that into the uniform-equipment identity:
they took a quartermaster's stores *by the crate*. One gap remains and it is the orcs — **the bible never mentions
orcs.** Smallest extension: **the orcs are the goblins' hired breach-muscle**, big cousins out of the deep roads
under the mountains, brought up when the goblins needed dwarf shield-walls broken, and **paid in crates of plunder
— which is why their gear never fits.** The goblins kept the stores that fit; the orcs take wages in loot. This
answers the dwarf-gear provenance hook AND the approved inversion (goblins better-equipped than orcs) with one
stroke, and it mirrors the human Paid Swords bloc: the horde has its own mercenary problem. Goblin regiments are
named like a mine roster (level, shaft, crew); orc regiments are named for the job they were paid to do.

### Naming table

| id | shipped name | GW parentage | PROPOSED | alternate | rationale |
|---|---|---|---|---|---|
| `orc_reavers` | Orc Reavers | orcboyz (Orc Boyz) | **Gate-Breakers** | Crate-Paid Orcs | named for the job: they broke the dwarf gates. "Reavers" is generic epic-fantasy filler |
| `bruisers` | Orc Bruisers | biguns (Big 'Uns) — rename of a rename | **Span-Holders** | The Bridge Watch | the elite job in the hold: holding Kazan's Span, the bridge at the middle level where the war lives. Canon place, concrete duty |
| `ironback` | Ironback Veterans | blackorc (Black Orcs) — colour-swap rename, fails the test | **Forge-Hold Orcs** | Anvil-Takers | the rung name is right: the orcs who hold the forge level wear the fluted half-harness worn wrong (research t3) |
| `tuskbow` | Tuskbow Archers | arraboyz (Arrer Boyz) | **Sinew-Bows** | Orc Archers | orc-made kit for once — the one thing the stores couldn't fit to them is a bow, so theirs is hide and sinew. Names the object, human-register |
| `tusker` | Tusker Riders | boarboyz (Boar Boyz) | **Tusker Riders** (keep) | Deep-Road Riders | boar cavalry is broad-generic; the name states mount + role and carries no GW vocabulary. Keeping it also honors "renaming for its own sake is churn" |
| `stonehurler` | Stone Hurler | rocklob (Rock Lobber) — synonym swap | **Kazan Stone-Thrower** | keep Stone Hurler (D2 used it) | a dwarf-built engine, goblin-crewed, named for the hold it was looted from. Flag: D2 says "Stone Hurler" — if the council reads that as ruled, keep; my position is D2 named the *slot*, not the display name |
| `gloamgob` | Gloamwood Goblins | ntgoblin (Night Goblins) | **Gloamwood Goblins** (keep) | Gloamwood Levy | Gloamwood is a canon region; the name already reads as ours. The surface-goblin cousins of the Kazan professionals |
| `gobarch` | Goblin Archers | — | **Hold Crossbows** | Delver Crossbows | the dwarf crossbows fit goblin arms; the name says the weapon came with the hold. "Goblin Archers" is a species label |
| `fanatic` | Fanatics | **literal GW name** (Night Goblin Fanatics). Must die | **Stone-Touched** | Soulstone Bearers | repurpose, don't rename: goblins who handle the soulstone stash and are deranged/charged by it. Extends canon question #3 (what do the soulstones do?) without answering it, and replaces fungus-madness with our own madness |
| `cavehop` | Cave Hoppers | squigs — and research §2.4 **bans the squig menagerie outright** | **PARK in `_unused/`**; if kept: **Mine-Hound Packs** | Blind-Hound Packs | the identity is banned, not just the name. If game-design wants the slot, re-identity as handlers with blind cave-hounds — a mine animal, not a bouncing mouth |
| `wolfride` | Wolf Riders | **literal GW name** (Goblin Wolf Riders) | **Gloamwood Riders** | Mine-Wolf Riders | wolves out of the canon wood; avoids "Outrider" (reserved to Tegnar t1). Wolf stays — the mount is a horse-clone already planned |
| `gobsham` | Goblin Shaman | Night Goblin Shaman shape | **Stone-Speaker** | Delve-Priest | the caster is the soulstone specialist — same canon hook as the Stone-Touched, so the faction's magic has ONE source, the stash |
| `ashgar` | Warchief Ashgar | azgu — **the chain reads Azhag → Azgu → Ashgar.** A rename of a rename of a GW named character. Must die | **Warchief Karsk** | Warchief Drav | fresh personal name, hard single syllable, no GW orc phonemes (no Gor-, Grim-, Az-). He is the paid captain of the orc wage-companies |
| `horde_general` | Horde Warchief | orc_general | **Skarrag's Fist** | The Devourer's Herald | the king stays below with the stash; his enforcer commands the field. (Rejected "The Mouth of Skarrag" — Mouth of Sauron echo) |
| `troll` | Trolls | O&G roster echo (role) | **Trolls** (keep, stats-awaiting-model) | Under-Bridge Trolls | public-domain word, folklore older than GW. Keep |
| `giant` | Giant | O&G roster echo (role) | **Giant** (keep, stats-awaiting-model) | Pass-Giant | same |
| `wyvern` | Wyvern Flight | the ONLY read is "Warboss on Wyvern" | **PARK** | Wyvern Flight (if kept) | the word is generic but the slot is pure O&G. Nothing in our bible wants it; deferred model anyway. Cheapest scrub is the parking lot |

**Rung names judged** (`horde_tier_ladder.py` RUNG_NAME): orc t1 **Pit-Risen → Pit-Born** ("-Risen" must be
undead-exclusive vocabulary; two races rising is one race too many). t2 **Crate-Kit** — keep, it IS the provenance
hook in two words. t3 **Forge-Hold** — keep. t4 **Slab-Lord** — keep (the slab is the ruled torso language).
t5 **Warboss — GW word, cannot survive → Span-Lord** (lord of the bridge, the seat of power; parallels Slab-Lord).
Goblin: t1 **Delver** keep · t2/t3 shared keep · t4 **Hold-Guard** keep · t5 **Chief's Guard → Devourer's Guard**
(Skarrag is a king, not a chief; his canon epithet does the work).

---

## 3. THE LIZARDMEN — the Fen Kingdoms

**Identity (bible-grounded — with a flag).** **The lizardmen are absent from the world bible entirely.** The
shipped names (Mistfen/Dreadfen/Sunscale) and the research give them a culture — fen, bog iron, "iron is a rank" —
but no reason to exist or fight. Smallest extension, and it reuses the empty throne a third time: **the fens of the
human east were never conquered, only treatied.** The old kings swore fen-truces — boundary stones, reed-tithe,
no drainage past the stones. Treaties are sworn to a crown, and **the crown has been empty twenty years**: humans
drain margins and cut reed with no king to answer to, and the fen kingdoms enforce the dead truce themselves. They
fight a boundary war, not a conquest. Regiments are named by kingdom and by task — a hunt, a line of spears, a
vanguard — because a fen musters the way it harvests: by what is needed, in the amount the fen can spare. Iron is
rationed the same way; the Sunscale are not a place but **the iron-ranked caste across all kingdoms** — which is
why "Sunscale" alone among the shipped names is not a fen.

**The Kingdoms, named (plural, 3):**
| kingdom | ground | note |
|---|---|---|
| **Mistfen** | the northern shallow fens | already shipped in "Mistfen Hunters" — promote to kingdom |
| **Dreadfen** | the deep fen; the oldest kingdom, seat of the Fen-King | canon region (the bible/briefing's Dreadfen) — the castle and village on its edge are human; the fen interior was never theirs. Flag: this shared-border reading is an extension, cheap and consistent |
| **The Eelmark** | the tidal margin, the "-mark" (border-land) | invented, provincial-concrete, gives the third kingdom a different economy (eel-weirs, salt) without new art |

(Rejected as a kingdom: **Blackmere** — human roster history already used "Blackmere" for human regiments; making it
lizard ground creates a border dispute in the *data* as well as the fiction. The Eelmark costs nothing.)

### Naming table

| id | shipped name | verdict | PROPOSED | alternate | rationale |
|---|---|---|---|---|---|
| `misthunter` | Mistfen Hunters | clean | **Mistfen Hunters** (keep) | — | already the register the briefing orders kept |
| `dreadfen_spears` | Dreadfen Spears | clean | **Dreadfen Spears** (keep) | Dreadfen Line | keep; "Line" is the rung caption, the regiment keeps its spear |
| `sunscale` | Sunscale Vanguard | clean | **Sunscale Vanguard** (keep) | — | the iron caste leading from the front |
| `scaleguard` | Scaleback Guard | clean-ish | **Scaleback Guard** (keep) | Weir-Wardens | original; "Weir-Wardens" offered only if the council wants a task-name instead of a body-name |
| `fenrunner` | Fenrunner Skirmishers | clean | **Fenrunners** | Fenrunner Skirmishers | trim the redundant role word — "Fenrunner" already says skirmisher |
| `raptor_rider` | Raptor Riders | **wrong twice** (raptor rejected 8/24; mount is the fen-drake) | **Fen-Drake Riders** | Drake Lances | names the ruled mount. Id `raptor_rider` stays (ids are name-agnostic) but flag it for the eventual id-hygiene pass |
| `fen_behemoth` | Fen Behemoth | clean | **Fen Behemoth** (keep, stats-awaiting-model) | — | already the faction's power pick by D2 |
| `lizard_general` | Scale Lord | flat/generic | **The Fen-King** | The Sunscale King | kingdoms need kings; the battle general is the deep fen's own crowned figure, iron-ranked. Register matches "The Lord Warden" |

**Rung names judged** (`lizard_ladder.py`): **Mistfen Hunters t1 / Dreadfen Line t2 / Sunscale Vanguard t3 — keep
all three.** The ladder doubling as a tour of the kingdoms (shallow fen → deep fen → iron caste) is the tier system
teaching the setting for free.

---

## 4. THE TEGNAR — the Far-Ridden

**Identity (bible-grounded).** Canon: eight-foot beast-men (Frazetta redirect ruled 8/24 — orc-family, black hide,
not bears) riding huge horses; Genghis-horde conquest culture from The Lost Regiment; they take continents and
**keep subject peoples**; the in-game desert is their furthest outcropping, a *scouting camp*. They are a state,
not a monster race — disciplined, lamellar-armoured, tribute-bearing. The army on our board is therefore a
**reconnaissance in force**: the riders sent farthest ahead of a horde that has not yet decided to come (the bible
deliberately leaves invasion-vs-frontier `[OPEN]` — the roster must not answer it, and a scouting force doesn't).
Their regiments are organized around the thing the decree already made their identity: **the horse-tail standard.**

**The Tegnar's own terms (invented — "Umen" must die).** "Umen" is Forstchen's word — the Lost Regiment hordes
muster in umens (his spelling of the Mongol tümen). The briefing's test is explicit: from Lost Regiment → replace.
Proposal, one root, small system: the horse-tail standard is (real Mongol: *tuğ*) rendered in Tegnar as the **tug**;
the body of riders sworn to one standard is a **TUGAN**. A rider is *sworn to the tail*. This makes the shipped t3
name "Standard-Sworn" retroactively load-bearing — it is the literal translation of the Tegnar oath — and gives the
race a muster vocabulary that is theirs, flavored by the cultural model without lifting from the named source.
Subject peoples are **the Kept** (from canon "they keep subject peoples"); the tribute tokens on the t3 belt are
*tokens of the Kept*.

### Naming table (Tegnar has ZERO game-side regiments — these are births, not renames)

| proposed id | rung | PROPOSED | alternate | rationale |
|---|---|---|---|---|
| `tegnar_scout` | t1 | **Tegnar Outriders** | Far-Ridden Outriders | keep the builder's "Outrider" — plain English, correct job, and now reserved to this race (the goblin wolf unit renamed away from it) |
| `tegnar_line` | t2 | **Tugan Riders** | Sworn Riders | replaces "Umen Rider". The line of the tugan, under its standard |
| `tegnar_elite` | t3 | **Standard-Sworn** (keep) | Tail-Sworn | the builder name survives and gains its meaning: the oath is to the tug itself. t3 is the Tegnar ceiling by decree |
| `tegnar_general` | t3-cap | **The Far-Rider** | The First Lance | the commander of the furthest outcropping is, by title, the one sent farthest. Concrete, canon-grounded in "scouting camp", and it names the faction's posture without resolving the `[OPEN]` invasion question. (Noted: Stormcast "Farstriders" exists — different word, different shape; judged safe, alternate offered) |
| (heavy horse, model-side) | — | **the tugan-horse** (lore term only) | — | bred huge is canon in the source; no regiment entry until cavalry wave |

*(Ladder/manifest note: `tegnar_tier_manifest.json` "t2.name": "Umen Rider" and the unit id `tg_umen_rider` — the
DISPLAY name changes to Tugan Rider; the id/prefix is name-agnostic and stays until an id-hygiene pass, same law as
`raptor_rider`.)*

---

## 5. CROSS-FACTION VOCABULARY FENCES (new, proposed as law)

Each race owns words; no other race may muster with them. This is the naming equivalent of the armour separation table:

| word-field | owner | consequence enforced above |
|---|---|---|
| Risen · Barrow · Grave · Pall · Cortege · Gibbet | UNDEAD | orc t1 "Pit-Risen" → "Pit-Born" |
| Crate · Hold · Span · Forge · Pit · Delve | HORDE | — |
| Fen · Mist · Mere · Weir · Scale · Sun- | LIZARDMEN | — |
| Outrider · Tugan · Standard- · Far- · tail-words | TEGNAR | goblin "Wolf Riders" → "Gloamwood Riders", not "Outriders" |
| Crown · Provincial · Ninth · Warden (of offices) | HUMAN | undead general is a *Marshal*, not a Warden |

---

## 6. BIBLE CONTRADICTIONS FOUND / EXTENSIONS PROPOSED (all flagged, none silent)

| # | issue | proposal (smallest extension) | needs Caleb? |
|---|---|---|---|
| 1 | Undead live on a separate continent; the RTS fields them in the east | the Court's doctrine: *the unrited dead are its subjects wherever they lie* — Grave-Clerks work the east's lapsed barrows. One sentence, and it makes the twenty kingless years the undead's recruiting officer | Yes — it's a doctrine of canon characters (Viktor's court) |
| 2 | Orcs do not exist in the bible at all | orcs = deep-road mercenaries hired by Skarrag, paid in crates of dwarf plunder. Explains provenance + the ruled goblin/orc equipment inversion in one stroke | Yes — new race origin |
| 3 | Lizardmen do not exist in the bible at all | fen kingdoms of the east under lapsed royal fen-truces; they enforce a dead treaty | Yes — new race origin |
| 4 | Soulstones' function is `[OPEN]` (canon Q3) | Stone-Touched / Stone-Speaker *use* the stones without defining them — the `[OPEN]` stays open | No — deliberately preserves his open question |
| 5 | Tegnar invasion-vs-frontier is `[OPEN]` (canon Q5) | the roster is a scouting force; "The Far-Rider" titles the posture without answering the question | No — same |
| 6 | "Umen" is a Lost Regiment lift | tugan (from the horse-tail standard) | Adopted-by-default, his to overrule |
| 7 | Blackmere as a lizard kingdom would collide with human naming history | invented the Eelmark instead | No |
| 8 | skelwar/barrowward purple `faction_color` (banned) | verdigris `Color(0.36, 0.5, 0.44)` — the race's only chroma, per research | No — executing a standing fence |

---

## SUMMARY (10 lines)

1. **Spelling: Tegnar**, everywhere; add `"tegner"` alias so Caleb's typing resolves. Flagged, adopted-by-default.
2. **Undead = the Barrow Court's Eastern Levy**: twenty kingless years of lapsed funeral rites made the east's own dead claimable — the empty throne recruits for Viktor. No living necromancers: **Grave-Clerks** (lesser smart dead, from the bible's smart-royalty/brainless-mass split) raise and steer; D2 unit → "Grave-Clerk's Aides".
3. Undead names: Barrow-Sworn · Barrow Bows · **Pallbearers** (kills the Grave Guard shadow "Barrow Wardens") · The Cortege · **Gibbet-Risen** (raised hanged bandits) · The Grave Marshal · Vespera's Freed / The Shrouded. Purple → verdigris.
4. **Horde = Skarrag's Under-Hold**: bible gap closed — orcs are deep-road mercenaries *paid in crates*, which is WHY their gear doesn't fit and the goblins' does. Names: Gate-Breakers, **Span-Holders** (Kazan's Span), Forge-Hold Orcs, Sinew-Bows, Hold Crossbows, Gloamwood Riders, Kazan Stone-Thrower, Skarrag's Fist.
5. Three GW literals executed: **Fanatics → Stone-Touched** (soulstone-maddened — extends canon Q3, doesn't answer it), **Wolf Riders → Gloamwood Riders**, **Warboss (rung) → Span-Lord**; also Pit-Risen → Pit-Born ("Risen" is undead-only). **Ashgar must die** (Azhag→Azgu→Ashgar chain) → Warchief Karsk. **Park cavehop (squigs — banned identity) and wyvern (Warboss-on-Wyvern slot).**
6. **Lizardmen = the Fen Kingdoms, three named: Mistfen · Dreadfen · the Eelmark** (invented; Blackmere rejected — human naming history). Sunscale = the iron-ranked caste across kingdoms, not a place. They fight because the royal fen-truces died with the missing king — third faction powered by the empty throne.
7. Lizard names mostly KEEP (register already right): Fenrunners (trimmed), **Raptor Riders → Fen-Drake Riders** (wrong twice), Scale Lord → **The Fen-King**.
8. **Tegnar: "Umen" is Forstchen's word — replaced.** Their muster word is the **tugan** (the body of riders sworn to one horse-tail *tug*); ladder = Tegnar Outriders / **Tugan Riders** / Standard-Sworn (kept, now means the oath); general = **The Far-Rider** (scouting-camp canon; leaves invasion `[OPEN]` open). Subject peoples = "the Kept."
9. New proposed law: **vocabulary fences** — each race owns its word-field (Barrow/Risen undead, Crate/Hold horde, Fen lizard, Outrider/Tugan Tegnar, Crown/Provincial human), mirroring the armour separation table.
10. Eight bible extensions/contradictions logged in §6 — three need Caleb (undead doctrine, orc origin, lizard origin); two deliberately preserve his `[OPEN]` questions; zero decided for him.
