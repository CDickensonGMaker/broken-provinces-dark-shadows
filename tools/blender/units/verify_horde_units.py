"""CLEAN-ROOM structural verification of the two horde units.  Read-only.

    blender -b --factory-startup --python verify_horde_units.py

Re-opens the blends that were SAVED and re-derives every claim from disk.  It is
deliberately NOT a second copy of `run_gates` -- it checks the four things
`run_gates` structurally cannot:

1. **The armour TONE.**  `run_gates` measures the BODY's texels and nothing else,
   so an armour material could be any value at all and every gate would still be
   green.  The library ships `arm_crude_iron` at sRGB L 153.9 against an orc body
   of 111.9: brighter than the man wearing it, the "white slab stuck to a chest"
   defect.  Targets are absolute and live in the config.

2. **The HEAD FIT.**  Nothing anywhere measures a helm against the head it sits
   on.  The library builds race helms deliberately oversized and Caleb has already
   ruled once that they swallow the head.  Re-measured here against his own
   approved kettle hat, from the human blend, every run.

3. **The GRIP.**  `grip_law.verify_objects` only knows weapons that are in
   `WEAPON_GRIPS_MANIFEST.json`, which is written from the HUMAN blend and holds
   no horde weapon -- so it iterates an empty set and passes vacuously.  Here the
   object's `matrix_basis` is compared to the config's recorded rung-2 grip.

4. **The BODY IS UNTOUCHED.**  fingerprint / vhash / uvhash against the values
   recorded in the config, so "arming a man moved a vertex" is caught by the
   VALIDATION stage as well as by the build stage.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402
import arm_horde as A                                         # noqa: E402
import redesign_race_helms as RH                              # noqa: E402
import palm_frame as PF                                       # noqa: E402
import rematch_race_grips as RM                               # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
HUMAN = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

#: the palm-frame agreement tolerance, taken from `gate_palm_grips.py` so the two
#: instruments cannot drift apart.  It is an AGREEMENT WITH HIS PLACEMENT, not a
#: distance ceiling: the old 25 mm ceiling could not tell a rear-hand spear thrust
#: from a floating weapon, and it convicted a grip Caleb had just approved.
PALM_TOL_MM = 5.0
#: and the residual DIRECTION tolerance, in degrees -- see `palm_residual` for why
#: it is a direction and not a length.
RESID_TOL_DEG = 5.0

UNITS = [("4_orc_bruiser.json", "or_bruiser_choppa"),
         ("34_goblin_spearman.json", "gb_spearman_spear")]


def palm_residual(w, palm_c, F):
    """(residual vector IN THE PALM FRAME, axial station f).

    The residual is the perpendicular offset from the weapon's own long axis to
    the palm centroid: WHICH SIDE OF THE FIST the haft lies on, and how far.
    Rotated into the palm frame it is directly comparable with the master's
    recorded `resid_palm`.

    ITS DIRECTION IS THE INVARIANT, NOT ITS LENGTH, and that is not a hedge.
    `palm_frame.transfer` says so in its own comment and solves for it: "the
    direction is his and the magnitude is SOLVED to reproduce his
    palm-to-SURFACE distance", because a haft's own thickness does not scale
    with a hand -- scaling the length instead put the choppa 18.07 mm off the
    orc's palm against his 7.98.  A gate comparing LENGTHS would therefore
    convict the very transfer that fixed the grip: measured, it read 6.37 mm on
    the orc and 14.91 on the goblin against placements that reproduce his
    stand-off to four decimal places."""
    f, resid_world = PF.station(w, palm_c)
    return F.transposed() @ resid_world, f


def main():
    with open(RM.MASTER) as fh:
        master = json.load(fh)
    bpy.ops.wm.open_mainfile(filepath=HUMAN)
    bench = A.helm_benchmark()

    rows = []

    def chk(name, passed, val):
        rows.append((bool(passed), name, str(val)))

    for cfgname, weapon in UNITS:
        cfg = L.load_config(os.path.join(CFG_DIR, cfgname))
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
        n = cfg["name"]
        print(f"\n=== {n}  ({cfg['blend']})  read from disk")
        body = bpy.data.objects[cfg["body"]]
        arm = bpy.data.objects[cfg["armature"]]

        h = cfg.get("hashes") or {}
        fp, v, uv = L.fingerprint(body), L.vhash(body), L.uvhash(body)
        chk(f"{n}: fingerprint 263/262/958/34", fp == L.FINGERPRINT, fp)
        if h:
            chk(f"{n}: vhash unchanged since the body was signed",
                v == h.get("vhash"), f"{v} vs recorded {h.get('vhash')}")
            chk(f"{n}: uvhash unchanged since the body was signed",
                uv == h.get("uvhash"), f"{uv} vs recorded {h.get('uvhash')}")
        else:
            chk(f"{n}: config records vhash/uvhash", False,
                f"MISSING -- measured {v}/{uv}")

        # ---- 1. tone ------------------------------------------------------- #
        tone = {k: t for k, t in (cfg.get("armour_tone") or {}).items()
                if isinstance(t, (int, float))}
        seen = set()
        for m in sorted(bpy.data.materials, key=lambda m: m.name):
            if not m.name.startswith("arm_"):
                continue
            seen.add(m.name)
            bsdf = next((x for x in m.node_tree.nodes
                         if x.type == 'BSDF_PRINCIPLED'), None)
            lum = A.srgb_lum(list(bsdf.inputs["Base Color"].default_value[:3]))
            vp = A.srgb_lum(list(m.diffuse_color[:3]))
            chk(f"{n}: {m.name} sRGB L == {tone.get(m.name, '??')}",
                m.name in tone and abs(lum - tone[m.name]) < 0.6, f"{lum:.1f}")
            # Workbench TEXTURE shading reads the VIEWPORT colour for an untextured
            # slot, so a node tree and a viewport colour that disagree means every
            # review render shows a value the shipped material does not have.
            chk(f"{n}: {m.name} viewport colour agrees with the node tree",
                abs(vp - lum) < 0.6, f"viewport {vp:.1f} vs node {lum:.1f}")
        chk(f"{n}: every config tone target is on the figure",
            set(tone) == seen, f"config {sorted(tone)} vs blend {sorted(seen)}")

        # ---- 2. head fit --------------------------------------------------- #
        #
        # THE RIM RULE IS NOT ONE NUMBER, and this gate used to say it was.
        # Caleb's approved kettle seats its rim at 47.5 % of head height -- which
        # is 18 mm BELOW his own painted eye row.  It reads because a BRIM flares
        # away from the face.  Dropping that same 47.5 % onto a brimless shell
        # buries the eyes, so a `browbox` piece is seated above the wearer's own
        # measured eye run instead, and BOTH are then judged by the instrument
        # that actually answers the question: can a camera see the eyes.
        # (2026-08-24, with the three redesigned race helmets.)
        hlo, hhi = A.part_bbox(body, "mixamorig:Head")
        hh = hhi.z - hlo.z
        head_fit = cfg.get("armour_head_fit") or {}
        head_pieces = []
        for name, rec in L.armour_pieces(cfg):
            if rec["bone"] != "mixamorig:Head":
                continue
            head_pieces.append(bpy.data.objects[name])
            o = bpy.data.objects[name]
            mode = head_fit.get(rec["piece"], "flatten")
            lo, hi = A.world_bbox(o)
            rim = (lo.z - hlo.z) / hh
            crown = (hi.z - hhi.z) * 1000.0
            if mode == "browbox":
                eb, ed, et = RH.eye_band(RH.face_profile(body), hlo.z, hhi.z)
                chk(f"{n}: {name} [browbox] rim clears the painted eye row "
                    f"(top {et:.4f})", lo.z >= et + 0.006,
                    f"rim {lo.z:.4f} ({rim*100:.0f}% up the head)")
                chk(f"{n}: {name} [browbox] is no taller than his kettle hat",
                    (hi.z - lo.z) / hh <= bench["h"] + 0.05,
                    f"{(hi.z-lo.z)/hh:.3f}x (his kettle {bench['h']:.3f}x)")
            else:
                chk(f"{n}: {name} rim at the brow "
                    f"({bench['rim_frac']*100:.0f}% up the head)",
                    abs(rim - bench["rim_frac"]) < 0.03, f"{rim*100:.0f}%")
                chk(f"{n}: {name} crown clears the skull by "
                    f"{bench['crown_mm']:.0f} mm",
                    abs(crown - bench["crown_mm"]) < 4.0, f"{crown:+.0f} mm")
                chk(f"{n}: {name} is not taller than the head it sits on",
                    (hi.z - lo.z) / hh <= bench["h"] + 0.05,
                    f"{(hi.z-lo.z)/hh:.3f}x (his kettle hat {bench['h']:.3f}x)")
        # Extra objects this unit's config says are owned by the helm rebuild.
        for nm in (cfg.get("helm_rebuild") or {}).get("objects", []):
            o = bpy.data.objects.get(nm)
            chk(f"{n}: {nm} exists and is bone-parented to the head",
                o is not None and o.parent_type == 'BONE'
                and o.parent_bone == "mixamorig:Head",
                (o.parent_bone if o else "MISSING"))
        if head_pieces:
            fo = bpy.data.objects.get(f"{cfg['armour']['prefix']}_face")
            blockers = head_pieces + [x for x in
                                      [bpy.data.objects.get(e)
                                       for e in cfg.get("extra_meshes", [])]
                                      if x is not None and x is not fo
                                      and x.name.endswith("tusks")]
            ev = RH.eye_visibility(body, fo, blockers)
            chk(f"{n}: a camera can see the painted eye row "
                f"(NO HELM MAY BURY A FACE)", ev["pct"] >= 90.0,
                f"{ev['pct']:.1f}% of {ev['total']} rays, eye row "
                f"{ev['eye_band'][0]:.4f}..{ev['eye_band'][2]:.4f}")

        # ---- 3. grip ------------------------------------------------------- #
        w = bpy.data.objects[weapon]
        for key in ("grip", "grip_shoulder"):
            rec = (cfg.get(key) or {}).get(weapon)
            if not rec:
                continue
            b = w.matrix_basis
            dl = (b.translation - Vector(rec["loc"])).length * 1000.0
            q, eq = b.to_quaternion(), Quaternion(rec["quat"])
            s = -1.0 if q.dot(eq) < 0 else 1.0
            dd = math.degrees(2.0 * math.asin(min(1.0, (q - eq * s).magnitude * 0.5)))
            shipped = (cfg.get("ships_on") or "grip") == key
            if shipped:
                chk(f"{n}: {weapon} sits on its recorded `{key}`",
                    dl < 0.02 and dd < 0.02 and w.parent_bone == rec["bone"],
                    f"{dl:.4f} mm / {dd:.4f} deg on {w.parent_bone}")
            else:
                print(f"  [note] `{key}` is recorded for the state machine and is "
                      f"NOT the shipped hold ({dl:.1f} mm / {dd:.1f} deg away)")
        # ---- 3b. IN-FIST, MEASURED FROM THE PALM --------------------------- #
        #
        # RE-POINTED 2026-08-24 BY CALEB'S PALM RULING.  This row used to be
        #     A.surface_to_fist(...)  <=  A.FIST_TOL_MM (25 mm)
        # which measures from the hand BONE's midpoint -- and that is precisely
        # the datum his 8/24 ruling rejected ("i feel like the weapons arent in
        # the same spots as i had orignally placed in the humans hands").  On the
        # orc the bone sits 50.48 mm from the hand-mesh centroid against the
        # human's 23.93, so the choppa reads 42.60 mm from the BONE while sitting
        # 7.98 mm off the PALM -- 7.98 being, to four decimals, his own scaled
        # stand-off.  The old row therefore FAILED a placement he had just
        # approved, and `production/blender_notes.md` already flagged it as "not
        # this work: the gate is what is stale".  This is that fix.
        #
        # The standard is HIS HAND, read from PALM_GRIPS_MASTER.json, scaled by
        # the rig's own object scale -- not a fixed millimetre ceiling.  A ceiling
        # cannot tell a spear butt held past the cap from a floating weapon; an
        # agreement-with-his-placement can, because his placement contains the
        # answer.  The BONE number is still printed beside it, because it is the
        # instrument every earlier report used and a reader has to be able to
        # reconcile the two.
        spec = RM.RACE.get(weapon)
        chk(f"{n}: {weapon} has a palm-frame reference", spec is not None,
            spec["ref"] if spec else "NOT IN rematch_race_grips.RACE")
        if spec:
            _arm, _body, palm_c, palm_F, diag, _chest = RM.figure(spec)
            ref = master["masters"].get(spec["ref"]) or master["derived"][spec["ref"]]
            scale = arm.scale[0] / ref["arm_scale"][0]
            palm_mm = PF.surface_mm(w, palm_c)
            bone_mm = PF.surface_mm(w, Vector(diag["bone_mid"]))
            want = ref["palm_to_surface_mm"] * scale
            resid, f_along = palm_residual(w, palm_c, palm_F)
            his_resid = Vector(ref["axes_in_palm"]["resid_palm"])
            resid_deg = math.degrees(math.acos(max(-1.0, min(1.0,
                resid.normalized().dot(his_resid.normalized())))))
            print(f"  [datum] {weapon}: palm->surface {palm_mm:.2f} mm vs his "
                  f"{want:.2f} | palm-frame residual {resid_deg:.2f} deg off his "
                  f"({resid.length*1000:.2f} mm vs his {his_resid.length*1000:.2f}"
                  f" -- the LENGTH is solved, not transferred) | "
                  f"station f {f_along:+.5f} vs his {ref['axes_in_palm']['f']:+.5f} "
                  f"(ref {spec['ref']}, {ref['master_unit']} `{ref['hold']}`, "
                  f"rig scale {scale:.4f})   [diagnostic only] "
                  f"bone_mid->surface {bone_mm:.2f} mm, bone_mid->palm_centroid "
                  f"{diag['bone_mid_to_centroid_mm']:.2f} mm")
            chk(f"{n}: {weapon} sits AT the palm, within {PALM_TOL_MM:.0f} mm of "
                f"HIS stand-off (not the hand bone)",
                abs(palm_mm - want) <= PALM_TOL_MM,
                f"{palm_mm:.2f} mm vs his {want:.2f} mm "
                f"(bone datum reads {bone_mm:.2f} mm and is NOT the standard)")
            # THE SECOND HALF, AND IT IS NOT DECORATION.  A nearest-surface
            # distance is NOT monotone in displacement on a weapon that is not a
            # rod: `prove_palm_fist_gate.py` swept the choppa off the orc's palm
            # along the palm normal and the stand-off went 7.98 -> 0.40 -> 4.52 mm
            # as the BLADE came round past the palm behind the haft, so three of
            # the swept floats read as perfectly correct stand-offs.  The
            # palm-frame RESIDUAL DIRECTION -- which side of the fist the haft
            # lies on -- rotates monotonically under that same sweep and cannot
            # alias.  Both rows together are the grip; either one alone is not.
            chk(f"{n}: {weapon} lies on the SAME SIDE of his fist (palm-frame "
                f"residual direction within {RESID_TOL_DEG:.0f} deg)",
                resid_deg <= RESID_TOL_DEG,
                f"{resid_deg:.2f} deg off his, station f {f_along:+.5f} vs "
                f"{ref['axes_in_palm']['f']:+.5f}")

        # ---- 4. shipping hygiene ------------------------------------------- #
        chk(f"{n}: nothing selected in the shipped file",
            not [o.name for o in bpy.data.objects if o.select_get()],
            [o.name for o in bpy.data.objects if o.select_get()] or "none")
        over = [(i.name, i.packed_file.size) for i in bpy.data.images
                if i.packed_file and i.packed_file.size > L.TEXTURE_BUDGET_BYTES]
        chk(f"{n}: no packed image over 1 MB (texture budget law)", not over, over or "none")
        chk(f"{n}: no .00x name collisions",
            not [o.name for o in bpy.data.objects
                 if o.name[-4:-3] == "." and o.name[-3:].isdigit()], "none")
        tot = sum(sum(len(p.vertices) - 2 for p in bpy.data.objects[x].data.polygons)
                  for x in ({cfg["body"]} | set(cfg.get("extra_meshes", []))
                            | {g["name"] for g in cfg.get("gear_import", [])}
                            | {a for a, _ in L.armour_pieces(cfg)})
                  if x in bpy.data.objects)
        chk(f"{n}: whole man inside the roster tri register 434-903", 434 <= tot <= 903, tot)

    print()
    for passed, name, val in rows:
        print(f"  [{'PASS' if passed else 'FAIL'}] {name:62s} {val}")
    ok = all(r[0] for r in rows)
    print(f"\nHORDE UNIT VERIFY: {'PASS' if ok else 'FAIL'} "
          f"({sum(1 for r in rows if r[0])}/{len(rows)} checks)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
