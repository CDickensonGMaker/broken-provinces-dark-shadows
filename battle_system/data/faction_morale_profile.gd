class_name FactionMoraleProfile
extends Resource

## Per-faction OVERLAY on BattleRules morale values (§F2 of the NTW-study
## follow-ups; production/war_room/analysis/ntw_mod_study.md APPLY #2 —
## the K&Z impetuous-threshold trick as data, not a Personality enum branch).
## Looked up ONCE per regiment, by RegimentData.faction, in UnitMorale — never
## re-fetched per tick. Every field defaults neutral: a missing profile, or a
## profile with every field at default, produces bit-identical behavior to
## the base BattleRules values.
##
## This overlays SUSCEPTIBILITY and TIMING, not causation — causes_fear /
## causes_terror / immune_to_psychology stay authored per-regiment on
## RegimentData (Psychology group) and are untouched here.

const PROFILE_DIR: String = "res://battle_system/data/morale_profiles/"

## Added to average morale before state-band classification in
## UnitMorale.get_morale_state(). 0.0 = no shift.
@export var state_band_offset: float = 0.0

## Multiplies the rout-contagion radius (nearby-friendly-routs cascade).
## 1.0 = unchanged.
@export var rout_contagion_radius_mult: float = 1.0

## Multiplies the rout/rally stabilization window (UnitMorale.RALLY_GRACE_SECONDS).
## 1.0 = unchanged.
@export var rout_timeout_mult: float = 1.0

## Multiplies flank/rear-attack morale shock magnitude. 1.0 = unchanged.
@export var flank_penalty_mult: float = 1.0

## Multiplies Fear/Terror event magnitude taken. 1.0 = unchanged; 0.0 = immune
## (paired with immune_to_psychology, not a replacement for it).
@export var fear_susceptibility_mult: float = 1.0


## Fail-soft loader mirroring AIPersonality.for_faction(): a missing or
## unloadable profile returns null, and every call site here treats null as
## neutral (all offsets 0.0, all multipliers 1.0) — never a hard failure.
static func for_faction(faction_id: String) -> FactionMoraleProfile:
	if faction_id == "":
		return null
	var path: String = PROFILE_DIR + faction_id + ".tres"
	if not ResourceLoader.exists(path):
		return null
	var profile := load(path) as FactionMoraleProfile
	if not profile:
		push_warning("FactionMoraleProfile.for_faction: preset for faction '%s' failed to load, using neutral" % faction_id)
		return null
	return profile
