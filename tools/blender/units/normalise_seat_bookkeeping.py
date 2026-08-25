"""Make the seat bookkeeping mean the same thing on every build -- moving nothing.

    blender -b --factory-startup --python normalise_seat_bookkeeping.py -- [--apply]

Follow-up to the flagged item in `seat_contract.json`: the signed-off hip position in
the horse's Back-bone frame spread 235 / 497 / 191 mm across the eight builds, which
was recorded as "gait-contaminated".  Before re-deriving anything, that claim is
tested -- because if it is wrong, re-deriving would move riders he has signed off for
no reason at all.

TWO THINGS ARE MEASURED HERE, AND BOTH CHANGE THE ANSWER:

1. **Is the offset actually gait-dependent?**  A bone-parented object's world matrix
   is `bone_frame(frame) @ matrix_basis`, so the offset IN THAT FRAME is a stored
   constant and cannot depend on the gait.  Sampled at Idle f0, Idle f75, Run f10 and
   Charge f14 on every unit to prove it rather than assert it.

2. **What units was it reported in?**  `horse_rig` ships with object scale 0.2546 --
   the deliberate change of units from the mounts rebuild.  The bone-parent frame
   carries that scale, so its inverse multiplies every offset by 1/0.2546 = 3.93.
   The spread was never in metres.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
D = os.path.join(ROOT, r"assets\models\units\human_empire")
MOUNT = r"D:\Projects\Asset COllector\mounts\bp_mounts_rig4.blend"
OUT = os.path.join(ROOT, r"production\seat_contract.json")
APPLY = "--apply" in sys.argv
SEAT_BONE = "Back"

UNITS = ["human_cavalry_knight_lance", "human_cavalry_knight_lance_charge",
         "human_cavalry_knight_spear", "human_cavalry_knight_spear_charge",
         "human_cavalry_knight_horseman_axe", "human_cavalry_knight_arming_sword",
         "human_cavalry_provincial_swords", "human_cavalry_archer"]
PROBE = [("Idle", 0), ("Idle", 75), ("Run", 10), ("Charge", 14)]


def rig():
    return next(o for o in bpy.data.objects
                if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))


def raw_frame(hrig, bone):
    """The frame Blender's bone parenting actually uses -- and it carries the
    horse rig's 0.2546 object scale."""
    pb = hrig.pose.bones[bone]
    return hrig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))


def metric_frame(hrig, bone):
    """Same origin and orientation, unit scale.  Offsets read in METRES."""
    m = raw_frame(hrig, bone)
    r = m.to_3x3()
    for i in range(3):
        c = r.col[i].normalized()
        r[0][i], r[1][i], r[2][i] = c
    out = r.to_4x4()
    out.translation = m.translation
    return out


def saddle_gap_mm(horse, p, band=0.12):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = horse.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    b = [c for c in co if abs(c.y - p.y) < band]
    return (p.z - max(c.z for c in b)) * 1000 if b else None


def main():
    raw, met, gaps, indep = {}, {}, {}, {}
    for u in UNITS:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(D, u + ".blend"))
        arm = rig()
        hrig = bpy.data.objects["horse_rig"]
        horse = bpy.data.objects["horse"]
        keep = hrig.animation_data.action if hrig.animation_data else None
        seen = []
        for clip, f in PROBE:
            act = next((a for a in bpy.data.actions
                        if a.name.split(".")[0] == clip), None)
            if act is None:
                continue
            hrig.animation_data_create()
            hrig.animation_data.action = act
            if getattr(hrig.animation_data, "action_slot", None) is None and act.slots:
                hrig.animation_data.action_slot = act.slots[0]
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            hip = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
            seen.append(((clip, f),
                         metric_frame(hrig, arm.parent_bone).inverted() @ hip))
        # gait independence: every probe must agree
        worst = max((seen[0][1] - v).length * 1000 for _, v in seen)
        indep[u] = dict(probes=[list(k) for k, _ in seen], worst_mm=round(worst, 6))

        # the contract reading: Idle frame 0, the common gait
        act = next(a for a in bpy.data.actions if a.name.split(".")[0] == "Idle")
        hrig.animation_data.action = act
        if getattr(hrig.animation_data, "action_slot", None) is None and act.slots:
            hrig.animation_data.action_slot = act.slots[0]
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()
        hip = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
        raw[u] = list(raw_frame(hrig, arm.parent_bone).inverted() @ hip)
        met[u] = list(metric_frame(hrig, arm.parent_bone).inverted() @ hip)
        butt = bpy.data.objects["BUTT"].matrix_world.translation
        gaps[u] = round(saddle_gap_mm(horse, butt), 2)
        hrig.animation_data.action = keep
        bpy.context.scene.frame_set(1)

    print("IS THE OFFSET GAIT-DEPENDENT?  (same reading at Idle f0/f75, Run f10, Charge f14)")
    for u in UNITS:
        print("   %-34s %d probes, worst disagreement %.6f mm"
              % (u.replace("human_cavalry_", ""), len(indep[u]["probes"]),
                 indep[u]["worst_mm"]))
        assert indep[u]["worst_mm"] < 0.001, "%s: the offset moves with the gait" % u

    sc = 1.0
    bpy.ops.wm.open_mainfile(filepath=os.path.join(D, UNITS[0] + ".blend"))
    sc = bpy.data.objects["horse_rig"].matrix_world.to_scale()[0]
    print("\nhorse_rig object scale %.4f -> the raw bone-parent frame inflates every "
          "offset by %.2fx" % (sc, 1.0 / sc))

    print("\nHIP OFFSET AT THE COMMON GAIT (Idle f0), in METRES, and the saddle gap")
    print("   %-34s %-30s %-30s %s"
          % ("unit", "raw bone-frame units", "METRES", "saddle gap"))
    for u in UNITS:
        print("   %-34s %-30s %-30s %8.2f mm"
              % (u.replace("human_cavalry_", ""),
                 " ".join("%+8.4f" % v for v in raw[u]),
                 " ".join("%+8.4f" % v for v in met[u]), gaps[u]))
    spread_raw = [max(raw[u][k] for u in UNITS) - min(raw[u][k] for u in UNITS)
                  for k in range(3)]
    spread_met = [max(met[u][k] for u in UNITS) - min(met[u][k] for u in UNITS)
                  for k in range(3)]
    print("   spread   raw %s   METRES %s"
          % (["%.1f mm" % (v * 1000) for v in spread_raw],
             ["%.1f mm" % (v * 1000) for v in spread_met]))
    print("   saddle gap spread %.2f mm  (%.2f .. %.2f)"
          % (max(gaps.values()) - min(gaps.values()), min(gaps.values()), max(gaps.values())))

    if APPLY:
        d = json.load(open(OUT))
        d["gait_independence"] = dict(
            probes="Idle f0, Idle f75, Run f10, Charge f14",
            worst_disagreement_mm={u: indep[u]["worst_mm"] for u in UNITS},
            finding=("The offset is a STORED CONSTANT, not a gait artefact.  A "
                     "bone-parented object's world matrix is bone_frame(frame) @ "
                     "matrix_basis, so the offset in that frame cannot depend on the "
                     "gait -- measured, it agrees to under 1e-3 mm across four probes "
                     "on four different clips on all eight builds.  Re-deriving the "
                     "parent inverses against a common gait would therefore change "
                     "nothing, and forcing all eight onto one offset would MOVE "
                     "riders he has signed off."))
        d["units_of_the_offset"] = dict(
            horse_rig_object_scale=round(sc, 4),
            inflation=round(1.0 / sc, 4),
            finding=("horse_rig ships with object scale 0.2546 -- the deliberate "
                     "change of units from the mounts rebuild -- and the bone-parent "
                     "frame carries it, so its inverse multiplies every offset by "
                     "3.93.  The 235/497/191 mm spread was never in metres."),
            hip_offset_metres={u: [round(v, 5) for v in met[u]] for u in UNITS},
            spread_mm=[round(v * 1000, 1) for v in spread_met])
        d["saddle_gap_at_idle_f0_mm"] = gaps
        d["signed_off_hip_in_seat_frame_note"] = (
            "raw bone-parent-frame units, 3.93x metres; see units_of_the_offset for "
            "the metre values")
        json.dump(d, open(OUT, "w"), indent=1)
        print("\n[contract] updated", OUT)


main()
