"""CLEAN-ROOM verification of the armed Tegnar Umen Rider.  Read-only.

    blender -b --factory-startup --python verify_tegnar_clips.py

Starts from an EMPTY file and appends the figure out of the blend that was
SAVED, so it cannot see anything the build script left in memory: a build script
cannot verify its own output.

Built on `verify_undead_clips.py`, which already paid for two lessons that are
repeated here rather than re-learned:

  * **An action binds by BONE NAME, so "does it play" is not the question** --
    it always plays, silently wrong.  The question is whether the evaluated MESH
    lands where the human's mesh lands.  Bones agree far more often than meshes.
  * **The gaze datum is chosen ONCE, at rest, and tracked by INDEX.**  Re-picking
    "the front-most head vertex" every frame measures which vertex happens to be
    in front, not where the head points; it once reported 62 deg of divergence on
    a rig whose rest bones were bit-identical.

WHAT IS DIFFERENT FOR THE TEGNAR, AND WHY THE COMPARISON HAS TO BE NORMALISED
-----------------------------------------------------------------------------
This figure is at armature scale 1.3547, so every WORLD distance it produces is
1.3547x the human's for an identical deformation: vertex travel, stride, and
surface-to-fist all scale.  Comparing his raw millimetres to the human's would
measure his SIZE and report it as a defect.  So:

  * edge STRETCH is a ratio and needs no normalising -- it is compared raw, and
    that is the strongest single test here;
  * vertex travel, fist distance and stride are divided by 1.3547 before they
    are put next to the human;
  * gaze is an angle and is compared raw.

The race parts (muzzle, ears) ride on the same rig at weight 1.0 on `Head`, so
they are carried through the clip and measured too -- a muzzle that detaches
from the skull during an attack is the exact defect a bone-only test cannot see.
"""
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

CLIPS = ["HE_sword_idle", "HE_sword_attack", "HE_sword_walk", "HE_death_front"]
STEP = 3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tegnar_spec as TS                                        # noqa: E402
SCALE = TS.SCALE

LZ = os.path.join(ROOT, r"assets\models\units\lizardmen\lizardmen_units.blend")

FIGURES = [
    ("tegnar", TG, "PSXRig_tegnar", "tg_umen_rider_body", "tg_umen_rider_sabre",
     # EVERY head part, enumerated -- a hand-typed subset checks the author's
     # memory, not the file, and the parts that ship broken are by definition the
     # ones nobody thought about.  The 8/24 rework added `_tusks` and `_helm` to
     # this rig and both ride the same bone at weight 1.0.
     ["tg_umen_rider_muzzle", "tg_umen_rider_ears",
      "tg_umen_rider_tusks", "tg_umen_rider_helm"], SCALE),
    ("human",  HE, "PSXRig_swordsman", "he_swordsman_body", "he_swordsman_sword",
     [], 1.0),
    # THE PART-GAP BENCHMARK.  `lz_spearman_snout` is a SHIPPED, ACCEPTED race
    # part built by exactly the same method -- an additive mesh rigid-skinned at
    # weight 1.0 on `Head`, riding a skull whose lower vertices are blended with
    # `Neck`.  Whatever gap swing that produces IS the house norm, and the
    # Tegnar's parts are judged against it rather than against zero.
    # "Compare like poses before calling it broken."
    ("lizard", LZ, "PSXRig_lizard", "lz_spearman_body", "lz_spearman_spear",
     ["lz_spearman_snout"], 1.0),
]


def load_objects(blend, names):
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
    unbound and the rig plays its REST POSE while every read says the action is
    assigned -- a silent no-op this project has paid for three times."""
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
    gi = body.vertex_groups["mixamorig:Head"].index
    idx = [v.index for v in body.data.vertices
           if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    assert len(idx) >= 4, "no head vertex group to take a gaze datum from"
    face = min(idx, key=lambda i: rest_verts[i].y)      # BODY_FRONT_AXIS is -Y
    return idx, face


def skull_gaze_deg(verts, datum):
    idx, face = datum
    c = sum((verts[i] for i in idx), Vector()) / len(idx)
    d = verts[face] - c
    if d.length < 1e-6:
        return None
    return math.degrees(math.asin(max(-1.0, min(1.0, d.normalized().z))))


def part_pts(part):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = part.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def part_rest_local(part, arm, bone="mixamorig:Head"):
    """The part's evaluated vertices expressed in the POSE BONE's own frame.

    THIRD AND FINAL VERSION OF THIS INSTRUMENT, and the first two are worth
    keeping on the record because they are both classic:

      v1  min-over-all-part-verts of min-over-all-skull-verts, EVERY FRAME.
          A nearest-PAIR search between two point clouds: the winning pair swaps
          the moment the head deforms.  Reported 8-16 mm of "slide" on a part
          that had not slid.
      v2  the same, with the pair FIXED at rest.  Stable, but it is still
          measuring the wrong thing -- the skull's own vertices are BLENDED
          between `Head` and `Neck`, so they move relative to a part that is
          rigid on `Head` BY CONSTRUCTION.  Every race has this; the lizard's
          shipped snout only reads 1.2 mm because the vertex it happens to be
          nearest is ~100 % `Head`.  Chasing that number moved the muzzle 20 mm
          into the skull and made the reading WORSE, which is the tell.

      v3  ask the actual question: **is the part rigid in the head's frame?**
          Transform the part's evaluated vertices by the inverse of the Head
          pose-bone's world matrix and compare against the same thing at rest.
          A part carried correctly by one bone at weight 1.0 reads ~0 on every
          frame of every clip, on any race, at any scale, and it needs no
          benchmark to interpret.

    The "does it poke out of the face" question is a different one and is
    answered separately, at rest, by `armour_fit` in the build."""
    M = (arm.matrix_world @ arm.pose.bones[bone].matrix).inverted()
    return [M @ p for p in part_pts(part)]


def part_rigidity_mm(part, arm, rest_local, bone="mixamorig:Head"):
    M = (arm.matrix_world @ arm.pose.bones[bone].matrix).inverted()
    now = [M @ p for p in part_pts(part)]
    return 1000.0 * max((a - b).length for a, b in zip(now, rest_local))


def part_datum(part, body_verts, body, group="mixamorig:Head"):
    """Choose the part-vs-skull datum ONCE, at rest, and return INDICES.

    THE SAME TRAP AS THE GAZE DATUM, ONE LEVEL DOWN, AND IT PRODUCED A FALSE
    FAILURE BEFORE IT WAS CAUGHT.  The first version took `min over all part
    verts of min over all skull verts` on EVERY FRAME.  That is a nearest-pair
    search between two point clouds, and the winning PAIR swaps the instant the
    head deforms -- so it reported the muzzle "sliding" 8 to 16 mm on three of
    four clips when nothing had slid at all.  `verify_undead_clips.py` records
    this exact lesson for the gaze datum in as many words: pick the index at
    rest, then track THAT index."""
    gi = body.vertex_groups[group].index
    hidx = [v.index for v in body.data.vertices
            if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    pts = part_pts(part)
    best = None
    for pi, p in enumerate(pts):
        for hi in hidx:
            d = (p - body_verts[hi]).length
            if best is None or d < best[0]:
                best = (d, pi, hi)
    return best[1], best[2], best[0] * 1000.0


def part_gap_mm(part, body_verts, datum):
    """Distance between the SAME two vertices that were nearest at rest."""
    pi, hi, _ = datum
    return 1000.0 * (part_pts(part)[pi] - body_verts[hi]).length


def stride_mm(arm):
    """Ankle horizontal path extent over the clip, both feet, worst."""
    out = 0.0
    for s in ("Left", "Right"):
        pb = arm.pose.bones["mixamorig:%sFoot" % s]
        p = arm.matrix_world @ pb.head
        out = max(out, 0.0)
    return out


def run_figure(tag, blend, armname, bodyname, weaponname, partnames, scale):
    bpy.ops.wm.read_homefile(use_empty=True)
    objs = load_objects(blend, [armname, bodyname, weaponname] + partnames)
    arm, body, weapon = objs[armname], objs[bodyname], objs[weaponname]
    parts = [objs[n] for n in partnames]
    acts = load_actions(HE, CLIPS)
    bpy.context.view_layer.update()

    rest_v, edges = evaluated_verts(body)
    rest_len = [max(1e-9, (rest_v[a] - rest_v[b]).length) for a, b in edges]
    datum = head_datum(rest_v, body)
    rows = {}
    print(f"\n--- {tag}: {armname} / {bodyname}  ({len(rest_v)} verts, {len(edges)} edges, "
          f"armature scale {scale})")
    print(f"    stature {max(v.z for v in rest_v):.4f} m   "
          f"rest fist {fist_mm(weapon, arm):.2f} mm ({fist_mm(weapon, arm)/scale:.2f} norm)   "
          f"rest gaze {skull_gaze_deg(rest_v, datum):+.2f} deg   "
          f"gaze datum: {len(datum[0])} head verts, face vertex #{datum[1]}")
    prest = {p.name: part_rest_local(p, arm) for p in parts}
    for p in parts:
        pi, hi, d = part_datum(p, rest_v, body)
        print(f"    rest part gap {p.name:26s} {d:7.2f} mm to the nearest skull "
              f"vertex (#{hi}); rigidity measured in the HEAD BONE frame")

    for cname in CLIPS:
        act = acts[cname]
        slot = assign(arm, act)
        f0, f1 = (int(round(v)) for v in act.frame_range)
        worst_stretch, worst_frame, nan = 1.0, f0, 0
        fists, gazes, zmin, moved = [], [], 1e9, 0.0
        ankles = {"Left": [], "Right": []}
        gaps = {p.name: [] for p in parts}
        for fr in range(f0, f1 + 1, STEP):
            bpy.context.scene.frame_set(fr)
            bpy.context.view_layer.update()
            vs, _ = evaluated_verts(body)
            if any(c != c for v in vs for c in v):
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
            for s in ankles:
                a = arm.matrix_world @ arm.pose.bones["mixamorig:%sFoot" % s].head
                ankles[s].append(Vector((a.x, a.y, 0.0)))
            for p in parts:
                gaps[p.name].append(part_rigidity_mm(p, arm, prest[p.name]))
        stride = max(max((a - b).length for a in v for b in v) * 1000.0
                     for v in ankles.values())
        rows[cname] = dict(slot=str(slot), frames=f"{f0}-{f1}", nan=nan,
                           stretch=worst_stretch, stretch_frame=worst_frame,
                           moved_m=moved, zmin=zmin, stride_mm=stride,
                           fist_min=min(fists), fist_max=max(fists),
                           gaze_mean=sum(gazes) / len(gazes), gaze_min=min(gazes),
                           gaze_max=max(gazes),
                           gaps={k: (min(v), max(v)) for k, v in gaps.items()})
        r = rows[cname]
        print(f"    {cname:17s} f{r['frames']:>7s}  NaN {r['nan']}  "
              f"travel {r['moved_m']:.3f} m ({r['moved_m']/scale:.3f} norm)  "
              f"stretch {r['stretch']:.3f}x @f{r['stretch_frame']}  "
              f"fist {r['fist_min']:.1f}-{r['fist_max']:.1f} mm "
              f"({r['fist_min']/scale:.1f}-{r['fist_max']/scale:.1f} norm)  "
              f"gaze {r['gaze_mean']:+.1f} ({r['gaze_min']:+.1f}..{r['gaze_max']:+.1f})  "
              f"stride {r['stride_mm']:.1f} mm ({r['stride_mm']/scale:.1f} norm)  "
              f"lowz {r['zmin']:+.3f}")
        for k, (lo, hi) in r["gaps"].items():
            print(f"        rigidity in the Head frame {k:26s} worst {hi:7.4f} mm")
        arm.animation_data.action = None
    return rows


def main():
    print("=" * 92)
    print("CLEAN-ROOM CLIP COMPATIBILITY -- appended from disk into an empty file")
    print("=" * 92)
    out = {}
    for tag, blend, a, b, w, parts, sc in FIGURES:
        out[tag] = run_figure(tag, blend, a, b, w, parts, sc)

    print("\n" + "=" * 92)
    print("TEGNAR vs HUMAN under the SAME clip  (compare like poses, never in isolation;"
          " distances normalised by 1.3547, ratios and angles raw)")
    print("=" * 92)
    print(f"{'clip':18s} {'stretch tg':>11s} {'stretch hu':>11s} {'gaze tg':>9s} "
          f"{'gaze hu':>9s} {'d gaze':>8s} {'fist tg norm':>13s} {'stride tg norm':>15s} "
          f"{'stride hu':>10s}")
    ok = True
    for c in CLIPS:
        t, h = out["tegnar"][c], out["human"][c]
        dg = t["gaze_mean"] - h["gaze_mean"]
        sn = t["stride_mm"] / SCALE
        print(f"{c:18s} {t['stretch']:10.3f}x {h['stretch']:10.3f}x "
              f"{t['gaze_mean']:+8.1f} {h['gaze_mean']:+8.1f} {dg:+8.1f} "
              f"{t['fist_min']/SCALE:5.1f}-{t['fist_max']/SCALE:5.1f} "
              f"{sn:14.1f} {h['stride_mm']:9.1f}")
        # The Tegnar is a UNIFORM scale of the human on a bit-identical rest
        # pose, so linear blend skinning must produce the SAME edge stretch
        # ratio -- not a similar one, the same one.  A divergence here means the
        # weights or the rest bones moved, which is the one thing this build is
        # not allowed to have done.
        if abs(t["stretch"] - h["stretch"]) > 0.02:
            print(f"    FAIL: {c} stretch {t['stretch']:.3f} vs human "
                  f"{h['stretch']:.3f} -- a uniform scale cannot change a ratio")
            ok = False
        if abs(dg) > 1.0:
            print(f"    FAIL: {c} gaze diverges {dg:+.2f} deg from the human")
            ok = False
        if t["nan"]:
            print(f"    FAIL: {c} produced {t['nan']} NaN frames")
            ok = False
        if t["fist_max"] / SCALE > 40.0:
            print(f"    FAIL: {c} lets the sabre leave the fist "
                  f"({t['fist_max']/SCALE:.1f} mm normalised)")
            ok = False
        if abs(sn - h["stride_mm"]) / max(1e-6, h["stride_mm"]) > 0.01:
            print(f"    FAIL: {c} stride/scale {sn:.1f} != human {h['stride_mm']:.1f}")
            ok = False
        lzs = out["lizard"][c]["gaps"].get("lz_spearman_snout")
        bench = lzs[1] if lzs else 0.0
        for k, (lo, hi) in out["tegnar"][c]["gaps"].items():
            # A part rigid on one bone at weight 1.0 does not move in that
            # bone's frame.  0.05 mm is float noise on a 2.4 m figure; the
            # shipped lizard snout is printed alongside as the sanity anchor.
            if hi > 0.05:
                print(f"    FAIL: {k} is NOT rigid in the Head frame on {c}: "
                      f"{hi:.4f} mm (shipped lizard snout {bench:.4f} mm)")
                ok = False

    print(f"\nENGINE HANDOFF (not a modelling defect, and not ours to fix): the "
          f"Tegnar's stride is {SCALE}x the human's at the same cadence, which is "
          f"exactly what a uniform armature scale means.")
    print(f"  HE_sword_walk: human {out['human']['HE_sword_walk']['stride_mm']:.1f} mm "
          f"-> tegnar {out['tegnar']['HE_sword_walk']['stride_mm']:.1f} mm.")
    print(f"  The RTS move speed for a Tegnar regiment must be raised by "
          f"x{SCALE} or his feet skate.  Nothing in Blender can set that number.")
    print("\nCLIP COMPATIBILITY:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
