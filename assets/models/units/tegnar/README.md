# THE TEGNAR — race programme WAVE 1

Built 2026-08-24 under `production/war_room/race_armor_decree_2026-08-24.md`.
The only race in the wave that is a **build** rather than a wiring job: the
feasibility audit found *no* Tegnar body, sheet column, face atlas, weapon or
mount anywhere in the project.

Everything here is re-runnable from an empty scene. **The scripts are the
source; the `.blend` is the artefact.**

```
tools/blender/units/tegnar/
  build_tegnar_sheet.py      -> assets/textures/units/tg_units_sheet.png + tg_units_atlas.json
  build_tegnar.py            -> tegnar_units.blend            (body + race geometry)
  arm_tegnar.py              -> the war sabre + production/tegnar_grips/tegnar_war_sabre_grip.json
  verify_tegnar_clips.py     -> clean-room clip proof, from disk, against the human AND the lizard
  calibrate_new_gates.py     -> the table the three new gate thresholds were set from
  build_tegnar_horse.py      -> tegnar_heavy_horse.blend      (+ the knee gate, swept)
  render_tegnar_check.py     -> production/tegnar_check.png
  render_tegnar_horse_check.py -> production/tegnar_horse_check.png
```

Rebuild order: sheet → body → arm → (verify) → horse.

---

## 1. THE FIGURE — `tg_umen_rider`, t2 Umen Rider

t2 chosen deliberately. Research 4.3: t2 is where *"the banded torso appears —
the race's signature, and the moment it stops being confusable with the horde."*
A t1 Outrider is fur only and would prove nothing about the separation from the
orc, which is the one collision the research says must be policed.

| | measured |
|---|---|
| stature | **2.4383 m** (= 8 ft 0 in; 1.7999 × 1.3547) |
| armature object scale | **1.3547**, and it is the ONLY thing that was changed |
| body fingerprint | **263 / 262 / 958 / 34** — held |
| body `vhash` | **e1409081** — *bit-identical to the human spearman's* |
| body `uvhash` | `4d5bdf63` → `46d46ab6` (the wrap moved; no vertex did) |
| rest bones vs the human | 41 names match, **max matrix delta 0.000000000** |
| tris | **649** = body 434 + muzzle 24 + ears 24 + mantle 21 + lamellar 46 + belt 16 + sabre 84 |
| materials | 2 (`tg_units_mat`, `wpn_atlas`) |
| sheet | `tg_units_sheet.png` 256×256, **68 530 B** |
| blend | **232 164 B** |
| gates | `build_unit.py -- verify` **23/23 PASS**; roster **40/40 PASS** |

**No rest surgery, and that is the whole point.** The orc and the goblin spent
their rest bit-identity on a baked hunch and the orc's 73 mm choppa is the
receipt. Bears are plantigrade and stand upright, so the Tegnar had no anatomical
need of a hunch and keeps grip rung 1 and the armour region system for free.

### Race geometry — additive objects, duplicate-and-edit, no procedural generation

| object | donor | tris |
|---|---|---|
| `tg_umen_rider_muzzle` | `lz_spearman_snout` | 24 |
| `tg_umen_rider_ears` | the same snout's tip dome, mirrored | 24 |
| `tg_umen_rider_mantle` | armory `human_t3_coif` | 21 |
| `tg_umen_rider_lamellar` | armory `human_t3_mail_shirt` | 46 |
| `tg_umen_rider_belt` | armory `human_t1_belt` | 16 |

All five clear the body: **0 vertices inside**, proximity-filtered at 200 mm,
measured on the evaluated mesh.

### Bear anatomy — the reference, and what it changed

Multi-angle reference gathered before a vertex moved: a wildlife clip sampled to
a contact sheet for profile / front / three-quarter / rear-quarter, plus measured
morphometry.

* **Face length is 35.3 % of head-skeleton length** (*Ursus arctos*, Bulgarian
  series; greatest skull length 280–350 mm). The muzzle is a THIRD of the head,
  never a snout. The lizard donor projects 172 mm at human scale; the Tegnar's is
  cut to **113 mm**.
* Broad and blunt, ending in a large dark nose pad. The donor's needle tip is
  widened from ±17 mm to ±53 mm — held at 76 % of the root width, because a first
  pass at 54 % read as a **beak**.
* **Concave ("dished") profile** between eyes and nose — the named grizzly tell.
* **Ears small, ROUNDED, wide on the top-REAR corners**, breaking the outline.
  Sized at a quarter of head width per the reference; a first pass at 62 mm
  rendered as two flat wooden tabs.
* The **pale muzzle against dark fur** is the strongest cue at any distance,
  which is why the atlas keeps the nose pad black (p5 7.8 on the NOSE cell).
* The **shoulder hump** is delivered by the fur MANTLE, not by moving body
  vertices — that is what protects the fingerprint.

Sources: SDZWA brown-bear factsheet (body 1–2.8 m, shoulder ≤1.5 m, small rounded
ears, concave snout, distinct shoulder hump, claws 5–10 cm) · Univ. of Montana
Grizzly Bear Recovery identification (concave profile between eyes and nose;
smaller, rounder ears; hump visible in profile) · *Morphometrical features of the
head skeleton in brown bear (Ursus arctos)*, Agricultural Science and Technology
19(2) · wildlife footage for the multi-angle read.

### The sheet

There is **no Tegnar column on any master** — measured. `other armies
textures.png` carries LIZARD / UNDEAD / ORC & GOBLIN and nothing else; `all skin
sheets.png` has no bear-man body skin, no fur torso, no lamellar row.
Under the sheet-serves-the-model law the cells are cut from the **MOUNT HIDES**
strip, which nothing on the roster samples:

| cell | source | mean L |
|---|---|---|
| `FUR` | DIRE WOLF FUR / GREY, pulled hard to bear brown | 84.0 |
| `FUR_DK` | DIRE WOLF FUR / BROWN | 58.0 |
| `MANTLE` | DIRE WOLF FUR / GREY, dustier ochre | 106.0 |
| `LAMELLAR` | SWAMP DRAKE **BELLY PLATES** — real overlapping plate rows with lacing lines | 76.7, p95 150.6 |
| `MUZZLE` | the fur source taken to a high key | 126.0 |
| `NOSE` | the pelt's darkest corner | 30.0 |
| `FACE` | `FUR` with a 5-texel brow shade | 82.5 |
| `PAW` | `FUR_DK` | 56.0 |

Every cell is **warm** by measurement — hue 27.7°–36.4°, R−B +39.7 to +67.2 —
which is the "brown, bone and ochre and nothing else" fence, gated in the
composer.

Lamellar rhythm, measured on the master and preserved through the recolour:
**row pitch 16.5 px, bright-rim area duty cycle 0.131**. Research 2.4 wants band
rims at ~25 % of the area and warns that equal-width banding is a zebra at any
tone. On the mesh: 5 bands over 0.46 m of cuirass = **17.0 px/band against a
median triangle height of 21.0 px, moiré ratio 0.810** — clear of the 0.99 that
produced the undead horse's beat pattern.

### The weapon and the RACE MASTER GRIP

`tg_umen_rider_sabre` — a Tegnar **war sabre**, re-cut from `human/greatsword.glb`
(84 tris in, 84 out): forward sabre curve, single edge with a thickened spine,
the cruciform quillons pulled in to a steppe ferrule, grip fattened for a hand
1.3547× a man's. **2.0751 m**, the same length/stature ratio (0.851) as the
human's greatsword.

Grip placed fresh by measurement and recorded at
`production/tegnar_grips/tegnar_war_sabre_grip.json`:

* **surface-to-fist 17.62 mm**, by `BVHTree.find_nearest` from the RightHand bone
  MIDPOINT on the evaluated mesh — **13.01 mm scale-normalised**, against Caleb's
  own arming sword at 13.76 mm. Tighter than his benchmark.
* constant on **every frame of every clip** measured (17.6–17.6 mm).
* `grip_fraction_from_butt` **0.155** is recorded so the next Tegnar weapon
  inherits by rung 2 (fraction of its own length) rather than by copying a raw
  basis across a change of length.

### Deviations, stated

1. Atlas cells keep SOURCE resolution → **246.2 texels/m** on the torso.
   Upsampling a 48 px pelt adds bytes and no information.
2. Research 4.3 puts fur at L 60–85; the shipped body gate wants mean ≥ 74.1.
   The overlap is the top of his band, so fur sits at L 84 and the body measures
   **75.8** (cap 74.1, frac<L40 0.143 against 0.202).
3. The bone-white / blood-ochre accent lives on the **standard only** (research
   4.3). t2 has no standard, so this figure carries no accent, by design.

---

## 2. THE HEAVY HORSE — `tg_heavy_horse`

Built LAST, as the decree orders. **Mesh vertices only: no rest bone moved, no
F-curve rewritten, no clip re-imported.** Object scale does all the size work.

| | donor | tegnar | relative |
|---|---|---|---|
| rig object scale | 0.254607 | **0.330989** | ×1.30 |
| bbox W × L × H | 0.652 × 2.351 × 1.758 | **0.848 × 3.115 × 2.222** | |
| shoulder top | 1.4364 | **1.8640** | ×1.297 |
| **barrel depth** | 0.7824 | **1.1398** | ×1.457 abs, **×1.121 relative** (spec ×1.15) |
| **chest round** | 2.1677 | **3.0436** | ×1.404 abs |
| belly line | 0.6540 | 0.7242 | leg share of withers 0.455 → **0.389** (×0.854; spec ×0.90) |
| lateral half-width | 0.2955 | 0.3905 | **×1.017 relative — deliberately 1.00** |

Hoof sink vs the donor ×1.30, gait by gait: Idle **+1.24**, Walk −3.97,
WalkSlow −5.23, Run −7.35, Death +1.37, Charge −7.27 mm. **Worst departure from
donor parity 7.35 mm** — the animal stands and moves on the same ground the donor
does.

`SEAT` survives the rescale for free (the offset is stored in the bone-parent
frame, which carries the object scale). The rider's hips land on the solved seat
point with **0.000 mm** error.

### The rider-knee-vs-barrel gate — new, and proven both ways

The feasibility audit called this the riskiest ungated item on the board. Its
arithmetic is right and **its premise is wrong twice**:

1. **"Barrel depth" is DORSOVENTRAL, not lateral.** Research 4.4's own note on
   the row says the deep chest *"drops the belly line toward the ground"* — a
   belly line cannot be dropped by a lateral measurement. The rider's knee clears
   the lateral half-width, so a ×1.15 deep chest costs **zero** knee clearance
   when applied in Z, which is also the only way it can do its job.
2. **The knee does not sit at the barrel's widest ring.** The audit compared the
   knee against the animal's widest half-width anywhere. At the knee's own
   station the barrel is far narrower (276.7 mm against a maximum of 390.5).

Measured, at the knee's own station with a proximity window:

```
Left  knee |x| 338.8 mm   barrel half-width 276.7 mm   clearance  +62.1 mm
Right knee |x| 394.3 mm   barrel half-width 276.7 mm   clearance +117.6 mm
```

Swept, to prove the gate can fail:

| lateral | half-width at the knee | worst clearance | |
|---|---|---|---|
| ×1.00 (built) | 276.7 | **+62.1** | pass |
| ×1.10 | 302.3 | +36.5 | pass |
| ×1.20 | 328.0 | +10.9 | pass |
| ×1.30 | 353.6 | **−14.8** | **FAIL — the gate fires** |
| ×1.90 | 507.4 | −168.5 | FAIL |

**Real headroom: the lateral barrel could grow to about ×1.20 relative** before
the rider's knees enter the animal, against the audit's stated "about +7 %".
The build uses ×1.00 anyway, because width belongs in the croup and the head,
not at knee height.

### Where the spec and the file disagree

Research 4.4 pins **withers 2.08 m**, **barrel depth ×1.15 relative** and **leg
length ×0.90 relative** — three numbers that cannot all hold at once — and it
assumes a **1.60 m** donor. No vertex-group measure on the shipped mesh
reproduces even the `MOUNTS_README`'s 1.561 m: the top of `Shoulders` is
**1.4364 m**. The decree and the feasibility audit both name ×1.30 / 0.33098
explicitly and the SEAT and knee arithmetic were done against it, so that is what
is built, the shoulder top lands at 1.8640 m, and the shortfall is reported
rather than reconciled by picking a flattering definition of "withers".

**Not built:** the t3 five-part lamellar barding (chest, flank ×2, croup,
forehead plate). It is a t3 item and this wave built t2.

---

## 3. THE THREE NEW GATES

Added to `unit_lib.run_gates` as **additive rows**. Every threshold was set from
`calibrate_new_gates.py`, which measured all shipped configs FIRST.

| gate | measured span across the roster | threshold |
|---|---|---|
| gaze yaw off the body front | 0.000–0.000° | ≤ 15° |
| gaze pitch | −8.000 … +0.000° (orc −8, goblin −3) | −30 … +30° |
| torso rest pitch | −2.923 … +12.849° | −8 … +32° |
| torso pitch drift across the idle | 0.000 … 22.948° (orc) | ≤ 30° |
| stride leg symmetry | — | ≤ 12 % |
| stride ÷ armature scale vs the human's, same clip | see `HUMAN_STRIDE_MM` | ±3 % |

`ROSTER GATE: PASS (40 units)` with the new rows on every one.

**The horde's documented hunch is not the number this gate reads.** The notes
record 18° (orc) and 21° (goblin) *cumulative per-bone rotation*; the resulting
Spine→Spine2 chain pitch measures **+10.78°** and **+12.85°** against the human's
−2.92 — deltas of +13.70° and +15.77°.

---

## 4. ENGINE HANDOFF — flagged, not fixable here

The Tegnar's stride is **1.3547× the human's** at the same cadence, which is
exactly what a uniform armature scale means and is correct.
`HE_sword_walk`: human 864.2 mm → **tegnar 1170.8 mm**; 1170.8 / 1.3547 = 864.2,
matching the human to four significant figures.

**The RTS move speed for a Tegnar regiment must be raised by ×1.3547 or his feet
skate.** Nothing in Blender can set that number. The stride gate exists so it is
derivable rather than guessed.

Also still open from the feasibility audit and untouched here: the **64×128
sprite cell** cannot hold a 2.44 m figure at the human's px/metre. D1 is
deferred; it becomes urgent now that Tegnar geometry exists.

---

## 5. RENDERS

* `production/tegnar_check.png` — the Tegnar beside the human spearman, one
  camera, one ortho scale, four angles plus the 44/64/96 px squint row at a
  shared px/metre.
* `production/tegnar_horse_check.png` — the heavy horse beside the human horse at
  a shared ortho scale and ground line, with barrel depth and chest round printed
  on the image.

The human figures in both are **appended at render time** and never saved into a
Tegnar file.
