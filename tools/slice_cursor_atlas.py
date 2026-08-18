"""Slice the BP DS cursor atlas into individual transparent cursor PNGs.

Source: assets/ui/cursors/source_atlas.png (AI sheet, white background).
Output: assets/ui/cursors/cursor_XX.png (64x64, transparent) + manifest.json
        (index, atlas bbox, row-major order) the hotspot bench reads.

Method: white-key the background (near-white -> alpha with a soft ramp so the
painted edges keep their anti-aliasing), connected-component the opaque pixels
on a coarse grid, merge touching boxes, drop specks, sort row-major.

Re-runnable; overwrites outputs.
    python tools/slice_cursor_atlas.py
"""
import json
import os
import sys
from PIL import Image

SRC = os.path.join(os.path.dirname(__file__), "..", "assets", "ui", "cursors", "source_atlas.png")
OUT_DIR = os.path.dirname(SRC)
CURSOR_SIZE = 64          # Godot cursor images up to 256; 64 keeps the paint readable
WHITE_FULL = 245          # min(r,g,b) >= this and low chroma -> fully transparent
WHITE_RAMP = 215          # ramp start: partial alpha between RAMP..FULL
CELL = 8                  # coarse grid for component detection
MIN_AREA = 900            # px of opaque coverage below which a blob is a speck


def white_to_alpha(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            lo, hi = min(r, g, b), max(r, g, b)
            chroma = hi - lo
            if lo >= WHITE_FULL and chroma < 18:
                px[x, y] = (r, g, b, 0)
            elif lo >= WHITE_RAMP and chroma < 26:
                # soft edge: fade alpha as it approaches pure white
                t = (lo - WHITE_RAMP) / (WHITE_FULL - WHITE_RAMP)
                px[x, y] = (r, g, b, int(a * (1.0 - t)))
    return im


def find_components(im: Image.Image):
    """Coarse-grid connected components over cells containing opaque pixels."""
    w, h = im.size
    px = im.load()
    gw, gh = (w + CELL - 1) // CELL, (h + CELL - 1) // CELL
    occupied = [[False] * gw for _ in range(gh)]
    for gy in range(gh):
        for gx in range(gw):
            found = False
            for y in range(gy * CELL, min((gy + 1) * CELL, h)):
                for x in range(gx * CELL, min((gx + 1) * CELL, w)):
                    if px[x, y][3] > 40:
                        found = True
                        break
                if found:
                    break
            occupied[gy][gx] = found

    seen = [[False] * gw for _ in range(gh)]
    boxes = []
    for gy in range(gh):
        for gx in range(gw):
            if not occupied[gy][gx] or seen[gy][gx]:
                continue
            # BFS
            stack = [(gx, gy)]
            seen[gy][gx] = True
            minx, miny, maxx, maxy = gx, gy, gx, gy
            while stack:
                cx, cy = stack.pop()
                minx, maxx = min(minx, cx), max(maxx, cx)
                miny, maxy = min(miny, cy), max(maxy, cy)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < gw and 0 <= ny < gh and occupied[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            stack.append((nx, ny))
            boxes.append([minx * CELL, miny * CELL,
                          min((maxx + 1) * CELL, w), min((maxy + 1) * CELL, h)])
    return boxes


def opaque_area(im, box):
    px = im.load()
    n = 0
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if px[x, y][3] > 40:
                n += 1
    return n


def split_oversized(im, boxes):
    """Glyphs that nearly touch merge into one component; split any box much
    larger than the median at its widest transparent gap (both axes, recursive)."""
    import statistics
    med_w = statistics.median(b[2] - b[0] for b in boxes)
    med_h = statistics.median(b[3] - b[1] for b in boxes)
    px = im.load()

    def gap_split(box, axis):
        x0, y0, x1, y1 = box
        length = (x1 - x0) if axis == 0 else (y1 - y0)
        proj = []
        for i in range(length):
            n = 0
            if axis == 0:
                for y in range(y0, y1):
                    if px[x0 + i, y][3] > 40:
                        n += 1
            else:
                for x in range(x0, x1):
                    if px[x, y0 + i][3] > 40:
                        n += 1
            proj.append(n)
        # widest run of empty projection, away from the edges
        best = (0, -1)  # (run_len, center)
        run = 0
        for i, n in enumerate(proj):
            if n == 0:
                run += 1
                if run > best[0] and 0.15 * length < i - run // 2 < 0.85 * length:
                    best = (run, i - run // 2)
            else:
                run = 0
        if best[0] < 4:
            return None
        cut = best[1]
        if axis == 0:
            return [x0, y0, x0 + cut, y1], [x0 + cut, y0, x1, y1]
        return [x0, y0, x1, y0 + cut], [x0, y0 + cut, x1, y1]

    out = []
    work = list(boxes)
    while work:
        b = work.pop()
        w, h = b[2] - b[0], b[3] - b[1]
        parts = None
        if w > 1.5 * med_w:
            parts = gap_split(b, 0)
        if parts is None and h > 1.5 * med_h:
            parts = gap_split(b, 1)
        if parts:
            work.extend(parts)
        else:
            out.append(b)
    return [b for b in out if opaque_area(im, b) >= MIN_AREA]


def main():
    im = Image.open(SRC)
    print("atlas", im.size)
    im = white_to_alpha(im)
    boxes = [b for b in find_components(im) if opaque_area(im, b) >= MIN_AREA]
    boxes = split_oversized(im, boxes)
    # row-major sort: bucket rows by vertical overlap of centers
    boxes.sort(key=lambda b: (b[1] + b[3]) / 2)
    rows = []
    for b in boxes:
        cy = (b[1] + b[3]) / 2
        placed = False
        for row in rows:
            rcy = sum((x[1] + x[3]) / 2 for x in row) / len(row)
            if abs(cy - rcy) < 70:
                row.append(b)
                placed = True
                break
        if not placed:
            rows.append([b])
    ordered = []
    for row in rows:
        row.sort(key=lambda b: b[0])
        ordered.extend(row)

    manifest = {"source": "source_atlas.png", "cursor_size": CURSOR_SIZE, "cells": []}
    for i, b in enumerate(ordered):
        crop = im.crop(tuple(b))
        # tight trim on the actual alpha
        alpha_box = crop.getbbox()
        if alpha_box:
            crop = crop.crop(alpha_box)
        # pad to square, centered
        side = max(crop.size)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(crop, ((side - crop.size[0]) // 2, (side - crop.size[1]) // 2))
        out = sq.resize((CURSOR_SIZE, CURSOR_SIZE), Image.LANCZOS)
        name = "cursor_%02d.png" % i
        out.save(os.path.join(OUT_DIR, name))
        manifest["cells"].append({"index": i, "file": name, "atlas_bbox": b})
        print(name, "from", b)
    with open(os.path.join(OUT_DIR, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("sliced", len(ordered), "cursors")


if __name__ == "__main__":
    sys.exit(main())
