"""Generate the winter and desert ground tiles by palette-shifting existing 64x64 tiles.

The tiles are derived, not authored: keeping them as a script means a change to the base
grass or rock tile can be re-rolled through instead of hand-repainted.

    python tools/make_biome_tiles.py
"""

import colorsys
import os

from PIL import Image

TEX_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "assets", "textures", "terrain")

# (source, output, target_hue, saturation_scale, value_gain, value_lift)
RECIPES = [
    ("plains_floor1.png", "snow_floor1.png", 0.58, 0.14, 0.55, 0.44),
    ("rockhill_floor1.png", "snow_rock1.png", 0.58, 0.18, 0.62, 0.33),
    ("plains_floor1.png", "sand_floor1.png", 0.105, 0.62, 0.80, 0.22),
    ("rockhill_floor1.png", "sand_rock1.png", 0.078, 0.58, 0.85, 0.14),
]


def recolor(src_path, dst_path, hue, sat_scale, val_gain, val_lift):
    src = Image.open(src_path).convert("RGBA")
    out = Image.new("RGBA", src.size)
    src_px = src.load()
    out_px = out.load()

    for y in range(src.size[1]):
        for x in range(src.size[0]):
            r, g, b, a = src_px[x, y]
            _, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            s = min(1.0, s * sat_scale)
            v = min(1.0, v * val_gain + val_lift)
            nr, ng, nb = colorsys.hsv_to_rgb(hue, s, v)
            out_px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)

    out.save(dst_path, optimize=True)
    return os.path.getsize(dst_path)


def main():
    for src, dst, hue, sat, gain, lift in RECIPES:
        src_path = os.path.join(TEX_DIR, src)
        dst_path = os.path.join(TEX_DIR, dst)
        if not os.path.exists(src_path):
            raise SystemExit("missing source tile: %s" % src_path)
        size = recolor(src_path, dst_path, hue, sat, gain, lift)
        print("%s -> %s (%d bytes)" % (src, dst, size))


if __name__ == "__main__":
    main()
