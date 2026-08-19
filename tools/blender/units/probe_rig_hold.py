"""Read-only: where the hands/head actually are on the shipped human rig, and how
the approved spear sits in the right hand.  Everything a gear-placement spec needs."""
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    ROOT, r"assets\models\units\human_empire\human_empire_units.blend"))

arm = bpy.data.objects["PSXRig_spearman"]
print("=== BONES of interest (world head/tail)")
for n in ("mixamorig:Head", "mixamorig:RightHand", "mixamorig:LeftHand",
          "mixamorig:RightForeArm", "mixamorig:LeftForeArm",
          "mixamorig:RightArm", "mixamorig:LeftArm", "mixamorig:Hips",
          "mixamorig:RightHandIndex1", "mixamorig:LeftHandIndex1"):
    b = arm.data.bones.get(n)
    if not b:
        print("  MISSING", n)
        continue
    hw = arm.matrix_world @ b.head_local
    tw = arm.matrix_world @ b.tail_local
    print(f"  {n:28s} head={tuple(round(v,4) for v in hw)} tail={tuple(round(v,4) for v in tw)} len={b.length:.4f}")

print("=== approved spear placement")
sp = bpy.data.objects["he_spearman_spear"]
print("  matrix_basis:", [tuple(round(v, 4) for v in r) for r in sp.matrix_basis])
print("  matrix_world:", [tuple(round(v, 4) for v in r) for r in sp.matrix_world])
mw = sp.matrix_world
pts = [mw @ v.co for v in sp.data.vertices]
print("  world bbox z", round(min(p.z for p in pts), 4), round(max(p.z for p in pts), 4),
      " x", round(min(p.x for p in pts), 4), round(max(p.x for p in pts), 4),
      " y", round(min(p.y for p in pts), 4), round(max(p.y for p in pts), 4))
pb = arm.pose.bones["mixamorig:RightHand"]
grip = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length * 0.5, 0))
print("  RightHand mid-bone world:", tuple(round(v, 4) for v in grip.translation))
print("  pb.matrix rot rows:", [tuple(round(v, 4) for v in r) for r in pb.matrix.to_3x3()])

pbl = arm.pose.bones["mixamorig:LeftHand"]
gripl = arm.matrix_world @ pbl.matrix @ Matrix.Translation((0, pbl.bone.length * 0.5, 0))
print("  LeftHand mid-bone world:", tuple(round(v, 4) for v in gripl.translation))

print("=== body extents")
b = bpy.data.objects["he_spearman_body"]
mw = b.matrix_world
pts = [mw @ v.co for v in b.data.vertices]
print("  world x", round(min(p.x for p in pts), 4), round(max(p.x for p in pts), 4),
      "y", round(min(p.y for p in pts), 4), round(max(p.y for p in pts), 4),
      "z", round(min(p.z for p in pts), 4), round(max(p.z for p in pts), 4))
