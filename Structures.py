# Structure placement for RLDungeonGenerator.
#
# A structure is a fixed arrangement of tiles stored in its own text file in the
# structures/ folder. The file name is the structure's name in lowercase with
# spaces turned into underscores ("Viking Graveyard" -> viking_graveyard.txt).
#
# File format:
#   - Lines starting with '#' are comments.
#   - "X = Object Name" lines form the legend: each grid character maps to an
#     object defined in objects.py. Each file has its own legend.
#   - Every other non-blank line is a row of the grid. '.' leaves the existing
#     terrain untouched; shorter rows are padded with '.'.
#
# Levels list the structures they want under the 'structures' key in levels.py.
# Each entry names a structure, the placement method, and that method's values:
#   {'name': 'Base', 'method': 'fixed', 'offset': (0, 0), 'spawn': True}
#   {'name': 'Viking Graveyard', 'method': 'random', 'count': 2}
#
# This module never imports RLDungeonGenerator (the main script); it works only
# through the generator object passed in as `dg`, which must provide
# stamp_structure(), dungeon, width, height and structure_footprints.

import os
import random
import re

try:
    from .objects import OBJECT_TYPES
except ImportError:
    from objects import OBJECT_TYPES

STRUCTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'structures')

# Grid character meaning "leave the terrain under this cell as it is".
EMPTY_CELL = '.'

_OBJECTS_BY_NAME = {ot['name']: ot for ot in OBJECT_TYPES}
_LEGEND_LINE = re.compile(r'^(\S)\s*=\s*(.+?)\s*$')
_cache = {}


def structure_path(name):
    """Path of the file that holds structure *name*."""
    filename = re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_') + '.txt'
    return os.path.join(STRUCTURES_DIR, filename)


def parse_structure(name, text, source='<string>'):
    """Parse structure file *text* into a structure dict.

    Returns {'name', 'rows', 'legend', 'height', 'width'}, where 'rows' is a
    list of equal-length strings and 'legend' maps each grid character to its
    object type dict. Raises ValueError for a legend name missing from
    objects.py, a grid character with no legend entry, or an empty grid.
    """
    legend = {}
    rows = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        match = _LEGEND_LINE.match(line)
        if match and not rows:
            ch, obj_name = match.groups()
            if ch == EMPTY_CELL:
                raise ValueError(f"{source}:{lineno}: '{EMPTY_CELL}' is reserved for empty cells")
            obj = _OBJECTS_BY_NAME.get(obj_name)
            if obj is None:
                raise ValueError(f"{source}:{lineno}: '{obj_name}' is not an object in objects.py")
            legend[ch] = obj
            continue
        rows.append((lineno, line))

    if not rows:
        raise ValueError(f"{source}: structure '{name}' has no grid")

    width = max(len(line) for _, line in rows)
    grid = []
    for lineno, line in rows:
        for ch in line:
            if ch != EMPTY_CELL and ch not in legend:
                raise ValueError(f"{source}:{lineno}: grid character '{ch}' has no legend entry")
        grid.append(line.ljust(width, EMPTY_CELL))

    return {
        'name': name,
        'rows': grid,
        'legend': legend,
        'height': len(grid),
        'width': width,
    }


def load_structure(name):
    """Load (and cache) structure *name* from its file in structures/."""
    structure = _cache.get(name)
    if structure is None:
        path = structure_path(name)
        with open(path, encoding='utf-8') as f:
            structure = parse_structure(name, f.read(), source=path)
        _cache[name] = structure
    return structure


# --- Placement methods -------------------------------------------------------

def place_fixed(dg, name, offset=(0, 0), spawn=False):
    """Method 1: place structure *name* at a set place.

    *offset* is (rows, cols) from the center of the map to the center of the
    structure; (0, 0) centers it. Tiles that would fall off the map are skipped.
    Returns the placed footprint (r0, c0, r1, c1).
    """
    structure = load_structure(name)
    d_row, d_col = offset
    top = dg.height // 2 + d_row - structure['height'] // 2
    left = dg.width // 2 + d_col - structure['width'] // 2
    if (top < 0 or left < 0 or top + structure['height'] > dg.height
            or left + structure['width'] > dg.width):
        print(f"[Structures] Warning: '{name}' at offset {offset} does not fit on the "
              f"{dg.width}x{dg.height} map; the part off the map is skipped.")
    return dg.stamp_structure(structure, top, left, spawn=spawn)


def place_random(dg, name, count=1, spawn=False, attempts=500):
    """Method 2: place *count* copies of structure *name* at random spots.

    A spot is accepted only if every tile of the structure's bounding box is
    floor, inside the map's outer border, and at least one tile away from every
    structure already placed. Prints a warning if fewer than *count* fit.
    Returns the list of placed footprints.
    """
    structure = load_structure(name)
    h, w = structure['height'], structure['width']
    max_top = dg.height - 1 - h   # keep clear of the 1-tile map border
    max_left = dg.width - 1 - w
    placed = []
    if max_top >= 1 and max_left >= 1:
        tries = 0
        while len(placed) < count and tries < attempts * count:
            tries += 1
            top = random.randint(1, max_top)
            left = random.randint(1, max_left)
            if _fits(dg, top, left, h, w):
                placed.append(dg.stamp_structure(structure, top, left, spawn=spawn))
    if len(placed) < count:
        print(f"[Structures] Warning: placed {len(placed)} of {count} '{name}' "
              f"(no room left on the {dg.width}x{dg.height} map).")
    return placed


def _fits(dg, top, left, h, w):
    """True if an h x w box at (top, left) is all floor and clear of structures."""
    bottom, right = top + h - 1, left + w - 1
    for r0, c0, r1, c1 in dg.structure_footprints:
        # Grow the existing footprint by one tile so structures never touch.
        if top <= r1 + 1 and bottom >= r0 - 1 and left <= c1 + 1 and right >= c0 - 1:
            return False
    for r in range(top, bottom + 1):
        row = dg.dungeon[r]
        for c in range(left, right + 1):
            if row[c].tile_type != 'floor':
                return False
    return True


METHODS = {
    'fixed': place_fixed,
    'random': place_random,
}


def place_level_structures(dg, entries):
    """Place every structure a level lists, fixed ones first so random ones
    are placed around them."""
    ordered = sorted(entries or [], key=lambda e: e.get('method') != 'fixed')
    for entry in ordered:
        params = dict(entry)
        name = params.pop('name')
        method_name = params.pop('method', 'fixed')
        method = METHODS.get(method_name)
        if method is None:
            raise ValueError(f"Structure '{name}': unknown placement method '{method_name}' "
                             f"(expected one of {sorted(METHODS)})")
        method(dg, name, **params)
