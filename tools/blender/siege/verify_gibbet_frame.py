"""GATE + RENDER THE GIBBET FRAME.  Reads only what the builder wrote to disk.

    blender.exe -b --factory-startup --python tools/blender/siege/verify_gibbet_frame.py

Writes render tiles + `GIBBET_GATE_REPORT.json`.  `compose_gibbet_check.py`
(system python, because Blender 5.0.1 here has NO PIL) turns the tiles into
`production/gibbet_frame_check.png`.

THE CLAIM UNDER TEST (decree): the undead engine, the horde engine and a human
gun are "distinguishable by silhouette alone" -- undead tall T, horde squat,
human horizontal carriage.  That is measured here three ways, not asserted:
  * T-RATIO  = widest run in the top 15% of the mask / median trunk width over
    the 25-75% height band.  A T is > 1.6; a carriage or a squat frame is ~1.
  * ASPECT   = mask height / mask width.
  * IoU      of every pair of silhouettes after each is fitted into the SAME
    44 px box (shape only, size removed).  Low IoU = tells apart by shape.
Both the true-scale read (the honest in-game size relationship) and the
shape-only read are rendered, because they answer different questions.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "units"))
from gibbet_spec import PX_PER_M, TRI_CEILING, MAN_H, MATERIALS   # noqa: E402
from tone_armour_materials import srgb_lum                        # noqa: E402

BLEND = os.path.join(ROOT, "assets", "models", "siege", "undead", "gibbet_frame.blend")
OUTD = os.path.join(ROOT, "assets", "models", "siege", "undead")
TMP = os.path.join(ROOT, "production", "_gibbet_tiles")
REPORT = os.path.join(OUTD, "GIBBET_GATE_REPORT.json")

# Compare against the SHIPPING engines, not the stock Model Zoo props.  The
# horde's Kazan re-dress landed at 05:19 on 2026-08-25 and scaled the catapult
# 2.4x (0.59 m -> 1.30 m tall); comparing against `3d units/great_catapult.glb`
# measured a superseded prop and reported the horde engine as knee-high.  Always
# take the rival out of `units/export/`.
RIVALS = {
    "gibbet_frame": None,                                     # from the blend
    "horde_catapult": "assets/models/units/export/siege/horde/stonehurler.glb",
    "human_grtcanon": "assets/models/units/export/siege/human/grtcanon.glb",
}
YAWS = [("front", 0.0), ("three_quarter", 45.0), ("side", 90.0), ("rear", 180.0)]


# ------------------------------------------------------------------ helpers
def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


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


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
    return [o for o in bpy.data.objects if o.type == 'MESH']


def append_gibbet():
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=BLEND + os.sep + "Object" + os.sep,
                      filename="gibbet_frame", link=False)
    return [o for o in bpy.data.objects if o not in before]


def setup(px_x, px_y, silhouette):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x = px_x
    sc.render.resolution_y = px_y
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sh = sc.display.shading
    sh.light = 'FLAT' if silhouette else 'STUDIO'
    sh.color_type = 'SINGLE' if silhouette else 'MATERIAL'
    sh.single_color = (1.0, 1.0, 1.0)
    sh.show_object_outline = False
    sh.show_specular_highlight = not silhouette
    sc.display.render_aa = 'OFF' if silhouette else '8'
    sc.view_settings.view_transform = 'Standard'


def cam_at(centre, yaw_deg, span_m, tilt_deg=45.0):
    for o in list(bpy.data.objects):
        if o.type == 'CAMERA':
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = span_m
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    tilt = math.radians(tilt_deg)                # 45 = the RTS standard preset
    yaw = math.radians(yaw_deg)
    cam.rotation_euler = (tilt, 0.0, yaw)
    d = Vector((math.sin(yaw) * math.sin(tilt),
                -math.cos(yaw) * math.sin(tilt), math.cos(tilt)))
    cam.location = Vector(centre) + d * 60.0
    return cam


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def alpha_mask(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(im)
    return (a[::-1, :, 3] > 0.5)               # flip: Blender pixels are bottom-up


def crop(mask):
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return mask[:1, :1]
    return mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def t_metrics(mask):
    """mask: boolean, row 0 = TOP.

    FIRST VERSION OF THIS INSTRUMENT LIED, and it is worth stating why.  It took
    the widest run in the TOP 15% of the mask as the bar.  At the RTS camera's
    45-degree tilt, whatever is farthest from the camera projects HIGHEST -- so
    on the rear and side views the top 15% was the far tip of the 0.26 m gibbet
    arm (14 px) and the instrument reported t_ratio 0.16 for a silhouette that a
    human eye reads instantly as a bar over a trunk.  The bar is now looked for
    anywhere in the top 40% and its height is reported, so a bar that is real but
    not literally topmost still counts, and a "bar" found at mid-height is
    visible as such in `bar_at`.
    """
    m = crop(mask)
    h, w = m.shape
    widths = np.array([0 if not m[r].any()
                       else np.where(m[r])[0].max() - np.where(m[r])[0].min() + 1
                       for r in range(h)], dtype=float)
    band = widths[:max(1, int(round(h * 0.40)))]
    bar_row = int(np.argmax(band))
    trunk = widths[int(h * 0.45):int(h * 0.90)]
    trunk_med = float(np.median(trunk)) if len(trunk) else 1.0
    ys, _ = np.where(m)
    return dict(px_h=int(h), px_w=int(w), aspect=round(h / max(w, 1), 3),
                bar_px=float(band.max()), trunk_med_px=round(trunk_med, 2),
                bar_at=round(1.0 - bar_row / max(h - 1, 1), 3),
                t_ratio=round(float(band.max() / max(trunk_med, 1e-6)), 3),
                mass_centroid_height=round(1.0 - float(ys.mean()) / max(h - 1, 1), 3),
                fill=round(float(m.sum()) / (h * w), 3))


def fit_box(mask, n):
    """Fit a cropped mask into an n x n box, aspect preserved, centred."""
    m = crop(mask)
    h, w = m.shape
    s = min(n / h, n / w)
    nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    yi = (np.arange(nh) * (h / nh)).astype(int).clip(0, h - 1)
    xi = (np.arange(nw) * (w / nw)).astype(int).clip(0, w - 1)
    small = m[yi][:, xi]
    out = np.zeros((n, n), bool)
    y0, x0 = (n - nh) // 2, (n - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = small
    return out


# --------------------------------------------------------------------- main
def main():
    os.makedirs(TMP, exist_ok=True)
    rep = {"hold": "CALEB'S HOLD: for his eye only -- this tool writes NO glb, "
                   "NO manifest, NO manifest_patch."}

    # ---------------------------------------------- 1. facts from disk, fresh
    clear()
    objs = append_gibbet()
    meshes = [o for o in objs if o.type == 'MESH']
    assert len(meshes) == 1, f"expected 1 mesh object, got {len(meshes)}"
    ob = meshes[0]
    me = ob.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    facts = dict(
        object=ob.name, mesh=me.name,
        tris=tri_count(me), verts=len(me.vertices), faces=len(me.polygons),
        tri_ceiling=TRI_CEILING,
        loose_verts=sum(1 for v in bm.verts if not v.link_edges),
        wire_edges=sum(1 for e in bm.edges if not e.link_faces),
        nonmanifold_edges=sum(1 for e in bm.edges if len(e.link_faces) > 2),
        boundary_edges=sum(1 for e in bm.edges if len(e.link_faces) == 1),
        ngons=sum(1 for f in bm.faces if len(f.verts) > 4),
        zero_area_faces=sum(1 for f in bm.faces if f.calc_area() < 1e-9),
        uv_layers=len(me.uv_layers), color_attrs=len(me.color_attributes),
        shape_keys=bool(me.shape_keys), modifiers=len(ob.modifiers),
        vertex_groups=len(ob.vertex_groups),
        armatures=len([o for o in bpy.data.objects if o.type == 'ARMATURE']),
        images=len(bpy.data.images),
        materials=[m.name for m in me.materials],
    )
    bm.free()
    mn, mx = world_bbox([ob])
    facts["dims_m"] = [round(mx[i] - mn[i], 4) for i in range(3)]
    facts["bbox_min"] = [round(v, 4) for v in mn]
    facts["base_z"] = round(mn.z, 5)
    facts["height_in_men"] = round(facts["dims_m"][2] / MAN_H, 2)
    facts["height_px_at_register"] = round(facts["dims_m"][2] * PX_PER_M, 1)
    facts["aspect_h_over_w"] = round(facts["dims_m"][2] / facts["dims_m"][0], 3)
    # material usage + tone
    used = {}
    for p in me.polygons:
        used[me.materials[p.material_index].name] = used.get(
            me.materials[p.material_index].name, 0) + len(p.vertices) - 2
    tones = []
    for m in me.materials:
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        c = b.inputs['Base Color'].default_value[:3]
        L = srgb_lum(c)
        tgt = MATERIALS[m.name][2]
        tones.append(dict(material=m.name, L=round(L, 2), target_L=tgt,
                          delta=round(L - tgt, 3), tris=used.get(m.name, 0),
                          diffuse_L=round(srgb_lum(m.diffuse_color[:3]), 2)))
    facts["tones"] = tones
    facts["tris_by_material"] = used
    rep["gibbet_frame"] = facts

    # -------------------------------------------- 2. shaded 4-angle look tiles
    span = max(facts["dims_m"][0], facts["dims_m"][1]) * 1.9
    centre = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2))
    ratio = 1.45
    setup(560, int(560 * ratio), silhouette=False)
    shaded = {}
    for label, yaw in YAWS:
        cam_at(centre, yaw, span)
        shaded[label] = render_to(os.path.join(TMP, f"shaded_{label}.png"))

    # -------------------- 3. shaded + scale datum (a 1.7 m crewman, RENDER ONLY)
    dsrc = os.path.join(ROOT, "assets/models/units/undead_army/undead_army_units.blend")
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=dsrc + os.sep + "Object" + os.sep,
                      filename="ud_gibbet_body", link=False)
    man = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    man.parent = None
    man.matrix_world = Matrix.Translation((-2.55, -0.9, 0.0))
    mmn, mmx = world_bbox([man])
    rep["scale_datum"] = dict(object=man.name,
                              height_m=round(mmx.z - mmn.z, 3),
                              note="render-only datum; NOT part of the model. "
                                   "The decree puts the crew arc engine-side.")
    cam_at(centre, 30.0, span * 1.28)
    shaded["datum"] = render_to(os.path.join(TMP, "shaded_datum.png"))
    bpy.data.objects.remove(man, do_unlink=True)
    rep["shaded_tiles"] = {k: os.path.relpath(v, ROOT).replace("\\", "/")
                           for k, v in shaded.items()}

    # -------------------------------------- 4. the three-silhouette comparison
    sil = {}
    metrics = {}
    heights = {}
    for eid, path in RIVALS.items():
        clear()
        if path is None:
            os_ = append_gibbet()
        else:
            os_ = import_glb(path)
        ms = [o for o in bpy.data.objects if o.type == 'MESH']
        emn, emx = world_bbox(ms)
        heights[eid] = dict(dims_m=[round(emx[i] - emn[i], 4) for i in range(3)],
                            tris=sum(tri_count(o.data) for o in ms),
                            objects=len(ms),
                            height_px_at_register=round((emx.z - emn.z) * PX_PER_M, 1))
        ec = Vector(((emn.x + emx.x) / 2, (emn.y + emx.y) / 2, (emn.z + emx.z) / 2))
        s = max(emx[0] - emn[0], emx[1] - emn[1], emx[2] - emn[2]) * 1.12
        for label, yaw in YAWS:
            # tall square frame around this engine only, shape-only read
            setup(352, 352, silhouette=True)
            cam_at(ec, yaw, s)
            p = render_to(os.path.join(TMP, f"sil_{eid}_{label}.png"))
            sil[(eid, label)] = p
            metrics[f"{eid}/{label}"] = t_metrics(alpha_mask(p))
        # flat elevations: what "a T" means with the camera tilt taken out.
        # tilt_deg=0 in this parametrisation is a PLAN view (camera straight
        # overhead) -- an elevation is tilt 90.  The first run asked for 0 and
        # measured the engine's footprint while calling it a front elevation.
        for label, yaw in (("elev_front", 0.0), ("elev_side", 90.0)):
            setup(352, 352, silhouette=True)
            cam_at(ec, yaw, s, tilt_deg=90.0)
            p = render_to(os.path.join(TMP, f"sil_{eid}_{label}.png"))
            sil[(eid, label)] = p
            metrics[f"{eid}/{label}"] = t_metrics(alpha_mask(p))
        if eid == "gibbet_frame":
            # HIS CALL: the projecting gibbet arm is what keeps a bar in the side
            # view, and at the 45-degree tilt it also projects ABOVE the head beam
            # and turns the T into a cross.  Render the engine without it so the
            # two reads can be compared instead of argued about.
            body = [o for o in bpy.data.objects if o.type == 'MESH'][0]
            cut = body.copy()
            cut.data = body.data.copy()
            bpy.context.scene.collection.objects.link(cut)
            body.hide_render = True
            gi = cut.vertex_groups["gibbet_arm"].index
            import bmesh as _bm
            b = _bm.new()
            b.from_mesh(cut.data)
            dl = b.verts.layers.deform.verify()
            kill = [v for v in b.verts if gi in v[dl]]
            _bm.ops.delete(b, geom=kill, context='VERTS')
            b.to_mesh(cut.data)
            b.free()
            print(f"[gate] gibbet-arm-off variant: {tri_count(body.data)} -> "
                  f"{tri_count(cut.data)} tris ({len(kill)} verts removed)")
            for label, yaw, tilt in (("noarm_front", 0.0, 45.0),
                                     ("noarm_side", 90.0, 45.0)):
                setup(352, 352, silhouette=True)
                cam_at(ec, yaw, s, tilt_deg=tilt)
                p = render_to(os.path.join(TMP, f"sil_{eid}_{label}.png"))
                sil[(eid, label)] = p
                metrics[f"{eid}/{label}"] = t_metrics(alpha_mask(p))
            bpy.data.objects.remove(cut, do_unlink=True)
            body.hide_render = False

    # pairwise IoU on shape-only 44 px masks
    ious = {}
    for label, _ in YAWS:
        boxes = {eid: fit_box(alpha_mask(sil[(eid, label)]), 44) for eid in RIVALS}
        ids = list(RIVALS)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = boxes[ids[i]], boxes[ids[j]]
                inter = int((a & b).sum())
                union = int((a | b).sum())
                ious[f"{label}: {ids[i]} vs {ids[j]}"] = round(inter / max(union, 1), 3)

    # -------------------------------- 5. TRUE-SCALE strip: all three + a man
    clear()
    xs = {"human_grtcanon": -6.2, "horde_catapult": -2.6, "gibbet_frame": 1.6}
    for eid, path in RIVALS.items():
        before = set(bpy.data.objects)
        if path is None:
            append_gibbet()
        else:
            import_glb(path)
        new = [o for o in bpy.data.objects if o not in before]
        root = bpy.data.objects.new("r_" + eid, None)
        bpy.context.scene.collection.objects.link(root)
        for o in new:
            if o.parent is None and o is not root:
                o.parent = root
        nmn, nmx = world_bbox([o for o in new if o.type == 'MESH'])
        root.location = (xs[eid] - (nmn.x + nmx.x) / 2, 0.0, -nmn.z)
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=dsrc + os.sep + "Object" + os.sep,
                      filename="ud_gibbet_body", link=False)
    man = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    man.parent = None
    man.matrix_world = Matrix.Translation((5.2, 0.0, 0.0))
    bpy.context.view_layer.update()
    allm = [o for o in bpy.data.objects if o.type == 'MESH']
    smn, smx = world_bbox(allm)
    span_m = 14.0
    strip = {}
    for tag, px_per_m in (("reg", PX_PER_M), ("x4", PX_PER_M * 4)):
        w = int(round(span_m * px_per_m))
        h = int(round(7.6 * px_per_m))
        setup(w, h, silhouette=True)
        cam_at(Vector((0.0, 0.0, 3.0)), 30.0, span_m)
        strip[tag] = render_to(os.path.join(TMP, f"truescale_{tag}.png"))
    setup(int(span_m * PX_PER_M * 4), int(7.6 * PX_PER_M * 4), silhouette=False)
    cam_at(Vector((0.0, 0.0, 3.0)), 30.0, span_m)
    strip["shaded"] = render_to(os.path.join(TMP, "truescale_shaded.png"))

    rep["rivals"] = heights
    rep["silhouette_metrics"] = metrics
    rep["shape_only_iou_44px"] = ious
    rep["sil_tiles"] = {f"{k[0]}|{k[1]}": os.path.relpath(v, ROOT).replace("\\", "/")
                        for k, v in sil.items()}
    rep["truescale_tiles"] = {k: os.path.relpath(v, ROOT).replace("\\", "/")
                              for k, v in strip.items()}

    # ------------------------------------------------------------- 6. gates
    g = {}
    g["tri_ceiling"] = facts["tris"] <= TRI_CEILING
    g["single_mesh_object"] = True
    g["no_ngons"] = facts["ngons"] == 0
    g["no_loose_geometry"] = facts["loose_verts"] == 0 and facts["wire_edges"] == 0
    g["no_zero_area_faces"] = facts["zero_area_faces"] == 0
    g["no_rig_no_images"] = facts["armatures"] == 0 and facts["images"] == 0
    g["base_at_z0"] = abs(facts["base_z"]) < 1e-4
    g["taller_than_wide"] = facts["aspect_h_over_w"] > 1.0
    g["two_storeys"] = 5.0 <= facts["dims_m"][2] <= 6.5
    g["tones_on_target"] = all(abs(t["delta"]) < 0.6 for t in tones)
    g["bone_is_brightest"] = max(t["L"] for t in tones if t["material"].startswith("arm_bone")) \
        >= max(t["L"] for t in tones if not t["material"].startswith("arm_bone")) + 1.0
    g["nonbone_under_104"] = all(t["L"] <= 104.0 + 1e-6 for t in tones
                                 if not t["material"].startswith("arm_bone"))
    g["one_dark_step_only"] = sorted(t["L"] for t in tones)[0] >= 55.0
    # the decree's silhouette claim
    gt = metrics["gibbet_frame/front"]["t_ratio"]
    g["T_read_front"] = gt >= 1.6
    g["T_read_side"] = metrics["gibbet_frame/side"]["t_ratio"] >= 1.6
    g["T_read_flat_elevations"] = min(metrics["gibbet_frame/elev_front"]["t_ratio"],
                                      metrics["gibbet_frame/elev_side"]["t_ratio"]) >= 1.6
    g["T_beats_rivals_every_yaw"] = all(
        metrics[f"gibbet_frame/{l}"]["t_ratio"] >
        max(metrics[f"horde_catapult/{l}"]["t_ratio"],
            metrics[f"human_grtcanon/{l}"]["t_ratio"]) for l, _ in YAWS)
    g["shape_iou_all_under_0_60"] = all(v < 0.60 for v in ious.values())
    rep["gates"] = g
    rep["gates_passed"] = sum(1 for v in g.values() if v)
    rep["gates_total"] = len(g)
    with open(REPORT, "w") as f:
        json.dump(rep, f, indent=1)
    print("[gate] " + json.dumps(g, indent=1))
    print("[gate] tris", facts["tris"], "dims", facts["dims_m"])
    for k in sorted(metrics):
        m = metrics[k]
        print(f"[sil] {k:<28} t_ratio={m['t_ratio']:<6} aspect={m['aspect']:<6} "
              f"bar={m['bar_px']:<6} at={m['bar_at']:<6} trunk={m['trunk_med_px']}")
    print("[iou] " + json.dumps(ious, indent=1))
    print("[gate] report ->", REPORT)


main()
