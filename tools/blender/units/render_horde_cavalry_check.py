"""CLEAN-ROOM verify + render the two HORDE mounted units, and take the 44-px read.

    blender -b --factory-startup --python render_horde_cavalry_check.py

`render_race_cavalry_check.py` already opens every mounted blend from disk the way
a consumer does, measures the seat / rein / knee / grip block and prints an
explicit verdict per gate row.  This file adds NOTHING to that -- it points the
same `one()` at the two horde blends, under tags that put the renders on
`production/cav_horde_*.png`, and merges the result into
`production/horde_cavalry_report.json`.

`race_cavalry_report.json` and `race_cavalry_verify.json` are NOT touched: another
window owns the race wave right now, and re-running a shared report to refresh one
entry opens files that window may be writing.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_race_cavalry_check as R                                # noqa: E402

ROOT = R.ROOT
REPORT = os.path.join(ROOT, r"production\horde_cavalry_report.json")

# tags chosen so the panels land on `cav_horde_*.png`, which is what the brief
# asks for -- `cav_goblin_cavalry_wolf_side.png` would not.
BLENDS = {
    "horde_wolf_rider":
        os.path.join(ROOT, r"assets\models\units\horde\goblin_cavalry_wolf.blend"),
    "horde_boar_rider":
        os.path.join(ROOT, r"assets\models\units\horde\horde_cavalry_boar.blend"),
}
KEY = {"horde_wolf_rider": "wolf", "horde_boar_rider": "boar"}


def main():
    out = {}
    if os.path.exists(REPORT):
        try:
            out = json.load(open(REPORT))
        except Exception:                                             # noqa: BLE001
            out = {}
    for tag, path in BLENDS.items():
        if not os.path.exists(path):
            out.setdefault(KEY[tag], {})["verify"] = {"MISSING": path}
            continue
        rec = R.one(tag, path)
        k = KEY[tag]
        out.setdefault(k, {})["verify"] = rec
        # THE BRIEF ASKS FOR A `verdict` PER UNIT AT THE TOP LEVEL.  It is lifted
        # out of the verify block rather than recomputed -- two places deriving one
        # pass/fail is how a 769 mm number shipped unseen in race_cavalry_report.
        out[k]["verdict"] = rec.get("verdict")
        out[k]["gates"] = rec.get("gates")
        json.dump(out, open(REPORT, "w"), indent=1)
        print("[report]", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
