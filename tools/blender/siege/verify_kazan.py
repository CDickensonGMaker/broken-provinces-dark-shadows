"""GATES THE RENDER CANNOT SEE: is every dressing piece actually ATTACHED?

    blender -b --factory-startup --python tools/blender/siege/verify_kazan.py

A floater is the one defect that survives every number in SIEGE_EXPORT_REPORT --
tri count, texel density, silhouette delta and reimport all pass happily on a
basket hovering 4 cm off the deck, and at the 44 px read it hides inside the
mass.  So each piece is measured against the REST of the engine:

  * OVERLAP FIRST.  A vertex-to-surface distance CANNOT decide contact: a foot
    buried in a rail interpenetrates along its faces while its eight corners
    still sit 33 mm from the rail's skin, so a pure nearest-vertex test called
    three of the four feet floaters.  The test is therefore BVH face-face
    overlap first -- overlapping means attached, full stop -- and the distance is
    only computed for pieces that do not overlap anything.
  * `gap_m`   for a non-overlapping piece, the shortest surface-to-surface
              distance, measured in BOTH directions (piece verts to the rest,
              and the rest's verts to the piece), because the nearest approach
              can be a vertex of either one against a face of the other.
  * `min_z`   nothing may sit below the ground plane the contract put at z = 0.
  * proximity is FILTERED to the rest of the engine, never to the piece itself,
    or every part measures 0 against its own surface and the test passes for the
    wrong reason.

It reads the working blend, because the shipped GLB has no part identity in it
(the `kpart` attribute is stripped on export, by contract).  The blend and the
GLB are asserted to carry the same triangle count so the thing measured here is
the thing that shipped.

Writes `production/kazan_verify.json` and prints a table.
"""
import json
import os
import sys

import bpy
import bmesh
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = os.path.join(os.path.dirname(HERE), "units")
for p in (HERE, UNITS):
    if p not in sys.path:
        sys.path.insert(0, p)
import kazan_spec as K                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, "assets", "models", "siege", "horde",
                     "%s.blend" % K.ENGINE_ID)
GLB = os.path.join(ROOT, "assets", "models", "units", "export", "siege", "horde",
                   "%s.glb" % K.ENGINE_ID)
OUT = os.path.join(ROOT, "production", "kazan_verify.json")
CONTACT_TOL = 0.010          # 10 mm at world scale: a joint, not a gap


def tris_of(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    eng = bpy.data.objects[K.ENGINE_ID]
    me = eng.data
    kpart = me.attributes["kpart"].data
    kcls = me.attributes["kclass"].data

    # the blend must be the thing that shipped
    blend_tris = tris_of(me)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    glb_tris = sum(tris_of(o.data) for o in bpy.data.objects if o.type == 'MESH')
    assert blend_tris == glb_tris, \
        "blend has %d tris, shipped GLB has %d -- measuring the wrong object" % (
            blend_tris, glb_tris)

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    eng = bpy.data.objects[K.ENGINE_ID]
    me = eng.data
    kpart = me.attributes["kpart"].data

    by_part = {}
    for p in me.polygons:
        by_part.setdefault(kpart[p.index].value, []).append(p.index)

    # the dressing pieces are the ones whose ids the builder handed out after the
    # source parts; identify them by name through the report instead of by index
    rep = json.load(open(os.path.join(
        ROOT, "assets", "models", "units", "export", "siege", "horde",
        "SIEGE_EXPORT_REPORT.json")))["engines"][K.ENGINE_ID]
    dressing_names = {d["name"] for d in rep["dressing"]}

    # part id -> name.  The builder tags parts in sorted-name order, source first,
    # then the placement table, then the lashes -- reconstruct exactly that.
    src_names = sorted({o for o in [
        "AFrame_-1", "AFrame_1", "CenterBeam", "CrossRail_-0.35", "CrossRail_0.35",
        "DiagBrace_-1", "DiagBrace_1", "Foot_0", "Foot_1", "Foot_2", "Foot_3",
        "Projectile", "RearBrace_-1", "RearBrace_1", "SideRail_-1", "SideRail_1",
        "Spoon.001", "StopBar", "StopSupport_-1", "StopSupport_1", "ThrowingArm",
        "ThrowingArm.001", "TopCrossbar", "TorsionBundle"]})
    names = {i: n for i, n in enumerate(src_names)}
    nxt = len(src_names)
    for name, donor, size, loc, eul, cls in K.PLACEMENT:
        names[nxt] = name
        nxt += 1
    for i in range(len(K.LASHES)):
        names[nxt] = "Lash_%d" % i
        nxt += 1
    assert set(names.values()) >= dressing_names, "part id map disagrees with the report"

    W = [eng.matrix_world @ v.co for v in me.vertices]
    tri_of = {}
    for pid, faces in by_part.items():
        t = []
        for fi in faces:
            vi = list(me.polygons[fi].vertices)
            for k in range(1, len(vi) - 1):
                t.append((vi[0], vi[k], vi[k + 1]))
        tri_of[pid] = t

    rows = []
    for pid, faces in sorted(by_part.items()):
        name = names.get(pid, "?%d" % pid)
        mine = tri_of[pid]
        rest = [t for q, ts in tri_of.items() if q != pid for t in ts]
        # the PROXIMITY FILTER: `rest` is everything that is not this piece, so
        # nothing can measure itself and pass for the wrong reason
        a_bvh = BVHTree.FromPolygons(W, mine, all_triangles=True)
        b_bvh = BVHTree.FromPolygons(W, rest, all_triangles=True)
        hits = a_bvh.overlap(b_bvh)
        vs = {i for t in mine for i in t}
        minz = min(W[i].z for i in vs)
        if hits:
            gap = 0.0
        else:
            gap = 1e9
            rvs = {i for t in rest for i in t}
            for i in vs:
                h = b_bvh.find_nearest(W[i])
                if h[0] is not None:
                    gap = min(gap, (h[0] - W[i]).length)
            for i in rvs:
                h = a_bvh.find_nearest(W[i])
                if h[0] is not None:
                    gap = min(gap, (h[0] - W[i]).length)
        rows.append(dict(part=name, id=pid, tris=len(mine),
                         gap_m=round(gap, 5), min_z=round(minz, 5),
                         overlaps=len(hits),
                         attached=bool(hits) or gap <= CONTACT_TOL,
                         dressing=name in dressing_names))

    floaters = [r for r in rows if not r["attached"]]
    under = [r for r in rows if r["min_z"] < -1e-5]
    print("%-18s %6s %8s %10s %9s %s"
          % ("part", "tris", "overlap", "gap_m", "min_z", "attached"))
    for r in sorted(rows, key=lambda r: (-r["gap_m"], r["part"])):
        print("%-18s %6d %8d %10.5f %9.5f %s%s"
              % (r["part"], r["tris"], r["overlaps"], r["gap_m"], r["min_z"],
                 "yes" if r["attached"] else "NO  <-- FLOATER",
                 "   (dressing)" if r["dressing"] else ""))
    out = dict(blend=BLEND, glb=GLB, tris=blend_tris, contact_tol_m=CONTACT_TOL,
               parts=len(rows), floaters=[r["part"] for r in floaters],
               below_ground=[r["part"] for r in under], rows=rows,
               PASS=not floaters and not under)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print("\nfloaters %s | below ground %s | %s"
          % (out["floaters"], out["below_ground"], "PASS" if out["PASS"] else "FAIL"))
    print("###VERIFY_OK###" if out["PASS"] else "###VERIFY_FAIL###")


main()
