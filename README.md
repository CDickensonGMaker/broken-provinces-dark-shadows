# Broken Provinces: Dark Shadows

A 3D fantasy real-time tactics game built in Godot 4.7, in the spirit of late-90s regiment battle games. You lead a mercenary company through a campaign of contracts, and each contract plays out as a real-time battle between regiments of dozens of soldiers.

![Human Empire army library: 38 low-poly figures across 21 unit types](docs/images/army_library_human_empire.jpg)

## Key systems

- **Regiment battles.** Melee, ranged and artillery resolution with charges, flanking and rear attacks, fatigue, formations (line, column, wedge, square, shield wall and others) and per-soldier morale with routing and rallying.
- **Battle AI.** Generals on both sides with commanders, a threat heatmap, a spatial hash for neighbour queries and flocking for soldiers inside a regiment. AI-vs-AI battles run unattended for testing.
- **Crowd rendering.** Soldiers are drawn in batches: a MultiMesh billboard path for sprites and a 3D path that plays baked vertex animation textures (VAT) on low-poly figures, so a full regiment costs far less than one node per soldier.
- **Campaign layer.** A strategic map with contracts, a calendar, weather, buildings, traits and fog of war. Contract, march, battle, payment, next contract is a closed loop.
- **Four races.** Humans, Undead, the Orc and Goblin Horde, and Lizardmen, plus mercenary and Tegnar regiments: 69 regiment definitions in data.
- **Spells.** Projectile, area, self-aura, cone and beam spells with fire, ice, lightning, holy and dark damage types.
- **Signal bus.** Battle systems talk through a central `BattleSignals` autoload rather than direct node references.

![A regiment in formation under its banner](docs/images/title_keyart.jpg)

## Art pipeline

Every unit is built by Python scripts in Blender (`tools/blender/units/`): base body, armour, weapons, race scale, regiment variants and animation clips, then exported as GLB and baked to VAT. Each army is checked by a render sheet and a manifest (figure count, actions, materials, file size) before export. The five current army libraries hold 108 figures in total.

![Race lineup: human, horse, skeleton, orc, goblin and lizardman base figures](docs/images/race_lineup.jpg)

## Testing

Headless probes in `tools/` check that every battle map boots, that regiments actually engage in combat, and that the campaign loop closes, alongside a balance matrix that fights every matchup.

## Tech

- Godot 4.7 (Forward+), GDScript: about 89,000 lines, not counting addons
- Blender 5 with Python build scripts: about 64,000 lines

## How to run

1. Open `project.godot` in Godot 4.7. Older versions will not open it.
2. Press F5. The main menu leads to a quick battle (with an army builder) or the campaign.

Controls: WASD or edge scroll to pan, mouse wheel to zoom, middle mouse to rotate, left click or drag to select, right click to move or attack, Ctrl+number to save a group, Space to pause, +/- for battle speed, F1-F4 for formations.

Some third-party assets (sound effects, raw animation source files and older rosters) are not included in this repository, so a few test scenes and sounds will be missing.

## Status

In development, roughly 30% of the way to a first playable release. The battle engine and campaign loop work end to end. Artillery AI, difficulty selection and large-battle performance still need work. Unit art is mid-pipeline: models are built, animation and texturing passes continue.

## License

All rights reserved. The code is shared so people can read it. Third-party addons in `addons/` keep their own licences.
