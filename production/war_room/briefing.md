# War Room Briefing — 2026-08-18 (evening)

## Summoner's query

> "What else can we do to improve this game prototype into a reusable engine
> from a triple-A strategy game company?"

The ask is not "what features are missing." It is what separates **a prototype
that works** from **an engine a studio would build several games on**.

## The evidence this Council must reckon with

Today's session fixed twelve defects. Nine of them share ONE shape:
*a system was fully built, correct, and its last link was never connected —
and nothing in the project noticed.*

| System | What was built | What was missing |
|---|---|---|
| Unit veterancy | 4 XP sources, thresholds, bonuses, campaign persistence | 3 of 4 sources had ZERO call sites |
| Veterancy dilution | Napoleon-style replenishment penalty | decremented a level recomputed from untouched XP — a no-op |
| General traits | thresholds, conflicts, pool, save/load | `unlock_trait()` never called; results only `print()`ed |
| Trait capacity | MAX_TRAITS | equal to STARTING count — generals born full, could never earn |
| Commander rank | 4 ranks, bonuses, all wired | 2 of 4 unreachable (all gated on the same threshold) |
| Melee attack cycle | wind-up/strike/recovery sized to one tick | recovery consumed a WHOLE EXTRA tick — half of all ticks dead |
| Artillery | full firing + targeting stack | two hard "never move" blocks froze guns out of range |
| Unit card bar | selection, chevrons, states | synced with `reg == regiment` — only ONE card could ever light |
| Trait modifiers | 13 exported modifiers | ~half had no consumer; content promised effects never applied |

Plus: an `Array -> Array[Node]` error spamming twice per frame in every battle
for days, and RVO avoidance priorities inverted against Godot's semantics.

**This is not bad luck. It is the absence of the thing AAA engines have and
prototypes do not: something that fails loudly when a system is not connected.**

## Standing constraints (project pillars — non-negotiable)

1. **Godot 4.7 only.**
2. **Engine-first**: combat engine to 100% before campaign expansion.
3. **Visual-agnostic**: code must not assume 2D sprites or 3D models — his
   2D/3D decision is explicitly still open.
4. **Reusable across eras**: medieval fantasy first, but the same engine must
   carry WW1/WW2/modern and a real-time Combat-Mission-style wargame.
5. **Never push to the public GitHub remote** (rip-art placeholders present).
6. His eye is the final arbiter on feel and pacing.

## What the Council must produce

A **prioritised, evidence-grounded** answer — not a feature wishlist. For each
recommendation: what it costs, what it buys, and what is sacrificed. Rank by
"what would a studio refuse to ship without."

## Architects summoned

- technical-director (architecture, testing, CI, the systemic defect pattern)
- lead-programmer (code health, data/content pipeline, tooling)
- game-designer (what "reusable across eras" actually demands of the design)
- ux-designer (the AAA presentation gap — HUD, feedback, onboarding)
- devils-advocate (what this plan gets wrong; what NOT to build)
