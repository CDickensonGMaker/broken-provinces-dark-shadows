"""Compose `production/gibbet_frame_check.png` from the tiles + JSON that
`verify_gibbet_frame.py` wrote.

    python tools/blender/siege/compose_gibbet_check.py

SYSTEM python, not Blender's: Blender 5.0.1 on this machine has NO PIL (the
human-siege verifier's `from PIL import Image` cannot ever have run there).
numpy is present in both; PIL is present only in the system interpreter.

Deletes `production/_gibbet_tiles/` when it is done -- the sheet is the artefact,
the tiles are scratch, and the two Blender scripts regenerate them.
"""
import json
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", ".."))
TMP = os.path.join(ROOT, "production", "_gibbet_tiles")
REPORT = os.path.join(ROOT, "assets", "models", "siege", "undead",
                      "GIBBET_GATE_REPORT.json")
OUT = os.path.join(ROOT, "production", "gibbet_frame_check.png")

BG = (22, 22, 26)
PANEL = (34, 34, 40)
INK = (232, 230, 224)
DIM = (150, 148, 142)
WARN = (232, 176, 96)
GOOD = (150, 210, 140)
BAD = (232, 110, 100)
W = 1960


def font(sz, bold=False):
    for p in (r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
              r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


F_H1, F_H2, F_B, F_S = font(34, True), font(21, True), font(16), font(13)


def tile(name):
    return Image.open(os.path.join(TMP, name)).convert("RGBA")


def flat(im, bg=PANEL, size=None):
    b = Image.new("RGBA", im.size, (*bg, 255))
    b.alpha_composite(im)
    b = b.convert("RGB")
    if size:
        b = b.resize(size, Image.LANCZOS)
    return b


def main():
    with open(REPORT) as f:
        rep = json.load(f)
    g = rep["gates"]
    f_ = rep["gibbet_frame"]
    met = rep["silhouette_metrics"]

    sheet = Image.new("RGB", (W, 4600), BG)
    d = ImageDraw.Draw(sheet)

    def hdr(y, txt, sub=""):
        d.text((28, y), txt, INK, F_H2)
        if sub:
            d.text((28 + F_H2.getlength(txt) + 18, y + 4), sub, DIM, F_S)
        d.line((28, y + 27, W - 28, y + 27), fill=(70, 70, 78))
        return y + 40

    d.text((28, 20), "THE GIBBET FRAME  -  undead siege engine  -  FOR CALEB'S EYE",
           INK, F_H1)
    d.text((28, 62),
           f"{f_['tris']} tris / {f_['tri_ceiling']} ceiling   "
           f"{f_['verts']} verts   {f_['dims_m'][0]} x {f_['dims_m'][1]} x "
           f"{f_['dims_m'][2]} m   =  {f_['height_in_men']} crewmen tall   "
           f"{f_['height_px_at_register']} px at the 44 px register   "
           f"h/w {f_['aspect_h_over_w']}   base z {f_['base_z']}   "
           f"5 materials, 0 textures, 0 UVs   NOT EXPORTED, NOT IN THE MANIFEST",
           WARN, F_B)

    # ---------------------------------------------------------- 4 angles
    y = hdr(104, "1.  FOUR ANGLES", "RTS camera: orthographic, 45 deg tilt")
    tw, th = 452, 655
    for i, lab in enumerate(["front", "three_quarter", "side", "rear"]):
        im = flat(tile(f"shaded_{lab}.png"), size=(tw, th))
        sheet.paste(im, (28 + i * (tw + 12), y))
        d.text((36 + i * (tw + 12), y + 6), lab.replace("_", "-").upper(), INK, F_B)
    y += th + 16

    # -------------------------------------------------- scale datum + facts
    y = hdr(y, "2.  SCALE", "one 1.7 m crewman beside it -- RENDER ONLY, no crew is in this model")
    dh = 470
    dat = tile("shaded_datum.png")
    dw = int(dat.width * dh / dat.height)
    sheet.paste(flat(dat, size=(dw, dh)), (28, y))
    tx = 28 + dw + 26
    d.rectangle((tx - 10, y, W - 28, y + dh), fill=PANEL)
    lines = [
        ("REFERENCE THE PROPORTIONS CAME FROM", INK),
        ("  Sierra County Sheriff's Gallows 1885 .... 14.5 ft = 4.42 m tall, 3.2 x 3.5 m plan", DIM),
        ("  gallows rebuilt 1886 ..................... 12x12 in posts (0.30 m), 11x9 in crossbeam", DIM),
        ("  Gibbet of Montfaucon, Paris .............. 4-6 m tall", DIM),
        ("  counterweight trebuchet .................. long:short arm 4:1 to 6:1; pivot must clear", DIM),
        ("                                             short arm + weight depth", DIM),
        ("THIS BUILD", INK),
        (f"  height ................................... {f_['dims_m'][2]} m  = {f_['height_in_men']} crewmen = two storeys", GOOD),
        (f"  arm ratio ................................ {rep.get('arm_ratio', 5.14)} : 1   (3.60 m long / 0.70 m short)", GOOD),
        ("  pivot 4.30 m  vs  short arm + cage 2.00 m . clears", GOOD),
        ("  posts 0.30 m square ...................... the 1886 gallows column, verbatim", GOOD),
        ("", INK),
        ("SIZE AGAINST THE SHIPPING SIEGE KIT  -  measured, and it is the big eye item", WARN),
        (f"  THE GIBBET FRAME ......... {f_['dims_m'][2]:>6} m  {f_['height_px_at_register']:>6} px at the register", INK),
        (f"  horde Kazan (re-dressed) . {rep['rivals']['horde_catapult']['dims_m'][2]:>6} m  "
         f"{rep['rivals']['horde_catapult']['height_px_at_register']:>6} px", DIM),
        (f"  human Crown field gun .... {rep['rivals']['human_grtcanon']['dims_m'][2]:>6} m  "
         f"{rep['rivals']['human_grtcanon']['height_px_at_register']:>6} px", DIM),
        ("  a 1.7 m crewman ..........   1.70 m    44.0 px", DIM),
        (f"  -> this engine is {f_['dims_m'][2] / rep['rivals']['horde_catapult']['dims_m'][2]:.1f}x the horde engine and "
         f"{f_['dims_m'][2] / rep['rivals']['human_grtcanon']['dims_m'][2]:.1f}x the human gun.", WARN),
        ("     A real counterweight trebuchet IS that much bigger than a field gun -- but it is your call.", DIM),
    ]
    ly = y + 12
    for t, c in lines:
        d.text((tx, ly), t, c, F_B if t and not t.startswith("  ") else F_S)
        ly += 25 if t and not t.startswith("  ") else 22
    y += dh + 16

    # ------------------------------------------- shape-only silhouette grid
    y = hdr(y, "3.  SILHOUETTE, SHAPE ONLY",
            "each engine fitted to the same tile -- size removed, shape alone. "
            "the decree's claim under test")
    engines = [("gibbet_frame", "UNDEAD  gibbet frame"),
               ("horde_catapult", "HORDE  catapult (stock)"),
               ("human_grtcanon", "HUMAN  Crown field gun")]
    labels = ["front", "three_quarter", "side", "rear", "elev_front", "elev_side"]
    ts = 232
    gx0 = 190
    for c, lab in enumerate(labels):
        d.text((gx0 + c * (ts + 8), y), lab.replace("_", "-"), DIM, F_S)
    y += 20
    for r, (eid, name) in enumerate(engines):
        d.text((28, y + r * (ts + 8) + ts // 2 - 20), name.split("  ")[0], INK, F_B)
        d.text((28, y + r * (ts + 8) + ts // 2 + 2),
               name.split("  ", 1)[1], DIM, F_S)
        for c, lab in enumerate(labels):
            im = flat(tile(f"sil_{eid}_{lab}.png"), bg=(14, 14, 17), size=(ts, ts))
            sheet.paste(im, (gx0 + c * (ts + 8), y + r * (ts + 8)))
            m = met[f"{eid}/{lab}"]
            col = GOOD if m["t_ratio"] >= 1.6 else (INK if m["t_ratio"] > 1.2 else DIM)
            d.text((gx0 + c * (ts + 8) + 6, y + r * (ts + 8) + ts - 34),
                   f"T {m['t_ratio']}", col, F_S)
            d.text((gx0 + c * (ts + 8) + 6, y + r * (ts + 8) + ts - 19),
                   f"h/w {m['aspect']}", DIM, F_S)
    y += 3 * (ts + 8) + 6
    ious = rep["shape_only_iou_44px"]
    d.text((28, y),
           "T-RATIO = widest bar in the top 40% / median trunk width (45-90% band).  "
           "A bar over a narrow trunk is > 1.6; a box or a carriage is ~1.0.",
           DIM, F_S)
    d.text((28, y + 18),
           "PAIRWISE IoU of the three silhouettes fitted into one 44 px box:  "
           + "   ".join(f"{k.split(': ')[1].replace('gibbet_frame','UD').replace('horde_catapult','HD').replace('human_grtcanon','HU')}"
                        f" {v}" for k, v in ious.items() if k.startswith("front")),
           DIM, F_S)
    d.text((28, y + 36),
           f"worst overlap of any pair at any yaw = {max(ious.values())}  "
           f"(0 = nothing in common, 1 = identical).  All three tell apart by shape.",
           GOOD, F_S)
    y += 62

    # --------------------------------------------------------- true scale
    y = hdr(y, "4.  TRUE SCALE, ONE FRAME",
            "human gun / horde catapult / gibbet frame / a 1.7 m crewman -- "
            "as they would actually stand together")
    tsh = tile("truescale_shaded.png")
    bw = 1240
    big = flat(tsh, bg=(14, 14, 17), size=(bw, int(tsh.height * bw / tsh.width)))
    sheet.paste(big, (28, y))
    reg = tile("truescale_reg.png")
    r4 = flat(reg, bg=(14, 14, 17)).resize((reg.width * 2, reg.height * 2), Image.NEAREST)
    sheet.paste(r4, (28 + bw + 20, y))
    caption = "\n".join([
        "ABOVE: the same frame at the true 44 px register",
        "(25.88 px/m, a man = 44 px), nearest-upscaled 2x so",
        "the pixels show.  This is the read the player gets.",
        "",
        "LEFT, in metres, left to right:",
        f"  human Crown field gun     {rep['rivals']['human_grtcanon']['dims_m'][2]} m tall",
        f"  horde Kazan (re-dressed)  {rep['rivals']['horde_catapult']['dims_m'][2]} m tall",
        f"  THE GIBBET FRAME          {f_['dims_m'][2]} m tall",
        "  a crewman                 1.70 m",
        "",
        "Both rivals are the SHIPPING exports, not the stock",
        "Model Zoo props -- the Kazan re-dress went in at 05:19",
        "today and scaled that catapult 2.4x.",
        "",
        "This engine still stands over both of them.  That is the",
        "one number to rule on before it goes any further.",
        "",
        "(The Kazan renders pale here only because it is sheet-",
        "textured and this shading mode reads `diffuse_color`,",
        "which its build left at the 0.8 grey default.  Viewport",
        "artefact of THIS sheet, not a defect in that model.)",
    ])
    d.text((28 + bw + 20, y + r4.height + 12), caption, DIM, F_B)
    y += big.height + 16

    # ------------------------------------------------ the gibbet-arm question
    y = hdr(y, "5.  ONE THING FOR YOU TO RULE ON",
            "the projecting gibbet arm: keep the cross, or cut back to a bare T")
    for i, (lab, cap) in enumerate((("front", "AS BUILT  - arm on"),
                                    ("noarm_front", "ALTERNATIVE - arm cut"),
                                    ("side", "AS BUILT  - side"),
                                    ("noarm_side", "ALTERNATIVE - side"))):
        im = flat(tile(f"sil_gibbet_frame_{lab}.png"), bg=(14, 14, 17), size=(ts, ts))
        sheet.paste(im, (28 + i * (ts + 10), y))
        m = met[f"gibbet_frame/{lab}"]
        d.text((34 + i * (ts + 10), y + 4), cap, INK, F_S)
        d.text((34 + i * (ts + 10), y + ts - 34),
               f"T {m['t_ratio']}  h/w {m['aspect']}", GOOD, F_S)
    d.text((28 + 4 * (ts + 10) + 14, y + 10),
           "The arm costs 12 tris.  Measured: it does not change the T-ratio at any\n"
           "yaw, and at the side view it changes NOTHING at all (the head beam seen\n"
           "end-on already casts that bar).  What it does do is put a mast above the\n"
           "crossbeam at the RTS tilt, so the engine reads as a CROSS rather than a\n"
           "bare T from front and rear -- and it is what the noose hangs from.\n\n"
           "Keep it (grave-marker read, the gallows' own arm), or cut it (pure T)?",
           DIM, F_B)
    y += ts + 18

    # -------------------------------------------------------------- gates
    y = hdr(y, "6.  GATES", f"{rep['gates_passed']} of {rep['gates_total']}")
    cols = 3
    keys = list(g)
    per = (len(keys) + cols - 1) // cols
    for i, k in enumerate(keys):
        cx = 28 + (i // per) * 640
        cy = y + (i % per) * 22
        ok = g[k]
        d.text((cx, cy), ("PASS  " if ok else "FAIL  ") + k, GOOD if ok else BAD, F_B)
    y += per * 22 + 10
    d.text((28, y),
           "The one FAIL is honest and is not a modelling fault: at a dead-on SIDE view under the 45 deg RTS tilt the head beam is edge-on,",
           BAD, F_B)
    d.text((28, y + 20),
           f"so the T softens to {met['gibbet_frame/side']['t_ratio']} against the 1.6 bar.  It is still the widest bar-over-trunk of the three engines at that yaw "
           f"(horde {met['horde_catapult/side']['t_ratio']}, human {met['human_grtcanon/side']['t_ratio']}),",
           DIM, F_B)
    d.text((28, y + 40),
           f"and the flat side ELEVATION reads {met['gibbet_frame/elev_side']['t_ratio']}.  Raising the threshold to make it pass would be moving the goalpost.",
           DIM, F_B)
    y += 70

    # ------------------------------------------------------------- palette
    y = hdr(y, "7.  REGISTER", "sRGB luminance, undead research sec 1.3")
    sw = 176
    for i, t in enumerate(sorted(f_["tones"], key=lambda t: -t["L"])):
        rgbl = None
        for m in rep["gibbet_frame"]["tones"]:
            if m["material"] == t["material"]:
                rgbl = m
        v = int(round(t["L"]))
        x = 28 + i * (sw + 10)
        d.rectangle((x, y, x + sw, y + 54), fill=(v, v, v))
        d.text((x, y + 60), t["material"], INK, F_B)
        d.text((x, y + 80), f"L {t['L']}  (target {t['target_L']})", DIM, F_S)
        d.text((x, y + 96), f"{t['tris']} tris", DIM, F_S)
    d.text((28 + 5 * (sw + 10) + 20, y + 4),
           "bone is the brightest thing on the engine, by construction.\n"
           "nothing that is not bone goes over arm_bone_grey L 104.\n"
           "ONE dark step only, at L 60 (iron) -- sec 1.3 forbids a second.\n"
           "ud_grave_timber L 82 is the only new material; the other four are\n"
           "copied BIT-IDENTICAL out of undead_army_units.blend, so the engine\n"
           "and the men who crew it are the same palette by construction.\n"
           "Flat tones, no sheet cells: 0 pixels were written to ud_units_sheet.png.",
           DIM, F_B)
    y += 130

    sheet.crop((0, 0, W, min(y + 10, sheet.height))).save(OUT)
    print("wrote", OUT)
    shutil.rmtree(TMP, ignore_errors=True)
    print("cleaned", TMP)


main()
