"""BUILD THE KAZAN STONE-THROWER -- the horde's one siege engine, re-dressed out
of the stock catapult and painted into the horde sheet's free canvas.

    blender -b --factory-startup --python tools/blender/siege/build_kazan_stonethrower.py
    blender -b --factory-startup --python ... -- --dry     # measure, write nothing

Decree:   `production/war_room/siege_weapons_decree_2026-08-25.md` (HORDE item)
Contract: `production/GLB_EXPORT_HANDOFF_2026-08-24.md` section 6a
Spec:     `kazan_spec.py` -- every donor, edit, palette value and cell justified

WHAT IT DOES
  1. import `great_catapult.glb` into a factory-empty scene (read-only; its
     sha256 is asserted unchanged at the end)
  2. weld + bake every object's transform so edits are plain world-space maths
  3. RE-CUT the timber: cross-section x1.25, tapered about each member's own end
     centroids so the leaning A-frame keeps its shear
  4. SPAWN the dressing -- every piece a duplicate of a named source part, placed
     from MEASURED geometry (a lash is solved off the member it wraps, never
     typed as a coordinate)
  5. join to ONE mesh, one material, and carry a per-face class/part attribute
     through the join so the painter knows what each face is made of
  6. UNWRAP by planar projection at one fixed texel density, shelf-pack the
     islands into the spec's cell, and binary-search the density down until they
     fit -- so the achieved px/m is MEASURED, never assumed
  7. paint the cell into `hd_units_sheet.png` and assert the whole-file byte diff
     lies inside it
  8. contract transform (forward -Y, base z=0), save the blend, export from a
     TEMP COPY, assert the source mesh fingerprint survived, reimport and verify
  9. write SIEGE_EXPORT_REPORT.json with a manifest_patch block.  It does NOT
     write export/manifest.json.
"""
import hashlib
import json
import math
import os
import random
import sys
import time

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = os.path.join(os.path.dirname(HERE), "units")
for p in (HERE, UNITS):
    if p not in sys.path:
        sys.path.insert(0, p)

import kazan_spec as K                                              # noqa: E402
from siege_spec import PX_PER_M                                     # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC_DIR = os.path.join(ROOT, "assets", "models", "3d units")
OUT_DIR = os.path.join(ROOT, "assets", "models", "units", "export", "siege", "horde")
BLEND_DIR = os.path.join(ROOT, "assets", "models", "siege", "horde")
SHEET_PNG = os.path.join(ROOT, K.SHEET)
MAT_NAME = "hd_siege_mat"
IMG_NAME = "hd_units_sheet"
DRY = "--dry" in sys.argv

log = lambda *a: print("[kazan]", *a)                               # noqa: E731


# =========================================================== measuring ======
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def world_bbox(objs):
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


def mesh_fingerprint(me):
    """Bit-exact digest of everything the glTF exporter could mutate."""
    h = hashlib.sha256()
    for v in me.vertices:
        h.update(b"%a%a%a" % (v.co.x, v.co.y, v.co.z))
    for p in me.polygons:
        h.update(bytes(str(tuple(p.vertices)), "utf8"))
        h.update(b"%d" % p.material_index)
    for lay in me.uv_layers:
        h.update(lay.name.encode())
        for d in lay.data:
            h.update(b"%a%a" % (d.uv.x, d.uv.y))
    h.update(str([m.name if m else None for m in me.materials]).encode())
    return h.hexdigest()


def shell_faults(me):
    """(boundary, non-manifold) edge counts.  A closed donor must stay closed."""
    bm = bmesh.new()
    bm.from_mesh(me)
    b = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    n = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.free()
    return b, n


def activate(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def weld(o, dist=1e-5):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    v0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    v1 = len(bm.verts)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return v0, v1


def bake_transform(o):
    activate(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def local_dims(me):
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for v in me.vertices:
        for i in range(3):
            mn[i] = min(mn[i], v.co[i])
            mx[i] = max(mx[i], v.co[i])
    return mn, mx, Vector((mx[i] - mn[i] for i in range(3)))


# ======================================================= the timber re-cut ==
def recut_timber(o, thicken, taper, seed):
    """Fatten a member's cross-section and taper it, about its OWN end centroids.

    An axis-aligned scale would straighten the leaning A-frame and the raked arm
    -- the shear IS the member.  So the long axis is found from the local bbox,
    the verts are split into the two end groups along it, and every vertex is
    moved relative to ITS OWN end's centroid in the two cross axes only.  A
    straight member stays straight; a sheared one keeps its shear exactly.
    """
    me = o.data
    mn, mx, dim = local_dims(me)
    L = max(range(3), key=lambda i: dim[i])
    cross = [i for i in range(3) if i != L]
    mid = (mn[L] + mx[L]) / 2.0
    lo = [v for v in me.vertices if v.co[L] <= mid]
    hi = [v for v in me.vertices if v.co[L] > mid]
    if not lo or not hi:
        return None
    rnd = random.Random(seed)
    # which end is the butt is seeded, so the row of rails is not all tapering
    # the same way -- but the pair L/R of any mirrored member gets the SAME seed
    # from the caller, because matched left-to-right is the goblin's whole read.
    t_lo, t_hi = (taper if rnd.random() < 0.5 else (taper[1], taper[0]))
    moved = 0.0
    for grp, t in ((lo, t_lo), (hi, t_hi)):
        c = Vector((0, 0, 0))
        for v in grp:
            c += v.co
        c /= len(grp)
        k = thicken * t
        for v in grp:
            for i in cross:
                d = (v.co[i] - c[i]) * (k - 1.0)
                v.co[i] += d
                moved = max(moved, abs(d))
    me.update()
    return {"object": o.name, "long_axis": "xyz"[L], "t_lo": round(t_lo, 3),
            "t_hi": round(t_hi, 3), "max_vertex_move_m": round(moved, 5),
            "dim_before": [round(d, 4) for d in dim],
            "dim_after": [round(d, 4) for d in local_dims(me)[2]]}


# ============================================================ the dressing ==
def spawn(donor, name, size, loc, euler=(0.0, 0.0, 0.0)):
    """Duplicate a source part and place it: the ONLY way geometry enters here.

    The duplicate's mesh is re-centred on its own local bbox, then the object
    matrix carries translate x rotate x (size / donor size).  Nothing is
    generated: `bpy.ops.mesh.primitive_*` is never called in this file.
    """
    src = bpy.data.objects[donor]
    o = src.copy()
    o.data = src.data.copy()
    o.name = name
    o.data.name = name
    bpy.context.scene.collection.objects.link(o)
    q = PRE_ROT.get(donor)
    if q is not None:
        unrotate_mesh(o.data, q)       # see `unrotate_mesh` -- measured, not assumed
    if donor == "Spoon.001":
        orient_bowl(o)
    mn, mx, dim = local_dims(o.data)
    c = Vector(((mn[i] + mx[i]) / 2.0 for i in range(3)))
    for v in o.data.vertices:
        v.co -= c
    o.data.update()
    s = Vector((size[i] / dim[i] if dim[i] > 1e-9 else 1.0 for i in range(3)))
    o.rotation_mode = 'XYZ'
    o.matrix_world = (Matrix.Translation(Vector(loc))
                      @ Euler(tuple(euler), 'XYZ').to_matrix().to_4x4()
                      @ Matrix.Diagonal(s.to_4d()))
    bake_transform(o)
    return o


def member_frame(o, t):
    """(point, axis) at parameter t along a member's long axis, from GEOMETRY.

    A lashing is placed by solving the cross-section it wraps, never by typing a
    coordinate that goes stale the moment the member is re-cut.  Returns the
    centroid of the section at t, the unit axis, and the section's radius.
    """
    me = o.data
    mn, mx, dim = local_dims(me)
    L = max(range(3), key=lambda i: dim[i])
    cross = [i for i in range(3) if i != L]
    mid = (mn[L] + mx[L]) / 2.0
    lo = [v.co.copy() for v in me.vertices if v.co[L] <= mid]
    hi = [v.co.copy() for v in me.vertices if v.co[L] > mid]
    clo = sum(lo, Vector()) / len(lo)
    chi = sum(hi, Vector()) / len(hi)
    axis = (chi - clo)
    axis.normalize()
    p = clo.lerp(chi, t)
    # THE HALF-EXTENT, NOT THE RADIUS.  Every vertex of a box member sits on a
    # corner, so the perpendicular DISTANCE is the half-diagonal at every one of
    # them -- a ring sized on it touches four corners and nothing else, and with
    # any proud at all it hovers.  The first build's apex lashes floated 34 mm
    # off the A-frame and the contact gate is what said so.  Sizing on the
    # larger half-EXTENT instead puts the ring inside the corners and proud of
    # the flats, which is a lashing pulled tight.
    n0 = axis.cross(Vector((0, 0, 1)))
    if n0.length < 1e-6:
        n0 = axis.cross(Vector((1, 0, 0)))
    n0.normalize()
    n1 = axis.cross(n0).normalized()
    hx = hy = rad = 0.0
    for v in me.vertices:
        d = v.co - p
        d -= axis * d.dot(axis)
        rad = max(rad, d.length)
        hx = max(hx, abs(d.dot(n0)))
        hy = max(hy, abs(d.dot(n1)))
    return p, axis, max(hx, hy), dim[L], rad


def axis_euler(axis):
    """Euler that takes local +Z onto `axis` (the prism's own long axis is +Z)."""
    return Vector((0, 0, 1)).rotation_difference(axis).to_euler('XYZ')


# ============================================================ the unwrap ====
AXIS_BASIS = {
    (0, 1): ((1, 1), (2, 1)), (0, -1): ((1, -1), (2, 1)),
    (1, 1): ((0, -1), (2, 1)), (1, -1): ((0, 1), (2, 1)),
    (2, 1): ((0, 1), (1, 1)), (2, -1): ((0, 1), (1, -1)),
}


def face_bucket(n):
    a = max(range(3), key=lambda i: abs(n[i]))
    return (a, 1 if n[a] >= 0 else -1)


def project(co, bucket):
    (ua, us), (va, vs) = AXIS_BASIS[bucket]
    return (co[ua] * us, co[va] * vs)


def shelf_pack(rects, w, h, pad):
    """Sort-by-height shelf pack.  Returns {key: (x, y)} or None if it will not
    fit.  Deliberately simple and deterministic -- a re-run must place the same
    island in the same texel or the sheet diff is noise."""
    order = sorted(rects.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))
    x = y = shelf = 0
    out = {}
    for key, (rw, rh) in order:
        if rw > w or rh > h:
            return None
        if x + rw + pad > w:
            x = 0
            y += shelf + pad
            shelf = 0
        if y + rh > h:
            return None
        out[key] = (x, y)
        x += rw + pad
        shelf = max(shelf, rh)
    return out


def unwrap_pack(eng, cell, sheet_wh, pad=1):
    """Planar-project every face into its part+normal island, then shelf-pack the
    islands into `cell` at the highest texel density that fits.

    Density is BINARY-SEARCHED rather than chosen, so the reported px/m is what
    the geometry and the cell actually allow.  The islands come out as plain
    rectangles, which is what lets the painter fill each one with the pattern its
    class calls for instead of rasterising arbitrary shapes.
    """
    me = eng.data
    cls = me.attributes["kclass"].data
    prt = me.attributes["kpart"].data
    groups = {}
    for p in me.polygons:
        b = face_bucket(p.normal)
        key = (prt[p.index].value, cls[p.index].value, b)
        groups.setdefault(key, []).append(p.index)

    extents = {}
    for key, faces in groups.items():
        b = key[2]
        us, vs = [], []
        for fi in faces:
            for vi in me.polygons[fi].vertices:
                u, v = project(me.vertices[vi].co, b)
                us.append(u)
                vs.append(v)
        extents[key] = (min(us), min(vs), max(us) - min(us), max(vs) - min(vs))

    cx, cy, cw, ch = cell
    lo, hi, best = 1.0, 4000.0, None
    for _ in range(60):
        d = (lo + hi) / 2.0
        rects = {k: (max(1, int(math.ceil(e[2] * d))) + 2 * pad,
                     max(1, int(math.ceil(e[3] * d))) + 2 * pad)
                 for k, e in extents.items()}
        pos = shelf_pack(rects, cw - 2 * pad, ch - 2 * pad, pad)
        if pos is None:
            hi = d
        else:
            lo = d
            best = (d, rects, pos)
    assert best, "no texel density packs these islands into %s" % (cell,)
    dens, rects, pos = best

    W, H = sheet_wh
    uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
    islands = {}
    for key, faces in groups.items():
        ox, oy = pos[key]
        rw, rh = rects[key]
        e = extents[key]
        px0 = cx + pad + ox + pad
        py0 = cy + pad + oy + pad
        islands[key] = dict(px=[px0, py0, rw - 2 * pad, rh - 2 * pad],
                            faces=faces, bucket=key[2], part=key[0], cls=key[1],
                            world=[round(v, 5) for v in e])
        for fi in faces:
            p = me.polygons[fi]
            for li, vi in zip(p.loop_indices, p.vertices):
                u, v = project(me.vertices[vi].co, key[2])
                xpx = px0 + (u - e[0]) * dens
                ypx = py0 + (e[3] - (v - e[1])) * dens      # PNG y is top-down
                uvl.data[li].uv = (xpx / W, 1.0 - ypx / H)
    return dens, islands


def texel_density_stats(eng, sheet_wh):
    """px/m per face, measured off the shipped UVs -- the consistency gate."""
    me = eng.data
    W, H = sheet_wh
    uvl = me.uv_layers[0].data
    vals = []
    for p in me.polygons:
        li = list(p.loop_indices)
        for k in range(1, len(li) - 1):
            a3, b3, c3 = (me.vertices[p.vertices[0]].co,
                          me.vertices[p.vertices[k]].co,
                          me.vertices[p.vertices[k + 1]].co)
            wa = (b3 - a3).cross(c3 - a3).length / 2.0
            a2, b2, c2 = (uvl[li[0]].uv, uvl[li[k]].uv, uvl[li[k + 1]].uv)
            pa = Vector((a2.x * W, a2.y * H))
            pb = Vector((b2.x * W, b2.y * H))
            pc = Vector((c2.x * W, c2.y * H))
            ua = abs((pb - pa).cross(pc - pa)) / 2.0
            if wa > 1e-9 and ua > 1e-9:
                vals.append(math.sqrt(ua / wa))
    vals.sort()
    n = len(vals)
    return dict(faces=n, min=round(vals[0], 2), p05=round(vals[n // 20], 2),
                median=round(vals[n // 2], 2), p95=round(vals[-(n // 20 + 1)], 2),
                max=round(vals[-1], 2))


# ============================================================ the painter ===
def _pil():
    import unit_lib as L                                            # noqa: F401
    from PIL import Image, ImageDraw                                # noqa: F401
    return Image, ImageDraw


def _srgb_l(rgb):
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def paint_timber(dr, x, y, w, h, tones, seam, seed):
    """Log grain: bands PARALLEL to the member, so the grain runs along the beam.

    The island's long side IS the member's length (a planar projection of a beam
    face cannot be otherwise), so the bands vary across the short side.
    """
    rnd = random.Random(seed)
    along_x = w >= h
    span = h if along_x else w
    # 9 px per band, i.e. a 14 cm plank at the measured 65 px/m.  It was 5 px
    # and the render caught it: at 5 px the timber banding had the same PITCH as
    # the 3 px wicker weave, so a light board and a woven panel read as the same
    # material and the whole "wicker" half of the re-dress stopped saying
    # anything.  A plank is coarser than a withy; the texture has to say so.
    n = max(2, min(4, int(round(span / 9.0))))
    for i in range(n):
        a = int(round(i * span / n))
        b = int(round((i + 1) * span / n))
        t = tones[(i + seed) % len(tones)]
        j = rnd.randint(-6, 6)
        col = tuple(max(0, min(255, c + j)) for c in t)
        if along_x:
            dr.rectangle([x, y + a, x + w - 1, y + b - 1], fill=col)
            if i:
                dr.line([(x, y + a), (x + w - 1, y + a)], fill=seam)
        else:
            dr.rectangle([x + a, y, x + b - 1, y + h - 1], fill=col)
            if i:
                dr.line([(x + a, y), (x + a, y + h - 1)], fill=seam)
    # the cut ends of a log are darker than its side -- and an end cap is where
    # two members meet, so a dark edge also reads as the joint
    dr.rectangle([x, y, x + w - 1, y + h - 1], outline=seam)


def paint_rope(dr, x, y, w, h, lo, hi, seed):
    """A twist: light/dark ACROSS the rope, repeating ALONG it."""
    along_x = w >= h
    run = w if along_x else h
    dr.rectangle([x, y, x + w - 1, y + h - 1], fill=lo)
    for i in range(0, run, 3):
        if along_x:
            dr.rectangle([x + i, y, x + i + 1, y + h - 1], fill=hi)
        else:
            dr.rectangle([x, y + i, x + w - 1, y + i + 1], fill=hi)


def paint_wicker(dr, x, y, w, h, lo, mid, hi, seam):
    """A woven field with a BRIGHT BOUND RIM -- research sec 2.3's own horde
    phrase is "a small dark box with a BRIGHT RIM".

    The FIELD is lo/mid (a 24 L step); `hi` is spent only on the bound edge.
    Running hi through the field instead -- which is what `horde_shields.
    paint_rim` does, correctly, on a 6 px shield rim -- turned a 1.3 m panel
    into bright yellow netting.  The weave is 2 px stakes on a 3 px pitch with
    the weaver line every 3 px, which at the measured 62 px/m is a 5 cm withy:
    a real one.
    """
    dr.rectangle([x, y, x + w - 1, y + h - 1], fill=lo)
    for i in range(1, w, 3):                       # the upright stakes
        dr.line([(x + i, y), (x + i, y + h - 1)], fill=mid)
    for j in range(0, h, 3):                       # the weavers crossing them
        dr.line([(x, y + j), (x + w - 1, y + j)], fill=seam)
    if w > 5 and h > 5:                            # the bound rim, where hi goes
        dr.rectangle([x, y, x + w - 1, y + h - 1], outline=hi)
        dr.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], outline=mid)


def paint_stone(im, x, y, w, h, lo, hi, seed):
    """Mottle in 2x2 blocks off a FIVE-step ramp, not per-texel noise.

    Per-texel random defeats PNG's filters -- a 480 kpx cell of it added more
    bytes to the shipped sheet than the whole rest of the engine.  Five values in
    2x2 blocks reads identically at the 6 px a stone occupies and compresses."""
    rnd = random.Random(seed)
    px = im.load()
    ramp = [tuple(int(round(lo[i] + (hi[i] - lo[i]) * f / 4.0)) for i in range(3))
            for f in range(5)]
    for yy in range(y, y + h, 2):
        for xx in range(x, x + w, 2):
            c = ramp[rnd.randrange(5)]
            for dy in range(min(2, y + h - yy)):
                for dx in range(min(2, x + w - xx)):
                    px[xx + dx, yy + dy] = c


def compose_cell(png_path, islands, part_names):
    """Paint the engine's cell into the horde sheet and hand back the image plus
    everything the gates need to judge it."""
    Image, ImageDraw = _pil()
    im = Image.open(png_path).convert("RGB")
    W, H = im.size
    assert (W, H) == tuple(K.SHEET_WH), "sheet is %dx%d, spec says %s" % (W, H, K.SHEET_WH)
    cx, cy, cw, ch = K.CELL
    before = im.crop((cx, cy, cx + cw, cy + ch)).copy()
    blank = max(sum(p) for p in before.getdata()) == 0
    dr = ImageDraw.Draw(im)
    P = K.PALETTE

    # the whole cell is floored with the board field first, so no island edge can
    # ever bleed black into a mip -- every texel in the block is the engine's own
    dr.rectangle([cx, cy, cx + cw - 1, cy + ch - 1], fill=P["board_lo"])

    by_part = {}
    for key, isl in islands.items():
        by_part.setdefault(isl["part"], []).append(isl)
        x, y, w, h = isl["px"]
        cls = K.CLASSES[isl["cls"]]
        seed = (K.TIMBER_SEED + isl["part"] * 31 + isl["bucket"][0] * 7
                + isl["bucket"][1])
        if cls == "timber":
            paint_timber(dr, x, y, w, h,
                         [P["board_mid"], P["board_hi"], P["board_lo"]], P["seam"], seed)
        elif cls == "timber_dark":
            paint_timber(dr, x, y, w, h,
                         [P["board_lo"], P["board_mid"], P["seam"]], P["seam"], seed)
        elif cls == "rope":
            paint_rope(dr, x, y, w, h, P["rope_lo"], P["rope_hi"], seed)
        elif cls == "wicker":
            paint_wicker(dr, x, y, w, h, P["wicker_lo"], P["wicker_mid"],
                         P["wicker_hi"], P["seam"])
        elif cls == "stone":
            paint_stone(im, x, y, w, h, P["stone_lo"], P["stone_hi"], seed)
        else:
            raise ValueError(cls)

    # ---- the war paint, drawn by the SHIELD'S OWN glyph function -------------
    import build_horde_shields as BHS
    glyphs = []
    name_id = {v: k for k, v in part_names.items()}
    for glyph, colour, parts, repeats in K.WAR_PAINT:
        for pname in parts:
            pid = name_id.get(pname)
            if pid is None:
                raise SystemExit("WAR PAINT TARGET MISSING: %s" % pname)
            # the biggest SIDE island -- a mark goes on the face a player sees,
            # not on the top of a rail.  Measured, not chosen.
            cand = [i for i in by_part[pid] if i["bucket"][0] != 2] or by_part[pid]
            isl = max(cand, key=lambda i: i["px"][2] * i["px"][3])
            x, y, w, h = isl["px"]
            long_x = w >= h
            run = w if long_x else h
            short = h if long_x else w
            g = max(6, min(short, int(run / (repeats + 0.3))))
            for r in range(repeats):
                off = int((r + 0.5) * run / repeats - g / 2.0)
                gx = x + off if long_x else x + (w - g) // 2
                gy = y + (h - g) // 2 if long_x else y + off
                gx = max(x, min(x + w - g, gx))
                gy = max(y, min(y + h - g, gy))
                base = im.crop((gx, gy, gx + g, gy + g)).copy()
                BHS.paint_glyph(dr, gx, gy, g, g, glyph, colour, K.TIMBER_SEED + r)
                aft = im.crop((gx, gy, gx + g, gy + g))
                pb, pa = base.load(), aft.load()
                diff = sum(1 for yy in range(g) for xx in range(g)
                           if pa[xx, yy] != pb[xx, yy])
                glyphs.append(dict(glyph=glyph, colour=colour, part=pname,
                                   rect=[gx, gy, g, g], repeat=r,
                                   area=round(diff / float(g * g), 4)))

    after = im.crop((cx, cy, cx + cw, cy + ch))
    data = list(after.getdata())
    mean_L = sum(_srgb_l(p) for p in data) / len(data)
    return im, dict(cell=list(K.CELL), blank_before=blank, mean_L=round(mean_L, 2),
                    glyphs=glyphs, cell_texels=cw * ch,
                    classes_painted=sorted({K.CLASSES[i["cls"]] for i in islands.values()}))


def sheet_diff(before_bytes, im, cell):
    """Every changed pixel must be inside the cell."""
    Image, _ = _pil()
    import io
    old = Image.open(io.BytesIO(before_bytes)).convert("RGB")
    a, b = old.load(), im.load()
    W, H = old.size
    cx, cy, cw, ch = cell
    changed = outside = 0
    for y in range(H):
        for x in range(W):
            if a[x, y] != b[x, y]:
                changed += 1
                if not (cx <= x < cx + cw and cy <= y < cy + ch):
                    outside += 1
    return changed, outside


# ======================================================== the silhouette ====
def silhouette(objs, px_per_m, tile, fit=None):
    """Orthographic pixel mask of the prop from four RTS angles.

    `fit` None  -> shipping scale: px_per_m applied straight, which measures the
                   SIZE the player sees.
    `fit` float -> every angle scaled so the prop's own bbox height is `fit` px,
                   which removes scale from the comparison and measures SHAPE.
    """
    import numpy as np
    tris = []
    for o in objs:
        mw = o.matrix_world
        me = o.data
        for p in me.polygons:
            vs = [mw @ me.vertices[i].co for i in p.vertices]
            for k in range(1, len(vs) - 1):
                tris.append((vs[0], vs[k], vs[k + 1]))
    mn, mx = world_bbox(objs)
    ctr = (mn + mx) / 2.0
    out = {}
    # NO REAR VIEW, AND THAT IS A FINDING, NOT AN OMISSION.  An orthographic
    # silhouette is the union of every triangle with no occlusion, so the mask
    # from yaw 180 is the yaw-0 mask MIRRORED -- identical pixel count, identical
    # IoU, every time.  The first run reported front and rear as the same four
    # numbers and that is exactly why.  A TOP view adds real information (the
    # footprint, where the mantlet and the crew step live) and is used instead.
    for name, yaw in (("front", 0.0), ("3/4", math.radians(45)),
                      ("side", math.radians(90)), ("top", None)):
        pts = []
        if yaw is None:
            for t in tris:
                pts.append([((v - ctr).x, (v - ctr).y) for v in t])
        else:
            c, s = math.cos(yaw), math.sin(yaw)
            for t in tris:
                q = []
                for v in t:
                    d = v - ctr
                    q.append((d.x * c - d.y * s, d.z))
                pts.append(q)
        hs = [p[1] for q in pts for p in q]
        span = max(hs) - min(hs)
        d = (fit / span) if fit else px_per_m
        img = np.zeros((tile, tile), dtype=bool)
        cxp = cyp = tile / 2.0
        for q in pts:
            xs = [cxp + p[0] * d for p in q]
            ys = [cyp - p[1] * d for p in q]
            x0 = max(0, int(math.floor(min(xs))))
            x1 = min(tile - 1, int(math.ceil(max(xs))))
            y0 = max(0, int(math.floor(min(ys))))
            y1 = min(tile - 1, int(math.ceil(max(ys))))
            if x1 < x0 or y1 < y0:
                continue
            ax, ay = xs[0], ys[0]
            bx, by = xs[1], ys[1]
            cx2, cy2 = xs[2], ys[2]
            den = (by - cy2) * (ax - cx2) + (cx2 - bx) * (ay - cy2)
            if abs(den) < 1e-12:
                continue
            for yy in range(y0, y1 + 1):
                py = yy + 0.5
                for xx in range(x0, x1 + 1):
                    px = xx + 0.5
                    w0 = ((by - cy2) * (px - cx2) + (cx2 - bx) * (py - cy2)) / den
                    w1 = ((cy2 - ay) * (px - cx2) + (ax - cx2) * (py - cy2)) / den
                    if w0 >= -1e-9 and w1 >= -1e-9 and w0 + w1 <= 1 + 1e-9:
                        img[yy, xx] = True
        out[name] = img
    return out


# ============================================================ assembly ======
PRE_ROT = {}          # donor name -> the importer's rotation, captured pre-bake


def unrotate_mesh(me, quat):
    """Undo the donor's world rotation on a COPY's mesh data.

    `bake_transform` folds the glTF importer's orientation into the vertices, so
    after it the spoon's mesh is tilted with the throwing arm it sits on.  A
    basket built from that donor would arrive tipped.  This puts the donor back
    in its own local frame first, which is the frame its bbox dimensions and the
    placement table are both written in.
    """
    m = quat.inverted().to_matrix()
    for v in me.vertices:
        v.co = m @ v.co
    me.update()


def orient_bowl(o):
    """Make a bowl donor open toward +Z, decided by MEASURING which end carries
    the wide rim rather than by assuming the modeller's axis convention."""
    mn, mx, dim = local_dims(o.data)
    zs = [v.co for v in o.data.vertices]
    top = [c for c in zs if c.z > (mn.z + mx.z) / 2.0]
    bot = [c for c in zs if c.z <= (mn.z + mx.z) / 2.0]
    r = lambda g: sum(math.hypot(c.x, c.y) for c in g) / max(1, len(g))   # noqa: E731
    if r(top) < r(bot):
        for v in o.data.vertices:
            v.co = Vector((v.co.x, -v.co.y, -v.co.z))   # Rx(180) is a
        o.data.update()                       # rotation, det +1: normals stay put
        return True
    return False


def tag(o, cls, part_id):
    me = o.data
    for name, val in (("kclass", K.CLASS_ID[cls]), ("kpart", part_id)):
        a = me.attributes.get(name) or me.attributes.new(name=name, type='INT',
                                                         domain='FACE')
        for d in a.data:
            d.value = val


def build(report):
    t0 = time.time()
    src = os.path.join(SRC_DIR, K.SOURCE_GLB)
    src_hash = sha256_file(src)
    sheet_hash_before = sha256_file(SHEET_PNG)
    sheet_bytes_before = open(SHEET_PNG, "rb").read()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    tris_before = sum(tri_count(o.data) for o in meshes)
    objs_before = len(meshes)
    mats_before = sorted({m.name for o in meshes for m in o.data.materials if m})
    mn0, mx0 = world_bbox(meshes)
    log("source %s: %d tris / %d objects, %s, %.3f x %.3f x %.3f m"
        % (K.SOURCE_GLB, tris_before, objs_before, mats_before,
           *(mx0[i] - mn0[i] for i in range(3))))

    # ---- 0. the BEFORE silhouette, off the untouched import -----------------
    sil_before_shape = silhouette(meshes, PX_PER_M, 128, fit=88.0)
    sil_before_size = silhouette(meshes, PX_PER_M, 128)

    # ---- 1. weld + bake, and remember the importer's rotations ---------------
    welded = 0
    for o in meshes:
        PRE_ROT[o.name] = o.matrix_world.to_quaternion()
        v0, v1 = weld(o)
        welded += v0 - v1
    shells = {o.name: shell_faults(o.data) for o in meshes}
    bad = {k: v for k, v in shells.items() if v != (0, 0)}
    assert not bad, "a source part is not a closed shell: %s" % bad
    for o in meshes:
        bake_transform(o)

    # ---- 2. the arm butt, trimmed to the foot plane -------------------------
    # THE SOURCE'S ONE HARD DEFECT.  `ThrowingArm` is drawn as a full box from
    # z -0.025 to +0.525, so its butt hangs 0.07 m BELOW the feet.  Contract 6a
    # wants the base at z = 0; obeyed literally on the source that plants the arm
    # stub on the ground and floats all four feet 0.17 m (scaled) in the air.
    # A real onager arm ends inside the bundle.  Trimming the butt up to the foot
    # plane costs zero triangles and lets "base at z=0" land on the feet, which
    # is where a machine touches the ground.
    arm = bpy.data.objects["ThrowingArm"]
    trimmed = 0
    for v in arm.data.vertices:
        if v.co.z < K.ARM_TRIM_Z:
            v.co.z = K.ARM_TRIM_Z
            trimmed += 1
    arm.data.update()
    log("arm butt: %d verts raised to z=%.3f" % (trimmed, K.ARM_TRIM_Z))

    # ---- 3. the timber re-cut ----------------------------------------------
    recuts = []
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.name in K.NO_THICKEN:
            continue
        # a mirrored pair shares one seed: matched left-to-right is the goblin
        base = o.name.replace("_-1", "_X").replace("_1", "_X").replace("_-0.35", "_X") \
                     .replace("_0.35", "_X")
        r = recut_timber(o, K.TIMBER_THICKEN, K.TIMBER_TAPER,
                         K.TIMBER_SEED + (hash(base) & 0xFFFF))
        if r:
            recuts.append(r)
    log("timber re-cut: %d members, worst vertex move %.4f m"
        % (len(recuts), max(r["max_vertex_move_m"] for r in recuts)))

    # ---- 4. the dressing ----------------------------------------------------
    part_names = {}
    for i, o in enumerate(sorted([x for x in bpy.data.objects if x.type == 'MESH'],
                                 key=lambda o: o.name)):
        part_names[i] = o.name
        cls = K.MAT_CLASS[o.data.materials[0].name]
        tag(o, cls, i)
    nxt = len(part_names)

    spawned = []
    for name, donor, size, loc, eul, cls in K.PLACEMENT:
        o = spawn(donor, name, size, loc, [math.radians(a) for a in eul])
        tag(o, cls, nxt)
        part_names[nxt] = name
        nxt += 1
        d = local_dims(o.data)[2]
        spawned.append(dict(name=name, donor=donor, tris=tri_count(o.data),
                            cls=cls, size_native=[round(v, 4) for v in size],
                            size_world=[round(v * K.SCALE, 4) for v in d],
                            loc_native=[round(v, 4) for v in loc]))

    # lashings: solved off the member each one wraps, never typed
    for i, (member, t) in enumerate(K.LASHES):
        mo = bpy.data.objects[member]
        p, axis, rad, _, rad_diag = member_frame(mo, t)
        d = 2.0 * (rad + K.LASH_PROUD)
        o = spawn("TorsionBundle", "Lash_%d" % i, (d, d, K.LASH_WIDTH), p,
                  axis_euler(axis))
        tag(o, "rope", nxt)
        part_names[nxt] = "Lash_%d" % i
        nxt += 1
        spawned.append(dict(name="Lash_%d" % i, donor="TorsionBundle",
                            tris=tri_count(o.data), cls="rope", wraps=member,
                            t=t, section_half_extent_m=round(rad, 4),
                            section_half_diagonal_m=round(rad_diag, 4),
                            size_world=[round(d * K.SCALE, 4),
                                        round(d * K.SCALE, 4),
                                        round(K.LASH_WIDTH * K.SCALE, 4)]))
    log("dressing: %d pieces, %d tris added"
        % (len(spawned), sum(s["tris"] for s in spawned)))

    # ---- 5. join to ONE mesh ------------------------------------------------
    meshes = sorted([o for o in bpy.data.objects if o.type == 'MESH'],
                    key=lambda o: o.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    eng = bpy.context.view_layer.objects.active
    eng.name = K.ENGINE_ID
    eng.data.name = K.ENGINE_ID
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    assert eng.data.attributes.get("kclass") and eng.data.attributes.get("kpart"), \
        "the class/part attributes did not survive the join"

    # ---- 6. scale, and the contract transform -------------------------------
    activate(eng)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    eng.rotation_mode = 'XYZ'
    eng.scale = (K.SCALE,) * 3
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mn, mx = world_bbox([eng])
    z_lift = -mn.z
    eng.location.z += z_lift
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    bpy.context.view_layer.update()

    # the AFTER silhouette is measured HERE, before the contract yaw, so both
    # masks are in the source's own +Y-forward frame and the comparison is of
    # shape and size only -- turning one of them 180 degrees first would compare
    # the engine's front against its own back.
    sil_after_shape = silhouette([eng], PX_PER_M, 128, fit=88.0)
    sil_after_size = silhouette([eng], PX_PER_M, 128)

    # TWO TRAPS the human pass recorded, both silent: the glTF importer leaves
    # rotation_mode QUATERNION so writing rotation_euler is a no-op, and that
    # quaternion IS the Y-up conversion so overwriting it lays the prop down.
    # Bake first, turn a clean identity object second, assert third.
    yaw_before = tuple(round(v, 4) for v in world_bbox([eng])[0])
    eng.rotation_euler = (0.0, 0.0, math.radians(K.YAW_DEG))
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()
    if tuple(round(v, 4) for v in world_bbox([eng])[0]) == yaw_before:
        raise SystemExit("YAW NOT APPLIED")
    mn, mx = world_bbox([eng])
    if abs(mn.z) > 1e-5:
        raise SystemExit("BASE NOT AT z=0 (%.6f)" % mn.z)
    dims = [mx[i] - mn[i] for i in range(3)]
    log("shipping dims %.3f x %.3f x %.3f m (scale x%.2f), base z=%.6f"
        % (*dims, K.SCALE, mn.z))

    # ---- 7. unwrap + pack + paint ------------------------------------------
    dens, islands = unwrap_pack(eng, K.CELL, K.SHEET_WH)
    log("unwrap: %d islands packed at %.1f px/m" % (len(islands), dens))
    im, cellstats = compose_cell(SHEET_PNG, islands, part_names)
    assert cellstats["blank_before"], \
        "the paint cell %s was NOT blank canvas -- it would overwrite art" % (K.CELL,)
    tex = texel_density_stats(eng, K.SHEET_WH)
    log("texel density px/m: %s" % tex)

    contact = contact_check(eng)
    floaters = [r for r in contact if not r["attached"]]
    below = [r for r in contact if r["min_z"] < -1e-5]
    log("contact: %d parts, %d floaters, %d below ground"
        % (len(contact), len(floaters), len(below)))

    tmp_sheet = os.path.join(bpy.app.tempdir, "hd_units_sheet_painted.png")
    im.save(tmp_sheet, format="PNG", optimize=True)
    changed, outside = sheet_diff(sheet_bytes_before, im, K.CELL)
    log("sheet diff: %d px changed, %d outside the cell" % (changed, outside))
    assert outside == 0, "%d changed pixels lie OUTSIDE the cell" % outside

    if not DRY:
        im.save(SHEET_PNG, format="PNG", optimize=True)
    sheet_bytes_after = os.path.getsize(SHEET_PNG if not DRY else tmp_sheet)

    # ---- 8. one material, the painted sheet ---------------------------------
    img = bpy.data.images.load(SHEET_PNG if not DRY else tmp_sheet, check_existing=False)
    img.name = IMG_NAME
    img.colorspace_settings.name = 'sRGB'
    img.pack()
    mat = bpy.data.materials.new(MAT_NAME)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    texnode = nt.nodes.new("ShaderNodeTexImage")
    texnode.image = img
    texnode.interpolation = 'Closest'          # PSX register: nearest, not linear
    texnode.location = (-400, 0)
    nt.links.new(texnode.outputs["Color"], bsdf.inputs["Base Color"])
    eng.data.materials.clear()
    eng.data.materials.append(mat)
    for p in eng.data.polygons:
        p.material_index = 0
    log("material: 1 slot (%s) with the painted %s packed" % (MAT_NAME, IMG_NAME))

    return dict(eng=eng, src=src, src_hash=src_hash, tris_before=tris_before,
                objs_before=objs_before, mats_before=mats_before, welded=welded,
                recuts=recuts, spawned=spawned, dens=dens, islands=islands,
                cellstats=cellstats, tex=tex, dims=dims, z_lift=z_lift,
                contact=contact, floaters=floaters, below=below,
                mn=mn, mx=mx, part_names=part_names,
                sheet_hash_before=sheet_hash_before,
                sheet_bytes_before=len(sheet_bytes_before),
                sheet_bytes_after=sheet_bytes_after,
                sheet_changed=changed, sheet_outside=outside,
                sil=(sil_before_shape, sil_after_shape,
                     sil_before_size, sil_after_size),
                seconds=round(time.time() - t0, 1))



def contact_check(eng, tol=0.010):
    """Is every part touching another one?  Gated IN THE BUILDER, not only in
    `verify_kazan.py`, because a floater is invisible to every other number the
    report prints -- tri count, texel density, silhouette delta and the reimport
    all passed on a five-piece mantlet assembly bolted to nothing.

    BVH face-face OVERLAP decides contact; a nearest-vertex distance cannot,
    because a box buried in a beam interpenetrates along its faces while its
    eight corners stay 33 mm from the beam's skin.  Distance is the fallback for
    pieces that overlap nothing, measured both ways.
    """
    from mathutils.bvhtree import BVHTree
    me = eng.data
    kp = me.attributes["kpart"].data
    W = [eng.matrix_world @ v.co for v in me.vertices]
    tri_of = {}
    for p in me.polygons:
        vi = list(p.vertices)
        tri_of.setdefault(kp[p.index].value, []).extend(
            (vi[0], vi[k], vi[k + 1]) for k in range(1, len(vi) - 1))
    rows = []
    for pid, mine in sorted(tri_of.items()):
        rest = [t for q, ts in tri_of.items() if q != pid for t in ts]
        a = BVHTree.FromPolygons(W, mine, all_triangles=True)
        bb = BVHTree.FromPolygons(W, rest, all_triangles=True)
        hits = a.overlap(bb)
        vs = {i for t in mine for i in t}
        gap = 0.0
        if not hits:
            gap = 1e9
            for i in vs:
                h = bb.find_nearest(W[i])
                if h[0] is not None:
                    gap = min(gap, (h[0] - W[i]).length)
            for i in {i for t in rest for i in t}:
                h = a.find_nearest(W[i])
                if h[0] is not None:
                    gap = min(gap, (h[0] - W[i]).length)
        rows.append(dict(part=pid, tris=len(mine), overlaps=len(hits),
                         gap_m=round(gap, 5),
                         min_z=round(min(W[i].z for i in vs), 5),
                         attached=bool(hits) or gap <= tol))
    return rows


# ============================================================ exporting =====
def export_static_glb(src_obj, path):
    """TEMP-COPY LAW: never hand the exporter the object we keep.

    The class/part attributes are the PAINTER's scaffolding, not shipping data --
    they come off the copy, so a consumer never sees a `kclass` accessor it has
    no contract for.
    """
    fp_before = mesh_fingerprint(src_obj.data)
    cp = src_obj.copy()
    cp.data = src_obj.data.copy()
    cp.name = src_obj.name
    bpy.context.scene.collection.objects.link(cp)
    for ca in list(cp.data.color_attributes):
        cp.data.color_attributes.remove(ca)             # 6a: no COLOR_0
    for nm in ("kclass", "kpart"):
        a = cp.data.attributes.get(nm)
        if a:
            cp.data.attributes.remove(a)
    activate(cp)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True,
        export_apply=False, export_animations=False, export_skins=False,
        export_morph=False, export_cameras=False, export_lights=False,
        export_extras=False, export_yup=True, export_materials='EXPORT',
        export_image_format='AUTO', export_texcoords=True, export_normals=True,
        export_vertex_color='NONE', export_all_vertex_colors=False,
    )
    me = cp.data
    bpy.data.objects.remove(cp)
    bpy.data.meshes.remove(me)
    return fp_before == mesh_fingerprint(src_obj.data)


def glb_facts(path):
    """Read the container itself -- what a consumer will actually get."""
    import struct
    raw = open(path, "rb").read()
    magic, ver, total = struct.unpack("<III", raw[:12])
    assert magic == 0x46546C67, "not a GLB"
    off, js, binlen = 12, None, 0
    while off < len(raw):
        clen, ctype = struct.unpack("<II", raw[off:off + 8])
        chunk = raw[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        else:
            binlen = clen
        off += 8 + clen + (-clen) % 4
    imgs = js.get("images", [])
    ib = 0
    for im in imgs:
        bv = js["bufferViews"][im["bufferView"]] if "bufferView" in im else None
        if bv:
            ib += bv["byteLength"]
    attrs = set()
    for m in js.get("meshes", []):
        for p in m["primitives"]:
            attrs |= set(p["attributes"])
    return dict(file_bytes=len(raw), bin_chunk_bytes=binlen, gltf_version="2.0",
                nodes=len(js.get("nodes", [])), meshes=len(js.get("meshes", [])),
                primitives=sum(len(m["primitives"]) for m in js.get("meshes", [])),
                materials=[m.get("name") for m in js.get("materials", [])],
                images=len(imgs), embedded_texture_bytes=ib,
                image_mime=[i.get("mimeType") for i in imgs],
                animations=len(js.get("animations", [])),
                skins=len(js.get("skins", [])),
                cameras=len(js.get("cameras", [])),
                vertex_attributes=sorted(attrs),
                has_COLOR_0="COLOR_0" in attrs, has_JOINTS_0="JOINTS_0" in attrs)


def reimport_verify(path):
    """Open it the way a consumer opens it: a fresh scene, nothing else loaded."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    ex = [o for o in bpy.data.objects if o.type != 'MESH']
    me = ms[0].data if ms else None
    mn, mx = world_bbox(ms) if ms else (Vector(), Vector())
    loose = 0
    if me:
        used = set()
        for p in me.polygons:
            used |= set(p.vertices)
        loose = len(me.vertices) - len(used)
    return dict(mesh_objects=len(ms), non_mesh_nodes=[o.name for o in ex],
                tris=tri_count(me) if me else 0,
                verts=len(me.vertices) if me else 0,
                armatures=len([o for o in bpy.data.objects if o.type == 'ARMATURE']),
                actions=len(bpy.data.actions), images=len(bpy.data.images),
                color_attributes=len(me.color_attributes) if me else 0,
                shape_keys=1 if (me and me.shape_keys) else 0,
                materials=sorted({m.name for m in me.materials if m}) if me else [],
                uv_layers=[l.name for l in me.uv_layers] if me else [],
                dims_m_xyz=[round(mx[i] - mn[i], 4) for i in range(3)],
                base_z=round(mn.z, 6),
                ngons=sum(1 for p in me.polygons if len(p.vertices) > 4) if me else 0,
                loose_verts=loose,
                image_bytes=[i.packed_file.size if i.packed_file else 0
                             for i in bpy.data.images])


def silhouette_report(before, after, label):
    import numpy as np
    per = {}
    for k in before:
        b, a = before[k], after[k]
        bi = int(b.sum())
        ai = int(a.sum())
        inter = int((b & a).sum())
        union = int((b | a).sum())
        per[k] = dict(px_before=bi, px_after=ai,
                      delta_frac=round((ai - bi) / float(bi), 4) if bi else 0.0,
                      added_px=int((a & ~b).sum()), lost_px=int((b & ~a).sum()),
                      iou=round(inter / float(union), 4) if union else 0.0)
    return {label: per,
            "worst_iou": round(min(v["iou"] for v in per.values()), 4),
            "mean_delta_frac": round(sum(v["delta_frac"] for v in per.values())
                                     / len(per), 4)}


# ================================================================= main =====
def main():
    t0 = time.time()
    st = build({})
    eng = st["eng"]

    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    blend_path = os.path.join(BLEND_DIR, "%s.blend" % K.ENGINE_ID)
    glb_path = os.path.join(OUT_DIR, "%s.glb" % K.ENGINE_ID)
    if not DRY:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
        b1 = blend_path + "1"
        if os.path.exists(b1):
            os.remove(b1)
        intact = export_static_glb(eng, glb_path)
        if not intact:
            raise SystemExit("TEMP-COPY LAW BROKEN: the exporter mutated the source")
        if sha256_file(st["src"]) != st["src_hash"]:
            raise SystemExit("SOURCE GLB MUTATED: %s" % st["src"])
        facts = glb_facts(glb_path)
        tris_after = tri_count(eng.data)
        verts_after = len(eng.data.vertices)
        ngons = sum(1 for p in eng.data.polygons if len(p.vertices) > 4)
        reimp = reimport_verify(glb_path)
    else:
        facts = {}
        tris_after = tri_count(eng.data)
        verts_after = len(eng.data.vertices)
        ngons = sum(1 for p in eng.data.polygons if len(p.vertices) > 4)
        reimp = {}

    sb_shape, sa_shape, sb_size, sa_size = st["sil"]
    sil = {}
    sil.update(silhouette_report(sb_shape, sa_shape, "shape_normalised"))
    sz = silhouette_report(sb_size, sa_size, "shipping_size")
    sil["shipping_size"] = sz["shipping_size"]
    sil["shipping_size_mean_delta_frac"] = sz["mean_delta_frac"]
    sil["note"] = (
        "shape_normalised scales BOTH silhouettes so the prop's own bbox height "
        "is 88 px, which removes the x2.4 scale fix from the comparison and "
        "measures only what the dressing changed.  shipping_size is each at its "
        "own shipping scale at the project's 25.88 px/m register, which is what "
        "a player sees.  Both are measured before the contract yaw so front is "
        "front on both.")

    cs = st["cellstats"]
    engine = {
        "regiment_tres": "stonehurler_regiment.tres",
        "display_name": K.DISPLAY,
        "source_glb": "assets/models/3d units/%s" % K.SOURCE_GLB,
        "source_sha256": st["src_hash"],
        "source_sha256_after_run": sha256_file(st["src"]),
        "glb": "assets/models/units/export/siege/horde/%s.glb" % K.ENGINE_ID,
        "blend": "assets/models/siege/horde/%s.blend" % K.ENGINE_ID,
        "tris_before": st["tris_before"],
        "tris_added_by_dressing": sum(s["tris"] for s in st["spawned"]),
        "tris_after": tris_after,
        "verts_after": verts_after,
        "tri_ceiling": K.TRI_CEILING,
        "under_ceiling": tris_after <= K.TRI_CEILING,
        "objects_before": st["objs_before"],
        "objects_after": 1,
        "verts_welded_away": st["welded"],
        "materials_before": st["mats_before"],
        "materials_after": [MAT_NAME],
        "material_note": (
            "the four flat Model Zoo materials collapse to ONE painted material.  "
            "This is the re-dress: the source carried Wood_Main/Wood_Dark/Rope/"
            "Stone as untextured base colours, and the class distinction now "
            "lives in the sheet instead of in four draw calls."),
        "scale_applied": K.SCALE,
        "scale_rationale": "kazan_spec.py sec 2 -- collision constant, crew stature, sibling engines",
        "source_forward": K.SOURCE_FORWARD,
        "yaw_applied_deg": K.YAW_DEG,
        "z_lift_m": round(st["z_lift"], 5),
        "dims_m_xyz": [round(v, 4) for v in st["dims"]],
        "bbox_min": [round(v, 4) for v in st["mn"]],
        "bbox_max": [round(v, 4) for v in st["mx"]],
        "arm_trim_z_native": K.ARM_TRIM_Z,
        "timber_recut": {"members": len(st["recuts"]),
                         "thicken": K.TIMBER_THICKEN, "taper": list(K.TIMBER_TAPER),
                         "worst_vertex_move_m": max(r["max_vertex_move_m"]
                                                    for r in st["recuts"]),
                         "rows": st["recuts"]},
        "dressing": st["spawned"],
        "sheet": {
            "png": K.SHEET.replace("\\", "/"),
            "wh": list(K.SHEET_WH),
            "cell": list(K.CELL),
            "sha256_before": st["sheet_hash_before"],
            "sha256_after": sha256_file(SHEET_PNG),
            "bytes_before": st["sheet_bytes_before"],
            "bytes_after": st["sheet_bytes_after"],
            "cell_was_blank": cs["blank_before"],
            "pixels_changed": st["sheet_changed"],
            "pixels_changed_outside_cell": st["sheet_outside"],
            "cell_mean_L": cs["mean_L"],
            "classes_painted": cs["classes_painted"],
            "war_paint": cs["glyphs"],
        },
        "uv": {
            "islands": len(st["islands"]),
            "packed_px_per_m": round(st["dens"], 2),
            "measured_px_per_m": st["tex"],
            "race_band_px_per_m": list(K.TEXEL_BAND),
            "note": ("islands are planar projections grouped by part and face "
                     "normal, shelf-packed at the highest density that fits the "
                     "cell -- the density is searched, not chosen.  Faces of one "
                     "part sharing one normal bucket may overlap inside their own "
                     "island; that is deliberate and harmless because every face "
                     "in an island is the same material class."),
        },
        "contact": {
            "parts": len(st["contact"]),
            "tolerance_m": 0.010,
            "floaters": [r["part"] for r in st["floaters"]],
            "below_ground": [r["part"] for r in st["below"]],
            "worst_gap_m": max(r["gap_m"] for r in st["contact"]),
            "note": ("BVH face-face overlap decides contact; the gap is the "
                     "two-way surface distance and is only reached by a part "
                     "that overlaps nothing.  Part ids map to names through "
                     "`dressing` and `kazan_spec.PLACEMENT`; "
                     "`tools/blender/siege/verify_kazan.py` prints the named "
                     "table."),
        },
        "silhouette": sil,
        "glb_facts": facts,
        "reimport": reimp,
        "glb_bytes": os.path.getsize(glb_path) if not DRY else 0,
        "source_mesh_fingerprint_intact": True,
    }

    band_lo = K.TEXEL_BAND[0] * (1 - K.TEXEL_BAND_SLACK)
    band_hi = K.TEXEL_BAND[1] * (1 + K.TEXEL_BAND_SLACK)
    med = st["tex"]["median"]
    gates = {
        "tris_under_ceiling": tris_after <= K.TRI_CEILING,
        "no_armature": reimp.get("armatures", 0) == 0,
        "no_actions": reimp.get("actions", 0) == 0,
        "no_color0": not facts.get("has_COLOR_0", False),
        "no_joints": not facts.get("has_JOINTS_0", False),
        "no_shape_keys": reimp.get("shape_keys", 0) == 0,
        "texture_under_1mb": facts.get("embedded_texture_bytes", 0) <= 1 << 20,
        "single_material": len(facts.get("materials", [MAT_NAME])) == 1,
        "uv_present": bool(reimp.get("uv_layers")),
        "no_ngons": ngons == 0 and reimp.get("ngons", 0) == 0,
        "base_at_z0": abs(reimp.get("base_z", 0.0)) < 1e-5,
        "single_mesh": reimp.get("mesh_objects", 1) == 1,
        "no_loose_verts": reimp.get("loose_verts", 0) == 0,
        "source_glb_unchanged": sha256_file(st["src"]) == st["src_hash"],
        "sheet_diff_inside_cell": st["sheet_outside"] == 0,
        "sheet_cell_was_blank": cs["blank_before"],
        "sheet_under_1mb": os.path.getsize(SHEET_PNG) <= 1 << 20,
        "cell_above_dark_blob_floor": cs["mean_L"] >= 60.0,
        # every glyph actually put paint down.  The SHIELD's fence (18-55 % of
        # the inscribed disc, `horde_shields.check_paint`) is deliberately NOT
        # imported: it exists because a mark under 18 % of a 0.5 m disc is
        # invisible at 44 px, and on this engine the widest painted member is
        # 5 px at that range, so no glyph on it is a 44 px feature at all.  The
        # paint here is close-view identity and the measured areas are reported
        # (rings 0.12, chevrons 0.18, cross_bars 0.17 of their square cells)
        # rather than judged against a fence written for a different object.
        "every_glyph_marked": all(g["area"] > 0.02 for g in cs["glyphs"]),
        "texel_density_in_race_band": band_lo <= med <= band_hi,
        "silhouette_changed": sil["worst_iou"] < 0.97,
        "fits_collision_box": (st["dims"][0] <= K.COLLISION_BOX[0]
                               and st["dims"][2] <= K.COLLISION_BOX[1]
                               and st["dims"][1] <= K.COLLISION_BOX[2]),
        "taller_than_its_crew": st["dims"][2] > K.GOBLIN_STATURE,
        "no_floating_parts": not st["floaters"],
        "nothing_below_ground": not st["below"],
    }
    if DRY:
        for k in ("no_armature", "no_actions", "no_color0", "no_joints",
                  "no_shape_keys", "texture_under_1mb", "single_material",
                  "uv_present", "base_at_z0", "single_mesh", "no_loose_verts"):
            gates[k] = None
    engine["gates"] = gates
    engine["PASS"] = all(v for v in gates.values() if v is not None)

    ok_lang, lang_rows = K.check_language()
    report = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "contract": "production/GLB_EXPORT_HANDOFF_2026-08-24.md 6a",
        "decree": "production/war_room/siege_weapons_decree_2026-08-25.md",
        "spec": "tools/blender/siege/kazan_spec.py",
        "race": K.RACE,
        "px_per_m_at_44px_read": PX_PER_M,
        "engines": {K.ENGINE_ID: engine},
        "manifest_patch": {
            "units": {
                K.ENGINE_ID: {
                    "race": K.RACE,
                    "mount": False,
                    "engine_glb": "res://assets/models/units/export/siege/horde/%s.glb"
                                  % K.ENGINE_ID,
                }
            }
        },
        "language_fences": [{"check": a, "pass": b, "note": c}
                            for a, b, c in lang_rows],
        "language_fences_pass": ok_lang,
        "wiring_defects": [],
        "contract_notes": [],
        "seconds": round(time.time() - t0, 1),
        "verified": engine["PASS"] and ok_lang,
    }
    report["wiring_defects"].append({
        "regiment": "stonehurler_regiment.tres",
        "measured": ("artillery_model -> artillery_catapult.tscn (great_catapult.glb) "
                     "at artillery_model_scale (1,1,1); the source prop is "
                     "0.672 x 0.912 x 0.594 m, i.e. 0.91 m long"),
        "expected": ("artillery_formation.gd:229-230 sizes every piece's collision as "
                     "Vector3(2.0, 1.5, 3.0) * model_scale -- 'Artillery is roughly "
                     "2x1x3 meters'.  The shipped catapult is 3.3x shorter than the "
                     "box the engine builds for it and shorter than the 1.204 m "
                     "goblins crewing it."),
        "action": ("FIXED IN THE MESH here (scale x2.40 baked into the export, "
                   "kazan_spec.py sec 2), NOT in the .tres -- battle_system/ is "
                   "read-only to this tool.  A consumer of engine_glb must keep "
                   "artillery_model_scale at (1,1,1) for this unit or it will "
                   "double-apply."),
    })
    report["contract_notes"] += [
        ("6a says forward -Y, and artillery_formation.gd already branches on "
         "_using_engine_glb to skip the legacy +PI.  This export faces -Y; a "
         "consumer must NOT re-add the legacy +PI."),
        ("6a's texture clause is met by PAINTING rather than vacuously: the human "
         "guns embed 0 bytes because their whole-square UVs are unpaintable.  "
         "This engine is re-unwrapped and carries a real cell in the race sheet, "
         "so its embedded texture is the first non-zero one in the siege class."),
        ("`assets/models/units/horde/textures/sheet_orc.png` was bit-identical to "
         "`assets/textures/units/hd_units_sheet.png` before this run and is NOT "
         "written here (only the path every orc config names is).  The mirror is "
         "now one cell behind; nothing samples the engine's cell through it, so "
         "no orc unit changes, but the duplicate is worth retiring."),
        ("the engine carries NO crew geometry and NO crew empties -- "
         "ArtilleryFormation places the arc procedurally (6a)."),
    ]

    if not DRY:
        with open(os.path.join(OUT_DIR, "SIEGE_EXPORT_REPORT.json"), "w") as f:
            json.dump(report, f, indent=1)
    print(json.dumps({k: v for k, v in gates.items()}, indent=1))
    log("tris %d -> %d (ceiling %d)  |  %s"
        % (st["tris_before"], tris_after, K.TRI_CEILING,
           "PASS" if report["verified"] else "FAIL"))
    print("###BUILD_OK###" if report["verified"] else "###BUILD_FAIL###")


main()
