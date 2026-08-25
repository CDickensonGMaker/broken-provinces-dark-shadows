"""Build HE_pole_march: marching with the pole shouldered.  A FIRST PASS for Caleb.

    blender -b --factory-startup --python make_shoulder_march.py

Caleb: *"when they march they hold it in one hand and the spear against their
shoulder"*, and it exists in no library -- not RECON's 236 clips, not Mixamo
(searched shoulder / carry / carrying: only people carrying boxes).

THE CONSTRAINT THAT SHAPES THIS.  His hand-placed spear grip is LOCKED, and a
bone-parented weapon is rigid to the hand -- so the weapon cannot simply be moved
onto the shoulder.  The shaft's world direction is a function of the ARM POSE.
So the arm is solved instead: find the rotation that carries the spear's measured
long axis onto the shouldered direction, and apply it about the shoulder joint,
which rotates arm and weapon together as one rigid body.

The legs, hips and left arm are taken straight from HE_pole_walk, so the march
keeps a real gait and only the weapon arm is authored.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Quaternion, Matrix

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
RIG = "PSXRig_spearman"
WEAPON = "he_spearman_spear"
SRC_CLIP = "HE_pole_walk"
OUT_CLIP = "HE_pole_march"

#: butt-forward-low, tip up and BACK over the right shoulder.  Body front is -Y,
#: and the right side is -X (measured: LeftUpLeg sits at +X of the rig origin).
SHOULDER_DIR = Vector((-0.10, 0.46, 0.88)).normalized()
#: bones the march overrides; everything else comes from the walk
ARM = ["mixamorig:RightShoulder", "mixamorig:RightArm",
       "mixamorig:RightForeArm", "mixamorig:RightHand"]


def point_axis(obj):
    """World direction the weapon POINTS.

    NOT the principal axis: `long_axis` takes the vertex farthest from the mesh
    centre, and on a spear that is the BUTT, because the butt end is longer from
    centre than the head.  Aligning that to "up and back" aimed the butt over the
    shoulder and drove the point into the ground -- which is exactly what the first
    render showed.  The armory models poles along LOCAL +Y with the tip at max Y
    (measured: the spear spans local Y -0.72 butt to +2.00 tip), so the pointing
    direction is unambiguous and needs no guessing.
    """
    d = (obj.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    co = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = min(co, key=lambda p: p.dot(d))       # butt
    hi = max(co, key=lambda p: p.dot(d))       # tip
    return d, lo, hi


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    arm = bpy.data.objects[RIG]
    spear = bpy.data.objects[WEAPON]
    src = bpy.data.actions[SRC_CLIP]

    arm.animation_data_create()
    arm.animation_data.action = src
    if getattr(arm.animation_data, "action_slot", None) is None and src.slots:
        arm.animation_data.action_slot = src.slots[0]

    f0, f1 = [int(v) for v in src.frame_range]
    bpy.context.scene.frame_set(f0)
    bpy.context.view_layer.update()

    # --- solve the arm rotation ONCE, at the first frame ---------------------
    axis, lo, hi = point_axis(spear)
    before = math.degrees(axis.angle(SHOULDER_DIR))
    rot = axis.rotation_difference(SHOULDER_DIR).to_matrix().to_4x4()

    sh = arm.pose.bones["mixamorig:RightArm"]
    pivot = arm.matrix_world @ sh.matrix.translation
    world = arm.matrix_world @ sh.matrix
    new_world = (Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot)) @ world
    sh.matrix = arm.matrix_world.inverted() @ new_world
    bpy.context.view_layer.update()

    a2, _, _ = point_axis(spear)
    after = math.degrees(a2.angle(SHOULDER_DIR))
    print("[solve] spear axis %.1f -> %.1f deg off the shouldered direction" % (before, after))

    # AIMING IS ONLY HALF OF IT.  Rotating the arm to point the spear correctly
    # left the shaft passing a METRE from the shoulder -- right angle, wrong place.
    # Once the direction is fixed there is exactly one degree of freedom left:
    # twisting the arm about the SPEAR'S OWN AXIS swings the hand round a circle
    # without changing where the spear points.  Sweep it and take the twist that
    # brings the shaft closest to the shoulder.  That is what "shouldered" means.
    shoulder_pt = arm.matrix_world @ arm.pose.bones["mixamorig:RightShoulder"].matrix.translation
    base = sh.matrix.copy()
    best = None
    for deg in range(0, 360, 5):
        sh.matrix = base
        bpy.context.view_layer.update()
        tw = Quaternion(SHOULDER_DIR, math.radians(deg)).to_matrix().to_4x4()
        w = arm.matrix_world @ sh.matrix
        w2 = (Matrix.Translation(pivot) @ tw @ Matrix.Translation(-pivot)) @ w
        sh.matrix = arm.matrix_world.inverted() @ w2
        bpy.context.view_layer.update()
        co = [spear.matrix_world @ v.co for v in spear.data.vertices]
        d = min((q - shoulder_pt).length for q in co)
        if best is None or d < best[0]:
            best = (d, deg, sh.matrix.copy())
    sh.matrix = best[2]
    bpy.context.view_layer.update()
    print("[twist] %d deg about the spear axis brings the shaft %.0f mm from the shoulder"
          % (best[1], best[0] * 1000))

    override = {b: arm.pose.bones[b].matrix_basis.copy() for b in ARM}

    # how close does the shaft pass to the shoulder? -- the number that says
    # "shouldered" rather than "held out to the side"
    shoulder_pt = arm.matrix_world @ arm.pose.bones["mixamorig:RightShoulder"].matrix.translation
    co = [spear.matrix_world @ v.co for v in spear.data.vertices]
    print("[check] shaft passes %.0f mm from the shoulder"
          % (min((p - shoulder_pt).length for p in co) * 1000))

    # --- build the clip: walk everywhere, override the weapon arm ------------
    if OUT_CLIP in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[OUT_CLIP])
    frames = list(range(f0, f1 + 1))
    baked = {}
    for f in frames:
        arm.animation_data.action = src
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        pose = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
        pose.update(override)
        baked[f] = pose

    arm.animation_data.action = None
    act = bpy.data.actions.new(OUT_CLIP)
    act.use_fake_user = True
    arm.animation_data.action = act
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    for f in frames:
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.matrix_basis = baked[f][pb.name]
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)

    bpy.context.scene.frame_set(f0)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[saved] %s, %d frames -- first pass, his to fix" % (OUT_CLIP, len(frames)))


main()
