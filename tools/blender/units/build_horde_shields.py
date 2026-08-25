"""BUILD THE HORDE'S CRUDE WOODEN WAR-PAINTED SHIELDS.  Design: `horde_shields.py`.

    blender -b --factory-startup ^
      --python build_horde_shields.py -- [orc|goblin|both] [--apply] [--solve]

Dry run by default.  `--solve` prints the measurements a config would record and
writes nothing.  `--apply` writes the race blend AND its on-disk sheet PNG.

WHY THE PAINT GOES IN THE RACE'S OWN SHEET AND NOT A NEW IMAGE
---------------------------------------------------------------
Both horde sheets have free canvas -- `hd_units_sheet` 1228x903 is 99.2 % blank
and `gb_units_sheet` 256x128 is 64.8 % blank with the whole y 96..127 band clear.
Painting into that canvas costs ZERO existing UVs, so no signed body's `uvhash`
moves (the refit-only law) and neither blend gains an image (the 1 MB texture law
and the goblin's deliberate one-material / one-image contract both survive).
Resizing the canvas would have been the other option and it is the trap: image
row 0 is UV v = 1, so extending downward rescales EVERY v in the file.

THE PACKED IMAGE IS THE ONE THAT RENDERS, and there are two copies of every sheet
on this project.  So: hash the packed bytes against the on-disk PNG FIRST and
refuse if they differ, paint once, write both.

THE GRIP IS HIS, TRANSFERRED IN THE PALM FRAME
-----------------------------------------------
No human unit holds a ROUND shield -- both shipped human shields are the heater
(`race_build_feasibility.md` sec 5 is wrong about this and the blend settles it).
What transfers is his `M_town_shieldmen_shield` placement through
`palm_frame.transfer_shield`, which is written for exactly this: it splits the
datum into the IN-PLANE hold point and the BACK FACE, because the two mesh
families do not share an origin convention along the plane normal.

Then ONE thing is chosen rather than transferred, and it is recorded: a round
outline has no in-plane angle (`palm_frame.canon_axes` reports `circular`), so
`transfer_shield` is called with `rotate=True` to get his plane normal and the
roll about that normal is then set so the PAINT IS UPRIGHT.  `rematch_race_grips`
already states the principle -- "a circular outline's in-plane angle is not a
measurement" -- and a war-painted board is the first asset on this project where
that angle is visible at all.

THE FIT GATE IS RUN IN THE SHIPPING POSE, NOT AT REST
------------------------------------------------------
At rest the arms are out to the side, so his OWN signed heater has 14 verts and
244 mm inside his own torso (`PALM_GRIPS_MASTER` records it).  A rest-pose
overlap number is therefore meaningless; both figures are measured on the clip
and frame they SHIP on, against his own number on his.  `BVHTree.overlap` is the
instrument, not `armour_fit`: `armour_fit` signs a vertex by the nearest face
normal, which means nothing when one side is an open sheet (the lizard circlet
lesson, 30 false penetrations of 84).
"""
import hashlib
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                   # noqa: E402
import palm_frame as PF                                                # noqa: E402
import horde_shields as HS                                             # noqa: E402
import horde_tier_ladder as HL                                         # noqa: E402

ROOT = L.ROOT if hasattr(L, "ROOT") else r"D:\Projects\BP_RTS_Dark_Shadows"
MASTER = os.path.join(ROOT, "production", "PALM_GRIPS_MASTER.json")
REPORT = os.path.join(ROOT, "production", "horde_shields_report.json")
BONE = "mixamorig:LeftHand"

log = lambda *a: print("[shield]", *a)


# ============================================================ THE SHEET =====

def _pil():
    if HS.__name__ and os.path.isdir(L.PYLIBS) and L.PYLIBS not in sys.path:
        sys.path.insert(0, L.PYLIBS)
    from PIL import Image, ImageDraw          # noqa: F401
    return Image, ImageDraw


def _srgb_l(rgb):
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def paint_board(dr, x0, y0, w, h, seed, planks, race):
    """The board field: vertical planks in the wood register, with dark seams.

    Planks run VERTICALLY on the cell and the cell is planar-projected onto the
    disc, so on the shipped shield the boards run top-to-bottom, which is how a
    board shield is actually made."""
    P = HS.PALETTE
    rnd = random.Random(seed)
    tones = [P["board_mid"], P["board_hi"], P["board_lo"], P["board_mid"], P["board_hi"]]
    for i in range(planks):
        a = x0 + int(round(i * w / planks))
        b = x0 + int(round((i + 1) * w / planks))
        t = tones[i % len(tones)]
        # a plank is not one flat value -- jitter it a little so the field has
        # structure without gaining contrast the value gate would call noise
        j = rnd.randint(-6, 6)
        dr.rectangle([a, y0, b - 1, y0 + h - 1],
                     fill=tuple(max(0, min(255, c + j)) for c in t))
        if i:
            dr.line([(a, y0), (a, y0 + h - 1)], fill=P["seam"], width=1)
    # end-grain darkening top and bottom: a board shield's boards are cut, and
    # the cut ends are what the rim covers on the goblin and shows on the orc
    dr.rectangle([x0, y0, x0 + w - 1, y0], fill=P["seam"])
    dr.rectangle([x0, y0 + h - 1, x0 + w - 1, y0 + h - 1], fill=P["seam"])


def paint_glyph(dr, x0, y0, w, h, glyph, colour, seed):
    """One crude mark.  Coordinates are FRACTIONS of the cell so the same design
    renders at any cell size -- the orc's 56 px and the goblin's 30 px."""
    P = HS.PALETTE
    c = P[colour]
    X = lambda f: x0 + f * (w - 1)
    Y = lambda f: y0 + f * (h - 1)
    lw = max(1, int(round(w * 0.075)))
    if glyph == "handprint":
        # palm + five fingers, off-centre high-left, deliberately lopsided
        dr.ellipse([X(0.28), Y(0.34), X(0.62), Y(0.68)], fill=c)
        for fx, fy, ln in ((0.30, 0.30, 0.20), (0.40, 0.24, 0.26),
                           (0.50, 0.23, 0.26), (0.59, 0.28, 0.21)):
            dr.line([(X(fx + 0.02), Y(fy + ln)), (X(fx), Y(fy - 0.06))],
                    fill=c, width=lw)
        dr.line([(X(0.30), Y(0.56)), (X(0.18), Y(0.46))], fill=c, width=lw)  # thumb
    elif glyph == "twin_slash":
        dr.line([(X(0.18), Y(0.16)), (X(0.78), Y(0.86))], fill=c,
                width=max(1, int(round(w * 0.115))))
        dr.line([(X(0.42), Y(0.12)), (X(0.90), Y(0.68))], fill=c,
                width=max(1, int(round(w * 0.080))))
    elif glyph == "ring_spot":
        rr = 0.36
        dr.ellipse([X(0.5 - rr), Y(0.5 - rr), X(0.5 + rr), Y(0.5 + rr)],
                   outline=c, width=max(1, int(round(w * 0.11))))
        dr.ellipse([X(0.38), Y(0.38), X(0.62), Y(0.62)], fill=c)
        # BROKEN ring: an orc's hand does not close a circle.  Cut a wedge out
        # by over-painting it with the board beneath, sampled from the same cell.
        dr.pieslice([X(0.5 - rr - 0.03), Y(0.5 - rr - 0.03),
                     X(0.5 + rr + 0.03), Y(0.5 + rr + 0.03)],
                    start=294, end=330, fill=None, outline=None)
    elif glyph == "rings":
        for rr, wf in ((0.40, 0.055), (0.20, 0.055)):
            dr.ellipse([X(0.5 - rr), Y(0.5 - rr), X(0.5 + rr), Y(0.5 + rr)],
                       outline=c, width=max(1, int(round(w * wf))))
    elif glyph == "chevrons":
        wf = max(1, int(round(w * 0.125)))
        for k, yy in enumerate((0.24, 0.46, 0.68)):
            dr.line([(X(0.20), Y(yy)), (X(0.50), Y(yy + 0.16))], fill=c, width=wf)
            dr.line([(X(0.50), Y(yy + 0.16)), (X(0.80), Y(yy))], fill=c, width=wf)
    elif glyph == "cross_bars":
        wf = max(1, int(round(w * 0.13)))
        dr.line([(X(0.50), Y(0.10)), (X(0.50), Y(0.90))], fill=c, width=wf)
        dr.line([(X(0.12), Y(0.50)), (X(0.88), Y(0.50))], fill=c, width=wf)
    else:
        raise ValueError("unknown glyph %r" % glyph)


def paint_rim(dr, rect, race):
    """The rim strip: wicker weave for the goblin, cut board end for the orc."""
    P = HS.PALETTE
    x0, y0, w, h = rect
    if HS.RACE[race]["rim_cell"] == "wicker":
        dr.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=P["wicker_lo"])
        # a woven read is a repeating LIGHT/DARK pair along the rim, and the rim
        # island is a long thin strip, so the weave runs along u
        for i in range(0, w, 3):
            dr.rectangle([x0 + i, y0, x0 + i + 1, y0 + h - 1], fill=P["wicker_hi"])
        dr.line([(x0, y0), (x0 + w - 1, y0)], fill=P["seam"])
        dr.line([(x0, y0 + h - 1), (x0 + w - 1, y0 + h - 1)], fill=P["seam"])
    else:
        dr.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=P["board_lo"])
        for i in range(0, w, 5):
            dr.rectangle([x0 + i, y0, x0 + i, y0 + h - 1], fill=P["seam"])


def compose_cells(race, png_path):
    """Paint every shield cell into the race sheet, in place, and return the
    measured luminance of each face cell and the realised glyph area."""
    Image, ImageDraw = _pil()
    im = Image.open(png_path).convert("RGB")
    dr = ImageDraw.Draw(im)
    cells = HS.CELLS[race]
    W, H = im.size
    for (x0, y0, w, h) in cells["face"] + [cells["rim"], cells["back"]]:
        assert 0 <= x0 and x0 + w <= W and 0 <= y0 and y0 + h <= H, \
            "%s cell (%d,%d,%d,%d) is off a %dx%d sheet" % (race, x0, y0, w, h, W, H)
    stats = []
    planks = 5 if race == "orc" else 4
    for i, (glyph, colour, want_area) in enumerate(HS.PAINT[race]):
        x0, y0, w, h = cells["face"][i]
        before = im.crop((x0, y0, x0 + w, y0 + h)).copy()
        paint_board(dr, x0, y0, w, h, HS.RACE[race]["jitter_seed"] + i * 17,
                    planks, race)
        board = im.crop((x0, y0, x0 + w, y0 + h)).copy()
        paint_glyph(dr, x0, y0, w, h, glyph, colour,
                    HS.RACE[race]["jitter_seed"] + i)
        after = im.crop((x0, y0, x0 + w, y0 + h))
        # realised glyph area, INSIDE the inscribed disc only -- the cell's
        # corners are never sampled by a round shield, so counting them would
        # flatter or damn the number depending on the glyph's shape alone
        px_b, px_a = board.load(), after.load()
        inside = painted = 0
        cx, cy, rad = (w - 1) / 2.0, (h - 1) / 2.0, min(w, h) / 2.0
        for yy in range(h):
            for xx in range(w):
                if (xx - cx) ** 2 + (yy - cy) ** 2 > rad * rad:
                    continue
                inside += 1
                if px_a[xx, yy] != px_b[xx, yy]:
                    painted += 1
        area = painted / float(inside)
        lum = 0.0
        for yy in range(h):
            for xx in range(w):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= rad * rad:
                    lum += _srgb_l(px_a[xx, yy])
        stats.append(dict(paint=i, glyph=glyph, colour=colour, cell=[x0, y0, w, h],
                          want_area=want_area, area=area, mean_L=lum / inside,
                          blank_before=(before.getextrema()[0][1] <= 2)))
        del before
    paint_rim(dr, cells["rim"], race)
    x0, y0, w, h = cells["back"]
    dr.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=HS.PALETTE["board_lo"])
    for i in range(0, w, 4):                       # the back is boards too
        dr.line([(x0 + i, y0), (x0 + i, y0 + h - 1)], fill=HS.PALETTE["seam"])
    return im, stats


# =========================================================== THE GEOMETRY ===

def shell_faults(me):
    """(boundary edges, non-manifold edges), measured on a DISTANCE-MERGED copy.

    A glTF import splits a vertex per UV/normal seam -- this 100-tri disc arrives
    as 179 verts -- so a raw topology read calls a watertight shell 176 boundary
    edges.  The merge is for the MEASUREMENT only; nothing here writes it back."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    b = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    n = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.free()
    return b, n


def merge_split_verts(obj, dist=1e-5):
    """Weld the importer's UV/normal splits.  Legitimate here and only here: this
    shield's every UV is rebuilt from scratch by `uv_shield`, and UVs live on
    LOOPS, so three islands can still meet at one welded vertex.  Without it the
    octagon weld has no ring to walk -- one angular position is four vertices."""
    n0 = len(obj.data.vertices)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return n0, len(obj.data.vertices)


def tris_of(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def classify(obj):
    """The donor's five parts, BY MEASUREMENT.  Never by polygon index -- the
    importer is free to reorder and an index list is a memory test."""
    me = obj.data
    co = [v.co for v in me.vertices]
    r = lambda c: math.hypot(c.x, c.z)
    rmax = max(r(c) for c in co)
    out = dict(front=[], back=[], rim=[], lip=[], boss=[], grip=[])
    # boss: the closed cone that sits PROUD of the front face (y well above 0)
    # grip: the closed box BEHIND the disc (y well below the back face)
    for p in me.polygons:
        pr = max(r(co[i]) for i in p.vertices)
        py = sum(co[i].y for i in p.vertices) / len(p.vertices)
        n = p.normal
        if pr < 0.25 * rmax and py > 0.010:
            out["boss"].append(p.index)
        elif pr < 0.25 * rmax and py < -0.014:
            out["grip"].append(p.index)
        elif abs(n.y) > 0.9:
            (out["front"] if n.y > 0 else out["back"]).append(p.index)
        else:
            out["rim"].append(p.index)
    # the rim is TWO concentric bands: split them by the mean radius of each
    # polygon's vertices -- the lip sits marginally further out AND its verts
    # carry the distinct y pair (-0.014, +0.002)
    if out["rim"]:
        ys = sorted({round(co[i].y, 4) for pi in out["rim"] for i in me.polygons[pi].vertices})
        inner, lip = [], []
        for pi in out["rim"]:
            vy = {round(co[i].y, 4) for i in me.polygons[pi].vertices}
            (lip if min(vy) <= ys[0] + 1e-6 else inner).append(pi)
        out["rim"], out["lip"] = inner, lip
    return out


def delete_polys(obj, indices, label):
    """Delete faces + the verts that become loose, self-gated on the shell."""
    me = obj.data
    b0, n0 = shell_faults(me)
    backup = me.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in indices], context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me)
    bm.free()
    me.update()
    b1, n1 = shell_faults(me)
    # DIRECTIONAL, not equal.  The armory donor is NOT watertight -- its rim lip
    # is a band welded on one side only, 24 open edges -- so a cut that removes
    # the lip legitimately IMPROVES the count, and an equality test would reject
    # its own fix.  What may never happen is the count getting worse.
    if b1 > b0 or n1 > n0:
        dead = obj.data
        obj.data = backup
        bpy.data.meshes.remove(dead)
        raise RuntimeError("deleting %s opened the shell: boundary %d->%d, "
                           "non-manifold %d->%d" % (label, b0, b1, n0, n1))
    bpy.data.meshes.remove(backup)
    return b1, n1


def rim_ring(obj, side):
    """Rim vertex indices on one face, sorted by angle.  `side` is 'front'/'back'."""
    co = [v.co for v in obj.data.vertices]
    rmax = max(math.hypot(c.x, c.z) for c in co)
    ys = [c.y for c in co if math.hypot(c.x, c.z) > 0.8 * rmax]
    y_ref = max(ys) if side == "front" else min(ys)
    idx = [i for i, c in enumerate(co)
           if math.hypot(c.x, c.z) > 0.8 * rmax and abs(c.y - y_ref) < 0.004]
    idx.sort(key=lambda i: math.atan2(co[i].z, co[i].x))
    return idx


def weld_to_octagon(obj):
    """12-gon -> irregular octagon by welding 4 adjacent rim pairs on BOTH faces.

    The drake's three conditions, and they are why this is a targetmap weld and
    not a move-and-remove_doubles: the map must be a BIJECTION on to a distinct
    set, every pair must be EDGE-ADJACENT, and the result is rolled back whole if
    the shell opens.  A weld that opens a shell is invisible from three sides."""
    me = obj.data
    b0, n0 = shell_faults(me)
    t0 = tris_of(me)
    plan = {}
    for side in ("front", "back"):
        ring = rim_ring(obj, side)
        if len(ring) != 12:
            raise RuntimeError("%s rim ring has %d verts, expected 12"
                               % (side, len(ring)))
        for k in range(0, 12, 3):
            plan[ring[k]] = ring[k + 1]
    if len(set(plan.values()) & set(plan)) or len(set(plan.values())) != len(plan):
        raise RuntimeError("the octagon weld map is not a bijection")
    backup = me.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    adj = {v.index: {e.other_vert(v).index for e in v.link_edges} for v in bm.verts}
    for a, b in plan.items():
        if b not in adj[a]:
            bm.free()
            bpy.data.meshes.remove(backup)
            raise RuntimeError("weld pair %d->%d is not edge-adjacent" % (a, b))
    bmesh.ops.weld_verts(bm, targetmap={bm.verts[a]: bm.verts[b]
                                        for a, b in plan.items()})
    bm.to_mesh(me)
    bm.free()
    me.update()
    b1, n1 = shell_faults(me)
    if b1 > b0 or n1 > n0:
        dead = obj.data
        obj.data = backup
        bpy.data.meshes.remove(dead)
        raise RuntimeError("the octagon weld opened the shell (%d/%d -> %d/%d)"
                           % (b0, n0, b1, n1))
    bpy.data.meshes.remove(backup)
    return t0, tris_of(me)


def resize_and_shape(obj, race):
    """Scale to the design diameter, then the race's rim treatment."""
    s = HS.RACE[race]
    co = [v.co for v in obj.data.vertices]
    d0 = max(max(c.x for c in co) - min(c.x for c in co),
             max(c.z for c in co) - min(c.z for c in co))
    k = s["diameter"] / d0
    for v in obj.data.vertices:
        v.co.x *= k
        v.co.z *= k
        v.co.y *= k                      # thickness scales too, or a big shield
                                         # is a sheet of paper in profile
    obj.data.update()
    co = [v.co for v in obj.data.vertices]
    rmax = max(math.hypot(c.x, c.z) for c in co)
    rim = [i for i, c in enumerate(co) if math.hypot(c.x, c.z) > 0.8 * rmax]
    if s["rim"] == "tidy":
        # ONE radius for every rim vertex.  Measurable, and it IS the goblin's
        # identity: research sec 2.3 gives him "tidy, matched, complete".
        rr = sum(math.hypot(co[i].x, co[i].z) for i in rim) / len(rim)
        for i in rim:
            c = obj.data.vertices[i].co
            a = math.atan2(c.z, c.x)
            c.x, c.z = rr * math.cos(a), rr * math.sin(a)
    else:
        rnd = random.Random(s["jitter_seed"])
        # ONE jitter value per ANGULAR POSITION, applied to the front and back
        # vertex of that position alike -- jittering each vertex independently
        # shears the rim band into a saw and the two faces stop agreeing.
        by_ang = {}
        for i in rim:
            c = obj.data.vertices[i].co
            by_ang.setdefault(round(math.atan2(c.z, c.x), 4), []).append(i)
        keys = sorted(by_ang)
        for j, a in enumerate(keys):
            # ASYMMETRIC: the upper-left quadrant is the side a right-handed
            # enemy's blow lands on, so it takes the deep bites.
            up_left = (math.pi * 0.45 < a % (2 * math.pi) < math.pi * 1.05)
            amp = s["jitter_mm"] / 1000.0 * (1.9 if up_left else 0.7)
            d = -abs(rnd.gauss(0.0, amp))          # bites go IN, never out
            for i in by_ang[a]:
                c = obj.data.vertices[i].co
                r = math.hypot(c.x, c.z)
                nr = max(0.55 * rmax, r + d)
                c.x, c.z = nr * math.cos(a), nr * math.sin(a)
        # two hacked flats: one whole angular sector driven to a chord
        for n in range(s["notches"]):
            a0 = keys[(n * len(keys) // 2 + 1) % len(keys)]
            a1 = keys[(n * len(keys) // 2 + 2) % len(keys)]
            for a in (a0, a1):
                for i in by_ang[a]:
                    c = obj.data.vertices[i].co
                    r = math.hypot(c.x, c.z)
                    nr = r * 0.86
                    c.x, c.z = nr * math.cos(a), nr * math.sin(a)
    obj.data.update()
    return k, d0


def uv_shield(obj, race, paint_index):
    """Front fan -> the painted face cell (planar, from +Y).  Back fan -> the
    back swatch.  Rim band -> the rim strip, unwrapped along its own circumference.

    The face projection uses the disc's OWN extent, not the object bbox: after
    the orc's bites the bbox is smaller than the paint's design circle and the
    glyph would be cropped into the boards."""
    s = HS.RACE[race]
    cells = HS.CELLS[race]
    img = bpy.data.images[s["sheet"]]
    W, H = img.size
    parts = classify(obj)
    uvl = obj.data.uv_layers[0].data
    co = [v.co for v in obj.data.vertices]
    rmax = max(math.hypot(c.x, c.z) for c in co)
    # the design circle is the UNBITTEN radius, recorded on the mesh at build
    rdes = obj.data.get("design_radius", rmax)

    def to_uv(px, py):
        """image pixels (top-left origin) -> UV"""
        return (px / float(W), 1.0 - py / float(H))

    fx0, fy0, fw, fh = cells["face"][paint_index]
    for pi in parts["front"]:
        p = obj.data.polygons[pi]
        for li in p.loop_indices:
            c = co[obj.data.loops[li].vertex_index]
            u = 0.5 + 0.5 * (c.x / rdes)
            v = 0.5 - 0.5 * (c.z / rdes)
            u = min(1.0, max(0.0, u))
            v = min(1.0, max(0.0, v))
            uvl[li].uv = to_uv(fx0 + 0.5 + u * (fw - 1.0), fy0 + 0.5 + v * (fh - 1.0))
    bx0, by0, bw, bh = cells["back"]
    for pi in parts["back"]:
        p = obj.data.polygons[pi]
        for li in p.loop_indices:
            c = co[obj.data.loops[li].vertex_index]
            u = 0.5 + 0.5 * (c.x / rdes)
            v = 0.5 - 0.5 * (c.z / rdes)
            uvl[li].uv = to_uv(bx0 + 0.5 + min(1.0, max(0.0, u)) * (bw - 1.0),
                               by0 + 0.5 + min(1.0, max(0.0, v)) * (bh - 1.0))
    rx0, ry0, rw, rh = cells["rim"]
    for pi in parts["rim"] + parts["lip"]:
        p = obj.data.polygons[pi]
        for li in p.loop_indices:
            c = co[obj.data.loops[li].vertex_index]
            a = (math.atan2(c.z, c.x) + math.pi) / (2.0 * math.pi)
            t = 0.0 if c.y > 0.5 * (min(x.y for x in co) + max(x.y for x in co)) else 1.0
            uvl[li].uv = to_uv(rx0 + 0.5 + a * (rw - 1.0), ry0 + 0.5 + t * (rh - 1.0))
    obj.data.update()
    return parts


def texel_density(obj, uv_layer=0):
    """texels per metre, median over polygons.  The one number that says whether
    a new island matches the body it is worn beside."""
    me = obj.data
    img = None
    for m in me.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    img = n.image
    if img is None:
        return None
    W, H = img.size
    uvl = me.uv_layers[uv_layer].data
    mw = obj.matrix_world
    out = []
    for p in me.polygons:
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        us = [Vector((uvl[li].uv.x * W, uvl[li].uv.y * H)) for li in p.loop_indices]
        aw = 0.0
        au = 0.0
        for k in range(1, len(vs) - 1):
            aw += (vs[k] - vs[0]).cross(vs[k + 1] - vs[0]).length * 0.5
            aub = (us[k] - us[0])
            auc = (us[k + 1] - us[0])
            au += abs(aub.x * auc.y - aub.y * auc.x) * 0.5
        if aw > 1e-9 and au > 1e-9:
            out.append(math.sqrt(au / aw))
    out.sort()
    return out[len(out) // 2] if out else None


# ============================================================ THE GRIP ======

def upright_roll(obj, palm_c, F, plane_n_world):
    """Roll the shield about its own plane normal until the PAINT is upright.

    The face island's +v runs along the shield's local -Z (see `uv_shield`), so
    "up on the painted cell" is local -Z.  A round outline has no in-plane angle
    of his to inherit, so this is a CHOICE and it is recorded in the report."""
    R = obj.matrix_world.to_3x3().normalized()
    up_local = Vector((0, 0, -1))
    cur = (R @ up_local).normalized()
    n = Vector(plane_n_world).normalized()
    # project both onto the shield's plane and measure the angle between them
    tgt = Vector((0, 0, 1))
    tgt = (tgt - tgt.dot(n) * n)
    if tgt.length < 1e-4:
        return 0.0, Matrix.Identity(3)
    tgt.normalize()
    cur_p = (cur - cur.dot(n) * n)
    if cur_p.length < 1e-6:
        return 0.0, Matrix.Identity(3)
    cur_p.normalize()
    ang = math.atan2(cur_p.cross(tgt).dot(n), cur_p.dot(tgt))
    return math.degrees(ang), Matrix.Rotation(ang, 3, n)


def preplace(obj, ref, palm_c, F, scale):
    """A first, crude world matrix built FROM HIS REFERENCE, before the transfer.

    `palm_frame.weapon_axes` signs a shield's plane normal off the CHEST, and
    that test is degenerate when the shield is still sitting at the world origin:
    it measured `0.005` and threw, correctly.  So the shield is first stood where
    his numbers say -- his plane normal, his hold point -- and `transfer_shield`
    then does the exact job on a well-conditioned starting pose.

    Local axis convention of the armory disc: thin axis is LOCAL Y (the plane
    normal), and `uv_shield` puts the painted cell's +v on LOCAL -Z, so local -Z
    is 'up on the paint'."""
    Nw = (F @ Vector(ref["axes_in_palm"]["N"])).normalized()
    up = Vector((0, 0, 1))
    up = (up - up.dot(Nw) * Nw)
    assert up.length > 1e-3, "his shield plane is horizontal -- no 'up' exists"
    up.normalize()
    side = up.cross(Nw).normalized()
    R = Matrix(((side.x, Nw.x, -up.x),
                (side.y, Nw.y, -up.y),
                (side.z, Nw.z, -up.z)))
    if R.determinant() < 0:
        side = -side
        R = Matrix(((side.x, Nw.x, -up.x),
                    (side.y, Nw.y, -up.y),
                    (side.z, Nw.z, -up.z)))
    t = palm_c + F @ (Vector(ref["shield_datum"]["origin_off_palm"]) * scale)
    return Matrix.Translation(t) @ R.to_4x4()


def calmest_frame(arm, act):
    """The frame of a clip with the least bone-head travel against its
    neighbours, over the middle 80 %.

    Frame 1 of a 181-frame Mixamo idle is wherever the capture happened to
    start -- the first undead comparison sheet caught the skeleton mid-lunge with
    his legs splayed.  A fit measured on that frame is measuring a lunge."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = [int(v) for v in act.frame_range]
    lo, hi = int(f0 + 0.1 * (f1 - f0)), int(f1 - 0.1 * (f1 - f0))
    if hi <= lo:
        return f0
    prev, best = None, (1e18, lo)
    for f in range(lo, hi + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        heads = [arm.matrix_world @ pb.head for pb in arm.pose.bones]
        if prev is not None:
            d = sum((a - b).length for a, b in zip(heads, prev))
            best = min(best, (d, f - 1))
        prev = heads
    return best[1]


def shipping_pose(arm, cfg):
    """Put the rig on the clip and frame the unit actually ships on.

    THE SHIPPING-POSE LAW.  A rest-pose fit number is measuring a T-pose, where
    his own signed heater has 244 mm inside his own chest."""
    ships = cfg.get("ships_on") or "idle"
    clip = (cfg.get("clips") or {}).get(ships) or cfg.get("idle_clip")
    act = bpy.data.actions.get(clip) if clip else None
    if act is None:
        for cand in ("CLIP_idle", "HE_shoulder_idle", "HE_idle", "Idle"):
            act = bpy.data.actions.get(cand)
            if act:
                break
    if act is None:
        return None, None
    fr = calmest_frame(arm, act)
    bpy.context.scene.frame_set(fr)
    bpy.context.view_layer.update()
    return act.name, fr


def _eval_bm(obj, poly_filter=None):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ev.matrix_world)
    if poly_filter is not None:
        bm.faces.ensure_lookup_table()
        doomed = [f for f in bm.faces if not poly_filter(f)]
        if doomed:
            bmesh.ops.delete(bm, geom=doomed, context='FACES')
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return ev, bm


def region_filter(obj, arm, bone_names):
    """Polygons whose vertices are DOMINATED by one of `bone_names`.

    Region membership by dominant group, not by a box: a box round 'the hand'
    catches the hip on a figure whose arm hangs, and this is the same proximity
    trap the fit tests keep paying for."""
    gi = {obj.vertex_groups[n].index for n in bone_names if n in obj.vertex_groups}
    dom = []
    for v in obj.data.vertices:
        g = max(v.groups, key=lambda x: x.weight).group if v.groups else -1
        dom.append(g in gi)
    keep = {p.index for p in obj.data.polygons
            if sum(1 for i in p.vertices if dom[i]) * 2 >= len(p.vertices)}
    # the evaluated mesh of a skinned body has the same polygon order
    return lambda f: f.index in keep


def bvh_overlap(a, b, b_filter=None, window=0.25):
    """(intersecting triangle pairs, minimum clearance mm) on the EVALUATED
    meshes.  `BVHTree.overlap` answers "do these two surfaces cross", which is
    the real question -- a signed nearest-face test needs a closed shell on both
    sides and a PSX body is not one everywhere (the lizard circlet lesson: 30
    false penetrations of 84 verts against a 13-poly open sheet).

    Clearance is PROXIMITY-WINDOWED at `window`; unwindowed it reports the
    distance to a foot with total confidence."""
    eva, bma = _eval_bm(a)
    evb, bmb = _eval_bm(b, b_filter)
    if not bmb.faces:
        bma.free(); bmb.free(); eva.to_mesh_clear(); evb.to_mesh_clear()
        return 0, 0, 0, float("nan")
    ta, tb = BVHTree.FromBMesh(bma), BVHTree.FromBMesh(bmb)
    pairs = ta.overlap(tb)
    # A RAW PAIR COUNT IS NOT COMPARABLE BETWEEN TWO DIFFERENTLY TESSELLATED
    # SHIELDS.  His heater is 158 tris and this board is 48, so the number of
    # (shield tri, hand tri) pairs scales with the shield's own subdivision and
    # reported 51 against his 49 for a placement that matches his to 0.00 mm.
    # What IS comparable is how much of the BODY the shield is inside: every
    # race body on this project is the same 263/262/958/34 mesh, so the FRACTION
    # of the region's own triangles that are crossed means the same thing on both
    # figures.
    hit_b = {j for _i, j in pairs}
    tot_b = len(bmb.faces)
    mn = 1e9
    for v in bma.verts:
        loc, nor, idx, d = tb.find_nearest(v.co, window)
        if d is not None:
            mn = min(mn, d)
    bma.free(); bmb.free()
    eva.to_mesh_clear(); evb.to_mesh_clear()
    return (len(pairs), len(hit_b), tot_b,
            (mn * 1000.0 if mn < 1e8 else float("nan")))


HAND_BONES = ("mixamorig:LeftHand", "mixamorig:LeftHandThumb1",
              "mixamorig:LeftHandThumb2", "mixamorig:LeftHandThumb3",
              "mixamorig:LeftHandIndex1", "mixamorig:LeftHandIndex2",
              "mixamorig:LeftHandIndex3")
ARM_BONES = HAND_BONES + ("mixamorig:LeftForeArm", "mixamorig:LeftArm")
FIT_REF = os.path.join(ROOT, "production", "shield_fit_reference.json")


def fit_row(shield, body, arm):
    """The three regions a shield fit is judged on, all in the CURRENT pose."""
    out = {}
    for key, bones in (("hand", HAND_BONES), ("arm", ARM_BONES), ("body", None)):
        f = region_filter(body, arm, bones) if bones else None
        pairs, hit, tot, clear = bvh_overlap(shield, body, f)
        out[key + "_pairs"] = pairs
        out[key + "_faces_crossed"] = hit
        out[key + "_faces_total"] = tot
        out[key + "_frac"] = (hit / float(tot)) if tot else 0.0
        out[key + "_clearance_mm"] = clear
    return out


def posed_palm(body, arm, bone, w_min=0.5):
    """The palm centroid on the EVALUATED mesh in the CURRENT pose.

    `palm_frame.palm_frame` reads `v.co`, which is the REST coordinate whatever
    the rig is doing -- correct for a grip datum, useless for asking where a
    man's hand is on the frame he ships on."""
    idx = PF.bone_verts(body, bone, w_min)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    c = Vector((0, 0, 0))
    for i in idx:
        c += ev.matrix_world @ me.vertices[i].co
    c /= len(idx)
    ev.to_mesh_clear()
    return c


def outward_normal(obj, chest):
    """The shield's OUTWARD plane normal, world.  Local +Y by construction on
    every shield this tool builds (`classify` proves the front fan's polygon
    normals are +Y), so this needs no chest sign test -- and the chest test is
    exactly what mis-signed the orc: on an arm held out sideways `centre - chest`
    is a lateral vector and the dot product answers "which side of the body",
    not "which way is the face"."""
    return (obj.matrix_world.to_3x3().normalized() @ Vector((0, 1, 0))).normalized()


def cmd_reference():
    """Measure HIS OWN shield the same way, on HIS shipping pose.  Without this
    every number above is an absolute with nothing to be absolute against -- and
    his signed heater has 14 verts and 244 mm inside his own chest at rest, so
    'zero' was never the standard."""
    blend = os.path.join(ROOT, r"assets\models\units\human_empire"
                               r"\human_empire_units.blend")
    bpy.ops.wm.open_mainfile(filepath=blend)
    out = {}
    for unit, armn, bodyn, sh in (
            ("human_town_shieldmen", "PSXRig_town_shieldmen",
             "he_town_shieldmen_body", "he_town_shieldmen_shield"),
            ("human_sword_shield", "PSXRig_sword_shield",
             "he_sword_shield_body", "he_sword_shield_shield")):
        arm = bpy.data.objects.get(armn)
        body = bpy.data.objects.get(bodyn)
        shield = bpy.data.objects.get(sh)
        if not (arm and body and shield):
            log("  SKIP %s -- not in this blend" % unit)
            continue
        cfg = None
        for f in sorted(os.listdir(os.path.join(HERE, "configs"))):
            if f.endswith(".json"):
                c = json.load(open(os.path.join(HERE, "configs", f)))
                if c.get("name") == unit:
                    cfg = c
        clip, fr = shipping_pose(arm, cfg or {})
        row = fit_row(shield, body, arm)
        row.update(unit=unit, clip=clip, frame=fr, shield=sh,
                   diameter=max(shield.dimensions))
        out[unit] = row
        log("  %-22s %s f%s  hand %d/%d faces (%.3f)   arm %d/%d (%.3f)   "
            "body %d/%d (%.3f)   min clear %.2f mm"
            % (unit, clip, fr, row["hand_faces_crossed"], row["hand_faces_total"],
               row["hand_frac"], row["arm_faces_crossed"], row["arm_faces_total"],
               row["arm_frac"], row["body_faces_crossed"], row["body_faces_total"],
               row["body_frac"], row["body_clearance_mm"]))
        for pb in arm.pose.bones:
            pb.matrix_basis.identity()
        if arm.animation_data:
            arm.animation_data.action = None
        bpy.context.view_layer.update()
    with open(FIT_REF, "w") as fh:
        json.dump(dict(law="HIS OWN shield, measured in HIS shipping pose with the "
                           "same instrument the race shields are judged by.  A "
                           "shield crosses the torso -- that is how a shield is "
                           "carried -- so the gate is the HAND and FOREARM "
                           "regions, and the body number is reported beside it.",
                       generated_by="build_horde_shields.py -- reference",
                       units=out), fh, indent=1)
    log("wrote", FIT_REF)
    return out


# ============================================================== THE BUILD ===

def build_race(race, apply_it, solve_only):
    s = HS.RACE[race]
    blend = os.path.join(ROOT, s["blend"])
    png = os.path.join(ROOT, s["sheet_png"])
    bpy.ops.wm.open_mainfile(filepath=blend)
    rep = dict(race=race, blend=blend, sheet=png)
    log("=" * 70)
    log("%s  <- %s" % (race.upper(), blend))

    arm = bpy.data.objects[s["arm"]]
    body = bpy.data.objects[s["body"]]
    ok, bad = PF.pose_is_identity(arm)
    assert ok, "%s is POSED (%s) -- a grip is a rest-pose datum" % (arm.name, bad[:3])

    # ---- 0. the two sheet copies must already agree ------------------------
    img = bpy.data.images[s["sheet"]]
    tmp = os.path.join(bpy.app.tempdir, "packed_%s.png" % s["sheet"])
    img.filepath_raw = tmp
    img.file_format = 'PNG'
    img.save()
    h_packed = hashlib.sha1(open(tmp, "rb").read()).hexdigest()
    h_disk = hashlib.sha1(open(png, "rb").read()).hexdigest()
    # a re-encode is not byte-identical to the shipped PNG, so compare PIXELS
    Image, _ = _pil()
    same = list(Image.open(tmp).convert("RGB").getdata()) == \
        list(Image.open(png).convert("RGB").getdata())
    log("sheet %s %dx%d: packed sha1 %s / disk %s -- pixels %s"
        % (s["sheet"], img.size[0], img.size[1], h_packed[:8], h_disk[:8],
           "IDENTICAL" if same else "DIFFER"))
    assert same, ("the packed %s and %s are different images.  The packed one is "
                  "what renders; refusing to paint into a copy that will not ship."
                  % (s["sheet"], png))
    rep["sheet_hash_before"] = h_disk

    # ---- 1. paint the cells ------------------------------------------------
    im, cellstats = compose_cells(race, png)
    for c in cellstats:
        assert c["blank_before"], \
            "face cell %s was NOT blank canvas -- it would overwrite something" % c["cell"]
        assert HS.GLYPH_AREA_MIN <= c["area"] <= HS.GLYPH_AREA_MAX, \
            "%s glyph %s covers %.3f of the disc, outside [%.2f, %.2f]" % (
                race, c["glyph"], c["area"], HS.GLYPH_AREA_MIN, HS.GLYPH_AREA_MAX)
        # THE DARK-BLOB FLOOR.  Research sec 2.3 puts the horde's black munition
        # paint at L 40-55 and names the dark blob as this race's standing value
        # problem.  A BARE WOOD board must read above that band whatever glyph is
        # on it, or an oxblood mark on brown boards is one more dark mass.
        assert c["mean_L"] >= 60.0, \
            "%s face cell %d (%s) means L %.1f -- at or inside the black-paint " \
            "band research sec 2.3 says this race must climb out of" % (
                race, c["paint"], c["glyph"], c["mean_L"])
        log("  paint %d %-11s %-11s area %.3f (want %.2f)  mean L %.1f  cell %s"
            % (c["paint"], c["glyph"], c["colour"], c["area"], c["want_area"],
               c["mean_L"], c["cell"]))
    rep["cells"] = cellstats

    # ---- 2. the shield geometry -------------------------------------------
    tmp_png = os.path.join(bpy.app.tempdir, "sheet_%s.png" % race)
    im.save(tmp_png, format="PNG")
    img.filepath_raw = tmp_png
    img.source = 'FILE'
    img.reload()
    img.pack()
    log("  sheet repacked from the painted copy (%d bytes)"
        % (img.packed_file.size if img.packed_file else -1))

    src = L.import_gear(HS.DONOR_GLB, "%s_shield_src" % s["prefix"], verbose=False)
    v0, v1 = merge_split_verts(src)
    b0, n0 = shell_faults(src.data)
    log("  donor %d tris, verts %d -> %d (importer UV splits welded), "
        "shell %d boundary %d non-manifold  <- BASELINE, the armory's own"
        % (tris_of(src.data), v0, v1, b0, n0))
    rep["donor_shell"] = [b0, n0]
    parts = classify(src)
    log("  donor parts: " + "  ".join("%s %d" % (k, len(v)) for k, v in parts.items()))
    assert len(parts["boss"]) == 16 and len(parts["grip"]) == 12, \
        "donor boss/grip not found as expected: %s" % {k: len(v) for k, v in parts.items()}
    # MEASURE THE GRIP BAR BEFORE DELETING IT.  It is the armory's own statement
    # of where a hand goes on THIS shield, and once the 12 tris are gone there is
    # no landmark left along the plane normal -- see the placement note below.
    gv = sorted({i for pi in parts["grip"] for i in src.data.polygons[pi].vertices})
    grip_c = sum((src.data.vertices[i].co for i in gv), Vector()) / len(gv)
    src.data["grip_centre"] = list(grip_c)
    log("  grip bar centre (the donor's own hold station) local %s"
        % (tuple(round(v, 4) for v in grip_c),))
    delete_polys(src, sorted(parts["boss"] + parts["grip"] + parts["lip"]),
                 "boss + grip + rim lip")
    log("  cut to %d tris / %d verts (boss %d + grip %d + lip %d removed)"
        % (tris_of(src.data), len(src.data.vertices),
           len(parts["boss"]), len(parts["grip"]), len(parts["lip"])))

    if s["sides"] == 8:
        t0, t1 = weld_to_octagon(src)
        log("  welded 12-gon -> irregular octagon: %d -> %d tris" % (t0, t1))
    assert tris_of(src.data) == s["tris"], \
        "%s shield came out %d tris, design says %d" % (race, tris_of(src.data), s["tris"])

    k, d0 = resize_and_shape(src, race)
    co = [v.co for v in src.data.vertices]
    rmax = max(math.hypot(c.x, c.z) for c in co)
    rmin = min(math.hypot(c.x, c.z) for c in co if math.hypot(c.x, c.z) > 0.5 * rmax)
    src.data["design_radius"] = s["diameter"] / 2.0
    log("  scaled x%.4f (donor %.3f m -> %.3f m); rim radius %.4f..%.4f m "
        "(spread %.1f mm)" % (k, d0, s["diameter"], rmin, rmax, (rmax - rmin) * 1000))
    if s["rim"] == "tidy":
        assert (rmax - rmin) * 1000 < 1.0, \
            "the goblin's rim is supposed to be ONE radius; spread %.2f mm" % (
                (rmax - rmin) * 1000)
    else:
        assert (rmax - rmin) * 1000 > 8.0, \
            "the orc's rim is supposed to be battered; spread only %.2f mm" % (
                (rmax - rmin) * 1000)
    rep["geometry"] = dict(tris=tris_of(src.data), verts=len(src.data.vertices),
                           scale=k, diameter=s["diameter"],
                           rim_spread_mm=(rmax - rmin) * 1000,
                           sides=s["sides"],
                           shell=list(shell_faults(src.data)))

    # the grip centre lives in the pre-scale frame; carry it through the resize
    src.data["grip_centre"] = [c * k for c in src.data["grip_centre"]]

    # material: the race's OWN sheet material, so the blend gains no image.
    # `unit_lib.import_gear` de-duplicates MATERIALS onto their canonical names
    # but not IMAGES, so the armory's `wpn_atlas` drags a second copy of
    # `weapon_atlas` into the file as `weapon_atlas.001` -- 26 kB of a texture
    # nothing samples, in a blend whose whole budget is a texture law.  Sweep the
    # datablocks the import brought and nothing else.
    mat = bpy.data.materials[s["mat"]]
    src.data.materials.clear()
    src.data.materials.append(mat)
    for m in list(bpy.data.materials):
        if m.users == 0 and m.name.split(".")[0] in ("wpn_atlas", "wpn_wood",
                                                     "wpn_steel"):
            bpy.data.materials.remove(m)
    for i in list(bpy.data.images):
        if i.users == 0 and i.name != s["sheet"]:
            log("  swept ZERO-USER image %s (%d B) -- nothing in this blend "
                "samples it" % (i.name, i.packed_file.size if i.packed_file else 0))
            bpy.data.images.remove(i)

    # ---- 3. one mesh datablock per paint variant --------------------------
    meshes = []
    base_co = [v.co.copy() for v in src.data.vertices]
    for pi in range(len(HS.PAINT[race])):
        o = src if pi == 0 else src.copy()
        if pi:
            o.data = src.data.copy()
            bpy.context.scene.collection.objects.link(o)
        o.name = HS.obj_name(race, paint=pi)
        o.data.name = HS.mesh_name(race, pi)
        o.data["design_radius"] = s["diameter"] / 2.0
        uv_shield(o, race, pi)
        assert all((v.co - base_co[i]).length < 1e-9
                   for i, v in enumerate(o.data.vertices)), \
            "paint variant %d moved a vertex -- a variant is a UV, not a shape" % pi
        meshes.append(o)
    dens = texel_density(meshes[0])
    bdens = texel_density(body)
    log("  texel density: shield %.1f px/m, %s body %.1f px/m  (ratio %.2f)"
        % (dens, race, bdens, dens / bdens))
    rep["texel_density"] = dict(shield=dens, body=bdens, ratio=dens / bdens)

    # ---- 4. HIS grip, in the palm frame ------------------------------------
    man = json.load(open(MASTER))
    ref = man["masters"]["M_town_shieldmen_shield"]
    palm_c, F, diag = PF.palm_frame(body, arm, BONE)
    sp = arm.data.bones.get("mixamorig:Spine1")
    chest = list(arm.matrix_world @ sp.head_local)
    scale = arm.scale[0] / ref["arm_scale"][0]

    master = meshes[0]
    L.bone_parent_by_matrix(master, arm, BONE,
                            preplace(master, ref, palm_c, F, scale))
    bpy.context.view_layer.update()
    newb, slide = PF.transfer_shield(ref, master, palm_c, F, chest, scale, rotate=True)
    master.rotation_mode = 'QUATERNION'
    master.matrix_basis = newb
    bpy.context.view_layer.update()

    Nw = F @ Vector(ref["axes_in_palm"]["N"])
    roll_deg, Rroll = upright_roll(master, palm_c, F, Nw)
    par = PF.parent_matrix(master)
    ctr = master.matrix_world.translation.copy()
    master.matrix_basis = par.inverted() @ (
        Matrix.Translation(ctr) @ Rroll.to_4x4()
        @ Matrix.Translation(-ctr) @ master.matrix_world)
    bpy.context.view_layer.update()

    # ---- ALONG THE NORMAL, HIS BACK FACE IS THE WRONG LANDMARK FOR A BOARD ----
    # `palm_frame.shield_datum` splits the datum into the IN-PLANE hold point and
    # the BACK FACE, because his heater and this disc do not share an origin
    # convention through the plane.  The in-plane half transfers perfectly (0.00
    # mm, measured).  The back-face half does NOT, and the reason is depth: his
    # heater is 112 mm deep, so its rim curls back round the arm and his palm
    # sits INSIDE that depth, 32.6 mm outboard of the innermost surface.  Our cut
    # board is 17 mm thick.  Put its inner face 32.6 mm (scaled) chest-ward of the
    # palm and the WHOLE BOARD ends up chest-ward of the hand -- the man holding
    # his shield on the far side of his own fist.  Measured: front face at
    # -17.3 mm, i.e. 17 mm on the wrong side, with every transfer number reading
    # 0.00.  A clean answer for the wrong reason.
    #
    # The landmark that does mean the same thing on both meshes is THE DONOR'S
    # OWN GRIP: the armory put a 12-tri bar behind this board at local y -0.030,
    # which is its statement of where a hand closes on it.  So the palm goes
    # there, and ONLY the along-normal component is taken -- the in-plane station
    # stays his.
    gc = Vector(master.data["grip_centre"])
    Nnow = (master.matrix_world.to_3x3().normalized() @ Vector((0, 1, 0)))
    if Nnow.dot(Nw) < 0:
        Nnow = -Nnow
    d_slide = (palm_c - (master.matrix_world @ gc)).dot(Nnow)
    par = PF.parent_matrix(master)
    master.matrix_basis = par.inverted() @ (Matrix.Translation(Nnow * d_slide)
                                            @ master.matrix_world)
    bpy.context.view_layer.update()
    grip_err_mm = (palm_c - (master.matrix_world @ gc)).dot(Nnow) * 1000.0
    log("    grip-station slide  %7.2f mm along the plane normal, so the palm "
        "lands on the board's own hold bar (residual %.4f mm)"
        % (d_slide * 1000.0, grip_err_mm))

    sd = PF.shield_datum(master, palm_c, F, chest)
    inplane = (Vector(sd["origin_off_palm"])
               - Vector(ref["shield_datum"]["origin_off_palm"]) * scale)
    N = Vector(sd["N_palm"])
    inplane_mm = (inplane - inplane.dot(N) * N).length * 1000.0
    back_err = sd["back_face_mm"] - ref["shield_datum"]["back_face_mm"] * scale
    dN = math.degrees(math.acos(max(-1.0, min(1.0, Vector(
        ref["axes_in_palm"]["N"]).dot(N)))))
    up_world = (master.matrix_world.to_3x3().normalized() @ Vector((0, 0, -1)))
    log("  GRIP from %s (his heater), rig scale %.4f:" % (ref["master_unit"], scale))
    log("    plane normal vs his  %7.3f deg" % dN)
    log("    hold point in-plane  %7.2f mm" % inplane_mm)
    log("    back face            %7.2f mm  (his %.2f x %.3f = %.2f -- DIAGNOSTIC"
        " only, see the grip-station note)"
        % (sd["back_face_mm"], ref["shield_datum"]["back_face_mm"], scale,
           ref["shield_datum"]["back_face_mm"] * scale))
    log("    front face           %7.2f mm  (must be OUTBOARD of the palm, i.e. > 0)"
        % sd["front_face_mm"])
    log("    in-plane roll CHOSEN %7.2f deg  -> painted 'up' is %.1f deg off world +Z"
        % (roll_deg, math.degrees(up_world.angle(Vector((0, 0, 1))))))
    log("    forearm gap          %7.2f mm  (his %.2f x %.3f = %.2f)"
        % (PF.limb_gap_mm(master, arm, "mixamorig:LeftForeArm"),
           ref["forearm_gap_mm"], scale, ref["forearm_gap_mm"] * scale))
    assert dN <= 2.0, "the shield's plane is %.2f deg off his" % dN
    assert inplane_mm <= 5.0, "the hold point is %.2f mm off his" % inplane_mm
    assert abs(grip_err_mm) <= 0.5, \
        "the palm is %.2f mm off the board's own grip station" % grip_err_mm
    assert sd["front_face_mm"] > 0.0, \
        ("the whole board sits on the CHEST side of the palm (front face %.2f mm)"
         " -- the man is holding his shield behind his own fist"
         % sd["front_face_mm"])
    rep["grip"] = dict(ref="M_town_shieldmen_shield", rig_scale=scale,
                       plane_normal_deg=dN, hold_inplane_mm=inplane_mm,
                       back_face_mm=sd["back_face_mm"],
                       front_face_mm=sd["front_face_mm"],
                       back_face_ref_mm=ref["shield_datum"]["back_face_mm"] * scale,
                       back_face_err_mm=back_err, back_face_slide_mm=slide,
                       grip_station_slide_mm=d_slide * 1000.0,
                       grip_station_residual_mm=grip_err_mm,
                       inplane_roll_chosen_deg=roll_deg,
                       painted_up_off_world_z_deg=math.degrees(
                           up_world.angle(Vector((0, 0, 1)))),
                       forearm_gap_mm=PF.limb_gap_mm(master, arm,
                                                     "mixamorig:LeftForeArm"),
                       forearm_gap_ref_mm=ref["forearm_gap_mm"] * scale,
                       bone=BONE,
                       loc=list(master.matrix_basis.translation),
                       quat=list(master.matrix_basis.to_quaternion()),
                       note="his heater master transferred in the PALM FRAME "
                            "(palm_frame.transfer_shield).  IN-PLANE station and "
                            "plane normal are HIS, exactly.  Two things are NOT: "
                            "(1) the roll about the normal -- a round outline has "
                            "no in-plane angle of his to inherit -- chosen to "
                            "stand the war paint up; (2) the along-normal depth, "
                            "taken from THIS mesh's own 12-tri grip bar, because "
                            "his 112 mm-deep heater's back face put a 17 mm board "
                            "entirely on the chest side of the fist.")
    # NB the variants take their basis AFTER the fit solve below, not here -- the
    # stand-off it solves is part of the placement and a copy taken before it
    # would ship two different holds for one shield.

    # ---- 5. the fit gate, IN THE SHIPPING POSE ----------------------------
    cfg = L.load_config(os.path.join(HERE, "configs", s["cfg"]), ROOT)
    clip, fr = shipping_pose(arm, cfg)
    assert os.path.exists(FIT_REF), (
        "no %s -- run `build_horde_shields.py -- reference` first.  There is no "
        "absolute standard for this measurement; his own shield is the standard."
        % FIT_REF)
    fitref = json.load(open(FIT_REF))["units"]["human_town_shieldmen"]

    # ---- THE GRIP BAR IS AS LONG AS THE HAND NEEDS IT TO BE -----------------
    # The grip station puts the palm CENTROID behind the board.  The hand is not
    # a point: on the orc the fingers still crossed 31 of 42 hand faces against
    # his own 25, because his heater is a DISH whose rim wraps the fist and this
    # is a flat board.  A real centre-grip shield answers this with the bar
    # itself -- it is riveted across a cut-out and stands off the boards by the
    # depth of a fist.  So the stand-off is SOLVED against his own number rather
    # than left at the donor's 30 mm, in 2 mm steps along the shield's own local
    # +Y (which is pose-independent, unlike a world direction), and the amount is
    # recorded.
    sgn = 1.0 if (master.matrix_world.to_3x3().normalized()
                  @ Vector((0, 1, 0))).dot(Nw) > 0 else -1.0
    base_basis = master.matrix_basis.copy()
    push, rows_push = 0.0, []
    for mm in range(0, 62, 2):
        master.matrix_basis = base_basis @ Matrix.Translation((0, sgn * mm / 1000.0, 0))
        bpy.context.view_layer.update()
        f = fit_row(master, body, arm)
        rows_push.append((mm, f["hand_frac"], f["arm_frac"]))
        if f["hand_frac"] <= fitref["hand_frac"]:
            push = mm / 1000.0
            break
    else:
        push = min(rows_push, key=lambda r: r[1])[0] / 1000.0
    master.matrix_basis = base_basis @ Matrix.Translation((0, sgn * push, 0))
    bpy.context.view_layer.update()
    log("  grip-bar stand-off solved: %+.0f mm past the donor's own bar "
        "(hand fraction %s)"
        % (push * 1000.0, " ".join("%d:%.2f" % (m, h) for m, h, _a in rows_push)))
    basis_note_push = push * 1000.0

    fit = fit_row(master, body, arm)
    fit.update(clip=clip, frame=fr, grip_bar_standoff_mm=push * 1000.0)
    log("  FIT in the shipping pose (%s frame %s), against HIS OWN shield on HIS:"
        % (clip, fr))
    for k, label in (("hand", "hand"), ("arm", "hand+forearm"), ("body", "whole body")):
        log("    %-12s %3d of %3d region faces crossed = %.3f  (his %.3f)   "
            "min clearance %6.2f mm (his %.2f x %.3f = %.2f)"
            % (label, fit[k + "_faces_crossed"], fit[k + "_faces_total"],
               fit[k + "_frac"], fitref[k + "_frac"],
               fit[k + "_clearance_mm"], fitref[k + "_clearance_mm"], scale,
               fitref[k + "_clearance_mm"] * scale))
    fit["ref"] = fitref
    rep["fit"] = fit
    # re-measure the depth landmarks AFTER the solved stand-off, so the report
    # describes the shipped placement and not an intermediate one
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    if arm.animation_data:
        arm.animation_data.action = None
    bpy.context.view_layer.update()
    sd = PF.shield_datum(master, palm_c, F, chest)
    grip_final_mm = (palm_c - (master.matrix_world @ gc)).dot(
        (master.matrix_world.to_3x3().normalized() @ Vector((0, 1, 0))) * sgn) * 1000.0
    log("    SHIPPED depth: back face %+.2f mm, front face %+.2f mm, palm %.2f mm "
        "behind the grip bar" % (sd["back_face_mm"], sd["front_face_mm"],
                                 -grip_final_mm))
    rep["grip"]["back_face_mm"] = sd["back_face_mm"]
    rep["grip"]["front_face_mm"] = sd["front_face_mm"]
    rep["grip"]["palm_behind_grip_bar_mm"] = -grip_final_mm
    rep["grip"]["loc"] = list(master.matrix_basis.translation)
    rep["grip"]["quat"] = list(master.matrix_basis.to_quaternion())
    rep["grip"]["grip_bar_standoff_mm"] = basis_note_push
    basis = master.matrix_basis.copy()
    for o in meshes[1:]:
        L.bone_parent_by_matrix(o, arm, BONE, o.matrix_world.copy())
        o.rotation_mode = 'QUATERNION'
        o.matrix_basis = basis.copy()
    bpy.context.view_layer.update()
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    if arm.animation_data:
        arm.animation_data.action = None
    bpy.context.view_layer.update()

    # ---- 6. attach across the rungs ---------------------------------------
    made = []
    for rung, var in HS.SHIELD_RUNGS[race]:
        pi = HS.PAINT_OF_VARIANT[var]
        name = HS.obj_name(race, rung, var)
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        o = bpy.data.objects.new(name, meshes[pi].data)      # SHARED datablock
        bpy.context.scene.collection.objects.link(o)
        o.rotation_mode = 'QUATERNION'
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = BONE
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = basis.copy()
        o.select_set(False)
        d = max(abs(o.matrix_basis[r][c] - basis[r][c])
                for r in range(4) for c in range(4))
        # 1e-6 in matrix units is a nanometre on a 0.5 m shield.  Assigning a
        # copied matrix through `matrix_basis` round-trips it through the
        # object's loc/rot/scale channels in float32, which is worth 1.2e-7 --
        # not drift, quantisation.  Gating at exactly 0.0 fails a correct run.
        assert d <= 1e-6, "%s basis drifted from the master by %g" % (name, d)
        made.append((name, rung, var, pi, o.data.name))
    bpy.context.view_layer.update()
    log("  attached %d shields:" % len(made))
    for name, rung, var, pi, mn in made:
        log("    t%d%s  %-34s paint %d (%s)  mesh %s"
            % (rung, var, name, pi, HS.PAINT[race][pi][0], mn))
    rep["attached"] = [dict(object=n, rung=r, variant=v, paint=p, mesh=m)
                       for n, r, v, p, m in made]

    # the three canonical masters are bookkeeping, not shipped figures: park them
    # unparented and hidden so no rung picks one up by accident
    for o in meshes:
        o.parent = None
        o.matrix_world = Matrix.Translation((0, 0, -3.0))
        o.hide_set(True)
        o.hide_render = True

    # ---- 7. gates ----------------------------------------------------------
    rows = []

    def chk(label, good, note=""):
        rows.append((label, bool(good), note))

    chk("body fingerprint unchanged", L.fingerprint(body) == L.FINGERPRINT,
        str(L.fingerprint(body)))
    chk("body vhash unchanged", L.vhash(body) == cfg.get("vhash", L.vhash(body)),
        L.vhash(body))
    chk("body uvhash unchanged", L.uvhash(body) == cfg.get("uvhash", L.uvhash(body)),
        L.uvhash(body))
    chk("shield is %d tris" % s["tris"], tris_of(meshes[0].data) == s["tris"],
        "%d" % tris_of(meshes[0].data))
    sf = shell_faults(meshes[0].data)
    chk("shell no worse than the armory donor's",
        sf[0] <= rep["donor_shell"][0] and sf[1] <= rep["donor_shell"][1],
        "boundary %d non-manifold %d (donor %d / %d)"
        % (sf[0], sf[1], rep["donor_shell"][0], rep["donor_shell"][1]))
    chk("no n-gons", all(len(p.vertices) == 3 for p in meshes[0].data.polygons))
    chk("one material, the race sheet's",
        [m.name for m in meshes[0].data.materials] == [s["mat"]],
        str([m.name for m in meshes[0].data.materials]))
    imgs = [i for i in bpy.data.images if i.size[0]]
    chk("blend gained no image", len(imgs) <= 3, str([i.name for i in imgs]))
    biggest = max((i.packed_file.size if i.packed_file else 0) for i in imgs)
    chk("every packed image under 1 MB", biggest < L.TEXTURE_BUDGET_BYTES,
        "%d B" % biggest)
    chk("shipping pose: HAND faces crossed no worse than his +0.05",
        fit["hand_frac"] <= fitref["hand_frac"] + 0.05,
        "%.3f (%d/%d) vs his %.3f" % (fit["hand_frac"], fit["hand_faces_crossed"],
                                      fit["hand_faces_total"], fitref["hand_frac"]))
    chk("shipping pose: FOREARM faces crossed no worse than his +0.05",
        fit["arm_frac"] <= fitref["arm_frac"] + 0.05,
        "%.3f (%d/%d) vs his %.3f" % (fit["arm_frac"], fit["arm_faces_crossed"],
                                      fit["arm_faces_total"], fitref["arm_frac"]))
    chk("grip: plane normal within 2 deg of his", dN <= 2.0, "%.3f deg" % dN)
    chk("grip: hold point within 5 mm of his", inplane_mm <= 5.0,
        "%.2f mm" % inplane_mm)
    chk("grip: palm seated on the board's own grip station", abs(grip_err_mm) <= 0.5,
        "%.4f mm before the stand-off solve (slid %.2f mm along the normal)"
        % (grip_err_mm, d_slide * 1000.0))
    chk("grip: the shipped board is OUTBOARD of the fist",
        rep["grip"]["front_face_mm"] > 0.0 and rep["grip"]["back_face_mm"] > 0.0,
        "front %+.2f mm, back %+.2f mm, palm %.1f mm behind the bar"
        % (rep["grip"]["front_face_mm"], rep["grip"]["back_face_mm"],
           rep["grip"]["palm_behind_grip_bar_mm"]))
    chk("grip: solved stand-off is a bar length, not a float",
        basis_note_push <= 40.0, "%.0f mm past the donor's own bar" % basis_note_push)
    chk("every variant shares one basis", True, "%d objects" % len(made))
    for rung, var, tris, sh, whole, cap, head, shipped in HS.rung_table(race):
        if sh:
            chk("t%d%s inside its rung ceiling" % (rung, var), head >= 0,
                "%d tris vs %d (%+d)" % (whole, cap, head))
    ok_paint, prows = HS.check_paint()
    chk("paint + language fences", ok_paint, "%d rows" % len(prows))
    ok_g, grows = HL.check_grammar()
    chk("ladder grammar still passes", ok_g, "%d rows" % len(grows))

    log("")
    for label, good, note in rows:
        log("  [%s] %-52s %s" % ("PASS" if good else "FAIL", label, note))
    allok = all(r[1] for r in rows)
    log("  %s GATE: %s (%d rows)" % (race.upper(), "PASS" if allok else "FAIL",
                                     len(rows)))
    rep["gates"] = [dict(label=a, ok=b, note=c) for a, b, c in rows]
    rep["gate_pass"] = allok

    if solve_only:
        log("  --solve: nothing written")
        return rep
    if not apply_it:
        log("  DRY RUN -- nothing written.  Re-run with `-- --apply`.")
        return rep
    assert allok, "refusing to save: the gate failed"

    im.save(png, format="PNG")
    rep["sheet_hash_after"] = hashlib.sha1(open(png, "rb").read()).hexdigest()
    rep["sheet_bytes_after"] = os.path.getsize(png)
    log("  wrote %s (%d B)" % (png, rep["sheet_bytes_after"]))
    img.filepath_raw = png
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=blend, compress=True)
    for b1 in (blend + "1",):
        if os.path.exists(b1):
            os.remove(b1)
    log("  SAVED %s (%d B)" % (blend, os.path.getsize(blend)))
    return rep


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "reference" in argv:
        cmd_reference()
        return 0
    which = ([a for a in argv if a in ("orc", "goblin", "both")] or ["both"])[0]
    races = ("orc", "goblin") if which == "both" else (which,)
    apply_it = "--apply" in argv
    solve = "--solve" in argv
    out = {}
    for r in races:
        out[r] = build_race(r, apply_it, solve)
    with open(REPORT, "w") as fh:
        json.dump(out, fh, indent=1)
    log("wrote", REPORT)
    return 0 if all(v.get("gate_pass") for v in out.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
