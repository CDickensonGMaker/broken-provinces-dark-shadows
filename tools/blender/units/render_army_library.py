"""CONTACT SHEET per army library.  Writes PNGs.  NEVER saves a blend.

    blender -b --factory-startup --python render_army_library.py -- [--race R]

Output: `production/army_library_<race>.png` -- one frame, every figure in the
race, each labelled with the collection name you would type to find it.

THE LAYOUT IN THE PICTURE IS NOT THE LAYOUT IN THE FILE, deliberately.  The
library grid is COMPACT (one row per unit, 0.40 m of clear air) because it is a
library and not a diorama; the human race is 21 units deep and 3 wide, which
photographs as a 17 m x 70 m corridor.  So the sheet RE-FLOWS the same figures
into a near-square grid, in library order, purely for the frame.  Nothing is
saved: the blend is opened, moved and thrown away.

THE ELEVATION IS DERIVED, NOT PICKED.  At elevation E a figure of height H hides
everything within H/tan(E) behind it, so the row pitch and the camera angle are
one decision: the pitch is set to `max(cell depth, H/tan(E)) + gap` from the
race's OWN tallest figure, and then no row can stand inside the row in front of
it.  A round number would have been right for the humans and wrong for the
2.93 m Tegnar.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import army_library_lib as A                                          # noqa: E402
import army_library_roster as R                                       # noqa: E402
import build_army_libraries as B                                      # noqa: E402

from bpy_extras.object_utils import world_to_camera_view              # noqa: E402
from PIL import Image, ImageDraw, ImageFont                           # noqa: E402

PRODUCTION = os.path.join(R.ROOT, "production")
ELEV = 30.0
CELL_GAP = 0.45
WIDTH_PX = 2200
TARGET_ASPECT = 1.45          # w/h of the finished sheet, before labels
FONTS = (r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\arialbd.ttf",
         r"C:\Windows\Fonts\arial.ttf")


def font(size):
    for p in FONTS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def setup_scene():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.display.shading.show_object_outline = True
    sc.display.shading.background_type = 'VIEWPORT'
    sc.display.shading.background_color = (0.16, 0.17, 0.19)
    # THE BACKGROUND IS COMPOSITED, NOT RENDERED.  `display.shading
    # .background_color` came back pure black through a `-b` Workbench render on
    # 5.0.1 -- measured, not assumed -- and a contact sheet whose background is
    # whatever the engine felt like is a contact sheet that changes colour
    # between Blender versions.  Rendering RGBA and pasting onto a fixed plate
    # gives the same sheet every time.
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'


def figure_objects(race):
    out = []
    # fossils LAST on the sheet.  In the blend they live in their own `_fossils`
    # collection; on a flat contact sheet the only thing keeping a cut figure
    # from reading as roster is where it sits and what its label says.
    for f in sorted(R.figures(race),
                    key=lambda x: (x["key"] in R.FOSSILS,
                                   B.unit_sort_key(x), B.figure_sort_key(x))):
        c = bpy.data.collections.get(f["key"])
        assert c is not None, "no collection %r" % f["key"]
        out.append((f, c, list(c.objects)))
    return out


def reflow(figs):
    """Re-place every figure on a near-square grid.  Returns (cols, cellw, pitch)."""
    boxes = {}
    maxw = maxd = maxh = 0.0
    for f, _c, objs in figs:
        lo, hi = A.evaluated_aabb(objs)
        boxes[f["key"]] = (lo, hi)
        maxw = max(maxw, hi[0] - lo[0])
        maxd = max(maxd, hi[1] - lo[1])
        maxh = max(maxh, hi[2])
    cellw = maxw + CELL_GAP
    e = math.radians(ELEV)
    pitch = max(maxd + CELL_GAP, maxh / math.tan(e) + CELL_GAP)
    n = len(figs)
    # pick the column count whose finished frame is closest to TARGET_ASPECT.
    best, best_err = 1, 1e18
    for cols in range(1, n + 1):
        rows = int(math.ceil(n / float(cols)))
        w = cols * cellw
        h = rows * pitch * math.sin(e) + maxh * math.cos(e)
        err = abs(math.log((w / h) / TARGET_ASPECT))
        if err < best_err:
            best, best_err = cols, err
    cols = best
    nrows = int(math.ceil(n / float(cols)))
    placed = {}
    for i, (f, _c, objs) in enumerate(figs):
        cx = (i % cols) * cellw
        # +Y is AWAY from the camera and therefore UP the frame, so laying rows
        # out in increasing Y prints the roster upside down -- figure 1 at the
        # bottom.  Counting rows down from the back puts the first unit
        # top-left, which is the only order a contact sheet may be read in.
        cy = (nrows - 1 - i // cols) * pitch
        lo, hi = boxes[f["key"]]
        root = next(o for o in objs if o.parent is None)
        root.location.x += cx - (lo[0] + hi[0]) / 2.0
        root.location.y += cy - (lo[1] + hi[1]) / 2.0
        placed[f["key"]] = (cx, cy)
    bpy.context.view_layer.update()
    return cols, cellw, pitch, placed


def frame_camera(figs):
    sc = bpy.context.scene
    e = math.radians(ELEV)
    fwd = Vector((0.0, math.cos(e), -math.sin(e)))
    right = Vector((1.0, 0.0, 0.0))
    up = right.cross(fwd).normalized()
    cam_d = bpy.data.cameras.new("sheet_cam")
    cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new("sheet_cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for _f, _c, objs in figs:
        for o in objs:
            if o.type != 'MESH':
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = ev.matrix_world
            for v in me.vertices:
                pts.append(mw @ v.co)
            ev.to_mesh_clear()
    cen = sum(pts, Vector()) / len(pts)
    us = [(p - cen).dot(right) for p in pts]
    vs = [(p - cen).dot(up) for p in pts]
    ds = [(p - cen).dot(fwd) for p in pts]
    w = max(us) - min(us)
    h = max(vs) - min(vs)
    cu = (max(us) + min(us)) / 2.0
    cv = (max(vs) + min(vs)) / 2.0
    pad = 0.06
    w *= 1 + pad
    h *= 1 + pad
    back = max(abs(min(ds)), abs(max(ds))) + 50.0
    eye = cen + right * cu + up * cv - fwd * back
    # A camera looks along its own -Z with +Y up, so the world matrix's basis
    # COLUMNS are (right, up, -fwd).  Building the whole thing -- rotation and
    # translation -- and assigning it once is the only version that cannot be
    # half-applied by a later `location` write.
    from mathutils import Matrix
    cam.matrix_world = Matrix((
        (right.x, up.x, -fwd.x, eye.x),
        (right.y, up.y, -fwd.y, eye.y),
        (right.z, up.z, -fwd.z, eye.z),
        (0.0, 0.0, 0.0, 1.0)))
    cam_d.ortho_scale = max(w, h)
    cam_d.clip_start = 0.1
    cam_d.clip_end = back * 2 + 200.0
    res_x = WIDTH_PX
    res_y = int(round(WIDTH_PX * h / w))
    sc.render.resolution_x = res_x
    sc.render.resolution_y = max(res_y, 64)
    return cam, right, up, fwd


def render(race, out_png):
    path = R.library_path(race)
    bpy.ops.wm.open_mainfile(filepath=path)
    setup_scene()
    figs = figure_objects(race)
    cols, cellw, pitch, _placed = reflow(figs)
    cam, right, up, fwd = frame_camera(figs)
    sc = bpy.context.scene
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_army_lib_%s.png" % race)
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)

    # ---- label every figure at its own projected position -------------------
    im = Image.open(tmp).convert("RGBA")
    W, H = im.size
    band = max(30, int(round(H * 0.020)))
    head = max(52, int(round(H * 0.030)))
    sheet = Image.new("RGB", (W, H + head), (30, 32, 36))
    sheet.paste(im, (0, head), im)
    dr = ImageDraw.Draw(sheet)
    fbig = font(max(20, head // 2))
    fsm = font(max(11, band // 2))
    dr.text((14, head // 4), "%s army library  --  %d figures, %d units, "
                             "%d actions, %d materials, %.2f MB"
            % (race, len(figs), len({f["unit_id"] for f, _c, _o in figs}),
               len(bpy.data.actions), len(bpy.data.materials),
               os.path.getsize(path) / 1024.0 / 1024.0),
            font=fbig, fill=(235, 232, 225))
    dg = bpy.context.evaluated_depsgraph_get()
    rows = []
    for f, _c, objs in figs:
        lo, hi = A.evaluated_aabb(objs)
        foot = Vector(((lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, lo[2]))
        top = Vector(((lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, hi[2]))
        pf = world_to_camera_view(bpy.context.scene, cam, foot)
        pt = world_to_camera_view(bpy.context.scene, cam, top)
        x = int(round(pf.x * W))
        y = int(round((1.0 - pf.y) * H)) + head
        label = f["key"]
        tw = dr.textlength(label, font=fsm)
        dr.text((x - tw / 2.0, y + 2), label, font=fsm, fill=(232, 226, 210))
        rows.append(dict(key=f["key"], px=[x, y],
                         height_px=int(round((pt.y - pf.y) * H))))
    sheet.save(out_png)
    os.remove(tmp)
    return dict(race=race, png=out_png, size=[sheet.size[0], sheet.size[1]],
                columns=cols, cell_width_m=round(cellw, 4),
                row_pitch_m=round(pitch, 4), elevation_deg=ELEV,
                figures=rows,
                median_figure_height_px=sorted(r["height_px"] for r in rows)
                [len(rows) // 2])


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--race", action="append", default=[])
    args = ap.parse_args(argv)
    races = []
    for r in args.race:
        races.extend(x.strip() for x in r.split(",") if x.strip())
    races = races or list(R.RACES)
    out = {}
    for race in races:
        p = os.path.join(PRODUCTION, "army_library_%s.png" % race)
        rec = render(race, p)
        out[race] = rec
        print("%-14s %s  %dx%d  %d cols  pitch %.2f m  median figure %d px"
              % (race, os.path.basename(p), rec["size"][0], rec["size"][1],
                 rec["columns"], rec["row_pitch_m"],
                 rec["median_figure_height_px"]))
    A.write_json(os.path.join(PRODUCTION, "army_library_render_report.json"), out)
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main(argv))
