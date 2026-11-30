# Pure data resource. No Node dependencies. Fully serializable.
class_name RegimentData
extends Resource


## Unit personality affects combat behavior (inspired by Stainless Steel mod)
enum Personality {
	NORMAL,      # Standard behavior
	DISCIPLINED, # Never breaks formation, slower to rout, won't pursue
	IMPETUOUS,   # May charge without orders, +10% attack, -10% defense
	FANATIC,     # Locked morale (cannot rout), +10% attack, -20% defense
	DEATHLESS,   # Cannot rout, NO stat modifiers (undead — 8/24 roster decree; pair with crumbles)
}

## Hero trait-based weaknesses (flexible system for any hero)
enum HeroTrait {
	NONE,
	ARROGANT,       # Weak vs INFANTRY (underestimates common soldiers)
	IMPATIENT,      # Weak vs RANGED (charges into arrows)
	GROUNDED,       # Weak vs CAVALRY (can't handle mounted foes)
	FEARLESS,       # Weak vs MONSTER (overconfident, doesn't retreat)
	DUELIST,        # Weak vs ARTILLERY (focused on single combat)
}

## Weapon class — defines reload, fire pattern, projectile base, line-of-sight rules.
## This replaces the implicit weapon-from-unit-name detection in CombatManager.
enum WeaponClass {
	NONE,            # Melee-only unit, no ranged weapon
	BOW,             # Volley fire, short-medium range, indirect arc OK
	CROSSBOW,        # Stagger fire, flat trajectory, requires LOS
	HANDGUN,         # Stagger fire, flat trajectory, slow but punchy, requires LOS
	THROWN,          # Volley fire, very short range, javelins/axes
	CANNON,          # Single shot per crew, direct fire, pierces ranks, requires LOS
	MORTAR,          # Single shot per crew, indirect fire (high arc), AOE on landing
	WAR_MACHINE,     # Catch-all for special weapons (warpfire, volley gun, doom diver)
	BREATH_FIRE,     # Dragon/monster fire breath - cone attack with cooldown
	BREATH_POISON,   # Wyvern/creature poison breath
	MAGIC_MISSILE,   # Hero/wizard ranged magic attack with cooldown
}


@export var regiment_name: String = "Unnamed Regiment"
@export var unit_type: UnitType.Type = UnitType.Type.INFANTRY
@export var faction: String = "neutral"  # empire, dwarf, greenskin, undead, skaven, woodelf, neutral

# Taxonomy the engine reads INSTEAD of sniffing regiment names (2026-08-17
# rename pass; the one-time name-matching migration has been run and removed):
## LOYALTY BLOC (2026-08-19 scrub decree). The Human Empire has had no king for
## twenty years, so it has no single army -- it has three, and they behave
## differently. "crown" regiments are FINITE and cannot be recruited; every man
## lost is gone. "provincial" levies are the bulk and the only real customer for
## the equipment ladder. "paid" swords are hired with coin, arrive pre-equipped
## and may desert. Empty = not a bloc faction (other races).
@export var bloc: String = ""             ## "crown" | "provincial" | "paid" | ""

## EQUIPMENT TIER (t1..t5) -- BOUGHT in the campaign, and the axis the player can
## SEE: it swaps the armour set, which changes the silhouette. Veterancy is the
## other axis and is stat-only. Equipment raises armor/defense ONLY; letting it
## touch attack would compound with veterancy and the combat ledger was tuned on
## paired runs. -1 means NOBODY SET IT -- the gate fails rather than defaulting
## quietly, because nine regiments once shipped on a silent default and nobody
## noticed until a table was printed.
@export var equipment_tier: int = -1
@export var equipment_tier_cap: int = -1  ## how far this unit may ever be upgraded

@export var race: String = ""            ## Hatred/trait taxonomy id (e.g. "human", "orc"). Empty = use faction.
@export var anti_cavalry: bool = false   ## Spear/pike/halberd class — bonus vs cavalry
@export var is_large: bool = false       ## Large target (monsters, war machines) for AI ammo choice

## HIS combat doctrine (2026-08-18): regular units kill ONE man per landed
## wound — soldiers die individually to their dice. En-masse killing belongs to
## SPECIAL units only (trolls, giants, dragons; artillery and wizards get it
## through blasts/spells). >1 here is what makes a melee unit "special".
@export var kills_per_wound: int = 1
@export var granted_spells: Array[SpellData] = []  ## Spells granted on spawn (generals/heroes)

# Unit personality and behavior
@export var personality: Personality = Personality.NORMAL

## CRUMBLE (8/24 roster decree). The dead do not run; they come apart. A regiment
## with crumbles=true converts a blocked rout (can_rout()=false + broken threshold
## breached) into standing casualties per morale tick instead of flight — so
## battles against the undead END, and the general's aura slowing the melt makes
## decapitation the designed counterplay. Heroes ship false.
@export var crumbles: bool = false

# Elite and discipline
@export var is_elite: bool = false      # Elite units have delayed casualty reactions
@export var discipline: int = 10        # Used for disengage rolls (vs enemy weapon_skill)

# Combat stats
@export var attack: int = 10
@export var defense: int = 10
@export var weapon_skill: int = 10      # melee accuracy
@export var ballistic_skill: int = 0    # ranged accuracy (0 = no ranged)
@export var strength: int = 3           # damage per hit
@export var armor: int = 0              # armor value (affects fatigue drain: 0=light, 5=medium, 10+=heavy)

# Regiment composition
@export var max_soldiers: int = 40      # visual/HP representation
@export var current_soldiers: int = 40

# Morale
@export var base_morale: float = 60.0   # starting morale 0-100
@export var morale_save: int = 5        # resistance to morale damage

# Movement speeds (infantry: walk=1.75, run=2.0, charge=3.5)
# Walk is 50% of old speed, run is slightly faster than walk, charge is old speed (short burst)
## STRIDE SCALE (8/24 Tegnar decree). Oversized races author HUMAN-BASELINE speeds
## and this factor (Tegnar: 1.6256 foot / 1.56 mounted — measured off the shipped
## stride, 1404.9mm = 864.2mm × scale). Regiment._ready() multiplies the three
## speeds ONCE. A resize veto changes this one number, never fifteen baked speeds.
## Charge impact (mass × charge_speed) inherits the scaled speed DELIBERATELY —
## priced in the decree; if it overdeletes, cut mass before touching speed.
@export var stride_scale: float = 1.0

@export var walk_speed: float = 1.75    # Normal marching pace (50% of old infantry speed)
@export var run_speed: float = 2.0      # Slightly faster than walk (running)
@export var charge_speed: float = 3.5   # Fast burst for charges (old infantry speed)
@export var charge_speed_distance: float = 15.0  # Distance charge speed lasts before slowing
@export var charge_bonus: int = 6       # attack bonus on charge tick
@export var mass: float = 1.0           # unit mass for charge impact (cavalry=2.0-3.0, infantry=1.0)
@export var turn_rate: float = 3.0      # radians/sec (infantry=3.0, cavalry=1.5, artillery=0.5)

# Ranged (optional)
@export var weapon_class: WeaponClass = WeaponClass.NONE
@export var max_ammo: int = 0           # 0 = melee only
@export var current_ammo: int = 0
@export var range_distance: float = 0.0
@export var breath_cooldown: float = 8.0  # Cooldown for breath/magic attacks (dragons, heroes)
@export var default_round_type: int = 0  # WeaponClassData.RoundType.STANDARD

# Per-regiment weapon behavior overrides. A .tres can author "volley musket"
# vs "skirmish rifle" on the SAME weapon class without engine edits — the old
# fire_mode enum duplicated this concept and nothing consumed it (2026-08-17).
@export var fire_pattern_override: int = -1   ## WeaponClassData.FirePattern, -1 = weapon default
@export var reload_time_override: float = -1.0  ## seconds, < 0 = weapon default
@export var scatter_override: float = -1.0      ## degrees, < 0 = weapon default

# Aura (for heroes/generals) - affects nearby allied units
@export var has_aura: bool = false                  # Enable aura effects
@export var aura_radius: float = 25.0               # Radius of aura effect
@export var aura_morale_bonus: float = 5.0          # Per-tick morale bonus to nearby allies
@export var aura_casualty_resistance: float = 0.5   # 0.5 = reduces cascade pressure by 50%
@export var aura_threshold_bonus: float = 0.05      # +5% to casualty thresholds (more resilient)

# Display
@export var sprite_texture: Texture2D
@export var unit_card_portrait: Texture2D
@export var faction_color: Color = Color.BLUE

# Sprite direction mapping - which sprite row (0-7) represents the unit's "front"
# When unit faces formation front, this sprite direction will be displayed
# Default 4 = South sprite row is the front (the legacy sprite atlas convention).
@export var sprite_front_direction: int = 4

# Batched sprite soldiers (for use_sprite_soldiers mode)
@export var sprite_atlas: SpriteUnitAtlas

## RENDERER MODEL KEY (D1 migration, d1_renderer_decree_2026-08-24.md §V.4).
## The UnitModelResolver lookup key — the catalog unit_id (e.g. "skelwar"),
## independent of any file path. Plain String, so it round-trips through the
## campaign save's reflective sweep with no REGIMENT_SAVE_SKIP entry needed;
## an old save lacking this key gets it backfilled on load
## (campaign_manager.gd:_derive_unit_id — mirrors RefitPanel's id slug).
@export var model_unit_id: String = ""

# 3D Artillery model (for ARTILLERY unit type with 3D models instead of sprites)
@export var artillery_model: PackedScene
@export var artillery_model_scale: Vector3 = Vector3(0.5, 0.5, 0.5)
@export var artillery_pieces_count: int = 4  # Number of guns in the battery

## Artillery model front direction (0-7). Controls 3D cannon rotation offset.
## Separate from sprite_front_direction to allow independent control.
## Default 0 = cannon model faces North when regiment faces North.
@export var artillery_model_direction: int = 0

## Spacing between artillery pieces in formation (in world units/meters).
## Cannon: 5.0 (standard), Mortar: 4.0 (compact), Catapult: 7.0 (large footprint)
@export var artillery_spacing: float = 5.0

# Hero trait (for GENERAL units - defines weakness)
@export var hero_trait: HeroTrait = HeroTrait.NONE

# Psychology rules (tabletop-style)
@export_group("Psychology")
@export var causes_fear: bool = false       ## Enemies take -8 morale on engagement
@export var causes_terror: bool = false     ## Enemies take -20 morale, may instant-rout
@export var immune_to_psychology: bool = false  ## Ignores Fear/Terror (Undead, Daemons)
@export var is_stubborn: bool = false       ## Ignores flanking morale penalties
@export var is_frenzied: bool = false       ## +1 attack while winning, must charge, can't disengage
@export var hates_faction: String = ""      ## Re-roll failed hits vs this faction (e.g., "greenskin")

# --- HERO TRAIT WEAKNESS CONSTANTS ---
const TRAIT_WEAKNESS_MAP := {
	HeroTrait.ARROGANT: UnitType.Type.INFANTRY,
	HeroTrait.IMPATIENT: UnitType.Type.RANGED,
	HeroTrait.GROUNDED: UnitType.Type.CAVALRY,
	HeroTrait.FEARLESS: UnitType.Type.MONSTER,
	HeroTrait.DUELIST: UnitType.Type.ARTILLERY,
}

const TRAIT_WEAKNESS_PENALTY: float = 0.75  # -25% when fighting weakness


# --- PERSONALITY HELPERS ---

func get_attack_modifier() -> float:
	## Returns attack multiplier based on personality.
	match personality:
		Personality.IMPETUOUS:
			return 1.10  # +10% attack
		Personality.FANATIC:
			return 1.10  # +10% attack
		_:
			return 1.0


func get_defense_modifier() -> float:
	## Returns defense multiplier based on personality.
	match personality:
		Personality.IMPETUOUS:
			return 0.90  # -10% defense
		Personality.FANATIC:
			return 0.80  # -20% defense
		_:
			return 1.0


func can_rout() -> bool:
	## Returns whether this unit can rout. Fanatics fight to the death;
	## the deathless have no heart to lose.
	return personality != Personality.FANATIC and personality != Personality.DEATHLESS


func can_pursue() -> bool:
	## Returns whether this unit will pursue routing enemies.
	## Disciplined units hold formation.
	return personality != Personality.DISCIPLINED


func may_charge_impulsively() -> bool:
	## Returns whether this unit might charge without orders.
	return personality == Personality.IMPETUOUS


func get_morale_resistance_modifier() -> float:
	## Returns morale damage resistance. Disciplined units are steadier.
	match personality:
		Personality.DISCIPLINED:
			return 0.75  # Takes 25% less morale damage
		_:
			return 1.0


func get_armor_fatigue_multiplier() -> float:
	## Returns stamina drain multiplier based on armor weight.
	## Light (0-3): 1.0x, Medium (4-7): 1.25x, Heavy (8+): 1.5x
	if armor >= 8:
		return 1.5
	elif armor >= 4:
		return 1.25
	else:
		return 1.0


# --- HERO TRAIT HELPERS ---

func get_weakness_penalty_vs(enemy_type: UnitType.Type) -> float:
	## Returns penalty multiplier if fighting weakness type based on trait.
	if hero_trait == HeroTrait.NONE:
		return 1.0
	var weakness_type = TRAIT_WEAKNESS_MAP.get(hero_trait, -1)
	if weakness_type == enemy_type:
		return TRAIT_WEAKNESS_PENALTY
	return 1.0


func get_trait_name() -> String:
	## Returns the string name of the current hero trait.
	return HeroTrait.keys()[hero_trait]
