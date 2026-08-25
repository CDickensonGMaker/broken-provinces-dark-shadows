"""Print the `--keep` arguments `shrink_unit_sheet.py` must be given, from the
configs -- so the list cannot go stale when a unit is added.

    python sheet_keep_rects.py [race]        # default: human

THE TRAP THIS CLOSES.  The TONE-MATCH LAW is defined over a WHOLE face cell
against a WHOLE painted strip, and `skin_lib.tone_match` solves the gain against
exactly those two populations.  Blanking the unsampled texels inside them moves
both means and swings the gate by up to 3.4/channel with **not one rendered texel
changed** -- it broke three roster units and the approved spearman, whose skin
pass is signed off at a delta of 0.07.  So those rects are exempted from the mask.

It was a HAND-TYPED list of 21 rects (`README` section 'shrinking a sheet').  Two
units were added on 2026-08-23 and a hand-typed list is a memory test that only
fails after the sheet is already written.  This reads the configs instead.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(HERE, "configs")
RACE = (sys.argv[1] if len(sys.argv) > 1 else "human")


def main():
    rects = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        cfg = json.load(open(os.path.join(CFG_DIR, f)))
        if not cfg["name"].startswith(RACE) or not cfg.get("skin"):
            continue
        cells = json.load(open(os.path.join(ROOT, cfg["cell_table"])))["cells"]
        sk = cfg["skin"]
        for k in ("face", "arm", "neck"):
            r = cells[sk[k + "_cell"]] if k + "_cell" in sk else sk.get(k + "_px")
            assert r, "%s: no %s rect" % (cfg["name"], k)
            rects.append((cfg["name"], k, list(r)))
    out = []
    for _n, _k, r in rects:
        out += ["--keep", "%d,%d,%d,%d" % tuple(r)]
    sys.stderr.write("%d rects from %d units, %d texels\n"
                     % (len(rects), len({n for n, _, _ in rects}),
                        sum((r[2] - r[0]) * (r[3] - r[1]) for _, _, r in rects)))
    print(" ".join(out))


main()
