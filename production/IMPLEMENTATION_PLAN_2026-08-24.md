# THE 10-STEP PLAN — from today's decrees to a playable 3D RTS (2026-08-24)

Caleb's rulings this session: five factions in scope · Warhammer sprites retired ·
**3D models ARE the game** (D1 resolved) · upgrade loop must make the tier models appear ·
per-man look-variant peppering inside regiments · **regiment leaders wear the next tier up** ·
grand campaign = stacks on a 3D grid-world (design conversation open — his 3 answers pending).

Law for execution: **delegate coding to cheaper agents** (Sonnet for implementation, Haiku for
mechanical sweeps); Fable/lead session only decrees, weaves, verifies, and talks to Caleb.
Source decrees: `war_room/synthesis.md` (rosters+refit, EXECUTED ✅) ·
`war_room/d1_renderer_decree_2026-08-24.md` (renderer) · `GLB_EXPORT_HANDOFF_2026-08-24.md`
(Blender window's contract). Engine: **Godot 4.7 + Forward+** (verified; RECON's editor runs it).

## DONE TODAY (steps 0a–0c, for the record)
Rosters named+statted into .tres (36 files, checker green) · sprites retired+decoupled ·
Refit v2 + AI tier spawn + crumble/DEATHLESS/stride_scale/bone-drop re-key shipped ·
code-built armies tier-patched · D1 decree written.

## THE TEN STEPS
1. **B0 BASELINE BENCH** — exported build, 40v40, on Caleb's GPU (the never-run EA M12).
   Nothing after is judged without it. *Owner: Caleb's session + one Sonnet agent for the
   harness. Gate: numbers recorded in production/bench/.*
2. **GLB EXPORT WAVE (Blender window)** — per-config merged GLBs + COLOR_0 skin packing +
   manifest, per `GLB_EXPORT_HANDOFF_2026-08-24.md`. First 10 (2 factions × 5 units incl.
   variants), then the full ~80–120 including tier rungs, a/b/c variants, mounts.
   *Owner: caleb-30 window (Opus for Blender per standing law).*
3. **VAT BAKER** — `bake_bone_vat.py`: per-race bone-matrix textures (~245 KB/race,
   cavalry ~410 KB), raw .bin + JSON manifest, depsgraph verify gate <2 mm. *Owner: Blender
   window builds; lead verifies the gate output.*
4. **VERTICAL SLICE** `tests/vat_slice/` — crowd shader (VAT skinning + ground-snap ported
   day one + velocity-driven walk rate), Formation3D duck-type of SpriteFormation, one 40-man
   regiment idle/walk/attack/death, 1,600–3,000-man stress toggle. **Peppering + leader land
   here**: per-man variant assignment at spawn (N small MultiMeshes per regiment, one per
   variant present) and the leader slot rendered at min(tier+1, cap). *Owner: Sonnet agent(s).
   Gates V1/V2: ≤8 ms renderer at 3,200; zero >20 ms frames on max pan.*
5. **CORPSE FIELD + GIBS** — CorpseField3D (death-clip clamp IS the corpse pose; cap 2,000
   ring-fade, tunable), bone-pile MultiMesh behind BoneDropManager, pooled gib bursts on
   special kills. *Owner: Sonnet. Gate V3: 3,000 corpses ≤2 ms.*
6. **BATTLE MIGRATION** — Formation3D replaces SpriteFormation behind the same interface;
   re-point the two direct atlas callers (combat_manager.gd:102, combat_audio.gd:166);
   UnitModelResolver with sprite-fallback so every commit boots; save migration (id-keyed
   model field replaces sprite_atlas_path; REGIMENT_SAVE_SKIP gains the new fields).
   *Owner: Sonnet, lead reviews the interface seam.*
7. **FIRST 3D BATTLE ON HIS EYE** — the 10-bake battle (human vs undead recommended: both
   fully REAL rosters + crumble on display), tier models visible via refit, leaders and
   variant peppering visible in line. **His eye is the gate — nothing polishes past it.**
8. **FULL ROSTER BAKE-OUT** — remaining factions/tiers/variants/mounts through the proven
   steps 2–3 pipeline; monsters and mounted rows land as their models land. *Owner: Blender
   window + one Haiku sweep agent for manifest/resolver bookkeeping.*
9. **GRID WORLD + 3D CAMPAIGN MAP** — after Caleb answers the three open design calls
   (resources pooled vs raidable · world size ~40 provinces · shared grid with the RPG):
   convene the campaign-map council, then build WorldCell/Province schema, pixel-per-cell
   authoring maps, province-ID border shader, revive campaign_map_3d/fog_of_war_3d, stacks
   as figurines, battle handoff carries cell biome+heightpatch (TerrainEngine both sides).
   *Owner: council (lead) then Sonnet agents.*
10. **BALANCE + POLISH LOOP** — melee-ledger round-robin on the five-faction roster
    (duel-runner lists already refreshed), NTW follow-ups in decree §F order (BattleRules kv
    table → faction morale profiles → AIPersonality .tres → formation-as-data → orc war-cry
    yell audio), theme-pack rip-art retirement (Caleb's call pending). *Owner: Sonnet/Haiku.*

## STANDING CAUTIONS FOR WHOEVER PICKS THIS UP
Never launch Godot/the game while Caleb's machine is busy without his word · exports always
work on temp copies (glTF exporter mutates source meshes) · `_unused/` is fossil law, never
delete · ids are name-agnostic, display names are the decree's · old saves go invisible until
step 6's migration · theme_pack emblems/banners are STILL rip art (flagged, unretired).
