# D1 DEVIL'S ADVOCATE — Against the Baked-Vertex-Animation Crowd Plan (2026-08-24)

Caleb's ruling stands and is not relitigated here: **3D soldiers on the battlefield**. This
attacks the HOW: the VAT-MultiMesh + skeleton-LOD + persistent-corpse + pooled-gib plan the
sibling architects are speccing. Findings ranked by severity. Every claim cited.

---

## SEV-0 — THE COUNCIL DOESN'T EVEN AGREE WHAT ENGINE THIS PROJECT RUNS

The council brief says **Godot 4.6, no binary on this machine**. The project itself says
otherwise: `project.godot:19` → `config/features=PackedStringArray("4.7", "Forward Plus")`.
Someone already opened or configured this project for 4.7. Under the pinned-version law
(never open a project with another version — a wrong-version open rebaselines `.godot/`,
uids, and imports silently), the FIRST act of this program — which binary lands in
`_tools\` — is a decision **only Caleb can make**, and the two candidate answers are both
currently asserted by different artifacts.

And until that binary lands, **almost everything both architects are speccing is
unknowable**. Say it loudly:

- VAT shader compile behavior on Forward+, on his GPU: unknowable.
- MultiMesh buffer-upload cost at 3,200 instances/frame from GDScript: unknowable.
- Skeleton-LOD promote hitching: unknowable.
- Whether ANY of it is even needed: unknowable — because **the sprite baseline was never
  measured either**. `EA_SCOPE_AUDIT_2026-08-19.md` M12: *"Measure 40v40 on his GPU...
  Currently unmeasured; only headless sub-realtime numbers exist."* That measurement never
  happened. The project has **no baseline frame number for any renderer at any scale**.

A month of renderer spec written before one frame is measured is the same failure class the
EA audit already named (scope warning #1: *"an art program measured by its own gates instead
of by shipped pixels"*). The renderer program is one design doc away from repeating it.

**Demand:** the plan's first milestone is not code. It is: (1) Caleb rules the binary
version; (2) binary lands in `_tools\`; (3) Gate B0 below runs. Everything else is queued
behind that.

---

## SEV-1 — THE PERF WALL IS NOT WHERE THE PLAN IS LOOKING

### What the plan worries about vs. what the codebase says

The crowd's raw draw cost is the *least* scary number on the board. Real tri counts from the
model READMEs (`assets/models/units/human_empire/README.md`, `undead_army/README.md`):
**574–895 tris per man** (skeleton 518, barrow warden 832). 3,200 men ≈ **2.2M tris** — a
2016-class GPU eats that at 60fps without impostors, without LOD, without heroics. This is
the single biggest fact in the plan's favor and the plan should be honest that it mostly
neutralizes the "Total War needs impostors" instinct: Rome needed impostors because 2004
GPUs met 1,000-tri men; we are shipping PSX men on modern hardware.

The walls that WILL bite, ranked:

1. **GDScript per-instance writes — the cost we already pay, doubled.**
   `sprite_formation.gd` calls `_multimesh.set_instance_transform()` per man per frame
   during transitions (:644), ground-height application (:1644-1658), obstacle push
   (:1575-1597), scatter (:1370-1372) — plus `set_instance_custom_data` per direction
   change (:1305-1308, which at least dies with sprites). At 3,200 men marching that is
   3-6ms of pure GDScript call overhead **today, with sprites**. VAT changes none of this —
   the transforms still move the same way — and adds per-instance custom-data writes for
   clip index/phase on every state change. If the plan's answer to anything is "more
   per-frame GDScript per man," it has already failed. The mitigation that matters (batch
   `multimesh_set_buffer`, or move the slot solver to C#/compute) must be in the spec, not
   discovered in week 3.

2. **The LOD promote thrash.** Skeleton-LOD means: camera pans along a battle line at max
   scroll speed → dozens of regiments cross the promote boundary per second → Skeleton3D
   instantiation + skin binding + (first time) pipeline compile, per promotion. The current
   sprite LOD (:85-90, :342-355) only changes *update intervals* — promotion cost ~zero.
   The new plan's promotion cost is a scene-tree mutation. This is the hitch class players
   clip and post. Pool and pre-warm, and Gate V2 below measures it.

3. **The sim, which was never the renderer's fault.** The 8/1 audit
   (`AUDIT_2026-08-01_full.md:62`): 45 `_process` implementations, per-soldier morale
   O(soldiers) per event (`unit_morale.gd`, 682 lines), `get_nodes_in_group` in enemy
   search (`regiment.gd:1823`). "Design targets 200–1,500 soldiers" was the measured
   envelope (:61). The roster decree's battles at 80 regiments / ~3,000+ men are **2×
   beyond anything this sim has ever run**. If 80v80 chugs, the new renderer will be
   blamed for the old sim. Without Gate B0 the two are unseparable.

### The measurement gates (pass/fail numbers, named now)

- **Gate B0 (baseline, week 0):** exported build, his GPU, 1080p. 40v40 and 80-regiment
  scenes with the CURRENT sprite path (retired atlases restored temporarily as instruments —
  they are legal to run locally, only illegal to ship; or debug-quad atlases). Record
  frame-ms, script-ms, GPU-ms. **This number is the contract every later claim is judged
  against.**
- **Gate V1 (VAT proof, before ANY content bakes):** ONE baked unit, 80 MultiMeshes ×
  40 instances = 3,200 men, ALL marching (worst case: every transform dirty every frame)
  across a heightmap terrain with the Y-snap ported, camera at gameplay angle AND at full
  zoom-out. **Pass: total frame ≤16.6ms with renderer share (script+GPU) ≤8ms. Fail at
  >10ms renderer share: stop, redesign the update path (buffer-batch/C#/compute) before
  any content is baked.**
- **Gate V2 (promote thrash):** max-speed camera pan along a 20-regiment line, 60s.
  **Pass: zero frame >20ms attributable to LOD promotion. Fail: pre-warmed pools or a
  single-tier fallback.**
- **Gate V3 (corpse ceiling):** 3,000 persistent corpses + 500 gib spawns on screen.
  Pass: ≤2ms added. Fail: corpse merge-to-static-batch at a named count.

### The addendum: "but we need the sprites for LOD reasons too?" — attack BOTH answers

- **If the plan includes a sprite/impostor far tier:** that tier requires 8-direction
  renders per unit per animation — **that is the turntable bridge (M3) resurrected in a
  hat**, the exact component the EA audit called "the single point of failure" and which
  was never written. Worse than before: now every unit change invalidates TWO bakes (VAT +
  impostor) that must agree in silhouette, palette, and animation phase, forever. And the
  crossfade seam sits at RTS mid-zoom — the most-looked-at distance in the game. This is a
  second content pipeline sneaking back in, with the same single-script fragility, doubled.
- **If the plan omits it:** the ceiling is Gate V1's zoom-out case, and the honest math
  (2.2M tris, 1 draw call per regiment, VAT = 1-2 extra vertex fetches) says PSX-budget men
  **probably don't need an impostor tier at all**. But "probably" is not a measurement.
- **The ruling to seek:** no impostor tier exists unless Gate V1's zoom-out case FAILS on
  his GPU. The measurement decides, not doctrine, and not nostalgia for the dead sprites.

---

## SEV-2 — "SWAP THE RENDERER" IS A LIE OF SCOPE: SpriteFormation IS THE MEN-LAYER

`sprite_formation.gd` is 1,833 lines, and most of it is not sprite rendering — it is the
formation solver, and **combat-relevant systems live inside it**. A "renderer swap" that
reimplements only the drawing silently loses gameplay. Full consumer/coupling audit:

**Combat-coupled logic living inside the sprite class (must be ported, not dropped):**
- **Cohesion** — computed in `sprite_formation.gd:688-748`, consumed by the regiment for
  formation bonuses via `cohesion_changed` (`regiment.gd:508-509`). Drop this and formation
  bonuses silently die — the exact "silent zero" bug class this project keeps re-learning.
- **Obstacle deformation** (his "total war feeling" ruling) — :96-117, :1488-1602.
- **Knockback scatter + recovery** — :1347-1375; **rally reformation 4-phase machine**
  driven by morale thresholds — :787-934 (called from regiment during RALLYING).
- **Front-rank promotion on death** — :1129-1229. **Consolidation** — :1055-1126.
- **Artillery crew mode** — :1661-1754, wired from `regiment.gd:543-546`.
- **GPU ground snap** — :76-83, :1608-1641 + `unit_sprite.gdshader`: the shader owns
  soldier Y from the terrain heightmap. This is the TERMINAL fix for his oldest, angriest
  bug ("units floating above the terrain", 4.4m trail measured on forest_hills, ruled
  8/18 — comments at :34-39, :1436-1443). **The new VAT vertex shader must re-implement
  heightmap Y-snap on day one or the #1 historical bug ships again.** Same for the custom
  AABB trap (:426-435): shader-moved men get frustum-culled on screen without it.
- **visible_instance_count packing** (:973-987) — dead slots must not be walked forever.

**External consumers of SpriteFormation/SpriteUnitAtlas (file:line):**
- `battle_system/nodes/regiment.gd:16` (export), :185-186, :471-509 (construction),
  :543-546 (crew), :600-648 (**aim/fire/reload firing animations, atlas-optional** —
  the VAT clip set must reserve these hooks or muskets/crossbows lose their reload read),
  :987-991 (**STATE_ANIMATIONS push; ENGAGING uses staggered start 0.03s** — VAT needs
  per-instance clip-phase offsets or 40 men attack as a metronome), :2135-2138 (tolerance
  enum mirror).
- `battle_system/systems/corpse_field.gd:12,33,76,96,119` — **the corpse layer IS sprite
  batches keyed per-SpriteUnitAtlas**, fed the atlas death frame + direction by
  `sprite_formation.gd:1028-1030`. The "dead frame the corpse idea assumes" does not exist
  outside the atlas. The persistent 3D corpse layer must ship in the FIRST battle or dead
  men vanish, which reads as a bug within 30 seconds of any fight.
- `battle_system/systems/bone_drop_manager.gd:163-178` — undead crumble = **quad-billboard
  bone piles** (just re-keyed to race taxonomy 8/24, §A2). Under 3D men these flat quads
  will read wrong; the undead crumble visual needs a 3D answer the plan hasn't priced.
- `battle_system/systems/combat_manager.gd:29,102` and
  `battle_system/systems/combat/combat_audio.gd:8,166` — **combat logic calls the static
  `SpriteUnitAtlas.direction_from_vector()`**. Delete the class file and combat breaks.
  Fossil the file, move the util.
- `campaign_system/systems/campaign_manager.gd:383-386, 424-425, 449-451` — saves
  serialize `sprite_atlas_path`; also `sprite_front_direction` in the field list (:374).
  See SEV-4.
- Dev tools that die: `tools/unit_viewer/unit_viewer.gd:84-290`,
  `tools/formation_viewer/formation_viewer.gd:177-631`, `tools/atlas_calibrator/`,
  `tools/sprite_atlas_definer.gd`, `tools/sprite_atlas_generator.gd`;
  `scenes/unit_zoo_controller.gd` (6 assignment sites + stress modes at :2711, :2747 which
  toggle `use_sprite_soldiers` for headless perf — the new system needs the same off-switch
  or headless testing regresses).
- `battle_system/effects/sprite_effect_pool.gd` — SEPARATE effect-atlas system (muzzle
  flash, etc.). Survives. Don't let anyone "clean it up" in the same wave.

**What survives untouched (the plan should NOT rebuild these):** damage flash is on the
unit CARD, not the sprite (`battle_system/ui/unit_card.gd:520-575`); selection is a ground
ring Node3D (`regiment.gd:2530-2555`); banner is a Node3D above the regiment
(`regiment.gd:190, 651-658` — height tuned to sprite scale, needs a retune constant only);
minimap draws per-regiment dots from `regiment.global_position`
(`battle_system/ui/battle_minimap.gd:148-152`); LOS/visibility is per-regiment
(`los_system.gd:112+`). Portraits are a separate `unit_card_portrait: Texture2D`
(`regiment_data.gd:149`) — but their source was rip art too, so portraits need one still
render per unit REGARDLESS of renderer (a legitimate, tiny, one-frame "turntable").

**The honest restatement:** this is not a renderer swap. It is a rewrite of the men-layer
that carries five combat systems, two death-visual systems, and a terrain contract. Budget
it as that or watch each one resurface as a "regression" over six weeks.

---

## SEV-3 — THE CONTENT TRAP: COUNT THE BAKES BEFORE BLESSING THE PIPELINE

The synthesis roster (`synthesis.md` §II): ~10 undead rows, ~15 horde, ~8 lizardmen,
5 Tegnar, plus ~18 human entries = **~55 shipping regiment ids**, before:
- **Tier rungs as distinct meshes** — §B.5 explicitly reserves per-tier visuals
  (`<unit_id>_t<tier>`); the horde alone is "~28 configs" (briefing), orc t1–t5 AND goblin
  t1–t5 ladders exist as built model rungs.
- Mounts (graveknight, wolfride, tusker, fen-drake, 4 Tegnar mounted rows, human cavalry —
  each = rider mesh + mount mesh + a mounted clip family that today has **zero clips**,
  risk register §IV).
- Monsters (behemoth, troll) on their own skeletons.

Full scope is realistically **80–120 distinct VAT bakes**, each = mesh + 4-7 clips sampled
to texture. The one genuine mitigation — and the plan should lean on it hard — is the
one-library law: every race is the human clip library on the shared 41-bone PSXRig,
scale-normalized. That makes baking **mechanical and scriptable**: one bake script × N
configs, the same shape as `build_unit.py`. But that is also exactly what makes it **a
second turntable bridge by another name**: one Python/Blender script that everything flows
through, maintained by nobody, breaking silently when a rig or grip changes, with no gate
that compares the bake to the source. The turntable bridge was "90% specified" for five
weeks and never written (EA audit, THE ONE FINDING). The VAT baker is the same
single-point-of-failure with a new costume — UNLESS the plan ships it with (a) a numeric
bake-verification gate (sampled bone positions vs. baked positions, per clip, per unit) and
(b) the rule that **no model wave is "done" until its bake renders in an exported build**.
The 8/19 audit's scope warning #1 — art measured by its own gates, zero shipped pixels —
must not get a sequel titled "renderer measured by its own gates."

**Honest minimum for a first playable battle:** 2 factions (Human + Undead — the same cut
the EA audit made and Caleb superseded for CONTENT, not necessarily for the slice) ×
~5 infantry units each × 4 clips (idle/walk/attack/death). **~10 bakes.** No mounts, no
monsters, no tiers-as-meshes (tier shows on the card, §B.5 already allows this), no firing
anims (the atlas-optional fallback at `regiment.gd:638-644` already degrades gracefully).
Anything beyond 10 bakes before Gates V1-V3 pass is content poured into an unproven pipe.

---

## SEV-4 — CAMPAIGN SAVES AND THE ALREADY-BURNING BUILDING

- Saves store `sprite_atlas_path` per regiment (`campaign_manager.gd:424-425`) and reload
  via `ResourceLoader.exists` (:449-451). The atlases were retired TODAY — so every
  existing campaign save now silently nulls its atlas and renders **nothing** (the risk
  register admits the game currently renders nothing at all). The new renderer needs its
  own serialized key (`unit_id`-driven, not path-driven — paths are what rotted) plus a
  migration that maps dead atlas paths → unit ids, or every EA-era save loses its army
  visuals silently. The reflective save sweep (:399-410) will happily carry any new export
  automatically — good — but `REGIMENT_SAVE_SKIP` (:383-386) must gain the new
  mesh/bake resource fields or saves will serialize whole VAT textures **by value**. That
  is the exact bug class the comment above it documents.
- Meanwhile the export path is broken independently (the `.remap` bug — exported builds
  load 0 contracts, 7 loaders to fix, standing work order). The game has **never survived
  an export**. Building renderer #2 ahead of a working exported build stacks a new unknown
  on an unfixed one; Gate B0 requires the export fix first, which is the correct forcing
  function.

---

## SEV-5 — ANIMATION QUALITY: THE GLIDE BUG RETURNS, TEN TIMES MORE VISIBLE

Be precise about what the dead sprite look actually was, before mourning it: 13 frames,
4 clips, 8 snapped directions, hard cuts, no blending (`EA_SCOPE_AUDIT` M4;
`sprite_formation.gd` shader-uniform animation switching at :1380-1407). VAT with hard
cuts is not a downgrade in blending terms — **sprites never blended either**.

What gets WORSE in 3D:
1. **Foot-slide.** Movement is slot-lerp: men glide to targets with eased lerps and sway
   (:599-644). Caleb already caught this ONCE with sprites — *"the sprites aren't really
   walking just gliding in a direction"* (comment at :658-667). A 44px sprite at 13fps hides
   phase mismatch; a full-3D man with readable legs does not. Unless walk-clip playback rate
   is driven per-instance from actual slot velocity (±15% speed jitter at :589-590 makes a
   single shared clip rate wrong for every man), the battlefield will visibly moonwalk and
   he will bounce it. This is a day-one requirement, not polish.
2. **Judged by a harsher standard.** A hard cut walk→attack on a sprite read as charm; on a
   3D man at battle-cam distance it reads as broken. The mitigations that cost nothing:
   per-instance clip-phase stagger (the 0.03s stagger already exists in the API contract,
   `regiment.gd:988-989`) and a 2-3 frame crossfade IF the VAT shader samples two frames
   anyway for interpolation. No root motion is fine — nothing in this codebase uses root
   motion — but say it in the spec so nobody bakes it in by accident.
3. **What comparable games shipped:** every VAT/crowd Total War-like at this budget ships
   hard-cut clips with phase offsets and velocity-matched walk rates. That bar is
   reachable. Per-bone hit reactions are NOT at this bar and must be explicitly out of
   scope — the gib/corpse layer is the hit feedback.
4. **What 3D actually BUYS over the dead sprites** (the plan may as well claim its wins):
   true 8-way-free facing (the entire 300-line camera-relative direction system, :119-127,
   :1275-1328, dies unmourned), real shadows, per-instance tint for faction accents
   (`faction_color` has been "reserved, not used" since forever, :42-43), and no more
   atlas-cell px/m crisis for 2.93m Tegnar (risk register §IV — the 64×128 cell could not
   hold them; 3D dissolves that problem entirely).

---

## SEV-6 — SCHEDULE HONESTY: RENDERER ZERO, DAY ZERO, SAME DAY THE ROSTER SHIPPED

The 8/19 audit's 30-day EA schedule had ONE critical path: the turntable bridge, weeks 1-2.
It died today with the sprite ruling. What replaces it is strictly larger: a new renderer
(SEV-2's true scope), a bake pipeline (SEV-3), on an engine binary that isn't installed
(SEV-0), for five factions instead of two, with the export path still broken (SEV-4). The
30-day math is dead; pretending otherwise burns the month the audit warned about. The
sequencing that de-risks instead of accumulating:

1. Binary ruling + install (Caleb) → 2. Export/`.remap` fix → 3. **Gate B0** →
4. VAT spike, ONE unit, **Gates V1/V2/V3** → 5. Port the men-layer systems (SEV-2 list,
checked off one by one against the sprite implementation) → 6. The 10-bake minimum slice,
played battle, HIS eye → 7. Only then: content waves + tiers + mounts, behind the bake
gate. The roster decree's `.tres` work (§A) is renderer-agnostic and loses nothing by this
order.

**Opportunity cost named:** every week on the renderer is a week not spent on M8/M9/M10/M13
(export, multi-battle state, strength regression, click-through) — the bugs that make the
game a game. The renderer replaces the art bridge on the critical path; it must not also
absorb the schedule of the systems work that was already promised.

---

## QUESTIONS ONLY CALEB CAN ANSWER

1. **Which Godot binary — 4.6 or 4.7?** `project.godot` says 4.7 features; the council
   brief says 4.6. Wrong answer rebaselines the project. And who installs it into
   `_tools\` — him, or may an agent? Nothing downstream is measurable until this lands.
2. **What does "first playable 3D battle" contain — and does the EA date move?** The
   honest minimum is 2 factions × ~5 units (~10 bakes) with tiers card-only. Five factions
   + tier meshes + mounts on day one is a quarter, not a month. Which is load-bearing:
   the date or the scope?
3. **The sprite-LOD question he asked:** accept the ruling *"no impostor far tier unless
   the zoom-out measurement (Gate V1) fails on his GPU"* — or is keeping the sprite look
   at far zoom an AESTHETIC want? (If aesthetic, it's an art ruling and it re-creates the
   turntable pipeline; it should be chosen with that price tag visible, plus: do quad
   bone-piles and a sprite corpse look survive under 3D men, or do those get 3D passes too?)
