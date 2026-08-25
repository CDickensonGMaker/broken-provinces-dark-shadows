"""THE GLB EXPORT LAYER for the 3D battle renderer (contract:
`production/GLB_EXPORT_HANDOFF_2026-08-24.md`, decree
`production/war_room/d1_renderer_decree_2026-08-24.md`).

Everything here runs on TEMP COPIES.  No source object, mesh, image, action or
armature is ever written to, and no `.blend` is ever saved -- the driver
re-hashes every source file it opened and refuses to report success if one moved.

WHAT THIS PRODUCES, per unit-tier-variant config
------------------------------------------------
ONE mesh object -- body + armour + helm + weapon(s) (+ mount, for cavalry) --
skinned to ONE armature, with

  * ONE material and ONE image.  The body sheet, any secondary atlas (the
    weapon atlas) and every FLAT (imageless) material's base colour are composed
    into a single per-unit atlas at export time.  The canvas is EXTENDED
    DOWNWARD so every original texel keeps its pixel coordinates -- the same
    move the lizard and horde sheets already use -- and the primary UVs are a
    pure `v` rescale.  Unsampled texels are then blanked exactly as
    `shrink_unit_sheet.py` does, which is what brings the cavalry blend's
    1.64 MB packed sheet under the 1 MB texture law without touching a source.
  * COLOR_0 carrying the 2-bone skin: R = idx0/255, G = w0, B = idx1/255,
    A = w1 (handoff section 2.4).

MEASURED FACTS THIS FILE IS BUILT ON (2026-08-25, Blender 5.0.1) -- each one was
established by exporting and parsing the GLB's own accessors, never assumed:

  1. A `FLOAT_COLOR` colour attribute survives the glTF exporter EXACTLY: it is
     written as normalized UNSIGNED_SHORT and the values come back bit-for-bit
     (0.06667 in -> 0.06667 out).  A `BYTE_COLOR` attribute does NOT -- the test
     payload came back as (1,1,1,1) on every loop.  Blender byte colours are
     sRGB and the exporter transfer function eats them.  **Skin data must go in
     a FLOAT_COLOR attribute.**  See `pack_color0`.
  2. `export_all_vertex_colors=True` emits COLOR_1, COLOR_2... as well, and any
     colour attribute already on a source mesh (the cavalry `horse` carries one)
     can take the COLOR_0 slot.  We delete every colour attribute on the copy
     and export with `export_vertex_color='ACTIVE'`,
     `export_all_vertex_colors=False`.
  3. For a SKINNED mesh the glTF spec says the mesh node's transform is IGNORED,
     and Blender's exporter therefore bakes object AND armature-object
     transforms into the vertex data.  The exported positions are the Blender
     WORLD rest positions with the Y-up conversion (x, z, -y) applied.
     **So the armature object's scale is NOT inherited by a consumer that takes
     the bare ArrayMesh out of the GLB (which is what a MultiMesh does) -- it is
     already baked in.**  Handoff rule 2.6 says the engine inherits race scale
     from the node transform; measured, it does not.  Flagged, and the manifest
     publishes `armature_scale` AND `scale_baked_into_vertices: true` so the
     renderer cannot apply it twice.
"""
import hashlib
import io
import json
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, HERE)
import unit_lib as L                                                  # noqa: E402
from PIL import Image                                                 # noqa: E402

TEXTURE_BUDGET = L.TEXTURE_BUDGET_BYTES          # 1_000_000
SWATCH = 16                                      # px, flat-material colour block
UV_PAD = 3                                       # texels kept round every island
DROPPED_WEIGHT_LIMIT = 0.05                      # handoff 2.4: report anything above

#: objects whose ARMATURE modifier had Preserve Volume (dual quaternion) on and
#: were downgraded to linear blend on the export copy.  Read by the reports.
DQS_DOWNGRADED = []

#: record of the locked mounted riding pose being applied to an export copy.
RIDING_POSE_APPLIED = []

#: meshes whose vertex weights did not sum to 1 and were normalised on the copy.
WEIGHTS_NORMALISED = []

#: Blender world -> glTF/Godot.  (x, y, z) -> (x, z, -y).  This is what the
#: exporter applies to vertex data; the VAT bake must apply the SAME matrix to
#: its skinning matrices or the reconstruction gate will (rightly) fail.
YUP = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


# --------------------------------------------------------------- helpers ---

def srgb_from_linear(c):
    c = max(0.0, min(1.0, float(c)))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def hash_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_names(cfg):
    """Which objects does a config name?  Verbatim from `export_units_glb.py`,
    which took it verbatim from `render_anim_strip.py`.  Do not re-derive it."""
    names = ([cfg["body"]] + list(cfg.get("extra_meshes", []) or [])
             + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
             + [g["name"] for g in cfg.get("gear_import", []) or []]
             + [g["name"] for g in cfg.get("gear", []) or []]
             + [w if isinstance(w, str) else w.get("name")
                for w in (cfg.get("weapons") or [])]
             + [n for n, _ in L.armour_pieces(cfg)])
    names = [n for n in names if n]
    return [n for i, n in enumerate(names) if n not in names[:i]]


def base_colour(mat):
    """Linear RGB of a material's Principled base colour, or None if it has an
    image (in which case the image, not the colour, is what renders)."""
    if mat is None or mat.node_tree is None:
        return (0.8, 0.8, 0.8)
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None:
            return None
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return tuple(n.inputs["Base Color"].default_value)[:3]
    return (0.8, 0.8, 0.8)


def material_image(mat):
    if mat is None or mat.node_tree is None:
        return None
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None:
            return n.image
    return None


def image_array(img):
    """RGBA uint8, TOP-DOWN (row 0 = image top = v 1.0), from the image PACKED IN
    THE BLEND -- never the copy on disk (they are known to differ)."""
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    a = (np.clip(buf.reshape(h, w, 4), 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    return a[::-1].copy()                    # Blender row 0 is the BOTTOM


# ------------------------------------------------------ the export copies ---

class ExportBuild(object):
    """A merged, single-material, COLOR_0-skinned export copy of one unit.

    Built entirely from duplicated data.  `sources` is the list of
    (object, world_matrix, bone_or_None) captured under the desired state; the
    merged mesh's vertices are those objects' vertices in WORLD space and the
    merged object carries an identity transform."""

    def __init__(self, key, canon_bones):
        self.key = key
        self.canon = list(canon_bones)
        self.canon_index = {n: i for i, n in enumerate(self.canon)}
        assert len(self.canon) <= 255, "COLOR_0 carries a bone index in 8 bits"
        self.verts = []            # Vector, world space
        self.skin = []             # [(canon_idx, weight), ...] per vertex
        self.polys = []            # (loop_start, [vert idx], material key, smooth)
        self.uvs = []              # per loop (u, v) in its OWN material's space
        self.normals = []          # per loop, WORLD space (custom split normals)
        self.mat_of_poly = []
        self.mats = []             # ordered unique source materials
        self.part_ranges = []      # (object name, first vert, last vert + 1)
        self.notes = []

    # -- gather -----------------------------------------------------------
    def add_object(self, obj, mw=None, rigid_bone=None, arm=None):
        """Geometry is taken from the DEPSGRAPH-EVALUATED object, never from the
        raw mesh data.

        THE DEFECT THIS EXISTS TO KILL (found 2026-08-25 by the VAT gate, which
        is the only instrument that could see it).  A cavalry rider's seated
        pose lives in the ARMATURE POSE, not in his mesh.  Reading `obj.data`
        gives the T-pose body, while every bone-parented plate reads its posed
        `matrix_world` and lands where the seated man is -- so the merged knight
        came out with his armour astride the horse and his legs straight down
        through it.  `verify_rest_bind` could not see it: it compares the merged
        mesh to itself through a bind that is identity at rest, so it returned
        0.0004 mm on a broken figure.  A clean answer for the wrong reason."""
        dg = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world.copy()
        assert len(me.vertices) == len(obj.data.vertices), (
            "%s: an evaluated modifier changed the vertex count; the vertex "
            "groups would no longer line up" % obj.name)
        # Every source mesh in this roster carries CUSTOM SPLIT NORMALS (they
        # came in with the donor GLBs).  A naive merge silently drops them and
        # re-shades the whole figure; they are carried across per loop, in world
        # space, and `verify_normals` re-measures them on the merged result.
        NRM = mw.to_3x3().inverted_safe().transposed()
        corner = [Vector(l.vector) for l in me.corner_normals]
        assert len(corner) == len(me.loops), "corner_normals is not per loop"
        base = len(self.verts)
        for v in me.vertices:
            self.verts.append(mw @ v.co)
        self.part_ranges.append((obj.name, base, len(self.verts)))
        # skin
        if rigid_bone is not None:
            idx = self.canon_index[rigid_bone]
            for _ in me.vertices:
                self.skin.append([(idx, 1.0)])
        else:
            # weights come off the ORIGINAL object -- an evaluated mesh's group
            # table is a copy and there is no reason to trust it to be the same
            # one the armature modifier used.
            groups = {g.index: g.name for g in obj.vertex_groups}
            for v in obj.data.vertices:
                w = []
                for g in v.groups:
                    nm = groups.get(g.group)
                    if nm in self.canon_index and g.weight > 0.0:
                        w.append((self.canon_index[nm], float(g.weight)))
                assert w, "%s vertex %d is unweighted" % (obj.name, v.index)
                # Blender's armature modifier normalises; so must anything that
                # reproduces it.  The human bodies sum to exactly 1.0000 by gate,
                # the Quaternius horse does not (0.978 on its worst vertex).
                s = sum(x[1] for x in w)
                self.skin.append([(i, x / s) for i, x in w])
        uvl = me.uv_layers[0].data if me.uv_layers else None
        # materials off the ORIGINAL datablock: an evaluated mesh can carry
        # evaluated material copies, and the atlas composer keys on identity.
        slots = list(obj.data.materials) or [None]
        for p in me.polygons:
            mat = slots[p.material_index] if p.material_index < len(slots) else slots[0]
            if mat not in self.mats:
                self.mats.append(mat)
            self.polys.append((len(self.uvs), [base + i for i in p.vertices],
                               self.mats.index(mat), p.use_smooth))
            for li in p.loop_indices:
                self.uvs.append(tuple(uvl[li].uv) if uvl else (0.0, 0.0))
                self.normals.append((NRM @ corner[li]).normalized())
        ev.to_mesh_clear()

    # -- atlas ------------------------------------------------------------
    def compose_atlas(self, name):
        """One image, one material.  Returns a dict of facts for the report."""
        prim = None
        for m in self.mats:
            img = material_image(m)
            if img is not None and (prim is None or
                                    img.size[0] * img.size[1] >
                                    prim.size[0] * prim.size[1]):
                prim = img
        assert prim is not None, "no image material on %s" % self.key
        W, H0 = prim.size
        secondary = [m for m in self.mats
                     if material_image(m) is not None and material_image(m) is not prim]
        flats = [m for m in self.mats if material_image(m) is None]

        # ---- lay the strip out ------------------------------------------
        strip, x, rowh = [], 0, 0
        for m in secondary:
            im = material_image(m)
            w, h = im.size
            assert w <= W, "secondary atlas %s is wider than the primary sheet" % im.name
            if x + w > W:
                x, rowh = 0, rowh
            strip.append((m, x, 0, w, h))
            x += w
            rowh = max(rowh, h)
        fx, fy = x, 0
        for m in flats:
            if fx + SWATCH > W:
                fx, fy = 0, fy + SWATCH
            strip.append((m, fx, fy, SWATCH, SWATCH))
            fx += SWATCH
            rowh = max(rowh, fy + SWATCH)
        strip_h = max(rowh, 1)
        H = H0 + strip_h

        canvas = np.zeros((H, W, 4), np.uint8)
        canvas[..., 3] = 255
        canvas[:H0] = image_array(prim)
        placed = {}
        for m, px, py, w, h in strip:
            im = material_image(m)
            if im is not None:
                canvas[H0 + py:H0 + py + h, px:px + w] = image_array(im)
            else:
                lin = base_colour(m)
                rgb = [int(round(srgb_from_linear(c) * 255.0)) for c in lin]
                canvas[H0 + py:H0 + py + h, px:px + w, :3] = rgb
                canvas[H0 + py:H0 + py + h, px:px + w, 3] = 255
            placed[id(m)] = (px, H0 + py, w, h, im is not None)

        # ---- rewrite every UV into the new canvas -----------------------
        old = list(self.uvs)
        new = [None] * len(self.uvs)
        for ls, vs, mi, _sm in self.polys:
            m = self.mats[mi]
            px, py, w, h, is_img = placed.get(id(m), (None,) * 5) \
                if m in self.mats and material_image(m) is not prim else (None,) * 5
            for k in range(len(vs)):
                u, v = old[ls + k]
                if material_image(m) is prim:
                    new[ls + k] = (u, 1.0 - (1.0 - v) * H0 / H)
                elif is_img:
                    X = px + u * w
                    Y = py + (1.0 - v) * h
                    new[ls + k] = (X / W, 1.0 - Y / H)
                else:
                    new[ls + k] = ((px + w * 0.5) / W, 1.0 - (py + h * 0.5) / H)
        self.uvs = new

        # ---- blank what nothing samples (shrink_unit_sheet.py's method) --
        mask = np.zeros((H, W), bool)
        for ls, vs, mi, _sm in self.polys:
            uv = self.uvs[ls:ls + len(vs)]
            x0 = int(math.floor(min(a[0] for a in uv) * W)) - UV_PAD
            x1 = int(math.ceil(max(a[0] for a in uv) * W)) + UV_PAD
            y0 = int(math.floor((1 - max(a[1] for a in uv)) * H)) - UV_PAD
            y1 = int(math.ceil((1 - min(a[1] for a in uv)) * H)) + UV_PAD
            mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
        for px, py, w, h, _ in placed.values():          # keep swatches whole
            mask[py:py + h, px:px + w] = True
        kept = float(mask.mean())
        canvas[~mask] = 0
        canvas[~mask, 3] = 255

        keep_alpha = bool((canvas[..., 3] != 255).any())
        arr = canvas if keep_alpha else canvas[..., :3]
        bio = io.BytesIO()
        Image.fromarray(arr).save(bio, "PNG", optimize=True)
        png = bio.getvalue()

        img = bpy.data.images.new(name, W, H, alpha=keep_alpha)
        img.colorspace_settings.name = 'sRGB'
        flat = np.zeros((H, W, 4), np.float32)
        flat[..., :3] = canvas[..., :3] / 255.0
        flat[..., 3] = canvas[..., 3] / 255.0
        img.pixels.foreach_set(flat[::-1].reshape(-1))
        img.pack()
        self.atlas_img = img
        self.atlas_png_bytes = len(png)
        return dict(width=W, height=H, primary=prim.name, primary_height=H0,
                    secondary=[material_image(m).name for m in secondary],
                    flats=[m.name for m in flats],
                    kept_fraction=round(kept, 5),
                    png_bytes=len(png))

    # -- COLOR_0 ----------------------------------------------------------
    def pack_color0(self):
        """R=idx0/255, G=w0, B=idx1/255, A=w1, top-2 normalized (handoff 2.4)."""
        packed, dropped = [], []
        for vi, w in enumerate(self.skin):
            w = sorted(w, key=lambda t: -t[1])
            total = sum(x[1] for x in w)
            keep = w[:2]
            lost = sum(x[1] for x in w[2:]) / max(1e-9, total)
            if lost > DROPPED_WEIGHT_LIMIT:
                dropped.append((vi, round(lost, 4),
                                [(self.canon[i], round(x, 4)) for i, x in w]))
            s = sum(x[1] for x in keep)
            i0, w0 = keep[0][0], keep[0][1] / s
            i1, w1 = (keep[1][0], keep[1][1] / s) if len(keep) > 1 else (keep[0][0], 0.0)
            packed.append((i0 / 255.0, w0, i1 / 255.0, w1))
        self.color0 = packed
        self.dropped = dropped
        return dropped

    # -- build the blender objects ---------------------------------------
    def realise(self, arm_obj, matname):
        me = bpy.data.meshes.new(self.key + "_mesh")
        faces = [vs for _ls, vs, _mi, _sm in self.polys]
        me.from_pydata([tuple(v) for v in self.verts], [], faces)
        me.update()
        assert len(me.polygons) == len(self.polys), "from_pydata dropped a face"
        uvl = me.uv_layers.new(name="UVMap")
        for pi, (ls, vs, _mi, sm) in enumerate(self.polys):
            me.polygons[pi].use_smooth = sm
            for k, li in enumerate(me.polygons[pi].loop_indices):
                uvl.data[li].uv = self.uvs[ls + k]
        for ca in list(me.color_attributes):
            me.color_attributes.remove(ca)
        ca = me.color_attributes.new(name="Skin", type='FLOAT_COLOR', domain='CORNER')
        for pi, (_ls, vs, _mi, _sm) in enumerate(self.polys):
            for k, li in enumerate(me.polygons[pi].loop_indices):
                ca.data[li].color = self.color0[vs[k]]
        me.color_attributes.active_color_name = ca.name
        me.color_attributes.default_color_name = ca.name
        me.normals_split_custom_set([tuple(n) for n in self.normals])

        mat = bpy.data.materials.new(matname)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Metallic"].default_value = 0.0
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = self.atlas_img
        tex.interpolation = 'Closest'
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        me.materials.append(mat)

        obj = bpy.data.objects.new(self.key, me)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = Matrix.Identity(4)
        for b in self.canon:
            obj.vertex_groups.new(name=b)
        for vi, w in enumerate(self.skin):
            for i, x in w:
                obj.vertex_groups[self.canon[i]].add([vi], x, 'REPLACE')
        m = obj.modifiers.new("Armature", 'ARMATURE')
        m.object = arm_obj
        obj.parent = arm_obj
        obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
        self.obj = obj
        return obj


# ----------------------------------------------------------- GLB reading ---

_COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2),
         5125: ("I", 4), 5126: ("f", 4)}
_NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"glTF", "%s is not a GLB" % path
    off, chunks = 12, {}
    while off < len(data):
        clen, ctype = struct.unpack_from("<II", data, off)
        chunks[ctype] = data[off + 8:off + 8 + clen]
        off += 8 + clen
    return json.loads(chunks[0x4E4F534A].decode("utf-8")), chunks[0x004E4942]


def accessor(js, bin_, idx, normalize=True):
    a = js["accessors"][idx]
    bv = js["bufferViews"][a["bufferView"]]
    fmt, sz = _COMP[a["componentType"]]
    n = _NC[a["type"]]
    base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or (sz * n)
    div = 1.0
    if normalize and a.get("normalized"):
        div = {5121: 255.0, 5123: 65535.0, 5120: 127.0, 5122: 32767.0}[a["componentType"]]
    out = []
    for i in range(a["count"]):
        v = struct.unpack_from("<" + fmt * n, bin_, base + i * stride)
        out.append(tuple(x / div for x in v) if div != 1.0 else v)
    return out


def glb_images(js, bin_):
    out = []
    for im in js.get("images", []):
        bv = js["bufferViews"][im["bufferView"]]
        o = bv.get("byteOffset", 0)
        out.append((im.get("name", "?"), im.get("mimeType"), bv["byteLength"],
                    bin_[o:o + bv["byteLength"]]))
    return out


# ------------------------------------------------- shared temp-copy state ---
# Both the exporter and the VAT baker need the SAME temp scene, or the baked
# matrices and the exported rest vertices are in different spaces and the verify
# gate is measuring two different figures.  It is built once, here.

def canon_bones(arm):
    """A deterministic bone order: breadth-first from the roots, children sorted
    by name.  Reproducible from any copy of a rig with no shared state, which is
    what lets the VAT baker and the exporter agree on what `idx0` means without
    passing a table between two separate Blender processes."""
    out, level = [], sorted([b for b in arm.data.bones if b.parent is None],
                            key=lambda b: b.name)
    while level:
        out.extend(b.name for b in level)
        nxt = []
        for b in level:
            nxt.extend(sorted(b.children, key=lambda c: c.name))
        level = nxt
    assert len(out) == len(arm.data.bones), "bone hierarchy walk lost a bone"
    return out


def rest_signature(arm):
    """md5 over every bone's name, parent and rest matrix, to 1e-6.  This is the
    'rest bones bit-identical to the library' assertion of handoff 2.3."""
    h = hashlib.md5()
    for n in canon_bones(arm):
        b = arm.data.bones[n]
        h.update(n.encode())
        h.update((b.parent.name if b.parent else "-").encode())
        for row in b.matrix_local:
            h.update(b"".join(struct.pack("<i", int(round(v * 1e6))) for v in row))
    return h.hexdigest()[:12]


def _copy_mesh_onto(o, newparent, armmap):
    t = o.copy()
    t.data = o.data.copy()
    bpy.context.scene.collection.objects.link(t)
    t.parent = newparent
    t.parent_type = o.parent_type
    t.parent_bone = o.parent_bone
    t.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    t.matrix_basis = o.matrix_basis.copy()
    for m in t.modifiers:
        if m.type == 'ARMATURE':
            if m.object in armmap:
                m.object = armmap[m.object]
            # DUAL QUATERNION -> LINEAR BLEND, on the copy only.
            # `horse` (the Quaternius donor) ships with Preserve Volume ON, i.e.
            # dual-quaternion skinning.  glTF has no such thing and the crowd
            # shader is linear blend, so with DQS left on, Blender's depsgraph is
            # NOT the truth the renderer will produce: the VAT reconstruction
            # measured 0.41 mm on Idle and 35.8 mm on Charge against it, entirely
            # from that difference.  Switching it off makes the gate measure what
            # actually ships.  The 35.8 mm IS the fidelity the mount loses by
            # going into a linear-blend engine, and it is reported, not hidden.
            if m.use_deform_preserve_volume:
                m.use_deform_preserve_volume = False
                DQS_DOWNGRADED.append(o.name)
    normalise_weights(t)
    t.hide_viewport = False
    t.hide_set(False)
    return t


def normalise_weights(obj):
    """Make every vertex's weights sum to exactly 1 -- ON THE COPY.

    THIS IS WHAT THE LAST 2.6 mm OF THE CAVALRY GATE WAS.  Blender's armature
    modifier does NOT normalise a vertex whose weights sum to LESS than one: the
    missing weight leaves that vertex partially at its REST position.  Solved on
    the worst vertices at frame 26 of the horse's `Death`: `truth = v + k*(LBS -
    v)` gives k = 0.9724, 0.9774, 0.9724 against weight sums of 0.9790, 0.9800,
    0.9839 -- k IS the weight sum.  (Above 1.0 it does normalise, which is why
    reconstructing everything un-normalised was 947 mm out.)

    glTF requires WEIGHTS_0 to be normalised and the exporter normalises them, so
    a mesh with under-1.0 weights renders one way in Blender and a different way
    in every glTF consumer, by construction.  The human horse does it on 212 of
    its 347 vertices (min 0.011, max 1.880).  Normalising the export copy makes
    Blender's depsgraph agree with what actually ships, which is the only way the
    verify gate can measure the BAKE instead of measuring this.

    The real fix belongs upstream in the mount library; recorded here so the size
    of it is on the record."""
    worst, n = 0.0, 0
    for v in obj.data.vertices:
        gs = [g for g in v.groups if g.weight > 0.0]
        s = sum(g.weight for g in gs)
        if not gs or abs(s - 1.0) < 1e-6:
            continue
        worst = max(worst, abs(s - 1.0))
        n += 1
        for g in gs:
            g.weight = g.weight / s
    if n:
        # Writing `VertexGroupElement.weight` through RNA does NOT tag the mesh
        # for the depsgraph: without this the evaluated deform keeps the old
        # weights and the verify number comes back byte-identical, which reads
        # exactly like "the change had no effect".
        obj.data.update()
        obj.data.update_tag()
        obj.update_tag(refresh={'DATA'})
        WEIGHTS_NORMALISED.append(dict(object=obj.name, vertices=n,
                                       worst_sum_error=round(worst, 6),
                                       total_vertices=len(obj.data.vertices)))
    return n


def _copy_armature(a, zero_location=True, keep_pose=False):
    t = a.copy()
    t.data = a.data.copy()
    bpy.context.scene.collection.objects.link(t)
    before = None
    if keep_pose:
        bpy.context.view_layer.update()
        before = [pb.matrix.copy() for pb in t.pose.bones]
    t.animation_data_clear()
    if keep_pose:
        bpy.context.view_layer.update()
        after = [pb.matrix.copy() for pb in t.pose.bones]
        worst = max((a0 - a1).to_translation().length
                    for a0, a1 in zip(before, after))
        assert worst < 1e-6, (
            "clearing animation_data MOVED the baked pose by %.6f m -- the pose "
            "lives in an action/NLA, not in matrix_basis" % worst)
    else:
        for pb in t.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
    t.data.pose_position = 'POSE'
    if zero_location:
        t.location = (0.0, 0.0, 0.0)
    t.hide_viewport = False
    t.hide_set(False)
    return t


def infantry_state(cfg):
    """Temp copies of one infantry unit at REST, armature at the world origin.

    Returns dict(arm=<temp armature>, parts=[(obj, bone_or_None)], canon=[...]).
    Nothing in the source blend is touched."""
    src_arm = bpy.data.objects[cfg["armature"]]
    tarm = _copy_armature(src_arm, zero_location=True, keep_pose=False)
    parts = []
    for n in resolve_names(cfg):
        o = bpy.data.objects[n]
        t = _copy_mesh_onto(o, tarm, {src_arm: tarm})
        parts.append((t, t.parent_bone if t.parent_type == 'BONE' else None))
    bpy.context.view_layer.update()
    return dict(arm=tarm, parts=parts, canon=canon_bones(tarm),
                rest_sig=rest_signature(tarm), armatures=[tarm])


RIDING_POSE_FILE = os.path.join(ROOT, "production", "mounted_riding_pose.json")


def apply_riding_pose(rider_arm):
    """Put Caleb's LOCKED mounted riding pose on the rider -- on the COPY only.

    WHY THE EXPORT HAS TO DO THIS.  `production/mounted_riding_pose.json` is
    signed ("the seated body curvature and the LEFT (rein) arm of a mounted rider
    are HIS HAND PLACEMENT ... copy them bone-local, never re-solve"), and it
    carries its own warning in a field called `TODO_WIRE_INTO_THE_BUILD`:
    *"THIS IS A SCENE-ONLY FIX UNTIL WIRED.  The next run of build_cavalry2.py
    WIPES IT."*  Its `applied_to` list is the six `PSXRig_knight.00N` copies that
    live in `production/human_review_scene.blend` -- NOT the per-weapon cavalry
    blends, which were last saved 2026-08-22, the day BEFORE he placed it.

    Measured, and this is the whole reason the step exists: in
    `human_cavalry_knight_lance.blend` today `mixamorig:LeftArm`,
    `LeftForeArm`, `RightArm` and `RightForeArm` all carry an IDENTITY
    `matrix_basis`, and the exported knight came out seated correctly from the
    waist down with both arms straight out sideways.  A faithful export of a
    source that lost his pose is still the wrong figure.

    Only the three bones the file propagates are touched.  The RIGHT arm chain is
    explicitly `NOT_propagated` ("per-weapon: lance couch, spear, axe, sword grips
    all differ"), so it is left exactly as the blend has it.  No source is
    modified; `build_cavalry2.py` still needs wiring and this does not do that."""
    with open(RIDING_POSE_FILE) as f:
        pose = json.load(f)
    assert pose.get("LOCKED"), "%s is not the locked riding pose" % RIDING_POSE_FILE
    applied = []
    for name, tr in pose["propagated_bones"].items():
        pb = rider_arm.pose.bones.get(name)
        if pb is None:
            continue
        pb.rotation_mode = 'QUATERNION'
        pb.location = tr["location"]
        pb.rotation_quaternion = tr["rotation_quaternion"]
        pb.scale = tr["scale"]
        applied.append(name)
    assert applied, "the riding pose named no bone this rig has"
    bpy.context.view_layer.update()
    return applied, pose["left_arm_signature"]["elbow_angle_deg"]


def elbow_angle_deg(arm, side="Left"):
    """The angle at `<side>ForeArm.head` between upper arm and forearm.  An angle
    is scale-invariant, which is why `cavalry_lib` gates on it -- his 125.29 deg
    holds on a 1.6256x figure unchanged.  Same instrument, re-derived here so the
    exporter does not import the cavalry build's module."""
    up = arm.pose.bones["mixamorig:%sArm" % side]
    fo = arm.pose.bones["mixamorig:%sForeArm" % side]
    ha = arm.pose.bones["mixamorig:%sHand" % side]
    a = (arm.matrix_world @ up.head) - (arm.matrix_world @ fo.head)
    b = (arm.matrix_world @ ha.head) - (arm.matrix_world @ fo.head)
    if a.length < 1e-9 or b.length < 1e-9:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, a.normalized().dot(b.normalized())))))


def cavalry_state(cfg, mount_arm_name, mount_mesh_names):
    """Temp copies of a mounted unit: the mount at rest, the rider frozen in the
    signed-off riding pose it carries in the blend, bone-parented to the mount's
    SEAT bone exactly as the source does.  The seat ships BAKED (handoff 1)."""
    src_h = bpy.data.objects[mount_arm_name]
    src_k = bpy.data.objects[cfg["armature"]]
    tharm = _copy_armature(src_h, zero_location=False, keep_pose=False)
    tkarm = _copy_armature(src_k, zero_location=False, keep_pose=True)
    tkarm.parent = tharm
    tkarm.parent_type = src_k.parent_type
    tkarm.parent_bone = src_k.parent_bone
    tkarm.matrix_parent_inverse = src_k.matrix_parent_inverse.copy()
    tkarm.matrix_basis = src_k.matrix_basis.copy()
    bpy.context.view_layer.update()

    before = elbow_angle_deg(tkarm)
    hips_before = (tkarm.matrix_world @ tkarm.pose.bones["mixamorig:Hips"].head).copy()
    bones, want = apply_riding_pose(tkarm)
    after = elbow_angle_deg(tkarm)
    hips_after = tkarm.matrix_world @ tkarm.pose.bones["mixamorig:Hips"].head
    assert abs(after - want) < 0.5, (
        "rein elbow is %.3f deg after applying the locked riding pose; his "
        "signature is %.4f" % (after, want))
    seat_drift = (hips_after - hips_before).length * 1000.0
    assert seat_drift < 0.01, (
        "applying the riding pose moved the BUTT node %.4f mm -- the seat "
        "contract says it must not" % seat_drift)
    RIDING_POSE_APPLIED.append(dict(rider=src_k.name, bones=bones,
                                    elbow_before_deg=round(before, 4),
                                    elbow_after_deg=round(after, 4),
                                    elbow_signature_deg=want,
                                    seat_drift_mm=round(seat_drift, 6)))

    armmap = {src_h: tharm, src_k: tkarm}
    parts = []
    for n in mount_mesh_names:
        o = bpy.data.objects[n]
        t = _copy_mesh_onto(o, tharm, armmap)
        parts.append((t, t.parent_bone if t.parent_type == 'BONE' else None))
    for n in resolve_names(cfg):
        o = bpy.data.objects[n]
        t = _copy_mesh_onto(o, tkarm, armmap)
        parts.append((t, t.parent_bone if t.parent_type == 'BONE' else None))
    bpy.context.view_layer.update()
    return dict(mount_arm=tharm, rider_arm=tkarm, parts=parts)


#: record of a race rider's seated pose being CHECKED (not written) on the copy.
RIDING_POSE_CHECKED = []


def check_riding_pose(rider_arm, label=""):
    """THE AS-OPENED GATE, carried into the export.

    The human knight's blend lost Caleb's locked riding pose on 2026-08-22 and
    `apply_riding_pose` puts it back on the COPY -- that is a repair, and it is
    documented where it lives.  The five RACE cavalry blends are the opposite
    case: `production/race_cavalry_report.json` and `horde_cavalry_report.json`
    both gate "his seated pose is IN THE FILE: worst bone quat |d| 0.000000" on
    every one of them, re-measured from disk after the 2026-08-25 repair.

    Writing the pose onto those riders would be a no-op if they are right and a
    SILENT REPAIR if they are not -- and a silent repair is how an export starts
    disagreeing with the blend a human approved.  So the export MEASURES instead:
    the locked file's propagated bones are compared against what the copy already
    carries, and anything over 1e-4 fails the export loudly."""
    with open(RIDING_POSE_FILE) as f:
        pose = json.load(f)
    assert pose.get("LOCKED"), "%s is not the locked riding pose" % RIDING_POSE_FILE
    worst, per = 0.0, {}
    for nm, tr in pose["propagated_bones"].items():
        pb = rider_arm.pose.bones.get(nm)
        if pb is None:
            continue
        want = Quaternion(tr["rotation_quaternion"])
        got = (pb.rotation_quaternion.copy() if pb.rotation_mode == 'QUATERNION'
               else pb.matrix_basis.to_quaternion())
        d = min(max(abs(a - b) for a, b in zip(want, got)),
                max(abs(a + b) for a, b in zip(want, got)))
        per[nm] = round(d, 9)
        worst = max(worst, d)
    assert per, "the locked riding pose named no bone this rig has"
    elbow = elbow_angle_deg(rider_arm)
    want_elbow = pose["left_arm_signature"]["elbow_angle_deg"]
    rec = dict(rider=label or rider_arm.name, mode="checked, not written",
               worst_quat_delta=round(worst, 9), per_bone=per,
               elbow_deg=round(elbow, 4), elbow_signature_deg=want_elbow)
    RIDING_POSE_CHECKED.append(rec)
    assert worst < 1e-4, (
        "%s: the seated pose in the blend is NOT the locked riding pose "
        "(worst |dq| %.3e on %s)" % (label, worst, per))
    assert abs(elbow - want_elbow) < 0.5, (
        "%s: rein elbow is %.4f deg, his signature is %.4f" % (label, elbow, want_elbow))
    return rec


def cavalry_state_auto(rider_arm_name, mount_arm_name, label="", pose_mode="check"):
    """Temp copies of a cavalry unit, with the object set read off the blend.

    A cavalry blend holds exactly one rider and one mount and nothing else
    (measured on all eight, 2026-08-25), and its rider's object set is NOT the
    foot config's -- the undead rider wears no armour at all, one of the two drake
    blends drops the pavise, and the light human horseman carries a mail shirt his
    foot config does not name at that tier.  Reading the blend is therefore the
    only instrument that is right for all of them; a config list would ship the
    wrong figure or raise on a missing object.

    `pose_mode` decides what happens to Caleb's locked riding pose, and the two
    modes are NOT interchangeable -- the wrong one is either a silent repair or a
    shipped A-pose:

      "check"  the pose is IN the blend and is MEASURED, never written.  The five
               race cavalry blends, all gated at worst |dq| 0.000000.
      "apply"  the blend PREDATES the riding-pose wiring and is repaired ON THE
               COPY, exactly as the knight has been since this file was written.

    MEASURED 2026-08-25, which is why "apply" is not a legacy path to be tidied
    away: EVERY human cavalry blend is in the second state.  `human_cavalry`,
    `_archer`, `_provincial_swords`, `_knight_arming_sword` and `_knight_lance`
    all read rein elbow **179.0845 deg** against his signature 125.2854 -- both
    arms straight out sideways -- with worst |dq| **0.828276** on
    `mixamorig:LeftForeArm`, IDENTICAL on all five, because all five were saved
    the day before he placed the pose.  A faithful export of a source that lost
    his pose is still the wrong figure."""
    src_m = bpy.data.objects[mount_arm_name]
    src_r = bpy.data.objects[rider_arm_name]
    mount_meshes = [o for o in bpy.data.objects
                    if o.type == 'MESH' and o.parent is src_m]
    rider_meshes = [o for o in bpy.data.objects
                    if o.type == 'MESH' and o.parent is src_r]
    assert mount_meshes, "no mesh is parented to %s" % mount_arm_name
    assert rider_meshes, "no mesh is parented to %s" % rider_arm_name
    orphans = [o.name for o in bpy.data.objects
               if o.type == 'MESH' and o.parent not in (src_m, src_r)]
    assert not orphans, ("mesh(es) in this cavalry blend belong to neither the "
                         "rider nor the mount and would be silently dropped: %s" % orphans)

    tmarm = _copy_armature(src_m, zero_location=False, keep_pose=False)
    trarm = _copy_armature(src_r, zero_location=False, keep_pose=True)
    trarm.parent = tmarm
    trarm.parent_type = src_r.parent_type
    trarm.parent_bone = src_r.parent_bone
    trarm.matrix_parent_inverse = src_r.matrix_parent_inverse.copy()
    trarm.matrix_basis = src_r.matrix_basis.copy()
    bpy.context.view_layer.update()
    assert pose_mode in ("check", "apply"), "pose_mode is check|apply"
    if pose_mode == "check":
        pose_rec = check_riding_pose(trarm, label or rider_arm_name)
    else:
        before = elbow_angle_deg(trarm)
        hips0 = (trarm.matrix_world @ trarm.pose.bones["mixamorig:Hips"].head).copy()
        bones, want = apply_riding_pose(trarm)
        after = elbow_angle_deg(trarm)
        hips1 = trarm.matrix_world @ trarm.pose.bones["mixamorig:Hips"].head
        drift = (hips1 - hips0).length * 1000.0
        assert abs(after - want) < 0.5, (
            "%s: rein elbow is %.4f deg after applying the locked riding pose; "
            "his signature is %.4f" % (label, after, want))
        assert drift < 0.01, (
            "%s: applying the riding pose moved the BUTT node %.4f mm -- the seat "
            "contract says it must not" % (label, drift))
        pose_rec = dict(rider=label or rider_arm_name,
                        mode="APPLIED on the copy (blend predates the wiring)",
                        bones=bones, elbow_before_deg=round(before, 4),
                        elbow_after_deg=round(after, 4),
                        elbow_signature_deg=want, seat_drift_mm=round(drift, 6))
        RIDING_POSE_APPLIED.append(pose_rec)

    armmap = {src_m: tmarm, src_r: trarm}
    parts = []
    for o in sorted(mount_meshes, key=lambda x: x.name) + \
            sorted(rider_meshes, key=lambda x: x.name):
        t = _copy_mesh_onto(o, armmap[o.parent], armmap)
        parts.append((t, t.parent_bone if t.parent_type == 'BONE' else None))
    bpy.context.view_layer.update()
    return dict(mount_arm=tmarm, rider_arm=trarm, parts=parts,
                mount_meshes=[o.name for o in mount_meshes],
                rider_meshes=[o.name for o in rider_meshes],
                riding_pose=pose_rec)


def ground_assembly(st):
    """Put a merged cavalry assembly on the floor and on its own centre line.

    MEASURED, 2026-08-25, and this is why it exists: the undead horse's mesh sits
    **437.6 mm forward** of its rig origin and **6.4 mm below z = 0** (the hoof
    sink `MOUNTS_README` records as unfixable by any scalar on the translation
    channels).  Exported as-is, the animal stands nearly half a metre out of its
    formation slot and sinks through the ground.  The human horse measures
    -0.7 / -0.7 mm and 0.02 mm, so this is that one derived blend, not the
    pipeline -- but a contract that says "origin at ground centre, feet at z = 0"
    is either enforced or it is decoration.

    WHY A RIGID TRANSLATION OF THE ROOT ARMATURE IS SAFE FOR THE VAT, and it is
    the only move here that is.  The bake stores `D = pose_world * rest_world^-1`.
    Translate the root object by `T` and every bone in the assembly (the rider's
    included -- he is parented to the mount's `Back` bone) gets
    `D' = T D T^-1`, while the exported vertices become `v' = T v`.  So
    `D' v' = T D T^-1 T v = T (D v)`: the reconstruction moves with the mesh,
    exactly.  Translating the MESH alone would not be -- that is the version that
    silently breaks the VAT gate.

    Both the exporter and the baker call THIS function on the same part set from
    the same blend, so the two agree by construction, and both publish the
    measured shift so a disagreement is visible rather than mysterious."""
    dg = bpy.context.evaluated_depsgraph_get()
    lo_z, owner = None, None
    mount_names = set(st["mount_meshes"])
    best = None
    for obj, _bone in st["parts"]:
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
        if not pts:
            continue
        z = min(p.z for p in pts)
        if lo_z is None or z < lo_z:
            lo_z, owner = z, obj.name
        if obj.name.split(".")[0] in mount_names:
            if best is None or len(pts) > best[0]:
                best = (len(pts), obj.name,
                        (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0,
                        (min(p.y for p in pts) + max(p.y for p in pts)) / 2.0)
    assert best is not None and lo_z is not None, "nothing to ground"
    _n, ref, cx, cy = best
    root = st["mount_arm"]
    root.location = (root.location.x - cx, root.location.y - cy,
                     root.location.z - lo_z)
    bpy.context.view_layer.update()
    return dict(reference_mesh=ref, lowest_mesh=owner,
                shift_mm=[round(-cx * 1000.0, 3), round(-cy * 1000.0, 3),
                          round(-lo_z * 1000.0, 3)],
                note=("rigid translation of the mount root armature; the VAT bake "
                      "applies the identical shift, so D' v' = T (D v)"))


def merged_cavalry_armature(st, name):
    """ONE armature carrying the mount's rest bones and the rider's bones in the
    baked riding pose, the rider root parented to the mount's SEAT bone.

    The rider's rest matrices are therefore NOT bit-identical to the infantry
    library -- that is inherent to a merged cavalry rig and is stated in the
    manifest.  The mount's object scale (0.2546 on the human horse) is not
    representable in an edit bone, so the merged bones are ORTHONORMAL frames at
    the same world origins and axes.  That is harmless: skinning only ever uses
    `pose * rest^-1`, and `verify_rest_bind` proves the merged mesh is
    bit-unchanged by the new bind."""
    src = []
    for arm in (st["mount_arm"], st["rider_arm"]):
        sc = (arm.matrix_world.to_3x3() @ Vector((0, 1, 0))).length
        for pb in arm.pose.bones:
            src.append((pb.name, pb.bone.parent.name if pb.bone.parent else None,
                        arm.matrix_world @ pb.matrix, pb.bone.length * sc, arm))
    names = [s[0] for s in src]
    assert len(set(names)) == len(names), "bone name collision in the merged rig"

    data = bpy.data.armatures.new(name + "_data")
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    root = st["rider_arm"].parent_bone
    for nm, parent, mw, length, arm in src:
        eb = data.edit_bones.new(nm)
        y = (mw.to_3x3() @ Vector((0, 1, 0))).normalized()
        z = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
        eb.head = mw.translation
        eb.tail = mw.translation + y * max(length, 1e-4)
        eb.align_roll(z)
    for nm, parent, mw, length, arm in src:
        eb = data.edit_bones[nm]
        if parent is not None:
            eb.parent = data.edit_bones[parent]
        elif arm is st["rider_arm"]:
            eb.parent = data.edit_bones[root]
        eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    data.pose_position = 'POSE'
    return obj


def verify_normals(build):
    """Worst angle, in degrees, between a merged loop's shading normal and the
    source loop's own -- the number that proves the merge did not re-shade the
    figure."""
    me = build.obj.data
    got = [Vector(l.vector) for l in me.corner_normals]
    worst = 0.0
    for pi, (ls, vs, _mi, _sm) in enumerate(build.polys):
        for k, li in enumerate(me.polygons[pi].loop_indices):
            d = max(-1.0, min(1.0, got[li].dot(build.normals[ls + k])))
            worst = max(worst, math.degrees(math.acos(d)))
    return worst


def verify_rest_bind(build, tol=1e-5):
    """The merged mesh, evaluated through its NEW armature bind at rest, must be
    the mesh we wrote.  Catches every rest-matrix error in one number."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = build.obj.evaluated_get(dg)
    me = ev.to_mesh()
    worst = max((Vector(v.co) - build.verts[i]).length
                for i, v in enumerate(me.vertices))
    ev.to_mesh_clear()
    return worst
