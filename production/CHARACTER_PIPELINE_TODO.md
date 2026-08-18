# Character Pipeline — Working Tracker
Decree: `war_room/synthesis.md` (2026-08-18). Analyses in `war_room/analysis/`.

## Ruled by Caleb 2026-08-18
- **D1 renderer fence: DEFERRED by Caleb** — "just make the models for now and ill worry
  about that stuff later." Build models; no sprite-contract work yet; keep flat-side-view
  silhouette bench checks (cheap insurance either way).
- **D2 musket slots: race-flavored replacements ADOPTED** — undead Necromancer's Aides,
  horde Stone Hurler crew, lizardmen none (behemoth is the power pick); musket is a
  human-exclusive identity unit.
- **D3 MVP cut list: ADOPTED.**

## Still awaiting Caleb
- [ ] Fen drake vs true bipedal raptor (Tegnar-class exception) — not blocking

## In flight
- [ ] Human spearman template — built; UV-alignment + hair fix pass running (live window)
- [ ] BODY SKINS — ALL RACES sheet — Caleb generating from provided prompt

## Queue — RE-ORDERED by Caleb 8/18: "one of each race type first... and than well give each one a weapon and start like that"
**Race-proof lineup wave (one armed representative per race, THEN roster depth):**
- [x] 1. Human spearman + spear — **PASSED Caleb's eye 8/18** ("looks like a basic milita
      unit"); one defect: spear tip 180° flipped — fix dispatched. 608 tris, kettle helm
      (pith-helmet donor; sheet only has nasal helms — his call open), Mosin-rod spear.
- [x] 2. Skeleton warrior — **DONE 8/18**, saved in `undead_army_units.blend` beside the human.
      434 tris, bare skull (helm would hide the palest identifying element; rusted nasal helms
      go to the undead LINE tier instead). Shrink measured: forearm 0.62 · shin 0.69 · neck
      0.63–0.67 · waist 0.64 · chest 1.02 kept · head 1.08. **UV hash identical to the human,
      0/958 loops differ — the recipe is proven.** Replacement agent caught the prior agent's
      false claims: the ivory slab was never shrunk (110px, 12 skull polys sampling it, incl. a
      FRONT-facing jaw poly) and the waist was never shrunk at all. Both fixed by measurement.
      Open for his eye: flat untextured forearms/hands (the 70-degenerate-UV consequence), a
      small dark diamond on the crown, shins milder than the architect's spec, skull-vs-helm.
- [ ] 3. Orc bruiser + choppa — IN BUILD (`horde\horde_units.blend`); **carries the RETARGET
      GATE** (hunched rest pose vs Mixamo clips: hunch persistence, foot slide, gaze, grip drift)
- [ ] 4. Lizardman spearman + bone spear (snout + tail_01..04)
- [ ] 5. HORSE + UNDEAD HORSE variant (Caleb 8/18: pulled into proof wave; headless agent
      running → D:\Projects\Asset COllector\mounts\; donor = RECON world/animals cow/buffalo
      rig first, online CC0 fallback authorized)
- [ ] 4b. **HALF-ROTTED REVENANT** (Caleb 8/18) — same body, asymmetric treatment: one arm +
      opposite thigh kept at donor width (rot has bulk), exposed limbs bone-thin; decay palette
      (`all skin sheets.png` ROTTING FLESH cells + RECON `zed_rotted_recovered_gore_tex.png` +
      zombie face atlas rows 5–6 = 20 advanced-decay heads). Desiccated Horde / Bone Revenant tier.
- [ ] 6. **REVIEW LINEUP** (Caleb's ask: "put them in one view window so i can review them all")
      → `assets\models\units\REVIEW_LINEUP.blend`: all figures appended in a row 1.5m apart,
      armed from the armory, feet on z=0, + both mounts, ground plane + light, live viewport
      framed 3/4 front on the whole row, durable render at `production\review_lineup.png`,
      and `REVIEW_LINEUP.md` listing tris/scale/sheet/weapon/open items per figure. **DO LAST.**
- [ ] (goblin joins when horde roster starts — orc proves the hunch first)

**LAW (Caleb 8/18): every model ships with a bone rig.** No unrigged deliverables anywhere
in the program — weapons excepted (props), but every creature/character is skinned to an
armature before it counts as done.

**Then (original R7 depth, per MVP cut):**
- [ ] Human roster from template (sword, sword+shield, archer, crossbow, musket, crew)
- [ ] **HORSE** — critical path: ur-donor for wolf/boar/bone-horse/drake
- [ ] Human cavalry riders · undead knight · goblin melee/archer + wolf rider · skink + drake rider
- [ ] Sprite turntable script (8 dir × 13 frames, 64×128, magenta key) — after D1 ruling
- [ ] Contact-fix pass over shared grip poses per horde body (budgeted, R2)

## ARMORY — DONE 8/18 (`D:\Projects\Asset COllector\armory\`)
20 weapons, 2,058 tris total, 175KB of GLB, **zero embedded images** (wave1 is untextured flat
materials; palette extended rather than introducing a texture pipeline — no texture debts).
Hero four exported first: human spear 84 · undead rusted_sword 84 · horde choppa 84 · lizard
bone_spear 84. Full: human 6 (spear, arming_sword, longbow, crossbow, musket, lance) · undead 5
(rusted_sword, rusted_spear, rotted_shield, necromancer_staff, war_standard) · horde 4 (choppa,
crude_spear, goblin_shortbow, crude_round_shield) · lizard 4 (bone_spear, macuahuitl, javelin,
blowpipe) · shared round_shield.
**Convention (measured off CoG wave1, not invented): business end +Y, edges face ±X, up +Z,
origin at the natural hold point** (sword at crossguard, spear at forward hand); shields in XZ
with normal ±Y. Weapons carry 2–4 materials each, not one.
Musket donor: `CatacombsOfGore\assets\weapons\musket\ps1_musket_tp.obj` (already existed, better
than the Mosin edit) — its `MARKER_*` boxes are grip datums, documented in the README.
Verified by `tools/export_verify.py` + `tools/reimport_check.py`, 0 failures, donors untouched.
Second pass in flight: heater shield (CC0 donor now that Sketchfab is on), skull finial on the
necromancer staff, larger war standard banner.
**Open swap decision:** the spearman currently carries the Mosin-derived improvised spear from
his own build; the armory `spear.glb` is now the canonical asset. Swap when convenient.

## CLIP LIBRARY — DONE 8/18 (`D:\Projects\Asset COllector\mixamo_clips\`)
50 clips, all verified non-truncated, catalog at `CLIP_LIBRARY.md`. universal 22 · brute 8 ·
goblin 7 · lizard 5 · caster 5 · undead 3 **+ 21 reused from RECON** (that 21-clip zombie set —
idle a–e, walk, run, attack, crawl, death, dying, stand_up a–c, stumbling, turn, reaction_hit,
agonizing, scratch_idle — was deliberately NOT re-downloaded). Params uniform: FBX, no skin,
30fps, in-place ON where offered (only traveling clips have that checkbox).
**Every race proof is armed with idle + march + attack.**
**THE SPEAR GAP: Mixamo has NO spear/polearm/halberd/pike clip at all.** Stand-in downloaded:
`Bayonet Stab` (`bayonet_stab_SPEAR_THRUST_STANDIN.fbx`) — a two-handed rifle-and-bayonet
forward thrust that IS structurally a spear thrust; swap prop for shaft, no re-timing.
One-handed alternate: `Standing Torch Melee Attack Stab`. A BRACED spear-vs-charge pose has no
donor anywhere and must be authored in Blender.
Other absent slots and their substitutes: no goblin clips → crouch family + Dwarf gait · no
lizard clips → Ninja family · orc has only `Orc Idle` natively → Mutant pack · no blowgun →
archery set with arms re-posed to mouth level. Catalog quirk: searching `magic` returns
nothing; the mage pack is only reachable via `spell`.

## Sheets (all delivered, D:\Projects\Asset COllector\)
`unit skin sheets humans.png` · `other armies textures.png` (lizard/horde columns) ·
`undead specific.png` (beats shared for undead) · **`all skin sheets.png` (8/18 11:45 —
BODY SKINS: human skin ×6, lizard scale/belly/tail/crest, undead bone/limb/ribcage/rot,
orc-goblin greens + warpaint, MOUNT HIDES strip: horse/wolf/boar/skeletal-horse/drake).
All body-skin + mount gaps CLOSED.**

## Deferred by decree
1-bit alpha polish · SpringBone tail polish · monsters (troll/giant/behemoth/dragon/wyvern) ·
second cavalry tiers · generals (re-dress later) · fanatics spin clip · extra artillery crews

## Standing laws for builders
**TONE-MATCH LAW (Caleb 8/18, "important for any unit we make so they read right"):** every
unit's exposed body-surface tone MUST match its face-cell tone — skin to skin, bone to bone,
green to green. The base body carries ~70 degenerate single-pixel UV polys (hands, forearms,
neck) that silently sample an arbitrary texel; every new unit must deliberately repoint them
to material matching its face cell, and the verify pass compares mean RGB of face-cell
skin region vs body-skin texels before calling the unit done.
Sheet set identity = POSITION not printed label (labels garble) · race blends embed own
sheet/crop only, ≤1MB · clips bake in Blender, never retarget in Godot · tail bones
`tail_01..04` under mixamorig_Hips, never mixamorig-prefixed · uniform armature-object
scale is the only legal shrink · rest pose virgin for undead; horde hunch gated by R2.
