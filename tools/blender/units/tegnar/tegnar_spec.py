"""THE TEGNAR'S NUMBERS, IN ONE PLACE.

Every Tegnar script imported `SCALE = 1.3547` as its own literal, and on
2026-08-24 Caleb ruled *"i would say the tegners horses and maybe them need to be
liek 20 percent bigger too."*  Six files carried that constant and a seventh
carried it inside a docstring; changing it in five of them and missing one would
have shipped a rig, a horse and a grip that disagree with each other and every
gate would still have passed, because each file is self-consistent.

So the number lives here now and nowhere else.

WHY 1.6256
----------
1.3547 x 1.20 = 1.62564, giving 1.7999 m x 1.6256 = **2.9261 m** of Tegnar.
The +20 % is his eye's; `war_room/analysis/race_build_feasibility.md` had already
derived x1.58 for the MOUNT from the cube law of an eight-foot rider's mass, so
the horse's x1.56 (1.30 x 1.20) lands inside a number the research reached
independently.

NOTHING IS BAKED.  The stature comes from the armature OBJECT's uniform scale
and from nothing else: the body mesh is `he_spearman_body` bit-identical, the 41
rest bones are bit-identical to the human's, and the shared `HE_*` clips bind by
bone name and scale through `arm.matrix_world` for free.  The one consequence is
the engine's move-speed multiplier, which the stride gate derives and prints.

THE GRIP IS UNTOUCHED BY THIS CHANGE, AND THAT IS PROVABLE
-----------------------------------------------------------
`production/tegnar_grips/tegnar_war_sabre_grip.json` is LOCKED.  Its
`matrix_basis` is expressed in the RightHand bone's own space, and the weapon's
world matrix is `rig.matrix_world @ bone.matrix @ basis`.  Change only
`rig.matrix_world`'s uniform scale and the basis does not move a single number --
the sabre simply renders 1.20x longer, 1.20x further out, in exactly the same
attitude.  The scale-normalised surface-to-fist (13.008 mm) is therefore
bit-identical by construction, and `arm_tegnar.py` asserts it rather than
assuming it.
"""

#: Caleb's 8/24 ruling, applied to the 8/24 decree's 1.3547.
BASE_SCALE = 1.3547
OVERSIZE = 1.20
SCALE = round(BASE_SCALE * OVERSIZE, 4)          # 1.6256

HUMAN_H = 1.7999
TEGNAR_H = round(HUMAN_H * SCALE, 4)             # 2.9261

#: the heavy horse: research's x1.30 reproportioned clone, now also x1.20.
HORSE_BASE = 1.30
HORSE_REL = round(HORSE_BASE * OVERSIZE, 4)      # 1.56

#: the human body's own un-applied object scale.  A vertex edit on any object
#: parented like the body is in BODY space: y must be divided by this to be read
#: as metres.  Nothing to do with the race scale, and mixing the two sheared
#: every limb it touched (8/24).
BODY_YS = 1.13
