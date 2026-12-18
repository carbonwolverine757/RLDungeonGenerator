# Monster attack definitions for RLDungeonGenerator
#
# Each monster attack is a dict describing the *shape* of an attack. How hard it
# hits and how often it can be used are set per monster, in that monster's
# 'attacks' list in monsters.py, so one attack shape can be shared by several
# monsters at different strengths.
#
# The geometry keys are spelled and behave exactly as they do in weapons.py and
# skills.py, with the monster's footprint center standing in for the player:
# - name: display name, and the key monsters.py refers to
# - range: maximum distance (in tiles) from the monster's center to the attack
#   centroid. The attack is always aimed at the player, so the centroid sits on
#   the player when they are closer than this, and on the line toward them
#   otherwise.
#   NOTE: a range of 0 disables clamping entirely, so the centroid lands on the
#   player at any distance. Small values like 0.1 pin the centroid to the
#   monster itself, making a melee cone that reaches 'area' tiles.
# - area: radius (in tiles) of the attack arc drawn from the centroid. The
#   player is hit if the arc touches their hitbox, even partly.
# - angle: arc spread in degrees (centered on the direction to the player).
#   360 or more is a full disc, ignoring direction.
# - attack_type, attack_delay, swing_speed, projectile_speed, effect_speed:
#   when and how the attack travels; documented in weapons.py. The attack is
#   aimed at where the player stood when the monster started it, and the
#   monster stands still until it goes off, so the player can step out of the
#   outline drawn during attack_delay.
#
# A monster only starts an attack whose arc would reach the player where they
# stand (see RLDungeonGenerator._monster_try_attack), so range + area is the
# real reach. Whether it lands depends on where the player is when it arrives.
# Areas are measured from the monster's *center*: a 1x1 monster's center is half
# a tile from its edge, a 4x4 monster's is two tiles.
#
# Each attack's sounds live in Sound_Sourcebook.py (MONSTER_ATTACK_SOUNDS),
# shared by every monster that uses it; add an entry there when adding one here.

MONSTER_ATTACKS = [
    # Meadows
    {
        'name': 'Gore',
        'range': 0.1,
        'area': 1.5,
        'angle': 60.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 0.5,
        'swing_speed': 300.0,
    },
    {
        'name': 'Bite',
        'range': 0.1,
        'area': 1.2,
        'angle': 45.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 0.35,
        'effect_speed': 10.0,
    },
    {
        'name': 'Claw',
        'range': 0.1,
        'area': 1.5,
        'angle': 90.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 0.4,
        'swing_speed': 360.0,
    },
    {
        # A thrown stone: lands on the player from up to 8 tiles away.
        'name': 'Rock Throw',
        'range': 8.0,
        'area': 0.5,
        'angle': 360.0,
        'attack_type': 'Ranged AOE',
        'attack_delay': 0.5,
        'projectile_speed': 10.0,
        'effect_speed': 8.0,
    },
    # Black Forest
    {
        'name': 'Bone Slash',
        'range': 0.1,
        'area': 1.8,
        'angle': 90.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 0.5,
        'swing_speed': 300.0,
    },
    # Swamps
    {
        'name': 'Heavy Slash',
        'range': 0.1,
        'area': 2.0,
        'angle': 120.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 0.8,
        'swing_speed': 240.0,
    },
    {
        'name': 'Slash',
        'range': 0.1,
        'area': 1.8,
        'angle': 90.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 0.5,
        'swing_speed': 300.0,
    },
    # Eikthyr (4x4: his center is 2 tiles from his edge)
    {
        'name': 'Lightning Stomp',
        'range': 0.1,
        'area': 5.0,
        'angle': 360.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 1.0,
        'effect_speed': 8.0,
    },
    {
        'name': 'Antler Sweep',
        'range': 0.1,
        'area': 4.0,
        'angle': 120.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 0.8,
        'swing_speed': 240.0,
    },
    {
        'name': 'Lightning Bolt',
        'range': 15.0,
        'area': 1.5,
        'angle': 360.0,
        'attack_type': 'Ranged AOE',
        'attack_delay': 0.7,
        'projectile_speed': 18.0,
        'effect_speed': 8.0,
    },
    {
        'name': 'Fader Fire Breath',
        'range': 2.0,
        'area': 17.0,
        'angle': 10.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 3.0,
        'effect_speed': 20.0,
    },
    {
        'name': 'Fader Fissure',
        'range': 50.0,
        'area': 2.0,
        'angle': 360.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 5.0,
        'effect_speed': 15.0,
    },
    {
        'name': 'Watcher Bolt',
        'range': 32.0,
        'area': 1.5,
        'angle': 4.0,
        'attack_type': 'Ranged Arrow',
        'attack_delay': 0.5,
        'projectile_speed': 25.0,
        'effect_speed': 25.0,
    },
    {
        'name': 'Watcher Jaw Trap',
        'range': 15.0,
        'area': 0.6,
        'angle': 360.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 1.5,
        'effect_speed': 10.0,
    },
    {
        'name': 'Nightlurker Bite',
        'range': 0.1,
        'area': 8.0,
        'angle': 45.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 1.6,
        'effect_speed': 15.0,
    },
    {
        'name': 'Nightlurker Claw 1',
        'range': 0.1,
        'area': 10.0,
        'angle': 60.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 2.2,
        'swing_speed': 60.0,
    },
    {
        'name': 'Nightlurker Claw 2',
        'range': 0.1,
        'area': 10.0,
        'angle': 60.0,
        'attack_type': 'Melee Swing',
        'attack_delay': 2.2,
        'swing_speed': 60.0,
    },
    {
        'name': 'Nightlurker Horns',
        'range': 0.1,
        'area': 8.0,
        'angle': 35.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 1.3,
        'effect_speed': 7.0,
    },
    {
        'name': 'Nightlurker Tail',
        'range': 0.1,
        'area': 15.0,
        'angle': 10.0,
        'attack_type': 'Melee AOE',
        'attack_delay': 1.4,
        'effect_speed': 25.0,
    },
]
