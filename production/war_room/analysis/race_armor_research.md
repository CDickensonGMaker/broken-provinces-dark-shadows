# RACE ARMOUR RESEARCH — four unique armour languages, built from real traditions

**2026-08-24. Architects: game-designer + writer.** Written under Caleb's order:
*"every race gets unique armor types that suit them"* and *"do more research on the races online
too before making things."*

Canon read first, never invented over: `D:\Projects\CatacombsOfGore\docs\world_story_bible.md` ·
`production\ROSTER_PLAN_2026-08-19.md` · `production\war_room\synthesis.md` ·
`production\CHARACTER_PIPELINE_TODO.md` · the four per-race `assets\models\units\*\README.md`.

This document is the **armour design law for the three non-human races**, plus the two mounts.
It is written so a modeler can build from it without asking a question. Every reference anchor is
named and real; every value number is measured off this project's own shipped instrument.

---

## 0. THE SHARED LAWS THIS DOCUMENT OBEYS

These are not new. They bind every proposal below and are restated so nothing here can quietly
violate them.

| law | source | consequence for armour |
|---|---|---|
| **An upgrade invisible at 44 px is not an upgrade** | synthesis §IV.3 | every tier step must change **outline or value**, never texture alone |
| **Equipment owns the SILHOUETTE, veterancy owns the CARD** | synthesis §IV.2 | armour is the only per-man visual change |
| **Faction colour is an ACCENT, never a garment** | synthesis §IV.7 | body goes to hide, bone, leather, undyed fibre; colour concentrates in one small area |
| **Two purchasable steps maximum per unit** | synthesis §III | three tier plates per race is the ceiling, not five |
| **The sheet serves the model** | Caleb 8/18 | design from reference; recolour, extend or replace cells freely |
| **Equipment variants are BAKED, never runtime-swapped** | synthesis §IV.6 | each tier is its own object set on the shared rig |
| **Additive objects only** | per-race READMEs | the 263/262/958/34 body fingerprint is invariant; armour is new mesh objects bone-parented, exactly as the lizard snout and tail already are |

**The measured value gates (corrected instrument, 8/18):**

| register | gate | benchmark |
|---|---|---|
| flesh unit | `luminance_ref` **89.1**, roster mean floor **74.1**, frac below L40 ceiling **20.2 %** | human spearman: mean 90.0, contrast 8.97:1, frac<40 0.157 |
| bone unit (`"bone_texture": true`) | contrast **≥5:1**, spread **≥110**, mean **≥100** | skeleton lord: mean 118.6, spread 175.6, contrast 5.31:1 |
| currently shipping | orc 73.4 (FAILS floor, frac<40 0.307) · lizard 88.6 · undead 118.6 | orc's failure is pre-existing and awaits Caleb |

**Read the gate table as a design constraint, not a QA step.** The orc already fails the dark-blob
gate. Any horde armour proposal that adds more dark iron makes that worse; any that adds a light
value fixes it. That single fact drove the horde palette below.

---

## 1. THE UNDEAD — the armour of the dead, worn by the dead

### 1.1 Identity from canon

The bible gives an **undead continent** ruled by **Lord Baron Viktor and his wife Isolde**, a
ruling *pair*; the mass armies are **brainless zombies and ghouls** while **royalty are smart**;
and their **daughter Vespera** rebelled and ran **west on the same continent**, growing a third
faction of **passive undead with real intelligence** — she thinks the arrangement is *unfair* and
is trying to give enlightenment to all undead.

Two sub-identities follow directly, and they are ideological opposites, not colour swaps:

* **VIKTOR'S LEGIONS (east).** An aristocracy that has ruled long enough to have *ceremony*. Its
  armour is not protection — a skeleton does not need protection — it is **rank made visible on a
  body that has none**. This is the entire design key.
* **VESPERA'S WESTERN DEAD.** The faction that says the crown's hierarchy is unfair. Its visual
  argument must be that **it wears no rank at all.** Grave-clothes, not regalia.

The shipped skeleton warrior (`ud_skeleton_body`, 434 tris, 518 whole, mean 118.6) was approved by
Caleb — *"skeleton lord guy looks good"* — and is **FROZEN**: silhouette, proportions, head.
Everything below is additive to that figure. It is also deliberately **bare-skulled**, because a
helm hides the palest identifying element on the figure; rusted helms go to the LINE tier instead.
That ruling stands and shapes the tier ladder.

### 1.2 Reference anchors

| anchor | what it is | what it contributes |
|---|---|---|
| **Qin Shi Huang's stone armour pits** (Xi'an, 1998) | 80+ sets of **limestone** armour, 600+ plates per set, laced with **bronze wire**, plus 40 helmets and horse armour. Stone copies of real leather and iron-scale harness — **never wearable** | **THE CENTRAL IDEA.** Armour manufactured *for the dead*, at industrial scale, that could never function. Viktor's legions wear grave-goods armour: correct in every detail, useless as protection, and that is the point |
| **Han jade burial suits** | thousands of jade plaques sewn with wire; **gold thread for emperors, silver for princes, copper for their children, silk for lesser nobles** | A **rank ladder encoded in the lacing metal** — a ready-made, canon-shaped tier system for a court that ranks its dead |
| **Sutton Hoo & Vendel/Valsgärde helmets** (c. 550–790) | tinned copper-alloy **pressblech** foil panels of warriors and beasts, silver wire inlay, garnet cloisonné, crested comb, brow-and-nose creature masks. Derived from **late Roman parade helmets** — status signals, not battle gear | The **crest** and the **foil-panelled band**: two silhouette devices that read at 44 px and are unmistakably not gothic. Also confirms the "ceremonial armour on a burial figure" logic historically |
| **Illerup Ådal / Nydam bog deposits** | captured war-gear sacrificed into lakes; the acid dissolved the iron out of mail rings, leaving only **the coherent rust shell that first formed on the surface** | The **rust register with a reason**: undead metal is a *shell of a thing that was iron*, hollow, ochre, structurally gone. Not "brown metal texture" — a described material |
| **Transi / cadaver monuments** (from the 1380s, ~200 years popular) | tomb effigies of an emaciated or decomposing body, **eyes closed**, against the gisant tradition of full dress and eyes raised in prayer | **Vespera's entire register.** The transi is the memorial that refuses the honours. Her dead are shrouded, eyes closed, unarmoured — grief, not menace |

### 1.3 The armour language

**Silhouette words — Viktor's legions:** *crested · panelled · plated in slabs that do not fit a
body without flesh · vertical · standing at attention.*
The legion's silhouette gag is that the armour was cut for a **living man**, and there is no longer
a man inside it. Breastplates hang a hand's width off the ribs. Pauldrons sit too wide. Straps have
gone slack. At 44 px this reads as an outline **wider than the bone figure inside it**, with visible
gaps of background between plate and body — which is a silhouette no other race on this board has.

**Silhouette words — Vespera's dead:** *wrapped · soft-edged · unbroken · empty-handed.*
A shroud, not a garment. The outline is one continuous tapered column with no shoulder furniture at
all. Nothing on the outline says "soldier," which is precisely the argument she is making.

**Materials:**

| element | Viktor's legion | Vespera's dead |
|---|---|---|
| body plate | **stone-pale plaque scale** laced in rows (the Qin logic — plates cut for burial, never hardened) | none |
| torso covering | over-large iron cuirass, hollow rust shell (Illerup) | linen winding-sheet, wound and pinned |
| head | **bare skull** at LINE tier per the frozen ruling; crested band helm above it (Vendel) | bare skull, cloth hood pushed back |
| lacing / seams | **silk → copper → silver** by rank (jade-suit ladder) | hemp cord, single knot |
| accent | verdigris'd bronze fittings, one garnet-red cabochon on the crest | none — her only accent is the **absence** of one |

**Value & colour register.** Undead ships to the **bone gate** (mean ≥100, spread ≥110, contrast
≥5:1) and already measures mean 118.6 / spread 175.6 / 5.31:1. The armour must not sink that.

* **Bone stays the brightest thing on the field.** L 150–200 highs on the skull and ribs. This is
  the race's identity at 44 px: a pale figure on a dark board.
* **One dark step only:** the iron/stone plate at L 55–75. Do not add a second dark. The undead's
  frac-below-L40 is already 0.335 (the voids *between* bones do that work); more black closes the
  read.
* **Verdigris (approx. RGB 92 128 112) is the undead's only chroma** and it appears on fittings,
  never on a garment. It separates cleanly in hue from the horde's olive and the lizard's dorsal
  olive because it is **cool** where both of theirs are warm.
* **Vespera's faction desaturates one step further:** linen at L 130–150, no metal at all, no
  verdigris. Her faction is legible as *the undead race with the metal taken off*.

**Tier steps (three, per the two-purchasable-steps law):**

| tier | pieces | 44-px job |
|---|---|---|
| **t1 — Risen** | nothing but grave-cloth scraps at the hip; bare skull | the smallest outline of the four races; a thin pale stick |
| **t2 — Barrow-Sworn** | over-large rust-shell cuirass + rusted nasal helm (the LINE-tier helm the frozen ruling reserves) | outline **widens at the chest**; a dark bar appears across the pale figure |
| **t3 — Grave-Goods Legion** | plaque-scale skirt + crested band helm + wide pauldron shelf | outline gains a **horizontal shoulder shelf and a vertical crest** — the two most legible additions available at this size |

Vespera's faction uses **t1 and a single alternate t2 (Shrouded)**: full winding-sheet, no metal,
no helm. She has no t3 by design. That is a mechanical statement of her ideology and it saves an
entire tier's geometry.

### 1.4 What the undead must NEVER borrow

**Vampire Counts.** No bat-wing motifs anywhere. No cathedral-spire shoulder architecture. No
cloaked aristocrat-vampire silhouette, no high collar framing the head. No crypt-ghoul hunch. No
scythe-and-crown wight-king. No black-and-purple heraldic register — **purple is banned from this
race's palette outright**, because it is the single fastest tell. Viktor and Isolde are a ruling
*pair* in a *court*, not a Gothic-horror count; the Warhammer register is the one thing that will
drag them straight back into the thing the scrub exists to remove. Also: **no gravestone props on
the model.** Warhammer's undead carry the graveyard with them; ours carry the *funeral*.

---

## 2. THE HORDE — dwarf armour on the wrong bodies

### 2.1 Identity from canon

The bible is unambiguous and it is the best gift any of the four races got: the goblins **came up
through the lower caves**, the hold has **seven layers with Kazan's Span at its middle**, and the
dwarves now hold only **the top two**. The goblins want to feed the dead dwarf king to **Skarrag the
Devourer** so he absorbs the power, and the dwarves hold **a large stash of soulstones**.

So: **the horde occupies five of seven levels of a working dwarf fortress — its forges, its
armouries, its ore, its finished stock — and cannot make any of it.** They hold the means and not
the craft. This is the design key and it is worth more than any invented origin, because it
produces an army that is *better equipped than it should be and worse fitted than anything on the
board.*

The consequence nobody has written down yet: **an orc army that is uniformly equipped.** They did
not scavenge piecemeal off battlefields — they took a **quartermaster's stores by the crate**. Fifty
identical dwarf breastplates, all the same pattern, none of them the right size. That is a horde
identity no fantasy army has, and it is canon-derived rather than invented.

### 2.2 Reference anchors

| anchor | what it is | what it contributes |
|---|---|---|
| **Munition armour** (15th–17th c.) | mass-produced armoury stock: **standard pattern, interchangeable pieces**, unhardened iron of variable carbon, no decoration, often **black-painted**; pikeman's corslet = breastplate + tassets + broad-brimmed pot | **The dwarf hold's armoury stock itself.** Explains uniformity without craft, gives the horde a genuinely surprising "regular army" read, and the black paint gives a value the orc palette can use |
| **Maximilian fluted plate** (early 16th c.) | dense parallel **fluting that stiffens plate like I-beams**, letting thinner metal resist buckling and deflecting glancing blows; ridging runs from helmet comb to sabatons | **The dwarf craft, in one legible detail.** Dwarf-made plate is fluted and geometric. It is also the thing the orcs destroy: see the corruption rules below |
| **The Kelly gang armour** (1880) | **plough mouldboards** — farm iron — heated and beaten straight over a green log, cut and **riveted** into helmet, breast, back and shoulder pieces. 36–44 kg, up to **6 mm** thick, **narrow eye slit**, helmet immobile so the wearer pivoted his whole body | **The orc-made half.** Field-forged farm iron, absurdly overweight, riveted not fitted, with a slit visor that costs vision. Also the best 44-px head read available: a featureless box with one dark horizontal bar |
| **Erzgebirge miner's habit** | **Arschleder** (greased rump-leather), **Bergkittel** jacket, **Kniebügel** knee-pads, white linen **Fahrhaube** hood under the cap; Kutná Hora miners wore standardised uniform where German miners wore local dress | **The goblin's dress, whole.** Goblins live *in* the mine. They wear the mine's clothes — and the hood is a superb small-scale silhouette |
| **Medieval sapping practice** | zig-zag saps, timber props fired to collapse a wall, and the diggers screened by **wicker U-shaped mantlets on wheels**, pavises and gabions | **Goblin siege kit and goblin ranged cover.** Wicker is light, cheap, unmistakably not metal, and gives goblins a wide flat silhouette element the orcs never get |

### 2.3 The armour language

**Two bodies, two opposite reads.** This is the section's most important finding, and it inverts
the obvious assumption:

* **ORCS wear dwarf gear that does not fit.** Ragged, wide, asymmetric, mismatched.
* **GOBLINS wear dwarf gear that fits perfectly.** They are the same size the hold was built for.
  Tidy, matched, complete, *small*.

Goblins are not shrunken orcs. **Goblins are the ones the fortress was made for.** At 44 px the
horde therefore fields two silhouettes that could not be confused: a wide ragged slab and a small
tidy block — and the joke lands without a word of text.

**The six corruption rules — how dwarf-made becomes orc-worn.** These are mechanical, and a modeler
applies them without judgement calls:

1. **Cut down, never re-forged.** A dwarf breastplate is short and broad. On an orc it covers half
   the chest. Solution the orcs actually reached: **two dwarf breastplates laced side by side**, or
   one worn as a single **pauldron**. Asymmetry is the rule, not decoration.
2. **The fluting runs the wrong way.** The dwarf's flutes are vertical and parallel. On a re-cut,
   re-riveted orc plate they run **diagonally, or across, or two panels disagree.** One detail,
   entire theme.
3. **Rivet pitch tells you who did it.** Dwarf work: an even row. Orc work: **wherever the hole
   would take.** Same plate, two rivet languages, visibly adjacent.
4. **Straps become lashings.** Buckles are gone; hide rope and knotted cord replace them.
5. **The maker's mark stays on — upside down.** One texel of story. Free.
6. **Nothing is painted over.** The dwarf's black munition paint is still there, worn through to
   bright iron on every edge the orc's bulk rubs. That wear-through is where the horde gets its
   light value, and it is the fix for the failing dark-blob gate.

**Silhouette words — orc:** *slab-shouldered · asymmetric · lashed · overloaded · one flat plane
across the chest.*
**Silhouette words — goblin:** *hooded · complete · compact · low · a small dark box with a bright
rim.*

**Value & colour register.** The orc currently measures **mean 73.4 against the floor of 74.1** with
**30.7 % of body texels below L40.** It is a dark blob and adding iron makes it darker.

* **The bright-iron wear-through is not flavour, it is the gate fix.** Edge-wear at L 160–190 along
  every plate boundary, rivet head and rim. It raises the mean, it raises contrast, and it is the
  most historically honest thing on the model.
* Black munition paint at **L 40–55** — dark, but now bounded by bright edges instead of bleeding
  into the green.
* Orc skin stays the shipped **(84, 107, 60)** olive. **The armour must never approach that hue** —
  it is iron and leather only, so the body reads as body.
* **The horde's accent is BRASS/LATTEN (approx. RGB 176 141 62)** on the dwarf edging the orcs
  didn't strip. Warm, metallic, tarnished. It is the only saturated colour on the race, it appears
  in edging strips 2–4 px wide, and it separates the horde from the undead's cool verdigris at a
  glance.
* **Goblins run lighter overall** than orcs — the miner's habit is greased brown leather (L 90–110)
  and a **white-linen hood (L 170+)**, which is why the goblin never inherits the orc's gate problem
  and why the hood is the right head piece rather than a helm.

**Tier steps:**

| tier | ORC | GOBLIN | 44-px job |
|---|---|---|---|
| **t1 — Pit-Risen / Delvers** | hide kilt, warpaint band, one lashed plate scrap | miner's habit: Bergkittel, rump-leather, hood | orc = bare wide torso; goblin = small brown hooded blob |
| **t2 — Crate-Kit** | two mismatched dwarf breastplates laced side by side; slit-visor box helm (Kelly) | complete matched dwarf munition corslet + broad pot | orc gains an **asymmetric chest slab and a featureless bar-slit head**; goblin gains a **hard uniform outline and a brim** |
| **t3 — Forge-Hold** | fluted dwarf half-harness worn wrong: fluting diagonal, brass edging tarnished, a plate as pauldron | full fluted dwarf harness, correctly fitted, plus a **wicker pavise** on the back | orc widens further and gains a brass rim-line; goblin gains a **flat rectangle behind the body** — a silhouette element no other race has |

**Note for the modeler on goblin helms.** Caleb's eye already ruled *"goblin t4/t5 helms swallow the
head."* This ladder answers that: the goblin's t1–t2 head is a **hood and a broad-brimmed pot**, both
of which sit *around* the skull rather than over it, and t3 keeps the same brim. No enclosed helm is
proposed for goblins at any tier.

### 2.4 What the horde must NEVER borrow

**Orcs & Goblins.** No jagged spiked pauldrons — **the spike is the number one tell**, and our
horde's shoulder is a re-riveted dwarf plate, which is the opposite idea. No bright red-and-yellow
chequer. No crude tribal glyph banners. No comedy-curved tusks pushed forward past the lip (the
shipped orc's tusks are already restrained; keep them there). No squig menagerie, no fungus, no
"crude but characterful hand-made scrap" register at all — **our horde's gear is factory-made and
they did not make it**, which is the exact inverse of the Warhammer premise and the whole reason
this identity is defensible. And no goblin-as-cowardly-vermin read: these goblins **took five levels
of a dwarf hold**, and they should look like the professionals who did it.

---

## 3. THE LIZARDMEN — what a fen forges, grows and harvests

### 3.1 Identity from canon

The shipped names are already original and already tell us the culture: **Dreadfen** (a region, a
castle, a village), **Mistfen Hunters**, **Sunscale Vanguard**, **Fenrunner**, **Scaleguard**,
**Fen Behemoth**, **Raptor Rider**. The roster plan's audit noted these *"came out best — already
read as original."* The name-field is **fen, mist and marsh**, with **Sunscale** as the single
elevated, elite, sun-facing exception.

The shipped model is a plantigrade lizard on the human rig with an **extruded-loop snout** (16
verts, own object) and a **leg-tube tail on `tail_01..04`** (21 verts, own object), 577 tris whole,
mean 88.6, olive dorsal over pale belly. That is the body all of this hangs on, and the tail bone
chain is **already authored** — which matters enormously for the mount proposal in §3.5.

### 3.2 The design question, answered: forge, grow, or harvest

A marsh has no ore mountain, no charcoal forest to spare, and nowhere dry to site a bloomery. But it
has one thing, and it is real: **bog iron** — iron oxide precipitated in wetlands, the ore that
armed Iron Age northern Europe. It is low-grade, slow to accumulate, and gathered in small
quantities.

That gives the race a **three-register material economy** that is a culture rather than a texture
list:

| register | what it is | who wears it |
|---|---|---|
| **HARVEST** — taken whole from an animal | crocodilian hide plates, turtle shell, tooth, spine, horn | everyone; the base layer of the whole army |
| **GROW** — cultivated and worked fibre | woven reed, plaited fibre cord, quilted marsh-cotton, **sealed with bitumen** | the line troops; this is the bulk of the army's actual armour |
| **FORGE** — bog iron, scarce and hoarded | edges, spearheads, and a scale cuirass on the elite only | **Sunscale only.** Iron is a rank, not a material |

**"Iron is a rank"** is the single sentence that makes this race unique on the board. The humans buy
armour, the horde looted a warehouse of it, the undead were buried in it — the lizardmen **ration**
it.

### 3.3 Reference anchors

| anchor | what it is | what it contributes |
|---|---|---|
| **Roman-Egypt crocodile-skin armour** (3rd c. AD, from grottoes near Manfalut; British Museum) | a **helmet and cuirass of crocodile hide**, from a region where the crocodile was worshipped; worn in the ceremonies of the local crocodile cult | **The HARVEST register, historically real.** Scale armour that is literally a reptile. It is also *ceremonial and religious*, which hands the Sunscale a priesthood register without inventing one |
| **Kiribati coconut-fibre armour** (mid-19th c.) | dense woven **coconut-sennit** cap, cuirass, backplate, jerkin and leggings; helmet made from an entire **porcupinefish** dried into a spined shell; weapons of coconut wood grooved and lashed with **shark teeth** | **The GROW register, and the best non-European armour silhouette on earth.** Woven fibre body + spined animal helmet + tooth-set blade. Nothing about it can be mistaken for anything European |
| **Ichcahuipilli & tlahuiztli** (Mesoamerica) | quilted unspun-cotton jacket **1.5–2 fingers thick**, thigh-length, sleeveless, laced at the front or pulled over; elite warriors wore a full-limb war suit of **feathers sewn to a backing**; the **macuahuitl** is the obsidian-edged slashing club | Quilted-armour construction that stops blunt trauma, slashes and darts. **And it is already canon here** — `macuahuitl` is in this project's shipped lizard weapon list |
| **Ma'dan / Marsh Arabs** (southern Iraq, ~5,000 years) | reed **mudhif** halls, reed **mashuf** canoes **coated in bitumen**, few possessions, everything made of the marsh | **Bitumen is the fen's lacquer.** Pitch-blackened reed and hide is the culture's finish, its waterproofing and its colour — and it explains why the race can be dark without being a blob |
| **Bog iron** | wetland-precipitated ore, the basis of Iron Age northern European smelting | The reason iron exists here at all, and the reason there is not enough of it |

### 3.4 The armour language

**Silhouette words:** *layered · overlapping downward · fringed at the hem · low-slung · long behind.*
The lizard's outline already ends in a tail no other race has. Armour must **not cover the tail
root** — the tail is the race's free 44-px identifier and burying it wastes the model's best asset.
Every armour piece therefore terminates above the croup, and the skirt is split at the back.

**Materials, by register:**

| element | HARVEST | GROW | FORGE (Sunscale) |
|---|---|---|---|
| torso | crocodilian hide plates, overlapping down | quilted fibre jacket, ~2-finger thick, laced at front | bog-iron scale over the quilt |
| shoulder | a single large turtle-shell scute | woven fibre roll | iron lamellar tab, one row |
| head | tooth-and-jaw fillet; **no enclosed helm at any tier** — the snout forbids it | plaited fibre cap, bitumen-sealed | iron brow-band with a raised sun-disc |
| shield | none | **reed-bundle pavise**, tall, oval, bitumen-black | same, with an iron boss |
| finish | raw hide | **bitumen-black** | oiled iron, ochre-rust |

**Value & colour register.** Lizard ships at mean 88.6, contrast 4.74, olive dorsal over pale belly,
and there is a known open note: *"a green or teal lizardman needs the HEAD recoloured too"* — the
body-skin pass matched the head, and any hue move must carry the head with it.

* **Two values, high separation, both against olive.** Bitumen-black at **L 30–45** and bone/tooth
  at **L 175–200**. Because the body is mid-olive (~L 90) and the armour is at the two extremes, the
  race reads as *banded* at 44 px rather than *tinted* — the cheapest possible legibility.
* **The pale belly is the outline's bottom edge.** Do not armour the belly below the ribs; the
  light underside against the dark skirt is what separates this race from the horde's slab.
* **The lizard's accent is OCHRE-RUST (approx. RGB 168 96 44)** — Sunscale's colour, appearing only
  on the sun-disc brow-band and the shield boss. It is warm and it is *only on the elite*, so at a
  glance the player counts how many Sunscale are in a formation. That is a faction accent doing
  mechanical work.
* Bitumen-black is safe for the dark gate here **because the pale belly and bone fittings are
  guaranteed light neighbours.** The orc's problem was black against dark olive with nothing bright;
  the lizard's black always has a bone edge and a pale underside.

**Tier steps:**

| tier | name | pieces | 44-px job |
|---|---|---|---|
| **t1 — Mistfen** | hunter | fibre cord harness, tooth fillet, bare torso | narrowest lizard outline; the tail is the whole read |
| **t2 — Dreadfen** | line | quilted fibre jacket + reed pavise + plaited cap, all bitumen-black | outline gains a **tall oval slab beside the body** (the pavise) — instantly legible, and nothing else on the board has it |
| **t3 — Sunscale** | elite | bog-iron scale over the quilt, crocodile-hide skirt, iron brow-band with sun-disc | outline gains a **hem-fringed skirt and a bright warm dot at the head** — the only ochre on the race |

### 3.5 THE MOUNT — the fen-drake, proposed

Caleb granted the council this call. The open item in `CHARACTER_PIPELINE_TODO` is *"Fen drake vs
true bipedal raptor (Tegnar-class exception) — not blocking."*

**PROPOSAL: the fen-drake is a semi-erect quadruped monitor — a horse-clone in topology,
a crocodilian in proportion. Not a bipedal raptor.**

**Reasoning, in the order it decided the question:**

1. **The ur-donor economy is the loudest argument.** The decree names the horse as the mount
   ur-donor and the fen-drake explicitly as one of its five clones. A bipedal raptor is not a
   reproportion of a quadruped — it is a **new rig, a new locomotion set, and a new animation
   library**, and it is the only proposal on this list that would cost a whole clip family. The
   horde and the human cavalry are both waiting on the same horse. **A bipedal mount is one asset
   that costs four.**
2. **The lizard race already owns a four-bone tail chain.** `tail_01..04` exist, are weighted, and
   are proven on the shipped spearman. A quadruped drake inherits that chain **for free** and gets
   its single best silhouette feature at zero rig cost.
3. **The 44-px differentiator must be in the OUTLINE, not the size.** Two horses of different
   absolute size look identical when they are never side by side. The drake needs an outline
   element the horse does not have, and the tail is exactly that: the horse's outline **stops at
   the croup** with a hair tassel; the drake's outline **continues rearward as a solid horizontal
   mass** at hock height, roughly as long again as the body. That is the whole read, and it is
   already paid for.
4. **The real animal supports it.** Monitors are **semi-erect** — neither sprawled like a small
   lizard nor upright like a mammal — with limbs set more vertically than smaller varanids, a stout
   bowed leg, and a **tail that is roughly half the total length** serving as fat store, weapon and
   balance. A Komodo runs to 3 m and ~70 kg. Scaled to carry a 1.8 m rider, the "high walk" posture
   is a real gait, not an invention, and it is a horse-like enough carriage for a rider to sit.
5. **The rejected alternatives, and why.** *Giant salamander* — too low and too smooth; at 44 px it
   is a log with a rider balanced on it, and the rider's legs would clip the ground. *Giant newt* —
   same, plus a wet-smooth surface that gives the modeler nothing to read. *Marsh strider / wading
   bird* — the best-looking option and the one to revisit if Caleb ever wants a Tegnar-class
   exception, but it is bipedal, it needs its own rig and gait, and its thin legs vanish at 44 px,
   which is the opposite of what a mount is for. *True bipedal raptor* — same rig cost, plus it
   drags the race toward the jungle-dinosaur register that §3.6 bans.

**The spec, as numbers off the horse:**

| dimension | human horse (ur-donor) | **fen-drake** | why |
|---|---|---|---|
| withers / shoulder height | 1.60 m | **1.15 m** | semi-erect carriage; the rider sits low, which is *correct* for a marsh animal and makes the lizard cavalry visibly lower than human cavalry |
| body length, nose to croup | 1.00× | **1.35×** | elongated trunk, the varanid body plan |
| **tail beyond the croup** | tassel only | **1.10× the body length**, tapering, carried at hock height | **THE READ.** Solid horizontal mass behind the rider |
| leg length ratio | 1.00× | **0.62×** | short, stout, bowed; the "high walk," not a sprawl |
| leg splay from the midline | 1.00× | **1.45×** | the wide track that says *reptile* from the front |
| barrel depth | 1.00× | **1.20×** | deep, slab-sided is correct here where it was wrong on the horse |
| neck | arched, lifted | **level, thick, carried forward** | removes the horse's most recognisable curve |
| head | tapered, fine | **broad wedge, 1.30× width** | the varanid skull |
| surface | hide | **dorsal ridge crest, 5–7 triangular scutes** | one more outline element, ~14 tris |
| tri budget | horse 633 KB GLB class | **target ≤ 520 tris body + ~40 tail + ~14 crest** | below the horse, because the drake carries less detail on the leg |

**Colour:** bog-black dorsal (L 35–50) fading to a pale throat and belly (L 130+), matching the
lizardman's own dorsal/ventral law so mount and rider read as one culture. **No barding at any
tier** — the fen has no iron to spare for a mount, and an unarmoured mount under an armoured rider
is a legible statement of the "iron is a rank" law.

**One-line brief for the modeler:** *take the horse, drop it to three-fifths leg length, splay the
track, deepen and lengthen the barrel, level the neck, broaden the head to a wedge, add the
`tail_01..04` chain the lizardman already has, and put a low crest down the spine.*

### 3.6 What the lizardmen must NEVER borrow

**Lizardmen / Seraphon.** No Aztec-temple-in-the-jungle register: **no gold, no turquoise, no
step-pyramid iconography, no feathered head-crest.** No gold pectoral discs. No cold-blooded
star-priest theology, no floating serpent-gods, no glyph-plates. Critically: **ours are FEN, not
JUNGLE.** The palette is bog-black, bone and olive; gold and turquoise are banned outright as the
fastest tells. And no giant-toad or dinosaur-menagerie mount roster — **one mount**, the fen-drake,
plus the Fen Behemoth the roster already names.

*(Note: the Mesoamerican anchor in §3.3 is the* construction *of quilted armour and the tooth-edged
blade — both of which this project already ships. It is not a licence to bring the visual register.
Quilted jacket: yes. Feathered war-suit and gold: never.)*

---

## 4. THE TEGNAR — eight feet of horde, on a horse to match

### 4.1 Identity from canon

The bible: **eight-foot bear-men riding huge horses**, a **Genghis-horde conquest culture** drawn
from **The Lost Regiment's monstrous hordes**. They **take whole swaths of continents and keep
subject peoples.** They live **south of the dwarf fortress**, past **mountain passes**, and the
in-game desert is their **furthest outcropping — a scouting camp.**

**"They keep subject peoples" is the line to build on.** The Tegnar are not a monster race. They are
a **conquest state**, and the visual consequence is enormous: their armour is not theirs. It is
**tribute** — plates, lacings and cloth taken from a dozen conquered peoples and laced into one
harness because lamellar is the one construction that will accept any plate anyone can make. A
Tegnar's cuirass is a **map of everywhere he has been.**

### 4.2 Reference anchors

| anchor | what it is | what it contributes |
|---|---|---|
| **Forstchen's Tugars & Merki** | **nine-foot** aliens built on the Mongol horde; **nomadic, riding huge horses bred from Earth stock**; **only primitive weaponry — swords, lances and powerful bows — and they reject anything resembling guns**; the Merki are the same race who later *do* adopt gunpowder and train human slaves to fight | **The direct influence Caleb named.** Two hard rulings fall out: the Tegnar carry **no firearms** (which also protects the human musket's exclusivity per D2), and the **bred-huge horse is canon in the source**, not our invention. The Merki also model a future arc: the horde that starts using what it conquered |
| **Mongol lamellar** | small rectangular plates of hardened leather, iron or bone **laced in overlapping horizontal rows**; leather **boiled hard then coated in lacquer or bitumen** for waterproofing and rigidity; deliberately **light, for mobility** | **The construction that solves the Tegnar.** Lamellar accepts any plate from any source — the tribute idea made physical — and it gives the race its silhouette signature (see below) |
| **Khatangku dehel** | the steppe brigandine: plates riveted to the **inside** of a fabric coat, only the rivet heads showing | The Tegnar's *soft* tier: a coat that looks like cloth and is not. Gives a light-value tier that lamellar cannot |
| **Mongol horse barding** | the horse armoured **in five parts, including the forehead**, in the same lamellar as the rider; Sarmatian and Persian cataphracts covered both rider and mount in scale or lamellar over mail | The mount's armour is the **same banded construction as the rider's** — a horde column reads as one continuous banded mass |
| **Mongolian horse, measured** | **12–14 hands (122–142 cm)**, stocky, **short strong legs, large head**, 500–600 lb | The crucial corrective: **real steppe horses are small.** So the Tegnar mount cannot be "a Mongol pony" — the bible says huge, Forstchen says bred huge. The proportions to borrow are the **large head and short legs**, at a size that is not steppe at all. §4.4 does exactly that |
| **Destrier, measured** | **14–15.2 hands (1.42–1.57 m)**, short strong back, deep chest, powerful hindquarter, 450–550 kg — distinguished from a riding horse by **strength and training, not height** | The corrective for our own horse: **our 1.60 m ur-donor is already at the very top of the real destrier range.** The Tegnar mount is therefore a fantasy animal by definition, and its scale factor must be justified by the rider, not by history — which §4.4 does |

### 4.3 The armour language

**THE SILHOUETTE SEPARATION — the finding that matters most in this document.**

The horde and the Tegnar are both "big brutal melee races." Left alone, they collapse into each
other at 44 px. They must be given **opposite construction languages**, and the references hand
them over cleanly:

> **The horde's torso is a PLATE SLAB — one flat plane, hard-edged, asymmetric.**
> **The Tegnar's torso is HORIZONTAL BANDS — five to seven lacing rows, symmetric, repeating.**

That is a difference legible at 44 px, at any value, in any colour, and it survives being squinted
at. Enforce it: **the horde never gets a laced row and the Tegnar never gets a single large plate.**

**Silhouette words — Tegnar:** *banded · shaggy-hemmed · shoulder-heavy · tall · standing over
everything else on the board.*

The second read is **fur.** They are bear-men, and if armour covers them they become large men in
armour. The law: **armour covers the torso only.** Shoulders, upper arms, thighs and the head are
fur, and the armour's hem is deliberately ragged with fur breaking past it at neck, cuff and skirt.
At 44 px the outline is a **hard banded box with a soft fringed edge** — nothing else on the board
has that combination.

**Materials:**

| element | detail |
|---|---|
| torso | **lamellar**, 5–7 visible rows, plates of **mismatched origin** — iron, bone, boiled hide, one row of something bronze — laced with hide cord |
| finish | **bitumen-lacquered** boiled leather; a hard low-gloss black-brown |
| shoulder | **no pauldron.** A fur mantle and a single tribute plate lashed at the point of one shoulder only |
| head | **open.** A brow-band or a laced skullcap over the ears; the muzzle, jaw and ears are never covered. Faces are this race's whole personality |
| belt | broad, with a hanging row of tribute tokens — a plate from each conquered people |
| weapons | **sword, lance and a heavy recurve bow. NO FIREARMS, EVER.** Forstchen's hordes reject them and D2 keeps the musket human-exclusive |

**Value & colour register.**

* **Fur is the base value and it must be dark-warm but not black:** L 60–85 at the shipped-orc
  brightness or a touch above. The Tegnar cannot repeat the orc's dark-blob failure, and fur covers
  more of this body than any garment covers any other race's.
* **Lamellar rows are the light step:** each plate rimmed at **L 140–170** where the lacing has worn
  the lacquer off the edges. The rows therefore read as *bands of light* against dark fur — which is
  precisely the silhouette signature §4.3 requires, delivered by value rather than geometry.
* **The Tegnar accent is BONE-WHITE and BLOOD-OCHRE**, and it lives on **one thing only: the
  standard.** A horse-tail standard with a bone-white tuft is the horde's identity at any distance,
  and standards are already a shipped concept (`war_standard` is in the undead armory list).
* **No blue, no purple, no green.** Blue and purple are the human and undead registers; green is the
  horde's. The Tegnar own **brown, bone and ochre** and nothing else.

**Tier steps:**

| tier | name | pieces | 44-px job |
|---|---|---|---|
| **t1 — Outrider** | scout | fur and hide only, a single lashed tribute plate at one shoulder | tallest bare outline on the board; pure silhouette scale |
| **t2 — Umen Rider** | line | 5-row lamellar cuirass, bitumen-black with worn bright rims, broad tribute belt | the **banded torso** appears — the race's signature, and the moment it stops being confusable with the horde |
| **t3 — Standard-Sworn** | elite | 7-row lamellar down to the thigh, laced skullcap, fur mantle, **horse-tail standard** | the bands extend down the leg and the outline gains a **vertical pole with a pale tuft** above the head — visible over an entire formation |

### 4.4 THE MOUNT — the Tegnar heavy horse, specified

**Caleb's ruling today: the Tegnar mount is a LARGER HORSE than the human horse.** The decree
already names it a reproportion of the same ur-donor, so this is a scale-and-proportion spec, not a
new animal.

**Deriving the scale factor from the rider, which is the only defensible method:**

* Human unit stature (measured, shipped): **1.80 m**. Tegnar: **8 ft = 2.44 m**.
* **Linear factor: 2.44 / 1.80 = 1.355×.**
* Mass scales with the cube: **1.355³ = 2.49×** the rider load, before armour.
* A horse's carrying capacity scales with its own cross-sectional bone and muscle area — the square
  of linear size. To carry 2.49× the load, the animal needs √2.49 = **1.58×** linear on a
  like-for-like build, which is absurd (a 2.5 m withers).
* **The build absorbs the difference.** This is exactly what the destrier research says: warhorses
  were *"distinguished by their strength, musculature and training, rather than their size"* —
   450–550 kg at only 1.42–1.57 m, achieved through a short strong back, deep chest and powerful
  hindquarter. The Tegnar mount does the same thing one step further: it takes a **moderate linear
  increase and a heavy reproportion**, rather than a giant.

**THE SPEC — 1.30× linear, plus reproportion.** Do not scale uniformly; the second column is what
makes it read.

| dimension | human horse | **Tegnar mount** | factor | note |
|---|---|---|---|---|
| withers height | **1.60 m** | **2.08 m** | ×1.30 | rider's eye then sits ~3.4 m off the ground vs the human lancer's ~2.4 m |
| barrel depth | 1.00× | **1.50×** | ×1.30 linear **×1.15 relative** | the deep chest, exaggerated past the destrier |
| leg length (as a share of withers) | 1.00× | **0.90×** | relative | **shorter legs relative to body** — the Mongol horse's measured build, and it drops the belly line toward the ground |
| cannon-bone / lower-leg thickness | 1.00× | **1.55×** | ×1.30 **×1.20 relative** | the load-bearing correction; thin legs under a huge body read as wrong instantly |
| head length | 1.00× | **1.50×** | ×1.30 **×1.15 relative** | *"a large head"* is the measured Mongolian-horse trait; it also fights the pony read |
| neck | arched, lifted | **thicker, set lower, carried level** | — | a lifted arched neck reads *elegant*; the Tegnar mount must not |
| croup / hindquarter | 1.00× | **1.45×** | ×1.30 **×1.12 relative** | the charge mass |
| hoof | 1.00× | **1.60×** | ×1.30 **×1.23 relative** | broad, feathered above; visible even at 44 px as a dark foot-blob |
| mane / tail hair | trimmed | **long, unkempt, falling past the shoulder** | — | the only soft edge on the animal |
| barding | none by default | **t3 only: 5-part lamellar** — chest, flank ×2, croup, **and a forehead plate** | — | the Mongol five-part scheme; same banded language as the rider |

**Net 44-px read.** The human horse is *tall-legged, light, arch-necked* — a triangle of daylight
under the belly. The Tegnar mount is *low-slung, thick-legged, big-headed, level-necked* — almost no
daylight under it, and a head that hangs forward like a hammer. **The two are distinguishable in
outline even when they are never on screen together**, which is the requirement, and the scale
difference is then a bonus rather than the only signal.

**Sanity check against the ur-donor's own failure.** Caleb's rejection of the first horse was
*"the real horse is flat as hell and looks awkward"* — barrel depth and chest/shoulder round were
the numbers that failed. The Tegnar mount **amplifies exactly those two dimensions by 15 %**, so it
is the animal most exposed to a repeat of that defect. **Build the Tegnar mount last of the five
clones**, after the human horse has passed his eye, and measure barrel depth and chest round before
anything is rendered.

### 4.5 What the Tegnar must NEVER borrow

**Beastmen, Ogres, and Kislev.** No gnarled curling horns and no chaos star — the Tegnar are not
corrupted, they are a **state**. No ogre gutplate, no belly-forward comedy silhouette, no
big-dumb-brute register at all: they conquered continents and keep subject peoples, so they read as
**disciplined**. No Kislev bear-cavalry iconography. No fur-and-skull barbarian cliché — the skulls
on a Tegnar belt would be *tribute plates*, not trophies, and that distinction is the difference
between a designed culture and a stock one.

**And the hard mechanical fences:** **no firearms at any tier** (Forstchen's hordes reject them; D2
keeps the musket human-exclusive), and **no plate cuirass ever** — a single large plate on a Tegnar
torso destroys the banded signature that keeps them separate from the horde.

---

## 5. THE FOUR RACES ON ONE LINE EACH — the separation test

If a modeler can only remember one row, this is the row.

| race | construction | outline signature at 44 px | base value | one accent | banned register |
|---|---|---|---|---|---|
| **Human** | fitted plate, tailored | smooth cuirass, clean shoulder | mid, mean 89.1 | livery on tabard/shield | — |
| **Undead** | grave-goods, over-large | **pale figure inside a wider, gapped outline; crest** | **bright**, mean ≥100 | cool **verdigris** | Vampire Counts; **purple banned** |
| **Horde** | dwarf factory plate, re-riveted wrong | **orc: asymmetric slab + slit-bar head** · **goblin: small tidy hooded box + wicker pavise** | dark, needs the **bright edge-wear** to pass | warm **brass/latten** | Orcs & Goblins; **spiked pauldron banned** |
| **Lizardmen** | harvested + grown, bitumen-sealed | **tall oval pavise beside the body; tail behind; pale belly** | mid-olive, banded black/bone | **ochre-rust**, Sunscale only | Seraphon; **gold + turquoise banned** |
| **Tegnar** | **lamellar, horizontal rows** | **hard banded box with a fur-fringed edge; tallest figure on the board** | dark-warm fur, light band-rims | **bone-white** standard only | Beastmen/Ogres; **plate cuirass banned** |

**The one collision to police:** horde vs Tegnar. Slab versus bands. Everything else separates on
value or on a unique outline element.

---

## 6. WHAT THIS SENDS BACK TO CALEB

Named, because the council does not file decisions it should surface.

1. **"Iron is a rank" for the lizardmen** — bog iron only, Sunscale only. It gives them an economy
   no other race has, and it means the lizard tier ladder tops out lighter-armoured than the
   human's. That is a balance statement as much as an art one.
2. **Goblins wear dwarf gear that FITS; orcs wear gear that doesn't.** The inversion is the best
   idea in the horde section and it is canon-derived, but it makes goblins look *better equipped*
   than orcs, which may cut against how he wants them to play.
3. **The fen-drake as a quadruped monitor, not a bipedal raptor** — recommended, on the ur-donor
   economy and the free tail chain. The bipedal raptor stays available as a later Tegnar-class
   exception if he wants one, at the cost of a whole rig and gait family.
4. **The Tegnar mount at ×1.30 linear with a heavy reproportion** (withers 2.08 m), rather than the
   ×1.355 the rider's height alone would imply. The build absorbs the difference, as it did for the
   real destrier. **Build it last of the five clones** — it amplifies the exact two dimensions his
   first horse was rejected on.
5. **Vespera's western faction has no t3 by design.** Her ideology is "no rank," so she gets t1 and
   a single alternate t2 and nothing above it. It saves a tier of geometry and says something. If he
   wants her fieldable as a full third undead faction, that decision changes.
6. **The orc's failing value gate is now a design dependency, not just a QA item.** The bright
   edge-wear on looted dwarf plate is the historically-correct fix *and* the gate fix. Adopting this
   armour language answers the open 8/18 question without brightening the approved bare-chested
   body — but it does mean the horde's t2 is the tier that repairs the race's readability.

---

## SOURCES

**Undead**
- [Stone armor pit at Terracotta Army tomb excavated — The History Blog](http://www.thehistoryblog.com/archives/28382)
- [2,200-Year-Old Stone Armor Reveals Qin Shi Huang's Legacy — Ancient Origins](https://www.ancient-origins.net/news-history-archaeology/qin-dynasty-stone-armor-0018733)
- [Jade burial suit — Wikipedia](https://en.wikipedia.org/wiki/Jade_burial_suit)
- [The Immortal Armour of China's Jade Burial Suits — HeritageDaily](https://www.heritagedaily.com/2022/03/the-immortal-armour-of-chinas-jade-burial-suits/143047)
- [How the Sutton Hoo Helmet Reveals the Power of Early English Kings — TheCollector](https://www.thecollector.com/sutton-hoo-helmet/)
- [The Helmets from Sutton Hoo and Vendel — Medieval Histories](https://www.medieval.eu/the-helmets-from-sutton-hoo-and-vendel-in-sweden/)
- [Valsgärde: The Swedish boat graves that rival Sutton Hoo — The Viking Herald](https://thevikingherald.com/article/valsgaerde-the-swedish-boat-graves-that-rival-sutton-hoo/1225)
- [Roman Iron Age weapon deposits — Wikipedia](https://en.wikipedia.org/wiki/Roman_Iron_Age_weapon_deposits)
- [Illerup Ådal — Wikipedia](https://en.wikipedia.org/wiki/Illerup_%C3%85dal)
- [Cadaver monument — Wikipedia](https://en.wikipedia.org/wiki/Cadaver_monument)
- [Memento Mori: Medieval Images of Death — Medievalists.net](https://www.medievalists.net/2023/10/memento-mori-medieval-images-of-death/)

**Horde**
- [Munition armour — Wikipedia](https://en.wikipedia.org/wiki/Munition_armour)
- [Pikeman's Armor — The Metropolitan Museum of Art](https://www.metmuseum.org/art/collection/search/22730)
- [Maximilian armour — Wikipedia](https://en.wikipedia.org/wiki/Maximilian_armour)
- [Gothic plate armour — Military Wiki](https://military-history.fandom.com/wiki/Gothic_plate_armour)
- [Armour of the Kelly gang — Wikipedia](https://en.wikipedia.org/wiki/Armour_of_the_Kelly_gang)
- [How did Ned Kelly make his armour? — History Skills](https://www.historyskills.com/classroom/year-9/ned-kelly-s-armour/)
- [Miner's habit — Wikipedia](https://en.wikipedia.org/wiki/Miner%27s_habit)
- [Mining lexicon — Erzgebirge/Krušnohoří Mining Cultural Landscape](https://www.montanregion-erzgebirge.de/en/world-heritage-experience/mining-region-for-mining-specialists/mining-lexicon.html)
- [Mantlet — Wikipedia](https://en.wikipedia.org/wiki/Mantlet)
- [Sapping — Wikipedia](https://en.wikipedia.org/wiki/Sapping)

**Lizardmen**
- [Crocodile-skin suit of armour — Google Arts & Culture](https://artsandculture.google.com/asset/crocodile-skin-suit-of-armour/MwEr3NNie7N5QA?hl=en)
- [Roman Crocodile Armor — The Archaeologist](https://www.thearchaeologist.org/blog/roman-crocodile-armor)
- [Kiribati armor — Smarthistory](https://smarthistory.org/kiribati-armor/)
- [Kiribati Coconut Armor — Ancient Origins](https://www.ancient-origins.net/history-ancient-traditions/kiribati-armor-0017548)
- [Coconut fibre armour (1941.2.74) — Pitt Rivers Museum](https://web.prm.ox.ac.uk/weapons/index.php/tour-by-region/oceania/oceania/arms-and-armour-oceania-222/index.html)
- [Ichcahuipilli (quilted cotton armour jacket) — Mexicolore](https://www.mexicolore.co.uk/aztecs/artefacts/ichcahuipilli-quilted-cotton-armour-jacket)
- [Aztec Warriors: Weapons and Armor — History on the Net](https://www.historyonthenet.com/aztec-warriors-weapons-and-armor)
- [Mudhif — Wikipedia](https://en.wikipedia.org/wiki/Mudhif)
- [Ma'dan (Marsh Arabs) — Encyclopedia.com](https://www.encyclopedia.com/humanities/encyclopedias-almanacs-transcripts-and-maps/madan-marsh-arabs)
- [Komodo Dragon Locomotion, Speed & Swimming — Komodo Guide](https://www.komodoguide.org/komodo-dragon/locomotion-and-speed/)
- [The Musculoskeletal Anatomy of the Komodo Dragon's Hindlimb — PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11718905/)

**Tegnar**
- [Tugar Horde — The Lost Regiment Wiki](https://lostregiment.fandom.com/wiki/Tugar_Horde)
- [The Lost Regiment — Wikipedia](https://en.wikipedia.org/wiki/The_Lost_Regiment)
- [William R. Forstchen's The Lost Regiment — Black Gate](https://www.blackgate.com/2025/01/10/william-r-forstchens-the-lost-regiment/)
- [Mongolian armour — Grokipedia](https://grokipedia.com/page/Mongolian_armour)
- [The Gear and Guts of the Mongol Military, Part I — Camrea](https://www.camrea.org/2017/06/08/the-gear-and-guts-of-the-mongol-military-part-i/)
- [Weapons and armor of the Mongol warriors (part two) — TopWar](https://en.topwar.ru/133596-oruzhie-i-dospehi-voinov-mongolov-chast-vtoraya.html)
- [Mongolian horse — Wikipedia](https://en.wikipedia.org/wiki/Mongolian_horse)
- [Cataphract — Wikipedia](https://en.wikipedia.org/wiki/Cataphract)
- [Destrier — Wikipedia](https://en.wikipedia.org/wiki/Destrier)
- [The Destrier: The Mighty Warhorse of Medieval Knights — History and Artifacts](https://historyandartifacts.com/the-destrier-the-mighty-warhorse-of-medieval-knights/)
</content>
</invoke>
