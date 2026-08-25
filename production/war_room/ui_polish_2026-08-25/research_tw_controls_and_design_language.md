# UI POLISH RESEARCH — TW invariant controls + design language (2026-08-25)

Caleb's directive (verbatim, 8/25 pre-dawn): *"i also want to move the UI more away from
standard ai placement colors and feel and into a more polished triple AAA rts game"* and
*"i want to copy the basic ui controls that total war has in every title."*
We copy INTERACTIONS AND LAYOUT, never art assets. Companion audit:
`analysis/ui_current_state_audit.md` (when it lands). Implementation reads BOTH.

## PART 1 — PRIMARY: The Total War Invariant Control Scheme

Verified across Shogun 2 → Rome 2 → Warhammer 1-3 → Three Kingdoms/Pharaoh via Total War
Academy (official CA docs), the Total War Warhammer Fandom wiki, and community control
breakdowns. Where a binding drifted across the series it is flagged VARIES; the
interaction/layout is the INVARIANT to copy.

### Battle side

**1. Unit-card row (bottom-center) — the single most load-bearing invariant**
- One card per selected regiment, screen-fixed bottom-center, always visible in battle.
- Card contents: portrait thumbnail, green bar = strength/health, white bar beneath =
  morale, brown bar = ammo (ranged only), chevrons = experience rank. Fatigue is
  tooltip-only.
- Selection highlight ring on the card mirrors in-world selection, both directions.
- Bindings: left-click = select one; drag = box-select; ctrl+click = add (cards AND
  in-world); Ctrl+A = whole army; double-click a card = center camera (no follow).

**2. Control groups** — ctrl+click multi-select, Ctrl+[1-9] binds, bare number reselects.

**3. Group lock/unlock** — padlock icon on the group card (Ctrl+G some titles). Locked
groups hold formation and auto-split targets on a single-enemy order.

**4. Ability/stance button cluster** — contextual buttons (abilities, fire-at-will,
skirmish, guard) anchored to the fixed HUD next to the cards, populated per selection.
Never floating in 3D space.

**5. Formation-width drag** — right-click+drag paints the line; width = drag length.
Modifiers (VARIES by title — pick one, document as project convention):
plain right-click = walk · double right-click = run/charge · Ctrl+drag = walk into
formation · Alt+drag = run formed-from-center · Alt+Ctrl+drag = walk formed-from-center.

**6. Running toggle** — single right-click walk, double right-click run/charge. No
separate run key.

**7. Battle speed controls** — discrete button cluster (pause/slow/normal/fast), never a
slider, screen corner (top-right in current titles). PageUp/PageDown steps (VARIES).

**8. Radar/minimap** — screen-right (bottom-right modern). Friendly/enemy blips;
click = snap camera. Separate expandable tactical-map overlay.

**9. Spacebar overlay** — floating checkbox panel toggling HUD layers: unit flags,
movement paths, target lines, facing arrows.

**10. In-world unit flags** — billboarded banner + compact health/state above every
regiment; encodes selection (brighter/outlined), rough strength, order/rout state.

**11. Top strip (WH3-era, VARIES)** — army-strength/morale tide bar top-center + kill
counters per side.

**12. Tooltip depth** — layered: name/type header → numeric stat block → flavor line.
A details key (historically "I") expands to a full stat panel.

### Campaign side

**1. End-turn** — bottom-right, large, ringed by related actions in current titles;
turn counter beside it; unresolved notifications badge it and gate the turn.
**2. Treasury top bar** — top-center: treasury + next-turn income delta; faction special
resources append to the strip.
**3. Army/settlement panels** — contextual panel on selection: composition/garrison,
income, growth, control.
**4. Advisor/notification stack** — advisor top-left, dismissible; event stack gates
end-turn.
**5. Minimap** — screen-right, click-to-pan, expandable strategic map with layer toggles.

### Invariant vs varies (checklist framing)
INVARIANT (copy with confidence): bottom-center card row · screen-right minimap both
modes · bottom-right end-turn · right-click move/attack + double-click run · ctrl-click
multi-select + Ctrl+[1-9] · spacebar overlay · top-center treasury · top-left advisor ·
two-tier tooltips.
VARIES (pick one, record as project convention): right-drag modifier mapping · speed
hotkey · tide-strip presence · ability-cluster exact position · details-panel key ·
barrier bar (WH-specific; N/A unless a faction gets an analogous ward mechanic).

## PART 2 — SECONDARY: Design-Language Spec

Mechanism sources: CoH3 front-end overhaul (Felix Lai — one crisp type family; early
bright/saturated style pulled toward "grim, dark, rugged") · AoE4 (Stuart Ng/Kevin
Hustler — vertical resource-to-cost eye travel, minimized HUD footprint, non-linear text
scaling) · TW Warhammer UI art (Kononenko — bronze/rust/parchment-burnt-edge palette as
the anti-default move) · Northgard/Songs of Conquest/Battle Brothers (polish carried by
painted busts + hand-tuned dressing — hence our proceduralizable StyleBoxFlat recipe).

### Palette (neutral chrome tokens)
| Token | Hex | Usage |
|---|---|---|
| Iron Umber | #2B2620 | Base panel fill (frame layer), ~0.92 alpha over scene |
| Ink Shadow | #14110D | Inner/content fill, header strips, shadows |
| Oiled Steel | #4A4740 | Bevel highlight, disabled fill |
| Aged Brass | #8A6A3C | Default border/trim, neutral accents |
| Bright Brass | #C9A55C | Hover/active border |
| Bone Parchment | #D8CDB0 | Primary text |
| Blood Ember | #8C1F1F | Danger, low health, negative deltas |

### Faction accent slots (trim/border ONLY, never large fills)
human crown #46647C (placeholder slot — unverified against decree) · undead BONE #C9D6C9 ·
horde rust-ochre #A8551F · lizardman teal #2F7A6B · tegnar oxblood #6E1F22.

### Typography (OFL, Google Fonts)
Display/headers: **Cinzel** (small-caps monumental serif). Body/tooltips: **EB Garamond**.
Numerals/stat rows (optional): **Spectral** (tabular figures). Any text over the 3D scene
gets Ink Shadow 1-2px outline/shadow — never engine default shadow.

### Panel recipe (StyleBoxFlat, no painted textures)
- Outer frame: bg Iron Umber @0.92 · border 2px Aged Brass @0.85 · corner_radius 3-4px ·
  shadow 6px black @0.5 offset (0,3).
- Inner content (inset 2px): bg Ink Shadow @0.97, no border, radius 2px (two-flat-layer
  bevel, no gradient texture).
- Header strip: Ink Shadow @0.9, border_bottom 1px Aged Brass, Cinzel small-caps label.
- Corner ornament: small TextureRect motifs (~16-24px, one reusable motif; modulate to
  faction accent on faction-scoped panels, Aged Brass otherwise).
- Hover: border → Bright Brass, +1px, tween 0.08-0.12s. Pressed: bg darken ~15%.
- Selected (cards/groups): faction-accent ring + slow pulse (alpha 0.6→1.0, ~1.2s loop).

### Tooltip pattern
Header (Cinzel small-caps) + type/rank → stat grid (icon-prefixed rows) → 1px Aged Brass
hairline → ONE italic flavor sentence (Bone Parchment, reduced opacity). The flavor line
is what separates premium from placeholder.

### Layout conventions by impact
1 card row · 2 corner minimap · 3 anchored command cluster · 4 top-center strip ·
5 two-tier tooltips · 6 shared corner motif · 7 consistent two-tier typography.

### Feedback polish (effort : impact)
Low:High hover brighten + cursor swap · Low:High press scale 0.96 + darken ·
Med:High tooltip content authoring · Med:Med selection pulse · Med:Med corner motif
system · High:High sound hooks (hover tick, confirm, error, panel swish) ·
High:High in-scene selection outline shader.

### Portrait spec (for the Blender window's bust-render pass)
3/4 or straight-on bust, chest-up crop · fixed warm key light upper-left + cool rim
opposite · background = low-saturation blurred faction-environment fragment OR
faction-accent vignette gradient, never flat neutral · frame near-square ~1:1.1, inner
ring faction accent, outer border neutral chrome, shared corner motif · render once at
master resolution, downscale/cache.

### DO-NOT list (the default/AI-generated tells)
Engine blue/gray-blue anywhere · pure #000/#FFF · pill corners >8-10px · flat iconless
backgrounds · uniform soft gray shadows · name+one-stat tooltips · generic sans headers ·
faction color as large fill · static color-swap selection with no glow/pulse/sound ·
identical chrome across factions · bare corner-radius as the only ornament.

Sources: Total War Academy (battle controls; campaign UI) · TW Warhammer Fandom (battle
UI; advanced controls; ammunition) · gamepressure WH3 UI · felixlai.net CoH3 front-end ·
stuartng.art + kevinhustler.me AoE4 · Kononenko Behance TW Warhammer UI art.
