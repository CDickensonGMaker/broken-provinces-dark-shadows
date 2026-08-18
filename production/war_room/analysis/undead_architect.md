# Undead Character Architect — Independent Sight
**War Room 2026-08-18 · BP_RTS_Dark_Shadows · Matter: Undead Skeleton race derivation from the PSX humanoid base**

Caleb's marks: **skinnier in spots, and a mix of ribs and bones showing.** The unit must read UNDEAD at RTS camera distance on a ~400-tri body with a shared 41-bone PSXRig, Mixamo-drop-in, no renames, no procedural geometry.

---

## 1. RESEARCH

### The canon PS1 skeletons

**MediEvil (1998) — Sir Daniel Fortesque.** The single best reference for this exact ask, and its central lesson is the opposite of what you'd expect: *Dan barely shows any ribs.* His torso is ARMOR — breastplate, tunic, greaves. The skeleton reads from exactly three places: an **oversized skull** (missing jaw in lore, one eye, huge black eye socket), **bare bone forearms/hands**, and **thin exposed shins**. The remake devblog confirms the PS1 skull was the identity-carrier ("extra polygons and bones in Dan's skull" is what the remake added — the original did it with a big blocky skull and painted socket). Head-to-body ratio is exaggerated well past human. **Lesson: armor-covers-torso + skull + bone limbs is the cheapest full read, and it was good enough to carry an entire franchise's identity at PS1 poly counts.**
- https://blog.playstation.com/tag/medievil/ (remake devblog on Dan's skull)
- https://sketchfab.com/3d-models/medievil-2-sir-daniel-fortesque-ps1-d45d172024454832a53c5b9f8fa5f74d (actual PS1-era MediEvil 2 rip, inspectable)

**Castlevania 64 / Nightmare Creatures-era skeletons.** These went the other way: bare skeletons with the ribcage as a **flat-ish torso block with ribs PAINTED on**, dark cavity color between painted rib bars faking depth. No per-rib geometry anywhere at PS1 budgets. At third-person camera distance the paint reads perfectly; individual rib geometry would have been invisible noise. Castlevania's "Skeleton Rib" enemy literally throws ribs — those thrown ribs are single textured quads.
- https://castlevania.fandom.com/wiki/Skeleton/Enemy_Data

**Warhammer: Dark Omen (1998) — this project's ancestral roster.** Undead regiments (Skeletons, Zombies, Wights, Mummies, Grim Reapers) were **2D sprites billboarded over 3D terrain** — pure painted pixels, zero geometry — and they are the most memorable units in the game. At regiment-battler distance the skeleton read comes from: bone-white/ivory value against dark armor and dark ground, black eye sockets, spindly limb pixels, and ragged banners. **This is direct proof the ENTIRE read survives being nothing but texture** — critical given our possible 3D→2D sprite render future.
- https://en.dark-omen.org/troops.html · https://tvtropes.org/pmwiki/pmwiki.php/Videogame/WarhammerDarkOmen

**Total War: Warhammer skeleton warriors (modern benchmark, translate DOWN).** CA's skeletons at zoomed-out camera read via: (a) bone-ivory value contrast against bronze/verdigris armor, (b) regiment-level color blocking (the unit reads as a pale mass before any individual reads), (c) tattered banners/shields carrying faction identity, (d) hunched, slightly jerky animation. Individual ribs are invisible at strategy zoom even on modern models — what survives is VALUE (pale bone vs dark kit) and SILHOUETTE (thin limbs, round skull, ragged edges). Translate down: spend the budget on value contrast and silhouette, not bone-accurate geometry.
- https://www.artstation.com/artwork/d53Wx (TWW2 skeleton warriors art)

### Modern PSX-style skeleton assets (what the scene settles on)

- **Retro Lowpoly PSX Skeleton** (lonesomeducky, Sketchfab, CC-BY): **882 tris / 463 verts**, fully skinned/rigged — a full bare skeleton with separate limb bones costs ~2× our body budget. https://sketchfab.com/3d-models/retro-lowpoly-psx-skeleton-32c469733c6d411d9055c06830daf911
- **Low-poly Retro PSX Skeleton** (OpenGameArt, CC-BY 4.0): made by **baking a high-detail skeleton render down onto a simplified base mesh** — i.e., ribs live in the texture, mesh stays blobby. Exactly the PS1-authentic method. https://opengameart.org/content/low-poly-retro-psx-skeleton
- **PSX Low Poly Skeleton** (Puck, itch.io, **CC0**): free, usable as a *reference study / texture donor* with zero license friction. https://puszke.itch.io/psx-low-poly-skeleton
- itch.io PSX skeleton listings cluster around 800–1200 tris for full bare skeletons: https://itch.io/game-assets/tag-low-poly/tag-skeletons

**Research verdict:** every era and budget converges on the same answer — *ribs are paint, skulls are geometry-assisted, armor coverage is the cheap trick, and value contrast (ivory vs dark) does the RTS-distance work.* A geometrically honest ribcage on a 400-tri body is both over budget and invisible at our camera.

### Alpha-cutout (1-bit) technique — viability check

PS1 alpha was natively 1-bit (pixel fully opaque or fully transparent) — the classic trick for see-through gaps, torn cloth, sprigs, chain. Godot 4.7 equivalent: **`transparency = ALPHA_SCISSOR`** with `alpha_scissor_threshold ≈ 0.5`. Key properties for us:
- Alpha-scissor renders in the **opaque pipeline** (depth-writes, no sort problems) — safe on animated characters, safe in batch.
- With **Nearest/Closest filtering** the cutout edge is hard and pixelated — authentically PSX, no fringe.
- It **survives a Viewport-based 3D→2D sprite render** cleanly (it's just opaque geometry with holes; a transparent-background SubViewport capture keeps the holes). Alpha-BLEND would be the risky one; scissor is not.
- Cost: 1-bit alpha regions must exist in the shared sheet (see §4), and cutout texels near UV seams need a 1–2px dilated bone-color border or Nearest sampling shows background-colored crumbs.
- https://polycount.com/discussion/226167/retro-3d-art-faq · https://www.katsbits.com/codex/transparency-godot/

---

## 2. MESH STRATEGY

Base: joined PSX body from `us_base_v3.blend`, ~203 verts / ~400 tris, 1.7 m, T-pose. All edits are surgical scales of EXISTING loops — no new topology on the body except where stated.

### 2a. "Skinnier in spots" — the loop schedule

Skinny must be **uneven** — uniform 80% scale reads "thin man," not "dead man." Bones are thin at shafts and knobby at joints; starvation-taper the shafts, keep the joints:

| Region | Loops to edit | Scale (radial, around bone axis) | Why |
|---|---|---|---|
| Forearms | mid-forearm loop(s) | **0.55–0.6** | The MediEvil read; bare bone arm is the #1 undead limb tell |
| Upper arms | mid-bicep loop | 0.65 | Taper, but joints (elbow loop) stay ~0.85 so arms read knobby |
| Shins | mid-shin loop(s) | **0.55–0.6** | Second-strongest limb tell; boots/feet stay near full width |
| Thighs | mid-thigh loop | 0.7 | Less aggressive; hip joint stays for skirt/armor seating |
| Neck | neck loops | **0.6** | Skinny neck under an unshrunken skull = instant skeleton silhouette |
| Waist | belly loops | 0.65–0.7, and pull BACK (flatten belly to spine) | Dead men have no gut; hollow-abdomen silhouette |
| Chest/ribcage | **DO NOT SHRINK** | 1.0 | The ribcage is a barrel on a real skeleton — keep the chest volume so painted ribs have a canvas and the shoulder frame stays wide |
| Shoulders | keep | 1.0 | Wide shoulders + wasp waist + pin limbs is THE skeleton silhouette |
| Hands/feet | keep or +5% | 1.0–1.05 | Slightly big bony hands read well; also avoids weapon-grip rework |

All scaling done **in object space around each limb's bone axis** (per the verify-in-object-space law), on a duplicate of the human body mesh inside the undead race .blend. Skinning weights come along with the duplicate untouched — radial scaling of existing loops does not disturb weight assignments.

### 2b. Skull — edit the human head, do not transplant

Recommendation: **edit the duplicated human head, no transplant.** Reasons: the head is ~a quarter of the vert budget and is welded/weighted to `mixamorig_Head` already; a transplant re-weights, re-seams, and risks the neck weld. Edits:
- Scale head **+10–15% overall** (MediEvil oversize rule) while neck shrinks to 0.6 — the ratio does the work.
- Pull cheek loops IN (hollow cheeks), push jaw loop slightly DOWN/forward (underslung jaw line), flatten nose verts back (skulls have no nose — the black nasal hole is painted).
- Eye sockets, teeth, nasal cavity: **100% texture** (10×10 face atlas cell, see §4). At RTS distance the two black socket pixels are the whole face.
- If the human head mesh is too face-shaped to salvage, fallback donor is the CC0 Puck skeleton skull (transplant weld at neck loop, weight all verts 1.0 to Head bone — single-bone weighting is fine for a skull). Flag to Caleb only if the edit path fails.

### 2c. Ribs — PAINT, plus ONE optional cutout window. No geometric ribcage.

Honest weighing:
- **Geometric ribs**: ~8–12 tris per visible rib pair × 5–6 pairs = 80–140 tris (a third of the body budget), invisible beyond ~15 m, animation risk (rib verts near spine bones swim), and it breaks the shared silhouette family. **Rejected.** Every reference era rejected it too.
- **Painted ribs**: ivory bars over a near-black cavity color in the torso texture cell. This is what Castlevania, the OGA bake-down asset, and effectively Dark Omen's sprites all do. Reads at ALL distances because it's value contrast, not detail. **This is the answer.**
- **The one cutout worth having (optional, flag-gated)**: a "rib window" — the torso's side/belly texels made 1-bit transparent between painted rib bars so you literally see through the flank gap at mid-zoom. Costs zero geometry; needs alpha-scissor material + backface culling OFF for that material (or an interior-color trick: paint the mesh interior texels dark and leave culling on — cheaper, PS1 games faked it exactly this way). Recommend shipping v1 with painted ribs only; the delivered sheet is fully opaque today (§4 ask 3), so the cutout window is a polish pass gated on Caleb adding 1-bit alpha texels.

### 2d. Armor/hood coverage — the MediEvil cheap trick, used roster-wide

Skeleton bits only need to show at **skull, hands, forearms, shins, and one torso rib window**. Everything else can be the human roster's kit re-textured: rusted helmets (skull visible under open-face helm), tattered tabards (ragged alpha-cutout hem), shields, spears. This means:
- Rank-and-file skeleton units are ~80% shared kit + 20% undead tells — cheap and fast.
- The tells are concentrated exactly where the loop-shrink work happened — no wasted edits.
- A hooded/robed variant (wight/champion) = human body + hood cell + only hands showing bone: one texture swap, zero mesh work.

---

## 3. RIG STRATEGY

- **Same 41 bones, `mixamorig_*`, zero renames, zero additions.** Nothing in §2 needs a new bone. The skull is heavier-looking but still one Head bone. Painted/cutout ribs need no bones.
- **Rest-pose slouch: DO NOT bake it into the rest pose.** The 8/2 precedent ("goblin = rest-pose hunch") is tempting, but for undead I recommend against: a modified rest pose changes the retarget basis, and every Mixamo clip dropped onto the rig would need re-verification per clip (the REST-armature and one-chain-one-pose trap classes both bite here). The undead slouch should come from:
  1. **Animation layer**: a small additive spine/neck curl pose (Spine +6°, Spine1 +5°, Neck +8° forward) applied as an NLA additive strip or a Godot animation blend on top of shared clips. One asset, applies to every clip, reversible, Mixamo stays pristine.
  2. **Gait**: undead units use the same shared clips at 0.9× playback with the additive slouch — jerky-slow reads "shambling" for free.
- Skinning: duplicated body keeps human weights; the only region to spot-check after loop scaling is the shrunken neck (verify Head/Neck weight boundary hasn't visually pinched in a head-turn clip).
- **Mixamo implication summary: none.** Drop-in preserved. This is the crown jewel and this plan never touches it.

## 4. TEXTURE SHEET FIT CHECK — against the DELIVERED sheet

Checked by eye: `D:\Projects\Asset COllector\other armies textures.png`, UNDEAD ARMY EMPIRE column (16 sets × ~6 colorways, vest/pants/sleeves/extra rows, helmets+shoulders+belts extras, 10×10 skull face atlas, 5×5 child skulls).

### What EXISTS and covers the marks

- **Skull atlas: FULLY covers the head.** 100 skull faces in multiple bone colorways (ivory through dark, plus at least one cold/violet row) + 25 child skulls. Black sockets and nasal holes are already painted. Nothing to ask for here — the face read is done.
- **Helmets/Heads extra row: the MediEvil trick is already on the sheet.** ~5 cells of skull heads, several inside open/horned helms, one bare skull — skull-under-rusted-helm ships from stock cells.
- **Rib-adjacent vests exist, on three sets:**
  - **Set 14 Desiccated Horde** — the CLEAREST rib read on the sheet: visible sternum line with rib-like arcs over darker ground on the vest. This is the "ribs showing" workhorse.
  - **Set 13 Bone Revenants** — pale bone plates/crossed-bone structure over dark chest; reads skeletal-elite.
  - **Set 1 Bone Legionnaire** — ivory bone-strip/banded armor with a chevron pattern converging on a center line; reads "armor made of bones" more than "exposed ribcage," which is fine for rank-and-file.
- **Tattered cloth: painted rag hems exist** across most sets (0 Rotted Wraps is full mummy-bandage crosswrap; 1's pants are heavily tattered).
- **Kit extras**: bone/spike shoulder pauldrons, belts/bracers, one round shield cell — grave-kit flavor present.
- **Value rule already honored**: sets 1/13/14 are the palest cells in their rows.

### What is MISSING for Caleb's marks (precise asks)

1. **BARE-BONE LIMB CELLS — the one blocking gap.** Every sleeves/pants row across all 16 sets is tattered cloth, wraps, or armor. There is NO ivory paired-bone forearm/shin material anywhere in the clothing rows; bone tone exists only in faces/helmets/shoulders. Because the undead body shares the human UV layout, limb texels MUST come from sleeves/pants cells — so "skinnier with bones showing" limbs currently have nothing to wear. **Ask: one set's sleeves + pants columns repainted as bare bone** (ivory shafts with a dark shadow line down the middle so a cylinder reads as paired radius/ulna and tibia/fibula, knob highlights at elbow/knee), ×2 colorways (ivory + aged yellow-brown). Interim workaround until then: heaviest-tattered cloth (set 0/1) on shrunken limbs reads "wrapped mummy limb" — acceptable for v1, but it is not the mark.
2. **Cavity contrast on the rib vest.** Set 14's rib arcs sit on mid-brown ground; at RTS distance the ribs and cavity mush together. **Ask: one colorway of the Set 14 vest with the inter-rib/cavity texels pushed to near-black** — value contrast is what survives distance, and this is a 10-minute recolor.
3. **1-bit alpha regions.** The sheet appears fully opaque. If we want see-through torn hems or the rib window (§2c), **ask: alpha-0 texels on the ragged hems of one set (0 or 1) and on the flank gaps of one Set-14 vest variant**, hard 1-bit only, bone/cloth color dilated 1–2 px into the transparent zone (Nearest filtering fringe guard). Optional — v1 ships without it.
4. **Bone horse cells.** No horse material in the undead column. **Ask: one spare column or extra block with bone-horse barrel (painted ribs + hanging-spine shadow), bone legs, horse-skull head** — needed only when cavalry enters production, not blocking infantry.

## 5. ROSTER MAPPING (human roster → undead)

Mapped onto the DELIVERED sheet's 16 undead sets (0 Rotted Wraps · 1 Bone Legionnaire · 2 Draugr Warrior · 3 Grave Knight · 4 Wraith Binders · 5 Plague Legion · 6 Scourge Infantry · 7 Crypt Guard · 8 Soulless Ones · 9 Necromancer's Aide · 10 Black Coffin Guard · 11 Spirit Host · 12 Tomb Sentinels · 13 Bone Revenants · 14 Desiccated Horde · 15 Deathless Kings):

| Human unit | Undead equivalent | Texture set | Notes |
|---|---|---|---|
| Spearman | **Skeleton Spearman** | **1 Bone Legionnaire** | Core horde (Dark Omen canon); ivory bone-strip armor is the rank-and-file uniform |
| Swordsman | **Skeleton Warrior** | **2 Draugr Warrior** | Straight map |
| Sword+shield | **Tomb Sentinel** (shielded) | **12 Tomb Sentinels** (or 6 Scourge Infantry) | Name's already on the sheet; shield cell from belts/misc row |
| Archer | **Skeleton Archer** | **14 Desiccated Horde** | The rib-vest set — the "ribs showing" mark rides the chaff/ranged line |
| Crossbow | **Skeleton Crossbowman** | 6 Scourge Infantry | Keep if fiction allows salvaged kit; else cut — archer covers the slot |
| **Musket** | **NONSENSE — flag.** Skeletons with firearms breaks the register (Dark Omen gave undead no gunpowder). **Replace with: Necromancer's Aides casting regiment** | **9 Necromancer's Aide** (dark robed set, purple colorway on sheet) | Robed body (hood trick, only bone hands show), magic bolt VFX on the musket firing rhythm. Cheaper alt: Bone Throwers (javelins, set 1) |
| Unarmed crew | **Rotted Rabble / Grave Diggers** | **0 Rotted Wraps** (or 5 Plague Legion) | Shambler chaff + war-machine crew: human body, NO limb shrink, mummy-wrap cells — flesh-undead flavor for zero mesh work |
| Light horse | **Bone Horse (light)** | *missing — §4 ask 4* | Marks below |
| Armored horse | **Barded Bone Horse** | 10 Black Coffin Guard cloth + bone horse | Tattered caparison over bone horse — cheapest armored variant |
| Light cavalry rider | **Skeleton Horseman** | 2 Draugr Warrior | Standard skeleton body on bone horse |
| Heavy cavalry | **Grave Knight / Black Coffin Guard rider** | **3 Grave Knight** or **10 Black Coffin Guard** | Full dark plate + skull-in-helm cell + pinprick eyes: kit recolor, premium unit |

Reserve tier (sheet supports future roster): **13 Bone Revenants** = elite skeleton infantry · **7 Crypt Guard / 15 Deathless Kings** = guard/hero tier · **8 Soulless Ones / 11 Spirit Host** = ethereal units if ever wanted (would need alpha work) · **4 Wraith Binders / 5 Plague Legion** = flavor variants.

**Bone horse marks** (derive from human roster's horse the same way as the body): shrink mid-leg loops to ~0.6, hollow the belly loop upward (the hanging-spine gap under a horse skeleton's barrel is its strongest silhouette tell), keep the ribcage barrel for painted ribs, elongate/flatten the head slightly for the skull, painted socket. Same horse rig untouched.

**Flagged to Caleb:** musket replacement decision (Necromancer vs Bone Thrower), and whether crossbow survives.

## 6. RISKS & TRADEOFFS

1. **Shared UV layout survives — this is the big win of loop-scaling.** Scaling existing loops moves verts in 3D space but **does not touch UVs at all**; the undead body keeps the human UV islands texel-for-texel, so the shared-sheet format drops on unmodified. The COST: skinny limbs now map the same texel area onto less surface — texels stretch slightly along the limb (bone paint gets ~40% "zoomed" on shrunken shafts). At 128–256px sheets and RTS distance this is invisible; it would only matter on the possible sprite-render close-ups, and even there PS1 texel stretch is register-authentic. **Accepted.**
2. **Head edits are the riskiest mesh work** (welded, densest weights). Mitigation: edit on the duplicate, verify with a head-turn clip render, CC0 Puck skull as fallback donor. Never symmetry-pass the head after adding deliberate jaw asymmetry.
3. **Alpha-scissor rib window / torn hems**: safe in Godot 4.7 opaque pipeline and safe through a SubViewport sprite render, but each cutout material is a second material slot on the body → one extra draw call per unit type (not per unit, with instancing). If the sprite pivot happens, cutouts bake into the sprite alpha for free. Low risk; still recommend painted-only v1, cutout in polish.
4. **Additive slouch layer** must be built once and QA'd against the 3–4 core clips (walk, attack, idle, death); if it fights any clip, that clip gets a per-clip exception rather than a rest-pose change. Rest pose stays virgin — this is the line I will not cross, because it protects the Mixamo crown jewel for all four races.
5. **Value-contrast dependency**: the whole distance-read leans on pale-bone-vs-dark-kit. If battlefield lighting or fog washes values together, undead stop reading before anything else does. Ask systems: keep undead maps/nights from crushing whites.
6. **What is sacrificed**: no geometrically true ribcage means close-camera/zoomed screenshots show a smooth torso with painted ribs. That is the PSX register working as intended — MediEvil-era honesty — but it should be said out loud: **we are choosing 1998's answer, and it looks like 1998 up close.**

*— Undead Character Architect*
