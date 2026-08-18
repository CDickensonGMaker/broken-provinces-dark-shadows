# THE DECREE — Four-Race PSX Character Program
**War Room 2026-08-18 · BP_RTS_Dark_Shadows · Arbiter's synthesis**
Analyses: `analysis/lizardman_architect.md` · `analysis/undead_architect.md` ·
`analysis/orc_goblin_architect.md` · `analysis/devils_advocate.md` · debate: `discussion.md`

## Decisions reserved for the Summoner (Law 3 — the council advises, Caleb decides)

- **D1 — The renderer fence.** Recommendation (DA, uncontested): sprites render the
  battles; 3D models are the sprite SOURCE plus close-ups (unit cards, zoom, campaign).
  The engine's only soldier renderer today is sprite MultiMesh; current sprites are
  unshippable GW rips; 40v40 is sub-realtime headless. If instead in-engine 3D regiments
  are wanted, a VAT/impostor system must be explicitly funded. Every downstream cost
  drops under the sprite ruling. **Awaiting his word.**
- **D2 — Musket slots.** All three races flag "musket" as fiction-breaking.
  Recommendation: race-flavored power-slot replacements — lizard: none (behemoth/salamander
  is the power pick) · undead: Necromancer's Aides casters (alt: bone-thrower javelins) ·
  horde: goblin-crewed Stone Hurler artillery. **Awaiting his word.**
- **D3 — MVP cut list** (DA): first wave ≈ 10 bodies covers 80% of the battlefield read —
  undead: skeleton warrior/archer (one body) + skeletal knight · horde: orc bruiser,
  goblin melee, goblin archer, wolf rider · lizard: spear, skirmisher-skink, raptor(drake)
  rider · humans continue as started. Monsters, second cavalry tiers, generals, fanatics,
  extra artillery crews DEFERRED (generals = re-dressed line troopers later).
  **Recommend adopt; awaiting his word.**

## Ruled by the council (within delegated authority)

### R1 — One rig family, four treatments
All races clone PSXRig (41 bones, `mixamorig_*`, renames banned) + the joined us_base_v3
body. Per-race treatment:
- **Undead:** rest pose VIRGIN. Loop-shrink schedule (forearms/shins 0.55–0.6, neck 0.6,
  waist 0.65 flattened; chest/shoulders/hands FULL — wasp waist + wide frame + pin limbs).
  Skull = edited human head (+10–15%, hollow cheeks, painted sockets). Ribs are PAINT
  (near-black cavity + ivory bars); NO geometric ribcage. Shamble = additive spine-curl
  layer + 0.9× playback. Cheapest race — build FIRST among the non-humans.
- **Horde:** two bodies. Orc = width+hunch (shoulder/chest loops 1.25–1.3, forearms 1.3,
  hands slid down 4–6%, underbite + 2-tri extruded tusks, armature 1.05, rest-pose hunch
  ~18° spine with neck/head counter-rotation, local-X pitch only). Goblin = uniform
  ARMATURE OBJECT scale 0.7 (never bone-level, never non-uniform), cranium loops 1.35x
  oval, 4–8 tri extruded nose wedge, triangle ear fins, limbs 0.85. Goblin heads sample
  CHILD FACES; orc heads sample the adult atlas.
- **Lizardmen:** crocodilian V-wedge snout via extruded face loops (+18–26 tris, 100%
  Head-weighted), tail = tapered leg-tube duplicate on added `tail_01..04` under
  mixamorig_Hips (+28–40 tris), plantigrade (digitigrade REJECTED — kills foot planting).
  Crest = paint (optional 4–8 tri fin for elites). Skink tier = shortened clone (~0.8)
  wearing child faces.

### R2 — The vertical-slice gate (blocks all horde roster work)
Before any horde unit ships: hunched orc clone + 0.7 goblin clone each play walk/idle/attack
side-by-side with the human base, checked at RTS distance AND flat-side sprite distance —
feet planted, grips within tolerance, gaze level, no un-hunching. Fail → fall back to the
undead's additive-layer mechanism. Either way, one contact-fix pass over shared grip poses
is a BUDGETED line item per body type.

### R3 — Animation law
Clips bake in Blender and drop on by name. **No step may ever say "retarget in Godot"**
(BoneMap = documented bug class). Tail: authored 2s NLA sway loop is the base layer
(sprite-render safe); SpringBoneSimulator3D is cuttable 3D polish, profiled before shipping.
Mixamo re-uploads of modified rigs are banned (strips unknown bones).

### R4 — Texture sheets
- Precedence: a race-SPECIFIC sheet beats the shared sheet. Undead now has one:
  `D:\Projects\Asset COllector\undead specific.png` (full-width, richer sets, adds
  SHIELDS/STAVES/STANDARDS row). Undead builds use it first; shared
  `other armies textures.png` columns serve lizard + horde until/unless per-race sheets land.
- **Set identity is POSITION (row/column), never the printed label** — generated labels
  garble (e.g. "SOBLLES6BOMBB"); builders measure cell rects and record them.
- Each race .blend embeds ONLY its own sheet/crop; the master sheets live in Asset
  Collector and are never embedded whole. Embedded exports obey the 1MB law.
- The BODY SKINS — ALL RACES sheet (generating now from the Arbiter's prompt) closes the
  body-skin/mount-hide gaps (bone limbs, scale hide + belly plates + tail strip, greens,
  wolf/boar/bone-horse/drake). First undead build fit-checks whether `undead specific.png`
  already carries bone-limb sleeves/pants cells; if yes, BODY SKINS is mounts+lizard+orc only.
- 1-bit alpha (rib windows, torn hems): DEFERRED polish. v1 ships painted-only.

### R5 — Mounts: the horse is the ur-donor
The human horse is CRITICAL PATH — build it immediately after the human infantry template
is accepted. Derivations (clone-don't-rebuild): wolf (head-low neck, muzzle narrow, ear
fins, ~0.8), boar (0.85, barrel 1.25, tusk extrusions), bone horse (undead loop treatment +
hollow belly), fen drake (wedge head + tail tube — the raptor stand-in; true bipedal raptor
only by Tegnar-class exception, Caleb's call, not blocking).

### R6 — Sprite contract day one (conditional on D1, prep regardless)
The measured atlas spec: 8 directions × 13 frames (idle 1, walk 9, attack 2, dead 1) at
64×128, magenta-keyed. Build the Blender turntable-render script against the human spearman
while the blend is one unit big; it serves every unit forever.

### R7 — Build order
1. Human template line continues (spearman in progress → roster → HORSE).
2. Undead wave (cheapest, rest-pose-virgin, proves the derivation pipeline): skeleton
   warrior/archer body → skeletal knight.
3. Horde wave (gated by R2): orc bruiser → goblin melee/archer → wolf rider.
4. Lizard wave: spear → skink skirmisher → fen-drake rider.
5. Everything else = texture-tier re-dresses of these bodies (the sheets' whole point).

## Tradeoffs named (Law 2)
Anatomy fidelity traded for retarget integrity (no digitigrade, no jaw bones, plantigrade
lizards). 1998's answer up close (painted ribs on smooth torsos) traded for reads-at-distance
and sprite safety. Horde costs ~2x any race — paid, because orc-next-to-goblin contrast IS
the faction. Roster breadth traded for the MVP cut (D3) — second waves cost paint only.
Deferred: 1-bit alpha polish, SpringBone polish, monsters, true raptor, fanatic spin clip.
