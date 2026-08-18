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
- [ ] 2. Skeleton warrior + rusted sword — IN BUILD (live window, `undead_army_units.blend`;
      loop-shrink recipe, `undead specific.png` set pos 2 + `all skin sheets.png` bone cells)
- [ ] 3. Orc bruiser + choppa (rest-pose hunch clone — this IS the horde vertical-slice gate, run it on this body)
- [ ] 4. Lizardman spearman + bone spear (snout + tail_01..04)
- [ ] 5. HORSE + UNDEAD HORSE variant (Caleb 8/18: pulled into proof wave; headless agent
      running → D:\Projects\Asset COllector\mounts\; donor = RECON world/animals cow/buffalo
      rig first, online CC0 fallback authorized)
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
