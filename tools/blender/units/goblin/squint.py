"""Squint test: crop each render to the figure and downsample to 96/64/44 px tall,
then tile at 4x nearest so the result is legible in a viewer. Also reports the
value spread that survives at each size - a mannequin collapses to near-zero."""
import numpy as np, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "final")
BG = np.array([0.09, 0.10, 0.12])  # world colour; renders come out ~ (124,128,140)

for tag in ("front", "back", "head"):
    p = os.path.join(SRC, f"gb_{tag}.png")
    im = Image.open(p).convert("RGB")
    a = np.asarray(im).astype(float)
    bg = a[2, 2]
    mask = (np.abs(a - bg[None, None, :]).max(axis=2) > 10)
    ys, xs = np.where(mask)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    fig = im.crop(box)
    print(f"\n{tag}: figure bbox {box} -> {fig.size}")
    tiles = []
    for h in (96, 64, 44):
        w = max(1, round(fig.width * h / fig.height))
        s = fig.resize((w, h), Image.LANCZOS)
        s.save(os.path.join(SRC, f"gb_{tag}_p{h}.png"))
        sa = np.asarray(s).astype(float)
        m = (np.abs(sa - bg[None, None, :]).max(axis=2) > 10)
        lum = (sa @ np.array([0.299, 0.587, 0.114]))[m]
        print(f"   {h:3d}px -> {w}x{h}  figure pixels {m.sum():5d}  "
              f"lum mean {lum.mean():5.1f} std {lum.std():5.2f} "
              f"p5-p95 span {np.percentile(lum,95)-np.percentile(lum,5):5.1f}")
        tiles.append(s.resize((w * 4, h * 4), Image.NEAREST))
    W = sum(t.width for t in tiles) + 40 * (len(tiles) + 1)
    H = max(t.height for t in tiles) + 40
    sheet = Image.new("RGB", (W, H), (40, 42, 48))
    x = 40
    for t in tiles:
        sheet.paste(t, (x, 20)); x += t.width + 40
    sheet.save(os.path.join(SRC, f"gb_{tag}_squint.png"))
print("\nOK")
