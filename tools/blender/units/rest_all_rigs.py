"""Clear every rig to its REST pose.

The armour gates measure each piece against the BODY -- "0 verts inside", "not
floating <= 60 mm".  Armour is bone-parented and does not deform, so if the body is
posed by an animation those gates compare a posed body against unposed armour and
fail on every unit at once, including ones that were never touched.  Rest the rigs
before any build.
"""
import os
import bpy
from mathutils import Quaternion

BL = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\human_empire\human_empire_units.blend"
bpy.ops.wm.open_mainfile(filepath=BL)
n = 0
for o in bpy.data.objects:
    if o.type != 'ARMATURE':
        continue
    if o.animation_data:
        o.animation_data.action = None
    for pb in o.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    n += 1
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=BL)
print("[rest] %d rigs cleared to rest pose" % n)
