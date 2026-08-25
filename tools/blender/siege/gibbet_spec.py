"""THE GIBBET FRAME -- undead siege engine, build spec.

Decree `production/war_room/siege_weapons_decree_2026-08-25.md` (UNDEAD item) +
`production/war_room/analysis/siege_weapons_design.md`.

CALEB'S HOLD (2026-08-25): this model is FOR HIS EYE ONLY.  Build it, gate it,
render it.  Do NOT export a GLB, do NOT touch `export/manifest.json`, do NOT
emit a manifest_patch.  Nothing here writes outside
`assets/models/siege/undead/` and `production/`.

WHAT IT IS
----------
A gallows turned into a mortar-class throwing engine.  Two uprights carry a
head beam; a rigid arm pivots below the beam; the counterweight hanging off the
short end IS a corpse-cage.  Vertical "T" silhouette -- the thing no other
engine in the five-faction set has.

REFERENCE, MEASURED BEFORE ANYTHING WAS MODELLED
------------------------------------------------
Gallows / gibbet, real structures:
  * Sierra County Sheriff's Gallows (1885, California): **14.5 ft = 4.42 m tall**,
    plan approx. 10.5 x 11.5 ft = 3.2 x 3.5 m.
  * A gallows rebuilt 1886: **12 x 12 in oak columns (0.30 m square)**,
    **11 x 9 in crossbeam (0.28 x 0.23 m)**, 16 x 20 ft platform.
  * Gibbet of Montfaucon (Paris): 4-6 m tall, 12-14 m long.
  => the donor `buildings_joined/gallows.glb` is 3.00 x 3.26 x 4.15 m with
     0.30 m square posts and a 2.50 x 0.20 x 0.20 head beam: it is ALREADY
     inside the historic band, which is why it is the frame donor.

Counterweight trebuchet geometry:
  * long-arm : short-arm ratio **4:1 to 6:1** (5:1 is the usual figure).
  * pivot height must exceed (short arm + the whole depth of the weight) or the
    counterweight strikes the ground.
  => this build: long 3.60 m / short 0.70 m = **5.14 : 1**, pivot at 4.30 m,
     short arm + chain + cage = 0.70 + 0.30 + 1.00 = 2.00 m << 4.30 m.  Clear.

SCALE
-----
Crew are the 1.7 m skeleton family (`ud_gibbet_body` measures 1.800 m).  The
brief asks for "~2 stories, taller than it is wide": this frame is **5.65 m**
tall (3.3x a crewman, a two-storey structure) and 3.30 m wide -> **1.71 : 1**.
The project's squint register is 44 px for a 1.7 m man = **25.88 px/m**, so the
engine is 146 px tall at the RTS read where a man is 44 px.

REGISTER (undead), from `war_room/analysis/race_armor_research.md` sec 1.3 as
encoded in `tools/blender/units/tone_armour_materials.py:TARGET_L`
  bone brightest .......... arm_bone       L 134   (payload skull, caged head)
  duller bone ............. arm_bone_grey  L 104   (bone struts) -- the CEILING
                                                    for anything that is not bone
  grave-cloth ............. arm_rag        L 100   (noose)
  grave timber ............ ud_grave_timber L 82   (new; see below)
  the ONE dark step ....... arm_rust_dark  L  60   (iron: cage, bands, collars)
`ud_grave_timber` is the only new material.  L 82.0 is not invented: the
catapult family's own `Wood_Main` measures **L 82.3**, so the undead frame sits
on the horde/stock timber VALUE and separates by hue (grey-brown, chroma pulled
out) and by its bone accents -- it does not add a second dark, which sec 1.3
forbids.  Every other value is copied BIT-IDENTICAL from
`undead_army_units.blend`, so the engine and the men who crew it are the same
palette by construction, not by eye.

NO PROCEDURAL GEOMETRY.  Every member is a donor part re-proportioned or
uniformly scaled; the donor is named per part in `PARTS` below.  Nothing is
created with `bpy.ops.mesh.primitive_*`.
"""

PX_PER_M = 25.88          # 44 px for a 1.7 m man, the project's squint register
TRI_CEILING = 1000        # hero-prop ceiling, GLB_EXPORT_HANDOFF sec 6a
MAN_H = 1.7               # the crew datum

# ------------------------------------------------------------------ donors
DONORS = {
    "gallows": "assets/models/buildings_joined/gallows.glb",
    "catapult": "assets/models/3d units/great_catapult.glb",
    "skeleton": "assets/models/units/undead_army/undead_army_units.blend",
}

# Gallows donor parts are addressed by bbox signature after a 1e-4 weld, NOT by
# name: the glTF is fully vertex-split, so `gallows.012` before the weld and
# after the weld are different things.  Signatures measured 2026-08-25.
GALLOWS_SIG = {
    "POST":      (0.30, 0.30, 4.00),    # 12 tris -- the 12x12 in oak column
    "HEADBEAM":  (2.50, 0.20, 0.20),    # 12 tris -- the crossbeam a man hangs from
    "PLATFORM":  (3.00, 3.00, 0.30),    # 12 tris -- scaffold block -> ground sills
    "STEP":      (1.20, 0.50, 0.20),    # 12 tris -- scaffold step -> tie beams
    "STRINGER":  (1.30, 1.216, 0.447),  # 12 tris -- the raked stair rail -> braces
    "ROPE":      (0.052, 0.06, 1.80),   # 20 tris -- the hanging rope
    # 64 tris -- the gallows' OWN noose loop, sixteen little links in a ring.
    # It replaced `ud_gibbet_noose` (19 tris) after looking: that piece is a
    # collar FITTED to a skeleton's neck, and standing it up on its own at 1.5x
    # it renders as a spray of loose triangles.  A fitted accessory from the unit
    # library is not a free-standing prop.
    "KNOT":      (0.35, 0.05, 0.35),
}

# ------------------------------------------------------------- dimensions (m)
D = dict(
    post_x       = 0.62,    # |x| of each upright's centreline
    post_sq      = 0.30,    # 12x12 in, the 1886 gallows column
    post_z0      = 0.24,    # sits on the sill
    post_z1      = 5.05,

    beam_half    = 1.65,    # head beam spans 3.30 m -> 1.03 m proud of each post
    beam_y       = 0.34,
    beam_z0      = 5.05,
    beam_z1      = 5.41,

    garm_x       = 0.26,    # the gibbet arm: the projecting bar a body hangs from
    garm_y0      = -1.35,   # ...and the bar that keeps the T readable in side view
    garm_y1      = 0.55,
    garm_z0      = 5.41,
    garm_z1      = 5.65,    # <- top of the engine

    sill_x       = 0.34,
    sill_y       = 1.45,    # sills run y -1.45 .. +1.45
    sill_z1      = 0.24,

    tie_y        = 1.28,    # two cross sills
    tie_half_x   = 0.79,
    tie_z0       = 0.02,
    tie_z1       = 0.24,

    axle_z       = 4.30,    # the arm's pivot
    axle_half_x  = 0.50,
    axle_r       = 0.09,

    arm_long     = 3.60,
    arm_short    = 0.70,    # 5.14 : 1
    arm_tilt_deg = 20.0,    # cocked: long end down-and-forward, cage raised
    arm_sq       = 0.20,

    spoon_scale  = 3.80,    # catapult Spoon.001 (0.14 m) -> 0.53 m cup
    shot_scale   = 3.50,    # catapult Projectile -> 0.32 m grave-stone

    # SIZED UP AFTER LOOKING, not before.  At 0.62 x 1.00 m with 0.055 m bars the
    # cage measured 16 px at the register and disappeared into the posts and the
    # head beam's shadow in a close render -- and the cage IS the identity ("the
    # corpse-cage or grave-weight IS the counterweight").  0.82 m still clears the
    # posts' inner faces at +/-0.47 m by 0.06 m each side.
    cage_w       = 0.82,    # the corpse-cage: the counterweight, and the identity
    cage_h       = 1.25,
    cage_bar     = 0.075,
    chain_len    = 0.30,

    noose_drop   = 1.15,    # rope from the gibbet arm's forward tip
    noose_scale  = 1.55,    # the loop has to be a loop at 10 px, not a speck
    skull_scale  = 1.70,
)

# ---------------------------------------------------------------- materials
# rgb copied verbatim from undead_army_units.blend (measured L in the comment)
MATERIALS = {
    "arm_bone":       ((0.341170, 0.227930, 0.104530), 0.70, 134.0),
    "arm_bone_grey":  ((0.160590, 0.137170, 0.093680), 0.75, 104.0),
    "arm_rag":        ((0.136030, 0.127160, 0.106460), 0.95, 100.0),
    "arm_rust_dark":  ((0.104010, 0.036710, 0.013160), 0.75,  60.0),
    # the one new material: solved at build time to L 82.0 off this grey-brown
    "ud_grave_timber": ((0.140, 0.125, 0.100), 0.90, 82.0),
}
