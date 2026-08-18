# Orc & Goblin Character Architect — Analysis
War Room 2026-08-18 · BP_RTS_Dark_Shadows · derives from RECON PSX stack (PSXRig 41 bones, mixamorig_*, us_base_v3 body)

Caleb's marks: **orcs = bulkier, brutish. Goblins = smaller bodies, larger oval heads, long noses.**

---

## 1. RESEARCH

### Ancestral roster — Warhammer greenskins
- **Lore proportions** ([Warhammer Wiki – Greenskins](https://warhammerfantasy.fandom.com/wiki/Greenskins), [Lexicanum – Goblin](https://whfb.lexicanum.com/wiki/Goblin), [Da Warpath height thread](https://www.tapatalk.com/groups/orcgoblinwarpath/how-tall-are-orcs-t18528.html)): orcs ~2.0–2.4m (7–8ft for big'uns) but ALWAYS drawn hunched, so standing height reads near-human while mass reads huge. Goblins 1.2–1.5m (4–5ft), wiry, long bony fingers, stooped. Size ladder: snotling < night goblin < goblin < orc < big'un < black orc.
- **The orc read is WIDTH + HUNCH, not height.** GW orcs: shoulders ~2 head-widths wider than human, arms reach past knees, almost no neck (head sits IN the chest), massive forearms, underbite jaw with tusks. Goblin read is INVERSION: head huge relative to body (~1:3.5 head-to-body vs human 1:7), spindly limbs, pointed nose+ears making a spiky head silhouette.
- **Hobgoblins** ([Warhammer Wiki](https://warhammerfantasy.fandom.com/wiki/Hobgoblins)) confirm the posture law: even man-height greenskins "walk with a stooped posture," bony hump on back. Hunch is the family signature — matches our 8/2 ruling "goblin = rest-pose hunch" exactly.
- **Dark Omen (1998)** ([Wikipedia](https://en.wikipedia.org/wiki/Warhammer:_Dark_Omen), [TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/WarhammerDarkOmen)): greenskin regiments were **billboarded 2D sprites on 3D terrain** — hundreds on screen. Direct precedent for our possible 3D→2D sprite render; at that resolution the ONLY readable orc/goblin cues were green colour, silhouette width, and banner. Reinforces silhouette-first.
- **Total War: Warhammer greenskin roster** ([Greenskins unit roster](https://totalwarwarhammer.fandom.com/wiki/Greenskins_unit_roster), [Orc and Goblin units](https://totalwarwarhammer.fandom.com/wiki/Greenskins_unit_roster/Orc_and_Goblin_units)): modern benchmark. At campaign-map/battle zoom, CA separates orc vs goblin regiments by: (a) height step ~0.75x, (b) goblin units mob in visibly larger counts, (c) orc units carry flat wide choppas, goblins carry spindly spears/bows. Roster split: orc boyz/big'uns/black orcs = line infantry; goblins = chaff spears, ALL archery, ALL artillery crew, wolf riders; orcs get boar boyz. We should copy this division of labour wholesale.

### Low-poly / PSX donors (named, downloadable)
- **[PS1 Style Low Poly Orc — weazeltech, Sketchfab](https://sketchfab.com/3d-models/ps1-style-low-poly-orc-1ce3d3b602d8405eb711b26d82d6d8ac)** (also [itch.io](https://weazeltech.itch.io/ps1-style-orc)): **2.2k tris / 1.1k verts**, rigged, idle+walk. 5x our body budget — too fat to use whole, but the HEAD (jaw/tusk topology) is a transplant candidate. Check licence before use; itch version is paid-tier.
- **[LowPoly Goblin — kepp1er, Sketchfab](https://sketchfab.com/3d-models/lowpoly-goblin-a7476fadfc0342ef8a9227dee56762d6)**, **[Goblin Low Poly style — TheFantom](https://sketchfab.com/3d-models/goblin-low-poly-style-c535b41a7cec4d7b91bc4c81b10790ce)**, **[Low Poly Goblin (Rigged) — Yanez Designs](https://sketchfab.com/3d-models/low-poly-goblin-rigged-7dc07eff136d4725ac6d1d5001656182)** — free downloads; head-shape references for the oval-cranium + nose wedge. **[Goblin Low Poly — Max Damage, itch.io](https://maximumdamage.itch.io/goblin-low-poly)** ships a **128×128 texture** — exactly our PSX register, good painted-face reference.
- **Quaternius** (quaternius.com) monster/character packs are **CC0** and include orc+goblin types at 500–1.5k tris — safest-licence donor pool for tusks/ears/nose wedges if Sketchfab licences bite.
- **How the long nose is done at low poly** (consistent across every goblin model inspected): a **single 4–8 tri extruded wedge** off the two face triangles between the eyes, tapering to a 1-vert or 2-vert tip, angled slightly down. Ears same trick sideways: one extruded triangle fin each side. No donor strictly needed — this is duplicate+edit of existing face geometry, which the briefing explicitly permits.
- **Warcraft 3 grunt** ([Sketchfab port](https://sketchfab.com/3d-models/warcraft-orc-grunt-e384a0a221fa4f6188e035f6e4b76c9f), [classic.battle.net](http://classic.battle.net/war3/orc/units/grunt.shtml)): the canonical RTS-readable orc — no fingers on the original mesh, mass all in shoulders/forearms, deep hunch, head half-sunk into chest. WC3 units ran roughly 400–1200 tris and read perfectly at RTS distance: proof our ~400-tri family budget is enough IF the silhouette carries it.

### Scale numbers that read at RTS distance (recommendation)
- Human base = 1.7m at scale 1.0.
- **Orc: armature scale 1.05** (≈1.78m standing) — but the hunched rest pose eats ~8–10cm, so eye-height lands ≈ human. Bulk comes from mesh width (below), not height. Going taller than 1.1x starts colliding with "orcs are just big humans"; width+hunch is the read.
- **Goblin: armature scale 0.7** (≈1.19m) with head mesh scaled ~1.35–1.4x in goblin-local terms — absolute head size ends up ≈ 0.95x the human head. Big absolute head is what stops the goblin vanishing at zoom: the head is the unit's face-atlas billboard. Below 0.6x scale, regiment sprites at Dark-Omen zoom collapse into ground noise; 0.7 with fat head is the floor. (Lore 4–5ft supports 0.7–0.85; we take the small end because the ORC next to him does half the work of making him read small.)

---

## 2. MESH STRATEGY

Both bodies duplicate `us_base_v3` joined body (~203 verts / ~400 tris). No new topology except permitted extrusions of existing face geometry; donor transplants named above. Both stay in T-pose studio state; hunch lives in the RIG, not the mesh (keeps Mixamo T-pose compatibility and lets us tune hunch without touching verts).

### ORC (target ≤ ~450 tris)
Surgical loop scaling on the duplicate, all in object space, symmetric edits done BEFORE any deliberate asymmetry:
1. **Shoulder/chest loops**: scale X (width) 1.25–1.3 on the deltoid+chest loop rings; scale the trapezius/neck-base loop up and FORWARD so the neck visually disappears — the WC3 "head in chest" read.
2. **Upper arm + forearm loops**: radial scale 1.3 (forearms slightly more than biceps — brutish forearms are the Warhammer tell). Slide the hand loops ~4–6% down the arm (proportional edit) so knuckles sit near mid-thigh: long-arm read without touching bone lengths.
3. **Belly/waist loops**: 1.15 radial — barrel gut, no taper at the waist.
4. **Legs**: leave near-stock, maybe 1.1 thighs. Orc legs are short-read because the torso is wide, not because legs shrink.
5. **Head/jaw**: pull the jaw loop forward+down into an underbite (existing verts). **Tusks**: 2 tris each, either extruded from the lower-jaw edge verts (permitted duplicate+edit) or transplanted from the weazeltech/Quaternius orc head — recommend **extrusion first** (4 tris total, zero licence risk); transplant only if the extruded tusks look like teeth-of-a-comb in the bench render. Brow loop pulled down+forward for the scowl shelf.

### GOBLIN (target ≤ ~420 tris)
1. **Body shrink: armature object scale 0.7, NOT mesh edit.** Recommendation is firm — see rig section for why. Mesh stays 1.7m-proportioned in the file; the scaled armature carries it. (This is the "shortened clone" precedent from 8/2 done the cheap way.)
2. **Cranium**: inflate the skull loops (all loops above the brow) ~1.35x with proportional editing, biased BACK and UP → the oval egg-head. Because the whole armature is at 0.7, the inflated head lands near human-absolute size.
3. **Nose**: single extruded wedge from the existing between-the-eyes face tris, 4–8 tris, tapered, drooping ~15°. This is the industry-standard low-poly goblin nose (every donor model surveyed does exactly this).
4. **Ears**: one extruded triangle fin per side off the head loop, swept back — 2–4 tris. Cheap, and doubles the spiky-head silhouette.
5. **Limbs**: thin the arm/leg loops to 0.85 radial — wiry read. Hands stay stock size (slightly-big hands at 0.7 scale read "long bony fingers" for free).
6. **Posture**: rest-pose hunch on the rig clone (below), deeper than the orc's.

Shared: both meshes keep the base body's UV layout so the shared sheet drops on unmodified. Head/cranium edits must keep face-cell UVs inside their atlas cell.

---

## 3. RIG STRATEGY

Both = **cloned PSXRig, 41 bones, mixamorig_* names untouched.** No new skeletons, no renames, no re-rolls.

### What a rest-pose edit does to retargeted Mixamo clips (the physics of it)
Mixamo clips store per-bone LOCAL rotations relative to the rig's rest pose. Retarget-by-name copies those local rotations onto same-named bones. Therefore:
- **Rest-pose ROTATION edits (the hunch)**: the clip's local rotations now compose on top of the new rest orientation → **the entire animation library plays hunched automatically.** This is the whole trick and why the 8/2 ruling works. Hazards: (a) hand-contact poses (two-handed weapons, salutes) drift because the shoulders moved — every prop-hold clip needs a check; (b) deep spine hunch pitches the head down — counter-rotate the neck/head bones' rest by roughly half the spine hunch so units still look AT things; (c) hunching spine bones must NOT change bone roll — rotate about the bone's local X (pitch) only, or clip lateral motions will corkscrew.
- **Bone LENGTH edits**: local rotations are length-independent, so clips still play — but reach and stride change, causing foot-slide against root motion. This is why I do NOT recommend shortening individual leg bones for the goblin.
- **Uniform ARMATURE OBJECT scale**: scales bones, mesh, AND root-motion translation together → zero foot-slide, zero retarget math. The one true safe shrink. Non-uniform object scale on a skinned rig is banned (shears the deform).

### ORC rig clone (`PSXRig_orc`)
- Armature object scale **1.05** uniform.
- Rest-pose edits: Spine +8°, Spine1 +6°, Spine2 +4° forward pitch (≈18° cumulative hunch); Neck −6°, Head −4° (counter, keeps gaze level); both shoulder bones rolled forward/down ~5° (rounded, loaded shoulders). Local X pitch only, rolls untouched.
- Hands/arms rest untouched — prop grips inherit from the human armoury with minimal drift.

### GOBLIN rig clone (`PSXRig_goblin`)
- Armature object scale **0.7** uniform. Bone lengths untouched (mesh proportions do the wiry read).
- Rest-pose edits: Spine +10°, Spine1 +8° (deeper scuttle-hunch), Neck −10°, Head −6°; knees +5° pre-bend at rest for the skulking gait (small, so walk cycles don't pop the knee).
- Head bone: leave scale 1.0 — the big head is MESH, so no inherit-scale games and no engine-side bone-scale surprises in Godot retargets.

### Verification gate (both clones, before either mesh ships)
Run the standard trio — Mixamo walk, idle, attack (whatever the human line uses) — on the clone side-by-side with the human base playing the same clips. Pass = feet planted (no slide, no floor intersection), hands meet weapon grips within tolerance, head gaze level in idle, no elbow-torso intersection during attack, silhouette check at RTS camera distance AND at sprite-render distance (Dark Omen precedent). Any rest-pose tweak after mesh skinning re-runs the gate. This is the same gate class as RECON's one-chain-one-pose law.

---

## 4. TEXTURE SHEET FIT CHECK — against the DELIVERED sheet

Sheet is real: `D:\Projects\Asset COllector\other armies textures.png` (1228px wide, three race columns). The **ORC & GOBLIN UNIFIED EMPIRE** column carries: 16 numbered sets × vest/pants/sleeves(both)/extra(loincloth) × ~6 colorways — 0 Crude Leathers, 1 Iron Spike, 2 Blackhand Clan, 3 Forest Raiders, 4 Bloodfang Tribe, 5 Goblin Scrappers, 6 Stonefist Clan, 7 **Wargriders**, 8 Bonecrusherz, 9 Skulkers, 10 Night Howlers, 11 Swamp Stalkers, 12 Rusted Armor, 13 Big Boss's Boyz, 14 Shaman Cult, 15 Warpainted Legion — plus HELMETS/HEADS, SHOULDERS/NECK, BELTS/BRACERS/MISC rows (shields visible in misc), a 10×10 100-face green ORC/GOBLIN atlas, and a 5×5 CHILD FACES block (green).

**What EXISTS and fits:**
- Crude/scrap/heavy armour tiers all covered: 0 Crude Leathers + 12 Rusted Armor = chaff; 1 Iron Spike + 8 Bonecrusherz + 13 Big Boss's Boyz = orc heavy/black-iron tier I asked for. Nothing to request here.
- Loincloth EXTRA row exists per set → half-naked orc read is available (skin + loincloth, skip vest/sleeves cells).
- Set 7 **Wargriders** = the mount-rider fiction is pre-blessed on the sheet; 14 Shaman Cult covers gobsham, 15 Warpainted Legion covers clan-paint colorways.
- Helmets/heads row has crude spiked helms; misc row has round shields. Both asks already answered.
- **CHILD FACES 5×5 = the goblin head tier.** Evaluated: child cells have smaller-feature, rounder-face proportions in the same green family — on the inflated oval cranium they will read younger/impish, which IS the goblin read, and the 5×5 grid means bigger per-cell texel density on a big head. **Ruling recommendation: goblin heads sample the CHILD FACES block; orc heads sample the 10×10 adult atlas.** This gives orc-vs-goblin face separation for free without asking Caleb for new rows. One check owed at bench: the goblin nose wedge shades from the cell's nose region — if the child cells paint tiny noses, the wedge tip may stretch texels; acceptable at PSX register, verify in the first render.

**What's MISSING (the only actual asks):**
1. **Mount hides** — no wolf fur or boar bristle cells anywhere on the sheet. Needed for Wolf Riders/Tusker Riders mount derivations: one strip each (wolf grey/black, boar brown bristle). Could temporarily borrow a dark colorway of set 3 Forest Raiders pants as fur, but that's a stopgap.
2. **Orc-vs-goblin skin hue split** — the 10×10 atlas is one green family. Size + child-faces do most separation, but if any adult-atlas rows are already lighter yellow-green, assign those rows to goblins; if not, ask for nothing yet — bench-render first, request a lighter goblin row only if the two bodies blur at sprite distance.
3. Bare green SKIN cells for arms/torso (vest/sleeves slots) — likely present within sets (loincloth row implies skin around it); if the sets are garment-only with no plain-skin cell, one bare-skin cell per green is the third ask.

---

## 5. ROSTER MAPPING (human roster → horde; existing .tres regiments in `battle_system/data/regiments/` bound in)

The Warhammer division of labour: **orcs = line muscle, goblins = chaff, ALL archery, ALL artillery crew, light cavalry.** The existing Dark Shadows horde regiments already agree with this split — mapping is clean:

The sheet's own set names confirm Caleb already thinks in this split (5 Goblin Scrappers / 9 Skulkers = chaff; 13 Big Boss's Boyz / 8 Bonecrusherz = orc heavies; 7 Wargriders = mounts). Sheet set numbers bound per regiment:

| Human unit | Horde equivalent | Existing regiment | Body | Sheet set |
|---|---|---|---|---|
| Spear | goblin spear chaff | **Gloamwood Goblins** (gloamgob), **Cave Hoppers** (cavehop) | goblin | 10 Night Howlers (Gloamwood fits the night fiction), 0 Crude Leathers (cavehop) |
| Sword | orc choppa line | **Orc Reavers** (orc_reavers) | orc | 4 Bloodfang Tribe |
| Sword+shield | orc heavies | **Orc Bruisers** (bruisers), **Ironback Veterans** (ironback) | orc | 1 Iron Spike (bruisers), 8 Bonecrusherz or 12 Rusted Armor (ironback) |
| Archer | goblin bows | **Goblin Archers** (gobarch) | goblin | 3 Forest Raiders |
| Crossbow | orc heavy bow | **Tuskbow Archers** (tuskbow) | orc | 6 Stonefist Clan |
| Musket | **NONSENSE for horde — flag.** Replace with artillery: | **Stone Hurler** (stonehurler, unit_type 3) — goblin-crewed catapult | goblin crew | 5 Goblin Scrappers |
| Unarmed crew | goblin crew (same clips as human crew) | crews Stone Hurler | goblin | 5 Goblin Scrappers |
| Light cavalry | goblin wolf cavalry | **Wolf Riders** (wolfride) | goblin + wolf | 7 Wargriders |
| Heavy cavalry | orc boar cavalry | **Tusker Riders** (tusker) | orc + boar | 7 Wargriders (heavy colorway) or 2 Blackhand Clan |
| Wizard | goblin caster | **Goblin Shaman** (gobsham) | goblin | 14 Shaman Cult |
| General | big orc warchief, +width pass | **Horde Warchief** (horde_general), **Warchief Ashgar** (ashgar) | orc | 13 Big Boss's Boyz |
| — (no human analogue) | ball-and-chain goblins. **Flag: needs a spin clip; no Mixamo equivalent.** Prop-spin procedural in Godot (RECON fire-is-procedural precedent) around an in-place spin loop; defer to post-first-wave. | **Fanatics** (fanatic) | goblin | 9 Skulkers |
| — | reserve/unassigned sets for future regiments | — | — | 2 Blackhand, 11 Swamp Stalkers, 15 Warpainted Legion |

**Mounts** — the human line is building a horse; both horde mounts derive from it, clone-don't-rebuild:
- **Wolf** = horse mesh duplicate: neck loops pitched down+forward (wolf head carries LOW), muzzle loops narrowed, 2-tri ear fins, tail loops swept bushier, legs shortened via the horse rig clone's rest pose + slight armature scale-down (~0.8). Grey/black fur cells from the sheet.
- **Boar** = horse duplicate: armature scale ~0.85 with legs rest-shortened, body loops radial 1.25 (barrel), head loops compressed + tusk extrusions (same 2-tri trick as the orc jaw), bristle-brown cells. Boar reads at distance as "short fat horse with tusks" — that is genuinely all it needs at PSX register.
- Rider attachment reuses whatever seat/socket convention the human cavalry establishes; goblin rider at 0.7 scale on a 0.8 wolf keeps proportions believable.

---

## 6. RISKS & TRADEOFFS

1. **Two body types in one faction = double character work.** Two mesh edit passes, two rig clones, two verification gates, two fit passes for props/armour — the horde costs ~2x any other single race. Mitigation: the goblin is the cheap one (armature scale + head edits, maybe 1/3 the orc's mesh work); orc mesh is the only heavy sculpt.
2. **Two body types is also the faction's identity** — the orc-next-to-goblin size contrast does more RTS-distance reading than any texture. Cutting to one body would gut Caleb's marks. The cost is worth paying; say so plainly.
3. **Mount debt**: wolf AND boar = two horse derivations where every other race needs at most one. If schedule bites, ship Wolf Riders first (goblin light cav is the iconic unit; Dark Omen shipped wolf riders, not boar boyz) and let Tusker Riders trail.
4. **Shared prop scale**: human weapons in 0.7-scale goblin hands render 1.43x relative — oversized weapons on goblins is ON-GENRE (every Warhammer goblin drags a too-big spear). Free win, but two-handed grip clips will drift; gate catches it.
5. **Hunch vs armoury**: orc shoulder rest edits shift every prop-hold contact slightly. Budget one contact-fix pass over the shared grip poses per clone — do NOT fork the clip library per race (splice law: fix at the pose layer).
6. **Sprite-render future**: nothing here precludes 3D→2D; Dark Omen proves greenskin regiments read as sprites. The one demand it adds: silhouettes must read in FLAT SIDE VIEW, so bench-check hunch/nose/tusks from the Dark Omen camera angle, not just perspective.
7. **Licence risk on Sketchfab donors**: only the tusk/nose transplant path touches third-party geometry, and the recommended path (extrude existing face verts) needs none. Quaternius CC0 is the fallback donor. Zero licence exposure in the recommended plan.
8. **What's shareable across the whole non-human programme**: the rest-pose-hunch recipe, the verification gate, the mount-derivation pattern, and the shared sheet layout — undead and lizardmen architects should crib §3's retarget rules verbatim.
