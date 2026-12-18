# Sound Sourcebook: the single reference for every sound effect in the game.
#
# Every sound below is a filename in assets/Sounds/. Change a filename here to
# change what plays; nothing else in the codebase knows where sound files live.
# Until a specific sound is chosen, entries use DEFAULT_SOUND.
#
# Attacks have three stages, each with its own sound:
#   'start'    the attack is committed (the click, or a monster beginning its
#              windup), at the start of its attack_delay
#   'execute'  the attack_delay is over and the attack goes off
#   'hit'      the attack touches something; plays once per attack, however
#              many targets it catches
# Any stage set to None is silent.
#
# A name missing from a table still plays DEFAULT_SOUND (and logs a warning
# once), so a new weapon, skill, monster or object is never silent by accident.
#
# Sound is off until init() is called. Only the game window calls it, so the
# headless tests stay silent.

import logging
import os

try:
    import pygame
except Exception:  # pragma: no cover - pygame is optional for headless use
    pygame = None

# --- Files -------------------------------------------------------------------

SOUNDS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'Sounds')
DEFAULT_SOUND = 'slash_1.mp3'

AGGRO_BOAR = 'monster_aggro.mp3'
ATTACK_BITE_1 = 'chomp.mp3'
ATTACK_IMPACT_2 = 'impact_2.mp3'

# Channels the mixer may use at once, so overlapping sounds don't cut each
# other off.
MIXER_CHANNELS = 32


def _attack(start=DEFAULT_SOUND, execute=DEFAULT_SOUND, hit=DEFAULT_SOUND):
    """The three sounds of one attack."""
    return {'start': start, 'execute': execute, 'hit': hit}


# --- Attacks: weapons (one entry per weapon in weapons.py) -------------------

WEAPON_SOUNDS = {
    'Unarmed':        _attack(hit=ATTACK_IMPACT_2),
    'Flint Spear':    _attack(hit=ATTACK_IMPACT_2),
    'Bronze Spear':   _attack(hit=ATTACK_IMPACT_2),
    'Iron Spear':     _attack(hit=ATTACK_IMPACT_2),
    'Bronze Sword':   _attack(hit=ATTACK_IMPACT_2),
    'Iron Sword':     _attack(hit=ATTACK_IMPACT_2),
    'Bronze Axe':     _attack(hit=ATTACK_IMPACT_2),
    'Iron Axe':       _attack(hit=ATTACK_IMPACT_2),
    'Crude Bow':      _attack(hit=ATTACK_IMPACT_2),
    'Finewood Bow':   _attack(hit=ATTACK_IMPACT_2),
    'Skull Splittur': _attack(hit=ATTACK_IMPACT_2),
    'Krom':           _attack(hit=ATTACK_IMPACT_2),
    'Slayer':         _attack(hit=ATTACK_IMPACT_2),
    'Arbalest':       _attack(hit=ATTACK_IMPACT_2),
    'Nord Sledge':    _attack(hit=ATTACK_IMPACT_2),
}

# --- Attacks: skills (one entry per skill in skills.py) ----------------------

SKILL_SOUNDS = {
    # Fire
    'Fire Bolt':        _attack(),
    'Scorch':           _attack(),
    'Fireball':         _attack(),
    'Immolate':         _attack(),
    # Ice
    'Frost Bolt':       _attack(),
    'Ice Shard':        _attack(),
    'Frigid Blast':     _attack(),
    'Ice Bolt':         _attack(),
    # Shock
    'Zap':              _attack(),
    'Shocking Bolt':    _attack(),
    'Static Discharge': _attack(),
    'Lightning Bolt':   _attack(),
}

# --- Attacks: monsters (one entry per attack in monster attacks.py) ----------
# Keyed by attack shape, so every monster using 'Slash' shares its sounds.

MONSTER_ATTACK_SOUNDS = {
    'Gore':            _attack(),
    'Bite':            _attack(hit=ATTACK_BITE_1),
    'Claw':            _attack(),
    'Rock Throw':      _attack(),
    'Bone Slash':      _attack(),
    'Heavy Slash':     _attack(),
    'Slash':           _attack(),
    'Lightning Stomp': _attack(),
    'Antler Sweep':    _attack(),
    'Lightning Bolt':  _attack(),
}

# --- Death / destroyed --------------------------------------------------------

PLAYER_DEATH_SOUND = DEFAULT_SOUND

# One entry per monster in monsters.py.
MONSTER_DEATH_SOUNDS = {
    'Boar':            DEFAULT_SOUND,
    'Greyling':        DEFAULT_SOUND,
    'Neck':            DEFAULT_SOUND,
    'Skeleton':        DEFAULT_SOUND,
    'Draugr':          DEFAULT_SOUND,
    'Eikthyr':         DEFAULT_SOUND,
    'Seeker':          DEFAULT_SOUND,
    'Charred Warrior': DEFAULT_SOUND,
    'Barka':           DEFAULT_SOUND,
    'Gammeltroll':     DEFAULT_SOUND,
}

# One entry per destructible object in objects.py. Structure tiles can't be
# destroyed, so they have none.
OBJECT_DESTROYED_SOUNDS = {
    'Beech Tree': DEFAULT_SOUND,
    'Rock':       DEFAULT_SOUND,
    'Cave Rock':  DEFAULT_SOUND,
}

# --- Crafting -----------------------------------------------------------------

CRAFT_SOUND = DEFAULT_SOUND

# --- Skills and levels --------------------------------------------------------

SKILL_POINT_SOUND = DEFAULT_SOUND  # a point is spent in the skill menu
LEVEL_UP_SOUND = DEFAULT_SOUND     # the player gains a level

# --- Portals ------------------------------------------------------------------

PORTAL_SOUND = DEFAULT_SOUND  # a level is picked in the level selection dialog

# --- Other interactions -------------------------------------------------------

# Plays when a monster becomes aggroed on the player. One entry per monster.
MONSTER_AGGRO_SOUNDS = {
    'Boar':            DEFAULT_SOUND,
    'Greyling':        DEFAULT_SOUND,
    'Neck':            DEFAULT_SOUND,
    'Skeleton':        DEFAULT_SOUND,
    'Draugr':          DEFAULT_SOUND,
    'Eikthyr':         DEFAULT_SOUND,
    'Seeker':          DEFAULT_SOUND,
    'Charred Warrior': DEFAULT_SOUND,
    'Barka':           DEFAULT_SOUND,
    'Gammeltroll':     DEFAULT_SOUND,
}


# --- Lookups ------------------------------------------------------------------

_warned = set()


def _missing(table_name, name):
    key = (table_name, name)
    if key not in _warned:
        _warned.add(key)
        logging.warning("No sound declared for %r in %s; using %s", name, table_name, DEFAULT_SOUND)


def player_attack_sounds(name):
    """The start/execute/hit sounds of the player's weapon or skill *name*."""
    if name in SKILL_SOUNDS:
        return SKILL_SOUNDS[name]
    if name in WEAPON_SOUNDS:
        return WEAPON_SOUNDS[name]
    _missing('WEAPON_SOUNDS/SKILL_SOUNDS', name)
    return _attack()


def monster_attack_sounds(attack_name):
    """The start/execute/hit sounds of the monster attack *attack_name*."""
    if attack_name in MONSTER_ATTACK_SOUNDS:
        return MONSTER_ATTACK_SOUNDS[attack_name]
    _missing('MONSTER_ATTACK_SOUNDS', attack_name)
    return _attack()


def _lookup(table, table_name, name):
    if name in table:
        return table[name]
    _missing(table_name, name)
    return DEFAULT_SOUND


def monster_death_sound(name):
    return _lookup(MONSTER_DEATH_SOUNDS, 'MONSTER_DEATH_SOUNDS', name)


def monster_aggro_sound(name):
    return _lookup(MONSTER_AGGRO_SOUNDS, 'MONSTER_AGGRO_SOUNDS', name)


def object_destroyed_sound(name):
    return _lookup(OBJECT_DESTROYED_SOUNDS, 'OBJECT_DESTROYED_SOUNDS', name)


# --- Playback -----------------------------------------------------------------

_enabled = False
_cache = {}          # filename -> pygame.mixer.Sound, or None if it failed to load
_failed = set()


def init():
    """Turn sound on. Called once by the game window after pygame.init()."""
    global _enabled
    if pygame is None:
        logging.warning("pygame is unavailable; sound is off")
        return False
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.set_num_channels(MIXER_CHANNELS)
    except Exception:
        logging.warning("Could not start the audio mixer; sound is off", exc_info=True)
        return False
    _enabled = True
    return True


def _load(filename):
    if filename in _cache:
        return _cache[filename]
    sound = None
    try:
        sound = pygame.mixer.Sound(os.path.join(SOUNDS_DIR, filename))
    except Exception:
        if filename not in _failed:
            _failed.add(filename)
            logging.warning("Could not load sound %r from %s", filename, SOUNDS_DIR, exc_info=True)
    _cache[filename] = sound
    return sound


def play(filename):
    """Play *filename* (relative to SOUNDS_DIR). Does nothing when sound is off
    or *filename* is None, and never raises."""
    if not _enabled or not filename:
        return
    sound = _load(filename)
    if sound is None:
        return
    try:
        sound.play()
    except Exception:
        pass
