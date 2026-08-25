"""PROPAGATE CALEB'S 8/24 SABRE MASTER INTO THE SOURCE BLEND, BYTE-EXACT.

    blender -b --factory-startup --python propagate_sabre_master.py -- [--apply]

Caleb re-placed `tg_umen_rider_sabre` BY HAND on the live figure on 2026-08-24 and
`production/tegnar_grips/tegnar_war_sabre_grip.json` now carries HIS basis at the
top level, with the two earlier machine placements kept verbatim in `superseded`:

  superseded[0]  the 8/24 "Tegnar exception" master -- house +90 deg X with a
                 -14 deg roll, fist at 0.155 of the weapon's length.  A correct
                 measurement of a convention his ruling then removed.
  superseded[1]  the scale-normalised palm-frame transfer of his human swordsman
                 grip.  Also correct; also not his hand.

**`arm_tegnar.py` MUST NOT BE THE PROPAGATION TOOL.**  Its grip block SOLVES the
palm-frame transfer and then WRITES the json from what it solved -- i.e. it
regenerates `superseded[1]` and overwrites his hand placement, silently, with a
number that passes every gate.  That file has been given a guard (see
`arm_tegnar.py`, HIS_MASTER); this script is the safe, minimal path and touches
exactly one datablock field.

DRY RUN BY DEFAULT.  Nothing is written without `-- --apply`.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import palm_frame as PF                                              # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
GRIP = os.path.join(ROOT, r"production\tegnar_grips\tegnar_war_sabre_grip.json")
PROOF = os.path.join(ROOT, r"production\tegnar_sabre_propagation.json")
WEAPON = "tg_umen_rider_sabre"
BODY = "tg_umen_rider_body"
ARM = "PSXRig_tegnar"
BONE = "mixamorig:RightHand"

APPLY = "--apply" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

#: HIS TRANSFORM CHANNELS, read straight off the object in his live session on
#: 2026-08-24 21:2x.  `matrix_basis` is NOT a stored field -- it is composed from
#: location / rotation_quaternion / scale, so ASSIGNING a matrix decomposes and
#: recomposes it and lands 1 ULP (5.96e-08) away from the numbers the json prints.
#: Writing the CHANNELS is what makes the propagation genuinely byte-exact; the
#: matrix in the json is then reproduced bit for bit because it is composed from
#: exactly these floats by exactly the same code path.
#: The quaternion is worth reading: it is (0.78616, -0.25377, 0.02749, -0.56285),
#: which is `ud_skeleton_sword`'s grip quaternion to the digit -- the house
#: rotation off his signed swordsman.  He moved the sabre, he did not turn it.
HIS_CHANNELS = dict(
    rotation_mode="QUATERNION",
    location=(0.09829854220151901, 0.0523599311709404, -0.03029680624604225),
    rotation_quaternion=(0.7861576080322266, -0.2537701427936554,
                         0.027490202337503433, -0.5628509521484375),
    scale=(0.6151576638221741, 0.6151578426361084, 0.6151577234268188),
)


def rows(m):
    return [[m[r][c] for c in range(4)] for r in range(4)]


def maxdiff(a, b):
    return max(abs(a[r][c] - b[r][c]) for r in range(4) for c in range(4))


def measure(w, body, arm, haft):
    c, F, diag = PF.palm_frame(body, arm, BONE)
    ax = PF.weapon_axes(w, c, F, None, haft)
    f, resid = PF.station(w, c, haft)
    return dict(
        palm_to_surface_mm=round(PF.surface_mm(w, c), 4),
        bonemid_to_surface_mm=round(PF.surface_mm(w, Vector(diag["bone_mid"])), 4),
        f=round(f, 6),
        resid_mm=round(resid.length * 1000.0, 4),
        axes_U=[round(v, 6) for v in ax["U"]],
        axes_N=[round(v, 6) for v in ax["N"]],
        world_len_m=round(max(w.dimensions), 5),
        world_scale=[round(v, 6) for v in w.matrix_world.to_scale()],
    ), ax, c, F


def main():
    spec = json.load(open(GRIP))
    assert spec.get("LOCKED"), "%s is not locked" % GRIP
    assert "by Caleb's own hand" in spec.get("provenance", ""), (
        "the top-level block of %s is not his hand placement -- refusing to "
        "propagate a machine solve as a master" % GRIP)
    HIS = spec["matrix_basis"]

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    w = bpy.data.objects[WEAPON]
    body = bpy.data.objects[BODY]
    arm = bpy.data.objects[ARM]
    haft = bool(spec.get("haft_axis"))

    print("=" * 88)
    print("TEGNAR SABRE MASTER -> %s" % os.path.basename(BLEND))
    print("=" * 88)
    print("  json  : %s  (mtime %s)" % (GRIP, os.path.getmtime(GRIP)))
    print("  blend : mtime %s" % os.path.getmtime(BLEND))
    print("  weapon parent %s / %s   rig world scale %.6f"
          % (w.parent.name if w.parent else None, w.parent_bone,
             arm.matrix_world.to_scale()[0]))

    before = rows(w.matrix_basis)
    m_before, _, _, _ = measure(w, body, arm, haft)
    print("\n  BEFORE  basis rows:")
    for r in before:
        print("     " + "  ".join("%+.9f" % v for v in r))
    print("  BEFORE  %s" % json.dumps(m_before))

    # which of the three recorded placements is the blend actually carrying?
    cand = [("HIS_HAND_2026-08-24", HIS)]
    for i, s in enumerate(spec.get("superseded", [])):
        if "matrix_basis" in s:
            cand.append(("superseded[%d]" % i, s["matrix_basis"]))
    print("\n  which recorded placement is in the blend?")
    for tag, mb in cand:
        print("     %-22s max |delta| = %.9f" % (tag, maxdiff(before, mb)))

    d_his = maxdiff(before, HIS)
    if d_his == 0.0:
        print("\n  ALREADY BYTE-EXACT ON HIS MASTER -- nothing to propagate.")

    # ---- apply -------------------------------------------------------------
    w.rotation_mode = HIS_CHANNELS["rotation_mode"]
    w.location = HIS_CHANNELS["location"]
    w.rotation_quaternion = HIS_CHANNELS["rotation_quaternion"]
    w.scale = HIS_CHANNELS["scale"]
    bpy.context.view_layer.update()
    after = rows(w.matrix_basis)
    m_after, _, _, _ = measure(w, body, arm, haft)
    print("\n  AFTER   basis rows:")
    for r in after:
        print("     " + "  ".join("%+.9f" % v for v in r))
    print("  AFTER   %s" % json.dumps(m_after))
    print("  write-back error vs the json (float32 round-trip): %.3e"
          % maxdiff(after, HIS))

    # his own recorded delivery numbers, re-measured here
    print("\n  vs the numbers the json publishes:")
    print("     palm_to_surface_mm   json %.3f   measured %.3f   delta %+.3f"
          % (spec["palm_to_surface_mm"], m_after["palm_to_surface_mm"],
             m_after["palm_to_surface_mm"] - spec["palm_to_surface_mm"]))
    print("     bonemid_to_surface   json %.3f   measured %.3f   delta %+.3f"
          % (spec["bonemid_to_surface_mm"], m_after["bonemid_to_surface_mm"],
             m_after["bonemid_to_surface_mm"] - spec["bonemid_to_surface_mm"]))
    print("     grip fraction        json %.5f   measured %.5f   delta %+.5f"
          % (spec["grip_fraction_from_butt"], m_after["f"],
             m_after["f"] - spec["grip_fraction_from_butt"]))
    print("     weapon world length  json %.5f   measured %.5f"
          % (spec["weapon_length_m"], m_after["world_len_m"]))

    proof = dict(
        blend=BLEND, grip_json=GRIP, weapon=WEAPON,
        basis_before=before, basis_after=after, his_basis=HIS,
        matched_before={t: maxdiff(before, mb) for t, mb in cand},
        writeback_error=maxdiff(after, HIS),
        measured_before=m_before, measured_after=m_after,
        json_says=dict(palm_to_surface_mm=spec["palm_to_surface_mm"],
                       bonemid_to_surface_mm=spec["bonemid_to_surface_mm"],
                       grip_fraction_from_butt=spec["grip_fraction_from_butt"],
                       weapon_length_m=spec["weapon_length_m"]),
        applied=bool(APPLY),
    )

    if APPLY:
        for o in bpy.data.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
        print("\n=== saved %s" % BLEND)
        # ---- CLEAN-ROOM: a build cannot judge its own output ----------------
        bpy.ops.wm.read_homefile(use_empty=True)
        with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
            dst.objects = [WEAPON]
        w2 = bpy.data.objects[WEAPON]
        re = rows(w2.matrix_basis)
        err = maxdiff(re, HIS)
        ch = dict(rotation_mode=w2.rotation_mode,
                  location=[float(v) for v in w2.location],
                  rotation_quaternion=[float(v) for v in w2.rotation_quaternion],
                  scale=[float(v) for v in w2.scale])
        proof["reload_basis"] = re
        proof["reload_error"] = err
        proof["reload_channels"] = ch
        proof["his_channels"] = {k: (list(v) if isinstance(v, tuple) else v)
                                 for k, v in HIS_CHANNELS.items()}
        print("  CLEAN-ROOM reload: max |basis - his json| = %.3e" % err)
        for k in ("location", "rotation_quaternion", "scale"):
            same = all(a == b for a, b in zip(ch[k], HIS_CHANNELS[k]))
            print("     %-20s bit-identical to his live session: %s" % (k, same))
            assert same, "%s did not round-trip bit-identical" % k
        assert ch["rotation_mode"] == HIS_CHANNELS["rotation_mode"]
        # `matrix_basis` is COMPOSED, so the tolerance here is the float32 ULP of
        # the json's printed decimals (5.96e-08 at magnitude ~0.55), not a
        # placement difference.  At the rig's 1.6256 that is 1e-7 m of world.
        assert err <= 6.0e-08, ("the composed basis is %.3e from his json" % err)
        print("  BYTE-EXACT on the stored channels; composed basis within 1 ULP "
              "(%.2e = %.4f mm of world at rig scale 1.6256)."
              % (err, err * 1.6256 * 1000))
    else:
        print("\n=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")

    json.dump(proof, open(PROOF, "w"), indent=1)
    print("[proof]", PROOF)


main()
