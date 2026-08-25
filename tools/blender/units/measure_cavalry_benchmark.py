"""HIS NUMBERS, off the shipped human cavalry masters, so nothing is retyped.

    blender -b --factory-startup --python measure_cavalry_benchmark.py

Clean-room: each master blend is APPENDED into an empty scene, never opened.  A
build script cannot judge its own output and a consumer reads the file from disk,
so that is how it is read here.

Writes `production/cavalry_benchmark.json`.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cavalry_lib as C                                              # noqa: E402

ROOT = C.ROOT
HE = os.path.join(ROOT, r"assets\models\units\human_empire")
OUT = os.path.join(ROOT, r"production\cavalry_benchmark.json")

MASTERS = {
    "knight_arming_sword": dict(body="he_knight_body", weapon="he_knight_arming_sword"),
    "knight_horseman_axe": dict(body="he_knight_body", weapon="he_knight_horseman_axe"),
    "knight_spear": dict(body="he_knight_body", weapon="he_knight_spear"),
    "knight_lance": dict(body="he_knight_body", weapon="he_knight_lance"),
    "provincial_swords": dict(body="he_provincial_swords_body",
                              weapon="he_provincial_swords_sword"),
    "archer": dict(body="he_archer_body", weapon="he_archer_longbow"),
}
CLIPS = {"Idle": "Idle", "Walk": "Walk", "WalkSlow": "WalkSlow", "Run": "Run",
         "Death": "Death"}


def one(tag, spec):
    path = os.path.join(HE, "human_cavalry_%s.blend" % tag)
    if not os.path.exists(path):
        return {"MISSING": path}
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
        dst.actions = list(src.actions)
    for o in bpy.data.objects:
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
    for a in bpy.data.actions:
        a.use_fake_user = True

    arm = next(o for o in bpy.data.objects
               if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))
    rig = bpy.data.objects["horse_rig"]
    horse = bpy.data.objects["horse"]
    seat = bpy.data.objects["SEAT"]
    body = bpy.data.objects[spec["body"]]
    weapon = bpy.data.objects.get(spec["weapon"])

    C.rest_pose(rig)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    R, T = C.seat_frame(seat)
    h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    rec = {
        "blend": os.path.basename(path),
        "armature": arm.name,
        "armature_object_scale": [round(v, 6) for v in arm.scale],
        "mount_rig_object_scale": [round(v, 6) for v in rig.scale],
        "butt_in_seat_frame_m": [round(v, 6) for v in (R.inverted() @ (h - T))],
        "seat_err_mm": round(C.seat_error_mm(arm, seat, 1.0), 5),
        "rein_elbow_deg": round(C.rein_elbow_deg(arm), 4),
        "knee": {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv)
                     for kk, vv in v.items()}
                 for k, v in C.knee_vs_barrel(arm, horse).items()},
    }
    if weapon is not None and weapon.parent_type == 'BONE':
        rec["weapon"] = weapon.name
        rec["weapon_bone"] = weapon.parent_bone
        rec["weapon_world_len_m"] = round(max(weapon.dimensions), 5)
        for haft in (False, True):
            try:
                rec["palm_haft" if haft else "palm"] = C.palm_report(
                    body, arm, weapon, weapon.parent_bone, haft)
            except Exception as e:                                   # noqa: BLE001
                rec["palm_haft" if haft else "palm"] = {"ERROR": str(e)}
    rec["ride"] = C.ride_report(arm, seat, horse, rig, CLIPS, 1.0)
    # leg armour, front-of-shin
    rec["shin"] = {}
    for o in bpy.data.objects:
        if o.parent_type == 'BONE' and any(k in o.name for k in
                                           ("greave", "cuisse", "poleyn")):
            rec["shin"][o.name] = round(C.shin_forward_mm(arm, o), 1)
    # knees / feet, absolute
    M = arm.matrix_world
    rec["joints"] = {}
    for s in ("Left", "Right"):
        for b in ("UpLeg", "Leg", "Foot", "ToeBase"):
            p = M @ arm.pose.bones["mixamorig:%s%s" % (s, b)].head
            rec["joints"]["%s%s" % (s, b)] = [round(v, 4) for v in p]
    return rec


def main():
    out = {"law": ("Measured off the SHIPPED human cavalry masters on 2026-08-24, "
                   "clean-room (appended into an empty scene).  These are the "
                   "numbers every derived race rider is compared against; a race "
                   "figure at scale s must match the distances x s and the ANGLES "
                   "verbatim."),
           "riding_pose_elbow_deg": C.HIS_ELBOW,
           "seat_offset_1x_m": [round(v, 6) for v in C.SEAT_OFFSET_1X],
           "masters": {}}
    for tag, spec in MASTERS.items():
        print("=" * 78)
        print("MASTER", tag)
        r = one(tag, spec)
        out["masters"][tag] = r
        print(json.dumps(r, indent=1)[:2600])
    json.dump(out, open(OUT, "w"), indent=1)
    print("\n[written]", OUT)


main()
