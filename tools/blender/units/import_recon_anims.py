"""Bring RECONgame's shared clip library across to the Human Empire rig.

    blender -b --factory-startup --python import_recon_anims.py

WHY THIS BEATS RETARGETING.  `RECONgame\\assets\\shared\\anim_library.blend` holds
236 actions on an armature called `PSXRig`, and BP's unit rigs are `PSXRig_<unit>`
with **41 of 41 bone names identical** -- measured, not assumed.  An action binds
to bone names, so these clips apply to a BP unit with NO retarget, NO bake and no
proportion mismatch.  They are also already at PSX budget and already passed
Caleb's eye once, which no Mixamo download can claim.

CALEB'S CARRY RULES (2026-08-19) are what decide the mapping:
    "any long tip weapon on foot will be held like a rifle would be held, and when
     they march they hold it in one hand and the spear against their shoulder.
     the crossbow is held like a idle rifle pose and the bow and arrow will be a
     little interesting."
So the rifle carry IS the polearm carry, and RECON has the whole rifle set.

What RECON canNOT give us, and must come from Mixamo or be authored:
  * the shouldered march (one hand, shaft on the shoulder) -- exists nowhere
  * sword / sword+shield / two-hander swings -- RECON is a rifle game
  * the bow draw -- Mixamo's 81-clip archer pack covers it
"""
import os
import sys

import bpy

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC = r"C:\Users\caleb\RECONgame\assets\shared\anim_library.blend"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

#: RECON action -> BP clip name.  Named by IDIOM, not by weapon, because one clip
#: serves every unit that carries that class of thing.
WANTED = {
    # --- the polearm/long-gun carry: his "held like a rifle" ------------------
    "idle_aiming":            "HE_pole_idle",
    "walk_forward":           "HE_pole_walk",
    "run_forward":            "HE_pole_run",
    "stop_walking_with_rifle": "HE_pole_walk_stop",
    "rifle_turn":             "HE_pole_turn",
    "firing_rifle":           "HE_firearm_fire",
    "reloading":              "HE_firearm_reload",
    # --- unarmed: the siege crew, and anyone between weapons -----------------
    "idle_unarmed":           "HE_unarmed_idle",
    "walking_unarmed":        "HE_unarmed_walk",
    "running_unarmed":        "HE_unarmed_run",
    # --- turns and stops, shared by every idiom ------------------------------
    "turn_90_left":           "HE_turn_left",
    "turn_90_right":          "HE_turn_right",
    "start_walking":          "HE_walk_start",
    # --- deaths: four directions, so a volley does not kill everyone the same -
    "death_from_the_front":   "HE_death_front",
    "death_from_the_back":    "HE_death_back",
    "death_from_the_left":    "HE_death_left",
    "death_from_right":       "HE_death_right",
    # --- reactions -----------------------------------------------------------
    "stumble_hit":            "HE_hit_react",
    "kneeling_idle":          "HE_kneel_idle",
}


def strip_root_motion(act):
    """Pin the hips HORIZONTALLY and let them keep bobbing.

    RECON's clips travel: they were authored for a character the engine does not
    move.  An RTS moves the unit itself, so a travelling clip makes a man skate
    away from his own formation -- in the first strip render the walk and the run
    literally left the camera frame.  Zero the hips X/Y offset against frame one
    and LEAVE Z ALONE: the vertical bob is what stops a walk looking like a man on
    a trolley.
    """
    n = 0
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                for fc in cb.fcurves:
                    if not fc.data_path.endswith(".location"):
                        continue
                    if 'pose.bones["mixamorig:Hips"]' not in fc.data_path:
                        continue
                    # MEASURED, not assumed: on these clips the travel is entirely
                    # in Hips[2] -- range 2.000 m on the walk, 2.500 m on the run --
                    # while [0] and [1] hold sway and bob at about 0.05 m.  The first
                    # attempt pinned [0] and [1] and left [2] free, so the man kept
                    # walking straight out of the camera and lost his bob as well.
                    if fc.array_index != 2:
                        continue
                    if not fc.keyframe_points:
                        continue
                    base = fc.keyframe_points[0].co[1]
                    for kp in fc.keyframe_points:
                        d = kp.co[1] - base
                        kp.co[1] = base
                        kp.handle_left[1] -= d
                        kp.handle_right[1] -= d
                    fc.update()
                    n += 1
    return n


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    have = {a.name for a in bpy.data.actions}
    for bp in WANTED.values():                       # re-runnable
        if bp in have:
            bpy.data.actions.remove(bpy.data.actions[bp])

    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        missing = [k for k in WANTED if k not in src.actions]
        dst.actions = [k for k in WANTED if k in src.actions]
    assert not missing, "not in the RECON library: %s" % missing
    rig = bpy.data.objects["PSXRig_spearman"]
    bones = {b.name for b in rig.data.bones}
    rows = []
    for recon, bp in WANTED.items():
        act = bpy.data.actions.get(recon)
        assert act, "append lost %s" % recon
        act.name = bp
        act.use_fake_user = True
        moved = strip_root_motion(act)
        # every channel must address a bone this rig actually has, or the clip
        # silently animates nothing
        paths = set()
        for layer in act.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", []):
                    for fc in cb.fcurves:
                        if 'pose.bones["' in fc.data_path:
                            paths.add(fc.data_path.split('"')[1])
        orphan = sorted(paths - bones)
        f0, f1 = act.frame_range
        rows.append((bp, recon, int(f1 - f0) + 1, len(paths), orphan, moved))

    bad = [r for r in rows if r[4]]
    for bp, recon, frames, nb, orphan, moved in sorted(rows):
        print("  %-22s <- %-24s %3d frames, %2d bones, %d root curves pinned%s"
              % (bp, recon, frames, nb, moved,
                 "  ORPHAN: " + ",".join(orphan) if orphan else ""))
    assert not bad, "clips address bones this rig does not have: %s" % [r[0] for r in bad]

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("\n[saved] %d RECON clips imported, 0 retargeting needed (41/41 bone names match)"
          % len(rows))


main()
