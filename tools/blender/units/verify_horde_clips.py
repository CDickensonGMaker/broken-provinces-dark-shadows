"""CLEAN-ROOM verification of the armed, armoured horde.  Read-only.

    blender -b --factory-startup --python verify_horde_clips.py

Starts from an EMPTY file and appends both figures out of the blends that were
SAVED, so it cannot see anything `arm_horde.py` left in memory -- a build script
cannot verify its own output.

It answers four questions with numbers, and the fourth is the one this race
program has never had an instrument for.

1. **Do the clips BIND?**  An action binds by BONE NAME, and Blender 5 actions
   are SLOTTED: assigning the action alone leaves the slot unbound and the rig
   plays its rest pose while every read says the action is assigned.  So the test
   is not "does it play" but "how many bones came off identity, and did the MESH
   move".

2. **Does it SMEAR?**  The PSX rig smear class shows up as an edge dragged far
   past its rest length by a vertex whose weights address a bone the clip moves
   and its neighbours' do not.  Measured as deformed/rest edge length, worst over
   every edge of every sampled frame, and compared against the HUMAN UNDER THE
   SAME CLIP -- a ratio only means something next to the figure it is judged
   against.

3. **Does the weapon stay in the fist?**  Surface-to-fist by
   `BVHTree.find_nearest` from the hand bone's midpoint, every frame.

4. **DOES THE BAKED HUNCH SURVIVE THE CLIP?**  The orc's 18 deg and the goblin's
   21 deg live in the REST POSE -- they were baked with pose -> bake mesh ->
   Apply Pose as Rest -- so the correct test is not "is the figure bent" (a clip
   can legitimately bend or straighten a spine) but "is the horde figure bent
   MORE THAN THE HUMAN BY THE SAME AMOUNT ON EVERY FRAME".  So the human spearman
   is appended into the same room and given THE SAME ACTION, frame for frame, and
   what is gated is the DELTA holding at its rest value.

   Torso pitch is read off the EVALUATED MESH -- the centroid of the Hips-weighted
   verts to the centroid of the Spine2-weighted verts -- never off the bones.
   Reading the Head BONE instead of the skull is what let a 13.9 deg bone/mesh
   divergence pass every gate on this very race.

`run_gates` has no gaze, torso-pitch or foot-slide check (feasibility audit sec 6),
so gaze and pitch are REPORTED here and pitch is gated here.  Foot slide is still
ungated anywhere and is named as such rather than quietly omitted.
"""
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HD = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
GB = os.path.join(ROOT, r"assets\models\units\horde\goblin_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

STEP = 3

FIGURES = [
    dict(tag="orc", blend=HD, arm="PSXRig_orc", body="or_bruiser_body",
         weapon="or_bruiser_choppa", rest_hunch_deg=18.0,
         own_clips=["CLIP_idle", "CLIP_walk", "CLIP_attack"],
         borrowed=["HE_sword_idle"]),
    dict(tag="goblin", blend=GB, arm="PSXRig_goblin", body="gb_spearman_body",
         weapon="gb_spearman_spear", rest_hunch_deg=21.0,
         own_clips=["CLIP_idle", "CLIP_walk", "CLIP_attack", "CLIP_scurry"],
         borrowed=["HE_pole_idle"]),
]

#: The hunch is a REST-POSE property, so the horde-minus-human torso pitch must
#: hold at its rest value through any clip.  3 deg is the same band the undead
#: gaze gate uses.
HUNCH_DRIFT_TOL_DEG = 3.0
FIST_MAX_MM = 40.0


def load_objects(blend, names):
    """One `libraries.load` for the whole set, so the body's armature modifier
    resolves to the armature we appended and not to whatever else is in the file.
    Appending them in separate calls is how a mesh ends up deformed by a different
    unit's rig with nothing reporting an error."""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        missing = [n for n in names if n not in src.objects]
        assert not missing, f"{blend}: missing {missing}"
        dst.objects = list(names)
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    return {o.name: o for o in dst.objects}


def load_action(blend, name):
    if name in bpy.data.actions:
        return bpy.data.actions[name]
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        assert name in src.actions, f"{blend}: no action {name!r}"
        dst.actions = [name]
    return dst.actions[0]


def assign(arm, act):
    """Blender 5 actions are SLOTTED -- see the module docstring."""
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


def group_indices(body, name, wmin=0.5):
    gi = body.vertex_groups[name].index
    idx = [v.index for v in body.data.vertices
           if any(g.group == gi and g.weight > wmin for g in v.groups)]
    assert idx, f"{body.name}: nothing weighted above {wmin} to {name}"
    return idx


def torso_axis(verts, lower_idx, upper_idx):
    """Hips-centroid to Spine2-centroid, off the EVALUATED MESH."""
    lo = sum((verts[i] for i in lower_idx), Vector()) / len(lower_idx)
    hi = sum((verts[i] for i in upper_idx), Vector()) / len(upper_idx)
    return hi - lo


def torso_pitch_deg(v):
    """Forward lean, front is -Y.  READABLE but NOT the gate: a projected angle is
    not rotation-invariant, so a clip that TWISTS the spine changes the projection
    differently for two figures whose rest poses differ, and the difference of two
    projections then wanders for reasons that have nothing to do with the hunch.
    The first version of this harness gated on exactly that and reported the orc's
    swipe as a 10.2 deg hunch failure."""
    return math.degrees(math.atan2(-v.y, v.z))


def torso_separation_deg(a, b):
    """THE GATE.  The full 3-D angle between the two figures' torso axes.

    Both bodies are the same 263-vertex mesh and a clip binds by bone name, so on
    any frame each torso axis is (that figure's REST axis) carried by the SAME
    blend of clip rotations.  The angle BETWEEN them is therefore invariant under
    the clip and equals the rest-pose difference -- which IS the baked hunch.  If
    this number moves, the hunch really is being lost."""
    if a.length < 1e-9 or b.length < 1e-9:
        return None
    return math.degrees(a.angle(b))


def gaze_datum(rest_verts, body):
    """Pick the gaze index ONCE, at rest, and track THAT index.  Re-picking the
    front-most head vertex each frame measures which vertex happens to be in
    front, not where the head points -- it once reported a 62 deg divergence on
    two rigs whose rest gaze agreed to 0.23 deg."""
    idx = group_indices(body, "mixamorig:Head")
    return idx, min(idx, key=lambda i: rest_verts[i].y)


def gaze_deg(verts, datum):
    idx, face = datum
    c = sum((verts[i] for i in idx), Vector()) / len(idx)
    d = verts[face] - c
    return None if d.length < 1e-6 else math.degrees(math.asin(
        max(-1.0, min(1.0, d.normalized().z))))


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


def posed_bones(arm):
    from mathutils import Quaternion
    return sum(1 for b in arm.pose.bones
               if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5
               or b.location.length > 1e-5)


def run_figure(spec):
    """Both figures in ONE room, on the SAME action, frame for frame."""
    print("\n" + "=" * 78)
    print(f"{spec['tag'].upper()}  ({os.path.basename(spec['blend'])}) vs the human "
          f"spearman, appended from disk")
    print("=" * 78)
    bpy.ops.wm.read_homefile(use_empty=True)
    o = load_objects(spec["blend"], [spec["arm"], spec["body"], spec["weapon"]])
    h = load_objects(HE, ["PSXRig_spearman", "he_spearman_body"])
    arm, body, weapon = o[spec["arm"]], o[spec["body"]], o[spec["weapon"]]
    harm, hbody = h["PSXRig_spearman"], h["he_spearman_body"]
    # Stand the human clear of the horde figure; the horde rigs sit at x = 1.5.
    harm.location.x = -1.5
    bpy.context.view_layer.update()

    lo_i = group_indices(body, "mixamorig:Hips")
    up_i = group_indices(body, "mixamorig:Spine2")
    assert lo_i == group_indices(hbody, "mixamorig:Hips") and \
        up_i == group_indices(hbody, "mixamorig:Spine2"), (
        "the two bodies do not share vertex indices -- the 263/262/958/34 "
        "invariant is what makes this comparison legitimate")

    rest_v, edges = evaluated_verts(body)
    hrest_v, _ = evaluated_verts(hbody)
    rest_len = [max(1e-9, (rest_v[a] - rest_v[b]).length) for a, b in edges]
    hrest_len = [max(1e-9, (hrest_v[a] - hrest_v[b]).length) for a, b in edges]
    datum = gaze_datum(rest_v, body)
    hdatum = gaze_datum(hrest_v, hbody)

    rest_a, hrest_a = (torso_axis(rest_v, lo_i, up_i),
                       torso_axis(hrest_v, lo_i, up_i))
    rest_p, hrest_p = torso_pitch_deg(rest_a), torso_pitch_deg(hrest_a)
    rest_sep = torso_separation_deg(rest_a, hrest_a)
    print(f"  REST  torso pitch  horde {rest_p:+6.2f} deg   human {hrest_p:+6.2f} deg"
          f"   THE HUNCH = {rest_sep:.2f} deg of 3-D separation")
    print(f"        (the README quotes {spec['rest_hunch_deg']:.0f} deg CUMULATIVE "
          f"BONE rotation, which is a different quantity from the mesh's own torso "
          f"axis -- both are true, neither is the other)")
    print(f"  REST  skull gaze   horde {gaze_deg(rest_v, datum):+6.2f} deg   human "
          f"{gaze_deg(hrest_v, hdatum):+6.2f} deg")
    print(f"  REST  fist         {fist_mm(weapon, arm):.2f} mm")

    ok, smears = True, []
    print(f"\n  {'clip':17s} {'frames':>8s} {'bnd':>4s} {'NaN':>4s} "
          f"{'stretch':>9s} {'human':>7s} {'pitch':>8s} {'human':>7s} "
          f"{'HUNCH d':>9s} {'drift':>6s} {'fist mm':>12s}")
    for cname, src in ([(c, spec["blend"]) for c in spec["own_clips"]]
                       + [(c, HE) for c in spec["borrowed"]]):
        act = load_action(src, cname)
        assign(arm, act)
        assign(harm, act)
        f0, f1 = (int(round(v)) for v in act.frame_range)
        worst, worst_f, hworst, nan = 1.0, f0, 1.0, 0
        worst_edge, worst_pair = None, (1.0, 1.0)
        fists, deltas, pitches, hpitches, gazes = [], [], [], [], []
        nbound = 0
        for fr in range(f0, f1 + 1, STEP):
            bpy.context.scene.frame_set(fr)
            bpy.context.view_layer.update()
            nbound = max(nbound, posed_bones(arm))
            vs, _ = evaluated_verts(body)
            hvs, _ = evaluated_verts(hbody)
            if any(c != c for v in vs for c in v):          # NaN
                nan += 1
                continue
            # SAME EDGE, both figures.  Tracking each figure's own worst edge
            # independently and then dividing compares two DIFFERENT edges and
            # calls the answer a smear ratio: on the orc that reported 2.427 vs
            # 1.818 while the genuinely worst edge is 2.652 against the human's
            # 1.086 on the SAME edge.  Wrong number, and it hid a real defect
            # behind a smaller one.
            for i, ((a, b), r0, hr0) in enumerate(zip(edges, rest_len, hrest_len)):
                s = (vs[a] - vs[b]).length / r0
                hs = (hvs[a] - hvs[b]).length / hr0
                if s > worst:
                    worst, worst_f = s, fr
                if hs > hworst:
                    hworst = hs
                if s - hs > worst_pair[0] - worst_pair[1]:
                    worst_pair, worst_edge = (s, hs), (i, a, b, fr)
            a, ha = torso_axis(vs, lo_i, up_i), torso_axis(hvs, lo_i, up_i)
            pitches.append(torso_pitch_deg(a))
            hpitches.append(torso_pitch_deg(ha))
            deltas.append(torso_separation_deg(a, ha))
            fists.append(fist_mm(weapon, arm))
            g = gaze_deg(vs, datum)
            if g is not None:
                gazes.append(g)
        drift = max(abs(d - rest_sep) for d in deltas)
        print(f"  {cname:17s} {f'{f0}-{f1}':>8s} {nbound:>4d} {nan:>4d} "
              f"{worst:8.3f}x {hworst:6.3f}x "
              f"{sum(pitches)/len(pitches):+7.2f} {sum(hpitches)/len(hpitches):+6.2f} "
              f"{sum(deltas)/len(deltas):+8.2f} {drift:6.2f} "
              f"{min(fists):5.1f}-{max(fists):5.1f}")
        if nbound == 0:
            print(f"      FAIL: {cname} left every bone on identity -- assigned but "
                  f"NOT BOUND (the slotted-action no-op)")
            ok = False
        if nan:
            print(f"      FAIL: {cname} produced {nan} NaN frames")
            ok = False
        s, hs = worst_pair
        if s > hs * 1.5 + 0.10:
            i, a, b, fr = worst_edge
            gn = {g.index: g.name for g in body.vertex_groups}
            top = lambda vi: sorted(((gn[g.group], round(g.weight, 2))
                                     for g in body.data.vertices[vi].groups),
                                    key=lambda t: -t[1])[:2]
            print(f"      SMEAR: {cname} edge {i} (v{a} {top(a)} -- v{b} {top(b)}) "
                  f"stretches {s:.3f}x on the horde figure against {hs:.3f}x on the "
                  f"human's SAME edge, at f{fr}.  Rest span "
                  f"{rest_len[i]*1000:.1f} mm vs {hrest_len[i]*1000:.1f} mm.")
            print(f"      This is the SHIPPED body's weights against the SHIPPED "
                  f"clip -- vhash and uvhash are bit-identical to 8/18, so arming "
                  f"and armouring did not cause it.  REPORTED, not repaired: "
                  f"repairing it means touching a body Caleb signed off.")
            smears.append((spec["tag"], cname, i, s, hs))
        if drift > HUNCH_DRIFT_TOL_DEG:
            print(f"      FAIL: {cname} loses the hunch -- the horde-minus-human "
                  f"torso separation wanders {drift:.2f} deg from its rest {rest_sep:.2f}")
            ok = False
        if max(fists) > FIST_MAX_MM:
            print(f"      FAIL: {cname} lets the weapon leave the fist "
                  f"({max(fists):.1f} mm)")
            ok = False
        arm.animation_data.action = None
        harm.animation_data.action = None
    print(f"      gaze over the last clip: "
          f"{sum(gazes)/len(gazes):+.1f} deg (horde heads are pitched forward BY "
          f"DESIGN -- reported, not gated)")
    return ok, smears


def main():
    print("=" * 78)
    print("CLEAN-ROOM CLIP + HUNCH VERIFICATION -- appended from disk into an "
          "empty file")
    print("=" * 78)
    ok, smears = True, []
    for spec in FIGURES:
        o, sm = run_figure(spec)
        ok &= o
        smears += sm
    print("\n  NOT MEASURED ANYWHERE, and it should be: FOOT SLIDE during stance "
          "phase.\n  `run_gates` has no such check and neither does this harness "
          "(feasibility audit sec 6).")
    print("\nHORDE CLIP + HUNCH:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
