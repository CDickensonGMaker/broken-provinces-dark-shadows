"""Re-match the goblin's stored ATTACK hold, which has the same defect.

    blender -b human_empire_units.blend --python rematch_attack_hold.py -- harvest
    blender -b goblin_units.blend       --python rematch_attack_hold.py -- apply

A weapon has ONE `matrix_basis`, so a figure that carries two holds stores the
second one in its CONFIG, not in the blend.  The goblin stores both: `grip` is his
attack hold (butt in the palm), `grip_shoulder` his resting carry, and the figure
SHIPS on the carry.  Fixing only the shipped one would leave a 90 deg error
sitting in master data, to surface the day anything applies the attack state.

MEASURED: applying the stored goblin `grip` puts its shaft 90.000 deg from his,
the identical axis-convention error the carry had -- his he_spearman_spear is a
29-vert box on local Z, the armory shaft is 148 verts on local Y, and a verbatim
quaternion carried the mesh's axis change straight through.

This writes the CONFIG only.  The blend keeps shipping `grip_shoulder`, so it is
not touched; the correction is verified by applying it in memory, measuring, and
reverting.
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm_frame as PF
from mathutils import Matrix, Vector, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", ".."))
CFG = os.path.join(ROOT, "tools", "blender", "units", "configs")
REF = os.path.join(ROOT, "production", "PALM_GRIPS_ATTACK_MASTER.json")
PROV = "re-matched to his palm-frame placement, his ruling 8/24"

MASTER = dict(cfg="1_human_spearman.json", key="grip", arm="PSXRig_spearman",
              body="he_spearman_body", bone="mixamorig:RightHand",
              weapon="he_spearman_spear", unit="human_spearman")
DST = dict(cfg="34_goblin_spearman.json", key="grip", arm="PSXRig_goblin",
           body="gb_spearman_body", bone="mixamorig:RightHand",
           weapon="gb_spearman_spear", unit="goblin_spearman")


def load_cfg(name):
    with open(os.path.join(CFG, name)) as fh:
        return json.load(fh)


def hold_basis(obj, g):
    """The config's stored hold, with the object's own SCALE kept.

    The stored form is loc + quat only.  Recomposing without the scale would
    shrink the goblin's 2.05 m spear to 1.68 m, because its basis carries a
    1.22024 factor -- which is why the corrected entry below also records the
    full 4x4."""
    return (Matrix.Translation(Vector(g["loc"]))
            @ Quaternion(g["quat"]).to_matrix().to_4x4()
            @ Matrix.Diagonal(obj.matrix_basis.to_scale().to_4d()))


def measure(spec, basis=None):
    arm, body = bpy.data.objects[spec["arm"]], bpy.data.objects[spec["body"]]
    w = bpy.data.objects[spec["weapon"]]
    ok, bad = PF.pose_is_identity(arm)
    assert ok, "%s is POSED %s" % (arm.name, bad[:3])
    keep = w.matrix_basis.copy()
    if basis is not None:
        w.rotation_mode = 'QUATERNION'
        w.matrix_basis = basis
        bpy.context.view_layer.update()
    c, F, diag = PF.palm_frame(body, arm, spec["bone"])
    f, resid = PF.station(w, c)
    out = dict(axes_in_palm=PF.weapon_axes(w, c, F), f_palm=f,
               resid_palm=list(F.transposed() @ resid),
               resid_palm_mm=resid.length * 1000.0,
               palm_to_surface_mm=PF.surface_mm(w, c),
               bonemid_to_surface_mm=PF.surface_mm(w, Vector(diag["bone_mid"])),
               palm=diag, arm_scale=list(arm.scale),
               palm_centroid=list(c),
               palm_frame_cols_WLN=[list(F.col[i]) for i in range(3)],
               master_unit=spec["unit"], hold=spec["key"])
    w.matrix_basis = keep
    bpy.context.view_layer.update()
    return out, c, F, diag, w, arm


def harvest():
    g = load_cfg(MASTER["cfg"])[MASTER["key"]][MASTER["weapon"]]
    w = bpy.data.objects[MASTER["weapon"]]
    m, _, _, _, _, _ = measure(MASTER, hold_basis(w, g))
    with open(REF, "w") as fh:
        json.dump({"masters": {"M_spearman_spear_attack": m},
                   "note": "His ATTACK hold of he_spearman_spear, measured in the "
                           "PALM frame.  Held in the CONFIG, not the blend -- the "
                           "human spearman ships on grip_shoulder."}, fh, indent=1)
    print("harvested his attack hold: f %.5f  resid %.2f mm  palm->surf %.2f mm  U %s"
          % (m["f_palm"], m["resid_palm_mm"], m["palm_to_surface_mm"],
             [round(x, 4) for x in m["axes_in_palm"]["U"]]))
    print("WROTE", REF)


def apply_it(write):
    with open(REF) as fh:
        ref = json.load(fh)["masters"]["M_spearman_spear_attack"]
    cfg = load_cfg(DST["cfg"])
    g = cfg[DST["key"]][DST["weapon"]]
    w = bpy.data.objects[DST["weapon"]]
    ship = w.matrix_basis.copy()                 # the SHIPPED carry -- restored below
    before = hold_basis(w, g)

    b0, c, F, diag, w, arm = measure(DST, before)
    scale = arm.scale[0] / ref["arm_scale"][0]
    hand = diag["rms_radius"] / ref["palm"]["rms_radius"]
    d0, _ = PF.axis_delta(ref["axes_in_palm"], b0["axes_in_palm"])

    w.rotation_mode = 'QUATERNION'
    w.matrix_basis = before
    bpy.context.view_layer.update()
    # keep_roll: his master is a square 34.6 mm box with no flat to read a roll
    # from, and the shipped carry already fixes this shaft's roll.
    newb, f_used, mag = PF.transfer(ref, w, c, F, hand, scale, keep_roll=True)
    w.matrix_basis = newb
    bpy.context.view_layer.update()
    b1, _, _, _, _, _ = measure(DST)
    d1, _ = PF.axis_delta(ref["axes_in_palm"], b1["axes_in_palm"])

    print("%s ATTACK hold" % DST["weapon"])
    print("   long axis      %8.3f deg -> %8.3f deg" % (d0, d1))
    print("   palm->surface  %8.2f mm  -> %8.2f mm   his %.2f x %.3f = %.2f"
          % (b0["palm_to_surface_mm"], b1["palm_to_surface_mm"],
             ref["palm_to_surface_mm"], scale, ref["palm_to_surface_mm"] * scale))
    print("   bonemid->surf  %8.2f mm  -> %8.2f mm" % (b0["bonemid_to_surface_mm"],
                                                       b1["bonemid_to_surface_mm"]))
    print("   f along shaft  %8.5f     -> %8.5f      (his %.5f)"
          % (b0["f_palm"], b1["f_palm"], ref["f_palm"]))

    if write:
        g["loc"] = [round(v, 6) for v in newb.translation]
        g["quat"] = [round(v, 6) for v in newb.to_quaternion()]
        g["basis"] = [[round(v, 9) for v in row] for row in newb]
        g["basis_note"] = ("THE FULL 4x4 IS THE TRUTH.  loc+quat alone lose this "
                           "weapon's 1.22024 basis scale, which is 0.37 m of "
                           "spear.  Any consumer that recomposes from loc+quat "
                           "MUST re-apply the object's own scale.")
        g["source"] = "M_spearman_spear_attack (human_spearman, his hand, `grip`)"
        g["provenance"] = PROV
        g["datum"] = ("PALM FRAME -- palm centroid + PCA of the hand verts. The "
                      "bone frame is not the datum; see palm_frame.py.")
        g["measured"] = dict(long_axis_deg_vs_his=d1,
                             palm_to_surface_mm=b1["palm_to_surface_mm"],
                             his_palm_to_surface_mm_scaled=ref["palm_to_surface_mm"] * scale,
                             bonemid_to_surface_mm=b1["bonemid_to_surface_mm"],
                             f_along_shaft=b1["f_palm"], his_f=ref["f_palm"],
                             was_long_axis_deg=d0,
                             was_palm_to_surface_mm=b0["palm_to_surface_mm"])
        with open(os.path.join(CFG, DST["cfg"]), "w") as fh:
            json.dump(cfg, fh, indent=2)
        print("WROTE", os.path.join(CFG, DST["cfg"]))

    # the blend ships the CARRY; put it back and do not save
    w.matrix_basis = ship
    bpy.context.view_layer.update()
    print("blend left on its shipped grip_shoulder, unsaved")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    mode = argv[0] if argv else "check"
    if mode == "harvest":
        harvest()
    else:
        apply_it(mode == "apply")
