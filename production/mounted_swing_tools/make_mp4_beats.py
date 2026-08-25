import json, os, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_beat_attacks")
MAN = json.load(open(os.path.join(TMP, "manifest.json")))
OUT = os.path.join(ROOT, r"production\mounted_attack_review.mp4")
FRM = os.path.join(TMP, "grid")
os.makedirs(FRM, exist_ok=True)
V = json.load(open(os.path.join(ROOT, r"production\mounted_beat_verify.json")))
B = json.load(open(os.path.join(ROOT, r"production\mounted_beat_attacks.json")))
NUM = {r["tag"]: r for r in V["rows"]}
BLD = {u["tag"]: u for u in B["units"]}

CW, CH = MAN["cell"]
ORDER, NF = MAN["order"], MAN["nf"]
COLS, PAD, LAB, CAPH, HEAD = 5, 6, 17, 44, 38
ROWS = (len(ORDER) + COLS - 1) // COLS
W = PAD + COLS * (CW + PAD)
H = HEAD + ROWS * (LAB + CH + CAPH + PAD)

BEATNAME = {"windup": "wind-back", "peak": "peak stab/swing", "mid": "mid-swing",
            "nock": "nock", "mid_draw": "HIS mid-draw", "loose": "loose"}


def font(sz):
    for n in ("arialbd.ttf", "arial.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(n, sz)
        except Exception:
            pass
    return ImageFont.load_default()


F1, F2, F3 = font(15), font(12), font(11)


def fit(dr, s, fnt, w):
    """Trim to the cell.  An overflowing caption bleeds into the NEXT unit's tile
    and makes two rows of numbers look like one."""
    if dr.textlength(s, font=fnt) <= w:
        return s
    while s and dr.textlength(s + "...", font=fnt) > w:
        s = s[:-1]
    return s + "..."


def beat_line(tag):
    u = BLD.get(tag)
    if not u:
        return ""
    seen = []
    for f, k in u["beat_frames"]:
        seen.append("f%d %s" % (f, BEATNAME.get(k, k)))
    return " -> ".join(seen)


for f in range(1, NF + 1):
    sheet = Image.new("RGB", (W, H), (26, 27, 31))
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, 4), "MOUNTED ATTACKS, REBUILT THROUGH YOUR BEATS -- the weapon arm "
                      "passes through your hand-posed beats EXACTLY (bone-local, < 3e-8); "
                      "the mocap only supplies the timing between them.",
            fill=(255, 226, 150), font=F1)
    dr.text((PAD, 20), "Seat, spine, legs and the 125.29 deg rein arm are your locked "
                       "riding pose all clip.  Yellow tick = a frame that IS one of your "
                       "beats.  Last tile: the riding clip derived from the lance wind-back.",
            fill=(170, 200, 170), font=F2)
    dr.text((W - 150, 4), "frame %02d / %d" % (f, NF), fill=(150, 200, 255), font=F1)
    for i, tag in enumerate(ORDER):
        cx = PAD + (i % COLS) * (CW + PAD)
        cy = HEAD + (i // COLS) * (LAB + CH + CAPH + PAD)
        u = BLD.get(tag)
        onbeat = u and f in [x[0] for x in u["beat_frames"]]
        dr.text((cx + 2, cy + 1), tag + ("   <<< YOUR BEAT" if onbeat else ""),
                fill=(255, 226, 150) if onbeat else (200, 200, 205), font=F1)
        im = Image.open(os.path.join(TMP, "%s_%03d.png" % (tag, f))).convert("RGBA")
        bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
        sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (cx, cy + LAB))
        if onbeat:
            dr.rectangle([cx, cy + LAB, cx + CW - 1, cy + LAB + CH - 1],
                         outline=(255, 226, 150), width=2)
        y = cy + LAB + CH + 2
        n = NUM.get(tag)
        WID = CW - 4
        if u:
            dr.text((cx + 2, y), fit(dr, beat_line(tag), F3, WID),
                    fill=(205, 205, 200), font=F3)
            dr.text((cx + 2, y + 12), fit(dr, "mocap texture cap %.0f deg, %s recovery"
                                          % (u["residual_cap_deg"],
                                             u.get("recovery_style", "-")), F3, WID),
                    fill=(160, 160, 165), font=F3)
        if n:
            dr.text((cx + 2, y + 24), fit(
                dr, "beat err %.0e | seat %.4f mm | rein %.2f | R elbow %.0f-%.0f | ext %.2f"
                % (n["beat_max_err"], n["seat_err_max_mm"], n["rein_elbow_max"],
                   n["right_elbow_min"], n["right_elbow_max"], n["ext_max"]), F3, WID),
                fill=(150, 190, 150), font=F3)
        elif tag.startswith("RIDE"):
            r = V["ride"]
            dr.text((cx + 2, y), fit(dr, "%s -- your lance wind-back HELD over a whole "
                                         "horse WalkSlow cycle" % r["rider"], F3, WID),
                    fill=(205, 205, 200), font=F3)
            dr.text((cx + 2, y + 12), fit(dr, "no retime: 48 frames = the gait's own "
                                              "48-frame cycle", F3, WID),
                    fill=(160, 160, 165), font=F3)
            dr.text((cx + 2, y + 24), fit(
                dr, "arm vs your wind-back %.0e | seat %.4f mm | rein %.2f | back rides %.0f mm"
                % (r["weapon_arm_vs_his_windback_max"], r["seat_err_max_mm"],
                   r["rein_elbow_max"], r["horse_back_travel_mm"]), F3, WID),
                fill=(150, 190, 150), font=F3)
    sheet.save(os.path.join(FRM, "g_%03d.png" % f))
print("[grid]", FRM, W, H)

if os.path.exists(OUT):
    os.remove(OUT)
cmd = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "4", "-framerate", "30",
       "-i", os.path.join(FRM, "g_%03d.png"), "-an",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", OUT]
print(" ".join(cmd))
subprocess.check_call(cmd)
print("[mp4]", OUT, os.path.getsize(OUT))
shutil.rmtree(FRM, ignore_errors=True)
for n in os.listdir(TMP):
    if n.endswith(".png"):
        os.remove(os.path.join(TMP, n))
print("[cleaned] png sequences removed from", TMP)
