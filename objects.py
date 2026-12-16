# Object type definitions for RLDungeonGenerator
# Each object type is a dict with:
# - name: object name
# - health: health points (same system as monsters)
# - glyph_index: tileset index, declared by row and column in Glyph_Grimoire.py
# - levels: list of the levels where this object appears. Each entry is a dict with
#   'name' (the level name) and 'spawn_count' (how many of this object to place on
#   that level), so the amount can be tuned per level. An empty list means the
#   object appears on all levels, using 'default_spawn_count'.
# - default_spawn_count: count used for levels not listed individually (only
#   consulted when 'levels' is empty)
# - drops: list of items yielded when the object is destroyed, in the same format
#   as monster drops (see monsters.py). Each entry is a dict with 'name' (a drop
#   defined in Drops.py) and 'drop_chance' (integer part always drops; fractional
#   part is the probability of one extra).
# - tile_type: (structure tiles only) marks the object as a tile used by the
#   structures in the structures/ folder. Such an object is written into the map
#   grid as indestructible terrain of this type, is never scattered across levels
#   by place_objects, and needs no health, levels, or drops. One of:
#     'floor'      walkable by everything
#     'wall'       blocks everything; drawn with the level's wall colors
#     'solid'      blocks everything; drawn with the level's floor colors
#     'base_door'  walkable for the player, blocked for monsters
#     'workbench'  crafting station; blocks everything
#     'exit'       the level exit
#   A structure may also use an object without a tile_type (e.g. Rock); that
#   places an ordinary destructible object on the tile.
#
# Each destructible object's destroyed sound lives in Sound_Sourcebook.py
# (OBJECT_DESTROYED_SOUNDS); add an entry there when adding one here.

try:
    from .Glyph_Grimoire import (
        OBJECT_BEECH_TREE,
        OBJECT_CAVE_ROCK,
        OBJECT_ROCK,
        STRUCTURE_BASE_DOOR,
        STRUCTURE_BASE_FLOOR,
        STRUCTURE_BASE_WALL,
        STRUCTURE_BLACKFORESTRUINS_CHEST,
        STRUCTURE_BLACKFORESTRUINS_WALL,
        STRUCTURE_BOSS_EIKTHYRALTAR_ALTAR,
        STRUCTURE_BOSS_ELDERALTAR_ALTAR,
        STRUCTURE_BOSS_ELDERALTAR_FLOOR,
        STRUCTURE_BOSS_ELDERALTAR_PILLAR,
        STRUCTURE_EXIT,
        STRUCTURE_STANDING_STONE,
        STRUCTURE_WORKBENCH,
    )
except ImportError:
    from Glyph_Grimoire import (
        OBJECT_BEECH_TREE,
        OBJECT_CAVE_ROCK,
        OBJECT_ROCK,
        STRUCTURE_BASE_DOOR,
        STRUCTURE_BASE_FLOOR,
        STRUCTURE_BASE_WALL,
        STRUCTURE_BLACKFORESTRUINS_CHEST,
        STRUCTURE_BLACKFORESTRUINS_WALL,
        STRUCTURE_BOSS_EIKTHYRALTAR_ALTAR,
        STRUCTURE_BOSS_ELDERALTAR_ALTAR,
        STRUCTURE_BOSS_ELDERALTAR_FLOOR,
        STRUCTURE_BOSS_ELDERALTAR_PILLAR,
        STRUCTURE_EXIT,
        STRUCTURE_STANDING_STONE,
        STRUCTURE_WORKBENCH,
    )

OBJECT_TYPES = [
    {
        'name': 'Beech Tree',
        'health': 20,
        'glyph_index': OBJECT_BEECH_TREE,
        'levels': [
            {'name': 'Meadows', 'spawn_count': 20},
            {'name': 'Black Forest', 'spawn_count': 625},
        ],
        'display_size': 2,  # renders as 2×2 tiles, centered on anchor tile
        'drops': [
            {'name': 'Wood', 'drop_chance': 4.0},
            {'name': 'Resin', 'drop_chance': 0.5},
        ],
    },
    {
        'name': 'Rock',
        'health': 30,
        'glyph_index': OBJECT_ROCK,
        'levels': [
            {'name': 'Meadows', 'spawn_count': 10},
            {'name': 'Black Forest', 'spawn_count': 10},
            {'name': 'Swamps', 'spawn_count': 10},
            {'name': 'Plains', 'spawn_count': 10},
            {'name': 'Fuling Village', 'spawn_count': 10},
            {'name': 'Ashlands', 'spawn_count': 10},
            {'name': 'Ashlands (Inland)', 'spawn_count': 10},
            {'name': 'Ashlands Coast', 'spawn_count': 10},
        ],
        'drops': [
            {'name': 'Stone', 'drop_chance': 3.0},
            {'name': 'Flint', 'drop_chance': 0.3},
        ],
    },
    {
        'name': 'Cave Rock',
        'health': 30,
        'glyph_index': OBJECT_CAVE_ROCK,
        'levels': [
            {'name': 'Burial Chambers', 'spawn_count': 5},
            {'name': 'Troll Cave', 'spawn_count': 5},
            {'name': 'Smoldering Tomb', 'spawn_count': 5},
            {'name': 'Sunken Crypts', 'spawn_count': 5},
            {'name': 'Mountains', 'spawn_count': 5},
            {'name': 'Ice Caves', 'spawn_count': 5},
            {'name': 'Howling Caverns', 'spawn_count': 5},
            {'name': 'Mistlands', 'spawn_count': 5},
            {'name': 'Mistlands Coast', 'spawn_count': 5},
            {'name': 'Dvergr Outpost', 'spawn_count': 5},
            {'name': 'Giant Remains', 'spawn_count': 5},
            {'name': 'Infested Mines', 'spawn_count': 5},
            {'name': 'Sealed Tower', 'spawn_count': 5},
            {'name': 'Putrid Hole', 'spawn_count': 5},
            {'name': 'Charred Fortress', 'spawn_count': 5},
            {'name': 'First Mysterious Location', 'spawn_count': 5},
            {'name': 'Second Mysterious Location', 'spawn_count': 5},
            {'name': 'Tomb of Lord Reto', 'spawn_count': 5},
        ],
        'drops': [
            {'name': 'Stone', 'drop_chance': 3.0},
        ],
    },

    # --- Structure tiles ------------------------------------------------------
    # Used only by the structure files in structures/ (see Structures.py).

    # Base
    {'name': 'Base Wall', 'tile_type': 'wall', 'glyph_index': STRUCTURE_BASE_WALL},
    {'name': 'Base Floor', 'tile_type': 'floor', 'glyph_index': STRUCTURE_BASE_FLOOR},
    {'name': 'Base Door', 'tile_type': 'base_door', 'glyph_index': STRUCTURE_BASE_DOOR},
    {'name': 'Workbench', 'tile_type': 'workbench', 'glyph_index': STRUCTURE_WORKBENCH},
    {'name': 'Exit', 'tile_type': 'exit', 'glyph_index': STRUCTURE_EXIT},

    # Viking Graveyard / Eikthyr Altar
    {'name': 'Standing Stone', 'tile_type': 'solid', 'glyph_index': STRUCTURE_STANDING_STONE},
    {'name': 'Eikthyr Summoning Altar', 'tile_type': 'solid',
     'glyph_index': STRUCTURE_BOSS_EIKTHYRALTAR_ALTAR},

    # Black Forest Ruins
    {'name': 'Black Forest Ruins Wall', 'tile_type': 'solid',
     'glyph_index': STRUCTURE_BLACKFORESTRUINS_WALL},
    # No functionality yet.
    {'name': 'Black Forest Ruins Chest', 'tile_type': 'solid',
     'glyph_index': STRUCTURE_BLACKFORESTRUINS_CHEST},

    # The Elder Altar
    {'name': 'Elder Altar Platform', 'tile_type': 'floor',
     'glyph_index': STRUCTURE_BOSS_ELDERALTAR_FLOOR},
    {'name': 'Elder Altar Pillar', 'tile_type': 'solid',
     'glyph_index': STRUCTURE_BOSS_ELDERALTAR_PILLAR},
    {'name': 'Elder Summoning Altar', 'tile_type': 'solid',
     'glyph_index': STRUCTURE_BOSS_ELDERALTAR_ALTAR},
]
