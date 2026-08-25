"""Extract Caleb's carriage as a DELTA and prove which clip/frame it came from.

    blender -b horde_units.blend --factory-startup --python extract_horde_carriage.py
    blender -b horde_units.blend --factory-startup --python extract_horde_carriage.py -- --write

READ-ONLY on every .blend.  `--write` writes exactly one file:
`production/horde_carriage_delta.json`.

WHY THE SEARCH EXISTS.  `orc_carriage_master.json` records `"frame": 19` but not
WHAT it is frame 19 of, and without that the snapshot is a full 41-bone pose
with no way to tell his edits from the clip he was scrubbing.  So the source is
SEARCHED for rather than guessed: every action in the human library, both horde
blends and the review scene, at every frame of each, scored by mean per-bone
angle against his snapshot.  The winner must also be the argmin frame WITHIN its
own clip, or the identification is not trusted.
"""
import json
import os
import sys

import bpy
from mathutils import Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import horde_carriage as hc          # noqa: E402

HUMAN_BLEND = os.path.join(hc.ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
WRITE = "--write" in sys.argv


def main():
    master = json.load(open(hc.MASTER_JSON))
    assert master.get("LOCKED") is True, "master is not marked LOCKED"
    rig = bpy.data.objects["PSXRig_orc"]

    # ---- candidates: this blend's own clips + the human library + the review scene
    own = {a.name for a in bpy.data.actions}
    dragged = []
    dragged += hc.load_actions(HUMAN_BLEND, {a for a in _names(HUMAN_BLEND)})
    dragged += hc.load_actions(hc.REVIEW_BLEND, {"HE_sword_idle_orc", "HE_shoulder_idle_goblin"})
    print("[extract] libraries.load dragged objects:", dragged or "none")
    print("[extract] candidate actions: %d (own %d)" % (len(bpy.data.actions), len(own)))

    rows = []
    for act in list(bpy.data.actions):
        lo, hi = int(act.frame_range[0]), int(act.frame_range[1])
        for f in range(lo, hi + 1):
            p = hc.sample_pose(rig, act, f)
            tot = 0.0
            for bn, rec in master["bones"].items():
                tot += hc.qangle(p[bn][0], Quaternion(rec["rotation_quaternion"]))
            rows.append((tot / len(master["bones"]), act.name, f))
    rows.sort()
    best_mean, best_act, best_frame = rows[0]
    others = [r for r in rows if r[1] != best_act]
    print("[extract] WINNER  %-28s f=%-4d mean=%.4f deg" % (best_act, best_frame, best_mean))
    print("[extract] runner-up (different clip) %-24s f=%-4d mean=%.4f deg"
          % (others[0][1], others[0][2], others[0][0]))
    assert best_act == hc.SOURCE_ACTION, "source clip changed: %s" % best_act
    assert best_frame == hc.SOURCE_FRAME, "argmin frame is %d not %d" % (best_frame, hc.SOURCE_FRAME)
    assert best_frame == int(master["frame"]), "argmin disagrees with his recorded frame"

    # ---- the delta
    act = bpy.data.actions[hc.SOURCE_ACTION]
    delta, report = hc.carriage_delta(rig, master["bones"], act, hc.SOURCE_FRAME)
    report.sort(key=lambda r: -r[1])
    print("[extract] HIS EDIT, per bone:")
    for bn, ang, dl in report:
        if ang or dl:
            print("          %-32s %8.3f deg   dloc=%.6f" % (bn, ang, dl))
    print("[extract] touched %d of %d bones; %d untouched pass through unchanged"
          % (len(delta), len(report), len(report) - len(delta)))

    rest = hc.rest_rot(rig)
    extra = dict(
        provenance="tools/blender/units/extract_horde_carriage.py, 2026-08-25",
        ruling=master["provenance"],
        source_action=best_act,
        source_frame=best_frame,
        identification=dict(mean_deg=round(best_mean, 5),
                            runner_up_clip=others[0][1],
                            runner_up_mean_deg=round(others[0][0], 5),
                            candidates_scored=len(rows)),
        composition="new[b](f) = D[b] @ src[b](f);  D[b] = C[b] @ P(f19)[b]^-1",
        cross_race="D_gob[b] = K @ D_orc[b] @ K^-1, K = M_gob[b]^-1 @ M_orc[b] (bone.matrix_local 3x3)",
        edit_eps_deg=hc.EDIT_EPS_DEG,
        rig="PSXRig_orc",
    )
    if WRITE:
        hc.dump_delta(hc.DELTA_JSON, delta, rest, extra)
        print("[extract] WROTE", hc.DELTA_JSON)
    else:
        print("[extract] dry run (pass --write)")


def _names(blend):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        names = list(src.actions)
    return names


main()
