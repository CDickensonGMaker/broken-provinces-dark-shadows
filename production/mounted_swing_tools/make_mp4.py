import json, os, subprocess, shutil, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_mounted_swing")
MAN = json.load(open(os.path.join(TMP, "manifest.json")))
OUT = os.path.join(ROOT, r"production\mounted_attack_review.mp4")
FRM = os.path.join(TMP, "grid")
os.makedirs(FRM, exist_ok=True)
V = json.load(open(os.path.join(ROOT, r"production\mounted_attack_verify.json")))
NUM = {r["tag"]: r for r in V["rows"]}

CW, CH = MAN["cell"]
ORDER, CAP, NF = MAN["order"], MAN["caption"], MAN["nf"]
COLS, PAD, LAB, CAPH, HEAD = 4, 6, 17, 30, 36
ROWS = (len(ORDER) + COLS - 1) // COLS
W = PAD + COLS * (CW + PAD)
H = HEAD + ROWS * (LAB + CH + CAPH + PAD)


def font(sz):
    for n in ("arialbd.ttf", "arial.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(n, sz)
        except Exception:
            pass
    return ImageFont.load_default()


F1, F2, F3 = font(15), font(12), font(11)

for f in range(1, NF + 1):
    sheet = Image.new("RGB", (W, H), (26, 27, 31))
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, 5), "MOUNTED ATTACK SWINGS -- side on, weapon side.  Lower body + rein "
                      "arm are YOUR locked riding pose; torso and weapon arm are the HEMA mocap.",
            fill=(255, 226, 150), font=F1)
    dr.text((W - 150, 5), "frame %02d / %d" % (f, NF), fill=(150, 200, 255), font=F1)
    for i, tag in enumerate(ORDER):
        cx = PAD + (i % COLS) * (CW + PAD)
        cy = HEAD + (i // COLS) * (LAB + CH + CAPH + PAD)
        static = tag == "archer" or "charge" in tag
        dr.text((cx + 2, cy + 1), tag,
                fill=(170, 170, 175) if static else (255, 226, 150), font=F1)
        im = Image.open(os.path.join(TMP, "%s_%03d.png" % (tag, f))).convert("RGBA")
        bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
        sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (cx, cy + LAB))
        y = cy + LAB + CH + 2
        n = NUM.get(tag)
        cap = CAP.get(tag, "")
        if n and n["licence"]:
            cap += "  + limb licence %+.0f/%+.0f deg" % tuple(n["licence"])
        dr.text((cx + 2, y), cap, fill=(200, 200, 195), font=F2)
        if n:
            dr.text((cx + 2, y + 13),
                    "seat %.4f mm | rein elbow %.2f | R elbow %.0f-%.0f | ext %.2f"
                    % (n["seat_err_max_mm"], n["rein_elbow_max"], n["right_elbow_min"],
                       n["right_elbow_max"], n["ext_max"]),
                    fill=(150, 190, 150), font=F3)
        else:
            dr.text((cx + 2, y + 13), "not touched by this pass", fill=(150, 150, 155), font=F3)
    sheet.save(os.path.join(FRM, "g_%03d.png" % f))
print("[grid]", FRM, W, H)

if os.path.exists(OUT):
    os.remove(OUT)
cmd = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "4", "-framerate", "24",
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
