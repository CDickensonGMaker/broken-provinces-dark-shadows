# GAME-DESIGNER — INDEPENDENT ANALYSIS: THE FOUR NON-HUMAN ROSTERS (2026-08-24)

*(Overwrites the 8/19 human-roster analysis, which was executed into ROSTER_PLAN_2026-08-19.md
and the shipped .tres — nothing unrecorded was lost.)*

Ground truth read: briefing, armor decree 8/24, ROSTER_PLAN 8/19, race_armor_research.md,
tegnar_frazetta_brief.md, all 65 regiment `.tres`, `unit_catalog.gd` ALIASES, tegnar_tier_manifest,
the three ladder scripts, all config filenames, world_story_bible.md. Names below are register
sketches only — the writer owns names; every proposal is adopted-by-default and ids stay
name-agnostic.

## 0. THE STRUCTURAL PRINCIPLE — do not clone the human blocs

The humans got crown/provincial/paid because the empty throne demanded it. Copying that three-bloc
shape onto the other four would be the same mistake as copying Warhammer: structure without cause.
Each race instead gets ONE structural gimmick, taken from the bible, that does the work the blocs
do for the humans:

| faction | structural gimmick (the faction-select sentence) | source |
|---|---|---|
| Undead | **the leash** — a court of rank sustained by leadership; Vespera's wing refuses rank | bible: brainless masses, smart royalty, Vespera's rebellion |
| Horde | **the inversion** — two races, one armoury: goblins equipped right, orcs equipped wrong | bible: five levels of a dwarf hold taken by the crate |
| Lizardmen | **the registers** — harvest / grow / forge; iron is a rank | research §3.2, decreed |
| Tegnar | **one people, all mounted** — a small elite that is always cavalry-capable | bible + Forstchen; t3 ceiling shipped |

A player should be able to say in one sentence why each army plays differently, and the sentence
should be the gimmick. These also give the `bloc`-equivalent field values: undead
`court/vespera` · horde `orc/goblin` · lizard `mist/fen/sun` (register) · tegnar `horde` (single).

---

## 1. UNDEAD ARMIES — Viktor's Legions (+ the Vespera wing)

### 1.1 Mechanical identity

The undead are the attrition-chess army: **they never rout, but they crumble.** The current
`.tres` fake this with `base_morale = 100.0` on every entry — a hack that means undead simply
never test. Replace it: undead ship `immune_to_psychology = true` and a **crumble rule** — any
event that would break a living regiment (threshold breach, lost combat, general's-death shock)
converts to immediate, irrecoverable casualties instead of flight. The dead do not run; they come
apart. **The leash is the counterplay:** while the general (and the Necromancer's Aides, below)
stand, crumble is slow; kill the leadership and every Viktor regiment's crumble rate multiplies.
Fighting AS them: a slow, deliberate wall that trades bodies for time and never gives ground —
protect the leash and grind. Fighting AGAINST them: you cannot break them, so you either out-kill
them (expensive) or hunt the general — decapitation is this faction's designed weakness. They are
also the fear army: constant pressure on YOUR morale while theirs doesn't exist. Slowest speeds on
the board (walk 1.5 is already right), no skirmish line, thin ranged — all deliberate.
The plain-unbreakable alternative (no crumble cost) is rejected: an unbreakable slow army with no
failure mode dominates every grind and produces the board's most boring stalemates.

**Vespera's exemption is the mechanical statement of her ideology:** her dead are self-willed, so
they are NOT on the leash — the general dies and they do not care — but they cap at t2, never
cause fear (they are passive), and never field elites. A cheap, unglamorous tarpit that cannot be
terrorized off the field. That is "no rank" encoded in stats, not just in the absent t3 geometry.

### 1.2 Roster (9 entries, +1 optional)

| # | id | display (placeholder — writer's) | role | tier span | model | notes |
|---|---|---|---|---|---|---|
| 1 | `skelwar` KEEP | The Risen Line | line infantry | t1→t2 equip ladder | skeleton t1 Risen / t2 Barrow-Sworn + a/b/c | causes fear. The equipment ladder IS the rank ladder — Risen buys its way to Barrow-Sworn |
| 2 | `barrowward` KEEP | Barrow Wardens | elite line / anvil | born t3 | barrowward + b/c | grave-goods legion; fear; stubborn |
| 3 | `gravearch` KEEP | (barrow bows) | ranged | t1–t2 | skeleton body — **bow grip must be verified against the 34-piece undead armory; grips-are-master-data covers it if the bow mesh is the human's** | stat bug: armor 6 > skelwar's 3 — archers must not out-armor the line |
| 4 | `graveknight` KEEP | Grave Knights | shock cavalry | t3 | skeleton horse + rotted tack (BUILT) | causes TERROR; the one fast thing they own |
| 5 | `undead_general` KEEP | (the Grave Lord) | hero | t5-class | skeleton elite kit | dread_aura already wired; terror; **the leash node** |
| 6 | NEW `necraides` | Necromancer's Aides | artillery-substitute / support | — | none yet — decreed (D2) | ranged support + secondary leash node; keeps the musket human-exclusive |
| 7 | NEW `vespera_risen` | Vespera's Risen | chaff line / tarpit | v1 | vespera_risen + b (BUILT) | no fear, no leash, cheap; capped t2 |
| 8 | NEW `vespera_shrouded` | Vespera's Shrouded | heavy tarpit | v2 (cap) | vespera_shrouded + b (BUILT) | her ceiling; no t3 ever, per decree |
| 9 | opt NEW `revenant` | Grave Revenants | shock infantry | t3 | **model EXISTS** (`3_undead_revenant.json`) | fossil law says field what is built; either a small (20-model) elite shock unit or a Barrow Warden champion skin — I lean unit, DA may disagree |

**Defect to fix in the same pass:** `skelwar` / `barrowward` / `graveknight` / `undead_general`
all ship `faction_color Color(0.3, 0.1, 0.4)` — the banned purple (research §1.4). Replace with
the verdigris register: **Color(0.36, 0.50, 0.44)** (RGB 92/128/112 — the race's only chroma).
Also: NO undead unit currently sets `causes_fear = true`; the fear economy in §5 fixes that.

**What the undead lack, deliberately:** skirmishers, light cavalry, speed, any artillery beyond
the Aides. Compensation: unbreakability and fear. Give them reach or speed too and they are
strictly best.

---

## 2. ORC & GOBLIN HORDES — one armoury, two bodies

### 2.1 Mechanical identity

The horde is the numbers-vs-quality army where **the split runs against expectation and must be
felt in the stats, not just the silhouettes**: the goblins hold the fortress's own munition stock
and it fits — at equal tier a goblin regiment carries HIGHER `armor` and `defense` than the orc
regiment. The orcs are bigger and hit harder — higher `strength`, `attack`, `charge_bonus`,
`mass` — in gear that doesn't fit: their armor lags a full step behind their tier until t3+. So
the faction plays inverted from every fantasy horde ever shipped: **goblins are the anvil, orcs
are the hammer.** The goblin line holds — disciplined, armored, the professionals who took five
levels of a dwarf hold; the cowardly-vermin read is fenced (research §2.4) and their morale is
mid-high and steady. The orc mobs swing — devastating on the charge, brittle when flanked, morale
that surges winning and cracks losing (low `morale_save`, high charge numbers). Fighting AS them:
the deepest roster and the cheapest wage bill on the board; you win by weight, but your quality
units are lopsided specialists. Fighting AGAINST them: kill the orc momentum before it lands, and
the goblin line — solid but str-2/3 small — can be outfought by any human line that reaches it.

### 2.2 Roster (13 entries)

| # | id | display | role | race | tier span | model | notes |
|---|---|---|---|---|---|---|---|
| 1 | `orc_reavers` KEEP | (orc line) | line infantry | orc | t1→t2 (Pit-Risen→Crate-Kit) | orc t1–t2 a/b/c (BUILT) | armor LAGS tier; big charge bonus |
| 2 | `bruisers` KEEP | (orc heavies) | heavy line | orc | t3 (Forge-Hold) | orc t3 (signed) + b/c | the slab appears |
| 3 | `ironback` KEEP | (orc elite) | elite / general's guard | orc | t4→t5 (Slab-Lord) | orc t4–t5 (BUILT) | stubborn; still armor ≤ goblin elite at tier parity — the inversion holds even at the top |
| 4 | `tuskbow` KEEP | (orc bows) | ranged, volume | orc | t1–t2 | orc body; bow-grip flag as gravearch | strong draw: high str, LOW ballistic_skill |
| 5 | `tusker` KEEP | (boar riders) | shock cavalry | orc | t2–t3 | **awaiting boar clone** — keep statted (§6) | ur-donor clone list, ROSTER_PLAN §5 |
| 6 | `horde_general` KEEP | (Warboss) | hero | orc | t5 | orc t5 kit | |
| 7 | `gloamgob` KEEP | (goblin line) | line infantry / anvil | goblin | t1→t3 | goblin t1–t3 a/b/c (BUILT) | **the inversion's showcase: better armor+defense than the orc at every shared tier** |
| 8 | `gobarch` KEEP | (goblin bows) | ranged, accurate | goblin | t1–t2 | goblin body | higher BS than tuskbow, lower str — two ranged units, two jobs |
| 9 | NEW `gobguard` | (Chief's Guard) | elite foot | goblin | t4→t5 (Hold-Guard→Chief's Guard) | goblin t4–t5 **BUILT** | the inversion made undeniable: the horde's best-armored regiment stands 0.70 scale |
| 10 | `wolfride` KEEP | (wolf riders) | harass cavalry | goblin | t2 | **awaiting wolf clone** — keep statted | fast, cheap, anti-skirmish |
| 11 | `stonehurler` KEEP | Stone Hurler | artillery — the faction's ONLY one | **goblin** | — | goblin crew bodies (BUILT) | D2 decree; **fix `race`: currently "orc"** |
| 12 | `gobsham` KEEP | (soulstone caster) | caster — the faction's only one | goblin | — | goblin body | magic hook is canon: Skarrag + the soulstones. Writer to move the display off "shaman" |
| 13 | `troll` KEEP | (cave troll) | monster | horde | — | **no model — keep statted** (§6) | the hold's lower caves justify exactly one |

**Parked in `_unused/` under the fossil law (ids preserved, aliases intact, nothing deleted):**
`fanatic` (byte-identical stat duplicate of cavehop AND the loudest GW tell in the faction),
`cavehop` (squig menagerie — explicitly fenced, research §2.4), `giant` and `wyvern` (§6),
`ashgar` (legacy pre-schema named-hero `.tres` — no armor/mass/walk_speed fields, would trip the
equipment_tier -1 FAIL gate; a named orc hero can return later through the current schema).

**What the horde lacks, deliberately:** quality armor on its biggest bodies, artillery beyond one
goblin-crewed hurler, firearms, elite cavalry, fear. Compensation: the deepest roster and the
cheapest bodies on the board.

---

## 3. LIZARDMEN KINGDOMS — the fen rations its iron

### 3.1 Mechanical identity

"Iron is a rank" is a balance statement and the stats must honor it: **the lizard ladder tops out
lighter than everyone's** — Sunscale, their elite, caps `armor` BELOW the human t3 equivalent.
What the fen gives back is **defense without armor**: quilted fibre and the reed pavise live in
`defense` (parry/absorb), not `armor`, so the line units are hard to kill in a melee grind and
cheap to raise, but crumple to armor-piercing quality and cavalry mass. The army is an
ambush-and-attrition force: the widest skirmish layer of any faction (two skirmish units where
most factions field one or none), a defensive line that wins long grinds, one fast mount, and
**the Fen Behemoth as the entire top of their power curve** — the decreed D2 answer: no
musket-substitute, no artillery, nothing; the behemoth IS the power pick. Fighting AS them: you
never win a stand-up quality fight; you bleed the enemy on the approach, tarpit them on the
quilt-line, and drop the behemoth on the decisive flank. Fighting AGAINST them: their line is
softer than it looks IF you can reach it through the screen — and you must budget an answer to a
fear-causing monster or your own line folds when it arrives.

### 3.2 Roster (8 entries)

| # | id | display | role | tier | model | notes |
|---|---|---|---|---|---|---|
| 1 | `misthunter` KEEP | Mistfen Hunters | skirmish ranged | t1 | mistfen_hunter + b/c (BUILT) | fix: current stats are a human-crossbow clone; re-stat as light dart/shortbow — fast, fragile, numerous |
| 2 | `fenrunner` KEEP | Fenrunners | fast melee skirmish / flanker | t1 | mistfen-rung body, cord harness | highest foot run_speed in the faction |
| 3 | `dreadfen_spears` KEEP | Dreadfen Line | line infantry, anti-cav | t2 | lizardman_spearman + b/c (BUILT) | quilted jacket register |
| 4 | `scaleguard` KEEP | (pavise line) | defensive anvil | t2 | spearman body + reed pavise | HIGH defense, LOW armor — the register encoded in two numbers; the pavise is the 44px tell |
| 5 | `sunscale` KEEP | Sunscale Vanguard | elite | t3 — the ceiling | sunscale_vanguard + b/c (BUILT) | bog-iron cap: armor tops out below the human elite. The ochre accent lets a player count the elite in a formation — a faction accent doing mechanical work |
| 6 | `raptor_rider` KEEP id | (fen-drake riders) | light/medium cavalry | t2 | **fen-drake quadruped monitor** (decreed; horse-clone queued) | id kept under the name-agnostic law even though it is wrong twice — the display renames, and id churn costs loadout/save refs and buys nothing. Flagged for Caleb only if he objects |
| 7 | `fen_behemoth` KEEP | Fen Behemoth | monster / power pick | — | **no model — KEEP statted** (§6; the strongest keep of all) | already the only causes_fear=true entry in the data; terror-at-close is systems' call |
| 8 | `lizard_general` KEEP | (Sunscale sovereign) | hero | — | sunscale kit | priest-king register (the croc-cult anchor) — the writer's to name |

**What the lizardmen lack, deliberately:** firearms (decreed), ALL artillery, heavy armor, heavy
shock cavalry. The behemoth is the compensation and must be costed like a faction's whole
artillery budget spent on one model.

---

## 4. TEGNAR HORDES — few, huge, fast

### 4.1 Mechanical identity

The Tegnar are the small-elite-fast army and every shipped number says so: **t3 is the ceiling**
(no t4/t5 exists), **~2.93 m stature**, **move speed ×1.6256 vs human — PARAMETERIZED,
engine-side, never hardcoded** (the decree's skating warning), heavy horse ×1.56 shipped, and
**every regiment is mounted-capable** because there is one people and it rides. Encode small-elite
in the economy: Tegnar regiments field at reduced headcount (order 20–24 against the human 40) at
premium cost — the Forstchen read is a horde of giants that is somehow always outnumbered locally.
Fighting AS them: the fastest army in the game and the hardest-hitting cavalry per model — you
dictate every engagement and refuse every bad one, and you lose if you ever get pinned, because
you cannot absorb casualties and you cannot reduce a wall: **no artillery, no firearms, no siege —
deliberate.** A Tegnar player must starve or storm, never bombard. Fighting AGAINST them: fear
management and pinning — they cause fear by stature alone, and the counterplay is anvils,
anti-cavalry spears, and ground where speed is worthless. The foot entry exists because
all-mounted-capable cuts both ways: dismounted Umen at ×1.6256 walk at human-cavalry pace, so
walls and forests do not delete the faction — but on foot they are shieldless line infantry with
a lamellar ceiling, and beatable.

### 4.2 Roster (5 entries + 1 optional — ALL ids NEW; Tegnar has zero game-side regiments today)

| # | id (NEW) | display | role | tier | model | notes |
|---|---|---|---|---|---|---|
| 1 | `tg_outrider` | Outriders | skirmish horse archers | t1 | umen t1 a/b/c + heavy horse (BUILT) | the heavy recurve bow is the language's third weapon; harass, feigned flight |
| 2 | `tg_umen` | Umen Riders | line cavalry | t2 | umen t2 + horse | sabre; the workhorse |
| 3 | `tg_sworn` | Standard-Sworn | shock elite cavalry | t3 (ceiling) | umen t3 + horse (t3 lamellar barding) | lance register; causes fear; the horse-tail standard pole is flagged not-built in the manifest — flag it, don't promise it |
| 4 | `tg_footband` | (dismounted Umen) | fast line infantry | t1→t2 | umen bodies on foot | the all-mounted statement inverted; the siege answer |
| 5 | `tegnar_general` | (the warlord) | hero | t3 kit | umen t3 set | **YES, Tegnar gets a general**: `UnitCatalog.GENERALS` maps one per faction, every battle needs a command node, and the fear economy needs its terror piece. New GENERALS row required |
| 6 | opt `tg_footbow` | (dismounted bows) | ranged infantry | t1 | umen t1 + recurve | take only if sieges demand foot shot; otherwise dismounting Outriders is a later system, not a roster entry |

Spelling: Caleb types "Tegner"; the decrees and the bible say **Tegnar** — use Tegnar everywhere
(flagged per the briefing).

**What the Tegnar lack, deliberately:** artillery, firearms (double-decreed), siege, monsters,
cheap bodies, t4/t5. Compensation: speed, stature, fear, and per-model quality at tier parity.

---

## 5. THE FEAR ECONOMY — one currency, spent sparingly

Fear only means something if most of the board doesn't cause it. Proposed assignment, whole game:

| causes fear | causes terror | neither |
|---|---|---|
| undead line (skelwar, barrowward, gravearch), all Tegnar regiments (stature), fen_behemoth | graveknight, undead_general, tegnar_general (behemoth-at-close at systems' discretion) | ALL humans, ALL horde, all lizard foot, **Vespera's wing** (passive — her ideology in one flag) |

The horde deliberately causes no fear — numerous, not dreadful. Humans are the baseline that
feels all of it, which makes fighting the undead or Tegnar AS humans a different game from
fighting the horde — exactly the per-faction contrast this council was convened for.

---

## 6. MONSTERS WITH `.tres` AND NO MODEL — the ruling

Principle: **keep statted only what a standing decree or a queued build already depends on; park
everything that exists only because Warhammer had one.** Tradeoff named: statted-but-unmodeled
entries are exactly the version-drift the RECON lessons warn about — the mitigation is that
every keep below has a named trigger, not a vague someday.

| id | ruling | why |
|---|---|---|
| `fen_behemoth` | **KEEP statted — first monster built** | a D2 decree depends on it; the lizard faction is incomplete without its power pick |
| `tusker` | **KEEP statted** | not a monster — boar cavalry; the boar is on the ur-donor clone list (ROSTER_PLAN §5) beside wolf and bone-horse, so the model is queued, not hypothetical |
| `troll` | **KEEP statted** | the horde's one monster; canon hook exists (the hold's lower caves); fix `race` from "horde" |
| `giant` | **PARK in `_unused/`** | no bible hook, duplicates the troll's role; one monster per faction is the discipline. Returns if Caleb writes it a reason |
| `wyvern` | **PARK in `_unused/`** | flight is an unbuilt mechanics class (its weapon_class 8 / BS 16 breath fields touch systems nobody has), it is the Warhammer warboss-mount tell, and no lore hook exists |

Parked ids are never deleted (fossil law) — `_unused/` with the alias table intact keeps any of
them one move from returning.

## 7. ROSTER SIZE — why the others don't need 18

Humans: 18. Proposed: **Undead 8 (+1 opt) · Horde 13 · Lizardmen 8 · Tegnar 5 (+1 opt).**
The humans are the protagonist faction of a campaign economy — their roster carries three blocs, a
recruitment story, and the entire equipment-ladder customer base. The non-humans are opponents
first, playable armies second; their variety budget is better spent on the a/b/c intra-regiment
look variants (Caleb's own 2–3-variants ruling) than on roster width. **Tradeoff named:** if a
non-human faction is later promoted to full campaign-playable, 8–13 entries will feel thin against
18 — the answer THEN is widening that faction through its structural gimmick (a second Vespera
wing, a dwarf-turncoat horde entry, a Sunscale priest line), not padding now. Padding now
recreates the unmodeled-stats drift this council exists to clean up. The horde runs widest (13)
because it is genuinely two races; Tegnar runs narrowest because small-elite IS the faction.

## 8. TYPING/STAT BUGS TO FIX IN THE SAME PASS (found in the `.tres`)

1. Banned purple `faction_color` on 4 undead files → verdigris Color(0.36, 0.50, 0.44).
2. `base_morale = 100.0` as fake morale-immunity on every undead entry → real
   `immune_to_psychology` + the crumble rule (systems-designer to spec the rate; the leash
   multiplier is the design requirement).
3. `gravearch` armor 6 vs `skelwar` armor 3 — the archers out-armor the line; invert.
4. `misthunter` and `gobarch` are near-identical human-crossbow stat clones — re-stat per role.
5. `fanatic` ≡ `cavehop` byte-identical stats — both parked anyway.
6. `stonehurler.race` = "orc" → "goblin" (D2: goblin-crewed).
7. `troll` / `giant` / `wyvern` carry `race = "horde"` — not a race; normalize.
8. `ashgar_regiment.tres` is pre-schema (no armor/mass/walk_speed; legacy `speed` field) — it
   would trip the equipment_tier -1 FAIL gate; park.
9. No undead entry causes fear today; only `fen_behemoth` does — apply §5.
10. `equipment_tier` is absent from every non-human file read — each ships -1 = FAIL-on-unset.
    The re-stat pass must set it explicitly on every entry it touches.

## 9. WHAT NEEDS CALEB (surfaced, not filed)

1. **The crumble rule** — never rout, crumble instead, leadership death multiplies it. It is the
   undead's entire feel and a mechanics commitment.
2. **Goblins as the horde's anvil and elite** (`gobguard`) — the inversion in stats means the
   horde's best armor stands on its smallest bodies. He approved the art knowingly; this is the
   stats version of the same call.
3. **`giant` and `wyvern` parked; `troll` kept.** And `revenant`: its own small elite regiment,
   or a Barrow Warden champion skin.
4. **Tegnar reduced headcount (20–24) at premium cost** — small-elite as economy, not just art.
5. **Keep the `raptor_rider` id** under the name-agnostic law, or pay the churn for a clean id.
