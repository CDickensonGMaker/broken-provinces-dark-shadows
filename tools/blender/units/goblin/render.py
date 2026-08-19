"""Reusable render harness. blender -b <file> --python render.py -- <outdir> <tag> [shots]
shots: comma list from front,back,side,head,lineup"""
import bpy, sys, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--")+1:]
OUT = argv[0]; TAG = argv[1]
SHOTS = argv[2].split(",") if len(argv) > 2 else ["front","back","side","head"]
OUT = os.path.abspath(OUT)
os.makedirs(OUT, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH' if os.environ.get("WB") else 'BLENDER_EEVEE'
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Standard'
try: sc.display.shading.light = 'FLAT'; sc.display.shading.color = 'TEXTURE'
except Exception: pass

# flat world light
w = bpy.data.worlds.get("GB_W") or bpy.data.worlds.new("GB_W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.09,0.10,0.12,1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.6
sc.world = w
for o in list(bpy.data.objects):
    if o.type == 'LIGHT': bpy.data.objects.remove(o, do_unlink=True)
def lamp(name, loc, e):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = e; d.angle = 0.6
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
lamp("key",(3,-5,6),3.5); lamp("fill",(-4,-3,2),1.2); lamp("rim",(0,6,4),1.8)

cam = bpy.data.objects.get("Camera")
if cam is None:
    cd = bpy.data.cameras.new("Camera"); cam = bpy.data.objects.new("Camera", cd); sc.collection.objects.link(cam)
sc.camera = cam

def evbounds(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9,)*3); hi = Vector((-1e9,)*3)
    for o in objs:
        ev = o.evaluated_get(dg); m = ev.matrix_world
        for c in ev.bound_box:
            p = m @ Vector(c)
            lo = Vector((min(lo[i],p[i]) for i in range(3))); hi = Vector((max(hi[i],p[i]) for i in range(3)))
    return lo, hi

def shot(name, objs, ang, elev=0.0, pad=1.25, res=(700,1000), zclip=None):
    keep = set(o.name for o in objs)
    for o in sc.objects:
        if o.type == 'MESH': o.hide_render = o.name not in keep
    lo, hi = evbounds(objs)
    if zclip:
        lo.z = max(lo.z, zclip[0]); hi.z = min(hi.z, zclip[1])
        cx = (lo.x+hi.x)*0.5; w = (hi.z-lo.z)*0.8
        lo.x, hi.x = cx-w, cx+w
    c = (lo+hi)*0.5; span = max((hi-lo).x, (hi-lo).z, 0.05)
    d = span*pad*2.2
    a = math.radians(ang); e = math.radians(elev)
    cam.location = c + Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*d
    cam.rotation_euler = (c-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = span*pad*(max(res)/min(res) if res[1]>res[0] else 1)
    cam.data.ortho_scale = span*pad*1.05*(res[1]/res[0] if res[1]>res[0] else 1)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, f"{TAG}_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", sc.render.filepath, "bounds", tuple(round(x,3) for x in lo), tuple(round(x,3) for x in hi))

def group(prefix):
    return [o for o in sc.objects if o.type=='MESH' and o.name.startswith(prefix)]

G = group("gb_"); HU = group("he_"); ORC = group("or_")
if "front" in SHOTS: shot("front", G, 0)
if "back"  in SHOTS: shot("back",  G, 180)
if "side"  in SHOTS: shot("side",  G, 90)
if "q34"   in SHOTS: shot("q34",   G, 35, 8)
if "head"  in SHOTS:
    # frame the HEAD, not the group - the spear tip is 0.9 m above the crown and was
    # silently becoming the subject of every head shot
    Gh = [o for o in G if not o.name.endswith("_spear")]
    lo,hi = evbounds(Gh); zt = hi.z; G = Gh
    shot("head", G, 20, 5, pad=1.15, res=(800,800), zclip=(zt-0.36, zt+0.02))
if "lineup" in SHOTS:
    allm = G+HU+ORC
    if allm: shot("lineup", allm, 0, 0, pad=1.10, res=(1400,900))
print("DONE")
