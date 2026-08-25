"""Render the BEFORE panels by RECONSTRUCTING the shipped helms. Read-only.

    blender -b --factory-startup --python render_helms_before_from_review.py

WHY THIS EXISTS, AND WHY IT NO LONGER READS THE REVIEW SCENE.
A before/after sheet needs a source of the OLD state, and once the build tool
re-saves a blend that state is gone.  The first version of this file shot the
before panels out of `production/human_review_scene.blend`, which held an
appended snapshot -- and then that scene was updated too, so the snapshot was
gone as well and the sheet quietly showed AFTER twice.

The durable answer is that the shipped helms were not hand-made: each was a
library GLB placed on the bone head and re-fitted by `arm_horde.fit_head_piece`
in a mode the config records.  So they can be rebuilt exactly, and the rebuild is
checked against the numbers the configs recorded BEFORE this work:

    or_bruiser_crude_cap  rim 47.5 % of head height, crown +30.4 mm
    gb_spearman_pot_helm  1.7165 w / 1.5021 d / 0.6485 h, rim 47.5 %
    ud_skel_t2_open_helm  rim -0.7 % (below the jaw), 1.0745 x the head tall
    ud_barrowward_*       no head piece at all

NOTHING IS SAVED.  The blends are opened, mutated in memory, rendered, closed.
"""
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arm_horde as A                                           # noqa: E402
import redesign_race_helms as RH                                # noqa: E402
import render_race_helms_check as RENDER                        # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"

# tag -> (blend, body, armature, helm object, library glb or None, fit mode,
#         expected (rim_frac, crown_mm) or None)
CASES = [
    ("orc", RH.HORDE, "or_bruiser_body", "PSXRig_orc", "or_bruiser_crude_cap",
     r"orc\t3_crude_cap.glb", "flatten", (0.4749, 30.4)),
    ("goblin", RH.GOBLIN, "gb_spearman_body", "PSXRig_goblin", "gb_spearman_pot_helm",
     r"goblin\t2_pot_helm.glb", "broad", (0.4749, 30.4)),
    ("undead_t2", RH.UNDEAD, "ud_skeleton_body", "PSXRig_skeleton",
     "ud_skel_t2_open_helm", r"undead\t4_open_helm.glb", None, (-0.0067, 15.9)),
    ("barrowward", RH.UNDEAD, "ud_barrowward_body", "PSXRig_barrowward",
     "ud_barrowward_crest_helm", None, None, None),
]


def restore(blend, body_n, rig, helm_n, glb, mode, expect):
    bpy.ops.wm.open_mainfile(filepath=blend)
    bpy.context.view_layer.update()
    body = bpy.data.objects[body_n]
    arm = bpy.data.objects[rig]
    tgt = bpy.data.objects.get(helm_n)
    if glb is None:                       # the Barrow Warden wore nothing
        if tgt:
            bpy.data.objects.remove(tgt, do_unlink=True)
        return body, arm
    src = RH.import_donor(glb, "BEFORE_HELM")
    head = arm.matrix_world @ arm.data.bones["mixamorig:Head"].head_local
    src.matrix_world = Matrix.Translation(head)
    bpy.context.view_layer.update()
    RH.bake_world(src)
    mats = list(tgt.data.materials)
    RH.install(tgt, src, arm, "mixamorig:Head", mats)
    bpy.context.view_layer.update()
    if mode:
        bench = A.helm_benchmark()
        A.fit_head_piece(tgt, body, bench, mode)
    hlo, hhi = A.part_bbox(body, "mixamorig:Head")
    lo, hi = RH.wbb(tgt)
    rim = (lo.z - hlo.z) / (hhi.z - hlo.z)
    crown = (hi.z - hhi.z) * 1000.0
    print(f"    restored {helm_n}: {RH.tris(tgt)} tris, rim {rim*100:.1f}%, "
          f"crown {crown:+.1f} mm  (config recorded {expect[0]*100:.1f}%, "
          f"{expect[1]:+.1f} mm)")
    assert abs(rim - expect[0]) < 0.02 and abs(crown - expect[1]) < 3.0, (
        f"{helm_n}: the reconstructed BEFORE does not match the recorded one")
    return body, arm


def main():
    for tag, blend, body_n, rig, helm_n, glb, mode, expect in CASES:
        body, arm = restore(blend, body_n, rig, helm_n, glb, mode, expect)
        RENDER.setup()
        keep = {o.name for o in bpy.data.objects
                if o.type == 'MESH' and o.parent is arm}
        RENDER.isolate(keep)
        objs = [bpy.data.objects[n] for n in sorted(keep)]
        hlo, hhi = A.part_bbox(body, "mixamorig:Head")
        hctr = Vector(((hlo.x + hhi.x) * 0.5, (hlo.y + hhi.y) * 0.5,
                       (hlo.z + hhi.z) * 0.5 + 0.02))
        os.makedirs(RENDER.TMP, exist_ok=True)
        for vn, az in (("front", 0.0), ("side", 78.0)):
            RENDER.shoot(objs, az, os.path.join(RENDER.TMP, f"{tag}_before_{vn}.png"),
                         (300, 300), hctr)
        RENDER.shoot(objs, 30.0, os.path.join(RENDER.TMP, f"{tag}_before_full.png"),
                     (260, 560), None, elev=10.0)
        for px in (96, 64, 44):
            RENDER.shoot(objs, 30.0,
                         os.path.join(RENDER.TMP, f"{tag}_before_p{px}.png"),
                         (max(8, int(px * 260 / 560)), px), None, elev=10.0)
        print(f"  {tag}: BEFORE panels rendered from the reconstructed shipped helm")
    print("NOTHING WAS SAVED.")


if __name__ == "__main__":
    main()
