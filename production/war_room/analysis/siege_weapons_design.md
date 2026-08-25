# ANALYSIS — Unique Siege Weapons, Game-Designer + Writer Lens (2026-08-25)

Individual Sight phase. Query (8/24, HANDOFF item 5): "than work on the other races unique siege
weapons" — design one unique siege weapon per race, or argue for a different count.

**Headline finding, read this before the rest:** the premise doesn't survive contact with the
decrees already on the books. Of the four non-human races, **two are pillar-law barred from
having a siege weapon at all**, and **one already has one, unbuilt but fully decreed**. Only
**undead** is an actual design gap. The count this analysis argues for is **1 new design, not 4**.

- Horde already owns a siege weapon: `stonehurler` / **Kazan Stone-Thrower**, goblin-crewed,
  race-fixed to goblin by the D2 fix, flagged "the faction's ONLY one" in `analysis/game_designer.md`
  line 113. It has stats, a bloc, an ammo profile, and crew. What it does NOT have is a built
  model (II-b flag: `IOU (crew built, engine not)`). That's a build-queue item, not a design gap.
- Lizardmen are barred from **ALL artillery** by name, in the roster table itself (II-c): "What
  they lack, deliberately: firearms (decreed), ALL artillery... The behemoth is a faction's whole
  artillery budget on one model — cost it that way." A siege weapon for lizardmen is not an
  open design question, it's a rule reversal. Not mine to make.
- Tegnar are barred from siege **twice** — synthesis.md II-d ("No firearms, no artillery, no
  siege — a Tegnar player starves or storms") and `analysis/game_designer.md` line 178/200
  independently: "no artillery, no firearms, no siege — deliberate... Compensation: speed,
  stature, fear." Same situation: not an open design question.

Below: the one real design (undead), the confirm-and-flag for horde, and the two REJECTED
designs for lizard/Tegnar written up anyway — because "argue for a different count" means the
council should show why zero is correct, not just assert it, and because the rejected shapes are
worth having on record if a future pillar reversal ever reopens them.

---

## UNDEAD — the actual design gap

### Concept: **The Gibbet Frame**
A repurposed execution gallows on a cart — two raised uprights and a crossbeam, a chain-slung
throwing arm, a grave-weight counterweight. Not a cannon, not a trebuchet reskin with a bone
palette glued on: a gallows turned into a war engine, because the undead roster's whole lore hook
is the Barrow Court claiming the unrited dead of a kingless east — a gibbet is *where* the
unrited hang. The weapon is built from the same material the faction's identity is built from.

### Why THIS race's weapon (identity argument)
The council's one-gimmick law says this cannot be a Crown Mortar with grey paint. The undead's
one gimmick is **THE LEASH**: `crumbles=true`, `immune_to_psychology=true`, and the general's
`has_aura r30 +6` — the whole army's cohesion is a radius around a standing leader, not a morale
stat. Every other faction's siege piece is fire-and-forget once placed. The Gibbet Frame should
not be. Proposed mechanic: **the crew's reload/accuracy is undead's crumble rule turned inside
out** — full efficiency inside a leash aura (Grave Marshal r30, or the Grave-Clerk's Aides as the
already-decreed "secondary leash node"), degraded outside it. This is the one thing no other
faction's engine does: it makes *escorting the engine with command* a real tactical pattern,
because the piece is only as good as the leash reaching it. It is also the only siege crew in the
game that will not rout off the ropes when charged — DEATHLESS crew does not have a morale check
to fail. Every other race's gun crew can be scared off; this one has to be killed.

### Name candidates (vocabulary fence: Risen/Barrow/Grave/Pall/Cortege/Gibbet)
Checked against every name already spoken for (Gibbet-Risen, Pallbearers, Barrow-Sworn skin,
The Cortege, Grave-Clerk's Aides, Vespera's Freed/Shrouded — all taken):
- **The Gibbet Frame** (primary) — literal, distinct, unclaimed.
- **Grave-Weight** — leads with the counterweight, reads as a *thing that is thrown*, not just a
  frame; strong if the ammo becomes a gibbet-cage (see projectile note below).
- **Pall Engine** — plainest, safest, most generic-military of the three; fallback if the other
  two read too cute.

### 44px silhouette
**Vertical**, where every other siege piece in the game reads horizontal. Human field guns and
wagons are low barrel-and-carriage profiles; the horde's Stone-Thrower (artillery_catapult.tscn)
is a squat hunched basket frame. A gallows post-and-crossbeam is a tall narrow "T" — nothing else
in the five-faction silhouette set has that shape, so it self-identifies as undead before the
BONE color even resolves at minimap distance. Aged pale/bone-grey timber (sun-bleached gallows
wood, not the humans' dark-stained WoodBeam palette per `blender_notes.md`) keeps it legible
against dark ground even in silhouette-only rendering.

### Crew + existing crew reuse
10–12 skeleton bodies (reuse `bandit`/`skelwar` meshes — zero new character geometry). Bound to
the human crew's **push / load / haul** clip set, same zero-retarget arm/grip/clip/render
pipeline every other race is going through in Wave 0, with the **undead shamble personality
layer** already queued in synthesis.md §F.6 laid on top. This is the cheapest crew in the design
set: nothing here is new work the decree hasn't already scheduled — it's the model of the engine
itself that's new, not the people operating it.

### Projectile / effect implications
Indirect arc, AOE on landing — same ballistic family as Crown Mortar / Kazan Stone-Thrower
(`WeaponClass.MORTAR`), so it slots into the existing combat model without inventing a new fire
pattern. Payload: reclaimed grave-stones/cairn rubble is the safe default; **grave-weight as a
gibbet-cage of bones** is the flavor upgrade (no new ammo geometry needed if the counterweight
cage doubles as the visible "loaded" tell — same prop swings with every shot). Impact VFX should
read as grey dust/bone-shard burst, not fire or smoke — undead have no fire identity in this
roster, and it keeps the hit distinct from the human mortar's presumed powder-smoke burst and the
horde engine's presumed splintering-rock burst.

### What is sacrificed
- **The leash-tether mechanic is new engine surface.** `RegimentData` has no field today for
  "ranged effectiveness scales with distance to an aura source" — this needs an export var plus a
  combat_manager check, the same class of gap DA flagged for `stride_scale`. Ship the piece
  without it and you get a reskinned mortar that happens to be bone-colored — a real reskin, which
  breaks the one-gimmick law the query itself invoked. The mechanic is what earns the design; it
  is not optional polish.
- **It is still a brand-new hero prop**, unlike Wave 0's 128 armor pieces that already exist
  attached to nobody. Someone builds a ~1000-tri gallows-frame-and-cart at the PSX ceiling; the
  crew is free, the engine is not.
- If the leash-degrade mechanic is real, the base stat line has to be costed knowing it'll
  frequently run at partial effectiveness (escorted or not) — under-cost it and it's useless
  off-leash, over-cost it and it trivializes escort risk. That's a balance-pass line item, not a
  one-time number.

### Alternate shape flagged, not recommended as primary: **the ram**
Worth recording because it's the *more* identity-pure option, at higher engineering risk. No
faction currently fields a battering ram — Tegnar and lizard are locked out of siege entirely, and
the human/horde/undead rosters are all indirect-fire. A ram crewed by DEATHLESS bodies is a
sharper one-line pitch than the Gibbet Frame: **"the only wall-breaker in the game whose crew
can't be scared off the rope."** The human/horde crew equivalents presumably can rout under fire
(they're not immune_to_psychology); undead crew, mechanically, cannot. That is a real, non-reskin
difference that costs zero new tether logic — it falls straight out of `Personality.DEATHLESS`,
already shipped. Cost: it would be the first melee/contact siege unit in the game, and this
analysis has no visibility into whether wall-vs-unit contact resolution exists at all today —
that's a systems-designer/engine question, not a design one, and it's exactly the kind of unknown
that turns a design pass into an open-ended engineering pass. Named as Caleb's call below, not
adopted as the recommendation, because the throwing-engine sibling-to-existing-ART-units shape is
the safer bet for a single design slot.

---

## HORDE — already decreed, not a design gap

`stonehurler` / **Kazan Stone-Thrower** already exists as data: `bloc=goblin`, `race=goblin`
(post D2 fix), `MORTAR 10@150` (deliberately capped under the Crown Mortar's 165 so humans keep
the outrange edge), 10 goblin crew, `equipment_tier_cap=3`. `analysis/game_designer.md` line 113
calls it out explicitly as "artillery — the faction's ONLY one." That line matters: it means the
inversion identity is *goblins engineer, orcs don't get one* — orcs are muscle paid in ill-fitting
crates, not siege engineers, and giving them a second, orc-flavored siege piece would directly
contradict the "ONLY one" ruling and blur the exact inversion the roster was built to state.

**Recommendation: build zero new game design for horde.** The one open item is that the physical
model doesn't exist yet (II-b: "IOU (crew built, engine not)") — that's a build-queue item for the
next Blender pass, not a war-room design question. The crew already reuses the human push/load/
haul set with the **goblin hop personality layer** the decree already queues in §F.6, so the crew
side needs nothing further from this analysis either.

**44px silhouette (for the eventual build, not new law):** squat, hunched, goblin-scaled frame —
low and wide against the undead's tall-and-narrow Gibbet Frame and the human guns' longer, more
regular gun-carriage lines. Rust-ochre trim per faction color; wicker/hide basket construction
(matches the "crude wooden war-painted shields, goblin tidy wicker" language already queued for
the horde shield pass in HANDOFF item 1) keeps it visually the goblin's engine, not a stolen dwarf
one repainted — the inversion again: goblins didn't steal this design, they built it out of
scavenged crate wood, competently, which is the whole joke of the faction.

---

## LIZARDMEN — REJECTED, pillar law bars it

Synthesis.md II-c states it as roster law, not a soft preference: "What they lack, deliberately:
firearms (decreed), ALL artillery, heavy armor, heavy shock cavalry. The behemoth is a faction's
whole artillery budget on one model — cost it that way." This is load-bearing to the "iron is a
rank" identity — the whole lizard pitch is defense without armor, competence without metal
industry. A siege engine, however reskinned, is a piece of built metal-or-timber war machinery;
handing them one contradicts the exact thing that makes the faction read as itself.

**No design proposed.** The fen_behemoth (MONSTER, causes_fear, kills_per_wound 3, "their entire
D2 power pick — first monster built") already occupies the role the query is reaching for: it's
not artillery, it's a living answer to the same problem, and the roster already prices it that
way.

**Recorded but not recommended, for completeness:** if Caleb ever wants lizardmen to have *some*
wall-breaking answer without touching the artillery ban, the shape that survives the fence is
sapping, not shooting — Fen Kingdoms water-engineers undermining a foundation the way they'd
undermine a levee, not a crew loading a throwing arm. Working name **Weir-Breakers** (Weir is on
the lizard fence: Fen/Mist/Mere/Weir/Scale/Sun-) — a non-ART, non-MORTAR infantry-adjacent sapper
unit, not a siege engine at all, which is precisely why it wouldn't break the "ALL artillery"
line. This is not a recommendation, it's the honest answer to "is there any version of this that
doesn't require a pillar reversal" — flagged to Caleb as an open question below, not adopted.

---

## TEGNAR — REJECTED, double-decreed against it

Two independent sources say the same thing in the same words: synthesis.md II-d ("No firearms, no
artillery, no siege — a Tegnar player starves or storms") and `analysis/game_designer.md` lines
178–200 ("no artillery, no firearms, no siege — deliberate... you cannot reduce a wall...
Compensation: speed, stature, fear... deliberately [lacking] artillery, firearms, siege,
monsters"). This is the double-decree the query itself anticipated when it asked "how does ONE
PEOPLE ALL MOUNTED even do siege" — the council already answered that question once, and the
answer was **it doesn't, on purpose.**

The tempting move — a horse-drawn, mobile siege gimmick, because "mobile beats static" reads as
the on-brand Tegnar answer — has to be rejected precisely because it's tempting. The fastest,
hardest-hitting army in the game currently has exactly one real weakness: it cannot sit down and
grind a fortification, so a Tegnar player is forced to either starve a garrison out or accept a
storm's casualties. That weakness is the only check on a faction built from `game_designer.md`'s
own words to "dictate every engagement and refuse every bad one." Give them a mobile siege engine,
however clever the wrapper, and the faction stops having a real cost to speed — that is the
sacrifice this analysis is naming: the identity payoff of "a warband that hauls its gallows behind
the horse-tail standard" is real, but it is not worth what it removes.

**No design proposed.** The roster's already-decreed answer to "what does Tegnar do near a siege"
is `tegnar_footband` — "dismounted riders — the siege answer... a walking man that hits like light
cavalry" (II-d) / "the all-mounted statement inverted; the siege answer" (`game_designer.md` line
193). That is doctrine, not hardware: dismounting so walls and forests don't delete the faction,
not a way to reduce a wall. It's the correct shape of answer for a faction that is supposed to
starve-or-storm, and it's already shipped. Nothing further needed from this analysis.

---

## CROSS-RACE TABLE

| race | new siege design? | vehicle for the identity | status |
|---|---|---|---|
| Human | n/a (existing 9-piece roster, out of scope) | — | shipped |
| Undead | **YES — The Gibbet Frame** | leash-tethered reload; DEATHLESS crew never routs off the ropes | new design, this doc |
| Horde | **NO — already decreed** | Kazan Stone-Thrower, goblin-only per the inversion | data done, model IOU (build-queue item) |
| Lizardmen | **NO — pillar-barred** | fen_behemoth already the faction's siege budget | rejected, law holds |
| Tegnar | **NO — double-pillar-barred** | tegnar_footband already the decreed "siege answer" (doctrine, not hardware) | rejected, law holds |

**Recommended count: 1 new design authored (undead), 1 build-queue flag (horde model), 2 explicit
non-designs held against pillar law (lizard, Tegnar).**

---

## OPEN QUESTIONS — only Caleb can answer

1. **Gibbet Frame mechanic scope.** Ship it as a straight `WeaponClass.MORTAR` reskin now (cheap,
   ships this cycle, but is a reskin the one-gimmick law would technically forbid), or hold it for
   the leash-tether field to land in `RegimentData`/combat_manager first (right identity, real
   engine work, no ETA today)? This is the single biggest fork in the design.
2. **Gibbet Frame vs. the ram alternate.** Throwing engine (recommended — sibling to existing ART
   units, no new contact-resolution unknowns) or the DEATHLESS battering ram (sharper identity
   pitch, unknown engineering cost — is there wall-vs-unit contact resolution in the engine at
   all today)? Named above, Caleb's call.
3. **Weir-Breakers for lizardmen — reopen or leave closed?** The "ALL artillery" ban is
   intentionally airtight per II-c, and this analysis is not recommending a reversal. But if the
   faction is meant to have *any* answer to a wall short of "cannot," a non-artillery sapper unit
   (Weir-Breakers) is the one shape that survives the fence. Worth deciding now versus letting
   lizardmen simply be the faction that never reduces a fortification — which, notably, would make
   *two* of five factions (lizard + Tegnar) built around "cannot bombard," which may be more
   thematic overlap than intended and is worth a deliberate yes/no rather than a default.

---

## SUMMARY FOR THE RETURN MESSAGE
(also stated at the top of this file)
- Query asked for one siege weapon per non-human race; the decrees already on the books only leave
  **one real gap: undead**. Horde already has one (Kazan Stone-Thrower, unbuilt model only).
  Lizardmen and Tegnar are pillar-barred from siege entirely, independently confirmed in two
  documents each.
- **Undead design: The Gibbet Frame** — a gallows-turned-throwing-engine, DEATHLESS skeleton crew
  reusing human push/load/haul + the shamble layer, MORTAR-class AOE, vertical silhouette (unique
  in the five-faction set), reload/accuracy gated by proximity to a leash aura as the one-gimmick
  hook. Sacrifice: the leash-tether needs new `RegimentData`/combat code, or it's just a reskin.
- Horde: no new design — confirm Kazan Stone-Thrower is complete as data, flag its model as a
  build-queue item, and explicitly reject giving orcs a second siege piece (breaks "the faction's
  ONLY one" and the inversion it states).
- Lizardmen and Tegnar: no siege weapon designed, by pillar law, twice-sourced each. Alternate
  non-artillery answer sketched for lizard (Weir-Breakers, sappers not gunners) and flagged as an
  open question, not adopted.
