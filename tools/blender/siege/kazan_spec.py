"""THE KAZAN STONE-THROWER -- the horde's one engine, as a re-dress spec.

    python kazan_spec.py        # print the design table, the tri arithmetic and
                                # the palette fences (no Blender needed)

DECREE.  `production/war_room/siege_weapons_decree_2026-08-25.md` HORDE item:
"GREENLIT, zero new design.  The Kazan Stone-Thrower is already fully decreed as
data (goblin-only, the faction's ONLY engine) and is currently the bare stock
catapult -- no goblin identity at all.  The build is a retone/re-dress of the
existing prop into the horde language (crude timber, wicker, war-paint cells
already painted this wave) inside the measured ~85% free canvas of
hd_units_sheet."  Contract: `GLB_EXPORT_HANDOFF_2026-08-24.md` section 6a.

NO PROCEDURAL GEOMETRY.  Every vertex that ships came out of
`assets/models/3d units/great_catapult.glb`.  Each dressing piece below names the
SOURCE PART it is a duplicate of and the edit applied to it.  The source file is
opened read-only and its sha256 is asserted unchanged at the end of every run.

===============================================================================
1.  THE SOURCE, MEASURED (2026-08-25, headless import, nothing saved)
===============================================================================
372 tris / 24 objects / 4 flat materials (Wood_Main, Wood_Dark, Rope, Stone),
zero images, zero UV art -- every part is unwrapped over most of the 0-1 square
(u 0.125..0.875, v 0..1 on all sixteen boxes), which is the same unpaintable
whole-square UV the human gun pass measured and recorded as a contract note.
It is an ONAGER, correctly: two side rails + cross rails + centre beam, four
feet, a leaning A-frame with a top crossbar, a padded stop bar on two supports,
a torsion bundle (octagonal prism, Rope) with a two-segment throwing arm through
it, a spoon and a stone.  The reference (Commons: `Desktop Onager Model`,
`Onager de Reffye` engraving, `Traction Trebuchet Model` 1+2, Cardiff and
Alghero reconstructions) shows the same member list, so the SILHOUETTE IS NOT
THE DEFECT -- the dressing is.  This build changes no member's role.

Part topology, welded at 1e-5 (this is what can be duplicated and edited):
    16 boxes           8 verts / 12 tris each -- rails, beams, braces, feet,
                       A-frame, crossbar, stop bar, arm segments
    TorsionBundle      16 verts / 28 tris -- an OCTAGONAL PRISM (Rope)
    Spoon.001          32 verts / 56 tris -- a shallow BOWL (Wood_Main)
    Projectile         20 verts / 36 tris -- an icosahedron (Stone)
Every part is a closed shell: 0 boundary and 0 non-manifold edges, all of them.

===============================================================================
2.  SCALE -- THE ONE THING THE SOURCE HAS FLATLY WRONG, AND IT IS MEASURED
===============================================================================
The source prop is **0.672 x 0.912 x 0.594 m** and `stonehurler_regiment.tres`
renders it at `artillery_model_scale = Vector3(1, 1, 1)`.  Three independent
measurements say that is too small by roughly the factor used here:

  a) THE ENGINE'S OWN COLLISION CONSTANT.  `artillery_formation.gd:229-230`
     builds every artillery piece's collision as
     `box.size = Vector3(2.0, 1.5, 3.0) * model_scale`, commented "Artillery is
     roughly 2x1x3 meters scaled".  The shipped catapult is 3.3x smaller in
     length than the box the engine builds for it.
  b) THE CREW.  The Kazan is goblin-crewed by decree and a goblin stands
     **1.204 m** (`horde_shields.RACE["goblin"]["stature"]`, itself measured off
     the shipped body).  At native scale the deck sits at 0.16 m and the stop bar
     at 0.30 m -- the whole machine is below a goblin's waist.
  c) THE SIBLING ENGINES.  The human exports ship at 1.58 m (mortar) to 2.9 m
     (war wagon) long.  A catapult at 0.91 m is 58 % of the shortest gun in the
     game and the only engine in the roster smaller than the men working it.

SCALE = 2.40 puts the bare frame at 1.613 x 2.189 x 1.425 m and the DRESSED,
re-cut engine -- which is what actually ships -- at a MEASURED
**1.959 x 2.608 x 1.301 m** (report `dims_m_xyz`).  That is inside (a)'s
collision box on all three axes with 4 cm to spare on the widest, and it stands
1.301 m against a 1.204 m goblin: the machine just clears its crew's heads,
which is the right read for an onager (a low, squat engine) rather than for a
trebuchet.  Real onager base frames run 2-3 m; 2.61 m sits in that band and the
five-goblin crew of one piece has room to work it.

The 4 cm of collision margin is thin and it is thin ON PURPOSE-ADJACENT rather
than by design: it is the crew step, the one asymmetric piece, that spends it.
`fits_collision_box` is a hard gate in the report for exactly that reason.

This is the one number in the file that is a CHANGE rather than a dressing, so
it is stated here, gated in the report, and revertible by editing SCALE alone.

===============================================================================
3.  THE HORDE LANGUAGE, AND WHY THE GOBLIN VERSION OF IT LOOKS LIKE THIS
===============================================================================
`horde_shields.py` sec 3 fixed the race's read this wave and this engine inherits
it verbatim rather than inventing a second horde dialect:

    ORC     battered, asymmetric, one gesture, big
    GOBLIN  "tidy, matched, complete" -- a turned circle, a bright wicker rim,
            marks that are CENTRED and REPEATED

The Kazan is the GOBLIN's machine (decree: "the inversion identity says the
goblins run the machines"), so "crude" here means CRUDE MATERIAL, not crude
work: unsquared logs, rope where a human would use iron, wicker where a human
would use plank -- all of it fitted tidily and matched left-to-right.

**THE ENGINE CARRIES NO FORGED IRON, AND THAT IS THE SAME RULING AS THE SHIELD.**
`horde_shields.py` sec 1 deletes the donor shield's iron boss because "these
shields are the horde's OWN make -- boards and paint -- and research sec 2.3's
horde fence is that their METAL is dwarf factory stock they did not make."  A
goblin-built engine is under the identical fence, so every job iron would do is
done by rope or by timber: lashed joints instead of straps, a timber windlass
drum instead of a geared one, a wicker screen instead of a plated mantlet.  The
absence is the statement; `check_language()` asserts it.

===============================================================================
4.  THE DRESSING TABLE -- donor, edit, tris, and what each one BUYS at 44 px
===============================================================================
The RTS read is 44 px for a 1.7 m man = **25.88 px/m** (`siege_spec.PX_PER_M`).
At that register the whole engine is 57 px wide.  Detail below ~3 px is texture,
not geometry -- the human gun pass proved that by culling on it -- so the
geometry budget goes to things that change the OUTLINE and the texture carries
the rest.  Each row states its own px size at the 44 px read.

  piece            donor part        n  tris  world size      px   what it buys
  ---------------- ----------------- -  ----  --------------- ---- ------------
  WickerScreen     CrossRail_0.35    3    36  1.34 x 0.56 m   35x14 the goblin
                   (box, widened, tilted, three MATCHED panels)      mantlet:
        research sec 2.3's own horde phrase is "a small dark box with a BRIGHT
        RIM", which is exactly what a woven screen with a light bound edge reads
        as.  Three panels, not one, because matched-and-repeated is the goblin.
  ScreenPost       Foot_0            2    24  0.09 x 0.61 m    2x16 holds it up
  AmmoBasket       Spoon.001         1    56  0.58 x 0.38 m   15x10 the wicker
                   (the donor IS a bowl -- scaled, not remodelled)   mass
  Stone            Projectile        3   108  0.21 m           5    the ammo the
                   (the engine is a STONE-thrower; the pile is the noun)  pile
  Lash             TorsionBundle     7   196  0.19 x 0.10 m    5x3  rope where
                   (octagonal prism, squashed to a band, one per joint)  iron
        would be.  Placed at the seven joints that sit ON the outline: both
        A-frame feet, the apex, both stop-bar ends, both torsion-bundle ends.
  WindlassDrum     TorsionBundle     1    28  0.58 x 0.22 m   15x6  the rear
                   (prism turned across the frame)                   lump
  WindlassLever    ThrowingArm       2    24  0.36 m            9   goblin-scale
        handspikes -- SHORT, because a 1.2 m crew turns a lever it can reach.
  CrewStep         Foot_0            2    24  0.53 x 0.31 m   14x8  THE
        INVERSION, in geometry: a two-tread mounting block bolted to the rail
        because the deck at 0.38 m is chest height on the crew.  "Goblins run
        the machines and their kit FITS" is a statement you can measure here.
  ---------------- ----------------- -  ----  --------------- ---- ------------
                                        496  added
                                        372  source, every part kept
                                        868  TOTAL   (ceiling 1,000, +132 spare)

THE MANTLET WAS BUILT TWICE, AND THE FIRST ONE WAS WRONG.  At 1.49 x 0.79 m its
top stood at native z 0.43 against an A-frame apex of 0.52 -- in the front and
rear tiles it covered the machine and the engine stopped reading as an onager at
all.  A splinter screen is not a wall: it is 0.70 m of world height off the
ground, which is cover for a crouching 1.204 m goblin and roughly HALF the
A-frame, so the arm, the bundle and the spoon all stay above the outline.  The
render is what said so; the tri count and the collision box were both happy with
the wall.

TIMBER, RE-CUT (no tri cost, and this is the "crude timber" clause):
  * every timber member's cross-section is SCALED x1.25 -- a rough-hewn log is
    fatter than a sawn beam, and thickening is the only crude-timber tell that
    survives to the 44 px outline (a 0.19 m rail goes to 0.23 m, +1.2 px on each
    edge, on eleven members at once);
  * and TAPERED, one end 1.14 / the other 0.88 of section, seeded per member --
    an unsquared log is thicker at the butt.  The taper is applied about the
    member's OWN end centroids, so the leaning A-frame and the raked arm keep
    their shear instead of being straightened by an axis-aligned scale.
  * it is a TAPER, not a jitter.  The orc's rim gets per-vertex jitter because
    the orc is battered; the goblin's timber must stay straight and matched or
    the two races stop being each other's inversion.

===============================================================================
5.  THE PALETTE -- every value inherited, none invented
===============================================================================
`horde_shields.PALETTE` is imported rather than copied, so the engine cannot
drift off the shields that shipped beside it.  Two entries are added here and
both are derived, not picked:

    stone_hi / stone_lo   a thrown river stone.  Pinned BELOW `bone_white`
        (L 176) so bone and paint stay the brightest thing on the race, and well
        above the L 40-55 black-paint band research sec 2.3 names as the horde's
        standing dark-blob problem.  L 117 / 89 -- the light one lands within
        1 L of the roster body benchmark (89.1), i.e. a stone reads as neither
        the brightest nor the darkest thing in the frame.
    rope_hi / rope_lo     the source GLB's own `Rope` material colour, converted
        from its linear base colour (0.22, 0.16, 0.10) to sRGB and split into a
        two-value twist.  The engine's rope therefore keeps the exact hue the
        prop already shipped with; only the value spread is new.

WAR PAINT.  The three GOBLIN glyphs from `horde_shields.PAINT["goblin"]` --
`rings` (bone_white), `chevrons` (brass), `cross_bars` (oxblood) -- drawn by
`build_horde_shields.paint_glyph` ITSELF, not re-implemented, so a change to the
shield's glyph changes the engine's too.  Placement follows the goblin's own
rule (centred, repeated, matched):

    rings       on BOTH A-frame uprights          a matched pair
    chevrons    repeated along BOTH side rails    the repeat
    cross_bars  centred on the mantlet's centre panel

The orc glyphs (handprint, twin_slash, ring_spot) are deliberately NOT used: the
Kazan is goblin-only by decree and an orc's slapped handprint on it would say the
orcs built it.

===============================================================================
6.  THE CELL -- 384 x 384 px into hd_units_sheet's free canvas
===============================================================================
`assets/textures/units/hd_units_sheet.png` is 1228x903 and measures **98.29 %
blank** (the decree's "~85 %" was the older estimate; this is the number off the
shipped file).  Used pixels occupy exactly two row bands, y 268-357 and y
812-891 -- nothing else on the sheet is sampled by anything.  The engine takes

    CELL = (12, 396, 576, 400)      top-left origin, image pixels

-- a STRIP, not a square, and the shape is forced by the sheet rather than
chosen: rows 358-811 are the only unbroken free band, so the tallest square that
fits there is 448 px, while the band is free across all 1228 columns.  The cell
clears the used bands by 39 px above and 17 px below.  Every pixel in it is
asserted blank before one is written, and the whole-file byte diff after the run
is asserted to lie inside it.

THE SIZE WAS SOLVED, NOT PICKED, AND THE FIRST TRY WAS WRONG.  A 384x384 cell
was measured at **33.1 px/m** -- half the race's own density -- because an engine
is 45 separate members and packs into ~260 small islands, where per-island
padding dominates: at 34 px/m a 0.1 m face is 3.4 px of art inside 6 px of
margin.  Dropping the pad to 1 px and taking a 1200x400 strip of the
free band raised it to 88.8 px/m -- past the race band the other way, and paying
for texels nobody can see at 44 px.  The shipped 576x400 is the width that lands
the MEASURED median on 61.5 px/m, i.e. between the goblin shield's 57.7 and the
orc shield's 65.1.  The density is measured PER FACE off the shipped UVs and
gated against that band with 30 % slack, because a frame of forty-five thin
members cannot pack as tightly as a disc.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = os.path.join(os.path.dirname(HERE), "units")
if UNITS not in sys.path:
    sys.path.insert(0, UNITS)

import horde_shields as HS                                       # noqa: E402

PX_PER_M = 25.88            # 1.7 m man = 44 px, the project's squint register
TRI_CEILING = 1000          # hero-prop ceiling, handoff section 6a
ENGINE_ID = "stonehurler"   # = the regiment id, stonehurler_regiment.tres
RACE = "horde"              # = the manifest race key (manifest.json uses "horde")
DISPLAY = "Kazan Stone-Thrower"
SOURCE_GLB = "great_catapult.glb"
SOURCE_FORWARD = "+Y"       # spoon/stone at +Y, stop bar at +Y -- it throws +Y
YAW_DEG = 180.0             # -> handoff 6a forward -Y

#: sec 2.  The one number that is a change rather than a dressing.
SCALE = 2.40
GOBLIN_STATURE = HS.RACE["goblin"]["stature"]          # 1.204 m, measured
COLLISION_BOX = (2.0, 1.5, 3.0)                        # artillery_formation.gd:230

#: sec 6.  Top-left origin, image pixels, in `assets/textures/units/hd_units_sheet.png`.
SHEET = r"assets\textures\units\hd_units_sheet.png"
SHEET_WH = (1228, 903)
CELL = (12, 396, 576, 400)
#: the race's own measured texel densities -- the band the engine must land in
TEXEL_BAND = (57.7, 65.1)
TEXEL_BAND_SLACK = 0.30     # +/-30 %: a frame of thin members packs worse than a disc

#: sec 5.  Imported, then extended by two derived entries.
PALETTE = dict(HS.PALETTE)
PALETTE.update({
    "stone_hi":  (120, 116, 110),      # L 117.0
    "stone_lo":  (92, 88, 84),         # L  88.6
    "rope_hi":   (150, 116, 82),       # the GLB's own Rope hue, lifted
    "rope_lo":   (96, 72, 48),
    # WICKER, RE-CUT AFTER THE FIRST RENDER.  `wicker_lo` 94.8 against
    # `wicker_hi` 148.8 is a 54 L step, and on a shield rim -- 6 px of edging --
    # that is the "BRIGHT RIM" research sec 2.3 asks for.  Spread across a whole
    # 1.3 m panel the same pair rendered as bright yellow CHAIN-LINK: the panel
    # was the loudest thing in the frame and it did not read as weave.  The
    # field now runs lo -> mid (a 24 L step, still visibly woven at 62 px/m) and
    # `wicker_hi` is kept for the BOUND EDGE only, which is where it earns its
    # contrast.  The render caught this; no number did.
    "wicker_mid": (146, 118, 76),      # L 119.0
})

#: face classes.  The source's four flat materials collapse to five painted
#: classes; `wicker` is the only one with no source material, because the source
#: has no wicker in it -- that is the whole point of the re-dress.
CLASSES = ("timber", "timber_dark", "rope", "stone", "wicker")
CLASS_ID = {c: i for i, c in enumerate(CLASSES)}

#: source material -> painted class
MAT_CLASS = {
    "Wood_Main": "timber",
    "Wood_Dark": "timber_dark",
    "Rope": "rope",
    "Stone": "stone",
}

#: sec 4.  donor part -> (count, edit id).  Read by the builder; the builder
#: refuses to start if a donor name is not in the imported source.
DRESSING = [
    # (new name pattern, donor part, count, class, note)
    ("WickerScreen_%d", "CrossRail_0.35", 3, "wicker",
     "three matched woven panels across the front"),
    ("ScreenPost_%d",   "Foot_0",         2, "timber",
     "the two posts the screen is lashed to"),
    ("AmmoBasket",      "Spoon.001",      1, "wicker",
     "the donor is a bowl; scaled, not remodelled"),
    ("Stone_%d",        "Projectile",     3, "stone",
     "the ammunition pile in the basket"),
    ("Lash_%d",         "TorsionBundle",  7, "rope",
     "rope where a human would put iron, at the seven joints on the outline"),
    ("WindlassDrum",    "TorsionBundle",  1, "timber",
     "a TIMBER drum -- no forged iron on a goblin engine"),
    ("WindlassLever_%d", "ThrowingArm",   2, "timber",
     "goblin-scale handspikes, short enough for a 1.2 m crew"),
    ("CrewStep_%d",     "Foot_0",         2, "timber",
     "the inversion, in geometry: the crew's mounting block"),
]

#: timber re-cut, sec 4
TIMBER_THICKEN = 1.25
TIMBER_TAPER = (1.14, 0.88)
TIMBER_SEED = 4517
#: members that must NOT be thickened: the two arm segments (a throwing arm is a
#: sprung spar and a fat one reads as a log lying on the frame) and the spoon.
NO_THICKEN = {"ThrowingArm", "ThrowingArm.001", "Spoon.001", "Projectile",
              "TorsionBundle"}

#: sec 5.  (glyph, palette colour, which parts carry it, how many repeats)
WAR_PAINT = [
    ("rings",      "bone_white", ("AFrame_-1", "AFrame_1"), 1),
    ("chevrons",   "brass",      ("SideRail_-1", "SideRail_1"), 3),
    ("cross_bars", "oxblood",    ("WickerScreen_1",), 1),
]

# ===========================================================================
# 7.  THE PLACEMENT TABLE
# ---------------------------------------------------------------------------
# NATIVE metres (pre-SCALE), in the source's own frame: +X right, +Y is the
# THROW direction (spoon at y +0.27, stop bar at y +0.11), +Z up.  Every number
# is anchored on a MEASURED landmark of the source, which is listed beside it,
# so a member that moves takes its dressing with it instead of leaving it
# hanging in space.  Landmarks, measured 2026-08-25 (before the timber re-cut):
#
#   side rails      x +/-0.264..0.336   y -0.44..0.44   z 0.079..0.157 (deck top)
#   cross rails     y +/-0.384..0.456
#   feet            z 0.046..0.086      <- the true ground-contact plane
#   A-frame         x +/-0.129..0.271   y -0.13..-0.07  z 0.072..0.522
#   stop bar        ctr (-0.011, 0.114, 0.271), 0.384 long
#   torsion bundle  ctr (0, -0.10, 0.22), 0.304 across the frame on X
#   spoon           ctr (0, 0.267, 0.491)      the loading lip
#   arm (leaning)   y -0.180..0.237     z 0.052..0.470
#
# THE STEP'S HEIGHT IS SOLVED, NOT PICKED.  After the re-cut the ground plane
# (foot underside) sits at z 0.041 and the deck top at z 0.167, i.e. 0.30 m of
# world height -- knee-high on a goblin, so the deck is not the problem.  The
# SPOON LIP is: at 0.886-1.27 m world it is above a 1.204 m goblin's shoulder.
# Two treads at world 0.108 m and 0.204 m put a crewman's chest at the lip.
# That is the inversion stated as a measurement instead of as a claim.
PLACEMENT = [
    # (name, donor, size_native_xyz, loc_native_xyz, euler_deg_xyz, class)
    # --- the mantlet: three MATCHED panels, in front of the front cross rail,
    #     wings raked back 22 deg so the screen wraps the crew's corner
    # y 0.450, NOT 0.505.  At 0.505 the whole screen assembly -- three panels
    # and two posts -- stood 0.062 m clear of the front cross rail, touching
    # only itself: five pieces of dressing bolted to nothing, which no tri
    # count, texel measure or silhouette delta could see.  `verify_kazan.py` is
    # what caught it.  At 0.450 the posts stand INSIDE the front cross rail
    # (rail y 0.375..0.465, post y 0.431..0.469) and the screen is carried by
    # the frame the way it would be built.
    ("WickerScreen_1", "CrossRail_0.35", (0.28, 0.028, 0.233),
     (0.000, 0.450, 0.216), (0, 0, 0), "wicker"),
    ("WickerScreen_0", "CrossRail_0.35", (0.14, 0.028, 0.210),
     (-0.205, 0.424, 0.206), (0, 0, 22), "wicker"),
    ("WickerScreen_2", "CrossRail_0.35", (0.14, 0.028, 0.210),
     (0.205, 0.424, 0.206), (0, 0, -22), "wicker"),
    # --- its two posts, standing ON the front cross rail at the panel joints
    ("ScreenPost_0", "Foot_0", (0.038, 0.038, 0.255),
     (-0.145, 0.450, 0.212), (0, 0, 0), "timber"),
    ("ScreenPost_1", "Foot_0", (0.038, 0.038, 0.255),
     (0.145, 0.450, 0.212), (0, 0, 0), "timber"),
    # --- ammunition, stowed on the deck BEHIND the screen and clear of the arm
    #     sweep (the leaning arm is at z 0.412 where the basket reaches y 0.18;
    #     the basket's top is z 0.312, so 0.10 native / 0.24 m of clearance)
    ("AmmoBasket", "Spoon.001", (0.24, 0.24, 0.16),
     (0.000, 0.300, 0.232), (0, 0, 0), "wicker"),
    ("Stone_0", "Projectile", (0.088, 0.088, 0.088),
     (-0.055, 0.275, 0.295), (15, 10, 20), "stone"),
    ("Stone_1", "Projectile", (0.082, 0.082, 0.082),
     (0.058, 0.288, 0.292), (-20, 25, 40), "stone"),
    ("Stone_2", "Projectile", (0.075, 0.075, 0.075),
     (0.000, 0.335, 0.300), (30, -15, 60), "stone"),
    # --- the rear windlass: a TIMBER drum (no forged iron on a goblin engine)
    #     lying across the rear cross rail, with two MATCHED handspikes
    ("WindlassDrum", "TorsionBundle", (0.09, 0.09, 0.24),
     (0.000, -0.415, 0.205), (0, 90, 0), "timber"),
    ("WindlassLever_0", "ThrowingArm", (0.026, 0.026, 0.150),
     (-0.135, -0.4460, 0.2705), (22, 0, 0), "timber"),
    ("WindlassLever_1", "ThrowingArm", (0.026, 0.026, 0.150),
     (0.135, -0.4460, 0.2705), (22, 0, 0), "timber"),
    # --- the crew's mounting block, at the loading side, by the spoon
    ("CrewStep_0", "Foot_0", (0.13, 0.22, 0.045),
     (0.400, 0.200, 0.0635), (0, 0, 0), "timber"),
    ("CrewStep_1", "Foot_0", (0.13, 0.22, 0.040),
     (0.375, 0.200, 0.1060), (0, 0, 0), "timber"),
]

#: (member, t along its long axis).  The lash is SOLVED off the member's own
#: cross-section at t -- `build_kazan_stonethrower.member_frame` -- so a
#: re-cut member takes its rope with it.  Seven joints, each a real one:
#: both A-frame feet, both A-frame apexes, both stop-bar ends, and the torsion
#: bundle's centre, where the arm passes through it and where an onager's one
#: unavoidable binding actually is.
LASHES = [
    ("AFrame_-1", 0.07), ("AFrame_1", 0.07),
    ("AFrame_-1", 0.93), ("AFrame_1", 0.93),
    ("StopBar", 0.10), ("StopBar", 0.90),
    ("TorsionBundle", 0.50),
]
LASH_PROUD = 0.007          # proud of the member's FLATS; the ring bites
                            # its corners -- see `member_frame`
LASH_WIDTH = 0.055          # the band's width along the member

#: sec 2 / the builder's step 2.  `ThrowingArm` is drawn from z -0.025, i.e.
#: 0.07 m BELOW the feet, so "base at z=0" taken literally plants the arm stub
#: on the ground and floats all four feet.  Trimming the butt up to just under
#: the torsion bundle costs zero triangles and puts the contract's ground plane
#: on the feet, where a machine touches the earth.
ARM_TRIM_Z = 0.11


SOURCE_TRIS = 372
SOURCE_PARTS = 24


def added_tris():
    """Tri arithmetic from the donor table -- the numbers sec 4 prints."""
    per_donor = {"CrossRail_0.35": 12, "Foot_0": 12, "Spoon.001": 56,
                 "Projectile": 36, "TorsionBundle": 28, "ThrowingArm": 12}
    rows, tot = [], 0
    for name, donor, n, cls, note in DRESSING:
        t = per_donor[donor] * n
        tot += t
        rows.append((name, donor, n, per_donor[donor], t, cls, note))
    return rows, tot


def _srgb_l(rgb):
    """The shields' own luminance instrument, verbatim (build_horde_shields)."""
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def check_language():
    """The fences that are checkable rather than judged.  Returns (ok, rows)."""
    rows = []
    _, added = added_tris()
    total = SOURCE_TRIS + added
    rows.append(("total tris inside the hero-prop ceiling", total <= TRI_CEILING,
                 "%d of %d (+%d spare)" % (total, TRI_CEILING, TRI_CEILING - total)))
    # sec 3: no forged iron anywhere on a goblin-built engine.  The fence is on
    # the CLASS, not on the prose: every dressing piece must be made of something
    # a goblin can make -- timber, rope, wicker -- or of the stone it throws.
    CRUDE = {"timber", "timber_dark", "rope", "wicker", "stone"}
    off = [(r[0], r[5]) for r in added_tris()[0] if r[5] not in CRUDE]
    rows.append(("every dressing piece is timber/rope/wicker/stone", not off, str(off)))
    rows.append(("no metal class exists on the engine at all",
                 not (set(CLASSES) - CRUDE), str(sorted(CLASSES))))
    # sec 5: stone sits below bone and above the dark-paint band
    ls, lb = _srgb_l(PALETTE["stone_hi"]), _srgb_l(PALETTE["bone_white"])
    rows.append(("stone reads below bone_white", ls < lb, "L %.1f vs %.1f" % (ls, lb)))
    rows.append(("stone reads clear of the L 40-55 black-paint band",
                 _srgb_l(PALETTE["stone_lo"]) > 55.0,
                 "darkest stone L %.1f" % _srgb_l(PALETTE["stone_lo"])))
    # sec 5: goblin glyphs only
    gob = {g for g, c, a in HS.PAINT["goblin"]}
    orc = {g for g, c, a in HS.PAINT["orc"]}
    used = {g for g, c, parts, rep in WAR_PAINT}
    rows.append(("war paint is the GOBLIN glyph set only",
                 used <= gob and not (used & orc), "%s" % sorted(used)))
    # sec 2: the scaled engine fits the collision box the engine builds for it
    dims = [0.672 * SCALE, 0.912 * SCALE, 0.594 * SCALE]      # blender x,y,z
    fits = (dims[0] <= COLLISION_BOX[0] and dims[2] <= COLLISION_BOX[1]
            and dims[1] <= COLLISION_BOX[2])
    rows.append(("scaled engine fits artillery_formation's own collision box", fits,
                 "%.2f x %.2f x %.2f m in %s" % (dims[0], dims[1], dims[2],
                                                 COLLISION_BOX)))
    rows.append(("engine stands taller than its crew",
                 dims[2] > GOBLIN_STATURE,
                 "%.3f m vs a %.3f m goblin" % (dims[2], GOBLIN_STATURE)))
    # sec 6: the cell is on the sheet
    x0, y0, w, h = CELL
    rows.append(("paint cell is inside the sheet",
                 x0 + w <= SHEET_WH[0] and y0 + h <= SHEET_WH[1],
                 "%s in %dx%d" % (str(CELL), *SHEET_WH)))
    rows.append(("paint cell clears both used row bands",
                 y0 > 357 + 32 and y0 + h - 1 < 812 - 8,
                 "rows %d..%d vs used 268-357 and 812-891" % (y0, y0 + h - 1)))
    return all(r[1] for r in rows), rows


def _classes_painted():
    return set(CLASSES)


if __name__ == "__main__":
    rows, added = added_tris()
    print("KAZAN STONE-THROWER  (%s, regiment id %r)" % (DISPLAY, ENGINE_ID))
    print("source %s  %d tris / %d parts, scale x%.2f -> %.3f x %.3f x %.3f m"
          % (SOURCE_GLB, SOURCE_TRIS, SOURCE_PARTS, SCALE,
             0.672 * SCALE, 0.912 * SCALE, 0.594 * SCALE))
    print("\n  %-17s %-17s %2s %5s %6s  %s"
          % ("piece", "donor", "n", "each", "tris", "class"))
    for name, donor, n, each, t, cls, note in rows:
        print("  %-17s %-17s %2d %5d %6d  %-11s %s" % (name, donor, n, each, t, cls, note))
    print("  %-17s %-17s %2s %5s %6d" % ("", "ADDED", "", "", added))
    print("  %-17s %-17s %2s %5s %6d" % ("", "SOURCE", "", "", SOURCE_TRIS))
    print("  %-17s %-17s %2s %5s %6d   ceiling %d"
          % ("", "TOTAL", "", "", SOURCE_TRIS + added, TRI_CEILING))
    print("\n  palette (sRGB L, the shields' own instrument):")
    for k in ("board_lo", "board_mid", "board_hi", "seam", "wicker_lo", "wicker_hi",
              "rope_lo", "rope_hi", "stone_lo", "stone_hi", "bone_white", "brass",
              "oxblood"):
        r, g, b = PALETTE[k]
        print("    %-11s rgb %3d,%3d,%3d   L %5.1f" % (k, r, g, b, _srgb_l(PALETTE[k])))
    ok, checks = check_language()
    print()
    for label, good, note in checks:
        print("  [%s] %-52s %s" % ("ok " if good else "FAIL", label, note))
    print("\nLANGUAGE + BUDGET FENCES:", "PASS" if ok else "FAIL",
          "(%d rows)" % len(checks))
