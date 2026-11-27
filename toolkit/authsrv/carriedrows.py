"""The attribute tables, carried -- for a test that must run where the overlay is not.

`authsrv.attribute_state` REFUSES without two content tables, `attribute_cost` and
`attribute`: it will not invent a cost curve. Both are bulk extractions and live only
in the vault's content overlay (`vault/content`, written by `clientscan/attribpoints.py
--emit-content`). So on a machine with no vault every test that so much as loads a
character died in `AttributeRules.__init__`, before its first check -- seven files on
the 2026-11-27 bare run, one of them (`test_attribspend.py`) with "no vault" in its
own docstring.

`test_weapons.py` met the same wall on 2026-09-26 and carried the tables itself. These
are those rows, moved here unchanged so that there is ONE copy: `test_weapons.py`
imports them back, and its section 2b is what holds them equal to the vault's loaded
tables on every machine that has a vault -- the cost curve, and each attribute's
profession and primary flag, which are the three columns `attribute_state` reads.
A carried row nothing compares to its source is a hand-typed fixture; that check is
why these are not.

TWO WAYS TO USE THEM, and they differ on purpose.

  * `test_weapons.py` REPLACES the tables for a section, vault or no vault, so a vault
    run takes exactly the bare path. It can afford to: it was written and run on a
    machine that has both.
  * `supply_attribute_tables` gives a world the tables ONLY WHERE IT HAS NEITHER. On a
    machine with the overlay it does nothing at all, so a test that calls it runs
    there exactly as it did before the call existed. That is the property wanted
    by a change made where the vault run cannot be tried -- which is where this was
    written, and why it is not the stronger form.

Stdlib only; it is handed the world and imports nothing of ours.
"""

# clientscan/attribpoints.py: points to move from rank-1 to rank. They sum to 97, the
# figure the wiki and the client's own table agree on (studies/heroes 12.4), and
# `test_attribspend.py` section 1 checks whichever table it is handed against that.
ATTRIBUTE_COST = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 9, 9: 11, 10: 13, 11: 16, 12: 20}
ATTRIBUTE_PROFESSION = {0: 5, 1: 5, 2: 5, 3: 5, 4: 4, 5: 4, 6: 4, 7: 4, 8: 6, 9: 6, 10: 6,
                        11: 6, 12: 6, 13: 3, 14: 3, 15: 3, 16: 3, 17: 1, 18: 1, 19: 1,
                        20: 1, 21: 1, 22: 2, 23: 2, 24: 2, 25: 2, 26: 11, 27: 11, 28: 11,
                        29: 7, 30: 7, 31: 7, 32: 8, 33: 8, 34: 8, 35: 7, 36: 8, 37: 9,
                        38: 9, 39: 9, 40: 9, 41: 10, 42: 10, 43: 10, 44: 10, 45: 11,
                        46: 11, 47: 11, 48: 11, 49: 11, 50: 11}
ATTRIBUTE_PRIMARY = {0, 6, 12, 16, 17, 23, 35, 36, 40, 44}


def attribute_tables():
    """The two tables in the shape `content.load()` gives them, built fresh."""
    return {
        "attribute_cost": {str(k): {"points": v} for k, v in ATTRIBUTE_COST.items()},
        "attribute": {str(k): {"profession": v, "is_primary": k in ATTRIBUTE_PRIMARY}
                      for k, v in ATTRIBUTE_PROFESSION.items()},
    }


def supply_attribute_tables(world, say=print):
    """Give `world` the carried tables if it has NEITHER. True when it did.

    Never silent: a run that read carried rows says so, because "which table did
    this number come from" is the first question about a rank that looks wrong.

    A world holding exactly ONE of the two is left alone. That is not a bare
    machine, it is a half-written overlay, and the refusal `attribute_state` raises
    over it is the right report -- pairing a loaded cost curve with a carried
    attribute table would be this module deciding what the vault meant.
    """
    have = [k for k in ("attribute_cost", "attribute") if world.rows(k)]
    if have:
        return False
    world.tables.update(attribute_tables())
    say("[carried] attribute_cost / attribute: this world loaded neither -- the "
        "vault's content overlay is absent -- so the run reads carriedrows.py's rows")
    return True
