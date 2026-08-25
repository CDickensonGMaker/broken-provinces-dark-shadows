# THE DECREE — What Makes This an Engine
**War Room 2026-08-18 (evening) · BP_RTS_Dark_Shadows · Arbiter's synthesis**

Analyses: `analysis/technical_director.md` · `analysis/lead_programmer.md` ·
`analysis/game_designer.md` · `analysis/ux_designer.md` ·
`analysis/devils_advocate.md` · debate: `discussion.md`

---

## The finding that governs everything else

The Council was asked what separates this prototype from an engine a studio
would build several games on. It found the answer by accident, five times over,
in five independent investigations:

**This project's dominant failure mode is that things get built and never
connected — and nothing anywhere notices.**

Fifteen confirmed instances now, up from nine. A quarter of the codebase
(~20,000 lines) has no consumer. An entire line-of-sight system, autoloaded
into every battle, has never been called. The campaign's replenishment — the
economic spine of a Napoleon-style layer, with fifty settlement resources
feeding it — has never run once. The file documented as the authoritative
balance table is read by nothing and is 17× wrong.

This is what actually separates the prototype from the engine. **Not features.
Not architecture — the architecture is sound.** A studio's engine has an organ
that screams when a system is orphaned. This one has 1,060 `print()` calls and
zero `assert()`.

Everything below follows from that.

---

## THE DECREE

### D1 — Build the reachability gate. Not a test suite. (~2 days) — FIRST

The Devil's Advocate won the method argument: 1,338 lines of existing tests
caught **zero** of these defects, because a unit test asks "does this return the
right answer" and every defect was a function nobody asked at all.

Build instead:

1. **A wiring manifest probe** — a declared list of systems that MUST be
   reachable (`LOSSystem.can_see`, `apply_replenishment`, every `.tres`-backed
   registry entry, every formation/stance with a combat consumer), asserted at
   boot with an explicit allowlist for things intentionally dormant. Anything
   orphaned fails loudly and by name.
2. **Zero-counters inside the four probes that already exist** — a battle that
   fires no projectiles, a campaign turn that replenishes nobody, a formation
   with no button: these are defects, and the probes are already watching.
3. **A `run_checks` script + local pre-commit hook.** Measured today: trait
   audit 3s + campaign loop 21s + combat 5v5 30s ≈ **one minute**. The probes
   are good and fast. Nothing runs them. That is the whole gap.
4. **`assert()` on reachability**, not on arithmetic.

*Sacrificed:* two days of feature work, and some friction on every commit.
*Bought:* the class of bug that has consumed most of two sessions stops
recurring. Both directors ranked this first independently; the advocate's
objection was to the *instrument*, not the *goal*, and this is his instrument.

### D2 — Close the engine. Do not widen it. (ongoing discipline)

Adopted from the Devil's Advocate, over the multi-era recommendations:

- **The era seam is frozen** where it is. `FirePattern.CONTINUOUS` and
  `suppresses` stay (they are wired end-to-end and cost little), but **no
  further multi-era abstraction is built until the fantasy game ships.** The
  tax is being paid for a capability that has never executed once.
- **The 2D/3D decision is now blocking.** ~3,000 lines of sprite-atlas tooling
  exist to serve a ruling that has never been made, and Pillar 3
  (visual-agnostic) is *already violated* — `regiment.gd:183` holds a concrete
  `SpriteFormation`, touched 65 times sim-side. Either the pillar is real and
  gets enforced, or it is dropped and the sim commits. It cannot stay open.
- **`unit_zoo_controller.gd` (3,476 lines — larger than `regiment.gd`) is a
  test bed, not a game.** It is not maintained further.
- **Four live master plans collapse to one.** `FIX_THE_GAME_PLAN` is the
  survivor; the rest are archived as history.

*Sacrificed:* the WW2/Combat-Mission ambition is deferred, not abandoned. This
will feel like a loss. It is the price of shipping anything.

### D3 — Fix the nouns, but only the one that is bleeding (~3 days)

Weapons are the single ID space that never got the data pass: a 200-line
hardcoded static Dictionary while formations and abilities already use the
correct directory-scanned `.tres` registry. **Convert weapons to the existing
registry pattern.** This is not multi-era speculation — it is finishing a
conversion the project already started twice and completed twice.

**Deferred:** re-keying `UnitType`/faction/race to `StringName`. The
game-designer is right that it is the correct answer to the question as asked,
and right that it is a month with nothing visible to his eye. Revisit after the
fantasy game ships.

### D4 — Consolidate the lying balance data (~1 day)

`BattleConstants` (zero consumers, 17× divergence) and the third copy of the
to-hit tables in `tools/combat_stress_test.gd` mean the stress test simulates a
*different game than the one that ships*. Make the live constants authoritative,
delete or redirect the fossils. Already flagged in-file this session; the
deletion is the Council's to authorise, and it is hereby authorised.

### D5 — Resurrect what is already paid for, cheapest first (~1 day)

Not new features — **switches for content that already exists and is tuned**:
`LOOSE` and `SCHILTRON` formations (live combat consumers, no button), `GUARD`
stance, the suppression state (modelled, no UI). Registry-drive the stance and
formation bars with a startup assertion that every registered entry has a
control — which is D1's guard applied to UI.

### D6 — One Theme, then stop (~1 day)

`DarkShadowsTheme` is a competent 302-line Theme with one consumer. Author it as
a real `.tres`, apply it project-wide, delete the ~552 scattered
`add_theme_*_override()` calls it makes redundant.

**Explicitly refused:** tutorial, encyclopedia, HUD-to-`.tscn` rebuild,
InputMap migration (regression risk immediately after the feel work landed),
and any unit-test suite.

---

## What is NOT wrong, and must not be "improved"

- `battle_system/` → `campaign_system/` independence is **clean**. Do not touch it.
- Per-soldier morale (`MoraleComponent` per man) is genuinely reusable and is
  the Combat-Mission lane's hardest requirement, already built.
- The `.tres` resource layer, the signal bus, the probe tools, and the
  sprite MultiMesh architecture are all correct.
- 4 of the reference research's Top 5 feel items are done.

---

## The Arbiter's judgment, plainly

He asked what a AAA studio would add. The honest answer is that a studio would
not add anything first — **it would connect what is already there, and install
the thing that makes disconnection impossible to miss.**

The engine ambition is not wrong. It is *ahead of itself*. The foundation is
genuinely sound, which is exactly why the correct move is to stop pouring and
start wiring.

**Order of work: D1 → D4 → D5 → D3 → D6, with D2 as standing discipline.**

**Two rulings are HIS and block progress:**
1. **2D sprites or 3D models** — Pillar 3 is already violated; this cannot stay open.
2. **Whether the WW2/Combat-Mission lane is deferred** until the fantasy game
   ships, as this Council recommends.
