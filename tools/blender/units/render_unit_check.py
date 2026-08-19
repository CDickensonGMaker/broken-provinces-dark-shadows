"""One unit, four views + a head close-up + the RTS squint strip, on one sheet.

    blender -b --factory-startup --python render_unit_check.py -- <cfg> <out.png>

Full size answers "is the skin painted?"; the 96/64/44 strip answers the only
question that matters in an RTS -- "does it still read?".  Standard view
transform always (AgX crushes flat PSX textures by about a stop).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
RES = (520, 740)
HEAD_RES = (420, 420)


def setup(cfg):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    keep = {cfg["body"]} | {g["name"] for g in cfg.get("gear", [])} | set(cfg.get("extra_meshes", []))
    keep &= {o.name for o in bpy.data.objects}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in keep for c in bpy.data.objects[n].bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return sc, lo, hi


def shoot(sc, ctr, ortho, az, el, res, path):
    sc.render.resolution_x, sc.render.resolution_y = res
    cd = bpy.data.cameras.new("C")
    cd.type = 'ORTHO'
    cd.ortho_scale = ortho
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    a, e = math.radians(az), math.radians(el)
    cam.location = ctr + Vector((math.sin(a) * math.cos(e),
                                 -math.cos(a) * math.cos(e), math.sin(e))) * 6.0
    cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    return path


def main():
    from PIL import Image, ImageDraw
    argv = sys.argv[sys.argv.index("--") + 1:]
    cfg = L.load_config(argv[0] if os.path.isabs(argv[0]) else
                        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "configs", argv[0] + ".json"))
    out = argv[1]
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_unit_check")
    os.makedirs(tmp, exist_ok=True)
    sc, lo, hi = setup(cfg)
    ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
    ortho = max(hi.z - lo.z, 0.6) * 1.08
    shots = []
    for label, az, el in (("front", 0, 0), ("q34", 40, 8), ("side", 90, 0), ("back", 180, 0)):
        shots.append((label, shoot(sc, ctr, ortho, az, el, RES,
                                   os.path.join(tmp, f"{cfg['name']}_{label}.png"))))
    # frame the head off the BODY's bounds, never the whole selection: a 2.25 m
    # spear puts 90% of the union bbox in mid-air and the "head" shot renders sky.
    b = bpy.data.objects[cfg["body"]]
    dg = bpy.context.evaluated_depsgraph_get()
    bp = [b.evaluated_get(dg).matrix_world @ Vector(c) for c in b.bound_box]
    head_ctr = Vector((sum(p.x for p in bp) / 8, sum(p.y for p in bp) / 8,
                       max(p.z for p in bp) - 0.11))
    heads = []
    for label, az in (("head front", 0), ("head q34", 40), ("head side", 90)):
        heads.append((label, shoot(sc, head_ctr, 0.46, az, 0, HEAD_RES,
                                   os.path.join(tmp, f"{cfg['name']}_{label}.png"))))

    W, H = RES
    pad, header = 8, 26
    strip_h = 3 * 96 + 30
    sheet = Image.new("RGB", (max(4 * (W + pad) + pad, 3 * (HEAD_RES[0] + pad) + pad),
                              header + H + HEAD_RES[1] + strip_h + 4 * pad), (58, 58, 64))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 7), f"{cfg['name']} -- {cfg['blend']}", fill=(235, 235, 235))
    for i, (label, p) in enumerate(shots):
        im = Image.open(p).convert("RGBA")
        sheet.paste(im, (pad + i * (W + pad), header), im)
        d.text((pad + i * (W + pad) + 4, header + 4), label, fill=(200, 200, 200))
    y = header + H + pad
    for i, (label, p) in enumerate(heads):
        im = Image.open(p).convert("RGBA")
        sheet.paste(im, (pad + i * (HEAD_RES[0] + pad), y), im)
        d.text((pad + i * (HEAD_RES[0] + pad) + 4, y + 4), label, fill=(200, 200, 200))
    y += HEAD_RES[1] + pad
    front = Image.open(shots[0][1]).convert("RGBA")
    q34 = Image.open(shots[1][1]).convert("RGBA")
    x = pad + 60
    for px in (96, 64, 44):
        for c in (front.crop(front.getbbox()), q34.crop(q34.getbbox())):
            s = c.resize((max(1, int(c.width * px / c.height)), px), Image.LANCZOS)
            s = s.resize((s.width * 3, s.height * 3), Image.NEAREST)
            sheet.paste(s.convert("RGB"), (x, y + (3 * 96 - s.height) // 2), s)
            x += s.width + 10
        x += 24
    d.text((pad, y + 3 * 96 + 6), "SQUINT: 96 / 64 / 44 px, front and 3/4. "
           "Skin must read as skin, not as one flat mass.", fill=(230, 210, 160))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    print("wrote", out, sheet.size)


main()
