"""Side-on review of the beat-corrected mounted attacks, rendered FROM DISK the way
a consumer loads the file, in the project's shipping PSX look (Workbench / STUDIO /
TEXTURE, nearest-neighbour on every image texture, Standard view transform).

Nine tiles: the eight mounted units on their attack, plus the derived riding clip
(his lance wind-back held over a whole horse WalkSlow cycle).  The riding tile is
the SAME objects with a different action pair, so it is rendered as its own tag with
the actions swapped in and out.
"""
import json, math, os, sys
import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC = os.path.join(ROOT, r"production\cavalry_attack_review.blend")
BUILD = json.load(open(os.path.join(ROOT, r"production\mounted_beat_attacks.json")))
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_beat_attacks")
CELL = (360, 470)
NF = 48
AZ = -62.0          # his weapon side: the rider faces -Y, his right is -X
EL = 6.0

COLL = {"knight_lance": "human_cavalry_knight_lance",
        "knight_lance_charge": "human_cavalry_knight_lance_charge",
        "knight_spear": "human_cavalry_knight_spear",
        "knight_spear_charge": "human_cavalry_knight_spear_charge",
        "knight_arming_sword": "human_cavalry_knight_arming_sword",
        "knight_horseman_axe": "human_cavalry_knight_horseman_axe",
        "provincial_swords": "human_cavalry_provincial_swords",
        "archer": "human_cavalry_archer",
        "RIDE_lance_couched": "human_cavalry_knight_lance"}
ORDER = ["knight_lance", "knight_lance_charge", "knight_spear", "knight_spear_charge",
         "knight_arming_sword", "knight_horseman_axe", "provincial_swords", "archer",
         "RIDE_lance_couched"]

bpy.ops.wm.read_homefile(use_empty=True)
RIDE = [BUILD["ride"]["rider"], BUILD["ride"]["mount"]]
with bpy.data.libraries.load(SRC, link=False) as (s, d):
    d.collections = list(s.collections)
    d.actions = [n for n in s.actions if n in RIDE]
for c in bpy.data.collections:
    if c.name not in [x.name for x in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(c)
sc = bpy.context.scene
# PSX assets smear under linear filtering and read as broken -- nearest, always.
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                n.interpolation = 'Closest'
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_cavity = False
sc.display.shading.show_shadows = False
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = CELL
sc.render.image_settings.file_format = 'PNG'
for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam); sc.camera = cam
os.makedirs(TMP, exist_ok=True)

lance = bpy.data.objects["PSXRig_knight"]
hrig = bpy.data.objects["horse_rig"]
KEEP = (lance.animation_data.action, hrig.animation_data.action)


def use_ride(on):
    for ob, nm, kp in ((lance, RIDE[0], KEEP[0]), (hrig, RIDE[1], KEEP[1])):
        a = bpy.data.actions[nm] if on else kp
        ob.animation_data.action = a
        if a and a.slots:
            ob.animation_data.action_slot = a.slots[0]


for tag in ORDER:
    ride = tag.startswith("RIDE")
    use_ride(ride)
    objs = [o for o in bpy.data.collections[COLL[tag]].objects
            if o.type == 'MESH' and o.name.split(".")[0] not in ("review_floor",)]
    figure = [o for o in objs if "_body" in o.name or o.name.split(".")[0] == "horse"]
    # ONE fixed frame per tile, fitted over the WHOLE clip, so the camera cannot
    # breathe and a growing silhouette cannot hide inside a re-fit.
    lo = Vector((9e9, 9e9, 9e9)); hi = Vector((-9e9, -9e9, -9e9))
    wlo = Vector((9e9, 9e9, 9e9)); whi = Vector((-9e9, -9e9, -9e9))
    for f in range(1, NF + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        for o in objs:
            for c in o.bound_box:
                p = o.matrix_world @ Vector(c)
                if o in figure:
                    lo = Vector((min(lo[i], p[i]) for i in range(3)))
                    hi = Vector((max(hi[i], p[i]) for i in range(3)))
                wlo = Vector((min(wlo[i], p[i]) for i in range(3)))
                whi = Vector((max(whi[i], p[i]) for i in range(3)))

    def span(a, b):
        return max(b.z - a.z, (b.x - a.x) * CELL[1] / CELL[0],
                   (b.y - a.y) * CELL[1] / CELL[0])
    # FRAME THE WEAPON TOO, up to a cap -- a 3.22 m lance framed in full shrinks the
    # rider to nothing, and he is the thing being judged.
    need, wneed = span(lo, hi), span(wlo, whi)
    k = min(wneed, need * 1.28) / max(wneed, 1e-6)
    c = (lo + hi) / 2.0 * (1.0 - k) + (wlo + whi) / 2.0 * k
    cd.ortho_scale = min(wneed, need * 1.28) * 1.06
    a, e = math.radians(AZ), math.radians(EL)
    dd = 16.0
    cam.location = Vector((c.x + dd * math.sin(a) * math.cos(e),
                           c.y - dd * math.cos(a) * math.cos(e),
                           c.z + dd * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
    keep = set(bpy.data.collections[COLL[tag]].objects)
    for o in bpy.data.objects:
        if o.type in ('MESH', 'FONT'):
            # the scene's floor-level FONT labels sit inside each unit's collection
            # and the weapon-inclusive frame pulls them into shot.
            o.hide_render = (o not in keep) or o.type == 'FONT'
    for f in range(1, NF + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(TMP, "%s_%03d.png" % (tag, f))
        bpy.ops.render.render(write_still=True)
    print("[tile] %s done" % tag)
use_ride(False)

json.dump(dict(order=ORDER, cell=CELL, nf=NF, tmp=TMP),
          open(os.path.join(TMP, "manifest.json"), "w"), indent=1)
print("[tiles]", TMP)
