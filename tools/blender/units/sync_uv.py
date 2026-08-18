"""Propagate a UV layer from a source blend's mesh onto the same-named copies in
other blends.  Loop-for-loop; refuses to run unless topology fingerprints match.

Exists because the human spearman's forearm/hand UV rebuild landed only in
human_empire_units.blend, leaving 70 degenerate polys in the he_spearman_body
copies inside the undead / horde / lizardmen files -- the unit-version-drift
hazard, caught by tools/unit_gates.py degenerate-UV check.
"""
import bpy, sys, hashlib


def uv_list(o):
    return [(l.uv.x, l.uv.y) for l in o.data.uv_layers[0].data]


def vhash(o):
    h = hashlib.md5()
    for v in o.data.vertices:
        h.update(f"{v.co.x:.6f},{v.co.y:.6f},{v.co.z:.6f};".encode())
    return h.hexdigest()[:8]


def main():
    argv = sys.argv[sys.argv.index("--")+1:]
    src_blend, objname, targets = argv[0], argv[1], argv[2].split(",")
    bpy.ops.wm.open_mainfile(filepath=src_blend)
    src = bpy.data.objects[objname]
    src_uv = uv_list(src)
    src_v = vhash(src)
    src_fp = (len(src.data.vertices), len(src.data.polygons), len(src.data.loops))
    print(f"[sync_uv] source {objname} in {src_blend}: {src_fp} vhash={src_v}")

    for t in targets:
        bpy.ops.wm.open_mainfile(filepath=t)
        o = bpy.data.objects[objname]
        fp = (len(o.data.vertices), len(o.data.polygons), len(o.data.loops))
        assert fp == src_fp, f"{t}: fingerprint {fp} != {src_fp}"
        vh = vhash(o)
        assert vh == src_v, f"{t}: vertex hash {vh} != source {src_v} (bodies differ, refusing)"
        before = uv_list(o)
        lay = o.data.uv_layers[0].data
        for i, (u, v) in enumerate(src_uv):
            lay[i].uv = (u, v)
        changed = sum(1 for a, b in zip(before, src_uv)
                      if abs(a[0]-b[0]) > 1e-6 or abs(a[1]-b[1]) > 1e-6)
        # degenerate-poly recount
        deg = 0
        for p in o.data.polygons:
            uvs = [lay[li].uv for li in p.loop_indices]
            if (max(u.x for u in uvs)-min(u.x for u in uvs) < 1e-6 and
                    max(u.y for u in uvs)-min(u.y for u in uvs) < 1e-6):
                deg += 1
        assert deg == 0, f"{t}: still {deg} degenerate polys after sync"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=t, compress=True)
        print(f"[sync_uv] {t}: {changed}/{len(src_uv)} loops updated, degenerate now {deg}, saved")


if __name__ == "__main__":
    main()
