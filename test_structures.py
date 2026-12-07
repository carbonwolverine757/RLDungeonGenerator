"""Headless checks for structure generation (Structures.py + structures/).

Generates each level that lists structures and checks that every structure is
built where it should be, that the Base still behaves like the old hard-coded
one, and that nothing spawns inside a structure. Run: python test_structures.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import RLDungeonGenerator as M
from RLDungeonGenerator import RLDungeonGenerator as DG, DungeonSqr
import Structures
from levels import LEVELS

FRAME = 1.0 / 60.0
LEVEL_IDX = {lv['name']: i for i, lv in enumerate(LEVELS)}
fails = []

def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)

def make(level_name, w=150, h=80):
    dg = DG(w, h)
    dg.apply_level(LEVEL_IDX[level_name])
    dg.generate_map()
    return dg

def show(dg, footprint, structure):
    """Print a footprint using the structure's own legend letters."""
    glyph_to_ch = {chr(obj['glyph_index']): ch for ch, obj in structure['legend'].items()}
    r0, c0, r1, c1 = footprint
    for r in range(r0, r1 + 1):
        print("       " + ''.join(glyph_to_ch.get(dg.dungeon[r][c].glyph, '.')
                                  for c in range(c0, c1 + 1)))

def tiles_with(dg, footprint, obj_name):
    glyph = chr(Structures._OBJECTS_BY_NAME[obj_name]['glyph_index'])
    r0, c0, r1, c1 = footprint
    return [(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)
            if dg.dungeon[r][c].glyph == glyph]

def overlaps(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]

print("=== 1. Every structure file loads ===")
files = sorted(f for f in os.listdir(Structures.STRUCTURES_DIR) if f.endswith('.txt'))
structures = {}
for f in files:
    name = f[:-4].replace('_', ' ').title()
    try:
        s = Structures.load_structure(name)
        structures[name] = s
        check(all(len(row) == s['width'] for row in s['rows']),
              f"{f}: {s['height']}x{s['width']}, legend {sorted(s['legend'])}")
    except Exception as e:
        check(False, f"{f}: {e}")
used = {e['name'] for lv in LEVELS for e in lv.get('structures', [])}
for name in sorted(used):
    check(os.path.exists(Structures.structure_path(name)), f"levels.py's '{name}' has a file")

print("\n=== 2. Bad files are rejected ===")
for text, why in [("X = Not An Object\nX", "unknown object name"),
                  ("W = Base Wall\nWQW", "grid character without legend"),
                  ("W = Base Wall\n", "no grid")]:
    try:
        Structures.parse_structure('bad', text)
        check(False, f"{why} raises ValueError")
    except ValueError as e:
        check(True, f"{why} raises ValueError ({e})")
try:
    Structures.place_level_structures(None, [{'name': 'Base', 'method': 'teleport'}])
    check(False, "unknown method raises ValueError")
except ValueError:
    check(True, "unknown method raises ValueError")

print("\n=== 3. Base on every openspace level matches the old hard-coded one ===")
for lv in LEVELS:
    if not lv.get('openspace'):
        continue
    dg = make(lv['name'])
    base = dg.structure_footprints[0]
    cr, cc = dg.height // 2, dg.width // 2
    ok = (base == (cr - 3, cc - 3, cr + 3, cc + 3)
          and (dg.player_row, dg.player_col) == (cr, cc)
          and dg.exit_pos == (cr + 2, cc - 2)
          and dg.workbench_pos == (cr - 2, cc + 2)
          and dg.dungeon[cr][cc + 3].tile_type == DungeonSqr.BASE_DOOR
          and dg.dungeon[cr + 2][cc - 2].tile_type == DungeonSqr.EXIT
          and dg.dungeon[cr - 3][cc].tile_type == DungeonSqr.WALL)
    check(ok, f"{lv['name']}: base at center, player/exit/workbench/door in place")
dg = make('Meadows')
show(dg, dg.structure_footprints[0], structures['Base'])

print("\n=== 4. Room-and-corridor levels are unchanged ===")
dg = make('Burial Chambers')
check(dg.structure_footprints == [], "no structures on Burial Chambers")
check(dg.exit_pos is not None and dg.dungeon[dg.exit_pos[0]][dg.exit_pos[1]].tile_type == DungeonSqr.EXIT,
      f"exit placed by place_exit ({dg.exit_pos})")

print("\n=== 5. Random structures: counts, spacing, floor only ===")
for level, name, count in [('Meadows', 'Viking Graveyard', 2), ('Black Forest', 'Black Forest Ruins', 4)]:
    for trial in range(5):
        dg = make(level)
        fps = dg.structure_footprints
        if len(fps) != 1 + count:
            check(False, f"{level} trial {trial}: {len(fps)} footprints, expected {1 + count}")
            break
        grown = [(r0 - 1, c0 - 1, r1 + 1, c1 + 1) for r0, c0, r1, c1 in fps]
        touching = [(i, j) for i in range(len(fps)) for j in range(i + 1, len(fps))
                    if overlaps(grown[i], fps[j])]
        border = [fp for fp in fps if fp[0] < 1 or fp[1] < 1
                  or fp[2] > dg.height - 2 or fp[3] > dg.width - 2]
        if touching or border:
            check(False, f"{level} trial {trial}: touching {touching}, on border {border}")
            break
    else:
        check(True, f"{level}: Base + {count} {name} in 5 maps, none touching, none on the border")
    s = structures[name]
    show(dg, fps[1], s)
    stones = sum(len(tiles_with(dg, fp, obj['name'])) for fp in fps[1:]
                 for obj in s['legend'].values())
    expected = count * sum(row.count(ch) for row in s['rows'] for ch in s['legend'])
    check(stones == expected, f"{level}: every {name} tile built ({stones}/{expected})")

print("\n=== 6. Boss altars at their fixed offset ===")
for level, name, altar in [('Eikthyr Bossfight', 'Eikthyr Altar', 'Eikthyr Summoning Altar'),
                           ('The Elder Bossfight', 'Elder Altar', 'Elder Summoning Altar')]:
    dg = make(level)
    s = structures[name]
    fp = dg.structure_footprints[1]
    top = dg.height // 2 - 20 - s['height'] // 2
    left = dg.width // 2 - s['width'] // 2
    check(fp[:2] == (top, left), f"{level}: {name} top-left at {(top, left)} (got {fp[:2]})")
    altars = tiles_with(dg, fp, altar)
    check(altars and all(dg.dungeon[r][c].tile_type == DungeonSqr.SOLID for r, c in altars),
          f"{level}: {len(altars)} solid {altar} tile(s)")
    show(dg, fp, s)

print("\n=== 7. Structure tiles block and stay out of self.objects ===")
dg = make('Meadows')
stone = tiles_with(dg, dg.structure_footprints[1], 'Standing Stone')[0]
check(not dg.is_walkable(*stone), "player can't walk through a Standing Stone")
check(dg._blocks_projectile(*stone), "Standing Stone stops projectiles")
dg._rebuild_static_blocked()
check(dg._static_blocked[stone[0]][stone[1]], "monsters can't path through a Standing Stone")
names = {o['type']['name'] for o in dg.objects}
tile_names = {n for n, ot in Structures._OBJECTS_BY_NAME.items() if 'tile_type' in ot}
check(not names & tile_names,
      f"no structure tile scattered as an object (objects: {sorted(names)})")
inside = [o for o in dg.objects if dg._in_structure(o['row'], o['col'])]
check(not inside, f"no tree/rock inside any structure ({len(inside)})")

print("\n=== 8. No monster spawns inside a structure ===")
for level in ('Meadows', 'Black Forest'):
    dg = make(level)
    for _ in range(int(200 / FRAME)):
        dg.update_spawning(FRAME)
    bad = [m for m in dg.monsters
           for i in range(dg._monster_size(m)) for j in range(dg._monster_size(m))
           if dg._in_structure(m['row'] + i, m['col'] + j)]
    check(len(dg.monsters) > 0 and not bad,
          f"{level}: {len(dg.monsters)} monsters, {len(bad)} inside a structure")

print("\n=== 9. Small map: random structures that don't fit warn, don't crash ===")
dg = make('Meadows', 30, 20)
check(len(dg.structure_footprints) >= 1, f"base still placed ({len(dg.structure_footprints)} structures)")

print("\n" + "=" * 50)
if fails:
    print(f"{len(fails)} FAILURE(S):")
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("ALL CHECKS PASSED")
