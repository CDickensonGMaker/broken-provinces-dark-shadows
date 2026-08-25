"""BEFORE / AFTER for the Kazan Stone-Thrower, four angles plus the 44 px read.

    blender -b --factory-startup --python tools/blender/siege/render_kazan_check.py

Writes `production/kazan_stonethrower_check.png`.

Row 1  the bare stock catapult (`great_catapult.glb`, untouched on disk)
Row 2  the shipped engine (`assets/models/units/export/siege/horde/stonehurler.glb`,
       reimported the way a consumer opens it -- NOT the working blend, so what
       is rendered is what ships)
Row 3  the 44 px read: both at TRUE RELATIVE SIZE inside one 3.2 m frame at the
       project's 25.88 px/m register, then nearest-upscaled x5 so the shape is
       visible.  This row is the one that answers "does it read more goblin",
       and it is deliberately the only row where the scale fix is visible.

Both rows are framed to the SAME apparent height so rows 1-2 compare dressing
and row 3 compares size -- mixing the two in one image is how a render lies.
"""
import math
import os
import shutil
import sys
import tempfile

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = os.path.join(os.path.dirname(HERE), "units")
for p in (HERE, UNITS):
    if p not in sys.path:
        sys.path.insert(0, p)
import kazan_spec as K                                            # noqa: E402
from siege_spec import PX_PER_M                                   # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC = os.path.join(ROOT, "assets", "models", "3d units", K.SOURCE_GLB)
GLB = os.path.join(ROOT, "assets", "models", "units", "export", "siege", "horde",
                   "%s.glb" % K.ENGINE_ID)
OUT = os.path.join(ROOT, "production", "kazan_stonethrower_check.png")
#: NOT `bpy.app.tempdir`.  `wm.read_factory_settings` PURGES Blender's session
#: temp directory, so the four BEFORE frames vanished the instant the scene was
#: reset for the AFTER pass -- a silent delete that surfaces as a
#: FileNotFoundError in the compositor 16 renders later.  A directory Blender
#: does not own survives the reset; it is removed at the end of the run.
TMP = tempfile.mkdtemp(prefix="kazan_check_")
TILE = 420
FRAME_M = 3.2                    # the common world frame for the 44 px row
ANGLES = (("front", 0.0), ("3/4", 45.0), ("side", 90.0), ("rear", 180.0))
#: the RENDER keeps a rear tile -- a shaded render is not a silhouette and
#: the back of the machine (windlass, levers, drum) is genuinely different
#: art.  The MEASUREMENT drops it, because an unoccluded silhouette mask
#: from the rear is the front mask mirrored.  See `silhouette()`.


def scene_reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_shadows = False
    sh.show_cavity = True
    sh.cavity_type = 'WORLD'
    sc.display.render_aa = '8'
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.09, 0.09, 0.10)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.resolution_percentage = 100
    return sc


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


def sync_viewport_colour():
    """Workbench TEXTURE shading falls back to the VIEWPORT colour for a slot
    with no image, so the untextured stock catapult renders as default grey
    unless its Principled base colour is copied across.  Recorded in
    `tone_armour_materials.py` for exactly this reason."""
    for m in bpy.data.materials:
        nt = getattr(m, "node_tree", None)
        if not nt:
            continue
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b and not b.inputs["Base Color"].is_linked:
            m.diffuse_color = tuple(b.inputs["Base Color"].default_value)


def shoot(path, yaw_deg, ortho_m, res, yaw_offset=0.0, elev=26.0):
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    mn, mx = world_bbox(objs)
    ctr = (mn + mx) / 2.0
    cam_d = bpy.data.cameras.new("c")
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = ortho_m
    cam = bpy.data.objects.new("c", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    a = math.radians(yaw_deg + yaw_offset)
    e = math.radians(elev)
    d = 12.0
    cam.location = ctr + Vector((math.sin(a) * math.cos(e) * d,
                                 -math.cos(a) * math.cos(e) * d,
                                 math.sin(e) * d))
    dirv = (ctr - cam.location).normalized()
    cam.rotation_euler = dirv.to_track_quat('-Z', 'Y').to_euler()
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    bpy.data.cameras.remove(cam_d)
    return mx.z - mn.z


def main():
    import unit_lib                       # puts tools/blender/pylibs on the path
    from PIL import Image, ImageDraw
    shots = {}

    for tag, path, yaw_off in (("before", SRC, 180.0), ("after", GLB, 0.0)):
        # THE CAMERA CONVENTION, MEASURED RATHER THAN ASSUMED.  `shoot` puts the
        # camera at -Y for yaw 0, so yaw 0 renders the face that POINTS -Y.  The
        # contract engine already faces -Y, so it needs no offset; the SOURCE
        # throws +Y (spoon and stone at y +0.27), so it needs 180 or the "front"
        # tile shows its back.  The first run had these the wrong way round and
        # the render is what caught it -- the mantlet turned up in the REAR tile.
        scene_reset()
        bpy.ops.import_scene.gltf(filepath=path)
        sync_viewport_colour()
        objs = [o for o in bpy.data.objects if o.type == 'MESH']
        mn, mx = world_bbox(objs)
        span = max(mx[i] - mn[i] for i in range(3))
        for name, yaw in ANGLES:
            p = os.path.join(TMP, "kz_%s_%s.png" % (tag, name.replace("/", "")))
            shoot(p, yaw, span * 1.35, TILE, yaw_offset=yaw_off)
            shots[(tag, name, "fit")] = p
        # the 44 px row: one fixed world frame for both, so size is comparable
        for name, yaw in ANGLES:
            p = os.path.join(TMP, "kz44_%s_%s.png" % (tag, name.replace("/", "")))
            shoot(p, yaw, FRAME_M, int(round(FRAME_M * PX_PER_M)), yaw_offset=yaw_off)
            shots[(tag, name, "44")] = p
        shots[(tag, "dims")] = [round(mx[i] - mn[i], 3) for i in range(3)]

    small = int(round(FRAME_M * PX_PER_M))
    up = 4
    W = TILE * 4
    H = TILE * 2 + small * up + 96
    sheet = Image.new("RGB", (W, H), (18, 18, 20))
    dr = ImageDraw.Draw(sheet)
    for r, tag in enumerate(("before", "after")):
        for c, (name, _) in enumerate(ANGLES):
            im = Image.open(shots[(tag, name, "fit")]).convert("RGB")
            sheet.paste(im, (c * TILE, r * TILE + 24))
            dr.text((c * TILE + 8, r * TILE + 6),
                    "%s  %s" % (tag.upper(), name), fill=(230, 220, 190))
    y = TILE * 2 + 40
    dr.text((8, y - 18), "44 px READ  -  both in one 3.2 m frame at 25.88 px/m, "
                         "nearest x5.  left half BEFORE (%s m), right half AFTER (%s m)"
            % (shots[("before", "dims")], shots[("after", "dims")]),
            fill=(230, 220, 190))
    # EIGHT tiles across the full width, not four pairs inside four columns --
    # a pair at x5 is 850 px wide and TILE is 420, so the first attempt drew each
    # AFTER thumbnail underneath the next column's BEFORE and the whole row was
    # silently four copies of the stock catapult.
    cellw = W // 8
    for c, (name, _) in enumerate(ANGLES):
        for h, tag in enumerate(("before", "after")):
            im = Image.open(shots[(tag, name, "44")]).convert("RGB")
            im = im.resize((im.width * up, im.height * up), Image.NEAREST)
            x = (c * 2 + h) * cellw + (cellw - im.width) // 2
            sheet.paste(im, (max(0, x), y))
            dr.text(((c * 2 + h) * cellw + 6, y + small * up + 4),
                    "%s %s" % (name, tag), fill=(200, 190, 170))
    sheet.save(OUT)
    shutil.rmtree(TMP, ignore_errors=True)          # disk discipline
    print("[render] %s  %dx%d" % (OUT, sheet.width, sheet.height))
    print("[render] before dims %s  after dims %s"
          % (shots[("before", "dims")], shots[("after", "dims")]))
    print("###RENDER_OK###")


main()
