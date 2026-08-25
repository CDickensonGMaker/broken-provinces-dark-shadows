# SIEGE WEAPONS FEASIBILITY — Technical Director + Blender-Feasibility lens
INDIVIDUAL SIGHT phase. War room query: unique siege weapons per race, five factions.
Read-only pass: Blender GLB inspection (headless, no saves), file/config audit. No .tres/.blend/code edited.

## FLAG FOR THE ARBITER BEFORE ANYTHING ELSE

**The query conflicts with the same day's roster decree.** `production/war_room/analysis/game_designer.md`
(2026-08-24, this project's own five-faction roster council) rules, per race, "what X lacks,
deliberately":

| Race | Roster decree says about artillery/siege |
|---|---|
| Human | (has it — 4 regiments already wired, see Q1) |
| Undead | "lack, deliberately: skirmishers, light cavalry, speed, **any artillery beyond the Aides**" — `necraides` is ranged-support, explicitly NOT artillery |
| Horde (goblin) | `stonehurler` "artillery — **the faction's ONLY one**" — one engine, goblin-crewed |
| Lizardmen | "lack, deliberately: firearms (decreed), **ALL artillery**, heavy armor, heavy shock cavalry" — the Fen Behemoth is the decreed substitute for a whole faction's siege/artillery budget |
| Tegnar | "lack, deliberately: artillery, firearms (double-decreed), **siege**, monsters, cheap bodies, t4\t5" — "no artillery, no firearms, no siege — deliberate," "never bombard" |

So as the roster stands, only **two** of five races are supposed to have a siege engine at all
(human: four; horde: one). If "unique siege weapon per race" is a live order it **overturns**
three of that decree's own "lacks, deliberately" clauses — clauses the same council wrote as
faction-identity compensation (undead get unbreakability+fear instead of guns; lizardmen get the
behemoth instead; Tegnar get speed instead). That trade only works if the missing category stays
missing. This is the Arbiter's call, not mine — I answer the technical question for all five below
so the ruling has real numbers either way, but I am flagging that granting Tegnar or Lizardmen an
engine spends a pillar, not just a Blender budget.

---

## Q1 — What the human siege pipeline actually is today

It is **two disconnected systems**, not one:

**A) The crew is a normal PSX unit config.** `tools/blender/units/configs/11_human_siege_crew.json`
derives from `he_spearman_body` on `PSXRig_siege_crew` (41 bones, armature_scale 1.0), one belt
piece of armour, kettle helm (unmodified — "an edit here would be invention"), **hands empty, no
weapon object at all**. Anim block: `HE_unarmed_idle/walk/run`, `HE_kneel_idle` for `work`, the
standard four death directions, hit react, turn L/R — all shared idiom clips, zero new animation.
`exports_glb: false` — it has not gone through the new GLB/VAT export pass yet, unlike the rest of
the human roster's first-10 delivery list.

**B) The gun is not a unit at all — it is a bare prop wired straight onto `RegimentData`.**
`RegimentData.artillery_model: PackedScene`, `artillery_pieces_count` (guns in the battery, default
4), `artillery_spacing` (world units between guns — comment: "Cannon 5.0, Mortar 4.0, Catapult
7.0"), `artillery_model_direction`. Four live human regiments use this: Crown Mortar
(`mortar_regiment.tres`), Crown Field Gun (`grtcanon_regiment.tres`), Ribault Wagon / volley gun
(`vollywag_regiment.tres`), Crown War Wagon (`war_wagon_regiment.tres`). All four point at
`assets/models/3d units/*.glb`.

I inspected those GLBs headless (import, measure, discard — nothing saved):

| GLB | tris | objects | materials | textures | rig/anim |
|---|---|---|---|---|---|
| `great_catapult.glb` | 372 | 24 | Stone, Rope, Wood_Dark, Wood_Main (flat, no image) | none | none |
| `great_cannon.glb` | 1,754 | 31 | DarkWood, Bronze, Iron (flat) | none | none |
| `medieval_mortar.glb` | 1,256 | 23 | DarkWood.001, Iron.001, Bronze.001 (flat) | none | none |
| `volley_gun_wagon.glb` | 2,432 | 54 | Wood, Metal (flat) | none | none |
| `war_wagon.glb` | 3,136 | 105 | Wood, Metal (flat) | none | none |
| `great_cannon_war_wagon.glb` | 5,630 | 201 | 7 flat materials | none | none |

Every object name is a primitive (`Cube.NNN`, `Cylinder`, `Torus`, `Wheel_N`, `Spoke_N_N`,
`Shingle_r_c`) — this is a **parametrically generated "Model Zoo" pack**, not hand-modelled, not
painted, no UV art at all (flat Principled BSDF colours only). No armature, no baked actions on
any of the six. The catapult carries a mesh object literally named `ThrowingArm` — I grepped the
whole codebase for it: **nothing ever rotates it.** Firing is a projectile spawned from a fixed
muzzle point (`scenes/artillery_test_controller.gd`); the arm is decorative geometry that has
never moved in-game.

**How it renders at 44 px / battle scale:** it doesn't go through the crowd system at all. The new
renderer decree (`analysis/d1_godot_specialist.md`) ports "artillery crew arcs" and
`set_artillery_crew_mode` **verbatim** from the old code — crew figures are staged in an arc around
a static gun, not welded to it, and the gun itself never enters `Formation3D`/MultiMesh. A battery
is: N gun-prop instances (N = `artillery_pieces_count`) placed `artillery_spacing` apart, each with
its own ring of crew soldier-figures rendered through the *normal infantry path* (same
COLOR_0/VAT/PSXRig pipeline as any other unit — the crew in the current build just hasn't been
exported yet).

**This is the pattern every race clones**: crew = a unit config (cheap, standard, zero-retarget
onto race idiom clips) · gun = a standalone static prop, never a unit, never in the manifest, never
VAT-baked.

---

## Q2 — Donor inventory per race, per part

I searched the only two places donor geometry can come from: `assets/models/` (existing GLBs,
including the six above) and `D:\Projects\Asset COllector\` (armory/mounts/armor donor libraries).
**There is no wheel/frame/cart/engine donor category in Asset Collector at all** — its only
donor folders are `armory/donors_cc0` (one CC0 weapons OBJ pack — a shield, that's it — plus a
skull OBJ) and `mounts/donors_cc0` (one Quaternius horse). Nothing wheel- or frame-shaped exists
outside the six legacy GLBs above.

| Part | Existing donor | Nearest cut where missing | Cost |
|---|---|---|---|
| **Frame/carriage** (all races) | The six legacy Model Zoo GLBs (WoodenBase, A-frame, side rails, wagon bed) — flat-shaded, 372–5,630 tris/engine, no paint | none other exists in the project | Reuse as the donor **frame** for every race; re-skin (paint atlas cells + UVs the geometry currently lacks) rather than remodel from scratch. This is the only path that doesn't invent geometry. |
| **Wheels** | `war_wagon.glb`/`great_cannon_war_wagon.glb` Wheel/Hub/Rim/Spoke sets (96–332 tris/wheel) | same donor, decimated | Human/horde/undead can share this wheel donor once re-skinned per race palette; a wheel is race-neutral enough that one donor covers three races cheaply |
| **Throwing arm / bow-arm** | `great_catapult.glb` `ThrowingArm`/`ThrowingArm.001`/`Spoon.001` (12–56 tris) | same donor | Geometry exists but has never animated (see Q1) — reuse the shape, the animation is new work regardless of race |
| **Ammunition** | `catapult_projectile.glb`, `Projectile` object embedded in `great_catapult.glb` (36 tris), `CannonHollow`/ball geometry on cannon/mortar | same donors | Race reskin only — a rock is a rock, a shell is a shell |
| **Human dressing** | Human armour/weapon library (`Asset COllector/armory`, `armor`) — full, race already painted, race sheet has headroom (human unit sheets ship 0.144–0.306 MB against the 1 MB ceiling per `blender_notes.md`) | — | Cheapest race by far: dressing is bolt-on plate/cloth from an existing library |
| **Horde dressing (rust-ochre scrap/wood)** | The legacy GLBs' own Wood_Dark/Wood_Main/DarkWood materials are already close to the horde's decreed rust-ochre palette; `hd_units_sheet` (1228×903) is ~**85% empty canvas** per `blender_notes.md`'s 2026-08-24 lizard/horde entry | none needed | Cheapest reskin of the five — retone the existing flat materials toward rust-ochre and paint two new cells into the free canvas for crew face/hands. **`stonehurler_regiment.tres` currently points at the bare, unretoned `great_catapult.glb`** — today's "goblin" siege engine is visually the stock catapult, not race-unique at all. This is the actual gap the query is naming. |
| **Undead dressing (bone)** | Skeleton character bodies already shipped (undead roster, not opened per this brief's scope, but their bone material/tone is already an established, measured palette per `blender_notes.md`) + `armory/donors_cc0/skull-obj/skull-Low4K.obj` | Bone struts in place of wood beams: cut ribs/femurs off the existing skeleton donor geometry the same way helms are vertex-edited off one donor (house law) | Feasible **only if the necraides-is-not-artillery ruling is overturned** — see the flag above. If it stands, there is no undead engine to dress. |
| **Lizard dressing (shell/hide from dead animals)** | Lizard armour library exists with "dead-animal provenance" per-piece tracking (`lizard_ladder.py`, `race_armor_research.md`) — built for body armour, not for cladding a wooden frame, but the same donor animal-hide/shell assets could clad a frame's surface the way armour plates clad a body | New cut: shell/bone plate shapes adapted from armour-piece donors to flat frame panels | Feasible technically; **decreed out of scope** ("ALL artillery" lacking is deliberate) |
| **Tegnar dressing** | No siege vocabulary exists anywhere for Tegnar — no wood/metal palette established, no donor searched-for because none was ever wanted | Would need a fresh donor search (none in Asset Collector today) | **Decreed out twice** ("artillery... siege — deliberate," "never bombard") — building anything here is the single most direct pillar violation on this list |

---

## Q3 — Crew attachment: recommend ONE architecture

**Recommend the work-point/arc pattern already implemented, not a SEAT bake.** Reasons, from what's
actually in the code, not from a green-field choice:

1. `RegimentData.artillery_pieces_count` counts **guns**, not crew — the crew are a separate figure
   population rendered through the *ordinary infantry path* (same COLOR_0/VAT/PSXRig contract as
   any line unit), staged in arcs around each static gun. The renderer decree ports this "artillery
   crew arcs" logic **verbatim** — it is not a decision left open, it is standing architecture.
2. `he_siege_crew`'s own config confirms the crew is a self-sufficient unit: it has its own body,
   armature, helm, and clip set (idle/walk/run/**work**=`HE_kneel_idle`/deaths/hit/turns) — it does
   not need a bone offset or seat fit from the gun at all. Compare to cavalry, where the mount
   **is** the whole cost and rider+mount bake to one merged rig — a siege gun has no skeleton to
   merge onto; SEAT-style baking has nothing to attach to.
3. A gun batch is 1–4 static props per regiment (never hundreds), so it never needs MultiMesh/VAT
   treatment the way a 200-man crowd does. Crew figures, by contrast, DO need the crowd pipeline
   because there can be several crews per battery.

**Zero-retarget clip binding**: every race that already has a body+PSXRig (human, orc, goblin,
skeleton/undead, lizard, Tegnar-on-foot) can bind `HE_kneel_idle`-equivalent idiom clips — the anim
block in `11_human_siege_crew.json` is literally named by idiom ("Clips are named by IDIOM, not by
unit — one clip serves every unit carrying that class of weapon," per `blender_notes.md`), so a
goblin/skeleton/lizard crew figure needs only that race's own kneel/unarmed-idle clip, which every
race roster built so far already has for its unarmed-adjacent poses. This is cheap **regardless of
which races end up with engines** — the crew cost was already paid solving the human case.

---

## Q4 — Tri + texture budget per engine

Precedent tri ceiling in this project: **1,000 tris is the existing hero-prop ceiling**
(`verify_undead_warrior.py` line 75, cited directly in `blender_notes.md`'s tier-ladder entry as
"a precedent in this repo rather than a number invented to pass" — t5 hero units sit at exactly
this number). A siege engine is exactly this class of asset: one hero-scale prop per regiment, not
a crowd unit, so **1,000 tris/engine is the right ceiling to inherit**, not invent.

Every legacy GLB **already exceeds it** except the catapult:

| Engine | tris | vs 1,000 ceiling |
|---|---|---|
| great_catapult | 372 | under, plenty of headroom for wheels/dressing |
| medieval_mortar | 1,256 | over by 256 — needs a decimation pass before reuse |
| great_cannon | 1,754 | over by 754 |
| volley_gun_wagon | 2,432 | over by 1,432 |
| war_wagon | 3,136 | over by 2,136 |
| great_cannon_war_wagon | 5,630 | over by 4,630 — this one is two engines merged, treat as reference geometry to cut from, never ship as-is |

None of these were budgeted against a hero-prop ceiling when built (they predate the PSX pipeline
entirely — Godot's own `.import` timestamps put them mid-May, before the 8/17–8/24 PSX push). Any
race adopting one of the four over-budget engines needs a **decimate + weld pass** before it is a
legal donor, not a straight reskin.

**Texture is the easier budget.** These GLBs carry **zero embedded images** (flat material colours
only), so there is no existing texture cost to inherit — a race reskin means composing a *new*
small atlas strip from scratch, same as any other unit gets. Measured free canvas where the notes
record it:
- Human: unit sheets ship at 0.144–0.306 MB against the 1 MB ceiling (21–48 rects, ~93K texels
  used out of a much larger canvas) — trivial headroom for a gun+crew strip.
- Horde: `hd_units_sheet` is 1228×903 with **~85% of the canvas empty**, explicitly measured and
  recorded 2026-08-24 — this is the most headroom of any race sheet in the notes, and it's exactly
  the race that already needs a reskin (see Q2).
- Undead/lizard/Tegnar: no siege-specific canvas measurement exists because none was ever
  needed — moot pending the Q-flag ruling.

**Verdict: yes, one shared siege atlas per race is feasible inside existing free canvas**, for the
races that have canvas measured (human, horde) — texture is not the constraint here, tri budget on
the borrowed frame geometry is.

---

## Q5 — Export/VAT: does a siege engine need its own row, and does the GLB contract cover it?

**No VAT bake is needed under the current design, and that's a real gap, not a non-issue.**

- The `ThrowingArm` never animates today (Q1) — if it ships static, a siege engine is a plain
  merged mesh with **no skeleton at all**, which the GLB_EXPORT_HANDOFF contract doesn't describe:
  every rule in that document (COLOR_0 2-bone skinning, VAT bone-matrix bake, armature-scale-on-
  object-node) assumes a skinned PSXRig figure. A static prop has none of that to satisfy.
- If Caleb *wants* the arm to swing (the geometry already exists and is named for exactly this),
  the right tool is a plain Godot `AnimationPlayer` on a 2–4-bone rig local to the prop, not the
  crowd VAT bake — VAT exists to solve *hundreds of instances* sharing one GPU-sampled clip set
  cheaply; a battery of 1–4 static-position guns never needs that, and forcing it through the VAT
  pipeline (245 KB/race texture read, manifest row, resolver entry) would be solving a
  crowd-scale problem for a per-regiment prop count of four.
- **The manifest's "mount flag" does not cover this**, and shouldn't be stretched to: mount flag
  exists for cavalry (rider+mount merged onto one rig, resolved through `UnitModelResolver`).
  Siege guns are never resolved through the manifest at all — they're a `PackedScene` wired
  directly onto `RegimentData.artillery_model`, a completely parallel path the manifest system
  doesn't know exists. That's fine as *architecture* (Q3's recommendation depends on it staying
  parallel), but **`GLB_EXPORT_HANDOFF.md` currently says nothing about siege props at all** — no
  tri ceiling, no texture ceiling, no temp-copy/hash-assert requirement stated for this asset
  class. Contract gap for the roster window to rule on explicitly: *does a siege-engine GLB have to
  pass the same temp-copy/hash-assert/≤1MB-texture law as everything else, even though it skips
  COLOR_0/VAT/manifest entirely?* My recommendation (not decreed): yes to temp-copy+hash+texture
  ceiling (those are cheap, universal safety rules), no to COLOR_0/VAT/manifest (those solve a
  crowd problem this asset doesn't have).

---

## Q6 — Timeline/risk ranking, five races

1. **Human — trivial.** Crew pipeline already built and config-complete; four gun props already
   exist and are already wired to regiments. Work is: decimate three of the four guns to the
   1,000-tri ceiling, paint a strip into existing headroom, ship. No new donor search, no new rig.
2. **Horde (goblin) — cheap, and it's the one that's actually broken today.** One engine, decreed,
   named, wired — but rendering the *stock, unretoned* human catapult. This is a reskin job against
   ~85% free canvas on a sheet that's already measured. Lowest technical risk of the whole list, and
   the highest-value fix relative to effort since it's the one currently shipping wrong.
3. **Undead (necraides substitute) — blocked on the ruling, not on Blender.** If the Arbiter reads
   "artillery-substitute" as licence for a prop (not a true engine — the roster decree is explicit
   that necraides is ranged-support, not artillery), bone-strut dressing off the existing skeleton
   donor is straightforward reuse of an already-solved craft (helm-style vertex edits off one
   donor). If it must be a full engine, that overturns "any artillery beyond the Aides" outright.
4. **Lizardmen — against decree, and the donor gap is real.** Shell/hide cladding is technically
   buildable from the existing armour-provenance library, but "ALL artillery" is named as
   deliberately absent and the Fen Behemoth is costed as replacing this entire budget line. Building
   an engine here both spends a pillar and quietly re-prices the behemoth's design rationale.
5. **Tegnar — highest risk, flatly against two separate decree lines.** Zero donor vocabulary exists
   (no wood/metal palette was ever built for this race because none was ever wanted), zero
   precedent, and the bible-level identity is "you cannot reduce a wall... never bombard." This is
   not a Blender cost problem — it is the one place on this list where "can it be built" and "should
   it be built" point in opposite directions.

**The single riskiest item overall is not a model — it's the decree conflict itself.** Every other
number in this file is cheap to fix (decimation, reskin, a strut donor). Building Tegnar or
Lizardmen siege engines before the Arbiter rules on the conflict risks shipping assets that get
retired the way the Warhammer sprites were retired on 8/24 — real Blender hours spent on a design
the council itself ruled out the same day.

## Bottom line for the Arbiter

- **Buildable now, low risk:** human (already there, needs a budget pass), horde (needs only a
  reskin of what's already wired).
- **Buildable, gated on a ruling:** undead, and only as a bone-dressed prop, not a true third
  artillery category.
- **Buildable, but it costs a pillar:** lizardmen, Tegnar. Recommend the roster decree stands and
  these two stay without engines unless Caleb explicitly overturns his own 8/24 ruling.
