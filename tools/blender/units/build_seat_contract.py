"""The seat stops being a magic constant and becomes a MARKER.

    blender -b --factory-startup --python build_seat_contract.py -- [--apply]

Caleb: *"we need to get them into a good position and than put a seat marker node
and a butt node and make sure they dont move around or if they do in an animation
they return to the right spot"*.

Until now the seat was the literal number `0.116` inside `build_cavalry2.py` -- the
31 mm he raised the rider by hand, added to a measured saddle height.  A number in a
build script cannot be checked by anything downstream, and it is exactly the kind of
thing that silently drifts.  So:

  * `SEAT` -- an empty in `bp_mounts_rig4.blend`, bone-parented to the horse's `Back`
    bone, sitting at the signed-off seat point.  It rides every clip for free.
  * `BUTT` -- an empty on each rider rig, parented to `mixamorig:Hips`, at the hip
    contact point.
  * a build snaps BUTT to SEAT; **the marker IS the number.**
  * an animation gate samples EVERY frame of every mount clip and measures both the
    rigid BUTT-to-SEAT offset and the real one -- BUTT against the horse's DEFORMING
    back surface, which is what actually moves under a rider as the spine flexes.

THE EDIT TO `bp_mounts_rig4.blend` IS SURGERY.  That file is shipping truth.  Nothing
existing is touched: one empty is added, every pose bone is zeroed before saving (a
rig saved straight after a measurement pass ships FROZEN MID-STRIDE -- the mounts
rebuild lost a day to that), and the result is verified by reloading from disk.
"""
import json
import math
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


def rig():
    return next(o for o in bpy.data.objects
                if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))


def bone_frame(hrig, bone):
    pb = hrig.pose.bones[bone]
    return hrig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))


def back_surface_z(horse, p, band=0.12):
    """The top of the horse UNDER a point, on the evaluated (deforming) mesh -- the
    number a rider actually sits on."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = horse.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    b = [c for c in co if abs(c.y - p.y) < band]
    return max(c.z for c in b) if b else None


def measure_all():
    """Where every signed-off rider's hip sits in the horse's Back-bone frame."""
    out = {}
    for u in UNITS:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(D, u + ".blend"))
        arm = rig()
        hrig = bpy.data.objects["horse_rig"]
        bpy.context.view_layer.update()
        hip = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
        out[u] = list(bone_frame(hrig, arm.parent_bone).inverted() @ hip)
    return out


def main():
    seats = measure_all()
    print("SIGNED-OFF hip position in the horse's %s-bone frame" % SEAT_BONE)
    for u in UNITS:
        print("   %-38s %s" % (u.replace("human_cavalry_", ""),
                               ["%+.5f" % v for v in seats[u]]))
    med = [sorted(seats[u][k] for u in UNITS)[len(UNITS) // 2] for k in range(3)]
    spread = [max(seats[u][k] for u in UNITS) - min(seats[u][k] for u in UNITS)
              for k in range(3)]
    print("   MEDIAN (the SEAT marker) %s   spread %s"
          % (["%+.5f" % v for v in med], ["%.1f mm" % (v * 1000) for v in spread]))

    # ---- SEAT into the shipping mount file, additively ----------------------
    bpy.ops.wm.open_mainfile(filepath=MOUNT)
    hrig = bpy.data.objects["horse_rig"]
    before = sorted(o.name for o in bpy.data.objects)
    assert "SEAT" not in before, "SEAT already exists -- not adding a second"
    e = bpy.data.objects.new("SEAT", None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.12
    bpy.context.scene.collection.objects.link(e)
    e.parent = hrig
    e.parent_type = 'BONE'
    e.parent_bone = SEAT_BONE
    e.matrix_parent_inverse = Matrix.Identity(4)
    e.matrix_basis = Matrix.Translation(Vector(med))
    # A RIG SAVED AFTER A MEASUREMENT PASS SHIPS FROZEN MID-STRIDE.
    for pb in hrig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    after = sorted(o.name for o in bpy.data.objects)
    assert after == sorted(before + ["SEAT"]), "the mount file gained more than SEAT"
    if APPLY:
        bpy.ops.wm.save_as_mainfile(filepath=MOUNT)
        print("[mount] SEAT added to bp_mounts_rig4.blend at %s"
              % ["%+.5f" % v for v in med])

    # ---- verify the mount file FROM DISK ------------------------------------
    if APPLY:
        bpy.ops.wm.read_homefile(use_empty=True)
        with bpy.data.libraries.load(MOUNT, link=False) as (src, dst):
            dst.objects = ["horse", "horse_rig", "SEAT"]
        for o in bpy.data.objects:
            if not o.users_collection:
                bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        s = bpy.data.objects["SEAT"]
        hr = bpy.data.objects["horse_rig"]
        got = bone_frame(hr, SEAT_BONE).inverted() @ s.matrix_world.translation
        err = (got - Vector(med)).length * 1000
        print("[verify] SEAT reloads at %s, %.4f mm from the contract"
              % (["%+.5f" % v for v in got], err))
        assert err < 0.01
        assert all(abs(v) < 1e-6 for pb in hr.pose.bones
                   for v in pb.matrix_basis.translation), "the mount saved mid-stride"

    # ---- BUTT on every rider, and the per-clip drift table -------------------
    report = {}
    for u in UNITS:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(D, u + ".blend"))
        arm = rig()
        hrig = bpy.data.objects["horse_rig"]
        horse = bpy.data.objects["horse"]
        bpy.context.view_layer.update()

        if "BUTT" not in bpy.data.objects:
            b = bpy.data.objects.new("BUTT", None)
            b.empty_display_type = 'SPHERE'
            b.empty_display_size = 0.06
            bpy.context.scene.collection.objects.link(b)
            b.parent = arm
            b.parent_type = 'BONE'
            b.parent_bone = "mixamorig:Hips"
            b.matrix_parent_inverse = Matrix.Identity(4)
            # at the hip bone HEAD -- the bone-parent frame is the bone's TAIL
            pb = arm.pose.bones["mixamorig:Hips"]
            b.matrix_basis = Matrix.Translation(
                (bone_frame(arm, "mixamorig:Hips").inverted()
                 @ (arm.matrix_world @ pb.head)))
        b = bpy.data.objects["BUTT"]
        # SEAT is a property of the mount; recreate it here so this file can gate
        # itself without the mount file present
        if "SEAT" not in bpy.data.objects:
            s = bpy.data.objects.new("SEAT", None)
            s.empty_display_type = 'PLAIN_AXES'
            s.empty_display_size = 0.12
            bpy.context.scene.collection.objects.link(s)
            s.parent = hrig
            s.parent_type = 'BONE'
            s.parent_bone = SEAT_BONE
            s.matrix_parent_inverse = Matrix.Identity(4)
            s.matrix_basis = Matrix.Translation(Vector(med))
        s = bpy.data.objects["SEAT"]
        bpy.context.view_layer.update()

        rows = {}
        keep = hrig.animation_data.action if hrig.animation_data else None
        for clip in ("Idle", "Walk", "WalkSlow", "Run", "Charge", "Death"):
            act = next((a for a in bpy.data.actions
                        if a.name.split(".")[0] == clip), None)
            if act is None:
                continue
            hrig.animation_data_create()
            hrig.animation_data.action = act
            if getattr(hrig.animation_data, "action_slot", None) is None and act.slots:
                hrig.animation_data.action_slot = act.slots[0]
            f0, f1 = [int(v) for v in act.frame_range]
            rigid, surf = [], []
            for f in range(f0, f1 + 1):
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                bp = b.matrix_world.translation
                sp = s.matrix_world.translation
                rigid.append((bp - sp).length * 1000)
                z = back_surface_z(horse, bp)
                if z is not None:
                    surf.append((bp.z - z) * 1000)
            rows[clip] = dict(
                frames=f1 - f0 + 1,
                rigid_mm=[round(min(rigid), 3), round(max(rigid), 3)],
                rigid_drift_mm=round(max(rigid) - min(rigid), 4),
                surface_mm=[round(min(surf), 1), round(max(surf), 1)],
                surface_excursion_mm=round(max(surf) - min(surf), 1),
                returns_mm=round(abs(surf[-1] - surf[0]), 1))
        hrig.animation_data.action = keep
        bpy.context.scene.frame_set(1)
        report[u] = dict(
            seat_offset=[round(v, 5) for v in
                         (Vector(seats[u]) - Vector(med))],
            seat_offset_mm=round((Vector(seats[u]) - Vector(med)).length * 1000, 1),
            clips=rows)
        if APPLY:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, u + ".blend"))
        print("\n%s  (BUTT %.1f mm off the SEAT marker)"
              % (u.replace("human_cavalry_", ""), report[u]["seat_offset_mm"]))
        for c, r in rows.items():
            print("   %-9s %3d f  rigid drift %7.4f mm   saddle gap %6.1f..%6.1f mm"
                  "  excursion %5.1f  returns to %4.1f mm"
                  % (c, r["frames"], r["rigid_drift_mm"], r["surface_mm"][0],
                     r["surface_mm"][1], r["surface_excursion_mm"], r["returns_mm"]))

    json.dump(dict(
        law=("SEAT CONTRACT, Caleb 2026-08-22: a mounted rider's BUTT node sits on "
             "the mount's SEAT node.  A build snaps BUTT to SEAT instead of adding a "
             "magic seat height.  A rider may move within a clip but must RETURN to "
             "the marker by the end frame."),
        seat=dict(object="SEAT", file=MOUNT, parent="horse_rig",
                  parent_type="BONE", parent_bone=SEAT_BONE,
                  offset_in_bone_frame=[round(v, 5) for v in med],
                  note=("The bone-parent frame is the BONE'S TAIL, not its head. "
                        "Saddle geometry sits here.")),
        butt=dict(object="BUTT", parent="the rider's PSXRig",
                  parent_type="BONE", parent_bone="mixamorig:Hips",
                  note="at the hip bone's head, i.e. the pelvis contact point"),
        signed_off_hip_in_seat_frame={u: [round(v, 5) for v in seats[u]] for u in UNITS},
        spread_mm=[round(v * 1000, 1) for v in spread],
        units=report), open(OUT, "w"), indent=1)
    print("\n[contract]", OUT)


main()
