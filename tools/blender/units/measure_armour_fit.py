"""How much of each man is POKING THROUGH his own armour?

    blender -b --factory-startup --python measure_armour_fit.py [-- clip[,clip...]]

Caleb, 8/20: *"maybe we need to make everyones armor a bit larger to make them fit
better ... before we do the next teirs of human empire units with more armor"*.

He is describing the failure mode you get for free from this pipeline.  Armour is
BONE-PARENTED, so it is a rigid shell; the body underneath is SKINNED, so it swells
and slides as the limb bends.  A shell cut to hug the rest pose has no margin left
when the arm swings, and the body surfaces through it.  It gets worse the more
armour a unit wears, which is exactly why it has to be settled before the armoured
tiers are built on top of it.

This measures rather than guesses.  For every armour piece it takes the body
vertices sitting under that piece's footprint and asks, via `closest_point_on_mesh`
and the shell's own normal, how far OUTSIDE the shell each one sits -- across the
rest pose and every clip named.  The answer per piece is the worst poke-through in
millimetres, which is the amount the shell has to grow to cover the man.
"""
import json
import os
import sys
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
OUT = os.path.join(ROOT, r"production\armour_fit.json")
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CLIPS = (A[0].split(",") if A else
         ["HE_shoulder_idle", "HE_shoulder_march", "HE_unarmed_walk", "HE_sword_attack"])
#: how many frames to sample per clip -- the extremes matter, not every frame
SAMPLES = 6


def evaluated(o, dg):
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return co


def poke(piece, bvh):
    """Measure the shell against the body FROM THE SHELL'S OWN FACES.

    The first version of this asked, for each body vertex near the piece, how far
    outside the shell it sat via `closest_point_on_mesh`.  That reported 249 mm of
    shoulder sticking out of a pauldron -- nonsense, and it was the instrument:
    a pauldron is an open CAP, not a closed volume, so for any vertex below its rim
    the closest point is the rim itself and the rim's normal points outward.  Every
    limb inside the armour read as poking through it.

    Starting from the shell removes the problem, because the shell's faces ARE the
    region it covers.  From each face centre, look inward: hit the body and the
    shell clears it by that much.  Miss inward and hit outward, and the body has
    come through the shell right where the shell is supposed to be.
    """
    # vertices on an open boundary: an edge used by exactly one face
    use = {}
    for f in piece.data.polygons:
        vs = list(f.vertices)
        for i in range(len(vs)):
            e = tuple(sorted((vs[i], vs[(i + 1) % len(vs)])))
            use[e] = use.get(e, 0) + 1
    rim = {v for e, n in use.items() if n == 1 for v in e}

    REACH = 0.15
    clear, through = [], 0.0
    m = piece.matrix_world
    nm = m.to_3x3().inverted().transposed()
    me = piece.data
    for f in me.polygons:
        # A face on the shell's OPEN EDGE is not a fit measurement.  A jerkin ends at
        # the waist and the legs carry on below it; the armhole ends and the arm
        # carries on through it.  Rays from those faces hit body that the shell was
        # never covering, which is why the hem read as 137 mm of poke-through.  Only
        # the interior of the shell says anything about fit.
        if any(v in rim for v in f.vertices):
            continue
        o = m @ f.center
        n = (nm @ f.normal).normalized()
        hit, _, _, d = bvh.ray_cast(o - n * 0.001, -n, REACH)
        if hit is not None:
            clear.append(d)
            continue
        hit, _, _, d = bvh.ray_cast(o + n * 0.001, n, REACH)
        if hit is not None and d > through:
            through = d
    return (min(clear) if clear else None), through, len(clear)


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cfgs = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if f.endswith(".json"):
            c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
            if c["name"].startswith("human"):
                cfgs.append(c)

    report = {}
    by_kind = defaultdict(float)
    for cfg in cfgs:
        unit = cfg["name"].replace("human_", "")
        pieces = [n for n, _ in L.armour_pieces(cfg) if n in bpy.data.objects]
        if not pieces:
            continue
        arm = bpy.data.objects[cfg["armature"]]
        body = bpy.data.objects[cfg["body"]]
        worst = {p: 0.0 for p in pieces}        # deepest poke-through, metres
        tight = {p: 9.0 for p in pieces}        # least clearance, metres
        judged = {}                             # interior faces actually measured

        poses = [(None, 0)]
        for cn in CLIPS:
            act = bpy.data.actions.get(cn)
            if not act:
                continue
            f0, f1 = [int(v) for v in act.frame_range]
            step = max(1, (f1 - f0) // SAMPLES)
            poses += [(cn, f) for f in range(f0, f1 + 1, step)]

        for clip, frame in poses:
            arm.animation_data_create()
            arm.animation_data.action = None
            if clip:
                act = bpy.data.actions[clip]
                arm.animation_data.action = act
                if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
                    arm.animation_data.action_slot = act.slots[0]
                bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ev = body.evaluated_get(dg)
            bm = ev.to_mesh()
            verts = [ev.matrix_world @ v.co for v in bm.vertices]
            faces = [tuple(pp.vertices) for pp in bm.polygons]
            ev.to_mesh_clear()
            bvh = BVHTree.FromPolygons(verts, faces)
            for p in pieces:
                c, t, n = poke(bpy.data.objects[p], bvh)
                judged[p] = max(judged.get(p, 0), n)
                if t > worst[p]:
                    worst[p] = t
                if c is not None and c < tight[p]:
                    tight[p] = c
        arm.animation_data.action = None

        report[unit] = {p: {"through_mm": round(worst[p] * 1000, 1),
                            "clear_mm": (None if tight[p] > 8 else round(tight[p] * 1000, 1))}
                        for p in pieces}
        thin = [p for p in pieces if judged.get(p, 0) < 4]
        if thin:
            print("[fit] %-20s TOO FEW INTERIOR FACES TO JUDGE: %s"
                  % (unit, ", ".join(x.split("_", 2)[-1] for x in thin)))
        bad = [p for p in pieces if worst[p] > 0.001]
        print("[fit] %-20s %s" % (unit, "  ".join(
            "%s THROUGH %.0fmm" % (p.split("_", 2)[-1], worst[p] * 1000)
            for p in sorted(bad, key=lambda x: -worst[x])) or "no poke-through"))
        for p in pieces:
            kind = p.split("_", 2)[-1]
            for pre in ("shield_", "swords_", "spears_", "shieldmen_", "polearms_",
                        "armoured_", "crew_", "levy_"):
                if kind.startswith(pre):
                    kind = kind[len(pre):]
            kind = kind[:-2] if kind.endswith(("_l", "_r")) else kind
            by_kind[kind] = max(by_kind[kind], worst[p] * 1000)

    print("")
    print("[fit] WORST POKE-THROUGH BY PIECE TYPE -- how much each shell must grow")
    for k in sorted(by_kind, key=lambda x: -by_kind[x]):
        print("[fit]   %-14s %6.1f mm" % (k, by_kind[k]))
    json.dump({"clips": CLIPS, "per_unit": report,
               "by_kind": {k: round(v, 1) for k, v in by_kind.items()}},
              open(OUT, "w"), indent=1)
    print("[fit] wrote", OUT)


main()
