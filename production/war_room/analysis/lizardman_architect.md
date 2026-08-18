# Lizardman Character Architect — Analysis
War Room 2026-08-18 · Briefing constraints are law: PSXRig 41 bones mixamorig_*, no renames, no procedural geometry, one .blend per race, silhouette-first PSX register.

Caleb's marks: **longer face (snout)** and **a tail**. Everything below serves those two reads at RTS camera distance.

---

## 1. RESEARCH

### Modern benchmark (translate DOWN)
- **Total War: Warhammer 2 Saurus / Skinks** ([Saurus lore/design](https://warhammerfantasy.fandom.com/wiki/Saurus_Oldblood), [Red Crested Skinks](https://totalwarwarhammer.fandom.com/wiki/Red_Crested_Skinks)). What carries their read at max zoom-out is exactly three things: **snout wedge breaking the head silhouette forward**, **thick tail breaking it backward**, and **head crest/scute row breaking it upward**. Scale texture detail is invisible at that distance; the crest color is how CA separates Skink unit tiers. Lesson: the silhouette does snout+tail, the TEXTURE does crest color = unit identity. TWW2 Saurus also hold weapons in fully human ways — proof a humanoid rig carries the fantasy fine.
- **Warhammer: Dark Omen** (1998, [wiki](https://en.wikipedia.org/wiki/Warhammer:_Dark_Omen)) — our sprite ancestor; no lizardmen in its roster, so our borrowed orc/goblin atlases have no lizard donor to steal from. The lizard read must come from OUR model.

### Low-poly / downloadable donors found
- **[200+ Low Poly Lizardmen pack](https://sketchfab.com/3d-models/200-low-poly-lizardmen-72af42bd7fa84d709c5d1b05cff9ad2c)** (Sketchfab, rodgercarr13601, **CC Attribution, downloadable**) — 465.1k tris across 200+ models ≈ **~2.3k tris each**. Best donor candidate for STUDY and for tail/head geometry transplant if we want one; CC-A is shippable with credit.
- **[Generic Lizardman, Overlord, 5 colorways](https://sketchfab.com/3d-models/generic-lizardman-w-5-color-options-overlord-59da368357704df582a7302f83ab1ea9)** — 4.7k tris, rigged, CC-A *claimed* but it is a **rip from the licensed Overlord franchise → study only, never ship** (standing law: reference models are studies, not ship assets). Useful study: how a rigged humanoid lizard skins its neck→snout transition and tail root.
- **[Lizard Man by ddemon26](https://sketchfab.com/3d-models/lizard-man-82a06137b11645008bf3b548d408639f)** — rigged, UV'd humanoid lizard, free; secondary study.
- **[CGTrader low-poly lizardman category](https://www.cgtrader.com/low-poly-3d-models/lizardman)** — ~45 models, mixed licenses; fallback donor pool.
- **PS1 precedent**: Vagrant Story's Lizardman-class enemies ([game](https://en.wikipedia.org/wiki/Vagrant_Story)) prove the read at ~300–500 tris: human body, wedge head, tail, all detail painted. Models archived at [The Models Resource](https://models.spriters-resource.com/playstation/vagrantstory/) (403s to fetch, browse by hand for study) — rips, study only.

### Real-reptile silhouette ruling
Crocodilian **V-wedge snout** vs iguana round head: the V-wedge is the shape that stays legible at distance ([Britannica snout comparison](https://www.britannica.com/story/whats-the-difference-between-alligators-and-crocodiles)). An iguana-style short round head collapses back into "human in a helmet" at RTS zoom. **Rule: crocodilian wedge, flat top, tapering to a blunt point, LONGER than it is tall.** Snout length ≈ 60–80% of skull depth added forward.

### Tail animation tech
- Godot 4.4+ ships **[SpringBoneSimulator3D](https://gamefromscratch.com/godot-4-4-gets-jiggle-physics/)** — built-in wiggle for a bone chain, per-joint stiffness/drag/gravity, made "for hair, cloth, and tails". We are on 4.7: available, zero authoring cost.
- Community fallbacks: [detomon/wigglebone](https://github.com/detomon/wigglebone) (SkeletonModifier3D-based). Not needed on 4.7.
- Low-poly-era practice: a 2-second authored sway loop on 3–4 tail bones, played additively under every body clip. This is what PS1 games actually did, and it is the only option that survives a **3D→2D sprite render** (procedural Godot sway does not exist in a Blender render).

---

## 2. MESH STRATEGY

Base: append the joined PSX body (~203 verts / ~400 tris) from `C:\Users\caleb\RECONgame\assets\us\characters\us_base_v3.blend`, per the ruled stack. Clone-don't-rebuild (8/2 precedent).

### Snout — DUPLICATE + EDIT the human head (chosen), not transplant
- **How**: on the cloned head, select the existing face-front loops (brow→cheek→jaw ring), **extrude them forward twice** into a tapering crocodilian wedge; pull the brow loop down-and-forward so the forehead flattens; merge the front ring to a blunt 4-vert tip. The mouth line stays a painted texture seam along the wedge's side — no modeled teeth, no split jaw. Cost: **+18–26 tris**.
- **Why not transplant**: the shippable donor (200+ pack) heads are ~2.3k-tri-model style — welding a foreign head to our 203-vert neck loop means re-topologizing the seam anyway, inherits foreign UVs that don't speak the 10×10 face atlas, and risks vert-order damage to a mesh family that must stay uniform across races. Extruding OUR loops keeps UV continuity (face cell just stretches over the wedge) and keeps skinning trivial (new verts inherit 100% `mixamorig_Head`). This is duplicate/edit of existing geometry — legal under the no-procedural rule; the donor models are the *study* reference for proportions.
- **Crest** (optional, recommended for elites only): duplicate one strip of head quads, rotate up as a fin plane along the skull midline, +4–8 tris, painted both sides. This is the TWW2 tier-marker trick.

### Tail — DUPLICATE + EDIT our own leg tube
- **How**: duplicate the thigh+shin tube geometry (known-good closed tube already in the family topology), weld to 3–4 existing back-pelvis verts, taper over 4 segments to a point. Length: **down to mid-calf, sticking out and slightly down** — long enough to break the silhouette rear at distance, short enough to mostly miss the ground in Mixamo crouch/death clips. Cost: **+28–40 tris**.
- Donor is our own mesh: zero license issues, zero topology mismatch, UVs remapped to a tail strip on the shared sheet.

### Digitigrade legs — **NO**
Digitigrade rest pose breaks every Mixamo clip's foot planting (retarget assumes human leg chain lengths and plantigrade feet — the crown jewel dies). PS1 lizardmen (Vagrant Story) were plantigrade and read fine. Hint reptile legs with **paint** (scute rows down the shin, claw toes painted on the boot cell) and, at most, a 5–10° rest-pose knee bend à la the ruled goblin hunch — test one Mixamo walk before keeping it.

**Total body delta: ~+60–75 tris over the human base → ~460–480 tris. In family.**

## 3. RIG STRATEGY

- **Added bones** (additions are permitted; renames are not — no existing bone is touched):
  - `tail_01 → tail_02 → tail_03 → tail_04`, chain parented to **`mixamorig_Hips`** (not Spine — tail must follow pelvis, not torso lean). Roughly equal lengths, rest pose curving down-back.
  - **Jaw bone: NO.** At RTS distance an animated jaw is invisible; the mouth is paint. (If a cutscene ever needs it, add `jaw_01` under `mixamorig_Head` then — additive, safe.)
- **Skinning**: snout verts 100% `mixamorig_Head` (rigid, PSX-correct). Tail: each segment 100% its bone, one blended ring at the hips weld (Hips/tail_01 50-50) so the root doesn't shear. No auto-weights on the additions — hand-assign, it's ~40 verts.
- **Mixamo drop-in stays intact**: clips key only `mixamorig_*` bones; `tail_*` are simply un-keyed and hold rest pose (or whatever animates them). Retarget bone map remains zero-config. This is the whole point of add-don't-rename.

## 4. ANIMATION — the tail must move or it reads as a plank

Two mechanisms, and I recommend BOTH, layered:

1. **Authored sway loop (Blender NLA) — the base, do this**. One 2s looping clip keying only `tail_01..04` (lazy S-wave, ±10–15° yaw, slight vertical settle). In Godot it plays on a second AnimationPlayer track / blend-tree Add2 node under every Mixamo body clip — no key collisions since body clips never touch `tail_*`. Cost: ~30 min to author once, reused by every lizard unit forever. **Sprite-render safe**: if we later bake 3D→2D, the sway is in the file and renders.
2. **SpringBoneSimulator3D (Godot 4.7 built-in) — optional 3D-mode polish**. Child of the Skeleton3D, root `tail_01`, end `tail_04`, low stiffness (~0.1), some drag: tail lags turns and drops on death for free. Cost: one node per rig scene, ~zero perf at regiment scale but PROFILE at 200+ units before shipping it; it is a per-frame modifier. If it costs anything, cut it — layer 1 already carries the read.

Named tradeoff: procedural-only would be cheapest to author but precludes the sprite render and does nothing in Blender; authored-only never reacts to movement. Layered gets both; spring layer is cuttable.

## 5. TEXTURE SHEET FIT CHECK (against the delivered `D:\Projects\Asset COllector\other armies textures.png`)

Sheet inspected. LIZARD MEN EMPIRE column: 16 numbered sets (0 Scale Vests … 15 Beast Tamers) × vest/pants/sleeves/extra(loincloth) in ~6 colorways, helmets/heads + shoulders/neck + belts/bracers/misc rows, a 10×10 **100-face lizard atlas** (frontal crested lizard heads, full colorway spread), and a 5×5 **child-faces block**.

**What the sheet already covers (no asks needed):**
- **Faces**: 100 lizard faces with painted crest fans — more than every unit needs. They are painted FRONTAL, not lateral-wedge, so the fit rule is a **UV projection choice, not a paint ask**: project the face cell onto the snout wedge from front-above (~45°) so the eyes land on the upper sides, crest fan lands on the skull top, and jaw/chin paint stretches down the snout sides. At RTS distance the crest fan + color carries; the slight forward stretch on the snout top is invisible. Verify on one head before batch UV-ing.
- **Crest**: painted INTO the face cells. The optional geometry fin (Sec. 2) can sample the crest-fan region of its unit's face cell — no separate crest cell required. If a fin looks muddy, drop the fin; the painted crest already reads.
- **Body scales / colorways**: 16 sets × 6 colorways buries my belly-plate ask — sets 0 (Scale Vests) and 1 (Bone & Fiber) are the bare-scale looks; contrast comes from set choice.
- **Primitive kit**: sets are already bone/fiber/jade/obsidian/gold register — my "no steel kit" worry is fully answered.
- **Helmets/heads row exists** (lizard-shaped) — but the snout rule stands: helmet cells that enclose the face are for the HUMAN-proportioned skull; on the wedge head use only the open/crown-style cells. Fit-test the row against the wedge; expect roughly half the cells usable.

**What the sheet lacks (verify/ask list, short):**
1. **Tail island**: no dedicated tail cell. **Reachable from the pants cells** — the tail tube UV maps onto the same scale-legging texture as its unit's pants, seam hidden on the underside; taper handled by UV pinch. Verify one export: if the pants cell's waistband/hem paint bleeds onto the tail, ask Caleb for one thin generic tail strip per colorway family (a single 6-cell strip covers all 16 sets).
2. **Snout underside/throat**: frontal face cells have no under-jaw paint; the wedge's underside will sample cell-edge pixels. Cheap fix on our side: UV the underside onto the throat/neck area of the face cell. If that reads dirty, the ask is a 1-row addition of plain throat-scale texture.
3. Nothing else. The sheet is a fit.

**Child faces = the skink tier.** 25 small-lizard faces exist; that is an explicit invitation for a SHORTENED clone (dwarf precedent, scale ~0.8) carrying child-face cells — mapped in Sec. 6.

## 6. ROSTER MAPPING (human blueprint → existing 8-unit lizard roster)

Existing roster in `battle_system/data/regiments/`: dreadfen_spears, scaleguard, sunscale, misthunter, fenrunner, raptor_rider, fen_behemoth, lizard_general — all currently wearing borrowed orc/goblin Dark Omen atlases (boarboyz, gobarch, blackorc, ironbrks, troll...). Mapping:

| Human blueprint | Lizard unit | Sheet set | Build |
|---|---|---|---|
| Spear | **dreadfen_spears** | **4 Swamp Hunters** | Base lizard + spear prop. Straight port. Fen fiction matches the set name. |
| Sword+shield | **scaleguard** | **6 Temple Guard** | Base + shield from belts/bracers/misc row. Straight port. |
| Sword (2h elite) | **sunscale** | **13 Golden Scale** (alt: 8 Sun Priests) | Base + crest-heavy face cells (gold rows of the atlas) + club/macuahuitl. |
| Archer | **misthunter** | **11 Chameleon Stalkers** | Ranged (weapon_class 1 already) — give **javelin or blowpipe**, not a bow; bow reads human. Mixamo throw clips exist. |
| Crossbow | **fenrunner** | **1 Bone & Fiber** | NO crossbow — fiction fails. Recast as skirmisher: **skink tier — shortened clone (~0.8, dwarf precedent) wearing the 5×5 CHILD faces**. Sling/dart, no crest fin. |
| Musket | **— none. Flag: fiction fails hard.** | — | Slot filler = fen_behemoth (below) as the "power" pick, or a salamander/venom-spitter creature later. Do not give lizards guns. |
| Unarmed crew | Not needed until lizards get machines; skip. | — | — |
| Light/heavy cavalry | **raptor_rider** | **15 Beast Tamers** (set name is literally this unit) | See risk below — mount has no clean donor. |
| (no human equiv) | **fen_behemoth** | **10 Ancient Bloodline** or **12 Obsidian Guard** | Enlarged clone (scale 1.4–1.5, bulk the torso loops) — same precedent as dwarf=shortened clone. Currently wears the troll atlas. |
| General | **lizard_general** | **14 Dragonblood Order** (alt: 2 Ceremonial Finery) | Sunscale build + crest + open-crown helmet cell + unique atlas row. |

Sets left in reserve for future units: 0, 2/8 (priest caste → future caster), 3 Jade Guard, 5 Sothrax Clans, 7 Coastal Raiders, 9 Serpent Cult — a second wave of regiments costs paint only.

**Raptor mount — the one shape with no donor.** Options: (a) duplicate the human roster's horse and edit: shorten neck, add wedge head via the same face-loop extrusion, add tail tube — a "fen drake" quadruped, cheap and rig-compatible with horse clips; (b) true bipedal raptor = new skeleton + new clips, expensive, violates clone-first. **Recommend (a) now**; true raptor only if Caleb rules it worth a Tegnar-class exception. If neither, raptor_rider ships last.

## 7. RISKS & TRADEOFFS

1. **Wedge-head+helmet conflict**: any human helmet cell clips the snout. Sacrifice: lizards get almost no helmet variety — armor identity moves to shields/paint.
2. **Tail vs Mixamo clips**: sit/crouch/death clips will drive the tail root underground. Mitigation: tail angled slightly up at rest; accept minor ground clip (PSX-authentic); worst clips get a 2-key tail fix on the sway layer.
3. **Sprite-render future**: locked safe ONLY if the authored sway loop is the base layer. If we go procedural-only, the sprite pipeline gets a dead tail. Named and solved above — do not reorder.
4. **Sheet delivered and checked** (`other armies textures.png`): only two soft spots — tail borrows the pants cell (verify no hem bleed) and the snout underside has no dedicated paint (UV onto the face cell's throat area first, ask only if dirty). Frontal face cells on a wedge head is a projection problem we solve in UV, not a paint problem — verify on head #1 before batching.
5. **Ripped references** (Overlord, Vagrant Story rips): study only. The one shippable transplant donor is the CC-A 200+ pack — but the chosen plan needs no transplant at all, which kills the license risk entirely.
6. **Rest-pose knee-bend experiment** may slide feet in retargets — test one walk clip before adopting; drop it without regret, snout+tail carry the read alone.
7. **SpringBone at regiment scale** unprofiled — cuttable polish, never a dependency.
8. What is sacrificed overall: no digitigrade legs, no jaw, no musket-line — anatomy fidelity and roster symmetry traded for retarget integrity and the PSX register. That is the correct trade; the silhouette marks (snout, tail, crest) are all cheap and all kept.
