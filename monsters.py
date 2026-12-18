# Monster type definitions for RLDungeonGenerator
# Each monster type is a dict with:
# - name: monster name
# - glyph_index: tileset index, declared by row and column in Glyph_Grimoire.py
# - health: health points
# - size: side length N of the N×N block of tiles the monster occupies (default 1).
#   Movement, collision, pathfinding, and rendering all operate on this footprint.
# - respawns: whether a killed monster may be replaced (default True). Set False for
#   bosses and other one-off encounters: the spawner then counts every monster of that
#   type it has ever created on the current map, so once 'max_count' has been spawned
#   the type is finished for that map even after the player kills it.
# - levels: list of the levels where this monster appears. Each entry is a dict with
#   'name'           the level name,
#   'max_count'      the most of this monster that may be *alive* on that level at once,
#   'spawn_interval' seconds that must pass after a successful spawn before this
#                    monster may spawn again, and
#   'spawn_chance'   the 0.0-1.0 probability that a single spawn attempt succeeds.
#   Maps generate with no monsters at all. Everything arrives through the runtime
#   spawner (RLDungeonGenerator.update_spawning), which runs a tick every few seconds
#   and gives each eligible type one independent attempt. The interval is *global per
#   monster type*, not per region, so at most one of a type can appear per
#   'spawn_interval' no matter how big the map is. A failed chance roll, a map already
#   at 'max_count', or a map with nowhere legal to put the monster all fail the attempt
#   *without* restarting the interval, so the type simply retries on the next tick.
#   Because 'max_count' counts the living, killing one frees a slot for a replacement.
#   An empty 'levels' list means the monster appears on every level using the spawner's
#   built-in defaults; a 'max_count' of None means uncapped, which is not appropriate
#   under a runtime spawner because the population would grow without bound.
# - drops: list of items dropped when the monster is defeated. Each item is a dict
#   with 'name' and 'drop_chance'. The 'name' refers to a drop defined in Drops.py,
#   which supplies the glyph used to draw it. The drop_chance is the (possibly
#   fractional) number of that item dropped: the integer part always drops, and the
#   fractional part is the probability of dropping one extra (e.g. 0.5 -> 1 half the
#   time; 1.2 -> 1 most of the time, 2 twenty percent of the time). Each entry is
#   rolled independently, even if the same item name appears more than once.
# - attack_rate: seconds between checks for an available attack while the monster
#   is aggroed. Lower = more aggressive.
# - attacks: ordered list of attacks the monster can use. Each entry is a dict with
#   'name'      the name of an attack defined in `monster attacks.py`, which
#               supplies its range, area, and angle,
#   'damage'    the health the player loses when hit, and
#   'cooldown'  seconds that must pass after this attack is used before this
#               monster may use it again.
#   On each check the monster uses the *first* available attack: one that is off
#   cooldown and whose arc, aimed at the player, would reach them. Order the list
#   from best to worst, so a big hit with a long cooldown comes before the filler.
#
# Each monster's death and aggro sounds live in Sound_Sourcebook.py
# (MONSTER_DEATH_SOUNDS, MONSTER_AGGRO_SOUNDS); add entries there when adding a
# monster here.


# Altered values for debugging
# increased xp of all monsters by 900%
# increased aggro distance by 900%
# increased movement speed by 4
# spawn interval decreased
    # boar 12
    # greyling 16/8
    # neck, skeleton, and draugr 14
# increased max count by 900%

try:
    from .Glyph_Grimoire import (
        MONSTER_BOAR,
        MONSTER_DRAUGR,
        MONSTER_EIKTHYR,
        MONSTER_GREYLING,
        MONSTER_NECK,
        MONSTER_SKELETON,
    )
except ImportError:
    from Glyph_Grimoire import (
        MONSTER_BOAR,
        MONSTER_DRAUGR,
        MONSTER_EIKTHYR,
        MONSTER_GREYLING,
        MONSTER_NECK,
        MONSTER_SKELETON,
    )

MONSTER_TYPES = [
    {
        'name': 'Boar',
        'glyph_index': MONSTER_BOAR,
        'health': 10,
        'size': 1,  # occupies a 1x1 block of tiles
        'xp_value': 180,
        'levels': [
            # One boar roughly every 15s (12s interval, then ~1 retry at 60%), so the
            # map reaches its 12 in about three minutes.
            {'name': 'Meadows', 'max_count': 120, 'spawn_interval': 4.0, 'spawn_chance': 0.6},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 5.0,  # tiles per second
        'knockback_resistance': 0.7,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Gore', 'damage': 5, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Boar Meat', 'drop_chance': 1.5},
            {'name': 'Leather Scraps', 'drop_chance': 1.2},
        ],
    },
    {
        'name': 'Greyling',
        'glyph_index': MONSTER_GREYLING,
        'health': 20,
        'size': 1,  # occupies a 1x1 block of tiles
        'xp_value': 180,
        'levels': [
            {'name': 'Meadows', 'max_count': 80, 'spawn_interval': 4.0, 'spawn_chance': 0.5},
            # Their home biome: arrive faster and pack in three times as thick.
            {'name': 'Black Forest', 'max_count': 240, 'spawn_interval': 4.0, 'spawn_chance': 0.75},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 5.5,
        'knockback_resistance': 0.5,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Claw', 'damage': 4, 'cooldown': 1.5},
            {'name': 'Rock Throw', 'damage': 3, 'cooldown': 4.0},
        ],
        'drops': [
            {'name': 'Resin', 'drop_chance': 1.0},
            {'name': 'Wood', 'drop_chance': 10.5},
            {'name': 'Flint', 'drop_chance': 10.0},
            {'name': 'Stone', 'drop_chance': 10.0},
            {'name': 'Bronze', 'drop_chance': 10.0},
            {'name': 'Iron', 'drop_chance': 10.0},
            {'name': 'Leather Scraps', 'drop_chance': 10.0}
        ],
    },
    {
        # Carries the two Meadows-tier crafting materials, so the Flint Spear is
        # reachable without leaving the first level.
        'name': 'Neck',
        'glyph_index': MONSTER_NECK,
        'health': 15,
        'size': 1,  # occupies a 1x1 block of tiles
        'xp_value': 150,
        'levels': [
            {'name': 'Meadows', 'max_count': 100, 'spawn_interval': 4.0, 'spawn_chance': 0.6},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 6.0,  # skittish: the fastest thing in the Meadows
        'knockback_resistance': 0.3,  # 0-1; higher = less knockback
        'attack_rate': 0.4,  # seconds between attack checks
        'attacks': [
            {'name': 'Bite', 'damage': 3, 'cooldown': 1.2},
        ],
        'drops': [
            {'name': 'Flint', 'drop_chance': 1.0},
            {'name': 'Stone', 'drop_chance': 1.5},
        ],
    },
    {
        # Sole source of Bronze, gating the bronze weapons behind the Black Forest.
        'name': 'Skeleton',
        'glyph_index': MONSTER_SKELETON,
        'health': 40,
        'size': 1,  # occupies a 1x1 block of tiles
        'xp_value': 450,
        'levels': [
            {'name': 'Black Forest', 'max_count': 100, 'spawn_interval': 4.0, 'spawn_chance': 0.6},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 5.2,
        'knockback_resistance': 0.4,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Bone Slash', 'damage': 10, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Bronze', 'drop_chance': 0.8},
        ],
    },
    {
        # Sole source of Iron, gating the iron weapons behind the Swamps.
        'name': 'Draugr',
        'glyph_index': MONSTER_DRAUGR,
        'health': 80,
        'size': 1,  # occupies a 1x1 block of tiles
        'xp_value': 900,
        'levels': [
            {'name': 'Swamps', 'max_count': 100, 'spawn_interval': 4.0, 'spawn_chance': 0.6},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 5.3,
        'knockback_resistance': 0.6,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Heavy Slash', 'damage': 18, 'cooldown': 5.0},
            {'name': 'Slash', 'damage': 10, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Iron', 'drop_chance': 0.8},
        ],
    },
    {
        'name': 'Eikthyr',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 500,
        'size': 4,  # occupies a 4x4 block of tiles
        'xp_value': 2400,
        'respawns': False,  # killed for good; the arena does not refill
        'levels': [
            # Interval 0 and a certain roll put him on the map on the very first spawn
            # tick, so the player never walks into an empty arena.
            {'name': 'Eikthyr Bossfight', 'max_count': 1, 'spawn_interval': 0.0, 'spawn_chance': 1.0},
        ],
        'aggro_distance': 500.0,  # tiles
        'aggro_time': 16.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 40.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 5.5,
        'knockback_resistance': 0.99,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Lightning Stomp', 'damage': 25, 'cooldown': 10.0},
            {'name': 'Antler Sweep', 'damage': 20, 'cooldown': 3.0},
            {'name': 'Lightning Bolt', 'damage': 12, 'cooldown': 4.0},
        ],
        'drops': [
        ],
    },
    {
        'name': 'Seeker',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 200,
        'size': 2,  # occupies a 2x2 block of tiles
        'xp_value': 1200,
        'levels': [
            {'name': 'Mistlands', 'max_count': 20, 'spawn_interval': 4.0, 'spawn_chance': 0.8},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 6.0,
        'knockback_resistance': 0.5,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Slash', 'damage': 90, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Refined Eitr', 'drop_chance': 3.8},
        ],
    },
    {
        'name': 'Charred Warrior',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 300,
        'size': 2,  # occupies a 2x2 block of tiles
        'xp_value': 1800,
        'levels': [
            {'name': 'Ashlands', 'max_count': 20, 'spawn_interval': 4.0, 'spawn_chance': 0.8},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 5.0,
        'knockback_resistance': 0.7,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Slash', 'damage': 120, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Flametal', 'drop_chance': 2.5},
        ],
    },
    {
        'name': 'Barka',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 1800,
        'size': 5,  # occupies a 5x5 block of tiles
        'xp_value': 12000,
        'levels': [
            {'name': 'Mistlands', 'max_count': 1, 'spawn_interval': 4.0, 'spawn_chance': 0.1},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 4.5,
        'knockback_resistance': 0.8,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Antler Sweep', 'damage': 210, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
            {'name': 'Timberwood', 'drop_chance': 5.5},
        ],
    },
    {
        'name': 'Gammeltroll',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 3000,
        'size': 7,  # occupies a 7x7 block of tiles
        'xp_value': 20000,
        'levels': [
            {'name': 'Ashlands', 'max_count': 1, 'spawn_interval': 4.0, 'spawn_chance': 0.1},
        ],
        'aggro_distance': 50.0,  # tiles
        'aggro_time': 4.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 10.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 4.0,
        'knockback_resistance': 0.9,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Antler Sweep', 'damage': 300, 'cooldown': 2.0},
        ],
        'drops': [
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
            {'name': 'Bloodgold', 'drop_chance': 4.5},
        ],
    },
    {
        'name': 'Fader',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 5000,
        'size': 4,  # occupies a 4x4 block of tiles
        'xp_value': 30000,
        'respawns': False,  # killed for good; the arena does not refill
        'levels': [
            {'name': 'Fader Bossfight', 'max_count': 1, 'spawn_interval': 0.0, 'spawn_chance': 0.1},
        ],
        'aggro_distance': 500.0,  # tiles
        'aggro_time': 16.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 40.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 3.0,
        'knockback_resistance': 0.99,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Fader Fire Breath', 'damage': 400, 'cooldown': 4.0},
            {'name': 'Fader Fissure', 'damage': 1000, 'cooldown': 10.0},
        ],
        'drops': [
        ],
    },
    {
        'name': 'The Watcher',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 2500,
        'size': 1,  # occupies a 1x1 block of tiles
        'xp_value': 25000,
        'respawns': False,  # killed for good; the arena does not refill
        'levels': [
            {'name': 'Yagluth Bossfight', 'max_count': 1, 'spawn_interval': 0.0, 'spawn_chance': 1.0},
        ],
        'aggro_distance': 500.0,  # tiles
        'aggro_time': 16.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 40.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 3.5,
        'knockback_resistance': 0.99,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Watcher Jaw Trap', 'damage': 750, 'cooldown': 5.0},
            {'name': 'Watcher Bolt', 'damage': 125, 'cooldown': 1.0},
        ],
        'drops': [
        ],
    },
    {
        'name': 'The Nightlurker',
        'glyph_index': MONSTER_EIKTHYR,
        'health': 3600,
        'size': 4,  # occupies a 4x4 block of tiles
        'xp_value': 50000,
        'respawns': False,  # killed for good; the arena does not refill
        'levels': [
            {'name': 'The Queen Bossfight', 'max_count': 1, 'spawn_interval': 0.0, 'spawn_chance': 1.0},
        ],
        'aggro_distance': 500.0,  # tiles
        'aggro_time': 16.0,  # seconds monster stays aggroed after losing sight of player
        'damage_aggro_time': 40.0,  # seconds monster stays aggroed after taking damage
        'movement_speed': 6.0,
        'knockback_resistance': 0.95,  # 0-1; higher = less knockback
        'attack_rate': 0.5,  # seconds between attack checks
        'attacks': [
            {'name': 'Nightlurker Bite', 'damage': 540, 'cooldown': 5.0},
            {'name': 'Nightlurker Claw 1', 'damage': 300, 'cooldown': 6.0},
            {'name': 'Nightlurker Claw 2', 'damage': 300, 'cooldown': 6.0},
            {'name': 'Nightlurker Horns', 'damage': 200, 'cooldown': 8.0},
            {'name': 'Nightlurker Tail', 'damage': 440, 'cooldown': 12.0},
        ],
        'drops': [
        ],
    }
]
