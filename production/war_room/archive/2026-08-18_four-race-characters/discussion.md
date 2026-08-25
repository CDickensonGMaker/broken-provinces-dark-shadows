# THE DEBATE — Prototype to Reusable Engine
**War Room 2026-08-18 (evening) · BP_RTS_Dark_Shadows**

Five architects examined the repo independently. What follows is where they
agreed, where they collided, and what the Arbiter verified personally.

---

## 1. Unanimous, and worse than the briefing claimed

Every architect independently found MORE defects of the briefing's shape. The
nine became **fifteen**, and several are larger than anything in the original
table.

| # | Found by | Defect | Arbiter verified |
|---|---|---|---|
| 10 | technical-director | `apply_replenishment()` — **zero call sites**. Armies never recovered a man between battles; ~50 settlement `.tres` fed nothing; today's veterancy-dilution fix was attached to a function nobody calls | YES — only its own definition + one comment |
| 11 | technical-director | `REGIMENT_SAVE_FIELDS` hand-list drops 13 of 59 exports, including `kills_per_wound` — **his specials doctrine silently reverted on campaign load** | YES — grep confirmed absent |
| 12 | game-designer, devils-advocate | `LOSSystem` — 259-line autoload, `can_see()` **zero callers**. No line-of-sight in combat at all; both sides always see everything | YES — zero callers |
| 13 | game-designer | `BattleConstants` — documented as "ALL game balance values", **zero consumers**, and diverged: `MELEE_TICK_RATE` 0.2 vs live 3.5 (17×) | YES — and worse than reported |
| 14 | devils-advocate | `ambient_battlefield.gd` (175 lines, autoload) zero consumers; `building_manager.gd` (296 lines) one null-guarded caller — settlements can never be built | YES |
| 15 | ux-designer | `LOOSE` and `SCHILTRON` formations have live tuned combat consumers and **no button anywhere**; `GUARD` stance likewise unreachable | — |

**This is not fifteen incidents. It is the project's dominant failure mode.**
Roughly 20,000 lines — a quarter of the codebase — has no consumer.

## 2. The sharpest disagreement: what lesson to draw

**technical-director** and **lead-programmer** both ranked a boot-time
integrity/wiring pass first. **devils-advocate** attacked the instinct behind it:

> "1,338 lines of tests already exist and caught zero of the twelve defects —
> they couldn't, since every defect was a *missing call*. That is the strongest
> available argument against 'write more tests.' I found three new dead systems
> with `grep | wc -l` in five minutes. The bug class the Council is about to
> build heavy infrastructure against is already catchable by a shell one-liner
> nobody runs."

**The Arbiter finds for the Devil's Advocate on method, and for the directors on
priority.** Both are right about different halves. The defect class is real and
must be caught mechanically — but the correct instrument is a *reachability
check*, not a test suite. A unit test asserts a function returns the right
answer. Every one of these fifteen defects was a function that was never asked.

Decisive measurement (Arbiter, ran the game — no architect could): the probes
are FAST. Trait audit 3s, campaign loop 21s, combat 5v5 30s, all 33 maps 78s.
A ~60-second gate is available **today** and nothing runs it. No CI, no hooks,
and `assert(` appears **0 times in 92,247 lines** against 1,060 `print(`.
The project narrates; it never claims.

## 3. Where the era pillar actually stands

**lead-programmer** and **game-designer** converged from different directions,
and the news is better than expected in one respect and worse in another.

Good: `battle_system/` → campaign independence is **TRUE** (verified: one
comment, zero code references). This is the project's best structural asset and
the thing that makes "engine" a defensible word at all.

Bad: **the engine owns the nouns.** `UnitType.Type` is a 6-value compiled enum
that is the spine of 8 subsystems. A WW2 tank filed under `CAVALRY` silently
inherits "+10% morale, mobile, can flee". Weapons are the one ID space that
never got the data pass — a 200-line hardcoded static Dictionary, while
formations and abilities already use the correct directory-scanned `.tres`
registry.

Worst: the era seam is **shape without substance**. `FirePattern.CONTINUOUS`
has 6 live branches in the hottest firing path and `suppresses` is consumed —
but **no weapon sets either**, and 0 of 67 regiment `.tres` use any era
override. The multi-era tax is already being paid for a capability that has
never once executed.

Adding a WW2 faction today is **~60% code edit** across 7 files in 3 directories.

**game-designer's warning the Arbiter weighs heaviest:** re-keying the four ID
spaces is roughly a month producing *no visible change to the battle his eye is
judging*.

## 4. Where UX dissented

**ux-designer** rejected the assumption embedded in the query:

> "The presentation is further along than assumed — the gap is addressability,
> not polish. 4 of the reference research's Top 5 feel items are already done."

But found the same disease in its own domain: `DarkShadowsTheme.create_theme()`
is a competent 302-line Theme with **one consumer** (the main menu); battle and
campaign UI ignore it. `ThemePack` — the advertised era-swap seam — has **zero
`.tres` instances and zero `set_active()` calls**, so it always returns
hardcoded medieval defaults.

Recommended AGAINST: a tutorial or encyclopedia now, and rebuilding the working
HUD into `.tscn`.

## 5. What the Devil's Advocate demanded be CUT

- 2.7 GB repo (`.git` 840 MB) that is *forbidden from being pushed*
- `unit_zoo_controller.gd` at 3,476 lines — **larger than `regiment.gd`**, the
  biggest file in the project, and it is a test bed
- ~3,000 lines of sprite-atlas tooling serving a 2D/3D decision still undecided
- **Four simultaneously-live master plans**, none finished, one person

> "The engine pillar isn't wrong in kind — the architecture is sound and the
> data layer is real — but it is ahead of the game and should be *closed*, not
> widened."

## 6. The one thing nobody disputed

`battle_system/`'s independence is clean; the per-soldier morale model
(`MoraleComponent` per man, aggregated by `UnitMorale`) is genuinely reusable
and is the Combat-Mission lane's hardest requirement already built; the resource
layer is real.

**The foundation is sound. Too much was built on it and too little connected to
it.**
