# War Room Briefing — 2026-08-18

## Summoner's query (Caleb, verbatim intent)

Plan the PSX character pipeline equivalents of the Human Empires army for the other three
Dark Shadows races. Each race must carry unique PSX rig/mesh features so its units READ as
that race at RTS distance:

- **Lizard Men** — longer face (snout) and a TAIL.
- **Undead Skeletons** — skinnier in spots, a mix of ribs and bones showing.
- **Orcs** — bulkier and brutish.
- **Goblins** — smaller bodies, larger oval heads, long noses.

He has a SHARED texture sheet all non-human races can use (same format family as
`D:\Projects\Asset COllector\unit skin sheets humans.png` — 16 clothing sets ×
vest/pants/sleeves/extra × ~6 colorways, helmet row, shoulders row, belts/shields row,
10×10 face atlas). Not yet delivered; layout assumed similar until he drops it.

Directive: "do lots of research online of models that hit these marks."

## Constraints (standing rulings)

1. **The RECON PSX stack is the base** (ruled this session): every race derives from
   PSXRig (41 bones, `mixamorig_*`) + the joined PSX body appended from
   `C:\Users\caleb\RECONgame\assets\us\characters\us_base_v3.blend`. Mixamo drop-in
   compatibility is the crown jewel — bone renames are banned.
2. **No procedural geometry generation** — duplicate known-good meshes and edit, or
   transplant from reference models. New shapes with no donor get flagged to Caleb.
3. Precedent already ruled 8/2 (PSX pivot): "dwarf = shortened clone, goblin = rest-pose
   hunch, Tegnar = new skeleton" — clone-don't-rebuild is the pattern.
4. Human roster being built NOW in `assets\models\units\human_empire\human_empire_units.blend`:
   spear / sword / sword+shield / archer / crossbow / musket / unarmed crew / light+armored
   horse / light+heavy cavalry. Non-human rosters should map onto it where the fiction allows.
5. PSX register: low-poly, low-res, Closest filtering, painted detail over geometry,
   silhouette does the reading. Possible future 3D→2D sprite render — nothing may preclude it.
6. Godot 4.7, one .blend per race family, exported GLB embedded textures < 1MB.

## Architects summoned

- lizardman character architect (analysis/lizardman_architect.md)
- undead character architect (analysis/undead_architect.md)
- orc & goblin character architect (analysis/orc_goblin_architect.md)
- devil's advocate + systems (analysis/devils_advocate.md)
