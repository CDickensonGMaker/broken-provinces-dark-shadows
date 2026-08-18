# The Debate — 2026-08-18 · Four-race PSX character plan

## Agreements (unanimous, no arbitration needed)

- **Silhouette-first, paint-second** is every architect's independent conclusion, from four
  different research trails (TWW2 Saurus zoom-out, MediEvil/Dark Omen, WC3 grunt, DA's
  64×128 atlas spec). Race features are cheap geometry breaks + value contrast, never detail.
- **No transplants needed for the race features.** All three race architects independently
  chose duplicate+edit of our own geometry (snout = extruded face loops, tail = tapered leg
  tube, tusks/nose/ears = extruded wedges, skull = edited head, skinny = loop scaling).
  The DA's feared "three flag-queues into one man" (Challenge 6) is largely dissolved;
  third-party donors demote to study references and one CC0 fallback skull.
- **Never retarget in Godot.** Lizard architect and DA converge: identical bone names across
  all races mean clips bake in Blender and drop on by name; Godot BoneMap is a documented
  bug class. Tail bones use a clean `tail_*` prefix precisely so no tool retargets them.
- **Musket has no literal equivalent in any non-human race.** All three flagged it
  independently.
- **The human horse is the mount ur-donor.** Wolf, boar, bone horse, and fen drake are all
  horse-clone derivations (orc & lizard architects, independently). No architect proposed a
  from-scratch quadruped.
- **The delivered sheet is a fit** for clothing/faces/kit across all three races, and the
  child-faces blocks resolve goblin heads and the skink tier for free.

## Disputes and their resolutions

### 1. Hunch mechanism — rest-pose edit vs additive layer (the sharpest conflict)
- **Orc architect:** rest-pose ROTATION edits compose under Mixamo's local-rotation curves →
  the whole library plays hunched automatically; hazards (gaze pitch, grip drift) are named
  and gated. Cites the 8/2 "goblin = rest-pose hunch" precedent.
- **Undead architect:** refuses to touch the rest pose at all — additive spine-curl NLA
  layer + 0.9× playback gets the shamble with the retarget basis pristine.
- **Devil's Advocate:** rest-pose edits under unedited curves risk un-hunched/double-hunched
  results depending on bake method; the "zero animation work" promise is false either way.

**Resolution:** race-appropriate, gate-protected. Undead take their architect's additive
layer (their rest pose has no reason to change — their marks are mesh+paint). Horde takes
the rest-pose hunch per the 8/2 precedent BUT nothing ships until the DA/orc **vertical-slice
gate**: one hunched clone playing walk/idle/attack side-by-side with the human base at RTS
camera AND sprite-render distance. If the gate fails, the horde falls back to the undead's
additive-layer mechanism — which is known-safe and costs one asset. Either way a **contact-fix
pass over shared grip poses is a budgeted line item**, not a surprise (DA's point stands).

### 2. Goblin shrink — does 0.7 scale foot-slide?
- **DA:** near-certain slide, hip translation curves are authored in full-size units.
- **Orc architect:** uniform ARMATURE OBJECT scale scales bones, mesh, and root translation
  together — zero slide; the danger is bone-level or non-uniform scale, which is banned.

**Resolution:** the orc architect's mechanism is adopted (uniform object scale is the one
safe shrink; RECON's 0.952 VC scale is live precedent). The DA's skepticism buys the same
vertical-slice gate before roster work — walk clip, feet measured, at both distances.

### 3. Renderer fence
DA's Challenge 0 is not really contested by anyone — the race architects each independently
noted their plan is "sprite-render safe" (authored tail sway, alpha-scissor, flat-side-view
bench checks), which concedes the point. **Resolution: recommend sprites-render-battles /
3D-as-source to the Summoner as Decision 1. Not the council's to rule — but every analysis
gets cheaper under it, and the current battle sprites are legally unshippable rips, so the
3D line's first customer is the sprite atlas either way.**

### 4. The sheet's missing body-skin cells
DA (zero body-skin cells) vs undead (one blocking gap: bone limbs) vs orc (bench first) vs
lizard (sheet is a fit) — differences of degree, same direction. **Resolved by events:** the
Summoner is generating a BODY SKINS — ALL RACES sheet mid-council from the Arbiter's prompt
(human skin tones, scale hide + belly plates + tail strip, bone limbs + ribcage +
rot flesh, orc/goblin greens + warpaint, and the full mount-hide strip including bone horse
and drake). This closes DA Gap A, Gap B, most of Gap C, undead ask 1/2/4, orc ask 1/2/3,
and the lizard tail/throat soft spots in one stroke. Remaining un-generated ask: 1-bit
alpha regions (undead ask 3) — deferred to a polish pass, v1 ships painted-only.

### 5. Scope
No architect contested the DA's arithmetic (70+ models). The race architects' own roster
tables show second-wave units costing "paint only," which IS the DA's cut-list logic.
**Resolution: adopt the MVP cut list as the build order; full rosters become texture-tier
follow-ups on the same bodies.**
