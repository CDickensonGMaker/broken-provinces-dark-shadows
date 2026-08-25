"""Bring every bone-parented child of the two horde riders onto the house contract:
IDENTITY `matrix_parent_inverse`, QUATERNION rotation mode -- WITHOUT MOVING IT.

    blender -b --factory-startup --python normalise_horde_cavalry_children.py [-- --apply]

WHY THIS EXISTS.  `render_race_cavalry_check.verdict()` gates every bone-parented
mesh on those two properties, and the orc boar rider FAILED both on one object:

    or_bruiser_tusks   parent PSXRig_orc / BONE / mixamorig:Head
                       rotation_mode XYZ
                       matrix_parent_inverse NOT identity -- and its translation
                       column is (-1.5, -1.7857, 0.1008), where -1.5 is exactly
                       `4_orc_bruiser.json`'s own `x_offset`, i.e. THE ROSTER ROW
                       LAYOUT, absorbed into the parent inverse.

That state is INHERITED: `assets/models/units/horde/horde_units.blend` carries it
byte-identically, and that file is READ-ONLY for this job (it holds the day's fresh
personality clips).  So it is corrected in the derived cavalry blends only.

THE CORRECTION CANNOT BE ALLOWED TO MOVE ANYTHING.  A bone-parented child's world
matrix is `parent_bone_frame @ matrix_parent_inverse @ matrix_basis`.  Folding the
inverse into the basis leaves that product bit-identical, and the world matrix is
measured before and after and asserted equal -- because "I normalised a transform"
is exactly the kind of edit that silently teleports a prop, and a tusk that moves
30 mm is a tusk through the lip.
"""
import os
import sys

import bpy
from mathutils import Matrix

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLENDS = [
    os.path.join(ROOT, r"assets\models\units\horde\goblin_cavalry_wolf.blend"),
    os.path.join(ROOT, r"assets\models\units\horde\horde_cavalry_boar.blend"),
]

log = lambda *a: print("[normalise]", *a)


def run(path, apply):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    fixed = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent_type != 'BONE' or not o.parent_bone:
            continue
        mpi_ok = o.matrix_parent_inverse == Matrix.Identity(4)
        rot_ok = o.rotation_mode == 'QUATERNION'
        if mpi_ok and rot_ok:
            continue
        before = o.matrix_world.copy()
        if not mpi_ok:
            # fold the inverse into the basis: parent @ MPI @ basis is unchanged
            o.matrix_basis = o.matrix_parent_inverse @ o.matrix_basis
            o.matrix_parent_inverse = Matrix.Identity(4)
        if not rot_ok:
            o.rotation_mode = 'QUATERNION'
        bpy.context.view_layer.update()
        after = o.matrix_world.copy()
        worst = max(abs(before[r][c] - after[r][c]) for r in range(4) for c in range(4))
        d_mm = (before.translation - after.translation).length * 1000.0
        assert worst < 1e-6, (
            "%s moved: worst matrix element delta %.3e, translation %.4f mm"
            % (o.name, worst, d_mm))
        fixed.append((o.name, o.parent_bone, mpi_ok, rot_ok, worst, d_mm))
        log("  %-26s bone %-22s mpi_was_identity=%s rot_was_quat=%s  "
            "world delta %.3e (%.6f mm)"
            % (o.name, o.parent_bone, mpi_ok, rot_ok, worst, d_mm))
    log("%s: %d object(s) normalised" % (os.path.basename(path), len(fixed)))
    if fixed and apply:
        for o in bpy.data.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=path, compress=True)
        log("  saved %s" % path)
    elif fixed:
        log("  DRY RUN -- nothing written.")
    return fixed


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    apply = "--apply" in argv
    for p in BLENDS:
        if os.path.exists(p):
            run(p, apply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
