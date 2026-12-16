# This code is released into the Public Domain.
from math import sqrt, floor, ceil, cos, sin, radians, atan2, hypot
from random import random
from random import randrange
from random import choice
import argparse
import os
import sys
import time
import traceback
import logging
from collections import deque

# Tileset geometry and every glyph's row/column live in `Glyph_Grimoire.py`.
try:
    from .Glyph_Grimoire import (
        TILESET_PATH, TILESET_COLUMNS, GLYPH_SIZE,
        TERRAIN_WALL_FLOOR, TERRAIN_DIRT, TERRAIN_STONE,
        STRUCTURE_DOOR, STRUCTURE_EXIT,
    )
except ImportError:
    from Glyph_Grimoire import (
        TILESET_PATH, TILESET_COLUMNS, GLYPH_SIZE,
        TERRAIN_WALL_FLOOR, TERRAIN_DIRT, TERRAIN_STONE,
        STRUCTURE_DOOR, STRUCTURE_EXIT,
    )

# Structures (the base, altars, ruins, ...) are laid out in the structures/
# folder and placed by `Structures.py`, as each level in levels.py lists them.
try:
    from .Structures import place_level_structures
except ImportError:
    from Structures import place_level_structures

# Every sound effect, and the file it plays, is declared in `Sound_Sourcebook.py`.
try:
    from . import Sound_Sourcebook as sounds
except ImportError:
    import Sound_Sourcebook as sounds

WALL_FLOOR_GLYPH_INDEX = TERRAIN_WALL_FLOOR
DOOR_GLYPH_INDEX = STRUCTURE_DOOR
EXIT_GLYPH_INDEX = STRUCTURE_EXIT

# Log every spawn tick's outcome (see update_spawning). The per-type failure reason is
# what distinguishes a quiet map that is merely tuned sparse from one that is broken.
SPAWN_DEBUG = False

# Visual tuning (higher contrast)
# - Walls vs floors are differentiated primarily by background color.
# - Fog-of-war is rendered much darker than explored tiles.
COLOR_WALL_BG = (50, 82, 17)
COLOR_FLOOR_BG = (101, 164, 34)
# Fog-of-war background for unexplored tiles (green tint)
COLOR_FOG_BG = (75, 123, 25)
# Foreground (glyph) colors
COLOR_WALL_FG = (20, 100, 20)
COLOR_FLOOR_FG = (40, 160, 30)
COLOR_FOG_FG = (35, 140, 20)

try:
    import pygame
    _pygame_import_error = None
except Exception:
    pygame = None
    import traceback as _tb2
    _pygame_import_error = _tb2.format_exc()

# Level configurations live in `levels.py`
try:
    from .levels import LEVELS
except Exception:
    try:
        from levels import LEVELS
    except Exception:
        LEVELS = []

# Monster type configurations live in `monsters.py`
try:
    from .monsters import MONSTER_TYPES
except Exception:
    try:
        from monsters import MONSTER_TYPES
    except Exception:
        MONSTER_TYPES = []

# Weapon configurations live in `weapons.py`
try:
    from .weapons import WEAPONS
except Exception:
    try:
        from weapons import WEAPONS
    except Exception:
        WEAPONS = []

# Object type configurations live in `objects.py`
try:
    from .objects import OBJECT_TYPES
except Exception:
    try:
        from objects import OBJECT_TYPES
    except Exception:
        OBJECT_TYPES = []

# Drop item definitions live in `Drops.py`
try:
    from .Drops import DROPS
except Exception:
    try:
        from Drops import DROPS
    except Exception:
        DROPS = []

# Crafting recipe definitions live in `Recipes.py`
try:
    from .Recipes import RECIPES
except Exception:
    try:
        from Recipes import RECIPES
    except Exception:
        RECIPES = []

# Skill definitions live in `skills.py`
try:
    from .skills import SKILLS
except Exception:
    try:
        from skills import SKILLS
    except Exception:
        SKILLS = []

# Lookup from drop name -> glyph (tileset index) for rendering dropped items.
DROP_GLYPHS = {d['name']: d.get('glyph') for d in DROPS}
# Same, for weapons, which reach the inventory by being crafted.
WEAPON_GLYPHS = {w['name']: w.get('glyph') for w in WEAPONS}
# Anything that can occupy an inventory slot: dropped materials and crafted
# weapons alike. add_item() resolves an item's icon through this.
ITEM_GLYPHS = {**DROP_GLYPHS, **WEAPON_GLYPHS}
# Lookup from weapon name -> its definition, for resolving what is equipped.
WEAPONS_BY_NAME = {w['name']: w for w in WEAPONS}
# The weapon attacks fall back to whenever nothing is equipped. It is never an
# inventory item, so it can't be equipped or unequipped by the player.
UNARMED_NAME = 'Unarmed'
UNARMED_WEAPON = WEAPONS_BY_NAME.get(UNARMED_NAME) or (WEAPONS[0] if WEAPONS else None)
# Lookup from skill name -> its definition, for resolving what a group refers to
# and what the tray has activated.
SKILLS_BY_NAME = {s['name']: s for s in SKILLS}

# Player level configurations live in `player levels.py` (space in filename requires importlib)
try:
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(
        "player_levels",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "player levels.py")
    )
    if _spec is None or _spec.loader is None:
        raise ImportError("Could not load player levels.py")
    _plmod = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_plmod)
    PLAYER_LEVELS = _plmod.PLAYER_LEVELS
except Exception:
    logging.warning("Failed to load player levels.py; using built-in fallback", exc_info=True)
    PLAYER_LEVELS = [{'level': i + 1, 'xp_needed': 50 * (i + 1) * (i + 2), 'health': 100 + i * 25} for i in range(200)]

# Skill group definitions live in `skill groups.py` (space in filename requires importlib)
try:
    import importlib.util as _ilu
    _sgspec = _ilu.spec_from_file_location(
        "skill_groups",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "skill groups.py")
    )
    if _sgspec is None or _sgspec.loader is None:
        raise ImportError("Could not load skill groups.py")
    _sgmod = _ilu.module_from_spec(_sgspec)
    _sgspec.loader.exec_module(_sgmod)
    SKILL_GROUPS = _sgmod.SKILL_GROUPS
except Exception:
    logging.warning("Failed to load skill groups.py; the skill menu will be empty", exc_info=True)
    SKILL_GROUPS = []

# Monster attack shapes live in `monster attacks.py` (space in filename requires importlib)
try:
    import importlib.util as _ilu
    _maspec = _ilu.spec_from_file_location(
        "monster_attacks",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "monster attacks.py")
    )
    if _maspec is None or _maspec.loader is None:
        raise ImportError("Could not load monster attacks.py")
    _mamod = _ilu.module_from_spec(_maspec)
    _maspec.loader.exec_module(_mamod)
    MONSTER_ATTACKS = _mamod.MONSTER_ATTACKS
except Exception:
    logging.warning("Failed to load monster attacks.py; monsters will not attack", exc_info=True)
    MONSTER_ATTACKS = []
# Lookup from attack name -> its shape, for resolving a monster's 'attacks' entries.
MONSTER_ATTACKS_BY_NAME = {a['name']: a for a in MONSTER_ATTACKS}
# Monster arcs are drawn fainter than the player's (alpha 128) so the two read apart.
MONSTER_ATTACK_ALPHA = 51

# Attack types (the 'attack_type' key on weapons, skills and monster attacks).
# They decide how an attack travels once its attack_delay has passed; see
# RLDungeonGenerator.update_attacks.
MELEE_SWING = 'Melee Swing'
MELEE_AOE = 'Melee AOE'
RANGED_ARROW = 'Ranged Arrow'
RANGED_AOE = 'Ranged AOE'
ATTACK_TYPES = (MELEE_SWING, MELEE_AOE, RANGED_ARROW, RANGED_AOE)
# Attack types already reported as unknown, so a typo logs once.
_WARNED_ATTACK_TYPES = set()
# Seconds each part of an attack's effect takes to fade after the swing or
# outward wave passes it. Visual only: a fading trail deals no damage.
ATTACK_FADE_TIME = 0.25
# Opacity of the outline drawn during attack_delay (the dodge warning), and of
# a projectile in flight. Brighter than MONSTER_ATTACK_ALPHA so incoming
# monster attacks are easy to see and step away from.
ATTACK_TELEGRAPH_ALPHA = 110
PROJECTILE_ALPHA = 200
# Length, in tiles, of the streak drawn for a projectile in flight.
PROJECTILE_STREAK_TILES = 0.6
# Attack names already reported as missing, so a typo logs once rather than per check.
_WARNED_MONSTER_ATTACKS = set()

# Prefer tcod for alternative rendering when available (import after pygame to avoid SDL DLL conflicts)
try:
    import tcod
    import tcod.tileset
    import tcod.image
    _tcod_import_error = None
except Exception as e:
    tcod = None
    import traceback as _tb
    _tcod_import_error = _tb.format_exc()

# Configure simple console logging so import/initialization diagnostics are visible
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s: %(message)s')

def _print_pygame_diagnostics():
    if pygame is None:
        logging.error("pygame import failed. Traceback:\n%s", _pygame_import_error)
        return
    # pygame imported successfully; show useful attributes
    try:
        logging.info("pygame imported from: %s", getattr(pygame, '__file__', '<builtin>'))
    except Exception:
        logging.exception("Failed reading pygame.__file__")
    try:
        ver = None
        if hasattr(pygame, 'version'):
            try:
                # pygame.version may be a module or object
                ver = getattr(pygame.version, 'ver', None) or getattr(pygame, 'version', None)
            except Exception:
                ver = getattr(pygame, 'version', None)
        logging.info("pygame version: %s", ver)
    except Exception:
        logging.exception("Failed reading pygame version")
    try:
        init_state = None
        if hasattr(pygame, 'get_init'):
            init_state = pygame.get_init()
            logging.info("pygame.get_init()=%s", init_state)
    except Exception:
        logging.exception("pygame.get_init() check failed")

    # Attempt a non-invasive init check: call pygame.init() inside try/except so any
    # failures are printed but won't crash the module import.
    try:
        init_ret = pygame.init()
        logging.info("pygame.init() returned: %s", init_ret)
    except Exception:
        logging.exception("pygame.init() raised an exception")

# Print diagnostics immediately so the console shows why pygame may be unavailable
_print_pygame_diagnostics()

# numpy is optional only required for pixel rendering path
try:
    import numpy as np
except Exception:
    np = None

def _segment_rect_entry(x0, y0, x1, y1, left, top, right, bottom):
    """Where the segment (x0, y0)-(x1, y1) first touches the axis-aligned rect,
    as a fraction t in [0, 1] of the way along it, or None if it never does.

    Liang-Barsky clipping: shrink the segment's [0, 1] parameter range against
    each slab; anything left over lies inside the rect, and the low end of that
    range is the entry point (0 when the segment starts inside).
    """
    t0, t1 = 0.0, 1.0
    dx = x1 - x0
    dy = y1 - y0
    for p, q in ((-dx, x0 - left), (dx, right - x0), (-dy, y0 - top), (dy, bottom - y0)):
        if p == 0:
            if q < 0:
                return None  # parallel to this slab and outside it
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return t0


def _segment_hits_rect(x0, y0, x1, y1, left, top, right, bottom):
    """True if the segment (x0, y0)-(x1, y1) touches the axis-aligned rect."""
    return _segment_rect_entry(x0, y0, x1, y1, left, top, right, bottom) is not None


def _sector_hits_rect(cx, cy, dx, dy, radius, angle_deg, left, top, right, bottom):
    """True if an attack sector overlaps an axis-aligned rect at any point.

    The sector has its apex at (cx, cy), reaches `radius`, and spreads
    `angle_deg` centered on the direction (dx, dy); 360 or more is a full
    circle. All values share one unit (the game passes tiles, x = col,
    y = row), so the test is exact at any zoom.

    Two shapes overlap when one holds a point of the other or their outlines
    cross, so the checks below are complete: the apex inside the rect, a rect
    corner inside the sector, a straight edge of the sector crossing the rect,
    or the curved edge crossing a rect side.
    """
    r2 = radius * radius
    # Nothing within reach at all: the closest point of the rect is too far.
    nx = min(max(cx, left), right)
    ny = min(max(cy, top), bottom)
    if (nx - cx) ** 2 + (ny - cy) ** 2 > r2:
        return False
    if angle_deg >= 360:
        return True
    if left <= cx <= right and top <= cy <= bottom:
        return True

    length = sqrt(dx * dx + dy * dy)
    if length == 0:
        return True  # no direction to aim along: treat as a full circle
    dx /= length
    dy /= length
    half = radians(angle_deg * 0.5)
    cos_half = cos(half)
    eps = 1e-9

    def within_angle(px, py):
        vx = px - cx
        vy = py - cy
        dist = sqrt(vx * vx + vy * vy)
        return dist == 0 or vx * dx + vy * dy >= cos_half * dist - eps

    # A rect corner inside the sector.
    for px, py in ((left, top), (right, top), (left, bottom), (right, bottom)):
        if (px - cx) ** 2 + (py - cy) ** 2 <= r2 and within_angle(px, py):
            return True

    # Either straight edge of the sector crossing the rect.
    for s in (-1.0, 1.0):
        ex = dx * cos(half) - dy * sin(half) * s
        ey = dx * sin(half) * s + dy * cos(half)
        if _segment_hits_rect(cx, cy, cx + ex * radius, cy + ey * radius, left, top, right, bottom):
            return True

    # The curved edge crossing a rect side: intersect each side with the circle
    # and keep the crossings that fall inside the spread.
    for x in (left, right):
        off = x - cx
        if off * off <= r2:
            h = sqrt(r2 - off * off)
            for y in (cy - h, cy + h):
                if top <= y <= bottom and within_angle(x, y):
                    return True
    for y in (top, bottom):
        off = y - cy
        if off * off <= r2:
            h = sqrt(r2 - off * off)
            for x in (cx - h, cx + h):
                if left <= x <= right and within_angle(x, y):
                    return True
    return False


class DungeonSqr:
    # Tile types
    WALL = 'wall'
    FLOOR = 'floor'
    DOOR = 'door'
    EXIT = 'exit'
    # Door of the central base structure: walkable for the player, blocked for monsters.
    BASE_DOOR = 'base_door'
    # Crafting station in the base structure. Not walkable by anything; the
    # player interacts with it by clicking it from up to 2 tiles away.
    WORKBENCH = 'workbench'
    # Solid structure tile (pillar, altar, standing stone, ...): blocks
    # everything like a wall, but sits on the ground, so it is drawn with the
    # level's floor colors.
    SOLID = 'solid'
    
    def __init__(self, glyph: str, tile_type: str = 'wall'):
        self.glyph = glyph
        self.tile_type = tile_type

    def get_ch(self) -> str:
        """Return the glyph character for rendering."""
        return self.glyph

class Room:
    def __init__(self, r, c, h, w):
        self.row = r
        self.col = c
        self.height = h
        self.width = w

class RLDungeonGenerator:
    def __init__(self, w, h):
        self.MAX = 15 # Cutoff for when we want to stop dividing sections
        self.width = w
        self.height = h
        self.leaves = []
        self.dungeon = []
        self.rooms = []
        self.player_row = 0
        self.player_col = 0
        self.tile_size = GLYPH_SIZE
        self.player_x = 0.0
        self.player_y = 0.0
        # Movement speed expressed as tiles per second; converted to pixels/sec below
        self.player_speed_tiles_per_sec = 3.0
        self.player_speed_pixels = self.player_speed_tiles_per_sec * self.tile_size
        self.player_radius = self.tile_size * 0.5
        self.last_revealed_tile = (-1, -1)
        # Levels and current index
        self.levels = LEVELS or []
        self.current_level_index = 0
        # Exit position (row, col) when placed
        self.exit_pos = None
        # Whether current level uses openspace generation
        self.uses_openspace = False
        # Footprints (r0, c0, r1, c1) of every structure on the map (see
        # stamp_structure); used to keep monsters and scattered objects out.
        self.structure_footprints = []
        # Structures the current level lists (set by apply_level).
        self.level_structures = []
        # Workbench position (row, col) inside the base structure, or None when
        # the level has no base structure.
        self.workbench_pos = None
        # Pathfinding acceleration structures (see _begin_monster_frame).
        # _static_blocked caches impassable terrain for the current map;
        # _dynamic_occupancy maps tile -> occupying monster/object for this frame.
        self._static_blocked = None
        self._dynamic_occupancy = {}
        self._object_tiles = set()
        self._pathfind_budget = 0
        # Player health and stamina
        self.max_health = PLAYER_LEVELS[0]['health']
        self.health = self.max_health
        self.max_stamina = 100
        self.stamina = self.max_stamina
        # Stamina refills once the player has gone stamina_regen_delay seconds
        # without spending any. Spending restarts that wait (see perform_attack),
        # so chain-attacking holds the bar flat while backing off refills it.
        self.stamina_regen_per_second = 15.0
        self.stamina_regen_delay = 1.0
        self.stamina_regen_timer = 0.0  # counts down to 0, then stamina climbs
        # While below max health the player heals health_regen_amount every
        # health_regen_interval seconds (see update_health_regen).
        self.health_regen_amount = 5
        self.health_regen_interval = 10.0
        self.health_regen_timer = 0.0  # counts up to the interval, then heals
        # Tile the player was placed on when the map was generated; where they
        # respawn after dying.
        self.player_spawn_pos = None
        # Player level / XP
        self.player_level = 1
        self.player_pips = 0           # filled pips (0–9)
        self.player_xp_fraction = 0.0  # XP bar fill (0.0–1.0)
        # Animated display counterparts
        self.player_level_display = 1
        self.player_pips_display = 0
        self.player_xp_display_fraction = 0.0
        # Skills. A level-up grants one skill point; spending it in the skill
        # menu raises that skill's proficiency, and proficiency > 0 is what makes
        # a skill usable. active_skill_name is the skill the tray has armed for
        # the next attack, and skill_cooldowns maps a skill name to the wall-clock
        # time it becomes usable again.
        self.skill_points = 0
        self.skill_proficiency = {}
        self.active_skill_name = None
        self.skill_cooldowns = {}
        # Player inventory: maps item name -> {'count': int, 'glyph': tileset index}.
        # Populated by monster drops; insertion order determines inventory slot order.
        self.inventory = {}
        # Monsters list (each monster is a dict with 'type', 'row', 'col', 'health')
        self.monsters = []
        # --- Runtime monster spawning (see update_spawning) ---
        # Elapsed *gameplay* seconds on the current map. Driven by delta_time rather
        # than the wall clock, so a stall (breakpoint, window drag, alt-tab) doesn't
        # bank spawn progress and dump one of every type the instant play resumes.
        self._spawn_clock = 0.0
        # Seconds accumulated toward the next spawn tick.
        self._spawn_tick_accumulator = 0.0
        # Monster name -> the _spawn_clock value of that type's last *successful*
        # spawn. Global per type, so at most one of a type can appear per
        # 'spawn_interval'. Absent means "never spawned on this map", which is always
        # eligible - that is what lets a spawn_interval of 0 fire on the first tick.
        self._spawn_last_time = {}
        # Monster name -> how many have ever been spawned on this map. Only consulted
        # for types with 'respawns': False, which are finished once they hit max_count.
        self._spawn_totals = {}
        # (chunk_row, chunk_col) -> [(row, col), ...] anchors whose terrain permits a
        # spawn. Built lazily once per map; None means "not built yet".
        self._spawn_chunk_tiles = None
        self._spawn_warned_no_chunks = False
        # Objects list (each object is a dict with 'type', 'row', 'col', 'health')
        self.objects = []
        # Name of the equipped weapon, or None when the player is unarmed. The
        # weapon itself is resolved through the `equipped_weapon` property, which
        # falls back to Unarmed. Right-clicking an inventory slot toggles this.
        self.equipped_weapon_name = None
        # Attacks in progress, from the click (or a monster's decision) through
        # the attack delay, swing / flight / outward wave, to the end of the
        # fade. Each is a dict built by _start_attack; update_attacks advances
        # them and the renderer draws them.
        self.active_attacks = []
        # Gameplay seconds, advanced by update_attacks. Attack timing runs on
        # this rather than the wall clock so a stall doesn't skip an attack
        # straight to its end, and so tests can step it deterministically.
        self._attack_clock = 0.0
        # Damage popups (visual feedback for damage dealt)
        self.damage_popups = []  # each entry: {'row': int, 'col': int, 'damage': int, 'expires_at': float}
        # Apply initial level (sets glyphs/colors)
        self.apply_level(self.current_level_index)
        # Exit position (row, col) when placed
        self.exit_pos = None

        for h in range(self.height):
            row = []
            for w in range(self.width):
                row.append(DungeonSqr(self.wall_glyph))
            self.dungeon.append(row)

        # Fog-of-war explored grid (all unexplored initially)
        self.explored = [[False for _ in range(self.width)] for _ in range(self.height)]

    def random_split(self, min_row, min_col, max_row, max_col):
        # We want to keep splitting until the sections get down to the threshold
        seg_height = max_row - min_row
        seg_width = max_col - min_col

        if seg_height < self.MAX and seg_width < self.MAX:
            self.leaves.append((min_row, min_col, max_row, max_col))
        elif seg_height < self.MAX and seg_width >= self.MAX:
            self.split_on_vertical(min_row, min_col, max_row, max_col)
        elif seg_height >= self.MAX and seg_width < self.MAX:
            self.split_on_horizontal(min_row, min_col, max_row, max_col)
        else:
                if random() < 0.5:
                    self.split_on_horizontal(min_row, min_col, max_row, max_col)
                else:
                    self.split_on_vertical(min_row, min_col, max_row, max_col)
     
    def split_on_horizontal(self, min_row, min_col, max_row, max_col):
        split = (min_row + max_row) // 2 + choice((-2, -1, 0, 1, 2))
        self.random_split(min_row, min_col, split, max_col)
        self.random_split(split + 1, min_col, max_row, max_col)

    def split_on_vertical(self, min_row, min_col, max_row, max_col):        
        split = (min_col + max_col) // 2 + choice((-2, -1, 0, 1, 2))
        self.random_split(min_row, min_col, max_row, split)
        self.random_split(min_row, split + 1, max_row, max_col)

    def carve_rooms(self):
        for leaf in self.leaves:
            # We don't want to fill in every possible room or the 
            # dungeon looks too uniform
            if random() > 0.80: continue
            section_width = leaf[3] - leaf[1]
            section_height = leaf[2] - leaf[0]

            # The actual room's height and width will be 60-100% of the 
            # available section. 
            room_width = round(randrange(60, 100) / 100 * section_width)
            room_height = round(randrange(60, 100) / 100 * section_height)

            # If the room doesn't occupy the entire section we are carving it from,
            # 'jiggle' it a bit in the square
            if section_height > room_height:
                room_start_row = leaf[0] + randrange(section_height - room_height)
            else:
                room_start_row = leaf[0]

            if section_width > room_width:
                room_start_col = leaf[1] + randrange(section_width - room_width)
            else:
                room_start_col = leaf[1]
    
            self.rooms.append(Room(room_start_row, room_start_col, room_height, room_width))
            for r in range(room_start_row, room_start_row + room_height):
                for c in range(room_start_col, room_start_col + room_width):
                    self.dungeon[r][c] = DungeonSqr(self.floor_glyph, DungeonSqr.FLOOR)

    def generate_openspace_map(self):
        """Generate an openspace map: huge open area with walls at edges."""
        # Fill most of the dungeon with floor tiles
        for r in range(self.height):
            for c in range(self.width):
                # Create walls at the edges (1 tile border)
                if r == 0 or r == self.height - 1 or c == 0 or c == self.width - 1:
                    self.dungeon[r][c] = DungeonSqr(self.wall_glyph, DungeonSqr.WALL)
                else:
                    self.dungeon[r][c] = DungeonSqr(self.floor_glyph, DungeonSqr.FLOOR)

    def stamp_structure(self, structure, top, left, spawn=False):
        """Build *structure* (from Structures.load_structure) with its top-left
        cell at (top, left), and return its footprint (r0, c0, r1, c1).

        Each grid cell's legend object decides what goes there. An object with a
        'tile_type' becomes indestructible terrain of that type: a 'workbench'
        tile sets workbench_pos and an 'exit' tile sets exit_pos. Any other
        object is placed as an ordinary destructible object. '.' cells and cells
        off the map are skipped.

        The footprint (clipped to the map) is recorded in structure_footprints
        so monsters and scattered objects stay out of it. With *spawn*, the
        footprint also becomes the first room, so the player spawns at its center.
        """
        legend = structure['legend']
        for i, line in enumerate(structure['rows']):
            r = top + i
            if r < 0 or r >= self.height:
                continue
            for j, ch in enumerate(line):
                c = left + j
                if c < 0 or c >= self.width or ch not in legend:
                    continue
                obj = legend[ch]
                tile_type = obj.get('tile_type')
                if tile_type is None:
                    self.objects.append({
                        'type': obj,
                        'row': r,
                        'col': c,
                        'health': obj['health'],
                    })
                    continue
                self.dungeon[r][c] = DungeonSqr(chr(obj['glyph_index']), tile_type)
                if tile_type == DungeonSqr.WORKBENCH:
                    self.workbench_pos = (r, c)
                elif tile_type == DungeonSqr.EXIT:
                    self.exit_pos = (r, c)

        r0, c0 = max(0, top), max(0, left)
        r1 = min(self.height - 1, top + structure['height'] - 1)
        c1 = min(self.width - 1, left + structure['width'] - 1)
        footprint = (r0, c0, r1, c1)
        self.structure_footprints.append(footprint)
        if spawn:
            self.rooms.insert(0, Room(top, left, structure['height'], structure['width']))
        return footprint

    def _in_structure(self, r, c) -> bool:
        """Return True if (r, c) lies within any structure's footprint."""
        for sr0, sc0, sr1, sc1 in self.structure_footprints:
            if sr0 <= r <= sr1 and sc0 <= c <= sc1:
                return True
        return False

    def are_rooms_adjacent(self, room1, room2):
        adj_rows = []
        adj_cols = []
        for r in range(room1.row, room1.row + room1.height):
            if r >= room2.row and r < room2.row + room2.height:
                adj_rows.append(r)

        for c in range(room1.col, room1.col + room1.width):
            if c >= room2.col and c < room2.col + room2.width:
                adj_cols.append(c)

        return (adj_rows, adj_cols)

    def distance_between_rooms(self, room1, room2):
        centre1 = (room1.row + room1.height // 2, room1.col + room1.width // 2)
        centre2 = (room2.row + room2.height // 2, room2.col + room2.width // 2)

        return sqrt((centre1[0] - centre2[0]) ** 2 + (centre1[1] - centre2[1]) ** 2)

    def carve_corridor_between_rooms(self, room1, room2):
        if room2[2] == 'rows':
            row = choice(room2[1])
            # Figure out which room is to the left of the other
            if room1.col + room1.width < room2[0].col:
                start_col = room1.col + room1.width
                end_col = room2[0].col
            else:
                start_col = room2[0].col + room2[0].width
                end_col = room1.col                
            for c in range(start_col, end_col):
                self.dungeon[row][c] = DungeonSqr(self.floor_glyph, DungeonSqr.FLOOR)  # Use current level's floor glyph

            if end_col - start_col >= 4:
                self.dungeon[row][start_col] = DungeonSqr('+', DungeonSqr.DOOR)
                self.dungeon[row][end_col - 1] = DungeonSqr('+', DungeonSqr.DOOR)
            elif start_col == end_col - 1:
                self.dungeon[row][start_col] = DungeonSqr('+', DungeonSqr.DOOR)
        else:
            col = choice(room2[1])
            # Figure out which room is above the other
            if room1.row + room1.height < room2[0].row:
                start_row = room1.row + room1.height
                end_row = room2[0].row
            else:
                start_row = room2[0].row + room2[0].height
                end_row = room1.row

            for r in range(start_row, end_row):
                self.dungeon[r][col] = DungeonSqr(self.floor_glyph, DungeonSqr.FLOOR)  # Use current level's floor glyph

            if end_row - start_row >= 4:
                self.dungeon[start_row][col] = DungeonSqr('+', DungeonSqr.DOOR)
                self.dungeon[end_row - 1][col] = DungeonSqr('+', DungeonSqr.DOOR)
            elif start_row == end_row - 1:
                self.dungeon[start_row][col] = DungeonSqr('+', DungeonSqr.DOOR)

    # Find two nearby rooms that are in difference groups, draw
    # a corridor between them and merge the groups
    def find_closest_unconnect_groups(self, groups, room_dict):
        shortest_distance = 99999
        start = None
        start_group = None
        nearest = None

        for group in groups:
            for room in group:
                key = (room.row, room.col)
                for other in room_dict[key]:
                    if not other[0] in group and other[3] < shortest_distance:
                        shortest_distance = other[3]
                        start = room
                        nearest = other
                        start_group = group

        self.carve_corridor_between_rooms(start, nearest)

        # Merge the groups
        other_group = None
        for group in groups:
            if nearest[0] in group:
                other_group = group
                break

        start_group += other_group
        groups.remove(other_group)
        
    def connect_rooms(self):
        # Build a dictionary containing an entry for each room. Each bucket will
        # hold a list of the adjacent rooms, weather they are adjacent along rows or 
        # columns and the distance between them.
        #
        # Also build the initial groups (which start of as a list of individual rooms)
        groups = []
        room_dict = {}
        for room in self.rooms:
            key = (room.row, room.col)
            room_dict[key] = []
            for other in self.rooms:
                other_key = (other.row, other.col)
                if key == other_key: continue
                adj = self.are_rooms_adjacent(room, other)
                if len(adj[0]) > 0:
                    room_dict[key].append((other, adj[0], 'rows', self.distance_between_rooms(room, other)))
                elif len(adj[1]) > 0:
                    room_dict[key].append((other, adj[1], 'cols', self.distance_between_rooms(room, other)))
        
            groups.append([room])
    
        while len(groups) > 1:
            self.find_closest_unconnect_groups(groups, room_dict)

    def generate_map(self):
        print(f"[Level] {self.get_current_level_name()}")
        level_idx = min(self.player_level - 1, len(PLAYER_LEVELS) - 1)
        print(f"You need {PLAYER_LEVELS[level_idx]['xp_needed']} xp")
        # Reset generation state so this can be called multiple times (e.g. when exiting)
        self.leaves = []
        self.rooms = []
        self.structure_footprints = []  # Structures are rebuilt with the map
        self.workbench_pos = None     # Lives in the base structure, so it goes with it
        self.exit_pos = None          # Set by an Exit structure tile or by place_exit()
        self._static_blocked = None   # Terrain changed; rebuild the pathfinding cache
        self._dynamic_occupancy = {}
        # Stale entries would otherwise survive into the new map: _object_tiles is only
        # ever rebuilt by _begin_monster_frame, which doesn't run while the map has no
        # monsters - and maps now start empty.
        self._object_tiles = set()
        self.monsters = []  # Reset monsters list
        self.objects = []   # Reset objects list
        self.active_attacks = []  # Attacks in progress belong to the old map
        # Reset the runtime spawner. The chunk cache is left unbuilt rather than built
        # here: exit_pos and structure_footprints aren't assigned until the structures
        # and place_exit() run further down, so it has to be built lazily on first use.
        self._spawn_clock = 0.0
        self._spawn_last_time = {}
        self._spawn_totals = {}
        self._spawn_chunk_tiles = None
        self._spawn_warned_no_chunks = False
        # Prime the accumulator so the first tick fires on the first frame instead of
        # _SPAWN_TICK_INTERVAL seconds in; types with spawn_interval 0 then appear
        # immediately rather than after a visible delay.
        self._spawn_tick_accumulator = self._SPAWN_TICK_INTERVAL
        # Recreate dungeon filled with walls
        self.dungeon = []
        for h in range(self.height):
            row = []
            for w in range(self.width):
                row.append(DungeonSqr(self.wall_glyph, DungeonSqr.WALL))
            self.dungeon.append(row)

        # Reset fog-of-war
        self.explored = [[False for _ in range(self.width)] for _ in range(self.height)]

        # Generate using either openspace or procedural maze layout
        if self.uses_openspace:
            self.generate_openspace_map()
        else:
            # (re-)generate layout
            self.random_split(1, 1, self.height - 1, self.width - 1)
            self.carve_rooms()
            self.connect_rooms()

        # Build the structures this level lists (see levels.py and Structures.py).
        # A structure marked 'spawn' becomes rooms[0], where the player spawns.
        place_level_structures(self, self.level_structures)

        # Place an exit tile somewhere meaningful (unless a structure has one)
        self.place_exit()
        # Place the player and reveal nearby area
        self.spawn_player()
        self.player_spawn_pos = (self.player_row, self.player_col)
        # No monsters are placed here: the map starts empty and is populated over time
        # by update_spawning(), which the render loop ticks every frame.
        # Place static objects across the map
        self.place_objects()
        self.reveal_current_area()

    def is_walkable(self, r, c, ignore_monster=None):
        """Return True if the tile at the given coordinates can be entered.

        Walkable tiles are floors, doors, and exits. Walls and monsters are not walkable.
        This determination is based on tile *type*, not glyph, so multiple
        characters can represent walls or floors without affecting logic.
        """
        if r < 0 or c < 0 or r >= self.height or c >= self.width:
            return False
        # Check if any monster's footprint covers this position
        for monster in self.monsters:
            if monster is ignore_monster:
                continue
            if self._monster_occupies(monster, r, c):
                return False
        # Check if there's an object at this position
        for obj in self.objects:
            if obj['row'] == r and obj['col'] == c:
                return False
        tile = self.dungeon[r][c]
        return tile.tile_type in (DungeonSqr.FLOOR, DungeonSqr.DOOR, DungeonSqr.EXIT, DungeonSqr.BASE_DOOR)

    # internal helpers
    def _is_floor_char(self, ch: str) -> bool:
        """Check whether *ch* represents a floor-like tile.

        The set currently includes the configured floor glyph plus door/exit
        symbols.  Anything not in this group is interpreted as a wall.
        """
        return ch in (self.floor_glyph, '+', self.exit_glyph)

    def _is_wall_char(self, ch: str) -> bool:
        """True for any character that isn’t considered floor/door/exit.

        Used by rendering and generation logic that previously compared to
        ``self.wall_glyph`` directly.  Keeping a separate method makes it
        straightforward to change behaviour later (for example, treat
        additional glyphs as non-wall).
        """
        return not self._is_floor_char(ch)

    def spawn_player(self):
        # Prefer the center of the first room if available, otherwise another tile in the same room
        if len(self.rooms) > 0:
            room = self.rooms[0]
            r = room.row + room.height // 2
            c = room.col + room.width // 2
            if self.is_walkable(r, c) and (r, c) != self.exit_pos:
                self.set_player_position(r, c)
                return
            # If center is not available, search within the room for another suitable tile
            for rr in range(room.row, room.row + room.height):
                for cc in range(room.col, room.col + room.width):
                    if self.is_walkable(rr, cc) and (rr, cc) != self.exit_pos:
                        self.set_player_position(rr, cc)
                        return
        # Fallback: search the entire map
        for r in range(self.height):
            for c in range(self.width):
                if self.is_walkable(r, c) and (r, c) != self.exit_pos:
                    self.set_player_position(r, c)
                    return

    def set_player_position(self, row, col):
        self.player_row = row
        self.player_col = col
        self.player_x = (col + 0.5) * self.tile_size
        self.player_y = (row + 0.5) * self.tile_size
        self.last_revealed_tile = (row, col)
        self.reveal_current_area()

    def update_movement(self, delta_time, input_vector):
        dx, dy = input_vector
        if dx != 0.0 or dy != 0.0:
            length = sqrt(dx * dx + dy * dy)
            dx /= length
            dy /= length
        speed = self.player_speed_pixels
        move_x = dx * speed * delta_time
        move_y = dy * speed * delta_time
        
        # Store intended direction for knockback
        intended_dx = 1 if dx > 0 else (-1 if dx < 0 else 0)
        intended_dy = 1 if dy > 0 else (-1 if dy < 0 else 0)
        
        if move_x != 0.0:
            nx = self.player_x + move_x
            if self._can_move_to(nx, self.player_y):
                self.player_x = nx
        if move_y != 0.0:
            ny = self.player_y + move_y
            if self._can_move_to(self.player_x, ny):
                self.player_y = ny
        self._update_tile_position()
        
        # Apply melee knockback based on intended movement direction
        # This applies even if the player couldn't move due to collision
        if intended_dx != 0 or intended_dy != 0:
            self.apply_melee_knockback(intended_dx, intended_dy)

    def move_by_pixels(self, dx, dy, pixels=1):
        """
        Nudge the player by a given number of pixels in integer direction (dx,dy should be -1/0/1).
        Movement is attempted axis-by-axis with collision checks.
        """
        if pixels == 0:
            return
        # Store old position to detect actual movement
        old_x = self.player_x
        old_y = self.player_y
        
        # Apply horizontal nudge
        if dx != 0:
            nx = self.player_x + dx * pixels
            if self._can_move_to(nx, self.player_y):
                self.player_x = nx
        # Apply vertical nudge
        if dy != 0:
            ny = self.player_y + dy * pixels
            if self._can_move_to(self.player_x, ny):
                self.player_y = ny
        self._update_tile_position()
        
        # Apply melee knockback if player actually moved
        actual_dx = 1 if self.player_x > old_x else (-1 if self.player_x < old_x else 0)
        actual_dy = 1 if self.player_y > old_y else (-1 if self.player_y < old_y else 0)
        if actual_dx != 0 or actual_dy != 0:
            self.apply_melee_knockback(actual_dx, actual_dy)

    def apply_melee_knockback(self, move_dx, move_dy):
        """
        Apply knockback to monsters in melee range when the player moves.
        
        Monsters adjacent to the player (within ~1.5 tiles) are pushed away
        in the direction of the player's movement, scaled by their
        knockback resistance.
        
        Args:
            move_dx, move_dy: The direction the player actually moved (-1, 0, or 1 per axis)
        """
        if not self.monsters:
            return
        
        # Base knockback distance in tiles when player moves into melee
        MELEE_KNOCKBACK_BASE = 2.0
        # Melee range in tiles (approximately 1.5 tiles = 1.5 diagonal distance)
        MELEE_RANGE = 1.5
        
        try:
            for i, monster in enumerate(self.monsters):
                # Get monster's position
                mx = monster.get('x', (monster.get('col', 0) + 0.5) * self.tile_size)
                my = monster.get('y', (monster.get('row', 0) + 0.5) * self.tile_size)
                
                # Calculate distance from player to monster (in tiles)
                dx_tiles = (mx - self.player_x) / self.tile_size
                dy_tiles = (my - self.player_y) / self.tile_size
                dist_tiles = sqrt(dx_tiles * dx_tiles + dy_tiles * dy_tiles)
                
                # Check if monster is in melee range
                if dist_tiles <= MELEE_RANGE:
                    # Skip monsters behind the player — pushing them in the movement direction
                    # would shove them through the player to the opposite side.
                    dot = dx_tiles * move_dx + dy_tiles * move_dy
                    if dot <= 0:
                        continue

                    # Get monster's knockback resistance (0-1; 1 = full knockback, 0 = immune)
                    monster_type = monster.get('type', {})
                    resistance = float(monster_type.get('knockback_resistance', 0.5))
                    resistance = max(0.0, min(1.0, resistance))  # Clamp to [0, 1]
                    
                    # Calculate knockback distance based on resistance
                    knockback_tiles = MELEE_KNOCKBACK_BASE * resistance
                    
                    if knockback_tiles > 0:
                        # Direction: along player's movement axis
                        if move_dx != 0 or move_dy != 0:
                            dir_x = float(move_dx)
                            dir_y = float(move_dy)
                            # Normalize if diagonal
                            dist = sqrt(dir_x * dir_x + dir_y * dir_y)
                            if dist > 0:
                                dir_x /= dist
                                dir_y /= dist
                        else:
                            # No movement direction; use direction away from player
                            dir_x = dx_tiles
                            dir_y = dy_tiles
                            dist = sqrt(dir_x * dir_x + dir_y * dir_y)
                            if dist > 0:
                                dir_x /= dist
                                dir_y /= dist
                            else:
                                # Monster at player center; default push
                                dir_x, dir_y = 1.0, 0.0
                        
                        # Apply knockback in pixels
                        knockback_px = knockback_tiles * self.tile_size
                        new_x = mx + dir_x * knockback_px
                        new_y = my + dir_y * knockback_px
                        
                        # Check if new position is valid (walkable, not in bounds)
                        new_r = int(new_y / self.tile_size)
                        new_c = int(new_x / self.tile_size)
                        
                        # Bounds check
                        if new_r < 0 or new_r >= self.height or new_c < 0 or new_c >= self.width:
                            continue

                        # Don't land on the player's tile
                        player_r = int(self.player_y / self.tile_size)
                        player_c = int(self.player_x / self.tile_size)
                        if new_r == player_r and new_c == player_c:
                            continue

                        # Check for other monsters at the target position
                        other_monster_there = False
                        for other_m in self.monsters:
                            if other_m is monster:
                                continue
                            if other_m.get('row') == new_r and other_m.get('col') == new_c:
                                other_monster_there = True
                                break
                        
                        # Check walkability (ignore other monsters and player overlap for knockback)
                        tile = self.dungeon[new_r][new_c]
                        if tile.tile_type not in (DungeonSqr.FLOOR, DungeonSqr.DOOR, DungeonSqr.EXIT) or other_monster_there:
                            # Can't move to a wall or occupied tile, try axis-by-axis
                            new_r_x = int(new_x / self.tile_size)
                            new_r_y = int(monster['y'] / self.tile_size)
                            if (0 <= new_r_x < self.width and 0 <= new_r_y < self.height):
                                tile_x = self.dungeon[new_r_y][new_r_x]
                                # Check if another monster is there
                                x_occupied = False
                                for other_m in self.monsters:
                                    if other_m is monster:
                                        continue
                                    if other_m.get('row') == new_r_y and other_m.get('col') == new_r_x:
                                        x_occupied = True
                                        break
                                
                                if tile_x.tile_type in (DungeonSqr.FLOOR, DungeonSqr.DOOR, DungeonSqr.EXIT) and not x_occupied:
                                    monster['x'] = new_x
                            
                            new_r_x = int(monster['x'] / self.tile_size)
                            new_r_y = int(new_y / self.tile_size)
                            if (0 <= new_r_x < self.width and 0 <= new_r_y < self.height):
                                tile_y = self.dungeon[new_r_y][new_r_x]
                                # Check if another monster is there
                                y_occupied = False
                                for other_m in self.monsters:
                                    if other_m is monster:
                                        continue
                                    if other_m.get('row') == new_r_y and other_m.get('col') == new_r_x:
                                        y_occupied = True
                                        break
                                
                                if tile_y.tile_type in (DungeonSqr.FLOOR, DungeonSqr.DOOR, DungeonSqr.EXIT) and not y_occupied:
                                    monster['y'] = new_y
                        else:
                            # Full diagonal movement is OK
                            monster['x'] = new_x
                            monster['y'] = new_y
                        
                        # Update tile position, keeping the occupancy index in sync
                        monster['col'] = int(monster['x'] / self.tile_size)
                        monster['row'] = int(monster['y'] / self.tile_size)
                        self._occupancy_register(monster)
        except Exception as e:
            logging.exception(f"Error in apply_melee_knockback: {e}")


    def _update_tile_position(self):
        # Use float division to preserve sub-tile positions when converting to tile indices
        new_col = int(self.player_x / self.tile_size)
        new_row = int(self.player_y / self.tile_size)
        if new_row != self.player_row or new_col != self.player_col:
            self.player_row = new_row
            self.player_col = new_col
            # Standing on the exit no longer advances automatically: the renderer
            # opens the level selection dialog while player_on_exit() is true.

            if (new_row, new_col) != self.last_revealed_tile:
                self.last_revealed_tile = (new_row, new_col)
                self.reveal_current_area()

    def _resolve_attack_target(self, target_row, target_col, weapon=None, origin=None):
        """Resolve the actual attack center and direction from an aim point.

        The aim point is an exact position in tile units (e.g. row 3.25 is a
        quarter of the way down tile 3), not a tile index, so attacks aim
        wherever the cursor is rather than snapping to tile centers.

        *origin* is the (row, col), in tile units, the attack is made from. It
        defaults to the player's center; monster attacks pass their own.
        """
        weapon = weapon or self.equipped_weapon
        if weapon is None:
            return (target_row, target_col, 1.0, 0.0)

        if origin is None:
            player_center_row = self.player_y / self.tile_size
            player_center_col = self.player_x / self.tile_size
        else:
            player_center_row, player_center_col = origin
        target_center_row = target_row
        target_center_col = target_col

        dr = target_center_row - player_center_row
        dc = target_center_col - player_center_col
        dist = sqrt(dr * dr + dc * dc)
        if dist == 0.0:
            return (player_center_row, player_center_col, 1.0, 0.0)

        dir_row = dr / dist
        dir_col = dc / dist

        max_range = float(weapon.get('range', 0))
        if max_range > 0 and dist > max_range:
            target_center_row = player_center_row + dir_row * max_range
            target_center_col = player_center_col + dir_col * max_range

        return (target_center_row, target_center_col, dir_row, dir_col)

    def _attack_arc(self, center_row, center_col, dir_row, dir_col, weapon=None):
        """The sector an attack sweeps, in tile units, or None without a weapon.

        Its apex is the attack center, its radius the weapon's area, and its
        spread the weapon's angle, centered on (dir_row, dir_col).
        """
        weapon = weapon or self.equipped_weapon
        if weapon is None:
            return None
        return {
            'row': center_row,
            'col': center_col,
            'dir_row': dir_row,
            'dir_col': dir_col,
            'radius': float(weapon.get('area', 0)),
            'angle': float(weapon.get('angle', 360)),
        }

    def _arc_hits_rect(self, arc, top, left, bottom, right):
        """True if the attack arc overlaps the rect (tile units) at any point."""
        return _sector_hits_rect(arc['col'], arc['row'], arc['dir_col'], arc['dir_row'],
                                 arc['radius'], arc['angle'], left, top, right, bottom)

    def _monster_hitbox_tiles(self, monster):
        """The monster's hitbox (the rect outlined in red) as (top, left, bottom,
        right) in tile units."""
        box = self._current_monster_box(monster)
        if box is None:
            # No pixel position yet: fall back to the footprint's tile anchor.
            size = self._monster_size(monster)
            row, col = monster['row'], monster['col']
            return row, col, row + size, col + size
        ts = self.tile_size
        left, top, right, bottom = box
        return top / ts, left / ts, bottom / ts, right / ts

    # --- Attacks in progress: attack delay, swing, flight, outward wave ---
    #
    # An attack is not resolved the moment it is made. _start_attack records it
    # in the 'windup' phase; after its attack_delay it is released from wherever
    # its attacker then stands, toward the point aimed at when it started, and
    # moves on to one of:
    #   'swing'  (Melee Swing)  the arc sweeps across at swing_speed deg/s,
    #   'expand' (Melee AOE)    the arc grows outward at effect_speed tiles/s,
    #   'flight' (Ranged Arrow, Ranged AOE)  a projectile flies at
    #            projectile_speed tiles/s, then bursts into 'expand' wherever
    #            it stops.
    # Damage lands once per target, when the part of the arc swept or grown so
    # far touches its hitbox. Once the arc is complete the attack is 'fading':
    # purely visual, and gone ATTACK_FADE_TIME later.

    def _attack_type_of(self, attack_def):
        """The attack_type of *attack_def*. Missing or misspelled types fall
        back to Melee AOE, an arc at the attack centroid, which is closest to
        how attacks behaved before attack types existed."""
        attack_type = attack_def.get('attack_type', MELEE_AOE)
        if attack_type not in ATTACK_TYPES:
            key = (attack_def.get('name'), attack_type)
            if key not in _WARNED_ATTACK_TYPES:
                _WARNED_ATTACK_TYPES.add(key)
                logging.warning("Attack %r has unknown attack_type %r; using %r",
                                key[0], attack_type, MELEE_AOE)
            attack_type = MELEE_AOE
        return attack_type

    @staticmethod
    def _attack_number(attack_def, key):
        """attack_def[key] as a float, or 0 when missing, invalid or negative.
        For a speed, 0 means that stage of the attack is instant."""
        try:
            return max(0.0, float(attack_def.get(key, 0) or 0))
        except (TypeError, ValueError):
            return 0.0

    def _attacker_origin(self, owner):
        """The (row, col), in tile units, an attack by *owner* is made from: the
        player's center, or a monster's footprint center."""
        ts = self.tile_size
        if owner == 'player':
            return self.player_y / ts, self.player_x / ts
        cx, cy = self._monster_center(owner)
        return cy / ts, cx / ts

    def _start_attack(self, owner, attack_def, aim_row, aim_col, damage, alpha, attack_sounds=None):
        """Begin an attack by *owner* ('player' or a monster dict), aimed at the
        point (aim_row, aim_col) in tile units. It goes off attack_delay seconds
        from now; nothing is hit before then. Returns the new attack.

        *attack_sounds* is the attack's start/execute/hit sounds from
        Sound_Sourcebook; the start sound plays now."""
        attack_sounds = attack_sounds or {}
        attack = {
            # Start/execute/hit sound filenames (see Sound_Sourcebook.py).
            'sounds': attack_sounds,
            'owner': owner,
            'def': attack_def,
            'type': self._attack_type_of(attack_def),
            'damage': float(damage or 0),
            'alpha': alpha,
            'aim': (aim_row, aim_col),
            'phase': 'windup',
            'release_at': self._attack_clock + self._attack_number(attack_def, 'attack_delay'),
            # Everything this attack has already hit, keyed by id(). The value
            # keeps a reference, so a dead monster's id can't be handed to a
            # newly spawned one while this attack is still live.
            'hit': {},
        }
        self.active_attacks.append(attack)
        sounds.play(attack_sounds.get('start'))
        return attack

    @staticmethod
    def _play_hit_sound(attack):
        """Play *attack*'s hit sound the first time it hits anything; once per
        attack, however many targets it catches."""
        if attack['hit'] and not attack.get('_hit_sounded'):
            attack['_hit_sounded'] = True
            sounds.play(attack.get('sounds', {}).get('hit'))

    def _player_winding_up(self):
        """True while one of the player's attacks is still in its attack delay."""
        return any(a['owner'] == 'player' and a['phase'] == 'windup' and not a.get('done')
                   for a in self.active_attacks)

    def attack_release_geometry(self, attack):
        """Where *attack* would go if it were released right now.

        Returns (origin, arc, flight). *arc* is the sector it covers, resolved
        from the attacker's current center toward the aim point exactly as the
        old instant attacks were; for a ranged attack it is the burst at the
        point the projectile would stop if nothing were in the way. *flight* is
        None for melee, else (dir_row, dir_col, max_dist) for the projectile.
        The renderer uses this for the outline drawn during attack_delay.
        """
        attack_def = attack['def']
        origin = self._attacker_origin(attack['owner'])
        aim_row, aim_col = attack['aim']
        center_row, center_col, dir_row, dir_col = self._resolve_attack_target(
            aim_row, aim_col, attack_def, origin=origin)
        if attack['type'] in (MELEE_SWING, MELEE_AOE):
            return origin, self._attack_arc(center_row, center_col, dir_row, dir_col, attack_def), None
        if attack['type'] == RANGED_ARROW:
            # An arrow flies past the aim point, out to its full range; a range
            # of 0 means it flies until it meets something.
            max_dist = self._attack_number(attack_def, 'range')
            if max_dist <= 0:
                max_dist = float(hypot(self.width, self.height))
        else:
            # A Ranged AOE lands on the aim point, which _resolve_attack_target
            # has already clamped to the attack's range.
            max_dist = hypot(center_row - origin[0], center_col - origin[1])
        land_row = origin[0] + dir_row * max_dist
        land_col = origin[1] + dir_col * max_dist
        arc = self._attack_arc(land_row, land_col, dir_row, dir_col, attack_def)
        return origin, arc, (dir_row, dir_col, max_dist)

    def _release_attack(self, attack, at):
        """End *attack*'s windup at attack-clock time *at* and set it moving."""
        origin, arc, flight = self.attack_release_geometry(attack)
        sounds.play(attack.get('sounds', {}).get('execute'))
        if attack['owner'] != 'player':
            attack['owner'].pop('_winding_up', None)  # the monster may move again
        if flight is None:
            shape = 'swing' if attack['type'] == MELEE_SWING else 'expand'
            self._begin_shape(attack, shape, arc, at)
            return
        dir_row, dir_col, max_dist = flight
        attack['phase'] = 'flight'
        attack['origin'] = origin
        attack['dir'] = (dir_row, dir_col)
        attack['max_dist'] = max_dist
        attack['travelled'] = 0.0
        attack['phase_start'] = at

    def _begin_shape(self, attack, shape, arc, at):
        """Start *attack*'s swing or outward wave over *arc* at time *at*.

        'full' is the extent the shape grows to (degrees for a swing, tiles of
        radius for a wave) and 'extent' how far it has grown so far.
        """
        attack_def = attack['def']
        attack['phase'] = shape
        attack['arc'] = arc
        attack['phase_start'] = at
        if shape == 'swing':
            attack['speed'] = self._attack_number(attack_def, 'swing_speed')
            attack['full'] = min(360.0, arc['angle'])
        else:
            attack['speed'] = self._attack_number(attack_def, 'effect_speed')
            attack['full'] = arc['radius']
        attack['extent'] = 0.0

    @staticmethod
    def swing_region(arc, swept):
        """The part of *arc* a swing has covered after sweeping *swept* degrees
        from its starting edge, as an arc dict of the same shape."""
        aim = atan2(arc['dir_row'], arc['dir_col'])
        mid = aim - radians(arc['angle'] * 0.5) + radians(swept * 0.5)
        region = dict(arc)
        region['dir_row'] = sin(mid)
        region['dir_col'] = cos(mid)
        region['angle'] = swept
        return region

    def _advance_shape(self, attack, now):
        """Grow a swing or outward wave to where it is at *now*, and deal damage
        to whatever the grown part touches."""
        speed = attack['speed']
        full = attack['full']
        extent = full if speed <= 0 else min(full, speed * (now - attack['phase_start']))
        attack['extent'] = extent
        arc = attack['arc']
        if attack['phase'] == 'swing':
            region = self.swing_region(arc, extent)
        else:
            region = dict(arc, radius=extent)
        self._apply_attack_hits(attack, region)
        if extent >= full:
            attack['fading'] = True
            attack['finished_at'] = attack['phase_start'] + (full / speed if speed > 0 else 0.0)

    def _advance_flight(self, attack, now):
        """Move a projectile to where it is at *now*. If it met something on the
        way, or ran out of distance, it bursts there into an outward wave."""
        speed = self._attack_number(attack['def'], 'projectile_speed')
        max_dist = attack['max_dist']
        target = max_dist if speed <= 0 else min(max_dist, speed * (now - attack['phase_start']))
        prev = attack['travelled']
        o_row, o_col = attack['origin']
        d_row, d_col = attack['dir']

        stop_dist = None
        if target > prev:
            t = self._first_projectile_contact(
                attack,
                o_col + d_col * prev, o_row + d_row * prev,
                o_col + d_col * target, o_row + d_row * target)
            if t is not None:
                stop_dist = prev + (target - prev) * t
        if stop_dist is None:
            attack['travelled'] = target
            if target < max_dist:
                return  # still flying
            stop_dist = max_dist

        attack['travelled'] = stop_dist
        row = o_row + d_row * stop_dist
        col = o_col + d_col * stop_dist
        at = attack['phase_start'] + (stop_dist / speed if speed > 0 else 0.0)
        self._begin_shape(attack, 'expand', self._attack_arc(row, col, d_row, d_col, attack['def']), at)
        self._advance_shape(attack, now)

    def _blocks_projectile(self, r, c) -> bool:
        """True if a projectile stops on entering tile (r, c): walls, the
        workbench, and anything off the map."""
        if r < 0 or c < 0 or r >= self.height or c >= self.width:
            return True
        return self.dungeon[r][c].tile_type in (DungeonSqr.WALL, DungeonSqr.WORKBENCH, DungeonSqr.SOLID)

    def _segment_first_blocked_tile(self, x0, y0, x1, y1):
        """Fraction t along the segment (x = col, y = row, tile units) where it
        first enters a tile that stops projectiles, or None.

        Walks the grid cell by cell (Amanatides-Woo), so it is exact and never
        steps over a corner the way sampling could.
        """
        cx, cy = int(floor(x0)), int(floor(y0))
        if self._blocks_projectile(cy, cx):
            return 0.0
        dx = x1 - x0
        dy = y1 - y0
        inf = float('inf')
        if dx > 0:
            step_x, t_max_x, t_dx = 1, (cx + 1 - x0) / dx, 1.0 / dx
        elif dx < 0:
            step_x, t_max_x, t_dx = -1, (cx - x0) / dx, -1.0 / dx
        else:
            step_x, t_max_x, t_dx = 0, inf, inf
        if dy > 0:
            step_y, t_max_y, t_dy = 1, (cy + 1 - y0) / dy, 1.0 / dy
        elif dy < 0:
            step_y, t_max_y, t_dy = -1, (cy - y0) / dy, -1.0 / dy
        else:
            step_y, t_max_y, t_dy = 0, inf, inf
        while True:
            if t_max_x < t_max_y:
                t = t_max_x
                cx += step_x
                t_max_x += t_dx
            else:
                t = t_max_y
                cy += step_y
                t_max_y += t_dy
            if t > 1.0:
                return None
            if self._blocks_projectile(cy, cx):
                return t

    def _first_projectile_contact(self, attack, x0, y0, x1, y1):
        """Fraction t along the segment (x = col, y = row, tile units) where
        *attack*'s projectile first meets a wall, an object, or a hitbox it can
        damage, or None. The player's projectiles stop on monsters; monsters'
        stop on the player and pass through other monsters."""
        best = self._segment_first_blocked_tile(x0, y0, x1, y1)

        def consider(top, left, bottom, right):
            nonlocal best
            t = _segment_rect_entry(x0, y0, x1, y1, left, top, right, bottom)
            if t is not None and (best is None or t < best):
                best = t

        for obj in self.objects:
            r, c = obj['row'], obj['col']
            consider(r, c, r + 1, c + 1)
        if attack['owner'] == 'player':
            for monster in self.monsters:
                consider(*self._monster_hitbox_tiles(monster))
        else:
            consider(*self._player_hitbox_tiles())
        return best

    def _apply_attack_hits(self, attack, region):
        """Deal *attack*'s damage to everything *region* touches that it hasn't
        hit already."""
        if attack['owner'] == 'player':
            self._apply_player_hits(attack, region)
        elif 'player' not in attack['hit'] and self._arc_hits_rect(region, *self._player_hitbox_tiles()):
            attack['hit']['player'] = True
            self._play_hit_sound(attack)
            self.damage_player(attack['damage'])

    def _owner_alive(self, owner) -> bool:
        return owner == 'player' or any(m is owner for m in self.monsters)

    def update_attacks(self, delta_time):
        """Advance every attack in progress by *delta_time* gameplay seconds.

        Releases attacks whose attack delay is over, moves swings, waves and
        projectiles on, deals damage where they touch, and drops attacks whose
        fade has finished. A windup whose monster died is cancelled; a released
        attack carries on without its attacker. Called every frame.
        """
        self._attack_clock += max(0.0, delta_time)
        if not self.active_attacks:
            return
        now = self._attack_clock
        for attack in list(self.active_attacks):
            if attack.get('done'):
                continue  # e.g. cancelled by a respawn earlier this frame
            if attack['phase'] == 'windup':
                if not self._owner_alive(attack['owner']):
                    attack['done'] = True
                    continue
                if now < attack['release_at']:
                    continue
                self._release_attack(attack, attack['release_at'])
            if attack['phase'] == 'flight':
                self._advance_flight(attack, now)
            elif not attack.get('fading'):
                self._advance_shape(attack, now)
            if attack.get('fading') and now >= attack['finished_at'] + ATTACK_FADE_TIME:
                attack['done'] = True
        self.active_attacks = [a for a in self.active_attacks if not a.get('done')]

    def _cancel_monster_windups(self):
        """Drop every monster attack still in its attack delay, freeing those
        monsters to move. Attacks already released carry on."""
        for attack in self.active_attacks:
            if attack['owner'] != 'player' and attack['phase'] == 'windup':
                attack['done'] = True
                attack['owner'].pop('_winding_up', None)
        self.active_attacks = [a for a in self.active_attacks if not a.get('done')]

    def _update_damage_popups(self, current_time=None):
        """Prune expired damage popups.

        Each popup is expected to have an 'expires_at' timestamp (float).
        This is called every frame from the renderer.
        """
        if current_time is None:
            current_time = time.time()
        # Keep only popups that haven't expired yet
        self.damage_popups = [p for p in self.damage_popups if p.get('expires_at', 0) > current_time]

    def perform_attack(self, target_row, target_col, weapon=None):
        """Start an attack aimed at the given point (tile units, fractional).

        This only commits to the attack: it goes off after the weapon's
        attack_delay and deals damage as its effect reaches each target (see
        update_attacks). Stamina is spent now.

        Returns True when the attack started, False when it fizzled for want of
        stamina or because the player's previous attack is still winding up.
        perform_player_attack relies on that answer to decide whether an armed
        skill has actually been spent.
        """
        weapon = weapon or self.equipped_weapon
        if weapon is None:
            return False

        # One attack at a time: a click during the attack delay is ignored, so
        # clicking fast can't queue up a string of swings.
        if self._player_winding_up():
            return False

        # Too tired to swing: the attack does not happen at all. This is the one
        # gate on attacking, and it applies to weapons and skills alike.
        cost = float(weapon.get('stamina_cost', 0) or 0)
        if cost > 0 and getattr(self, 'stamina', 0) < cost:
            return False

        # A copy, so a scaled skill or later edits can't change an attack in flight.
        self._start_attack('player', dict(weapon), target_row, target_col,
                           weapon.get('damage', 0), alpha=128,
                           attack_sounds=sounds.player_attack_sounds(weapon.get('name')))

        # Deduct stamina. The gate above already proved the player can afford
        # this, so the subtraction cannot drive the bar negative; it also
        # restarts the wait before stamina starts refilling.
        try:
            if cost > 0 and hasattr(self, 'stamina'):
                self.stamina = max(0, self.stamina - cost)
                self.stamina_regen_timer = self.stamina_regen_delay
        except Exception:
            pass
        return True

    def _apply_player_hits(self, attack, region):
        """Damage and knock back every monster, and damage every object, that
        *region* (an arc dict) touches and *attack* has not hit yet."""
        weapon = attack['def']
        hit = attack['hit']
        damage = attack['damage']
        if damage <= 0:
            return

        # Track which monsters were hit for knockback
        hit_monsters = []

        # Deal damage to monsters in the attack area
        try:
            for monster in self.monsters:
                if id(monster) in hit:
                    continue
                # A hit lands if the arc touches the monster's hitbox anywhere.
                if self._arc_hits_rect(region, *self._monster_hitbox_tiles(monster)):
                    hit[id(monster)] = monster
                    monster['health'] -= damage
                    hit_monsters.append(monster)
                    monster['damage_aggro_timer'] = max(0.0, float(monster['type'].get('damage_aggro_time', 0)))
                    # Add damage popup, centered over the footprint.
                    size = self._monster_size(monster)
                    created = time.time()
                    self.damage_popups.append({
                        'row': monster['row'] + size // 2,
                        'col': monster['col'] + size // 2,
                        'damage': int(damage),
                        'created_at': created,
                        'expires_at': created + 2.0,  # Show for 2 seconds
                    })
        except Exception:
            pass

        # Deal damage to objects in the attack area, then remove destroyed ones and
        # roll their drops
        try:
            destroyed = []
            for obj in self.objects:
                if id(obj) in hit:
                    continue
                row, col = obj['row'], obj['col']
                if self._arc_hits_rect(region, row, col, row + 1, col + 1):
                    hit[id(obj)] = obj
                    obj['health'] -= damage
                    if obj['health'] <= 0:
                        destroyed.append(obj)
            if destroyed:
                for obj in destroyed:
                    print(f"You destroyed a {obj['type']['name']}.")
                    sounds.play(sounds.object_destroyed_sound(obj['type']['name']))
                    self._roll_drops(obj['type'])
                self.objects = [o for o in self.objects if o['health'] > 0]
                # _begin_monster_frame normally rebuilds this index, but it doesn't
                # run while the map has no monsters; refresh it here so the
                # destroyed objects' tiles free up right away.
                self._object_tiles = {(o['row'], o['col']) for o in self.objects}
        except Exception:
            pass

        self._play_hit_sound(attack)

        # Apply knockback to hit monsters
        try:
            knockback = float(weapon.get('knockback', 0))
            if knockback > 0 and hit_monsters:
                # Collision checks below read the occupancy index; refresh it since
                # attacks can land between monster-update frames.
                self._begin_monster_frame()
                for monster in hit_monsters:
                    # Get monster's knockback resistance (0-1; higher = less knockback)
                    monster_type = monster.get('type', {})
                    resistance = float(monster_type.get('knockback_resistance', 0.5))
                    resistance = max(0.0, min(1.0, resistance))  # Clamp to [0, 1]

                    # Calculate knockback distance in tiles
                    knockback_tiles = knockback * resistance

                    if knockback_tiles > 0:
                        # Calculate direction away from player (from player to the
                        # monster's footprint center).
                        cx, cy = self._monster_center(monster)
                        mx = monster.get('x', (monster['col'] + 0.5) * self.tile_size)
                        my = monster.get('y', (monster['row'] + 0.5) * self.tile_size)
                        dx = cx - self.player_x
                        dy = cy - self.player_y
                        dist = sqrt(dx * dx + dy * dy)

                        if dist > 0:
                            # Normalize direction
                            dir_x = dx / dist
                            dir_y = dy / dist
                        else:
                            # Monster is at player center; push in a default direction
                            dir_x, dir_y = 1.0, 0.0

                        # Move monster away by knockback_tiles * tile_size pixels
                        knockback_px = knockback_tiles * self.tile_size
                        new_x = mx + dir_x * knockback_px
                        new_y = my + dir_y * knockback_px

                        # Check if the new position is valid; if not, try axis-by-axis
                        if self._can_move_monster_to(new_x, new_y, monster):
                            monster['x'] = new_x
                            monster['y'] = new_y
                        else:
                            # Try moving only in x direction
                            if self._can_move_monster_to(new_x, monster['y'], monster):
                                monster['x'] = new_x
                            # Try moving only in y direction
                            elif self._can_move_monster_to(monster['x'], new_y, monster):
                                monster['y'] = new_y

                        # Update tile position, keeping the occupancy index in sync
                        monster['col'] = int(monster['x'] / self.tile_size)
                        monster['row'] = int(monster['y'] / self.tile_size)
                        self._occupancy_register(monster)
        except Exception:
            pass

        # Remove dead monsters
        if hit_monsters:
            self._cleanup_dead_monsters()

    def perform_player_attack(self, target_row, target_col):
        """Attack with the armed skill if there is one, else the equipped weapon.

        A skill is armed for exactly one attack: casting it starts its cooldown
        and disarms it, so the next click swings the weapon again. An attack that
        fizzles for want of stamina costs nothing and leaves the skill armed.
        """
        skill = self.active_skill
        if skill is None:
            return self.perform_attack(target_row, target_col)

        name = skill['name']
        # Locked or still cooling down: disarm and fall back rather than eating
        # the click. Neither should be reachable from the tray, but the armed
        # name outlives the click that set it.
        if (self.skill_proficiency_of(name) <= 0
                or self.skill_cooldown_remaining(name) > 0.0):
            self.active_skill_name = None
            return self.perform_attack(target_row, target_col)

        if not self.perform_attack(target_row, target_col, self.scaled_skill(skill)):
            return False
        self.skill_cooldowns[name] = time.time() + float(skill.get('cooldown', 0))
        self.active_skill_name = None
        return True

    # --- Monster attacks and player damage ---

    def _player_hitbox_tiles(self):
        """The player's hitbox as (top, left, bottom, right) in tile units: a
        one-tile box centered on the player, matching player_radius."""
        ts = self.tile_size
        cx = self.player_x / ts
        cy = self.player_y / ts
        return cy - 0.5, cx - 0.5, cy + 0.5, cx + 0.5

    def _monster_attack_arc(self, monster, attack_def):
        """The arc *attack_def* sweeps when *monster* aims it at the player.

        Resolved exactly like a player attack, but from the monster's footprint
        center toward the player's center.
        """
        ts = self.tile_size
        cx, cy = self._monster_center(monster)
        origin = (cy / ts, cx / ts)
        target_row = self.player_y / ts
        target_col = self.player_x / ts
        center_row, center_col, dir_row, dir_col = self._resolve_attack_target(
            target_row, target_col, attack_def, origin=origin)
        return self._attack_arc(center_row, center_col, dir_row, dir_col, attack_def)

    def _monster_try_attack(self, monster, mt, delta_time, now=None):
        """Every attack_rate seconds, start the monster's first available attack.

        An attack is available when it is off cooldown for this monster and its
        arc, aimed at the player, would touch the player's hitbox where they
        stand now (so out-of-range attacks are skipped). Starting it begins the
        cooldown and the attack delay; the monster then stands still, and the
        attack goes off at the spot the player was on, so stepping out of its
        outline in time dodges it. Returns True if an attack was started.
        """
        attacks = mt.get('attacks') or ()
        if not attacks:
            return False
        monster['_attack_check_timer'] = monster.get('_attack_check_timer', 0.0) - delta_time
        if monster['_attack_check_timer'] > 0.0:
            return False
        monster['_attack_check_timer'] = max(0.0, float(mt.get('attack_rate', 1.0)))

        if now is None:
            now = time.time()
        ready_at = monster.setdefault('_attack_ready_at', {})
        player_box = self._player_hitbox_tiles()
        for entry in attacks:
            name = entry.get('name')
            attack_def = MONSTER_ATTACKS_BY_NAME.get(name)
            if attack_def is None:
                if name not in _WARNED_MONSTER_ATTACKS:
                    _WARNED_MONSTER_ATTACKS.add(name)
                    logging.warning("Monster %r uses unknown attack %r (not in monster attacks.py)",
                                    mt.get('name'), name)
                continue
            if now < ready_at.get(name, 0.0):
                continue  # still cooling down
            arc = self._monster_attack_arc(monster, attack_def)
            if not self._arc_hits_rect(arc, *player_box):
                continue  # player out of range
            ready_at[name] = now + float(entry.get('cooldown', 0))
            ts = self.tile_size
            self._start_attack(monster, attack_def, self.player_y / ts, self.player_x / ts,
                               entry.get('damage', 0), alpha=MONSTER_ATTACK_ALPHA,
                               attack_sounds=sounds.monster_attack_sounds(name))
            # Committed: update_monsters holds the monster still until
            # _release_attack (or a respawn, or its death) clears this.
            monster['_winding_up'] = True
            return True
        return False

    def damage_player(self, amount):
        """Take *amount* health off the player, showing a popup over them as
        monsters get. At 0 health the player dies and respawns."""
        damage = float(amount or 0)
        if damage <= 0:
            return
        self.health = max(0, self.health - damage)
        created = time.time()
        self.damage_popups.append({
            'row': self.player_row,
            'col': self.player_col,
            'damage': int(damage),
            'created_at': created,
            'expires_at': created + 2.0,  # Show for 2 seconds
        })
        if self.health <= 0:
            sounds.play(sounds.PLAYER_DEATH_SOUND)
            self._respawn_player()

    def _respawn_player(self):
        """Send a dead player back to the map's spawn point at full health and
        stamina. Inventory, XP, and skills are kept."""
        print("You died.")
        self.health = self.max_health
        self.stamina = self.max_stamina
        self.stamina_regen_timer = 0.0
        self.health_regen_timer = 0.0
        if self.player_spawn_pos is not None:
            self.set_player_position(*self.player_spawn_pos)
        else:
            self.spawn_player()
        # Attacks still winding up were aimed at where the player died; drop
        # them. Let the pack lose interest; anything still within aggro distance
        # of the spawn point picks the player up again normally.
        self._cancel_monster_windups()
        for monster in self.monsters:
            monster['aggro_timer'] = 0.0
            monster['damage_aggro_timer'] = 0.0
            monster['alerted'] = False

    def update_health_regen(self, delta_time):
        """Heal health_regen_amount every health_regen_interval seconds while
        below max health, never past it.

        Driven by the frame's delta like update_stamina, so a stall doesn't bank
        healing.
        """
        if self.health >= self.max_health:
            self.health_regen_timer = 0.0
            return
        self.health_regen_timer += delta_time
        while self.health_regen_timer >= self.health_regen_interval and self.health < self.max_health:
            self.health_regen_timer -= self.health_regen_interval
            self.health = min(self.max_health, self.health + self.health_regen_amount)
        if self.health >= self.max_health:
            self.health_regen_timer = 0.0

    def _cleanup_dead_monsters(self):
        """Remove monsters with health <= 0 from the monsters list, awarding XP and drops."""
        for m in self.monsters:
            if m.get('health', 1) <= 0:
                sounds.play(sounds.monster_death_sound(m['type'].get('name')))
                xp_val = m['type'].get('xp_value', 0)
                if xp_val > 0:
                    print(f"You gained {xp_val} experience.")
                self._award_xp(xp_val)
                self._roll_drops(m['type'])
        before = len(self.monsters)
        self.monsters = [m for m in self.monsters if m.get('health', 1) > 0]
        if len(self.monsters) != before:
            # Drop the dead from the occupancy index so their tiles free up now.
            self._begin_monster_frame()

    def _roll_drops(self, entity_type):
        """Roll each entry in a monster or object type's 'drops' list and add the
        results to the player's inventory.

        A drop_chance's integer part always drops; its fractional part is the
        probability of dropping one additional item. Examples: 0.5 -> one item
        50% of the time; 1.2 -> one item 80% of the time and two 20% of the time.
        Every entry is rolled independently, so repeated item names stack.
        """
        for item in entity_type.get('drops', []):
            name = item.get('name')
            chance = item.get('drop_chance', 0)
            if not name or chance <= 0:
                continue
            quantity = int(chance)  # guaranteed whole-number part (drop_chance >= 0)
            if random() < (chance - quantity):
                quantity += 1  # fractional part: chance of one extra
            if quantity > 0:
                self.add_item(name, quantity)
                print(f"You obtained {quantity} {name}.")

    def add_item(self, name, count=1):
        """Add *count* of *name* to the inventory, creating its slot if needed.

        The glyph comes from ITEM_GLYPHS, which covers both drops (Drops.py) and
        weapons (weapons.py), so crafted gear gets an icon just like a drop does.
        A new slot lands at the end of the dict, and insertion order is what
        orders the inventory grid.
        """
        if not name or count <= 0:
            return
        slot = self.inventory.get(name)
        if slot is None:
            self.inventory[name] = {'count': count, 'glyph': ITEM_GLYPHS.get(name)}
        else:
            slot['count'] += count

    def remove_item(self, name, count=1):
        """Remove up to *count* of *name*, dropping the slot when it empties.

        Returns the number actually removed, which is less than *count* only
        when the player did not have that many.
        """
        if not name or count <= 0:
            return 0
        slot = self.inventory.get(name)
        if slot is None:
            return 0
        removed = min(count, slot['count'])
        slot['count'] -= removed
        if slot['count'] <= 0:
            # Drop the slot entirely rather than leaving a zero-count entry, so
            # the inventory grid doesn't fill with empty icons.
            del self.inventory[name]
        return removed

    def item_count(self, name):
        """How many of *name* the player is carrying (0 when absent)."""
        slot = self.inventory.get(name)
        return slot['count'] if slot else 0

    @property
    def equipped_weapon(self):
        """The weapon attacks use: whatever is equipped, else Unarmed.

        Equipping is a property of an inventory item, so a weapon that has left
        the inventory counts as unequipped rather than staying in hand.
        """
        name = self.equipped_weapon_name
        if name is None or name not in self.inventory:
            return UNARMED_WEAPON
        return WEAPONS_BY_NAME.get(name, UNARMED_WEAPON)

    def is_weapon_item(self, name) -> bool:
        """True if the inventory item *name* is a weapon the player can equip."""
        return name in WEAPONS_BY_NAME and name != UNARMED_NAME

    def is_equipped(self, name) -> bool:
        """True if *name* is the weapon currently in hand."""
        return name is not None and name == self.equipped_weapon_name and name in self.inventory

    def toggle_equipped_weapon(self, name) -> bool:
        """Equip the weapon *name*, or unequip it if it is already equipped.

        Equipping replaces whatever was in hand, since only one weapon can be
        held at a time. Returns True if the equipped weapon changed.
        """
        if not self.is_weapon_item(name) or name not in self.inventory:
            return False
        if self.equipped_weapon_name == name:
            self.equipped_weapon_name = None
            print(f"You unequipped the {name}.")
        else:
            self.equipped_weapon_name = name
            print(f"You equipped the {name}.")
        return True

    # --- Skills -----------------------------------------------------------
    # A skill is a weapon the player casts: skills.py uses the same combat keys
    # weapons.py does, so a skill dict goes straight into perform_attack. What
    # is extra is progression — points earned by levelling, spent to raise a
    # skill's proficiency — and a per-skill cooldown.

    def skill_proficiency_of(self, name) -> int:
        """Points spent on the skill *name*. 0 means it is still locked."""
        try:
            return int(self.skill_proficiency.get(name, 0))
        except Exception:
            return 0

    def can_spend_skill_point(self, name) -> bool:
        """True if a point can go into *name* right now."""
        skill = SKILLS_BY_NAME.get(name)
        if skill is None or self.skill_points <= 0:
            return False
        return self.player_level >= int(skill.get('level_requirement', 1))

    def spend_skill_point(self, name) -> bool:
        """Put one skill point into *name*. Returns True if a point was spent.

        There is no cap: points past the first keep raising the damage bonus in
        scaled_skill.
        """
        if not self.can_spend_skill_point(name):
            return False
        self.skill_points -= 1
        self.skill_proficiency[name] = self.skill_proficiency_of(name) + 1
        sounds.play(sounds.SKILL_POINT_SOUND)
        return True

    def usable_skills(self):
        """Every skill the player has unlocked, in skills.py order.

        This is what the tray shows, so the order stays stable as skills unlock
        rather than shuffling on each purchase.
        """
        return [sk for sk in SKILLS if self.skill_proficiency_of(sk['name']) > 0]

    def scaled_skill(self, skill):
        """A copy of *skill* with its damage raised by proficiency.

        The first point unlocks the skill at its listed damage; each point after
        that adds 10%. The copy exists so the definition in skills.py is never
        mutated.
        """
        if skill is None:
            return None
        prof = self.skill_proficiency_of(skill.get('name'))
        if prof <= 1:
            return dict(skill)
        scaled = dict(skill)
        scaled['damage'] = float(skill.get('damage', 0)) * (1.0 + 0.1 * (prof - 1))
        return scaled

    @property
    def active_skill(self):
        """The skill armed for the next attack, or None.

        Read-only, like equipped_weapon: the name is the stored field, so arming
        and disarming both go through active_skill_name.
        """
        return SKILLS_BY_NAME.get(self.active_skill_name)

    def skill_cooldown_remaining(self, name, now=None) -> float:
        """Seconds until *name* can be used again. 0.0 when it is ready."""
        expires_at = self.skill_cooldowns.get(name)
        if expires_at is None:
            return 0.0
        if now is None:
            now = time.time()
        return max(0.0, expires_at - now)

    def _update_skill_cooldowns(self, current_time=None):
        """Drop cooldowns that have elapsed.

        Called every frame from the renderer, like update_attacks.
        """
        if current_time is None:
            current_time = time.time()
        self.skill_cooldowns = {name: t for name, t in self.skill_cooldowns.items()
                                if t > current_time}

    def update_stamina(self, delta_time):
        """Refill stamina, once the player has stopped spending it.

        Driven by the frame's delta rather than the wall clock, for the reason
        _spawn_clock is: a stall shouldn't bank a refill the player didn't wait
        for.
        """
        if self.stamina_regen_timer > 0.0:
            self.stamina_regen_timer = max(0.0, self.stamina_regen_timer - delta_time)
            return
        if self.stamina < self.max_stamina:
            self.stamina = min(float(self.max_stamina),
                               self.stamina + self.stamina_regen_per_second * delta_time)

    def is_workbench_in_reach(self, r, c) -> bool:
        """True if (r, c) is the workbench and the player is within 2 tiles of it.

        Distance is Chebyshev, so the whole 5x5 block around the bench counts —
        which is most of the base structure's interior.
        """
        if self.workbench_pos is None or (r, c) != self.workbench_pos:
            return False
        return max(abs(self.player_row - r), abs(self.player_col - c)) <= 2

    def can_craft(self, index) -> bool:
        """True if the player holds every ingredient of RECIPES[*index*]."""
        if index is None or not (0 <= index < len(RECIPES)):
            return False
        return all(self.item_count(cost['Name']) >= cost['Count']
                   for cost in RECIPES[index].get('Crafting Cost', []))

    def craft_recipe(self, index) -> bool:
        """Spend a recipe's Crafting Cost and add its Crafted Item to the inventory.

        Returns True when the craft happened. An unaffordable recipe changes
        nothing and returns False, so costs can never go negative.
        """
        if not self.can_craft(index):
            return False
        recipe = RECIPES[index]
        for cost in recipe.get('Crafting Cost', []):
            self.remove_item(cost['Name'], cost['Count'])
        for product in recipe.get('Crafted Item', []):
            self.add_item(product['Name'], product['Count'])
            print(f"You crafted {product['Count']} {product['Name']}.")
        sounds.play(sounds.CRAFT_SOUND)
        return True

    def _award_xp(self, xp_value):
        if xp_value <= 0:
            return
        level_idx = min(self.player_level - 1, len(PLAYER_LEVELS) - 1)
        xp_needed = PLAYER_LEVELS[level_idx]['xp_needed']
        self.player_xp_fraction += (xp_value * 10) / xp_needed
        start_level = self.player_level
        while self.player_xp_fraction >= 1.0:
            self.player_xp_fraction -= 1.0
            self.player_pips += 1
            if self.player_pips >= 10:
                self.player_pips = 0
                if self.player_level < len(PLAYER_LEVELS):
                    self.player_level += 1
                    # Each level buys one point to spend in the skill menu.
                    self.skill_points += 1
                level_idx = min(self.player_level - 1, len(PLAYER_LEVELS) - 1)
                xp_needed = PLAYER_LEVELS[level_idx]['xp_needed']
                self.max_health = PLAYER_LEVELS[level_idx]['health']
                self.health = self.max_health
                self.health_regen_timer = 0.0
                print(f"You need {xp_needed} xp")
        # Once per award, however many levels it bought, so a big kill doesn't
        # stack the sound.
        if self.player_level > start_level:
            sounds.play(sounds.LEVEL_UP_SOUND)

    def screen_to_tile(self, pixel_x, pixel_y, cam_tx, cam_ty, offset_x, offset_y, view_w, view_h):
        """Convert screen pixel coordinates to a dungeon tile (row, col).

        Returns None if the pixel is outside the visible tile area.
        """
        local_x = pixel_x - offset_x
        local_y = pixel_y - offset_y
        if local_x < 0 or local_y < 0:
            return None

        tile_x = int(local_x // self.tile_size)
        tile_y = int(local_y // self.tile_size)
        if tile_x < 0 or tile_y < 0 or tile_x >= view_w or tile_y >= view_h:
            return None

        return (cam_ty + tile_y, cam_tx + tile_x)

    def bresenham_line(self, r0, c0, r1, c1):
        """Return list of (row,col) tiles along a Bresenham line from (r0,c0) to (r1,c1).

        Includes both endpoints and the start tile. Useful for ray checks.
        """
        # Use canonical Bresenham algorithm where column is x and row is y
        tiles = []
        x0, y0 = c0, r0
        x1, y1 = c1, r1
        dx = abs(x1 - x0)
        sx = 1 if x0 < x1 else -1
        dy = -abs(y1 - y0)
        sy = 1 if y0 < y1 else -1
        err = dx + dy  # error value

        x, y = x0, y0
        while True:
            tiles.append((y, x))
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

        return tiles

    def _can_move_to(self, px, py):
        # Enforce that the player's outer radius does not overlap any non-walkable
        # tile. This allows the player's edge to touch the wall but prevents
        # intersection/overlap with the wall tile.
        min_dist = self.player_radius
        # Compute bounding tile range to test
        min_col = int((px - min_dist) / self.tile_size)
        max_col = int((px + min_dist) / self.tile_size)
        min_row = int((py - min_dist) / self.tile_size)
        max_row = int((py + min_dist) / self.tile_size)
        min_dist_sq = min_dist * min_dist

        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                if not self.is_walkable(r, c):
                    # Tile rectangle in pixels
                    tx0 = c * self.tile_size
                    ty0 = r * self.tile_size
                    tx1 = tx0 + self.tile_size
                    ty1 = ty0 + self.tile_size

                    # Closest point on tile rect to player's center
                    closest_x = min(max(px, tx0), tx1)
                    closest_y = min(max(py, ty0), ty1)

                    dx = px - closest_x
                    dy = py - closest_y
                    if dx * dx + dy * dy < min_dist_sq:
                        return False

        return True

    # --- Multi-tile (N×N) monster footprint helpers ---
    # A monster of size N is an N-tile-square box in *pixel* space. Its position
    # monster['x']/['y'] is the center of the box's top-left tile and moves
    # smoothly, so the box is generally not aligned to the tile grid: it can
    # straddle up to (N+1)x(N+1) tiles. monster['row']/['col'] is just the tile
    # containing that anchor point. Collision and occupancy therefore work from
    # the box's real tile span, otherwise a monster laps into neighbouring walls
    # and monsters whenever it sits near a tile edge.
    # Tolerance (in tiles) when deciding which tiles a monster's box overlaps.
    # Small enough to be sub-pixel at any sane tile size, large enough to absorb
    # the float drift that smooth movement accumulates.
    _TILE_SPAN_EPSILON = 1e-4

    def _monster_size(self, monster) -> int:
        """Side length N of a monster's N×N footprint (>= 1)."""
        try:
            return max(1, int(monster.get('type', {}).get('size', 1)))
        except Exception:
            return 1

    def _monster_tile_span(self, px, py, size):
        """Tile range (r0, c0, r1, c1) overlapped by a size×size pixel box whose
        top-left tile is centered at (px, py).

        A box edge landing exactly on a tile boundary only *touches* the next
        tile, so an aligned box spans exactly N tiles - matching the player's
        "touching is allowed, overlapping is not" collision convention.

        Edges are compared with a sub-pixel tolerance because accumulated float
        error leaves a "centered" monster a few 1e-8 of a tile off. Without it a
        size-N monster reads as N+1 tiles wide and can never fit through a gap
        exactly N tiles across.
        """
        ts = self.tile_size
        eps = self._TILE_SPAN_EPSILON
        left = (px - 0.5 * ts) / ts
        top = (py - 0.5 * ts) / ts
        right = left + size
        bottom = top + size
        c0 = int(floor(left + eps))
        r0 = int(floor(top + eps))
        c1 = int(ceil(right - eps)) - 1
        r1 = int(ceil(bottom - eps)) - 1
        return r0, c0, max(r0, r1), max(c0, c1)

    def _monster_span(self, monster):
        """Tile range (r0, c0, r1, c1) the monster currently covers."""
        size = self._monster_size(monster)
        px = monster.get('x')
        py = monster.get('y')
        if px is None or py is None:
            # No pixel position yet (e.g. mid-spawn): fall back to the tile anchor.
            mr = monster.get('row')
            mc = monster.get('col')
            if mr is None or mc is None:
                return None
            return mr, mc, mr + size - 1, mc + size - 1
        return self._monster_tile_span(px, py, size)

    def _monster_box(self, px, py, size):
        """Pixel rect (left, top, right, bottom) of a size×size box anchored so
        its top-left tile is centered at (px, py)."""
        ts = self.tile_size
        left = px - 0.5 * ts
        top = py - 0.5 * ts
        return left, top, left + size * ts, top + size * ts

    def _current_monster_box(self, monster):
        """Pixel rect the monster currently occupies, or None if unpositioned."""
        px = monster.get('x')
        py = monster.get('y')
        if px is None or py is None:
            return None
        return self._monster_box(px, py, self._monster_size(monster))

    def _box_blocked_by_monster(self, px, py, size, monster):
        """True if this monster's box at (px, py) would overlap another monster.

        Monster-vs-monster uses an exact rect test rather than the tile index.
        Tile-resolution occupancy is far too coarse here: an off-grid 1x1 monster
        covers a 2x2 tile block, which would shove others a whole tile further away
        than their sprites actually need and can wedge two monsters permanently.
        The tile index is still used as a broad phase to find candidates cheaply.

        Monsters already overlapping (from a spawn, knockback, or a resize) are
        allowed to move as long as they are separating, so they can never lock up.
        """
        occ = self._dynamic_occupancy
        eps = self._TILE_SPAN_EPSILON * self.tile_size
        left, top, right, bottom = self._monster_box(px, py, size)
        cur = self._current_monster_box(monster)
        # Broad phase: only monsters registered on the tiles the box touches.
        r0, c0, r1, c1 = self._monster_tile_span(px, py, size)
        seen = set()
        candidates = []
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                for other in occ.get((r, c), ()):
                    key = id(other)
                    if other is monster or key in seen:
                        continue
                    seen.add(key)
                    candidates.append(other)

        for other in candidates:
            ob = self._current_monster_box(other)
            if ob is None:
                continue
            # Narrow phase: exact rect overlap (touching edges is fine).
            if not (left < ob[2] - eps and right > ob[0] + eps
                    and top < ob[3] - eps and bottom > ob[1] + eps):
                continue
            # Already interpenetrating? Permit the move if it separates them,
            # otherwise a stuck pair would block each other forever.
            if cur is not None and (cur[0] < ob[2] - eps and cur[2] > ob[0] + eps
                                    and cur[1] < ob[3] - eps and cur[3] > ob[1] + eps):
                o_cx, o_cy = (ob[0] + ob[2]) * 0.5, (ob[1] + ob[3]) * 0.5
                cur_d = abs((cur[0] + cur[2]) * 0.5 - o_cx) + abs((cur[1] + cur[3]) * 0.5 - o_cy)
                new_d = abs((left + right) * 0.5 - o_cx) + abs((top + bottom) * 0.5 - o_cy)
                if new_d > cur_d:
                    continue  # separating - allow it
            return True
        return False

    def _monster_footprint(self, monster):
        """Yield every (row, col) tile the monster's box covers."""
        span = self._monster_span(monster)
        if span is None:
            return
        r0, c0, r1, c1 = span
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                yield (r, c)

    def _monster_occupies(self, monster, r, c) -> bool:
        """True if tile (r, c) is covered by the monster's box."""
        span = self._monster_span(monster)
        if span is None:
            return False
        r0, c0, r1, c1 = span
        return r0 <= r <= r1 and c0 <= c <= c1

    def _monster_center(self, monster):
        """Pixel center of the whole footprint (offset from the top-left tile
        center by (N-1)/2 tiles)."""
        off = (self._monster_size(monster) - 1) * 0.5 * self.tile_size
        mx = monster.get('x', (monster.get('col', 0) + 0.5) * self.tile_size)
        my = monster.get('y', (monster.get('row', 0) + 0.5) * self.tile_size)
        return (mx + off, my + off)

    def _footprint_enterable(self, top_r, top_c, size, monster=None) -> bool:
        """True if every tile of the N×N block anchored at (top_r, top_c) is
        enterable by *monster* (in-bounds, walkable, clear of player/monsters)."""
        if top_r < 0 or top_c < 0 or top_r + size > self.height or top_c + size > self.width:
            return False
        for i in range(size):
            for j in range(size):
                if not self._is_tile_enterable_by_monster(top_r + i, top_c + j, monster):
                    return False
        return True

    # --- Pathfinding acceleration ---
    # `is_walkable` scans every monster and object, which is far too slow to call
    # from inside a BFS once there are many monsters. Pathfinding instead uses a
    # snapshot: terrain is cached per map, and occupancy is indexed once per frame,
    # making each lookup O(1). Actual movement is still validated by the exact
    # `_can_move_monster_to`, so this only affects route planning.
    def _rebuild_static_blocked(self):
        """Cache terrain that monsters can never enter for the current map."""
        passable = (DungeonSqr.FLOOR, DungeonSqr.DOOR, DungeonSqr.EXIT)
        grid = [
            [self.dungeon[r][c].tile_type not in passable for c in range(self.width)]
            for r in range(self.height)
        ]
        self._static_blocked = grid
        return grid

    def _begin_monster_frame(self):
        """Refresh the per-frame pathfinding snapshot (terrain + occupancy)."""
        static = self._static_blocked
        if (static is None or len(static) != self.height
                or (self.height and len(static[0]) != self.width)):
            self._rebuild_static_blocked()
        # Monsters and objects are indexed separately: objects are true one-tile
        # blockers, while monsters need an exact box test (see _box_blocked_by_monster).
        # Each tile maps to a *list*, because neighbouring monster boxes legitimately
        # share tile coverage once they sit off-grid; a single slot would hide one of
        # them from the broad phase and let boxes interpenetrate.
        occ = {}
        for m in self.monsters:
            tiles = tuple(self._monster_footprint(m))
            for t in tiles:
                occ.setdefault(t, []).append(m)
            m['_occ_tiles'] = tiles
        self._dynamic_occupancy = occ
        self._object_tiles = {(o['row'], o['col']) for o in self.objects}
        self._pathfind_budget = self._PATHFIND_BUDGET_PER_FRAME

    def _occupancy_register(self, monster):
        """Re-index a monster in the occupancy snapshot after it moved.

        Clears exactly the tiles it was last registered under (tracked on the
        monster, since a moving box's tile span changes as it drifts off-grid)
        and re-adds its current ones. Keeping the index exact - rather than only
        rebuilding once per frame - lets collision checks read it directly, so
        monsters that move earlier in a frame still block those that move later.
        """
        occ = self._dynamic_occupancy
        for t in monster.get('_occ_tiles', ()):
            bucket = occ.get(t)
            if not bucket:
                continue
            for i, m in enumerate(bucket):
                if m is monster:
                    bucket.pop(i)
                    break
            if not bucket:
                del occ[t]
        tiles = tuple(self._monster_footprint(monster))
        for t in tiles:
            occ.setdefault(t, []).append(monster)
        monster['_occ_tiles'] = tiles

    def _footprint_open_fast(self, top_r, top_c, size, monster=None) -> bool:
        """Snapshot-based version of _footprint_enterable used by pathfinding."""
        if top_r < 0 or top_c < 0 or top_r + size > self.height or top_c + size > self.width:
            return False
        static = self._static_blocked or self._rebuild_static_blocked()
        occ = self._dynamic_occupancy
        object_tiles = self._object_tiles
        for i in range(size):
            r = top_r + i
            static_row = static[r]
            for j in range(size):
                c = top_c + j
                if static_row[c] or (r, c) in object_tiles:
                    return False
                for blocker in occ.get((r, c), ()):
                    if blocker is not monster:
                        return False
        return True

    def _footprint_reaches_player(self, top_r, top_c, size) -> bool:
        """True if the player's tile is inside or orthogonally adjacent to the
        footprint (i.e. the monster is in melee range)."""
        pr, pc = self.player_row, self.player_col
        for i in range(size):
            for j in range(size):
                r, c = top_r + i, top_c + j
                if (r, c) == (pr, pc) or abs(r - pr) + abs(c - pc) == 1:
                    return True
        return False

    def _footprint_spawnable(self, top_r, top_c, size) -> bool:
        """True if an N×N block anchored at (top_r, top_c) is a valid spawn
        location: fully in-bounds, walkable, and clear of the player, exit,
        central structure, and already-placed monsters/objects."""
        for i in range(size):
            for j in range(size):
                r, c = top_r + i, top_c + j
                if r < 0 or c < 0 or r >= self.height or c >= self.width:
                    return False
                if not self.is_walkable(r, c):
                    return False
                if (r, c) == (self.player_row, self.player_col):
                    return False
                if self.exit_pos is not None and (r, c) == self.exit_pos:
                    return False
                if self._in_structure(r, c):
                    return False
        return True

    def _tile_overlaps_player(self, r, c) -> bool:
        """Return True if the tile at (r,c) intersects the player's hitbox."""
        if r < 0 or c < 0 or r >= self.height or c >= self.width:
            return False
        tx0 = c * self.tile_size
        ty0 = r * self.tile_size
        tx1 = tx0 + self.tile_size
        ty1 = ty0 + self.tile_size

        # Closest point on tile rect to player's center
        closest_x = min(max(self.player_x, tx0), tx1)
        closest_y = min(max(self.player_y, ty0), ty1)

        dx = self.player_x - closest_x
        dy = self.player_y - closest_y
        return (dx * dx + dy * dy) < (self.player_radius * self.player_radius)

    def _is_tile_enterable_by_monster(self, r, c, monster=None) -> bool:
        """Return True if a monster may occupy tile (r,c).

        This enforces: in-bounds, walkable tile (respecting other monsters),
        and not overlapping the player's hitbox.
        """
        if r < 0 or c < 0 or r >= self.height or c >= self.width:
            return False
        # Block tiles that overlap the player's hitbox so monsters cannot move into it
        if self._tile_overlaps_player(r, c):
            return False

        # Terrain: the cached grid marks walls and the base structure's door (which
        # is walkable for the player only) as impassable to monsters.
        static = self._static_blocked or self._rebuild_static_blocked()
        if static[r][c]:
            return False

        # Occupancy: an object, or another monster's footprint, already covers it.
        # Read from the maintained index rather than scanning every entity.
        if (r, c) in self._object_tiles:
            return False
        for blocker in self._dynamic_occupancy.get((r, c), ()):
            if blocker is not monster:
                return False

        return True

    def _can_move_monster_to(self, px, py, monster, radius=None):
        """Check if *monster* can place its top-left tile center at (px, py).

        Every tile the monster's pixel box would overlap must be enterable - not
        just the tile under its anchor point. Without this a monster sitting near
        a tile edge visually laps into the neighbouring wall or monster.
        """
        size = self._monster_size(monster)
        r0, c0, r1, c1 = self._monster_tile_span(px, py, size)
        if r0 < 0 or c0 < 0 or r1 >= self.height or c1 >= self.width:
            return False
        # Terrain, objects and the player are genuine tile-resolution blockers.
        static = self._static_blocked or self._rebuild_static_blocked()
        object_tiles = self._object_tiles
        for r in range(r0, r1 + 1):
            static_row = static[r]
            for c in range(c0, c1 + 1):
                if static_row[c] or (r, c) in object_tiles:
                    return False
                if self._tile_overlaps_player(r, c):
                    return False
        # Other monsters are compared box-to-box so they can stand side by side.
        return not self._box_blocked_by_monster(px, py, size, monster)

    # Cap on BFS nodes explored per monster per frame, to bound pathfinding cost
    # when many monsters are alerted (or the player is far away behind walls).
    _PATHFIND_MAX_NODES = 1500
    # Paths are reused for a short while instead of being recomputed every frame.
    # A monster whose route is blocked backs off much harder, since re-running a
    # search that just failed is the most expensive thing a monster can do.
    _REPATH_INTERVAL = 0.30       # seconds between recomputes while chasing
    _REPATH_FAIL_INTERVAL = 1.50  # seconds before retrying an unreachable target
    # Ceiling on path searches per frame. Without it, a crowd that all aggros on
    # the same frame would search at once and cause a visible hitch; monsters over
    # budget keep their previous route and are served on a following frame.
    _PATHFIND_BUDGET_PER_FRAME = 12

    # --- Runtime spawning (see update_spawning) ---
    # Gameplay seconds between spawn ticks. Every eligible type is evaluated on each
    # tick; a type's own 'spawn_interval' decides how often it may actually spawn.
    _SPAWN_TICK_INTERVAL = 4.0
    # Side length in tiles of a spawn "chunk". Chunk index is (row // N, col // N).
    _SPAWN_CHUNK_SIZE = 10
    # Chunks within this Chebyshev chunk distance of the player's own chunk never
    # spawn, so nothing ever materialises in view. The nearest eligible anchor is a
    # chunk offset of 2 away, i.e. at least 11 tiles - which clears the fixed 20x12
    # viewport (half-extents 10 and 6). Raising init_view_w past 22 would break that
    # invariant and this would have to go to 2.
    _SPAWN_EXCLUSION_CHUNK_RADIUS = 1
    # Ceiling on candidate anchors tested per spawn attempt. Only reached when nothing
    # can fit anywhere; an open map almost always succeeds on the first candidate. A
    # full sweep of a jammed 150x80 map measures ~3ms, this caps it at ~0.1ms. Giving up
    # early is indistinguishable from any other failed attempt: the type simply retries
    # on the next tick, and a false "nowhere to spawn" needs a map >98% blocked before
    # it is even likely.
    _SPAWN_MAX_LOCATION_TESTS = 400
    # Fallbacks for a monster type whose 'levels' list is empty ("appears everywhere").
    # A real cap matters here: an uncapped type under a runtime spawner would fill the
    # map forever.
    _SPAWN_DEFAULT_INTERVAL = 30.0
    _SPAWN_DEFAULT_CHANCE = 1.0
    _SPAWN_DEFAULT_MAX_COUNT = 10

    def _find_monster_next_step(self, monster):
        """Return the next top-left tile a monster should step toward to reach the
        player, or None to approach directly.

        The search runs in "top-left tile" space: from each candidate position the
        monster's full N×N footprint must be enterable, so every leading edge of a
        multi-tile monster is checked before it advances. The goal is any position
        whose footprint is adjacent to (or contains) the player; once there the
        monster approaches directly (returns None) so it presses right up to the
        player rather than stopping a tile short.
        """
        size = self._monster_size(monster)
        start_r = monster.get('row', int(monster.get('y', 0) / self.tile_size))
        start_c = monster.get('col', int(monster.get('x', 0) / self.tile_size))

        # Already in melee range: approach directly instead of pathfinding.
        if self._footprint_reaches_player(start_r, start_c, size):
            return None

        queue = deque()
        queue.append((start_r, start_c))
        came_from = {(start_r, start_c): None}  # type: dict[tuple, tuple | None]
        goal = None
        explored = 0
        while queue:
            r, c = queue.popleft()
            if self._footprint_reaches_player(r, c, size):
                goal = (r, c)
                break
            explored += 1
            if explored > self._PATHFIND_MAX_NODES:
                return None  # give up; fall back to direct movement
            for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                nr, nc = r + dr, c + dc
                if (nr, nc) in came_from:
                    continue
                # Every tile of the footprint at the new anchor must be open.
                # Uses the per-frame snapshot; movement is validated exactly later.
                if not self._footprint_open_fast(nr, nc, size, monster):
                    continue
                came_from[(nr, nc)] = (r, c)
                queue.append((nr, nc))

        if goal is None:
            return None

        # Walk the parent chain back to the first step out of the start tile.
        current = goal
        while True:
            parent = came_from[current]
            if parent is None or parent == (start_r, start_c):
                break
            current = parent
        return current

    def reveal_current_area(self):
        # Reveal the entire room when inside one; otherwise reveal a small radius (corridor)
        current_room = None
        for room in self.rooms:
            if (self.player_row >= room.row and self.player_row < room.row + room.height and
                self.player_col >= room.col and self.player_col < room.col + room.width):
                current_room = room
                break

        if current_room is not None:
            # Reveal the room AND a one-tile wall border around it so doors are visible
            r0 = max(0, current_room.row - 1)
            c0 = max(0, current_room.col - 1)
            r1 = min(self.height, current_room.row + current_room.height + 1)
            c1 = min(self.width, current_room.col + current_room.width + 1)
            for r in range(r0, r1):
                for c in range(c0, c1):
                    self.explored[r][c] = True
        else:
            # Use larger radius for openspace maps, smaller for corridors
            radius = 8 if self.uses_openspace else 2
            rr = self.player_row
            cc = self.player_col
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    r = rr + dr
                    c = cc + dc
                    if 0 <= r < self.height and 0 <= c < self.width:
                        if dr*dr + dc*dc <= radius*radius:
                            self.explored[r][c] = True

    def update_monsters(self, delta_time):
        """Update monsters: alert checking and movement towards player when alerted."""
        if not self.monsters:
            return

        # Index terrain/occupancy once for the whole frame so pathfinding lookups
        # are O(1) instead of scanning every monster and object per tile.
        self._begin_monster_frame()

        for monster in list(self.monsters):
            mt = monster.get('type', {})
            # Ensure monster has pixel position
            if 'x' not in monster or 'y' not in monster:
                monster['x'] = (monster.get('col', 0) + 0.5) * self.tile_size
                monster['y'] = (monster.get('row', 0) + 0.5) * self.tile_size

            # Aggro check (distance in tiles), measured from the footprint center
            # so large monsters aggro consistently regardless of size.
            center_x, center_y = self._monster_center(monster)
            dx_tiles = (center_x - self.player_x) / self.tile_size
            dy_tiles = (center_y - self.player_y) / self.tile_size
            dist_tiles = sqrt(dx_tiles * dx_tiles + dy_tiles * dy_tiles)
            aggro = max(0.0, float(mt.get('aggro_distance', 0)))
            aggro_time = max(0.0, float(mt.get('aggro_time', 0)))
            damage_aggro_time = max(0.0, float(mt.get('damage_aggro_time', 0)))

            monster.setdefault('aggro_timer', 0.0)
            monster.setdefault('damage_aggro_timer', 0.0)

            within_aggro_distance = dist_tiles <= aggro if aggro > 0 else False
            if within_aggro_distance:
                monster['aggro_timer'] = aggro_time

            monster['damage_aggro_timer'] = max(0.0, monster['damage_aggro_timer'] - delta_time)
            if not within_aggro_distance:
                monster['aggro_timer'] = max(0.0, monster['aggro_timer'] - delta_time)

            alerted = within_aggro_distance or monster['aggro_timer'] > 0.0 or monster['damage_aggro_timer'] > 0.0
            if alerted and not monster.get('alerted'):
                sounds.play(sounds.monster_aggro_sound(mt.get('name')))
            monster['alerted'] = alerted

            if monster.get('_winding_up'):
                # Committed to an attack: stand still, and start no other,
                # until it goes off (see update_attacks).
                continue

            if alerted:
                # Attack before moving, so even a monster that cannot move fights.
                self._monster_try_attack(monster, mt, delta_time)
                if monster.get('alerted') is False:
                    # The attack killed the player, who respawned and dropped
                    # every monster's aggro; don't chase this frame.
                    continue

                # Movement towards player in pixels/sec
                # Movement towards player in pixels/sec
                speed_tiles = float(mt.get('movement_speed', 0))
                if speed_tiles <= 0:
                    continue
                speed_px = speed_tiles * self.tile_size

                # Reuse the cached route for a short interval rather than running a
                # fresh search every frame. The interval is jittered per monster so
                # a crowd doesn't all recompute on the same frame, and a failed
                # search (player unreachable) backs off for much longer.
                # The timer alone gates recomputation: a failed search caches None
                # and must still honour its backoff, otherwise unreachable monsters
                # would re-run the most expensive search every single frame.
                monster['_repath_timer'] = monster.get('_repath_timer', 0.0) - delta_time
                if monster['_repath_timer'] <= 0.0 and self._pathfind_budget > 0:
                    self._pathfind_budget -= 1
                    monster['_next_step'] = self._find_monster_next_step(monster)
                    base = (self._REPATH_INTERVAL if monster['_next_step'] is not None
                            else self._REPATH_FAIL_INTERVAL)
                    monster['_repath_timer'] = base * (0.75 + random() * 0.5)
                next_step = monster.get('_next_step')

                if next_step is not None:
                    # BFS works in top-left-tile space, so steer the top-left tile
                    # center (monster['x'/'y']) toward the next path tile center.
                    target_r, target_c = next_step
                    target_x = (target_c + 0.5) * self.tile_size
                    target_y = (target_r + 0.5) * self.tile_size
                else:
                    # Direct approach: drive the footprint center at the player, so
                    # the top-left tile aims (N-1)/2 tiles up-left of the player.
                    off = (self._monster_size(monster) - 1) * 0.5 * self.tile_size
                    target_x = self.player_x - off
                    target_y = self.player_y - off

                dx = target_x - monster['x']
                dy = target_y - monster['y']
                dist = sqrt(dx * dx + dy * dy)
                if dist == 0:
                    continue
                dir_x = dx / dist
                dir_y = dy / dist
                move_x = dir_x * speed_px * delta_time
                move_y = dir_y * speed_px * delta_time

                # Don't overshoot the target tile center.
                if abs(move_x) > abs(target_x - monster['x']):
                    move_x = target_x - monster['x']
                if abs(move_y) > abs(target_y - monster['y']):
                    move_y = target_y - monster['y']

                new_x = monster['x'] + move_x
                new_y = monster['y'] + move_y
                can_move_diag = self._can_move_monster_to(new_x, new_y, monster)
                if can_move_diag:
                    monster['x'] = new_x
                    monster['y'] = new_y
                else:
                    can_move_x = self._can_move_monster_to(monster['x'] + move_x, monster['y'], monster)
                    can_move_y = self._can_move_monster_to(monster['x'], monster['y'] + move_y, monster)
                    if can_move_x:
                        monster['x'] += move_x
                    elif can_move_y:
                        monster['y'] += move_y

                # Update integer tile coords, keeping the occupancy index in sync
                monster['col'] = int(monster['x'] / self.tile_size)
                monster['row'] = int(monster['y'] / self.tile_size)
                self._occupancy_register(monster)

                # Arrived at the queued step: expire the timer so the next frame
                # plans the following one instead of idling until it runs out.
                if next_step is not None and (monster['row'], monster['col']) == next_step:
                    monster['_repath_timer'] = 0.0

    def apply_level(self, index: int) -> None:
        """Apply level settings by index from self.levels."""
        if not self.levels:
            # defaults; glyphs are tileset indices
            level = {
                'name': 'default',
                'floor_glyph': TERRAIN_DIRT,
                'wall_glyph': TERRAIN_STONE,
                'fog_glyph': ord(' '),
                'floor_bg': COLOR_FLOOR_BG,
                'wall_bg': COLOR_WALL_BG,
                'fog_bg': COLOR_FOG_BG,
                'floor_fg': COLOR_FLOOR_FG,
                'wall_fg': COLOR_WALL_FG,
                'fog_fg': COLOR_FOG_FG,
                'openspace': False,
            }
        else:
            level = self.levels[index % len(self.levels)]

        # allow glyphs to be stored as either codepoints (int) or chars
        self.floor_glyph = level.get('floor_glyph', TERRAIN_DIRT)
        self.wall_glyph = level.get('wall_glyph', TERRAIN_STONE)
        self.fog_glyph = level.get('fog_glyph', ord(' '))
        self.exit_glyph = level.get('exit_glyph', EXIT_GLYPH_INDEX)
        # convert ints to characters for internal comparisons
        if isinstance(self.floor_glyph, int):
            self.floor_glyph = chr(self.floor_glyph)
        if isinstance(self.wall_glyph, int):
            self.wall_glyph = chr(self.wall_glyph)
        if isinstance(self.fog_glyph, int):
            self.fog_glyph = chr(self.fog_glyph)
        if isinstance(self.exit_glyph, int):
            self.exit_glyph = chr(self.exit_glyph)
        self.color_floor_bg = level.get('floor_bg', COLOR_FLOOR_BG)
        self.color_wall_bg = level.get('wall_bg', COLOR_WALL_BG)
        self.color_fog_bg = level.get('fog_bg', COLOR_FOG_BG)
        self.color_floor_fg = level.get('floor_fg', COLOR_FLOOR_FG)
        self.color_wall_fg = level.get('wall_fg', COLOR_WALL_FG)
        self.color_fog_fg = level.get('fog_fg', COLOR_FOG_FG)
        self.uses_openspace = level.get('openspace', False)
        self.level_structures = level.get('structures', [])
        self.current_level_index = index % (len(self.levels) or 1)

    def advance_level(self) -> None:
        """Advance to the next level and regenerate the map."""
        if not self.levels:
            self.generate_map()
            return
        self.go_to_level(self.current_level_index + 1)

    def go_to_level(self, index: int) -> None:
        """Switch to the level at *index* and regenerate the map."""
        if not self.levels:
            self.generate_map()
            return
        self.apply_level(index % len(self.levels))
        # Restore health and stamina on level change
        self.health = self.max_health
        self.stamina = self.max_stamina
        self.stamina_regen_timer = 0.0
        self.health_regen_timer = 0.0
        self.generate_map()

    def player_on_exit(self) -> bool:
        """True if the player is currently standing on an exit tile."""
        try:
            return self.dungeon[self.player_row][self.player_col].tile_type == DungeonSqr.EXIT
        except Exception:
            return False

    def get_current_level_name(self) -> str:
        """Get the name of the current level."""
        if self.levels and 0 <= self.current_level_index < len(self.levels):
            return self.levels[self.current_level_index].get('name', 'Unknown')
        return 'Unknown'

    def place_exit(self):
        """Place an exit tile in the centre of the starting room.

        The previous implementation picked a random room (avoiding the one the
        player was standing in if possible).  The new behaviour fixes the
        exit in the first room carved when the map was generated.  This keeps
        the exit near the player’s spawn point and makes the level layout more
        predictable for testing and early exploration.

        If for some reason the very centre isn’t a floor tile we fall back to
        the first walkable tile we can find within the starting room.  We also
        try not to place the exit directly on the player; if the centre happens
        to coincide with the player position we search for another suitable
        floor tile in that room.
        """
        # A structure with an Exit tile (e.g. the Base) has already placed it.
        if self.exit_pos is not None:
            return

        if not self.rooms:
            self.exit_pos = None
            return

        # Always use the first room (spawn point) as the exit room.
        room = self.rooms[0]

        # target the centre of that room
        er = room.row + room.height // 2
        ec = room.col + room.width // 2

        # if centre isn’t a floor or it’s where the player currently sits,
        # search the room for any other floor tile that isn’t the player.
        if (self.dungeon[er][ec].get_ch() != self.floor_glyph or
                (er, ec) == (self.player_row, self.player_col)):
            placed = False
            for r in range(room.row, room.row + room.height):
                for c in range(room.col, room.col + room.width):
                    if (self.dungeon[r][c].get_ch() == self.floor_glyph and
                            (r, c) != (self.player_row, self.player_col)):
                        er, ec = r, c
                        placed = True
                        break
                if placed:
                    break

        # finally set the exit glyph (fallbacks handled above)
        try:
            self.dungeon[er][ec] = DungeonSqr(self.exit_glyph, DungeonSqr.EXIT)
            self.exit_pos = (er, ec)
        except Exception:
            self.exit_pos = None

    def _monster_types_for_level(self, level_name=None):
        """Monster types eligible for a level, each paired with its level entry.

        Entries in a monster's `levels` list are dicts of {'name', 'max_count',
        'spawn_interval', 'spawn_chance'}. The whole entry is returned rather than just
        the cap because the spawn timing keys live on the entry, not on the type - a
        monster can be common in one biome and rare in another.

        An empty `levels` list means the monster appears on every level, in which case a
        synthetic entry built from the spawner defaults stands in. A real cap matters
        there: an uncapped type under a runtime spawner would fill the map forever.
        """
        if level_name is None:
            level_name = self.get_current_level_name()
        available = []  # list of (monster_type, level_entry)
        for mt in MONSTER_TYPES:
            entries = mt.get('levels') or []
            if not entries:
                available.append((mt, {
                    'name': level_name,
                    'max_count': self._SPAWN_DEFAULT_MAX_COUNT,
                    'spawn_interval': self._SPAWN_DEFAULT_INTERVAL,
                    'spawn_chance': self._SPAWN_DEFAULT_CHANCE,
                }))
                continue
            for entry in entries:
                if entry.get('name') == level_name:
                    available.append((mt, entry))
                    break
        return available

    def _build_spawn_chunks(self):
        """Index every tile a monster could ever be anchored on, bucketed by chunk.

        Only terrain-static facts are baked in - passable tile type, not the exit tile,
        not the central base structure - because all three are fixed for the lifetime of
        a map. Objects, monsters and the player are destructible or mobile, so those are
        re-tested on every spawn attempt instead.

        Passability is read from the pathfinding cache rather than `is_walkable`, which
        accepts BASE_DOOR: the base door is walkable for the player but not for monsters.
        """
        size = self._SPAWN_CHUNK_SIZE
        static = self._static_blocked
        if (static is None or len(static) != self.height
                or (self.height and len(static[0]) != self.width)):
            static = self._rebuild_static_blocked()
        exit_pos = self.exit_pos
        chunks = {}
        for r in range(self.height):
            blocked_row = static[r]
            chunk_r = r // size
            for c in range(self.width):
                if blocked_row[c]:
                    continue
                if exit_pos is not None and (r, c) == exit_pos:
                    continue
                if self._in_structure(r, c):
                    continue
                chunks.setdefault((chunk_r, c // size), []).append((r, c))
        self._spawn_chunk_tiles = chunks
        return chunks

    def _eligible_spawn_chunks(self):
        """Chunk keys that may host a spawn right now: every chunk holding spawnable
        terrain except the player's own chunk and its eight neighbours.

        Recomputed every tick so the exclusion ring follows the player around the map.
        """
        chunks = self._spawn_chunk_tiles
        if chunks is None:
            chunks = self._build_spawn_chunks()
        size = self._SPAWN_CHUNK_SIZE
        pr = self.player_row // size
        pc = self.player_col // size
        radius = self._SPAWN_EXCLUSION_CHUNK_RADIUS
        return [key for key in chunks
                if abs(key[0] - pr) > radius or abs(key[1] - pc) > radius]

    def _footprint_spawnable_fast(self, top_r, top_c, size) -> bool:
        """Snapshot-based equivalent of `_footprint_spawnable`.

        Same acceptance rule - in bounds, passable terrain, clear of objects, monsters,
        the exit and the base structure - but reads the O(1) occupancy index instead of
        `is_walkable`'s linear scan over every monster and object, so it is safe to call
        hundreds of times inside a single spawn search.

        The exit and structure tests are repeated per footprint tile because the chunk
        cache only filters the *anchor*: a 4x4 monster anchored on a legal tile can still
        overlap either. A 1x1 monster needs no such re-check.
        """
        if not self._footprint_open_fast(top_r, top_c, size):
            return False
        if size == 1:
            return True  # the anchor itself was already filtered by _build_spawn_chunks
        for i in range(size):
            for j in range(size):
                r, c = top_r + i, top_c + j
                if self.exit_pos is not None and (r, c) == self.exit_pos:
                    return False
                if self._in_structure(r, c):
                    return False
        return True

    def _find_spawn_location(self, monster_type, chunks):
        """Pick a legal anchor for *monster_type*, or None if there is nowhere to put it.

        Chunks are visited from a random offset and each chunk's tiles likewise, so the
        first legal anchor found is an effectively random one without enumerating every
        option - on an open map the first candidate almost always wins. The cyclic scan
        mirrors the anchor search the old place_monsters used, and avoids copying a
        hundred-element list per chunk just to shuffle it.

        Returning None is a normal outcome, not an error: the caller treats it as a
        failed attempt and retries on the next tick.
        """
        if not chunks:
            return None
        size = max(1, int(monster_type.get('size', 1)))
        all_tiles = self._spawn_chunk_tiles
        if all_tiles is None:
            all_tiles = self._build_spawn_chunks()
        tested = 0
        chunk_start = randrange(len(chunks))
        for k in range(len(chunks)):
            tiles = all_tiles.get(chunks[(chunk_start + k) % len(chunks)])
            if not tiles:
                continue
            tile_start = randrange(len(tiles))
            for n in range(len(tiles)):
                r, c = tiles[(tile_start + n) % len(tiles)]
                if self._footprint_spawnable_fast(r, c, size):
                    return (r, c)
                tested += 1
                if tested >= self._SPAWN_MAX_LOCATION_TESTS:
                    return None  # treat as "nowhere to spawn"; retry next tick
        return None

    def _spawn_monster(self, monster_type, row, col):
        """Create one live monster anchored at (row, col) and return it."""
        monster = {
            'type': monster_type,
            'row': row,
            'col': col,
            'health': monster_type['health'],
            # Pixel center of the top-left footprint tile (smooth movement).
            'x': (col + 0.5) * self.tile_size,
            'y': (row + 0.5) * self.tile_size,
            'alerted': False,
            'aggro_timer': 0.0,
            'damage_aggro_timer': 0.0,
            # Stagger first path searches so a mass aggro spreads its cost over several
            # frames instead of spiking on one.
            '_repath_timer': random() * self._REPATH_INTERVAL,
            '_next_step': None,
        }
        self.monsters.append(monster)
        # Index it immediately: later attempts on this same tick, and every collision
        # check until the next _begin_monster_frame, read this snapshot rather than the
        # monsters list, so an unregistered monster would be invisible to both.
        self._occupancy_register(monster)
        return monster

    def update_spawning(self, delta_time):
        """Run the real-time monster spawner.

        Called every frame; does real work once every `_SPAWN_TICK_INTERVAL` seconds of
        gameplay time. On each tick every monster type eligible for the current level
        gets one independent attempt, gated in order by its global `spawn_interval`, the
        `respawns` flag, the live `max_count`, a `spawn_chance` roll, and finally the
        search for a legal anchor outside the 3x3 chunk ring around the player.

        Only a successful spawn restarts a type's interval. A failed roll, a map already
        at its cap, or a map with nowhere to put the monster all leave the timer alone,
        so the type simply tries again on the next tick.
        """
        self._spawn_clock += delta_time
        self._spawn_tick_accumulator += delta_time
        if self._spawn_tick_accumulator < self._SPAWN_TICK_INTERVAL:
            return
        # Subtract rather than zero so the long-run cadence stays exact. Both render
        # loops clamp delta_time to 0.1s, so the overshoot can never be large enough to
        # have queued up a second tick.
        self._spawn_tick_accumulator -= self._SPAWN_TICK_INTERVAL

        available = self._monster_types_for_level()
        if not available:
            return

        # Refresh the terrain/occupancy snapshot. update_monsters returns early while
        # the map has no monsters, so without this the first searches on a new map would
        # read the *previous* map's index. Doing it here also keeps this method correct
        # regardless of whether or when update_monsters runs.
        self._begin_monster_frame()

        now = self._spawn_clock
        # One pass for every type's live count, rather than rescanning per type.
        counts = {}
        for m in self.monsters:
            name = m.get('type', {}).get('name')
            counts[name] = counts.get(name, 0) + 1

        chunks = None  # built only if some type gets as far as needing a location
        for mt, entry in available:
            name = mt.get('name')

            # 1. Interval. Absent from the dict means "never spawned here" => eligible,
            #    which is what makes a spawn_interval of 0 fire on the very first tick.
            last = self._spawn_last_time.get(name)
            interval = float(entry.get('spawn_interval', self._SPAWN_DEFAULT_INTERVAL))
            if last is not None and now - last < interval:
                if SPAWN_DEBUG:
                    print(f"[Spawn] t={now:6.1f} {name}: interval "
                          f"({now - last:.1f}/{interval:.1f}s)")
                continue

            max_count = entry.get('max_count', self._SPAWN_DEFAULT_MAX_COUNT)

            # 2. One-off types (bosses) are finished once they have been spawned
            #    max_count times on this map, even after the player kills them.
            if (max_count is not None and not mt.get('respawns', True)
                    and self._spawn_totals.get(name, 0) >= max_count):
                if SPAWN_DEBUG:
                    print(f"[Spawn] t={now:6.1f} {name}: respawns=False, already spawned")
                continue

            # 3. Live cap. Failing here does not reset the timer, so killing one lets a
            #    replacement arrive on the next tick.
            if max_count is not None and counts.get(name, 0) >= max_count:
                if SPAWN_DEBUG:
                    print(f"[Spawn] t={now:6.1f} {name}: cap ({counts.get(name, 0)}/{max_count})")
                continue

            # 4. Chance roll, deliberately *before* the location search. A spawn happens
            #    iff the roll passes and a location exists; conjunction commutes, the
            #    search is read-only, and both failure branches are indistinguishable to
            #    any caller - so testing the cheap one first is free.
            chance = float(entry.get('spawn_chance', self._SPAWN_DEFAULT_CHANCE))
            if not (random() < chance):
                if SPAWN_DEBUG:
                    print(f"[Spawn] t={now:6.1f} {name}: roll failed (p={chance})")
                continue

            # 5. Location.
            if chunks is None:
                chunks = self._eligible_spawn_chunks()
                if not chunks and not self._spawn_warned_no_chunks:
                    self._spawn_warned_no_chunks = True
                    print("[Spawn] No chunks lie outside the player's exclusion ring; "
                          f"nothing can spawn on a {self.width}x{self.height} map.")
            spot = self._find_spawn_location(mt, chunks)
            if spot is None:
                if SPAWN_DEBUG:
                    print(f"[Spawn] t={now:6.1f} {name}: no location")
                continue

            self._spawn_monster(mt, spot[0], spot[1])
            counts[name] = counts.get(name, 0) + 1
            self._spawn_totals[name] = self._spawn_totals.get(name, 0) + 1
            self._spawn_last_time[name] = now
            if SPAWN_DEBUG:
                pr = self.player_row // self._SPAWN_CHUNK_SIZE
                pc = self.player_col // self._SPAWN_CHUNK_SIZE
                chunk = (spot[0] // self._SPAWN_CHUNK_SIZE, spot[1] // self._SPAWN_CHUNK_SIZE)
                print(f"[Spawn] t={now:6.1f} {name} at {spot} chunk {chunk} "
                      f"player chunk {(pr, pc)} live={counts[name]}/{max_count}")

    def debug_force_spawn(self, type_name=None):
        """Immediately spawn one of each eligible type (or just *type_name*), ignoring
        intervals, caps and chance. Manual testing only; exercises the same machinery
        the real tick uses so it can't drift out of sync with it."""
        self._begin_monster_frame()
        chunks = self._eligible_spawn_chunks()
        spawned = []
        for mt, _entry in self._monster_types_for_level():
            if type_name is not None and mt.get('name') != type_name:
                continue
            spot = self._find_spawn_location(mt, chunks)
            if spot is not None:
                spawned.append(self._spawn_monster(mt, spot[0], spot[1]))
        return spawned

    def place_objects(self):
        """Place static objects on walkable floor tiles."""
        import random
        current_level_name = self.get_current_level_name()
        # Filter object types to those that list this level, capturing the
        # per-level 'spawn_count' alongside each one. Entries in an object's
        # `levels` list are dicts of {'name', 'spawn_count'}; an empty list means
        # the object appears on any level using its 'default_spawn_count'.
        available = []  # list of (object_type, spawn_count)
        for ot in OBJECT_TYPES:
            if 'tile_type' in ot:
                continue  # structure tile: only placed as part of a structure
            entries = ot.get('levels') or []
            if not entries:
                available.append((ot, ot.get('default_spawn_count', 0)))
                continue
            for entry in entries:
                if entry.get('name') == current_level_name:
                    available.append((ot, entry.get('spawn_count', 0)))
                    break
        if not available:
            return

        walkable = [
            (r, c)
            for r in range(self.height)
            for c in range(self.width)
            if self.is_walkable(r, c)
            and (r, c) != (self.player_row, self.player_col)
            and (self.exit_pos is None or (r, c) != self.exit_pos)
            and not self._in_structure(r, c)
        ]
        random.shuffle(walkable)

        pos_idx = 0
        for ot, spawn_count in available:
            count = min(spawn_count, len(walkable) - pos_idx)
            for _ in range(count):
                r, c = walkable[pos_idx]
                self.objects.append({
                    'type': ot,
                    'row': r,
                    'col': c,
                    'health': ot['health'],
                })
                pos_idx += 1

def render_with_tcod(dg: RLDungeonGenerator) -> None:
    # Provide detailed diagnostic instead of exiting so debugger / logs show why import failed
    info = (
        f"tcod is not installed or failed to import.\n"
        f"Python executable: {sys.executable}\n"
        f"sys.version: {sys.version}\n"
        f"sys.path: {sys.path}\n"
        f"Import traceback:\n{_tcod_import_error}\n"
    )
    print(info)
    raise ImportError(info)

    # Prefer a project-local bitmap tileset first
    tileset = None
    png_tileset_path = os.path.join(os.path.dirname(__file__), 'assets', 'tilesets', 'unicode_tileset.png')
    if os.path.exists(png_tileset_path):
        try:
            # Assumes CP437 16x16 grid tilesheet
            tileset = tcod.tileset.load_tilesheet(png_tileset_path, 16, 16, tcod.tileset.CHARMAP_CP437)
        except Exception:
            tileset = None

    # If PNG load failed, attempt to load a TrueType font from system Consolas
    if tileset is None:
        default_ttf_paths = [
            os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'consola.ttf'),
            os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'consolab.ttf'),
        ]

        for path in default_ttf_paths:
            if os.path.exists(path):
                try:
                    tileset = tcod.tileset.load_truetype_font(path, 16, tcod.tileset.CHARMAP_CP437)
                    break
                except Exception:
                    continue

    if tileset is None:
        print("Could not load a TrueType font from system. Falling back to ASCII output. Run with --ascii to skip this attempt.")
        dg.print_map()
        return

    # Choose pixel-render path only if numpy is available and tileset has a bitmap
    use_pixel_render = False
    if np is not None:
        # Tileset loaded from a PNG has .bitmap attribute in tcod; TrueType does not
        if hasattr(tileset, 'bitmap'):
            use_pixel_render = True

    # Viewport size (camera window). Smaller than full map = zoomed-in view.
    view_w = min(40, dg.width)
    view_h = min(25, dg.height)

    # If we can do pixel rendering, compute pixel viewport size
    pixel_view_w = view_w * dg.tile_size
    pixel_view_h = view_h * dg.tile_size

    console = tcod.console.Console(view_w, view_h, order="F")
    movement_key_map = {
        tcod.event.K_UP: (0.0, -1.0),
        tcod.event.K_w: (0.0, -1.0),
        tcod.event.K_KP_8: (0.0, -1.0),
        tcod.event.K_DOWN: (0.0, 1.0),
        tcod.event.K_s: (0.0, 1.0),
        tcod.event.K_KP_2: (0.0, 1.0),
        tcod.event.K_LEFT: (-1.0, 0.0),
        tcod.event.K_a: (-1.0, 0.0),
        tcod.event.K_KP_4: (-1.0, 0.0),
        tcod.event.K_RIGHT: (1.0, 0.0),
        tcod.event.K_d: (1.0, 0.0),
        tcod.event.K_KP_6: (1.0, 0.0),
    }
    # Track held directions for frame-based single-pixel movement
    held_directions = []
    shift_held = False

    with tcod.context.new(
        columns=view_w,
        rows=view_h,
        tileset=tileset,
        title="RLDungeonGenerator",
        vsync=True,
    ) as context:
        last_frame_time = time.time()

        # Pre-extract tile bitmaps if pixel rendering
        tile_bitmaps = None
        if use_pixel_render:
            # tileset.bitmap is a PIL.Image in newer tcod; convert to numpy array
            try:
                bmp = tileset.bitmap.convert('RGBA')
                tile_w = dg.tile_size
                tile_h = dg.tile_size
                cols = bmp.width // tile_w
                rows = bmp.height // tile_h
                tile_bitmaps = []
                for ty in range(rows):
                    for tx in range(cols):
                        box = (tx * tile_w, ty * tile_h, (tx + 1) * tile_w, (ty + 1) * tile_h)
                        tile = bmp.crop(box)
                        tile_bitmaps.append(np.array(tile))
            except Exception:
                use_pixel_render = False
                tile_bitmaps = None

        while True:
            current_time = time.time()
            delta_time = current_time - last_frame_time
            last_frame_time = current_time
            # Cap delta_time to prevent large jumps
            if delta_time > 0.1:
                delta_time = 0.1

            dg.update_movement(delta_time, (0.0, 0.0))
            # Runtime monster spawning: maps generate empty and are populated here.
            dg.update_spawning(delta_time)
            # Update monster AI/movement after player moves
            dg.update_monsters(delta_time)
            # Monster attacks only deal damage as update_attacks advances them.
            # This renderer doesn't draw them.
            dg.update_attacks(delta_time)
            # Frame-based held-key single-pixel movement: if any directions are held,
            # compute a signed dx/dy and nudge the player by 1 pixel this frame.
            if held_directions:
                sum_dx = sum(d[0] for d in held_directions)
                sum_dy = sum(d[1] for d in held_directions)
                # convert to -1/0/1 per axis
                def sign(v):
                    return 1 if v > 0 else (-1 if v < 0 else 0)
                mdx = sign(sum_dx)
                mdy = sign(sum_dy)
                if mdx != 0 or mdy != 0:
                    # Increase movement when sprinting (shift held) - move 7x per second
                    if shift_held:
                        dg.move_by_pixels(int(mdx), int(mdy), pixels=1)
                        dg.move_by_pixels(int(mdx), int(mdy), pixels=1)
                    dg.move_by_pixels(int(mdx), int(mdy), pixels=1)

            if use_pixel_render and tile_bitmaps is not None:
                # Build pixel buffer - fill with dark background first
                buf = np.zeros((pixel_view_h, pixel_view_w, 4), dtype=np.uint8)
                # Fill entire buffer with dark gray background
                buf[:, :, :3] = (10, 10, 10)  # Dark background
                buf[:, :, 3] = 255  # Fully opaque

                # Camera top-left in tiles
                cam_ty = int(dg.player_y / dg.tile_size) - view_h // 2
                cam_tx = int(dg.player_x / dg.tile_size) - view_w // 2
                cam_px = cam_tx * dg.tile_size
                cam_py = cam_ty * dg.tile_size

                # Blit map tiles into buffer
                for ty in range(view_h):
                    for tx in range(view_w):
                        wr = cam_ty + ty
                        wc = cam_tx + tx
                        # Fill out-of-bounds areas with dark background
                        if wr < 0 or wr >= dg.height or wc < 0 or wc >= dg.width:
                            y0 = ty * dg.tile_size
                            x0 = tx * dg.tile_size
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = (10, 10, 10)
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, 3] = 255
                            continue
                        ch = dg.dungeon[wr][wc].get_ch()
                        # Handle unexplored areas with dark background (high contrast fog-of-war)
                        if not dg.explored[wr][wc]:
                            y0 = ty * dg.tile_size
                            x0 = tx * dg.tile_size
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = dg.color_fog_bg
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, 3] = 255
                            continue

                        # Fill per-tile background first so walls/floors differ even with the same glyph.
                        y0 = ty * dg.tile_size
                        x0 = tx * dg.tile_size
                        tile = dg.dungeon[wr][wc]
                        if tile.tile_type == DungeonSqr.WALL:  # wall
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = dg.color_wall_bg
                        elif tile.tile_type in (DungeonSqr.FLOOR, DungeonSqr.BASE_DOOR,
                                                DungeonSqr.WORKBENCH, DungeonSqr.SOLID):  # floor-colored tiles
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = dg.color_floor_bg
                        else:
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = (10, 10, 10)
                        buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, 3] = 255

                        # choose tile based on actual glyph value
                        if ch == dg.wall_glyph or ch == dg.floor_glyph:
                            idx = ord(ch)
                        elif ch == '+':
                            idx = DOOR_GLYPH_INDEX
                        else:
                            idx = ord(ch)
                        # Map CP437 indices to tilesheet index - assumes tilesheet arranged by codepoint
                        if idx < len(tile_bitmaps):
                            tile_img = tile_bitmaps[idx]
                            # Simple alpha blit
                            alpha = tile_img[:, :, 3:4] / 255.0
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = (
                                buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] * (1 - alpha) +
                                tile_img[:, :, :3] * alpha
                            ).astype(np.uint8)
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, 3] = 255
                        else:
                            # Fallback: fill with background color if tile not found
                            tile = dg.dungeon[wr][wc]
                            if tile.tile_type == DungeonSqr.WALL:
                                buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = dg.color_wall_bg
                            elif tile.tile_type == DungeonSqr.FLOOR:
                                buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = dg.color_floor_bg
                            elif tile.tile_type == DungeonSqr.DOOR:
                                buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = (255, 215, 0)
                            else:
                                buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, :3] = (10, 10, 10)
                            buf[y0:y0+dg.tile_size, x0:x0+dg.tile_size, 3] = 255

                # Draw player as a white square (or use a small sprite if available)
                player_px = int(dg.player_x - cam_px)
                player_py = int(dg.player_y - cam_py)
                pr = player_py - dg.tile_size // 2
                pc = player_px - dg.tile_size // 2
                # small 10x10 square centered on player position
                ps = max(2, dg.tile_size // 2)
                y0 = pr - ps//2
                x0 = pc - ps//2
                y1 = y0 + ps
                x1 = x0 + ps
                y0c = max(0, y0); x0c = max(0, x0)
                y1c = min(pixel_view_h, y1); x1c = min(pixel_view_w, x1)
                if y1c > y0c and x1c > x0c:
                    buf[y0c:y1c, x0c:x1c, :3] = 255
                    buf[y0c:y1c, x0c:x1c, 3] = 255

                # Draw monsters as red squares
                for monster in dg.monsters:
                    # Use pixel-precise positions if available
                    mpx = int(monster.get('x', (monster.get('col', 0) + 0.5) * dg.tile_size) - cam_px)
                    mpy = int(monster.get('y', (monster.get('row', 0) + 0.5) * dg.tile_size) - cam_py)
                    mr = mpy - dg.tile_size // 2
                    mc = mpx - dg.tile_size // 2
                    # small red square for monsters
                    ms = max(2, dg.tile_size // 3)
                    y0 = mr - ms//2
                    x0 = mc - ms//2
                    y1 = y0 + ms
                    x1 = x0 + ms
                    y0c = max(0, y0); x0c = max(0, x0)
                    y1c = min(pixel_view_h, y1); x1c = min(pixel_view_w, x1)
                    if y1c > y0c and x1c > x0c:
                        buf[y0c:y1c, x0c:x1c, :3] = (255, 0, 0)
                        buf[y0c:y1c, x0c:x1c, 3] = 255
                    # draw small alert marker above monster if alerted
                    if monster.get('alerted'):
                        try:
                            ex_h = max(2, dg.tile_size // 4)
                            ex_w = max(2, dg.tile_size // 8)
                            ex_x0 = mpx - ex_w // 2
                            ex_y0 = mr - ms//2 - ex_h - 2
                            ex_x1 = ex_x0 + ex_w
                            ex_y1 = ex_y0 + ex_h
                            ex_x0c = max(0, ex_x0); ex_y0c = max(0, ex_y0)
                            ex_x1c = min(pixel_view_w, ex_x1); ex_y1c = min(pixel_view_h, ex_y1)
                            if ex_y1c > ex_y0c and ex_x1c > ex_x0c:
                                buf[ex_y0c:ex_y1c, ex_x0c:ex_x1c, :3] = (255, 0, 0)
                                buf[ex_y0c:ex_y1c, ex_x0c:ex_x1c, 3] = 255
                        except Exception:
                            pass

                # Convert buffer to tcod image and present
                try:
                    img = tcod.image.Image(buffer=buf)
                    context.present(img)
                except Exception:
                    # Fallback to console rendering if image present fails
                    use_pixel_render = False

            else:
                # Tile-based console rendering
                console.clear()
                cam_y = int(dg.player_y / dg.tile_size) - view_h // 2
                cam_x = int(dg.player_x / dg.tile_size) - view_w // 2
                if cam_y < 0: cam_y = 0
                if cam_x < 0: cam_x = 0
                if cam_y > dg.height - view_h: cam_y = dg.height - view_h
                if cam_x > dg.width - view_w: cam_x = dg.width - view_w

                for r in range(view_h):
                    wr = cam_y + r
                    for c in range(view_w):
                        wc = cam_x + c
                        if wr < 0 or wr >= dg.height or wc < 0 or wc >= dg.width:
                            continue
                        ch = dg.dungeon[wr][wc].get_ch()
                        tile = dg.dungeon[wr][wc]
                        if tile.tile_type == DungeonSqr.WALL:  # wall
                            fg = dg.color_wall_fg
                            bg = dg.color_wall_bg
                            glyph = ord(ch)
                        elif tile.tile_type == DungeonSqr.FLOOR:  # floor
                            fg = dg.color_floor_fg
                            bg = dg.color_floor_bg
                            glyph = ord(ch)
                        elif tile.tile_type == DungeonSqr.DOOR:  # door
                            fg = (255, 215, 0)
                            bg = (0, 0, 0)
                            glyph = DOOR_GLYPH_INDEX
                        elif tile.tile_type == DungeonSqr.EXIT:  # exit
                            fg = dg.color_floor_fg
                            bg = dg.color_floor_bg
                            glyph = ord(ch)
                        else:
                            fg = (255, 255, 255)
                            bg = (0, 0, 0)
                            glyph = ord(ch)
                        if not dg.explored[wr][wc]:
                            fg = dg.color_fog_fg
                            bg = dg.color_fog_bg
                        console.print(c, r, chr(glyph), fg=fg, bg=bg)

                # Draw the player at sub-tile fractional offset by deciding visual cell and also draw an extra pixel "dot"
                # Compute exact pixel offset inside the cell for visual effect
                exact_px = dg.player_x / dg.tile_size - int(dg.player_x / dg.tile_size)
                exact_py = dg.player_y / dg.tile_size - int(dg.player_y / dg.tile_size)
                # Use rounding so glyph moves when crossing half-cell; draw small dot to indicate sub-cell position
                pr = int(round(dg.player_y / dg.tile_size)) - cam_y
                pc = int(round(dg.player_x / dg.tile_size)) - cam_x
                if 0 <= pr < view_h and 0 <= pc < view_w:
                    console.print(pc, pr, '@', fg=(255, 255, 255))
                    # Draw a small indicator pixel by printing '.' with bright color at one of the four neighbors to show offset
                    ox = 0
                    oy = 0
                    if exact_px > 0.66:
                        ox = 1
                    elif exact_px < 0.33:
                        ox = -1
                    if exact_py > 0.66:
                        oy = 1
                    elif exact_py < 0.33:
                        oy = -1
                    ipr = pr + oy
                    ipc = pc + ox
                    if 0 <= ipr < view_h and 0 <= ipc < view_w:
                        console.print(ipc, ipr, '.', fg=(255, 0, 0))

                # Draw monsters
                for monster in dg.monsters:
                    mr = monster['row'] - cam_y
                    mc = monster['col'] - cam_x
                    if 0 <= mr < view_h and 0 <= mc < view_w:
                        glyph_index = monster['type']['glyph_index']
                        console.print(mc, mr, chr(glyph_index), fg=(255, 0, 0))
                        if monster.get('alerted') and mr - 1 >= 0:
                            console.print(mc, mr - 1, '!', fg=(255, 0, 0))

                context.present(console)

            # Process events (non-blocking)
            for event in tcod.event.get():
                if event.type == "QUIT":
                    return
                if event.type == "KEYDOWN":
                    if event.sym == tcod.event.K_ESCAPE:
                        return
                    elif event.sym == tcod.event.K_LSHIFT or event.sym == tcod.event.K_RSHIFT:
                        shift_held = True
                    else:
                        # Add to held directions for frame-based movement
                        direction = movement_key_map.get(event.sym)
                        if direction is not None:
                            # keep unique entries
                            if direction not in held_directions:
                                held_directions.append(direction)
                if event.type == "KEYUP":
                    if event.sym == tcod.event.K_LSHIFT or event.sym == tcod.event.K_RSHIFT:
                        shift_held = False
                    else:
                        # Remove from held directions
                        direction = movement_key_map.get(event.sym)
                        if direction is not None and direction in held_directions:
                            held_directions.remove(direction)

            # Small sleep to prevent excessive CPU usage
            time.sleep(0.001)


def show_level_selection_menu(screen: 'pygame.Surface', dg: RLDungeonGenerator, clock: 'pygame.time.Clock', font: 'pygame.font.Font') -> int:
    """Display a level selection menu with scrolling and return the selected level index."""
    if not dg.levels:
        return 0
    
    button_height = 40
    padding = 10
    title_height = 70
    scroll_offset = 0
    menu_running = True
    selected_level = 0
    
    while menu_running:
        # Get current screen dimensions
        screen_width, screen_height = screen.get_size()
        
        # Calculate responsive button width (80% of screen width, max 500px)
        button_width = min(int(screen_width * 0.8), 500)
        button_x = (screen_width - button_width) // 2  # Center horizontally
        
        # Calculate available space for buttons
        available_height = screen_height - title_height - padding
        buttons_per_screen = max(1, available_height // (button_height + padding))
        
        # Clear screen
        screen.fill((30, 30, 30))
        
        # Draw title
        title_font = pygame.font.SysFont('consolas', 32, bold=True)
        title_surf = title_font.render('Select Level', True, (255, 255, 255))
        title_rect = title_surf.get_rect(center=(screen_width // 2, 35))
        screen.blit(title_surf, title_rect)
        
        # Draw level buttons with scrolling
        button_rects = []
        y_pos = title_height + padding
        start_index = max(0, scroll_offset // (button_height + padding))
        
        for i in range(start_index, len(dg.levels)):
            if y_pos + button_height > screen_height:
                break
            
            level = dg.levels[i]
            level_name = level.get('name', f'Level {i}')
            
            # Create button rect
            button_rect = pygame.Rect(button_x, y_pos, button_width, button_height)
            button_rects.append((button_rect, i))
            
            # Check if mouse is over this button
            mouse_pos = pygame.mouse.get_pos()
            if button_rect.collidepoint(mouse_pos):
                button_color = (100, 150, 255)
            else:
                button_color = (70, 100, 180)
            
            # Draw button
            pygame.draw.rect(screen, button_color, button_rect)
            pygame.draw.rect(screen, (200, 200, 200), button_rect, 2)  # Border
            
            # Draw text (truncate if too long)
            text_surf = font.render(level_name, True, (255, 255, 255))
            text_rect = text_surf.get_rect(center=button_rect.center)
            
            # Clip text to button width
            if text_rect.width > button_width - 10:
                # Render truncated text
                truncated_name = level_name[:len(level_name)//2] + '...'
                text_surf = font.render(truncated_name, True, (255, 255, 255))
                text_rect = text_surf.get_rect(center=button_rect.center)
            
            screen.blit(text_surf, text_rect)
            y_pos += button_height + padding
        
        # Draw scroll indicator
        total_height = len(dg.levels) * (button_height + padding)
        if total_height > available_height:
            scroll_bar_height = max(20, int(available_height * available_height / total_height))
            scroll_bar_pos = int(scroll_offset * available_height / total_height)
            scroll_bar_rect = pygame.Rect(screen_width - 15, title_height + scroll_bar_pos, 10, scroll_bar_height)
            pygame.draw.rect(screen, (150, 150, 150), scroll_bar_rect)
        
        pygame.display.flip()
        
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return -1  # Signal to quit
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_pos = event.pos
                    for button_rect, level_idx in button_rects:
                        if button_rect.collidepoint(mouse_pos):
                            selected_level = level_idx
                            menu_running = False
                            break
                elif event.button == 4:  # Mouse wheel up
                    scroll_offset = max(0, scroll_offset - (button_height + padding))
                elif event.button == 5:  # Mouse wheel down
                    max_scroll = max(0, total_height - available_height)
                    scroll_offset = min(max_scroll, scroll_offset + (button_height + padding))
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return -1  # Signal to quit
        
        clock.tick(60)
    
    return selected_level


def parse_start_level(dg: RLDungeonGenerator, start_level: str | None) -> int | None:
    if start_level is None:
        return None

    # Allow numeric level indices or exact level names.
    try:
        idx = int(start_level)
        if 0 <= idx < len(dg.levels):
            return idx
        print(f"Warning: requested level index {idx} is out of range.")
        return None
    except ValueError:
        pass

    for idx, level_def in enumerate(dg.levels):
        if str(level_def.get('name', '')).lower() == start_level.strip().lower():
            return idx

    print(f"Warning: requested level '{start_level}' was not found.")
    return None


# --- In-game level selection dialog (shown while standing on an exit tile) ---
LEVEL_DIALOG_BUTTON_HEIGHT = 26
LEVEL_DIALOG_BUTTON_GAP = 6
LEVEL_DIALOG_PAD = 10
LEVEL_DIALOG_SCROLLBAR_W = 8


def level_dialog_layout(screen, dg, scroll):
    """Geometry for the in-game level dialog.

    Returns ``(dialog, content, buttons, scroll, max_scroll, track, knob)`` where
    *buttons* is a list of ``(rect, level_index)`` for the rows currently in view
    and *track*/*knob* are None when the list fits without scrolling. Drawing and
    hit-testing both go through this so their geometry can never diverge.
    """
    sw, sh = screen.get_size()
    # One quarter of the screen wide, half of it tall, centered.
    dialog = pygame.Rect(0, 0, max(1, sw // 4), max(1, sh // 2))
    dialog.center = (sw // 2, sh // 2)

    pad = LEVEL_DIALOG_PAD
    content = pygame.Rect(
        dialog.x + pad,
        dialog.y + pad,
        max(1, dialog.w - pad * 2 - LEVEL_DIALOG_SCROLLBAR_W - 4),
        max(1, dialog.h - pad * 2),
    )

    step = LEVEL_DIALOG_BUTTON_HEIGHT + LEVEL_DIALOG_BUTTON_GAP
    count = len(dg.levels)
    total = max(0, count * step - LEVEL_DIALOG_BUTTON_GAP)
    max_scroll = max(0, total - content.h)
    scroll = max(0, min(int(scroll), max_scroll))

    buttons = []
    for i in range(count):
        top = content.y + i * step - scroll
        if top + LEVEL_DIALOG_BUTTON_HEIGHT <= content.y or top >= content.bottom:
            continue  # scrolled out of view
        buttons.append((pygame.Rect(content.x, top, content.w, LEVEL_DIALOG_BUTTON_HEIGHT), i))

    track = knob = None
    if max_scroll > 0:
        track = pygame.Rect(dialog.right - pad - LEVEL_DIALOG_SCROLLBAR_W,
                            content.y, LEVEL_DIALOG_SCROLLBAR_W, content.h)
        knob_h = max(20, int(content.h * content.h / total))
        knob_y = track.y + int((track.h - knob_h) * scroll / max_scroll)
        knob = pygame.Rect(track.x, knob_y, track.w, knob_h)

    return dialog, content, buttons, scroll, max_scroll, track, knob


def _fit_text(font, text, max_w):
    """Truncate *text* with an ellipsis so it fits within *max_w* pixels."""
    if max_w <= 0 or font.size(text)[0] <= max_w:
        return text
    for cut in range(len(text) - 1, 0, -1):
        candidate = text[:cut] + '...'
        if font.size(candidate)[0] <= max_w:
            return candidate
    return ''


def draw_level_dialog(screen, dg, font, scroll):
    """Draw the level dialog over the map. Returns the clamped scroll offset."""
    dialog, content, buttons, scroll, _max_scroll, track, knob = level_dialog_layout(screen, dg, scroll)

    # Black panel with a blue border.
    pygame.draw.rect(screen, (0, 0, 0), dialog)
    pygame.draw.rect(screen, (40, 120, 255), dialog, 3)

    mouse = pygame.mouse.get_pos()
    prev_clip = screen.get_clip()
    screen.set_clip(content)
    for rect, i in buttons:
        name = dg.levels[i].get('name', f'Level {i}')
        is_current = (i == dg.current_level_index)
        label = f'{name} - You are here' if is_current else name
        if is_current:
            color = (120, 120, 120)  # dimmed: this one does nothing when clicked
        elif rect.collidepoint(mouse):
            color = (235, 235, 235)
        else:
            color = (200, 200, 200)
        pygame.draw.rect(screen, color, rect)
        text = _fit_text(font, label, rect.w - 8)
        surf = font.render(text, True, (20, 20, 20))
        screen.blit(surf, surf.get_rect(center=rect.center))
    screen.set_clip(prev_clip)

    if track is not None and knob is not None:
        pygame.draw.rect(screen, (35, 35, 35), track)
        pygame.draw.rect(screen, (170, 170, 170), knob)

    return scroll


INV_SLOT_SIZE = 48
INV_SLOT_PAD = 3
INV_MARGIN = 8
INV_COLS = 8
INV_ROWS_OPEN = 4  # hotbar row plus three storage rows
INV_SLOT_BG = (30, 30, 30)
INV_SLOT_BORDER = (110, 110, 110)
# The equipped weapon's slot, so it reads as in-hand at a glance.
INV_SLOT_EQUIPPED_BG = (120, 190, 235)
INV_SLOT_EQUIPPED_BORDER = (200, 235, 255)


def inventory_layout(dg, offset_x, offset_y, inventory_open):
    """Geometry for the inventory panel.

    Returns a list of ``(rect, item_name, row, col)`` for every slot on screen.
    *item_name* is None for the hotbar row and for empty storage slots. Drawing
    and right-click hit-testing both go through this so their geometry can never
    diverge.

    Drops and crafted weapons fill the storage grid (every slot below the hotbar
    row), one slot per distinct item, ordered left-to-right then top-to-bottom.
    Insertion order in the inventory dict is what orders them.
    """
    inv_items = list(dg.inventory.items())
    slots = []
    for row in range(INV_ROWS_OPEN if inventory_open else 1):
        for col in range(INV_COLS):
            rect = pygame.Rect(
                offset_x + INV_MARGIN + col * (INV_SLOT_SIZE + INV_SLOT_PAD),
                offset_y + INV_MARGIN + row * (INV_SLOT_SIZE + INV_SLOT_PAD),
                INV_SLOT_SIZE, INV_SLOT_SIZE)
            name = None
            if row > 0:
                storage_idx = (row - 1) * INV_COLS + col
                if storage_idx < len(inv_items):
                    name = inv_items[storage_idx][0]
            slots.append((rect, name, row, col))
    return slots


INV_TOOLTIP_BG = (20, 20, 20)
INV_TOOLTIP_BORDER = (180, 180, 180)
INV_TOOLTIP_PAD = 4
# Tooltip offset from the cursor, so the pointer doesn't sit on the text.
INV_TOOLTIP_OFFSET = (14, 16)


def inventory_item_at(dg, offset_x, offset_y, inventory_open, pos):
    """Name of the item in the inventory slot under *pos*, or None."""
    for rect, name, _row, _col in inventory_layout(dg, offset_x, offset_y, inventory_open):
        if rect.collidepoint(pos):
            return name
    return None


def draw_inventory_tooltip(screen, font, name, pos):
    """Draw *name* in a small box beside the cursor at *pos*, kept on screen."""
    text = font.render(name, True, (255, 255, 255))
    box = pygame.Rect(0, 0, text.get_width() + 2 * INV_TOOLTIP_PAD,
                      text.get_height() + 2 * INV_TOOLTIP_PAD)
    box.topleft = (pos[0] + INV_TOOLTIP_OFFSET[0], pos[1] + INV_TOOLTIP_OFFSET[1])
    box.clamp_ip(screen.get_rect())
    pygame.draw.rect(screen, INV_TOOLTIP_BG, box)
    pygame.draw.rect(screen, INV_TOOLTIP_BORDER, box, 1)
    screen.blit(text, (box.x + INV_TOOLTIP_PAD, box.y + INV_TOOLTIP_PAD))


CRAFT_DIALOG_PAD = 12
CRAFT_DIALOG_BUTTON_HEIGHT = 30
CRAFT_DIALOG_BUTTON_GAP = 6
CRAFT_BUTTON_W = 62
CRAFT_BUTTON_H = 22
# The crafting panel and its recipe buttons, the buttons a shade lighter.
CRAFT_DIALOG_BG = (70, 70, 70)
CRAFT_DIALOG_BORDER = (40, 120, 255)
CRAFT_RECIPE_BG = (100, 100, 100)
CRAFT_RECIPE_BG_HOVER = (120, 120, 120)
CRAFT_TEXT_AFFORDABLE = (255, 255, 255)
CRAFT_TEXT_MISSING = (220, 60, 60)


def _craft_recipe_lines(recipe):
    """Rows of the expanded recipe body, top to bottom.

    Each entry is ``(name, count, is_cost)``; a ``None`` entry is the blank line
    separating the Crafting Cost block from the Crafted Item block. Layout and
    drawing both walk this so their line counts can never disagree.
    """
    lines = []
    lines.extend((c['Name'], c['Count'], True) for c in recipe.get('Crafting Cost', []))
    lines.append(None)
    lines.extend((p['Name'], p['Count'], False) for p in recipe.get('Crafted Item', []))
    return lines


def crafting_dialog_layout(screen, font, expanded):
    """Geometry for the crafting dialog.

    Returns ``(dialog, content, buttons, craft_button)`` where *buttons* is a
    list of ``(rect, recipe_index)`` and *craft_button* is the Craft button's
    rect, or None when no recipe is expanded. Drawing and hit-testing both go
    through this so their geometry can never diverge.
    """
    sw, sh = screen.get_size()
    # A large panel, sitting slightly down and to the left of screen center.
    dialog = pygame.Rect(0, 0, max(1, sw * 2 // 5), max(1, sh * 2 // 3))
    dialog.center = (sw // 2 - sw // 12, sh // 2 + sh // 12)

    pad = CRAFT_DIALOG_PAD
    content = pygame.Rect(
        dialog.x + pad,
        dialog.y + pad,
        max(1, dialog.w - pad * 2),
        max(1, dialog.h - pad * 2),
    )

    line_h = font.get_linesize()
    buttons = []
    craft_button = None
    top = content.y
    for i, recipe in enumerate(RECIPES):
        if i == expanded:
            # The body starts halfway up the button, so the button has to be
            # twice the height of everything below that midpoint. Deriving it
            # from the recipe keeps the Craft button clear of the last line
            # however many ingredients a recipe has.
            below = len(_craft_recipe_lines(recipe)) * line_h + pad + CRAFT_BUTTON_H
            height = max(CRAFT_DIALOG_BUTTON_HEIGHT, 2 * below)
        else:
            height = CRAFT_DIALOG_BUTTON_HEIGHT
        rect = pygame.Rect(content.x, top, content.w, height)
        buttons.append((rect, i))
        if i == expanded:
            craft_button = pygame.Rect(
                rect.x + pad, rect.bottom - pad - CRAFT_BUTTON_H,
                CRAFT_BUTTON_W, CRAFT_BUTTON_H)
        top += height + CRAFT_DIALOG_BUTTON_GAP

    return dialog, content, buttons, craft_button


def draw_crafting_dialog(screen, dg, font, bold_font, tile_surfaces, expanded):
    """Draw the crafting menu over the map."""
    dialog, content, buttons, craft_button = crafting_dialog_layout(screen, font, expanded)

    # Gray panel with a blue border.
    pygame.draw.rect(screen, CRAFT_DIALOG_BG, dialog)
    pygame.draw.rect(screen, CRAFT_DIALOG_BORDER, dialog, 3)

    mouse = pygame.mouse.get_pos()
    pad = CRAFT_DIALOG_PAD
    line_h = font.get_linesize()
    prev_clip = screen.get_clip()
    screen.set_clip(content)

    for rect, i in buttons:
        recipe = RECIPES[i]
        hovered = rect.collidepoint(mouse) and content.collidepoint(mouse)
        pygame.draw.rect(screen, CRAFT_RECIPE_BG_HOVER if hovered else CRAFT_RECIPE_BG, rect)

        # Recipe name: bold white, aligned left, at the top of the button.
        name = _fit_text(bold_font, recipe['Name'], rect.w - pad * 2)
        name_surf = bold_font.render(name, True, (255, 255, 255))
        if i == expanded:
            screen.blit(name_surf, (rect.x + pad, rect.y + pad))
        else:
            screen.blit(name_surf, (rect.x + pad, rect.centery - name_surf.get_height() // 2))

        if i != expanded:
            continue

        # Weapon glyph on the left, under the name.
        glyph = ITEM_GLYPHS.get(recipe['Name'])
        icon_y = rect.y + pad + name_surf.get_height() + pad
        icon_size = min(48, max(16, rect.bottom - pad - CRAFT_BUTTON_H - pad - icon_y))
        if (tile_surfaces is not None and glyph is not None
                and 0 <= glyph < len(tile_surfaces)):
            icon = pygame.transform.smoothscale(tile_surfaces[glyph], (icon_size, icon_size))
            screen.blit(icon, (rect.x + pad, icon_y))

        # Costs then products, starting at the horizontal and vertical middle.
        # Names sit at the midpoint; counts are right-aligned to the button edge.
        text_x = rect.centerx
        text_y = rect.centery
        for entry in _craft_recipe_lines(recipe):
            if entry is None:
                text_y += line_h  # blank line between costs and products
                continue
            item_name, count, is_cost = entry
            # A cost the player cannot cover is red; products are always white.
            color = CRAFT_TEXT_AFFORDABLE
            if is_cost and dg.item_count(item_name) < count:
                color = CRAFT_TEXT_MISSING
            count_surf = font.render(str(count), True, color)
            label = _fit_text(font, item_name,
                              rect.right - pad - count_surf.get_width() - 8 - text_x)
            screen.blit(font.render(label, True, color), (text_x, text_y))
            screen.blit(count_surf, (rect.right - pad - count_surf.get_width(), text_y))
            text_y += line_h

        # Craft button: small and blue, in the bottom-left, with centered text.
        if craft_button is not None:
            pygame.draw.rect(screen, CRAFT_DIALOG_BORDER, craft_button)
            craft_surf = font.render('Craft', True, (255, 255, 255))
            screen.blit(craft_surf, craft_surf.get_rect(center=craft_button.center))

    screen.set_clip(prev_clip)


# --- Skill menu (H) and skill tray ---------------------------------------
SKILL_DIALOG_PAD = 12
SKILL_GROUP_BUTTON_H = 26
SKILL_GROUP_BUTTON_GAP = 6
SKILL_DIALOG_SCROLLBAR_W = 8
SKILL_ROW_H = 44
SKILL_ROW_GAP = 8
SKILL_ROW_GUTTER = 8   # between the glyph, the button, and the proficiency
SKILL_PROF_W = 28      # gutter reserved right of a button for its proficiency
SKILL_BUTTON_MAX_W = 260
# A medium gray panel with a light gray border, and buttons a shade lighter
# still. Locked skills and the group already on screen are dimmed instead.
SKILL_DIALOG_BG = (110, 110, 110)
SKILL_DIALOG_BORDER = (200, 200, 200)
SKILL_BUTTON_BG = (200, 200, 200)
SKILL_BUTTON_BG_HOVER = (235, 235, 235)
SKILL_BUTTON_BG_LOCKED = (140, 140, 140)
SKILL_BUTTON_BG_SELECTED = (120, 120, 120)
SKILL_TEXT = (20, 20, 20)
SKILL_TEXT_LOCKED = (75, 75, 75)
SKILL_FOOTER_TEXT = (255, 255, 255)


def skill_menu_layout(screen, font, selected_group, scroll):
    """Geometry for the skill menu.

    Returns ``(dialog, group_content, group_buttons, scroll, max_scroll, track,
    knob, skill_content, skill_buttons)`` where *group_buttons* is a list of
    ``(rect, group_index)`` for the rows currently in view, *skill_buttons* is a
    list of ``(rect, icon_rect, skill_name)`` for the selected group, and
    *track*/*knob* are None when the group list fits without scrolling. Drawing
    and hit-testing both go through this so their geometry can never diverge.
    """
    sw, sh = screen.get_size()
    # Two thirds of the screen in each direction, centered.
    dialog = pygame.Rect(0, 0, max(1, sw * 2 // 3), max(1, sh * 2 // 3))
    dialog.center = (sw // 2, sh // 2)

    pad = SKILL_DIALOG_PAD
    # A footer strip along the bottom holds the unspent point count, so both
    # columns stop short of it.
    footer_h = font.get_linesize() + pad
    body_h = max(1, dialog.h - pad * 2 - footer_h)

    # Left column: the group list, with room reserved for its scrollbar.
    group_w = max(1, dialog.w // 3 - pad)
    group_content = pygame.Rect(
        dialog.x + pad, dialog.y + pad,
        max(1, group_w - SKILL_DIALOG_SCROLLBAR_W - 4), body_h)

    step = SKILL_GROUP_BUTTON_H + SKILL_GROUP_BUTTON_GAP
    count = len(SKILL_GROUPS)
    total = max(0, count * step - SKILL_GROUP_BUTTON_GAP)
    max_scroll = max(0, total - group_content.h)
    scroll = max(0, min(int(scroll), max_scroll))

    group_buttons = []
    for i in range(count):
        top = group_content.y + i * step - scroll
        if top + SKILL_GROUP_BUTTON_H <= group_content.y or top >= group_content.bottom:
            continue  # scrolled out of view
        group_buttons.append(
            (pygame.Rect(group_content.x, top, group_content.w, SKILL_GROUP_BUTTON_H), i))

    track = knob = None
    if max_scroll > 0:
        track = pygame.Rect(group_content.right + 4, group_content.y,
                            SKILL_DIALOG_SCROLLBAR_W, group_content.h)
        knob_h = max(20, int(group_content.h * group_content.h / total))
        knob_y = track.y + int((track.h - knob_h) * scroll / max_scroll)
        knob = pygame.Rect(track.x, knob_y, track.w, knob_h)

    # Right of the group list: the skills of whichever group is selected.
    skills_x = dialog.x + pad + group_w + pad
    skill_content = pygame.Rect(skills_x, dialog.y + pad,
                                max(1, dialog.right - pad - skills_x), body_h)

    # Names that resolve to a skill, so a typo in `skill groups.py` drops that
    # one row rather than breaking the menu.
    names = []
    if 0 <= selected_group < len(SKILL_GROUPS):
        names = [n for n in SKILL_GROUPS[selected_group].get('skills', [])
                 if n in SKILLS_BY_NAME]

    # Each row is glyph, button, proficiency; the three are centered as a unit.
    button_w = max(1, min(
        SKILL_BUTTON_MAX_W,
        skill_content.w - SKILL_ROW_H - SKILL_PROF_W - SKILL_ROW_GUTTER * 2))
    row_w = SKILL_ROW_H + SKILL_ROW_GUTTER + button_w + SKILL_ROW_GUTTER + SKILL_PROF_W
    row_x = skill_content.x + max(0, (skill_content.w - row_w) // 2)

    row_step = SKILL_ROW_H + SKILL_ROW_GAP
    block_h = max(0, len(names) * row_step - SKILL_ROW_GAP)
    top = skill_content.y + max(0, (skill_content.h - block_h) // 2)

    skill_buttons = []
    for name in names:
        icon_rect = pygame.Rect(row_x, top, SKILL_ROW_H, SKILL_ROW_H)
        rect = pygame.Rect(row_x + SKILL_ROW_H + SKILL_ROW_GUTTER, top, button_w, SKILL_ROW_H)
        skill_buttons.append((rect, icon_rect, name))
        top += row_step

    return (dialog, group_content, group_buttons, scroll, max_scroll, track, knob,
            skill_content, skill_buttons)


def _draw_skill_icon(screen, tile_surfaces, skill, rect):
    """Fill *rect* with the skill's background, then draw its glyph over it."""
    background = skill.get('background')
    if background is not None:
        pygame.draw.rect(screen, background, rect)
    glyph = skill.get('glyph')
    if (tile_surfaces is not None and glyph is not None
            and 0 <= glyph < len(tile_surfaces)):
        icon = pygame.transform.smoothscale(tile_surfaces[glyph], rect.size)
        screen.blit(icon, rect.topleft)


def _skill_detail_text(skill):
    """The one-line summary drawn under a skill's name in the menu."""
    return '{0} stam   {1:g}s cd   {2:g} dmg'.format(
        int(skill.get('stamina_cost', 0)),
        skill.get('cooldown', 0),
        skill.get('damage', 0))


def draw_skill_menu(screen, dg, font, bold_font, tile_surfaces, selected_group, scroll):
    """Draw the skill menu over the map. Returns the clamped scroll offset."""
    (dialog, group_content, group_buttons, scroll, _max_scroll, track, knob,
     skill_content, skill_buttons) = skill_menu_layout(screen, font, selected_group, scroll)

    # Medium gray panel with a light gray border.
    pygame.draw.rect(screen, SKILL_DIALOG_BG, dialog)
    pygame.draw.rect(screen, SKILL_DIALOG_BORDER, dialog, 3)

    mouse = pygame.mouse.get_pos()
    prev_clip = screen.get_clip()

    # Group buttons down the left, the one on screen dimmed the way the level
    # dialog dims the level you are already standing on.
    screen.set_clip(group_content)
    for rect, i in group_buttons:
        if i == selected_group:
            color = SKILL_BUTTON_BG_SELECTED
        elif rect.collidepoint(mouse) and group_content.collidepoint(mouse):
            color = SKILL_BUTTON_BG_HOVER
        else:
            color = SKILL_BUTTON_BG
        pygame.draw.rect(screen, color, rect)
        label = _fit_text(font, SKILL_GROUPS[i].get('name', 'Group {0}'.format(i)), rect.w - 8)
        surf = font.render(label, True, SKILL_TEXT)
        screen.blit(surf, surf.get_rect(center=rect.center))
    screen.set_clip(prev_clip)

    if track is not None and knob is not None:
        pygame.draw.rect(screen, (35, 35, 35), track)
        pygame.draw.rect(screen, (170, 170, 170), knob)

    # The selected group: glyph on the left of each button, proficiency right.
    screen.set_clip(skill_content)
    for rect, icon_rect, name in skill_buttons:
        skill = SKILLS_BY_NAME[name]
        locked = dg.player_level < int(skill.get('level_requirement', 1))
        if locked:
            color = SKILL_BUTTON_BG_LOCKED
        elif rect.collidepoint(mouse) and skill_content.collidepoint(mouse):
            color = SKILL_BUTTON_BG_HOVER
        else:
            color = SKILL_BUTTON_BG
        _draw_skill_icon(screen, tile_surfaces, skill, icon_rect)
        pygame.draw.rect(screen, color, rect)

        # A locked skill says what level would unlock it.
        text_color = SKILL_TEXT_LOCKED if locked else SKILL_TEXT
        name_label = name
        if locked:
            name_label = '{0} (Lv {1})'.format(name, int(skill.get('level_requirement', 1)))
        name_surf = bold_font.render(
            _fit_text(bold_font, name_label, rect.w - 16), True, text_color)
        screen.blit(name_surf, (rect.x + 8, rect.centery - name_surf.get_height() - 1))
        detail = _skill_detail_text(skill)
        detail_surf = font.render(_fit_text(font, detail, rect.w - 16), True, text_color)
        screen.blit(detail_surf, (rect.x + 8, rect.centery + 1))

        proficiency = dg.skill_proficiency_of(name)
        if proficiency > 0:
            prof_surf = bold_font.render(str(proficiency), True, SKILL_FOOTER_TEXT)
            screen.blit(prof_surf, prof_surf.get_rect(
                center=(rect.right + SKILL_ROW_GUTTER + SKILL_PROF_W // 2, rect.centery)))
    screen.set_clip(prev_clip)

    # Footer: what is left to spend, so a click that does nothing explains itself.
    points = font.render('Skill Points: {0}'.format(dg.skill_points), True, SKILL_FOOTER_TEXT)
    screen.blit(points, (dialog.x + SKILL_DIALOG_PAD,
                         dialog.bottom - SKILL_DIALOG_PAD - points.get_height()))

    return scroll


TRAY_COLS = 10
TRAY_ROWS = 4
TRAY_MARGIN = 10
TRAY_INNER_PAD = 6
TRAY_GAP = 3
TRAY_BG = (110, 110, 110)
TRAY_SLOT_BG = (45, 45, 45)
TRAY_SLOT_BORDER = (70, 70, 70)
# The armed skill, and the wash over one that is still cooling down.
TRAY_SLOT_ACTIVE_BORDER = (255, 235, 140)
TRAY_COOLDOWN_SHADE = (60, 60, 60, 170)


def skill_tray_layout(screen):
    """Geometry for the skill tray.

    Returns ``(panel, slots)`` where *slots* is TRAY_ROWS x TRAY_COLS rects in
    row-major order. Drawing and hit-testing both go through this so their
    geometry can never diverge. The tray anchors to the window's bottom right
    corner, not to the letterboxed map area the rest of the HUD uses.

    The panel is a quarter of the window wide, but only as tall as the grid it
    holds. Ten columns and four rows means width is what limits the slot size,
    so a panel a fixed quarter of the window tall would be mostly dead space.
    """
    sw, sh = screen.get_size()
    panel_w = max(1, sw // 4)
    # A quarter of the window height is the ceiling, not the target: it only
    # binds on a window wide enough that four rows would otherwise overflow it.
    max_h = max(1, sh // 4)

    # Square slots, as large as fit both ways.
    size = max(1, min(
        (panel_w - TRAY_INNER_PAD * 2 - (TRAY_COLS - 1) * TRAY_GAP) // TRAY_COLS,
        (max_h - TRAY_INNER_PAD * 2 - (TRAY_ROWS - 1) * TRAY_GAP) // TRAY_ROWS))
    grid_w = TRAY_COLS * size + (TRAY_COLS - 1) * TRAY_GAP
    grid_h = TRAY_ROWS * size + (TRAY_ROWS - 1) * TRAY_GAP

    panel = pygame.Rect(0, 0, panel_w, grid_h + TRAY_INNER_PAD * 2)
    panel.bottomright = (sw - TRAY_MARGIN, sh - TRAY_MARGIN)
    grid_x = panel.x + (panel.w - grid_w) // 2
    grid_y = panel.y + TRAY_INNER_PAD

    slots = [pygame.Rect(grid_x + col * (size + TRAY_GAP),
                         grid_y + row * (size + TRAY_GAP), size, size)
             for row in range(TRAY_ROWS) for col in range(TRAY_COLS)]
    return panel, slots


def draw_skill_tray(screen, dg, font, tile_surfaces):
    """Draw the skill tray in the bottom right corner of the window."""
    panel, slots = skill_tray_layout(screen)
    pygame.draw.rect(screen, TRAY_BG, panel)
    for rect in slots:
        pygame.draw.rect(screen, TRAY_SLOT_BG, rect)
        pygame.draw.rect(screen, TRAY_SLOT_BORDER, rect, 1)

    now = time.time()
    # Every unlocked skill, filling the grid left to right, top to bottom.
    for slot, skill in zip(slots, dg.usable_skills()):
        name = skill['name']
        _draw_skill_icon(screen, tile_surfaces, skill, slot)

        remaining = dg.skill_cooldown_remaining(name, now)
        if remaining > 0.0:
            # Washed gray until the cooldown elapses, counting down in seconds.
            shade = pygame.Surface(slot.size, pygame.SRCALPHA)
            shade.fill(TRAY_COOLDOWN_SHADE)
            screen.blit(shade, slot.topleft)
            secs = str(int(ceil(remaining)))
            secs_surf = font.render(secs, True, (255, 255, 255))
            pos = secs_surf.get_rect(center=slot.center)
            # Dark outline so the number stays readable over any glyph.
            outline = font.render(secs, True, (0, 0, 0))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                screen.blit(outline, (pos.x + dx, pos.y + dy))
            screen.blit(secs_surf, pos)
        if name == dg.active_skill_name:
            pygame.draw.rect(screen, TRAY_SLOT_ACTIVE_BORDER, slot, 3)


def _sector_points(cx, cy, r, a0, a1, step_deg=3.0):
    """Points of a filled sector in pixels: the apex (cx, cy), then the curved
    edge from angle a0 to a1 (radians, screen space) at radius r."""
    span = a1 - a0
    steps = max(1, int(ceil(abs(span) / radians(step_deg))))
    points = [(cx, cy)]
    for i in range(steps + 1):
        a = a0 + span * i / steps
        points.append((cx + cos(a) * r, cy + sin(a) * r))
    return points


def _attack_draw_ops(dg, attack, to_px):
    """What to draw for one attack in progress, as a list of
    ('poly', points, rgba, width) / ('circle', center, radius, rgba, width) /
    ('line', p0, p1, rgba, width) ops in screen pixels. Width 0 means filled.

    Ops are drawn in order onto one transparent surface, overwriting rather
    than blending, which is what lets the inner rings of an outward wave
    replace the middle of the larger ones drawn before them.
    """
    ts = dg.tile_size
    now = dg._attack_clock
    base_alpha = int(attack.get('alpha', 128))
    ops = []

    def arc_outline(arc, rgba, width):
        r_px = arc['radius'] * ts
        if r_px < 1:
            return
        cx, cy = to_px(arc['row'], arc['col'])
        if arc['angle'] >= 360:
            ops.append(('circle', (cx, cy), r_px, rgba, width))
        else:
            aim = atan2(arc['dir_row'], arc['dir_col'])
            half = radians(arc['angle'] * 0.5)
            ops.append(('poly', _sector_points(cx, cy, r_px, aim - half, aim + half), rgba, width))

    phase = attack['phase']
    if phase == 'windup':
        # The dodge warning: where the attack will go if nothing changes.
        rgba = (255, 255, 255, ATTACK_TELEGRAPH_ALPHA)
        width = max(1, ts // 16)
        origin, arc, flight = dg.attack_release_geometry(attack)
        if flight is not None:
            dir_row, dir_col, dist = flight
            o_row, o_col = origin
            # Stop the line at the first wall it would hit.
            t = dg._segment_first_blocked_tile(o_col, o_row, o_col + dir_col * dist, o_row + dir_row * dist)
            if t is not None:
                dist *= t
            end_row, end_col = o_row + dir_row * dist, o_col + dir_col * dist
            ops.append(('line', to_px(o_row, o_col), to_px(end_row, end_col), rgba, width))
            if attack['type'] == RANGED_ARROW:
                return ops  # where an arrow bursts depends on what it hits
            arc = dict(arc, row=end_row, col=end_col)
        arc_outline(arc, rgba, width)
        return ops

    if phase == 'flight':
        o_row, o_col = attack['origin']
        dir_row, dir_col = attack['dir']
        head = attack['travelled']
        tail = max(0.0, head - PROJECTILE_STREAK_TILES)
        ops.append(('line',
                    to_px(o_row + dir_row * tail, o_col + dir_col * tail),
                    to_px(o_row + dir_row * head, o_col + dir_col * head),
                    (255, 255, 255, PROJECTILE_ALPHA), max(2, ts // 10)))
        return ops

    # A swing or outward wave: each part fades ATTACK_FADE_TIME after the
    # leading edge passed it, so the newest part is the brightest.
    arc = attack['arc']
    extent = attack['extent']
    speed = attack['speed']
    start = attack['phase_start']

    def alpha_at(amount):
        reached = start + (amount / speed if speed > 0 else 0.0)
        frac = 1.0 - (now - reached) / ATTACK_FADE_TIME
        return int(base_alpha * min(1.0, max(0.0, frac)))

    cx, cy = to_px(arc['row'], arc['col'])
    if phase == 'swing':
        r_px = arc['radius'] * ts
        if r_px < 1 or extent <= 0:
            return ops
        a_start = atan2(arc['dir_row'], arc['dir_col']) - radians(arc['angle'] * 0.5)
        slices = max(1, min(120, int(ceil(extent / 3.0))))
        for i in range(slices):
            d0 = extent * i / slices
            d1 = extent * (i + 1) / slices
            alpha = alpha_at((d0 + d1) * 0.5)
            if alpha > 0:
                ops.append(('poly', _sector_points(cx, cy, r_px, a_start + radians(d0), a_start + radians(d1)),
                            (255, 255, 255, alpha), 0))
        return ops

    # Outward wave: rings drawn largest first, each smaller one overwriting
    # the middle of the last, so every ring ends up with its own alpha.
    if extent * ts < 1:
        return ops
    thickness = max(0.25, extent / 40.0)
    rings = max(1, int(ceil(extent / thickness)))
    full_circle = arc['angle'] >= 360
    aim = atan2(arc['dir_row'], arc['dir_col'])
    half = radians(arc['angle'] * 0.5)
    for k in range(rings - 1, -1, -1):
        r_out = extent * (k + 1) / rings
        rgba = (255, 255, 255, alpha_at(extent * (k + 0.5) / rings))
        r_px = r_out * ts
        if full_circle:
            ops.append(('circle', (cx, cy), r_px, rgba, 0))
        else:
            ops.append(('poly', _sector_points(cx, cy, r_px, aim - half, aim + half), rgba, 0))
    return ops


def draw_attacks(screen, dg, offset_x, offset_y, cam_pixel_x, cam_pixel_y):
    """Draw every attack in progress: the outline during its attack delay, a
    projectile in flight, and swings and outward waves with a fading trail.

    Each attack is drawn on its own surface the size of its on-screen bounding
    box, so its alpha applies once instead of compounding where shapes overlap.
    """
    ts = dg.tile_size

    def to_px(row, col):
        return (offset_x + col * ts - cam_pixel_x, offset_y + row * ts - cam_pixel_y)

    screen_rect = screen.get_rect()
    for attack in dg.active_attacks:
        ops = _attack_draw_ops(dg, attack, to_px)
        if not ops:
            continue
        xs, ys = [], []
        for op in ops:
            if op[0] == 'poly':
                xs.extend(p[0] for p in op[1])
                ys.extend(p[1] for p in op[1])
            elif op[0] == 'circle':
                (x, y), r = op[1], op[2]
                xs += [x - r, x + r]
                ys += [y - r, y + r]
            else:
                xs += [op[1][0], op[2][0]]
                ys += [op[1][1], op[2][1]]
        pad = 4
        box = pygame.Rect(int(floor(min(xs))) - pad, int(floor(min(ys))) - pad, 0, 0)
        box.width = int(ceil(max(xs))) + pad - box.x
        box.height = int(ceil(max(ys))) + pad - box.y
        box = box.clip(screen_rect)
        if box.width <= 0 or box.height <= 0:
            continue
        surf = pygame.Surface(box.size, pygame.SRCALPHA)
        bx, by = box.x, box.y
        for op in ops:
            kind = op[0]
            if kind == 'poly':
                points = [(x - bx, y - by) for x, y in op[1]]
                pygame.draw.polygon(surf, op[2], points, op[3])
            elif kind == 'circle':
                (x, y), r = op[1], op[2]
                pygame.draw.circle(surf, op[3], (int(round(x - bx)), int(round(y - by))),
                                   max(1, int(round(r))), op[4])
            else:
                pygame.draw.line(surf, op[3], (op[1][0] - bx, op[1][1] - by),
                                 (op[2][0] - bx, op[2][1] - by), op[4])
        screen.blit(surf, box.topleft)


def render_with_pygame(dg: RLDungeonGenerator, force_gui: bool = False, force_menu: bool = False, start_level: str | None = None) -> None:
    import os

    if pygame is None:
        info = (
            f"pygame is not installed or failed to import.\n"
            f"Python executable: {sys.executable}\n"
            f"Import traceback:\n{_pygame_import_error}\n"
        )
        print(info)
        raise ImportError(info)

    pygame.init()
    # Sound is off until the game window turns it on, so headless tests stay silent.
    sounds.init()

    # Check if we can actually create a display (detect headless environment)
    # Skip headless detection if GUI is forced, or if we're in VS Code (user wants GUI)
    is_vscode = any(k.startswith('VSCODE_') for k in os.environ.keys())
    
    if not force_gui and not is_vscode:
        import platform
        
        is_headless = (
            os.environ.get('CI', '').lower() in ('true', '1') or
            # Only consider missing DISPLAY as headless on Unix-like systems
            (platform.system() != 'Windows' and os.environ.get('DISPLAY', '') == '') or
            not hasattr(sys.stdout, 'isatty') or
            not sys.stdout.isatty()
        )
        
        if is_headless:
            # Headless environment detected, fall back to ASCII output
            print("Headless environment detected. Using ASCII output.")
            if dg.levels:
                dg.apply_level(0)
                dg.generate_map()
            else:
                dg.generate_map()
            dg.print_map()
            return
    
    try:
        test_surface = pygame.display.set_mode((1, 1))
        pygame.display.quit()  # Clean up test surface
        pygame.init()  # Re-init after quit
    except Exception:
        # Headless environment detected, fall back to ASCII output
        print("Headless environment detected. Using ASCII output.")
        if dg.levels:
            dg.apply_level(0)
            dg.generate_map()
        else:
            dg.generate_map()
        dg.print_map()
        return
    
    # Initial viewport in tiles (used to create starting window)
    init_view_w = min(20, dg.width)
    init_view_h = min(12, dg.height)
    pixel_view_w = init_view_w * dg.tile_size
    pixel_view_h = init_view_h * dg.tile_size

    # Create a resizable window so the user can maximize or adjust it.
    screen = pygame.display.set_mode((pixel_view_w, pixel_view_h), pygame.RESIZABLE)
    pygame.display.set_caption(f"RLDungeonGenerator - {dg.get_current_level_name()}")
    clock = pygame.time.Clock()

    # Attempt to load a PNG tilesheet first (same path as tcod renderer)
    tile_surfaces_orig = None
    tile_surfaces = None
    png_tileset_path = TILESET_PATH
    if os.path.exists(png_tileset_path):
        try:
            sheet = pygame.image.load(png_tileset_path).convert_alpha()
            sheet_h = sheet.get_height()
            native_tile_px = GLYPH_SIZE
            cols = TILESET_COLUMNS
            rows = sheet_h // native_tile_px
            tile_surfaces_orig = []
            for ty in range(rows):
                for tx in range(cols):
                    rect = pygame.Rect(tx * native_tile_px, ty * native_tile_px, native_tile_px, native_tile_px)
                    tile = pygame.Surface((native_tile_px, native_tile_px), pygame.SRCALPHA)
                    tile.blit(sheet, (0, 0), rect)
                    tile_surfaces_orig.append(tile)
            # Scale to display tile size if different from the sheet's native resolution
            if dg.tile_size != native_tile_px:
                tile_surfaces = [pygame.transform.smoothscale(s, (dg.tile_size, dg.tile_size)) for s in tile_surfaces_orig]
            else:
                tile_surfaces = list(tile_surfaces_orig)
        except Exception:
            tile_surfaces_orig = None
            tile_surfaces = None

    # Fallback to a pygame font renderer (monospace) and glyph cache
    font = pygame.font.SysFont('consolas', dg.tile_size, bold=False)
    # Smaller popup font for damage numbers
    try:
        popup_font = pygame.font.SysFont('consolas', max(10, dg.tile_size // 2), bold=True)
    except Exception:
        popup_font = pygame.font.SysFont(None, max(10, dg.tile_size // 2))
    # Fixed-size font for the level dialog (independent of zoom/tile size)
    level_dialog_font = pygame.font.SysFont('consolas', 13)
    # Same for the crafting dialog; recipe names are drawn bold.
    craft_font = pygame.font.SysFont('consolas', 13)
    craft_bold_font = pygame.font.SysFont('consolas', 13, bold=True)
    # Same again for the skill menu and the tray's cooldown countdown.
    skill_font = pygame.font.SysFont('consolas', 12)
    skill_bold_font = pygame.font.SysFont('consolas', 13, bold=True)
    glyph_cache = {}
    # Keep initial view size in tiles fixed; tile size will change on window resize
    init_view_w = min(20, dg.width)
    init_view_h = min(12, dg.height)

    movement_key_map = {
        pygame.K_UP: (0.0, -1.0),
        pygame.K_w: (0.0, -1.0),
        pygame.K_DOWN: (0.0, 1.0),
        pygame.K_s: (0.0, 1.0),
        pygame.K_LEFT: (-1.0, 0.0),
        pygame.K_a: (-1.0, 0.0),
        pygame.K_RIGHT: (1.0, 0.0),
        pygame.K_d: (1.0, 0.0),
    }
    held_directions = []
    shift_held = False
    inventory_open = False
    # Crafting dialog: opened by clicking the workbench from within 2 tiles,
    # closed by Esc or by walking out of range.
    crafting_open = False
    crafting_expanded = None  # index into RECIPES of the expanded recipe, or None
    # In-game level dialog: shown while the player stands on an exit tile.
    level_dialog_open = False
    level_dialog_scroll = 0
    level_dialog_drag = None  # grab offset within the scrollbar knob while dragging
    # Skill menu: toggled with H, closed by H again or by Esc. The tray below it
    # is always on screen, so it needs no open flag of its own.
    skill_menu_open = False
    skill_menu_group = 0  # index into SKILL_GROUPS of the group on show
    skill_menu_scroll = 0
    skill_menu_drag = None  # grab offset within the scrollbar knob while dragging

    selected_level_idx = None
    if dg.levels:
        selected_level_idx = parse_start_level(dg, start_level)
        if selected_level_idx is None or force_menu:
            selected_level_idx = show_level_selection_menu(screen, dg, clock, font)
            if selected_level_idx == -1:
                pygame.quit()
                return
    
    if selected_level_idx is not None:
        dg.apply_level(selected_level_idx)
    dg.generate_map()
    pygame.display.set_caption(f"RLDungeonGenerator - {dg.get_current_level_name()}")

    running = True
    last_frame_time = time.time()
    while running:
        current_time = time.time()
        delta_time = current_time - last_frame_time
        last_frame_time = current_time
        if delta_time > 0.1:
            delta_time = 0.1

        # Update damage popups
        dg._update_damage_popups(current_time)
        dg._update_skill_cooldowns(current_time)

        # Movement updates: use delta-time based movement so speed is tiles/sec independent of tile_size
        # Apply continuous movement from held keys using `update_movement` which uses `player_speed_pixels`.
        if held_directions:
            sum_dx = sum(d[0] for d in held_directions)
            sum_dy = sum(d[1] for d in held_directions)
            def sign(v):
                return 1 if v > 0 else (-1 if v < 0 else 0)
            mdx = sign(sum_dx)
            mdy = sign(sum_dy)
            if mdx != 0 or mdy != 0:
                dg.update_movement(delta_time, (mdx, mdy))
        else:
            dg.update_movement(delta_time, (0.0, 0.0))

        # Stamina refills between fights; spending it restarts the wait.
        dg.update_stamina(delta_time)
        # Health trickles back while below max.
        dg.update_health_regen(delta_time)

        # Runtime monster spawning: maps generate empty and are populated here. Runs
        # before update_monsters so anything spawned this frame is already indexed and
        # gets its AI update immediately.
        dg.update_spawning(delta_time)

        # Update monsters (aggro & movement)
        dg.update_monsters(delta_time)
        # Advance attacks in progress (attack delays, swings, projectiles) and
        # deal their damage, after everyone has moved this frame.
        dg.update_attacks(delta_time)

        # Pips and level snap instantly; only the XP bar fraction animates.
        dg.player_pips_display = dg.player_pips
        dg.player_level_display = dg.player_level
        # Bar always animates forward at fixed speed. If target is behind current
        # position (pip just rolled over), continue past 1.0 and wrap to 0.
        XP_FILL_SPEED = 1.0  # bar fractions per second
        target_frac = dg.player_xp_fraction
        disp_frac = dg.player_xp_display_fraction
        if disp_frac < target_frac:
            dg.player_xp_display_fraction = min(disp_frac + XP_FILL_SPEED * delta_time, target_frac)
        elif disp_frac > target_frac:
            dg.player_xp_display_fraction = disp_frac + XP_FILL_SPEED * delta_time
            if dg.player_xp_display_fraction >= 1.0:
                dg.player_xp_display_fraction -= 1.0
                dg.player_xp_display_fraction = min(dg.player_xp_display_fraction, target_frac)

        # Update viewport to keep tile count fixed and instead adjust tile size
        pixel_view_w, pixel_view_h = screen.get_size()
        view_w = init_view_w
        view_h = init_view_h

        # Compute the largest integer tile size that fits both dimensions
        desired_tile_w = max(1, pixel_view_w // view_w)
        desired_tile_h = max(1, pixel_view_h // view_h)
        new_tile_size = min(desired_tile_w, desired_tile_h)

        # If tile size changed, update dg.tile_size, rescale tiles and font, and clear glyph cache
        if new_tile_size != dg.tile_size:
            old_tile_size = dg.tile_size
            # Preserve player's tile+fractional offset so they don't appear to move on resize
            try:
                if old_tile_size > 0:
                    frac_x = dg.player_x / old_tile_size - dg.player_col
                    frac_y = dg.player_y / old_tile_size - dg.player_row
                else:
                    frac_x = 0.5
                    frac_y = 0.5
            except Exception:
                frac_x = 0.5
                frac_y = 0.5

            dg.tile_size = new_tile_size
            # Keep movement speed consistent in tiles/sec regardless of pixel tile size
            try:
                dg.player_speed_pixels = dg.player_speed_tiles_per_sec * dg.tile_size
                dg.player_radius = dg.tile_size * 0.375
            except Exception:
                pass
            # Rescale tile surfaces if we have originals
            if tile_surfaces_orig is not None:
                try:
                    tile_surfaces = [pygame.transform.smoothscale(s, (dg.tile_size, dg.tile_size)) for s in tile_surfaces_orig]
                except Exception:
                    tile_surfaces = list(tile_surfaces_orig)
            # Recreate font at new size and clear glyph cache
            try:
                font = pygame.font.SysFont('consolas', dg.tile_size, bold=False)
            except Exception:
                font = pygame.font.SysFont(None, dg.tile_size)
            try:
                popup_font = pygame.font.SysFont('consolas', max(10, dg.tile_size // 2), bold=True)
            except Exception:
                popup_font = pygame.font.SysFont(None, max(10, dg.tile_size // 2))
            glyph_cache.clear()

            # Recompute player pixel coordinates to keep the same tile and fractional offset
            try:
                dg.player_x = (dg.player_col + frac_x) * dg.tile_size
                dg.player_y = (dg.player_row + frac_y) * dg.tile_size
            except Exception:
                # Fallback: center player in its tile
                dg.player_x = (dg.player_col + 0.5) * dg.tile_size
                dg.player_y = (dg.player_row + 0.5) * dg.tile_size

            # Rescale monster pixel positions to match new tile size
            for monster in dg.monsters:
                if 'x' in monster and 'y' in monster:
                    try:
                        m_frac_x = monster['x'] / old_tile_size - monster['col']
                        m_frac_y = monster['y'] / old_tile_size - monster['row']
                        monster['x'] = (monster['col'] + m_frac_x) * dg.tile_size
                        monster['y'] = (monster['row'] + m_frac_y) * dg.tile_size
                        monster['col'] = int(monster['x'] / dg.tile_size)
                        monster['row'] = int(monster['y'] / dg.tile_size)
                    except Exception:
                        monster['x'] = (monster['col'] + 0.5) * dg.tile_size
                        monster['y'] = (monster['row'] + 0.5) * dg.tile_size
                        monster['col'] = monster['col']
                        monster['row'] = monster['row']

        # Compute used pixel area for tiles and center it in the window if extra space exists
        used_w = view_w * dg.tile_size
        used_h = view_h * dg.tile_size
        offset_x = (pixel_view_w - used_w) // 2 if pixel_view_w > used_w else 0
        offset_y = (pixel_view_h - used_h) // 2 if pixel_view_h > used_h else 0

        # Draw background (fill entire window)
        screen.fill((10, 10, 10))

        # Smooth camera: exact float pixel origin of the viewport, clamped to world bounds
        cam_px_f = dg.player_x - view_w * dg.tile_size / 2
        cam_py_f = dg.player_y - view_h * dg.tile_size / 2
        cam_px_f = max(0.0, min(cam_px_f, dg.width * dg.tile_size - view_w * dg.tile_size))
        cam_py_f = max(0.0, min(cam_py_f, dg.height * dg.tile_size - view_h * dg.tile_size))
        cam_tx = int(cam_px_f) // dg.tile_size   # top-left tile
        cam_ty = int(cam_py_f) // dg.tile_size
        ox = int(cam_px_f) % dg.tile_size         # sub-tile pixel shift (0..tile_size-1)
        oy = int(cam_py_f) % dg.tile_size
        cam_pixel_x = cam_tx * dg.tile_size + ox  # integer world-pixel left edge of viewport
        cam_pixel_y = cam_ty * dg.tile_size + oy

        for ty in range(view_h + 1):
            wr = cam_ty + ty
            for tx in range(view_w + 1):
                wc = cam_tx + tx
                x = offset_x + tx * dg.tile_size - ox
                y = offset_y + ty * dg.tile_size - oy
                # Skip tiles that start at or past the viewport edge
                if x >= offset_x + view_w * dg.tile_size or y >= offset_y + view_h * dg.tile_size:
                    continue

                # Handle out-of-bounds areas
                if wr < 0 or wr >= dg.height or wc < 0 or wc >= dg.width:
                    pygame.draw.rect(screen, (10, 10, 10), (x, y, dg.tile_size, dg.tile_size))
                    continue
                    
                ch = dg.dungeon[wr][wc].get_ch()
                tile = dg.dungeon[wr][wc]
                # determine colors and glyph from active level
                if tile.tile_type == DungeonSqr.WALL:  # wall
                    fg = dg.color_wall_fg
                    bg = dg.color_wall_bg
                    glyph = ch
                elif tile.tile_type == DungeonSqr.FLOOR:  # floor
                    fg = dg.color_floor_fg
                    bg = dg.color_floor_bg
                    glyph = ch
                elif tile.tile_type == DungeonSqr.DOOR:  # door
                    fg = (255, 215, 0)
                    bg = (0, 0, 0)
                    glyph = '+'
                elif tile.tile_type == DungeonSqr.BASE_DOOR:  # base structure door
                    fg = dg.color_floor_fg
                    bg = dg.color_floor_bg
                    glyph = ch
                elif tile.tile_type in (DungeonSqr.WORKBENCH, DungeonSqr.SOLID):
                    # Crafting station / solid structure tile: sits on the
                    # ground, so it takes the floor's colors rather than
                    # falling through to the white-on-black default.
                    fg = dg.color_floor_fg
                    bg = dg.color_floor_bg
                    glyph = ch
                elif tile.tile_type == DungeonSqr.EXIT:  # exit
                    fg = dg.color_floor_fg
                    bg = dg.color_floor_bg
                    glyph = ch
                else:
                    fg = (255, 255, 255)
                    bg = (0, 0, 0)
                    glyph = ch

                if not dg.explored[wr][wc]:
                    fg = dg.color_fog_fg
                    bg = dg.color_fog_bg

                if tile_surfaces is not None:
                    # Use a shared glyph index from the tileset for walls/floors and a dedicated one for doors.
                    if glyph in (dg.wall_glyph, dg.floor_glyph):
                        idx = ord(glyph)
                    elif glyph == '+':
                        idx = DOOR_GLYPH_INDEX
                    else:
                        idx = ord(glyph)
                    # Draw background color so walls vs floors are distinguishable.
                    pygame.draw.rect(screen, bg, (x, y, dg.tile_size, dg.tile_size))
                    if idx < len(tile_surfaces):
                        screen.blit(tile_surfaces[idx], (x, y))
                    else:
                        # fallback to a filled rect and rendered glyph
                        pygame.draw.rect(screen, bg, (x, y, dg.tile_size, dg.tile_size))
                        surf = glyph_cache.get((glyph, fg))
                        if surf is None:
                            surf = font.render(glyph, True, fg)
                            glyph_cache[(glyph, fg)] = surf
                        screen.blit(surf, (x, y))
                else:
                    pygame.draw.rect(screen, bg, (x, y, dg.tile_size, dg.tile_size))
                    surf = glyph_cache.get((glyph, fg))
                    if surf is None:
                        surf = font.render(glyph, True, fg)
                        glyph_cache[(glyph, fg)] = surf
                    # center glyph inside tile
                    sw, sh = surf.get_size()
                    screen.blit(surf, (x + (dg.tile_size - sw)//2, y + (dg.tile_size - sh)//2))

        # Draw objects
        for obj in dg.objects:
            obj_row = obj['row']
            obj_col = obj['col']
            if (cam_ty <= obj_row < cam_ty + view_h + 1 and
                    cam_tx <= obj_col < cam_tx + view_w + 1):
                obj_px = (obj_col + 0.5) * dg.tile_size - cam_pixel_x + offset_x
                obj_py = (obj_row + 0.5) * dg.tile_size - cam_pixel_y + offset_y
                ds = obj['type'].get('display_size', 1)
                render_px = ds * dg.tile_size
                x = int(obj_px - render_px / 2)
                y = int(obj_py - render_px / 2)
                glyph_index = obj['type']['glyph_index']
                if tile_surfaces is not None and glyph_index < len(tile_surfaces):
                    if ds != 1:
                        surf = pygame.transform.scale(tile_surfaces[glyph_index], (render_px, render_px))
                    else:
                        surf = tile_surfaces[glyph_index]
                    screen.blit(surf, (x, y))
                else:
                    pygame.draw.rect(screen, (80, 60, 40), (x, y, render_px, render_px))

        # Draw player as a white circle at sub-tile position
        player_px = dg.player_x - cam_pixel_x + offset_x
        player_py = dg.player_y - cam_pixel_y + offset_y
        pygame.draw.circle(screen, (255, 255, 255), (int(player_px), int(player_py)), max(2, dg.tile_size // 3))

        # Draw monsters
        for monster in dg.monsters:
                    # Top-left tile of the monster's N×N footprint
                    monster_row = monster.get('row', int(monster.get('y', 0) / dg.tile_size))
                    monster_col = monster.get('col', int(monster.get('x', 0) / dg.tile_size))
                    m_size = dg._monster_size(monster)
                    # Visible if the footprint's bounding box overlaps the camera view.
                    if (monster_row + m_size > cam_ty and monster_row < cam_ty + view_h + 1 and
                        monster_col + m_size > cam_tx and monster_col < cam_tx + view_w + 1):
                        # Pixel position for smooth movement (center of top-left tile)
                        monster_px = monster.get('x', (monster_col + 0.5) * dg.tile_size) - cam_pixel_x + offset_x
                        monster_py = monster.get('y', (monster_row + 0.5) * dg.tile_size) - cam_pixel_y + offset_y
                        # Top-left corner of the footprint, and its full pixel size.
                        x = int(monster_px - 0.5 * dg.tile_size)
                        y = int(monster_py - 0.5 * dg.tile_size)
                        m_render_px = m_size * dg.tile_size
                        # Pixel center of the whole footprint (for the alert marker).
                        foot_cx = int(monster_px + (m_size - 1) * 0.5 * dg.tile_size)
                        foot_cy = int(monster_py + (m_size - 1) * 0.5 * dg.tile_size)

                        # Use monster glyph from tileset, scaled to the N×N footprint.
                        glyph_index = monster['type']['glyph_index']
                        if tile_surfaces is not None and glyph_index < len(tile_surfaces):
                            if m_size != 1:
                                sprite = pygame.transform.scale(tile_surfaces[glyph_index], (m_render_px, m_render_px))
                            else:
                                sprite = tile_surfaces[glyph_index]
                            screen.blit(sprite, (x, y))
                        else:
                            # Fallback: draw red circle at the footprint center
                            pygame.draw.circle(screen, (255, 0, 0), (foot_cx, foot_cy), max(2, m_render_px // 4))

                        # Outline the monster's hitbox (its N×N tile footprint) in red.
                        pygame.draw.rect(screen, (255, 0, 0), (x, y, m_render_px, m_render_px),
                                         max(1, dg.tile_size // 16))

                        # Draw alert indicator (centered above the footprint) if alerted
                        if monster.get('alerted'):
                            try:
                                ex_surf = popup_font.render('!', True, (255, 0, 0))
                                ex_rect = ex_surf.get_rect(center=(foot_cx, int(monster_py - dg.tile_size * 0.5 - 6)))
                                screen.blit(ex_surf, ex_rect)
                            except Exception:
                                # fallback to a small red rectangle
                                rx = foot_cx - 2
                                ry = int(monster_py - dg.tile_size * 0.5 - 8)
                                pygame.draw.rect(screen, (255, 0, 0), (rx, ry, 4, 6))

        # Draw damage popups (float up and fade over their lifetime)
        for popup in dg.damage_popups:
            popup_row, popup_col = popup['row'], popup['col']
            if (cam_ty <= popup_row < cam_ty + view_h + 1 and
                cam_tx <= popup_col < cam_tx + view_w + 1):
                popup_px = (popup_col + 0.5) * dg.tile_size - cam_pixel_x + offset_x
                # Base Y (just above the monster)
                base_py = (popup_row + 0.5) * dg.tile_size - cam_pixel_y + offset_y - dg.tile_size // 2
                created = popup.get('created_at', current_time)
                expires = popup.get('expires_at', created + 2.0)
                duration = max(0.0001, expires - created)
                age = current_time - created
                progress = min(max(age / duration, 0.0), 1.0)
                # Float distance in pixels (move up by ~1.5 tiles over lifetime)
                float_pixels = dg.tile_size * 1.5
                y_offset = -int(float_pixels * progress)
                popup_text = str(popup['damage'])
                # White smaller text
                try:
                    popup_surf = popup_font.render(popup_text, True, (255, 255, 255))
                except Exception:
                    popup_surf = font.render(popup_text, True, (255, 255, 255))
                # Fade out as it ages
                try:
                    alpha = int(255 * (1.0 - progress))
                    if alpha < 0: alpha = 0
                    if alpha > 255: alpha = 255
                    popup_surf.set_alpha(alpha)
                except Exception:
                    pass
                popup_rect = popup_surf.get_rect(center=(int(popup_px), int(base_py + y_offset)))
                screen.blit(popup_surf, popup_rect)

        # Draw attacks in progress: delay outlines, projectiles, and swings and
        # outward waves with a fading trail.
        draw_attacks(screen, dg, offset_x, offset_y, cam_pixel_x, cam_pixel_y)

        # Draw health and stamina bars
        bar_tile_size = dg.tile_size
        bar_h = bar_tile_size // 4
        health_font = pygame.font.SysFont('consolas', 16, bold=True)

        # Stamina bar (horizontal, yellow, bottom center)
        stamina_tiles = max(1, int(dg.stamina + 24) // 25)  # Round up
        max_stamina_tiles = max(1, (dg.max_stamina + 24) // 25)
        stamina_bar_x = offset_x + (used_w - (max_stamina_tiles * bar_tile_size)) // 2
        stamina_bar_y = offset_y + used_h - bar_h - 10
        for i in range(max_stamina_tiles):
            tile_x = stamina_bar_x + i * bar_tile_size
            if i < stamina_tiles:
                pygame.draw.rect(screen, (200, 200, 0), (tile_x, stamina_bar_y, bar_tile_size, bar_h))
        stamina_text = health_font.render(f'{int(dg.stamina)}', True, (255, 255, 255))
        stamina_text_rect = stamina_text.get_rect(center=(stamina_bar_x + (max_stamina_tiles * bar_tile_size) // 2, stamina_bar_y + bar_h // 2))
        screen.blit(stamina_text, stamina_text_rect)

        # Health bar (horizontal, red, centered just above stamina bar) — fixed 4-tile width
        health_bar_tiles = 4
        health_bar_w = health_bar_tiles * bar_tile_size
        health_bar_x = offset_x + (used_w - health_bar_w) // 2
        health_bar_y = stamina_bar_y - bar_h - 4
        pygame.draw.rect(screen, (80, 0, 0), (health_bar_x, health_bar_y, health_bar_w, bar_h))
        # The red fill is (current / max) of the bar's full length, recomputed
        # every frame so it tracks damage, healing, and max-health changes.
        health_frac = (dg.health / dg.max_health) if dg.max_health > 0 else 0.0
        health_fill_w = int(health_bar_w * min(1.0, max(0.0, health_frac)))
        if health_fill_w > 0:
            pygame.draw.rect(screen, (255, 0, 0), (health_bar_x, health_bar_y, health_fill_w, bar_h))
        health_text = health_font.render(f'{int(dg.health)}', True, (255, 255, 255))
        health_text_rect = health_text.get_rect(center=(health_bar_x + health_bar_w // 2, health_bar_y + bar_h // 2))
        screen.blit(health_text, health_text_rect)

        # XP pips and bar (decorative, purple, top right)
        xp_tiles = 4
        xp_bar_total_w = xp_tiles * bar_tile_size
        xp_bar_x = offset_x + used_w - xp_bar_total_w - 10
        xp_pip_size = (xp_bar_total_w - 9 * 2) // 10
        xp_pip_y = offset_y + 10
        for i in range(10):
            pip_x = xp_bar_x + i * (xp_pip_size + 2)
            pip_color = (150, 0, 200) if i < dg.player_pips_display else (60, 60, 60)
            pygame.draw.rect(screen, pip_color, (pip_x, xp_pip_y, xp_pip_size, xp_pip_size))
        xp_pip_span = 10 * xp_pip_size + 9 * 2
        xp_bar_y = xp_pip_y + xp_pip_size + 4
        pygame.draw.rect(screen, (60, 60, 60), (xp_bar_x, xp_bar_y, xp_pip_span, bar_h))
        fill_w = int(xp_pip_span * dg.player_xp_display_fraction)
        if fill_w > 0:
            pygame.draw.rect(screen, (150, 0, 200), (xp_bar_x, xp_bar_y, fill_w, bar_h))

        # Level number square (top right, left of XP area)
        lvl_sq_size = xp_pip_size + 4 + bar_h
        lvl_sq_x = xp_bar_x - lvl_sq_size - 6
        lvl_sq_y = xp_pip_y
        pygame.draw.rect(screen, (50, 50, 50), (lvl_sq_x, lvl_sq_y, lvl_sq_size, lvl_sq_size))
        pygame.draw.rect(screen, (150, 0, 200), (lvl_sq_x, lvl_sq_y, lvl_sq_size, lvl_sq_size), 2)
        lvl_font = pygame.font.SysFont('consolas', lvl_sq_size * 2 // 3, bold=True)
        lvl_surf = lvl_font.render(str(dg.player_level_display), True, (255, 255, 255))
        lvl_rect = lvl_surf.get_rect(center=(lvl_sq_x + lvl_sq_size // 2, lvl_sq_y + lvl_sq_size // 2))
        screen.blit(lvl_surf, lvl_rect)

        # Draw inventory (hotbar always; full inventory when inventory_open)
        inv_slot_font = pygame.font.SysFont('consolas', 10)
        inv_count_font = pygame.font.SysFont('consolas', 16, bold=True)
        for rect, name, row, col in inventory_layout(dg, offset_x, offset_y, inventory_open):
            # The equipped weapon's slot is light blue; everything else is dark.
            equipped = dg.is_equipped(name)
            pygame.draw.rect(screen, INV_SLOT_EQUIPPED_BG if equipped else INV_SLOT_BG, rect)
            pygame.draw.rect(screen, INV_SLOT_EQUIPPED_BORDER if equipped else INV_SLOT_BORDER,
                             rect, 2 if equipped else 1)
            if row == 0:
                num_surf = inv_slot_font.render(str(col + 1), True, (180, 180, 180))
                screen.blit(num_surf, (rect.right - num_surf.get_width() - 2, rect.y + 2))
                continue
            # Storage slots (below the hotbar): draw the item's glyph with its
            # count centered along the bottom edge, over the glyph.
            if name is None:
                continue
            data = dg.inventory[name]
            glyph = data.get('glyph')
            count = data.get('count', 0)
            if (tile_surfaces is not None and glyph is not None
                    and 0 <= glyph < len(tile_surfaces)):
                item_surf = pygame.transform.smoothscale(
                    tile_surfaces[glyph], (INV_SLOT_SIZE, INV_SLOT_SIZE))
                screen.blit(item_surf, rect.topleft)
            count_surf = inv_count_font.render(str(count), True, (255, 255, 255))
            cx = rect.x + (INV_SLOT_SIZE - count_surf.get_width()) // 2
            cy = rect.bottom - count_surf.get_height() - 2
            # Dark outline so the number stays readable over any glyph.
            outline = inv_count_font.render(str(count), True, (0, 0, 0))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                screen.blit(outline, (cx + dx, cy + dy))
            screen.blit(count_surf, (cx, cy))

        # Skill tray, always on screen in the bottom-right corner. Drawn above the
        # HUD but below the dialogs, so an open dialog covers it — which matches
        # the click order, where the dialogs get first refusal.
        draw_skill_tray(screen, dg, skill_font, tile_surfaces)

        # Level selection dialog, drawn last so it sits on top of the HUD. It is
        # open exactly while the player stands on the exit, so stepping off closes it.
        level_dialog_open = bool(dg.levels) and dg.player_on_exit()
        if level_dialog_open:
            level_dialog_scroll = draw_level_dialog(screen, dg, level_dialog_font, level_dialog_scroll)
        else:
            level_dialog_scroll = 0
            level_dialog_drag = None

        # Crafting dialog, drawn last so it sits above the level dialog and HUD.
        # Walking more than 2 tiles from the bench closes it, mirroring the way
        # stepping off the exit closes the level dialog.
        # Also covers changing level with the menu open: the new map regenerates
        # workbench_pos, so the bench this menu belongs to is simply gone.
        if crafting_open and (dg.workbench_pos is None
                              or not dg.is_workbench_in_reach(*dg.workbench_pos)):
            crafting_open = False
            crafting_expanded = None
        if crafting_open and RECIPES:
            draw_crafting_dialog(screen, dg, craft_font, craft_bold_font,
                                 tile_surfaces, crafting_expanded)
        else:
            crafting_open = False
            crafting_expanded = None

        # Skill menu, drawn last so it sits above every other panel. Unlike the
        # other two it is not tied to a place on the map, so only H or Esc closes it.
        if skill_menu_open and SKILL_GROUPS:
            skill_menu_scroll = draw_skill_menu(
                screen, dg, skill_font, skill_bold_font, tile_surfaces,
                skill_menu_group, skill_menu_scroll)
        else:
            skill_menu_open = False
            skill_menu_scroll = 0
            skill_menu_drag = None

        # Inventory tooltip, drawn after everything so it is never hidden. A dialog
        # sitting over the slot hides the slot, so it suppresses the tooltip too.
        mouse_pos = pygame.mouse.get_pos()
        hovered_item = inventory_item_at(dg, offset_x, offset_y, inventory_open, mouse_pos)
        if hovered_item is not None:
            covering = []
            if skill_menu_open:
                covering.append(skill_menu_layout(
                    screen, skill_font, skill_menu_group, skill_menu_scroll)[0])
            if level_dialog_open:
                covering.append(level_dialog_layout(screen, dg, level_dialog_scroll)[0])
            if crafting_open:
                covering.append(crafting_dialog_layout(screen, craft_font, crafting_expanded)[0])
            if not any(d.collidepoint(mouse_pos) for d in covering):
                draw_inventory_tooltip(screen, craft_font, hovered_item, mouse_pos)

        pygame.display.flip()
        # Update window title with current level
        pygame.display.set_caption(f"RLDungeonGenerator - {dg.get_current_level_name()}")

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEWHEEL:
                # The skill menu is on top, so it gets the wheel first.
                if skill_menu_open:
                    # Scroll the group list (one button per notch); layout clamps it.
                    step = SKILL_GROUP_BUTTON_H + SKILL_GROUP_BUTTON_GAP
                    skill_menu_scroll = skill_menu_layout(
                        screen, skill_font, skill_menu_group,
                        skill_menu_scroll - event.y * step)[3]
                elif level_dialog_open:
                    # Scroll the level list (one button per notch); layout clamps it.
                    step = LEVEL_DIALOG_BUTTON_HEIGHT + LEVEL_DIALOG_BUTTON_GAP
                    level_dialog_scroll = level_dialog_layout(
                        screen, dg, level_dialog_scroll - event.y * step)[3]
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    level_dialog_drag = None
                    skill_menu_drag = None
            elif event.type == pygame.MOUSEMOTION and (level_dialog_drag is not None
                                                       or skill_menu_drag is not None):
                # Dragging the scrollbar knob maps mouse Y onto the scroll range.
                if level_dialog_drag is not None:
                    _d, _c, _b, _s, max_scroll, track, knob = level_dialog_layout(screen, dg, level_dialog_scroll)
                    if track is not None and knob is not None and track.h > knob.h:
                        rel = (event.pos[1] - level_dialog_drag - track.y) / (track.h - knob.h)
                        level_dialog_scroll = int(max(0.0, min(1.0, rel)) * max_scroll)
                if skill_menu_drag is not None:
                    _sd, _sc, _sb, _ss, max_scroll, track, knob = skill_menu_layout(
                        screen, skill_font, skill_menu_group, skill_menu_scroll)[:7]
                    if track is not None and knob is not None and track.h > knob.h:
                        rel = (event.pos[1] - skill_menu_drag - track.y) / (track.h - knob.h)
                        skill_menu_scroll = int(max(0.0, min(1.0, rel)) * max_scroll)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                dialog_hit = False
                if event.button == 3:  # Right click
                    # Right-clicking a weapon in the inventory equips it, or
                    # unequips it when it is already in hand. Non-weapon items
                    # and the hotbar row are inert; toggle_equipped_weapon
                    # ignores anything that isn't an equippable weapon.
                    for rect, name, row, _col in inventory_layout(
                            dg, offset_x, offset_y, inventory_open):
                        if row > 0 and name is not None and rect.collidepoint(event.pos):
                            dg.toggle_equipped_weapon(name)
                            break
                if skill_menu_open and event.button == 1:
                    (sk_dialog, sk_group_content, sk_group_buttons, skill_menu_scroll,
                     _sk_ms, sk_track, sk_knob, sk_skill_content,
                     sk_skill_buttons) = skill_menu_layout(
                        screen, skill_font, skill_menu_group, skill_menu_scroll)
                    # As with the other dialogs, a click anywhere inside is
                    # consumed so it never falls through to an attack.
                    dialog_hit = sk_dialog.collidepoint(event.pos)
                    if dialog_hit:
                        if sk_knob is not None and sk_knob.collidepoint(event.pos):
                            skill_menu_drag = event.pos[1] - sk_knob.y
                        elif sk_track is not None and sk_track.collidepoint(event.pos):
                            skill_menu_drag = sk_knob.h // 2 if sk_knob is not None else 0
                        else:
                            group_clicked = False
                            for rect, i in sk_group_buttons:
                                if rect.collidepoint(event.pos) and sk_group_content.collidepoint(event.pos):
                                    skill_menu_group = i
                                    group_clicked = True
                                    break
                            # Spending a point is gated on having one and on the
                            # skill's level requirement, both checked by
                            # spend_skill_point, so a locked row just does nothing.
                            if not group_clicked:
                                for rect, _icon, name in sk_skill_buttons:
                                    if rect.collidepoint(event.pos) and sk_skill_content.collidepoint(event.pos):
                                        dg.spend_skill_point(name)
                                        break
                if level_dialog_open and not dialog_hit and event.button == 1:
                    dialog, content, buttons, level_dialog_scroll, _ms, track, knob = level_dialog_layout(
                        screen, dg, level_dialog_scroll)
                    # A click anywhere inside the dialog is consumed, so it never
                    # falls through to an attack on the map underneath.
                    dialog_hit = dialog.collidepoint(event.pos)
                    if dialog_hit:
                        if knob is not None and knob.collidepoint(event.pos):
                            level_dialog_drag = event.pos[1] - knob.y
                        elif track is not None and track.collidepoint(event.pos):
                            level_dialog_drag = knob.h // 2 if knob is not None else 0
                        else:
                            for rect, i in buttons:
                                if rect.collidepoint(event.pos) and content.collidepoint(event.pos):
                                    # The current level's button is inert.
                                    if i != dg.current_level_index:
                                        sounds.play(sounds.PORTAL_SOUND)
                                        dg.go_to_level(i)
                                        held_directions.clear()
                                        level_dialog_scroll = 0
                                        level_dialog_drag = None
                                    break
                if crafting_open and not dialog_hit and event.button == 1:
                    c_dialog, c_content, c_buttons, c_craft = crafting_dialog_layout(
                        screen, craft_font, crafting_expanded)
                    # As with the level dialog, a click anywhere inside is
                    # consumed so it never falls through to an attack.
                    dialog_hit = c_dialog.collidepoint(event.pos)
                    if dialog_hit:
                        # Craft first: the button sits inside the expanded
                        # recipe's rect, which would otherwise collapse it.
                        if c_craft is not None and c_craft.collidepoint(event.pos):
                            dg.craft_recipe(crafting_expanded)
                        else:
                            for rect, i in c_buttons:
                                if rect.collidepoint(event.pos) and c_content.collidepoint(event.pos):
                                    # Clicking the expanded recipe collapses it.
                                    crafting_expanded = None if crafting_expanded == i else i
                                    break
                if not dialog_hit and event.button == 1:
                    # Inventory slots absorb clicks, so clicking one never attacks
                    # the tiles behind it.
                    dialog_hit = any(
                        rect.collidepoint(event.pos)
                        for rect, _name, _row, _col in inventory_layout(
                            dg, offset_x, offset_y, inventory_open))
                if not dialog_hit and event.button == 1:
                    tray_panel, tray_slots = skill_tray_layout(screen)
                    # The tray absorbs clicks too, so clicking it never attacks
                    # the tiles behind it.
                    dialog_hit = tray_panel.collidepoint(event.pos)
                    if dialog_hit:
                        for slot, skill in zip(tray_slots, dg.usable_skills()):
                            if not slot.collidepoint(event.pos):
                                continue
                            name = skill['name']
                            # A skill still cooling down cannot be armed.
                            if dg.skill_cooldown_remaining(name) > 0.0:
                                break
                            # Only one skill is armed at a time, and clicking the
                            # armed one puts it away.
                            dg.active_skill_name = None if dg.active_skill_name == name else name
                            break
                if not dialog_hit and event.button == 1:  # Left click
                    target = dg.screen_to_tile(event.pos[0], event.pos[1], cam_tx, cam_ty, offset_x - ox, offset_y - oy, view_w + 1, view_h + 1)
                    if target is not None and dg.is_workbench_in_reach(*target):
                        # Close enough to use the bench: craft instead of attack.
                        crafting_open = True
                        crafting_expanded = None
                    elif target is not None:
                        tr, tc = target
                        # Aim at the exact cursor position, in tile units.
                        aim_row = (event.pos[1] - offset_y + cam_pixel_y) / dg.tile_size
                        aim_col = (event.pos[0] - offset_x + cam_pixel_x) / dg.tile_size
                        # Trace a line of tiles from player to clicked tile and look
                        # for the first monster on that ray. If found, retarget
                        # the attack to that monster's center.
                        line_tiles = dg.bresenham_line(dg.player_row, dg.player_col, tr, tc)
                        chosen = None
                        # skip the first tile because it's the player's tile
                        for (lr, lc) in line_tiles[1:]:
                            for m in dg.monsters:
                                if m.get('row') == lr and m.get('col') == lc:
                                    cx, cy = dg._monster_center(m)
                                    chosen = (cy / dg.tile_size, cx / dg.tile_size)
                                    break
                            if not chosen:
                                for obj in dg.objects:
                                    if obj['row'] == lr and obj['col'] == lc:
                                        chosen = (lr + 0.5, lc + 0.5)
                                        break
                            if chosen:
                                break

                        if chosen is not None:
                            aim_row, aim_col = chosen

                        dg.perform_player_attack(aim_row, aim_col)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    # Esc dismisses one menu at a time, topmost first, and only
                    # quits the game when there is no menu left to dismiss.
                    if skill_menu_open:
                        skill_menu_open = False
                        skill_menu_drag = None
                    elif crafting_open:
                        crafting_open = False
                        crafting_expanded = None
                    else:
                        running = False
                elif event.key == pygame.K_LSHIFT or event.key == pygame.K_RSHIFT:
                    shift_held = True
                    dg.player_speed_pixels = 7.0 * dg.tile_size
                elif event.key == pygame.K_TAB:
                    inventory_open = not inventory_open
                elif event.key == pygame.K_h:
                    skill_menu_open = not skill_menu_open
                    if not skill_menu_open:
                        skill_menu_drag = None
                else:
                    direction = movement_key_map.get(event.key)
                    if direction is not None and direction not in held_directions:
                        held_directions.append(direction)
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_LSHIFT or event.key == pygame.K_RSHIFT:
                    shift_held = False
                    dg.player_speed_pixels = 3.0 * dg.tile_size
                else:
                    direction = movement_key_map.get(event.key)
                    if direction is not None and direction in held_directions:
                        held_directions.remove(direction)
            elif event.type == pygame.VIDEORESIZE:
                # Recreate the window surface to the new size while keeping RESIZABLE
                try:
                    screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                except Exception:
                    pass

        # Cap framerate and allow high-res timers
        clock.tick(60)

    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="RLDungeonGenerator with optional tcod rendering")
    parser.add_argument("--width", type=int, default=150, help="Dungeon width in tiles")
    parser.add_argument("--height", type=int, default=80, help="Dungeon height in tiles")
    parser.add_argument("--ascii", action="store_true", help="Print ASCII map to console instead of opening a window")
    parser.add_argument("--gui", action="store_true", help="Force GUI mode even in headless environments")
    parser.add_argument("--menu", action="store_true", help="Always show level selection menu (even in VS Code)")
    parser.add_argument("--level", type=str, help="Select a level by index or name and skip the level menu.")
    args = parser.parse_args()

    dg = RLDungeonGenerator(args.width, args.height)
    
    try:
        if args.ascii:
            # Go straight to a level if available, otherwise generate procedurally
            if dg.levels:
                selected_level_idx = parse_start_level(dg, args.level)
                if selected_level_idx is None:
                    selected_level_idx = 0
                dg.apply_level(selected_level_idx)
                dg.generate_map()
            else:
                dg.generate_map()
            dg.print_map()
        else:
            # Prefer pygame renderer if available
            if pygame is not None:
                render_with_pygame(dg, args.gui, args.menu, args.level)
            else:
                render_with_tcod(dg)
    except Exception:
        traceback.print_exc()
        try:
            input("Press Enter to exit...")
        except Exception:
            pass

if __name__ == "__main__":
    main()
