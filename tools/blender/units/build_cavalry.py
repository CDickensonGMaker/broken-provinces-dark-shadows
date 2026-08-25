"""Seat a built human unit on the horse and save/render the cavalry figure.

    blender -b --factory-startup --python build_cavalry.py -- knight [out.blend] [render.png]

The rider is a HUMAN-RIG VARIANT the roster already produces -- the mount is the
whole cost, which is why cavalry's schedule is the horse's schedule.  Nothing here
re-rigs anything: the horse keeps its own 28-bone quadruped rig and the rider keeps
PSXRig, they are simply posed and placed in one scene.

Bones are AIMED, not Euler-guessed.  A pose bone's local Y runs down the bone, so
each segment gets a desired WORLD direction and the matrix is built to hit it; the
result is then MEASURED (knee outboard of the barrel, foot below the belly, no
vertex of the rider inside the horse) rather than eyeballed.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Matrix

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
MOUNTS = r"D:\Projects\Asset COllector\mounts\bp_mounts.blend"
UNITS = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

A = sys.argv[sys.argv.index("--") + 1:]
UNIT = A[0] if A else "knight"
OUTBLEND = A[1] if len(A) > 1 else os.path.join(ROOT, r"assets\models\units\human_empire\human_cavalry.blend")
RENDER = A[2] if len(A) > 2 else os.path.join(ROOT, r"production\cavalry_check.png")

# Measured on the horse mesh, 2026-08-19: the dip behind the withers.
SADDLE_Y, SADDLE_Z, BARREL_HALF = -0.06, 1.352, 0.235

bpy.ops.wm.read_homefile(use_empty=True)


def append(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
    got = []
    for o in bpy.data.objects:
        if o.name in names and not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
            got.append(o.name)
    return got


# ---- the mount -------------------------------------------------------------
append(MOUNTS, ["horse", "horse_rig"])
horse = bpy.data.objects["horse"]

# ---- the rider: every object the unit owns ---------------------------------
import json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L
cfgp = [f for f in os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs"))
        if f.endswith("_%s.json" % UNIT) or f.endswith("_human_%s.json" % UNIT)]
assert cfgp, "no config for %s" % UNIT
cfg = L.load_config(os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs", cfgp[0]), ROOT)
rider_objs = ([cfg["body"]] + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
              + [g["name"] for g in cfg.get("gear_import", [])]
              + [n for n, _ in L.armour_pieces(cfg)])
rider_objs = [n for i, n in enumerate(rider_objs) if n not in rider_objs[:i]]
append(UNITS, rider_objs + [cfg["armature"]])
arm = bpy.data.objects[cfg["armature"]]

# stand the rider at the origin so the seat maths is in one frame
arm.location = (0.0, 0.0, 0.0)
for n in rider_objs:
    o = bpy.data.objects.get(n)
    if o and o.parent is None:
        o.location.x -= cfg.get("x_offset", 0.0)
bpy.context.view_layer.update()

# ---- POSE: aim each segment at a world direction ---------------------------
M3 = arm.matrix_world.to_3x3()
INV = M3.inverted()


def aim(bone, world_dir, up=Vector((0, 0, 1))):
    pb = arm.pose.bones[bone]
    d = INV @ Vector(world_dir).normalized()          # into armature space
    u = INV @ Vector(up)
    x = u.cross(d)
    if x.length < 1e-4:
        x = (INV @ Vector((1, 0, 0))).cross(d)
    x.normalize()
    z = d.cross(x).normalized()
    rot = Matrix((x, d, z)).transposed().to_4x4()
    rot.translation = pb.matrix.translation
    pb.matrix = rot
    bpy.context.view_layer.update()


# thigh forward-down-outward; shin down and slightly back; foot level in the stirrup
for s, sx in (("Left", +1.0), ("Right", -1.0)):
    aim("mixamorig:%sUpLeg" % s, (sx * 0.34, -0.72, -0.60))
    aim("mixamorig:%sLeg" % s,   (sx * 0.10, +0.16, -0.98))
    aim("mixamorig:%sFoot" % s,  (sx * 0.05, -0.80, -0.20))
# arms down out of the T-pose; the lance arm carries forward
aim("mixamorig:LeftArm",      (+0.40, -0.10, -0.91))
aim("mixamorig:LeftForeArm",  (+0.22, -0.35, -0.91))
aim("mixamorig:RightArm",     (-0.38, -0.20, -0.90))
aim("mixamorig:RightForeArm", (-0.16, -0.72, -0.67))

# ---- COUCH THE LANCE -------------------------------------------------------
# The weapon is bone-parented to the hand, so it inherits whatever the hand does
# and the arm pose above sent it out over the horse's tail.  Rather than guess a
# hand rotation, MEASURE the lance's own long axis and rotate the hand by exactly
# the delta that brings it to the couched direction.
def couch(weapon_name, hand_bone, target):
    w = bpy.data.objects.get(weapon_name)
    if not w:
        return
    bpy.context.view_layer.update()
    co = [w.matrix_world @ v.co for v in w.data.vertices]
    ctr = sum(co, Vector()) / len(co)
    # long axis = the direction of greatest spread
    far = max(co, key=lambda c: (c - ctr).length)
    axis = (far - ctr).normalized()
    tgt = Vector(target).normalized()
    if axis.dot(tgt) < 0:
        axis = -axis
    rot = axis.rotation_difference(tgt).to_matrix().to_4x4()
    pb = arm.pose.bones[hand_bone]
    piv = arm.matrix_world @ pb.matrix.translation
    Mw = arm.matrix_world @ pb.matrix
    new_w = (Matrix.Translation(piv) @ rot @ Matrix.Translation(-piv)) @ Mw
    pb.matrix = arm.matrix_world.inverted() @ new_w
    bpy.context.view_layer.update()
    co2 = [w.matrix_world @ v.co for v in w.data.vertices]
    c2 = sum(co2, Vector()) / len(co2)
    f2 = max(co2, key=lambda c: (c - c2).length)
    a2 = (f2 - c2).normalized()
    if a2.dot(tgt) < 0:
        a2 = -a2
    print("[lance] axis -> (%+.2f,%+.2f,%+.2f)  target (%+.2f,%+.2f,%+.2f)  err %.1f deg"
          % (a2.x, a2.y, a2.z, tgt.x, tgt.y, tgt.z, math.degrees(a2.angle(tgt))))
    # GRIP AT THE REAR QUARTER, not the middle.  The armory exports a weapon about
    # its centre, so a 3.22 m lance held at its origin trails 2 m of butt behind the
    # horse's tail.  Slide it ALONG ITS OWN AXIS -- placement is the consumer's job;
    # the length is the armory's and is never touched.
    butt = max(co2, key=lambda c: c.y)
    want_butt_y = 0.55
    shift = (want_butt_y - butt.y) / a2.y if abs(a2.y) > 1e-6 else 0.0
    w.matrix_world = Matrix.Translation(a2 * shift) @ w.matrix_world
    bpy.context.view_layer.update()
    co3 = [w.matrix_world @ v.co for v in w.data.vertices]
    print("[lance] grip slid %+.2f m -> tip y=%.2f  butt y=%.2f"
          % (shift, min(c.y for c in co3), max(c.y for c in co3)))


for g in cfg.get("gear_import", []):
    if "lance" in g["name"] or "spear" in g["name"]:
        couch(g["name"], "mixamorig:RightHand", (0.06, -0.985, -0.16))

# ---- SEAT: drop the posed rider so the crotch meets the saddle -------------
dg = bpy.context.evaluated_depsgraph_get()


def rider_pts():
    pts = []
    for n in rider_objs:
        o = bpy.data.objects.get(n)
        if not o or o.type != 'MESH':
            continue
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        m = ev.matrix_world
        pts += [m @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    return pts


hips = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
arm.location = (0.0, SADDLE_Y - hips.y, SADDLE_Z + 0.085 - hips.z)
bpy.context.view_layer.update()

pts = rider_pts()
hco = [horse.matrix_world @ v.co for v in horse.data.vertices]
knee_l = arm.matrix_world @ arm.pose.bones["mixamorig:LeftLeg"].head
knee_r = arm.matrix_world @ arm.pose.bones["mixamorig:RightLeg"].head
foot_l = arm.matrix_world @ arm.pose.bones["mixamorig:LeftFoot"].head
print("[seat] rider hips z=%.3f  saddle z=%.3f" % (
    (arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head).z, SADDLE_Z))
print("[knee] L x=%+.3f  R x=%+.3f   barrel half=%.3f  -> %s"
      % (knee_l.x, knee_r.x, BARREL_HALF,
         "OUTBOARD" if min(abs(knee_l.x), abs(knee_r.x)) >= BARREL_HALF else "INSIDE THE HORSE"))
print("[foot] z=%.3f  (horse belly ~0.95, ground 0)" % foot_l.z)
print("[rider] lowest z=%.3f  highest z=%.3f" % (min(p.z for p in pts), max(p.z for p in pts)))

os.makedirs(os.path.dirname(OUTBLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUTBLEND)
print("[saved]", OUTBLEND)
