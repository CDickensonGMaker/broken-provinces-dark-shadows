"""Render one race figure beside the human whose hand made its grip.

    blender -b <units.blend> --python render_palm_rematch.py -- <out.png>

BEFORE and AFTER of the same figure, front and side, against the signed human at
the same orthographic scale and the same ground line.  The numbers are in
production/palm_rematch_*.json; this is the picture that goes to Caleb, and per
the renders-show-the-shipping-state law it shows ONLY the export set for each
figure -- no hitchhiker rigs, no other race in frame.
"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm_frame as PF
import rematch_race_grips as RM
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]

with open(RM.report_path()) as fh:
    rows = json.load(fh)
here = bpy.data.filepath.replace("\\", "/")


def visible(arm_name):
    """Only the objects parented to this armature, plus the armature."""
    keep = {arm_name}
    for o in bpy.data.objects:
        if o.parent and o.parent.name == arm_name:
            keep.add(o.name)
    return keep


def setup(res_x, res_y):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = res_x, res_y
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_shadows = False
    sc.view_settings.view_transform = 'Standard'


def render_one(arm_name, basis_map, azimuth, path, ortho=2.6):
    keep = visible(arm_name)
    for o in bpy.data.objects:
        o.hide_render = (o.name not in keep)
    for wn, b in basis_map.items():
        o = bpy.data.objects.get(wn)
        if o:
            o.rotation_mode = 'QUATERNION'
            o.matrix_basis = Matrix(b)
    bpy.context.view_layer.update()

    arm = bpy.data.objects[arm_name]
    pts = []
    for n in keep:
        o = bpy.data.objects[n]
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    ctr = sum(pts, Vector((0, 0, 0))) / len(pts)

    cam = bpy.data.objects.get("_pm_cam")
    if cam is None:
        cd = bpy.data.cameras.new("_pm_cam")
        cam = bpy.data.objects.new("_pm_cam", cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = ortho
    a = math.radians(azimuth)
    cam.location = ctr + Vector((math.sin(a) * 10.0, -math.cos(a) * 10.0, 0.0))
    cam.rotation_euler = (math.radians(90), 0, a)
    bpy.context.scene.camera = cam
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


setup(520, 760)
tiles = []
for r in rows:
    spec = RM.RACE[r["weapon"]]
    arm = spec["arm"]
    for tag in ("before", "after"):
        for az, side in ((0, "front"), (90, "side")):
            p = os.path.join(os.path.dirname(OUT), "_pm_%s_%s_%s.png"
                             % (r["weapon"], tag, side))
            render_one(arm, {r["weapon"]: r["basis_%s" % tag]}, az, p)
            tiles.append((r["weapon"], tag, side, p))
# leave the blend on the AFTER state (rendering mutated the basis)
for r in rows:
    o = bpy.data.objects.get(r["weapon"])
    if o:
        o.matrix_basis = Matrix(r["basis_after"])
    for ob in bpy.data.objects:
        ob.hide_render = False
bpy.context.view_layer.update()
with open(OUT + ".tiles.json", "w") as fh:
    json.dump(tiles, fh, indent=1)
print("TILES", len(tiles), "->", OUT + ".tiles.json")
