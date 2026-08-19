"""BODY-SKIN sheet library -- the measured cell rects of
`D:\\Projects\\Asset COllector\\all skin sheets.png` and the ops that turn a painted
cell into a texture strip a PSX limb can actually wear.

WHY THIS EXISTS (Caleb, 2026-08-18): "we should be using the skin sheet for the
skeletons and stuff ... as well as good textures for all the different races."
Exposed skin was coming from face-cell texels and from flat fills painted by
script (`paint_human_arm_islands.py` wrote a solid colour times a sine gradient).
A solid colour plus a gradient reads as a grey mannequin at RTS distance --
psx-npc-pipeline FAILURE MODE 8.  The painted musculature on the master does the
work instead.

EVERY RECT BELOW WAS MEASURED WITH PIL, NEVER EYEBALLED (recipe trap 4: sheet
labels lie, cell identity is grid POSITION).  Segmentation: column/row runs of
mean luminance > 13 inside each section band, then tightened to the painted art
with a 90th-percentile > 30 test, then confirmed against 3-6x crops.
Rects are PIL boxes (x0, y0, x1, y1), top-left origin, on the 1228x819 master.

READ-ONLY SOURCE.  `Asset COllector` is never written.  Cells are composed into
each unit's OWN sheet copy, and the UVs are pointed at wherever we put them --
no script here assumes master and unit copy share a coordinate.
(That assumption is what painted the legend text "41280" across the orc's and the
skeleton's chests on 2026-08-18.)
"""
import os

import numpy as np
from PIL import Image

MASTER = r"D:\Projects\Asset COllector\all skin sheets.png"
MASTER_SIZE = (1228, 819)

#: 6 variant rows per section, top to bottom.  y bands are shared by all sections.
ROW_Y = [(59, 139), (144, 222), (228, 306), (311, 388), (394, 470), (476, 552)]

#: section -> column label -> (x0, x1).  Confirmed against 3-6x crops of the master.
COL_X = {
    "HUMAN":  {"TORSO_FRONT": (17, 76), "TORSO_BACK": (76, 136),
               "ARM_HAND": (137, 177), "LEG_FOOT": (179, 234)},
    "LIZARD": {"DORSAL_SCALES": (248, 304), "BELLY_PLATES": (307, 358),
               "TAIL_STRIP": (365, 401), "CREST_MEMBRANE": (408, 476)},
    "ORC":    {"TORSO_FRONT": (919, 972), "TORSO_BACK": (973, 1029),
               "ARM_HAND": (1031, 1060), "LEG_FOOT": (1064, 1094),
               "WARPAINT_WHITE": (1102, 1137), "WARPAINT_RED": (1138, 1170),
               "STITCHED_SCAR": (1172, 1223)},
}

#: the tightened content rects, cell -> (x0, y0, x1, y1).  Built once at import.
CELLS = {}


def _tighten(L, x0, y0, x1, y1, pct=90, thr=30):
    sub = L[y0:y1, x0:x1]
    cx = np.percentile(sub, pct, axis=0) > thr
    cy = np.percentile(sub, pct, axis=1) > thr
    if not cx.any() or not cy.any():
        return (x0, y0, x1, y1)
    xi, yi = np.where(cx)[0], np.where(cy)[0]
    return (x0 + int(xi[0]), y0 + int(yi[0]), x0 + int(xi[-1]) + 1, y0 + int(yi[-1]) + 1)


def _build():
    a = np.asarray(Image.open(MASTER).convert("RGB")).astype(np.float32)
    assert a.shape[1::-1] == MASTER_SIZE, f"master is {a.shape[1::-1]}, expected {MASTER_SIZE}"
    L = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    for sec, cols in COL_X.items():
        for lab, (x0, x1) in cols.items():
            for ri, (y0, y1) in enumerate(ROW_Y, 1):
                CELLS[f"{sec}/{lab}/v{ri}"] = _tighten(L, x0, y0, x1, y1)
    return a


_MASTER_RGB = _build()


def cell(key):
    """RGB float array of a measured cell.  key e.g. 'HUMAN/ARM_HAND/v3'."""
    x0, y0, x1, y1 = CELLS[key]
    return _MASTER_RGB[y0:y1, x0:x1].astype(np.float64)


def cell_rect(key):
    return CELLS[key]


def skin_mean(arr, thr=25):
    """Mean RGB of the PAINTED texels only.  Torso and arm cells sit on a black
    background; including it drags the mean 20-30% dark and the TONE-MATCH LAW
    then compares two different things."""
    L = arr.mean(2)
    m = L > thr
    return arr[m].mean(0) if m.any() else arr.reshape(-1, 3).mean(0)


def contrast(arr, thr=25):
    """WCAG-style p95/p5 contrast ratio of the painted texels.  The undead
    reference target is 5:1; a flat fill lands near 1.2 whatever its mean is."""
    L = arr.mean(2)
    v = L[L > thr]
    if v.size < 8:
        return 1.0
    p5, p95 = np.percentile(v, [5, 95])
    return float((p95 / 255 + 0.05) / (p5 / 255 + 0.05))


def face_tone(sheet_rgb, rect, pct=55, warm=True):
    """Mean skin RGB of a unit's OWN face cell -- the tone every exposed body
    surface must match (TONE-MATCH LAW, Caleb 2026-08-18).  Takes the brighter
    half so hair, shadow and the cell's black surround do not vote."""
    x0, y0, x1, y1 = rect
    f = sheet_rgb[y0:y1, x0:x1].reshape(-1, 3).astype(np.float64)
    L = f.mean(1)
    sel = L > np.percentile(L, pct)
    if warm:
        sel &= f[:, 0] > f[:, 2]
    return f[sel].mean(0), int(sel.sum())


def tone_match(arr, target, thr=25, iters=6):
    """Scale a cell per channel so its painted mean equals `target`.

    Multiplicative on purpose: a gain preserves every ratio in the image, so the
    p95/p5 contrast and all the painted musculature survive untouched while the
    tone lands on the face cell.  An additive offset would flatten it.

    ITERATED, because a single gain is only exact when nothing clips.  Measured
    on the orc: a 2.4x gain toward a bright face tone drove the top of the range
    into 255, and the mean landed 21/255 SHORT of the target while the assertion
    said "off the face tone" -- the arithmetic was right and the fixed point was
    not.  Converging the gain against the CLIPPED result is what makes the law
    satisfiable; if it still cannot converge, the target is too bright for the
    art and that is worth knowing rather than papering over.
    """
    t = np.array(target, np.float64)
    g = np.ones(3)
    out = arr
    for _ in range(iters):
        mu = skin_mean(out, thr)
        step = t / np.maximum(mu, 1e-6)
        if np.abs(mu - t).max() < 0.05:
            break
        g = g * step
        out = np.clip(arr * g[None, None, :], 0, 255)
    return out, g


# ----------------------------------------------------------------- STRIPS ---

def _fold(u, front_at=0.25):
    """Angle -> cell-x for a cylinder that is unwrapped once around.

    The model's strip runs top -> front -> bottom -> back -> top (measured on
    he_spearman_body: px_x 40 sits at +10 deg from +Z, px_x 88 at 165 deg).  A
    painted cell is ONE view, so it has to be folded: its centre column lands on
    the surface facing the camera and its edges land on the top and the bottom.
    """
    t = (np.asarray(u) - front_at + 0.25) % 1.0
    return np.where(t <= 0.5, 2 * t, 2 - 2 * t)


def cylinder_strip(src, size, v_breaks=None, lambert=0.14, front_at=0.25,
                   top_at=0.0, lit_thr=28, flip_v=False, interior_fill=0.55):
    """Turn a painted limb cell into a (w x h) cylindrical-unwrap strip.

    * per-row lit-span stretch -- the cell's black surround is DROPPED, not
      wrapped onto the limb.  In a cylindrical unwrap `u` is an angle, so the
      subject's painted silhouette width carries no information; the model's own
      geometry provides the taper.
    * `v_breaks` = [(src_frac, dst_frac), ...] piecewise landmarks along the
      limb, so the cell's wrist lands on the model's wrist instead of on its
      fingers.
    * `lambert` adds a top-lit cosine term (top brighter, underside darker) so
      the folded cell still reads as a round limb.
    """
    w, h = size
    sh, sw = src.shape[:2]
    Ls = src.mean(2)
    spans = []
    for j in range(sh):
        lit = np.where(Ls[j] > lit_thr)[0]
        spans.append((float(lit[0]), float(lit[-1])) if len(lit) >= 2 else (0.0, sw - 1.0))
    spans = np.array(spans)
    if interior_fill:
        # A splayed hand or a spread crest has BACKGROUND HOLES inside its own
        # lit span (the gaps between fingers).  Wrapped onto a limb those become
        # black stripes and the hand reads as a burnt stump.  Replace an interior
        # hole with a darkened version of its row's own colour, so the gap stays
        # a groove instead of a void.
        src = src.copy()
        for j in range(sh):
            a, b = int(spans[j][0]), int(spans[j][1])
            row = src[j, a:b + 1]
            m = row.mean(1) <= lit_thr
            if m.any() and (~m).any():
                src[j, a:b + 1][m] = row[~m].mean(0) * interior_fill
        Ls = src.mean(2)
    # smooth the spans so a single noisy row cannot pinch the wrap
    k = np.ones(3) / 3.0
    spans = np.stack([np.convolve(spans[:, c], k, mode="same") for c in range(2)], 1)
    spans[0], spans[-1] = spans[1], spans[-2]

    out = np.zeros((h, w, 3), np.float64)
    u = (np.arange(w) + 0.5) / w
    s = _fold(u, front_at)
    for j in range(h):
        f = (j + 0.5) / h                      # 0 = top of the strip
        if flip_v:
            f = 1.0 - f
        if v_breaks:
            f = np.interp(f, [b[1] for b in v_breaks], [b[0] for b in v_breaks])
        sy = int(np.clip(round(f * (sh - 1)), 0, sh - 1))
        a, b = spans[sy]
        xs = np.clip(np.round(a + s * (b - a)).astype(int), 0, sw - 1)
        out[j] = src[sy, xs]
    if lambert:
        # brightest where the light hits (`top_at`, measured per limb), darkest
        # half a turn away.  Without it a folded cell reads as a flat ribbon.
        out *= (1.0 + lambert * np.cos(2 * np.pi * (u - top_at)))[None, :, None]
    return np.clip(out, 0, 255)


def flat_strip(src, size, v_breaks=None, lambert=0.0, lit_thr=28, interior_fill=0.55,
               flip_u=False):
    """Per-row lit-span stretch of a painted cell into a (w x h) strip, WITHOUT
    the cylindrical fold.

    Use this where the island is a two-sided PLANAR projection rather than a
    cylinder -- measured on `or_bruiser_body`, the orc's torso and leg islands
    put the front-facing and back-facing polys on the SAME texels (poly 30, front
    normal, u 56.6-65.5; poly 31, back normal, u 56.5-65.5).  Folding a cell onto
    that layout wraps the painted chest around a surface that has no back half,
    and the art lands sideways.

    Same lit-span logic as `cylinder_strip`: the cell's black surround is dropped
    rather than wrapped, interior holes (finger gaps) become grooves not voids,
    and `v_breaks` land the cell's landmarks on the model's.
    """
    w, h = size
    sh, sw = src.shape[:2]
    Ls = src.mean(2)
    spans = []
    for j in range(sh):
        lit = np.where(Ls[j] > lit_thr)[0]
        spans.append((float(lit[0]), float(lit[-1])) if len(lit) >= 2 else (0.0, sw - 1.0))
    spans = np.array(spans)
    if interior_fill:
        src = src.copy()
        for j in range(sh):
            a, b = int(spans[j][0]), int(spans[j][1])
            row = src[j, a:b + 1]
            m = row.mean(1) <= lit_thr
            if m.any() and (~m).any():
                src[j, a:b + 1][m] = row[~m].mean(0) * interior_fill
    k = np.ones(3) / 3.0
    spans = np.stack([np.convolve(spans[:, c], k, mode="same") for c in range(2)], 1)
    spans[0], spans[-1] = spans[1], spans[-2]

    out = np.zeros((h, w, 3), np.float64)
    u = (np.arange(w) + 0.5) / w
    if flip_u:
        u = 1.0 - u
    for j in range(h):
        f = (j + 0.5) / h
        if v_breaks:
            f = np.interp(f, [b[1] for b in v_breaks], [b[0] for b in v_breaks])
        sy = int(np.clip(round(f * (sh - 1)), 0, sh - 1))
        a, b = spans[sy]
        xs = np.clip(np.round(a + u * (b - a)).astype(int), 0, sw - 1)
        out[j] = src[sy, xs]
    if lambert:
        # a shallow centre-lit term so a flat projection still reads as a round
        # limb; on a two-sided island this is the ONLY roundness cue available.
        out *= (1.0 + lambert * np.cos(np.pi * (np.linspace(0, 1, w) - 0.5) * 2))[None, :, None]
    return np.clip(out, 0, 255)


def planar_strip(src, size, rect_frac=(0.0, 0.0, 1.0, 1.0)):
    """Straight resample of part of a cell into a (w x h) strip -- for flat
    regions (belly plates, a torso panel) where no wrap is wanted."""
    w, h = size
    sh, sw = src.shape[:2]
    x0 = int(rect_frac[0] * sw); y0 = int(rect_frac[1] * sh)
    x1 = max(x0 + 1, int(rect_frac[2] * sw)); y1 = max(y0 + 1, int(rect_frac[3] * sh))
    sub = src[y0:y1, x0:x1]
    yi = np.clip((np.arange(h) + 0.5) / h * (y1 - y0 - 1), 0, y1 - y0 - 1).round().astype(int)
    xi = np.clip((np.arange(w) + 0.5) / w * (x1 - x0 - 1), 0, x1 - x0 - 1).round().astype(int)
    return sub[np.ix_(yi, xi)]


def paste(sheet, rect, strip):
    x0, y0, x1, y1 = [int(v) for v in rect]
    assert strip.shape[0] == y1 - y0 and strip.shape[1] == x1 - x0, \
        f"strip {strip.shape[:2]} does not fill rect {rect}"
    sheet[y0:y1, x0:x1, :3] = np.clip(strip, 0, 255)
    if sheet.shape[2] == 4:
        sheet[y0:y1, x0:x1, 3] = 255
    return sheet


def report(tag, arr, target=None):
    mu, c = skin_mean(arr), contrast(arr)
    line = f"[{tag}] mean {tuple(mu.round(1))}  contrast {c:.2f}"
    if target is not None:
        line += f"  vs face {tuple(np.round(target,1))}  max delta {np.abs(mu-target).max():.2f}"
    print(line)
    return mu, c
