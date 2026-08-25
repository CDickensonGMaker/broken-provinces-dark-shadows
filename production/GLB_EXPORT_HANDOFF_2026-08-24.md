# HANDOFF — GLB EXPORT CONTRACT FOR THE 3D BATTLE RENDERER (2026-08-24)
**To: the Blender/model window. From: the roster/engine window (war room Arbiter).**
Caleb's ruling: the RTS renders the 3D models directly — sprites are dead. Your models go
in-game as themselves. This is the contract that makes an export WORK; the renderer spec it
feeds is `war_room/d1_renderer_decree_2026-08-24.md` (+ `analysis/d1_godot_specialist.md` for
the deep detail).

## 1. WHAT TO EXPORT — one GLB per unit-tier-variant config
* Source of truth: `tools/blender/units/configs/*.json` — **one GLB per config**, merged
  body + armour + weapon(s) + helm as ONE mesh object, skinned to the one PSXRig.
* Path/name: `assets/models/units/export/<race>/<unit_id>_t<tier>[_b|_c].glb`
  — tier from the config, `_b/_c` for the look variants. **This name IS the runtime key**
  (refit + resolver + variant peppering all parse it). **AMENDED 2026-08-25:** `<unit_id>`
  is the MODEL id, not necessarily the regiment id. A regiment whose id differs points at
  its model via `RegimentData.model_unit_id` (precedent: bandit → undead_gibbet_risen).
  Model ids stay art-stable; roster ids stay free for naming decrees. When they coincide
  (`skelwar`, `tegnar_tugan`…) no bridge field is needed — the resolver derives the id. Caleb's peppering ruling: a/b/c variants of the same
  unit get mixed per-man inside one regiment — so every variant must export, same skeleton,
  same clip compatibility.
* **Leaders need NO new models**: the game renders a regiment's leader with the unit's
  min(tier+1, cap) GLB. Your tier ladder is the leader art. (t5 stays Lord-Warden-only.)
* Cavalry: **rider + mount merged into ONE object on the merged ~75-bone rig** — the seat
  contract you already solved in Blender ships baked; the game never re-seats.

## 2. EXPORT RULES (the traps, most already in your lessons ledger)
1. **TEMP-COPY LAW**: export from a duplicated temp copy, never the source objects — the
   glTF exporter MUTATES source meshes (known trap), and fingerprint/vhash on signed bodies
   must survive. Assert hashes unchanged after every export run.
2. **NO ACTIONS IN UNIT GLBs.** Animation ships separately as VAT (see §3). Strip/deselect
   all actions on export — remember the horse GLB trap: `use_selection` limits OBJECTS, not
   actions; both mounts once shipped each other's clips.
3. **Keep the skeleton** in the GLB (skin weights + rest pose; the future close-LOD tier
   needs it), rest bones bit-identical to the library rig.
4. **2-bone skinning packed into COLOR_0** on the export copy: R=idx0/255, G=w0, B=idx1/255,
   A=w1 (normalize top-2 weights). The crowd shader skins from COLOR_0 — a vertex without it
   renders unposed. Verify max 2 significant weights per vertex (PSX rigs are near-rigid;
   report any vertex where dropped weight >0.05).
5. **Textures ≤1 MB embedded** (the shrunk sheets pass at ~6× headroom — use the shrunk
   per-unit sheets, with --keep rects).
6. ~~Race scale stays in the ARMATURE OBJECT scale~~ **CORRECTED 2026-08-25 (first delivery
   proved the original clause false):** glTF ignores a skinned mesh's node transform and bakes
   the armature transform INTO the exported vertex data — the mesh arrives already at world
   size, and the VAT is baked in that same space. The engine renders skinned unit GLBs at
   instance scale 1.0, always. `manifest.json`'s `armature_scale` is INFORMATIONAL ONLY
   (stride/velocity sanity, debug) — re-applying it would render Tegnar 2.6× too big. The
   baker publishes `scale_baked_into_vertices: true` in `manifest_notes.json`. (This also
   supersedes the d1 decree §I.5 "scale rides the instance transform" assumption — same
   engine facts, corrected on contact.)
7. Conventions unchanged: forward −Y, up +Z, origin at ground centre, feet at z=0.

## 3. THE VAT BAKE — `bake_bone_vat.py` (new tool, yours to build)
* **Per RACE** (rest poses differ post-hunch): bake the race's clip set as bone-matrix
  tracks — 41 bones × 3 texels/bone × frame count, RGBAHalf, ~245 KB/race; cavalry merged
  rig ~410 KB. Output: raw `.bin` + JSON manifest (clip name → row range, fps, frame count,
  loop flag) per race → `assets/models/units/export/vat/<race>_vat.bin/.json`.
  No Godot import step — the engine loads the bin directly.
* Clip set per race: idle/walk/charge/attack×n/death×4 + race personality layers as they
  land (undead shamble, goblin hop, orc plant+war-cry). Walk clips: note true stride length
  in the manifest (the engine drives playback rate from velocity — anti-foot-slide).
* **VERIFY GATE (non-negotiable)**: reconstruct 3 sampled frames per clip from the baked
  texture in Blender and measure vertex error vs the depsgraph truth — **<2 mm or the bake
  fails**. This gate is what keeps the baker from becoming the old turntable bridge.
* House law applies: headless, re-runnable, never saves sources, hash-asserted.

## 4. MANIFEST — `export/manifest.json`
One JSON the engine's UnitModelResolver reads: per unit_id → race, tiers present, variants
per tier, glb paths, armature scale, mount flag. Emit it from the export script — never
hand-edit. The engine falls back to (dead) sprites on any missing entry, so a hole = an
invisible unit, silently: emit COMPLETE or fail loud.

## 5. FIRST DELIVERY (the 10-bake battle — before the full ~80–120)
Human vs Undead, 5 units each, variants included where built:
human: spearman t2, swordsman t3, sword_shield t3, archer t2, knight t4 ·
undead: skelwar t1 (+b/c), barrowward t3 (+b/c), gravearch t1, gibbet-risen t1
(bandit id — skeleton t1 body), undead_general t3. Plus both races' VAT bins.
Display names come from `war_room/synthesis.md` §II — ids stay yours.

## 6a. SIEGE PROPS (addendum 2026-08-25, closes the gap flagged by siege_weapons_decree_2026-08-25.md §CONTRACT GAP)
* Path/name: `assets/models/units/export/siege/<race>/<engine_id>.glb` — `<engine_id>` = the
  wielding regiment's id (`stonehurler`, the Aides' id for the Gibbet Frame…).
* **Static mesh only: NO armature, NO COLOR_0, NO actions, NO VAT.** Engines never pass through
  the crowd shader; they render as plain static instances. A skinned engine is a contract
  violation, not an upgrade.
* **NOT a mount.** The manifest entry for an artillery regiment carries `"engine_glb": <path>`;
  the `mount` flag stays reserved for merged rider+mount VAT rigs. Crew renders as the crewing
  unit's normal infantry GLB/VAT — the engine GLB carries NO crew geometry and NO crew empties
  (`ArtilleryFormation` places the 270° crew arc procedurally engine-side; bespoke stations
  would be a contract amendment, never empties smuggled into a GLB).
* Class ceilings: **≤1,000 tris per engine** (the hero-prop ceiling the siege decree already
  applies to the human guns) · textures painted into the race sheet's free canvas, embedded
  copy **≤1 MB** (standing law).
* Conventions unchanged: forward −Y, up +Z, origin at ground centre, base at z=0.

## 6. WHO DOES WHAT
You: export mode in build_unit.py, the baker, the verify gate, the manifest, the deliveries.
Game side (this window's successors): the shader that consumes COLOR_0+VAT, the resolver,
Formation3D, corpse field. Blocking questions → message the roster window or leave notes in
this file's margin. Delegation law applies your side too: Opus for Blender per standing
ruling; mechanical export sweeps can go cheaper.
