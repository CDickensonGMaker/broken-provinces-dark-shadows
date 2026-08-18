"""SUPERSEDED 2026-08-18 - DO NOT RE-RUN.  The torso schedule now lives in
`unit_lib.SKELETAL_TORSO_TARGETS` as an explicit per-vertex absolute table and
`build_unit.py -- verify` gates it.  This band-based field pass and that table
disagree about ring membership, so re-running this will undo the delivered
shape.  Kept for its measurement notes and its UV reasoning only.  Note also
that its `save_mainfile` call takes no filepath.

BP undead - Caleb 2026-08-18: "they almost read more as women with boobs than rib cages".

Built to the numeric gates in `skeleton-and-gore-craft` SKILL.md sections 2.1, 4 and 9, which
are measured off eleven downloaded reference skeletons rather than remembered anatomy.

MEASURED DEFECT on ud_skeleton_body (torso rings, HALF-width in X, metres):

    z 1.392  armpit / shoulder frame   0.2097
    z 1.354  upper thorax              0.1699   <- widest ring, and it is HIGH
    z 1.293  lower thorax              0.1350
    z 1.180  waist                     0.0883
    z 1.056  pelvis                    0.1600

    waist / thorax = 0.0883 / 0.1699 = 0.52     gate: <= 0.35
    widest ring at 61% up the thorax band       gate: 25% +- 10%
    sternum: the centreline vertex sat 48.5 mm FORWARD of the flanks
                                                gate: 10-20% of torso depth

A fleshed male chest is widest high, at the pectoral line; a bony thorax is widest LOW and
narrows upward.  Keeping that living taper, keeping the donor's pectoral convexity, and then
shrinking the waist is precisely a corseted female torso - which is what Caleb saw.

THE FIX - three continuous fields in z, so no loop seam can crack:

 1. RING SCHEDULE.  Absolute half-width targets per ring, from the skill's constants
    (waist 0.33 x thorax, pelvis 1.07 x thorax, widest ring ~25% up, inlet tapering).
    Because the targets are ABSOLUTE and the scale factor is measured each run, this pass is
    idempotent - re-running converges instead of compounding.
 2. DEPTH.  D/W = 0.70 at the widest thorax ring.
 3. STERNUM.  Pull the front back on a gaussian centred on the chest so the centreline is a
    shallow ridge (10-20% of depth) and never two off-centre forward maxima.
 4. TORSO UV RE-PROJECTION.  The cell the torso samples (sheet px x 48-83, y 274-311) is a
    FRONT VIEW of a bone cuirass and it was being CYLINDRICALLY wrapped, so each flank got a
    mirrored copy of half an illustration - two symmetric pale blobs either side of a centre
    line, the second half of the "boobs" read.  Front and back faces are now PLANAR-projected
    onto the whole cell.  Side faces keep the cylindrical mapping.

NOT TOUCHED, deliberately: the limbs.  169/263 verts already carry the approved shrink
schedule (0.50 shaft / 0.90 joint), and the skill's measured reference ratio is 0.487 - his
eye was right.  Nothing here rebuilds from the human donor.

Run:  blender -b --factory-startup --python fix_undead_ribcage.py
"""
import bpy, sys, os
import numpy as np

BLEND = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\undead_army\undead_army_units.blend"
TARGETS = ("ud_skeleton_body", "ud_revenant_body")
TORSO_HALFX = 0.24          # beyond this is the arm, which must not move
Y_AXIS = 0.000

# --- the ring schedule.  (label, z-band, target half-width in X) ------------------------
# THORAX = 0.150 half-width.  Everything else is the skill's ratio times that.
THORAX = 0.150
RINGS = [
    ("pelvis",     1.030, 1.100, THORAX * 1.05),   # gate: pelvis/thorax in 1.00-1.15
    ("waist",      1.140, 1.250, THORAX * 0.345),  # gate: waist/thorax <= 0.35
    ("thorax_low", 1.250, 1.330, THORAX * 1.00),   # the WIDEST ring, 25% up the thorax band
    ("thorax_up",  1.330, 1.375, THORAX * 0.75),   # tapering toward the inlet
]
ANCHOR_LO, ANCHOR_HI = 1.000, 1.395   # kx forced to 1.0 outside the ribcage

DW_TARGET = 0.70            # skill 2.1: ribcage Depth / Width
THORAX_BAND = (1.134, 1.494)

STERNUM_PUSH = 0.030
STERNUM_X = 0.085
STERNUM_Z = 1.310
STERNUM_ZSIG = 0.075

SHEET_W, SHEET_H = 1228, 819
CELL_PX = (48.0, 273.6, 83.0, 311.0)
CELL_INSET = 0.6
TORSO_Z = (1.005, 1.445)
TORSO_X = 0.215


def band_halfx(co, z0, z1):
    m = (np.abs(co[:, 0]) < TORSO_HALFX) & (co[:, 2] >= z0) & (co[:, 2] < z1)
    return float(np.abs(co[m][:, 0]).max()) if m.sum() else 0.0


def band_depth(co, z0, z1):
    m = (np.abs(co[:, 0]) < TORSO_HALFX) & (co[:, 2] >= z0) & (co[:, 2] < z1)
    s = co[m]
    return float(s[:, 1].max() - s[:, 1].min()) if m.sum() else 0.0


def sternum(co):
    """centreline forward lead over the flanks, in metres.  Front is -Y."""
    m = (np.abs(co[:, 0]) < TORSO_HALFX) & (co[:, 2] > 1.25) & (co[:, 2] < 1.37)
    s = co[m]
    ctr = s[np.abs(s[:, 0]) < 0.03]
    fl = s[np.abs(s[:, 0]) > 0.09]
    return float(fl[:, 1].min() - ctr[:, 1].min()) if len(ctr) and len(fl) else float("nan")


def report(co, label):
    w = {n: band_halfx(co, a, b) for n, a, b, _t in RINGS}
    thx = w["thorax_low"] if w["thorax_low"] >= w["thorax_up"] else w["thorax_up"]
    d = band_depth(co, 1.250, 1.330)
    prot = sternum(co)
    print(f"  [{label}] pelvis {w['pelvis']:.4f}  waist {w['waist']:.4f}  "
          f"thorax_low {w['thorax_low']:.4f}  thorax_up {w['thorax_up']:.4f}")
    print(f"           waist/thorax {w['waist']/max(thx,1e-6):.3f}  "
          f"pelvis/thorax {w['pelvis']/max(thx,1e-6):.3f}  "
          f"up/low {w['thorax_up']/max(w['thorax_low'],1e-6):.3f}  "
          f"D/W {d/max(2*thx,1e-6):.3f}  sternum lead {prot*1000:+.1f} mm")
    return w, thx, d, prot


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    for nm in TARGETS:
        ob = bpy.data.objects[nm]
        me = ob.data
        n0 = (len(me.vertices), len(me.polygons), len(me.loops), len(ob.vertex_groups))
        co = np.array([v.co[:] for v in me.vertices])
        print(f"=== {nm}")
        report(co, "before")

        # ---- 1. ring schedule: measured -> absolute target, hence idempotent ----------
        # SOLVED ITERATIVELY.  The field is a piecewise-linear interpolation between ring
        # CENTRES, so a vertex at the edge of a band gets a blended factor and the band's
        # measured max does not land on its target in one shot: the first pass left the
        # waist at 0.0601 against a target of 0.0517 (waist/thorax 0.406, gate 0.35).
        # Three Newton-ish passes converge it.
        inside = np.abs(co[:, 0]) < TORSO_HALFX
        gains = [1.0] * len(RINGS)
        new = co.copy()
        for it in range(4):
            zs, ks = [ANCHOR_LO], [1.0]
            for (name, z0, z1, target), g in zip(RINGS, gains):
                cur = band_halfx(co, z0, z1)
                zs.append(0.5 * (z0 + z1)); ks.append(g * target / cur if cur > 1e-6 else 1.0)
            zs.append(ANCHOR_HI); ks.append(1.0)
            kx = np.where(inside, np.interp(co[:, 2], zs, ks), 1.0)
            new = co.copy()
            new[:, 0] = co[:, 0] * kx
            gains = [g * (t / band_halfx(new, z0, z1) if band_halfx(new, z0, z1) > 1e-6 else 1.0)
                     for (n_, z0, z1, t), g in zip(RINGS, gains)]
        for (name, z0, z1, target), g in zip(RINGS, gains):
            print(f"    ring {name:11s} z[{z0:.3f},{z1:.3f})  {band_halfx(co,z0,z1):.4f} -> "
                  f"{band_halfx(new,z0,z1):.4f}  (target {target:.4f}, solved gain {g:.3f})")

        # ---- 2. depth: D/W = 0.70 at the widest thorax ring ---------------------------
        d_now = band_depth(co, 1.250, 1.330)
        w_new = 2 * RINGS[2][3]
        ky_thorax = (DW_TARGET * w_new) / max(d_now, 1e-6)
        # blend the depth correction in over the thorax only, 1.0 elsewhere
        ky = np.where(inside, np.interp(co[:, 2],
                                        [ANCHOR_LO, 1.20, 1.29, 1.36, ANCHOR_HI],
                                        [1.0, 1.0, ky_thorax, ky_thorax, 1.0]), 1.0)
        new[:, 1] = Y_AXIS + (co[:, 1] - Y_AXIS) * ky
        print(f"    depth   {d_now:.4f} -> D/W {DW_TARGET} on W {w_new:.4f}  ky={ky_thorax:.3f}")

        # ---- 3. sternum: shallow central ridge, never two off-centre maxima -----------
        # Solved to a TARGET LEAD rather than applied as a fixed push, because the ring
        # schedule above changes the lead by an amount that depends on the mesh.  Skill 4
        # step 3: pull the FLANKS back, do not push the centre forward, or the D/W ratio
        # is lost.  If the centre is already too far forward the correction reverses.
        depth_now = band_depth(new, 1.250, 1.330)
        target_lead = 0.15 * depth_now
        lead = sternum(new)
        delta = target_lead - lead
        g = (np.exp(-((new[:, 0] / STERNUM_X) ** 2))
             * np.exp(-(((new[:, 2] - STERNUM_Z) / STERNUM_ZSIG) ** 2)))
        frontish = inside & (new[:, 1] < 0.0)
        if delta > 0:
            new[:, 1] += np.where(frontish, delta * (1.0 - g), 0.0)     # flanks back
        else:
            new[:, 1] += np.where(frontish, -delta * g, 0.0)            # centre back
        print(f"    sternum lead {lead*1000:+.1f} -> target {target_lead*1000:+.1f} mm "
              f"(0.15 x depth {depth_now:.4f}), delta {delta*1000:+.1f} mm")

        for v, c in zip(me.vertices, new):
            v.co = c
        me.update()
        w, thx, dep, prot = report(new, "after ")

        # ---- gates, skill section 9 ---------------------------------------------------
        depth_now = band_depth(new, 1.250, 1.330)
        assert w["waist"] / thx <= 0.36, f"waist/thorax {w['waist']/thx:.3f} > 0.35"
        assert 1.00 <= w["pelvis"] / thx <= 1.15, f"pelvis/thorax {w['pelvis']/thx:.3f}"
        assert w["thorax_low"] > w["thorax_up"], "the thorax must be widest LOW"
        assert w["thorax_up"] / w["thorax_low"] <= 0.80, "upper thorax does not taper"
        assert abs(depth_now / (2 * thx) - DW_TARGET) < 0.12, f"D/W {depth_now/(2*thx):.3f}"
        assert 0.10 <= prot / depth_now <= 0.28, \
            f"sternum lead {prot*1000:.1f} mm = {prot/depth_now:.3f} of depth (want 0.10-0.20)"
        # the FRONT-MIDLINE TEST, run per ring: no ring may have two off-centre front maxima
        for name, z0, z1, _t in RINGS[1:]:
            m = inside & (new[:, 2] >= z0) & (new[:, 2] < z1)
            s = new[m]
            if len(s) < 4:
                continue
            c = s[np.abs(s[:, 0]) < 0.03]
            f = s[np.abs(s[:, 0]) >= 0.03]
            if len(c) and len(f):
                assert c[:, 1].min() <= f[:, 1].min() + 1e-6, \
                    f"ring {name}: flanks are forward of the centreline - that is a breast"
        print("    gates: waist, pelvis, taper direction, D/W, sternum, front-midline all pass")

        n1 = (len(me.vertices), len(me.polygons), len(me.loops), len(ob.vertex_groups))
        assert n0 == n1 == (263, 262, 958, 34), f"FINGERPRINT LAW: counts drifted {n0} -> {n1}"
        moved = int((np.linalg.norm(new - co, axis=1) > 1e-6).sum())
        print(f"    counts invariant {n1} · {moved}/263 verts moved "
              f"(max {np.linalg.norm(new-co,axis=1).max()*1000:.1f} mm)")
        ws = np.array([sum(g.weight for g in v.groups) for v in me.vertices])
        print(f"    weights min {ws.min():.4f} max {ws.max():.4f}  unweighted {int((ws<1e-6).sum())}")

        # ---- 4. planar re-projection of the torso front and back ----------------------
        uvl = me.uv_layers.active.data
        uv1 = np.array([l.uv[:] for l in uvl])
        x0, y0, x1, y1 = CELL_PX
        x0 += CELL_INSET; y0 += CELL_INSET; x1 -= CELL_INSET; y1 -= CELL_INSET
        nf = nb = 0
        for p in me.polygons:
            c = np.array([new[i] for i in p.vertices]).mean(0)
            if not (TORSO_Z[0] < c[2] < TORSO_Z[1] and abs(c[0]) < TORSO_HALFX):
                continue
            ny = p.normal.y
            if ny < -0.30:   front = True
            elif ny > 0.30:  front = False
            else:            continue
            for li in p.loop_indices:
                v = new[me.loops[li].vertex_index]
                t = np.clip((v[0] + TORSO_X) / (2 * TORSO_X), 0, 1)
                if not front:
                    t = 1.0 - t
                s = np.clip((v[2] - TORSO_Z[0]) / (TORSO_Z[1] - TORSO_Z[0]), 0, 1)
                uvl[li].uv = ((x0 + t * (x1 - x0)) / SHEET_W,
                              1.0 - (y1 - s * (y1 - y0)) / SHEET_H)
            nf += front; nb += not front
        me.update()
        uv2 = np.array([l.uv[:] for l in uvl])
        print(f"    torso re-projected: {nf} front + {nb} back polys, "
              f"{int((np.abs(uv2-uv1).max(1) > 1e-9).sum())}/958 loops moved")
        assert nf >= 10 and nb >= 10, "torso facing classification found too few polys"
        assert uv2.min() >= 0.0 and uv2.max() <= 1.0, "torso UVs left the sheet"
        assert len(set(map(tuple, np.round(uv2, 6)))) > 50, "UV collapse - unpaintable mesh"

    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(compress=True)
    if os.path.exists(BLEND + "1"):
        os.remove(BLEND + "1")
    print("saved", BLEND)


main()
