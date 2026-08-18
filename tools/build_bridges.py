"""
build_bridges.py -- PSX-style medieval wooden bridges for Broken Provinces: Dark Shadows.

Re-runnable from an empty scene. Headless only:
    "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --factory-startup ^
        --python D:/Projects/BP_RTS_Dark_Shadows/tools/build_bridges.py

Builds bridge_wood_a/b/c.glb into assets/models/bridges/, verifies each by fresh
re-import of the written GLB, and renders one 800x600 solid preview each.

CONTRACT (game side)
  - Origin = deck-centre midspan, at y=0 (water surface). Game places by origin.
  - Bridge length runs along local +X. +X is the crossing direction.
  - Deck 6.0 m wide. Deck top +1.2 m at the ends of every variant.
  - Support posts reach y=-3.5 m (sunk into riverbed).
  - 2 m end aprons ramp from deck top down to y=0.
  - One mesh object per file, named the file stem. All transforms applied.
  - AABB must be tight: the game builds a box collider from it. No stray verts.

AXIS NOTE: built in Blender space (X=length, Y=width, Z=up). The glTF exporter's
default +Y-up conversion maps Blender X->glTF X and Blender Z->glTF Y, so the
"+X crossing / +Y up" contract above holds in the exported file.
"""

import bpy
import bmesh
import os
import math
import sys
from mathutils import Vector, Matrix

# ----------------------------------------------------------------------------- config
OUT_DIR = r"D:/Projects/BP_RTS_Dark_Shadows/assets/models/bridges"
PREVIEW_DIR = os.path.join(OUT_DIR, "previews")

DECK_W = 6.0            # full deck width (Y)
DECK_HW = DECK_W * 0.5
DECK_T = 0.22           # deck plank slab thickness
DECK_END_Y = 1.2        # deck top height at both ends, every variant
APRON_LEN = 2.0
POST_BOTTOM = -3.5
RAIL_H = 0.9            # rail top above deck top
PLANK_GAP = 0.03        # gap between plank slabs (avoids coplanar z-fight)

# dark aged wood, 3 tones. metallic 0, roughness 1, no texture.
MATS = {
    "WoodPlank":    (0.235, 0.170, 0.110),
    "WoodPlankAlt": (0.315, 0.235, 0.155),
    "WoodBeam":     (0.150, 0.108, 0.072),
}


# ----------------------------------------------------------------------------- geometry kernel
class Builder:
    """Accumulates hexahedra (8-corner solids) into one flat-shaded mesh."""

    HEX_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5))

    def __init__(self):
        self.verts = []
        self.faces = []          # (idx tuple, material name)
        self.solids = 0

    # -- core ---------------------------------------------------------------
    def hex(self, corners, mat):
        """corners: 8 world-space points in canonical order
        [(-u-v-w),(+u-v-w),(+u+v-w),(-u+v-w),(-u-v+w),(+u-v+w),(+u+v+w),(-u+v+w)]
        Winding is auto-corrected from the signed volume, so caller handedness
        cannot silently invert normals (blender_lessons #27 guard)."""
        assert len(corners) == 8
        base = len(self.verts)
        pts = [Vector(c) for c in corners]
        self.verts.extend(pts)

        vol = self._signed_volume(pts)
        if abs(vol) < 1e-7:
            raise ValueError("degenerate solid, volume=%.3e" % vol)
        flip = vol < 0.0
        for f in self.HEX_FACES:
            idx = tuple(base + i for i in (f[::-1] if flip else f))
            self.faces.append((idx, mat))
        self.solids += 1

    @classmethod
    def _signed_volume(cls, pts):
        """Divergence theorem over the 6 quads, fan-triangulated."""
        total = 0.0
        for f in cls.HEX_FACES:
            a, b, c, d = (pts[i] for i in f)
            for tri in ((a, b, c), (a, c, d)):
                p, q, r = tri
                total += p.dot(q.cross(r))
        return total / 6.0

    # -- convenience emitters ----------------------------------------------
    def box(self, cx, cy, cz, sx, sy, sz, mat):
        """Axis-aligned box by centre + full size."""
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        c = []
        for w in (-hy, hy):
            for (u, v) in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
                c.append((cx + u, cy + w, cz + v))
        self.hex(c, mat)

    def beam(self, p0, p1, thick, width, mat):
        """Solid beam centred on the p0->p1 segment. thick = along local up,
        width = along local side. End faces are perpendicular to the axis."""
        p0, p1 = Vector(p0), Vector(p1)
        axis = (p1 - p0)
        L = axis.length
        if L < 1e-6:
            raise ValueError("zero-length beam")
        axis = axis / L
        ref = Vector((0, 0, 1))
        if abs(axis.dot(ref)) > 0.99:
            ref = Vector((1, 0, 0))
        side = axis.cross(ref).normalized()
        up = side.cross(axis).normalized()
        hu, hw = thick * 0.5, width * 0.5
        c = []
        for sw in (-hw, hw):
            for (su, sv) in ((0, -hu), (1, -hu), (1, hu), (0, hu)):
                base = p0 if su == 0 else p1
                c.append(base + up * sv + side * sw)
        self.hex(c, mat)

    def slab(self, x0, x1, z0_top, z1_top, thick, hw, mat, y0=None, y1=None):
        """Wedge/slab with VERTICAL end faces: top edge runs (x0,z0_top)->(x1,z1_top),
        bottom edge sits `thick` below. Keeps X extents exact (tight AABB)."""
        a = -hw if y0 is None else y0
        b = hw if y1 is None else y1
        c = []
        for w in (a, b):
            c.append((x0, w, z0_top - thick))
            c.append((x1, w, z1_top - thick))
            c.append((x1, w, z1_top))
            c.append((x0, w, z0_top))
        self.hex(c, mat)

    # -- continuous lofted strip -------------------------------------------
    def _quad(self, i0, i1, i2, i3, mat, want):
        """Append one quad from EXISTING vertex indices, oriented so its normal
        agrees with `want`. strip() shares vertices between segments, so its
        faces cannot be winding-checked by the signed-volume route hex() uses."""
        p = [self.verts[i] for i in (i0, i1, i2, i3)]
        n = (p[2] - p[0]).cross(p[3] - p[1])
        if n.length < 1e-9:
            raise ValueError("degenerate quad in strip")
        idx = (i0, i1, i2, i3)
        if n.dot(Vector(want)) < 0.0:
            idx = idx[::-1]
        self.faces.append((idx, mat))

    def strip(self, nodes, y0, y1, thick, mat_side, mat_top=None):
        """ONE continuous bent solid running along +X.

        `nodes` is [(x, z_top), ...] sampled off a SMOOTH curve. Consecutive
        segments SHARE their ring vertices, so the deck, its fascia and its
        underside are each an unbroken run and the silhouette is a real curve --
        not a stack of independent boxes butted end to end. Cross-section is a
        rectangle in the Y-Z plane and the end caps are vertical, which keeps
        the X extents exact for the collider AABB.

        mat_top may be a callable(segment_index) so plank tone can alternate
        along the run WITHOUT splitting the geometry.
        """
        assert len(nodes) >= 2
        if mat_top is None:
            mat_top = mat_side
        rings = []
        for (x, zt) in nodes:
            b = len(self.verts)
            self.verts.extend([
                Vector((x, y0, zt - thick)),   # 0 bottom near
                Vector((x, y1, zt - thick)),   # 1 bottom far
                Vector((x, y1, zt)),           # 2 top far
                Vector((x, y0, zt)),           # 3 top near
            ])
            rings.append((b, b + 1, b + 2, b + 3))

        for i in range(len(rings) - 1):
            a, c = rings[i], rings[i + 1]
            mt = mat_top(i) if callable(mat_top) else mat_top
            self._quad(a[3], a[2], c[2], c[3], mt, (0, 0, 1))         # top
            self._quad(a[0], a[1], c[1], c[0], mat_side, (0, 0, -1))  # underside
            self._quad(a[0], a[3], c[3], c[0], mat_side, (0, -1, 0))  # near fascia
            self._quad(a[1], a[2], c[2], c[1], mat_side, (0, 1, 0))   # far fascia
        f, l = rings[0], rings[-1]
        self._quad(f[0], f[1], f[2], f[3], mat_side, (-1, 0, 0))
        self._quad(l[0], l[1], l[2], l[3], mat_side, (1, 0, 0))
        self.strips = getattr(self, "strips", 0) + 1

    # -- finish -------------------------------------------------------------
    def clamp_z_floor(self, z):
        """Trim everything flat at the riverbed plane. The battered post beams
        have end caps tilted off vertical, so their corners poke a couple of cm
        below POST_BOTTOM; that widens the AABB the game turns into a collider.
        Only buried geometry is touched."""
        n = 0
        for v in self.verts:
            if v.z < z:
                v.z = z
                n += 1
        return n

    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bverts = [bm.verts.new(v) for v in self.verts]
        bm.verts.index_update()
        slots = sorted(MATS.keys())
        for idx, mat in self.faces:
            f = bm.faces.new([bverts[i] for i in idx])
            f.material_index = slots.index(mat)
            f.smooth = False
        bm.faces.index_update()
        bm.to_mesh(me)
        bm.free()

        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        for mname in slots:
            me.materials.append(_material(mname))
        me.shade_flat()
        return obj


def _material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    r, g, b = MATS[name]
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    m.diffuse_color = (r, g, b, 1.0)      # workbench preview colour
    return m


# ----------------------------------------------------------------------------- shared parts
def add_aprons(B, span_half):
    """Ramps from deck top (DECK_END_Y) down to y=0 over APRON_LEN, both ends.
    Vertical end faces keep the X extreme exact at span_half + APRON_LEN."""
    for s in (-1, 1):
        x_in = s * span_half
        x_out = s * (span_half + APRON_LEN)
        B.slab(x_in, x_out, DECK_END_Y, 0.0, DECK_T, DECK_HW, "WoodPlankAlt")
        # apron kerbs (low edge lips) - reads as a ramp, not a floating plate
        for sy in (-1, 1):
            B.slab(x_in, x_out, DECK_END_Y + 0.18, 0.16, 0.30, 0,
                   "WoodBeam", y0=sy * (DECK_HW - 0.28), y1=sy * DECK_HW)


def arc_z(x, half=7.0, z_end=DECK_END_Y, z_mid=1.8):
    """Deck-top height on a true CIRCULAR arc through (+-half, z_end) and
    (0, z_mid). Continuous and smooth -- sample it, do not step it.
    R = (h^2 + s^2) / 2h for rise h over half-span s."""
    h = z_mid - z_end
    R = (h * h + half * half) / (2.0 * h)
    x = max(-half, min(half, x))
    return z_mid - (R - math.sqrt(max(0.0, R * R - x * x)))


def arc_nodes(n, half=7.0, z_end=DECK_END_Y, z_mid=1.8, dz=0.0):
    """n segments -> n+1 sample points along the arc, offset vertically by dz."""
    return [(-half + 2.0 * half * i / n, arc_z(-half + 2.0 * half * i / n,
                                               half, z_end, z_mid) + dz)
            for i in range(n + 1)]


def add_bent(B, x, deck_bottom_z, batter_out=0.48, post_w=0.34, z_top=None):
    """One trestle bent: battered post pair + cap beam + sway X-brace.
    Posts batter OUTWARD going down (reference: timber trestle bents lean
    ~1 in/ft) but the OUTER CORNER of the tilted bottom end cap must stay
    inside +-DECK_HW, or it widens the AABB the game colliders from.
    bot_y + (post_w/2) must clear 3.0."""
    top_y = 2.28
    bot_y = top_y + batter_out                       # 2.76; +0.17 cap = 2.93
    assert bot_y + post_w * 0.5 <= DECK_HW - 0.05, "bent would widen the AABB"
    # z_top override lets a caller seat the cap beam UP INTO the stringer it
    # carries. The default leaves a 0.10 m standoff, which is what A and C were
    # approved with -- do not change it for them.
    if z_top is None:
        z_top = deck_bottom_z - 0.10
    for s in (-1, 1):
        B.beam((x, s * top_y, z_top), (x, s * bot_y, POST_BOTTOM),
               post_w, post_w, "WoodBeam")
    # cap beam under the deck, across the bent
    B.box(x, 0.0, z_top - 0.14, 0.42, DECK_W - 0.10, 0.28, "WoodBeam")
    # sway X-brace between the two legs
    z_hi = z_top - 0.55
    z_lo = POST_BOTTOM + 0.45
    for s in (-1, 1):
        B.beam((x, -s * (top_y - 0.05), z_hi), (x, s * (bot_y - 0.05), z_lo),
               0.16, 0.16, "WoodBeam")


def add_deck(B, segs):
    """segs: list of (x0, x1, ztop0, ztop1). Alternating plank tones."""
    for i, (x0, x1, z0, z1) in enumerate(segs):
        mat = "WoodPlank" if i % 2 == 0 else "WoodPlankAlt"
        B.slab(x0 + PLANK_GAP * 0.5, x1 - PLANK_GAP * 0.5, z0, z1,
               DECK_T, DECK_HW, mat)


def add_stringers(B, segs, chunks, y_off=2.05, h=0.34, w=0.26):
    """Longitudinal under-deck stringers, coarsely following the deck profile."""
    n = len(segs)
    per = max(1, n // chunks)
    i = 0
    while i < n:
        j = min(n, i + per)
        x0 = segs[i][0]
        x1 = segs[j - 1][1]
        z0 = segs[i][2] - DECK_T
        z1 = segs[j - 1][3] - DECK_T
        for s in (-1, 1):
            B.slab(x0, x1, z0, z1, h, 0, "WoodBeam",
                   y0=s * (y_off - w * 0.5), y1=s * (y_off + w * 0.5))
        i = j


def _profile_z(segs, x):
    """Deck-top height at x (clamped to the span)."""
    for (x0, x1, z0, z1) in segs:
        if x0 - 1e-6 <= x <= x1 + 1e-6:
            t = 0.0 if x1 - x0 < 1e-9 else (x - x0) / (x1 - x0)
            return z0 + (z1 - z0) * t
    return segs[0][2] if x < segs[0][0] else segs[-1][3]


def add_rail_posts(B, segs, xs, size=0.20):
    out = []
    for x in xs:
        zt = _profile_z(segs, x)
        for s in (-1, 1):
            y = s * (DECK_HW - 0.18)
            B.box(x, y, zt + RAIL_H * 0.5, size, size, RAIL_H + 0.10, "WoodBeam")
            out.append((x, y, zt))
    return out


# ----------------------------------------------------------------------------- variants
def build_a():
    """Straight plank bridge, 14 m span, 18 m footprint."""
    B = Builder()
    span, half = 14.0, 7.0
    n = 7
    segs = [(-half + i * span / n, -half + (i + 1) * span / n,
             DECK_END_Y, DECK_END_Y) for i in range(n)]

    add_deck(B, segs)
    add_stringers(B, segs, 1)
    add_aprons(B, half)

    for x in (-4.0, 4.0):
        add_bent(B, x, DECK_END_Y - DECK_T - 0.34)

    # low side rails: continuous cap + posts
    posts_x = [-6.2, -2.1, 2.1, 6.2]
    add_rail_posts(B, segs, posts_x)
    for s in (-1, 1):
        y = s * (DECK_HW - 0.18)
        B.box(0.0, y, DECK_END_Y + RAIL_H, span - 0.4, 0.24, 0.20, "WoodBeam")
        B.box(0.0, y, DECK_END_Y + RAIL_H * 0.48, span - 0.4, 0.16, 0.14, "WoodPlank")
    return "bridge_wood_a", B


def build_b():
    """Arched: 7 quantized flat plank steps, crest +1.8 m. X-braced rails."""
    B = Builder()
    half = 7.0
    DECK_SEGS = 14          # 14 x 1.0 m planks over the 14 m span
    RIB_SEGS = 7            # under-beams and rails: half the sampling, same curve

    # --- deck: ONE continuous bent solid, vertices shared segment to segment.
    # Plank tone alternates per top face, so the boards read without the
    # geometry being cut into separate boxes.
    deck = arc_nodes(DECK_SEGS, half)
    B.strip(deck, -DECK_HW, DECK_HW, DECK_T, "WoodBeam",
            mat_top=lambda i: "WoodPlank" if i % 2 == 0 else "WoodPlankAlt")

    # --- arched stringers: same curve, seated 0.04 m up into the deck underside
    # so they penetrate rather than sit coplanar with it.
    ST_H, ST_W, ST_Y = 0.34, 0.26, 2.05
    ribs = arc_nodes(RIB_SEGS, half, dz=-DECK_T + 0.04)
    for s in (-1, 1):
        B.strip(ribs, s * ST_Y - ST_W * 0.5, s * ST_Y + ST_W * 0.5,
                ST_H, "WoodBeam")

    add_aprons(B, half)

    # --- bents: posts VERTICAL-ish (battered, as before), cap beam seated up
    # into the stringer it carries so there is no floating gap under the arch.
    for x in (-4.0, 4.0):
        rib_bottom = arc_z(x, half) - DECK_T + 0.04 - ST_H
        add_bent(B, x, 0.0, z_top=rib_bottom + 0.06)

    # --- rails: top run is a BENT strip on the same arc, not a stepped chain.
    posts_x = [-6.2, -2.1, 2.1, 6.2]
    rail = arc_nodes(RIB_SEGS, half, dz=RAIL_H)
    for s in (-1, 1):
        y = s * (DECK_HW - 0.18)
        B.strip(rail, y - 0.11, y + 0.11, 0.18, "WoodBeam")
        # rail posts, vertical, standing off the curved deck up to the curved rail
        for x in posts_x:
            zt = arc_z(x, half)
            B.box(x, y, zt + RAIL_H * 0.5, 0.20, 0.20, RAIL_H + 0.10, "WoodBeam")
        # X bracing in the outer bays only (tri budget)
        for (xa, xb) in [(posts_x[0], posts_x[1]), (posts_x[-2], posts_x[-1])]:
            za, zb = arc_z(xa, half), arc_z(xb, half)
            B.beam((xa, y, za + 0.10), (xb, y, zb + RAIL_H - 0.12),
                   0.12, 0.12, "WoodPlank")
            B.beam((xa, y, za + RAIL_H - 0.12), (xb, y, zb + 0.10),
                   0.12, 0.12, "WoodPlank")
    return "bridge_wood_b", B


def build_c():
    """Long rope-and-plank: 20 m span (24 m footprint), 3 bents, sag then rise."""
    B = Builder()
    span, half = 20.0, 10.0
    heights = [1.20, 1.04, 0.96, 1.02, 1.16, 1.30, 1.28, 1.20]
    n = len(heights)
    segs = [(-half + i * span / n, -half + (i + 1) * span / n, h, h)
            for i, h in enumerate(heights)]

    add_deck(B, segs)
    for i in range(n - 1):
        x = segs[i][1]
        za, zb = heights[i], heights[i + 1]
        lo, hi = min(za, zb) - DECK_T, max(za, zb)
        # only close a step that actually opens a visible slot (tri budget)
        if hi - lo > DECK_T + 0.10:
            B.box(x, 0.0, (lo + hi) * 0.5, 0.14, DECK_W, hi - lo, "WoodBeam")

    add_stringers(B, segs, 4)
    add_aprons(B, half)

    for x in (-6.6, 0.0, 6.6):
        add_bent(B, x, min(heights) - DECK_T - 0.34)

    # rope-run rails: two thin runs per side threaded through uprights
    posts_x = [-8.6, -4.3, 0.0, 4.3, 8.6]
    add_rail_posts(B, segs, posts_x, size=0.18)
    for s in (-1, 1):
        y = s * (DECK_HW - 0.18)
        runs = [(RAIL_H, 0.09), (RAIL_H * 0.52, 0.07)]
        # a rope run is taut: 3 long straight chunks between the outer uprights,
        # not one per bay. Cheaper AND more correct than following every wobble.
        anchors = [-half, posts_x[1], posts_x[-2], half]
        for (hgt, th) in runs:
            for (xa, xb) in zip(anchors[:-1], anchors[1:]):
                za = _profile_z(segs, xa) + hgt
                zb = _profile_z(segs, xb) + hgt
                B.slab(xa, xb, za, zb, th, 0, "WoodPlank",
                       y0=y - th * 0.5, y1=y + th * 0.5)
    return "bridge_wood_c", B


SPECS = {
    # name: (dim_x, dim_y, dim_z_min, dim_z_max, tri_lo, tri_hi)
    "bridge_wood_a": dict(x=18.0, y=6.0, zmin=-3.5, zmax=1.2 + RAIL_H + 0.10),
    "bridge_wood_b": dict(x=18.0, y=6.0, zmin=-3.5, zmax=1.8 + RAIL_H + 0.10),
    "bridge_wood_c": dict(x=24.0, y=6.0, zmin=-3.5, zmax=1.30 + RAIL_H + 0.10),
}
TRI_LO, TRI_HI = 200, 800
TOL = 0.2


# ----------------------------------------------------------------------------- export / verify / render
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_glb(obj, path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    kw = dict(filepath=path, export_format='GLB', use_selection=True,
              export_yup=True, export_apply=True)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = {k: v for k, v in kw.items() if k in props}
    bpy.ops.export_scene.gltf(**kw)


def mesh_stats(objs):
    tris = verts = 0
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    ngons = 0
    loose = 0
    for o in objs:
        me = o.data
        verts += len(me.vertices)
        used = set()
        for p in me.polygons:
            tris += len(p.vertices) - 2
            if len(p.vertices) > 4:
                ngons += 1
            used.update(p.vertices)
        loose += len(me.vertices) - len(used)
        for v in me.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    return dict(tris=tris, verts=verts, lo=lo, hi=hi, ngons=ngons, loose=loose)


def doubles_count(obj, eps=1e-4):
    seen = {}
    dup = 0
    for v in obj.data.vertices:
        k = tuple(round(c / eps) for c in v.co)
        if k in seen:
            dup += 1
        seen[k] = 1
    return dup


def _coincident_faces(me):
    """Count back-to-back face pairs. Chunked runs (rail caps, stringers,
    rope runs) butt end to end, so their shared end faces are buried between
    two solids: invisible, but they are wasted tris and worth reporting.
    Keyed on the SORTED welded corner set, so winding does not hide a pair."""
    seen = {}
    n = 0
    for f in me.polygons:
        k = tuple(sorted(tuple(round(c, 4) for c in me.vertices[i].co)
                         for i in f.vertices))
        if k in seen:
            n += 1
        seen[k] = 1
    return n


def verify(name, path):
    """Fresh re-import of the WRITTEN glb, then measure. Returns (ok, report)."""
    reset()
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    spec = SPECS[name]
    st = mesh_stats(meshes)
    lo, hi = st["lo"], st["hi"]
    dim = hi - lo
    # glTF is Y-up: imported back into Blender it is Z-up again, so axes match build space.
    checks = []
    checks.append(("one mesh object", len(meshes) == 1, "%d" % len(meshes)))
    checks.append(("root name", any(o.name == name for o in meshes),
                   ",".join(o.name for o in meshes)))
    checks.append(("tri count %d-%d" % (TRI_LO, TRI_HI),
                   TRI_LO <= st["tris"] <= TRI_HI, str(st["tris"])))
    checks.append(("len X = %.1f" % spec["x"], abs(dim.x - spec["x"]) <= TOL,
                   "%.3f" % dim.x))
    checks.append(("width Y = %.1f" % spec["y"], abs(dim.y - spec["y"]) <= TOL,
                   "%.3f" % dim.y))
    checks.append(("z min = %.2f" % spec["zmin"], abs(lo.z - spec["zmin"]) <= TOL,
                   "%.3f" % lo.z))
    checks.append(("z max <= %.2f" % spec["zmax"], hi.z <= spec["zmax"] + TOL,
                   "%.3f" % hi.z))
    checks.append(("origin midspan X", abs((lo.x + hi.x) * 0.5) <= 0.02,
                   "%.4f" % ((lo.x + hi.x) * 0.5)))
    checks.append(("origin centred Y", abs((lo.y + hi.y) * 0.5) <= 0.02,
                   "%.4f" % ((lo.y + hi.y) * 0.5)))
    checks.append(("obj transform identity",
                   all(abs(v) < 1e-5 for v in meshes[0].location) and
                   all(abs(s - 1.0) < 1e-5 for s in meshes[0].scale),
                   "loc=%s scl=%s" % (tuple(round(v, 4) for v in meshes[0].location),
                                      tuple(round(v, 4) for v in meshes[0].scale))))
    checks.append(("no n-gons", st["ngons"] == 0, str(st["ngons"])))
    checks.append(("no loose verts", st["loose"] == 0, str(st["loose"])))

    me = meshes[0].data
    # Y-mirror symmetry of the raw vertex SET. Every bridge here is symmetric
    # across the crossing axis by construction; an off-by-one in any `for s in
    # (-1, 1)` loop survives every extents check but not this one.
    S = {tuple(round(c, 4) for c in v.co) for v in me.vertices}
    Mi = {(a, round(-b, 4), c) for (a, b, c) in S}
    checks.append(("Y-mirror symmetric", len(S ^ Mi) == 0, "%d odd" % len(S ^ Mi)))
    degen = sum(1 for f in me.polygons if f.area < 1e-6)
    checks.append(("no zero-area polys", degen == 0, str(degen)))
    checks.append(("3 materials, all used",
                   len(me.materials) == 3 and
                   len({f.material_index for f in me.polygons}) == 3,
                   "%d mats / %d used" % (len(me.materials),
                                          len({f.material_index for f in me.polygons}))))
    st["coincident"] = _coincident_faces(me)

    if name == "bridge_wood_b":
        # The rejected version was a stack of offset boxes. Measure the delivered
        # deck instead of trusting it: drop rays onto the centreline and require
        # (a) the surface to sit on the circular arc, and (b) NO vertical step
        # between adjacent samples. A stepped deck shows ~0.20 m jumps here.
        o = meshes[0]
        inv = o.matrix_world.inverted()
        hits = []
        for k in range(57):
            x = -7.0 + 14.0 * k / 56.0
            org = inv @ Vector((x, 0.0, 6.0))
            d = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
            ok_h, loc, _nrm, _idx = o.ray_cast(org, d)
            hits.append((x, (o.matrix_world @ loc).z if ok_h else None))
        missed = sum(1 for _x, z in hits if z is None)
        err = max(abs(z - arc_z(x)) for x, z in hits if z is not None)
        steps = [abs(hits[i + 1][1] - hits[i][1]) for i in range(len(hits) - 1)
                 if hits[i][1] is not None and hits[i + 1][1] is not None]
        checks.append(("deck fully hit", missed == 0, "%d missed" % missed))
        checks.append(("deck on the arc <=0.02", err <= 0.02, "%.4f m" % err))
        checks.append(("no deck step >0.05", max(steps) <= 0.05,
                       "max step %.4f m" % max(steps)))
        checks.append(("deck crest = 1.80",
                       abs(max(z for _x, z in hits if z is not None) - 1.80) <= 0.02,
                       "%.3f" % max(z for _x, z in hits if z is not None)))
        st["deck_err"] = err
        st["deck_step"] = max(steps)
    ok = all(bool(c[1]) for c in checks)
    return ok, dict(checks=checks, stats=st, dim=dim, lo=lo, hi=hi)


def render_preview(name, glb_path, out_png):
    reset()
    bpy.ops.import_scene.gltf(filepath=glb_path)
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    st = mesh_stats(objs)
    ctr = (st["lo"] + st["hi"]) * 0.5
    span = max(st["hi"] - st["lo"])

    sc = bpy.context.scene
    sc.render.resolution_x = 800
    sc.render.resolution_y = 600
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = out_png

    cam_data = bpy.data.cameras.new("prev_cam")
    cam_data.lens = 55
    cam = bpy.data.objects.new("prev_cam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    d = span * 1.25
    cam.location = Vector((ctr.x - d * 0.62, ctr.y - d * 0.72, ctr.z + d * 0.42))
    direction = ctr - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    sun_d = bpy.data.lights.new("sun", 'SUN')
    sun_d.energy = 4.0
    sun = bpy.data.objects.new("sun", sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), 0.0, math.radians(38))

    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.50, 0.58, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

    # workbench (fast, flat, shows material base colours); Cycles CPU fallback.
    try:
        sc.render.engine = 'BLENDER_WORKBENCH'
        sh = sc.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'MATERIAL'
        sh.show_shadows = True
        sh.show_cavity = True
        bpy.ops.render.render(write_still=True)
        if os.path.exists(out_png):
            return "workbench"
    except Exception as e:
        print("   workbench render failed: %s" % e)
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.cycles.device = 'CPU'
    bpy.ops.render.render(write_still=True)
    return "cycles"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    results = []
    for fn in (build_a, build_b, build_c):
        reset()
        name, B = fn()
        trimmed = B.clamp_z_floor(POST_BOTTOM)
        obj = B.to_object(name)
        bpy.context.view_layer.update()
        path = os.path.join(OUT_DIR, name + ".glb")
        export_glb(obj, path)
        print("BUILT  %s  solids=%d  quads=%d  z-floor-trimmed=%d  (pre-export)" %
              (name, B.solids, len(B.faces), trimmed))

        ok, rep = verify(name, path)
        png = os.path.join(PREVIEW_DIR, name + ".png")
        eng = render_preview(name, path, png)
        results.append((name, ok, rep, png, eng))

    print("\n" + "=" * 78)
    print("VERIFICATION (fresh re-import of written GLB)")
    print("=" * 78)
    allok = True
    for name, ok, rep, png, eng in results:
        st, lo, hi, dim = rep["stats"], rep["lo"], rep["hi"], rep["dim"]
        print("\n%s   %s" % (name, "PASS" if ok else "FAIL"))
        print("  tris=%d verts=%d  dim=(%.3f, %.3f, %.3f)  buried_face_pairs=%d" %
              (st["tris"], st["verts"], dim.x, dim.y, dim.z,
               st.get("coincident", -1)))
        print("  aabb  min=(%.3f, %.3f, %.3f)  max=(%.3f, %.3f, %.3f)" %
              (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z))
        print("  preview=%s  engine=%s  exists=%s" %
              (png, eng, os.path.exists(png)))
        for label, good, val in rep["checks"]:
            print("    [%s] %-24s %s" % ("ok" if good else "XX", label, val))
        allok = allok and ok
    print("\nALL CHECKS: %s" % ("PASS" if allok else "FAIL"))
    return 0 if allok else 1


if __name__ == "__main__":
    main()
