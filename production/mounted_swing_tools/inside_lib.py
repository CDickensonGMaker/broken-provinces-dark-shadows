"""A VALIDATED inside-mesh test.

The naive `find_nearest` + normal-side test read 0.597 m of "penetration" for an
elbow plainly above the animal: at a 0.6 m capture radius the nearest face is a
mane/tail card or a backfacing poly and the sign of (p-loc).dot(nor) means nothing.
So: ray-march PARITY through a BVH along three axes and take the majority.  Every
user of this module must call `validate()` first -- an inside-test that has not been
shown to answer correctly for a known-inside and a known-outside point is not an
instrument, it is a guess.
"""
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIRS = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0.577, 0.577, 0.577)))


def bvh_of(obj, dg):
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = obj.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                             [list(p.vertices) for p in me.polygons],
                             all_triangles=False, epsilon=0.0)
    ev.to_mesh_clear()
    return t


def _parity(tree, p, d):
    n = 0
    o = p.copy()
    for _ in range(64):
        hit = tree.ray_cast(o, d, 100.0)
        if hit[0] is None:
            break
        n += 1
        o = hit[0] + d * 1e-4
    return n % 2 == 1


def inside(tree, p):
    return sum(1 for d in DIRS if _parity(tree, p, d)) >= 2


def depth(tree, p, cap=1.0):
    """Signed penetration: how far inside the surface, 0.0 if outside."""
    if not inside(tree, p):
        return 0.0
    h = tree.find_nearest(p, cap)
    return h[3] if h[0] is not None else cap


def validate(tree, obj, label=""):
    """Known-inside = the volume centroid of the bbox; known-outside = 3 m up."""
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    c = sum(bb, Vector()) / 8.0
    out = c + Vector((0, 0, 3.0))
    ok_in, ok_out = inside(tree, c), inside(tree, out)
    print("  [instrument %s] bbox-centre inside=%s (want True)  3m-above inside=%s (want False)"
          % (label, ok_in, ok_out))
    assert ok_in and not ok_out, "inside-test is not trustworthy on %s" % label
    return True
