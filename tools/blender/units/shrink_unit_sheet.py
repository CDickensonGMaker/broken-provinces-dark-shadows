"""Bring a unit sheet under the 1 MB texture-budget law WITHOUT moving a single
UV coordinate.

THE PROBLEM.  Every unit sheet is 1.85-2.11 MB, which is a hard blocker the
moment a unit sets `exports_glb: true` (Caleb's law 2026-08-18: no embedded image
over 1 MB in a shipped GLB).

THE OBVIOUS FIX IS A TRAP.  A literal crop to the used rects renumbers every
texel, and `he_spearman_body` is copied into FOUR other race blends as a scale
reference -- one of which belongs to another agent today.  A crop would have to
be followed by a UV rewrite in all five files or the copies would sample garbage.

WHAT THIS DOES INSTEAD: keeps the canvas, blanks every texel no mesh samples.
The image dimensions and therefore every UV coordinate are untouched, so the
reference copies in the other blends stay correct by construction; the discarded
area becomes flat black, which PNG stores for almost nothing.  Alpha is dropped
when it is uniformly opaque (measured, not assumed).

COVERAGE IS THE UNION ACROSS EVERY BLEND THAT SAMPLES THE SHEET, not just the
owning unit's.  Blanking on one blend's coverage alone would punch holes in the
reference figures standing in the other four files.

The remaining art is not lost: new variants take fresh cells from the READ-ONLY
master in `Asset COllector` and compose them into their own sheet copy, which is
the pipeline rule anyway (never source a master to patch a re-composited unit
sheet -- that is what painted the legend text "41280" across the orc's chest).

  blender -b --factory-startup --python shrink_unit_sheet.py -- <sheet.png> \
      <blend1> [<blend2> ...]           # every blend that samples it
  ... --dry                             # measure only, write nothing
"""
import os
import sys

import numpy as np
import bpy
from PIL import Image

ARGV = sys.argv[sys.argv.index("--") + 1:]
DRY = "--dry" in ARGV
ARGV = [a for a in ARGV if a != "--dry"]
SHEET, BLENDS = ARGV[0], ARGV[1:]
PAD = 2                    # texels of margin; Closest filtering needs none, this is belt+braces


def coverage(mask, blend, image_name):
    """OR into `mask` every texel any mesh in `blend` samples from `image_name`."""
    bpy.ops.wm.open_mainfile(filepath=blend)
    h, w = mask.shape
    hits = 0
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or not obj.data.uv_layers:
            continue
        uses = False
        for m in obj.data.materials:
            if not m or not m.node_tree:
                continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and n.image.name.split('.')[0] == image_name:
                    uses = True
        if not uses:
            continue
        lay = obj.data.uv_layers[0].data
        for p in obj.data.polygons:
            uv = [lay[li].uv for li in p.loop_indices]
            x0 = int(np.floor(min(a.x for a in uv) * w)) - PAD
            x1 = int(np.ceil(max(a.x for a in uv) * w)) + PAD
            # image row 0 is the BOTTOM in Blender; the PIL array is top-down
            y0 = int(np.floor((1 - max(a.y for a in uv)) * h)) - PAD
            y1 = int(np.ceil((1 - min(a.y for a in uv)) * h)) + PAD
            mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
            hits += 1
        print(f"    {os.path.basename(blend)}: {obj.name} {hits} polys covered")
    return mask


def main():
    im = Image.open(SHEET)
    a = np.asarray(im)
    h, w = a.shape[:2]
    name = os.path.splitext(os.path.basename(SHEET))[0]
    before = os.path.getsize(SHEET)
    print(f"[sheet] {SHEET} {w}x{h} {im.mode} {before/1e6:.2f} MB")

    mask = np.zeros((h, w), bool)
    for b in BLENDS:
        coverage(mask, b, name)
    print(f"[coverage] {mask.mean()*100:.2f}% of the canvas is sampled "
          f"({int(mask.sum())} of {w*h} texels)")
    assert mask.any(), "nothing samples this sheet -- refusing to blank it"

    rgb = a[:, :, :3].copy()
    if a.shape[2] == 4:
        alphas = np.unique(a[:, :, 3])
        print(f"[alpha] unique values {alphas[:6]}{'...' if len(alphas) > 6 else ''}")
        keep_alpha = not (len(alphas) == 1 and alphas[0] == 255)
    else:
        keep_alpha = False
    rgb[~mask] = 0
    out = np.dstack([rgb, a[:, :, 3]]) if keep_alpha else rgb
    if DRY:
        import io
        bio = io.BytesIO()
        Image.fromarray(out).save(bio, "PNG", optimize=True)
        after = bio.tell()
    else:
        Image.fromarray(out).save(SHEET, optimize=True)
        after = os.path.getsize(SHEET)
    print(f"[result] {'would be ' if DRY else ''}{after/1e6:.3f} MB "
          f"({100*after/before:.1f}% of {before/1e6:.2f} MB, saving {(before-after)/1e6:.2f} MB) "
          f"{'RGBA' if keep_alpha else 'RGB'}  budget 1 MB: "
          f"{'PASS' if after <= 1_000_000 else 'FAIL'}")


main()
