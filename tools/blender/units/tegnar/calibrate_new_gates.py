"""Measure GAZE / TORSO PITCH / FOOT SLIDE on every shipped config.

    blender -b --factory-startup --python calibrate_new_gates.py

This runs BEFORE the three new gates are given thresholds, and that order is the
whole point.  The decree allows the generalisation budget to be spent on the
Tegnar *"where nothing approved can break"*; three signed bodies are in this
list, and a threshold chosen from a design document rather than from the shipped
figures is exactly how a "harmless" refactor destroys approved work.

So: measure first, print the table, then set the numbers off the table.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unit_lib as L                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFGDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "configs")
EXTRA = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "configs",
                      "34_tegnar_umen_rider.json")]


def main():
    rows = []
    files = sorted(f for f in os.listdir(CFGDIR) if f.endswith(".json"))
    cur = None
    for f in files:
        cfg = L.load_config(os.path.join(CFGDIR, f))
        path = os.path.join(ROOT, cfg["blend"])
        if path != cur:
            bpy.ops.wm.open_mainfile(filepath=path)
            cur = path
        arm = bpy.data.objects.get(cfg["armature"])
        if arm is None:
            print(f"  [skip] {cfg['name']}: no {cfg['armature']}")
            continue
        _, yaw, pitch = L.gaze_vector(arm)
        tp = L.torso_pitch_report(cfg, arm)
        fs = L.foot_slide_report(cfg, arm)
        s = float(cfg.get("armature_scale", 1.0))
        rows.append((cfg["name"], s, yaw, pitch, tp, fs))
        print(f"{cfg['name']:28s} scale {s:6.4f}  gaze yaw {yaw:+7.2f} pitch {pitch:+7.2f}  "
              f"torso rest {tp['rest']:+6.2f}"
              + (f" clip[{tp['clip']}] {tp['lo']:+6.2f}..{tp['hi']:+6.2f} "
                 f"mean {tp['mean']:+6.2f} drift {tp['drift']:5.2f}"
                 if tp['clip'] else "  (no idle clip here)")
              + (f"  slide {fs['worst_mm']:6.1f} mm over {fs['stances']} stances "
                 f"[{fs['clip']}] = {fs['worst_mm']/s:6.1f} mm scale-normalised"
                 if fs['clip'] else "  (no walk clip here)"))

    print("\n=== CALIBRATION SUMMARY (set the thresholds off THIS, not off a document)")
    yaws = [abs(r[2]) for r in rows]
    pit = [r[3] for r in rows]
    tr = [r[4]["rest"] for r in rows]
    dr = [r[4]["drift"] for r in rows if r[4]["drift"] is not None]
    sl = [r[5]["worst_mm"] / r[1] for r in rows if r[5]["worst_mm"] is not None]
    print(f"  gaze |yaw|       n={len(yaws)}  {min(yaws):.3f} .. {max(yaws):.3f} deg")
    print(f"  gaze pitch       n={len(pit)}  {min(pit):+.3f} .. {max(pit):+.3f} deg")
    print(f"  torso rest pitch n={len(tr)}  {min(tr):+.3f} .. {max(tr):+.3f} deg")
    if dr:
        print(f"  torso clip drift n={len(dr)}  {min(dr):.3f} .. {max(dr):.3f} deg")
    if sl:
        print(f"  foot slide (norm) n={len(sl)}  {min(sl):.1f} .. {max(sl):.1f} mm")
    print(f"  units with NO walk clip: "
          f"{sum(1 for r in rows if r[5]['worst_mm'] is None)}/{len(rows)}")
    print(f"  units with NO idle clip: "
          f"{sum(1 for r in rows if r[4]['clip'] is None)}/{len(rows)}")


if __name__ == "__main__":
    main()
