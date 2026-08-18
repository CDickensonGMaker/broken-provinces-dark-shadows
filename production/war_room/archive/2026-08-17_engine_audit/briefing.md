# War Room Briefing — 2026-08-17

## Summoner's query (Caleb, verbatim intent)

Full audit of BP_RTS_Dark_Shadows. What are we doing good, bad, and how to improve. Goals:

1. Take the core battle engine and make it viable for BOTH medieval/fantasy games AND turn-of-the-century imperial-army games (his model: early-era Total War / Warhammer Total War early titles — "niche market for retro-styled versions of our favorite games").
2. Integrate the TerrainEngine with the newer map-generation learnings from RECONgame.
3. PSX-style battle maps with WATER and BRIDGES.
4. Reuse the CatacombsOfGore building sets for towns/villages on battle maps — and improve the placement logic.
5. His new Blender workflow can produce any model AND sprites.
6. He wants "a pretty easy to recreate game flow" per game — but notes the core prototype must truly work front to back, which he estimates at 40–50%.

## Constraints in force

- 8/1 ruling: RE-SKIN into Broken Provinces IP (Warhammer content must go).
- 8/1 two-games ruling: Empty Throne and Dark Shadows stay SEPARATE games; the old sequencing law said Empty Throne first — this query implies a redirect toward Dark Shadows-as-engine (surfaced to him in the decree, not re-litigated).
- Soldier visuals 3D-vs-2D was left ON THE FENCE 8/1; archived 3D-block system recoverable via git.
- Godot 4.6 project; no 4.6 binary was on the machine at last audit (4.5 + 4.7 binaries exist; RECON is 4.7-only).
- Projects live on the "onn Disk" flash drive (D:); RECONgame lives on C:.

## Architects summoned

Lead Programmer (engine-ification), Terrain/Technical Director (three-stack diff + water/bridges), Game Designer (front-to-back loop), Technical Artist (IP, sprites, building kits, placement). Devil's Advocate folded into synthesis.
