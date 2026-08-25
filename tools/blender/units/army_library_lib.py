"""Shared machinery for the per-race ARMY LIBRARY blends.

Split out of `build_army_libraries.py` so the VERIFIER can reuse the same
measurement code and cannot drift away from the builder's own definition of a
figure, an AABB or an action's content.

THE THREE TRAPS THIS FILE EXISTS TO AVOID, all three recorded in
`production/blender_notes.md` before this pass and all three reproduced here:

1. **APPEND DRAGS ARMATURES.**  `wm.append` on a bone-parented piece pulls its
   rig across, and so does `bpy.data.libraries.load` (recorded 2026-08-24, after
   the ledger already said `libraries.load` was the fix).  The answer is not a
   third API: it is to load the source blend's object set WHOLE, build from it,
   delete the originals and diff the datablock counts around the whole
   operation.  Nothing can be dragged in unnoticed if the set is closed.
2. **`obj.parent = X` RESETS `matrix_parent_inverse` TO IDENTITY** in Blender
   5.0, even when re-assigning the same parent and even though `obj.copy()`
   faithfully copied it.  Every source blend puts RotX(-90) in the parent
   inverse of its object-parented bodies, so losing it lays the man face-down
   inside his own armour.  Restore it AFTER the assignment, always.
3. **A RIDER'S SEATED POSE IS HAND DATA.**  `pose_snapshot`'s warning applies in
   reverse here: zeroing `matrix_basis` on a posed bone destroys work no script
   can re-derive.  Foot rigs in every source measure identity on all 41 bones
   (probed 2026-08-25) so there is nothing to lose there; the six riders carry
   12-13 posed bones each and are copied with `keep_pose=True`.

WHY MESH DATA IS SHARED AND ARMATURE DATA IS SHARED
---------------------------------------------------
`export_lib._copy_mesh_onto` does `t.data = o.data.copy()` because the exporter
MUTATES the copy (weights, DQS, colour attributes).  A library mutates nothing,
and 14 orc rungs differ only in which armour objects they carry -- the body,
head, tusks and choppa are the SAME art.  Sharing datablocks is what keeps a
30-figure horde library at a few MB instead of 30x a single figure.
"""
import hashlib
import json
import math
import os
import struct
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, HERE)

import army_library_roster as R                                        # noqa: E402

#: 1/255 -- one step of an 8-bit channel.  Two materials whose base colours are
#: closer than this render identically and may be merged; anything further apart
#: is a DELIBERATE per-race tone (orc hide L 56 vs goblin hide L 100, recorded
#: 2026-08-25) and merging them would retone one race with the other's leather.
COLOUR_EPS = 1.0 / 255.0

#: clear air between two figures' world AABBs in the library grid.
GRID_GAP = 0.40


# ------------------------------------------------------------- measurement ---

def tri_count(me):
    """Triangles of a mesh datablock, without needing `calc_loop_triangles`."""
    return sum(len(p.vertices) - 2 for p in me.polygons)


def evaluated_aabb(objs):
    """World AABB over the DEPSGRAPH-EVALUATED objects.  `bound_box` on the raw
    object is the pre-modifier box and is the wrong instrument for anything
    carrying an armature modifier."""
    dg = bpy.context.evaluated_depsgraph_get()
    lo = [1e18] * 3
    hi = [-1e18] * 3
    n = 0
    for o in objs:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
            n += 1
        ev.to_mesh_clear()
    assert n, "evaluated_aabb: no mesh vertices"
    return tuple(lo), tuple(hi)


def boxes_overlap(a, b, eps=0.0):
    (alo, ahi), (blo, bhi) = a, b
    return all(alo[i] < bhi[i] - eps and blo[i] < ahi[i] - eps for i in range(3))


def action_fcurves(a):
    """Blender 5 actions are LAYERED and SLOTTED -- `Action.fcurves` does not
    exist (probed 2026-08-25: `hasattr(action, 'fcurves')` is False on every
    action in every source blend here).  The curves live at
    `action.layers[].strips[].channelbags[].fcurves`."""
    for layer in a.layers:
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                for fc in cb.fcurves:
                    yield fc


def action_hash(a):
    """Content hash of an action: every curve's path, index and keyframes, to
    1e-6.  Two actions with the same hash are the same animation whatever they
    are called -- which is how the nine human cavalry blends' nine identical
    copies of the horse `Idle` become one datablock."""
    h = hashlib.md5()
    rows = []
    for fc in action_fcurves(a):
        key = [fc.data_path, str(fc.array_index)]
        for kp in fc.keyframe_points:
            key.append("%d,%d,%d,%d,%d,%d,%s" % (
                int(round(kp.co.x * 1e6)), int(round(kp.co.y * 1e6)),
                int(round(kp.handle_left.x * 1e6)), int(round(kp.handle_left.y * 1e6)),
                int(round(kp.handle_right.x * 1e6)), int(round(kp.handle_right.y * 1e6)),
                kp.interpolation))
        rows.append("|".join(key))
    for r in sorted(rows):
        h.update(r.encode())
    return h.hexdigest()[:16], len(rows)


def mesh_components(me):
    """Per-COMPONENT content hashes of a mesh datablock.

    A single hash answers "are these the same mesh"; it cannot answer "how do
    they differ", and on this roster that second question is the interesting one
    -- nine human cavalry blends each carry a `horse_mesh` and knowing whether
    they differ in GEOMETRY or only in WEIGHTS is the difference between a
    finding and a shrug.  So the components are hashed separately and the strict
    hash is the hash of the parts."""
    out = {}

    def H(tag, feed):
        h = hashlib.md5()
        for b in feed:
            h.update(b)
        out[tag] = h.hexdigest()[:12]

    H("verts", (struct.pack("<3i", *[int(round(c * 1e6)) for c in v.co])
                for v in me.vertices))
    # vertex groups are indexed per OBJECT, so only the (index, weight) pattern
    # is comparable across datablocks; objects sharing a mesh share its layout.
    H("weights", (struct.pack("<iii", v.index, g.group, int(round(g.weight * 1e6)))
                  for v in me.vertices
                  for g in sorted(v.groups, key=lambda x: x.group)))
    H("polys", (struct.pack("<%di" % (len(p.vertices) + 2),
                            *(list(p.vertices)
                              + [p.material_index, 1 if p.use_smooth else 0]))
                for p in me.polygons))
    H("uvs", (struct.pack("<2i", int(round(d.uv[0] * 1e6)), int(round(d.uv[1] * 1e6)))
              for lay in me.uv_layers for d in lay.data))
    try:
        H("normals", (struct.pack("<3i", *[int(round(c * 1e5)) for c in n.vector])
                      for n in me.corner_normals))
    except (AttributeError, RuntimeError):
        out["normals"] = "-"
    H("materials", ((m.name if m else "-").encode() for m in me.materials))
    out["verts_n"] = len(me.vertices)
    out["polys_n"] = len(me.polygons)
    return out


def mesh_hash(me):
    c = mesh_components(me)
    return hashlib.md5(repr(sorted(c.items())).encode()).hexdigest()[:16]


def armature_data_hash(ad):
    """Bone name, parent and rest matrix to 1e-6 -- `export_lib.rest_signature`
    at the DATA level, so it can be taken without an armature object."""
    h = hashlib.md5()
    for b in sorted(ad.bones, key=lambda x: x.name):
        h.update(b.name.encode())
        h.update((b.parent.name if b.parent else "-").encode())
        for row in b.matrix_local:
            h.update(b"".join(struct.pack("<i", int(round(v * 1e6))) for v in row))
    return h.hexdigest()[:16]


def image_hash(img):
    """Hash of an image's PACKED bytes -- the pixels that are actually in the
    blend, never the copy on disk (`export_lib.image_array` records that the two
    are known to differ)."""
    if img.packed_file is not None:
        return hashlib.md5(img.packed_file.data).hexdigest()[:16]
    return "unpacked:%s:%dx%d" % (img.filepath, img.size[0], img.size[1])


def image_pixel_diff(a, b):
    """How far apart two same-size images actually are, in PIXELS.

    `image.pixels` are the DECODED buffer, so this compares what renders rather
    than what the PNG encoder happened to emit -- two byte-different packed files
    can hold identical pixels (different compression level, different metadata),
    and that difference must not be reported as a texture divergence.  Recorded
    in the global ledger: `image.pixels` come back sRGB-encoded already, so the
    numbers below are 0-255 display values, not linear."""
    if tuple(a.size) != tuple(b.size):
        return dict(same_size=False, a=list(a.size), b=list(b.size))
    n = a.size[0] * a.size[1] * 4
    pa = [0.0] * n
    pb = [0.0] * n
    a.pixels.foreach_get(pa)
    b.pixels.foreach_get(pb)
    eps = 1.0 / 255.0
    blk = 0.004
    diff = blank_a = blank_b = only_a = only_b = both = both_diff = 0
    worst = 0.0
    worst_both = 0.0
    for i in range(0, n, 4):
        ka = pa[i] < blk and pa[i + 1] < blk and pa[i + 2] < blk
        kb = pb[i] < blk and pb[i + 1] < blk and pb[i + 2] < blk
        blank_a += ka
        blank_b += kb
        m = max(abs(pa[i + j] - pb[i + j]) for j in range(3))
        if m > eps:
            diff += 1
            worst = max(worst, m)
        if ka and not kb:
            only_b += 1                       # painted in B, blanked in A
        elif kb and not ka:
            only_a += 1
        else:
            both += 1
            if not ka and m > eps:
                both_diff += 1
                worst_both = max(worst_both, m)
    px = n // 4
    return dict(
        same_size=True, pixels=px, pixels_differing=diff,
        fraction=round(diff / float(px), 6),
        worst_channel_delta_255=round(worst * 255.0, 3),
        # THE DISCRIMINATOR THAT MATTERS.  Two copies of one sheet usually differ
        # only because one of them has had its unsampled texels BLANKED
        # (`shrink_unit_sheet.py`'s method) -- that is not an art divergence and
        # must not be reported as one.  The number that says "these are actually
        # different paintings" is the disagreement among texels PAINTED IN BOTH.
        blank_a=blank_a, blank_b=blank_b,
        painted_only_in_a=only_a, painted_only_in_b=only_b,
        painted_in_both=both, painted_in_both_differing=both_diff,
        worst_painted_delta_255=round(worst_both * 255.0, 3),
        verdict=("blanking only -- every texel painted in both is bit-identical"
                 if both_diff == 0 else
                 "GENUINE ART DIVERGENCE: %d of %d texels painted in both disagree, "
                 "worst %.0f/255" % (both_diff, both, worst_both * 255.0)))


def principled(mat):
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return None
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None


def material_signature(mat):
    """What makes two materials the same: the image their texture node points at,
    plus the Principled scalars.  Base colour is compared by VALUE, not by name,
    which is the 1/255 proof."""
    img = None
    if mat.use_nodes and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None:
                img = n.image.name
                break
    b = principled(mat)
    vals = []
    if b is not None:
        for key in ("Base Color", "Metallic", "Roughness", "Alpha",
                    "Specular IOR Level", "IOR"):
            if key in b.inputs:
                dv = b.inputs[key].default_value
                try:
                    vals.append(tuple(round(float(x), 6) for x in dv))
                except TypeError:
                    vals.append(round(float(dv), 6))
    return (img, mat.blend_method if hasattr(mat, "blend_method") else "",
            getattr(mat, "surface_render_method", ""), tuple(vals))


def colour_delta(a, b):
    pa, pb = principled(a), principled(b)
    if pa is None or pb is None:
        return None
    ca = pa.inputs["Base Color"].default_value[:3]
    cb = pb.inputs["Base Color"].default_value[:3]
    return max(abs(x - y) for x, y in zip(ca, cb))


# ------------------------------------------------------------------ naming ---

def dedupe_stem(name):
    """`arm_hide.002` -> `arm_hide`; anything else unchanged."""
    if len(name) > 4 and name[-4] == "." and name[-3:].isdigit():
        return name[:-4]
    return name


def is_dupe_name(name):
    return dedupe_stem(name) != name


# ------------------------------------------------------------ the copy pass ---

def copy_armature(src, keep_pose):
    """Copy an armature OBJECT, sharing its data.  `keep_pose=True` preserves
    every `matrix_basis` and PROVES the pose survived clearing the animation
    data; `keep_pose=False` zeroes them, which is what the shipping exporter does
    to a mount and what every foot rig here already measures anyway."""
    t = src.copy()
    t.data = src.data
    bpy.context.scene.collection.objects.link(t)
    before = None
    if keep_pose:
        bpy.context.view_layer.update()
        before = [pb.matrix.copy() for pb in t.pose.bones]
    t.animation_data_clear()
    if keep_pose:
        bpy.context.view_layer.update()
        after = [pb.matrix.copy() for pb in t.pose.bones]
        worst = max((a - b).to_translation().length for a, b in zip(before, after))
        assert worst < 1e-6, (
            "clearing animation_data MOVED %s's baked pose by %.6f m -- the pose "
            "lives in an action, not in matrix_basis" % (src.name, worst))
    else:
        for pb in t.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
    t.data.pose_position = 'POSE'
    t.hide_viewport = False
    t.hide_render = False
    return t


def copy_mesh_onto(src, newparent, armmap):
    """Copy a mesh OBJECT, SHARING its mesh datablock, onto a new parent."""
    t = src.copy()                        # t.data is the SAME datablock
    bpy.context.scene.collection.objects.link(t)
    mpi = src.matrix_parent_inverse.copy()
    basis = src.matrix_basis.copy()
    t.parent = newparent                  # THIS RESETS matrix_parent_inverse
    t.parent_type = src.parent_type
    t.parent_bone = src.parent_bone
    t.matrix_parent_inverse = mpi         # ... so put it back, after
    t.matrix_basis = basis
    for m in t.modifiers:
        if m.type == 'ARMATURE' and m.object in armmap:
            m.object = armmap[m.object]
    t.hide_viewport = False
    t.hide_render = False
    return t


def relink(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


# ----------------------------------------------------------------- purging ---

def purge_orphans(protect_actions=True):
    """Remove zero-user datablocks until the count stops falling.

    `bpy.ops.outliner.orphans_purge` needs an OUTLINER area and there is none in
    `-b`, so this is the headless equivalent.  Actions are protected by their
    fake user; meshes, armatures, materials and images are not, which is exactly
    the sweep that keeps a 219-object source blend from arriving whole."""
    removed = {"meshes": 0, "armatures": 0, "materials": 0, "images": 0,
               "actions": 0, "objects": 0}
    while True:
        n = 0
        for o in list(bpy.data.objects):
            if o.users == 0:
                bpy.data.objects.remove(o); removed["objects"] += 1; n += 1
        for me in list(bpy.data.meshes):
            if me.users == 0 and not me.use_fake_user:
                bpy.data.meshes.remove(me); removed["meshes"] += 1; n += 1
        for a in list(bpy.data.armatures):
            if a.users == 0 and not a.use_fake_user:
                bpy.data.armatures.remove(a); removed["armatures"] += 1; n += 1
        for m in list(bpy.data.materials):
            if m.users == 0 and not m.use_fake_user:
                bpy.data.materials.remove(m); removed["materials"] += 1; n += 1
        for im in list(bpy.data.images):
            if im.users == 0 and not im.use_fake_user:
                bpy.data.images.remove(im); removed["images"] += 1; n += 1
        if not protect_actions:
            for a in list(bpy.data.actions):
                if a.users == 0:
                    bpy.data.actions.remove(a); removed["actions"] += 1; n += 1
        if n == 0:
            return removed


# ----------------------------------------------------------------- reports ---

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    return path


def save_compressed(path):
    """Save with compression and NO `.blend1` (house law: no blend backups)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    b1 = path + "1"
    if os.path.exists(b1):
        os.remove(b1)
    return os.path.getsize(path)
