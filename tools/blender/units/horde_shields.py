"""CRUDE WOODEN SHIELDS WITH WAR PAINT -- the horde's, both bodies.

    python horde_shields.py        # print the design table + the tri arithmetic

CALEB'S ORDER (2026-08-24, verbatim)
------------------------------------
    "orcs and goblins dont have any shields im seeing either, they need crude
     wooden sheilds with war paiting on them"

WHAT THIS IS.  A duplicate-and-edit of the armory's `horde/crude_round_shield`
(100 tris) into two race shields, a small painted cell block in each race's OWN
sheet, and a per-rung attachment map.  No procedural geometry: every vertex in
the delivered shields came out of that GLB.

-------------------------------------------------------------------------------
1.  THE DONOR, MEASURED (`armory/exports/horde/crude_round_shield.glb`)
-------------------------------------------------------------------------------
0.804 x 0.115 x 0.804 m, 100 tris / 179 verts, one material `wpn_atlas`, plane
normal on LOCAL Y -- the same convention as Caleb's heater master
(`he_town_shieldmen_shield`, 0.5418 x 0.1126 x 0.6927, thin axis Y), which is
what makes his palm-frame placement transferable at all.  Its 100 tris break down
by MEASUREMENT, not by index:

    front fan     12 tris   polygon normal +Y, y ~  0.000
    back fan      12 tris   polygon normal -Y, y ~ -0.012
    rim band      24 tris   lateral normals, r 0.370..0.432
    rim LIP band  24 tris   a second concentric band, y -0.014..+0.002
    boss cone     16 tris   a closed cone, base ring r 0.080 at y +0.020, apex y +0.070
    grip bar      12 tris   a closed box, r 0.052, y -0.045..-0.015, behind the disc

CUT TO 48 TRIS: front + back + rim band.  The three deletions each have a reason
that is not "to save tris":

  * the BOSS is an iron fitting.  These shields are the horde's OWN make -- boards
    and paint -- and research sec 2.3's horde fence is that their METAL is dwarf
    factory stock they did not make.  A hand-forged boss contradicts the identity.
  * the GRIP BAR sits behind the disc against the forearm.  It is invisible from
    all eight sprite facings and costs 12 tris on every figure that wears one.
  * the LIP band duplicates the rim band's outline at 2 mm offset -- 24 tris that
    at 44 px are the same three pixels as the band beneath them.

Both cone and box are CLOSED sub-shells sitting on the disc, so deleting them
cannot open the shell.  `build_horde_shields.py` asserts that (boundary and
non-manifold edge counts, before and after) and rolls back if it is wrong -- the
drake's self-gating weld pattern, applied to a deletion.

THE ORC GOES ONE STEP FURTHER, TO AN OCTAGON, 32 TRIS.  Four adjacent pairs of
rim vertices are welded on BOTH faces (the drake's `weld_verts` targetmap, with
its bijection and edge-adjacency conditions and its roll-back-if-the-shell-opens
gate), taking front 12 -> 8, back 12 -> 8, rim 24 -> 16.  The result is an
IRREGULAR octagon -- alternating 30 and 60 degree sectors -- and that is not a
compromise, it is the brief: planks nailed up and the corners hacked off.  The
goblin keeps the round 12-gon, because "tidy, matched, complete" is his whole
identity and a turned circle is what says it.

-------------------------------------------------------------------------------
2.  THE TRI REGISTER DECIDED THE ATTACHMENT MAP.  IT WAS NOT A PREFERENCE.
-------------------------------------------------------------------------------
`horde_tier_ladder.RUNG_CEILING` is t1 620 / t2 780 / t3 850 / t4 930 / t5 1000.
Measured headroom BEFORE any shield (with the t2 orc helm counted at its real
104 tris, which `horde_tier_ladder.__main__` prints as 0):

    orc   t1a +62 t1b +53 | t2a +81 t2b +48 t2c +69 | t3a +44 (SIGNED)
          t3b +16 t3c +10 | t4a +22 t4b +12 t4c +16 | t5a +22 t5b +56 t5c +62
    gob   t1a +42 t1b +27 | t2a +108 t2b +85 t2c +104 | t3a +127 t3b +137 t3c +133
          t4a +75 (SIGNED) t4b +95 t4c +97 | t5a +114 t5b +114 t5c +137

That table, not taste, is why the orc shield is an octagon: at 48 tris it could
not go on the signed orc bruiser -- short by 4 -- and a 4-tri miss on the one
figure Caleb actually looks at is not a result worth accepting.  At 32 it lands
with 12 to spare.  What it still cannot reach is orc t3b..t5a, which run 10 to 22
tris of headroom, and that turns the constraint into the language:

    THE SHIELD IS THE POOR ORC'S ARMOUR.  He makes boards because the crate has
    not arrived.  As the dwarf harness accumulates -- t3b upward -- the plate
    replaces the boards, and at 44 px a big disc leaves the outline as a chest
    slab arrives.  That is a real silhouette step, not a substitution.

t5b (+56) and t5c (+62) would physically take a 32-tri shield.  They are left off
DELIBERATELY so the statement stays monotone: a shield that reappears on a
warboss says nothing.  That one is a design call and it is stated, not buried.

The goblin inverts it, exactly as research sec 2.3 says he must: professional,
complete, matched, so he carries his shield at EVERY equipped rung.  Only the two
bare Delver rungs go without -- and they could not take one anyway (+42, +27
against 48).  t1 is bare-headed and bare-handed on both bodies by the ladder's
own rule.

-------------------------------------------------------------------------------
3.  THE TWO SHIELDS -- the fits-inversion, in geometry
-------------------------------------------------------------------------------
                     ORC                          GOBLIN
  outline       IRREGULAR OCTAGON, 32 tris   ROUND 12-GON, 48 tris
  diameter      0.86 m  (donor x1.070)       0.52 m  (donor x0.647)
  rim           BATTERED: per-vertex radial  TIDY: every rim vertex snapped to
                jitter, seeded, biased to    one radius; measured roundness is
                the upper-left quadrant      the gate (max |r - r_mean|)
  rim surface   raw board end, wood tone     WICKER, its own painted cell,
                                             L ~ 150 -- research sec 2.3's
                                             "a small dark box with a BRIGHT RIM"
  read at 44px  a big ragged slab            a small tidy disc with a light ring

Sizes are anchored on the wearer, not chosen: Caleb's town shieldman's heater is
0.693 m tall on a 1.72 m man = 0.403 of stature.  The orc stands 1.871 m and his
0.86 m board is 0.460 -- deliberately OVER the human proportion, because "big" is
the brief and an orc holding a human-proportioned shield is not one.  The goblin
stands 1.204 m; 0.52 m is 0.432, i.e. barely over the human's, which reads as
complete kit rather than a toy.

-------------------------------------------------------------------------------
4.  THE WAR PAINT -- 3 variants per race, per his variants law
-------------------------------------------------------------------------------
    "make variants of each type of unit to help add varaible looking units even
     within one type of regiment so its not visually too boring"

Variant `a` / `b` / `c` of a rung get paint 0 / 1 / 2, so three men standing in
one regiment at one tier never show the same shield.  A paint variant is a
SEPARATE MESH DATABLOCK whose vertex positions are asserted bit-identical to the
canonical shield's -- only the UV layer differs (the `tg_body_b/c` precedent).

The palette is the horde's own, taken from research sec 2.3 and nowhere else:

    board       wood register tones, planks, alternating warm/cool, dark seams
    bone-white  L 176   -- the same value `arm_linen_white` already carries
    brass/latten RGB 176,141,62  -- "the only saturated colour on the race"
    oxblood     a dark red, the one blood note, kept below the board mean
    wicker      a woven light tan, L ~ 150, the goblin's bright rim

BANNED and asserted by `check_paint()`: bright red-and-yellow chequer (research
sec 2.4's number-two tell after the spike), and any glyph that covers less than
18 % or more than 55 % of the disc -- under 18 % it is invisible at 44 px, over
55 % it stops being a mark on a board and becomes a painted device, which is a
human/heraldic read this race must not have.

  ORC   -- slapped on, off-centre, one gesture:
    a  HANDPRINT   oxblood, a five-finger slap, off-centre high-left
    b  TWIN SLASH  bone-white, two crude diagonal bars, unequal
    c  RING+SPOT   brass, a broken ring round a filled centre (a crude eye)
  GOBLIN -- drawn, centred, repeated: they are the professionals
    a  RINGS       bone-white, two concentric rings
    b  CHEVRONS    brass, three stacked down-chevrons
    c  CROSS BARS  oxblood, one vertical + one horizontal bar

The orc's marks are asymmetric and the goblin's are centred and repeating; that
is the same joke as the armour, carried into the paint.
"""

#: ---------------------------------------------------------------- geometry --
DONOR_GLB = r"D:\Projects\Asset COllector\armory\exports\horde\crude_round_shield.glb"
DONOR_TRIS = 100
DONOR_DIAMETER = 0.804

RACE = {
    "orc": dict(
        prefix="or_bruiser", blend=r"assets\models\units\horde\horde_units.blend",
        arm="PSXRig_orc", body="or_bruiser_body", mat="hd_units_mat",
        sheet="hd_units_sheet", sheet_png=r"assets\textures\units\hd_units_sheet.png",
        cfg="4_orc_bruiser.json",
        diameter=0.860, stature=1.871, sides=8, tris=32,
        rim="battered", jitter_mm=26.0, jitter_seed=8241, notches=2,
        rim_cell="board_edge",
    ),
    "goblin": dict(
        prefix="gb_spearman", blend=r"assets\models\units\horde\goblin_units.blend",
        arm="PSXRig_goblin", body="gb_spearman_body", mat="gb_units_mat",
        sheet="gb_units_sheet", sheet_png=r"assets\textures\units\gb_units_sheet.png",
        cfg="34_goblin_spearman.json",
        diameter=0.520, stature=1.204, sides=12, tris=48,
        rim="tidy", jitter_mm=0.0, jitter_seed=0, notches=0,
        rim_cell="wicker",
    ),
}

#: The t2 orc helm `or_bruiser_plain_cap`, MEASURED at build 2026-08-24 and
#: recorded in `configs/`.  `horde_tier_ladder.__main__` prints it as 0 with the
#: comment "measured at build", which under-reports every orc t2 rung by 104 tris
#: -- the arithmetic below must not inherit that.
ORC_T2_HELM_TRIS = 104

#: (rung, variant) that CARRY a shield.  Derived in sec 2 from measured headroom.
SHIELD_RUNGS = {
    "orc": [(1, "a"), (1, "b"), (2, "a"), (2, "b"), (2, "c"), (3, "a")],
    "goblin": [(2, "a"), (2, "b"), (2, "c"),
               (3, "a"), (3, "b"), (3, "c"),
               (4, "a"), (4, "b"), (4, "c"),
               (5, "a"), (5, "b"), (5, "c")],
}

#: variant letter -> paint index
PAINT_OF_VARIANT = {"a": 0, "b": 1, "c": 2}

#: -------------------------------------------------------------- the palette --
#: sRGB 0-255.  Every value has a source in research sec 2.3 or an existing
#: material target this project already ships.
PALETTE = {
    "board_lo":    (74, 57, 40),      # shaded plank
    "board_mid":   (103, 80, 55),     # the field; mean L lands ~92
    "board_hi":    (126, 100, 70),    # a plank catching light
    "seam":        (38, 29, 20),      # the gap between boards
    "bone_white":  (182, 176, 160),   # L 176, arm_linen_white's own value
    "brass":       (176, 141, 62),    # research sec 2.3, verbatim
    "oxblood":     (104, 34, 30),
    "bright_iron": (168, 168, 172),   # L 165, arm_bright_iron's own value
    "wicker_lo":   (118, 92, 54),
    "wicker_hi":   (176, 146, 96),
}

#: glyph -> (name, palette key, target area fraction of the disc)
PAINT = {
    "orc": [
        ("handprint",  "oxblood",    0.26),
        ("twin_slash", "bone_white", 0.22),
        ("ring_spot",  "brass",      0.30),
    ],
    "goblin": [
        ("rings",      "bone_white", 0.24),
        ("chevrons",   "brass",      0.27),
        ("cross_bars", "oxblood",    0.23),
    ],
}

GLYPH_AREA_MIN, GLYPH_AREA_MAX = 0.18, 0.55

#: --------------------------------------------------------------- the cells --
#: Rects are (x0, y0, w, h) in IMAGE pixels, top-left origin, in each race's OWN
#: sheet.  They sit in canvas that NOTHING samples today, so no existing UV moves
#: and no `uvhash` changes -- which the refit-only law requires.  Measured free
#: space: `hd_units_sheet` 1228x903 is 99.2 % blank; `gb_units_sheet` 256x128 is
#: 64.8 % blank with the whole y 96..127 band free.
#:
#: FACE CELL SIZE IS SOLVED, NOT CHOSEN -- see `build_horde_shields.py`, which
#: measures each body's own texels-per-metre and reports the shield's against it.
#: orc 56 px / 0.860 m = 65.1 px/m; goblin 30 px / 0.520 m = 57.7 px/m.
CELLS = {
    "orc": dict(
        face=[(300, 812, 56, 56), (364, 812, 56, 56), (428, 812, 56, 56)],
        rim=(300, 876, 56, 8),
        back=(364, 876, 16, 16),
    ),
    "goblin": dict(
        face=[(2, 96, 30, 30), (34, 96, 30, 30), (66, 96, 30, 30)],
        rim=(100, 96, 30, 6),
        back=(100, 106, 12, 12),
    ),
}


def obj_name(race, rung=None, var=None, paint=None):
    """Shield object name.  The SIGNED rung keeps the unsuffixed unit prefix, so
    it is addressed by the same rule `horde_tier_ladder.obj_prefix` uses."""
    p = RACE[race]["prefix"]
    if rung is None:
        return "%s_shield_p%d" % (p, paint)          # the canonical (unattached) master
    import horde_tier_ladder as HL
    return "%s_shield" % HL.obj_prefix(race, rung, var)


def mesh_name(race, paint):
    return "%s_shield_p%d_mesh" % (RACE[race]["prefix"], paint)


def shield_tris(race, rung, var):
    return RACE[race]["tris"] if (rung, var) in SHIELD_RUNGS[race] else 0


def check_paint():
    """The two fences that are checkable rather than judged."""
    rows = []
    for race, entries in PAINT.items():
        for name, colour, area in entries:
            rows.append(("%-6s %-11s area %.2f" % (race, name, area),
                         GLYPH_AREA_MIN <= area <= GLYPH_AREA_MAX,
                         "in [%.2f, %.2f]" % (GLYPH_AREA_MIN, GLYPH_AREA_MAX)))
            r, g, b = PALETTE[colour]
            chequer = (r > 200 and g < 90 and b < 90) or (r > 200 and g > 190 and b < 90)
            rows.append(("%-6s %-11s not chequer red/yellow" % (race, name),
                         not chequer, "rgb %d,%d,%d" % (r, g, b)))
    # the fits-inversion, as an assertion rather than a paragraph
    rows.append(("orc outline is cruder than the goblin's",
                 RACE["orc"]["sides"] < RACE["goblin"]["sides"],
                 "%d sides vs %d" % (RACE["orc"]["sides"], RACE["goblin"]["sides"])))
    rows.append(("orc board is bigger than the goblin's",
                 RACE["orc"]["diameter"] > RACE["goblin"]["diameter"],
                 "%.3f m vs %.3f m" % (RACE["orc"]["diameter"], RACE["goblin"]["diameter"])))
    rows.append(("goblin rim is tidy, orc's is not",
                 RACE["goblin"]["jitter_mm"] == 0 and RACE["orc"]["jitter_mm"] > 0,
                 "jitter %.0f mm vs %.0f mm" % (RACE["orc"]["jitter_mm"],
                                                RACE["goblin"]["jitter_mm"])))
    return all(r[1] for r in rows), rows


def rung_table(race):
    """[(rung, var, armour_tris, shield_tris, whole, ceiling, headroom, shipped)]"""
    import horde_tier_ladder as HL
    import json
    import os
    man = {r["object"]: r for r in json.load(
        open(os.path.join(r"D:\Projects\Asset COllector\armor",
                          "manifest.json")))["pieces"]}
    u = HL.UNIT[race]
    out = []
    for rung, var, pieces in HL.variants(race):
        tris = 0
        for k in pieces:
            _, p = HL._split(k)
            if p in u["helm_share"]:
                tris += 178 if race == "orc" else 73
            elif p in u["helm_derived"]:
                tris += ORC_T2_HELM_TRIS if race == "orc" else 0
            else:
                tris += man["%s_%s" % (race, k)]["tris"]
        sh = shield_tris(race, rung, var)
        whole = u["fixed_tris"] + tris + sh
        cap = HL.RUNG_CEILING[rung]
        out.append((rung, var, tris, sh, whole, cap, cap - whole,
                    HL.is_shipped(race, rung, var)))
    return out


if __name__ == "__main__":
    ok_all = True
    for race in ("orc", "goblin"):
        s = RACE[race]
        print("\n=== %s shield  %.3f m (donor x%.3f) = %.3f of a %.3f m body, "
              "%d sides, %d tris, rim %s"
              % (race.upper(), s["diameter"], s["diameter"] / DONOR_DIAMETER,
                 s["diameter"] / s["stature"], s["stature"], s["sides"], s["tris"],
                 s["rim"]))
        for rung, var, tris, sh, whole, cap, head, shipped in rung_table(race):
            note = ""
            if not sh:
                note = "   [no shield: would be %+d]" % (head - s["tris"])
            if head < 0:
                ok_all = False
                note += "  *** OVER CEILING ***"
            print("  t%d%s  %3d armour %+3d shield + %d = %4d  (ceiling %d, %+d)%s%s"
                  % (rung, var, tris, sh, __import__("horde_tier_ladder").UNIT[race]["fixed_tris"],
                     whole, cap, head, "  SIGNED" if shipped else "", note))
    ok, rows = check_paint()
    print()
    for label, good, note in rows:
        print("  [%s] %-42s %s" % ("ok " if good else "FAIL", label, note))
    print("\nPAINT + LANGUAGE FENCES:", "PASS" if ok else "FAIL", "(%d rows)" % len(rows))
    print("TRI REGISTER:", "PASS" if ok_all else "FAIL")
