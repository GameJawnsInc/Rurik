#!/usr/bin/env python3
r"""Read the client's skill DESCRIPTION TEMPLATES into labels, and referee every
slot against the same skill's own record.

Python 3 standard library only. Read-only on the client binary and the archive;
never launches anything. DESKWORK-D4 steps 1-3 / SKILLS-DT (studies/skills/FINDINGS.md).

WHAT A TEMPLATE IS. `textrec.TextIndex.get(record["description_id"])` returns
the description as ArenaNet authored it, with `%strN%` placeholders where the
client prints a number from the skill record (studies/skills FINDINGS 3: skill
322 wearing 318's text printed 322's OWN numbers). 1,265 of the 1,333
player-usable rows carry at least one placeholder (MEASURED here, build 38797;
the orchestrator's independent script agrees to the row: str1 1,090, str2 582,
str3 685).

WHICH SLOT IS WHICH FIELD -- MEASURED, and the natural order is WRONG.

    %str1%  ->  scale0 / scale15          (+0x5C / +0x60)
    %str2%  ->  bonus_scale0 / bonus_scale15  (+0x64 / +0x68)
    %str3%  ->  duration0 / duration15    (+0x44 / +0x48)

The controls that decide it, every one a row whose slots are already pinned to
the wiki by `content/world.toml`'s hand rows or by FINDINGS 4: Power Attack
(322, args = scale only) numbers its `+%str1% damage` from 10..40, which is its
SCALE slot; Sever Artery (382, args = bonus only) numbers `Bleeding for %str2%
seconds` from 5..25, its BONUS slot; Faintheartedness (135, args = duration |
bonus) puts `%str3% seconds` on 3..16 (duration) and `-%str2% Health
degeneration` on 0..3 (bonus); Defy Pain (318), Rush (319) and "To the Limit!"
(316) all say `For %str3% seconds` on their duration slots. The reading "str1 =
duration" would have Power Attack print a 0-second duration as its damage.

THE THEOREM THE ARTIFACT CAN REFUTE. Under this mapping, of the 2,357 slot
occurrences in the corpus, ZERO point at a field that is 0/0 -- WHATEVER its
bit says -- zero reach a duration sentinel (>= 0x10000), and every `%strN%`
has N in 1..3. Shift the mapping by one (`shifted()`), and 760+ of the 2,320
distinct slots land on 0/0 fields -- `test_skilldesc.py` runs that known-bad
arm and requires the referee to redden on it. The theorem's reach, stated:
it can refute a slot only where some OTHER field of the same row is 0/0,
which is 1,264 of the 2,320 distinct slots; on the other 1,056 the label
distribution is the witness (356 of the 359 str3 slots there carry a time
label). "seconds" is NOT the duration slot's word: of 905 "second" slots,
682 are str3, 141 are str2 and 82 are str1 -- a condition's duration lives in
the bonus or scale slot (Sever Artery), which is why the mapping is per INDEX
and never inferred from the words.

THE REFEREE. For each slot: the field it maps to, and one of
  AGREE_PROGRESSION   bit set, lo != hi         the client scales it by rank
  AGREE_FLAT          lo == hi != 0             a constant the client prints
  INDETERMINATE       bit clear, lo != hi       FINDINGS 12's unwitnessed shape:
                                                two numbers, no rule for which
                                                the client prints; NOT fitted
  CONFLICT_EMPTY      0/0, bit set OR clear     the text numbers an empty field
  CONFLICT_SENTINEL   duration >= 0x10000       upkeep / no-duration marker
  CONFLICT_INDEX      N not in the mapping
A disagreement is listed, never fitted -- including a template that gives ONE
index two different labels (`self_conflicts`: the classifier disagreeing with
itself, 18 rows). The same goes for the 54 hand rows: where `world.toml` names
`scale_means` / `bonus_scale_means`, the label this parser reads at the index
the mapping gives that FIELD must belong to the same family, or the row is a
listed conflict (`referee_hand_row`) -- and because the verdict is read from
the template, the hand rows are a second witness for the mapping that the
known-bad arm can fail: under `shifted()` their 51 AGREE collapse to 3.

THE LABELS ARE OURS. `Label` is our own enum, read from the words around a
slot after `normalise()` -- it is not ArenaNet's text and none of that text is
carried past the parse: what leaves is a label, a slot index, a verdict and
numbers already in `vault/content/skills.toml`. Two tiers, per ROW: SERVED
when every slot's (label, INDEX, type_code) has a consumer in the server today
(`CONSUMERS`, read off the sites: `skill_damage` reads `scale_means` on an
at-cast type, `skill_condition` reads bonus then scale on any type, the
movement means only on an open episode, ...); RECOGNISED when every slot is
labelled but some slot has no reader -- for its label, at its index, or on its
type. UNPARSED is the residue, reported and never guessed at. The classifier's
own precision is measured, not assumed: a "N% faster" with no movement verb is
a RATE_PERCENT (a recharge, an expiry), and a percent is a HEALTH_PERCENT only
when health is the thing named.

PROVENANCE. Commit the id, resolve the string at run time (CLAUDE.md). This
module prints template windows only from `--row` / `--residue`, as a TOOL over
the owner's own install, the way `textrec.py`'s CLI prints strings. Nothing it
writes goes into the repo; tests assert on counts, enums, indices and ids.
"""

from __future__ import annotations

import argparse
import collections
import contextlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (HERE, HERE.parent, HERE.parent / "mapdata", HERE.parent / "authsrv"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import skilltable   # noqa: E402
import pinned       # noqa: E402

find_exe = pinned.find

# --------------------------------------------------------------------------
# the slot -> field mapping (MEASURED, see the module docstring)
# --------------------------------------------------------------------------

SLOT_FIELD = {1: "scale", 2: "bonus_scale", 3: "duration"}
FIELD_BIT = {"duration": 1, "scale": 2, "bonus_scale": 4}   # skill_arguments
SENTINEL_FLOOR = 0x10000                                    # FINDINGS 13
SLOT_RE = re.compile(r"%str(\d+)%")

AGREE_PROGRESSION = "AGREE_PROGRESSION"
AGREE_FLAT = "AGREE_FLAT"
INDETERMINATE = "INDETERMINATE"
CONFLICT_EMPTY = "CONFLICT_EMPTY"
CONFLICT_SENTINEL = "CONFLICT_SENTINEL"
CONFLICT_INDEX = "CONFLICT_INDEX"
VERDICTS = (AGREE_PROGRESSION, AGREE_FLAT, INDETERMINATE,
            CONFLICT_EMPTY, CONFLICT_SENTINEL, CONFLICT_INDEX)
CONFLICTS = frozenset({CONFLICT_EMPTY, CONFLICT_SENTINEL, CONFLICT_INDEX})


def shifted(mapping=None, by=1):
    """The known-bad arm: every index moved `by` places along the field order.

    `shifted()` sends str1 to bonus_scale, str2 to duration and str3 to scale.
    A referee that does not redden on this is not refereeing anything.
    """
    mapping = mapping or SLOT_FIELD
    order = [mapping[k] for k in sorted(mapping)]
    return {k: order[(i + by) % len(order)] for i, k in enumerate(sorted(mapping))}


def field_endpoints(rec, field):
    """(lo, hi, bit_set) for one of the three scaling fields of a record."""
    lo, hi = int(rec[field + "0"]), int(rec[field + "15"])
    return lo, hi, bool(int(rec["skill_arguments"]) & FIELD_BIT[field])


def referee_slot(index, rec, mapping=None):
    """(verdict, field, lo, hi) for one `%strN%` against the SAME id's record.

    Never reads another row: the PvP twins (177 `pvp_only` family-0 rows whose
    `linked_id` points INTO the corpus) carry their own templates -- 0 of 177
    share the original's `description_id` (MEASURED) -- so the join is id to
    its own record and `linked_id` is never followed for a number.
    """
    mapping = mapping or SLOT_FIELD
    field = mapping.get(index)
    if field is None:
        return CONFLICT_INDEX, None, None, None
    lo, hi, on = field_endpoints(rec, field)
    if field == "duration" and max(lo, hi) >= SENTINEL_FLOOR:
        return CONFLICT_SENTINEL, field, lo, hi
    if lo == hi == 0:
        # Before the bit: an ENABLED 0..0 is still no number for the text to
        # print. The first version tested the bit first and graded a bit-set
        # 0/0 AGREE_FLAT against its own docstring, which hid 33 empty-field
        # landings from each known-bad arm (reviewers D4-R5 / ENG-8). Under
        # the measured mapping the count is 0 at either bit state.
        return CONFLICT_EMPTY, field, lo, hi
    if on:
        return (AGREE_PROGRESSION if lo != hi else AGREE_FLAT), field, lo, hi
    if lo == hi:
        return AGREE_FLAT, field, lo, hi
    return INDETERMINATE, field, lo, hi


# --------------------------------------------------------------------------
# our label enum
# --------------------------------------------------------------------------

class Label:
    """Our own names for what a slot numbers. Strings, so they print and join."""
    FIRE_DAMAGE = "FIRE_DAMAGE"
    COLD_DAMAGE = "COLD_DAMAGE"
    LIGHTNING_DAMAGE = "LIGHTNING_DAMAGE"
    EARTH_DAMAGE = "EARTH_DAMAGE"
    HOLY_DAMAGE = "HOLY_DAMAGE"
    SHADOW_DAMAGE = "SHADOW_DAMAGE"
    CHAOS_DAMAGE = "CHAOS_DAMAGE"
    DARK_DAMAGE = "DARK_DAMAGE"
    PHYSICAL_DAMAGE = "PHYSICAL_DAMAGE"      # slashing / piercing / blunt
    DAMAGE = "DAMAGE"                        # untyped "N damage"
    PLUS_DAMAGE = "PLUS_DAMAGE"              # "+N damage" on an attack
    DAMAGE_REDUCTION = "DAMAGE_REDUCTION"    # "take N less damage", "-N damage"
    DAMAGE_PERCENT = "DAMAGE_PERCENT"        # "N% more/less damage"
    HEAL = "HEAL"
    HEALTH = "HEALTH"                        # a health amount not a heal (lose, sacrifice)
    LIFE_STEAL = "LIFE_STEAL"
    MAX_HEALTH = "MAX_HEALTH"
    HEALTH_REGEN = "HEALTH_REGEN"
    HEALTH_DEGEN = "HEALTH_DEGEN"
    HEALTH_PERCENT = "HEALTH_PERCENT"        # "N% Health"
    ENERGY = "ENERGY"                        # gain / cost / amount
    ENERGY_LOSS = "ENERGY_LOSS"              # drain / steal / lose
    ENERGY_REGEN = "ENERGY_REGEN"
    ENERGY_DEGEN = "ENERGY_DEGEN"
    ENERGY_PERCENT = "ENERGY_PERCENT"
    ADRENALINE = "ADRENALINE"
    ARMOR = "ARMOR"
    ARMOR_PENETRATION = "ARMOR_PENETRATION"
    MOVE_SPEED_UP = "MOVE_SPEED_UP"
    MOVE_SPEED_DOWN = "MOVE_SPEED_DOWN"
    ATTACK_SPEED_UP = "ATTACK_SPEED_UP"
    ATTACK_SPEED_DOWN = "ATTACK_SPEED_DOWN"
    CAST_SPEED = "CAST_SPEED"                # "cast N% faster"
    CHANCE = "CHANCE"                        # "N% chance"
    BLOCK_CHANCE = "BLOCK_CHANCE"
    RATE_PERCENT = "RATE_PERCENT"            # "N% faster/slower" of a recharge, an
                                             # expiry, adrenaline -- not a body
    PERCENT = "PERCENT"                      # some other percentage
    DURATION = "DURATION"                    # "for N seconds" (the effect)
    CONDITION_DURATION = "CONDITION_DURATION"  # detail = the condition
    DISABLE_DURATION = "DISABLE_DURATION"    # "disabled for N seconds"
    KNOCKDOWN_DURATION = "KNOCKDOWN_DURATION"
    LIFETIME = "LIFETIME"                    # a spirit / minion "dies after N"
    INTERVAL = "INTERVAL"                    # "every N seconds"
    SECONDS = "SECONDS"                      # a second count with no clearer role
    LEVEL = "LEVEL"                          # "a level N spirit / pet / minion"
    COUNT = "COUNT"                          # foes, allies, spells, hexes, ...
    ATTRIBUTE = "ATTRIBUTE"                  # "+N to <attribute>", "attributes increased by N"
    MAX_ENERGY = "MAX_ENERGY"
    REDUCTION = "REDUCTION"                  # "reduced by N" with no damage named
    UNPARSED = "UNPARSED"


# The ten conditions, by the word a template uses for "you have it". The join
# key into `effects.CONDITION_BY_NAME` is the NAME (value); the word (key) is
# how the text says it -- "Bleeding", "Crippled", "Blinded", "on fire".
CONDITION_WORDS = {
    "bleeding": "Bleeding", "bleeds": "Bleeding", "bleed": "Bleeding",
    "blinded": "Blind", "blind": "Blind", "blindness": "Blind",
    "on fire": "Burning", "burning": "Burning",
    "crippled": "Crippled", "cripple": "Crippled",
    "deep wound": "Deep Wound",
    "disease": "Disease", "diseased": "Disease",
    "poison": "Poison", "poisoned": "Poison",
    "dazed": "Dazed",
    "weakness": "Weakness", "weakened": "Weakness",
    "cracked armor": "Cracked Armor",
}
CONDITION_NAMES = tuple(sorted(set(CONDITION_WORDS.values())))

ELEMENT_WORDS = {
    "fire": Label.FIRE_DAMAGE, "cold": Label.COLD_DAMAGE,
    "lightning": Label.LIGHTNING_DAMAGE, "earth": Label.EARTH_DAMAGE,
    "holy": Label.HOLY_DAMAGE, "shadow": Label.SHADOW_DAMAGE,
    "chaos": Label.CHAOS_DAMAGE, "dark": Label.DARK_DAMAGE,
    "slashing": Label.PHYSICAL_DAMAGE, "piercing": Label.PHYSICAL_DAMAGE,
    "blunt": Label.PHYSICAL_DAMAGE, "physical": Label.PHYSICAL_DAMAGE,
}

# SERVED: a `skill_effect` row carrying this meaning is acted on by the server
# today -- by ONE consumer each, and every consumer reads ONE field, most of
# them on ONE family of types. So the tier is a fact about (label, INDEX,
# type_code), not about the label alone: a heal numbered by %str2% has no
# reader, because `skill_heal` reads `scale_means` and nothing else. The
# first version tiered by label and counted 583 rows SERVED; against what the
# consumers read it is 350 (reviewers D4-R1 / ENG-1). The sites, 2026-09-22
# (line numbers move, the names do not):
#
#   FIRE/COLD/LIGHTNING/EARTH/HOLY_DAMAGE, PLUS_DAMAGE
#       authsrv.skill_damage: `scale_means` in SCALE_MEANS_DAMAGE, and only
#       when `_resolves_at_cast` (type NOT in effects.EFFECT_TYPES); the one
#       episode reader is the preparation's arrow bonus (episodemods /
#       authsrv `"preparation"`, type 19).       -> str1; at-cast types or 19
#   HEAL    authsrv.skill_heal: `scale_means` in SCALE_MEANS_HEAL, at cast.
#                                                -> str1; at-cast types
#   CONDITION_DURATION
#       authsrv.skill_condition: `bonus_scale_means` then `scale_means` through
#       effects.condition_id, at the land, any type; never the duration field.
#                                                -> str1 or str2; any type
#   ARMOR_PENETRATION
#       authsrv (combatmath.BASE_PENETRATION_MEANS): `bonus_scale_means`, and
#       the value must be flat.                  -> str2; any type
#   MOVE_SPEED_UP / DOWN
#       episodemods.move_speed_terms: either means, on OPEN EPISODES only.
#                                                -> str1 or str2; EFFECT_TYPES
#   ATTACK_SPEED_UP / DOWN
#       episodemods attack_speed_factor: `scale_means`, open episodes only.
#                                                -> str1; EFFECT_TYPES
#   ENERGY  authsrv.glyph_energy_amount: `scale_means == "Energy"`, called from
#       energy_cost_for over GLYPH episodes and nowhere else.
#                                                -> str1; type 12
#   DURATION  effects.resolve_duration reads duration0/15 for EFFECT_TYPES.
#                                                -> str3; EFFECT_TYPES
#
# RECOGNISED although a reader mentions the word (so NOT served):
#   ENERGY_LOSS     read only as the Energy Feast pair -- `scale_means ==
#                   "Energy loss"` AND `bonus_scale_means == "Heal per energy
#                   lost"` -- one row's shape, not a consumer of the label.
#   HEALTH_PERCENT  the one reader is `"Health threshold %"` on the BONUS of an
#                   attack whose bonus damage doubles below it (Final Thrust,
#                   flat); the parse cannot tell a threshold from a share of
#                   health, and of the 20 slots it labels none is that shape.
#
# Whether a served (label, index, type) is RIGHT for the skill -- Ignite
# Arrows' "Fire damage" rides the arrows, authsrv "A LABEL DOES NOT SAY WHEN"
# -- is D4 step 4's gate, not this tier's.
_AT_CAST, _EPISODE, _ANY, _GLYPH, _AT_CAST_OR_PREP = (
    "at-cast", "episode", "any", "glyph", "at-cast-or-preparation")
CONSUMERS = {
    Label.FIRE_DAMAGE: ((1,), _AT_CAST_OR_PREP),
    Label.COLD_DAMAGE: ((1,), _AT_CAST_OR_PREP),
    Label.LIGHTNING_DAMAGE: ((1,), _AT_CAST_OR_PREP),
    Label.EARTH_DAMAGE: ((1,), _AT_CAST_OR_PREP),
    Label.HOLY_DAMAGE: ((1,), _AT_CAST_OR_PREP),
    Label.PLUS_DAMAGE: ((1,), _AT_CAST_OR_PREP),
    Label.HEAL: ((1,), _AT_CAST),
    Label.CONDITION_DURATION: ((1, 2), _ANY),
    Label.ARMOR_PENETRATION: ((2,), _ANY),
    Label.MOVE_SPEED_UP: ((1, 2), _EPISODE),
    Label.MOVE_SPEED_DOWN: ((1, 2), _EPISODE),
    Label.ATTACK_SPEED_UP: ((1,), _EPISODE),
    Label.ATTACK_SPEED_DOWN: ((1,), _EPISODE),
    Label.ENERGY: ((1,), _GLYPH),
    Label.DURATION: ((3,), _EPISODE),
}
SERVED = frozenset(CONSUMERS)
RECOGNISED = frozenset(v for k, v in vars(Label).items()
                       if k.isupper() and v not in SERVED and v != Label.UNPARSED)
GLYPH_TYPE = 12          # effects.EFFECT_TYPES[12] == "glyph"
PREPARATION_TYPE = 19    # effects.EFFECT_TYPES[19] == "preparation"

# PLAIN DAMAGE (2026-11-28; studies/skills 54.4's first proposal, the owner's go).
# The largest label with NO consumer is the untyped "N damage" at %str1% -- 84 rows
# on 38797 -- and when 54.4 was written the server had no reader for it. It has had
# one since 2026-09-28: authsrv.SCALE_MEANS_DAMAGE carries "Armor-ignoring damage"
# as a STANDALONE amount outside ARMOUR_RESPECTING_MEANS (CASTAI-ZF21, for the hand
# row of Distracting Shot 399), and CHAN55 routes exactly that row shape on a
# NON-attack to property 55 -- OBSERVED on retail for 2809, whose template types
# its number untyped (authsrv's CHAN55 banner). WIKI (GWW "Damage" sec. Properties,
# the rev. authsrv's ARMOUR_RESPECTING_MEANS banner quotes): untyped skill damage
# ignores armour and "the skill deals exactly its stated amount". So the reader was
# already there and already witnessed; what was missing is HERE -- this table never
# told the tier that a DAMAGE slot is served.
#
# OFF BY DEFAULT, and that is not caution for its own sake. This was written on a
# machine with no vault: the 84 templates could not be read, the rows the switch
# admits could not be listed, and every corpus number test_skilldesc pins (the
# blocking census's "DAMAGE str1: no consumer" among them) moves the moment it is
# on. Turning it on is the step that needs the corpus -- `--plain-damage` to see
# the rows, a person to read them the way step 4 read the first 131, then this
# line flipped and the pins re-measured in the same commit. With it off, nothing in
# this module answers differently than it did before the switch existed, and
# test_skilldesc holds that.
#
# NOT attacks, on purpose. On an ATTACK the server reads the same means as
# ATTACK_FIXED_DAMAGE -- the amount REPLACES the weapon's roll ("deals only N
# damage") -- which is one skill's OBSERVED reading (399, 4 of 4), not a family's:
# an attack template that prints "N damage" in any other sense would have its
# weapon damage thrown away. Attacks stay unserved here until someone reads them.
PLAIN_DAMAGE = False
PLAIN_DAMAGE_MEANS = "Armor-ignoring damage"     # authsrv.SCALE_MEANS_DAMAGE's own key
ATTACK_TYPES_UNREAD = frozenset({14, 20})        # ATTACK_TYPE, PET_ATTACK_TYPE (below)


@contextlib.contextmanager
def plain_damage(on=True):
    """PLAIN_DAMAGE set for a block and put back -- main() and the tests' one door."""
    global PLAIN_DAMAGE
    was = PLAIN_DAMAGE
    PLAIN_DAMAGE = bool(on)
    try:
        yield
    finally:
        PLAIN_DAMAGE = was


def plain_damage_reason(index, type_code):
    """`served_reason` for an untyped DAMAGE slot while PLAIN_DAMAGE is on.

    skill_damage reads `scale_means` at the cast: str1, on a type that opens no
    episode (a Hex's "takes N damage" is what the hex does LATER -- A LABEL DOES
    NOT SAY WHEN) and is not an attack (the banner above).
    """
    if index != 1:
        return "wrong slot"
    import effects
    tc = int(type_code)
    if tc in effects.EFFECT_TYPES:
        return "episode type"
    if tc in ATTACK_TYPES_UNREAD:
        return "attack type"
    return None


def served_reason(label, index, type_code):
    """None when the server consumes a slot carrying `label` at `%str<index>%`
    on a skill of `type_code`; else a short reason it does not.

    `import effects` is what makes the type families the server's own list
    and not a copy of it.
    """
    rule = CONSUMERS.get(label)
    if rule is None:
        if PLAIN_DAMAGE and label == Label.DAMAGE:
            return plain_damage_reason(index, type_code)
        return "no consumer"
    indices, when = rule
    if index not in indices:
        return "wrong slot"
    import effects
    tc = int(type_code)
    episode = tc in effects.EFFECT_TYPES
    if when == _ANY:
        return None
    if when == _EPISODE:
        return None if episode else "non-episode type"
    if when == _AT_CAST:
        return None if not episode else "episode type"
    if when == _AT_CAST_OR_PREP:
        return None if (not episode or tc == PREPARATION_TYPE) else "episode type"
    if when == _GLYPH:
        return None if tc == GLYPH_TYPE else "not a glyph"
    raise ValueError(when)


def slot_served(label, index, type_code):
    """Does the server consume a slot carrying `label` at this index on this type?"""
    return served_reason(label, index, type_code) is None

# Row-level classifier flags: conditional / compound wording and area wording.
FLAG_IF = "IF"
FLAG_FOR_EACH = "FOR_EACH"
FLAG_WHILE = "WHILE"
FLAG_WHEN = "WHEN"
FLAG_EXCEPTION = "EXCEPTION"          # unless / instead / otherwise
FLAG_CHANCE = "CHANCE"
FLAG_LITERAL_PERCENT = "LITERAL_PERCENT"   # a constant printed as text (66%)
FLAG_AREA_ADJACENT = "AREA_ADJACENT"
FLAG_AREA_NEARBY = "AREA_NEARBY"
FLAG_AREA_IN_THE_AREA = "AREA_IN_THE_AREA"
FLAG_AREA_EARSHOT = "AREA_EARSHOT"
FLAG_TOUCH = "TOUCH"
FLAG_ALL_FOES = "ALL_FOES"
FLAG_ALL_ALLIES = "ALL_ALLIES"
FLAG_TARGET_FOE = "TARGET_FOE"
FLAG_TARGET_ALLY = "TARGET_ALLY"
# SKILLS-LT fix pass (2026-09-23, reviewers LT-R1..R10 / ENG-2): wordings the
# step-4 gate reads. None of these is a COMPOUND flag -- the owner's 131 plain
# rows are defined by the six above and stay 131 -- they decide what the GATE
# does with a plain row. AREA_NEAR is area wording ("near your target", "up to
# three targets"); UNMODELLED_CLASS names a recipient or a prerequisite the
# server has no object for (spirits, minions, a pet, a corpse, fleshiness);
# the CLAUSE_* flags name a clause the label tier DROPS, so a shipped row can
# say which one in `tier_detail` instead of "label" alone; SPEED_MOVE is read
# together with the row's labels (a move-speed clause with no MOVE_SPEED label
# is a dropped clause, 1996).
FLAG_AREA_NEAR = "AREA_NEAR"
FLAG_UNMODELLED_CLASS = "UNMODELLED_CLASS"
FLAG_CLAUSE_KNOCKDOWN = "CLAUSE_KNOCKDOWN"
FLAG_CLAUSE_SHADOW_STEP = "CLAUSE_SHADOW_STEP"
FLAG_CLAUSE_INTERRUPT = "CLAUSE_INTERRUPT"
FLAG_CLAUSE_DOUBLE_DAMAGE = "CLAUSE_DOUBLE_DAMAGE"
FLAG_CLAUSE_DISABLE = "CLAUSE_DISABLE"
FLAG_CLAUSE_REMOVAL = "CLAUSE_REMOVAL"
FLAG_CLAUSE_ALSO_CASTER = "CLAUSE_ALSO_CASTER"
FLAG_CLAUSE_CAST_SPEED = "CLAUSE_CAST_SPEED"
FLAG_CLAUSE_RANGE = "CLAUSE_RANGE"       # "half the normal range": the arrow flies the weapon's here
FLAG_SPEED_MOVE = "SPEED_MOVE"
# SKILLS-LU (2026-09-23, the first residue consumers, skills 59): a compass /
# hidden-object clause a combat consumer never reads (2212's second sentence).
FLAG_CLAUSE_REVEAL = "CLAUSE_REVEAL"
# SKILLS-LV (2026-09-25, pass 2 of the residue, skills 60): "you cannot be
# blocked" (1041's second sentence) -- no block reader honours it, so a row
# that carries it says so.
FLAG_CLAUSE_UNBLOCKABLE = "CLAUSE_UNBLOCKABLE"
FLAG_PATTERNS = (
    (FLAG_IF, r"\bif\b"),
    (FLAG_FOR_EACH, r"\bfor (each|every)\b|\bper\b"),
    (FLAG_WHILE, r"\bwhile\b"),
    (FLAG_WHEN, r"\bwhen(ever)?\b"),
    (FLAG_EXCEPTION, r"\bunless\b|\binstead\b|\botherwise\b"),
    (FLAG_CHANCE, r"\bchance\b"),
    # on the NORMALISED text `%%` is already `%`, so a literal percent is a
    # digit then `%` ("25%") -- with the digit not preceded by a letter, or
    # the `1%` closing `%str1%` matches and the flag is raised on every
    # slot-bearing row (it was, 1,278 rows: a flag that could not stay down)
    (FLAG_LITERAL_PERCENT, r"(?<![a-z])\d%"),
    (FLAG_AREA_ADJACENT, r"\badjacent\b"),
    (FLAG_AREA_NEARBY, r"\bnearby\b"),
    (FLAG_AREA_IN_THE_AREA, r"\bin (the|this) area\b"),
    (FLAG_AREA_EARSHOT, r"\bearshot\b"),
    (FLAG_TOUCH, r"\btouch(ed)?\b"),
    (FLAG_ALL_FOES, r"\ball (nearby |adjacent |non-spirit )?foes\b"),
    (FLAG_ALL_ALLIES, r"\ball (nearby |adjacent |non-spirit )?(party members|allies)\b|\bparty\b"),
    (FLAG_TARGET_FOE, r"\btarget foe\b"),
    (FLAG_TARGET_ALLY, r"\btarget (other )?ally\b"),
    (FLAG_AREA_NEAR, r"\bnear (your|this|that|the) (target|location)\b"
                     r"|\bup to (two|three|four|five|\d+) (other )?(foes|targets|allies|creatures)\b"),
    # SKILLS-LW: "demonic" -- a recipient the server cannot tell from any other foe
    # (1814's target; 2 corpus rows, none plain)
    (FLAG_UNMODELLED_CLASS, r"(?<!non-)\bspirits?\b|\bminions?\b|\bpets?\b|\banimal companion\b"
                            r"|\bcorpses?\b|\bexploit\b|\bfleshy\b|\bdemonic\b"),
    (FLAG_CLAUSE_KNOCKDOWN, r"\bknock(ed|s)? down\b|\bknockdown\b"),
    (FLAG_CLAUSE_SHADOW_STEP, r"\bshadow step"),
    # "is easily interrupted" is a property of the cast, not a clause the
    # server drops; an interrupt the skill DEALS is
    (FLAG_CLAUSE_INTERRUPT, r"\binterrupts?\b|(?<!easily )\binterrupted\b"),
    (FLAG_CLAUSE_DOUBLE_DAMAGE, r"\bdouble damage\b"),
    (FLAG_CLAUSE_DISABLE, r"\bdisabled\b"),
    # SKILLS-LU: "relieved of <condition>" is a cure too (2221, 943), and "you
    # and all adjacent foes" (840) puts the caster in the class beside a target.
    # SKILLS-LW fix pass: ONE qualifier word may sit before the noun ("lose 1
    # <profession> enchantment" -- the caster's own, a COST: 1753 2146 among the
    # shipped rows; 15 corpus rows gain the flag, no tier moves, no plain row)
    (FLAG_CLAUSE_REMOVAL, r"\b(remove|lose)s? (one|all|\d+) (?:[a-z]+ )?(condition|hex|enchantment)"
                          r"|\brelieved of\b"),
    (FLAG_CLAUSE_ALSO_CASTER, r"\byou and (target|that|all)\b"),
    (FLAG_CLAUSE_CAST_SPEED, r"\bcasts? (spells? )?[^.]{0,24}?\b(slower|faster)\b"),
    # SKILLS-LW: "melee range" on a ranged weapon's attack (2210; 1 corpus row, none plain)
    (FLAG_CLAUSE_RANGE, r"\bhalf (the normal |its normal )?range\b|\b(shorter|longer|reduced|increased) range\b"
                        r"|\bmelee range\b"),
    (FLAG_SPEED_MOVE, r"\bmoves?\b[^.]{0,40}?\b(slower|faster)\b"),
    (FLAG_CLAUSE_REVEAL, r"\bhidden objects?\b|\bare revealed\b"),
    (FLAG_CLAUSE_UNBLOCKABLE, r"\bcannot be blocked\b"),
)
FLAGS = tuple(f for f, _ in FLAG_PATTERNS)
AREA_FLAGS = frozenset({FLAG_AREA_ADJACENT, FLAG_AREA_NEARBY,
                        FLAG_AREA_IN_THE_AREA, FLAG_AREA_EARSHOT, FLAG_AREA_NEAR})
COMPOUND_FLAGS = frozenset({FLAG_IF, FLAG_FOR_EACH, FLAG_WHILE, FLAG_WHEN,
                            FLAG_EXCEPTION, FLAG_CHANCE})
CLAUSE_FLAGS = frozenset(f for f in FLAGS if f.startswith("CLAUSE_"))
_PERCENT_SLOT_RE = re.compile(r"%str(\d+)%%")   # a slot's own `%`, then a literal one


def row_flags(text):
    """The classifier flags a template's wording raises. A frozenset of FLAG_*."""
    low = text.lower()
    return frozenset(f for f, pat in FLAG_PATTERNS if re.search(pat, low))


# --------------------------------------------------------------------------
# SKILLS-LV (2026-09-25, skills 60): WHEN a condition slot fires, read off its
# own SENTENCE -- and what a knock-down clause knocks down
# --------------------------------------------------------------------------
#
# A LABEL DOES NOT SAY WHEN, and for a condition on an EPISODE type the six
# rows of 55.2's CONDITION_ON_EPISODE are three shapes the words separate:
#   ON-HIT rider     the WEARER's attacks inflict it on the foe struck -- the
#                    wearer's physical attacks (435, Poison), its dagger
#                    attacks (926, Bleeding), the target ally's melee attacks
#                    (1997, Weakness)
#   ON-STRUCK rider  whoever strikes the wearer gets it -- a melee strike on
#                    the enchanted allies (113, Disease); the next strike on
#                    the wearer, which also Blinds the adjacent foes (2136)
#   AT ACTIVATION    its own sentence, no "for N seconds" governing it, no
#                    attack word -- a Blind on the adjacent foes in a sentence
#                    of its own, then the stance's own governed sentence with
#                    its unblockable clause (1041)
# (Shapes keyed by id, read at run time -- no template clause is carried here;
# the fix pass of 2026-09-25, skills 60.8 #4.)
# A sentence is GOVERNED by the episode when it holds a DURATION-labelled slot
# or opens with a literal "for <n> seconds" (435's flat 24). The rider WEAPON
# CLASS is the qualifier before "attacks" ("physical", "melee", "dagger"; none
# is ANY); the server reads three (RIDER_WEAPON_READERS) off the attacker's
# item row -- "physical" from its 587 damage-type word, "melee" from its
# [weapon_type] delivery -- and a class with no reader keeps the row out.
RIDER_ON_HIT = "on_hit"
RIDER_ON_STRUCK = "on_struck"
RIDER_WEAPON_ANY = "any"
RIDER_WEAPON_PHYSICAL = "physical"
RIDER_WEAPON_MELEE = "melee"
RIDER_WEAPON_READERS = frozenset({RIDER_WEAPON_ANY, RIDER_WEAPON_PHYSICAL, RIDER_WEAPON_MELEE})
_WEARER = r"(?:your|that ally's|target ally's|an ally's|allies'|their)"
_ON_HIT_RE = re.compile(
    r"\b(?:foes?|creatures?|targets?|enemies|anyone) (?:struck|hit) by " + _WEARER
    + r" (?:(?P<cls>[a-z]+) )?attacks?\b"
    r"|\b" + _WEARER + r" (?:(?P<cls2>[a-z]+) )?attacks? (?:cause|inflict|deal|also|poison|blind|cripple|weaken)\b")
_ON_STRUCK_RE = re.compile(
    r"\b(?:the next time|whenever|each time|every time) (?:you|that ally|target ally|they|those allies|it)"
    r" (?:are|is) (?:struck|hit|attacked)\b"
    r"|\b(?:anyone|whoever|foes?|creatures?|a foe|enemies) (?:striking|attacking|hitting"
    r"|that strikes?|who strikes?|that hits?|that attacks?)\b")
_GOVERNED_RE = re.compile(r"^\s*for \d+ seconds?\b")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def sentences_of(norm):
    """[(start, end, text)] -- the normalised template split at a sentence break
    (punctuation then whitespace, `_sentence_before`'s convention), offsets
    into `norm` so a slot's position finds its own sentence."""
    out, pos = [], 0
    for part in _SENTENCE_SPLIT.split(norm):
        start = norm.index(part, pos)
        out.append((start, start + len(part), part))
        pos = start + len(part)
    return out


def slot_sentences(norm):
    """{occurrence: (sentence index, sentence text with slots as ' N ', the
    slot indices in that sentence)} for every %strN% in NORMALISED text."""
    sents = sentences_of(norm)
    by_sentence = {}
    occ = {}
    for k, m in enumerate(SLOT_RE.finditer(norm)):
        si = next((i for i, (s, e, _t) in enumerate(sents) if s <= m.start() < e), len(sents) - 1)
        by_sentence.setdefault(si, []).append(int(m.group(1)))
        occ[k] = si
    return {k: (si, SLOT_RE.sub(" N ", sents[si][2]).lower(), tuple(by_sentence[si]))
            for k, si in occ.items()}


def condition_rider(sentence):
    """(rider, weapon class) for one CONDITION slot's sentence: (RIDER_ON_HIT,
    'physical' | 'melee' | 'dagger' | ... | 'any'), (RIDER_ON_STRUCK, None) or
    (None, None). Read from the words; never fitted to a record."""
    m = _ON_HIT_RE.search(sentence)
    if m:
        cls = m.group("cls") or m.group("cls2")
        return RIDER_ON_HIT, (cls if cls else RIDER_WEAPON_ANY)
    if _ON_STRUCK_RE.search(sentence):
        return RIDER_ON_STRUCK, None
    return None, None


def sentence_governed(sentence, labels_in_sentence):
    """Is this sentence the EPISODE's -- does it hold a DURATION-labelled slot,
    or open with a literal 'for <n> seconds'?"""
    return Label.DURATION in labels_in_sentence or bool(_GOVERNED_RE.match(sentence))


# What a knock-down clause knocks down, read from the text: the FOE(S) the row
# lands on (the only kind the emitter turns into `knocks_down`), the CASTER
# ("you are knocked down" -- Desperation Blow's hand field, never emitted), a
# QUALIFIED class of foes the server cannot test ("knocks down attacking foes",
# 3425), or a NEGATION ("cannot be knocked down").
KD_FOE, KD_SELF, KD_QUALIFIED, KD_NEGATED = "foe", "self", "qualified", "negated"
_KD_ANY_RE = re.compile(r"\bknock(?:ed|s)? down\b|\bknockdown\b")
_KD_NEGATED_RE = re.compile(r"\b(?:cannot|can't|not|never) be knocked down\b")
_KD_SELF_RE = re.compile(r"\byou are knocked down\b|\byou (?:fall|are) knocked\b")
_KD_QUALIFIED_RE = re.compile(
    r"\bknocks? down (?!target foe\b|that foe\b|all\b|adjacent\b|nearby\b|foes\b|the\b)"
    r"[a-z]+ (?:foes?|creatures?|targets?|enemies)\b"
    r"|\b(?:attacking|moving|fleeing|casting|blinded|hexed|enchanted|knocked) (?:foes?|creatures?|targets?) are knocked down\b")


def knockdown_kind(text):
    """KD_FOE / KD_SELF / KD_QUALIFIED / KD_NEGATED for a NORMALISED template
    with a knock-down clause, or None when it has none."""
    low = text.lower()
    if not _KD_ANY_RE.search(low):
        return None
    if _KD_NEGATED_RE.search(low):
        return KD_NEGATED
    if _KD_SELF_RE.search(low):
        return KD_SELF
    if _KD_QUALIFIED_RE.search(low):
        return KD_QUALIFIED
    return KD_FOE


# --------------------------------------------------------------------------
# SKILLS-LW (2026-10-07, skills 67): what a conditional row's NUMBERS are gated on
# --------------------------------------------------------------------------
#
# `plain_served` is a ROW test -- any of COMPOUND_FLAGS anywhere holds the whole
# row back -- and it is the owner's definition, kept as it is. Read per SENTENCE
# instead, the 210 conditional SERVED rows are families, not one-offs: each
# SLOT-bearing sentence (the ones that carry a number the label would serve) is
#   GATE_NONE    no compound wording in it at all;
#   GATE_HIT     its only compound wording is if / when clauses that each say
#                the strike LANDS -- a subject (the attack, it, they, the skill's
#                own name) and a verb of landing, nothing about WHOM it lands on,
#                in what state, or how it fails;
#   GATE_OTHER   anything else: a predicate on the target or the caster, an
#                event ("whenever"), a count, a chance, an exception.
# and the row's family is HIT_ONLY (every slot sentence NONE or HIT, at least
# one HIT), NUMBER_UNGATED (every slot sentence NONE: the conditional wording is
# all in sentences that carry no number) or GATED. A sentence with compound
# wording and NO slot is DROPPED by a label row -- whatever it does, the row does
# not -- and the gate reads it for the two directions a drop can over-apply: a
# LIMITING clause (the row's own number cut under a predicate) and an EARLY END
# (the episode stops before its duration under a predicate). Read off our own
# patterns over the normalised text, never fitted to a record; ids, tokens and
# counts leave the parse, no clause does (skills 67).
GATE_NONE, GATE_HIT, GATE_OTHER = "none", "hit", "other"
GATE_QUALIFIED = "qualified"     # a knock-down sentence naming a STATE of the foe it fells
FAMILY_HIT_ONLY = "HIT_ONLY"
FAMILY_NUMBER_UNGATED = "NUMBER_UNGATED"
FAMILY_GATED = "GATED"
_COMPOUND_RES = tuple((f, re.compile(p)) for f, p in FLAG_PATTERNS if f in COMPOUND_FLAGS)
_COND_OPEN_RE = re.compile(r"\b(if|whenever|when)\b")
# a clause runs to the next punctuation or the next conditional opener; it is NOT
# cut at "and", so "it lands and <more>" reads as more than a landing (the
# conservative side: a false OTHER holds a row back, a false HIT would ship one)
_CLAUSE_END_RE = re.compile(r"[,.;:!?()]|\b(?:if|whenever|when)\b")
_LAND_VERBS = frozenset({"hits", "hit", "strikes", "lands"})
_LAND_OBJECTS = (("target", "foe"), ("your", "target"))
# words that make a subject something other than the strike itself: the caster
# ("you"), a failure ("fails to hit"), a state or a count
_HIT_SUBJECT_STOP = frozenset({"you", "fails", "fail", "to", "not", "never", "is", "are", "was",
                               "were", "be", "a", "an", "any", "more", "than", "foe", "foes",
                               "ally", "allies", "who", "which"})
# a dropped sentence that CUTS what the row serves, under a predicate (866's shape:
# the skill's own damage halved when the foe carries something)
_LIMITING_RE = re.compile(r"\b(?:half|less|fewer|reduced|only)\b|\bno (?:damage|effect)\b"
                          r"|\bfails?\b(?! to hit)|\bnot (?:deal|heal|inflict|take)\b")
# a dropped sentence that ENDS the effect early, under a predicate (a stance or an
# enchantment that stops when something happens)
_ENDS_EARLY_RE = re.compile(r"\bends (?:prematurely )?if\b")
# a USE requirement on the target the server does not judge ("must strike a <state>
# foe"); the chain grammar ("must follow a lead attack") is combo_req's and is
# judged (DAGGERS-B5), so it does not match
_TARGET_REQUIREMENT_RE = re.compile(
    r"\bmust (?:strike|hit|target|attack|be used on) (?:a|an) [a-z-]+ (?:foe|target|enemy|creature)s?\b")
_KD_VERB_RE = re.compile(r"\bknock(?:s|ed)? down\b")
_KD_STATE_RE = re.compile(
    r"\b(?:attacking|moving|casting|fleeing|running|hexed|enchanted|blinded|crippled|bleeding"
    r"|poisoned|burning|weakened|diseased|dazed|non-human|human|non-moving)\b")


def _clause_after(sentence, start):
    m = _CLAUSE_END_RE.search(sentence, start)
    return sentence[start:m.start() if m else len(sentence)].strip()


def bare_hit_clause(clause):
    """Does this if / when clause say only that the strike LANDS? A subject of at
    most four words with none of _HIT_SUBJECT_STOP, then a verb of landing, then
    at most 'target foe' / 'your target'. Our own reading; tested on invented
    phrases (test_skilldesc 1b)."""
    words = clause.split()
    for obj in _LAND_OBJECTS:
        if len(words) > len(obj) + 1 and tuple(words[-len(obj):]) == obj:
            words = words[:-len(obj)]
            break
    if len(words) < 2 or words[-1] not in _LAND_VERBS:
        return False
    subject = words[:-1]
    return len(subject) <= 4 and not set(subject) & _HIT_SUBJECT_STOP


def sentence_gate(sentence):
    """GATE_NONE / GATE_HIT / GATE_OTHER for one lower-cased sentence."""
    kinds = {f for f, rx in _COMPOUND_RES if rx.search(sentence)}
    if not kinds:
        return GATE_NONE
    if kinds - {FLAG_IF, FLAG_WHEN}:
        return GATE_OTHER
    opens = list(_COND_OPEN_RE.finditer(sentence))
    if not opens:
        return GATE_OTHER
    for m in opens:
        if m.group(1) == "whenever" or not bare_hit_clause(_clause_after(sentence, m.end())):
            return GATE_OTHER
    return GATE_HIT


def conditional_reading(norm):
    """SKILLS-LW: the per-sentence reading of one NORMALISED template, as a dict of
    tokens, booleans and sentence indices (no text): `gate_family` (None for a row
    with no compound wording), `slot_gates`, `dropped_conditional` (the number-free
    sentences with compound wording), `limiting`, `ends_early` (either among the
    dropped sentences), `target_requirement` (any sentence), and `knockdown_gate`
    -- the worst gate over the sentences that FELL someone (the verb, not the noun
    "knockdown", so "this knockdown lasts longer if ..." is a length, dropped),
    GATE_QUALIFIED for an unconditional one whose subject is a state of the foe."""
    info = []
    for _s, _e, t in sentences_of(norm):
        low = SLOT_RE.sub(" N ", t).lower()
        info.append((bool(SLOT_RE.search(t)), low, sentence_gate(low)))
    compound = any(g != GATE_NONE for _h, _l, g in info)
    slot_gates = [g for has, _l, g in info if has]
    if not compound:
        family = None
    elif not slot_gates or GATE_OTHER in slot_gates:
        family = FAMILY_GATED
    elif GATE_HIT in slot_gates:
        family = FAMILY_HIT_ONLY
    else:
        family = FAMILY_NUMBER_UNGATED
    dropped = [i for i, (has, _l, g) in enumerate(info) if not has and g != GATE_NONE]
    rank = {GATE_NONE: 0, GATE_HIT: 1, GATE_QUALIFIED: 2, GATE_OTHER: 3}
    kd_gate = None
    for _has, low, g in info:
        m = _KD_VERB_RE.search(low)
        if m is None:
            continue
        if g == GATE_NONE and _KD_STATE_RE.search(low[:m.start()]):
            g = GATE_QUALIFIED
        if kd_gate is None or rank[g] > rank[kd_gate]:
            kd_gate = g
    return {"gate_family": family, "slot_gates": slot_gates, "dropped_conditional": dropped,
            "limiting": any(_LIMITING_RE.search(info[i][1]) for i in dropped),
            "ends_early": any(_ENDS_EARLY_RE.search(info[i][1]) for i in dropped),
            "target_requirement": any(_TARGET_REQUIREMENT_RE.search(low) for _h, low, _g in info),
            "knockdown_gate": kd_gate}


# --------------------------------------------------------------------------
# the parser
# --------------------------------------------------------------------------

_MARKUP = (
    (re.compile(r"<c=[^>]*>|</c>"), ""),          # colour tags
    (re.compile(r'\[pl:"([^"]*)"\]'), r"\1"),     # plural forms
    (re.compile(r"\[s\]"), "s"),                  # the plural s
    (re.compile(r"%%"), "%"),                     # an escaped literal percent
)
_SLOT_GUARD = "\x00"


def normalise(text):
    """Strip the template markup the classifier does not care about.

    `%strN%` is left alone. Everything else the client's text engine handles
    (colour, `[s]`, `[pl:...]`, `%%`) is reduced to the plain word. The slots
    are fenced before the `%%` rewrite so a slot's closing `%` can never pair
    with the escape that follows it: the corpus spells a slotted percent
    `%strN%%%` (250 times, MEASURED) and never `%strN%%`, so nothing was lost
    on this build -- by ArenaNet's spelling, not by this function's design.
    """
    text = SLOT_RE.sub(lambda m: f"{_SLOT_GUARD}str{m.group(1)}{_SLOT_GUARD}", text)
    for pat, rep in _MARKUP:
        text = pat.sub(rep, text)
    return text.replace(_SLOT_GUARD, "%")


def parse_slots(text, window=48):
    """[(index, before, after)] for every `%strN%` in a NORMALISED template.

    `before` is the WHOLE prefix, because the classifier reads the slot's own
    sentence (Dismember names its Deep Wound sixty characters before the slot
    that numbers it); `after` is a `window`-character tail.
    """
    out = []
    for m in SLOT_RE.finditer(text):
        before = text[:m.start()]
        after = text[m.end():m.end() + window]
        # a neighbouring slot is just another number to the classifier
        out.append((int(m.group(1)), SLOT_RE.sub(" N ", before).lower(),
                    SLOT_RE.sub(" N ", after).lower()))
    return out


def _words(s):
    return re.findall(r"[a-z%+\-]+", s)


_CONDITION_RE = re.compile(
    r"\b(deep wound|cracked armor|on fire|bleeding|bleeds|bleed|blinded|blindness|blind"
    r"|burning|crippled|cripple|diseased|disease|poisoned|poison|dazed|weakness|weakened)\b")


def _sentence_before(before):
    """The part of `before` after the last sentence break: the slot's own sentence."""
    cut = max(before.rfind(". "), before.rfind("! "), before.rfind("? "))
    return before if cut < 0 else before[cut + 2:]


def _condition_before(before):
    """The condition whose duration this "for N seconds" slot is, or None.

    The nearest condition word in the slot's OWN sentence, when the words right
    before the slot are "for" (a duration). Dismember (337) names its Deep
    Wound at the head of the sentence and numbers it at the tail -- "inflict a
    Deep Wound ..., lowering ... maximum Health by 20% for N seconds" -- so a
    fixed short window misses it while the sentence does not. The sentence
    bound is what keeps "target foe is Crippled. For N seconds, you ..." a
    plain DURATION.
    """
    tail = " ".join(_words(before)[-3:])
    if not re.search(r"\bfor( an additional| the next| another)?\s*$", tail):
        return None
    # "Burning foes ... are HEXED for N seconds": the verb right before "for"
    # is the thing timed, and it is not a condition -- the condition word was
    # only an adjective on the subject (Ash Blast, 1085).
    if re.search(r"\b(hexed|enchanted|knocked|disabled|stunned|interrupted)\b", tail):
        return None
    hits = _CONDITION_RE.findall(_sentence_before(before))
    return CONDITION_WORDS.get(hits[-1]) if hits else None


def classify(before, after):
    """(label, detail) for the words around one slot. Our enum; never text."""
    aw = _words(after)
    bw = _words(before)
    a1 = aw[0] if aw else ""
    a2 = " ".join(aw[:2])
    a3 = " ".join(aw[:3])
    btail = " ".join(bw[-4:])
    btail6 = " ".join(bw[-6:])
    blast = bw[-1] if bw else ""
    sentence = _sentence_before(before)

    # -- phrasings decided by the words BEFORE the slot, whatever follows it
    if re.search(r"\b(healed|heals?|regain|regains)( target (other )?ally| you| all[a-z ]*allies| adjacent allies| party members)?( for)?\s*$", btail6) \
            and not a1.startswith("second"):
        return Label.HEAL, ""
    if re.search(r"\bmaximum\s*$", btail) and re.search(r"\bhealth|\bheal", sentence) \
            and not (aw and aw[0] in ("health", "energy")):
        return Label.HEAL, "maximum"
    if re.search(r"\bmaximum health (is|are) (increased|raised) by\s*$", btail6) \
            or re.search(r"\bhave (an additional|\+)\s*$", btail) and a1.startswith("health") \
            and not (len(aw) > 1 and aw[1].startswith(("regen", "degen"))):
        return Label.MAX_HEALTH, ""
    if re.search(r"\b(attributes?|magic|mastery|marksmanship|survival|storage|strength|tactics"
                 r"|expertise|casting|reaping|favor|healing prayers|prayers|communing|spawning"
                 r"|channeling|restoration|scythe|spear|leadership|command|motivation|dagger"
                 r"|critical strikes|deadly arts|shadow arts|swordsmanship|axe|hammer|curses"
                 r"|blood|death|soul|illusion|domination|inspiration|fast|energy storage"
                 r"|protection|smiting|divine|wilderness|beast|air|earth|fire|water)"
                 r"( attribute)?s? (is|are) (increased|boosted|raised|set to|reduced|lowered)( by| to)?( \+)?\s*$", btail6) \
            or re.search(r"\b(gain|gains|have|has) \+\s*$", btail) and re.search(r"\bto (all|these|your) [a-z ]*attributes|\bmagic\b|\bmastery\b|\battributes?\b", " ".join(aw[:5])):
        return Label.ATTRIBUTE, ""
    if re.search(r"\b(is|are) reduced by\s*$", btail) or re.search(r"\breduced by\s*$", btail):
        return (Label.DAMAGE_REDUCTION if re.search(r"\bdamage|\blife steal", sentence)
                else Label.REDUCTION), ""
    if re.search(r"\benergy (above|below|to)\s*$", btail):
        return Label.ENERGY, "cap"
    if a2.startswith("base damage") and "reduction" in a3:
        return Label.DAMAGE_REDUCTION, ""
    if blast == "by" and re.search(r"\bmaximum health\b", sentence) \
            and re.search(r"\b(increase|increases|raise|raises|boost|boosts)\b", sentence):
        return Label.MAX_HEALTH, ""

    # -- percentages: the slot is followed by a literal %
    if a1.startswith("%"):
        # the five words after the percent sign, so "of your maximum health"
        # reaches its noun; a percent label needs the thing it is a percent OF
        # named, or it is a plain PERCENT (reviewers ENG-2 / D4-R8: "faster"
        # alone was a movement speed and "of that" alone was a health share)
        tail = (aw[1:6] if a1 == "%" else [a1[1:]] + aw[1:5])
        tail = [w for w in tail if w]
        rest = " ".join(tail)
        if rest.startswith("faster") or rest.startswith("slower"):
            up = rest.startswith("faster")
            if re.search(r"\brecharge", btail6) or rest.startswith(("faster and recharge", "slower and recharge")):
                return Label.RATE_PERCENT, "recharge"
            if re.search(r"\bexpire", btail6):
                return Label.RATE_PERCENT, "expire"
            if "adrenaline" in btail6:
                return Label.RATE_PERCENT, "adrenaline"
            if "attack" in btail or rest.startswith(("faster and attack", "slower and attack")):
                return (Label.ATTACK_SPEED_UP if up else Label.ATTACK_SPEED_DOWN), ""
            if "cast" in btail or "activat" in btail:
                return Label.CAST_SPEED, ""
            if re.search(r"\b(move|moves|moving|movement|run|runs|running|walk|walks)\b", btail6):
                return (Label.MOVE_SPEED_UP if up else Label.MOVE_SPEED_DOWN), ""
            return Label.RATE_PERCENT, blast
        if rest.startswith("chance"):
            return (Label.BLOCK_CHANCE if "block" in " ".join(aw[:8]) or "block" in btail
                    else Label.CHANCE), ""
        if rest.startswith("armor penetration"):
            return Label.ARMOR_PENETRATION, ""
        if rest.startswith(("less damage", "more damage", "damage", "of the damage")) \
                or "damage" in tail[:3]:
            return Label.DAMAGE_PERCENT, ""
        if "health" in tail:
            return Label.HEALTH_PERCENT, ""
        if "energy" in tail:
            return Label.ENERGY_PERCENT, ""
        if rest.startswith("longer") or rest.startswith("shorter"):
            return Label.PERCENT, "duration"
        return Label.PERCENT, tail[0] if tail else ""

    # -- seconds
    if a1.startswith("second"):
        cond = _condition_before(before)
        if cond:
            return Label.CONDITION_DURATION, cond
        if re.search(r"disabled? (for|an additional)?\s*$", btail) or "disabled" in btail \
                or "recharge" in btail or "recharges" in btail:
            return Label.DISABLE_DURATION, ""
        if "knocked down" in btail or "knock down" in btail or "knockdown" in btail:
            return Label.KNOCKDOWN_DURATION, ""
        if re.search(r"\bdies? after\b", btail) or "lifespan" in btail:
            return Label.LIFETIME, ""
        if re.search(r"\bevery\s*$", btail):
            return Label.INTERVAL, ""
        if re.search(r"\b(for|for the next|lasts?|next|within|after|last)\s*$", btail) \
                or btail.endswith("for +") or btail.endswith("for an additional") \
                or btail.endswith("for the next") or blast in ("for", "next", "an", "additional"):
            return Label.DURATION, ""
        return Label.SECONDS, ""

    # -- damage
    if a1 in ELEMENT_WORDS and any(w.startswith("damage") for w in aw[1:5]):
        lbl = ELEMENT_WORDS[a1]
        return lbl, ("plus" if blast.endswith("+") else "")
    if blast.endswith("+") and a1 in ("against", "to", "vs"):
        return Label.PLUS_DAMAGE, ""
    if a1.startswith("damage"):
        if blast.endswith("+") or btail.endswith("an additional") or btail.endswith("additional") \
                or "extra" in btail:
            return Label.PLUS_DAMAGE, ""
        if blast.endswith("-") or "less" in btail or "reduced by" in btail or "fewer" in btail:
            return Label.DAMAGE_REDUCTION, ""
        return Label.DAMAGE, ""
    if a2.startswith("less energy") or a2.startswith("fewer energy"):
        return Label.ENERGY, "cost"
    if a2.startswith("less damage") or a2.startswith("fewer damage") or a1 == "less":
        return Label.DAMAGE_REDUCTION, ""
    if a2.startswith("more damage") or a2.startswith("extra damage") or a2.startswith("additional damage"):
        return Label.PLUS_DAMAGE, ""
    if a1 == "extra" and len(aw) > 1 and aw[1] in ELEMENT_WORDS:
        return ELEMENT_WORDS[aw[1]], "plus"

    # -- health
    if a2.startswith("health regeneration") or a2.startswith("health regen"):
        return Label.HEALTH_REGEN, ""
    if a2.startswith("health degeneration") or a2.startswith("health degen"):
        return Label.HEALTH_DEGEN, ""
    if a2.startswith("maximum health") or a2.startswith("max health") \
            or re.search(r"maximum health\s*(is|are)\s*(increased|reduced)\s*by\s*$", btail):
        return Label.MAX_HEALTH, ""
    if a1.startswith("health") or a1 == "hp":
        if re.search(r"\b(steal|steals|drain|drains|from)\b", btail) or "from" in a3:
            return Label.LIFE_STEAL, ""
        if re.search(r"\b(lose|loses|sacrifice|sacrifices|losing|cost|costs)\b", btail):
            return Label.HEALTH, "loss"
        if re.search(r"\b(healed|heal|heals|gain|gains|regain|restored|restore|healing|receives?)\b", btail) \
                or blast.endswith("+"):
            return Label.HEAL, ""
        if "maximum" in btail:
            return Label.MAX_HEALTH, ""
        return Label.HEALTH, ""

    # -- energy
    if a2.startswith("maximum energy") or a2.startswith("max energy"):
        return Label.MAX_ENERGY, ""
    if a2.startswith("energy regeneration") or a2.startswith("energy regen"):
        return Label.ENERGY_REGEN, ""
    if a2.startswith("energy degeneration") or a2.startswith("energy degen"):
        return Label.ENERGY_DEGEN, ""
    if a1.startswith("energy"):
        if re.search(r"\b(lose|loses|drain|drains|steal|steals|losing)\b", btail):
            return Label.ENERGY_LOSS, ""
        return Label.ENERGY, ""
    if a2.startswith("less energy") or a2.startswith("fewer energy"):
        return Label.ENERGY, "cost"

    # -- the rest of the vocabulary
    if "adrenaline" in a3:
        return Label.ADRENALINE, ""
    if a1.startswith("armor") or a1 == "ar" or a2.startswith("elemental armor") \
            or a2.startswith("base armor"):
        return Label.ARMOR, ""
    if re.search(r"\b(a|of) level\s*$", btail) or blast == "level":
        return Label.LEVEL, ""
    if a1 in ("foe", "foes", "ally", "allies", "party", "spell", "spells", "attack", "attacks",
              "hex", "hexes", "enchantment", "enchantments", "condition", "conditions",
              "skill", "skills", "minion", "minions", "corpse", "corpses", "time", "times",
              "strike", "strikes", "arrow", "arrows", "creature", "creatures", "target", "targets",
              "point", "points", "level", "levels", "other", "additional", "more", "of", "shot",
              "shots", "hit", "hits", "spirit", "spirits", "signet", "signets", "stance", "stances",
              "item", "items", "bones", "bone", "knock", "charges", "uses", "clone", "clones",
              "negative", "adjacent", "nearby", "incoming", "binding", "random", "different",
              "hexhexes", "enchanted", "attacking", "melee", "ranged", "shout", "shouts",
              "chant", "chants", "echo", "echoes", "trap", "traps", "ward", "wards"):
        return Label.COUNT, a1
    if re.search(r"\b(up to|maximum|next|first|additional)\s*$", btail) \
            or re.search(r"\b(up to|maximum)\s+\S*\s*$", btail):
        return Label.COUNT, a1
    return Label.UNPARSED, a2


def parse_row(text):
    """(slots, flags) for one template: [(index, label, detail)], frozenset(FLAG_*)."""
    norm = normalise(text)
    slots = [(n,) + tuple(classify(b, a)) for n, b, a in parse_slots(norm)]
    return slots, row_flags(norm)


LITERAL_MATCH = "LITERAL_MATCH"
LITERAL_MISS = "LITERAL_MISS"


def literal_constants(text):
    """The integers the template prints as TEXT (Rush's 25, Deep Freeze's 66)."""
    plain = SLOT_RE.sub(" ", normalise(text))
    return {int(x) for x in re.findall(r"(?<![\w%])\d+", plain)}


def literal_check(rec, text, shown, mapping=None):
    """[(index, field, value, LITERAL_MATCH | LITERAL_MISS)] for every flat,
    non-zero, non-sentinel field the template does NOT number with a slot.

    A census, not a verdict: 255 of 358 such fields in the corpus are printed
    literally (the flat 25 behind "move 25% faster"), and 103 are constants the
    engine holds that the text never states. Neither is a conflict -- the
    template is free not to mention a number -- but the match half is what
    lets a reader see that a bit-clear flat slot IS the text's constant.
    """
    mapping = mapping or SLOT_FIELD
    lits = literal_constants(text)
    out = []
    for n, field in mapping.items():
        if n in shown:
            continue
        lo, hi, _on = field_endpoints(rec, field)
        if lo != hi or lo == 0 or lo >= SENTINEL_FLOOR:
            continue
        out.append((n, field, lo, LITERAL_MATCH if lo in lits else LITERAL_MISS))
    return out


# --------------------------------------------------------------------------
# the hand rows as a second witness
# --------------------------------------------------------------------------

# A `skill_effect` label (world.toml, the wiki's progression-variable name) and
# the FAMILY of our labels it names. Families rather than one-to-one because
# the hand rows spell one meaning several ways ("Heal" / "Healing" / "Maximum
# heal") and our enum splits one wiki word several ways (ENERGY / ENERGY_LOSS).
# A hand label absent here is NOT COMPARABLE and is counted, not judged.
HAND_FAMILY = {
    "Fire damage": {Label.FIRE_DAMAGE}, "Cold damage": {Label.COLD_DAMAGE},
    "Lightning damage": {Label.LIGHTNING_DAMAGE}, "Earth damage": {Label.EARTH_DAMAGE},
    "Holy damage": {Label.HOLY_DAMAGE}, "+ Holy damage": {Label.HOLY_DAMAGE},
    # "+N <element> damage" on an attack: the wiki's variable is "+ Lightning
    # damage" (Spear of Lightning, world.toml 1551's own `verified`) and the
    # hand row wrote the family name. Our parse keeps the element as `plus`
    # detail; the family accepts it so the finer reading is not a conflict.
    "+ Damage": {Label.PLUS_DAMAGE, Label.DAMAGE}
                | {(lbl, "plus") for lbl in ELEMENT_WORDS.values()},
    "Damage on attack": {Label.DAMAGE, Label.PLUS_DAMAGE},
    # CASTAI-ZF21: Distracting Shot 399's own progression name (GWW); the client's
    # template reads "deals only %str1% damage", which the parser labels DAMAGE.
    "Armor-ignoring damage": {Label.DAMAGE},
    # CHAN55 (studies/skills 68.3): Vampiric Gaze 153's hand row -- OUR label for the
    # template's steal slot (GWW's own progression name is UNVERIFIED, not read).
    "Life stealing": {Label.LIFE_STEAL},
    "Damage reduction": {Label.DAMAGE_REDUCTION},
    "Heal": {Label.HEAL}, "Healing": {Label.HEAL}, "Maximum heal": {Label.HEAL},
    "Heal per energy lost": {Label.HEAL},
    "+ Maximum health": {Label.MAX_HEALTH}, "+ Max health": {Label.MAX_HEALTH},
    "Health degeneration": {Label.HEALTH_DEGEN},
    # SKILLS-RG (2026-10-07, studies/skills 64): the hand rows 446 and 288 name it,
    # and the parse reads both slots HEALTH_REGEN at str1 -- AGREE, not NOT_COMPARABLE.
    "Health regeneration": {Label.HEALTH_REGEN},
    "Health threshold %": {Label.HEALTH_PERCENT},
    "Energy": {Label.ENERGY, Label.ENERGY_LOSS}, "Energy gain": {Label.ENERGY},
    "Energy loss": {Label.ENERGY_LOSS, Label.ENERGY},
    "Energy per melee block": {Label.ENERGY},
    "Movement speed increase": {Label.MOVE_SPEED_UP},
    "Movement speed decrease": {Label.MOVE_SPEED_DOWN},
    "Attack speed increase": {Label.ATTACK_SPEED_UP},
    "Attack speed decrease": {Label.ATTACK_SPEED_DOWN},
    "Armor penetration %": {Label.ARMOR_PENETRATION},
    "Block chance %": {Label.BLOCK_CHANCE, Label.CHANCE},
    "Duration": {Label.DURATION},
}
for _c in CONDITION_NAMES:
    HAND_FAMILY[_c] = {(Label.CONDITION_DURATION, _c)}
    HAND_FAMILY[_c + " duration"] = {(Label.CONDITION_DURATION, _c)}
# A hand row names a FIELD, never an index: `scale_means` is the scale field.
HAND_FIELD = (("scale_means", "scale"), ("bonus_scale_means", "bonus_scale"))


def hand_agrees(label, detail, means):
    """True / False, or None when the hand label is not comparable."""
    fam = HAND_FAMILY.get(means)
    if fam is None:
        return None
    return label in fam or (label, detail) in fam


def referee_hand_row(slots, hand_row, mapping=None):
    """[(means_key, index, hand_label, parsed_label, verdict)] for one hand row.

    The hand row names a FIELD; `mapping` says which `%strN%` numbers that
    field; the verdict compares the hand label with the label the parser read
    AT THAT INDEX: AGREE, CONFLICT, NO_SLOT (the template numbers no such
    index), NOT_COMPARABLE (a hand label outside HAND_FAMILY). `index` in the
    result is the one the mapping gave.

    The verdict is read from the TEMPLATE, so the known-bad arm is a
    measurement: under `shifted()` the 51 AGREE collapse to 3 (shift 2: 2),
    the rest NO_SLOT or CONFLICT. The first version short-circuited to a
    MAPPING_CONFLICT computed from the mapping alone -- a check that could not
    fail on data, counted as a witness (reviewers D4-R4 / ENG-3).

    A repeated index keeps its FIRST label here; a template that labels one
    index two ways is listed separately (`analyse()`'s `self_conflicts`).
    """
    mapping = mapping or SLOT_FIELD
    index_of = {field: n for n, field in mapping.items()}
    out = []
    by_index = {}
    for n, label, detail in slots:
        by_index.setdefault(n, (label, detail))
    for key, field in HAND_FIELD:
        means = hand_row.get(key)
        if not means:
            continue
        index = index_of.get(field)
        if means not in HAND_FAMILY:
            out.append((key, index, means, None, "NOT_COMPARABLE"))
            continue
        if index is None or index not in by_index:
            out.append((key, index, means, None, "NO_SLOT"))
            continue
        label, detail = by_index[index]
        ok = hand_agrees(label, detail, means)
        out.append((key, index, means, label if not detail else f"{label}:{detail}",
                    "AGREE" if ok else "CONFLICT"))
    return out


# --------------------------------------------------------------------------
# corpus loading and the whole-corpus analysis
# --------------------------------------------------------------------------

def load_corpus(exe=None, dat=None, language=0):
    """(records, texts, ix, exe, why): the player corpus, id -> record and id -> template.

    Needs the pinned exe and the archive. Raises (SystemExit from pinned.find,
    or LookupError) rather than returning something empty. A description the
    archive cannot resolve is `None` in `texts` -- `analyse()` counts it
    (`n_unreadable`, tier UNREADABLE) instead of folding it into "no slot"
    (0 today, MEASURED; on another build or language it would not be silent).
    """
    import textrec
    exe, why = (exe, "given") if exe else find_exe()
    ix = textrec.TextIndex(exe, dat or textrec.DEFAULT_DAT, language)
    data = ix.pe.data
    base, count, _score = skilltable.locate_table(data)
    rows = [skilltable.parse_record(data, base, i) for i in range(count)]
    corpus = set(skilltable.player_corpus(rows))
    records = {r["id"]: r for r in rows if r["id"] in corpus}
    texts = {sid: ix.get(records[sid]["description_id"]) for sid in sorted(corpus)}
    return records, texts, ix, exe, why


def hand_rows(world=None):
    """{skill_id: row}: the HAND `skill_effect` rows of content.load() -- every row
    NOT carrying `tier = "label"`, whichever layer it came from. The label tier
    (`loaded_label_rows`) is generated FROM this module's parse, so counting it
    as a hand witness would be one witness counted twice."""
    import content
    world = world or content.load()
    return {int(k): dict(v) for k, v in world.rows("skill_effect").items()
            if v.get("tier") != LABEL_TIER}


def loaded_label_rows(world=None):
    """{skill_id: row}: the `tier = "label"` skill_effect rows content.load() sees
    -- the emitted overlay, as the server reads it ({} on a machine without it)."""
    import content
    world = world or content.load()
    return {int(k): dict(v) for k, v in world.rows("skill_effect").items()
            if v.get("tier") == LABEL_TIER}


def analyse(records, texts, hand=None, mapping=None):
    """The whole referee over a corpus. Returns a plain dict of counts and lists.

    Everything in it is a count, an id, an index, a verdict or one of our
    labels -- no template text.
    """
    mapping = mapping or SLOT_FIELD
    hand = hand or {}
    rows = {}
    verdicts = collections.Counter()
    verdict_by_index = collections.Counter()
    labels = collections.Counter()
    label_by_index = collections.Counter()
    conflicts = []
    indeterminate = []
    hidden = []          # bit set, endpoints differ, no slot shows it
    hand_results = []
    literals = collections.Counter()
    flags = collections.Counter()
    blocking = collections.Counter()     # RECOGNISED rows per unserved label
    self_conflicts = []  # (sid, index, [labels]): one index, two labels
    n_unreadable = 0
    for sid in sorted(records):
        rec = records[sid]
        text = texts.get(sid)
        if text is None:
            n_unreadable += 1
            rows[sid] = {"id": sid, "type_code": int(rec["type_code"]), "slots": [],
                         "flags": [], "literals": [], "tier": "UNREADABLE"}
            continue
        slots, fl = parse_row(text)
        for f in fl:
            flags[f] += 1
        norm = normalise(text)
        # a slot printed as a percentage (`%strN%%%` in the corpus's spelling,
        # `%strN%%` once normalised): its label must be one the consumers read
        # as a percent, or the number is not what the label says (292's HEAL
        # is "N% of the amount you lost", not N Health -- reviewer LT-R5)
        percent_at = {int(n) for n in _PERCENT_SLOT_RE.findall(norm)}
        # every condition the text names, numbered by a slot or not: a named
        # condition no slot numbers is a clause the label tier drops (228's
        # Cracked Armor) or a heal's own condition (943) -- the gate decides
        named = sorted({CONDITION_WORDS[w] for w in _CONDITION_RE.findall(norm.lower())})
        row = {"id": sid, "type_code": int(rec["type_code"]), "slots": [], "flags": sorted(fl),
               "conditions_named": named,
               # SKILLS-LU: a per-row measurement of the template (sha256[:16] of
               # the raw text), so a reading recorded against one template
               # (CLASS_HEAL_READINGS) is void the day the text changes
               "template_sha16": template_sha16(text),
               # SKILLS-LV: what a knock-down clause knocks down (a token or None)
               "knockdown": knockdown_kind(norm)}
        # SKILLS-LW: what the row's numbers are gated on, sentence by sentence
        row.update(conditional_reading(norm))
        labels_at = collections.defaultdict(set)
        for n, label, _detail in slots:
            labels_at[n].add(label)
        for n in sorted(labels_at):
            if len(labels_at[n]) > 1:
                self_conflicts.append((sid, n, sorted(labels_at[n])))
        seen = set()
        row["literals"] = literal_check(rec, text, {n for n, _l, _d in slots}, mapping)
        for lit in row["literals"]:
            literals[lit[-1]] += 1
        # SKILLS-LV: each slot's own sentence -- which slots share it (so a
        # condition slot knows whether a DURATION slot governs it), and for a
        # condition slot whether its wording is a rider and of which class
        sent_of = slot_sentences(norm)
        label_of_index = {n: label for n, label, _d in slots}
        for k, (n, label, detail) in enumerate(slots):
            verdict, field, lo, hi = referee_slot(n, rec, mapping)
            si, sentence, idx_here = sent_of.get(k, (None, "", ()))
            rider, rider_weapon = (condition_rider(sentence) if label == Label.CONDITION_DURATION
                                   else (None, None))
            row["slots"].append({"index": n, "field": field, "verdict": verdict,
                                 "lo": lo, "hi": hi, "label": label, "detail": detail,
                                 "percent": n in percent_at,
                                 "sentence": si,
                                 "governed": sentence_governed(sentence, {label_of_index[i] for i in idx_here
                                                                          if i in label_of_index}),
                                 "rider": rider, "rider_weapon": rider_weapon})
            labels[label] += 1
            label_by_index[(n, label)] += 1
            if n in seen:
                continue         # a repeated index is one slot refereed once
            seen.add(n)
            verdicts[verdict] += 1
            verdict_by_index[(n, verdict)] += 1
            if verdict in CONFLICTS:
                conflicts.append((sid, n, verdict, field, lo, hi))
            elif verdict == INDETERMINATE:
                indeterminate.append((sid, n, field, lo, hi))
        for n, field in mapping.items():
            lo, hi, on = field_endpoints(rec, field)
            if on and lo != hi and n not in seen:
                hidden.append((sid, n, field, lo, hi))
        if sid in hand:
            for r in referee_hand_row(slots, hand[sid], mapping):
                hand_results.append((sid,) + r)
        # per-row tier: SERVED when EVERY slot has a consumer for its
        # (label, index, type_code); the reasons keeping a row out are counted
        # per row as "LABEL strN: reason"
        reasons = {}
        for s in row["slots"]:
            why = served_reason(s["label"], s["index"], rec["type_code"])
            if why is not None:
                reasons[f"{s['label']} str{s['index']}: {why}"] = True
        if not slots:
            row["tier"] = "NO_SLOT"
        elif any(s["label"] == Label.UNPARSED for s in row["slots"]):
            row["tier"] = "UNPARSED"
        elif not reasons:
            row["tier"] = "SERVED"
        else:
            row["tier"] = "RECOGNISED"
            for key in reasons:
                blocking[key] += 1
        rows[sid] = row
    tiers = collections.Counter(r["tier"] for r in rows.values())
    return {
        "mapping": dict(mapping),
        "rows": rows,
        "n_rows": len(rows),
        "n_with_slot": sum(1 for r in rows.values() if r["slots"]),
        "n_slot_occurrences": sum(len(r["slots"]) for r in rows.values()),
        "verdicts": dict(verdicts),
        "verdict_by_index": {f"str{n}:{v}": c for (n, v), c in sorted(verdict_by_index.items())},
        "labels": dict(labels),
        "label_by_index": {f"str{n}:{l}": c for (n, l), c in sorted(label_by_index.items())},
        "tiers": dict(tiers),
        "conflicts": conflicts,
        "indeterminate": indeterminate,
        "hidden_progressions": hidden,
        "self_conflicts": self_conflicts,
        "n_unreadable": n_unreadable,
        "hand": hand_results,
        "hand_summary": dict(collections.Counter(r[-1] for r in hand_results)),
        "literals": dict(literals),
        "blocking": dict(blocking),
        "flags": dict(flags),
    }


def by_type(report, records):
    """{type_code: {n, with_slot, tiers..., conflicts, indeterminate}}."""
    out = {}
    for sid, row in report["rows"].items():
        t = out.setdefault(row["type_code"], collections.Counter())
        t["n"] += 1
        if row["slots"]:
            t["with_slot"] += 1
        t[row["tier"]] += 1
        for s in row["slots"]:
            if s["verdict"] in CONFLICTS:
                t["conflict_slots"] += 1
            elif s["verdict"] == INDETERMINATE:
                t["indeterminate_slots"] += 1
    return out


# --------------------------------------------------------------------------
# the coverage census (DESKWORK-Q7)
# --------------------------------------------------------------------------

GRADE_MODELLED = "modelled"          # a HAND skill_effect row: acts beyond its icon
GRADE_LABEL = "label-only"           # a generated label-tier row (SKILLS-LT): acts, marked
GRADE_EPISODE = "episode-only"       # EFFECT_TYPES: icon, timer, expiry; no numbers
GRADE_EPISODE_REFUSED = "episode-refused"   # EFFECT_TYPES but resolve_duration refuses
GRADE_NOTHING = "nothing"


def census(records, hand, rank=12, labels=None):
    """{skill_id: grade}, what the server resolves for each corpus row TODAY.

    `effects.applies_effect` decides the episode; `effects.resolve_duration` at
    `rank` decides whether that episode would actually apply (FINDINGS 12/13's
    refusals). A hand row wins over both: it is the one tier that acts. A
    label-tier row (`labels`, the loaded overlay) grades `label-only`, never
    `modelled` -- the fidelity judge's condition (deskwork D4 step 4): a skill
    served from a parsed label must not read as a hand-verified one.
    """
    import effects
    labels = labels or {}
    out = {}
    for sid, rec in records.items():
        if sid in hand:
            out[sid] = GRADE_MODELLED
            continue
        if sid in labels:
            out[sid] = GRADE_LABEL
            continue
        if effects.applies_effect(rec):
            try:
                effects.resolve_duration(rec, rank)
                out[sid] = GRADE_EPISODE
            except effects.EffectError:
                # the refusal class and nothing else: a code defect in the
                # resolver must surface, not grade as "refused" (ENG-10)
                out[sid] = GRADE_EPISODE_REFUSED
            continue
        out[sid] = GRADE_NOTHING
    return out


def census_by_type(records, grades, report=None):
    """type_code -> Counter(n, modelled, label-only, episode-only, episode-refused,
    nothing, with_slot, SERVED, RECOGNISED, UNPARSED, NO_SLOT)."""
    out = {}
    for sid, rec in records.items():
        t = out.setdefault(int(rec["type_code"]), collections.Counter())
        t["n"] += 1
        t[grades[sid]] += 1
        if report is not None:
            row = report["rows"][sid]
            if row["slots"]:
                t["with_slot"] += 1
            t[row["tier"]] += 1
    return out


def type_names(ix, codes):
    """type_code -> the client's own word for it, via typenames (run time)."""
    import typenames
    out = {}
    for c in codes:
        name = typenames.ROSETTA.get(c)
        if name is None and c in typenames.TYPE_STRING_ID:
            name = ix.get(typenames.TYPE_STRING_ID[c][1])
        out[c] = name or f"type {c}"
    return out


# --------------------------------------------------------------------------
# the label tier (DESKWORK-D4 step 4, SKILLS-LT, 2026-09-23)
# --------------------------------------------------------------------------
#
# THE OWNER'S DECISION (2026-09-23, on the failed step-3 gate): ship the PLAIN
# SERVED rows now as a marked tier; the residue is per-skill work. "Plain" is
# defined HERE, in code: tier SERVED and none of COMPOUND_FLAGS (IF, WHEN,
# FOR_EACH, WHILE, EXCEPTION, CHANCE) -- the six wordings a label would drop,
# making the skill fire unconditionally. 341 SERVED = 210 conditional + 131
# plain on build 38797 (MEASURED; `plain_served`).
#
# WHAT LEAVES: one `[skill_effect.<id>]` row per shipped skill carrying ONLY
# the fields the consumers read (`scale_means` / `bonus_scale_means`, the
# means strings the hand rows use), the record's `type_code`, `tier = "label"`,
# a `tier_detail` list of our own tokens, and client-table provenance whose
# `verified` records each slot's agreement as numbers and enums. No text: the
# whole vocabulary a row may contain is `OVERLAY_VOCABULARY`, and
# `text_leak()` names any string outside it.
#
# THE GATE ("A LABEL DOES NOT SAY WHEN", authsrv's rule for skill_damage,
# applied to every consumer): the tier says a consumer EXISTS for the
# (label, index, type); the gate asks whether that consumer acting at that
# skill's cast does what retail does. A row the server would OVER-apply is
# EXCLUDED with a reason (`EXCL_*`); one it would UNDER-apply ships with the
# shortfall named in `tier_detail` (`DETAIL_*`). Every exclusion is counted
# and written into the overlay's header, so the set never shrinks silently.

LABEL_TIER = "label"
LABELS_FILE = "skill_labels.toml"
EXTRACTOR = "toolkit/clientscan/skilldesc.py"
SOURCE = "client-table"

# Our label -> the means string the consumer compares against: the hand rows'
# vocabulary (world.toml; authsrv SCALE_MEANS_DAMAGE / SCALE_MEANS_HEAL,
# effects.CONDITION_BY_NAME, episodemods.MOVE_SPEED_MEANS and the attack-speed
# pair, combatmath.BASE_PENETRATION_MEANS, glyph_energy_amount's "Energy").
# A "+N <element> damage" on an attack is the additive "+ Damage" (the
# precedent is Spear of Lightning 1551's hand row): the bonus rides the swing
# and is added after armour, whatever its element word.
MEANS_OF = {
    Label.FIRE_DAMAGE: "Fire damage", Label.COLD_DAMAGE: "Cold damage",
    Label.LIGHTNING_DAMAGE: "Lightning damage", Label.EARTH_DAMAGE: "Earth damage",
    Label.HOLY_DAMAGE: "Holy damage", Label.PLUS_DAMAGE: "+ Damage",
    Label.HEAL: "Heal",
    Label.ARMOR_PENETRATION: "Armor penetration %",
    Label.MOVE_SPEED_UP: "Movement speed increase",
    Label.MOVE_SPEED_DOWN: "Movement speed decrease",
    Label.ATTACK_SPEED_UP: "Attack speed increase",
    Label.ATTACK_SPEED_DOWN: "Attack speed decrease",
    Label.ENERGY: "Energy",
}
DETAIL_PLUS = "plus"
FIELD_OF_INDEX = {1: "scale_means", 2: "bonus_scale_means"}   # str3 is the episode's
DAMAGE_LABELS = frozenset({Label.FIRE_DAMAGE, Label.COLD_DAMAGE, Label.LIGHTNING_DAMAGE,
                           Label.EARTH_DAMAGE, Label.HOLY_DAMAGE, Label.PLUS_DAMAGE})
STANDALONE_DAMAGE = DAMAGE_LABELS - {Label.PLUS_DAMAGE}


def damage_labels():
    """DAMAGE_LABELS, with the untyped DAMAGE while PLAIN_DAMAGE is on. The two
    constants above are what every row emitted before 2026-11-28 was cut by and
    are left exactly as they were; build_label_row asks these two functions."""
    return DAMAGE_LABELS | {Label.DAMAGE} if PLAIN_DAMAGE else DAMAGE_LABELS


def standalone_damage():
    """STANDALONE_DAMAGE likewise: untyped damage is a skill's OWN amount, the
    kind spell_burst covers a radius with."""
    return STANDALONE_DAMAGE | {Label.DAMAGE} if PLAIN_DAMAGE else STANDALONE_DAMAGE


def damage_means():
    """Every means string that is damage on a FOE -- for the checker, which must
    know a forced row's means for what it is whether or not the switch is on."""
    return {MEANS_OF[l] for l in DAMAGE_LABELS} | {PLAIN_DAMAGE_MEANS}

# The record's target byte, as the server resolves it (effects.TARGET_KINDS;
# authsrv.AREA_TARGET_BYTE): a consumer that ACTS ON THE CAST'S TARGET at the
# cast -- skill_damage, skill_condition -- is right only when that target is
# a foe (5) or the burst's aim (16); `cast_recipient` places a heal on the
# caster (0), the selected ally (3) or another ally (4), and hands every
# other byte to the SELECTED agent, a foe included.
FOE_TARGET_BYTES = frozenset({5, 16})
HEAL_TARGET_BYTES = frozenset({0, 3, 4})
SELF_TARGET_BYTE = 0            # cast_recipient: the caster, whatever is selected
AREA_BURST_TARGET_BYTE = 16     # authsrv.AREA_TARGET_BYTE
SPELL_TYPE = 5                  # authsrv.SPELL_TYPE_CODE: the one type spell_burst bursts
ATTACK_TYPE = 14                # authsrv.ATTACK_TYPE_CODE: the one type the chain gate runs for
PET_ATTACK_TYPE = 20
# The labels whose number IS a percentage, as their consumers read it
# (episodemods' speed terms, combatmath.BASE_PENETRATION_MEANS). A slot printed
# with a literal `%` and labelled anything else is a number the label misreads.
PERCENT_LABELS = frozenset({Label.ARMOR_PENETRATION, Label.MOVE_SPEED_UP, Label.MOVE_SPEED_DOWN,
                            Label.ATTACK_SPEED_UP, Label.ATTACK_SPEED_DOWN})
MOVE_SPEED_LABELS = frozenset({Label.MOVE_SPEED_UP, Label.MOVE_SPEED_DOWN})

EXCL_HAND_ROW = "HAND_ROW"                    # a hand row exists; the tier sits under it
EXCL_SELF_CONFLICT = "SELF_CONFLICT"          # one index, two labels: the parse disagrees
EXCL_DURATION_ONLY = "DURATION_ONLY"          # every slot is the episode's own duration
EXCL_PERCENT_SLOT = "PERCENT_SLOT"            # a `%` slot under a non-percent label (292: N% of a loss, read as N Health)
EXCL_CONDITION_ON_EPISODE = "CONDITION_ON_EPISODE"   # the episode inflicts it LATER
EXCL_PET_ATTACK = "PET_ATTACK"                # no pet is modelled
EXCL_CHAIN_REQUIREMENT = "CHAIN_REQUIREMENT"  # combo_req on a non-attack: the E5 chain gate is attacks-only (DAGGERS-B5)
EXCL_UNMODELLED_CLASS = "UNMODELLED_CLASS"    # spirits / minions / a pet / a corpse / fleshiness: no such object here
EXCL_RECIPIENT_NOT_A_FOE = "RECIPIENT_NOT_A_FOE"     # damage / condition; target byte not 5 / 16
EXCL_RECIPIENT_NOT_AN_ALLY = "RECIPIENT_NOT_AN_ALLY"  # heal; target byte not 0 / 3 / 4
EXCL_HEAL_RECIPIENT_CLASS = "HEAL_RECIPIENT_CLASS"    # a byte-0 heal on a CLASS (party, adjacent): the caster may not be in it (1262, 943)
# SKILLS-LV (2026-09-25, skills 60): the condition-on-episode class split three ways
EXCL_EPISODE_REFUSED = "EPISODE_REFUSED"              # an on-hit rider whose EPISODE never opens here (926: its duration is INDETERMINATE) -- a rider with nothing to ride
EXCL_CONDITION_RIDER_CLASS = "CONDITION_RIDER_CLASS"  # an on-hit rider whose weapon class has no reader (RIDER_WEAPON_READERS: any / physical / melee)
EXCL_CONDITION_RIDER_NO_EPISODE = "CONDITION_RIDER_NO_EPISODE"   # rider wording on a NON-episode type: the at-cast consumer would inflict it at the cast
# SKILLS-LW (2026-10-07, skills 67): the hit-gated set's own over-applications, each
# AFTER every rule above, so a row both refuse keeps the older reason
EXCL_TARGET_REQUIREMENT = "TARGET_REQUIREMENT"   # "must strike a <state> foe": a use requirement no server path judges (778, 1636) -- the skill would fire on any foe
EXCL_HIT_NOT_EVALUATED = "HIT_NOT_EVALUATED"     # a bare "if it hits" on a NON-attack: no strike verdict gates its land (171 237 824 1374, spells)
EXCL_LIMITING_CLAUSE = "LIMITING_CLAUSE"         # a dropped conditional sentence CUTS the row's own number (866: half damage under a predicate)
EXCL_ENDS_EARLY = "ENDS_EARLY"                   # a dropped conditional sentence ENDS the effect before its duration (995 1037 1514 1728)
EXCLUSIONS = (EXCL_HAND_ROW, EXCL_SELF_CONFLICT, EXCL_DURATION_ONLY, EXCL_PERCENT_SLOT,
              EXCL_CONDITION_ON_EPISODE, EXCL_EPISODE_REFUSED, EXCL_CONDITION_RIDER_CLASS,
              EXCL_CONDITION_RIDER_NO_EPISODE, EXCL_PET_ATTACK, EXCL_CHAIN_REQUIREMENT,
              EXCL_UNMODELLED_CLASS, EXCL_RECIPIENT_NOT_A_FOE, EXCL_RECIPIENT_NOT_AN_ALLY,
              EXCL_HEAL_RECIPIENT_CLASS, EXCL_TARGET_REQUIREMENT, EXCL_HIT_NOT_EVALUATED,
              EXCL_LIMITING_CLAUSE, EXCL_ENDS_EARLY)

DETAIL_AREA_BURST = "AREA_BURST"              # spell_burst covers the radius (byte 16, Spell, at cast, no projectile, no duration)
DETAIL_AREA_ONE_TARGET = "AREA_ONE_TARGET"    # area wording; the server reaches one recipient
DETAIL_INDETERMINATE = "INDETERMINATE_SLOT"   # a labelled slot the consumer refuses (54.3)
DETAIL_CONDITION_BIT_CLEAR = "CONDITION_BIT_CLEAR_REFUSED"   # skill_condition refuses a bit-clear slot
DETAIL_SECOND_CONDITION = "SECOND_CONDITION_DROPPED"   # skill_condition returns one
DETAIL_DURATION_UNMODELLED = "DURATION_UNMODELLED"     # a non-episode record with a duration: an area over time, a timed clause the at-cast path never runs
DETAIL_CONDITION_UNNUMBERED = "CONDITION_UNNUMBERED"   # a condition the text names and no slot numbers: dropped (228's Cracked Armor)
DETAIL_LITERAL_DROPPED = "LITERAL_DROPPED"             # a constant printed in the text (25% armor penetration) that no field reads
DETAIL_CHAIN_STEP_NOT_ADVANCED = "CHAIN_STEP_NOT_ADVANCED"   # "counts as an off-hand attack" on a non-attack: the chain never advances
DETAIL_CLAUSE_MOVE_SPEED = "CLAUSE_MOVE_SPEED"         # a move-speed clause with no MOVE_SPEED label (1996)
# SKILLS-LU (2026-09-23, skills 59): the first residue consumers, each named
# on the rows it covers -- like AREA_BURST, a mark that says which machinery
# the row rides, not an under-application.
DETAIL_AREA_CASTER = "AREA_CASTER"            # authsrv.caster_area: byte 0, a Spell, a radius, no projectile -- bursts from the CASTER (a duration beside it is marked DURATION_UNMODELLED)
DETAIL_HEAL_PARTY = "HEAL_PARTY"              # authsrv.party_heal_radius: the caster and its allies within the record's radius (a byte-0 class heal read INCLUDES_CASTER)
DETAIL_CHAIN_GATED = "CHAIN_GATED"            # combo_req on a non-attack: judged at the PLAYER's E5; a BODY's cast lands on NOBODY (no body chain: unmet by construction, retail's bodies meet it -- less)
DETAIL_CHAIN_STEP_ADVANCES = "CHAIN_STEP_ADVANCES"     # "counts as an off-hand attack" on a non-attack WITH a condition: the chain moves as it lands
# SKILLS-LV (2026-09-25, skills 60): pass 2 of the residue -- three consumers, one mark each
DETAIL_CONDITION_RIDER_ON_HIT = "CONDITION_RIDER_ON_HIT"   # authsrv.episode_condition_riders: the WEARER's landed attacks (of the row's rider_weapon class) inflict it; never the cast
DETAIL_KNOCKDOWN_APPLIED = "KNOCKDOWN_APPLIED"             # the row carries `knocks_down`: the foe(s) it lands on fall for KNOCK_DOWN_SECONDS (replaces CLAUSE_KNOCKDOWN on the row)
DETAIL_CONDITION_FLAT_CONSTANT = "CONDITION_FLAT_CONSTANT" # a bit-clear EQUAL condition slot: skill_condition reads it as the flat constant it is (167's Blind 10/10)
# SKILLS-LW (2026-10-07, skills 67): the hit-gated set's two marks -- between them on
# every row of the set and on no plain row, so they also NAME the set
DETAIL_HIT_GATED = "HIT_GATED"                 # the numbers sit behind a bare "if it hits" on an ATTACK: they land on a landed strike only (hit_enemy's verdict, attack_condition_lands, the landed knock-down) -- the machinery, like AREA_BURST
DETAIL_CONDITIONAL_DROPPED = "CONDITIONAL_DROPPED"   # a sentence with conditional wording and no number: whatever it does, the row does not -- the server does LESS than the text says, which may be a benefit dropped or a COST dropped (976's added recharge on a miss, 1413's adrenaline lost at the stance's end: the server's skill is then the stronger, 831 / 1118's precedent); a limiting or early-ending one is excluded instead
DETAILS = (DETAIL_AREA_BURST, DETAIL_AREA_ONE_TARGET, DETAIL_INDETERMINATE,
           DETAIL_CONDITION_BIT_CLEAR, DETAIL_SECOND_CONDITION, DETAIL_DURATION_UNMODELLED,
           DETAIL_CONDITION_UNNUMBERED, DETAIL_LITERAL_DROPPED, DETAIL_CHAIN_STEP_NOT_ADVANCED,
           DETAIL_CLAUSE_MOVE_SPEED, DETAIL_AREA_CASTER, DETAIL_HEAL_PARTY, DETAIL_CHAIN_GATED,
           DETAIL_CHAIN_STEP_ADVANCES, DETAIL_CONDITION_RIDER_ON_HIT, DETAIL_KNOCKDOWN_APPLIED,
           DETAIL_CONDITION_FLAT_CONSTANT, DETAIL_HIT_GATED,
           DETAIL_CONDITIONAL_DROPPED) + tuple(sorted(CLAUSE_FLAGS))
AREA_WORDING = AREA_FLAGS | {FLAG_ALL_FOES, FLAG_ALL_ALLIES, FLAG_TOUCH}
CASTER_AREA_WORDING = AREA_FLAGS | {FLAG_ALL_FOES}    # the foe-area words a byte-0 Spell bursts on
# The fields a label row may carry beyond the two means (SKILLS-LV): the rider
# kind and its weapon class (strings from our own vocabulary) and the
# knock-down boolean -- the hand rows' own field name, so the consumer is the
# hand rows' consumer.
FIELD_CONDITION_RIDER = "condition_rider"
FIELD_RIDER_WEAPON = "rider_weapon"
FIELD_KNOCKS_DOWN = "knocks_down"
EXTRA_FIELDS = (FIELD_CONDITION_RIDER, FIELD_RIDER_WEAPON, FIELD_KNOCKS_DOWN)


def label_detail_vocabulary():
    """Every token a label row's `tier_detail` may carry: DETAILS, the area
    wordings and the two target flags (build_label_row's `detail`).
    `content.LABEL_DETAILS_KNOWN` is this set COPIED -- the server path cannot
    import clientscan -- and test_skilldesc pins the two equal, so a new mark
    lands in both files in one commit and an older tree DROPS the rows that
    carry it instead of serving them through the one-target path (SKILLS-LU's
    fix pass, skills 59.7)."""
    return frozenset(DETAILS) | AREA_WORDING | {FLAG_TARGET_FOE, FLAG_TARGET_ALLY}

# SKILLS-LU: a byte-0 heal whose text names a CLASS of recipients (HEAL_RECIPIENT_CLASS)
# ships through the party-heal arm ONLY when a person has read its template and
# recorded that the caster is IN the class -- the same reading 55.7's reviewers
# made, now written down as an enum against the template's own sha256[:16]
# (`template_sha16`), so the reading is void the day the text changes. What
# is carried is the id, the enum and the digest -- not the sentence. Read
# 2026-09-23, build 38797: 287 and 2221 read as the whole party, caster
# included; 943 conditions its heal on the cure (CONDITIONED -- a heal the
# parse cannot condition); 1262 says the caster is left out (EXCLUDES_CASTER).
CLASS_HEAL_INCLUDES_CASTER = "INCLUDES_CASTER"
CLASS_HEAL_EXCLUDES_CASTER = "EXCLUDES_CASTER"
CLASS_HEAL_CONDITIONED = "CONDITIONED"
CLASS_HEAL_READINGS = {
    287: (CLASS_HEAL_INCLUDES_CASTER, "64570281eff651c1"),
    2221: (CLASS_HEAL_INCLUDES_CASTER, "abbac77598c8f14d"),
    943: (CLASS_HEAL_CONDITIONED, "4e744102324e3d09"),
    1262: (CLASS_HEAL_EXCLUDES_CASTER, "b9577dda9c8da1fe"),
}


def _radius(rec):
    return float(rec.get("aoe_range", 0) or 0)


def _own_projectile(rec):
    return int(rec.get("projectile", skilltable.NO_PROJECTILE) or 0) not in (0, skilltable.NO_PROJECTILE)


def caster_area_record(rec, tc, target, flags):
    """authsrv.caster_area_row's predicate plus the wording: the record's byte 0,
    a Spell -- or, SKILLS-LV, an episode type whose condition fires at the
    ACTIVATION (1041's Stance: the gate decides that from the sentence, this
    predicate only admits the type) -- a radius, no projectile of its own,
    and foe-area words."""
    import effects
    return (target == SELF_TARGET_BYTE and (tc == SPELL_TYPE or tc in effects.EFFECT_TYPES)
            and _radius(rec) > 0 and not _own_projectile(rec) and bool(flags & CASTER_AREA_WORDING))


def episode_opens(rec, rank=12):
    """Does this record's EPISODE resolve a duration at `rank` (effects.resolve_duration
    neither refuses nor answers None)? A rider on an episode that never opens
    rides nothing (926: 5/30 with the bit clear, FINDINGS 12's shape)."""
    import effects
    try:
        return effects.resolve_duration(rec, rank) is not None
    except effects.EffectError:
        return False


KD_SENTENCE_GUARD = True        # SKILLS-LW; False is the known-bad arm (test_skilldesc 3)


def knockdown_emittable(row, rec, target, caster_area):
    """Why a CLAUSE_KNOCKDOWN row may NOT carry `knocks_down`, or None when it may:
    the clause must knock down the FOE(S) the row lands on (not the caster, not a
    qualified class the server cannot test, not a negation), the record's duration
    field must be 0/0 (skill_knock_down_seconds reads a flat duration as the
    knock-down's length -- 192's 9 s shower would fall for 9 s), no projectile of
    its own (the arrival paths carry a strike's knock-down, not a row's), and the
    recipients must be foes (byte 5 / 16, or the caster-centred area).

    SKILLS-LW: and the sentence that FELLS must be unconditional, or conditioned
    on a bare landed hit on an ATTACK (the attack path knocks down on a landed
    strike only) -- a fall behind any other predicate ("if that foe was attacking",
    "if it is not adjacent to an ally") or on a state of the foe ("attacking foes
    ... are knocked down", 163) is one the server cannot test, so the emitter
    writing `knocks_down` would fell every foe the row lands on. The row keeps
    CLAUSE_KNOCKDOWN. `KD_SENTENCE_GUARD = False` is the known-bad arm."""
    kind = row.get("knockdown")
    if kind != KD_FOE:
        return f"knock-down kind {kind}"
    kg = row.get("knockdown_gate")
    if KD_SENTENCE_GUARD and kg == GATE_OTHER:
        return "a conditional knock-down (its sentence's condition is not a bare landed hit)"
    if KD_SENTENCE_GUARD and kg == GATE_QUALIFIED:
        return "a qualified knock-down (a state of the foe the server does not test)"
    if KD_SENTENCE_GUARD and kg == GATE_HIT and int(row.get("type_code", -1)) != ATTACK_TYPE:
        return "a hit-conditioned knock-down on a non-attack (no strike verdict to read)"
    if int(rec.get("duration0", 0) or 0) or int(rec.get("duration15", 0) or 0):
        return "a timed record (the duration slot would be read as the knock-down's length)"
    if _own_projectile(rec):
        return "a projectile of its own"
    if target not in FOE_TARGET_BYTES and not caster_area:
        return "recipients are not foes"
    return None


def party_heal_record(sid, row, rec, tc, target, flags):
    """authsrv.party_heal_radius's predicate plus the wording AND the reading:
    byte 0, a Spell, a radius, party words, and a recorded INCLUDES_CASTER
    reading of THIS template (its sha256[:16] must match)."""
    reading = CLASS_HEAL_READINGS.get(int(sid))
    return (target == SELF_TARGET_BYTE and tc == SPELL_TYPE and _radius(rec) > 0
            and FLAG_ALL_ALLIES in flags and reading is not None
            and reading[0] == CLASS_HEAL_INCLUDES_CASTER
            and reading[1] == row.get("template_sha16"))

# EVERY string the overlay may contain. `text_leak()` is the tripwire: a
# description word reaching the vault would be a string outside this set.
OVERLAY_VOCABULARY = frozenset(
    {LABEL_TIER, SOURCE, EXTRACTOR, DETAIL_PLUS, RIDER_ON_HIT}
    | RIDER_WEAPON_READERS
    | set(MEANS_OF.values()) | {PLAIN_DAMAGE_MEANS} | set(CONDITION_NAMES)
    | {v for k, v in vars(Label).items() if k.isupper()}
    | set(VERDICTS) | set(SLOT_FIELD.values()) | set(FLAGS) | set(DETAILS))
OVERLAY_MAX_STRING = max(len(s) for s in OVERLAY_VOCABULARY)


def means_for(label, detail):
    """The means string a consumer reads for this (label, detail), or None."""
    if label == Label.CONDITION_DURATION:
        return detail if detail in CONDITION_NAMES else None
    if detail == DETAIL_PLUS and label in STANDALONE_DAMAGE:
        return MEANS_OF[Label.PLUS_DAMAGE]
    if PLAIN_DAMAGE and label == Label.DAMAGE:
        return PLAIN_DAMAGE_MEANS
    return MEANS_OF.get(label)


def plain_served(report):
    """[sid]: tier SERVED and no COMPOUND flag -- the owner's definition, in code."""
    return sorted(sid for sid, row in report["rows"].items()
                  if row["tier"] == "SERVED" and not (set(row["flags"]) & COMPOUND_FLAGS))


def conditional_served(report):
    """[sid]: SERVED rows a label tier would fire unconditionally -- held back."""
    return sorted(sid for sid, row in report["rows"].items()
                  if row["tier"] == "SERVED" and set(row["flags"]) & COMPOUND_FLAGS)


HIT_GATED_FAMILIES = frozenset({FAMILY_HIT_ONLY, FAMILY_NUMBER_UNGATED})


def hit_gated_served(report):
    """[sid]: SKILLS-LW (2026-10-07, skills 67) -- the conditional SERVED rows whose
    NUMBERS are gated on nothing but a bare landed hit (HIT_ONLY), or on nothing
    at all (NUMBER_UNGATED: the conditional wording sits only in sentences that
    carry no number, and is dropped and marked). A PARALLEL set beside
    `plain_served`, never a widening of it: the owner's plain set is defined by
    COMPOUND_FLAGS and stays as it is (131 on 38797). The gate then reads a
    landed hit as non-conditional on an ATTACK skill only -- the one type whose
    land the server gates on the strike's verdict -- and refuses the rest by
    reason (HIT_NOT_EVALUATED, LIMITING_CLAUSE, ENDS_EARLY, TARGET_REQUIREMENT)."""
    return sorted(sid for sid, row in report["rows"].items()
                  if row["tier"] == "SERVED" and set(row["flags"]) & COMPOUND_FLAGS
                  and row.get("gate_family") in HIT_GATED_FAMILIES)


def build_label_row(row, rec, hand_ids, self_conflict_ids=frozenset()):
    """(exclusion or None, tier_detail, fields, verified) for ONE report row.

    `row` is `analyse()`'s row (slots with label / detail / verdict / field /
    lo / hi, flags, type_code), `rec` the skill record. Plain-ness is NOT
    checked here -- `label_rows` selects the set and `check_label_rows` is the
    guard that a conditional row never reaches the overlay; keeping the gate
    separate is what lets the test force one in and watch the guard redden.
    """
    import effects
    sid = int(row["id"])
    tc = int(row["type_code"])
    target = int(rec["target"])
    flags = set(row["flags"])
    if sid in hand_ids:
        return EXCL_HAND_ROW, [], {}, []
    if sid in self_conflict_ids:
        return EXCL_SELF_CONFLICT, [], {}, []
    fields, verified, seen = {}, [], set()
    labels = []
    percent_misread = False
    for s in row["slots"]:
        n = int(s["index"])
        if n in seen:
            continue                     # the same number printed twice
        seen.add(n)
        v = {"slot": n, "field": s["field"], "lo": int(s["lo"]), "hi": int(s["hi"]),
             "verdict": s["verdict"], "label": s["label"]}
        if s["detail"] in CONDITION_NAMES or s["detail"] == DETAIL_PLUS:
            v["detail"] = s["detail"]
        verified.append(v)
        if s["label"] == Label.DURATION:
            continue                     # the episode machinery's; no field names it
        if s.get("percent") and s["label"] not in PERCENT_LABELS:
            percent_misread = True       # "N% of ..." under a label that reads N
        means = means_for(s["label"], s["detail"])
        field = FIELD_OF_INDEX.get(n)
        if means is None or field is None:
            raise ValueError(f"skill {sid}: served label {s['label']} at str{n} has no means")
        fields[field] = means
        labels.append((s["label"], n, s["verdict"], s["field"]))
    if not fields:
        return EXCL_DURATION_ONLY, [], {}, verified
    if percent_misread:
        return EXCL_PERCENT_SLOT, [], {}, verified
    episode = tc in effects.EFFECT_TYPES
    conditions = [l for l in labels if l[0] == Label.CONDITION_DURATION]
    heals = [l for l in labels if l[0] == Label.HEAL]
    # SKILLS-LV: WHEN the condition fires, read off its own sentence (the
    # module block above condition_rider). An ON-HIT rider on an episode type
    # SHIPS carrying `condition_rider` + `rider_weapon` for
    # authsrv.episode_condition_riders (435's Poison on the wearer's physical
    # attacks, 1997's Weakness on the ally's melee attacks); skill_condition
    # returns None for such a row, so nothing lands at the cast. A rider whose
    # episode never opens (926) or whose weapon class has no reader stays out
    # by its own reason; an on-struck rider (113, 2136) and a governed
    # condition with no rider words stay CONDITION_ON_EPISODE; a condition in
    # its OWN sentence, ungoverned (1041), fires at the activation and takes the
    # at-cast path below (the caster area, for a byte-0 Stance with a radius).
    # Rider wording on a NON-episode type is refused too: its at-cast consumer
    # would inflict the condition at the cast.
    cslots = [s for s in row["slots"] if s["label"] == Label.CONDITION_DURATION
              and int(s["index"]) in {l[1] for l in conditions}]
    riders = {s.get("rider") for s in cslots}
    rider_fields = {}
    if conditions and not episode and riders - {None}:
        return EXCL_CONDITION_RIDER_NO_EPISODE, [], {}, verified
    if conditions and episode:
        if riders == {RIDER_ON_HIT}:
            classes = {s.get("rider_weapon") for s in cslots}
            if not episode_opens(rec):
                return EXCL_EPISODE_REFUSED, [], {}, verified
            if len(classes) != 1 or not classes <= RIDER_WEAPON_READERS:
                return EXCL_CONDITION_RIDER_CLASS, [], {}, verified
            rider_fields = {FIELD_CONDITION_RIDER: RIDER_ON_HIT, FIELD_RIDER_WEAPON: classes.pop()}
        elif riders != {None} or any(s.get("governed") for s in cslots):
            return EXCL_CONDITION_ON_EPISODE, [], {}, verified
        elif not caster_area_record(rec, tc, target, flags):
            # at the activation, but on the cast's target with no area arm:
            # the one-target path would land it on the selected agent
            return EXCL_CONDITION_ON_EPISODE, [], {}, verified
    if tc == PET_ATTACK_TYPE:
        return EXCL_PET_ATTACK, [], {}, verified
    # DAGGERS-B5's chain gate -- "must follow a lead / off-hand / dual" fails the
    # press when the target's chain state does not meet it -- ran inside
    # `if target and _is_attack_skill(...)` alone until 2026-09-23, so a
    # non-attack carrying `combo_req` (784's Spell, 973's Spell, 1033's Skill)
    # was EXCLUDED (CHAIN_REQUIREMENT). SKILLS-LU: the player's E5 now judges
    # every type's requirement (authsrv NONATTACK_CHAIN_GATE), so the row
    # ships marked CHAIN_GATED; the constant stays for the checker's arm.
    chain_gated = bool(int(rec.get("combo_req", 0) or 0)) and tc != ATTACK_TYPE
    at_cast_on_foe = (bool(conditions) and not rider_fields) or any(
        l[0] in damage_labels() and not episode for l in labels)
    # SKILLS-LU: a byte-0 Spell with a radius and foe-area words rides the
    # CASTER-centred arm (authsrv.caster_area) instead of the one-target path
    # -- 183 188 840 1113 2212; a byte-0 row with no area words or no radius
    # (1364's self Bleeding and its rider) still has no consumer.
    caster_area = at_cast_on_foe and caster_area_record(rec, tc, target, flags)
    if at_cast_on_foe and target not in FOE_TARGET_BYTES and not caster_area:
        return EXCL_RECIPIENT_NOT_A_FOE, [], {}, verified
    if heals and target not in HEAL_TARGET_BYTES:
        return EXCL_RECIPIENT_NOT_AN_ALLY, [], {}, verified
    # a recipient class or a prerequisite the server has no object for: the
    # spirits 2051 and 2100 heal, 96's corpse, 106's fleshiness (against a
    # non-fleshy target retail inflicts nothing; here every target is flesh).
    # After the target-byte rules, so a row both refuse keeps its byte reason
    # (97's corpse-centred Poison falls here now that byte 0 has an arm).
    if FLAG_UNMODELLED_CLASS in flags:
        return EXCL_UNMODELLED_CLASS, [], {}, verified
    # a SELF-targeted heal whose text names a CLASS of recipients -- adjacent
    # creatures, the party -- reaches the caster here and nobody else, and the
    # text is what says whether the caster is in the class: 1262 excludes the
    # caster outright, 943 heals only the members relieved of Burning, 287 and
    # 2221 include the caster. The parse cannot tell these apart; SKILLS-LU: a
    # PERSON read each (CLASS_HEAL_READINGS, pinned to the template's digest),
    # and a party heal read INCLUDES_CASTER rides authsrv.party_heal_radius.
    party_heal = bool(heals) and party_heal_record(sid, row, rec, tc, target, flags)
    if heals and target == SELF_TARGET_BYTE and flags & AREA_WORDING and not party_heal:
        return EXCL_HEAL_RECIPIENT_CLASS, [], {}, verified
    # SKILLS-LW (skills 67): the hit-gated set's over-applications, after every
    # rule above. A use requirement on the target that nothing judges ("must
    # strike a <state> foe": the skill would fire on any foe -- no plain row has
    # one on 38797); then, for a row with conditional wording, a hit reading on a
    # type whose land reads no strike verdict, a dropped sentence that CUTS the
    # row's number under a predicate, and one that ENDS the effect early.
    if row.get("target_requirement"):
        return EXCL_TARGET_REQUIREMENT, [], {}, verified
    compound = bool(flags & COMPOUND_FLAGS)
    hit_only = compound and row.get("gate_family") == FAMILY_HIT_ONLY
    if hit_only and tc != ATTACK_TYPE:
        return EXCL_HIT_NOT_EVALUATED, [], {}, verified
    if compound and row.get("limiting"):
        return EXCL_LIMITING_CLAUSE, [], {}, verified
    if compound and row.get("ends_early"):
        return EXCL_ENDS_EARLY, [], {}, verified
    # shipped: name what the server does LESS of
    detail = sorted(f for f in flags if f in AREA_WORDING or f in (FLAG_TARGET_FOE, FLAG_TARGET_ALLY))
    timed = bool(int(rec.get("duration0", 0) or 0) or int(rec.get("duration15", 0) or 0))
    if flags & AREA_WORDING:
        standalone = any(l[0] in standalone_damage() for l in labels)
        # authsrv.spell_burst's WHOLE predicate (mirrored -- the tool cannot
        # import the server): byte 16, a Spell, no projectile of its own, no
        # duration. An area over time (192, 197) is one target here, once.
        if caster_area:
            detail.append(DETAIL_AREA_CASTER)
        elif party_heal:
            detail.append(DETAIL_HEAL_PARTY)
        elif (tc == SPELL_TYPE and target == AREA_BURST_TARGET_BYTE and standalone
                and not _own_projectile(rec) and not timed):
            detail.append(DETAIL_AREA_BURST)
        else:
            detail.append(DETAIL_AREA_ONE_TARGET)
    if any(l[2] == INDETERMINATE for l in labels):
        detail.append(DETAIL_INDETERMINATE)
    # SKILLS-LV: a bit-clear condition slot is two shapes -- EQUAL endpoints
    # are the flat constant skill_condition now reads (167's Blind 10/10,
    # CONDITION_FLAT_CONSTANT); DIFFERING ones are still refused (1033's Deep
    # Wound 5..20, the INDETERMINATE contest of 54.3)
    for l in conditions:
        lo, hi, on = field_endpoints(rec, l[3])
        if on:
            continue
        detail.append(DETAIL_CONDITION_FLAT_CONSTANT if (lo == hi and lo)
                      else DETAIL_CONDITION_BIT_CLEAR)
    if len(conditions) > 1:
        detail.append(DETAIL_SECOND_CONDITION)
    if rider_fields:
        fields.update(rider_fields)
        detail.append(DETAIL_CONDITION_RIDER_ON_HIT)
    # SKILLS-LV: a knock-down clause on the FOE(S) the row lands on becomes the
    # hand rows' own `knocks_down` (the burst arms and the attack path read it
    # already; the single-target non-attack land reads it since this pass);
    # one the emitter must not turn into a field keeps its CLAUSE_KNOCKDOWN mark
    knockdown_applied = False
    if FLAG_CLAUSE_KNOCKDOWN in flags and knockdown_emittable(row, rec, target, caster_area) is None:
        fields[FIELD_KNOCKS_DOWN] = True
        detail.append(DETAIL_KNOCKDOWN_APPLIED)
        knockdown_applied = True
    if timed and not episode:
        detail.append(DETAIL_DURATION_UNMODELLED)
    slotted = {v.get("detail") for v in verified if v.get("detail") in CONDITION_NAMES}
    if set(row.get("conditions_named", ())) - slotted:
        detail.append(DETAIL_CONDITION_UNNUMBERED)
    if FLAG_LITERAL_PERCENT in flags:
        detail.append(DETAIL_LITERAL_DROPPED)
    if chain_gated:
        detail.append(DETAIL_CHAIN_GATED)
    if int(rec.get("combo", 0) or 0) and tc != ATTACK_TYPE:
        # SKILLS-LU: the non-attack chain step advances as the CONDITION lands
        # (974); a `combo` row with no condition still moves nothing
        detail.append(DETAIL_CHAIN_STEP_ADVANCES if conditions
                      else DETAIL_CHAIN_STEP_NOT_ADVANCED)
    if FLAG_SPEED_MOVE in flags and not any(l[0] in MOVE_SPEED_LABELS for l in labels):
        detail.append(DETAIL_CLAUSE_MOVE_SPEED)
    # SKILLS-LW: the hit-gated set's marks -- the landed-hit machinery the numbers
    # ride, and every number-free conditional sentence the row does not carry
    if hit_only:
        detail.append(DETAIL_HIT_GATED)
    if compound and row.get("dropped_conditional"):
        detail.append(DETAIL_CONDITIONAL_DROPPED)
    detail.extend(sorted((flags & CLAUSE_FLAGS)
                         - ({FLAG_CLAUSE_KNOCKDOWN} if knockdown_applied else set())))
    return None, detail, fields, verified


def label_rows(report, records, hand_ids, hit_gated=True):
    """({sid: row}, [(sid, exclusion)], [plain sids]) -- the label tier from a report.

    The row dict holds the emitted body (`fields`, `type_code`, `tier`,
    `tier_detail`) and its `verified` list; `emit_labels` writes it.
    SKILLS-LW: the candidates are the plain set PLUS `hit_gated_served` (the
    returned list stays the plain one, the owner's definition); `hit_gated=False`
    is the plain set alone (`--no-hit-gated`, a diagnostic emit -- the revert is
    the server's --no-skill-labels, since the suite pins the full set).
    """
    plain = plain_served(report)
    sc = {s[0] for s in report["self_conflicts"]}
    rows, excluded = {}, []
    for sid in plain + (hit_gated_served(report) if hit_gated else []):
        row = report["rows"][sid]
        why, detail, fields, verified = build_label_row(row, records[sid], hand_ids, sc)
        if why is not None:
            excluded.append((sid, why))
            continue
        rows[sid] = {"fields": fields, "type_code": int(row["type_code"]),
                     "tier": LABEL_TIER, "tier_detail": detail, "verified": verified}
    return rows, excluded, plain


def check_label_rows(rows, report, hand_ids, records=None):
    """Violations of the tier's own contract, as strings; [] when clean.

    The vacuity guard and the known-bad arm's target: a conditional row forced
    into `rows` is named here, as is a hand-row id, a missing field, a means
    outside the consumers' vocabulary or a string outside OVERLAY_VOCABULARY --
    and, since the fix pass, the classes the reviewers found shipped: a percent
    slot under a non-percent label, an unmodelled recipient class, and (with
    `records`) a chain requirement on a non-attack type.

    SKILLS-LW: conditional wording is admitted ONLY on a row of the hit-gated
    families (HIT_ONLY / NUMBER_UNGATED, read off the report's own sentences),
    and such a row is held to its reading: a hit reading on a non-attack, a
    limiting or early-ending dropped sentence, a use requirement on the target,
    HIT_GATED / CONDITIONAL_DROPPED marks that do not match the sentences, and a
    conditional row with no mark at all are each named.
    """
    out = []
    for sid, r in rows.items():
        rep = report["rows"].get(sid)
        if rep is None:
            out.append(f"{sid}: not a corpus row")
            continue
        if rep["tier"] != "SERVED":
            out.append(f"{sid}: tier {rep['tier']}, not SERVED")
        bad = sorted(set(rep["flags"]) & COMPOUND_FLAGS)
        family = rep.get("gate_family") if bad else None
        if bad and family not in HIT_GATED_FAMILIES:
            out.append(f"{sid}: conditional wording {' '.join(bad)}")
        det_lw = set(r.get("tier_detail") or ())
        if rep.get("target_requirement"):
            out.append(f"{sid}: a use requirement on the target that no server path judges")
        if family in HIT_GATED_FAMILIES:
            if family == FAMILY_HIT_ONLY and int(rep["type_code"]) != ATTACK_TYPE:
                out.append(f"{sid}: a hit-gated number on a non-attack (type {rep['type_code']}): "
                           f"no strike verdict gates its land")
            if rep.get("limiting"):
                out.append(f"{sid}: a dropped conditional sentence LIMITS the row's own number")
            if rep.get("ends_early"):
                out.append(f"{sid}: a dropped conditional sentence ENDS the effect before its duration")
            if not det_lw & set(DETAILS):
                out.append(f"{sid}: a conditional row shipped with no mark")
        if (DETAIL_HIT_GATED in det_lw) != (family == FAMILY_HIT_ONLY):
            out.append(f"{sid}: the HIT_GATED mark does not match a hit-only reading of its sentences")
        if (DETAIL_CONDITIONAL_DROPPED in det_lw) != bool(family and rep.get("dropped_conditional")):
            out.append(f"{sid}: the CONDITIONAL_DROPPED mark does not match a number-free "
                       f"conditional sentence")
        if sid in hand_ids:
            out.append(f"{sid}: a hand row exists")
        pct = sorted(s["index"] for s in rep["slots"]
                     if s.get("percent") and s["label"] not in PERCENT_LABELS
                     and s["label"] != Label.DURATION)
        if pct:
            out.append(f"{sid}: percent slot str{pct[0]} under a non-percent label")
        if FLAG_UNMODELLED_CLASS in rep["flags"]:
            out.append(f"{sid}: names a recipient class the server does not model")
        if records is not None and sid in records:
            rec = records[sid]
            det = set(r.get("tier_detail") or ())
            means = set((r.get("fields") or {}).values())
            # SKILLS-LU: each residue consumer's row must carry its mark AND
            # satisfy the server-side predicate the mark stands for
            if int(rec.get("combo_req", 0) or 0) and int(rep["type_code"]) != ATTACK_TYPE \
                    and DETAIL_CHAIN_GATED not in det:
                out.append(f"{sid}: chain requirement {rec['combo_req']} on a non-attack type "
                           f"without the CHAIN_GATED mark")
            tgt = int(rec.get("target", -1))
            import effects
            episode = int(rep["type_code"]) in effects.EFFECT_TYPES   # 434's +damage rides its arrows
            foe_means = (means & damage_means()) or (means & set(CONDITION_NAMES))
            if tgt == SELF_TARGET_BYTE and foe_means and not episode and (
                    DETAIL_AREA_CASTER not in det or _radius(rec) <= 0
                    or int(rep["type_code"]) != SPELL_TYPE or _own_projectile(rec)):
                out.append(f"{sid}: a byte-0 damage or condition outside the caster-centred "
                           f"area (AREA_CASTER on a Spell with a radius and no projectile)")
            if tgt == SELF_TARGET_BYTE and MEANS_OF[Label.HEAL] in means \
                    and set(rep["flags"]) & AREA_WORDING:
                reading = CLASS_HEAL_READINGS.get(int(sid))
                if DETAIL_HEAL_PARTY not in det or reading is None \
                        or reading[0] != CLASS_HEAL_INCLUDES_CASTER \
                        or reading[1] != rep.get("template_sha16") or _radius(rec) <= 0:
                    out.append(f"{sid}: a byte-0 class heal without a matching INCLUDES_CASTER "
                               f"reading of its template (HEAL_PARTY)")
            # SKILLS-LV: the three consumers of pass 2, each mark tied to the
            # record's shape and the slots' own wording
            fields = r.get("fields") or {}
            cslots = [s for s in rep["slots"] if s["label"] == Label.CONDITION_DURATION]
            cond_means = bool(means & set(CONDITION_NAMES))
            rider = fields.get(FIELD_CONDITION_RIDER)
            if rider is not None:
                if DETAIL_CONDITION_RIDER_ON_HIT not in det:
                    out.append(f"{sid}: condition_rider without the CONDITION_RIDER_ON_HIT mark")
                if not episode:
                    out.append(f"{sid}: a condition rider on a non-episode type")
                elif not episode_opens(rec):
                    out.append(f"{sid}: a condition rider whose episode never opens (the duration refuses)")
                if not cslots or any(s.get("rider") != RIDER_ON_HIT for s in cslots):
                    out.append(f"{sid}: condition_rider but a condition slot's sentence is not an on-hit rider")
                if {s.get("rider_weapon") for s in cslots} != {fields.get(FIELD_RIDER_WEAPON)}:
                    out.append(f"{sid}: rider_weapon {fields.get(FIELD_RIDER_WEAPON)!r} is not the "
                               f"sentence's class")
            elif DETAIL_CONDITION_RIDER_ON_HIT in det:
                out.append(f"{sid}: the CONDITION_RIDER_ON_HIT mark without a condition_rider field")
            elif cond_means and episode and (
                    any(s.get("rider") or s.get("governed") for s in cslots)
                    or DETAIL_AREA_CASTER not in det):
                out.append(f"{sid}: a condition on an episode type shipped as an at-cast condition "
                           f"(a rider or a governed sentence, or no caster area)")
            elif cond_means and not episode and any(s.get("rider") for s in cslots):
                out.append(f"{sid}: rider wording on a non-episode type shipped as an at-cast condition")
            kd = fields.get(FIELD_KNOCKS_DOWN)
            if kd is not None:
                if kd is not True:
                    out.append(f"{sid}: knocks_down = {kd!r} (only true is emitted)")
                if FLAG_CLAUSE_KNOCKDOWN not in rep["flags"]:
                    out.append(f"{sid}: knocks_down without knock-down wording")
                why_not = knockdown_emittable(rep, rec, tgt, DETAIL_AREA_CASTER in det)
                if why_not is not None:
                    out.append(f"{sid}: knocks_down on {why_not}")
                if DETAIL_KNOCKDOWN_APPLIED not in det or FLAG_CLAUSE_KNOCKDOWN in det:
                    out.append(f"{sid}: knocks_down must carry KNOCKDOWN_APPLIED and not CLAUSE_KNOCKDOWN")
            elif DETAIL_KNOCKDOWN_APPLIED in det:
                out.append(f"{sid}: the KNOCKDOWN_APPLIED mark without a knocks_down field")
            elif FLAG_CLAUSE_KNOCKDOWN in rep["flags"] and FLAG_CLAUSE_KNOCKDOWN not in det:
                out.append(f"{sid}: a knock-down clause neither applied nor marked dropped")
            flat_slots = [s for s in cslots if s["verdict"] == AGREE_FLAT
                          and not field_endpoints(rec, s["field"])[2]]
            indet_slots = [s for s in cslots if s["verdict"] == INDETERMINATE]
            if bool(flat_slots) != (DETAIL_CONDITION_FLAT_CONSTANT in det):
                out.append(f"{sid}: CONDITION_FLAT_CONSTANT mark does not match a bit-clear equal "
                           f"condition slot")
            if bool(indet_slots) != (DETAIL_CONDITION_BIT_CLEAR in det):
                out.append(f"{sid}: CONDITION_BIT_CLEAR_REFUSED mark does not match a bit-clear "
                           f"differing condition slot")
        if r.get("tier") != LABEL_TIER:
            out.append(f"{sid}: tier {r.get('tier')!r}")
        if not r.get("fields"):
            out.append(f"{sid}: no means field")
        for k, v in r.get("fields", {}).items():
            if k == FIELD_KNOCKS_DOWN:
                continue                     # a boolean, judged above with the record
            if k not in FIELD_OF_INDEX.values() and k not in EXTRA_FIELDS:
                out.append(f"{sid}: {k} is not a field a label row may carry")
            elif v not in OVERLAY_VOCABULARY:
                out.append(f"{sid}: {k} = {v!r} outside the consumers' vocabulary")
        if not (set(r.get("fields", {})) & set(FIELD_OF_INDEX.values())):
            out.append(f"{sid}: no means field")
        if int(r.get("type_code", -1)) != int(rep["type_code"]):
            out.append(f"{sid}: type_code {r.get('type_code')} != {rep['type_code']}")
        if not r.get("verified"):
            out.append(f"{sid}: no slot agreement recorded")
    return out


def overlay_strings(obj, out=None):
    """Every str value in a parsed TOML table, recursively (keys are not values)."""
    out = [] if out is None else out
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            overlay_strings(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            overlay_strings(v, out)
    return out


def text_leak(table):
    """The strings in a parsed overlay that are NOT in OVERLAY_VOCABULARY.

    Empty on a clean overlay. A description word, a name, a sentence -- any
    authored text reaching the file -- is a string this set does not hold.
    """
    return sorted({s for s in overlay_strings(table) if s not in OVERLAY_VOCABULARY})


def _toml_str(s):
    if not isinstance(s, str) or any(c in s for c in '"\\\n\r\t') or not s.isprintable():
        raise ValueError(f"not a plain token: {s!r}")
    return f'"{s}"'


def _toml_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        return _toml_str(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_toml_value(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k} = {_toml_value(x)}" for k, x in v.items()) + "}"
    raise TypeError(type(v))


def template_sha16(text):
    """sha256[:16] of ONE raw template -- the per-row form of `template_digest`
    (SKILLS-LU): what `CLASS_HEAL_READINGS` pins a human reading to. A hash of
    a sentence is a measurement of it, not a copy."""
    import hashlib
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def template_digest(texts):
    """sha256 over the corpus's templates in id order -- the drift tripwire for
    the LABELS (reviewer LT-R12): a means string is parsed from Gw.dat's text,
    and the exe's build alone does not say which text. A hash of ArenaNet's
    words is a measurement of them, not a copy."""
    import hashlib
    h = hashlib.sha256()
    for sid in sorted(texts):
        h.update(f"{sid}\t{texts[sid] or ''}\n".encode("utf-8"))
    return h.hexdigest()


def emit_labels(rows, excluded, build, exe, out_path, plain=(), dat=None, digest=None,
                hit_gated=()):
    """Write the label overlay. Deterministic: sorted ids, fixed field order, no
    clock. Returns the row count. The header carries the counts and every
    excluded id by reason, so the file itself says how the set was cut; with
    `dat` / `digest` it also names the archive the templates were read from
    and their sha256. Written to a sibling temp file and renamed into place, so
    a server starting mid-write never reads half a file."""
    import os
    tally = collections.Counter(why for _sid, why in excluded)
    lines = [
        f"# GENERATED -- do not hand-edit. python {EXTRACTOR} --emit-labels",
        f"# exe: {exe}",
        f"# build: {build} (derived from the image's own sha256 via clientscan/pinned.py, "
        f"never typed in)",
    ]
    if dat is not None:
        lines.append(f"# dat: {dat}")
    if digest is not None:
        lines.append(f"# templates_sha256: {digest} (the corpus's description templates in id "
                     f"order; a different value means the labels were parsed from other text)")
    hit_part = (f" + {len(hit_gated)} hit-gated SERVED (SKILLS-LW: numbers behind a bare "
                f"landed hit or none)" if hit_gated else "")
    lines += [
        f"# rows: {len(rows)} label-tier skill_effect rows = {len(plain)} plain SERVED "
        f"(SERVED and none of {' '.join(sorted(COMPOUND_FLAGS))}){hit_part} minus "
        f"{len(excluded)} excluded",
        "# Loaded by toolkit/content.py as kind 'skill_effect', UNDER the hand rows: a",
        "# tier = \"label\" row never replaces a row without that tier. --no-skill-labels",
        "# makes the server ignore this file. studies/skills/FINDINGS.md 55 (SKILLS-LT),",
        "# 67 (SKILLS-LW: the hit-gated rows, marked HIT_GATED / CONDITIONAL_DROPPED).",
    ]
    if PLAIN_DAMAGE:
        n_plain_damage = sum(1 for r in rows.values()
                             if PLAIN_DAMAGE_MEANS in (r.get("fields") or {}).values())
        lines.append(
            f"# plain damage: ON (--plain-damage) -- {n_plain_damage} row(s) carry the untyped "
            f"DAMAGE at str1 as scale_means = {PLAIN_DAMAGE_MEANS!r}; the default emit has none")
    for why in EXCLUSIONS:
        ids = sorted(sid for sid, w in excluded if w == why)
        if ids:
            lines.append(f"# excluded {why} ({tally[why]}): " + " ".join(map(str, ids)))
    lines.append("")
    for sid in sorted(rows):
        r = rows[sid]
        lines.append(f"[skill_effect.{sid}]")
        for field in ("scale_means", "bonus_scale_means") + EXTRA_FIELDS:
            if field in r["fields"]:
                lines.append(f"{field} = {_toml_value(r['fields'][field])}")
        lines.append(f"type_code = {int(r['type_code'])}")
        lines.append(f"tier = {_toml_str(r['tier'])}")
        lines.append(f"tier_detail = {_toml_value(list(r['tier_detail']))}")
        lines.append(f"[skill_effect.{sid}.provenance]")
        lines.append(f"source = {_toml_str(SOURCE)}")
        lines.append(f"extractor = {_toml_str(EXTRACTOR)}")
        lines.append(f"build = {int(build)}")
        lines.append(f"verified = {_toml_value(list(r['verified']))}")
        lines.append("")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    os.replace(tmp, out)
    return len(rows)


def default_labels_path(require=False):
    """vault/content/skill_labels.toml, through vaultpath (never ../../vault).

    `require=True` (the emitter's default target) goes through
    `vaultpath.require_dir`, which RAISES when vault/content is not there: an
    emit with no vault must not conjure one (reviewer ENG-7)."""
    import vaultpath
    if require:
        return Path(vaultpath.require_dir("content", why="the label overlay's home")) / LABELS_FILE
    return Path(vaultpath.vault_path("content")) / LABELS_FILE


def skills_table_builds(world):
    """The distinct `build` stamps on the loaded skills table (a set of ints).
    Empty when there is no skills table -- the consumers read a label row's
    numbers from THAT table, so the overlay's build must be one of these."""
    out = set()
    for r in world.rows("skills").values():
        b = getattr(r, "provenance", {}).get("build")
        if b is not None and str(b).strip():
            out.add(int(b))
    return out


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _print_table(header, rows):
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    fmt = "  ".join("{:<%d}" % w for w in widths)
    print(fmt.format(*header))
    print(fmt.format(*("-" * w for w in widths)))
    for r in rows:
        print(fmt.format(*[str(x) for x in r]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", default=None, help="client to read; default the pinned pristine build")
    ap.add_argument("--dat", default=None, help="Gw.dat to read; default textrec.DEFAULT_DAT")
    ap.add_argument("--shift", type=int, default=0,
                    help="KNOWN-BAD ARM: shift the slot->field mapping by N places")
    ap.add_argument("--mapping", action="store_true", help="slot index vs field shape, by index")
    ap.add_argument("--referee", action="store_true", help="agreement / conflict / unparsed by type")
    ap.add_argument("--census", action="store_true", help="the coverage census (DESKWORK-Q7) by type")
    ap.add_argument("--hand", action="store_true", help="the 54 hand rows against the parse")
    ap.add_argument("--labels", action="store_true", help="label counts, by index")
    ap.add_argument("--row", type=int, nargs="*", help="one skill id: its slots, verdicts and windows")
    ap.add_argument("--residue", type=int, default=0, metavar="N",
                    help="print N unparsed slot windows (a tool over the owner's install)")
    ap.add_argument("--label", default=None, metavar="LABEL[:DETAIL]",
                    help="print every slot window the classifier gave this label "
                         "(optionally restricted to one index with --index)")
    ap.add_argument("--index", type=int, default=None, help="with --label: only this %%strN%% index")
    ap.add_argument("--json", metavar="PATH", help="write the whole report here (keep it out of git)")
    ap.add_argument("--emit-labels", nargs="?", const="", default=None, metavar="PATH",
                    help="write the LABEL TIER (SKILLS-LT): one skill_effect row per plain "
                         "SERVED skill, tier = \"label\", client-table provenance, no text. "
                         "Default PATH is vault/content/skill_labels.toml. Refuses an exe "
                         "whose bytes match no pristine build (no honest `build` stamp), "
                         "a shifted mapping, and a row set its own checker faults.")
    ap.add_argument("--no-hit-gated", action="store_true",
                    help="with --emit-labels: a DIAGNOSTIC emit of the plain SERVED set "
                         "alone, as before SKILLS-LW (2026-10-07) -- leaves out the hit-gated "
                         "rows (HIT_GATED / CONDITIONAL_DROPPED); its rows equal the pre-SKILLS-LW "
                         "overlay's, its header names SKILLS-LW. NOT a revert: the suite pins "
                         "the full set (test_skilldesc 3's on-disk check, test_skilldamage 14's "
                         "count), so an overlay written this way reddens both. The revert is the "
                         "server's --no-skill-labels (the whole tier)")
    ap.add_argument("--plain-damage", action="store_true",
                    help="read the untyped 'N damage' at str1 as SERVED on a non-attack, "
                         "non-episode type (skill_damage's \"Armor-ignoring damage\", the row "
                         "shape CHAN55 routes to property 55). OFF by default: every corpus "
                         "number the suite pins moves with it, so the default flips on a machine "
                         "that can re-measure them. With --emit-labels PATH it writes a TRIAL "
                         "overlay -- give it a path of its own")
    a = ap.parse_args(argv)
    # A module switch every function below reads, put back on the way out: the
    # tests call main() in-process, and a trial emit must not leave it on.
    with plain_damage(PLAIN_DAMAGE or a.plain_damage):
        return _run(a)


def _run(a):
    if PLAIN_DAMAGE:
        if a.emit_labels == "":
            # Before the corpus is even opened. The default path is the overlay the
            # server loads and the suite pins row for row; a trial arm written over it
            # would redden test_skilldesc's on-disk check and put unread rows in play.
            print("REFUSED: --plain-damage with --emit-labels needs a PATH of its own. The "
                  "default is vault/content/skill_labels.toml, the overlay the server loads "
                  "and the suite pins; this arm is a trial until PLAIN_DAMAGE is the default. "
                  "Write it into a directory of its own outside vault/content/ and name that "
                  "directory in RURIK_CONTENT_EXTRA.",
                  file=sys.stderr)
            return 2
        print("PLAIN DAMAGE ON: an untyped DAMAGE at str1 is SERVED on a non-attack, non-episode "
              "type. Every count below is this arm's, not the pinned one.\n")
    records, texts, ix, exe, why = load_corpus(a.exe, a.dat)
    print(f"client: {exe}\n        ({why})\n")
    mapping = shifted(by=a.shift) if a.shift else SLOT_FIELD
    if a.shift:
        print(f"KNOWN-BAD ARM: mapping shifted by {a.shift}: {mapping}\n")
    import content
    world = content.load()
    hand = hand_rows(world)
    labels_loaded = loaded_label_rows(world)
    rep = analyse(records, texts, hand, mapping)
    print(f"{rep['n_rows']} corpus rows, {rep['n_with_slot']} with a %strN% slot, "
          f"{rep['n_slot_occurrences']} slot occurrences, {rep['n_unreadable']} unreadable")
    print(f"verdicts: {rep['verdicts']}")
    print(f"self-conflicts (one index, two labels): {len(rep['self_conflicts'])}")
    print(f"tiers:    {rep['tiers']}")
    print(f"hand rows: {rep['hand_summary']}")
    print(f"unshown flat constants: {rep['literals']}")
    print(f"flags:    {rep['flags']}")
    print("RECOGNISED rows blocked by (rows per unserved label): "
          + ", ".join(f"{k} {v}" for k, v in sorted(rep["blocking"].items(), key=lambda kv: -kv[1])))
    print()

    if a.mapping:
        print("== slot index vs field shape ==")
        _print_table(("index", "field", "verdict", "n"),
                     [(k.split(":")[0], mapping[int(k[3])], k.split(":")[1], v)
                      for k, v in rep["verdict_by_index"].items()])
        print(f"\nhidden progressions (bit set, lo != hi, no slot): {len(rep['hidden_progressions'])}")
        for h in rep["hidden_progressions"]:
            print("   ", h)
        print()

    if a.referee or a.census:
        names = type_names(ix, sorted({int(r["type_code"]) for r in records.values()}))
    if a.referee:
        print("== referee by type_code ==")
        bt = by_type(rep, records)
        rows = []
        for code in sorted(bt):
            t = bt[code]
            rows.append((code, names[code], t["n"], t["with_slot"], t["SERVED"], t["RECOGNISED"],
                         t["UNPARSED"], t["NO_SLOT"], t["conflict_slots"], t["indeterminate_slots"]))
        _print_table(("type", "name", "n", "slot", "SERVED", "RECOG", "UNPARSED", "NO_SLOT",
                      "conflict", "indet"), rows)
        print(f"\nconflicts ({len(rep['conflicts'])}):")
        for c in rep["conflicts"][:60]:
            print("   ", c)
        print()

    if a.census:
        grades = census(records, hand, labels=labels_loaded)
        cbt = census_by_type(records, grades, rep)
        print("== coverage census (what the server resolves today) ==")
        rows = []
        for code in sorted(cbt):
            t = cbt[code]
            rows.append((code, names[code], t["n"], t[GRADE_MODELLED], t[GRADE_LABEL],
                         t[GRADE_EPISODE], t[GRADE_EPISODE_REFUSED], t[GRADE_NOTHING],
                         t["with_slot"], t["SERVED"], t["RECOGNISED"], t["UNPARSED"]))
        tot = collections.Counter()
        for t in cbt.values():
            tot.update(t)
        rows.append(("all", "", tot["n"], tot[GRADE_MODELLED], tot[GRADE_LABEL],
                     tot[GRADE_EPISODE], tot[GRADE_EPISODE_REFUSED], tot[GRADE_NOTHING],
                     tot["with_slot"], tot["SERVED"], tot["RECOGNISED"], tot["UNPARSED"]))
        _print_table(("type", "name", "n", "modelled", "label", "episode", "ep-refused",
                      "nothing", "slot", "SERVED", "RECOG", "UNPARSED"), rows)
        plain = plain_served(rep)
        print(f"plain SERVED (no {' / '.join(sorted(COMPOUND_FLAGS))}): {len(plain)}; "
              f"conditional SERVED: {len(conditional_served(rep))} (hit-gated, SKILLS-LW: "
              f"{len(hit_gated_served(rep))}); label rows loaded: {len(labels_loaded)}")
        print()

    if a.hand:
        print("== the hand rows against the parse ==")
        for r in rep["hand"]:
            if r[-1] != "AGREE":
                print("   ", r)
        print(f"   {rep['hand_summary']}\n")

    if a.hand or a.referee:
        print(f"== self-conflicts: one index, two labels ({len(rep['self_conflicts'])}) ==")
        for sc in rep["self_conflicts"]:
            print("   ", sc)
        print()

    if a.labels:
        print("== labels by index ==")
        for k, v in sorted(rep["label_by_index"].items(), key=lambda kv: -kv[1]):
            print(f"   {v:5d}  {k}")
        print()

    if a.row:
        for sid in a.row:
            rec = records.get(sid)
            if rec is None:
                print(f"{sid}: not in the player corpus")
                continue
            text = texts.get(sid) or ""
            norm = normalise(text)
            print(f"== {sid}  type {rec['type_code']}  args {rec['skill_arguments']}  "
                  f"scale {rec['scale0']}/{rec['scale15']}  bonus {rec['bonus_scale0']}/"
                  f"{rec['bonus_scale15']}  duration {rec['duration0']}/{rec['duration15']}"
                  + ("  UNREADABLE description" if texts.get(sid) is None else ""))
            for (n, b, af), (_, label, detail) in zip(parse_slots(norm), parse_row(text)[0]):
                v = referee_slot(n, rec, mapping)
                print(f"   str{n} -> {v[1]} {v[0]} {v[2]}/{v[3]}  {label}{':' + detail if detail else ''}")
                print(f"        ...{b[-32:]!r} [] {af[:32]!r}")
            for s in rep["rows"][sid]["slots"]:
                if s["label"] == Label.CONDITION_DURATION:
                    print(f"   str{s['index']} sentence {s['sentence']}: governed={s['governed']} "
                          f"rider={s['rider']} class={s['rider_weapon']}")
            print(f"   flags: {sorted(rep['rows'][sid]['flags'])}"
                  f"  knock-down: {rep['rows'][sid]['knockdown']}")
            if sid in hand:
                print(f"   hand: {referee_hand_row(parse_row(text)[0], hand[sid], mapping)}")
        print()

    if a.label:
        want_label, _, want_detail = a.label.partition(":")
        print(f"== slot windows labelled {a.label} ==")
        n_shown = 0
        for sid in sorted(records):
            text = texts.get(sid) or ""
            norm = normalise(text)
            for (n, b, af), (_, label, detail) in zip(parse_slots(norm), parse_row(text)[0]):
                if label != want_label or (want_detail and detail != want_detail) \
                        or (a.index and n != a.index):
                    continue
                print(f"   {sid:5d} str{n}  ...{b[-44:]!r} [] {af[:30]!r}")
                n_shown += 1
        print(f"   {n_shown} windows\n")

    if a.residue:
        print(f"== {a.residue} unparsed slot windows ==")
        shown = 0
        for sid in sorted(records):
            text = texts.get(sid) or ""
            norm = normalise(text)
            for (n, b, af), (_, label, detail) in zip(parse_slots(norm), parse_row(text)[0]):
                if label != Label.UNPARSED:
                    continue
                print(f"   {sid:5d} str{n}  ...{b[-36:]!r} [] {af[:36]!r}")
                shown += 1
                if shown >= a.residue:
                    break
            if shown >= a.residue:
                break
        print()

    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1, default=list), encoding="utf-8")
        print(f"wrote {a.json}")

    if a.emit_labels is not None:
        if a.shift:
            print("REFUSED: --emit-labels under a shifted mapping would stamp the known-bad "
                  "arm's slots into the vault.", file=sys.stderr)
            ix.close()
            return 2
        build = skilltable.build_of(ix.pe.data)
        if build is None:
            print("REFUSED: this exe's sha256 matches no PRISTINE build in "
                  "clientscan/pinned.py, so no honest `build` stamp exists for the "
                  "rows. Point --exe at a pristine snapshot.", file=sys.stderr)
            ix.close()
            return 2
        # ENG-7: the consumers interpolate a label row's numbers from the SKILLS
        # table, so a label overlay stamped with another build than that table's
        # would pair 38833's labels with 38797's endpoints. Regenerate skills.toml
        # first (skilltable.py --emit-content), then this.
        table_builds = skills_table_builds(world)
        if not table_builds or int(build) not in table_builds:
            print(f"REFUSED: the exe is build {build} but the loaded skills table is "
                  f"{sorted(table_builds) or 'ABSENT'} (vault/content/skills.toml). The label "
                  f"rows' numbers are read from that table at run time, so both must come "
                  f"from one build: `python toolkit/clientscan/skilltable.py --emit-content` "
                  f"on the same exe first, then --emit-labels.", file=sys.stderr)
            ix.close()
            return 2
        try:
            out = Path(a.emit_labels) if a.emit_labels else default_labels_path(require=True)
        except SystemExit as exc:
            print(f"REFUSED: {exc}", file=sys.stderr)
            ix.close()
            return 2
        rows, excluded, plain = label_rows(rep, records, set(hand), hit_gated=not a.no_hit_gated)
        hit = [] if a.no_hit_gated else hit_gated_served(rep)
        bad = check_label_rows(rows, rep, set(hand), records)
        if bad:
            print("REFUSED: the label rows fail their own checker:\n  " + "\n  ".join(bad[:20]),
                  file=sys.stderr)
            ix.close()
            return 2
        import textrec
        n = emit_labels(rows, excluded, build, exe, out, plain,
                        dat=a.dat or textrec.DEFAULT_DAT, digest=template_digest(texts),
                        hit_gated=hit)
        tally = collections.Counter(w for _s, w in excluded)
        print(f"wrote {out}: {n} label-tier rows = {len(plain)} plain SERVED + {len(hit)} "
              f"hit-gated SERVED - {len(excluded)} excluded {dict(sorted(tally.items()))}")
        detail = collections.Counter(d for r in rows.values() for d in r["tier_detail"] if d in DETAILS)
        print(f"   under-applied, by detail: {dict(sorted(detail.items()))}")
    ix.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
