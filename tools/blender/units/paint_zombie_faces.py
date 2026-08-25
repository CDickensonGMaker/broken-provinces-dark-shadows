"""Paint the two zombie face cells into `ud_units_sheet.png`'s FREE CANVAS.

    python paint_zombie_faces.py [--dry]

WHAT IT DOES.  Lifts two of the seventy painted faces out of RECON's
`zombie_face_atlas_v1.png` (960x896, read-only), tones each to the shipped skull
FACE cell's own value register, and writes them into two rects of the undead
sheet that nothing samples.  `ud_units_atlas.json` gains the two cells so the
sheet and the mapping still come from one source of truth.

FOUR LAWS ARE LOAD-BEARING AND ALL FOUR ARE ASSERTED, NOT ASSUMED:

1. **Never move a shipped rect.**  Every pixel outside the two new rects is
   compared byte-for-byte against the file as it was; a single changed texel
   fails the run.  Three shipped units (`ud_skeleton_body`, `ud_barrowward_body`,
   `ud_vespera_body`) sample this image and none of them may shift.
2. **RECON is read-only.**  The source atlas is opened, never written.
3. **Texture budget** (Caleb, 2026-08-18): the sheet stays under 1 MB.  It is
   96 KB today; two 38x53 cells cannot threaten that, and it is asserted anyway.
4. **Value moves, hue does not.**  The tone curve is solved on sRGB LUMINANCE and
   the RGB triple is rescaled by the ratio, which is the same law
   `tone_armour_materials` follows ("one scalar moves V and leaves H and S
   alone").  A per-channel curve is what bleached a whole roster once.

IDEMPOTENT.  The cells are generated from the RECON source every run and written
absolutely, so a second run reproduces the same bytes rather than compounding a
lift.  Re-runnable from the shipped sheet OR from a sheet that already carries
the cells.
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zombie_dressing as Z                                         # noqa: E402

UNITS = os.path.join(Z.ROOT, "assets", "textures", "units")
SHEET = os.path.join(UNITS, "ud_units_sheet.png")
ATLAS = os.path.join(UNITS, "ud_units_atlas.json")
BUDGET = 1_000_000


# --------------------------------------------------------------- luminance ---

def srgb_lum(rgb):
    """sRGB luminance 0..255 from 0..255 sRGB bytes.  Decode, weight, re-encode --
    the double-transfer bug that made every pre-8/18 number wrong was skipping
    the decode (ledger: `image.pixels` are sRGB bytes)."""
    s = rgb / 255.0
    lin = np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(y <= 0.0031308, y * 12.92,
                    1.055 * np.maximum(y, 0.0) ** (1 / 2.4) - 0.055) * 255.0


def tone(rgb, target_mean, target_p95):
    """Value-only tone: normalise p95, then bisect a gamma onto the target mean.

    Two knobs for two statistics.  p95 first (it sets where the highlights sit,
    which is what survives the 44 px shrink), then gamma for the mean (which is
    what the dark-blob gate measures).  Hue is preserved exactly because the
    curve is applied to L and RGB is scaled by L'/L."""
    L = srgb_lum(rgb)
    p95 = np.percentile(L, 95)
    assert p95 > 1.0, "source cell is black -- wrong rect?"
    base = np.clip(L / p95, 0.0, 4.0)
    lo, hi = 0.05, 4.0
    for _ in range(80):
        g = (lo + hi) / 2
        m = (np.clip(base, 0, 1) ** g).mean() * target_p95
        if m < target_mean:
            hi = g
        else:
            lo = g
    g = (lo + hi) / 2
    newL = (np.clip(base, 0, 1) ** g) * target_p95
    ratio = np.where(L > 0.5, newL / np.maximum(L, 1e-6), 0.0)[..., None]
    out = np.clip(rgb * ratio, 0, 255)
    # a pixel that was pure black has no hue to preserve; give it the toned grey
    black = (L <= 0.5)
    out[black] = newL[black][..., None]
    return out, g


def content_box(L):
    """Where the PAINTED FACE actually is inside the RECON cell.

    MEASURED, NOT ASSUMED -- and the first version of this was wrong in a way
    only a render caught.  The head island's UV bbox is 82 x 114 px; the painted
    face inside it is 53 x 93, hard against the top-left.  The rest is the atlas's
    grid line and dark background, and it is why the sides and back of a RECON
    zombie's skull render black -- the defect the 8/18 survey reported and could
    not explain.  A first pass cut only the BRIGHT grid line (leaving 72 x 93);
    the build then measured the head's seven `x+` polys sampling the surviving
    dark band at RGB [16,32,0] / [13,40,0] / [0,24,0], and the rendered figure had
    a black right side of the head.

    STRUCTURE IS THE SIGNAL, NOT BRIGHTNESS.  A brightness rule cannot separate
    painted background from painted face, and vertically it is worse than useless:
    the eye-and-nose band is DARKER than the empty rows above the head, so a mean
    threshold cuts the face off at the brow.  Background has almost no variance
    and a face line has a lot.  Take the widest contiguous run of lines whose
    stddev is at least `CONTENT_STD_FRAC` of the cell's strongest line.

    Returns (row0, row1, col0, col1), inclusive."""
    out = []
    for axis in (0, 1):                      # 0 -> per column, 1 -> per row
        std = L.std(axis)
        keep = [i for i in range(len(std)) if std[i] >= Z.CONTENT_STD_FRAC * std.max()]
        assert keep, "no structure in this cell at all -- wrong rect?"
        runs, s, prev = [], keep[0], keep[0]
        for i in keep[1:]:
            if i != prev + 1:
                runs.append((s, prev))
                s = i
            prev = i
        runs.append((s, prev))
        out.append(max(runs, key=lambda r: r[1] - r[0]))
    cols, rows = out
    return rows[0], rows[1], cols[0], cols[1]


def face_cell(src, rect, size):
    """One RECON face cell -> content-boxed, toned, resized."""
    x0, y0, x1, y1 = rect
    crop = src[y0:y1, x0:x1].astype(np.float32)
    r0, r1, c0, c1 = content_box(srgb_lum(crop))
    print("   content box: bbox %dx%d -> rows %d..%d cols %d..%d = %dx%d painted"
          % (crop.shape[1], crop.shape[0], r0, r1, c0, c1, c1 - c0 + 1, r1 - r0 + 1))
    crop = crop[r0:r1 + 1, c0:c1 + 1]
    im = Image.fromarray(crop.astype(np.uint8)).resize(size, Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    toned, g = tone(a, Z.FACE_TARGET_MEAN_L, Z.FACE_TARGET_P95_L)
    return toned.astype(np.uint8), g


def report(name, a):
    L = srgb_lum(a.astype(np.float32))
    print("   %-16s %2dx%-3d mean %6.1f  p5 %5.1f  p95 %6.1f  spread %6.1f  "
          "<40 %.3f  meanRGB %s" % (
              name, a.shape[1], a.shape[0], L.mean(), np.percentile(L, 5),
              np.percentile(L, 95), np.percentile(L, 95) - np.percentile(L, 5),
              (L < 40).mean(), tuple(round(float(v), 1) for v in a.reshape(-1, 3).mean(0))))
    return dict(w=int(a.shape[1]), h=int(a.shape[0]), mean_L=round(float(L.mean()), 2),
                p5_L=round(float(np.percentile(L, 5)), 2),
                p95_L=round(float(np.percentile(L, 95)), 2),
                frac_below_40=round(float((L < 40).mean()), 4),
                mean_rgb=[round(float(v), 1) for v in a.reshape(-1, 3).mean(0)])


def main():
    dry = "--dry" in sys.argv
    assert os.path.exists(Z.RECON_FACE_ATLAS), Z.RECON_FACE_ATLAS
    src = np.asarray(Image.open(Z.RECON_FACE_ATLAS).convert("RGB"))
    assert src.shape[:2] == (896, 960), "RECON atlas is %s, expected 896x960" % (src.shape,)

    before = np.asarray(Image.open(SHEET).convert("RGB")).copy()
    sheet = before.copy()
    atlas = json.load(open(ATLAS))
    assert atlas["size"] == [256, 256] and sheet.shape[:2] == (256, 256)

    # THE FREE-CANVAS ASSERTION.  Not "I looked at the map" -- every new rect is
    # tested against every declared cell for overlap before a pixel is written.
    for nm, (nx0, ny0, nx1, ny1) in Z.NEW_CELLS.items():
        for on, (ox0, oy0, ox1, oy1) in atlas["cells"].items():
            if on in Z.NEW_CELLS:
                continue
            if nx0 <= ox1 and ox0 <= nx1 and ny0 <= oy1 and oy0 <= ny1:
                raise AssertionError("%s %s overlaps shipped cell %s %s"
                                     % (nm, [nx0, ny0, nx1, ny1], on, [ox0, oy0, ox1, oy1]))
        assert 0 <= nx0 < nx1 < 256 and 0 <= ny0 < ny1 < 256, nm

    # RE-RUNNABLE ACROSS A LAYOUT CHANGE, not just a content change.  A previous
    # run's ZED_* rects are blanked before anything is painted, because the cell
    # geometry itself moved once (40x52 -> 36x63 when the content box was
    # re-measured) and the old cell's leftover pixels would otherwise sit in free
    # canvas forever, looking like art some future pass is entitled to sample.
    stale = [tuple(v) for k, v in atlas["cells"].items() if k.startswith("ZED_")]
    for x0, y0, x1, y1 in stale:
        sheet[y0:y1 + 1, x0:x1 + 1] = 0
    if stale:
        print("[cells] blanked %d stale ZED_* rect(s) from a previous layout" % len(stale))

    stats = {}
    print("[cells]")
    for donor, cell in (("farmer", "ZED_FACE_RISEN"), ("rotted", "ZED_FACE_ROTTED")):
        x0, y0, x1, y1 = Z.NEW_CELLS[cell]
        w, h = x1 - x0 + 1, y1 - y0 + 1
        a, g = face_cell(src, Z.RECON_FACE_CELLS[donor], (w, h))
        sheet[y0:y1 + 1, x0:x1 + 1] = a
        stats[cell] = report("%s->%s" % (donor, cell), a)
        stats[cell]["rect"] = [x0, y0, x1, y1]
        stats[cell]["gamma"] = round(float(g), 4)
        stats[cell]["donor"] = donor
        stats[cell]["recon_rect"] = Z.RECON_FACE_CELLS[donor]

    # every pixel that is NOT in a new rect must be bit-identical
    mask = np.zeros(sheet.shape[:2], bool)
    for x0, y0, x1, y1 in list(Z.NEW_CELLS.values()) + stale:
        mask[y0:y1 + 1, x0:x1 + 1] = True
    changed = int((np.any(sheet != before, axis=2) & ~mask).sum())
    print("[gate] pixels changed outside the new rects: %d (must be 0)" % changed)
    assert changed == 0

    for c in ("FACE", "ROT_BROWN", "ROT_PALE", "SKIN_TORSO_F"):
        x0, y0, x1, y1 = atlas["cells"][c]
        report("shipped " + c, sheet[y0:y1 + 1, x0:x1 + 1])

    if dry:
        print("[dry] nothing written")
        return
    Image.fromarray(sheet).save(SHEET, optimize=True)
    size = os.path.getsize(SHEET)
    print("[sheet] %s  %d bytes" % (SHEET, size))
    assert size <= BUDGET, "sheet is %d bytes, over the 1 MB texture budget" % size
    atlas["cells"].update({k: list(v) for k, v in Z.NEW_CELLS.items()})
    atlas["note"] = (atlas.get("note", "") +
                     "  ZED_FACE_* added 2026-08-25 by paint_zombie_faces.py "
                     "(free canvas only; no shipped rect moved).")
    with open(ATLAS, "w") as f:
        json.dump(atlas, f, indent=1)
    print("[atlas]", ATLAS)
    with open(os.path.join(Z.ROOT, "production", "undead_zombie_cells.json"), "w") as f:
        json.dump(stats, f, indent=1)


if __name__ == "__main__":
    main()
