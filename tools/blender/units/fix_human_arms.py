"""BP human spearman - the forearms and hands are ONE FLAT ORANGE TEXEL.

MEASURED: 70 of 262 body polys carry a degenerate UV - every loop sits on the single point
(0.0542, 0.2521), which is sheet px (66, 613), colour (149, 95, 58).  The polys are the
forearms, the whole hand and finger set, one upper-arm poly and 8 neck polys.  That texel is
also 26% brighter and more orange than the face cell's skin (118, 81, 51), so the arms break
the TONE-MATCH LAW as well as being featureless.  The orc, skeleton and lizard builds already
carry real islands (or_bruiser_body: 0 degenerate polys) - this is the last figure with it.

FIX (the sheet dictates nothing; 99.6% of this sheet is unused so no existing cell moves):
  STEP 1 is `paint_human_arm_islands.py` (PIL) - it paints a shaded forearm+hand cylinder
  strip and a neck patch into free space, toned from the FACE CELL.  Run it first.
  STEP 2 is this script: give the 70 polys real cylindrical islands.  The arm cylinder is
  about the X axis (the figure is in T-pose), u = angle around the limb with u=0.5 on the
  TOP of the forearm, v = distance along the limb with the fingertips at v=0.  The neck is
  a cylinder about Z.

Idempotent: the UV assignment is computed from vertex positions, so re-running converges.

Run:  python tools/blender/units/paint_human_arm_islands.py
      blender -b --factory-startup --python tools/blender/units/fix_human_arms.py
"""
import bpy, os
import numpy as np
from collections import Counter

BLEND = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\human_empire\human_empire_units.blend"
SHEET = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units\human_units_sheet.png"
OB = "he_spearman_body"
W, H = 1228, 819
FACE_PX = (49, 591, 76, 622)             # the face cell this unit actually samples

# free space, verified unused: the unit's whole UV footprint is 0.38% of the sheet and the
# entire row band y 623..818 is untouched by any island.
ARM_PX  = (40.0, 700.0, 136.0, 744.0)    # forearm + hand cylinder strip
NECK_PX = (150.0, 700.0, 182.0, 724.0)
INSET   = 1.0


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    ob = bpy.data.objects[OB]
    me = ob.data
    uvl = me.uv_layers.active.data
    co = np.array([v.co[:] for v in me.vertices])
    vgname = {g.index: g.name for g in ob.vertex_groups}

    img = None
    for n in me.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            img = n.image
    assert img and img.size[0] == W and img.size[1] == H, "unexpected sheet"
    # STEP 1 (paint_human_arm_islands.py) wrote the islands to disk; pick them up.
    img.filepath = SHEET
    img.source = 'FILE'
    img.reload()
    img.pack()
    print(f"[sheet] reloaded + packed {os.path.getsize(SHEET)/1024:.0f} KB")

    # ---- 3. classify the degenerate polys ----------------------------------------------
    # Selector: a poly is ours if it is still degenerate (first run) OR already sits inside
    # one of our painted rects (re-run).  Selecting on degeneracy alone is not idempotent -
    # after one pass there are none left and the script silently does nothing.
    def mine(p):
        us = [uvl[li].uv for li in p.loop_indices]
        if (max(u.x for u in us) - min(u.x for u in us) < 1e-4 and
                max(u.y for u in us) - min(u.y for u in us) < 1e-4):
            return True
        for rect in (ARM_PX, NECK_PX):
            x0, y0, x1, y1 = rect
            if all(x0 - 1 <= u.x * W <= x1 + 1 and y0 - 1 <= (1 - u.y) * H <= y1 + 1 for u in us):
                return True
        return False

    groups = {}
    for p in me.polygons:
        if not mine(p):
            continue
        c = Counter()
        for i in p.vertices:
            for g in me.vertices[i].groups:
                c[vgname[g.group]] += g.weight
        dom = c.most_common(1)[0][0]
        if "ForeArm" in dom or "Hand" in dom or dom.endswith("Arm"):
            groups.setdefault("ARM", []).append(p)
        else:
            groups.setdefault("NECK", []).append(p)
    print("[polys]", {k: len(v) for k, v in groups.items()})
    assert len(groups.get("ARM", [])) >= 50, "arm classification found too few polys"

    # ---- 4. cylindrical islands --------------------------------------------------------
    armv = np.array([co[i] for p in groups["ARM"] for i in p.vertices])
    XI, XO = np.abs(armv[:, 0]).min(), np.abs(armv[:, 0]).max()      # elbow .. fingertip
    YC, ZC = armv[:, 1].mean(), armv[:, 2].mean()
    print(f"[arm] |x| {XI:.4f}..{XO:.4f}  axis y={YC:.4f} z={ZC:.4f}")
    neckv = np.array([co[i] for p in groups["NECK"] for i in p.vertices])
    ZI, ZO = neckv[:, 2].min(), neckv[:, 2].max()
    NY, NX = neckv[:, 1].mean(), neckv[:, 0].mean()

    def to_uv(rect, u, v):
        x0, y0, x1, y1 = rect
        x0 += INSET; y0 += INSET; x1 -= INSET; y1 -= INSET
        return ((x0 + np.clip(u, 0, 1) * (x1 - x0)) / W,
                1.0 - (y1 - np.clip(v, 0, 1) * (y1 - y0)) / H)

    for p in groups["ARM"]:
        side = 1.0 if np.mean([co[i][0] for i in p.vertices]) >= 0 else -1.0
        raw = []
        for li in p.loop_indices:
            q = co[me.loops[li].vertex_index]
            # u=0.5 on the TOP of the limb: measure the angle from +Z
            ang = np.arctan2(side * (q[1] - YC), q[2] - ZC)
            raw.append((ang / (2 * np.pi)) % 1.0)
        if max(raw) - min(raw) > 0.5:                       # cylinder seam
            raw = [r + 1.0 if r < 0.5 else r for r in raw]
            m = min(raw); raw = [r - np.floor(m) for r in raw]
        for li, u in zip(p.loop_indices, raw):
            q = co[me.loops[li].vertex_index]
            v = 1.0 - (abs(q[0]) - XI) / max(XO - XI, 1e-6)   # fingertip -> v=0
            uvl[li].uv = to_uv(ARM_PX, u % 1.0, v)

    for p in groups["NECK"]:
        raw = []
        for li in p.loop_indices:
            q = co[me.loops[li].vertex_index]
            ang = np.arctan2(q[0] - NX, -(q[1] - NY))
            raw.append((ang / (2 * np.pi) + 0.5) % 1.0)
        if max(raw) - min(raw) > 0.5:
            raw = [r + 1.0 if r < 0.5 else r for r in raw]
            m = min(raw); raw = [r - np.floor(m) for r in raw]
        for li, u in zip(p.loop_indices, raw):
            q = co[me.loops[li].vertex_index]
            v = (q[2] - ZI) / max(ZO - ZI, 1e-6)
            uvl[li].uv = to_uv(NECK_PX, u % 1.0, v)
    me.update()

    # ---- 5. gates ----------------------------------------------------------------------
    deg = 0
    for p in me.polygons:
        us = [uvl[li].uv for li in p.loop_indices]
        if (max(u.x for u in us) - min(u.x for u in us) < 1e-4 and
                max(u.y for u in us) - min(u.y for u in us) < 1e-4):
            deg += 1
    A = np.array([l.uv[:] for l in me.uv_layers.active.data])
    print(f"[gate] degenerate-UV polys: 70 -> {deg}")
    print(f"[gate] unique UV coords {len(set(map(tuple, np.round(A,6))))}")
    assert deg == 0, f"{deg} degenerate polys remain"
    assert A.min() >= 0 and A.max() <= 1
    # every re-mapped loop must land inside one of the two painted rects
    for rect, polys in ((ARM_PX, groups["ARM"]), (NECK_PX, groups["NECK"])):
        x0, y0, x1, y1 = rect
        for p in polys:
            for li in p.loop_indices:
                u, v = uvl[li].uv
                sx, sy = u * W, (1 - v) * H
                assert x0 - 0.01 <= sx <= x1 + 0.01 and y0 - 0.01 <= sy <= y1 + 0.01, \
                    f"loop landed outside its island: ({sx:.1f},{sy:.1f}) not in {rect}"
    print("[gate] every re-mapped loop is inside its painted island rect")

    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(compress=True)
    b1 = BLEND + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print("saved", BLEND)


main()
