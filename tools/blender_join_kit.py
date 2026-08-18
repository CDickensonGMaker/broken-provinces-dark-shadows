"""
blender_join_kit.py -- batch de-fragment the CatacombsOfGore medieval PSX building kit
for RTS use in BP_RTS_Dark_Shadows.

Each source GLB is a swarm of tiny mesh objects (up to 564 meshes for 1,122 tris),
which Godot turns into one MeshInstance3D per mesh. This pass joins every mesh in a
file into ONE object with N material surfaces, dedupes materials that are byte-identical
duplicates (bricks / bricks.001 / bricks.002 ...), re-exports as GLB, then re-imports the
written file and verifies tris, AABB and per-texture triangle distribution against source.

Source files are opened read-only and never written.

Run (headless only):
  "C:\\Program Files\\Blender Foundation\\Blender 5.0\\blender.exe" -b --factory-startup \
      --python D:\\Projects\\BP_RTS_Dark_Shadows\\tools\\blender_join_kit.py

Re-runnable from scratch; overwrites DEST files.
"""

import bpy
import os
import glob
import json
import sys
from mathutils import Vector

SRC_DIR = r"D:\Projects\CatacombsOfGore\assets\world\buildings"
DST_DIR = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\buildings_joined"
REPORT = os.path.join(DST_DIR, "join_report.json")

# Set pieces / outliers, not kit buildings.
EXCLUDE_EXACT = {
    "willow_dale_updated",
    "modular_house_blocks",
    "modular_house_blocks_1",
    "modular_house_blocks_2",
    "modular_house_blocks_one",
}
EXCLUDE_SUBSTR = ("arena",)

TRI_TOL_PCT = 1.0      # triangle count must be within 1% of source
AABB_TOL = 0.01        # metres


# --------------------------------------------------------------------------- utils
def excluded(stem):
    if stem in EXCLUDE_EXACT:
        return True
    low = stem.lower()
    return any(s in low for s in EXCLUDE_SUBSTR)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # factory reset already drops datablocks; purge any stragglers
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)


def tri_count(me):
    """Fan-triangulation count -- matches what the exporter writes, version-proof."""
    return sum(len(p.vertices) - 2 for p in me.polygons)


def world_aabb(objs):
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for o in objs:
        mw = o.matrix_world
        for v in o.data.vertices:
            w = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    if lo[0] == float("inf"):
        return None
    return [lo, hi]


def base_color_image(mat):
    """Return the image datablock feeding Base Color, or None."""
    if not mat or not mat.use_nodes:
        return None
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            for out in n.outputs:
                for link in out.links:
                    return n.image
            return n.image
    return None


def image_sig(img):
    if img is None:
        return None
    stem = img.name.split(".")[0]
    try:
        nbytes = len(img.packed_file.data) if img.packed_file else img.size[0] * img.size[1]
    except Exception:
        nbytes = -1
    return (stem, tuple(img.size), nbytes)


def mat_sig(mat):
    """Signature for material dedup. Conservative: texture identity + PBR scalars."""
    if mat is None:
        return ("NONE",)
    bsdf = None
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bsdf = n
                break
    if bsdf is None:
        return ("RAW", mat.name.split(".")[0], tuple(round(c, 5) for c in mat.diffuse_color))
    def val(name, default):
        try:
            s = bsdf.inputs[name]
            if s.is_linked:
                return "LINKED"
            v = s.default_value
            try:
                return tuple(round(float(c), 5) for c in v)
            except TypeError:
                return round(float(v), 5)
        except KeyError:
            return default
    return (
        "PBR",
        image_sig(base_color_image(mat)),
        val("Base Color", None),
        val("Metallic", None),
        val("Roughness", None),
        val("Emission Color", None),
        val("Alpha", None),
        mat.blend_method if hasattr(mat, "blend_method") else None,
        getattr(mat, "surface_render_method", None),
        mat.use_backface_culling,
    )


def texture_group(mat):
    """Coarse identity used to validate that geometry kept the right texture."""
    img = base_color_image(mat)
    if img is not None:
        return "IMG:" + img.name.split(".")[0]
    if mat is None:
        return "NOMAT"
    return "MAT:" + mat.name.split(".")[0]


def tris_by_texture(objs):
    """{texture group -> triangles}. Survives material dedup, catches mis-assignment."""
    out = {}
    for o in objs:
        me = o.data
        slots = [ms.material for ms in o.material_slots]
        for p in me.polygons:
            mat = slots[p.material_index] if 0 <= p.material_index < len(slots) else None
            k = texture_group(mat)
            out[k] = out.get(k, 0) + (len(p.vertices) - 2)
    return out


def scene_stats():
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    return dict(
        objects=len(bpy.context.scene.objects),
        meshes=len(meshes),
        tris=sum(tri_count(o.data) for o in meshes),
        verts=sum(len(o.data.vertices) for o in meshes),
        materials=len({ms.material.name for o in meshes for ms in o.material_slots if ms.material}),
        slots=sum(len(o.material_slots) for o in meshes),
        aabb=world_aabb(meshes),
        tex_tris=tris_by_texture(meshes),
    )


def filtered_kwargs(op, kwargs):
    """Only pass args the running Blender's operator actually declares."""
    props = set(op.get_rna_type().properties.keys())
    return {k: v for k, v in kwargs.items() if k in props}


# --------------------------------------------------------------------------- pipeline
def dedupe_materials():
    """Collapse byte-identical duplicate materials across the whole file."""
    canon = {}
    remapped = 0
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        for ms in o.material_slots:
            m = ms.material
            if m is None:
                continue
            sig = mat_sig(m)
            keep = canon.setdefault(sig, m)
            if keep is not m:
                ms.material = keep
                remapped += 1
    return remapped


def join_all(name):
    ctx = bpy.context
    view_layer = ctx.view_layer

    # Unparent (keep world transform) so empties can be dropped safely.
    for o in ctx.scene.objects:
        o.hide_set(False)
        o.hide_viewport = False
        o.select_set(False)
    meshes = [o for o in ctx.scene.objects if o.type == 'MESH']
    for o in meshes:
        o.select_set(True)
    if meshes:
        view_layer.objects.active = meshes[0]
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')

    # Drop everything that is not a mesh (empties/cameras/lights from the glTF root).
    for o in list(ctx.scene.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)

    # Identity-transform join target => joined origin sits at the source file origin (0,0,0),
    # which is how buildings are placed in-game.
    target = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    ctx.scene.collection.objects.link(target)
    target.matrix_world.identity()

    for o in ctx.scene.objects:
        o.select_set(True)
    view_layer.objects.active = target
    bpy.ops.object.join()

    joined = view_layer.objects.active
    joined.name = name
    joined.data.name = name
    bpy.ops.object.material_slot_remove_unused()
    joined.matrix_world.identity()
    return joined


def export_glb(path):
    kwargs = dict(
        filepath=path,
        export_format='GLB',
        use_selection=False,
        export_apply=False,
        export_yup=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_texcoords=True,
        export_normals=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_extras=False,
    )
    bpy.ops.export_scene.gltf(**filtered_kwargs(bpy.ops.export_scene.gltf, kwargs))


def aabb_delta(a, b):
    if a is None or b is None:
        return None
    return max(abs(a[i][j] - b[i][j]) for i in (0, 1) for j in range(3))


def process(src_path):
    stem = os.path.splitext(os.path.basename(src_path))[0]
    dst_path = os.path.join(DST_DIR, os.path.basename(src_path))

    reset_scene()
    bpy.ops.import_scene.gltf(filepath=src_path)
    src = scene_stats()

    remapped = dedupe_materials()
    join_all(stem)
    mid = scene_stats()

    export_glb(dst_path)

    # ---- verify against the file actually written on disk
    reset_scene()
    bpy.ops.import_scene.gltf(filepath=dst_path)
    dst = scene_stats()

    fails = []
    tri_pct = 100.0 * abs(dst["tris"] - src["tris"]) / max(1, src["tris"])
    if tri_pct > TRI_TOL_PCT:
        fails.append("tris %d -> %d (%.2f%%)" % (src["tris"], dst["tris"], tri_pct))
    d = aabb_delta(src["aabb"], dst["aabb"])
    if d is None or d > AABB_TOL:
        fails.append("aabb delta %s" % ("n/a" if d is None else "%.5f" % d))
    if dst["meshes"] < 1:
        fails.append("no mesh in output")
    # geometry must still be wearing the same textures
    keys = set(src["tex_tris"]) | set(dst["tex_tris"])
    for k in sorted(keys):
        a, b = src["tex_tris"].get(k, 0), dst["tex_tris"].get(k, 0)
        if a != b:
            fails.append("texgroup %s tris %d -> %d" % (k, a, b))

    rec = dict(
        file=os.path.basename(src_path),
        src_meshes=src["meshes"], dst_meshes=dst["meshes"],
        src_tris=src["tris"], dst_tris=dst["tris"], tri_pct=round(tri_pct, 4),
        src_verts=src["verts"], dst_verts=dst["verts"],
        src_materials=src["materials"], dst_materials=dst["materials"],
        src_slots=src["slots"], dst_slots=dst["slots"],
        mats_remapped=remapped,
        aabb_delta=None if d is None else round(d, 6),
        src_aabb=src["aabb"], dst_aabb=dst["aabb"],
        joined_objects=mid["meshes"],
        ok=not fails, fails=fails,
        dst_bytes=os.path.getsize(dst_path) if os.path.exists(dst_path) else 0,
    )

    if fails:
        # Never ship a file that failed verification.
        try:
            os.remove(dst_path)
        except OSError:
            pass
        rec["shipped"] = False
    else:
        rec["shipped"] = True
    return rec


def main():
    os.makedirs(DST_DIR, exist_ok=True)
    files = sorted(glob.glob(os.path.join(SRC_DIR, "*.glb")))
    rows = []
    for f in files:
        stem = os.path.splitext(os.path.basename(f))[0]
        if excluded(stem):
            print("SKIP %s" % stem, flush=True)
            continue
        try:
            rec = process(f)
        except Exception as e:
            import traceback
            traceback.print_exc()
            rec = dict(file=os.path.basename(f), ok=False, shipped=False,
                       fails=["exception: %r" % (e,)])
        rows.append(rec)
        print("RESULT %s" % json.dumps(rec, separators=(",", ":")), flush=True)

    with open(REPORT, "w") as fp:
        json.dump(rows, fp, indent=1)
    bad = [r for r in rows if not r.get("ok")]
    print("SUMMARY files=%d ok=%d failed=%d" % (len(rows), len(rows) - len(bad), len(bad)), flush=True)


if __name__ == "__main__":
    main()
