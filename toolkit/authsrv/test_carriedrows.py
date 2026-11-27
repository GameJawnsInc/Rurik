"""The carried attribute tables, and the one rule about when they are used.

    python toolkit/authsrv/test_carriedrows.py

`carriedrows.py` exists so that a test which loads a character can run on a machine
with no vault: `authsrv.attribute_state` refuses without the `attribute_cost` and
`attribute` tables, and those are in the vault's content overlay and nowhere else.
Seven files died on that refusal in the first bare run of the suite (2026-11-27).

WHAT CAN GO WRONG WITH A CARRIED ROW, and each section is one of them.

  1. It can be WRONG. So the rows are held to figures that were not typed here: the
     twelve costs close on 97 (the wiki's and `s_attribPoints`' own total, studies/
     heroes 12.4), and every profession 1..10 has exactly one primary attribute.
     Where the vault's overlay IS loaded the rows are compared to it outright --
     the check `test_weapons.py` section 2b has made since 2026-09-26, said again
     here beside the copy it is about.
  2. It can be used where the real table is. `supply_attribute_tables` is the form
     for a test changed where its vault run could not be tried, so its whole
     contract is that it does NOTHING unless the world loaded neither table. A
     world holding exactly one is a half-written overlay and is left to refuse.
  3. There can be two copies. `test_weapons.py` carried these first; it now imports
     them, and this section reads its source to hold that it does not also define
     them. Two copies is how one goes stale unnoticed.
  4. Nothing can call it. The five files this was written for are read, and each
     must call the supplier -- a helper no test calls unblocks no test.

Stdlib only, no vault, no socket, no client.
"""
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if os.path.dirname(HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(HERE))
import checks                                                # noqa: E402
import attribspend                                           # noqa: E402
import carriedrows                                           # noqa: E402
import content                                               # noqa: E402

# 22 on a machine with no vault, measured 2026-11-27: section 1's comparison to
# the vault's loaded tables is a declared skip there. With the overlay it is 23,
# and that one has not been run -- this file was written where there is no vault.
LEDGER = checks.Ledger("carried rows: the attribute tables, and when they stand in",
                       floor=22)

CALLERS = ("test_attribbudget.py", "test_attribspend.py", "test_heroadd.py",
           "test_heroskilltoggle.py", "test_spawn_burst.py")


def world(**tables):
    return content.World(dict(tables), {})


def rules_of(w):
    """AttributeRules built the way authsrv.attribute_state builds it."""
    return attribspend.AttributeRules(
        {int(k): int(r["points"]) for k, r in w.rows("attribute_cost").items()},
        {int(k): {"profession": int(r["profession"]),
                  "is_primary": bool(r["is_primary"])}
         for k, r in w.rows("attribute").items()})


def refuses(fn, *a):
    try:
        fn(*a)
    except ValueError:
        return True
    return False


def main():
    print("1. the rows are the client's, by figures nobody typed here")
    cost, prof, prim = (carriedrows.ATTRIBUTE_COST, carriedrows.ATTRIBUTE_PROFESSION,
                        carriedrows.ATTRIBUTE_PRIMARY)
    LEDGER.ok(sorted(cost) == list(range(1, 13)) and sum(cost.values()) == 97,
              "twelve contiguous ranks whose costs close on 97",
              f"sum {sum(cost.values())} -- the wiki's total and s_attribPoints' own "
              f"(studies/heroes 12.4)")
    LEDGER.ok(sorted(prof) == list(range(51)),
              "fifty-one attributes, ids 0..50 with no gap",
              f"{len(prof)} ids")
    owners = sorted(prof[a] for a in prim)
    LEDGER.ok(prim <= set(prof) and owners == list(range(1, 11)),
              "every profession 1..10 has exactly ONE primary attribute",
              f"primaries {sorted(prim)} belong to professions {owners} -- a moved "
              f"id would give one profession two and another none")
    built = carriedrows.attribute_tables()
    LEDGER.ok(len(built["attribute_cost"]) == 12 and len(built["attribute"]) == 51
              and built["attribute"]["17"] == {"profession": 1, "is_primary": True}
              and built["attribute_cost"]["12"] == {"points": 20},
              "attribute_tables() gives them in content.load()'s shape: string keys, "
              "and the three columns attribute_state reads",
              "Strength is 17: Warrior, primary; rank 12 costs 20")
    LEDGER.ok(carriedrows.attribute_tables() is not built
              and carriedrows.attribute_tables()["attribute"] is not built["attribute"],
              "and builds them fresh, so one test's edit cannot reach the next")

    real = content.load()
    have = [k for k in ("attribute_cost", "attribute") if real.rows(k)]
    if len(have) < 2:
        LEDGER.skip("the carried rows against the vault's",
                    f"this machine loaded {have or 'neither table'} -- the content "
                    f"overlay is absent -- 1 check")
    else:
        got_cost = {int(k): int(r["points"]) for k, r in real.rows("attribute_cost").items()}
        got_prof = {int(k): int(r["profession"]) for k, r in real.rows("attribute").items()}
        got_prim = {int(k) for k, r in real.rows("attribute").items() if r["is_primary"]}
        LEDGER.ok(got_cost == cost and got_prof == prof and got_prim == prim,
                  "and they ARE the vault's loaded tables: the cost curve, and every "
                  "attribute's profession and primary flag",
                  f"cost {got_cost == cost}, profession {got_prof == prof}, "
                  f"primary {got_prim == prim}")

    print("\n2. supply_attribute_tables: only where the world loaded NEITHER table")
    said = []
    bare = world(npc={"x": {}})
    LEDGER.ok(refuses(rules_of, bare),
              "PREMISE: a world with neither table makes AttributeRules refuse -- the "
              "wall the seven files died on")
    LEDGER.ok(carriedrows.supply_attribute_tables(bare, say=said.append) is True,
              "a world with neither table is supplied, and the call says it did")
    LEDGER.ok(len(said) == 1 and "carriedrows" in said[0],
              "out loud, once, naming where the rows came from",
              f"{said!r} -- which table a rank came from is the first question "
              f"about one that looks wrong")
    r = rules_of(bare)
    LEDGER.ok(r.spent_on(12) == 97 and r.rank_max == 12 and len(r.attributes) == 51,
              "and the real consumer accepts them: the rules build, and price rank "
              "12 at 97")
    LEDGER.ok(bare.rows("npc") == {"x": {}},
              "the world's other tables are untouched")

    mine_cost = {"1": {"points": 5}}
    mine_attr = {"0": {"profession": 9, "is_primary": False}}
    full = world(attribute_cost=mine_cost, attribute=mine_attr)
    said = []
    LEDGER.ok(carriedrows.supply_attribute_tables(full, say=said.append) is False
              and full.tables["attribute_cost"] is mine_cost
              and full.tables["attribute"] is mine_attr and said == [],
              "a world that LOADED both is left exactly as it was, silently -- on a "
              "machine with the overlay the call changes nothing",
              "the same objects, not equal ones: this is what lets a test call it "
              "without its vault run being re-proved")
    for name, w in (("only the cost curve", world(attribute_cost=dict(mine_cost))),
                    ("only the attribute table", world(attribute=dict(mine_attr)))):
        before = {k: dict(v) for k, v in w.tables.items()}
        said = []
        LEDGER.ok(carriedrows.supply_attribute_tables(w, say=said.append) is False
                  and w.tables == before and said == [],
                  f"a world holding {name} is NOT topped up",
                  "half an overlay is not a bare machine")
        LEDGER.ok(refuses(rules_of, w),
                  "CONTROL: so it still refuses, loudly, as it did -- pairing a "
                  "loaded table with a carried one would be deciding what the "
                  "vault meant")

    print("\n3. one copy: test_weapons.py imports these, and defines none of them")
    names = {"ATTRIBUTE_COST", "ATTRIBUTE_PROFESSION", "ATTRIBUTE_PRIMARY"}
    with open(os.path.join(HERE, "test_weapons.py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    imported, defined = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "carriedrows":
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.Assign):
            defined |= {t.id for t in node.targets if isinstance(t, ast.Name)}
    LEDGER.ok(names <= imported,
              "test_weapons.py takes all three from carriedrows",
              f"imports {sorted(imported)} -- its section 2b is what holds this copy "
              f"to the vault's on a machine that has one")
    LEDGER.ok(not (names & defined),
              "and assigns none of them itself",
              f"defined there: {sorted(names & defined)}")

    print("\n4. the files this was written for actually call it")
    for name in CALLERS:
        with open(os.path.join(HERE, name), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "supply_attribute_tables"]
        LEDGER.ok(len(calls) >= 1, f"{name} calls supply_attribute_tables",
                  "a supplier nothing calls unblocks nothing")
    return LEDGER.verdict()


if __name__ == "__main__":
    sys.exit(main())
