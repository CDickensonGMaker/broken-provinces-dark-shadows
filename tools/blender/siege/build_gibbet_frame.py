"""BUILD THE GIBBET FRAME -- undead siege engine.  Headless, re-runnable.

    blender.exe -b --factory-startup --python tools/blender/siege/build_gibbet_frame.py

Writes ONLY:
    assets/models/siege/undead/gibbet_frame.blend      (compressed, no .blend1)
    assets/models/siege/undead/GIBBET_BUILD_REPORT.json

CALEB'S HOLD: no GLB, no manifest, no manifest_patch.  See gibbet_spec.py.

NO PROCEDURAL GEOMETRY.  Every member is a donor part: a gallows timber, a
catapult member, or a bone cut out of the undead skeleton library.  The only
operations applied to a donor are (a) re-proportioning a box member to a new
cross-section and length, which is what a carpenter does to stock, and (b)
UNIFORM scale + rigid placement for anything whose shape carries meaning (the
bones, the sling cup, the shot, the noose).  `bpy.ops.mesh.primitive_*` is
never called.
"""
import json
import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "units"))

from gibbet_spec import (D, DONORS, GALLOWS_SIG, MATERIALS,  # noqa: E402
                         PX_PER_M, TRI_CEILING)
from tone_armour_materials import srgb_lum, solve_scale      # noqa: E402

OUT_DIR = os.path.join(ROOT, "assets", "models", "siege", "undead")
BLEND = os.path.join(OUT_DIR, "gibbet_frame.blend")
REPORT = os.path.join(OUT_DIR, "GIBBET_BUILD_REPORT.json")
STEM = "gibbet_frame"

LOG = []


def log(msg):
    print("[gibbet] " + msg)
    LOG.append(msg)


# --------------------------------------------------------------- primitives
def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def save(tag):
    """Save-as-you-go.  Compressed, and `.blend1` is refused by house law."""
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    log(f"saved [{tag}] -> {os.path.relpath(BLEND, ROOT)}")


def local_bbox(ob):
    co = [v.co for v in ob.data.vertices]
    mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    return mn, mx


def world_bbox(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


# ------------------------------------------------------------- donor loading
DONOR_LIB = {}          # key -> (mesh datablock, provenance string)


def _stash(key, ob, provenance):
    me = ob.data.copy()
    me.name = "donor_" + key
    me.materials.clear()
    # Weld at 1e-4.  Every donor pack here is vertex-SPLIT (a 12-tri catapult box
    # carries 24 verts and 24 boundary edges), and an un-welded donor drags 384
    # spurious boundary edges into the finished engine.  The weld must change
    # ZERO triangles or it is doing something else.
    t0 = tri_count(me)
    bm = bmesh.new()
    bm.from_mesh(me)
    n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    dropped = n0 - len(bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.update()
    assert tri_count(me) == t0, f"donor {key}: weld changed tris {t0}->{tri_count(me)}"
    if dropped:
        log(f"donor {key}: welded {dropped} split verts, {t0} tris unchanged")
    # DEFECT CAUGHT 2026-08-25: a donor mesh datablock is DESTROYED by the next
    # `read_factory_settings` / `open_mainfile`, and the only tell is
    # "ReferenceError: StructRNA of type Mesh has been removed" much later, in
    # the builder.  Every donor now lives in ONE session behind a fake user and
    # survives the orphan purge.
    me.use_fake_user = True
    DONOR_LIB[key] = (me, provenance)
    log(f"donor {key:<14} tris={tri_count(me):<4} verts={len(me.vertices):<4} "
        f"<- {provenance}")


def load_gallows_donors():
    """gallows.glb is fully vertex-split; weld at 1e-4 (changes zero triangles)
    and the 14 real members fall out as loose parts.  Members are matched by
    bbox SIGNATURE, not by name -- the names are import-order artefacts."""
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, DONORS["gallows"]))
    ob = bpy.data.objects["gallows"]
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    before = tri_count(ob.data)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    nv = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    welded = nv - len(bm.verts)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    assert tri_count(ob.data) == before, "weld changed triangles"
    log(f"gallows donor welded: {welded} verts removed, {before} tris unchanged")
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = [o for o in bpy.data.objects if o.type == 'MESH']
    for key, sig in GALLOWS_SIG.items():
        best, berr = None, 1e9
        for p in parts:
            mn, mx = local_bbox(p)
            d = sorted([mx[i] - mn[i] for i in range(3)])
            s = sorted(sig)
            err = sum(abs(d[i] - s[i]) for i in range(3))
            if err < berr:
                best, berr = p, err
        assert berr < 0.01, f"gallows donor {key}: no bbox match (err {berr:.4f})"
        _stash(key, best, f"gallows.glb loose part, bbox {sig}")
    return before


def load_catapult_donors():
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, DONORS["catapult"]))
    for key, name in (("ARM", "ThrowingArm"), ("SPOON", "Spoon.001"),
                      ("SHOT", "Projectile"), ("IRONBAR", "StopBar")):
        ob = bpy.data.objects[name]
        bpy.context.view_layer.objects.active = ob
        for o in bpy.data.objects:
            o.select_set(o is ob)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        _stash(key, ob, f"great_catapult.glb :: {name}")


def load_skeleton_donors():
    """Cut bones out of the undead library's own skeleton body.  `ud_gibbet_body`
    is 9 connected islands; the ones taken here are the head (56 tris) and the
    two upper-arm bones (17 / 22 tris).  Also takes the Gibbet-Risen's noose."""
    blend = os.path.join(ROOT, DONORS["skeleton"])
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=blend + os.sep + "Object" + os.sep,
                      filename="ud_gibbet_body", link=False)
    appended = [o for o in bpy.data.objects if o not in before]
    src = [o for o in appended if o.name.startswith("ud_gibbet_body")][0]
    for o in appended:
        o.parent = None
        o.matrix_world = Matrix()
    pre = set(bpy.data.objects)
    for o in bpy.data.objects:
        o.select_set(o is src)
    bpy.context.view_layer.objects.active = src
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    # ONLY the pieces this separate produced, plus the remainder still in `src`.
    # Matching on data-name prefix instead pulled in the untouched 434-tri whole
    # body and elected IT as the "head" island -- measured, then fixed.
    islands = [o for o in bpy.data.objects if o not in pre] + [src]
    scored = []
    for p in islands:
        mn, mx = local_bbox(p)
        scored.append((p, mn, mx))
    log(f"skeleton donor split into {len(islands)} islands, "
        f"tris={[tri_count(p.data) for p in islands]}")
    # head: the topmost island.  arm bones: the two whose extent is mostly X and
    # whose centre sits between shoulder and elbow height.
    head = max(scored, key=lambda t: t[2].z)[0]
    _stash("SKULL", head, "undead_army_units.blend :: ud_gibbet_body head island")
    arms = sorted([t for t in scored if (t[2].x - t[1].x) > 0.30
                   and 1.2 < (t[1].z + t[2].z) / 2 < 1.45],
                  key=lambda t: t[1].x)
    assert len(arms) >= 2, f"expected 2 upper-arm islands, got {len(arms)}"
    _stash("BONE_L", arms[0][0], "undead_army_units.blend :: ud_gibbet_body upper-arm island (-x)")
    _stash("BONE_R", arms[-1][0], "undead_army_units.blend :: ud_gibbet_body upper-arm island (+x)")


def clear_scene():
    """Donor objects go; the donor MESHES stay (fake user).  Purge so nothing
    the donors dragged in -- materials named `arm_bone` above all -- can collide
    with the materials this build is about to author."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for _ in range(4):
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True,
                                       do_recursive=True)
    assert not [m for m in bpy.data.materials], \
        f"materials survived the purge: {[m.name for m in bpy.data.materials]}"


# --------------------------------------------------------------- placement
PARTS = []              # (object, donor_key, note)


def _new_from_donor(key, name):
    me, prov = DONOR_LIB[key]
    ob = bpy.data.objects.new(name, me.copy())
    bpy.context.scene.collection.objects.link(ob)
    return ob, prov


def _unitise(ob):
    """Map the donor's local bbox onto the unit cube centred at the origin."""
    mn, mx = local_bbox(ob)
    size = Vector((max(mx[i] - mn[i], 1e-6) for i in range(3)))
    ctr = (mn + mx) * 0.5
    for v in ob.data.vertices:
        v.co = Vector(((v.co[i] - ctr[i]) / size[i] for i in range(3)))
    return size


def place_box(key, name, centre, dims, note):
    """Re-proportion a box donor to `dims` and sit it at `centre` (axis-aligned)."""
    ob, prov = _new_from_donor(key, name)
    _unitise(ob)
    for v in ob.data.vertices:
        v.co = Vector((v.co[i] * dims[i] for i in range(3)))
    ob.location = Vector(centre)
    PARTS.append((ob, key, note, prov))
    return ob


def place_bar(key, name, p0, p1, tx, ty, note):
    """Re-proportion a box donor into a bar running p0 -> p1 with cross-section
    tx x ty.  Length comes out of the geometry, never out of object scale."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    ob, prov = _new_from_donor(key, name)
    _unitise(ob)
    for v in ob.data.vertices:
        v.co = Vector((v.co.x * tx, v.co.y * ty, v.co.z * L))
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    ob.matrix_world = Matrix.Translation((p0 + p1) * 0.5) @ rot
    PARTS.append((ob, key, note, prov))
    return ob


def place_rigid(key, name, centre, scale, note, align=None, up_axis=None):
    """UNIFORM scale + rigid placement -- for anything whose shape is the point
    (bones, the sling cup, the shot, the noose).  `align` optionally rotates the
    donor's own longest local axis onto a target direction."""
    ob, prov = _new_from_donor(key, name)
    mn, mx = local_bbox(ob)
    ctr = (mn + mx) * 0.5
    for v in ob.data.vertices:
        v.co = (v.co - ctr) * scale
    M = Matrix.Translation(Vector(centre))
    if align is not None:
        ext = [mx[i] - mn[i] for i in range(3)]
        ax = Vector((0, 0, 0))
        ax[ext.index(max(ext))] = 1.0
        M = M @ ax.rotation_difference(Vector(align).normalized()).to_matrix().to_4x4()
    elif up_axis is not None:
        M = M @ Matrix.Rotation(math.radians(up_axis), 4, 'X')
    ob.matrix_world = M
    PARTS.append((ob, key, note, prov))
    return ob


# ------------------------------------------------------------------- build
def build_frame():
    z_mid = (D["post_z0"] + D["post_z1"]) * 0.5
    h = D["post_z1"] - D["post_z0"]
    for s, tag in ((-1, "l"), (1, "r")):
        place_box("POST", f"post_{tag}", (s * D["post_x"], 0.0, z_mid),
                  (D["post_sq"], D["post_sq"], h),
                  "gallows upright, 12x12 in oak per the 1886 reference")
    place_box("HEADBEAM", "head_beam",
              (0.0, 0.0, (D["beam_z0"] + D["beam_z1"]) * 0.5),
              (D["beam_half"] * 2, D["beam_y"], D["beam_z1"] - D["beam_z0"]),
              "THE T-BAR: the gallows crossbeam, 1.03 m proud of each post")
    place_box("HEADBEAM", "gibbet_arm",
              (0.0, (D["garm_y0"] + D["garm_y1"]) * 0.5,
               (D["garm_z0"] + D["garm_z1"]) * 0.5),
              (D["garm_x"], D["garm_y1"] - D["garm_y0"], D["garm_z1"] - D["garm_z0"]),
              "the projecting gibbet arm -- keeps the T readable in side view")
    for s, tag in ((-1, "l"), (1, "r")):
        place_box("PLATFORM", f"sill_{tag}", (s * D["post_x"], 0.0, D["sill_z1"] * 0.5),
                  (D["sill_x"], D["sill_y"] * 2, D["sill_z1"]),
                  "scaffold block re-cut as a ground sill (no wheels -- see report)")
    for s, tag in ((-1, "f"), (1, "a")):
        place_box("STEP", f"tie_{tag}", (0.0, s * D["tie_y"],
                                         (D["tie_z0"] + D["tie_z1"]) * 0.5),
                  (D["tie_half_x"] * 2, 0.26, D["tie_z1"] - D["tie_z0"]),
                  "scaffold step re-cut as a cross sill")
    for sx, tx in ((-1, "l"), (1, "r")):
        for sy, ty in ((-1, "f"), (1, "a")):
            place_bar("STRINGER", f"brace_{tx}{ty}",
                      (sx * D["post_x"], sy * 0.05, 1.34),
                      (sx * D["post_x"], sy * 0.98, D["post_z0"]),
                      0.20, 0.20,
                      "stair stringer re-cut as a knee brace")
    place_bar("STEP", "axle",
              (-D["axle_half_x"], 0.0, D["axle_z"]),
              (D["axle_half_x"], 0.0, D["axle_z"]),
              2 * D["axle_r"], 2 * D["axle_r"], "the arm's pivot axle")
    for s, tag in ((-1, "l"), (1, "r")):
        place_box("IRONBAR", f"iron_band_{tag}", (s * D["post_x"], 0.0, 4.95),
                  (0.36, 0.36, 0.14), "iron band under the head beam")
        place_box("IRONBAR", f"axle_collar_{tag}", (s * D["post_x"], 0.0, D["axle_z"]),
                  (0.36, 0.34, 0.30), "iron pivot collar")


def arm_geometry():
    t = math.radians(D["arm_tilt_deg"])
    piv = Vector((0.0, 0.0, D["axle_z"]))
    d = Vector((0.0, -math.sin(t), -math.cos(t)))       # long arm: down and FORWARD
    return piv, d, piv + d * D["arm_long"], piv - d * D["arm_short"]


def build_arm_and_cage():
    piv, d, tip_long, tip_short = arm_geometry()
    place_bar("ARM", "throwing_arm", tip_short, tip_long, D["arm_sq"], D["arm_sq"],
              f"catapult throwing arm, one rigid member, "
              f"{D['arm_long']:.2f}:{D['arm_short']:.2f} = "
              f"{D['arm_long'] / D['arm_short']:.2f}:1")
    place_rigid("SPOON", "sling_cup", tip_long + Vector((0, 0, 0.14)),
                D["spoon_scale"], "the sling cup at the long end")
    place_rigid("SHOT", "grave_shot", tip_long + Vector((0, 0, 0.40)),
                D["shot_scale"], "cairn shot, loaded and sitting proud of the cup")

    cy = tip_short.y
    top = tip_short.z - D["chain_len"]
    bot = top - D["cage_h"]
    half = D["cage_w"] * 0.5 - D["cage_bar"] * 0.5
    b = D["cage_bar"]
    for sx, tx in ((-1, "l"), (1, "r")):
        for sy, ty in ((-1, "f"), (1, "a")):
            place_box("IRONBAR", f"cage_bar_{tx}{ty}",
                      (sx * half, cy + sy * half, (top + bot) * 0.5),
                      (b, b, D["cage_h"]),
                      "corpse-cage upright -- the counterweight IS the cage")
    for sx, tx in ((-1, "l"), (1, "r")):
        place_box("IRONBAR", f"cage_yoke_{tx}", (sx * half, cy, top),
                  (b, D["cage_w"], b),
                  "cage yoke: the cage straddles the arm, as a real counterweight does")
    place_box("IRONBAR", "cage_floor", (0.0, cy, bot),
              (D["cage_w"], D["cage_w"], 0.07), "cage floor")
    mid = (top + bot) * 0.5
    for sy, ty in ((-1, "f"), (1, "a")):
        place_box("IRONBAR", f"cage_ring_{ty}", (0.0, cy + sy * half, mid),
                  (D["cage_w"], b, b), "cage mid ring")
    for sx, tx in ((-1, "l"), (1, "r")):
        place_box("IRONBAR", f"cage_ring_{tx}", (sx * half, cy, mid),
                  (b, D["cage_w"], b), "cage mid ring")
    place_bar("IRONBAR", "arm_strap", piv - d * 0.42, piv - d * 0.66, 0.30, 0.30,
              "iron strap: the cage is bolted to the arm, not slung on a chain")
    # what is in the cage
    place_rigid("SKULL", "cage_head", (0.0, cy, mid + 0.30), D["skull_scale"],
                "the grave-weight: a head, cut from ud_gibbet_body")
    place_rigid("BONE_L", "cage_bone", (0.0, cy, bot + 0.20), 1.30,
                "a long bone in the cage floor", align=(0.5, 0.35, 0.1))


def build_dressing():
    """The decree's bone-strut dressing, and the vestigial noose."""
    for s, tag, key in ((-1, "l", "BONE_L"), (1, "r", "BONE_R")):
        p0 = Vector((s * D["post_x"], 0.0, 4.56))
        p1 = Vector((s * 1.16, 0.0, D["beam_z0"] - 0.01))
        mid = (p0 + p1) * 0.5
        L = (p1 - p0).length
        me, _ = DONOR_LIB[key]
        co = [v.co for v in me.vertices]
        nat = max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3))
        place_rigid(key, f"bone_strut_{tag}", mid, L / nat,
                    "SKELETON-LIBRARY BONE STRUT (decree): a long bone lashed as "
                    "the head-beam knee brace -- the brightest thing on the engine",
                    align=(p1 - p0))
    tip = Vector((0.0, D["garm_y0"] + 0.10, D["garm_z0"]))
    place_bar("ROPE", "noose_rope", tip, tip - Vector((0, 0, D["noose_drop"])),
              0.075, 0.075, "the gallows' own hanging rope")
    place_rigid("KNOT", "noose_loop",
                tip - Vector((0, 0, D["noose_drop"] + 0.20)), D["noose_scale"],
                "the gallows' own noose loop: where the unrited hang")


# ------------------------------------------------------------------ finish
def make_materials():
    out = {}
    for name, (rgb, rough, target) in MATERIALS.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        col = list(rgb)
        if name == "ud_grave_timber":
            s = solve_scale(col, target)
            col = [c * s for c in col]
        L = srgb_lum(col)
        assert abs(L - target) < 0.6, f"{name} landed at L {L:.2f}, wanted {target}"
        b.inputs['Base Color'].default_value = (*col, 1.0)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = 0.0
        # Workbench MATERIAL shading and the Solid viewport read `diffuse_color`,
        # NOT the Principled node.  Leaving it at the 0.8 grey default renders
        # every tone gate as identical grey plastic and hides the whole register
        # -- measured 2026-08-25 on the first look render.
        m.diffuse_color = (*col, 1.0)
        m.roughness = rough
        m.metallic = 0.0
        m["measured_L"] = round(L, 2)
        m["target_L"] = target
        out[name] = (m, col, L)
        log(f"material {name:<16} rgb=({col[0]:.5f},{col[1]:.5f},{col[2]:.5f}) L={L:.2f}")
    return out


MAT_OF = {
    # timber
    "post_": "ud_grave_timber", "head_beam": "ud_grave_timber",
    "gibbet_arm": "ud_grave_timber", "sill_": "ud_grave_timber",
    "tie_": "ud_grave_timber", "brace_": "ud_grave_timber",
    "axle": "ud_grave_timber", "throwing_arm": "ud_grave_timber",
    "sling_cup": "ud_grave_timber",
    # iron -- the ONE dark step
    "iron_band_": "arm_rust_dark", "axle_collar_": "arm_rust_dark",
    "cage_bar_": "arm_rust_dark", "cage_yoke_": "arm_rust_dark",
    "cage_floor": "arm_rust_dark", "cage_ring_": "arm_rust_dark",
    "arm_strap": "arm_rust_dark",
    # stone / cloth
    "grave_shot": "arm_bone_grey", "noose_rope": "arm_rag",
    "noose_loop": "arm_rag",
    # bone -- brightest
    "cage_head": "arm_bone", "cage_bone": "arm_bone_grey",
    "bone_strut_": "arm_bone",
}


def material_for(name):
    best = None
    for k, v in MAT_OF.items():
        if name.startswith(k) and (best is None or len(k) > len(best[0])):
            best = (k, v)
    assert best, f"no material rule for part {name}"
    return best[1]


def finish(mats):
    """Tone, vertex-group per member, join, flat-shade, strip UVs, sit on z=0."""
    per_part = []
    for ob, key, note, prov in PARTS:
        mname = material_for(ob.name)
        ob.data.materials.clear()
        ob.data.materials.append(mats[mname][0])
        for p in ob.data.polygons:
            p.material_index = 0
            p.use_smooth = False
        # The skeleton-library donors arrive carrying their SKIN WEIGHTS: 34
        # `mixamorig:*` vertex groups rode into a static siege prop on the skull
        # and the two bones, 21 of them empty.  Nothing errors -- a mesh with
        # bone groups and no armature just sits there looking innocent until an
        # exporter or a rig-detector trips over it.  Strip first, then stamp the
        # ONE group this build wants: the member's own name, so a member can be
        # selected in Edit Mode after the join.
        ob.vertex_groups.clear()
        vg = ob.vertex_groups.new(name=ob.name)
        vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
        while ob.data.uv_layers:
            ob.data.uv_layers.remove(ob.data.uv_layers[0])
        while ob.data.color_attributes:
            ob.data.color_attributes.remove(ob.data.color_attributes[0])
        per_part.append(dict(part=ob.name, donor=key, provenance=prov,
                             material=mname, tris=tri_count(ob.data),
                             verts=len(ob.data.vertices), note=note))
    objs = [p[0] for p in PARTS]
    mn, mx = world_bbox(objs)
    log(f"pre-join bbox  x[{mn.x:.3f},{mx.x:.3f}] y[{mn.y:.3f},{mx.y:.3f}] "
        f"z[{mn.z:.3f},{mx.z:.3f}]")
    for o in bpy.data.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = STEM
    ob.data.name = STEM
    # origin -> base centre in x/y, ground at z = 0 (human siege contract).
    # ORDER MATTERS, and getting it wrong is silent: `join` leaves the object at
    # the FIRST operand's location (here post_l at z=2.645), so a world-space
    # shift written into LOCAL vertex coords and then followed by
    # `location = (0,0,0)` throws that translation away and drops the whole
    # engine 2.645 m through the floor.  Nothing errors; the only tell is the
    # base_z gate.  Apply the transform FIRST, so local == world, then shift.
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mn, mx = world_bbox([ob])
    shift = Vector((-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z))
    for v in ob.data.vertices:
        v.co += shift
    ob.data.update()
    mn2, mx2 = world_bbox([ob])
    assert abs(mn2.z) < 1e-5, f"base_z landed at {mn2.z}"
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.shade_flat()
    return ob, per_part


def measure(ob):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    loose_v = sum(1 for v in bm.verts if not v.link_edges)
    loose_e = sum(1 for e in bm.edges if not e.link_faces)
    nonman_e = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    boundary_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    bm.free()
    mn, mx = world_bbox([ob])
    return dict(tris=tri_count(me), verts=len(me.vertices), faces=len(me.polygons),
                loose_verts=loose_v, wire_edges=loose_e,
                nonmanifold_edges=nonman_e, boundary_edges=boundary_e,
                ngons=ngons, zero_area_faces=zero,
                uv_layers=len(me.uv_layers), color_attrs=len(me.color_attributes),
                materials=[m.name for m in me.materials],
                dims_m=[round(mx[i] - mn[i], 4) for i in range(3)],
                bbox_min=[round(v, 4) for v in mn],
                bbox_max=[round(v, 4) for v in mx])


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gallows_tris = load_gallows_donors()
    load_catapult_donors()
    load_skeleton_donors()
    clear_scene()

    build_frame()
    save("frame")
    build_arm_and_cage()
    save("arm+cage")
    build_dressing()
    save("dressing")
    mats = make_materials()
    ob, per_part = finish(mats)
    # The donor meshes were kept alive by a fake user so they could survive the
    # purge; drop it now or all 14 ship inside the blend as orphan datablocks.
    for me, _ in DONOR_LIB.values():
        me.use_fake_user = False
    for _ in range(3):
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True,
                                       do_recursive=True)
    assert [m.name for m in bpy.data.meshes] == [STEM], \
        f"orphan meshes survive: {[m.name for m in bpy.data.meshes]}"
    assert [o.vertex_groups[i].name for o in [ob] for i in range(len(o.vertex_groups))] \
        == [p["part"] for p in per_part], "vertex groups are not exactly the member list"
    facts = measure(ob)
    log(f"JOINED  tris={facts['tris']}  verts={facts['verts']}  "
        f"dims={facts['dims_m']}")
    assert facts["tris"] <= TRI_CEILING, f"over ceiling: {facts['tris']}"
    assert facts["ngons"] == 0
    assert facts["loose_verts"] == 0 and facts["wire_edges"] == 0
    save("final")

    rep = dict(
        generated=time.strftime("%Y-%m-%dT%H:%M:%S"),
        hold="CALEB'S HOLD 2026-08-25: for his eye only. No GLB, no manifest, "
             "no manifest_patch was written by this tool.",
        decree="production/war_room/siege_weapons_decree_2026-08-25.md (UNDEAD)",
        blend=os.path.relpath(BLEND, ROOT).replace("\\", "/"),
        object=STEM,
        px_per_m_at_44px_read=PX_PER_M,
        tri_ceiling=TRI_CEILING,
        donors={k: v for k, v in DONORS.items()},
        gallows_donor_source_tris=gallows_tris,
        parts=per_part,
        part_count=len(per_part),
        whole=facts,
        height_in_men=round(facts["dims_m"][2] / 1.7, 2),
        height_px_at_register=round(facts["dims_m"][2] * PX_PER_M, 1),
        aspect_h_over_w=round(facts["dims_m"][2] / facts["dims_m"][0], 3),
        arm_ratio=round(D["arm_long"] / D["arm_short"], 2),
        log=LOG,
        seconds=round(time.time() - t0, 1),
    )
    with open(REPORT, "w") as f:
        json.dump(rep, f, indent=1)
    print("[gibbet] report ->", REPORT)


main()
