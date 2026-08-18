# Devil's Advocate + Systems — Independent Sight
**Council of 2026-08-18 · Four-race PSX character plan · FINAL (repo-measured + web-researched)**

I did not read the other architects. Everything below is measured from this repo or researched.
Format per challenge: EVIDENCE → SACRIFICE → CHEAPEST MITIGATION.

---

## Challenge 0 (found, not assigned): the battle layer does not render 3D men AT ALL today

**Evidence (measured):**
- `battle_system/nodes/regiment.tscn` line 12: `use_sprite_soldiers = true` — the DEFAULT.
- `battle_system/units/sprite_formation.gd`: the shipping soldier renderer is a MultiMesh of
  billboarded 2D sprites, 1 draw call per regiment, 8 directions, LOD tiers already built in.
- The 3D-soldier path (`soldier_formation.gd`) lives in `archive/units/` — it was retired.
- Current sprite content is EXTRACTED SHADOW OF THE HORNED RAT ART: `tools/generate_atlas.py`
  reads `sothr_sprites_output/`, CLAUDE.md says the compass "matches the SotHR extractor
  output", and `assets/sprites/units/` holds ~40+ atlases named blackorc, biguns, boarboyz,
  azgu... That is Games Workshop / Mindscape copyrighted art. It can never ship.

**What this means:** the "possible future 3D→2D sprite render" in the briefing is backwards.
The sprite path is not a maybe — it is the ONLY renderer the battle layer has, and its current
content is legally unshippable placeholder. The 3D character line's first paying customer is
the sprite atlas replacement, not an in-engine 3D battle layer that does not currently exist.
A four-race 3D plan that treats sprite output as an afterthought has the priority inverted.

**Sacrifice if ignored:** months of 3D character work that the engine cannot display in a
battle, while ripped GW sprites keep the project unshippable.

**Cheapest mitigation:** make the sprite-render target a DAY-ONE contract, not a shadow. The
existing atlas spec is tiny and fully measured (see Challenge 3): 8 directions × 13 frames
(idle 1, walk 9, attack 2, dead 1) at 64×128, magenta-keyed. One Blender turntable-render
script satisfies it for every unit forever. Build it against the FIRST human template unit
this week, while the blend is one unit big.

---

## Challenge 1: the shared-rig bet — one skeleton cannot secretly become five

**Evidence:**
- Constraint 1 bans bone renames and demands Mixamo drop-in on PSXRig (41 bones).
- The race features requested are exactly the ones that break naive retargeting: changed rest
  poses (orc hunch, goblin proportions), scaled skeletons (0.7 goblin), and appended bones
  (tail). Mixamo clips are baked FK curves authored against the Mixamo rest pose.
- Researched artifact classes (MoCap Online retargeting guide; UNAmedia UE5-Mixamo docs;
  Yelzkizi Mixamo→MetaHuman): **foot sliding is the canonical artifact** of rotation-only
  retargeting onto changed leg length/hip height; **arm/hand clipping scales with torso width
  vs arm length** (bulked chest + human arms = hands in the chest on crossed/reach poses);
  rest-pose mismatch compounds into raised/twisted shoulders. Mixamo clips are FK bakes with
  **no IK — nothing self-corrects**: two-hand grips drift when shoulder width changes, and a
  hunched rest shifts effective hip height while the root track still keys the original.
  Industry consensus: fix at authoring time (per-race re-bake / additive offset pose), never
  at runtime.
- **Precedent — Total War: Warhammer ships shared skeletons per SILHOUETTE FAMILY, not per
  race**: `hu1` (humanoid01) serves male humans across factions, `hu1b` human+elf females,
  and modders bind beastmen onto hu1 variants; genuinely different silhouettes (skaven,
  lizard, ogre) get their own skeleton + anim set (tw-modding animation tables). One
  41-bone rig for human/orc/skeleton/lizard IS the industry-validated pattern — the tail is
  the only structural divergence, and TW would have put the raptor/wolf/horse on separate
  skeletons without blinking.
- Precedent already ruled 8/2: "goblin = rest-pose hunch" — i.e., the plan already commits to
  edited rest poses under unedited animation curves.

**Where it bites, ranked by certainty:**
1. **Goblin (0.7 scale + big head):** foot sliding and floating are near-certain if scale is
   applied at the armature object or a root-bone level while root-motion/hip translation
   curves stay authored for 1.0-scale legs. Hip Y translation in every Mixamo clip is in
   full-size units.
2. **Orc hunch as rest-pose edit:** every Mixamo clip's spine curves are absolute-ish FK
   rotations; adding hunch in rest means clips either un-hunch him (additive cancellation)
   or double-hunch depending on how the clip was baked onto the rig. He will read hunched in
   T-pose and human in motion — the worst outcome, because the race read was the whole point.
3. **Two-hand weapon grips:** hands are animated in FK; widen the chest/shoulders and the
   off-hand drifts off the musket/pike. Humans + 3 races × every two-handed pose multiplies
   this. RECONgame solved grips per-weapon with sockets and hand-authored corrections — that
   labor is invisible in this plan.
4. **Lizardman snout/tail:** least dangerous for retargeting (head geometry doesn't move
   bones) — the danger is Challenge 2.

**Sacrifice named:** "one rig, free animations" is real ONLY for geometry-level edits under an
unchanged rest pose and scale (skeleton race: delete/thin geometry — genuinely free; lizard
head: free). Goblin scale and orc hunch each buy a per-race animation-correction pass. The
plan sacrifices either race silhouette in motion, or the "zero animation work" promise. Both
cannot be kept.

**Cheapest mitigation:**
- Decide hunch and scale in the CLIP DOMAIN, not the rest pose, OR accept per-race clip
  re-bakes: run the Mixamo clip through the edited rig once in Blender, bake, eyeball, fix,
  export — a per-race clip library instead of one shared library. At RTS distance and PSX
  register, 6–10 clips per race is the honest budget. Budget it; don't discover it.
- Gate: before ANY race roster starts, one vertical-slice test — goblin-scaled rig + walk +
  attack, rendered at gameplay camera distance. If feet slide at that distance, nobody cares;
  if they do, the fix is known before 20 units exist. The RTS camera is the cheapest
  mitigation of all: measure whether the artifact is even visible at 80–150m LOD distances
  (`sprite_formation.gd` LOD tiers) before paying to fix it.

---

## Challenge 2: added bones (tail) — who animates them, and does the pipeline forgive them

**Evidence:**
- PSXRig contract: 41 bones, `mixamorig_*`, renames banned. A tail is bones 42–45+ with
  necessarily NON-mixamorig names (or worse, fake-mixamorig names that collide with future
  retarget tooling).
- Godot 4.x GLB import: researched — **glTF joints with no animation tracks simply hold rest
  TRS**; an unkeyed tail imports cleanly and sits at rest during clips that lack tracks.
  The import path is safe. The RETARGET path is not: BoneMap retargeting has documented
  data-loss bugs (godot#96153 position tracks dropped, #59150 Mixamo finger tracks), the
  rest fixer does not correct child bones of rotated mapped bones (godot#76891 — a tail
  parented under a fixed hip can come out mis-oriented), retarget can silently strip
  unmapped-bone tracks, and 4.3+ importers rename/sanitize `mixamorig:` names
  (godot#106073). **Because all races share ONE literal rig with identical bone names, the
  correct move is to skip BoneMap/retarget in Godot entirely** — bake everything in Blender,
  drop clips on by name. Any plan step that says "retarget in Godot" imports a bug class
  for zero benefit.
- Mixamo round-trip hazard: re-uploading a tailed rig to Mixamo strips/ignores unknown bones;
  Mixamo clips downloaded fresh will NEVER contain tail tracks. The tail is animated by
  nobody unless someone is assigned.

**Sacrifice named:** a rigid dead tail reads WORSE than no tail — it reads as a broken export,
not a lizard. So the tail silently grows an animation owner: either hand-keyed sway layered
onto every clip (N clips × maintenance), or a runtime solution.

**Cheapest mitigation:** do NOT key the tail in clips at all. Godot 4.7 has jiggle/wiggle
physics options, but the truly cheap answer at PSX register is a 3–4 bone tail with a tiny
`SkeletonModifier3D`/script sine sway (one script, all lizard units, zero clip maintenance)
— OR, if the sprite path wins (Challenge 0), key ONE idle/walk sway in Blender on the render
rig only, because sprites bake the tail for free. This is a place where the sprite pivot
actively SAVES work. Name the tail bones a clean non-mixamorig prefix (`tail_01..`) so no
tool ever tries to retarget them.

---

## Challenge 3: unit-count reality — 3D skinned men at these regiment sizes is not a plan, it's a wish

**Evidence (all measured in this repo):**
- Regiment sizes: `max_soldiers = 32` (empsword) to `40` (skelwar, gobarch); SpriteFormation
  caps at 100. A 20v20-regiment battle ≈ 1,300 men; 40v40 ≈ 2,600–3,200 men on field.
- COMBAT_LEDGER FINAL (8/18): 40v40 is **sub-realtime HEADLESS** — no rendering at all —
  "median 125s in a 90-game-second window." The CPU budget is already overdrawn by AI/physics
  before one vertex is skinned.
- The sprite path costs 1 draw call and zero skinning per regiment. 3,200 individually
  skinned Skeleton3D characters is CPU-bound on animation, not GPU-bound on tris. Researched
  numbers: **~50–100 fully animated Skeleton3D characters is the community "safe" figure;
  ~300 ran at 36fps** on midrange hardware (Godot forum crowd thread); on an RX 7700 XT /
  Ryzen 7 7700, **1,000 minimal skeletons ≈ 100fps and 10,000 <10fps with CPU AND GPU
  underutilized** — the engine's own skeleton pipeline is the bottleneck, main-thread, and
  threading it is still an open proposal (godot#99194, #74540, godot-proposals#11814).
  At 400 tris, tri count is irrelevant; skeleton count dominates. The community escape hatch
  for true regiments is **VAT (vertex animation textures) in a MultiMesh** — bake clips to
  textures, one draw call, tens of thousands of instances (godotshaders VAT,
  AnimatedMultimeshInstance3D addon) — i.e., real engineering that must be funded explicitly
  if in-engine 3D regiments are the goal.
- Precedent again: **Medieval 2 / Rome 1 shipped exactly the sprite fallback** — distant
  units swap to sprites pre-rendered FROM the 3D models; the 1.2 patch shipped the sprite
  generator and modders regenerate sheets per unit (TWC sprite-generation tutorials). The
  known pain is the 3D→2D pop at the swap distance — which this project dodges entirely if
  sprites are the ONLY battle representation.
- "Tri budgets are style, not perf" is a RECONgame ruling for a 50-man cap game. This game
  fields 60× that. It does not transfer.

**Sacrifice named:** if the plan is "in-engine 3D regiments," it must ALSO buy an
impostor/vertex-animation-texture/LOD system that does not exist and is real engineering.
Nobody has costed that. If the plan is sprites (the engine's actual architecture), 3D perf
is irrelevant and the models only ever need to look right FROM 8 CAMERA ANGLES AT 64×128.

**Cheapest mitigation:** rule the fence NOW, before three rosters are built to the wrong
target. My recommendation as systems voice: **sprites are the battle renderer; 3D models are
the sprite SOURCE plus close-up uses (unit cards, campaign map, zoom cinematics, unit zoo).**
That is also what the codebase already believes. Every downstream question (polycount
discipline, texture filtering, tail animation, retarget artifacts) gets cheaper under that
ruling — a foot slide that never survives 64×128 rasterization costs nothing.

---

## Challenge 4: scope arithmetic — the honest model count and the honest calendar

**Evidence (counted, not estimated):**
- Live regiment data: **67 .tres files** (25 more parked in `_unused/`). By race:
  human/mercenary ≈ 36, horde (orc+goblin) ≈ 14, lizardman ≈ 9, undead ≈ 5–7, plus shared
  monsters (giant, troll, dragon, wyvern, fen behemoth).
- Mounts in data: horse (multiple), raptor, wolf, tusker, skeletal horse (barrow/grave
  knights), packpony, sheep. Each is a NON-HUMANOID rig with zero Mixamo support — every
  mount is hand animation.
- Monsters (troll, giant, behemoth, dragon, wyvern, stone hurler) are off the humanoid base
  entirely — hidden scope the four-race framing doesn't even mention.
- Build rate observed: `human_empire_units.blend` created TODAY 11:12, one template unit in
  progress, 93KB. First of its line. The briefing's human roster is 11 units.
- Honest count if "model the data roster": ~45–55 humanoid variants + ~7 mount species +
  ~6 monsters + 2 greenskin body types + generals/heroes ≈ **70+ distinct models**, before
  one animation correction pass.

**The arithmetic:** even at an optimistic settled rate of 1 unit variant/day once the
template exists (today's unit is day one of learning that rate), 70 models is 3+ months of
pure character work — for a project whose ENGINE hit first-ever-charge YESTERDAY. Mounts and
monsters are not "variants"; each is a from-scratch rig+anim project (see RECONgame: the
Huey was a campaign, not a task).

**Sacrifice named:** either the roster shrinks or the ship date is fiction. There is no
third option; "we'll go fast" is not a mechanism.

**Cheapest mitigation — the 80% read per race (my cut list):**
- **Undead (cheapest race, do FIRST):** skeleton warrior, skeleton archer, skeletal knight.
  3 models; the warrior/archer share a body. Bone-on-black reads at any distance.
- **Horde:** orc melee (bruiser), goblin melee, goblin archer, wolf rider. 4 models, 2 bodies.
- **Lizardman:** spear, hunter/skirmisher, raptor rider. 3 models, 1 body + raptor.
- **Defer:** all monsters, all artillery crews beyond human, second cavalry tiers, generals
  (re-dress a line trooper), fanatics/specials. Cross-race total: **~10 bodies-worth of work
  covers 80% of the battlefield read.** Everything else re-dresses those bodies via the
  texture sheet — which is the entire point of the sheet.

---

## Challenge 5: the shared texture sheet — DELIVERED mid-council, and better than assumed; the gaps move

**Evidence (I read the delivered file: `D:\Projects\Asset COllector\other armies textures.png`,
1228×819, ~2.1MB):** it is NOT one merged sheet fighting over 16 sets. It is three full
per-race columns (Lizard Men / Undead / Orc&Goblin), EACH with 16 named clothing sets ×
~6 colorways × vest/pants/sleeves/extra rows, per-race helmet/shoulder/belt rows, a per-race
10×10 face atlas (lizard faces / skulls / orc-goblin faces), and a per-race 25-cell child
faces block. The convergence failure I was going to name is dead. What remains:

**Gap A — no BODY SKIN material anywhere on the sheet.** Every visible cell is clothing,
heads, or gear. The briefing's race features are body features: lizard scale hide on bare
arms/legs and the TAIL, skeleton bare-bone limbs and the ribs-showing read, orc/goblin green
skin under the vests. Faces exist; bodies do not. Under the PSX "painted detail over
geometry" law, ribs-showing is primarily a TEXTURE feature — and the sheet has no cell to
paint it from. Every race line stalls at the exact feature the briefing asked for.

**Gap B — no mount or creature cells.** Wolf, raptor, tusker/boar, skeletal horse, packpony:
zero texture real estate. The mount texture question lands with the mount donor question
(Challenge 6) — same batch session.

**Gap C — no tail/snout strips.** The tail is skinned geometry needing its own UV strip;
snout tops likewise unless the face atlas cells are designed to wrap a muzzle (at ~35px/face
they are portraits, not unwraps).

**Gap D — resolution + the 1MB export law.** 1228px across three races = ~409px per race
column; individual clothing cells land around 20–35px. Probably FINE at PSX register — but
the sheet is 2.1MB as one PNG. The texture-budget law (no embedded image >1MB, one .blend/
GLB per race family) means each race blend must embed its OWN CROPPED column, not the master
sheet. Three races embedding the full sheet = 3× 2.1MB violations and tripled VRAM for
texels two of the races never sample.

**Sacrifice named:** without a skin/tail/mount region ruling, builders will improvise skin
into unused colorway cells or spare corners — and the moment Caleb revises the sheet, every
improvised UV silently breaks (the human sheet is "the source of truth" pattern exists for
exactly this reason — see recon grunt-UV law).

**Cheapest mitigation:**
1. Caleb adds one SKIN STRIP per race column (scale hide + tail strip / bone + rib-cage
   paint / orc green + goblin green as two colorways of one strip) — a fourth row-block in
   the existing grid language, an hour of his painting, unblocks all three lines.
2. Decree the crop contract NOW: each race .blend embeds only its own column crop at fixed
   pixel bounds (write the crop rects into the decree); master sheet lives in Asset
   Collector and is never embedded. UVs are authored against the CROP, so a master-sheet
   reshuffle right of the crop line costs nothing.
3. Mount textures ride the mount-donor batch session (Challenge 6), not this sheet.

---

## Challenge 6: no-procedural-geometry law vs shapes with no donor

**Evidence:** the law says duplicate/transplant known-good meshes; new shapes with no donor
get flagged to Caleb. Shapes in this plan with NO donor in the RECON stack: tail, snout,
tusks, oversized goblin cranium, raptor, wolf, tusker, skeletal horse, rib-cage-as-surface.
The human base (us_base_v3) donates torsos and limbs only.

**Sacrifice named:** three architects will each hit the flag wall in week one and either stall
awaiting Caleb (serialized bottleneck, three queues into one man) or quietly bend the law
(worse — the law exists because generated geometry has burned this pipeline before).

**Cheapest mitigation:** pre-authorize the donor hunt as part of THIS decree instead of 15
future interrupts: one batch session where Caleb sources/approves donor meshes — a CC0/paid
low-poly quadruped for horse→wolf/raptor/tusker edits, a low-poly skull/skeleton donor, a
generic tail/snout donor (or he sculpts a 30-minute canonical tail+snout+tusk kit himself,
once, into a `donor_parts.blend` all three lines pull from). One flag, one session, three
unblocked lines. The skeletal horse = the approved horse donor with the undead treatment,
same as skeleton = human treatment.

---

## THE THREE THE ARBITER MUST NOT IGNORE

1. **Rule the renderer fence before one roster is built (Challenges 0+3).** The engine's only
   soldier renderer is sprite MultiMesh, its current sprites are unshippable ripped GW art,
   and 40v40 is sub-realtime with no rendering at all. If the decree does not say "sprites
   are the battle renderer, 3D is the source + close-ups" (or fund an impostor system
   explicitly), the whole character program is aimed at a display path that cannot field it.
2. **The zero-animation-work promise is false for goblin scale and orc hunch (Challenge 1).**
   Rest-pose and scale edits under unedited Mixamo curves produce un-hunched orcs and
   foot-sliding goblins. Budget a per-race clip re-bake pass or move those traits into
   clip-domain/geometry — decide now, in the decree, not in week three.
3. **Scope: 70+ models is the real number; ~10 bodies is the real MVP (Challenge 4).** Mounts
   and monsters are separate rig projects the four-race framing hides. Decree the cut list
   per race and park the rest, or the calendar is fiction.

Honorable mention, one line each: the delivered sheet has NO body-skin cells — the briefing's
race features literally cannot be painted yet (Challenge 5, one hour of Caleb's brush fixes
it); and no plan step may say "retarget in Godot" — identical bone names make Blender-side
baking free and Godot BoneMap is a documented bug class (Challenge 2).
