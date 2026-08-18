# RTS Engineering Practice Research (2026-08-18)

For the FIX THE GAME plan. Context: two-tier movement (hidden leader
NavigationAgent3D+RVO, 40-man sprite MultiMesh regiments); pains: floating,
formations sweep obstacles, direct-move bypasses navmesh, clunky orders,
sub-realtime 40v40. Recommendation stance: evolve, don't rewrite.

## A. GROUP/FORMATION MOVEMENT
Landscape: (1) Flow fields (SupCom2, Game AI Pro ch.23 Emerson) — shared
per-goal fields, shines for 100+ agents converging on SHARED destinations;
overkill per-formation. (2) Navmesh A* + funnel + boids steering (StarCraft 2,
Anhalt GDC 2011) — units NOT in the navmesh; philosophy: responsive over
realistic (units slide/compress, never physically block). (3) Formation slots
+ virtual leader (Pottinger's AoE "Coordinated Unit Movement" — still the
reference; Total War = regiment-level pathing, men slot-attracted +
neighbor/obstacle-repelled; modern framing: virtual anchor + deterministic
slot reassignment so men never cross to far slots). (4) ORCA/RVO failure
modes are OUR bugs by name: mutual-yield deadlock (V-RVO/RRVO papers exist to
fix it), oscillation, and Godot's radius-gap zero-velocity trap; worst case =
non-circular footprints approximated as one big circle (a 40-man line).
(5) Boids done right (jdxdev "Boids for RTS"): avoidance is directional
steer-around locked to ONE side of forward (kills flicker); perpendicular to
goal when path clear; synchronized/transitive arrival (stop collectively);
blend BEFORE clamp — avoidance modifies path-follow, never replaces it.

Shipped reality: SC2 = navmesh+funnel+boids, no RVO. Swarm games = flow
fields. Total War = regiment path + slots + repulsion. **Nobody ships pure
ORCA for formations.**

RECOMMENDATION: keep two-tier. RVO OFF between men of one regiment
(avoidance layers/masks) — intra-formation = slot-seek + cheap one-sided
separation. RVO/priority for leader-vs-leader only; moving/engaged regiments
get higher avoidance_priority so idle ones yield (kills mutual-yield). Fold
flocking into the DESIRED velocity before set_velocity. Deterministic
nearest-slot reassignment on reform. No flow fields for now.

## B. TERRAIN GROUNDING AT SCALE
Tiers: (1) CPU bilinear heightmap lookup — O(1), the standard; raycast-per-man
is documented catastrophe (Bullet #2032: 1 FPS). (2) **GPU vertex-shader
snapping** — pass the heightmap texture to the instance shader, sample in
vertex(), CPU tracks 2D only. Terrain plugins (HTerrain/Terrain3D) do this.
Caveat: render and sim must share the SAME height data or units swim.
(3) Hybrid (the norm): sim keeps coarse CPU Y; render snaps exactly on GPU.
Corpses/decals: one lookup at spawn, terrain-normal from central differences.

RECOMMENDATION: one authoritative TerrainHeight service (bilinear get_height/
get_normal on the same data as the mesh); all sim queries it, zero raycasts.
Endgame: heightmap texture into unit_sprite.gdshader vertex() — fixes floating
PERMANENTLY (render height ≡ terrain) and deletes per-man Y from CPU. Sprite
bias = half sprite height, one constant, not scattered magic.

## C. OBSTACLE-AWARE FORMATIONS
Total War observed: regiment is the pathing unit; footprint that doesn't fit →
destination relocated to nearest fitting area, or block narrows to COLUMN
through the gap and re-forms; men slot-attracted + obstacle-repelled (local
deformation, no per-man replans). Techniques: clearance-based pathing (path
with formation half-width as radius); formation width state machine
(LINE↔COLUMN by corridor clearance, lerped); per-slot correction (project
slot onto navmesh + small repulsion). True split-around-island is rare in
shipped games — visual deformation sells it.

RECOMMENDATION: three cheap layers — clearance-aware leader paths; width
state machine (also IS the bridge behavior); slot navmesh-projection +
repulsion. **Never per-man pathfinding** (40x path cost + fallback hell).

## D. ORDER FEEDBACK SYSTEMS
TW's drag-order preview is pure UI-side math (the same slot template, rendered
as projected ghosts) — instant at mouse rate, no pathfinding involved.
Industry latency-hiding: on click, SAME FRAME: bark + selection flash +
destination decal + unit starts moving along a straight provisional line for
the first few hundred ms while the real path computes, then splices (AoE
budgets pathfinding behind exactly this ack layer — the "yes sir" exists to
mask queue latency). Path preview: poll once per order, ribbon/decal, refresh
on repath only.

RECOMMENDATION: two pipelines. Feedback (in _process, zero sim deps):
drag-ghost from existing slot templates + heightmap projection, facing arrow,
click marker, ack sound on mouse-up. Execution (sim tick): enqueue; leader
gets provisional navmesh-CLAMPED straight velocity ≤0.3s then swaps to the
agent path — this replaces and legitimizes the direct-move fallback as a
bridge, never a terminal state. **The clunk is feedback latency, not pathing
quality — cheapest big win in the plan.**

## E. DETERMINISM & PERFORMANCE
Norm: fixed-tick sim + interpolated render (Gaffer "Fix Your Timestep"). RTS
sim rates are LOW: 10-20 Hz (SC2 = 16 game loops/s). Lockstep/bit-determinism
is a multiplayer/replay need only. Time-sliced AI budgets universal (N path
requests per tick from a queue). Godot 4.4+ ships 3D physics interpolation
INCLUDING MultiMesh.

RECOMMENDATION: 10 Hz regiment/leader sim on the existing 0.1s tick bus; men
integrated at 10 Hz with interpolated MultiMesh fill (prev/curr lerp — pairs
with GPU grounding); one NavigationServer query queue (2-4/frame); neighbor
grid at 10 Hz; men as packed arrays, no per-man Objects. Skip lockstep;
seeded RNG per system if replays ever wanted.

## F. GODOT-SPECIFIC RTS PRACTICE
Consensus (slashskill scaling writeups, godot-open-rts, boid studies): no
per-unit physics bodies (CharacterBody3D-per-man is the documented killer);
units as data + spatial hash + MultiMesh = 1,000-2,000 units at 60fps;
avoidance recompute at ~0.2s cadence is visually fine; drive movement from
velocity_computed only; smix8's rework made RVO usable but the radius-gap
trap remains — community verdict: RVO for few distinct agents, hand-rolled
separation for masses. Steal selection/command plumbing from godot-open-rts.

## SYNTHESIS (priority by pain-per-effort)
1. B — TerrainHeight service + GPU snap (floating, forever).
2. D — instant-ack + drag ghost (the "clunky" perception, in days).
3. A — RVO rewiring (deadlocks and mush).
4. C — clearance + width machine + slot projection (obstacles, bridges).
5. E/F — 10 Hz sim + interpolation + packed arrays (sub-realtime 40v40).
NOT recommended: flow fields, lockstep, per-man pathfinding.
