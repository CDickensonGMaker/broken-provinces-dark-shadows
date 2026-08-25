"""Add loc / quat / scale of the CURRENT basis to this blend's re-match report.

    blender -b <units.blend> --python stamp_basis_parts.py

The config grip format stores `loc` + `quat`.  Those must be decomposed by
BLENDER, not by a hand-rolled matrix-to-quaternion in the recorder: `to_quaternion`
is what every consumer will use to rebuild the matrix, so anything else can
disagree by a fraction of a degree -- and a fraction of a degree is exactly the
size of the drift this whole exercise exists to remove.
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rematch_race_grips as RM
from mathutils import Matrix

p = RM.report_path()
with open(p) as fh:
    rows = json.load(fh)
for r in rows:
    o = bpy.data.objects.get(r["weapon"])
    if o is None:
        continue
    b = o.matrix_basis
    want = Matrix(r["basis_after"])
    d = max(abs(b[i][j] - want[i][j]) for i in range(4) for j in range(4))
    assert d < 1e-5, ("%s is not on basis_after (max element delta %.6g) -- the "
                      "blend and the report disagree, so neither can be stamped"
                      % (r["weapon"], d))
    r["loc_after"] = [round(v, 6) for v in b.to_translation()]
    r["quat_after"] = [round(v, 6) for v in b.to_quaternion()]
    r["scale_after"] = [round(v, 6) for v in b.to_scale()]
    r["det_after"] = b.to_3x3().determinant()
    r["det_before"] = Matrix(r["basis_before"]).to_3x3().determinant()
    print("  %-22s loc %s quat %s scale %s det %+.4f"
          % (r["weapon"], r["loc_after"], r["quat_after"], r["scale_after"], r["det_after"]))
with open(p, "w") as fh:
    json.dump(rows, fh, indent=1)
print("WROTE", p)
