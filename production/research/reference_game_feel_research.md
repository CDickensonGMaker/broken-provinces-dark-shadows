# Reference-Game Feel Research (2026-08-18)

Games studied: Shadow of the Horned Rat + Dark Omen (direct ancestors), early
Total War (Shogun/Medieval/Rome battle layer), TW: Warhammer, Wargame/WARNO +
Combat Mission (the second target market). [KB] = domain knowledge where no
fetchable source existed; sources inline otherwise.

## A. ORDER-GIVING UX
The Total War grammar (the industry answer to "clunky cursor-laying"):
- Plain right-click = move (keep width/facing). **Right-click + HOLD + DRAG =
  paint the formation line**: drag direction sets facing, drag length sets
  frontage. One gesture = position + facing + width. (academy.totalwar.com
  battle controls; Steam drag-facing threads)
- While dragging, a **live ghost preview** of the ranks renders at the
  destination. [KB — Shogun 2 onward]
- ALT-drag = group move preserving relative formation; SHIFT+right = queue
  waypoints (chained arrows), SHIFT+hold-drag = draw path; double right-click
  = run; CTRL+drag = walk; Backspace = halt; **hold Space = show every unit's
  destination ghost + path**. (Academy; TWW Advanced controls wiki)
- Right-click ON an enemy = contextual attack (sword/bow cursor swap);
  attack-move barely exists as a separate verb. [KB]
- Dark Omen/SotHR: regiments selected by clicking their **flying banner** (the
  banner IS the selection handle at PSX resolution); keyboard verbs C/F/H/B;
  +/- rank depth. (Dark Omen manual; dark-omen.org forums)

COPY, ranked: (1) drag-paint orders w/ ghost ranks; (2) ghost+arrow on every
order + Space overlay; (3) ALT group move; (4) shift-queue + double-click run;
(5) banner as selection handle + morale display.

## B. UNIT RESPONSE FEEL
- TW registers commands ~0.25s even at 4,000 entities; slower reads as broken.
- Every selection/order = instant **voice bark** (selection bark ≠ confirm
  bark). Dark Omen officers answer verbally.
- Motion grammar [KB]: front rank turns within frames; block **wheels** for
  facing changes (never mass-strafe); small corrections = men step in place.
- Obstacles: formations **break around trees/houses** — men path around
  locally, cohesion visibly drops (forest combat penalties), then men re-seek
  slots and reform. (RTW Heaven terrain guide; TWC forest threads)

COPY: order→first visible motion ≤0.25s + instant bark (80% of "responsive",
nearly free); wheel never strafe; per-man slot-seeking around obstacles with
visible reform; two barks per regiment minimum.

## C. BATTLE PACING NUMBERS
- Whole battle ~10 min; 20v20 stack fight 10-12 min (TW:WH2 forums).
- Even infantry melee: Shogun 2 ~1-3 min (community: TOO fast); Rome 2 launch
  too slow; community sweet spot **~2-4 minutes contact-to-rout**.
- Rout at ~**20% army casualties** typical (RTW); flank/rear = far earlier;
  rear charge ≈ insta-rout; general death + visible routs chain-rout
  neighbors. Fights to annihilation are the anti-pattern. (RTW Heaven "Math
  of Morale"; totalwar.org morale threads)

COPY: even melee breaks 2-4 min, loser 20-40% losses / winner 5-15%; big
flank/rear + chain-rout morale multipliers; ~10 min battle target.

## D. GROUNDING / TERRAIN
- Every TW soldier is **individually snapped to the heightmap**; bodies stay
  vertical (no slope pitch for humans). Per-soldier snap is THE load-bearing
  trick. [KB]
- Bridge/river maps = the most-remembered early-TW battles: impassable river,
  1-3 known crossings, defender compresses, attacker funnels. Newer titles
  dropped them; players complain. Fords in early TW = slow + combat penalty.
  (totalwar.org river/bridge maps; Steam WH3 river threads)

COPY: per-soldier heightmap snap (the #1 amateur tell when missing); ship a
bridge map early; ford = slow+penalty zone.

## E. UI LAYOUT CONVENTIONS
Classic TW HUD (stable 20+ years): unit cards bottom-center (health bar,
chevrons, ammo; **flash red under attack, grey on rout**; cards are select/
reorder UI) · stance toggles left of cards (halt/group/fire-at-will/skirmish/
guard) · minimap + speed controls (pause/slow/normal/fast) in a corner ·
in-world **banner over every regiment** = ownership + selection + morale
telltale · selection rings under soldiers. WH3 adds HUD scale slider, morale
bar on card. (Academy "what the UI does"; TW wikis)

## F. WARGAME / COMBAT MISSION LANE
- **LOS line tool** (CM): draw unit→point, colored clear/blocked with block
  point marked — the single most praised wargame UI element. WARNO: C = LOS
  cone at cursor + range rings. (Wargamer CMSF2; WARNO guides)
- Relative spotting + C2 chain with **order delay** for out-of-command units
  (the sim depth CM fans pay for). (CM wiki; Battlefront forums)
- Per-soldier soft factors; **suppression as a first-class visible state**
  (pinned ≠ hurt).
- CM already has real-time mode; its ancient engine is its most-cited
  weakness — the "modern cheap CM" niche is real. (Steam CMSF2 reviews)

COPY (cheap overlaps): LOS tool (one raymarch); suppression state on card +
banner; optional order-delay realism toggle; deployment phase (shared
furniture, we have it).

## TOP 5 OVERALL (feel-payoff per effort)
1. Right-click-drag formation painting with ghost preview.
2. ≤0.25s acknowledgment: front-rank turn + bark.
3. Per-soldier heightmap snap.
4. Unit cards flash-red / grey-rout.
5. Morale-break tuning: rout at 20-40% loser casualties in 2-4 minutes.
