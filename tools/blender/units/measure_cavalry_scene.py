"""HIS numbers, off the scene he actually placed them in.

    blender -b --factory-startup --python measure_cavalry_scene.py -- [scene.blend]

`measure_cavalry_benchmark.py` read the SHIPPED master blends in
`assets/models/units/human_empire/` and found every one of them sitting with its
hip exactly ON the SEAT marker (butt-in-seat 0,0,0; seat error 255.70 mm = the
full magnitude of Caleb's offset) and every rein elbow at 179.08 deg -- the foot
unit's hanging idle.  That is precisely the state
`mounted_riding_pose.json:TODO_WIRE_INTO_THE_BUILD` describes as pre-wiring.  The
wiring now EXISTS in build_cavalry2.py; it has never been re-run to disk.

So the master blends are STALE and cannot be the benchmark.  His placement lives
in `production/cavalry_attack_review.blend`, which carries a BUTT and a SEAT empty
per rider and the CAV_BEAT_* clips built on top of them.  This reads that.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cavalry_lib as C                                              # noqa: E402

ROOT = C.ROOT
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCENE = A[0] if A else os.path.join(ROOT, r"production\cavalry_attack_review.blend")
OUT = os.path.join(ROOT, r"production\cavalry_benchmark_scene.json")

bpy.ops.wm.open_mainfile(filepath=SCENE)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()

rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE'
        and o.name.startswith("PSXRig")]
out = {"scene": SCENE, "his_elbow_deg": C.HIS_ELBOW,
       "seat_offset_1x_m": [round(v, 6) for v in C.SEAT_OFFSET_1X], "riders": {}}

for arm in sorted(rigs, key=lambda o: o.name):
    rec = {"parent": arm.parent.name if arm.parent else None,
           "parent_bone": arm.parent_bone,
           "world_scale": [round(v, 6) for v in arm.matrix_world.to_scale()]}
    # the SEAT marker on THIS rider's own mount
    seat = None
    if arm.parent is not None:
        for o in bpy.data.objects:
            if o.name.startswith("SEAT") and o.parent == arm.parent:
                seat = o
    if seat is not None:
        R, T = C.seat_frame(seat)
        h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
        rec["seat_marker"] = seat.name
        rec["butt_in_seat_frame_m"] = [round(v, 6) for v in (R.inverted() @ (h - T))]
        rec["seat_err_mm"] = round(C.seat_error_mm(arm, seat, 1.0), 5)
    rec["rein_elbow_deg"] = round(C.rein_elbow_deg(arm), 4)
    if seat is not None:
        R, T = C.seat_frame(seat)
        lh = arm.matrix_world @ arm.pose.bones["mixamorig:LeftHand"].head
        rec["rein_hand_in_seat_frame_m"] = [round(v, 5) for v in (R.inverted() @ (lh - T))]
    mount = None
    if arm.parent is not None:
        kids = [o for o in bpy.data.objects
                if o.type == 'MESH' and o.parent == arm.parent]
        mount = kids[0] if kids else None
    if mount is not None:
        rec["mount"] = mount.name
        rec["knee"] = {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv)
                           for kk, vv in v.items()}
                       for k, v in C.knee_vs_barrel(arm, mount).items()}
    M = arm.matrix_world
    rec["joints"] = {}
    for s in ("Left", "Right"):
        for b in ("UpLeg", "Leg", "Foot", "ToeBase"):
            rec["joints"]["%s%s" % (s, b)] = [
                round(v, 4) for v in M @ arm.pose.bones["mixamorig:%s%s" % (s, b)].head]
    weapons = [o for o in bpy.data.objects
               if o.parent == arm and o.parent_type == 'BONE']
    rec["weapons"] = {w.name: {"bone": w.parent_bone,
                               "len_m": round(max(w.dimensions), 5)}
                      for w in weapons}
    out["riders"][arm.name] = rec
    print("---", arm.name, json.dumps(rec, indent=1)[:1400])

json.dump(out, open(OUT, "w"), indent=1)
print("\n[written]", OUT)
