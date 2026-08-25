"""VERIFY the four exported human siege GLBs and prove the decimation is under the
RTS read.

    blender -b --factory-startup --python tools/blender/siege/verify_human_siege.py

Two instruments, both required:

  1. THE FILE, FROM DISK, IN A FRESH SCENE.  The GLB's own JSON chunk is parsed
     first (no importer to be charitable for us): images, animations, skins,
     nodes.  Then it is imported and re-measured: tris, mesh count, materials,
     colour attributes, armatures, bbox.  Contract section 6a wants a static mesh
     with no rig, no COLOR_0, no actions, no VAT and a <=1 MB embedded texture.

  2. THE SILHOUETTE, AT THE READ.  Source prop and shipped prop are rendered
     through the SAME orthographic camera at the RTS tilt (-45 deg) at the
     project's 44 px register (1.7 m man = 44 px => 25.88 px/m), four yaws each.
     `delta` is XOR(before, after) / area(before) -- the fraction of the prop's
     own silhouette that moved.  Tolerance: 2.0% per angle.

Outputs `production/human_siege_check.png` and folds both instruments back into
`SIEGE_EXPORT_REPORT.json`.
"""
import json
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# the project's vendored pillow (same path unit_lib.py uses)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylibs"))
from siege_spec import SPEC, TRI_CEILING, PX_PER_M                # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC_DIR = os.path.join(ROOT, "assets", "models", "3d units")
OUT_DIR = os.path.join(ROOT, "assets", "models", "units", "export", "siege", "human")
TMP = os.path.join(os.environ.get("TEMP", "."), "siege_render")
SHEET = os.path.join(ROOT, "production", "human_siege_check.png")

ANGLES = [(0, "front"), (45, "3/4"), (90, "side"), (180, "rear")]
TILE = 112                      # px at the 44 px register -- 4.33 m of frame
SUPER = 4                       # the same frame at 4x, for the eye
SIL_TOL = 0.02                  # 2.0% of the prop's own silhouette
TEXTURE_BUDGET = 1_000_000


# --------------------------------------------------------- read the GLB itself
def glb_facts(path):
    with open(path, "rb") as f:
        blob = f.read()
    magic, ver, total = struct.unpack("<III", blob[:12])
    assert magic == 0x46546C67, "not a GLB: %s" % path
    off = 12
    js = None
    bin_len = 0
    while off < total:
        clen, ctype = struct.unpack("<II", blob[off:off + 8])
        chunk = blob[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf8"))
        elif ctype == 0x004E4942:
            bin_len = clen
        off += 8 + clen + ((4 - clen % 4) % 4 if clen % 4 else 0)
    imgs = js.get("images", [])
    img_bytes = 0
    for im in imgs:
        bv = im.get("bufferView")
        if bv is not None:
            img_bytes += js["bufferViews"][bv].get("byteLength", 0)
    prims = sum(len(m.get("primitives", [])) for m in js.get("meshes", []))
    attrs = set()
    for m in js.get("meshes", []):
        for p in m["primitives"]:
            attrs.update(p["attributes"].keys())
    return {
        "file_bytes": len(blob),
        "bin_chunk_bytes": bin_len,
        "gltf_version": js["asset"]["version"],
        "nodes": len(js.get("nodes", [])),
        "meshes": len(js.get("meshes", [])),
        "primitives": prims,
        "materials": [m.get("name") for m in js.get("materials", [])],
        "images": len(imgs),
        "embedded_texture_bytes": img_bytes,
        "animations": len(js.get("animations", [])),
        "skins": len(js.get("skins", [])),
        "cameras": len(js.get("cameras", [])),
        "vertex_attributes": sorted(attrs),
        "has_COLOR_0": "COLOR_0" in attrs,
        "has_JOINTS_0": "JOINTS_0" in attrs,
    }


# ---------------------------------------------------------------- scene tools
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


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


def import_and_pose(path, yaw_deg=0.0, z_offset=0.0):
    """Import a GLB, yaw it, and shift it in z.

    The silhouette gate compares SHAPE, so both props must sit in the SOURCE's
    own vertical frame.  Lifting each one independently to base-z=0 is the wrong
    instrument and it lied by a factor of ten here: the volley wagon's source
    sinks 0.060 m below its origin while the decimated copy rises 0.018 m, so
    lifting both to zero pushed them 0.078 m (2 px) apart and reported a 20%
    silhouette delta for two shapes that differ by 1%.  The build's z_lift is a
    deliberate contract move (6a: base at z=0) and is reported separately.
    """
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    root = bpy.data.objects.new("pose_root", None)
    bpy.context.scene.collection.objects.link(root)
    # EVERY top-level object, not just the meshes: the glTF importer parents the
    # meshes under its own scene-root empty, so reparenting only MESH objects
    # silently leaves the whole prop unrotated (measured 2026-08-25 -- it turned
    # a 0.4% silhouette delta into a 146% one and looked like a modelling fault).
    for o in list(bpy.data.objects):
        if o is not root and o.parent is None:
            o.parent = root
            o.matrix_parent_inverse = root.matrix_world.inverted()
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    root.location.z += z_offset
    bpy.context.view_layer.update()
    return meshes


def setup_render(px, silhouette):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x = px
    sc.render.resolution_y = px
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


def place_camera(centre, yaw_deg, span_m):
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = span_m
    cam = bpy.data.objects.new("cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    tilt = math.radians(45.0)                       # RTS standard preset: -45
    yaw = math.radians(yaw_deg)
    cam.rotation_euler = (tilt, 0.0, yaw)
    d = Vector((math.sin(yaw) * math.sin(tilt),
                -math.cos(yaw) * math.sin(tilt),
                math.cos(tilt)))                    # camera -> back off along +d
    cam.location = centre + d * 30.0
    return cam


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def mask_of(path):
    from PIL import Image
    a = np.array(Image.open(path).convert("RGBA"))
    return a[:, :, 3] > 128


# ---------------------------------------------------------------------- main
def main():
    os.makedirs(TMP, exist_ok=True)
    rep_path = os.path.join(OUT_DIR, "SIEGE_EXPORT_REPORT.json")
    with open(rep_path) as f:
        report = json.load(f)

    tiles = {}
    for engine_id, spec in SPEC.items():
        ent = report["engines"][engine_id]
        glb = os.path.join(OUT_DIR, "%s.glb" % engine_id)
        facts = glb_facts(glb)

        # --- reimport from disk, fresh scene ---------------------------
        clear()
        bpy.ops.import_scene.gltf(filepath=glb)
        meshes = [o for o in bpy.data.objects if o.type == 'MESH']
        arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
        mn, mx = world_bbox(meshes)
        reimport = {
            "mesh_objects": len(meshes),
            "tris": sum(tri_count(o.data) for o in meshes),
            "verts": sum(len(o.data.vertices) for o in meshes),
            "armatures": len(arms),
            "actions": len(bpy.data.actions),
            "images": len([i for i in bpy.data.images if i.name != 'Render Result']),
            "color_attributes": sum(len(o.data.color_attributes) for o in meshes),
            "shape_keys": sum(1 for o in meshes if o.data.shape_keys),
            "materials": sorted({m.name for o in meshes for m in o.data.materials if m}),
            "uv_layers": sorted({l.name for o in meshes for l in o.data.uv_layers}),
            "dims_m_xyz": [round(mx[i] - mn[i], 4) for i in range(3)],
            "base_z": round(mn.z, 5),
            "ngons": sum(1 for o in meshes for p in o.data.polygons if len(p.vertices) > 4),
            "loose_verts": sum(1 for o in meshes for v in o.data.vertices
                               if not any(v.index in p.vertices for p in o.data.polygons)),
        }

        gates = {
            "tris_under_ceiling": reimport["tris"] <= TRI_CEILING,
            "no_armature": reimport["armatures"] == 0 and facts["skins"] == 0,
            "no_actions": reimport["actions"] == 0 and facts["animations"] == 0,
            "no_color0": not facts["has_COLOR_0"] and reimport["color_attributes"] == 0,
            "no_joints": not facts["has_JOINTS_0"],
            "no_shape_keys": reimport["shape_keys"] == 0,
            "texture_under_1mb": facts["embedded_texture_bytes"] <= TEXTURE_BUDGET,
            "materials_unchanged": reimport["materials"] == ent["materials_before"],
            "uv_present": len(reimport["uv_layers"]) > 0,
            "no_ngons": reimport["ngons"] == 0,
            "base_at_z0": abs(reimport["base_z"]) < 1e-4,
            "single_mesh": reimport["mesh_objects"] == 1,
        }

        # --- silhouette, at the read -----------------------------------
        centre = Vector(((mx[0] + mn[0]) / 2, (mx[1] + mn[1]) / 2, (mx[2] + mn[2]) / 2))
        span = TILE / PX_PER_M
        deltas = {}
        # put the shipped prop back into the source's vertical frame
        un_lift = -ent["z_lift_m"]
        centre.z += un_lift
        for yaw, label in ANGLES:
            for which, path, pose_yaw, dz in (
                    ("after", glb, 0.0, un_lift),
                    ("before", os.path.join(SRC_DIR, spec["source"]), spec["yaw_deg"], 0.0)):
                for scale, tag in ((1, "reg"), (SUPER, "big")):
                    for sil in (True, False):
                        clear()
                        import_and_pose(path, pose_yaw, dz)
                        setup_render(TILE * scale, sil)
                        place_camera(centre, yaw, span)
                        out = os.path.join(TMP, "%s_%s_%s_%s_%s.png" % (
                            engine_id, label.replace("/", ""), which, tag,
                            "sil" if sil else "shd"))
                        render_to(out)
                        tiles[(engine_id, label, which, tag, sil)] = out
            a = mask_of(tiles[(engine_id, label, "before", "reg", True)])
            b = mask_of(tiles[(engine_id, label, "after", "reg", True)])
            A = mask_of(tiles[(engine_id, label, "before", "big", True)])
            B = mask_of(tiles[(engine_id, label, "after", "big", True)])
            deltas[label] = {
                "reg_px_before": int(a.sum()), "reg_px_after": int(b.sum()),
                "reg_delta": round(float(np.logical_xor(a, b).sum()) / max(1, a.sum()), 5),
                "big_delta": round(float(np.logical_xor(A, B).sum()) / max(1, A.sum()), 5),
            }
        worst = max(d["reg_delta"] for d in deltas.values())
        worst_big = max(d["big_delta"] for d in deltas.values())
        gates["silhouette_delta_under_tol"] = worst <= SIL_TOL
        gates = {k: bool(v) for k, v in gates.items()}

        ent["glb_facts"] = facts
        ent["reimport"] = reimport
        ent["silhouette"] = {
            "px_per_m": PX_PER_M, "tile_px": TILE, "tolerance": SIL_TOL,
            "per_angle": deltas,
            "worst_reg_delta": worst, "worst_4x_delta": worst_big,
        }
        ent["gates"] = gates
        ent["PASS"] = all(gates.values())
        print("[%s] tris %d  sil_delta %.4f (4x %.4f)  gates %s" % (
            engine_id, reimport["tris"], worst, worst_big,
            "PASS" if ent["PASS"] else "FAIL " + str([k for k, v in gates.items() if not v])))

    # ------------------------------------------------------------ contact sheet
    from PIL import Image, ImageDraw
    pad, lab = 6, 18
    big = TILE * SUPER
    cols = len(ANGLES) * 2
    W = pad + cols * (big + pad)
    rowh = lab + big + pad + TILE * 2 + pad + lab
    H = 30 + len(SPEC) * (rowh + pad)
    sheet = Image.new("RGB", (W, H), (26, 26, 30))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 8), "HUMAN SIEGE ENGINES  before | after   RTS tilt -45deg, "
                      "orthographic, 4x panel over the 44 px register (25.88 px/m)  "
                      "2026-08-25", fill=(230, 230, 210))
    y = 30
    for engine_id in SPEC:
        ent = report["engines"][engine_id]
        x = pad
        for yaw, label in ANGLES:
            for which in ("before", "after"):
                t = Image.open(tiles[(engine_id, label, which, "big", False)]).convert("RGBA")
                bg = Image.new("RGBA", t.size, (46, 46, 52, 255))
                bg.alpha_composite(t)
                sheet.paste(bg.convert("RGB"), (x, y + lab))
                n = (ent["tris_before"] if which == "before" else ent["tris_after"])
                dr.text((x + 2, y + 3), "%s %s  %s %d tris" % (engine_id, label, which, n),
                        fill=(235, 220, 160) if which == "after" else (170, 175, 185))
                # 44 px register pair under the panel, nearest-upscaled x2
                r = Image.open(tiles[(engine_id, label, which, "reg", False)]).convert("RGBA")
                rb = Image.new("RGBA", r.size, (46, 46, 52, 255))
                rb.alpha_composite(r)
                rb = rb.resize((TILE * 2, TILE * 2), Image.NEAREST)
                sheet.paste(rb.convert("RGB"), (x, y + lab + big + pad))
                x += big + pad
        d = ent["silhouette"]
        dr.text((pad, y + lab + big + pad + TILE * 2 + 2),
                "%s: %d -> %d tris (ceiling %d) | worst silhouette delta at the 44 px "
                "register %.2f%% (4x %.2f%%) | tol %.1f%% | lower strip = the register, "
                "x2 nearest" % (engine_id, ent["tris_before"], ent["tris_after"], TRI_CEILING,
                                100 * d["worst_reg_delta"], 100 * d["worst_4x_delta"],
                                100 * SIL_TOL),
                fill=(160, 210, 160) if ent["PASS"] else (230, 120, 120))
        y += rowh + pad
    sheet.save(SHEET)
    print("sheet ->", SHEET)

    report["verified"] = True
    with open(rep_path, "w") as f:
        json.dump(report, f, indent=1)
    bad = [k for k, v in report["engines"].items() if not v["PASS"]]
    print("###VERIFY_OK###" if not bad else "###VERIFY_FAIL### %s" % bad)


main()
