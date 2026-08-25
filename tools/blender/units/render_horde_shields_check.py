"""The horde's new shields, for Caleb's eye.

    blender -b --factory-startup --python render_horde_shields_check.py -- [orc|goblin|both]

->  production/horde_shields_check.png

Laws kept from `render_horde_check.py`, which is the proven sheet on this project:
each figure comes FROM ITS OWN SHIPPING BLEND isolated to its export set; one
orthographic scale and one ground line across the whole sheet; the idle frame is
the SETTLED frame (least bone travel over the middle 80 %), never frame 1; the
view transform is Standard, never AgX; and the bottom strip is the acceptance
instrument at 96 / 64 / 44 px of figure height.

Plus one this sheet needs and the others did not: **the specular highlight is
OFF**.  Workbench's studiolight put a 3x value lift on the lizard's flat bitumen
pavise and manufactured a defect that does not exist in the flat shader these
assets ship to.  A painted board is exactly the surface that lie shows up on.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                   # noqa: E402
import horde_shields as HS                                             # noqa: E402
import horde_tier_ladder as HL                                         # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OUT = os.path.join(ROOT, "production", "horde_shields_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_shield_check")
RES = (430, 560)

#: which figure of each race carries the sheet.  The SIGNED man, because he is
#: the one Caleb looks at, plus the lowest shielded rung so the ladder step is
#: visible on the same page.
FIGURES = {
    "orc": [(3, "a"), (1, "a"), (2, "b")],
    "goblin": [(4, "a"), (2, "a"), (5, "c")],
}
VIEWS = ((40, "3/4"), (0, "front"), (90, "side"))


def settled_frame(arm, act, step=2):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = [int(v) for v in act.frame_range]
    lo, hi = int(f0 + 0.1 * (f1 - f0)), int(f1 - 0.1 * (f1 - f0))
    prev, best = None, (1e18, lo)
    for f in range(lo, max(lo + 1, hi) + 1, step):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        h = [arm.matrix_world @ pb.head for pb in arm.pose.bones]
        if prev is not None:
            best = min(best, (sum((a - b).length for a, b in zip(h, prev)), f - step))
        prev = h
    return best[1]


def clear_pose(arm):
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()


#: body + extras + weapon.  These are `horde_tier_ladder.UNIT[race]["fixed_tris"]`
#: made explicit: orc 434 + 6 + 84 = 524, goblin 434 + 26 + 84 = 544.
FIXED = {"orc": ("or_bruiser_body", "or_bruiser_tusks", "or_bruiser_choppa"),
         "goblin": ("gb_spearman_body", "gb_spearman_face", "gb_spearman_spear")}


def figure_objects(race, rung, var):
    """Exactly the meshes this rung wears, from the LADDER -- never from a name
    prefix.

    A prefix filter is the trap here and it fired on the first run: the SIGNED
    rung's `obj_prefix` is the bare unit prefix (`or_bruiser`), so
    `startswith(prefix)` matched every tiered object in the file and rendered the
    orc wearing all 89 of them at 4 727 tris.  The ladder knows which five pieces
    a rung has; ask it."""
    keep = set(FIXED[race])
    pfx = HL.obj_prefix(race, rung, var)
    for key in HL.LADDER[race][(rung, var)]:
        _tier, piece = HL._split(key)
        n = "%s_%s" % (pfx, piece)
        assert n in bpy.data.objects, "%s missing from the blend" % n
        keep.add(n)
    sh = HS.obj_name(race, rung, var)
    if sh in bpy.data.objects:
        keep.add(sh)
    return keep


def render_rows(race, rung, var, tag):
    s = HS.RACE[race]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, s["blend"]))
    keep = figure_objects(race, rung, var)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
            o.hide_viewport = False
        elif o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    arm = bpy.data.objects[s["arm"]]
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.display.shading.show_specular_highlight = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM

    act = bpy.data.actions.get("CLIP_idle")
    frame = settled_frame(arm, act) if act else 1
    clear_pose(arm)
    if act:
        ad = arm.animation_data or arm.animation_data_create()
        ad.action = act
        if act.slots:
            ad.action_slot = act.slots[0]
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()

    ortho = 2.30 if race == "orc" else 1.70
    out = []
    for az, label in VIEWS:
        dg = bpy.context.evaluated_depsgraph_get()
        pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
               for n in keep for c in bpy.data.objects[n].bound_box]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, ortho / 2))
        cd = bpy.data.cameras.new("C")
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
        cam = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(cam)
        a = math.radians(az)
        cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0)) * 6.0
        cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat(
            '-Z', 'Y').to_euler()
        sc.camera = cam
        p = os.path.join(TMP, "%s_%s.png" % (tag, label.replace("/", "")))
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
        out.append((label, p))
    tris = sum(sum(len(pp.vertices) - 2 for pp in bpy.data.objects[n].data.polygons)
               for n in keep)
    return out, tris, frame, sorted(keep)


def build_sheet(panels):
    sys.path.insert(0, L.PYLIBS)
    from PIL import Image, ImageDraw
    cols = len(panels)
    W, H = RES
    pad, head, foot = 8, 26, 132
    sheet = Image.new("RGB", (cols * (W + pad) + pad,
                              head + 3 * (H + pad) + foot), (28, 28, 30))
    dr = ImageDraw.Draw(sheet)
    for c, (title, rows, tris, frame, _objs) in enumerate(panels):
        x = pad + c * (W + pad)
        dr.text((x + 4, 6), "%s   %d tris   idle f%d" % (title, tris, frame),
                fill=(232, 228, 220))
        for r, (label, p) in enumerate(rows):
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (40, 40, 44, 255))
            bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB"), (x, head + r * (H + pad)))
            dr.text((x + 4, head + r * (H + pad) + 4), label, fill=(180, 176, 170))
        # 96 / 64 / 44 px squint of the 3/4 view -- the acceptance instrument
        im = Image.open(rows[0][1]).convert("RGBA")
        bg = Image.new("RGBA", im.size, (40, 40, 44, 255))
        bg.alpha_composite(im)
        im = bg.convert("RGB")
        xx = x
        yy = head + 3 * (H + pad) + 4
        for px in (96, 64, 44):
            k = px / float(im.size[1])
            sm = im.resize((max(1, int(im.size[0] * k)), px), Image.LANCZOS)
            sm = sm.resize((sm.size[0] * 2, sm.size[1] * 2), Image.NEAREST)
            sheet.paste(sm, (xx, yy))
            dr.text((xx, yy + sm.size[1] + 2), "%d px" % px, fill=(160, 158, 154))
            xx += sm.size[0] + 10
    sheet.save(OUT)
    print("[shieldshot] wrote", OUT, sheet.size)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = ([a for a in argv if a in ("orc", "goblin", "both")] or ["both"])[0]
    races = ("orc", "goblin") if which == "both" else (which,)
    os.makedirs(TMP, exist_ok=True)
    panels = []
    for race in races:
        for rung, var in FIGURES[race]:
            tag = "%s_t%d%s" % (race, rung, var)
            rows, tris, frame, objs = render_rows(race, rung, var, tag)
            paint = HS.PAINT[race][HS.PAINT_OF_VARIANT[var]][0]
            panels.append(("%s t%d%s  paint %s" % (race, rung, var, paint),
                           rows, tris, frame, objs))
            print("[shieldshot] %-16s %d tris  %d objects  paint %s"
                  % (tag, tris, len(objs), paint))
    build_sheet(panels)


main()
