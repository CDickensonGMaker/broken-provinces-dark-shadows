"""CLEAN-ROOM verification of the Tegnar personality clips.  READ ONLY.

    blender -b --factory-startup --python verify_tegnar_personality.py

A build script cannot verify its own output.  Both blends are opened FROM DISK
the way a consumer opens them, and every number is taken again.

THE PERTURBATION TEST is the one that matters and the one this project has paid
for twice.  A clip that leans on unkeyed pose state PLAYS PERFECTLY in the
session that made it and dies in a clean file -- the fcurves write the bones they
have curves for and every other bone keeps whatever was already there.  So each
clip is evaluated twice: once from IDENTITY, and once from a deliberately WRONG
pose (a fixed pseudo-random rotation AND translation on all 41 bones).  If the
two evaluations do not agree to the micron, the clip does not carry its own pose
and the gate says so.

That test is the reason the mounted carries can be built on top of Caleb's locked
riding pose at all: they are composed from it, but they KEY every bone, so the
finished clip owns its pose outright and does not depend on the file still
holding his.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import tegnar_spec as TS                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
CAV = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_cavalry_umen_rider.blend")
REPORT = os.path.join(ROOT, r"production\tegnar_personality_report.json")
RIG = "PSXRig_tegnar"
SCALE = TS.SCALE
L, R = "mixamorig:Left", "mixamorig:Right"
HIPS = "mixamorig:Hips"
FOOT_PROBES = [L + "ToeBase", R + "ToeBase", L + "Foot", R + "Foot"]
VAT_FEET = [L + "Foot", R + "Foot"]


def fcurves(act):
    for lay in act.layers:
        for st in lay.strips:
            for cb in getattr(st, "channelbags", []):
                for fc in cb.fcurves:
                    yield fc


def play(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act is None:
        return
    slots = [s for s in (getattr(act, "slots", []) or [])
             if getattr(s, "target_id_type", "OBJECT") == 'OBJECT']
    if slots:
        ad.action_slot = slots[0]


def zero(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))
    bpy.context.view_layer.update()


def wrong_pose(arm):
    """A deterministic, deliberately wrong pose on EVERY bone."""
    for i, pb in enumerate(arm.pose.bones):
        pb.rotation_mode = 'QUATERNION'
        a = 0.37 + 0.11 * i
        ax = Vector((math.sin(a), math.cos(a * 1.7), math.sin(a * 2.3)))
        ax.normalize()
        pb.rotation_quaternion = Quaternion(ax, 0.6 + 0.03 * (i % 7))
        pb.location = Vector((0.013 * math.sin(a), 0.011 * math.cos(a),
                              0.009 * math.sin(a * 1.3)))
        pb.scale = Vector((1, 1, 1))
    bpy.context.view_layer.update()


def world_trace(arm, act, frames):
    out = []
    for f in frames:
        bpy.context.scene.frame_set(int(f))
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        out.append({pb.name: (mw @ pb.head).copy() for pb in arm.pose.bones})
    return out


def channel_audit(arm, act):
    """Every bone, rotation AND location, one key per frame."""
    f0, f1 = (int(round(v)) for v in act.frame_range)
    n = f1 - f0 + 1
    have = {}
    for fc in fcurves(act):
        if not fc.data_path.startswith('pose.bones["'):
            continue
        b = fc.data_path.split('"')[1]
        p = fc.data_path.rsplit(".", 1)[-1]
        have.setdefault(b, {}).setdefault(p, set()).add(len(fc.keyframe_points))
    bones = [pb.name for pb in arm.pose.bones]
    missing_rot = [b for b in bones if 4 != len(
        [1 for fc in fcurves(act)
         if fc.data_path == 'pose.bones["%s"].rotation_quaternion' % b])]
    missing_loc = [b for b in bones if 3 != len(
        [1 for fc in fcurves(act)
         if fc.data_path == 'pose.bones["%s"].location' % b])]
    sparse = sorted({b for b, d in have.items()
                     for p, s in d.items() if s != {n}})
    return dict(bones_keyed=len(have), bones_on_rig=len(bones),
                missing_rotation=missing_rot, missing_location=missing_loc,
                frames=n, sparse_channels=sparse[:6])


def check(tag, path, prefix, expect_actions=None):
    print("=" * 92)
    print(tag, path, os.path.getsize(path), "bytes")
    bpy.ops.wm.open_mainfile(filepath=path)
    arm = bpy.data.objects[RIG]
    arm.hide_viewport = False
    arm.hide_render = False
    arm.data.pose_position = 'POSE'
    bpy.context.view_layer.update()
    sc = round(arm.matrix_world.to_scale()[0], 4)
    rows = []

    def row(clip, gate, ok, value, note=""):
        rows.append(dict(clip=clip, gate=gate, **{"pass": bool(ok)},
                         value=value, note=note))

    acts = sorted(a.name for a in bpy.data.actions if a.name.startswith(prefix))
    row("(file)", "the expected %s clips are in the file" % prefix,
        expect_actions is None or acts == sorted(expect_actions),
        "%d: %s" % (len(acts), acts))
    row("(file)", "armature scale", abs(sc - SCALE) < 1e-4, "%.4f" % sc)
    over = {i.name: i.packed_file.size for i in bpy.data.images
            if i.packed_file and i.packed_file.size > 1024 * 1024}
    row("(file)", "no packed image over 1 MB", not over, str(over or "none"))

    for n in acts:
        act = bpy.data.actions[n]
        row(n, "use_fake_user (a zero-user action is NOT saved)",
            act.use_fake_user, str(act.use_fake_user))
        aud = channel_audit(arm, act)
        row(n, "every bone keyed on rotation AND location",
            not aud["missing_rotation"] and not aud["missing_location"]
            and aud["bones_keyed"] == aud["bones_on_rig"],
            json.dumps({k: v for k, v in aud.items() if k != "sparse_channels"}),
            "sparse: %s" % aud["sparse_channels"])

        f0, f1 = (int(round(v)) for v in act.frame_range)
        frames = list(range(f0, f1 + 1))
        step = max(1, len(frames) // 24)
        fs = frames[::step]

        zero(arm)
        play(arm, act)
        a_trace = world_trace(arm, act, fs)
        play(arm, None)
        wrong_pose(arm)
        play(arm, act)
        b_trace = world_trace(arm, act, fs)
        play(arm, None)
        zero(arm)
        worst = max((a_trace[i][b] - b_trace[i][b]).length * 1000.0
                    for i in range(len(fs)) for b in a_trace[i])
        row(n, "PERTURBATION: identical from a deliberately wrong pose",
            worst < 0.001, "worst bone %.9f mm over %d frames" % (worst, len(fs)),
            "if this fires the clip depends on unkeyed pose state and dies in a "
            "clean file")

        # anatomy + sink + drift, taken again from a clean start
        zero(arm)
        play(arm, act)
        tr = world_trace(arm, act, frames)
        play(arm, None)
        zero(arm)
        if tag == "foot":
            sink = min(min(p[b].z for b in FOOT_PROBES) for p in tr)
            row(n, "foot sink below ground", sink > -0.04 * sc,
                "%.4f m (floor %.4f)" % (sink, -0.04 * sc))
            bad = sum(1 for p in tr if p["mixamorig:Head"].z <= p[HIPS].z)
            row(n, "head above hips (deaths and hits excluded)",
                bad == 0 or any(k in n for k in ("death", "hit")),
                "%d of %d frames" % (bad, len(tr)),
                "a death puts the head below the hips on purpose")
            if "attack" in n:
                d = 0.0
                for i in range(1, len(tr)):
                    for b in (L + "ToeBase", R + "ToeBase"):
                        d = max(d, (tr[i][b] - tr[i - 1][b]).length * 1000.0)
                row(n, "PLANTED: foot drift per frame", d < 0.001,
                    "%.9f mm" % d, "frozen stance -- zero by construction")
                low = min(min(p[b].z for b in FOOT_PROBES) for p in tr)
                row(n, "PLANTED: stance stands on the floor", abs(low) <= 0.002,
                    "lowest foot %.6f m" % low)
            if any(k in n for k in ("walk", "run", "march")):
                feet = {b: [Vector((p[b].x, p[b].y, 0.0)) for p in tr]
                        for b in VAT_FEET}
                st = max(max((p - q).length for p in v for q in v)
                         for v in feet.values())
                dur = (len(frames) - 1) / float(bpy.context.scene.render.fps)
                row(n, "stride (VAT formula) and implied speed", True,
                    "stride %.5f m over %.4f s = %.4f m/s; stride/scale %.5f m"
                    % (st, dur, st / dur, st / sc),
                    "DIAGNOSTIC for the engine: the RTS move-speed multiplier "
                    "for this clip set is scale/retime = %.4f"
                    % (SCALE / round(math.sqrt(SCALE), 4)))
        if any(k in n for k in ("idle", "walk", "run", "march", "carry")):
            zero(arm)
            play(arm, act)
            bpy.context.scene.frame_set(f0)
            bpy.context.view_layer.update()
            a = {pb.name: pb.rotation_quaternion.copy() for pb in arm.pose.bones}
            bpy.context.scene.frame_set(f1)
            bpy.context.view_layer.update()
            b = {pb.name: pb.rotation_quaternion.copy() for pb in arm.pose.bones}
            play(arm, None)
            zero(arm)
            seam = max(min(math.degrees(a[k].rotation_difference(b[k]).angle),
                           360 - math.degrees(a[k].rotation_difference(b[k]).angle))
                       for k in a)
            row(n, "loop seam: worst bone, last vs first", seam <= 0.15,
                "%.5f deg" % seam)
    return rows


def main():
    rows = []
    rows += check("foot", TG, "TG_", expect_actions=[
        "TG_death_back", "TG_death_left", "TG_death_right", "TG_hit_react",
        "TG_shoulder_idle", "TG_shoulder_march", "TG_sword_attack",
        "TG_sword_attack_b", "TG_sword_attack_c", "TG_sword_attack_d",
        "TG_sword_attack_e", "TG_sword_block", "TG_sword_death",
        "TG_sword_idle", "TG_sword_run", "TG_sword_walk",
        "TG_turn_left", "TG_turn_right"])
    rows += check("cavalry", CAV, "TG_", expect_actions=[
        "TG_CAV_BEAT_tegnar_umen_rider_rider", "TG_cav_carry", "TG_cav_carry_b"])
    bad = [r for r in rows if not r["pass"]]
    print("\nCLEAN-ROOM: %d rows, %d FAIL" % (len(rows), len(bad)))
    for r in rows:
        print("   %-4s %-38s %-52s %s" % ("PASS" if r["pass"] else "FAIL",
                                          r["clip"], r["gate"], r["value"]))
    old = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
    old["cleanroom"] = dict(rows=len(rows), fails=len(bad), gates=rows)
    json.dump(old, open(REPORT, "w"), indent=1)
    print("[report]", REPORT)


main()
