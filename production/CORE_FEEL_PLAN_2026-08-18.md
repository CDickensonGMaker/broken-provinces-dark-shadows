# CORE FEEL PLAN — his morning battle verdicts, targeted at the root (2026-08-18)

HIS RULINGS (verbatim intents, all from watching the river battle):
1. Units must NOT float above terrain — they walk up and down the hills. TOP issue.
2. Units cannot pass through world objects — detect, go around, sometimes BREAK
   FORMATION to do it. "That's the Total War feeling."
3. No crossing water without a bridge (wade-fords out; bridge models commissioned).
4. Regular units kill ONE MAN AT A TIME on dice rolls; the unit dies with its last
   man. En-masse kills belong to SPECIALS only (artillery/trolls/dragons/wizards).
5. Water looks too modern next to the 90s ground; ground itself still reads
   old-Daggerfall, not the new engine.
6. Player orders outrank the AI, always.
7. Vision: one combat engine, reskinnable — Total War style AND a real-time
   WARGAME/Combat Mission-style game (he loves the concept, hates turn-based;
   the market's engine is ancient — ours can be the cheaper, modern one).

## THE ROOT DIAGNOSIS

The floating and the clipping are the SAME architectural gap: **only the leader
is physical.** The leader samples terrain height and paths on the navmesh; the
40 soldiers are MultiMesh instances hung on a FLAT formation plane at the
regiment origin. On any slope the plane cuts the hill — downhill men hover,
uphill men sink. Around any object the plane sweeps straight through — only the
leader's single point avoids. Everything else (fords readable as "walk on
water", buildings clipped) follows from soldiers not knowing the world exists.

## WORKSTREAM A — GROUNDED SOLDIERS (top priority, in flight)
A1. Per-soldier terrain sampling: every formation slot's world Y comes from
    terrain.get_height_at(slot world pos), cached per slot, refreshed as the
    regiment moves. Heightmap lookup is array math — 40 samples/regiment/move
    tick is cheap.
A2. Feet-anchored quads: verify the soldier quad pivots at the FEET (a
    center-origin quad floats half its height — the RECON trap).
A3. Regiment root keeps the leader's smoothed height (exists); soldiers no
    longer inherit it as their ONLY height.
A4. Probe: max |soldier_y - ground_y| across a marching regiment on
    forest_hills — assert < 0.5m. Numbers first, then his eye.

## WORKSTREAM B — SOLID WORLD + FORMATION FLOW
B1. Obstacle registry: dressing (battle_terrain) records every building/rock/
    tree-trunk footprint (AABB + radius) it spawns. (Buildings already carve
    the navmesh for the LEADER — this registry is for the soldiers.)
B2. Slot repulsion: the formation slot solver adds an obstacle term — a slot
    landing inside a footprint slides to the nearest free point; neighbors
    compress. The formation visibly BREAKS around a house and reflows after.
B3. Keep it PSX-cheap: only obstacles within formation radius checked, only on
    slot-recompute ticks (not per frame).

## WORKSTREAM C — LETHALITY DOCTRINE (landed, tuning)
- one wound = one man; RegimentData.kills_per_wound >1 makes a SPECIAL (giant/
  dragon 4, troll/wyvern/behemoth 3; artillery/wizards via blasts/spells). DONE.
- MELEE_DAMAGE_SCALE 7.0 (masked by the old bucket bug) -> 0.4 measured; 20v20
  deaths 26 -> 16 in 90 game-s. Target: fights read in minutes; keep tuning
  against the probe + HIS eye.
- Rout count 135/battle = churn worth one look (rally hysteresis at unit level).

## WORKSTREAM D — BRIDGES ARE THE CROSSING (agents in flight)
- Terrain agent: fords carve to full depth (channel = continuous nav hole),
  crossings spawn decks baked as the only nav path.
- Blender agent: bridge_wood_a/b/c GLBs + previews for his eye + bridge test
  wiring. Procedural deck is the fallback; GLBs preferred once landed.

## WORKSTREAM E — LOOK COHERENCE (agent in flight)
- Water: posterized bands, quantized ripple, banded glint — 90s water.
- Ground: slope splat + macro tint noise + wet channel banks, banded blends,
  nearest-neighbor — kills the Daggerfall flatness without leaving PSX.

## WORKSTREAM F — COMMAND SUPREMACY (landed)
- Human orders set player_command_active; every AI issuer (auto-engage, plays,
  BT tasks) is gated at the commander choke point until the order resolves
  (arrival/contact/rout). DONE — needs his hands to confirm feel.

## WORKSTREAM G — THE ENGINE VISION (standing)
- Same math, three skins: fantasy Total War (now) -> imperial/turn-of-century ->
  REAL-TIME Combat-Mission-style wargame (suppression + CONTINUOUS fire seam
  already built; his ruling: real-time, never turn-based). Record in README the
  Combat Mission market note: old engine, starved fans, price the niche.

Execution: A = me, now. B = next (obstacle registry + slot repulsion). C tune
loop continues against the probe. D/E land from agents, then GLB swap + his eye.
