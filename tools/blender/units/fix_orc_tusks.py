"""ORC TUSKS: root them in the PAINTED mouth, bury the roots, sweep them up and
out with a little asymmetry.

Caleb, 2026-08-18: *"the orc's tusks don't look like they are coming out of the
mouth really."*

WHY THEY WERE WRONG.  They were placed from GEOMETRY, and the orc has no modelled
mouth -- his mouth exists only in painted pixels.  Placed off the jaw loop they
landed at x +-0.062 (the jaw silhouette edge), rooted at z 1.617 and running
straight up past the cheekbone: they read as sideburns, and their roots were
visible against the background because they sat outside the head surface.

HOW THE MOUTH WAS FOUND.  Not by inverting the UV map -- that turned out to be
ambiguous, because the face island is a trapezoid and the painted art does not
fill it symmetrically.  Instead `probe_head_render_map.py` renders the head under
a CALIBRATED orthographic front camera (0.26 m across 512 px = 0.5078 mm/px), so
any feature in the image converts back to world (x, z) by arithmetic:

    mouth dark band   z 1.6691 .. 1.6610   (densest rows), centre z 1.665
    mouth width       x 1.4535 .. 1.5465   = centre +- 46 mm
    old tusk roots    x 1.4378..1.4576 and 1.5424..1.5617, z 1.617 -- outboard
                      of the mouth by ~20 mm and 48 mm below its line

Roots therefore go at +-40 mm (safely inside the painted mouth, not on its very
corner), on the mouth line, pushed BACK into the head so no cut end can show.

  blender -b --factory-startup --python fix_orc_tusks.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
BODY, TUSKS = "or_bruiser_body", "or_bruiser_tusks"

MOUTH_Z = 1.665                 # measured off the calibrated render
MOUTH_BAND = (1.6589, 1.6711)   # z extent of the painted mouth's dark rows
MOUTH_HALF = 0.046              # measured half-width of the painted mouth
CORNER_X = 0.034                # from the head's x centre; inside the mouth, not on its corner
BURY = 0.026                    # metres the root sits BEHIND the face surface
BASE_R = 0.013                  # root radius

# WHAT THE FIRST ATTEMPT GOT WRONG, and it is the whole lesson here: a tusk
# rooted deep behind the face does not EMERGE where it is rooted.  Burying the
# root 32 mm and sweeping up-and-forward made the axis cross the face surface
# 33 mm ABOVE the mouth and 8 mm further out -- so it still read as a cheek
# spike even though the root was measurably at the mouth.  What has to land in
# the mouth is the EMERGENCE POINT, and this script now measures it and asserts
# it.  The root therefore sits just BELOW the mouth line (the lower jaw, which
# is where a boar's tusks actually grow from), buried only 26 mm, with a strong
# forward component so it breaks the surface almost immediately.

#: per side.  Deliberately NOT mirrored -- a few degrees of difference is what
#: stops a pair of tusks reading as a decal.  NEVER run a symmetry pass on this.
SIDES = {
    "R": dict(sx=+1.0, root_dz=-0.028, tip_dx=+0.056, tip_dy=-0.056, tip_dz=+0.092),
    "L": dict(sx=-1.0, root_dz=-0.025, tip_dx=-0.051, tip_dy=-0.051, tip_dz=+0.085),
}


def surface_y(body, x, z):
    """World y of the FACE surface at (x, z): cast backwards along +Y from well
    in front of the head and take the first hit."""
    inv = body.matrix_world.inverted()
    o = inv @ Vector((x, -0.60, z))
    d = (inv.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    hit, loc, nor, idx = body.ray_cast(o, d)
    assert hit, f"no face surface at x={x:.4f} z={z:.4f}"
    return (body.matrix_world @ loc).y, idx


def inside(body, p):
    """Is world point p inside the closed head shell?  Signed test against the
    nearest surface point -- `closest_point_on_mesh` plus the sign of
    (p - hit) . normal.  A ray count would be fooled by the neck opening."""
    inv = body.matrix_world.inverted()
    lp = inv @ p
    ok, loc, nor, idx = body.closest_point_on_mesh(lp)
    assert ok
    d = (lp - loc)
    return d.dot(nor) < 0, (body.matrix_world @ loc - p).length


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    body = bpy.data.objects[BODY]
    tusk = bpy.data.objects[TUSKS]
    mw = tusk.matrix_world
    inv = mw.inverted()
    cx = sum((body.matrix_world @ v.co).x for v in body.data.vertices) / len(body.data.vertices)
    cx = round(cx, 4)
    print(f"[body] x centre {cx:.4f}   tusk parent {tusk.parent.name}/{tusk.parent_bone} "
          f"({tusk.parent_type})")
    print("[before] world verts:")
    for i, v in enumerate(tusk.data.vertices):
        w = mw @ v.co
        print(f"    v{i} ({w.x:+.4f}, {w.y:+.4f}, {w.z:+.4f})")

    new = {}
    for tag, s in SIDES.items():
        rx = cx + s["sx"] * CORNER_X
        rz = MOUTH_Z + s["root_dz"]
        sy, poly = surface_y(body, rx, rz)
        root = Vector((rx, sy + BURY, rz))
        tip = Vector((cx + s["tip_dx"], sy + s["tip_dy"], rz + s["tip_dz"]))
        axis = (tip - root).normalized()
        # a base triangle in the plane perpendicular to the tusk axis
        up = Vector((0, 0, 1))
        e1 = axis.cross(up)
        e1 = e1.normalized() if e1.length > 1e-6 else Vector((1, 0, 0))
        e2 = axis.cross(e1).normalized()
        base = [root + (math.cos(a) * e1 + math.sin(a) * e2) * BASE_R
                for a in (math.radians(90), math.radians(210), math.radians(330))]
        sweep = math.degrees(math.atan2(tip.z - root.z,
                                        math.hypot(tip.x - root.x, tip.y - root.y)))
        splay = math.degrees(math.atan2(abs(tip.x - root.x), tip.z - root.z))
        print(f"[{tag}] face surface y {sy:+.4f} (poly {poly})  root ({root.x:+.4f},"
              f" {root.y:+.4f}, {root.z:+.4f})  tip ({tip.x:+.4f}, {tip.y:+.4f}, {tip.z:+.4f})")
        print(f"     length {(tip-root).length*1000:.1f} mm   up-sweep {sweep:.1f} deg   "
              f"outward splay {splay:.1f} deg   root buried {BURY*1000:.0f} mm behind the face")

        # THE ACCEPTANCE TEST: where does the tusk actually break the surface?
        # Walk the axis and find the inside->outside flip.  This, not the root,
        # is what the eye reads as "where the tusk comes out of".
        prev = None
        emerge = None
        for k in range(0, 201):
            p = root + (tip - root) * (k / 200.0)
            ins, _ = inside(body, p)
            if prev is True and not ins:
                emerge = p
                break
            prev = ins
        assert emerge is not None, f"{tag}: tusk never leaves the head"
        in_mouth = (abs(emerge.x - cx) <= MOUTH_HALF
                    and MOUTH_BAND[0] - 0.004 <= emerge.z <= MOUTH_BAND[1] + 0.004)
        print(f"     EMERGES at ({emerge.x:+.4f}, {emerge.y:+.4f}, {emerge.z:+.4f})  "
              f"= {abs(emerge.x-cx)*1000:.1f} mm off centre (mouth half-width "
              f"{MOUTH_HALF*1000:.0f} mm), z vs painted mouth band "
              f"{MOUTH_BAND[0]:.4f}-{MOUTH_BAND[1]:.4f}  -> "
              f"{'IN THE MOUTH' if in_mouth else 'NOT IN THE MOUTH'}")
        assert in_mouth, f"{tag}: emerges outside the painted mouth"
        new[tag] = base + [tip]

    # v0,v1,v2 = right base, v3 = right tip; v4,v5,v6 = left base, v7 = left tip
    order = new["R"] + new["L"]
    assert len(order) == len(tusk.data.vertices) == 8
    for i, w in enumerate(order):
        tusk.data.vertices[i].co = inv @ w
    tusk.data.update()

    print("[verify] every ROOT vertex must be INSIDE the head shell:")
    bad = 0
    for tag in ("R", "L"):
        for k, w in enumerate(new[tag][:3]):
            ins, dist = inside(body, w)
            print(f"    {tag} base{k} ({w.x:+.4f}, {w.y:+.4f}, {w.z:+.4f})  "
                  f"inside={ins}  {dist*1000:5.1f} mm from the surface")
            bad += 0 if ins else 1
        ins, dist = inside(body, new[tag][3])
        print(f"    {tag} tip                                    outside={not ins}  "
              f"{dist*1000:5.1f} mm from the surface")
        bad += 0 if not ins else 1
    assert bad == 0, f"{bad} tusk vertices on the wrong side of the head surface"

    tri = sum(len(p.vertices) - 2 for p in tusk.data.polygons)
    print(f"[tusks] {len(tusk.data.vertices)} verts / {tri} tris, unchanged; "
          f"parenting and object transform untouched")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
    b1 = BLEND + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print(f"[saved] {BLEND}")


main()
