class_name UnitType
extends Resource

## Unit archetype ID space. Per-unit stats live on RegimentData .tres files;
## archetype-vs-archetype combat data lives in matchup_matrix.tres
## (UnitArchetypeMatrix), read through MatchupCalculator.

enum Type {
	INFANTRY,
	CAVALRY,
	RANGED,
	ARTILLERY,
	GENERAL,
	MONSTER
}
