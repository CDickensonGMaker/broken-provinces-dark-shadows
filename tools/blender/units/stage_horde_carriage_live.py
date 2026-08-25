"""Put the carriage clips into HIS review scene, on the 28 HordeLadder figures.

    blender -b --factory-startup --python stage_horde_carriage_live.py
    blender -b --factory-startup --python stage_horde_carriage_live.py -- --apply

DRY RUN BY DEFAULT.  Modelled on `stage_horde_ladder_live.py`, which is the tool
that solved this file's traps; the ones that bite here:

* `bpy.data.libraries.load` DRAGS THE ARMATURE ACROSS exactly as `wm.append`
  does.  Diff `bpy.data.objects` and sweep.
* DELETE THE TOOL'S OWN ACTIONS BEFORE RE-LOADING.  An appender that skips
  existing names silently ignores every upstream re-author, and this run has
  already renamed its output once (the 2026-08-25 cross-agent naming ruling).
* Material slots live on the MESH.  Snapshot every material list and assert it
  unchanged -- this scene shares helm meshes across figures.
* The scene must stay collision-free, and the carriage MOVES THE SILHOUETTE:
  his hunch shifts the pelvis 0.0996 rig-units and holds the shield arm in a
  new place, so the ladder's clearance has to be re-measured over the whole
  clip, not assumed to survive from the pose it was staged in.

WHAT IS DELIBERATELY NOT TOUCHED.  `PSXRig_orc` at y=16 carries his hand-placed
carriage as a POSE with no action, and `PSXRig_goblin` beside it plays the older
`HE_shoulder_idle_goblin`.  Both are left exactly as they are: his own pose is
the master artefact and the only BEFORE in the file, and standing it next to the
ladder wearing the derived clip is the comparison he needs.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import horde_carriage as hc          # noqa: E402

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APPLY = "--apply" in ARGV
OUT = os.path.join(hc.ROOT, "production", "horde_carriage_stage.json")

ORC_CLIPS = ["OR_sword_idle", "OR_sword_walk", "OR_sword_attack", "OR_sword_attack_warcry"]
GB_CLIPS = ["GB_spear_idle", "GB_spear_walk", "GB_spear_scurry", "GB_spear_attack",
            "GB_spear_attack_hop"]
IDLE = {"orc": "OR_sword_idle", "goblin": "GB_spear_idle"}
KEEP = {"PSXRig_orc", "PSXRig_goblin"}          # his signed figures: hands off


def world_aabb(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    if not me.vertices:
        ev.to_mesh_clear()
        return None
    m = ev.matrix_world
    pts = [m @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return lo, hi


def overlaps(a, b, pad=0.0):
    return all(a[0][i] < b[1][i] - pad and b[0][i] < a[1][i] - pad for i in range(3))


def main():
    bpy.ops.wm.open_mainfile(filepath=hc.REVIEW_BLEND)
    report = dict(scene=hc.REVIEW_BLEND, rows=[], assigned={}, swept=[], dragged=[])

    mats_before = {me.name: [m.name if m else None for m in me.materials]
                   for me in bpy.data.meshes}
    objs_before = set(bpy.data.objects)

    # ---- 1. sweep this tool's own actions, then re-load -----------------
    want = set(ORC_CLIPS) | set(GB_CLIPS)
    for a in list(bpy.data.actions):
        if a.name.startswith(("OR_", "GB_")):
            report["swept"].append(a.name)
            a.use_fake_user = False
            for ob in bpy.data.objects:
                if ob.animation_data and ob.animation_data.action is a:
                    ob.animation_data.action = None
            bpy.data.actions.remove(a)
    report["dragged"] += hc.load_actions(hc.ORC_BLEND, set(ORC_CLIPS))
    report["dragged"] += hc.load_actions(hc.GOBLIN_BLEND, set(GB_CLIPS))
    missing = [n for n in want if n not in bpy.data.actions]
    assert not missing, "clips did not load: %s" % missing
    for n in want:
        bpy.data.actions[n].use_fake_user = True
    print("[stage] swept %d, loaded %d, dragged objects: %s"
          % (len(report["swept"]), len(want), report["dragged"] or "none"))

    # ---- 2. assign the idles to the ladder ------------------------------
    for ob in bpy.data.objects:
        if ob.type != 'ARMATURE' or ob.name in KEEP:
            continue
        race = "orc" if ob.name.startswith("HL_orc") else (
            "goblin" if ob.name.startswith("HL_goblin") else None)
        if race is None:
            continue
        hc.zero_pose(ob)
        hc.play(ob, bpy.data.actions[IDLE[race]])
        report["assigned"][ob.name] = IDLE[race]
    print("[stage] assigned %d ladder rigs" % len(report["assigned"]))

    # ---- 3. GATES --------------------------------------------------------
    def row(gate, ok, value, note=""):
        report["rows"].append(dict(gate=gate, **{"pass": bool(ok)}, value=value, note=note))

    stray = [o for o in bpy.data.objects if o not in objs_before]
    row("libraries.load dragged nothing", not stray, [o.name for o in stray])

    mats_after = {me.name: [m.name if m else None for m in me.materials]
                  for me in bpy.data.meshes}
    drift = {k: (mats_before[k], mats_after[k]) for k in mats_before
             if mats_after.get(k) != mats_before[k]}
    row("material lists unchanged on every mesh", not drift,
        "%d meshes drifted" % len(drift), str(list(drift)[:4]))
    row("no mesh appeared or vanished",
        set(mats_before) == set(mats_after),
        "%d -> %d" % (len(mats_before), len(mats_after)))

    # collision, sampled across the whole clip -- the carriage moved the
    # silhouette, so the pose it was staged in proves nothing
    mine = {}
    for rig_name in report["assigned"]:
        rig = bpy.data.objects[rig_name]
        mine[rig_name] = [c for c in rig.children_recursive if c.type == 'MESH']
    others = [o for o in bpy.data.objects if o.type == 'MESH'
              and not any(o in v for v in mine.values())]

    act_len = {n: int(bpy.data.actions[n].frame_range[1]) for n in IDLE.values()}
    samples = sorted({1, act_len[IDLE["orc"]] // 3, 2 * act_len[IDLE["orc"]] // 3,
                      act_len[IDLE["orc"]]})
    hits, worst_pair = [], None
    for f in samples:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        boxes = {}
        for rig_name, kids in mine.items():
            bs = [world_aabb(o, dg) for o in kids]
            bs = [b for b in bs if b]
            if not bs:
                continue
            lo = Vector((min(b[0][i] for b in bs) for i in range(3)))
            hi = Vector((max(b[1][i] for b in bs) for i in range(3)))
            boxes[rig_name] = (lo, hi)
        obox = {o.name: world_aabb(o, dg) for o in others}
        names = sorted(boxes)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if overlaps(boxes[a], boxes[b]):
                    hits.append((f, a, b))
            for on, ob_ in obox.items():
                if ob_ and overlaps(boxes[a], ob_):
                    hits.append((f, a, on))
    row("ladder collision-free across the clip", not hits,
        "%d overlaps over frames %s" % (len(hits), samples), str(hits[:4]))

    # how much did the carriage move the ladder's footprint?
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    depth = {}
    for rig_name, kids in mine.items():
        bs = [world_aabb(o, dg) for o in kids]
        bs = [b for b in bs if b]
        if bs:
            depth[rig_name] = round(max(b[1][1] for b in bs) - min(b[0][1] for b in bs), 4)
    if depth:
        row("figure depth (diagnostic)", True,
            "max %.3f m (%s), min %.3f m"
            % (max(depth.values()), max(depth, key=depth.get), min(depth.values())),
            "the ledger's 2.10 m armed-orc depth is why the rows sit at y=19.0 "
            "and 21.3 rather than 18 and 20")

    fails = [r for r in report["rows"] if not r["pass"]]
    for r in report["rows"]:
        print("   %-4s %-42s %s" % ("PASS" if r["pass"] else "FAIL", r["gate"], r["value"]))
    print("[stage] %d rows, %d FAIL" % (len(report["rows"]), len(fails)))

    json.dump(report, open(OUT, "w"), indent=1)
    if APPLY and not fails:
        for ob in bpy.data.objects:
            ob.select_set(False)
        bpy.context.view_layer.objects.active = None
        bpy.context.scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(compress=True)
        print("[stage] SAVED %s (%.2f MB)"
              % (hc.REVIEW_BLEND, os.path.getsize(hc.REVIEW_BLEND) / 1e6))
    elif APPLY:
        print("[stage] NOT SAVED -- gates failed")
    else:
        print("[stage] dry run -- not saved")


main()
