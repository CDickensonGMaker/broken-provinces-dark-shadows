"""THE HUMAN SIEGE-ENGINE REDUCTION SPEC.

One entry per wired human artillery regiment.  `engine_id` is the regiment id --
the .tres file stem in `battle_system/data/regiments/` -- which is the runtime key
under `GLB_EXPORT_HANDOFF_2026-08-24.md` section 6a.

WHY THESE NUMBERS (measured 2026-08-25, nothing here is a guess)
----------------------------------------------------------------
* The RTS read is **44 px for a 1.7 m man** (the project's own squint register,
  `production/CHARACTER_PIPELINE_TODO.md`), i.e. **25.88 px/m**.  Everything below
  is sized in that unit.
* Every source prop is a parametric "Model Zoo" pack: each part is a separate
  primitive whose vertices are fully SPLIT (a 152-tri ring carries 436 verts).
  Collapse decimation cannot touch un-welded geometry, so every part is welded at
  1e-4 first -- that alone changes zero triangles.
* The tri cost is almost entirely **radial resolution**: rings and cylinders at
  36-48 segments on parts that are 2-19 px across.  For a circle of screen radius
  `r_px` drawn with `n` segments the chord sag is `r_px * (1 - cos(pi/n))`; every
  `tris` target below keeps that sag **under ~0.4 px** at the 44 px register, so
  the reduction is under the resolution of the read by construction.
* `cull` entries are parts whose whole extent is under ~3 px AND which are not on
  the silhouette boundary (interior beams, floor planks over the bed, 2 cm proud
  strapping).  Each carries its reason; the render gate is what proves them.
* Boxes (12 tris) are left alone -- a cube is already the floor.
"""

PX_PER_M = 25.88          # 1.7 m man = 44 px, the project's squint register
TRI_CEILING = 1000        # hero-prop ceiling, handoff section 6a
BBOX_TOL = 0.03           # a part may not lose more than 3% of any dimension

SPEC = {
    # ---------------------------------------------------------------- mortar
    "mortar": {
        "regiment": "mortar_regiment.tres",
        "display": "Crown Mortar",
        "source": "medieval_mortar.glb",
        "forward": "+Y",        # muzzle bore points +Y (MuzzleHollow y=+0.263 vs Cascabel y=+0.131, rising)
        "yaw_deg": 180.0,       # -> handoff 6a forward -Y
        "cull": {},
        "targets": {
            "Band_0": 48, "Band_1": 48, "Band_2": 48,   # 0.46 m bands, r=6 px, 12 seg
            "MuzzleRing": 48,
            "MortarBarrel": 56,                          # r=5.3 px
            "Cascabel": 32,
            "PivotPost": 24,
            "Wheel_2": 28, "Wheel_2.001": 28, "Wheel_2.002": 28, "Wheel_2.003": 28,
            "MuzzleHollow": 12,                          # flat bore disc, 10 px
        },
    },
    # -------------------------------------------------------------- grtcanon
    "grtcanon": {
        "regiment": "grtcanon_regiment.tres",
        "display": "Crown Field Gun",
        "source": "great_cannon.glb",
        "forward": "+Y",        # CannonHollow (bore) at y=+1.75, Cascabel (breech) at y=-0.60
        "yaw_deg": 180.0,
        "cull": {},
        "targets": {
            "CannonRing_0": 48, "CannonRing_1": 48, "CannonRing_2": 48,
            "CannonRing_3": 48, "CannonRing_4": 48, "CannonRing_5": 48,
            "MuzzleRing": 48,                            # 0.5 m, r=6.5 px, 12 seg
            "Cascabel": 32,
            "LiftHandle_-1": 24, "LiftHandle_1": 24,     # 0.13 m, 3.4 px
            "CannonBarrel": 40,                          # r=4.7 px, 10 seg
            "CascabelNeck": 16,
            "PivotPost": 24,
            "Wheel_2": 28, "Wheel_2.001": 28, "Wheel_2.002": 28, "Wheel_2.003": 28,
        },
    },
    # -------------------------------------------------------------- vollywag
    "vollywag": {
        "regiment": "vollywag_regiment.tres",
        "display": "Ribault Wagon",
        "source": "volley_gun_wagon.glb",
        # NOTE: the .tres currently wires this regiment to artillery_great_cannon.tscn
        # at 0.5 scale -- see SIEGE_EXPORT_REPORT.json "wiring_defect".
        "forward": "-X",        # 7 barrels run -X, muzzle rings at x=-1.60; hitch ring at x=+1.39
        "yaw_deg": 90.0,        # Rz(+90) maps -X -> -Y
        "cull": {
            "VolleyGunWagon.007": "wheel spoke, 0.02 m (0.5 px) -- 6 spokes/wheel cut to 3",
            "VolleyGunWagon.009": "wheel spoke, 0.5 px",
            "VolleyGunWagon.011": "wheel spoke, 0.5 px",
            "VolleyGunWagon.016": "wheel spoke, 0.5 px",
            "VolleyGunWagon.018": "wheel spoke, 0.5 px",
            "VolleyGunWagon.020": "wheel spoke, 0.5 px",
        },
        "targets": {
            "VolleyGunWagon.006": 64, "VolleyGunWagon.015": 64,   # 0.98 m wheels, r=12.7 px, 16 seg
            "VolleyGunWagon.004": 32, "VolleyGunWagon.013": 32,   # 0.8 m hub discs
            "VolleyGunWagon.005": 16, "VolleyGunWagon.014": 16,
            "VolleyGunWagon.022": 16,                             # axle
            # 7 muzzle rings, 0.092 m = 2.4 px across
            "VolleyGunWagon.028": 24, "VolleyGunWagon.030": 24, "VolleyGunWagon.032": 24,
            "VolleyGunWagon.034": 24, "VolleyGunWagon.036": 24, "VolleyGunWagon.038": 24,
            "VolleyGunWagon.040": 24,
            # 7 barrels, 1.49 m long x 0.06 m = 1.5 px wide
            "VolleyGunWagon.027": 20, "VolleyGunWagon.029": 20, "VolleyGunWagon.031": 20,
            "VolleyGunWagon.033": 20, "VolleyGunWagon.035": 20, "VolleyGunWagon.037": 20,
            "VolleyGunWagon.039": 20,
            "VolleyGunWagon.044": 24,                             # hitch ring, 0.19 m
        },
    },
    # ------------------------------------------------------------- war_wagon
    "war_wagon": {
        "regiment": "war_wagon_regiment.tres",
        "display": "Crown War Wagon",
        "source": "war_wagon.glb",
        # 6 of the 7 gun ports fire broadside (+/-Y through the side walls); the
        # draught tongue/hitch is at +X.  A gun platform's facing is where its guns
        # point, and this is also what the legacy path already shows in game
        # (artillery_formation.gd adds PI, so model +Y = regiment facing).
        "forward": "+Y",
        "yaw_deg": 180.0,
        "cull": {
            "ChainHook_0": "0.10 m ring = 2.6 px corner dressing",
            "ChainHook_1": "0.10 m ring = 2.6 px corner dressing",
            "ChainHook_2": "0.10 m ring = 2.6 px corner dressing",
            "ChainHook_3": "0.10 m ring = 2.6 px corner dressing",
            "ShieldBoss_-0.35_-1": "0.08 m boss = 2.1 px on a 0.3 m shield",
            "ShieldBoss_-0.35_1": "0.08 m boss = 2.1 px",
            "ShieldBoss_0.35_-1": "0.08 m boss = 2.1 px",
            "ShieldBoss_0.35_1": "0.08 m boss = 2.1 px",
            "Band_-0.7_-0.61": "0.02 m proud strapping = 0.5 px",
            "Band_-0.7_0.61": "0.02 m proud strapping = 0.5 px",
            "Band_0.7_-0.61": "0.02 m proud strapping = 0.5 px",
            "Band_0.7_0.61": "0.02 m proud strapping = 0.5 px",
            "Band_0_-0.61": "0.02 m proud strapping = 0.5 px",
            "Band_0_0.61": "0.02 m proud strapping = 0.5 px",
            "Reinforce_Left_0.15": "0.02 m proud batten on the side wall = 0.5 px",
            "Reinforce_Left_0.45": "0.02 m proud batten = 0.5 px",
            "Reinforce_Right_0.15": "0.02 m proud batten = 0.5 px",
            "Reinforce_Right_0.45": "0.02 m proud batten = 0.5 px",
            "FloorPlank_0": "0.02 m plank lying on WagonBed, which stays",
            "FloorPlank_1": "0.02 m plank on WagonBed",
            "FloorPlank_2": "0.02 m plank on WagonBed",
            "FloorPlank_3": "0.02 m plank on WagonBed",
            "FloorPlank_4": "0.02 m plank on WagonBed",
            "CrossBeam_-0.4": "chassis beam UNDER the bed, occluded from every RTS angle",
            "CrossBeam_0.4": "chassis beam under the bed",
            "Spine": "chassis spine under the bed",
            "BenchSupport_-0.5": "leg under the bench, occluded",
            "BenchSupport_0.5": "leg under the bench, occluded",
            "Bracket_0": "0.1 m corner bracket = 2.6 px",
            "Bracket_1": "0.1 m corner bracket = 2.6 px",
            "Bracket_2": "0.1 m corner bracket = 2.6 px",
            "Bracket_3": "0.1 m corner bracket = 2.6 px",
            # 8 spokes per wheel -> 4; the thin (0.02 m) alternates go, the
            # 0.0283 m ones stay
            "Spoke_0_0": "wheel spoke 0.02 m = 0.5 px, 8/wheel cut to 4",
            "Spoke_0_2": "wheel spoke 0.5 px",
            "Spoke_0_4": "wheel spoke 0.5 px",
            "Spoke_0_6": "wheel spoke 0.5 px",
            "Spoke_1_0": "wheel spoke 0.5 px",
            "Spoke_1_2": "wheel spoke 0.5 px",
            "Spoke_1_4": "wheel spoke 0.5 px",
            "Spoke_1_6": "wheel spoke 0.5 px",
            "Spoke_2_0": "wheel spoke 0.5 px",
            "Spoke_2_2": "wheel spoke 0.5 px",
            "Spoke_2_4": "wheel spoke 0.5 px",
            "Spoke_2_6": "wheel spoke 0.5 px",
            "Spoke_3_0": "wheel spoke 0.5 px",
            "Spoke_3_2": "wheel spoke 0.5 px",
            "Spoke_3_4": "wheel spoke 0.5 px",
            "Spoke_3_6": "wheel spoke 0.5 px",
        },
        "targets": {
            "Rim_0": 48, "Rim_1": 48, "Rim_2": 48, "Rim_3": 48,   # 0.74 m, r=9.6 px, 12 seg
            "Wheel_0": 24, "Wheel_1": 24, "Wheel_2": 24, "Wheel_3": 24,
            "Hub_0": 16, "Hub_1": 16, "Hub_2": 16, "Hub_3": 16,
            "HitchRing": 24,
            "Shield_-0.35_-1": 20, "Shield_-0.35_1": 20,
            "Shield_0.35_-1": 20, "Shield_0.35_1": 20,            # 0.3 m discs, 7.8 px
            "Axle_-0.85": 16, "Axle_0.85": 16,
        },
    },
}
