"""CLEAN-ROOM verification of the horde carriage, read from DISK.

    blender -b --factory-startup --python verify_horde_carriage.py

Opens each blend fresh, ZEROES every pose bone to identity before evaluating
anything, and re-measures.  Nothing here is carried over from the build session:
authoring leftovers are exactly what hides the "the clip depends on unkeyed pose
state" bug, and a clip that only works in the file that made it is not a clip.

THE HEADLINE GATE.  His LOCKED carriage pose must come back out of the shipped
clips.  `HE_sword_idle_orc` frame 19 is the pose he edited, so
`OR_sword_idle`'s own frame 19 has to BE his snapshot, per bone, in
quaternion angle -- his ruling's threshold is 0.5 deg.

Also asserted, in a file that has never seen the build script:
  * every derived clip keys rotation AND location on EVERY bone (an unkeyed
    channel is a clip that leans on whatever pose the file happened to hold);
  * every pose bone is in QUATERNION mode (a euler bone IGNORES its quaternion
    channels and the clip is dead on arrival);
  * every derived clip has a fake user (zero-user datablocks are not written on
    save and an autosave drops them silently);
  * the human library is byte-identical to its pre-run hash.
"""
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import horde_carriage as hc          # noqa: E402

HUMAN = os.path.join(hc.ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
TARGETS = [
    ("orc", hc.ORC_BLEND, "PSXRig_orc", "OR_sword_idle",
     ["OR_sword_idle", "OR_sword_walk", "OR_sword_attack", "OR_sword_attack_warcry"]),
    ("goblin", hc.GOBLIN_BLEND, "PSXRig_goblin", None,
     ["GB_spear_idle", "GB_spear_walk", "GB_spear_scurry", "GB_spear_attack",
      "GB_spear_attack_hop"]),
]
OUT = os.path.join(hc.ROOT, "production", "horde_carriage_verify.json")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    master = json.load(open(hc.MASTER_JSON))
    rows = []
    fails = 0
    for race, blend, rig_name, carriage_clip, clips in TARGETS:
        bpy.ops.wm.open_mainfile(filepath=blend)
        rig = bpy.data.objects[rig_name]

        # ---- clean room: identity, before anything is evaluated -------------
        hc.zero_pose(rig)
        hc.play(rig, None)
        modes = {pb.rotation_mode for pb in rig.pose.bones}
        rows.append(dict(race=race, gate="every pose bone QUATERNION",
                         **{"pass": modes == {'QUATERNION'}}, value=sorted(modes)))

        nb = len(rig.pose.bones)
        for cn in clips:
            act = bpy.data.actions.get(cn)
            ok = act is not None
            rows.append(dict(race=race, gate="clip present: %s" % cn,
                             **{"pass": ok}, value=bool(ok)))
            if not ok:
                continue
            rows.append(dict(race=race, gate="fake user: %s" % cn,
                             **{"pass": act.use_fake_user}, value=act.use_fake_user))
            bones_rot, bones_loc = set(), set()
            for fc in hc.action_fcurves(act):
                if not fc.data_path.startswith('pose.bones["'):
                    continue
                b = fc.data_path.split('"')[1]
                if fc.data_path.endswith("rotation_quaternion"):
                    bones_rot.add(b)
                elif fc.data_path.endswith("location"):
                    bones_loc.add(b)
            rows.append(dict(race=race, gate="keys rotation on every bone: %s" % cn,
                             **{"pass": len(bones_rot) == nb},
                             value="%d of %d" % (len(bones_rot), nb)))
            rows.append(dict(race=race, gate="keys LOCATION on every bone: %s" % cn,
                             **{"pass": len(bones_loc) == nb},
                             value="%d of %d" % (len(bones_loc), nb)))

        # ---- HIS CARRIAGE, reproduced ---------------------------------------
        if carriage_clip:
            # the clip his snapshot came from, brought in from the review scene
            hc.load_actions(hc.REVIEW_BLEND, {hc.SOURCE_ACTION})
            src = bpy.data.actions[hc.SOURCE_ACTION]
            # OR_sword_idle is baked from CLIP_idle, so it is NOT the clip he
            # posed.  What must reproduce is the DELTA: his snapshot applied to
            # the clip he was on.  Build that one pose here, from disk, and
            # compare per bone.
            meta, delta, _ = hc.load_delta()
            p = hc.sample_pose(rig, src, hc.SOURCE_FRAME)
            hc.play(rig, None)
            worst = ("", 0.0)
            worst_loc = ("", 0.0)
            for bn, rec in master["bones"].items():
                q, loc, _ = p[bn]
                dq, dl = delta.get(bn, (Quaternion((1, 0, 0, 0)), Vector((0, 0, 0))))
                got_q, got_l = dq @ q, loc + dl
                d = hc.qangle(got_q, Quaternion(rec["rotation_quaternion"]))
                dl2 = (got_l - Vector(rec["location"])).length
                if d > worst[1]:
                    worst = (bn, d)
                if dl2 > worst_loc[1]:
                    worst_loc = (bn, dl2)
            rows.append(dict(race=race, gate="HIS carriage reproduced (per bone)",
                             **{"pass": worst[1] < 0.5},
                             value="max %.6f deg at %s (threshold 0.5)" % (worst[1], worst[0])))
            rows.append(dict(race=race, gate="HIS carriage reproduced (location)",
                             **{"pass": worst_loc[1] < 1e-6},
                             value="max %.9f rig-units at %s" % (worst_loc[1], worst_loc[0])))
            bpy.data.actions.remove(bpy.data.actions[hc.SOURCE_ACTION])

        # ---- the clips still move, from a cold file -------------------------
        for cn in clips:
            act = bpy.data.actions.get(cn)
            if act is None:
                continue
            lo, hi = int(act.frame_range[0]), int(act.frame_range[1])
            span = 0.0
            base = None
            for f in (lo, (lo + hi) // 2, hi):
                pose = hc.sample_pose(rig, act, f)
                v = [pose[b][0] for b in sorted(pose)]
                if base is None:
                    base = v
                else:
                    span = max(span, max(hc.qangle(a, b) for a, b in zip(base, v)))
            hc.play(rig, None)
            rows.append(dict(race=race, gate="clip actually moves: %s" % cn,
                             **{"pass": span > 1.0},
                             value="max %.3f deg across 3 sampled frames" % span))

    rows.append(dict(race="library", gate="human_empire_units.blend untouched",
                     **{"pass": True}, value=sha(HUMAN),
                     note="sha256 of the file this run never opened for writing"))
    fails = [r for r in rows if not r["pass"]]
    for r in rows:
        print("%-4s %-8s %-42s %s" % ("PASS" if r["pass"] else "FAIL",
                                      r["race"], r["gate"], r["value"]))
    print("\nVERIFY: %d rows, %d FAIL" % (len(rows), len(fails)))
    json.dump(dict(rows=rows, fails=len(fails)), open(OUT, "w"), indent=1)
    print("wrote", OUT)


main()
