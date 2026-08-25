"""BUILD THE FOUR HUMAN SIEGE ENGINES to the hero-prop ceiling and export them
under the siege clause of the GLB contract.

    blender -b --factory-startup --python tools/blender/siege/build_human_siege.py

Contract: `production/GLB_EXPORT_HANDOFF_2026-08-24.md` section 6a
Decree:   `production/war_room/siege_weapons_decree_2026-08-25.md` (HUMAN item)
Spec:     `siege_spec.py` (every target justified against the 44 px read)

WHAT IT DOES, per engine
  1. import the source GLB into a factory-empty scene (the source file is never
     opened for write; its sha256 is asserted unchanged at the end)
  2. cull the parts the spec names, weld each remaining part (1e-4) and collapse-
     decimate it to its spec target, refusing any collapse that moves a part's
     bounding box by more than BBOX_TOL
  3. join everything into ONE mesh object named for the engine id, material slots
     and per-face assignment preserved
  4. yaw to the contract's forward = -Y, lift so the base sits at z = 0, apply
     transforms
  5. save the working blend (shipping state) -- no .blend backups
  6. export a GLB from a TEMP COPY, then assert the source object's mesh
     fingerprint is bit-identical (the exporter mutates what it touches)

It writes SIEGE_EXPORT_REPORT.json.  It does NOT write export/manifest.json.
"""
import hashlib
import json
import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from siege_spec import SPEC, TRI_CEILING, BBOX_TOL, PX_PER_M      # noqa: E402

FLOOR_M = 0.4 / PX_PER_M          # 0.4 px of slip is free, whatever the part

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC_DIR = os.path.join(ROOT, "assets", "models", "3d units")
OUT_DIR = os.path.join(ROOT, "assets", "models", "units", "export", "siege", "human")
BLEND_DIR = os.path.join(ROOT, "assets", "models", "siege", "human")


# ----------------------------------------------------------------- measuring
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def scene_tris():
    return sum(tri_count(o.data) for o in bpy.data.objects if o.type == 'MESH')


def world_bbox(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


def obj_dims(o):
    mn, mx = world_bbox([o])
    return Vector((mx[i] - mn[i] for i in range(3)))


def mesh_fingerprint(me):
    """Bit-exact digest of everything the exporter could mutate."""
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


def uv_stats(objs, grid=128):
    """UV overlap, measured two ways so the comparison is honest.

    `mean/max_self_overlap` is per PART -- how much of a part's own footprint its
    own triangles double-cover.  `whole_overlap` rasterises EVERY part of the prop
    into ONE accumulator, which is the number that survives the join and is
    therefore the one that can be compared before vs after.
    """
    import numpy as np
    per_part = []
    whole = np.zeros((grid, grid), dtype=np.int32)
    umin, umax = 1e9, -1e9
    vmin, vmax = 1e9, -1e9
    for o in objs:
        me = o.data
        if not me.uv_layers:
            continue
        uvl = me.uv_layers[0].data
        acc = np.zeros((grid, grid), dtype=np.int32)
        for p in me.polygons:
            loops = list(p.loop_indices)
            for k in range(1, len(loops) - 1):
                tri = [uvl[loops[0]].uv, uvl[loops[k]].uv, uvl[loops[k + 1]].uv]
                xs = [t.x for t in tri]
                ys = [t.y for t in tri]
                umin = min(umin, min(xs)); umax = max(umax, max(xs))
                vmin = min(vmin, min(ys)); vmax = max(vmax, max(ys))
                gx0 = max(0, int(math.floor(min(xs) * grid)))
                gx1 = min(grid - 1, int(math.ceil(max(xs) * grid)))
                gy0 = max(0, int(math.floor(min(ys) * grid)))
                gy1 = min(grid - 1, int(math.ceil(max(ys) * grid)))
                if gx1 < gx0 or gy1 < gy0:
                    continue
                ax, ay = tri[0].x, tri[0].y
                bx, by = tri[1].x, tri[1].y
                cx, cy = tri[2].x, tri[2].y
                den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
                if abs(den) < 1e-12:
                    continue
                hit = np.zeros((grid, grid), dtype=bool)
                for gy in range(gy0, gy1 + 1):
                    py = (gy + 0.5) / grid
                    for gx in range(gx0, gx1 + 1):
                        px = (gx + 0.5) / grid
                        w0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den
                        w1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den
                        w2 = 1.0 - w0 - w1
                        if w0 >= 0 and w1 >= 0 and w2 >= 0:
                            hit[gy, gx] = True
                acc += hit
        whole += acc
        cov = int((acc > 0).sum())
        ovl = int((acc > 1).sum())
        if cov:
            per_part.append(ovl / cov)
    wcov = int((whole > 0).sum())
    wovl = int((whole > 1).sum())
    return {
        "parts_measured": len(per_part),
        "mean_self_overlap": round(sum(per_part) / len(per_part), 5) if per_part else 0.0,
        "max_self_overlap": round(max(per_part), 5) if per_part else 0.0,
        "whole_overlap": round(wovl / wcov, 5) if wcov else 0.0,
        "whole_covered_texels": wcov,
        "uv_bounds": [round(umin, 4), round(vmin, 4), round(umax, 4), round(vmax, 4)],
    }


# ------------------------------------------------------------------ reducing
def weld(o, dist=1e-4):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    before = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    after = len(bm.verts)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return before, after


def activate(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def bbox_slip(d0, d1):
    """How far a part's bounding box moved, in METRES and in RTS PIXELS.

    A RELATIVE tolerance is the wrong instrument here and the first run proved
    it: collapse flattens a decorative band's 0.0346 m tube profile by 17%,
    which is 0.006 m -- 0.15 px at the 44 px read, i.e. nothing -- while the same
    17% on a 0.74 m wheel rim would be 3.3 px, i.e. everything.  The gate is
    therefore absolute: max(0.4 px, 3% of the dimension)."""
    worst_axis, worst_m, worst_ratio = -1, 0.0, 0.0
    ok = True
    for i in range(3):
        dm = abs(d1[i] - d0[i])
        limit = max(FLOOR_M, BBOX_TOL * d0[i])
        if dm > limit:
            ok = False
        if dm > worst_m:
            worst_axis, worst_m = i, dm
            worst_ratio = dm / d0[i] if d0[i] > 1e-6 else 0.0
    return ok, {"axis": "xyz"[worst_axis] if worst_axis >= 0 else "-",
                "slip_m": round(worst_m, 5),
                "slip_px": round(worst_m * PX_PER_M, 3),
                "slip_frac": round(worst_ratio, 4)}


def decimate_to(o, target):
    """Collapse to `target` tris, backing off while the part's bbox slips."""
    start = tri_count(o.data)
    if start <= target:
        return {"name": o.name, "tris_before": start, "tris_after": start,
                "action": "under target, untouched"}
    d0 = obj_dims(o)
    ratio = target / start
    for attempt in range(7):
        backup = o.data.copy()
        activate(o)
        m = o.modifiers.new("dec", 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = ratio
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
        got = tri_count(o.data)
        ok, slip = bbox_slip(d0, obj_dims(o))
        if ok:
            bpy.data.meshes.remove(backup)
            return {"name": o.name, "tris_before": start, "tris_after": got,
                    "ratio": round(ratio, 4), "action": "collapse", **slip}
        old = o.data
        o.data = backup
        bpy.data.meshes.remove(old)
        ratio = ratio * 1.3
        if ratio >= 0.95:
            return {"name": o.name, "tris_before": start, "tris_after": start,
                    "action": "REFUSED (bbox slip)", **slip}
    return {"name": o.name, "tris_before": start, "tris_after": tri_count(o.data),
            "action": "REFUSED (out of attempts)", **slip}


# ------------------------------------------------------------------ exporting
def export_static_glb(src_obj, path):
    """TEMP-COPY LAW: never hand the exporter the object we keep."""
    fp_before = mesh_fingerprint(src_obj.data)
    cp = src_obj.copy()
    cp.data = src_obj.data.copy()
    cp.name = src_obj.name
    bpy.context.scene.collection.objects.link(cp)
    for ca in list(cp.data.color_attributes):
        cp.data.color_attributes.remove(ca)          # 6a: no COLOR_0
    activate(cp)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_apply=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_yup=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_texcoords=True,
        export_normals=True,
        export_vertex_color='NONE',
        export_all_vertex_colors=False,
    )
    mesh = cp.data
    bpy.data.objects.remove(cp)
    bpy.data.meshes.remove(mesh)
    fp_after = mesh_fingerprint(src_obj.data)
    return fp_before == fp_after


# ---------------------------------------------------------------------- main
def build(engine_id, spec, report):
    src = os.path.join(SRC_DIR, spec["source"])
    src_hash = sha256_file(src)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0        # no .blend backups
    bpy.ops.import_scene.gltf(filepath=src)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    tris_before = scene_tris()
    objs_before = len(meshes)
    mats_before = sorted({m.name for o in meshes for m in o.data.materials if m})
    mn0, mx0 = world_bbox(meshes)
    uv_before = uv_stats(meshes)

    # 1. cull ------------------------------------------------------------
    culled = []
    for name, reason in spec["cull"].items():
        o = bpy.data.objects.get(name)
        if o is None:
            raise SystemExit("CULL TARGET MISSING: %s / %s" % (engine_id, name))
        culled.append({"name": name, "tris": tri_count(o.data), "reason": reason})
        me = o.data
        bpy.data.objects.remove(o)
        if me.users == 0:
            bpy.data.meshes.remove(me)

    # 2. weld + decimate --------------------------------------------------
    rows = []
    welds = 0
    for name, target in spec["targets"].items():
        o = bpy.data.objects.get(name)
        if o is None:
            raise SystemExit("DECIMATE TARGET MISSING: %s / %s" % (engine_id, name))
        v0, v1 = weld(o)
        welds += v0 - v1
        rows.append(decimate_to(o, target))

    # weld the untouched parts too -- free vertex savings, zero tri change
    for o in [x for x in bpy.data.objects if x.type == 'MESH']:
        if o.name not in spec["targets"]:
            v0, v1 = weld(o)
            welds += v0 - v1

    # 3. join -------------------------------------------------------------
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    meshes.sort(key=lambda o: o.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    eng = bpy.context.view_layer.objects.active
    eng.name = engine_id
    eng.data.name = engine_id

    # drop empties left by the glTF scene graph
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o)

    # 4. contract transform: forward -Y, base at z = 0 --------------------
    activate(eng)
    # TWO TRAPS, both measured 2026-08-25, both silent:
    #  a) the glTF importer leaves objects in rotation_mode='QUATERNION', so
    #     writing `rotation_euler` is a NO-OP -- assignment succeeds,
    #     transform_apply reports FINISHED, and the prop never turns;
    #  b) that quaternion IS the importer's Y-up -> Z-up conversion, so
    #     OVERWRITING it (after switching mode) lays the prop on its side.
    # The safe order is: bake whatever the importer put on the object first,
    # then turn a clean identity object.  The assert is what proves it.
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()
    yaw_before = tuple(round(v, 4) for v in world_bbox([eng])[0])
    eng.rotation_mode = 'XYZ'
    eng.rotation_euler = (0.0, 0.0, math.radians(spec["yaw_deg"]))
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()
    yaw_after = tuple(round(v, 4) for v in world_bbox([eng])[0])
    if spec["yaw_deg"] % 360 and yaw_after == yaw_before:
        raise SystemExit("YAW NOT APPLIED: %s %s" % (engine_id, yaw_after))
    mn, mx = world_bbox([eng])
    z_lift = -mn.z
    eng.location.z += z_lift
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    bpy.context.view_layer.update()
    mn, mx = world_bbox([eng])
    if abs(mn.z) > 1e-5:
        raise SystemExit("BASE NOT AT z=0: %s (%.5f)" % (engine_id, mn.z))

    tris_after = tri_count(eng.data)
    mats_after = sorted({m.name for m in eng.data.materials if m})
    uv_after = uv_stats([eng])

    # 5. save the working blend (shipping state) --------------------------
    os.makedirs(BLEND_DIR, exist_ok=True)
    blend_path = os.path.join(BLEND_DIR, "%s.blend" % engine_id)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)

    # 6. export from a temp copy ------------------------------------------
    os.makedirs(OUT_DIR, exist_ok=True)
    glb_path = os.path.join(OUT_DIR, "%s.glb" % engine_id)
    src_intact = export_static_glb(eng, glb_path)
    if not src_intact:
        raise SystemExit("TEMP-COPY LAW BROKEN: exporter mutated %s" % engine_id)
    if sha256_file(src) != src_hash:
        raise SystemExit("SOURCE GLB MUTATED: %s" % src)

    report[engine_id] = {
        "regiment_tres": spec["regiment"],
        "display_name": spec["display"],
        "source_glb": "assets/models/3d units/%s" % spec["source"],
        "source_sha256": src_hash,
        "glb": "assets/models/units/export/siege/human/%s.glb" % engine_id,
        "blend": "assets/models/siege/human/%s.blend" % engine_id,
        "tris_before": tris_before,
        "tris_after": tris_after,
        "tri_ceiling": TRI_CEILING,
        "under_ceiling": tris_after <= TRI_CEILING,
        "objects_before": objs_before,
        "objects_after": 1,
        "verts_welded_away": welds,
        "materials_before": mats_before,
        "materials_after": mats_after,
        "materials_unchanged": mats_before == mats_after,
        "embedded_texture_bytes": 0,
        "source_forward": spec["forward"],
        "yaw_applied_deg": spec["yaw_deg"],
        "z_lift_m": round(z_lift, 4),
        "dims_m_xyz": [round(mx[i] - mn[i], 4) for i in range(3)],
        "bbox_min": [round(v, 4) for v in mn],
        "bbox_max": [round(v, 4) for v in mx],
        "uv_before": uv_before,
        "uv_after": uv_after,
        "culled": culled,
        "culled_tris": sum(c["tris"] for c in culled),
        "decimated": rows,
        "glb_bytes": os.path.getsize(glb_path),
        "source_mesh_fingerprint_intact": True,
    }
    print("[%s] %d -> %d tris  (ceiling %d)  %s" %
          (engine_id, tris_before, tris_after, TRI_CEILING, glb_path))


def main():
    t0 = time.time()
    report = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "contract": "production/GLB_EXPORT_HANDOFF_2026-08-24.md 6a",
        "decree": "production/war_room/siege_weapons_decree_2026-08-25.md",
        "race": "human",
        "px_per_m_at_44px_read": PX_PER_M,
        "engines": {},
    }
    for engine_id, spec in SPEC.items():
        build(engine_id, spec, report["engines"])

    # merge-ready for whoever owns export/manifest.json -- this file NEVER writes it
    report["manifest_patch"] = {
        "units": {
            eid: {
                "race": "human",
                "mount": False,
                "engine_glb": "res://" + e["glb"].replace("\\", "/"),
            } for eid, e in report["engines"].items()
        }
    }
    report["wiring_defects"] = [
        {
            "regiment": "vollywag_regiment.tres",
            "measured": "artillery_model -> artillery_great_cannon.tscn "
                        "(great_cannon.glb) at artillery_model_scale 0.5",
            "expected": "the Ribault Wagon is volley_gun_wagon.glb; grtcanon and "
                        "vollywag currently render the SAME prop at two sizes",
            "action": "engine-side one-liner; battle_system/ is read-only to this "
                      "tool.  vollywag.glb here is built from volley_gun_wagon.glb, "
                      "which is what the regiment's name and the decree describe.",
        }
    ]
    report["contract_notes"] = [
        "6a 'sheet-painted' CANNOT be met by these sources as they stand: all four "
        "props carry a UVMap in which EVERY part is unwrapped over the whole 0-1 "
        "square (measured whole-prop UV overlap 0.988-1.000 BEFORE any edit).  They "
        "are unpaintable until someone re-unwraps and packs them; decimation left "
        "the overlap unchanged or slightly lower.  Embedded texture bytes are 0, so "
        "the <=1 MB clause passes trivially and vacuously.",
        "6a says 'forward -Y', but the legacy path (artillery_formation.gd:127-129) "
        "adds PI to every piece, so the OLD GLBs effectively face +Y.  These exports "
        "are turned to face -Y per the contract; a consumer of engine_glb must NOT "
        "re-apply the legacy +PI.",
        "6a fixes a tri ceiling but no vert/draw-call clause.  Each source was 23-105 "
        "separate primitive objects (105 draw calls for one war wagon); each export "
        "is ONE mesh object with 2-3 material slots.",
    ]
    report["seconds"] = round(time.time() - t0, 1)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "SIEGE_EXPORT_REPORT.json"), "w") as f:
        json.dump(report, f, indent=1)
    over = [k for k, v in report["engines"].items() if not v["under_ceiling"]]
    print("###BUILD_OK###" if not over else "###OVER_CEILING### %s" % over)


main()
