"""Compose `production/race_helmets_check.png` from the rendered panels.

    python compose_race_helmets_check.py

Four rows, one per figure.  Each row: BEFORE front / AFTER front / BEFORE side /
AFTER side, then the 96 / 64 / 44 px squint strips for both states side by side.
44 px is the instrument -- a helmet is almost entirely a silhouette decision.
Every panel is LABELLED with which state it depicts (memory: a render that does
not say what it depicts manufactures false defects).
"""
import os
import sys

# NOTE: run this with the SYSTEM python, not Blender's.  `tools/blender/pylibs`
# holds a Pillow built against Blender's interpreter and its `_imaging`
# extension will not import anywhere else.
from PIL import Image, ImageDraw                                # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TMP = os.path.join(ROOT, "production", "_helm_shots")
OUT = os.path.join(ROOT, "production", "race_helmets_check.png")

ROWS = [
    ("orc", "ORC BRUISER  or_bruiser_crude_cap   42 -> 178 tris   "
            "flat-topped box, brow bar, left plate"),
    ("goblin", "GOBLIN SPEARMAN  gb_spearman_pot_helm   36 -> 73 tris   "
               "his own kettle hat, swept brim, rivet band, linen nape"),
    ("undead_t2", "SKELETON t2  ud_skel_t2_open_helm   48 -> 39 tris   "
                  "four-panel spangenhelm + nasal bar, skull left bare"),
    ("barrowward", "BARROW WARDEN t3  ud_barrowward_crest_helm   NEW, 82 tris   "
                   "same cap + verdigris brow band + fore-aft crest"),
]
W = 300
PAD = 8
LABEL = 20


def load(tag, state, kind):
    p = os.path.join(TMP, f"{tag}_{state}_{kind}.png")
    return Image.open(p).convert("RGB") if os.path.exists(p) else None


def main():
    rowh = W + PAD + LABEL
    im = Image.new("RGB", (4 * W + 560, len(ROWS) * rowh + 34), (18, 18, 22))
    dr = ImageDraw.Draw(im)
    dr.text((10, 10), "THE THREE RACE HELMETS -- BEFORE / AFTER   "
                      "Caleb 2026-08-24.  Workbench, view transform Standard, "
                      "nearest filtering, camera 6 deg BELOW eye looking up so "
                      "the face reads under the rim.  Shipping state, isolated "
                      "to each unit's export set.", fill=(235, 235, 200))
    for r, (tag, cap) in enumerate(ROWS):
        y = 34 + r * rowh
        dr.text((10, y), cap, fill=(255, 215, 120))
        for c, (state, kind) in enumerate([("before", "front"), ("after", "front"),
                                           ("before", "side"), ("after", "side")]):
            g = load(tag, state, kind)
            if g:
                im.paste(g, (c * W, y + LABEL))
            dr.text((c * W + 6, y + LABEL + 4), f"{state.upper()} {kind}",
                    fill=(180, 230, 255) if state == "after" else (200, 200, 200))
        # squint strips, both states, at their real pixel sizes, x3 nearest
        x = 4 * W + 16
        for state in ("before", "after"):
            dr.text((x, y + LABEL), state.upper() + "  (2x nearest)",
                    fill=(180, 230, 255) if state == "after" else (200, 200, 200))
            xx = x
            for px in (96, 64, 44):
                g = load(tag, state, f"p{px}")
                if g:
                    g = g.resize((g.size[0] * 2, g.size[1] * 2), Image.NEAREST)
                    im.paste(g, (xx, y + LABEL + 18))
                    dr.text((xx, y + LABEL + 18 + g.size[1] + 2), f"{px}px",
                            fill=(150, 150, 160))
                xx += g.size[0] + 12 if g else 60
            x += 265
    im.save(OUT)
    print("wrote", OUT, im.size)


if __name__ == "__main__":
    main()
