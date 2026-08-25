"""CLEAN-ROOM verification of the armed skeleton warrior.  Read-only.

    blender -b --factory-startup --python verify_undead_clips.py

Starts from an EMPTY file and appends the skeleton out of the blend that was
SAVED, so it cannot see anything the build script left in memory -- "a build
script cannot verify its own output".

It answers four questions with numbers:

1. Is the rig animation-compatible with the human clip library?  An action binds
   by BONE NAME, so the test is not "does it play" (it always plays, silently
   wrong) but "does the MESH end up where the human's mesh ends up".  The
   evaluated mesh is sampled every frame, per the hunch-law precedent -- bones
   agree far more often than meshes do.

2. Does it SMEAR?  The PSX rig smear class shows up as an edge dragged far past
   its rest length by a vertex whose weights address a bone the clip moves and
   its neighbours' do not.  Measured as deformed/rest edge length, worst over
   every edge of every frame, and compared against the HUMAN under the SAME clip
   -- a ratio only means something next to the figure it is being judged against.

3. Does the sword stay in the fist through the clip?  Surface-to-fist by
   `BVHTree.find_nearest` from the hand bone's midpoint, every frame.

4. Does the head still look where the human's head looks?  Gaze pitch off the
   evaluated SKULL, not off the Head bone -- 13.9 deg of bone/mesh divergence is
   exactly what the failed rest-rotation route produced and every bone-based gate
   passed it.
"""
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
UD = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

CLIPS = ["HE_sword_idle", "HE_sword_attack", "HE_sword_walk", "HE_death_front"]
STEP = 3                       # sample every 3rd frame; 4 clips x 2 figures

FIGURES = [
    ("skeleton", UD, "PSXRig_skeleton", "ud_skeleton_body", "ud_skeleton_sword"),
    ("human",    HE, "PSXRig_swordsman", "he_swordsman_body", "he_swordsman_sword"),
]


def load_objects(blend, names):
    """One `libraries.load` for the whole set, so the body's armature modifier
    resolves to the armature we appended and not to whatever else is in the
    file.  Appending them in separate calls is how a mesh ends up deformed by a
    different unit's rig with nothing reporting an error."""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        missing = [n for n in names if n not in src.objects]
        assert not missing, f"{blend}: missing {missing}"
        dst.objects = list(names)
    out = []
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return {o.name: o for o in out}


def load_actions(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        missing = [n for n in names if n not in src.actions]
        assert not missing, f"{blend}: missing actions {missing}"
        dst.actions = list(names)
    return {a.name: a for a in dst.actions}


def assign(arm, act):
    """Blender 5 actions are SLOTTED.  Assigning the action alone leaves the slot
    unbound and the rig plays its rest pose while every read says the action is
    assigned -- a silent no-op of exactly the kind this project has already paid
    for three times."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        slots = list(getattr(act, "slots", []) or [])
        if ad.action_slot is None and slots:
            ad.action_slot = slots[0]
    return getattr(ad, "action_slot", None)


def evaluated_verts(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    es = [tuple(e.vertices) for e in me.edges]
    ev.to_mesh_clear()
    return vs, es


def fist_mm(weapon, arm, bone="mixamorig:RightHand"):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = weapon.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                                [list(p.vertices) for p in me.polygons],
                                all_triangles=False)
    ev.to_mesh_clear()
    pb = arm.pose.bones[bone]
    mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
    return tree.find_nearest(mid)[3] * 1000.0


def head_datum(rest_verts, body):
    """Choose the gaze datum ONCE, at rest, and return INDICES.

    FIRST ATTEMPT WAS WRONG AND THE REST POSE CAUGHT IT.  Re-picking the
    "front-most head vertex" every frame is not a measurement of where the head
    points -- it is a measurement of WHICH VERTEX HAPPENS TO BE IN FRONT, and
    that swaps to a different vertex the moment the head rotates.  It reported
    the skeleton's gaze 62 deg from the human's on a rig whose 41 rest-bone
    matrices are BIT-IDENTICAL and whose rest gaze agreed to 0.23 deg.  Pick the
    index at rest; track that same index through the clip."""
    gi = body.vertex_groups["mixamorig:Head"].index
    idx = [v.index for v in body.data.vertices
           if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    assert len(idx) >= 4, "no head vertex group to take a gaze datum from"
    face = min(idx, key=lambda i: rest_verts[i].y)      # BODY_FRONT_AXIS is -Y
    return idx, face


def skull_gaze_deg(verts, datum):
    """Pitch of the SKULL's own forward direction, from the evaluated MESH.

    Reading the Head BONE instead is what let a 13.9 deg bone/mesh divergence
    pass every gate on the orc."""
    import math
    idx, face = datum
    c = sum((verts[i] for i in idx), Vector()) / len(idx)
    d = verts[face] - c
    if d.length < 1e-6:
        return None
    return math.degrees(math.asin(max(-1.0, min(1.0, d.normalized().z))))


def run_figure(tag, blend, armname, bodyname, weaponname, actions_from):
    bpy.ops.wm.read_homefile(use_empty=True)
    objs = load_objects(blend, [armname, bodyname, weaponname])
    arm, body, weapon = objs[armname], objs[bodyname], objs[weaponname]
    acts = load_actions(actions_from, CLIPS)
    bpy.context.view_layer.update()

    # rest reference, before any action is assigned
    rest_v, edges = evaluated_verts(body)
    rest_len = [max(1e-9, (rest_v[a] - rest_v[b]).length) for a, b in edges]
    datum = head_datum(rest_v, body)
    rows = {}
    print(f"\n--- {tag}: {armname} / {bodyname} ({len(rest_v)} verts, {len(edges)} edges)")
    print(f"    rest fist {fist_mm(weapon, arm):.2f} mm   "
          f"rest gaze {skull_gaze_deg(rest_v, datum):+.2f} deg   "
          f"gaze datum: {len(datum[0])} head verts, face vertex #{datum[1]}")
    for cname in CLIPS:
        act = acts[cname]
        slot = assign(arm, act)
        f0, f1 = (int(round(v)) for v in act.frame_range)
        worst_stretch, worst_frame, nan = 1.0, f0, 0
        fists, gazes, zmin = [], [], 1e9
        moved = 0.0
        for fr in range(f0, f1 + 1, STEP):
            bpy.context.scene.frame_set(fr)
            bpy.context.view_layer.update()
            vs, _ = evaluated_verts(body)
            if any(c != c for v in vs for c in v):        # NaN
                nan += 1
                continue
            for (a, b), r0 in zip(edges, rest_len):
                s = (vs[a] - vs[b]).length / r0
                if s > worst_stretch:
                    worst_stretch, worst_frame = s, fr
            moved = max(moved, max((vs[i] - rest_v[i]).length for i in range(len(vs))))
            zmin = min(zmin, min(v.z for v in vs))
            fists.append(fist_mm(weapon, arm))
            g = skull_gaze_deg(vs, datum)
            if g is not None:
                gazes.append(g)
        rows[cname] = dict(slot=str(slot), frames=f"{f0}-{f1}", nan=nan,
                           stretch=worst_stretch, stretch_frame=worst_frame,
                           moved_m=moved, zmin=zmin,
                           fist_min=min(fists), fist_max=max(fists),
                           gaze_mean=sum(gazes) / len(gazes), gaze_min=min(gazes),
                           gaze_max=max(gazes))
        r = rows[cname]
        print(f"    {cname:17s} f{r['frames']:>7s}  NaN {r['nan']}  "
              f"max vert travel {r['moved_m']:.3f} m  worst edge stretch "
              f"{r['stretch']:.3f}x @f{r['stretch_frame']}  "
              f"fist {r['fist_min']:.1f}-{r['fist_max']:.1f} mm  "
              f"gaze {r['gaze_mean']:+.1f} ({r['gaze_min']:+.1f}..{r['gaze_max']:+.1f}) deg  "
              f"lowest z {r['zmin']:+.3f}")
        arm.animation_data.action = None
    return rows


def main():
    print("=" * 78)
    print("CLEAN-ROOM CLIP COMPATIBILITY -- appended from disk into an empty file")
    print("=" * 78)
    out = {}
    for tag, blend, a, b, w in FIGURES:
        out[tag] = run_figure(tag, blend, a, b, w, HE)

    print("\n" + "=" * 78)
    print("SKELETON vs HUMAN under the SAME clip  (compare like poses, never in "
          "isolation)")
    print("=" * 78)
    print(f"{'clip':18s} {'stretch sk':>11s} {'stretch hu':>11s} "
          f"{'gaze sk':>9s} {'gaze hu':>9s} {'d gaze':>8s} {'fist sk':>10s}")
    ok = True
    for c in CLIPS:
        s, h = out["skeleton"][c], out["human"][c]
        dg = s["gaze_mean"] - h["gaze_mean"]
        print(f"{c:18s} {s['stretch']:10.3f}x {h['stretch']:10.3f}x "
              f"{s['gaze_mean']:+8.1f} {h['gaze_mean']:+8.1f} {dg:+8.1f} "
              f"{s['fist_min']:4.1f}-{s['fist_max']:4.1f} mm")
        # A skeleton whose limbs are thinner cannot stretch MORE than the human
        # under the same bone transforms -- linear blend skinning is linear in the
        # rest vertex.  If it does, something is wrong with the WEIGHTS.
        if s["stretch"] > h["stretch"] * 1.15 + 0.05:
            print(f"    FAIL: {c} stretches the skeleton harder than the human")
            ok = False
        if abs(dg) > 3.0:
            print(f"    FAIL: {c} gaze diverges {dg:+.1f} deg from the human")
            ok = False
        if s["nan"]:
            print(f"    FAIL: {c} produced {s['nan']} NaN frames")
            ok = False
        if s["fist_max"] > 40.0:
            print(f"    FAIL: {c} lets the sword leave the fist "
                  f"({s['fist_max']:.1f} mm)")
            ok = False
    print("\nCLIP COMPATIBILITY:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
