"""ROUND-TRIP GATE: does the recorded master data reproduce the blend?

    blender -b <units.blend> --python verify_config_grips.py

Master data that does not rebuild what it describes is not master data.  This
applies each config's recorded grip block and compares it to what the blend
actually carries -- both from the FULL 4x4 and from the loc+quat+scale triple,
because different consumers read different fields and the two must not disagree.
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import record_palm_grips as REC
from mathutils import Matrix, Vector, Quaternion

bad, n = 0, 0
for w, (cf, key) in sorted(REC.WHERE.items()):
    o = bpy.data.objects.get(w)
    if o is None:
        continue
    n += 1
    with open(os.path.join(REC.CFG, cf)) as fh:
        cfg = json.load(fh)
    blk = cfg[key][w]
    have = o.matrix_basis
    rows = []
    if "basis" in blk:
        m = Matrix(blk["basis"])
        rows.append(("basis4x4", max(abs(m[i][j] - have[i][j])
                                     for i in range(4) for j in range(4))))
    if "quat" in blk:
        s = blk.get("scale") or list(have.to_scale())
        m = (Matrix.Translation(Vector(blk["loc"]))
             @ Quaternion(blk["quat"]).to_matrix().to_4x4()
             @ Matrix.Diagonal(Vector(s).to_4d()))
        rows.append(("loc+quat+scale", max(abs(m[i][j] - have[i][j])
                                           for i in range(4) for j in range(4))))
    ok = bool(rows) and all(d < 2e-5 for _, d in rows)
    bad += 0 if ok else 1
    print("%-22s %-34s %s   %s" % (w, "%s[%s]" % (cf, key),
                                   "PASS" if ok else "*** FAIL ***",
                                   "  ".join("%s %.2e" % r for r in rows)))
print("%s: %d checked, %d FAILED"
      % (os.path.basename(bpy.data.filepath), n, bad))
