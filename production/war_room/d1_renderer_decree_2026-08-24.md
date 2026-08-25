# DECREE — D1 RESOLVED: THE 3D BATTLE RENDERER (2026-08-24)

Caleb's rulings, verbatim: **"i want 3d models in the game"** · **"i want this to be a 3d rts
game."** The D1 fence deferred on 8/18 is decided: 3D soldiers ARE the battlefield; the sprite
renderer and the turntable-bridge plan are dead. Weave of
`analysis/d1_{technical_director,godot_specialist,devils_advocate}.md` — read those for the
numbers; this decree records what is LAW and the build order.

**ENGINE FACT (Arbiter-verified, supersedes every 4.6 note):** `project.godot:19` declares
**`("4.7", "Forward Plus")`**. The RECON 4.7 editor on this machine runs it. No download, no
version-law conflict. The stale "4.6, no binary" memory is corrected.

## I. THE ARCHITECTURE (all three architects converge)
1. **One MultiMeshInstance3D per regiment** — preserves the root-moves/local-slots law, so a
   marching regiment costs ZERO instance-transform writes; ~80 draw calls at 40v40.
2. **Bone-matrix VAT, one texture per RACE**: 41 bones × 3 texels × ~240 frames RGBAH ≈
   **245 KB per race, shared by every tier/variant of that race** (rig + clip-library
   invariance; the orc/goblin hunch rewrote rest bones, hence per-race not global). Cavalry
   merged rig ~75 bones ≈ 410 KB. Per-vertex VAT is REJECTED (≈155 MB across configs; breaks
   the 1 MB texture law).
3. **Skinning in-shader, 2-bone limit** packed into COLOR_0 on the export COPY (PSX weights are
   near-rigid; fingerprint law untouched — exports always work on a temp copy). Delivery as raw
   `.bin` + JSON manifest loaded via `Image.create_from_data(FORMAT_RGBAH)` — **bypasses the
   importer entirely**, which retires the import-repack risk the TD front-loaded.
4. **INSTANCE_CUSTOM** = (clip index, clip start time, variant bits, flags); full float32 is a
   **Forward+ guarantee — assert the rendering method at `_ready()`** (Compatibility halves
   precision, godot#96503). Team tint = per-regiment shader uniform, not per-instance.
5. **Race scale rides the instance/node transform free** (goblin 0.70 → Tegnar 1.6256).
6. **Cavalry = one merged rider+mount instance** — the Blender seat contract already welded
   them; twin synced MultiMeshes would re-solve the seat at runtime and drift.
7. **The VAT shader ports the GPU heightmap ground-snap verbatim on day one** — it is the
   terminal fix for the floating-units bug class and does not get to regress. **Walk-cycle
   playback rate is driven by real velocity per regiment** or the sprite-era foot-slide returns
   10× more visible (DA #9).

## II. LOD & CALEB'S SPRITE QUESTION — RULED
Measured at current camera limits (10–80 m): men are 11–127 px; 3,000 men + corpses ≈ 4.8 M
verts ≈ **<2 ms GPU. NO LOD rung ships at current limits.** Two escalations are SPEC'D with
named triggers, built only when a trigger fires:
* **Skeleton3D promote tier** (close-camera fidelity) — trigger: design raises caps ×4 or a
  cinematic camera lands.
* **Auto-generated impostor tier** — trigger: zoom limit raised >150 m OR bench V1 measures
  >4 ms GPU at max zoom. If built, impostors are captured from the GLBs as a
  `render_anim_strip.py`-sibling byproduct. **Never the old 13-frame atlas contract; never
  hand-authored; two-bakes-must-agree is the named cost.** Expected: never triggers.

## III. GORE (his ask today — RECON doctrine at RTS scale)
* **The live crowd never plays deaths.** A kill hands the man to **CorpseField3D** with the
  death clip starting at hand-off; the non-looping clamp IS the corpse pose — plays the fall,
  holds forever. Chunked 256-instance static pools, **cap 2,000 with ring-fade** (cap is a
  tunable; DA's gate demands 3,000 ≤ 2 ms — bench decides the shipped number).
* **Undead keep the BoneDropManager taxonomy** (just re-keyed on race) → static bone-pile
  MultiMesh; crumble melt feeds it through the normal casualty path (already wired today).
* **Gibs**: pooled GPUParticles3D bursts, event-driven (blasts, monsters, kills_per_wound>1),
  4 bursts/s cap. No per-death physics chunks, ever, at this scale.

## IV. PIPELINE & CONTENT
* `build_unit.py -- export-glb` per config → `export/<race>/<unit_id>_t<tier>.glb` (merged
  body+armour+weapon, temp-copy law, ≤1 MB sheets). **The §B refit key `<unit_id>_t<tier>` is
  the model-variant key** — the tier ladder appears in-game as actual model swaps.
* `bake_bone_vat.py`: headless, re-runnable, never saves sources, **depsgraph-reconstruction
  verify gate <2 mm against Blender's own truth** — the numeric gate that keeps the baker from
  becoming the turntable bridge in a new costume (DA #8).
* `UnitModelResolver` maps unit_id+tier → GLB via the exporter's manifest; **empty resolve
  falls back to the sprite path so every migration commit boots.**
* **First-battle minimum content: ~10 bakes** (2 factions × 5 units; tiers card-only at
  first). Full roster ≈ 80–120 bakes follows the proven pipeline, not precedes it.

## V. MIGRATION (bootable at every step)
1. `Formation3D` duck-type-identical to SpriteFormation; slot/cohesion/rally/scatter/obstacle/
   ground-snap logic ports verbatim (cohesion feeds combat bonuses — regiment.gd:508 keeps
   working). The 8-direction camera-relative sprite machinery is DELETED, not ported.
2. Re-point the two direct atlas callers: `combat_manager.gd:102`, `combat_audio.gd:166`
   (`SpriteUnitAtlas.direction_from_vector`) → a facing helper on the formation.
3. regiment.gd changes at 3 sites; damage flash, selection, minimap, banners, LOS live at
   regiment/UI level and SURVIVE — do not rebuild them.
4. **Saves**: replace serialized `sprite_atlas_path` with the id-keyed model field + a load
   migration (old saves currently go invisible — today's retirement made this live); add the
   new resource fields to `REGIMENT_SAVE_SKIP` so saves never serialize VAT textures by value.

## VI. THE GATES (numbers, not vibes — DA's, adopted)
* **B0 (FIRST, before any build)**: sprite-era baseline, 40v40 exported build on HIS GPU —
  the EA audit's never-run M12. Nothing is judged without it.
* **V1**: 3,200 men marching — renderer ≤8 ms pass / >10 ms redesign; max-zoom case ≤4 ms
  (the impostor trigger).
* **V2**: max-speed camera pan — zero frames >20 ms (promote-thrash guard).
* **V3**: 3,000 corpses ≤2 ms.
* Vertical slice `tests/vat_slice/`: one 40-man regiment (idle/walk/attack/death + corpse
  hand-off) with a 1,600–3,000-man stress toggle and in-scene GPU/script p95 budgets.
  **Acceptance is Caleb's eye on his GPU** — the bench runs in his session, or with his nod.
* Named walls the gates watch (DA): per-frame buffer uploads from GDScript, sim `_process`
  count past 1,500 men — the renderer is not the only suspect at 3,200.

## VII. WHAT DIES · WHAT THIS UNLOCKS
Dies: turntable bridge (EA M3–M5), SpriteUnitAtlas, 8-direction machinery, the 64×128-cell
Tegnar problem, the two-bakes sprite contract. Unlocks: tier ladders visible as real models
(his upgrade ask), Tegnar at true 2.93 m, persistent battlefield dead, campaign→battle terrain
continuity on the shared TerrainEngine (grid-world design, separate council pending his three
answers), and the gore-variance ideas from RECON without a second art pipeline.

## VIII. EFFORT & ORDER
~9–10 agent-days, 7 phases: B0 baseline → exporter+baker+verify gate → vertical slice (shader,
Formation3D, corpse field) → bench on his GPU → migrate battle scene + saves → 10-bake first
battle → full-roster bake-out. Riskiest pieces front-loaded into the slice.

## IX. FOR CALEB
1. **The bench is yours**: B0 + the slice must run on your GPU — say when, and whether we may
   launch the 4.7 editor on BP for it (never while your RECON session needs the machine).
2. **Corpse persistence cap** — 2,000 ring-fade proposed; "bodies never fade" is a toggle away
   if the bench allows.
3. **EA honesty**: the 3D pivot replaces the sprite bridge on the critical path (~9–10 agent-
   days + bake-out). Date moves or day-one scope shrinks — your call, flagged, not answered.
4. Sprite impostors: ruled OUT unless a named trigger fires — your "LOD reasons" instinct is
   covered by the cheap-mesh rung and the trigger spec, not a second art pipeline.
