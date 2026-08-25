"""Find the SMALLEST rigid rotation of the whole right limb about the shoulder that
takes a mounted pole off the horse's neck and its tip off the floor.

This is build_cavalry_attack_review.raise_about_shoulder's "mounted one-hander
licence", extended to a pole and to two axes: elbow bend, wrist and grip are
untouched, the limb + weapon swing as ONE RIGID BODY, so the swing is preserved
exactly and the correction is a single number per unit.

The shaft is rigid w.r.t. the shoulder, so a candidate is evaluated analytically --
only the inside-test costs anything.
"""
import json, math, os, sys
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inside_lib as IL

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SRC = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_homefile(use_empty=True)
with bpy.data.libraries.load(SRC, link=False) as (s, d):
    d.collections = list(s.collections)
for c in bpy.data.collections:
    if c.name not in [x.name for x in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(c)
sc = bpy.context.scene
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

POLES = (("knight_lance", "PSXRig_knight", "", "he_knight_lance"),
         ("knight_spear", "PSXRig_knight.002", ".002", "he_knight_spear"))
NS = 17            # shaft samples during the search
GROUND = 0.02


def snapshot(rig, w, horse, frames):
    """Per frame: pivot-relative shaft ends + elbow/hand/chest, all rigid to the shoulder."""
    dim = w.dimensions; ai = max(range(3), key=lambda k: dim[k])
    lax = Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[ai])
    out = []
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        M = rig.matrix_world
        g = lambda b: M @ rig.pose.bones["mixamorig:" + b].head
        S = g("RightArm")
        co = [w.matrix_world @ v.co for v in w.data.vertices]
        c0 = sum(co, Vector()) / len(co)
        dd = (w.matrix_world.to_3x3() @ lax).normalized()
        lo = min((c - c0).dot(dd) for c in co); hi = max((c - c0).dot(dd) for c in co)
        out.append(dict(S=S, butt=(c0 + dd * lo) - S, tip=(c0 + dd * hi) - S,
                        E=g("RightForeArm") - S, H=g("RightHand") - S,
                        chest=g("Spine1"), lh=g("LeftHand")))
    return out


def score(snap, R, tree, ns=NS):
    """(hard_fail_count, worst_tip_below, notes) for a candidate rotation."""
    pen = 0; below = 0.0; bad = 0
    for s in snap:
        S = s["S"]
        b = S + R @ s["butt"]; t = S + R @ s["tip"]
        E = S + R @ s["E"]; H = S + R @ s["H"]
        if t.z < GROUND: below = max(below, GROUND - t.z)
        if b.z < GROUND: below = max(below, GROUND - b.z)
        for i in range(ns):
            p = b.lerp(t, i / (ns - 1.0))
            if IL.inside(tree, p):
                pen += 1
                break
        if IL.inside(tree, E) or IL.inside(tree, H):
            bad += 1
        # the hand must stay in front of the chest (rider faces -Y)
        if H.y > s["chest"].y - 0.02:
            bad += 1
    return pen, below, bad


for tag, rign, suf, wn in POLES:
    rig = bpy.data.objects[rign]; horse = bpy.data.objects["horse" + suf]
    w = bpy.data.objects[wn]
    tree = IL.bvh_of(horse, dg)
    print("\n=== %s ===" % tag); IL.validate(tree, horse, tag)
    coarse = snapshot(rig, w, horse, list(range(1, 37, 3)))
    best = None
    for elev in range(-10, 46, 5):          # + lifts the whole limb
        for yaw in range(-45, 46, 5):       # + swings it outboard to his right
            R = (Matrix.Rotation(math.radians(yaw), 3, 'Z')
                 @ Matrix.Rotation(math.radians(elev), 3, 'X'))
            pen, below, bad = score(coarse, R, tree)
            cost = pen * 10 + bad * 10 + below * 100 + (abs(elev) + abs(yaw)) * 0.01
            if best is None or cost < best[0]:
                best = (cost, elev, yaw, pen, below, bad)
    print("  coarse best: elev %+d yaw %+d -> pen %d/12 frames, tip below %.3f m, bad %d (cost %.3f)"
          % (best[1], best[2], best[3], best[4], best[5], best[0]))
    # a full-resolution table of the good region so the choice is visible
    print("  %-6s" % "elev\\yaw", " ".join("%5d" % y for y in range(-45, 46, 5)))
    for elev in range(-10, 46, 5):
        row = []
        for yaw in range(-45, 46, 5):
            R = (Matrix.Rotation(math.radians(yaw), 3, 'Z')
                 @ Matrix.Rotation(math.radians(elev), 3, 'X'))
            pen, below, bad = score(coarse, R, tree)
            row.append("%2d/%2.0f" % (pen + bad, below * 100))
        print("  %+6d " % elev, " ".join(row))
