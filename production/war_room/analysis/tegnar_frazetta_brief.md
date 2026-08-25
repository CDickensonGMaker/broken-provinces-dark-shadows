# TEGNAR REDIRECT + THREE HELMETS — VISUAL REFERENCE BRIEF (2026-08-24)

**Caleb's direction, verbatim:**
> "the Tegner just looks like a bear man which isnt quite what we want. look up images from The
> Lost Regiment book series. its a mix of a frank frazzeta beasty man, waering barbarian helmets
> and cloth. think like ultra ripped black skinned beast man that almost looks like how the orc
> does but black and not green."
>
> (helmets) "the shipped orc / goblin / undead helms dont really look right nor fit the asthetic"

This brief was written from **looking at downloaded images**, not from memory. Every claim about the
covers below is a claim about a file listed in §0, and the modeler is expected to Read those files
before touching geometry. They are **STUDY REFERENCES, never ship assets** (memory: reference models
are studies, not ship assets).

Where this brief and `race_armor_research.md` §4 disagree, **his words win** — §7 lists exactly what
is superseded and what survives, so nothing is lost by accident.

---

## 0. THE REFERENCE SET — READ THESE FIRST

All under `C:\Users\caleb\AppData\Local\Temp\claude\C--Users-caleb\7ce4caea-c735-4f87-9917-8bda537dbc48\scratchpad\tegnar_ref\`

### The Lost Regiment — the horde figures Caleb named
| file | what it is | why it matters |
|---|---|---|
| `ia_unionforeverlost00will.jpg` | *Union Forever* #2, full cover, 1005×1694 | **THE PRIMARY.** Clearest single Tugar head in the series |
| `crop_uf_head.png` | that head, 3× | **THE SINGLE MOST IMPORTANT IMAGE IN THIS BRIEF.** Skull, helm and cheek-lobes all legible |
| `ia_menofwar0000fors.jpg` / `crop_mow_head.png` | *Men of War* #8 | Same head in pale steel; best read of the crown comb and ear boss |
| `ia_neversoundretrea00fors.jpg` / `crop_nsr_head.png` | *Never Sound Retreat* #6 | **The BLACK version of the helm.** Bitumen-black with white specular rims — the value recipe |
| `ia_terribleswiftswo0000fors.jpg` | *Terrible Swift Sword* #3, full cover | Has the only **field-scale** horde on any cover |
| `crop_tss_riders_R.png` / `crop_tss_riders_L.png` | that battle band, 3× | **THE 44-px LESSON.** Near-black riders carried by one red cloth and a spiked-cone helm |
| `crop_mow_infantry.png` | *Men of War* battle band | Horde infantry at distance: dark bodies + a bright red banner |
| `ia_bandofbrothers0000fors.jpg`, `ol_294645.jpg` (*Rally Cry* #1), `ol_294713.jpg` (*Battle Hymn* #4) | further covers | Confirm the head/helm design is **consistent across the whole series** — it is one costume, not eight |

### Frazetta — the beast-man / dark-skin register
| file | what it is | why it matters |
|---|---|---|
| `ffi_p0.jpg` | *Frank Frazetta Fantasy Illustrated* #6 cover ("Egyptian Queen") | Two dark-skinned figures lit against a dark ground |
| `crop_ffi_guard.png` | the standing guard, 4× | **THE BLACK-SKIN SOLUTION, PAINTED.** Study this before painting one texel |
| `crop_ffi_slave.png` | the kneeling figure | Second instance of the same lighting logic; bright metal collar at the neck |
| `fz_DeathDealer.jpg` / `crop_dd.png` | *Death Dealer* (1973) | A near-black armoured rider. Note what survives at thumbnail size: **helm outline, weapon, two red points.** Nothing else |
| `fz_Conan_the_Destroyer_by_Frank_Frazetta.png` | *The Destroyer* | Ripped-figure mass distribution at small size |
| `fz_fire_and_ice_poster.jpg` | *Fire and Ice* (1983) | Frazetta's own beast-men ("subhumans"): heavy brow, **no fur coat**, bare hide |

**Sources:** [Open Library covers](https://openlibrary.org) · [Internet Archive cover scans](https://archive.org) · [Death Dealer (Wikipedia)](https://en.wikipedia.org/wiki/Death_Dealer_(painting)) · [The Destroyer (Wikipedia)](https://en.wikipedia.org/wiki/The_Destroyer_(painting)) · [Black Gate on The Lost Regiment](https://www.blackgate.com/2025/01/10/william-r-forstchens-the-lost-regiment/) (cover artist: **Sanjulian**, all eight)

---

## 1. WHAT WENT WRONG — measured, not asserted

Read `production/tegnar_check.png` beside `crop_uf_head.png` and the diagnosis is immediate.

The shipped `tegnar_umen_rider` (config `34_tegnar_umen_rider.json`, 649 tris) is the human spearman
body plus five additive meshes. Two of them are the whole problem:

* `tg_umen_rider_muzzle` — duplicate-edited **from the lizard snout**. It is a blunt, rounded,
  forward-projecting animal muzzle. That is a bear.
* `tg_umen_rider_ears` — small round ursine ears on the side of the cranium. That is also a bear.
* And the sheet paints **fur over the entire body** at L 84 — arms, legs, torso, hands. A furred
  figure is a beast in a costume; Caleb asked for a **ripped body**, and a pelt hides every mass
  that would say so.

The covers do not show a bear. Not once, on any of the eight. They show a **heavy-browed, short-
muzzled, tusked humanoid with bare hide skin** — the same family as our orc, one register more
brutal. Caleb said this himself: *"almost looks like how the orc does but black."*

---

## 2. THE HEAD — what the covers actually show

From `crop_uf_head.png` and `crop_mow_head.png`, measured off the paintings:

**It is an APE/OGRE skull, not a canid or ursine one.**

| feature | what the covers show | what to build |
|---|---|---|
| **forehead** | almost none — the cranium slopes back hard from the brow | the helm rim sits **directly on the brow**; there is no forehead to show |
| **brow** | **one continuous rolled shelf** ear to ear, deeply undercut, casting a hard black band | the single heaviest feature. A 2-tri shelf proud of the eye plane; the shadow under it is the read |
| **eye** | small, deep-set, far under the shelf. Almost no sclera | a dark slot, not a sphere. At 44 px the eye IS the brow shadow |
| **muzzle** | **SHORT and BROAD.** Projects roughly half a head-length, no more | this is the entire fix. The current lizard-derived snout is 2–3× too long |
| **nose** | a broad flat **pug**, upturned, bulbous tip, large forward-flaring nostrils set high, deep crease down the bridge | a wide flat plane with two nostril slots. Never a snout tip, never a wet nose pad |
| **mid-face** | short: brow→nose-tip short, nose→mouth short. The mass is all in brow and jaw | compress the vertical |
| **mouth** | a **wide lipless slash**, nearly ear to ear, heavy folds at the corners, the upper lip jutting | one hard horizontal, wider than the human's |
| **tusks** | small, at the **corners** of the lower jaw, curving up. Restrained — thin pale hooks, not comedy horns | inherit the **orc's own restrained tusk register** (Caleb signed those 8/18). Emergence must stay visible under the helm |
| **jaw / chin** | massive, square, jutting; deep crease under the chin | the second heaviest feature. Widen the mandible past the cheekbone |
| **cheek** | a hard flat bony plane with a **deep hollow beneath it** — gaunt where the brow is heavy | the light/dark break that makes a black face read |
| **ears** | pointed, swept back and up — and **almost always hidden under the helm's cheek lobes** | keep them pointed and swept (orc family), and let the helm cover them at t2/t3 |
| **hair** | **sparse and coarse only.** A jaw tuft, one braided lock at the jaw corner. Never a pelt on the face | 4–6 tris of jaw tuft, nothing more |

**Delete `tg_umen_rider_muzzle` and `tg_umen_rider_ears` and rebuild from the ORC head**, not from
the lizard. The orc head already has the swept pointed ear, the signed tusk emergence, and the long
skull; it needs the brow shelf thickened, the mid-face compressed, and the jaw widened. That is a
duplicate-and-edit, which is what this pipeline does.

---

## 3. THE BODY — where "ultra ripped" lives at 44 px

### 3.1 The hard constraint you cannot spend your way out of
The body mesh is the **untouched human spearman** (`he_spearman_body`, vhash `e1409081`,
bit-identical, 41 rest bones bit-identical, **no rest surgery**, decree 8/24). Height comes from
`armature_scale 1.3547` alone. **You may not add muscle geometry to the body.**

So the ripped read must be bought in exactly two places: **the texture** (§4) and **the additive
meshes** (below).

### 3.2 Which masses carry the read — from `crop_ffi_guard.png` and `crop_dd.png`
At small size, muscle only reads when it changes the **outline** or creates a **value block**.
Ranked by what actually survives:

1. **TRAPS — first, and by a distance.** On Frazetta the trapezius rises so high that the
   head-to-shoulder transition has **no notch**: the neck reads as a wedge, not a cylinder. This is
   the single most legible "ripped" signal at 44 px because it is a silhouette event between two
   elements the eye is already tracking.
2. **DELTOIDS.** The shoulder cap as a separate ball, sitting **wider than the ribcage**, giving a
   hard convex bump on the outline above the arm.
3. **FOREARMS.** The flexor mass just below the elbow — the arm outline **bulges then tapers to a
   narrow wrist**. Two silhouette events per arm, free.
4. **LATS.** The V-taper from armpit to waist, read as the outline pinching inward.

**Pecs and abs are interior, not outline.** They get value blocks in the texture (§4), never
geometry. Do not spend tris on them.

### 3.3 How to buy traps + delts without touching the body
Redirect `tg_umen_rider_mantle` (currently a fur coif from `t3_coif`). It becomes a **shoulder yoke
that rides high on the neck and caps both deltoids** — a heavy hide-and-fur yoke whose upper edge
sits on the trapezius line and whose outer edge overhangs the deltoid ball. The yoke *is* the trap
wedge and the delt cap, in ~24 tris, on an additive mesh. The body invariant never bends.

Its lower edge stays **ragged with a fur fringe** — that survives from research §4.3 ("hard banded
box with a soft fringed edge") and it is the one place fur is still allowed.

---

## 4. THE BLACK SKIN — the hard problem, solved

### 4.1 The gate, stated in numbers
The 44-px body gate: **mean ≥ L 74.1**, **frac-below-L40 ≤ 20.2 %** (the same floor the orc was
measured against; the orc now ships at mean L 111.9 / 6.5 % after the 8/18 repaint; the human
spearman reference is L 89.1; the current Tegnar fur sits at L 84).

A flat black figure lands around L 25–35. It fails outright. **This is the whole design problem.**

### 4.2 What Frazetta actually does — study `crop_ffi_guard.png`
The guard is a dark-brown/black figure standing in a shadowed doorway against a wall of **nearly the
same value**. He is completely legible. Three things do it, and none of them is "make him brighter":

1. **Every muscle crown gets its own lit plane.** The pec shelf, the deltoid cap, the forearm belly,
   the knuckles — each a warm ochre patch two to three stops above the surrounding hide. The muscle
   groups read as **separate blocks of value**, never as a smooth gradient.
2. **The separations between them are near-black slots.** The pec split, the intercostal line, the
   delt/pec groove. High *local* contrast is doing the work, not high global brightness.
3. **The brightest thing on the figure is CLOTH, at the head.** His gold-and-white striped nemes is
   near-white and it defines the entire head silhouette; the face itself is nearly lost and it does
   not matter. Same trick on the kneeling figure: a bright bronze collar at the neck.

`crop_tss_riders_R.png` says the identical thing at field scale: three **near-black** riders,
legible because each carries one **deep oxblood cloth** falling from the shoulder over the horse's
flank, and a hard spiked-cone helm outline. The cloth is the figure.

`crop_dd.png` is the control case — at thumbnail size, all that survives of the Death Dealer is the
helm silhouette, the axe, and two red points. Confirmation that on a black figure, **outline and
accent are everything and skin value is nothing**.

### 4.3 THE SOLUTION
> **The CLOTH carries the gate; the HIDE carries the identity.**

Paint the hide genuinely black-warm and let bone-white cloth and a bright yoke rim lift the measured
mean over the floor. Concretely:

**Hide, four value steps** (sRGB bytes; low-chroma **warm** charcoal — R > G > B — never neutral
grey, never blue-black, never olive):

| step | sRGB | L | where |
|---|---|---|---|
| deep | `(48, 42, 39)` | 43.0 | separation slots: pec split, intercostals, delt/pec groove, under-brow, jaw hollow, under-lat |
| base | `(78, 68, 62)` | 69.7 | general hide, unlit planes |
| crown | `(128, 112, 98)` | 114.4 | **muscle crowns**: trap ridge, delt cap, pec shelf, forearm flexor belly, quad, knuckles |
| sheen | `(176, 158, 138)` | 160.4 | a 1–2 px sheen along the **top edge** of trap, delt, forearm, brow ridge, cheekbone |

Hide alone at ~35 / 30 / 23 / 12 % area shares averages **L ≈ 81.5** — over the floor, with the
sheen doing most of the lifting. But do not rely on hide alone; add the cloth:

**Cloth and metal:**
- bone-white linen `(190, 182, 166)`, **L ≈ 172** — forearm bindings (2 bands each), shin bindings
  (2 bands each), the loin/apron hem, and at t1 a head-wrap
- blood-ochre / oxblood cloak `(112, 44, 38)`, **L ≈ 58** — dark, so it is an *identity* element,
  not a gate element. It carries the figure by **hue and by outline**, exactly as on `crop_tss_riders_R.png`
- lamellar bitumen-black `(38, 34, 32)` with a **worn bright rim** `(168, 156, 140)`, L ≈ 158,
  along every plate edge (research §4.3 already specifies rims at L 140–170 — that survives)

**Whole-figure arithmetic to aim at:** hide ≈ 70 % of body texels at effective mean ~72, cloth
≈ 22 % at L ~150, metal ≈ 8 % at L ~95 → **mean ≈ 91**, comfortably clear of 74.1, with essentially
nothing below L 40. Re-balance the shares if the measurement disagrees; the recipe is arithmetic,
not doctrine. **Measure with `image.pixels` handled as sRGB bytes** (memory: `blender-image-pixels-are-srgb-bytes` — a double transfer has corrupted every luminance number on this project before).

### 4.4 The accent conflict to police
Research assigns Tegnar **bone-white + blood-ochre**, and assigns the lizardmen **ochre-rust**
(Sunscale only). Keep them apart: the Tegnar red is **oxblood/crimson — cool and desaturated**, on
**cloth**; the lizard's is orange-rust, on **hide and shell**. Different hue lean, different
material, different tier population. Note it and move on.

---

## 5. THE HELM AND CLOTH — the Tegnar's own barbarian helmet

Every Tugar/Merki head on all eight covers wears the **same helmet**. It is not a horned helm and
not a fur cap. Read off `crop_uf_head.png` (pale steel, clearest) and `crop_nsr_head.png` (black
lacquer, the value version):

**THE TEGNAR HELM — five parts, all geometry:**

1. **A close skullcap** hugging the cranium from brow to nape. Rim seated **at the brow — 47 % up
   the head**, crown +30 mm clear. (Use Caleb's own approved kettle-hat ratios, measured live, the
   way `34_goblin_spearman.json` already does. Never below the brow — that is the defect his eye
   caught twice.)
2. **A CROWN COMB — the 44-px signature.** Five short **triangular blades** rising from the top
   centreline, tallest at the front, each swept back ~20°. Tallest ≈ 0.30 of head height. At 44 px
   this is a **jagged top edge**, and nothing else on the board has one.
3. **An EAR BOSS.** One raised disc over each ear, ~0.22 head-width across, proud 8–10 mm. On the
   covers it is a chased rosette; at PSX it is a hexagonal disc with one bevel.
4. **CHEEK CRESCENTS.** A pair of curved lobes sweeping **forward** from the helm's lower edge along
   the cheek, tips ending level with the cheekbone, framing the face like parentheses. Four tris
   each and the second most distinctive element on the whole race.
5. **Bright worn rims as GEOMETRY, not texture.** The armour library is deliberately texture-free
   (17 flat Principled materials, zero images — `4_orc_bruiser.json`). So the L 158 rim must be a
   2-tri bevel band along the comb edges and disc rims, carrying its own brighter material. This is
   the `unpaintable_in_wave_0` debt already recorded for the orc, paid here in geometry.

**Hard fences on the helm:** no nasal, no visor, no horns, no fur trim, no plume. **The face is
fully open** on every cover without exception, and research §4.3 already says why: *"faces are this
race's whole personality."*

**t3 alternate — the field silhouette.** `crop_tss_riders_R.png` and `crop_tss_riders_L.png` show
the mounted/elite register: a **tall spiked cone** with a slight bell flare and a **shaggy hair
fringe at the brim**. That is a taller, entirely different outline, and t3 is already the tier that
gains the horse-tail standard. Give t3 the cone; keep the lobed cap at t2.

**CLOTH — what reads at PSX budget:**
- **The cloak.** Deep oxblood, falling from **one shoulder only**, over the flank, to below the
  knee. At 44 px a wide soft triangle on one side. 8–12 tris. **This is the single element that
  carries a near-black figure** — it is doing that job on the cover right now.
- **The apron/loin.** A wrapped hide apron, straight-hemmed, bone-white/ochre. **Not a fur kilt.**
- **Limb bindings.** Bone-white linen wraps — two bands per forearm, two per shin. Cheap, and they
  are what makes a black limb read *as a limb* rather than a stick.
- **t1 head-wrap** (no helm at t1): a bone-white wrap around the skull. The FFI-guard nemes trick,
  and it makes the helmless tier the *brightest*-headed one, which is a nice inversion.
- **Fur survives only as an EDGE**: the yoke's ragged fringe, a short coarse crest at the crown on
  the helmless t1, a jaw tuft. Never a coat, never a pelt, never on a limb.
- **The frogging.** `crop_uf_head.png` shows gold cord in looped frogging across the chest under
  the shoulder. Optional at PSX; if taken, it is 2–4 px bone-white strips on the sheet, not geometry.

---

## 6. STAYING SEPARATE FROM THE ORC — name the features

Caleb explicitly wants them adjacent (*"almost looks like how the orc does"*), so separation must be
deliberate. Five features do it; the first three are the ones to build to.

| # | feature | orc (shipped, measured) | Tegnar | reads at 44 px? |
|---|---|---|---|---|
| **1** | **SCALE** | rig 1.05 → ~1.89 m | 1.3547 → **2.4383 m** | Yes — 1.29× taller. But only when both are on screen |
| **2** | **POSTURE — the free one** | **18° hunch, baked into the rest** (`armature_apply`, config 4) | **upright**; rest bones bit-identical to the human's, no hunch, no rest surgery | Yes, always. **The orc stoops, the Tegnar stands.** Costs nothing — it is already true |
| **3** | **TORSO CONSTRUCTION** | one **asymmetric slab** + ONE pauldron (left only) + one hide bracer (right only) | **5–7 symmetric horizontal lamellar bands** | Yes. Slab vs bands, the collision research §5 already flagged as the one to police |
| **4** | **HEAD OUTLINE** | tight **flat cap**, no brim, bare pointed ears exposed | **jagged comb of five blades**, ears hidden under cheek crescents | Yes — a jagged top edge vs a smooth one |
| **5** | **VALUE + HUE** | olive `(84,107,60)`, **G-dominant**, body mean L 111.9 | warm charcoal, **R-dominant**, hide base L 43–70 with cloth lifting the mean to ~91 | Yes — different colour *and* the Tegnar's contrast is internal-block where the orc's is flat |
| **6** | **CLOAK** | none — bare chest, brown kilt | oxblood cloak from one shoulder to below the knee | Yes — a wide soft mass on one side that the orc never has |

**The three to remember:** *the Tegnar stands where the orc stoops · bands where the orc has a slab ·
a jagged comb and a one-shoulder cloak where the orc has a flat cap and a bare chest.*

---

## 7. WHAT HIS DIRECTION SUPERSEDES, AND WHAT SURVIVES

### SUPERSEDED — strike from `race_armor_research.md` §4 and from the config
| research said | his direction says | consequence |
|---|---|---|
| *"eight-foot **bear-men**"* (§4.1, from the bible) | beast-man of the **orc family**, black | **kill `tg_umen_rider_muzzle` and `tg_umen_rider_ears`.** Rebuild the head from the ORC, not the lizard snout |
| *"they are bear-men, and if armour covers them they become large men in armour... **armour covers the torso only.** Shoulders, upper arms, thighs and the head are **fur**"* (§4.3) | **ultra ripped**, black hide | the body is **bare black hide**, not fur. Fur is an **edge trim** only (yoke fringe, crown crest, jaw tuft) |
| *"**Fur is the base value** and it must be dark-warm but not black: L 60–85"* (§4.3) | **black** | the base is **hide** at L 43–70, and **the cloth carries the gate** (§4.3 of this brief) |
| *"head: **open**. A brow-band or a laced skullcap"* (§4.3) — under-specified | *"wearing **barbarian helmets**"* | the helm is now a **named, five-part design** (§5). "Open" survives — the *face* stays open |
| deviation 2 in the config (*fur taken to L 84 to satisfy the gate*) | — | void. The gate is now met by the cloth, not by brightening the skin |

### SURVIVES — unchanged, still binding
- **2.4383 m stature** from `armature_scale 1.3547` alone. **Clone rig, no rest surgery**, 41 rest
  bones bit-identical to the human's, body vhash `e1409081` untouched.
- **The disciplined-state identity.** They are a conquest state that keeps subject peoples, not a
  monster race. **No ogre gutplate, no belly-forward comedy silhouette, no big-dumb-brute register,
  no chaos star, no gnarled curling horns, no Kislev bear-cavalry** (now doubly true).
- **Lamellar horizontal bands** as the torso construction, and **no plate cuirass, ever** — the
  single large plate is the horde's and it would destroy the separation.
- **Tribute logic**: mismatched plate origins, the belt of tribute tokens, the maker's marks.
- **Bone-white accent.** Widened deliberately: research put it on the standard only; the gate now
  requires it on the **bindings and apron** too. Flagged, not smuggled — the **blood-ochre stays
  restricted** to the cloak and standard.
- **NO FIREARMS AT ANY TIER.** Forstchen's hordes reject them; D2 keeps the musket human-exclusive.
- **Tegnar grips are master data**, placed fresh once (already done, `tegnar_war_sabre_grip.json`).
- The tier ladder shape (t1 Outrider / t2 Umen Rider / t3 Standard-Sworn) and the horse-tail
  standard at t3.
- The **×1.30 heavy horse**, built **last**, with barrel depth and chest round measured before any
  render.

---

## 8. THE THREE HELMETS

**The instrument is 44 px, and a helmet is almost entirely a silhouette decision.** One further
constraint that governs all three: **the armour library is texture-free** — 17 flat Principled
materials, zero images (`4_orc_bruiser.json`). Every read below is therefore **geometry plus a
material value break**. Nothing here can be solved by painting.

Two of Caleb's standing rulings bind all three: *"goblin t4/t5 helms swallow the head"* and *"the
tusks don't look like they are coming out of the mouth"* (8/18). No helm may bury a face.

---

### 8.1 ORC — replace `orc_t3_crude_cap`

**What is wrong:** it reads as a **soft hood/cowl**, not a helm. No hard edge, no construction
story, and it tones close to the head so it barely separates. Look at `production/skin_pass/orc_after.png`,
head row — it is a cranial cap, and the eye takes it for skin.

**The language it must obey** (research §2.3, the six corruption rules + the Kelly gang armour
anchor): *the orc did not make it, and it does not fit.* Factory dwarf stock, re-cut and re-riveted
wrong. **Asymmetry is the rule, not decoration.**

**Build:**
- A **hard flat-topped box crown** — four flat faces and a flat top, **no dome**. Rim at the brow.
- **One straight horizontal brow-bar** riveted across the front, sitting **above the eyes**. This is
  the Kelly slit-visor read at 44 px without covering anything. The bar is the whole head detail.
- **One asymmetric extra plate** riveted over the crown on the **LEFT only**, lapped at a diagonal
  so the crown is visibly **two plates that disagree** — corruption rules 1, 2 and 3 delivered as
  geometry rather than as a note in a config.
- Material: dwarf black munition paint at **L 68** (the value already chosen for this figure),
  against a **bright-iron bevel** on the bar and every plate lip.

**44-px silhouette:** *a hard flat-topped box with one lopsided step on the left.* Nothing else on
the board has an **asymmetric head**, which makes this the orc's cheapest identity.

**Duplicate-edit from:** `orc_t4_crude_helm` — the Kelly box already exists. Cut its skirt off above
the mouth line. It currently spans z 1.593–1.920 and its rim reaches 72 mm **below** the painted
mouth centre at z 1.665; the accepted clearance is `t3_crude_cap`'s (spans z 1.675–1.899, clears the
tusks by 50.1 mm). **Trim to z ≥ 1.716 and re-measure tusk clearance before saving.**

**Never:** no **brim** (that is the goblin's, and the separation table forbids giving both horde
bodies one). No dome, no spike, no horn, no crest, no fur, no enclosed face, no visor over the eyes,
no symmetry.

---

### 8.2 GOBLIN — rebuild the crown of `goblin_t2_pot_helm`, keep the brim

**What is wrong:** in `production/goblin_check.png` it is a **plain cone on a flat disc** — a party
hat. The `broad` fit mode already solved the *proportion* (1.716× head wide, 1.502× deep, 0.656×
tall, rim re-seated at the brow); what is wrong is the **form**. It has no construction and no
curve.

**The language it must obey** (research §2.3, munition armour + the Erzgebirge miner's habit, and
the approved inversion): *goblins wear dwarf gear that **fits perfectly**.* They are the ones the
fortress was built for. Tidy, matched, complete, small — the professionals who took five levels of a
dwarf hold.

**Build:**
- **A shallow round-crowned kettle hat, never a cone.** A low dome — two rings, eight-sided.
- **A downturned brim that dips at front and back and rises at the sides** — the real kettle-hat
  sweep. It gives a **curved outline** the flat disc cannot, and it is what makes the shape read as
  made rather than folded.
- **One raised comb ridge fore-and-aft over the crown** — the Maximilian fluting anchor delivered in
  geometry, two tris, and the detail that says *dwarf-made*.
- **A rivet row at the brim junction** as a bevel band with its own brighter material.
- **The white linen Fahrhaube hood edge showing at the nape** — L 170+, the goblin's value identity
  and the reason he never inherits the orc's dark-blob problem.
- Material: the **same L 68 iron as the orc** — one dwarf quartermaster's stores, two bodies. That
  shared value is the joke and it is already in both configs.

**44-px silhouette:** *a wide shallow lens with a bright rim and a pale wedge at the neck.*

**Duplicate-edit from:** **Caleb's own approved kettle hat on the human spearman.** It is signed
geometry, it is already the ratio benchmark both horde configs measure against live, and reusing it
**is** the design argument — the goblin is wearing the fortress's own uniform stock, correctly.
Scale to the goblin's 0.70 rig; keep the `broad` head-fit mode.

**Never:** never a cone. Never enclosed — **no enclosed helm at any goblin tier**, per research and
per his eye. Never taller than 0.656× the head. Never a spike, a horn, or a plume. Never wider than
his own shoulders.

---

### 8.3 UNDEAD — replace `t4_open_helm` with the two the language already names

**What is wrong:** it is a **featureless pale bucket** (see the Barrow Warden in
`production/undead_army_check.png`). Research §1.3 names two specific helms for this race and
**neither is a bucket**: the t2 *rusted **nasal** helm* and the t3 *crested band helm*. The shipped
piece is a generic stand-in that delivers neither tier's 44-px job.

**The language it must obey** (research §1.2/§1.3 — Sutton Hoo / Vendel–Valsgärde, and the Illerup
Ådal rust shell): armour **manufactured for the dead**. Ceremony, not protection. **Rank made
visible on a body that has none.**

**t2 — the rusted nasal helm** (*"a dark bar appears across the pale figure"*):
- A **four-panel conical spangenhelm**: four triangular plates joined by raised bands. Simple,
  ancient, obviously not gothic.
- **A single straight nasal bar** dropping from the brow to between the eye sockets. On a **bare
  skull** a nasal is uniquely legible, because it **splits the pale eye-void in two** — a read this
  race gets and no other race can.
- Material: `arm_rust_shell` (already in the config) — the hollow ochre shell of a thing that was
  iron, not "brown metal".

**t3 — the crested band helm** (*"a horizontal shoulder shelf and a vertical crest"*):
- The same four-panel cap, plus:
- **A raised brow band** ear to ear, foil-panelled (two flat facets at PSX), carrying the
  **verdigris'd bronze** `(92, 128, 112)`. This is legal and important: verdigris is the race's only
  chroma and it lives on **fittings, never garments** — a brow band is a fitting.
- **A low fore-and-aft crest**, nose to nape, standing ~0.25 head height, **straight-topped, not a
  plume**. That is the vertical the tier table asks for, and it is visible over a formation.

**Duplicate-edit from:** `t4_open_helm` for the cap shell. **Do not oversize it** — it already
stands 46.4 mm off the skull at ×1.00, three-quarters of the 60 mm float cap, and the t2 job is that
the outline widens **at the chest**, not at the head.

**Never:** never cover the **mandible** or the **eye sockets** — the frozen ruling makes the bare
skull the race's identity (*"skeleton lord guy looks good"*, and the base unit ships deliberately
bare-skulled). No visor, no full face, no eye slit. **No bat wings, no cathedral spires, no gothic
finials, no crown-and-scythe wight-king, and purple is banned from this race outright.**

---

## 9. THE ORDER OF WORK

1. **Head first, and render it alone.** Kill the bear muzzle and ears, rebuild from the orc head,
   render at 96/64/44 px beside the orc. If the head is not right, nothing downstream matters.
2. **The hide sheet second**, to the §4.3 recipe, and **measure the mean and the frac-below-L40**
   before rendering. sRGB bytes, not linear.
3. **The cloth third** — cloak, apron, bindings. Re-measure; this is the step that clears the gate.
4. **The yoke and the helm fourth**, together, since both are outline work above the shoulders.
5. **The three helmets** are independent of the Tegnar and can run in parallel; each is a
   duplicate-and-edit of a piece that already exists.
6. **Renders must show the shipping state** — isolated to the export set, framed under the brim,
   before it goes anywhere near his eye.
