# UI CURRENT-STATE AUDIT — 2026-08-25 (read-only, file:line verified)

Companion to `../research_tw_controls_and_design_language.md`. Implementation reads BOTH.

## Theme infrastructure verdict
- NO project-wide Theme: project.godot has no [gui] section, no gui/theme/custom. Zero
  Theme .tres files exist.
- `ui/themes/dark_shadows_theme.gd` (class_name DarkShadowsTheme, static create_theme())
  is the ONLY theme — applied solely at main_menu.gd:23, hand-copied to its 4 sub-menus
  (main_menu.gd:102). Battle + campaign scene trees NEVER touch it → stock Godot default
  theme everywhere not explicitly overridden.
- 368 hardcoded Color() literals across UI .gd files; 60 StyleBoxFlat.new() calls.
  Worst: unit_card.gd 77 · battle_hud.gd 45 · dark_shadows_theme.gd 18 (the canonical
  palette itself) · battle_over_screen.gd 13 · unit_roster_panel.gd 12.
- 3-4 independent "gold/dark-fantasy" palettes coexist, numerically distinct:
  DarkShadowsTheme.COLOR_ACCENT #B38C59 · BattleHUD.COLOR_GOLD #D9B266 (duplicated in
  unit_card/battle_over/campaign_hud) · SettlementPanel.COLOR_GOLD #E6B233 ("Catacombs
  style", settlement_panel.gd:11-19) · scattered one-offs.
- FONTS: zero .ttf/.otf in the project; zero FontFile refs. Everything renders in
  Godot's built-in fallback font at per-widget font_size overrides (6-48px).

## Inventory highlights (full styling status)
- Battle HUD battle_system/ui/battle_hud.gd (1871 lines, 100% code-built): timer, tide
  bar, minimap (200x170 @ battle_hud.gd:318-321), compass, deployment panel, speed
  controls, command bar (halt/run/stance/abilities), selected-unit panel
  (battle_hud.gd:408-479,548-594; own COLOR_PANEL_* at :110-121), AAR, hover preview.
- Unit card battle_system/ui/unit_card.gd (1314 lines, code-built): portrait, name,
  state, health/morale/ammo bars, chevrons, status icons, artillery reload, ability
  cooldowns; card size Vector2(85,145) at :170; const block :19-90.
- control_group_bar.gd (groups 1-9/0) · battle_log.gd (Tab) · battle_minimap.gd
  (custom _draw) · battle_compass.gd · selection_box_overlay.gd ·
  regiment_banner.gd (in-world flags; silently falls back to "empire" banner key).
- Campaign: campaign_hud.gd + scene nodes in campaign_map.tscn AND campaign_map_3d.tscn
  (near-duplicates — VERIFY WHICH IS LIVE before touching). Top bar: Background =
  bare ColorRect(0.08,0.06,0.05,0.92); EndTurnButton/Contracts/Recruit = font_size
  overrides ONLY → stock gray buttons. TurnLabel has no color override
  (campaign_hud.gd:75-76). BattalionPanel = bare Panel, zero styleboxes.
- ZERO StyleBoxFlat (fully default look): army_comparison_panel.gd · mercenary_shop.gd
  (9 raw colors) · refit_panel.gd · reinforcement_panel.gd · BattalionPanel node.
- Partial: settlement_panel.gd 6 SB (own palette) · contract_card.gd 2 ·
  pre_battle_screen.gd 1 · unit_roster_panel.gd 2 · unit_detail_panel.gd 1 ·
  campaign_pause_menu.gd 1. campaign_border_frame.gd = NinePatch texture, layer 100.
- TOOLTIPS: no custom tooltip anywhere (_make_custom_tooltip = 0 hits) — every hover is
  the stock engine tooltip. AbilityCooldownOverlay pulls ThemeDB.fallback_font
  (battle_hud.gd:98).

## theme_pack.gd (Resource for emblem/banner/audio PATHS — unrelated to DarkShadowsTheme)
default_theme.tres referenced (:9,83-90) but DOES NOT EXIST → in-code defaults always.
Per-faction: human = emblem_empire.png + empire_units_banner.png (RIP ART) · undead =
emblem_undead.png (byte-identical to emblem_player.png — placeholder) +
undead_units_banner.png · horde = emblem_greenskin.png (FILE MISSING) + ork_units_banner
(RIP) · lizardman = emblem_woodelf.png (FILE MISSING) + dwarf_units_banner (RIP,
wrong race) · tegnar = CLEAN generated placeholders (Aug 24 21:49) · neutral =
emblem_neutral.png (FILE MISSING). Missing files are masked by ResourceLoader.exists()
guards → silent blank/wrong art.

## Faction colors — TWO disconnected systems
1. RegimentData.faction_color per .tres (authoritative): human #3366CC · undead #B7B099
   (bone) · horde #8C5724 · lizardman #268C73 · tegnar #731C17. Feeds gameplay tint +
   formation_3d team_tint shader param.
2. region_renderer.gd:18-24 faction_colors dict (campaign map fills) — STALE: keys
   "player/enemy/neutral/orc/undead"; no horde/lizardman/tegnar/human keys → those
   regions fall to region_color or neutral gray (:110-112). DRIFT, needs reconcile.

## Top-10 default-look offenders (by player stare-time)
1 campaign top-bar buttons (stock gray) · 2 BattalionPanel (bare Panel) ·
3 ArmyComparison/MercShop/Refit/Reinforcement (0 SB full-screen popups) ·
4 stock tooltips project-wide · 5 unit-card 77-literal internal drift ·
6 default Panel fallback wherever coverage partial · 7 three margin conventions
(8 vs 12 vs settlement's own) · 8 selected-unit panel own palette ·
9 TurnLabel unstyled next to gold siblings · 10 THE SEAM ITSELF: main menu themed,
95% of playtime unthemed.

## Implementer constraints (the gotchas)
- Per-widget add_theme_*_override calls BEAT any parent Theme unconditionally — setting
  a Theme changes nothing until those overrides are stripped/rewritten to defer.
- Most UI is code-built in _ready()/_setup_ui() with no .tscn — theme work = editing
  constructors, not scenes. Main-menu family + campaign top-bar skeleton are
  scene-authored (two near-duplicate campaign scenes; verify live one).
- Viewport 1920x1080, stretch canvas_items, fixed pixel offsets throughout — no
  scale-factor logic exists.
- project.godot [gui] default-theme registration BLOCKED while Caleb's editor is open —
  apply theme at root-scene _ready as the interim, register default later.
- ThemePack (asset paths) ≠ DarkShadowsTheme (widget styling) — do not conflate.
