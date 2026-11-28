r"""The skill description templates: which %strN% is which field, and the referee.

    python toolkit/clientscan/test_skilldesc.py

studies/skills/FINDINGS.md 54 (SKILLS-DT). Three claims, each with an arm that
reddens if it is wrong:

  * THE MAPPING. %str1% is the SCALE slot, %str2% the BONUS slot, %str3% the
    DURATION slot -- not the natural order. Under it, of 2,357 slot occurrences
    in build 38797's 1,333-row player corpus, ZERO number an empty field; the
    known-bad arm (`skilldesc.shifted`, either shift) puts 700+ on empty fields
    and a dozen on duration sentinels. Six controls pinned to the wiki by
    `content/world.toml` or FINDINGS 4 land on the field the wiki named.
  * THE LABELS. Our own enum, from the words around a slot. Every slot in the
    corpus gets a label (0 UNPARSED); every comparable hand label agrees with
    the parse -- the one disagreement there was (Battle Rage's `scale_means =
    "Duration"` on a flat 33 that is its movement speed) was a real one and
    world.toml dropped it on 2026-09-23, with Hamstring's label moved to the
    slot the template numbers. The SERVED tier is per (label, INDEX,
    type_code), read off the consumer sites: 341 of 1,265 slot-bearing rows,
    27 % -- the route's half-mark FAILS.
  * THE CENSUS (DESKWORK-Q7). What the server resolves today: 54 modelled, 419
    episodes (+45 refused durations), 815 nothing.

  * THE LABEL TIER (SKILLS-LT, DESKWORK-D4 step 4, 2026-09-23). "Plain" is
    SERVED with none of IF / WHEN / FOR_EACH / WHILE / EXCEPTION / CHANCE: 131
    of the 341. The gate (`build_label_row`) excludes what the server would
    OVER-apply -- a hand row's id, a duration-only row, a percent slot under a
    non-percent label, a condition an episode inflicts later, a pet attack, a
    chain requirement on a non-attack, an at-cast damage or condition whose
    target byte is not a foe's, a heal byte 1 would hand to the selected agent,
    a recipient class the server has no object for (spirits, a corpse,
    fleshiness), a self-targeted heal on a class of recipients -- and marks
    what it would UNDER-apply (area wording, an over-time duration, a dropped
    clause, a bit-clear or indeterminate slot). 47 rows ship on build 38797
    (59 before the fix pass of the same day); every exclusion is counted by
    reason. The overlay is deterministic, carries client-table provenance per
    row and no string outside OVERLAY_VOCABULARY; the known-bad arms force a
    conditional row, a percent slot, an unmodelled class and a chain
    requirement through and the checker names each.

Sections 1 and 1b run on a bare machine; sections 2 and 3 need the pinned exe
and Gw.dat and declare one skip without them. Nothing here quotes a template.
"""
import collections
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "authsrv"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "mapdata"))
import checks       # noqa: E402
import effects      # noqa: E402
import skilldesc    # noqa: E402
import skilltable   # noqa: E402
import content as _content   # noqa: E402  (the label marks' closed set, SKILLS-LU fix pass)
from skilldesc import Label, SLOT_FIELD, shifted, referee_slot   # noqa: E402

# Floor from the BARE run, MEASURED with RURIK_VAULT at an empty directory:
# 61 checks, 1 declared skip ("2. the corpus"), rc=0 -- the mandatory core per
# checks.py (2026-09-23, SKILLS-LT: +21 in section 1b, the label tier's gate on
# synthetic rows; 40 on 2026-09-22). A whole green run with the vault is 124.
# The templates digest each build's OWN exe + OWN archive produce (`skilldesc.template_digest`
# over `load_corpus(exe, dat)`), MEASURED 2026-09-28 -- what binds a label overlay's DAT to its
# exe's build. 38797: the pinned exe + textrec.DEFAULT_DAT (vault/dat_study/Gw.dat, the archive
# every 38797 emit has used, and the header of the vault's 38797 file); 38888: the 2026-09-01
# snapshot's exe + the Gw.dat beside it (the regen's emit). A MIXED pair digests otherwise --
# the 38797 exe over the 38888 archive gives 634399ae... (MEASURED by the c38-fin review: 55
# rows, 831 dropped, a self-consistent file the exe-only binding accepted) -- and is the PAIR
# fault. A build with no row here is the PAIR fault too: measure its own pair and add the row.
TEMPLATES_SHA256_BY_BUILD = {
    38797: "d7809b2c4466ea6aa93e7143b44ace7e4748544b1308cd68625626d7f4cb61bd",
    38888: "79cc05468b03e598f5f5d945ed7b635d5dda3eec30209dba51518d10919c81d1",
    # 38974: the 2026-09-30 snapshot's exe + the Gw.dat beside it, MEASURED 2026-10-01
    # by the regen's own emit -- the SAME digest as 38888's: the templates did not move.
    38974: "79cc05468b03e598f5f5d945ed7b635d5dda3eec30209dba51518d10919c81d1",
}

LEDGER = checks.Ledger("skill description templates", floor=117)   # 117 bare since 2026-11-28 (+12, the PLAIN DAMAGE block: the switch off, then on, on synthetic rows; unconditional, so a vault run gains the same 12 -- NOT RUN with a vault). 105 bare since SKILLS-LW's fix pass (2026-10-07: +3 in section 1b -- the knock-down guard's third clause on a NUMBER_UNGATED Spell and its forced checker arm, review CD-1; CLAUSE_REMOVAL's one qualifier word, review EV-4; MEASURED with RURIK_VAULT at an empty directory and at a nonexistent one, 105 + 1 skip; 194 with the vault and the 115-row emit -- +5, the two --no-hit-gated CLI checks in section 3, review CD-4); 102 bare since SKILLS-LW (2026-10-07:+11 in section 1b, the hit-gated reader and gate on invented phrases; MEASURED with RURIK_VAULT at an empty directory and at a nonexistent one, 102 + 1 skip; 189 with the vault and the 115-row emit -- +20, nine of them in section 3); 91 bare, unchanged by DESKWORK-D6 (2026-09-26: +1 vault-only in section 3 -- the three hand rows 167 192 197 leave the label set as HAND_ROW, the reading tallies move onto the lifted emit; 163 with the vault); 91 from the bare run of 2026-09-25 (SKILLS-LV: +14 in 1b; SKILLS-LU: +5; the fix pass before it: +11); 162 with the vault and the 60-row emit; 166 with the vault since the 38888 regen (2026-09-28: the on-disk check reads its exe + dat from the file's own header, +3 known-bad header arms), on the 38797 vault and on the 38888 one alike; 167 since the review (+1: a fresh emit of the OTHER build over the bulk table is the SKILLS TABLE fault, both vaults); 169 since the pair binding (+2: the pinned build's registered templates digest is its own; a MIXED exe/archive pair is the PAIR fault, both vaults)
check = checks.adopt(LEDGER)


def rec(args=0, d=(0, 0), s=(0, 0), b=(0, 0), type_code=5):
    return {"skill_arguments": args, "duration0": d[0], "duration15": d[1],
            "scale0": s[0], "scale15": s[1], "bonus_scale0": b[0],
            "bonus_scale15": b[1], "type_code": type_code}


# ---------------------------------------------------------------- section 1
print("== 1. the mapping, the referee and the labels, on a bare machine ==")
check(SLOT_FIELD == {1: "scale", 2: "bonus_scale", 3: "duration"},
      "str1 -> scale, str2 -> bonus_scale, str3 -> duration (MEASURED, FINDINGS 54)")
check(shifted() == {1: "bonus_scale", 2: "duration", 3: "scale"},
      "the known-bad arm moves every index one field along")
check(shifted(by=2) == {1: "duration", 2: "scale", 3: "bonus_scale"},
      "and by two it is the 'natural' order the measurement refutes")

pa = rec(args=2, s=(10, 40))                       # Power Attack's shape
sa = rec(args=4, b=(5, 25))                        # Sever Artery's shape
check(referee_slot(1, pa) == ("AGREE_PROGRESSION", "scale", 10, 40),
      "bit set, endpoints differ: a progression on the scale slot")
check(referee_slot(2, sa) == ("AGREE_PROGRESSION", "bonus_scale", 5, 25),
      "bonus only: str2 is the progression")
check(referee_slot(1, sa)[0] == "CONFLICT_EMPTY",
      "a slot on a bit-clear 0/0 field is a CONFLICT, never a value")
check(referee_slot(1, rec(args=2, s=(0, 0)))[0] == "CONFLICT_EMPTY",
      "and so is a slot on a bit-SET 0/0 field -- the bit does not conjure a number "
      "(the first version graded it AGREE_FLAT, hiding 33 landings per known-bad arm)")
check(referee_slot(1, rec(s=(25, 25)))[0] == "AGREE_FLAT",
      "bit clear, equal, non-zero: the flat constant (Rush's 25)")
check(referee_slot(1, rec(s=(10, 18)))[0] == "INDETERMINATE",
      "bit clear, endpoints differ: INDETERMINATE, not fitted (FINDINGS 12)")
check(referee_slot(3, rec(args=7, d=(20, 20)))[0] == "AGREE_FLAT",
      "bit set with equal endpoints prints without scaling (Defy Pain's 20)")
check(referee_slot(3, rec(d=(0x20000, 0x20000)))[0] == "CONFLICT_SENTINEL",
      "a duration sentinel reached by a slot is a conflict")
check(referee_slot(4, pa)[0] == "CONFLICT_INDEX", "an index outside 1..3 is a conflict")
check(referee_slot(1, pa, shifted())[0] == "CONFLICT_EMPTY",
      "the known-bad arm sends Power Attack's damage to its empty bonus slot")

norm = skilldesc.normalise('<c=@SkillDull>x</c> second[s] 25%% [pl:"hexes"] %str1%')
check(norm == "x seconds 25% hexes %str1%", "normalise strips the markup and keeps %strN%", repr(norm))
check(skilldesc.normalise("%str1%%% a") == "%str1%% a" and skilldesc.normalise("%str1%% a") == "%str1%% a",
      "a slot's closing % never pairs with the escape after it: the slotted percent survives "
      "under either spelling (the corpus spells it %strN%%%, 250 times)",
      (skilldesc.normalise("%str1%%% a"), skilldesc.normalise("%str1%% a")))
check("LITERAL_PERCENT" in skilldesc.row_flags("a 25% stride") and not skilldesc.row_flags("%str1% and %str2%"),
      "LITERAL_PERCENT is a digit-then-% the text prints, and a bare slot raises no flag "
      "(the first pattern matched the 1% inside %str1% on 1,278 rows)")

C = skilldesc.classify
cases = [
    (("you strike for +", " damage."), (Label.PLUS_DAMAGE, "")),
    (("struck for ", " fire damage"), (Label.FIRE_DAMAGE, "")),
    (("deals +", " lightning damage"), (Label.LIGHTNING_DAMAGE, "plus")),
    (("takes ", " damage"), (Label.DAMAGE, "")),
    (("begins bleeding for ", " seconds"), (Label.CONDITION_DURATION, "Bleeding")),
    (("for ", " seconds, the caster hums a tune"), (Label.DURATION, "")),
    (("you move ", "% faster"), (Label.MOVE_SPEED_UP, "")),
    (("you attack ", "% faster"), (Label.ATTACK_SPEED_UP, "")),
    (("target foe attacks ", "% slower"), (Label.ATTACK_SPEED_DOWN, "")),
    (("you are healed for ", "."), (Label.HEAL, "")),
    (("you gain ", " health"), (Label.HEAL, "")),
    (("you lose ", " health"), (Label.HEALTH, "loss")),
    (("you gain ", " energy"), (Label.ENERGY, "")),
    (("target foe loses ", " energy"), (Label.ENERGY_LOSS, "")),
    (("spells cost ", " less energy"), (Label.ENERGY, "cost")),
    (("suffers -", " health degeneration"), (Label.HEALTH_DEGEN, "")),
    (("you have +", " health regeneration"), (Label.HEALTH_REGEN, "")),
    (("a level ", " spirit"), (Label.LEVEL, "")),
    (("up to ", " foes"), (Label.COUNT, "foes")),
    (("this attack has ", "% armor penetration"), (Label.ARMOR_PENETRATION, "")),
    (("you have a ", "% chance to block"), (Label.BLOCK_CHANCE, "")),
    # the precision cases (ENG-2 / D4-R8): a percent names the thing it is a
    # percent OF, or it is not that label
    (("your attack skills recharge ", "% faster"), (Label.RATE_PERCENT, "recharge")),
    (("hexes on you expire ", "% faster"), (Label.RATE_PERCENT, "expire")),
    (("you gain adrenaline ", "% faster"), (Label.RATE_PERCENT, "adrenaline")),
    (("your allies run ", "% faster"), (Label.MOVE_SPEED_UP, "")),
    (("that foe moves ", "% slower"), (Label.MOVE_SPEED_DOWN, "")),
    (("you steal ", "% of that foe's energy"), (Label.ENERGY_PERCENT, "")),
    (("adjacent foes take ", "% of that damage"), (Label.DAMAGE_PERCENT, "")),
    (("the target is left with ", "% of its maximum health"), (Label.HEALTH_PERCENT, "")),
    (("the hex lasts ", "% longer"), (Label.PERCENT, "duration")),
    (("skills are disabled for ", " seconds"), (Label.DISABLE_DURATION, "")),
    (("this spirit dies after ", " seconds"), (Label.LIFETIME, "")),
    (("the wearer's maximum health is raised by ", "."), (Label.MAX_HEALTH, "")),
    (("you have an additional ", " health"), (Label.MAX_HEALTH, "")),
    (("you take -", " less damage"), (Label.DAMAGE_REDUCTION, "")),
    # the sentence rule: the condition named at the head of the sentence, the
    # slot at its tail (Dismember's shape)
    (("inflict a deep wound, lowering maximum health by 20% for ", " seconds"),
     (Label.CONDITION_DURATION, "Deep Wound")),
    # its guard: the verb before "for" is the thing timed
    (("burning foes are hexed for ", " seconds"), (Label.DURATION, "")),
    # and its bound: a condition in the PREVIOUS sentence is not this slot's
    (("target foe is crippled. for ", " seconds, you move"), (Label.DURATION, "")),
    (("xyzzy ", " qqq"), (Label.UNPARSED, "qqq")),
]
bad = [(b, a, C(b, a), want) for (b, a), want in cases if C(b, a) != want]
check(not bad, f"all {len(cases)} classifier phrases land on their label", bad[:4])

fl = skilldesc.row_flags("If this attack hits, all adjacent foes take N damage for each hex.")
check(fl >= {"IF", "AREA_ADJACENT", "ALL_FOES", "FOR_EACH"} and "AREA_NEARBY" not in fl,
      "row flags: IF, AREA_ADJACENT, ALL_FOES, FOR_EACH raised and nothing else area-wise", sorted(fl))
check(skilldesc.row_flags("") == frozenset(), "no words, no flags")

labels = [v for k, v in vars(Label).items() if k.isupper()]
check(len(labels) == len(set(labels)), "every Label value is distinct")
check(not (skilldesc.SERVED & skilldesc.RECOGNISED)
      and Label.UNPARSED not in skilldesc.SERVED | skilldesc.RECOGNISED
      and skilldesc.SERVED | skilldesc.RECOGNISED | {Label.UNPARSED} == set(labels),
      "SERVED and RECOGNISED partition the enum, UNPARSED outside both")
check(set(skilldesc.SERVED) == set(skilldesc.CONSUMERS)
      and Label.ENERGY_LOSS in skilldesc.RECOGNISED and Label.HEALTH_PERCENT in skilldesc.RECOGNISED,
      "SERVED is exactly the labels with a consumer; ENERGY_LOSS (the Energy Feast pair) and "
      "HEALTH_PERCENT (the threshold reader, a shape the parse cannot see) are RECOGNISED")
SS = skilldesc.slot_served
check(SS(Label.DURATION, 3, 3) and not SS(Label.DURATION, 3, 15) and not SS(Label.DURATION, 1, 3),
      "DURATION is served at str3 on a Stance (an episode), not on a Shout, and not at str1")
check(SS(Label.FIRE_DAMAGE, 1, 5) and SS(Label.FIRE_DAMAGE, 1, 19)
      and not SS(Label.FIRE_DAMAGE, 1, 4) and not SS(Label.FIRE_DAMAGE, 2, 5),
      "Fire damage is served at str1 on a Spell (skill_damage, at cast) and on a Preparation "
      "(the arrow bonus), not on a Hex (opens an episode; nothing reads its damage) and not at str2")
check(SS(Label.HEAL, 1, 5) and not SS(Label.HEAL, 2, 5) and not SS(Label.HEAL, 1, 6),
      "HEAL: skill_heal reads scale_means at cast -- str1 on a Spell, never str2, not on an Enchantment")
check(SS(Label.CONDITION_DURATION, 1, 14) and SS(Label.CONDITION_DURATION, 2, 5)
      and not SS(Label.CONDITION_DURATION, 3, 5),
      "a condition duration is read from bonus then scale on any type (skill_condition), never duration")
check(SS(Label.ARMOR_PENETRATION, 2, 14) and not SS(Label.ARMOR_PENETRATION, 1, 14),
      "armour penetration is the BONUS slot (combatmath.BASE_PENETRATION_MEANS) and only that")
check(SS(Label.MOVE_SPEED_UP, 1, 3) and SS(Label.MOVE_SPEED_UP, 2, 6) and not SS(Label.MOVE_SPEED_UP, 1, 15)
      and SS(Label.ATTACK_SPEED_UP, 1, 3) and not SS(Label.ATTACK_SPEED_UP, 2, 3),
      "speeds are read off OPEN EPISODES: movement from either slot, attack speed from scale only")
check(SS(Label.ENERGY, 1, 12) and not SS(Label.ENERGY, 1, 5) and not SS(Label.ENERGY, 2, 12),
      "ENERGY is glyph_energy_amount's: str1 on a Glyph and nowhere else")
check(not SS(Label.LEVEL, 1, 5) and skilldesc.served_reason(Label.LEVEL, 1, 5) == "no consumer"
      and skilldesc.served_reason(Label.HEAL, 2, 5) == "wrong slot"
      and skilldesc.served_reason(Label.HEAL, 1, 6) == "episode type"
      and skilldesc.served_reason(Label.DURATION, 3, 15) == "non-episode type"
      and skilldesc.served_reason(Label.ENERGY, 1, 5) == "not a glyph",
      "served_reason names why a slot is not consumed: no consumer / wrong slot / the type")
check(skilldesc.CONDITION_NAMES == tuple(sorted(effects.CONDITION_BY_NAME)),
      "the condition names are effects.CONDITION_BY_NAME's keys -- the join key")

HA = skilldesc.hand_agrees
check(HA(Label.PLUS_DAMAGE, "", "+ Damage") is True
      and HA(Label.LIGHTNING_DAMAGE, "plus", "+ Damage") is True
      and HA(Label.LIGHTNING_DAMAGE, "", "+ Damage") is False,
      "'+ Damage' accepts +N and +N <element>, not standalone element damage")
check(HA(Label.CONDITION_DURATION, "Bleeding", "Bleeding") is True
      and HA(Label.DURATION, "", "Bleeding") is False
      and HA(Label.DURATION, "", "Resurrect") is None,
      "a condition label needs the condition; 'Resurrect' is not comparable")
slots = [(1, Label.PLUS_DAMAGE, ""), (2, Label.CONDITION_DURATION, "Deep Wound")]
hand = {"scale_means": "+ Damage", "bonus_scale_means": "Deep Wound"}
res = skilldesc.referee_hand_row(slots, hand)
check([r[-1] for r in res] == ["AGREE", "AGREE"], "Dismember's shape agrees on both slots", res)
res = skilldesc.referee_hand_row(slots, hand, shifted())
check([r[-1] for r in res] == ["NO_SLOT", "CONFLICT"],
      "under the known-bad mapping the scale field is str3 (no such slot) and the bonus "
      "field is str1, where the template says +damage, not Deep Wound: read from the "
      "TEMPLATE, so the verdicts are NO_SLOT and CONFLICT", res)
check([r[-1] for r in skilldesc.referee_hand_row([], hand, shifted())] == ["NO_SLOT", "NO_SLOT"]
      and [r[-1] for r in skilldesc.referee_hand_row([], hand)] == ["NO_SLOT", "NO_SLOT"],
      "with no slots at all every hand label is NO_SLOT under either mapping -- the verdict "
      "depends on the slots, never on the mapping alone (the vacuous MAPPING_CONFLICT is gone)")
check(skilldesc.referee_hand_row([(1, Label.MOVE_SPEED_UP, "")], {"scale_means": "Duration"})[0][-1]
      == "CONFLICT", "a hand 'Duration' on a movement-speed slot is a CONFLICT")
check(skilldesc.referee_hand_row([(1, Label.DAMAGE, "")], {"bonus_scale_means": "Crippled"})[0][-1]
      == "NO_SLOT", "a hand label on an index the template does not number is NO_SLOT")

# Rush's SHAPE (duration 8..20 on the bit, a flat 25 the text prints) under a
# sentence of our own -- no fixture here is a template (the first version's
# was, to the character, after normalise(): reviewers D4-R2 / ENG-11).
rush = rec(args=1, d=(8, 20), s=(25, 25))
lit = skilldesc.literal_check(rush, "Lasts %str3% seconds; the stride is 25%% quicker.", {3})
check(lit == [(1, "scale", 25, "LITERAL_MATCH")],
      "a flat 25 printed as text is LITERAL_MATCH; the empty bonus is skipped", lit)
check(skilldesc.literal_check(rush, "Lasts %str3% seconds.", {3}) == [(1, "scale", 25, "LITERAL_MISS")],
      "and a constant the text never states is LITERAL_MISS")

# ---------------------------------------------------------------- section 1b
print("\n== 1b. the label tier's gate, on synthetic rows (SKILLS-LT, DESKWORK-D4 step 4) ==")
LT = skilldesc
check(LT.means_for(Label.FIRE_DAMAGE, "") == "Fire damage"
      and LT.means_for(Label.HOLY_DAMAGE, "plus") == "+ Damage"
      and LT.means_for(Label.CONDITION_DURATION, "Crippled") == "Crippled"
      and LT.means_for(Label.CONDITION_DURATION, "") is None
      and LT.means_for(Label.LEVEL, "") is None and LT.means_for(Label.DURATION, "") is None,
      "means_for: our label -> the consumer's own string; +N holy on an attack is the additive "
      "'+ Damage' (Spear of Lightning's precedent); a condition needs its name; DURATION and an "
      "unserved label have none")
check(all(v in LT.OVERLAY_VOCABULARY for v in LT.MEANS_OF.values())
      and all(c in LT.OVERLAY_VOCABULARY for c in LT.CONDITION_NAMES)
      and not {"seconds", "damage", "foe", "target", "for"} & LT.OVERLAY_VOCABULARY
      and LT.text_leak({"a": {"b": ["Heal", "label"], "c": "for 5 seconds"}}) == ["for 5 seconds"]
      and LT.text_leak({"a": {"b": ["Heal", "label"]}}) == []
      and LT.label_detail_vocabulary() == _content.LABEL_DETAILS_KNOWN,
      "OVERLAY_VOCABULARY holds every means and condition name and no template word; text_leak "
      "names a sentence and passes a clean table; and the tier_detail vocabulary EQUALS "
      "content.LABEL_DETAILS_KNOWN (the fix pass: a new mark lands in both files or this reddens, "
      "and an older tree drops the rows that carry it)")


def srow(sid, tc, slots, flags=()):
    return {"id": sid, "type_code": tc, "flags": list(flags), "tier": "SERVED",
            "slots": [{"index": n, "field": SLOT_FIELD[n], "verdict": v, "lo": lo, "hi": hi,
                       "label": lbl, "detail": det} for n, lbl, det, v, lo, hi in slots]}


def srec(target=5, args=2, s=(10, 40), b=(0, 0), d=(0, 0), tc=5):
    r = rec(args=args, s=s, b=b, d=d, type_code=tc)
    r["target"] = target
    return r


G = LT.build_label_row
AP = "AGREE_PROGRESSION"
fire = srow(1, 5, [(1, Label.FIRE_DAMAGE, "", AP, 10, 40)], ["TARGET_FOE"])
why, det, fields, ver = G(fire, srec(5), set())
check(why is None and fields == {"scale_means": "Fire damage"} and det == ["TARGET_FOE"]
      and ver == [{"slot": 1, "field": "scale", "lo": 10, "hi": 40, "verdict": AP, "label": Label.FIRE_DAMAGE}],
      "a plain fire Spell on a foe ships: scale_means = 'Fire damage', the slot's agreement as "
      "numbers and enums, no text", (why, det, fields, ver))
check(G(fire, srec(5), {1})[0] == LT.EXCL_HAND_ROW, "a hand-row id is EXCLUDED: the tier sits under it")
check(G(fire, srec(5), set(), {1})[0] == LT.EXCL_SELF_CONFLICT,
      "a row whose parse disagrees with itself (one index, two labels) is EXCLUDED")
check(G(fire, srec(0), set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(fire, srec(4), set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(fire, srec(1), set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(fire, srec(16), set())[0] is None,
      "at-cast damage acts on the cast's target, so the target byte must be a foe (5) or the "
      "burst's aim (16): self (0), the unresolved 1 and other-ally (4) are EXCLUDED -- the server "
      "would hit whatever is selected, at any range")
area = srow(2, 5, [(1, Label.FIRE_DAMAGE, "", AP, 7, 112)], ["ALL_FOES", "AREA_ADJACENT", "TARGET_FOE"])
check(LT.DETAIL_AREA_BURST in G(area, srec(16), set())[1]
      and LT.DETAIL_AREA_ONE_TARGET in G(area, srec(5), set())[1]
      and LT.DETAIL_AREA_ONE_TARGET in G(dict(area, id=3, type_code=7), srec(16), set())[1]
      and LT.DETAIL_AREA_BURST not in G(dict(area, id=3, type_code=7), srec(16), set())[1],
      "area wording: a byte-16 Spell's standalone damage is spell_burst's (AREA_BURST); the same "
      "words on a byte-5 Spell or on a Signet reach ONE target and say so (AREA_ONE_TARGET)")
dur = srow(4, 3, [(3, Label.DURATION, "", AP, 8, 20)])
check(G(dur, srec(0, args=1, d=(8, 20), tc=3), set())[0] == LT.EXCL_DURATION_ONLY,
      "a duration-only Stance has no field to write -- resolve_duration reads the skills table "
      "-- so it is EXCLUDED rather than emitted empty (an empty row would grade 'modelled')")
cond_ep = srow(5, 19, [(2, Label.CONDITION_DURATION, "Poison", AP, 3, 15)])
check(G(cond_ep, srec(0, args=4, b=(3, 15), tc=19), set())[0] == LT.EXCL_CONDITION_ON_EPISODE
      and G(dict(cond_ep, type_code=6), srec(0, args=4, b=(3, 15), tc=6), set())[0] == LT.EXCL_CONDITION_ON_EPISODE,
      "a condition on a Preparation or an Enchantment is what the episode does LATER (poisoned "
      "arrows, bleeding daggers); skill_condition would inflict it at the cast: EXCLUDED -- "
      "A LABEL DOES NOT SAY WHEN")
cond = srow(6, 5, [(1, Label.CONDITION_DURATION, "Poison", AP, 5, 20)], ["TARGET_FOE"])
why, det, fields, ver = G(cond, srec(5), set())
check(why is None and fields == {"scale_means": "Poison"} and ver[0]["detail"] == "Poison",
      "a plain Poison at str1 on a foe Spell ships as scale_means = 'Poison' -- skill_condition's "
      "second slot -- with the condition name in the record", (why, fields, ver))
flat = srow(7, 5, [(1, Label.EARTH_DAMAGE, "", AP, 10, 40),
                   (2, Label.CONDITION_DURATION, "Blind", "AGREE_FLAT", 10, 10)], ["TARGET_FOE"])
why, det, fields, _v = G(flat, srec(5, args=2, b=(10, 10)), set())
check(why is None and fields == {"scale_means": "Earth damage", "bonus_scale_means": "Blind"}
      and LT.DETAIL_CONDITION_FLAT_CONSTANT in det and LT.DETAIL_CONDITION_BIT_CLEAR not in det,
      "SKILLS-LV: a condition on a BIT-CLEAR slot with EQUAL endpoints ships labelled and marked "
      "CONDITION_FLAT_CONSTANT -- skill_condition reads the flat constant the client prints (167's "
      "Blind 10/10; until 2026-09-25 CONDITION_BIT_CLEAR_REFUSED, the Blind landing nothing)",
      (det, fields))
indet = srow(8, 10, [(2, Label.CONDITION_DURATION, "Deep Wound", "INDETERMINATE", 5, 20)], ["TARGET_FOE"])
det_i = G(indet, srec(5, args=2, b=(5, 20), tc=10), set())[1]
check(LT.DETAIL_INDETERMINATE in det_i and LT.DETAIL_CONDITION_BIT_CLEAR in det_i
      and LT.DETAIL_CONDITION_FLAT_CONSTANT not in det_i,
      "an INDETERMINATE slot ships MARKED (54.3's contest; the consumer still refuses the bit-clear "
      "DIFFERING pair -- CONDITION_BIT_CLEAR_REFUSED stays 1033's, never the flat reader's)")
two = srow(12, 15, [(2, Label.CONDITION_DURATION, "Bleeding", AP, 5, 15),
                    (1, Label.CONDITION_DURATION, "Crippled", AP, 5, 15)], ["TARGET_FOE"])
check(LT.DETAIL_SECOND_CONDITION in G(two, srec(5, args=6, s=(5, 15), b=(5, 15), tc=15), set())[1],
      "two conditions on one row: skill_condition returns the first, the second is MARKED dropped")
pet = srow(9, 20, [(1, Label.PLUS_DAMAGE, "", AP, 5, 20)])
check(G(pet, srec(0, tc=20), set())[0] == LT.EXCL_PET_ATTACK, "a pet attack is EXCLUDED: no pet is modelled")
heal = srow(10, 5, [(1, Label.HEAL, "", AP, 30, 240)])
check(G(heal, srec(1), set())[0] == LT.EXCL_RECIPIENT_NOT_AN_ALLY
      and G(heal, srec(5), set())[0] == LT.EXCL_RECIPIENT_NOT_AN_ALLY
      and G(heal, srec(3), set())[0] is None and G(heal, srec(0), set())[0] is None
      and G(heal, srec(4), set())[2] == {"scale_means": "Heal"},
      "a heal needs a recipient cast_recipient places on self / ally / other ally (0, 3, 4): "
      "byte 1 or 5 hands it to the SELECTED agent, a foe included -- EXCLUDED")
prep = srow(11, 19, [(3, Label.DURATION, "", AP, 1, 12), (1, Label.PLUS_DAMAGE, "", AP, 1, 8)],
            ["ALL_FOES", "AREA_ADJACENT"])
why, det, fields, ver = G(prep, srec(0, args=3, s=(1, 8), d=(1, 12), tc=19), set())
check(why is None and fields == {"scale_means": "+ Damage"} and LT.DETAIL_AREA_ONE_TARGET in det
      and [v["slot"] for v in ver] == [3, 1],
      "a Preparation's +damage ships: swing_preparation_bonus is its consumer and the target byte "
      "is the caster's own; its adjacency splash is marked under-applied; the duration slot is "
      "recorded, not labelled", (why, det, fields, ver))
# ---- the FIX PASS's rules (2026-09-23, reviewers LT-R1..R10 / ENG-2), each with its arm
pct = srow(13, 5, [(1, Label.HEAL, "", AP, 100, 136)], ["TARGET_ALLY"])
pct["slots"][0]["percent"] = True
spd = srow(14, 3, [(1, Label.MOVE_SPEED_UP, "", AP, 10, 33)])
spd["slots"][0]["percent"] = True
check(G(pct, srec(4), set())[0] == LT.EXCL_PERCENT_SLOT and G(heal, srec(4), set())[0] is None
      and G(spd, srec(0, tc=3), set())[0] is None,
      "a slot printed as a PERCENT under a non-percent label is EXCLUDED (292: 'N% of the amount "
      "you lost' parsed HEAL would heal N Health and charge no sacrifice); the same heal without "
      "the % ships, and a percent under a percent label (movement speed) is what the consumer reads")
chain = srow(15, 5, [(1, Label.CONDITION_DURATION, "Poison", AP, 5, 20)], ["TARGET_FOE"])
r_chain = srec(5)
r_chain["combo_req"] = 2
why_c, det_c, _f, _v = G(chain, r_chain, set())
check(why_c is None and LT.DETAIL_CHAIN_GATED in det_c
      and LT.DETAIL_CHAIN_GATED not in G(dict(chain, type_code=14), dict(r_chain, type_code=14), set())[1]
      and LT.DETAIL_CHAIN_GATED not in G(chain, srec(5), set())[1],
      "SKILLS-LU: combo_req on a NON-attack type SHIPS marked CHAIN_GATED -- the player's E5 judges "
      "it now (784 973 1033; until 2026-09-23 the gate excluded them as CHAIN_REQUIREMENT); the "
      "same requirement on an attack carries no mark (the attack gate is DAGGERS-B5's), nor does a "
      "row with combo_req 0", (why_c, det_c))
step = srow(16, 10, [(1, Label.CONDITION_DURATION, "Crippled", AP, 5, 20)], ["TARGET_FOE"])
r_step = srec(5, tc=10)
r_step["combo"] = 2
step_dmg = srow(16, 10, [(1, Label.EARTH_DAMAGE, "", AP, 5, 20)], ["TARGET_FOE"])
check(LT.DETAIL_CHAIN_STEP_ADVANCES in G(step, r_step, set())[1]
      and LT.DETAIL_CHAIN_STEP_NOT_ADVANCED not in G(step, r_step, set())[1]
      and LT.DETAIL_CHAIN_STEP_NOT_ADVANCED in G(step_dmg, r_step, set())[1]
      and LT.DETAIL_CHAIN_STEP_ADVANCES not in G(step_dmg, r_step, set())[1],
      "'counts as an off-hand attack' on a non-attack WITH a condition ships marked CHAIN_STEP_ADVANCES "
      "(974: the chain moves as the condition lands, SKILLS-LU); with damage alone it is still "
      "CHAIN_STEP_NOT_ADVANCED -- the advance rides the condition's landing")
# SKILLS-LU (A): the caster-centred area -- byte 0, a Spell, a radius, no projectile, foe-area words
c_area = srow(30, 5, [(1, Label.FIRE_DAMAGE, "", AP, 30, 135)], ["ALL_FOES", "AREA_ADJACENT"])
r_c = srec(0)
r_c["aoe_range"] = 156.0
why_a, det_a, f_a, _v = G(c_area, r_c, set())
c_cond = srow(31, 5, [(1, Label.CONDITION_DURATION, "Poison", AP, 5, 15)], ["ALL_FOES", "AREA_ADJACENT"])
r_cd = srec(0, args=3, s=(5, 15), d=(10, 10))
r_cd["aoe_range"] = 156.0
why_b, det_b, f_b, _v = G(c_cond, r_cd, set())
r_noradius = dict(r_c, aoe_range=0.0)
r_proj = dict(r_c, projectile=199)
c_nowords = srow(32, 5, [(1, Label.FIRE_DAMAGE, "", AP, 30, 135)], [])
c_signet = srow(33, 7, [(1, Label.FIRE_DAMAGE, "", AP, 30, 135)], ["ALL_FOES", "AREA_ADJACENT"])
check(why_a is None and f_a == {"scale_means": "Fire damage"} and LT.DETAIL_AREA_CASTER in det_a
      and LT.DETAIL_AREA_ONE_TARGET not in det_a and LT.DETAIL_AREA_BURST not in det_a
      and why_b is None and f_b == {"scale_means": "Poison"} and LT.DETAIL_AREA_CASTER in det_b
      and LT.DETAIL_DURATION_UNMODELLED in det_b,
      "SKILLS-LU: a byte-0 Spell with a radius and 'all adjacent foes' SHIPS marked AREA_CASTER -- "
      "authsrv.caster_area bursts from the caster (183's fire, 840's Poison; 840's flat 10 s is "
      "marked DURATION_UNMODELLED beside it); until 2026-09-23 both were RECIPIENT_NOT_A_FOE",
      (why_a, det_a, why_b, det_b))
check(G(c_area, r_noradius, set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(c_area, r_proj, set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(c_nowords, r_c, set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(c_signet, dict(r_c, type_code=7), set())[0] == LT.EXCL_RECIPIENT_NOT_A_FOE
      and G(dict(c_area, flags=["ALL_FOES", "AREA_ADJACENT", "UNMODELLED_CLASS"]), r_c, set())[0]
      == LT.EXCL_UNMODELLED_CLASS,
      "KNOWN-BAD ARMS: the same byte-0 row with NO radius (1364's self Bleeding), with a projectile "
      "of its own, with no area words, or on a Signet stays RECIPIENT_NOT_A_FOE -- the caster arm "
      "is a Spell with a radius and foe-area words, nothing looser; a corpse-centred one (97) falls "
      "to UNMODELLED_CLASS")
# SKILLS-LU (B): the party heal -- byte 0, a Spell, a radius, party words AND a read INCLUDES_CASTER
# template whose sha256[:16] matches (CLASS_HEAL_READINGS); the synthetic row borrows 287's reading
p_heal = srow(287, 5, [(1, Label.HEAL, "", AP, 30, 75)], ["ALL_ALLIES"])
p_heal["template_sha16"] = LT.CLASS_HEAL_READINGS[287][1]
r_p = srec(0, s=(30, 75))
r_p["aoe_range"] = 5000.0
why_p, det_p, f_p, _v = G(p_heal, r_p, set())
p_wrongsha = dict(p_heal, template_sha16="0" * 16)
p_unread = dict(p_heal, id=289)
p_cond = dict(p_heal, id=943, template_sha16=LT.CLASS_HEAL_READINGS[943][1])
p_excl = dict(p_heal, id=1262, template_sha16=LT.CLASS_HEAL_READINGS[1262][1], flags=["AREA_ADJACENT"])
check(why_p is None and f_p == {"scale_means": "Heal"} and LT.DETAIL_HEAL_PARTY in det_p
      and LT.DETAIL_AREA_ONE_TARGET not in det_p,
      "SKILLS-LU: a byte-0 party heal whose template a person read as INCLUDES_CASTER (287, the "
      "digest matching) SHIPS marked HEAL_PARTY -- authsrv.party_heal_radius heals the caster and "
      "its allies within the record's radius", (why_p, det_p))
check(G(p_wrongsha, r_p, set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS
      and G(p_unread, r_p, set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS
      and G(p_cond, r_p, set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS
      and G(p_excl, dict(r_p, aoe_range=156.0), set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS
      and G(p_heal, dict(r_p, aoe_range=0.0), set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS,
      "KNOWN-BAD ARMS: the same row with a DIFFERENT template digest (the text changed: the reading "
      "is void), an id nobody read, 943's CONDITIONED reading, 1262's EXCLUDES_CASTER reading, or no "
      "radius each stay HEAL_RECIPIENT_CLASS -- Refuse to guess, per row")
check(LT.template_sha16("abc") == LT.template_sha16("abc") and LT.template_sha16("abc") != LT.template_sha16("abd")
      and len(LT.template_sha16("")) == 16 and LT.template_sha16(None) == LT.template_sha16("")
      and all(len(v[1]) == 16 and v[0] in (LT.CLASS_HEAL_INCLUDES_CASTER, LT.CLASS_HEAL_EXCLUDES_CASTER,
                                            LT.CLASS_HEAL_CONDITIONED) for v in LT.CLASS_HEAL_READINGS.values())
      and sorted(LT.CLASS_HEAL_READINGS) == [287, 943, 1262, 2221],
      "template_sha16 is a 16-hex measurement of one template, sensitive to one character; the "
      "readings register holds the four class heals of 55.2, each an enum and a digest")
uncls = srow(17, 5, [(1, Label.HEAL, "", AP, 60, 92)], ["UNMODELLED_CLASS"])
check(G(uncls, srec(0), set())[0] == LT.EXCL_UNMODELLED_CLASS,
      "a recipient class or prerequisite the server has no object for is EXCLUDED: the spirits "
      "2051 and 2100 heal, 96's corpse, 106's fleshiness")
cls = srow(18, 5, [(1, Label.HEAL, "", AP, 30, 150)], ["AREA_ADJACENT"])
party = srow(19, 5, [(1, Label.HEAL, "", AP, 30, 150)], ["ALL_ALLIES"])
check(G(cls, srec(0), set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS
      and G(party, srec(0), set())[0] == LT.EXCL_HEAL_RECIPIENT_CLASS
      and G(heal, srec(0), set())[0] is None
      and G(party, srec(3), set())[0] is None and LT.DETAIL_AREA_ONE_TARGET in G(party, srec(3), set())[1],
      "a SELF-targeted heal on a CLASS of recipients is EXCLUDED unless a person read its template "
      "(1262 excludes the caster, 943 heals only the members relieved of Burning; an UNREAD row "
      "falls to the same rule -- the parse cannot tell them apart); a plain self heal ships, and a "
      "party heal aimed at an ally (byte 3) ships marked ONE_TARGET")
r_dur = srec(16, d=(9, 9))
r_proj = srec(16)
r_proj["projectile"] = 199
check(LT.DETAIL_AREA_ONE_TARGET in G(area, r_dur, set())[1] and LT.DETAIL_AREA_BURST not in G(area, r_dur, set())[1]
      and LT.DETAIL_DURATION_UNMODELLED in G(area, r_dur, set())[1]
      and LT.DETAIL_AREA_ONE_TARGET in G(area, r_proj, set())[1] and LT.DETAIL_AREA_BURST not in G(area, r_proj, set())[1],
      "spell_burst's WHOLE predicate: a byte-16 Spell with a duration is an area over time the "
      "server delivers once to one target (192, 197: ONE_TARGET + DURATION_UNMODELLED), and one "
      "with its own projectile flies instead of bursting")
cl = srow(20, 5, [(1, Label.FIRE_DAMAGE, "", AP, 10, 40)],
          ["TARGET_FOE", "CLAUSE_KNOCKDOWN", "CLAUSE_INTERRUPT", "LITERAL_PERCENT"])
cl["conditions_named"] = ["Cracked Armor"]
det = G(cl, srec(5), set())[1]
check({"CLAUSE_KNOCKDOWN", "CLAUSE_INTERRUPT", LT.DETAIL_LITERAL_DROPPED, LT.DETAIL_CONDITION_UNNUMBERED} <= set(det)
      and all(d in LT.DETAILS for d in det if d not in ("TARGET_FOE",)),
      "the clauses a label DROPS are named in tier_detail, every token from DETAILS: a knock-down, "
      "an interrupt, a literal constant (25% armor penetration), a condition the text names and "
      "no slot numbers (228's Cracked Armor)", det)
mv = srow(21, 4, [(1, Label.ATTACK_SPEED_DOWN, "", AP, 10, 33)], ["TARGET_FOE", "SPEED_MOVE", "CLAUSE_CAST_SPEED"])
mv2 = srow(22, 4, [(1, Label.MOVE_SPEED_DOWN, "", AP, 10, 33)], ["TARGET_FOE", "SPEED_MOVE"])
check(LT.DETAIL_CLAUSE_MOVE_SPEED in G(mv, srec(5, tc=4), set())[1]
      and "CLAUSE_CAST_SPEED" in G(mv, srec(5, tc=4), set())[1]
      and LT.DETAIL_CLAUSE_MOVE_SPEED not in G(mv2, srec(5, tc=4), set())[1],
      "a move-speed clause with no MOVE_SPEED label is a dropped clause (1996 slows movement, "
      "attacks and casting under ONE slot; only the attack speed is read); a labelled snare is not")
rf = LT.row_flags
check("CLAUSE_KNOCKDOWN" in rf("the foe is knocked down") and "CLAUSE_SHADOW_STEP" in rf("shadow step to the foe")
      and "CLAUSE_INTERRUPT" in rf("struck foes are interrupted")
      and "CLAUSE_INTERRUPT" not in rf("this spell is easily interrupted")
      and "UNMODELLED_CLASS" in rf("all spirits you control") and "UNMODELLED_CLASS" not in rf("all non-spirit foes")
      and "UNMODELLED_CLASS" in rf("exploit nearest corpse") and "UNMODELLED_CLASS" in rf("target fleshy foe")
      and "AREA_NEAR" in rf("up to two other foes near your target") and "AREA_NEAR" in LT.AREA_FLAGS
      and "CLAUSE_RANGE" in rf("half the normal range")
      and "CLAUSE_REMOVAL" in rf("remove one condition and one hex")
      and "CLAUSE_ALSO_CASTER" in rf("you and that ally are healed")
      and "CLAUSE_DOUBLE_DAMAGE" in rf("you take double damage") and "CLAUSE_DISABLE" in rf("your skills are disabled")
      and "CLAUSE_CAST_SPEED" in rf("casts spells 33% slower") and "SPEED_MOVE" in rf("moves, attacks, and casts 25% slower")
      and "CLAUSE_REMOVAL" in rf("the allies are relieved of bleeding") and "CLAUSE_REVEAL" in rf("any hidden objects show up")
      and "CLAUSE_REVEAL" in rf("secret doors are revealed")
      and "CLAUSE_ALSO_CASTER" in rf("you and all nearby foes are dazed") and "CLAUSE_REVEAL" in LT.DETAILS
      and not rf("target foe is struck for 30 fire damage") & (LT.CLAUSE_FLAGS | {"UNMODELLED_CLASS", "AREA_NEAR", "SPEED_MOVE"})
      and not (LT.CLAUSE_FLAGS | {"UNMODELLED_CLASS", "AREA_NEAR", "SPEED_MOVE"}) & LT.COMPOUND_FLAGS,
      "the fix pass's flags on OUR OWN phrases: each raised where its wording is, quiet on 'easily "
      "interrupted', 'non-spirit' and a plain sentence -- and none of them is a COMPOUND flag, so "
      "the owner's 131 stay 131")
check(LT.template_digest({1: "a", 2: "b"}) == LT.template_digest({2: "b", 1: "a"})
      and LT.template_digest({1: "a", 2: "b"}) != LT.template_digest({1: "a", 2: "c"})
      and len(LT.template_digest({})) == 64,
      "template_digest: order-free over ids, sensitive to one character, a sha256 hex")
rep_fake = {"rows": {1: fire, 2: dict(fire, id=2, flags=["IF", "TARGET_FOE"]),
                     3: dict(dur, tier="RECOGNISED"), 4: dict(fire, id=4, flags=["WHILE"]),
                     5: pct, 6: uncls, 7: dict(fire, id=7)},
            "self_conflicts": []}
check(LT.plain_served(rep_fake) == [1, 5, 6, 7] and LT.conditional_served(rep_fake) == [2, 4],
      "plain = SERVED with none of the six flags (the percent, unmodelled-class and chain rows are "
      "PLAIN -- the gate, not the definition, is what refuses them); conditional = SERVED with one; "
      "RECOGNISED is neither")
rows = {1: {"fields": {"scale_means": "Fire damage"}, "type_code": 5, "tier": "label",
            "tier_detail": ["TARGET_FOE"], "verified": [{"slot": 1, "label": Label.FIRE_DAMAGE}]}}
check(LT.check_label_rows(rows, rep_fake, set()) == [], "a clean row set passes its own checker")
bad = dict(rows)
bad[2] = dict(rows[1])
bad[4] = dict(rows[1], fields={"scale_means": "Fire damage to all nearby foes"})
faults = LT.check_label_rows(bad, rep_fake, {1})
check(any("conditional wording IF" in x for x in faults) and any("WHILE" in x for x in faults)
      and any("hand row" in x for x in faults) and any("vocabulary" in x for x in faults)
      and len(faults) == 4,
      "KNOWN-BAD ARM: a conditional row forced in (IF; WHILE), a hand-row id and a means outside "
      "the vocabulary are each NAMED by the checker", faults)
bad2 = {5: dict(rows[1], fields={"scale_means": "Heal"}), 6: dict(rows[1]), 7: dict(rows[1])}
faults2 = LT.check_label_rows(bad2, rep_fake, set(), records={7: {"combo_req": 2}})
check(len(faults2) == 3 and any("percent slot str1" in x for x in faults2)
      and any("recipient class" in x for x in faults2) and any("chain requirement 2" in x for x in faults2)
      and LT.check_label_rows({7: dict(rows[1])}, rep_fake, set(), records={7: {"combo_req": 2, "type_code": 14}}) != []
      and LT.check_label_rows({7: dict(rows[1])}, rep_fake, set(), records={7: {"combo_req": 0}}) == [],
      "KNOWN-BAD ARM (the fix pass): a percent slot under HEAL, an unmodelled recipient class and a "
      "chain requirement on a non-attack, each forced in, are each NAMED by the checker; the same "
      "row with combo_req 0 passes", faults2)
import tempfile   # noqa: E402
import tomllib    # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "x.toml")
    LT.emit_labels(rows, [(9, LT.EXCL_PET_ATTACK)], 38797, "exe", p, plain=[1, 9],
                   dat="the.dat", digest="ab" * 32)
    with open(p, "rb") as fh:
        table = tomllib.load(fh)
    text = open(p, encoding="utf-8").read()
    check(table["skill_effect"]["1"]["tier"] == "label"
          and table["skill_effect"]["1"]["scale_means"] == "Fire damage"
          and table["skill_effect"]["1"]["provenance"] == {
              "source": "client-table", "extractor": "toolkit/clientscan/skilldesc.py",
              "build": 38797, "verified": [{"slot": 1, "label": Label.FIRE_DAMAGE}]}
          and LT.text_leak(table) == [] and "# excluded PET_ATTACK (1): 9" in text
          and "# rows: 1 label-tier" in text
          and "# dat: the.dat" in text and ("# templates_sha256: " + "ab" * 32) in text
          and not os.path.exists(p + ".tmp"),
          "emit_labels writes a TOML tomllib reads back: the means, tier, client-table provenance "
          "with the build, the slot record; no text; the exclusions, the dat and the templates' "
          "sha256 in the header; the temp file it renamed into place is gone", table)
    try:
        LT.emit_labels({1: dict(rows[1], fields={"scale_means": "Fire\ndamage"})}, [], 38797, "exe", p)
        raised = False
    except ValueError:
        raised = True
    check(raised, "the writer refuses a value that is not a plain token (a newline inside a string)")

# ---- SKILLS-LV (2026-09-25, skills 60): the condition rider on episodes, the
# knock-down clause as a field, the flat-constant condition slot -- each rule
# with its known-bad arm, on our own sentences and synthetic rows
KR = LT.knockdown_kind
check(KR("target foe is knocked down and takes 5 damage.") == LT.KD_FOE
      and KR("all nearby foes are knocked down.") == LT.KD_FOE
      and KR("you are knocked down after the blow.") == LT.KD_SELF
      and KR("this strike knocks down attacking foes.") == LT.KD_QUALIFIED
      and KR("for 8 seconds you cannot be knocked down.") == LT.KD_NEGATED
      and KR("a plain sentence with no fall in it.") is None,
      "knockdown_kind on OUR OWN phrases: the foe(s) the row lands on, the caster's own fall, a "
      "qualified class of foes ('attacking foes', 3425's shape), a negation, none")
CR = LT.condition_rider
# the fix pass (skills 60.8 #4): INVENTED sentences that trip the same regexes -- never a
# template's clause (the 59.7 #9 rule: fixtures are our own words)
check(CR("creatures hit by your physical attacks are dazed for  n  seconds.") == (LT.RIDER_ON_HIT, "physical")
      and CR("that ally's melee attacks cripple whatever they land on for  n  seconds.") == (LT.RIDER_ON_HIT, "melee")
      and CR("your dagger attacks also set foes on fire for  n  seconds.") == (LT.RIDER_ON_HIT, "dagger")
      and CR("enemies struck by their attacks start burning for  n  seconds.") == (LT.RIDER_ON_HIT, LT.RIDER_WEAPON_ANY)
      and CR("whenever that ally is hit, nearby foes are dazed for  n  seconds.") == (LT.RIDER_ON_STRUCK, None)
      and CR("a foe that strikes you is set ablaze for  n  seconds.") == (LT.RIDER_ON_STRUCK, None)
      and CR("every nearby foe is crippled for  n  seconds.") == (None, None)
      and CR("target creature is hit for  n  chaos damage and becomes dazed for  n  seconds.") == (None, None),
      "condition_rider on OUR OWN sentences: an on-hit rider with its weapon class (physical, melee, "
      "dagger; ANY when unqualified), an on-struck rider ('whenever ... is hit', 'a foe that "
      "strikes'), and none for a condition in its own sentence or for a damage sentence with 'hit' "
      "in it (1033's shape is not a rider)")
check(LT.sentence_governed("for 12 seconds, your arrows cause burning for  n  seconds.", set())
      and LT.sentence_governed("for  n  seconds, your blows leave a mark.", {Label.DURATION})
      and not LT.sentence_governed("every nearby foe is crippled for  n  seconds.", {Label.CONDITION_DURATION})
      and LT.slot_sentences(LT.normalise("A first %str1% one. For %str3% seconds, a second %str2% one.")) == {
          0: (0, "a first  n  one.", (1,)), 1: (1, "for  n  seconds, a second  n  one.", (3, 2)),
          2: (1, "for  n  seconds, a second  n  one.", (3, 2))},
      "a sentence is GOVERNED by the episode when it opens with a literal 'for N seconds' (435's flat "
      "24) or holds a DURATION slot; slot_sentences puts each occurrence in its own sentence beside "
      "its neighbours")
check("CLAUSE_UNBLOCKABLE" in rf("for 10 seconds your strikes cannot be blocked")
      and "CLAUSE_UNBLOCKABLE" in LT.DETAILS and "CLAUSE_UNBLOCKABLE" not in LT.COMPOUND_FLAGS
      and {LT.DETAIL_CONDITION_RIDER_ON_HIT, LT.DETAIL_KNOCKDOWN_APPLIED, LT.DETAIL_CONDITION_FLAT_CONSTANT}
      <= _content.LABEL_DETAILS_KNOWN
      and {LT.RIDER_ON_HIT} | LT.RIDER_WEAPON_READERS <= LT.OVERLAY_VOCABULARY,
      "row_flags raises CLAUSE_UNBLOCKABLE on 'cannot be blocked' (1041's second sentence) -- a "
      "dropped clause, not a compound flag; the three new marks are in content's known set and the "
      "rider tokens in the overlay vocabulary")

# ---- PLAIN DAMAGE (2026-11-28; skills 54.4's first proposal): the untyped "N damage" at
# str1, behind a switch that is OFF. The server has read this row shape since 2026-09-28
# (authsrv SCALE_MEANS_DAMAGE's "Armor-ignoring damage"; CHAN55 routes it on a non-attack);
# what was missing is the tier's knowing a DAMAGE slot is served. OFF comes first, because
# off is what every corpus number section 2 pins was measured under, and this section was
# written on a machine that cannot re-measure one of them.
untyped = srow(60, 5, [(1, Label.DAMAGE, "", AP, 10, 85)], ["TARGET_FOE"])
try:
    G(untyped, srec(5, s=(10, 85)), set())
    off_raised = ""
except ValueError as exc:
    off_raised = str(exc)
check(skilldesc.PLAIN_DAMAGE is False
      and skilldesc.served_reason(Label.DAMAGE, 1, 5) == "no consumer" and not SS(Label.DAMAGE, 1, 5)
      and LT.means_for(Label.DAMAGE, "") is None
      and LT.damage_labels() is LT.DAMAGE_LABELS and LT.standalone_damage() is LT.STANDALONE_DAMAGE
      and Label.DAMAGE in skilldesc.RECOGNISED and Label.DAMAGE not in skilldesc.CONSUMERS
      and Label.DAMAGE not in LT.MEANS_OF and Label.DAMAGE not in LT.DAMAGE_LABELS,
      "PLAIN_DAMAGE is OFF by default, and off is the module as it was: an untyped DAMAGE slot has "
      "'no consumer' (the key section 2's blocking census pins), no means, and the two label sets "
      "every earlier row was cut by are the SAME objects -- the tables themselves were not touched")
check("no means" in off_raised and "DAMAGE" in off_raised,
      "and with it off a row FORCED to SERVED with an untyped slot is refused out loud, not "
      "emitted empty", off_raised)
with LT.plain_damage():
    on_reasons = {tc: skilldesc.served_reason(Label.DAMAGE, 1, tc)
                  for tc in (5, 7, 10, 15, 3, 4, 6, 12, 19, 14, 20)}
    on_slots = (skilldesc.served_reason(Label.DAMAGE, 2, 5), skilldesc.served_reason(Label.DAMAGE, 3, 5))
    on_fire = (SS(Label.FIRE_DAMAGE, 1, 5), SS(Label.FIRE_DAMAGE, 1, 4), SS(Label.FIRE_DAMAGE, 1, 14))
    on_row = G(untyped, srec(5, s=(10, 85)), set())
    on_gates = (G(untyped, srec(0), set())[0], G(untyped, srec(4), set())[0], G(untyped, srec(5), {60})[0])
    area_u = srow(61, 5, [(1, Label.DAMAGE, "", AP, 15, 75)], ["ALL_FOES", "AREA_ADJACENT", "TARGET_FOE"])
    on_area = (G(area_u, srec(16), set())[1], G(area_u, srec(5), set())[1],
               G(dict(area_u, type_code=7), srec(16, tc=7), set())[1])
    wave = srow(63, 5, [(1, Label.DAMAGE, "", AP, 10, 70)], ["ALL_FOES", "AREA_ADJACENT"])
    wave_rec = dict(srec(0, s=(10, 70)), aoe_range=156.0)
    on_wave = G(wave, wave_rec, set())
    touch = srow(62, 10, [(1, Label.DAMAGE, "", AP, 10, 85),
                          (2, Label.CONDITION_DURATION, "Crippled", AP, 1, 8)], ["TOUCH", "TARGET_FOE"])
    on_touch = G(touch, srec(5, args=6, s=(10, 85), b=(1, 8), tc=10), set())
    rows_u = {60: {"fields": dict(on_row[2]), "type_code": 5, "tier": "label",
                   "tier_detail": on_row[1], "verified": on_row[3]}}
    rep_u = {"rows": {60: untyped}, "self_conflicts": []}
    on_checked = LT.check_label_rows(rows_u, rep_u, set(), {60: srec(5, s=(10, 85))})
    on_self = LT.check_label_rows(rows_u, rep_u, set(), {60: srec(0, s=(10, 85))})
    with tempfile.TemporaryDirectory() as tmp:
        p_u = os.path.join(tmp, "u.toml")
        LT.emit_labels(rows_u, [], 38797, "exe", p_u, plain=[60])
        with open(p_u, "rb") as fh:
            table_u = tomllib.load(fh)
        head_u = [l for l in open(p_u, encoding="utf-8").read().splitlines() if "plain damage" in l]
check(on_reasons == {5: None, 7: None, 10: None, 15: None,
                     3: "episode type", 4: "episode type", 6: "episode type", 12: "episode type",
                     19: "episode type", 14: "attack type", 20: "attack type"}
      and on_slots == ("wrong slot", "wrong slot"),
      "ON: an untyped DAMAGE is served at str1 on a Spell, a Signet, a Skill and a Shout -- where "
      "skill_damage reads scale_means at the cast -- and nowhere else: not on a type that opens an "
      "episode (a Hex's damage is what the hex does LATER), not on an ATTACK or a pet attack (there "
      "the server REPLACES the weapon's roll with the amount, one skill's observed reading), and "
      "not at str2 or str3", (on_reasons, on_slots))
check(on_fire == (True, False, True),
      "CONTROL: the switch moves nothing else -- Fire damage is served on a Spell, not on a Hex, "
      "and on an attack exactly as before", on_fire)
check(on_row == (None, ["TARGET_FOE"], {"scale_means": LT.PLAIN_DAMAGE_MEANS},
                 [{"slot": 1, "field": "scale", "lo": 10, "hi": 85, "verdict": AP, "label": Label.DAMAGE}])
      and LT.PLAIN_DAMAGE_MEANS == "Armor-ignoring damage",
      "ON: a plain untyped Spell on a foe ships as scale_means = 'Armor-ignoring damage' -- the "
      "server's own key for a skill's armour-ignoring amount -- with the slot's agreement as numbers "
      "and enums, no text", on_row)
check(on_gates == (LT.EXCL_RECIPIENT_NOT_A_FOE, LT.EXCL_RECIPIENT_NOT_A_FOE, LT.EXCL_HAND_ROW),
      "and it passes through the gates every damage label passes through: a self (0) or other-ally "
      "(4) target byte is EXCLUDED, and a hand row keeps its id", on_gates)
check(LT.DETAIL_AREA_BURST in on_area[0] and LT.DETAIL_AREA_ONE_TARGET in on_area[1]
      and LT.DETAIL_AREA_ONE_TARGET in on_area[2] and LT.DETAIL_AREA_BURST not in on_area[2]
      and on_wave[0] is None and LT.DETAIL_AREA_CASTER in on_wave[1]
      and on_wave[2] == {"scale_means": LT.PLAIN_DAMAGE_MEANS},
      "untyped damage is a skill's OWN amount, so the area arms read it as they read fire: a "
      "byte-16 Spell is spell_burst's (AREA_BURST), the same words on a byte-5 Spell or a Signet "
      "reach ONE target and say so, and a byte-0 Spell with a radius bursts from the caster "
      "(AREA_CASTER)", (on_area, on_wave[:3]))
check(on_touch[0] is None
      and on_touch[2] == {"scale_means": LT.PLAIN_DAMAGE_MEANS, "bonus_scale_means": "Crippled"},
      "a touch Skill numbering untyped damage at str1 and a Crippled at str2 ships both fields -- "
      "the row that was RECOGNISED for its damage slot alone", on_touch[:3])
check(on_checked == [] and len(on_self) == 1 and "byte-0 damage" in on_self[0],
      "the row passes its own checker, and the KNOWN-BAD ARM is named: the same row over a "
      "self-targeted record is a byte-0 damage outside the caster-centred area", (on_checked, on_self))
check(table_u["skill_effect"]["60"]["scale_means"] == LT.PLAIN_DAMAGE_MEANS
      and table_u["skill_effect"]["60"]["tier"] == "label" and LT.text_leak(table_u) == []
      and len(head_u) == 1 and "ON" in head_u[0] and " 1 row(s)" in head_u[0]
      and len(LT.PLAIN_DAMAGE_MEANS) <= skilldesc.OVERLAY_MAX_STRING,
      "emitted with the switch on, the overlay reads back typed with no string outside the "
      "vocabulary, and its HEADER says which arm wrote it and how many rows are the arm's", head_u)
with tempfile.TemporaryDirectory() as tmp:
    p_off = os.path.join(tmp, "off.toml")
    LT.emit_labels(rows, [], 38797, "exe", p_off, plain=[1])
    head_off = [l for l in open(p_off, encoding="utf-8").read().splitlines() if "plain damage" in l]
import contextlib   # noqa: E402
import io           # noqa: E402
_err = io.StringIO()
with contextlib.redirect_stderr(_err):
    rc_trial = skilldesc.main(["--plain-damage", "--emit-labels"])
check(rc_trial == 2 and "PATH of its own" in _err.getvalue() and skilldesc.PLAIN_DAMAGE is False,
      "the command line REFUSES --plain-damage --emit-labels with no path, before it opens the "
      "corpus: the default path is the overlay the server loads and the suite pins, and a trial "
      "arm must not be written over it -- and main() puts the switch back on its way out",
      (rc_trial, _err.getvalue()[:80]))
check(skilldesc.PLAIN_DAMAGE is False and head_off == []
      and skilldesc.served_reason(Label.DAMAGE, 1, 5) == "no consumer",
      "and the block puts the switch back: off again afterwards, a default emit's header says "
      "nothing of it, and the slot is 'no consumer' once more", (skilldesc.PLAIN_DAMAGE, head_off))


def rslot(n, cond, v, lo, hi, rider, cls, governed=True):
    return {"index": n, "field": SLOT_FIELD[n], "verdict": v, "lo": lo, "hi": hi,
            "label": Label.CONDITION_DURATION, "detail": cond, "rider": rider,
            "rider_weapon": cls, "governed": governed, "sentence": 0}


rider = {"id": 40, "type_code": 19, "flags": [], "tier": "SERVED",
         "slots": [rslot(2, "Poison", AP, 3, 15, LT.RIDER_ON_HIT, "physical")]}
r_rider = srec(0, args=4, b=(3, 15), d=(24, 24), tc=19)              # 435's shape
why_r, det_r, f_r, v_r = G(rider, r_rider, set())
check(why_r is None
      and f_r == {"bonus_scale_means": "Poison", "condition_rider": "on_hit", "rider_weapon": "physical"}
      and det_r == [LT.DETAIL_CONDITION_RIDER_ON_HIT] and [v["slot"] for v in v_r] == [2],
      "SKILLS-LV: an ON-HIT rider on a Preparation (435's shape: the wearer's physical attacks "
      "Poison) SHIPS with condition_rider = on_hit and rider_weapon = physical, marked "
      "CONDITION_RIDER_ON_HIT -- authsrv.episode_condition_riders is its consumer; its byte 0 is not "
      "a foe byte and does not exclude it (the condition is not at the cast)", (why_r, det_r, f_r))
ench = {"id": 41, "type_code": 6, "flags": ["TARGET_ALLY"], "tier": "SERVED",
        "slots": [{"index": 3, "field": "duration", "verdict": AP, "lo": 5, "hi": 20,
                   "label": Label.DURATION, "detail": ""},
                  rslot(1, "Weakness", AP, 5, 20, LT.RIDER_ON_HIT, "melee")]}
r_ench = srec(3, args=3, s=(5, 20), d=(5, 20), tc=6)                # 1997's shape
why_e, det_e, f_e, _v = G(ench, r_ench, set())
check(why_e is None and f_e == {"scale_means": "Weakness", "condition_rider": "on_hit", "rider_weapon": "melee"}
      and LT.DETAIL_CONDITION_RIDER_ON_HIT in det_e,
      "an on-hit rider on an ENCHANTMENT aimed at an ally (1997's shape: the ally's melee attacks "
      "Weaken) ships with rider_weapon = melee", (why_e, det_e, f_e))
check(G(rider, srec(0, args=0, b=(3, 15), d=(5, 30), tc=19), set())[0] == LT.EXCL_EPISODE_REFUSED
      and G(dict(rider, slots=[rslot(2, "Poison", AP, 3, 15, LT.RIDER_ON_HIT, "dagger")]), r_rider, set())[0]
      == LT.EXCL_CONDITION_RIDER_CLASS
      and G(dict(rider, slots=[rslot(2, "Poison", AP, 3, 15, LT.RIDER_ON_STRUCK, None)]), r_rider, set())[0]
      == LT.EXCL_CONDITION_ON_EPISODE
      and G(dict(rider, slots=[rslot(2, "Poison", AP, 3, 15, None, None, governed=True)]), r_rider, set())[0]
      == LT.EXCL_CONDITION_ON_EPISODE
      and G(dict(rider, type_code=5), srec(5, args=4, b=(3, 15)), set())[0] == LT.EXCL_CONDITION_RIDER_NO_EPISODE,
      "KNOWN-BAD ARMS: the same rider whose EPISODE never opens (926's 5..30 bit-clear duration) is "
      "EPISODE_REFUSED; a weapon class with no reader ('dagger') is CONDITION_RIDER_CLASS; an ON-STRUCK "
      "rider (2136, 113) and a governed sentence with no rider words stay CONDITION_ON_EPISODE; rider "
      "wording on a NON-episode type is CONDITION_RIDER_NO_EPISODE -- none ships")
act = {"id": 42, "type_code": 3, "flags": ["ALL_FOES", "AREA_ADJACENT", "CLAUSE_UNBLOCKABLE"], "tier": "SERVED",
       "slots": [rslot(2, "Blind", AP, 3, 10, None, None, governed=False),
                 {"index": 3, "field": "duration", "verdict": AP, "lo": 10, "hi": 30,
                  "label": Label.DURATION, "detail": ""}]}
r_act = srec(0, args=5, b=(3, 10), d=(10, 30), tc=3)
r_act["aoe_range"] = 156.0
why_a2, det_a2, f_a2, _v = G(act, r_act, set())
check(why_a2 is None and f_a2 == {"bonus_scale_means": "Blind"}
      and {LT.DETAIL_AREA_CASTER, "CLAUSE_UNBLOCKABLE"} <= set(det_a2)
      and LT.DETAIL_DURATION_UNMODELLED not in det_a2
      and G(act, dict(r_act, aoe_range=0.0), set())[0] == LT.EXCL_CONDITION_ON_EPISODE,
      "a condition in its OWN ungoverned sentence on a byte-0 Stance with a radius (1041's shape: "
      "'All adjacent foes are Blinded', then the stance) fires at the ACTIVATION through the caster "
      "arm -- AREA_CASTER, its 'cannot be blocked' clause marked, the stance's own duration no "
      "under-application; the same row with NO radius has no arm and stays CONDITION_ON_EPISODE",
      (why_a2, det_a2, f_a2))
kd = srow(43, 5, [(1, Label.LIGHTNING_DAMAGE, "", AP, 10, 60)], ["TOUCH", "CLAUSE_KNOCKDOWN"])
kd["knockdown"] = LT.KD_FOE
why_k, det_k, f_k, _v = G(kd, srec(5), set())
check(why_k is None and f_k == {"scale_means": "Lightning damage", "knocks_down": True}
      and LT.DETAIL_KNOCKDOWN_APPLIED in det_k and "CLAUSE_KNOCKDOWN" not in det_k,
      "SKILLS-LV: an unconditional knock-down of the foe the row lands on (231's shape) becomes the "
      "hand rows' own `knocks_down = true`, marked KNOCKDOWN_APPLIED and no longer CLAUSE_KNOCKDOWN",
      (why_k, det_k, f_k))
kd_area = srow(44, 5, [(1, Label.FIRE_DAMAGE, "", AP, 7, 112)],
               ["ALL_FOES", "AREA_ADJACENT", "TARGET_FOE", "CLAUSE_KNOCKDOWN"])
kd_area["knockdown"] = LT.KD_FOE
kd_c = dict(kd_area, flags=["ALL_FOES", "AREA_ADJACENT", "CLAUSE_KNOCKDOWN"])
check(G(kd_area, srec(16), set())[2].get("knocks_down") is True
      and G(kd_c, r_c, set())[2].get("knocks_down") is True and LT.DETAIL_AREA_CASTER in G(kd_c, r_c, set())[1],
      "a burst (187's shape, byte 16) and a caster-centred area (byte 0 with a radius) carry the "
      "knock-down too -- burst_player_spell and burst_player_caster_area read the field")
kd_timed = G(kd_area, srec(16, d=(9, 9)), set())
kd_q = G(dict(kd, knockdown=LT.KD_QUALIFIED), srec(5), set())
kd_s = G(dict(kd, knockdown=LT.KD_SELF), srec(5), set())
kd_n = G(dict(kd, knockdown=LT.KD_NEGATED), srec(5), set())
kd_p = G(kd, dict(srec(5), projectile=199), set())
check(all(w is None and "knocks_down" not in f and "CLAUSE_KNOCKDOWN" in d
          and LT.DETAIL_KNOCKDOWN_APPLIED not in d for w, d, f, _v in (kd_timed, kd_q, kd_s, kd_n, kd_p)),
      "KNOWN-BAD ARMS: a TIMED record (192's 9 s shower -- skill_knock_down_seconds would read the "
      "slot as the fall's length), a qualified class ('attacking foes', 3425), the caster's own fall, "
      "a negation and a projectile of its own each keep CLAUSE_KNOCKDOWN and carry no field")
f7 = G(flat, srec(5, args=2, b=(10, 10)), set())
rep_lv = {"rows": {40: rider, 42: act, 43: kd, 44: kd_area, 7: flat}, "self_conflicts": []}
recs_lv = {40: r_rider, 42: r_act, 43: srec(5), 44: srec(16), 7: srec(5, args=2, b=(10, 10))}
good = {40: {"fields": f_r, "type_code": 19, "tier": "label", "tier_detail": det_r, "verified": v_r},
        42: {"fields": f_a2, "type_code": 3, "tier": "label", "tier_detail": det_a2, "verified": [{"slot": 2}]},
        43: {"fields": f_k, "type_code": 5, "tier": "label", "tier_detail": det_k, "verified": [{"slot": 1}]},
        7: {"fields": f7[2], "type_code": 5, "tier": "label", "tier_detail": f7[1], "verified": f7[3]}}
check(LT.check_label_rows(good, rep_lv, set(), recs_lv) == [],
      "the three consumers' rows pass the checker with their records",
      LT.check_label_rows(good, rep_lv, set(), recs_lv))


def _one(sid, recs=None, **mod):
    r = dict(good[sid])
    r.update(mod)
    return LT.check_label_rows({sid: r}, rep_lv, set(), recs or recs_lv)


arms_lv = {
    "CONDITION_RIDER_ON_HIT mark": _one(40, tier_detail=[]),
    "rider_weapon": _one(40, fields=dict(f_r, rider_weapon="melee")),
    "never opens": _one(40, recs={**recs_lv, 40: srec(0, args=0, b=(3, 15), d=(5, 30), tc=19)}),
    "timed record": _one(43, recs={**recs_lv, 43: srec(5, d=(9, 9))}),
    "KNOCKDOWN_APPLIED mark without": _one(43, fields={"scale_means": "Lightning damage"}),
    "neither applied nor marked": _one(43, fields={"scale_means": "Lightning damage"}, tier_detail=["TOUCH"]),
    "at-cast condition": _one(42, tier_detail=["ALL_FOES", "AREA_ADJACENT"]),
    "CONDITION_FLAT_CONSTANT mark": _one(7, recs={**recs_lv, 7: srec(5, args=6, b=(10, 10))}),
}
check(all(f and any(want in x for x in f) for want, f in arms_lv.items()),
      "KNOWN-BAD ARMS (the checker): a rider row with its mark stripped, a rider_weapon that is not "
      "the sentence's class, a rider on a record whose episode never opens, knocks_down on a timed "
      "record, the KNOCKDOWN_APPLIED mark with no field, a knock-down clause neither applied nor "
      "marked, an episode-type condition shipped as an at-cast one (no rider, no caster area), and a "
      "CONDITION_FLAT_CONSTANT mark on a bit-SET slot are each NAMED", arms_lv)
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "lv.toml")
    LT.emit_labels({40: good[40], 43: good[43]}, [], 38797, "exe", p, plain=[40, 43])
    with open(p, "rb") as fh:
        table = tomllib.load(fh)
    se = table["skill_effect"]
    check(se["40"]["condition_rider"] == "on_hit" and se["40"]["rider_weapon"] == "physical"
          and se["43"]["knocks_down"] is True and "knocks_down" not in se["40"]
          and LT.text_leak(table) == [],
          "emit_labels writes the rider fields and the knock-down boolean, tomllib reads them back "
          "typed, and no string leaves the vocabulary", se)

# ---- SKILLS-LW (2026-10-07, skills 67): what a conditional row's NUMBERS are gated on.
# Every phrase below is INVENTED (a copper lance, a sneeze) -- the skills 60.8 #4 rule:
# fixtures trip the same patterns and are never a template's clause.
BH, SG, CRd = LT.bare_hit_clause, LT.sentence_gate, LT.conditional_reading
check(BH("the copper lance lands") and BH("it hits") and BH("they hit") and BH("the lance hits target foe")
      and not BH("the lance lands on a sleeping foe") and not BH("you hit")
      and not BH("the lance fails to hit") and not BH("the lance is blocked")
      and not BH("it hits a fleeing foe") and not BH("lands") and not BH(""),
      "bare_hit_clause: a subject and a verb of landing (and at most 'target foe') is a bare hit; "
      "a predicate on whom it lands on, the caster as subject, a failure, a block, no subject -- not")
check(SG("the copper lance deals  n  extra damage.") == LT.GATE_NONE
      and SG("if the copper lance lands, the foe takes  n  damage.") == LT.GATE_HIT
      and SG("the foe takes  n  damage if it hits.") == LT.GATE_HIT
      and SG("when the copper lance lands, the foe takes  n  damage.") == LT.GATE_HIT
      and SG("if the copper lance lands on a sleeping foe, it takes  n  damage.") == LT.GATE_OTHER
      and SG("whenever the copper lance lands, the foe takes  n  damage.") == LT.GATE_OTHER
      and SG("if the copper lance lands, the foe takes  n  damage for each coin.") == LT.GATE_OTHER
      and SG("if you sneeze, the foe takes  n  damage.") == LT.GATE_OTHER
      and SG("the lance lands and the foe takes  n  damage if they hit and sneeze.") == LT.GATE_OTHER,
      "sentence_gate: NONE with no compound word; HIT when every if / when opens a bare landing "
      "(leading or trailing); OTHER for a predicate, an event ('whenever'), a count riding beside "
      "the hit, the caster's state, and a clause that runs on past the landing ('and ...')")
lw_tpl = {
    "hit": "If the copper lance lands, you deal +%str1% damage. The lance cannot be blocked.",
    "ungated": "The foe takes %str1% damage. If you sneeze, the foe also sneezes.",
    "gated": "If the copper lance lands on a sleeping foe, you deal +%str1% damage.",
    "hit_spell": "A copper bolt strikes for %str1% damage if it hits.",
    "limiting": "The foe takes %str1% damage. The lance deals half damage if the foe wears silver.",
    "ending": "For %str3% seconds you move %str1%% faster. This posture ends if you sneeze.",
    "must": "Must strike a sleeping foe. If it hits, you deal +%str1% damage.",
    "kd_cond": "The foe takes %str1% damage. If the foe was sneezing, that foe is knocked down.",
    "kd_qual": "Adjacent foes take %str1% damage. Fleeing foes struck by the lance are knocked down. "
                "If you sneeze, it strikes farther.",
    "kd_hit": "If the copper lance lands, you deal +%str1% damage and the foe is knocked down. "
              "If you have 9 copper or more, this knockdown lasts 3 seconds.",
    "kd_ung": "The foe takes %str1% damage. If the copper bolt lands, the foe is knocked down.",
    "plain": "The foe takes %str1% damage.",
}
lw = {k: CRd(LT.normalise(t)) for k, t in lw_tpl.items()}
check(lw["hit"]["gate_family"] == LT.FAMILY_HIT_ONLY and lw["hit"]["dropped_conditional"] == []
      and lw["ungated"]["gate_family"] == LT.FAMILY_NUMBER_UNGATED and lw["ungated"]["dropped_conditional"] == [1]
      and lw["gated"]["gate_family"] == LT.FAMILY_GATED and lw["plain"]["gate_family"] is None
      and lw["hit_spell"]["gate_family"] == LT.FAMILY_HIT_ONLY
      and lw["limiting"]["limiting"] and not lw["ungated"]["limiting"]
      and lw["ending"]["ends_early"] and not lw["ungated"]["ends_early"]
      and lw["must"]["target_requirement"] and not lw["hit"]["target_requirement"]
      and lw["kd_cond"]["knockdown_gate"] == LT.GATE_OTHER
      and lw["kd_qual"]["knockdown_gate"] == LT.GATE_QUALIFIED
      and lw["kd_hit"]["knockdown_gate"] == LT.GATE_HIT and lw["plain"]["knockdown_gate"] is None,
      "conditional_reading on invented templates: HIT_ONLY (a bare landing on the number's own "
      "sentence), NUMBER_UNGATED (the conditional wording only in a number-free sentence, which is "
      "listed as dropped), GATED (a predicate on the number), None for a plain row; a dropped "
      "sentence that HALVES the number is limiting, one that ENDS the posture early is ends_early, "
      "'must strike a <state> foe' a target requirement; the knock-down gate is OTHER behind a "
      "predicate, QUALIFIED on a state of the foe, HIT behind a bare landing -- and the noun "
      "'knockdown' in a length clause is not a fall", {k: v for k, v in lw.items()})


def lwrow(sid, key, tc, slots, flags):
    r = srow(sid, tc, slots, flags)
    r.update(lw[key])
    r["knockdown"] = LT.knockdown_kind(LT.normalise(lw_tpl[key]))
    return r


PD = (1, Label.PLUS_DAMAGE, "", AP, 5, 20)
hit_atk = lwrow(60, "hit", 14, [PD], ["IF", "TARGET_FOE", "CLAUSE_UNBLOCKABLE"])
why_h, det_h, f_h, _v = G(hit_atk, srec(5, tc=14), set())
ung = lwrow(61, "ungated", 5, [(1, Label.FIRE_DAMAGE, "", AP, 10, 40)], ["IF", "TARGET_FOE"])
why_u, det_u, f_u, _v = G(ung, srec(5), set())
check(why_h is None and f_h == {"scale_means": "+ Damage"} and LT.DETAIL_HIT_GATED in det_h
      and LT.DETAIL_CONDITIONAL_DROPPED not in det_h and "CLAUSE_UNBLOCKABLE" in det_h
      and why_u is None and LT.DETAIL_CONDITIONAL_DROPPED in det_u and LT.DETAIL_HIT_GATED not in det_u,
      "SKILLS-LW: a hit-only ATTACK row ships marked HIT_GATED (the attack path lands it on a landed "
      "strike only); a number-ungated Spell ships marked CONDITIONAL_DROPPED (its number-free "
      "conditional sentence is dropped)", (why_h, det_h, why_u, det_u))
lw_arms = {
    LT.EXCL_HIT_NOT_EVALUATED: G(lwrow(62, "hit_spell", 5, [(1, Label.FIRE_DAMAGE, "", AP, 10, 40)],
                                       ["IF", "TARGET_FOE"]), srec(5), set())[0],
    LT.EXCL_LIMITING_CLAUSE: G(lwrow(63, "limiting", 5, [(1, Label.COLD_DAMAGE, "", AP, 10, 40)],
                                     ["IF", "TARGET_FOE"]), srec(5), set())[0],
    LT.EXCL_ENDS_EARLY: G(lwrow(64, "ending", 3, [(3, Label.DURATION, "", AP, 5, 10),
                                                  (1, Label.MOVE_SPEED_UP, "", AP, 10, 33)], ["IF"]),
                          srec(0, args=3, d=(5, 10), tc=3), set())[0],
    LT.EXCL_TARGET_REQUIREMENT: G(lwrow(65, "must", 14, [PD], ["IF", "TARGET_FOE"]), srec(5, tc=14), set())[0],
}
check(all(k == v for k, v in lw_arms.items()),
      "KNOWN-BAD ARMS (the gate): a bare 'if it hits' on a SPELL is HIT_NOT_EVALUATED (no strike "
      "verdict gates a spell's land); a dropped sentence that halves the number is LIMITING_CLAUSE; "
      "one that ends the posture early is ENDS_EARLY; 'must strike a <state> foe' is "
      "TARGET_REQUIREMENT -- none ships", lw_arms)
kd_c_row = lwrow(66, "kd_cond", 7, [(1, Label.HOLY_DAMAGE, "", AP, 10, 40)],
                 ["IF", "TARGET_FOE", "CLAUSE_KNOCKDOWN"])
kd_q_row = lwrow(67, "kd_qual", 7, [(1, Label.HOLY_DAMAGE, "", AP, 10, 40)],
                 ["IF", "AREA_ADJACENT", "CLAUSE_KNOCKDOWN"])
kd_h_row = lwrow(68, "kd_hit", 14, [PD], ["IF", "TARGET_FOE", "CLAUSE_KNOCKDOWN"])
kd_lw = {n: G(r, srec(5, tc=r["type_code"]), set()) for n, r in
         (("cond", kd_c_row), ("qual", kd_q_row), ("hit", kd_h_row))}
kd_h_spell = G(dict(kd_h_row, type_code=5), srec(5), set())
check(all(w is None and "knocks_down" not in f and "CLAUSE_KNOCKDOWN" in d
          for w, d, f, _v in (kd_lw["cond"], kd_lw["qual"]))
      and kd_lw["hit"][0] is None and kd_lw["hit"][2].get("knocks_down") is True
      and LT.DETAIL_KNOCKDOWN_APPLIED in kd_lw["hit"][1]
      and kd_h_spell[0] == LT.EXCL_HIT_NOT_EVALUATED,
      "SKILLS-LW's knock-down guard: a fall behind a predicate ('if the foe was sneezing', 296 777 "
      "2135's shape) and a fall on a STATE of the foe ('fleeing foes ... are knocked down', 163's "
      "shape) keep CLAUSE_KNOCKDOWN and carry no field; a fall behind a bare landing on an ATTACK "
      "carries knocks_down (355's shape -- the attack path fells on a landed strike only)",
      {k: (v[0], v[1], v[2]) for k, v in kd_lw.items()})
_g = LT.KD_SENTENCE_GUARD
try:
    LT.KD_SENTENCE_GUARD = False
    kd_off = {n: G(r, srec(5, tc=r["type_code"]), set()) for n, r in (("cond", kd_c_row), ("qual", kd_q_row))}
finally:
    LT.KD_SENTENCE_GUARD = _g
rep_kd = {"rows": {66: kd_c_row, 67: kd_q_row}, "self_conflicts": []}
kd_forced = {sid: {"fields": kd_off[n][2], "type_code": 7, "tier": "label", "tier_detail": kd_off[n][1],
                   "verified": [{"slot": 1}]} for sid, n in ((66, "cond"), (67, "qual"))}
f_kd = {sid: LT.check_label_rows({sid: r}, rep_kd, set(), {66: srec(5, tc=7), 67: srec(5, tc=7)})
        for sid, r in kd_forced.items()}
check(all(kd_off[n][2].get("knocks_down") is True for n in kd_off)
      and any("conditional knock-down" in x for x in f_kd[66])
      and any("qualified knock-down" in x for x in f_kd[67]),
      "KNOWN-BAD ARM (KD_SENTENCE_GUARD = False): with the guard off the emitter writes knocks_down "
      "on both shapes, and the checker (guard on) names each -- a conditional knock-down, a "
      "qualified one", (f_kd, {n: kd_off[n][2] for n in kd_off}))
# SKILLS-LW fix pass (2026-10-07, review CD-1): the guard's THIRD clause -- a fall behind a
# bare landing on a NON-attack. A hit-only spell never reaches it (HIT_NOT_EVALUATED refuses
# the row first, kd_h_spell above), so its only witness is a NUMBER_UNGATED Spell: the number
# unconditional, the fall in a number-free sentence behind "if the copper bolt lands". No
# corpus row on 38797 or 38974 takes this path today, which is why the corpus arms in
# section 3 could not see the clause deleted; these two can.
kd_u_row = lwrow(70, "kd_ung", 5, [(1, Label.COLD_DAMAGE, "", AP, 10, 40)],
                 ["IF", "TARGET_FOE", "CLAUSE_KNOCKDOWN"])
kd_u = G(kd_u_row, srec(5), set())
check(lw["kd_ung"]["gate_family"] == LT.FAMILY_NUMBER_UNGATED
      and lw["kd_ung"]["knockdown_gate"] == LT.GATE_HIT and lw["kd_ung"]["dropped_conditional"] == [1]
      and kd_u[0] is None and "knocks_down" not in kd_u[2] and "CLAUSE_KNOCKDOWN" in kd_u[1]
      and LT.DETAIL_KNOCKDOWN_APPLIED not in kd_u[1] and LT.DETAIL_CONDITIONAL_DROPPED in kd_u[1],
      "SKILLS-LW's knock-down guard, its third clause: a NUMBER_UNGATED Spell whose number-free "
      "sentence fells 'if the copper bolt lands' ships its damage and keeps CLAUSE_KNOCKDOWN, no "
      "knocks_down field -- a spell's land reads no strike verdict, so the server would fell every "
      "foe it lands on", (kd_u[0], kd_u[1], kd_u[2]))
kd_u_forced = {70: {"fields": dict(kd_u[2], knocks_down=True), "type_code": 5, "tier": "label",
                    "tier_detail": [d for d in kd_u[1] if d != "CLAUSE_KNOCKDOWN"]
                                   + [LT.DETAIL_KNOCKDOWN_APPLIED],
                    "verified": [{"slot": 1}]}}
f_kd_u = LT.check_label_rows(kd_u_forced, {"rows": {70: kd_u_row}, "self_conflicts": []}, set(),
                             {70: srec(5)})
check(any("hit-conditioned knock-down on a non-attack" in x for x in f_kd_u),
      "KNOWN-BAD ARM: the same Spell forced to carry knocks_down + KNOCKDOWN_APPLIED is named by "
      "the checker -- a hit-conditioned knock-down on a non-attack", f_kd_u)
rep_lw = {"rows": {60: hit_atk, 61: ung, 69: dict(lwrow(69, "gated", 14, [PD], ["IF", "TARGET_FOE"])),
                   1: fire},
          "self_conflicts": []}
check(LT.hit_gated_served(rep_lw) == [60, 61] and LT.plain_served(rep_lw) == [1]
      and LT.conditional_served(rep_lw) == [60, 61, 69],
      "hit_gated_served is a PARALLEL set: the hit-only and number-ungated conditional rows, never "
      "a plain one and never a gated one; plain_served is untouched by it (the owner's definition)")
good_lw = {60: {"fields": f_h, "type_code": 14, "tier": "label", "tier_detail": det_h, "verified": [{"slot": 1}]},
           61: {"fields": f_u, "type_code": 5, "tier": "label", "tier_detail": det_u, "verified": [{"slot": 1}]}}
recs_lw = {60: srec(5, tc=14), 61: srec(5), 69: srec(5, tc=14)}
check(LT.check_label_rows(good_lw, rep_lw, set(), recs_lw) == [],
      "the two hit-gated shapes pass the checker with their records",
      LT.check_label_rows(good_lw, rep_lw, set(), recs_lw))


def _lw(sid, rep=None, **mod):
    r = dict(good_lw.get(sid) or good_lw[60])
    r.update(mod)
    return LT.check_label_rows({sid: r}, rep or rep_lw, set(), recs_lw)


rep_lw_bad = {"rows": {**rep_lw["rows"],
                       62: dict(hit_atk, id=62, type_code=5), 63: dict(ung, id=63, limiting=True),
                       64: dict(ung, id=64, ends_early=True),
                       65: dict(hit_atk, id=65, target_requirement=True)},
              "self_conflicts": []}
arms_lw = {
    "conditional wording IF": _lw(69, tier_detail=[]),
    "HIT_GATED mark does not match": _lw(60, tier_detail=["TARGET_FOE", "CLAUSE_UNBLOCKABLE"]),
    "CONDITIONAL_DROPPED mark does not match": _lw(61, tier_detail=["TARGET_FOE"]),
    "no mark": _lw(61, tier_detail=["TARGET_FOE"]),
    "non-attack": _lw(62, rep_lw_bad),
    "LIMITS": _lw(63, rep_lw_bad, tier_detail=det_u),
    "ENDS": _lw(64, rep_lw_bad, tier_detail=det_u),
    "use requirement": _lw(65, rep_lw_bad),
}
check(all(f and any(want in x for x in f) for want, f in arms_lw.items()),
      "KNOWN-BAD ARMS (the checker, SKILLS-LW): a GATED row forced in is named for its conditional "
      "wording; a hit-only row stripped of HIT_GATED, a number-ungated row stripped of "
      "CONDITIONAL_DROPPED (and so of every mark), a hit reading on a non-attack, a limiting and an "
      "early-ending dropped sentence, and a use requirement on the target are each NAMED", arms_lw)
check({LT.DETAIL_HIT_GATED, LT.DETAIL_CONDITIONAL_DROPPED} <= set(LT.DETAILS) & _content.LABEL_DETAILS_KNOWN
      & LT.OVERLAY_VOCABULARY
      and {LT.EXCL_TARGET_REQUIREMENT, LT.EXCL_HIT_NOT_EVALUATED, LT.EXCL_LIMITING_CLAUSE,
           LT.EXCL_ENDS_EARLY} <= set(LT.EXCLUSIONS)
      and "UNMODELLED_CLASS" in rf("target demonic foe takes a blow") and "CLAUSE_RANGE" in rf("this spear has melee range")
      and not {LT.DETAIL_HIT_GATED, LT.DETAIL_CONDITIONAL_DROPPED} & LT.COMPOUND_FLAGS,
      "the two marks are in DETAILS, content's known set and the overlay vocabulary; the four "
      "exclusions are in the enum; a 'demonic' recipient is an unmodelled class and 'melee range' "
      "a range clause (1814, 2210)")
# SKILLS-LW fix pass (review EV-4): a removal may carry ONE qualifier word before its noun --
# the caster losing its own enchantment of one profession, a COST the row drops (1753 2146
# among the shipped rows); two qualifiers stay unread (the conservative edge)
check("CLAUSE_REMOVAL" in rf("you lose 1 copper enchantment") and "CLAUSE_REMOVAL" in rf("remove one copper hex")
      and "CLAUSE_REMOVAL" in rf("remove one condition") and "CLAUSE_REMOVAL" in rf("you lose all enchantments")
      and "CLAUSE_REMOVAL" not in rf("you lose 1 old copper enchantment"),
      "CLAUSE_REMOVAL reads 'lose 1 <qualifier> enchantment' (one word between the count and the "
      "noun) as well as the bare forms, and not two words")

# ---------------------------------------------------------------- section 2
print("\n== 2. the corpus (pinned exe + Gw.dat) ==")
try:
    records, texts, ix, exe, why = skilldesc.load_corpus()
except SystemExit as ex:
    # pinned.find's refusal, and ONLY that: no vault, or the build not in it.
    # Anything else (a loader defect, a missing Gw.dat beside a present exe)
    # must redden the run, not pass it at the bare floor (ENG-4).
    records = None
    LEDGER.skip("2. the corpus", f"{type(ex).__name__}: {str(ex).splitlines()[0]}")

if records is not None:
    print(f"   {exe}\n   ({why})")
    hand_rows = skilldesc.hand_rows()
    rep = skilldesc.analyse(records, texts, hand_rows)
    check(rep["n_rows"] == 1333, "the player corpus is 1,333 rows (build 38797)", rep["n_rows"])
    check(rep["n_with_slot"] == 1265, "1,265 of them carry a %strN% slot (the probe, reproduced)",
          rep["n_with_slot"])
    check(rep["n_slot_occurrences"] == 2357, "2,357 slot occurrences", rep["n_slot_occurrences"])
    check(rep["n_unreadable"] == 0 and "UNREADABLE" not in rep["tiers"],
          "0 descriptions the archive cannot resolve (counted, never folded into 'no slot')",
          rep["n_unreadable"])
    ix_counts = collections.Counter()
    for r in rep["rows"].values():
        for s in r["slots"]:
            ix_counts[s["index"]] += 1
    check(dict(ix_counts) == {1: 1090, 2: 582, 3: 685},
          "str1 1,090 / str2 582 / str3 685 -- the orchestrator's counts to the row", dict(ix_counts))

    v = rep["verdicts"]
    check(not (set(v) & skilldesc.CONFLICTS),
          "THE THEOREM: under the measured mapping no slot numbers an empty field, "
          "a sentinel or a bad index", v)
    check(v.get("AGREE_PROGRESSION") == 1698 and v.get("AGREE_FLAT") == 481
          and v.get("INDETERMINATE") == 141,
          "1,698 progressions, 481 flat constants, 141 indeterminate (bit clear, differing)", v)
    check(len(rep["hidden_progressions"]) == 21,
          "21 enabled progressions the template never numbers", len(rep["hidden_progressions"]))
    for by in (1, 2):
        bad_rep = skilldesc.analyse(records, texts, hand_rows, shifted(by=by))
        bv = bad_rep["verdicts"]
        check(bv.get("CONFLICT_EMPTY", 0) >= 750 and bv.get("CONFLICT_SENTINEL", 0) >= 10,
              f"KNOWN-BAD ARM shift {by}: 750+ distinct slots on 0/0 fields (762 / 763 measured, "
              f"33 of them bit-set) and some on sentinels",
              {k: bv.get(k, 0) for k in skilldesc.CONFLICTS})
        bh = bad_rep["hand_summary"]
        check(bh.get("AGREE", 0) <= 5 and bh.get("CONFLICT", 0) >= 15
              and "MAPPING_CONFLICT" not in bh,
              f"  and the hand rows' 51 AGREE collapse to <= 5 with 15+ CONFLICT at shift {by} "
              f"-- read from the templates, a witness the arm can fail", bh)
        check(len(bad_rep["hidden_progressions"]) >= 800,
              f"  and the hidden-progression count explodes at shift {by}",
              len(bad_rep["hidden_progressions"]))

    # THE CONTROLS -- each pinned to the wiki by world.toml or FINDINGS 4.
    def slot(sid, n):
        return next(s for s in rep["rows"][sid]["slots"] if s["index"] == n)

    def has_index(sid, n):
        return any(s["index"] == n for s in rep["rows"][sid]["slots"])

    s = slot(382, 2)
    check(s["field"] == "bonus_scale" and (s["lo"], s["hi"]) == (5, 25)
          and s["verdict"] == "AGREE_PROGRESSION"
          and (s["label"], s["detail"]) == (Label.CONDITION_DURATION, "Bleeding")
          and not has_index(382, 1) and not has_index(382, 3),
          "Sever Artery (382): its ONE slot is str2 = bonus 5..25 = Bleeding's duration", s)
    s3, s2 = slot(135, 3), slot(135, 2)
    check(s3["field"] == "duration" and (s3["lo"], s3["hi"]) == (3, 16) and s3["label"] == Label.DURATION
          and s2["field"] == "bonus_scale" and (s2["lo"], s2["hi"]) == (0, 3) and s2["label"] == Label.HEALTH_DEGEN
          and not has_index(135, 1),
          "Faintheartedness (135): str3 = duration 3..16, str2 = bonus 0..3 degeneration, no str1",
          (s3, s2))
    check(rep["rows"][135]["literals"] == [(1, "scale", 50, "LITERAL_MATCH")],
          "  and its flat 50 (attack 50% slower) is printed as text", rep["rows"][135]["literals"])
    s1, s2, s3 = slot(318, 1), slot(318, 2), slot(318, 3)
    check((s1["lo"], s1["hi"], s1["label"]) == (90, 300, Label.MAX_HEALTH)
          and (s2["lo"], s2["hi"], s2["label"]) == (1, 10, Label.DAMAGE_REDUCTION)
          and (s3["lo"], s3["hi"], s3["verdict"], s3["label"]) == (20, 20, "AGREE_FLAT", Label.DURATION),
          "Defy Pain (318): str1 scale 90..300 max health, str2 bonus 1..10 reduction, str3 flat 20 s",
          (s1, s2, s3))
    s3 = slot(319, 3)
    check((s3["lo"], s3["hi"], s3["label"]) == (8, 20, Label.DURATION) and not has_index(319, 1)
          and rep["rows"][319]["literals"] == [(1, "scale", 25, "LITERAL_MATCH")],
          "Rush (319): str3 = duration 8..20; the 25 is literal text over a flat scale slot",
          (s3, rep["rows"][319]["literals"]))
    s1 = slot(322, 1)
    check((s1["field"], s1["lo"], s1["hi"], s1["label"]) == ("scale", 10, 40, Label.PLUS_DAMAGE)
          and len(rep["rows"][322]["slots"]) == 1,
          "Power Attack (322): its one slot is str1 = scale 10..40 = +damage", s1)
    s1, s2, s3 = slot(316, 1), slot(316, 2), slot(316, 3)
    check((s1["lo"], s1["hi"], s1["label"]) == (10, 60, Label.MAX_HEALTH)
          and (s2["lo"], s2["hi"], s2["label"]) == (1, 6, Label.COUNT)
          and (s3["lo"], s3["hi"], s3["label"]) == (10, 20, Label.DURATION),
          "\"To the Limit!\" (316): three slots, three fields, the wiki's three variables",
          (s1, s2, s3))
    s1 = slot(234, 1)
    check((s1["lo"], s1["hi"], s1["label"]) == (10, 85, Label.COLD_DAMAGE)
          and (2, "bonus_scale", 66, "LITERAL_MATCH") in rep["rows"][234]["literals"]
          and "LITERAL_PERCENT" in rep["rows"][234]["flags"]
          and rep["rows"][234]["tier"] == "RECOGNISED" and rep["rows"][234]["type_code"] == 4,
          "Deep Freeze (234, a consistency row, not wiki-pinned): str1 cold damage 10..85; its 66% "
          "is literal text over bonus 66/66; and it is RECOGNISED, not served -- a Hex opens an "
          "episode and skill_damage resolves nothing at its cast", (s1, rep["rows"][234]["literals"]))
    check(rep["rows"][322]["tier"] == "SERVED" and rep["rows"][382]["tier"] == "SERVED"
          and rep["rows"][319]["tier"] == "SERVED",
          "Power Attack (+damage at str1 on an attack), Sever Artery (Bleeding at str2) and Rush "
          "(duration at str3 on a Stance) are SERVED: the consumer that reads each exists")

    # THE HAND ROWS. Content-side counts are derived from the rows loaded, not
    # pinned as literals, so a new [skill_effect.*] row does not redden a
    # clientscan test (ENG-7); the CLIENT-side facts below stay exact.
    n_hand = sum(1 for sid in hand_rows if sid in records)
    n_means = sum(1 for sid in hand_rows if sid in records
                  for k in ("scale_means", "bonus_scale_means") if hand_rows[sid].get(k))
    hs = rep["hand_summary"]
    check(sum(hs.values()) == n_means and hs.get("AGREE", 0) >= n_means - 17 and hs.get("AGREE", 0) >= 50,
          f"every one of the {n_means} hand labels gets a verdict and at least {max(50, n_means - 17)} AGREE "
          f"(51 of 68 on 2026-09-22)", hs)
    conflicts = [r for r in rep["hand"] if r[-1] == "CONFLICT"]
    check(conflicts == [],
          "no hand label conflicts with the parse. Battle Rage 317's `scale_means = "
          "\"Duration\"` on the flat 33 that is its movement speed (the duration is str3) "
          "was the one conflict until 2026-09-23; world.toml dropped it with Scourge "
          "Sacrifice 253's, and test_skilldamage.py's pins moved in the same commit "
          "(SKILLS-LT)", conflicts)
    no_slot = [r for r in rep["hand"] if r[-1] == "NO_SLOT"]
    unmatched = []
    for sid, key, index, _means, _lbl, _v in no_slot:
        field = SLOT_FIELD[index]
        if not any(l[1] == field and l[3] == "LITERAL_MATCH" for l in rep["rows"][sid]["literals"]):
            unmatched.append(sid)
    check(len(no_slot) >= 10 and unmatched == [],
          "every unshown hand slot is a flat constant printed as text. Until 2026-09-23 two were "
          "not: Hamstring's (320) 0/0 scale (a label on the wrong slot -- now `bonus_scale_means = "
          "\"Crippled\"`, the slot %str2% numbers) and Scourge Sacrifice's (253) flat 100 the text "
          "never states (labelled 'Duration', which is str3 -- dropped)", (len(no_slot), unmatched))
    h320 = [r for r in rep["hand"] if r[0] == 320]
    check(h320 == [(320, "bonus_scale_means", 2, "Crippled", f"{Label.CONDITION_DURATION}:Crippled", "AGREE")],
          "Hamstring's hand label now AGREES with the template at str2", h320)
    check(records[253]["scale0"] == 100 and records[253]["skill_arguments"] == 1
          and slot(253, 3)["field"] == "duration",
          "Scourge Sacrifice (253): args = duration only, str3 is the duration; the scale slot's "
          "100 is an engine constant with no slot and no literal", records[253]["scale0"])
    check(records[320]["scale0"] == 0 and records[320]["skill_arguments"] == 4
          and (slot(320, 2)["label"], slot(320, 2)["detail"]) == (Label.CONDITION_DURATION, "Crippled"),
          "Hamstring (320): the client's Crippled duration is str2 = BONUS 3..15 (args = bonus only), "
          "not the scale slot the hand row names", slot(320, 2))

    sc = rep["self_conflicts"]
    check(len(sc) == 18 and (476, 3, [Label.DURATION, Label.LIFETIME]) in sc
          and any(s[0] == 951 and set(s[2]) == {Label.MOVE_SPEED_DOWN, Label.MOVE_SPEED_UP} for s in sc),
          "18 templates give one index two labels -- listed as the classifier disagreeing with "
          "itself (476's str3 DURATION vs LIFETIME, 951's up vs down), never fitted", sc[:6])

    t = rep["tiers"]
    check("UNPARSED" not in t, "every slot in the corpus gets a label (0 UNPARSED rows)", t)
    check(t.get("NO_SLOT") == 68 and sum(t.values()) == 1333, "68 rows have no slot; the tiers sum to 1,333", t)
    check(t.get("SERVED", 0) == 341 and t.get("SERVED", 0) * 2 < 1265,
          "SERVED -- every slot read by a consumer for its label, index AND type -- is 341 of 1,265 "
          "slot-bearing rows (27 %): the route's own half-mark is NOT met, and not nearly "
          "(the label-only tier said 583 / 46 %; the bound here is below the half-mark, ENG-6)", t)
    lbl = rep["label_by_index"]
    check(all(lbl.get(f"str1:{e}", 0) >= 25 for e in
              (Label.FIRE_DAMAGE, Label.COLD_DAMAGE, Label.LIGHTNING_DAMAGE, Label.EARTH_DAMAGE, Label.HOLY_DAMAGE))
          and lbl.get(f"str1:{Label.HEAL}", 0) >= 100 and lbl.get(f"str3:{Label.DURATION}", 0) >= 570
          and rep["labels"].get(Label.CONDITION_DURATION, 0) >= 200,
          "vacuity guard: each elemental damage >= 25 at str1, HEAL >= 100, DURATION >= 570, "
          "condition durations >= 200")
    check(rep["labels"].get(Label.RATE_PERCENT, 0) >= 30 and rep["labels"].get(Label.MOVE_SPEED_UP, 0) >= 30
          and rep["labels"].get(Label.HEALTH_PERCENT, 0) >= 20,
          "the precision split has both sides populated: RATE_PERCENT >= 30 (33: recharge 23, expiry 8, "
          "adrenaline 2), MOVE_SPEED_UP >= 30 (33), HEALTH_PERCENT >= 20 (21)",
          {k: rep["labels"].get(k) for k in (Label.RATE_PERCENT, Label.MOVE_SPEED_UP, Label.HEALTH_PERCENT)})
    conds = collections.Counter(s["detail"] for r in rep["rows"].values() for s in r["slots"]
                                if s["label"] == Label.CONDITION_DURATION)
    check(set(conds) == set(skilldesc.CONDITION_NAMES),
          "all ten conditions have a numbered duration somewhere in the corpus", dict(conds))
    check(rep["literals"] == {"LITERAL_MATCH": 255, "LITERAL_MISS": 103},
          "unshown flat constants: 255 printed as text, 103 the text never states", rep["literals"])
    fg = rep["flags"]
    check(fg.get("IF", 0) == 468 and fg.get("AREA_ADJACENT", 0) == 138 and fg.get("AREA_NEARBY", 0) == 94
          and fg.get("AREA_IN_THE_AREA", 0) == 53 and fg.get("AREA_EARSHOT", 0) == 84,
          "the classifier flags: IF 468, adjacent 138, nearby 94, in the area 53, earshot 84", fg)
    check(fg.get("LITERAL_PERCENT", 0) == 166,
          "LITERAL_PERCENT: 166 rows print a literal percent (of the 372 carrying a %%, 250 "
          "occurrences are a slot's own percent sign); it was raised on all 1,278 slot-bearing rows",
          fg.get("LITERAL_PERCENT"))
    blocking = rep["blocking"]
    check(blocking.get("DURATION str3: non-episode type", 0) >= 180
          and blocking.get(f"{Label.DAMAGE} str1: no consumer", 0) >= 80
          and blocking.get(f"{Label.ENERGY} str2: wrong slot", 0) >= 55
          and blocking.get(f"{Label.HEAL} str2: wrong slot", 0) >= 40
          and blocking.get(f"{Label.HEAL} str1: episode type", 0) >= 25,
          "what keeps rows out of SERVED, per (label, slot, reason): a duration on a non-episode "
          "type 186, untyped damage 84, ENERGY at str2 61 (glyph reads scale), HEAL at str2 47 and "
          "HEAL on an episode type 28 (skill_heal reads scale at cast)",
          {k: blocking[k] for k in sorted(blocking, key=lambda k: -blocking[k])[:6]})

    # THE PvP / PvE JOIN, over the FULL table.
    data = ix.pe.data
    base, count, _ = skilltable.locate_table(data)
    full = [skilltable.parse_record(data, base, i) for i in range(count)]
    corpus = set(records)
    into = [r for r in full if r["id"] and r["linked_id"] in corpus]
    check(len(into) == 177 and all(r["pvp_only"] and r["equip_family"] == 0 for r in into),
          "177 PvP-only family-0 rows link INTO the corpus, none of them in it", len(into))
    shared = sum(1 for r in into if r["description_id"] == records[r["linked_id"]]["description_id"])
    check(shared == 0, "and 0 of 177 share their PvE original's template -- the join is id to own record", shared)
    out = sum(1 for r in records.values() if r["linked_id"] != count)
    check(out == 156, "156 corpus rows link out to a twin; the rest carry the table's 'none'", out)

    # THE CENSUS (DESKWORK-Q7). The client + effects facts are exact; the
    # content-side split is derived from the hand rows loaded (ENG-7).
    grades = skilldesc.census(records, hand_rows)
    g = collections.Counter(grades.values())
    n_ep = sum(1 for r in records.values() if effects.applies_effect(r))
    # RE-AIMED 2026-10-08 (the DESKWORK pass-9 landing): this ended `g["nothing"] >= 800`, a
    # content-side count pinned as a floor -- the ENG-7 shape the comment above refuses -- and
    # pass 9's hand rows (weapons 45's five areas, CHAN55's 153, CASTAI-RM's 301, SKILLS-CT's
    # 180 / 28, ...) took it to 798 on good news. It now states exactly which rows resolve
    # nothing: every corpus row with neither a hand row nor an EFFECT_TYPES type, derived from
    # the rows loaded (the by-type check below does the same for the Spells).
    n_plain = sum(1 for sid, r in records.items()
                  if sid not in hand_rows and not effects.applies_effect(r))
    check(g["modelled"] == n_hand and sum(g.values()) == 1333
          and g["episode-only"] + g["episode-refused"] + sum(1 for sid in hand_rows if sid in records
                                                              and effects.applies_effect(records[sid])) == n_ep
          and g["episode-refused"] >= 40 and g["nothing"] == n_plain,
          f"what the server resolves today: {n_hand} carry a row (54 on 2026-09-22, at least 4 of them "
          f"inert), every EFFECT_TYPES row not in hand is an episode or a refusal (419 + 45 that day), "
          f"the rest -- every row with neither a hand row nor an episode type -- nothing "
          f"({n_plain}; 815 on 2026-09-22)", dict(g))
    cbt = skilldesc.census_by_type(records, grades, rep)
    n_hand_14 = sum(1 for sid in hand_rows if sid in records and int(records[sid]["type_code"]) == 14)
    # RE-AIMED 2026-10-07 (studies/weapons 45): this was `cbt[5]["nothing"] >= 268` (269 since
    # B4's two Spell hand rows, 2059 and 799) -- a content-side count pinned as a literal, the
    # ENG-7 shape the comment above refuses: weapons 45's five area-over-time hand rows (1094,
    # 2222, 830, 910, 1380, all Spells) moved five Spells from "nothing" to "modelled" (264),
    # and the floor reddened on good news. A Spell is not an EFFECT_TYPES row, so it is
    # modelled exactly when it carries a hand row and resolves nothing otherwise: the check now
    # states that EXACTLY, derived from the rows loaded, as the type-14 half beside it does.
    n_hand_5 = sum(1 for sid in hand_rows if sid in records and int(records[sid]["type_code"]) == 5)
    check(cbt[5]["n"] == 287 and cbt[5]["modelled"] == n_hand_5
          and cbt[5]["nothing"] == 287 - n_hand_5 and cbt[14]["modelled"] == n_hand_14
          and cbt[6]["episode-only"] + cbt[6]["episode-refused"] + sum(
              1 for sid in hand_rows if sid in records and int(records[sid]["type_code"]) == 6) == 227,
          f"by type: of 287 Spells the {n_hand_5} with a hand row are modelled and the other "
          f"{287 - n_hand_5} resolve nothing; the type-14 modelled count is the hand rows' own; "
          f"every one of the 227 enchantments is an episode, a refusal or a hand row",
          {k: dict(v) for k, v in cbt.items() if k in (5, 6, 14)})
    check(all(grades[sid] == "modelled" for sid in hand_rows if sid in records) and n_hand >= 50,
          f"every hand row is a corpus row and grades modelled ({n_hand} rows)")

    # ---------------------------------------------------------- section 3
    # THE LABEL TIER (SKILLS-LT, DESKWORK-D4 step 4, the owner's 2026-09-23
    # decision): the plain SERVED rows as generated rows. Client-side counts are
    # exact; the hand-row count is derived from the rows loaded (ENG-7).
    print("\n== 3. the label tier: the plain SERVED set, the gate, the emitted overlay ==")
    plain = skilldesc.plain_served(rep)
    cond = skilldesc.conditional_served(rep)
    check(len(plain) == 131 and len(cond) == 210 and len(plain) + len(cond) == t["SERVED"],
          "341 SERVED = 131 PLAIN (no IF / WHEN / FOR_EACH / WHILE / EXCEPTION / CHANCE) + 210 "
          "conditional -- the orchestrator's count, reproduced", (len(plain), len(cond)))
    cf = collections.Counter(f for sid in cond for f in rep["rows"][sid]["flags"]
                             if f in skilldesc.COMPOUND_FLAGS)
    check(cf == {"IF": 154, "WHEN": 37, "FOR_EACH": 17, "WHILE": 9, "CHANCE": 7, "EXCEPTION": 6},
          "the 210 held back, by the wording a label would drop: IF 154, WHEN 37, FOR_EACH 17, "
          "WHILE 9, CHANCE 7, EXCEPTION 6", dict(cf))
    hand_ids = set(hand_rows)
    # SKILLS-LW (2026-10-07, skills 67): the 210 are FAMILIES by what their NUMBER-bearing
    # sentences are gated on (conditional_reading, our own patterns). MEASURED on 38797:
    # HIT_ONLY 67 (48 not hand rows), NUMBER_UNGATED 45 (41), GATED 98 (89). The triage's
    # 67 / 49 had 438 (a pet clause with no comma: GATED here) and 1403 ("when this attack
    # hits": HIT here) the other way round, and counted four rows NUMBER_UNGATED whose
    # number's own sentence carries "when" / "instead" (884 1340 1395, and 1403).
    fams = collections.Counter(rep["rows"][s]["gate_family"] for s in cond)
    fams_nh = collections.Counter(rep["rows"][s]["gate_family"] for s in cond if s not in hand_ids)
    hitset = skilldesc.hit_gated_served(rep)
    hit_nonattack = sorted(s for s in hitset if s not in hand_ids
                           and rep["rows"][s]["gate_family"] == skilldesc.FAMILY_HIT_ONLY
                           and rep["rows"][s]["type_code"] != skilldesc.ATTACK_TYPE)
    check(fams == {"HIT_ONLY": 67, "NUMBER_UNGATED": 45, "GATED": 98}
          and fams_nh == {"HIT_ONLY": 48, "NUMBER_UNGATED": 41, "GATED": 89}
          and len(hitset) == 112 and not set(hitset) & set(plain) and set(hitset) <= set(cond)
          and all(rep["rows"][s]["gate_family"] is None for s in plain)
          and hit_nonattack == [171, 237, 824, 1374]
          and rep["rows"][1403]["gate_family"] == "HIT_ONLY" and rep["rows"][884]["gate_family"] == "GATED",
          "SKILLS-LW: the 210 by what their numbers are gated on -- HIT_ONLY 67 (48 not hand), "
          "NUMBER_UNGATED 45 (41), GATED 98 (89); hit_gated_served is those 112, PARALLEL to the "
          "plain 131 (disjoint, every plain row reads None); four hit-only rows are SPELLS (171 237 "
          "824 1374); 1403's 'when ... hits' is a hit, 884's 'when' is a predicate (the triage "
          "counted both the other way)", (dict(fams), dict(fams_nh), len(hitset), hit_nonattack))
    # The PLAIN set's pins below read the plain-only emit (`hit_gated=False`, the emitter's
    # --no-hit-gated): SKILLS-LW adds a parallel set and moves none of them. The full emit
    # (`lrows_all`) is pinned after them and is what the overlay holds.
    lrows, excluded, _p = skilldesc.label_rows(rep, records, hand_ids, hit_gated=False)
    lrows_all, excluded_all, _pa = skilldesc.label_rows(rep, records, hand_ids)
    # DESKWORK-D6 (2026-09-26): 167, 192 and 197 are HAND rows now (content/world.toml --
    # areas over time, studies/weapons 42), so the gate excludes them as HAND_ROW and the
    # label set is three rows smaller. The generator's READING of those three descriptions
    # is unchanged, and two known-bad arms below use it as their witness (167's flat Blind,
    # 192's knock-down clause), so they read a second emit with the three lifted out of the
    # hand set; this check pins that the real set differs from it by exactly those three.
    AOT_HAND = {167, 192, 197}
    lrows_lift, _xl, _pl = skilldesc.label_rows(rep, records, hand_ids - AOT_HAND, hit_gated=False)
    check(AOT_HAND <= hand_ids and set(lrows_lift) - set(lrows) == AOT_HAND
          and all((sid, skilldesc.EXCL_HAND_ROW) in excluded for sid in AOT_HAND)
          and all(lrows_lift[sid] == lrows[sid] for sid in lrows),
          "DESKWORK-D6's three hand rows (167 192 197) leave the label set as HAND_ROW and "
          "nothing else moves: the emit with them lifted is the real one plus exactly those three",
          sorted(set(lrows_lift) - set(lrows)))
    tally = collections.Counter(w for _s, w in excluded)
    by_reason = {w: sorted(s for s, ww in excluded if ww == w) for w in tally}
    n_hand_plain = sum(1 for sid in plain if sid in hand_ids)
    check(tally.get("HAND_ROW", 0) == n_hand_plain and n_hand_plain >= 10
          and all(w in skilldesc.EXCLUSIONS for w in tally),
          f"the plain rows a hand row already covers are excluded as HAND_ROW ({n_hand_plain}; 10 "
          f"on 2026-09-23), every reason from the enum", dict(tally))
    # DESKWORK-D6 steps 3-5 (2026-09-27): 56 Soothing Images and 136 Shadow of Fear have HAND
    # rows now (area hexes, studies/weapons 43), so the gate excludes them as HAND_ROW ahead of
    # DURATION_ONLY -- 41 -> 39, and both sit in the HAND_ROW list the check above counts
    check(tally.get("DURATION_ONLY") == 39
          and {56, 136} <= set(by_reason.get("HAND_ROW", ()))
          and by_reason.get("CONDITION_ON_EPISODE") == [113, 2136]
          and by_reason.get("EPISODE_REFUSED") == [926]
          and "CONDITION_RIDER_CLASS" not in by_reason and "CONDITION_RIDER_NO_EPISODE" not in by_reason
          and by_reason.get("PET_ATTACK") == [441]
          and by_reason.get("RECIPIENT_NOT_A_FOE") == [769, 770, 917, 1364, 1468]
          and by_reason.get("RECIPIENT_NOT_AN_ALLY") == [918, 1032, 1354],
          "THE EXCLUSIONS, client-side: 39 duration-only (41 until D6 step 4 gave 56 and 136 hand rows, 2026-09-27); SKILLS-LV split the 6 conditions an "
          "episode inflicts later -- 113 and 2136 stay (ON-STRUCK riders: whoever strikes the wearer), "
          "926 is EPISODE_REFUSED (an on-hit rider whose 5..30 bit-clear duration never opens), 435 "
          "and 1997 ship as on-hit riders and 1041 at its activation through the caster arm; no rider "
          "class without a reader and no rider on a non-episode type on this build; the pet attack "
          "441; 5 at-cast damages / conditions whose target byte is unresolved (769 917 1468), another "
          "ally (770) or self with no area words and no radius (1364); 3 heals byte 1 would hand to "
          "the selected agent (918 1032 1354)", by_reason)
    check(by_reason.get("PERCENT_SLOT") == [292]
          and "CHAIN_REQUIREMENT" not in by_reason
          and by_reason.get("UNMODELLED_CLASS") == [96, 97, 106, 2051, 2100]
          and by_reason.get("HEAL_RECIPIENT_CLASS") == [943, 1262]
          and "SELF_CONFLICT" not in by_reason,
          "THE FIX PASS's EXCLUSIONS after SKILLS-LU (skills 59): 292's percent slot; NO chain "
          "requirement (784 973 1033 ship CHAIN_GATED); 96's corpse, 97's corpse-centred area, 106's "
          "fleshiness, the spirits of 2051 and 2100; the two class heals a person read as NOT "
          "including the caster -- 1262 excludes it, 943 heals only the relieved (287 and 2221 ship "
          "HEAL_PARTY)", by_reason)
    check(len(lrows) == 131 - n_hand_plain - 59 and len(lrows) + len(excluded) == 131
          and 799 in hand_ids and 799 not in lrows,
          f"THE SET: {len(lrows)} label-tier rows = 131 plain - {n_hand_plain} hand - 59 excluded "
          f"(56 on 2026-09-27: D6 step 5's hand row for 799 Beguiling Haze takes it out of the tier, and 56 / 136 move from the 61 excluded to the hand rows; 60 on 2026-09-25 after SKILLS-LV's riders and 1041's activation; 57 on 2026-09-23 after "
          f"SKILLS-LU; 47 after the fix pass, 59 before it); nothing shrinks silently",
          (len(lrows), len(excluded)))
    check(not (set(lrows) & hand_ids) and skilldesc.check_label_rows(lrows, rep, hand_ids, records) == [],
          "no emitted row keys a hand-row id, and the set passes its own checker (records included)")
    arms = {}
    for sid, want in ((292, "percent slot"), (96, "recipient class")):
        why, det, fields, ver = skilldesc.build_label_row(rep["rows"][sid], records[sid], hand_ids)
        forced_rows = {sid: {"fields": fields or {"scale_means": "Heal"}, "type_code": rep["rows"][sid]["type_code"],
                             "tier": "label", "tier_detail": det, "verified": ver}}
        arms[sid] = (why, skilldesc.check_label_rows(forced_rows, rep, hand_ids, records), want)
    check(arms[292][0] == "PERCENT_SLOT" and arms[96][0] == "UNMODELLED_CLASS"
          and all(len(f) == 1 and want in f[0] and str(sid) in f[0] for sid, (_w, f, want) in arms.items()),
          "KNOWN-BAD ARMS (the fix pass): 292 and 96 forced through the gate are each the ONE "
          "fault the checker names -- a percent slot, a recipient class",
          {s: a[1] for s, a in arms.items()})
    # SKILLS-LU: the three consumers' rows carry their marks; each mark STRIPPED is the one fault
    stripped = {}
    for sid, mark, want in ((784, "CHAIN_GATED", "chain requirement"),
                            (183, "AREA_CASTER", "caster-centred area"),
                            (287, "HEAL_PARTY", "INCLUDES_CASTER")):
        r = dict(lrows[sid])
        r["tier_detail"] = [d for d in r["tier_detail"] if d != mark]
        stripped[sid] = (mark in lrows[sid]["tier_detail"],
                         skilldesc.check_label_rows({sid: r}, rep, hand_ids, records), want)
    check(all(had and len(f) == 1 and want in f[0] and str(sid) in f[0]
              for sid, (had, f, want) in stripped.items()),
          "KNOWN-BAD ARMS (SKILLS-LU): 784, 183 and 287 ship WITH their consumer's mark, and each "
          "with the mark stripped is the ONE fault the checker names -- a chain requirement with no "
          "gate, a byte-0 damage outside the caster arm, a class heal without its reading",
          {s: a[1] for s, a in stripped.items()})
    # SKILLS-LV: the pass-2 rows carry their marks; each mark STRIPPED is named, and the
    # rows the gate refused are named when forced in with the consumer's own field
    lv = {}
    for sid, mark, want in ((435, "CONDITION_RIDER_ON_HIT", "CONDITION_RIDER_ON_HIT mark"),
                            (187, "KNOCKDOWN_APPLIED", "KNOCKDOWN_APPLIED"),
                            (167, "CONDITION_FLAT_CONSTANT", "CONDITION_FLAT_CONSTANT")):
        r = dict(lrows_lift[sid])                    # 167: the lifted emit (DESKWORK-D6)
        r["tier_detail"] = [d for d in r["tier_detail"] if d != mark]
        lv[sid] = (mark in lrows_lift[sid]["tier_detail"],
                   skilldesc.check_label_rows({sid: r}, rep, hand_ids - AOT_HAND, records), want)
    r926 = {"fields": {"scale_means": "Bleeding", "condition_rider": "on_hit", "rider_weapon": "any"},
            "type_code": 6, "tier": "label", "tier_detail": ["CONDITION_RIDER_ON_HIT"], "verified": [{"slot": 1}]}
    f926 = skilldesc.check_label_rows({926: r926}, rep, hand_ids, records)
    r2136 = {"fields": {"scale_means": "Blind"}, "type_code": 3, "tier": "label",
             "tier_detail": ["ALL_FOES", "AREA_ADJACENT", "AREA_CASTER"], "verified": [{"slot": 1}]}
    f2136 = skilldesc.check_label_rows({2136: r2136}, rep, hand_ids, records)
    r192 = dict(lrows_lift[192], fields={"scale_means": "Fire damage", "knocks_down": True},
                tier_detail=[d for d in lrows_lift[192]["tier_detail"] if d != "CLAUSE_KNOCKDOWN"] + ["KNOCKDOWN_APPLIED"])
    f192 = skilldesc.check_label_rows({192: r192}, rep, hand_ids - AOT_HAND, records)
    r3425 = dict(lrows[3425], fields={"scale_means": "+ Damage", "knocks_down": True},
                 tier_detail=[d for d in lrows[3425]["tier_detail"] if d != "CLAUSE_KNOCKDOWN"] + ["KNOCKDOWN_APPLIED"])
    f3425 = skilldesc.check_label_rows({3425: r3425}, rep, hand_ids, records)
    check(all(had and f and any(want in x for x in f) and str(sid) in f[0] for sid, (had, f, want) in lv.items())
          and any("never opens" in x for x in f926) and any("at-cast condition" in x for x in f2136)
          and any("timed record" in x for x in f192) and any("knock-down kind qualified" in x for x in f3425),
          "KNOWN-BAD ARMS (SKILLS-LV): 435, 187 and 167 ship WITH their marks and each stripped is "
          "named; 926 forced in as a rider is named for its episode that never opens; 2136 forced in "
          "with AREA_CASTER is named as an on-struck rider shipped at the cast; 192 forced to carry "
          "knocks_down is named for its 9 s shower; 3425 for its qualified 'attacking foes'",
          ({s: a[1] for s, a in lv.items()}, f926, f2136, f192, f3425))
    check(lrows[435]["fields"] == {"bonus_scale_means": "Poison", "condition_rider": "on_hit", "rider_weapon": "physical"}
          and lrows[435]["type_code"] == 19 and records[435]["target"] == 0
          and lrows[1997]["fields"] == {"scale_means": "Weakness", "condition_rider": "on_hit", "rider_weapon": "melee"}
          and lrows[1997]["type_code"] == 6 and records[1997]["target"] == 3
          and lrows[1041]["fields"] == {"bonus_scale_means": "Blind"} and lrows[1041]["type_code"] == 3
          and records[1041]["aoe_range"] == 156.0 and "CLAUSE_UNBLOCKABLE" in lrows[1041]["tier_detail"]
          and all(lrows[s]["fields"].get("knocks_down") is True for s in (187, 231, 294, 784, 1086))
          and all("knocks_down" not in lrows_lift[s]["fields"] for s in (192, 3425))
          and records[192]["duration0"] == 9 and rep["rows"][3425]["knockdown"] == skilldesc.KD_QUALIFIED
          and rep["rows"][926]["slots"][1]["rider"] == skilldesc.RIDER_ON_HIT and records[926]["skill_arguments"] == 2
          and all(rep["rows"][s]["slots"][-1]["rider"] == skilldesc.RIDER_ON_STRUCK for s in (113, 2136)),
          "SKILLS-LV's rows against the records: 435 a Preparation on the caster (byte 0), Poison on "
          "physical attacks; 1997 an Enchantment on an ally (byte 3), Weakness on melee attacks; 1041 "
          "a Stance over 156 with its unblockable clause marked; knocks_down on 187 231 294 784 1086 "
          "and not on 192 (duration 9) or 3425 (a qualified class); 926's rider sentence read on a "
          "bit-clear 5..30 record; 113 and 2136 read as on-struck")
    r97 = dict(lrows[183], tier_detail=["ALL_FOES", "AREA_NEARBY", "AREA_CASTER"])
    f97 = skilldesc.check_label_rows({97: r97}, rep, hand_ids, records)
    r1262 = {"fields": {"scale_means": "Heal"}, "type_code": 5, "tier": "label",
             "tier_detail": ["AREA_ADJACENT", "HEAL_PARTY"], "verified": [{"slot": 1}]}
    f1262 = skilldesc.check_label_rows({1262: r1262}, rep, hand_ids, records)
    check(len(f97) == 1 and "recipient class" in f97[0]
          and len(f1262) == 1 and "INCLUDES_CASTER" in f1262[0],
          "KNOWN-BAD ARMS (SKILLS-LU): 97 forced in with the AREA_CASTER mark is still named for its "
          "corpse (the class fault); 1262 forced in with HEAL_PARTY is named for its EXCLUDES_CASTER "
          "reading", (f97, f1262))
    # RE-AIMED 2026-10-07 (SKILLS-LW): this arm took the FIRST conditional row the gate
    # passes and needed the checker to name it. Since the hit-gated set ships, a passing
    # conditional row may be a legitimate one, so the arm now forces the GATED rows only --
    # 334 alone (a +damage behind "a foe suffering from a condition"), then every GATED row
    # the gate would pass, AS A SET -- and needs each named once for its wording. Still the
    # same claim: a number behind a predicate or an event never reaches the overlay.
    gated_pass = {}
    for sid in cond:
        if rep["rows"][sid]["gate_family"] != skilldesc.FAMILY_GATED or sid in hand_ids:
            continue
        why, det, fields, ver = skilldesc.build_label_row(rep["rows"][sid], records[sid], hand_ids)
        if why is None:
            gated_pass[sid] = {"fields": fields, "type_code": rep["rows"][sid]["type_code"],
                               "tier": "label", "tier_detail": det, "verified": ver}
    bad = dict(lrows_all)
    bad[334] = gated_pass.get(334)
    faults = skilldesc.check_label_rows(bad, rep, hand_ids) if bad[334] else ["334 did not pass the gate"]
    bad_set = {**lrows_all, **gated_pass}
    faults_set = skilldesc.check_label_rows(bad_set, rep, hand_ids, records)
    named = collections.Counter(int(x.split(":")[0]) for x in faults_set if "conditional wording" in x)
    check(len(faults) == 1 and faults[0].startswith("334: conditional wording")
          and len(gated_pass) == 46 and set(named) == set(gated_pass) and set(named.values()) == {1}
          and all(int(x.split(":")[0]) in gated_pass for x in faults_set),
          f"KNOWN-BAD ARM: 334 (a GATED +damage) forced through the gate is the ONE fault the "
          f"checker names; and all {len(gated_pass)} GATED rows the gate would pass (predicate, event, "
          f"count, chance rows), forced in as a set, are each named once for their conditional "
          f"wording and nothing else faults", (faults, len(gated_pass), sorted(gated_pass)[:12],
                                               [x for x in faults_set if "conditional wording" not in x][:4]))
    # ---- SKILLS-LW: the full emit -- the plain rows unmoved, the hit-gated rows pinned
    new = sorted(set(lrows_all) - set(lrows))
    hit_x = collections.defaultdict(list)
    for s, w in excluded_all:
        if s in hitset:
            hit_x[w].append(s)
    check(all(lrows_all[s] == lrows[s] for s in lrows) and set(lrows) <= set(lrows_all)
          and [x for x in excluded_all if x[0] not in hitset] == excluded
          and len(lrows_all) + len(excluded_all) == len(plain) + len(hitset)
          and skilldesc.check_label_rows(lrows_all, rep, hand_ids, records) == [],
          "the full emit = the plain emit, byte for byte on every plain row, PLUS the hit-gated "
          "rows; its exclusions over the plain set are the plain emit's; the arithmetic closes "
          "(rows + excluded = plain + hit-gated); and it passes its own checker with the records",
          (len(lrows_all), len(excluded_all), len(plain), len(hitset)))
    check(new == [163, 195, 196, 215, 296, 328, 336, 338, 355, 358, 360, 383, 391, 393, 400, 402, 404,
                  409, 571, 776, 777, 844, 888, 889, 904, 929, 976, 986, 1022, 1068, 1095, 1133, 1135,
                  1144, 1367, 1402, 1403, 1413, 1415, 1466, 1469, 1474, 1525, 1546, 1547, 1550, 1600,
                  1637, 1694, 1695, 1696, 1753, 1755, 1784, 2015, 2135, 2146, 2202, 2210, 2238]
          and {w: sorted(v) for w, v in hit_x.items()} == {
              "HAND_ROW": [1, 52, 194, 230, 317, 320, 322, 323, 337, 339, 351, 382, 385, 392, 398,
                           780, 781, 782, 858, 1136, 1191, 1551, 2059],
              "DURATION_ONLY": [88, 225, 235, 264, 265, 377, 456, 893, 1344],
              "UNMODELLED_CLASS": [120, 915, 1234, 1814], "PET_ATTACK": [437, 1201, 1206],
              "CONDITION_ON_EPISODE": [1470], "HEAL_RECIPIENT_CLASS": [460],
              "TARGET_REQUIREMENT": [778, 1636], "HIT_NOT_EVALUATED": [171, 237, 824, 1374],
              "LIMITING_CLAUSE": [866], "ENDS_EARLY": [995, 1037, 1514, 1728]},
          "THE FUNNEL (38797): 112 hit-gated (89 not hand) -> 23 hand rows and the older rules' 18 "
          "(9 duration-only, 4 unmodelled classes -- 1814's 'demonic' target among them, 3 pet "
          "attacks, 1470's rider, 460's class heal) leave 71 -> the four new reasons take 11 (778 1636 "
          "'must strike a <state> foe'; 171 237 824 1374 a hit reading on a SPELL; 866's halving; "
          "995 1037 1514 1728 ending early) -> 60 ship. The triage's 68 also had 884 (a predicate), "
          "1814, and those 10 -- 8 rows that over-apply", (new, {w: sorted(v) for w, v in hit_x.items()}))
    t_new = collections.Counter(lrows_all[s]["type_code"] for s in new)
    att = [s for s in new if lrows_all[s]["type_code"] == skilldesc.ATTACK_TYPE]
    prof = collections.Counter(int(records[s]["profession"]) for s in att)
    check(t_new == {14: 43, 5: 11, 3: 4, 6: 1, 7: 1} and prof == {1: 19, 2: 8, 7: 7, 9: 7, 10: 2}
          and {391, 393, 400, 402, 404, 409} <= set(att) and {336, 355, 360} <= set(att),
          "the 60 by type: 43 attacks (Warrior 19, Ranger 8, Assassin 7, Paragon 7, Dervish 2 -- the "
          "Ranger bow set 391 393 400 402 404 409 among them), 11 Spells, 4 Stances, 1 Enchantment "
          "(1755), 1 Signet (296)", (dict(t_new), dict(prof)))
    hg = [s for s in new if skilldesc.DETAIL_HIT_GATED in lrows_all[s]["tier_detail"]]
    cdr = [s for s in new if skilldesc.DETAIL_CONDITIONAL_DROPPED in lrows_all[s]["tier_detail"]]
    pre = [s for s in new if not (set(lrows_all[s]["tier_detail"]) & set(skilldesc.DETAILS))
           - {skilldesc.DETAIL_HIT_GATED, skilldesc.DETAIL_CONDITIONAL_DROPPED}]
    # RE-PINNED 2026-10-07 (SKILLS-LW fix pass, review EV-4): CLAUSE_REMOVAL now reads one
    # qualifier word, so 1753 and 2146 (the caster's own enchantment lost / removed -- a
    # cost) carry it and leave the no-older-mark list: 19 -> 17
    check(all(set(lrows_all[s]["tier_detail"]) & set(skilldesc.DETAILS) for s in new)
          and len(hg) == 42 and hg == [s for s in att if s != 1753]
          and len(cdr) == 35 and len(set(hg) & set(cdr)) == 17
          and pre == [336, 360, 383, 391, 402, 404, 904, 976, 1068, 1144, 1413, 1466, 1474, 1546,
                      1600, 1696, 2015]
          and all("CLAUSE_REMOVAL" in (lrows_all.get(s) or {}).get("tier_detail", ()) for s in (1753, 2146))
          and not any(set(lrows[s]["tier_detail"]) & {skilldesc.DETAIL_HIT_GATED,
                                                      skilldesc.DETAIL_CONDITIONAL_DROPPED} for s in lrows),
          "EVERY one of the 60 carries a mark: HIT_GATED on the 42 hit-only attacks (every attack "
          "but 1753, whose number has no hit clause), CONDITIONAL_DROPPED on the 35 with a number-free "
          "conditional sentence (17 carry both); 17 would carry NO mark without the two (19 before "
          "CLAUSE_REMOVAL read 1753's and 2146's own-enchantment loss), and no plain row carries "
          "either", (len(hg), len(cdr), pre))
    kd_new = sorted(s for s in new if lrows_all[s]["fields"].get("knocks_down"))
    ckd_new = sorted(s for s in new if "CLAUSE_KNOCKDOWN" in lrows_all[s]["tier_detail"])
    check(kd_new == [355] and ckd_new == [163, 296, 358, 777, 844, 1133, 2135]
          and rep["rows"][355]["knockdown_gate"] == skilldesc.GATE_HIT
          and all(rep["rows"][s]["knockdown_gate"] == skilldesc.GATE_OTHER for s in (296, 777, 2135))
          and rep["rows"][163]["knockdown_gate"] == skilldesc.GATE_QUALIFIED
          and records[358]["duration0"] == 2 and records[358]["duration15"] == 4,
          "knocks_down among the 60: 355 alone (its fall behind a bare landing on an attack -- the "
          "positive control); 296 777 2135 keep CLAUSE_KNOCKDOWN on the SENTENCE guard (a fall behind "
          "a predicate); 163 is a qualified fall and, with 844, a timed record; 358's 2..4 s duration "
          "is the older timed-record rule (its conditional sentence is the length, dropped); 1133's is "
          "the caster's own", (kd_new, ckd_new))
    lw_force = {}
    for sid, want in ((866, "LIMITS"), (995, "ENDS"), (778, "use requirement"), (1636, "use requirement"),
                      (171, "non-attack")):
        why, det, fields, ver = skilldesc.build_label_row(rep["rows"][sid], records[sid], hand_ids)
        row_f = {"fields": fields or {"scale_means": skilldesc.means_for(
                     rep["rows"][sid]["slots"][-1]["label"], rep["rows"][sid]["slots"][-1]["detail"])
                     or "+ Damage"},
                 "type_code": rep["rows"][sid]["type_code"], "tier": "label",
                 "tier_detail": det or [skilldesc.DETAIL_CONDITIONAL_DROPPED], "verified": ver}
        lw_force[sid] = (why, skilldesc.check_label_rows({sid: row_f}, rep, hand_ids, records), want)
    check(all(why is not None and any(want in x for x in f) for why, f, want in lw_force.values()),
          "KNOWN-BAD ARMS: 866 (LIMITING_CLAUSE), 995 (ENDS_EARLY), 778 and 1636 (TARGET_REQUIREMENT) "
          "and 171 (HIT_NOT_EVALUATED) are refused by the gate, and each forced in is named by the "
          "checker for that reason", {s: (a[0], a[1]) for s, a in lw_force.items()})
    _g = skilldesc.KD_SENTENCE_GUARD
    try:
        skilldesc.KD_SENTENCE_GUARD = False
        lrows_off, _xo, _po = skilldesc.label_rows(rep, records, hand_ids)
    finally:
        skilldesc.KD_SENTENCE_GUARD = _g
    kd_off = sorted(s for s in lrows_off if lrows_off[s]["fields"].get("knocks_down")
                    and not lrows_all[s]["fields"].get("knocks_down"))
    f_off = {s: skilldesc.check_label_rows({s: lrows_off[s]}, rep, hand_ids, records) for s in kd_off}
    check(kd_off == [296, 777, 2135] and 355 in lrows_all and lrows_off.get(355) == lrows_all[355]
          and all(f and any("conditional knock-down" in x for x in f) for f in f_off.values()),
          "KNOWN-BAD ARM (KD_SENTENCE_GUARD = False): the emitter writes knocks_down on exactly 296 777 "
          "2135 (a Signet felling any foe, an Assassin's fall regardless of allies, a fall on any foe "
          "not only a crippled one) and the checker, guard on, names each; 355 is the same row either "
          "way -- the positive control", (kd_off, f_off))
    strip = {}
    for sid, mark, want in ((391, "HIT_GATED", "HIT_GATED mark"), (402, "CONDITIONAL_DROPPED", "CONDITIONAL_DROPPED mark"),
                            (1068, "CONDITIONAL_DROPPED", "no mark")):
        if sid not in lrows_all:
            # review CD-7: a reader mutation that stops shipping the witness is a NAMED
            # failure of the check below, never a KeyError past the ledger
            strip[sid] = (False, [f"{sid} is not shipped -- no row to strip"], want)
            continue
        r = dict(lrows_all[sid], tier_detail=[d for d in lrows_all[sid]["tier_detail"] if d != mark])
        strip[sid] = (mark in lrows_all[sid]["tier_detail"],
                      skilldesc.check_label_rows({sid: r}, rep, hand_ids, records), want)
    check(all(had and any(want in x for x in f) for had, f, want in strip.values()),
          "KNOWN-BAD ARMS: 391 stripped of HIT_GATED, 402 of CONDITIONAL_DROPPED, and 1068 left with no "
          "mark at all are each named", {s: a[1] for s, a in strip.items()})
    # the generator's READING, counted over the lifted emit (DESKWORK-D6's three hand rows
    # included -- the emitted overlay is these less 167 192 197, pinned above)
    dt = collections.Counter(d for r in lrows_lift.values() for d in r["tier_detail"] if d in skilldesc.DETAILS)
    check(dt == {"AREA_BURST": 3, "AREA_CASTER": 6, "HEAL_PARTY": 2, "CHAIN_GATED": 3,
                 "CHAIN_STEP_ADVANCES": 1, "AREA_ONE_TARGET": 21, "CONDITION_BIT_CLEAR_REFUSED": 1,
                 "CONDITION_FLAT_CONSTANT": 1, "CONDITION_RIDER_ON_HIT": 2, "KNOCKDOWN_APPLIED": 5,
                 "INDETERMINATE_SLOT": 1, "DURATION_UNMODELLED": 9, "CONDITION_UNNUMBERED": 2,
                 "LITERAL_DROPPED": 5, "CLAUSE_MOVE_SPEED": 1, "CLAUSE_KNOCKDOWN": 2,
                 "CLAUSE_SHADOW_STEP": 3, "CLAUSE_INTERRUPT": 2, "CLAUSE_REMOVAL": 3,
                 "CLAUSE_ALSO_CASTER": 3, "CLAUSE_DISABLE": 1, "CLAUSE_DOUBLE_DAMAGE": 1,
                 "CLAUSE_CAST_SPEED": 1, "CLAUSE_RANGE": 4, "CLAUSE_REVEAL": 1, "CLAUSE_UNBLOCKABLE": 1},
          "MARKED, counted: 3 bursts spell_burst covers (187 189 1086), 6 caster-centred areas "
          "(183 188 840 1113 2212 and, SKILLS-LV, 1041's Stance at its activation), 2 party heals "
          "(287 2221), 3 chain-gated non-attacks (784 973 1033), 974's chain step ADVANCING, 21 area "
          "wordings the server reaches one recipient of, SKILLS-LV's 2 on-hit riders (435 1997), 5 "
          "knock-downs APPLIED (187 231 294 784 1086) with 2 still dropped (192's shower would fall "
          "for its 9 s, 3425's 'attacking foes' is a class the server cannot test), 167's Blind now "
          "a FLAT CONSTANT and 1033's Deep Wound the 1 bit-clear refusal (the 1 INDETERMINATE slot), "
          "9 non-episode durations, 2 unnumbered conditions, 5 literal constants, and the dropped "
          "clauses by kind: 3 shadow steps (10 and 4 until B4's Beguiling Haze 799 became a hand "
          "row, studies/skills 62), 2 interrupts, 3 removals, 3 'you and', a disable, a "
          "double damage, 1996's cast and move slows, 4 half ranges, 2212's compass reveal, 1041's "
          "'cannot be blocked'", dict(dt))
    under = sorted(s for s in lrows_lift if set(lrows_lift[s]["tier_detail"]) & set(skilldesc.DETAILS))
    check(len(under) == 48                    # 49 until B4's 799 left the tier (studies/skills 62)
          and sorted(set(lrows_lift) - set(under)) == [117, 191, 220, 286, 293, 959, 1043, 1120, 1404, 1686, 1762]
          and [s for s in sorted(lrows_lift) if "AREA_BURST" in lrows_lift[s]["tier_detail"]] == [187, 189, 1086]
          and [s for s in sorted(lrows_lift) if "AREA_CASTER" in lrows_lift[s]["tier_detail"]] == [183, 188, 840, 1041, 1113, 2212]
          and [s for s in sorted(lrows_lift) if "HEAL_PARTY" in lrows_lift[s]["tier_detail"]] == [287, 2221]
          and [s for s in sorted(lrows_lift) if "CHAIN_GATED" in lrows_lift[s]["tier_detail"]] == [784, 973, 1033]
          and [s for s in sorted(lrows_lift) if "CONDITION_RIDER_ON_HIT" in lrows_lift[s]["tier_detail"]] == [435, 1997]
          and [s for s in sorted(lrows_lift) if "KNOCKDOWN_APPLIED" in lrows_lift[s]["tier_detail"]] == [187, 231, 294, 784, 1086]
          and [s for s in sorted(lrows_lift) if "CLAUSE_KNOCKDOWN" in lrows_lift[s]["tier_detail"]] == [192, 3425]
          and {"AREA_ONE_TARGET", "DURATION_UNMODELLED"} <= set(lrows_lift[192]["tier_detail"])
          and {"AREA_ONE_TARGET", "DURATION_UNMODELLED"} <= set(lrows_lift[197]["tier_detail"]),
          "48 of 59 rows carry a mark (the lifted reading; 45 of the 56 the overlay ships; 49 of 60 until B4's Beguiling Haze 799 became a hand row); the eleven without one are the same single-clause templates "
          "as before SKILLS-LU (every new row rides a consumer that is named); AREA_BURST is exactly "
          "187 189 1086, AREA_CASTER 183 188 840 1041 1113 2212, HEAL_PARTY 287 2221, CHAIN_GATED 784 "
          "973 1033, CONDITION_RIDER_ON_HIT 435 1997, KNOCKDOWN_APPLIED 187 231 294 784 1086 with "
          "CLAUSE_KNOCKDOWN left on 192 and 3425; the areas over time 192 and 197 that spell_burst "
          "refuses say ONE_TARGET + DURATION_UNMODELLED (ENG-2, LT-R7)", sorted(set(lrows_lift) - set(under)))
    check(lrows[187]["fields"] == {"scale_means": "Fire damage", "knocks_down": True}
          and "AREA_BURST" in lrows[187]["tier_detail"]
          and lrows[220]["fields"] == {"bonus_scale_means": "Blind"}
          and lrows[831]["fields"] == {"scale_means": "Attack speed increase",
                                       "bonus_scale_means": "Movement speed increase"}
          and "CLAUSE_DOUBLE_DAMAGE" in lrows[831]["tier_detail"]
          and lrows[434]["fields"] == {"scale_means": "+ Damage"} and lrows[434]["type_code"] == 19
          and lrows[3425]["fields"] == {"scale_means": "+ Damage"}
          and lrows_lift[167]["fields"] == {"scale_means": "Earth damage", "bonus_scale_means": "Blind"}
          and {"AREA_NEAR", "AREA_ONE_TARGET", "CONDITION_FLAT_CONSTANT", "DURATION_UNMODELLED"}
          <= set(lrows_lift[167]["tier_detail"]) and "CONDITION_BIT_CLEAR_REFUSED" not in lrows_lift[167]["tier_detail"]
          and {"CLAUSE_MOVE_SPEED", "CLAUSE_CAST_SPEED"} <= set(lrows[1996]["tier_detail"])
          and "CHAIN_STEP_ADVANCES" in lrows[974]["tier_detail"]
          and "CHAIN_STEP_NOT_ADVANCED" not in lrows[974]["tier_detail"],
          "spot rows: 187 fire (burst), 220 Blind at str2, 831 both speeds + its double damage named, "
          "434 a preparation's +damage, 3425's +holy is the additive '+ Damage', 167 earth + a "
          "bit-clear Blind (a FLAT constant since SKILLS-LV) over an area near a location for 5 s, "
          "1996's dropped slows, 974's chain step ADVANCES (SKILLS-LU)")
    # SKILLS-LU's rows, read off the corpus: the record each consumer keys on
    check(lrows[183]["fields"] == {"scale_means": "Fire damage"} and lrows[183]["type_code"] == 5
          and records[183]["target"] == 0 and records[183]["aoe_range"] == 156.0
          and lrows[840]["fields"] == {"scale_means": "Poison"}
          and {"AREA_CASTER", "DURATION_UNMODELLED", "CLAUSE_ALSO_CASTER"} <= set(lrows[840]["tier_detail"])
          and records[840]["duration0"] == 10
          and {"AREA_CASTER", "CLAUSE_REVEAL"} <= set(lrows[2212]["tier_detail"]) and records[2212]["aoe_range"] == 312.0
          and lrows[287]["fields"] == {"scale_means": "Heal"} and records[287]["aoe_range"] == 5000.0
          and records[2221]["aoe_range"] == 5000.0
          and {"HEAL_PARTY", "CLAUSE_REMOVAL", "CONDITION_UNNUMBERED"} <= set(lrows[2221]["tier_detail"])
          and lrows[784]["fields"] == {"scale_means": "Poison", "knocks_down": True} and records[784]["combo_req"] == 2
          and {"CHAIN_GATED", "KNOCKDOWN_APPLIED"} <= set(lrows[784]["tier_detail"])
          and "CLAUSE_KNOCKDOWN" not in lrows[784]["tier_detail"]
          and records[973]["combo_req"] == 4 and {"CHAIN_GATED", "AREA_ONE_TARGET"} <= set(lrows[973]["tier_detail"])
          and records[1033]["combo_req"] == 1 and lrows[1033]["type_code"] == 10
          and {"CHAIN_GATED", "INDETERMINATE_SLOT", "CONDITION_BIT_CLEAR_REFUSED"} <= set(lrows[1033]["tier_detail"])
          and records[974]["combo"] == 2
          and rep["rows"][287]["template_sha16"] == skilldesc.CLASS_HEAL_READINGS[287][1]
          and rep["rows"][2221]["template_sha16"] == skilldesc.CLASS_HEAL_READINGS[2221][1]
          and rep["rows"][943]["template_sha16"] == skilldesc.CLASS_HEAL_READINGS[943][1]
          and rep["rows"][1262]["template_sha16"] == skilldesc.CLASS_HEAL_READINGS[1262][1],
          "SKILLS-LU's rows against the records: 183 fire from a byte-0 Spell over 156; 840's Poison "
          "with its flat 10 s and its 'you and' marked; 2212 over 312 with its compass clause marked; "
          "287 and 2221 heal over 5000 (2221's cure of Burning marked twice); 784 must follow a lead "
          "(2), 973 an off-hand (4), 1033 a dual (1) -- each CHAIN_GATED; 974 counts as an off-hand "
          "(combo 2); and the four class-heal READINGS still match their templates' digests on this "
          "build (a changed template voids the reading and the row falls back to the exclusion)")
    types = collections.Counter(r["type_code"] for r in lrows.values())
    check(set(types) <= {3, 4, 5, 6, 7, 10, 14, 19} and types[5] >= 20 and types[6] == 1 and types[19] == 2,
          "the shipped types: Stances, Hexes, Spells (20+), Signets, Skills, attacks, two "
          "Preparations (434, 435) and ONE Enchantment (1997, SKILLS-LV's rider) -- no Shout, no pet "
          "attack, no Glyph", dict(types))
    build = skilltable.build_of(data)
    check(build == 38797, "the build stamp is derived from the image's bytes: 38797", build)
    with tempfile.TemporaryDirectory() as tmp:
        import textrec
        p1, p2 = os.path.join(tmp, "a.toml"), os.path.join(tmp, "b.toml")
        digest = skilldesc.template_digest(texts)
        # SKILLS-LW: the emit is the FULL set (plain + hit-gated), what --emit-labels writes
        skilldesc.emit_labels(lrows_all, excluded_all, build, exe, p1, plain, dat=textrec.DEFAULT_DAT,
                              digest=digest, hit_gated=hitset)
        skilldesc.emit_labels(lrows_all, excluded_all, build, exe, p2, plain, dat=textrec.DEFAULT_DAT,
                              digest=digest, hit_gated=hitset)
        b1, b2 = open(p1, "rb").read(), open(p2, "rb").read()
        with open(p1, "rb") as fh:
            table = tomllib.load(fh)
        se = table["skill_effect"]
        check(b1 == b2 and len(se) == len(lrows_all) and set(map(int, se)) == set(lrows_all)
              and f"# rows: {len(lrows_all)} label-tier skill_effect rows = {len(plain)} plain SERVED".encode()
              in b1 and f"+ {len(hitset)} hit-gated SERVED".encode() in b1,
              "the overlay is DETERMINISTIC (two emits, identical bytes) and holds exactly the set; "
              "its header counts the plain and the hit-gated candidates")
        check(all(r["provenance"]["source"] == "client-table"
                  and r["provenance"]["extractor"] == "toolkit/clientscan/skilldesc.py"
                  and r["provenance"]["build"] == 38797 and r["tier"] == "label"
                  and r["provenance"]["verified"] for r in se.values()),
              "every row: source client-table, the extractor, build 38797, tier label, a slot record")
        strings = skilldesc.overlay_strings(table)
        check(skilldesc.text_leak(table) == []
              and max(len(s) for s in strings) <= skilldesc.OVERLAY_MAX_STRING,
              f"NO TEXT: all {len(strings)} string values are in OVERLAY_VOCABULARY and none is "
              f"longer than its longest token ({skilldesc.OVERLAY_MAX_STRING})",
              skilldesc.text_leak(table)[:5])
        import content
        w = content.load(vault_dir=tmp)
        lab = skilldesc.loaded_label_rows(w)
        hnd = skilldesc.hand_rows(w)
        check(set(lab) == set(lrows_all) and set(hnd) == hand_ids and not w.dropped
              and all(w.rows("skill_effect")[str(s)]["tier"] == "label" for s in lrows_all),
              "content.load takes the overlay as the vault: the label rows load under the hand "
              "rows, and hand_rows() / loaded_label_rows() split them by tier")
        g2 = skilldesc.census(records, hnd, labels=lab)
        c2 = collections.Counter(g2.values())
        check(c2["label-only"] == len(lrows_all) and c2["modelled"] == g["modelled"]
              and all(g2[s] == grades[s] for s in records if s not in lab),
              "the census grades a label row 'label-only', never 'modelled', and nothing else moves",
              dict(c2))
        # The overlay on disk must equal a fresh emit. DEFAULT: the vault's own file --
        # the one every server on this machine loads. On a BRANCH whose gate has moved
        # (SKILLS-LU) the vault is stale until the merge regenerates it, so the check may
        # be pointed at an explicit emit with RURIK_SKILL_LABELS=<path>; it names which
        # file it read, and the default stays the vault, never a branch's scratch copy.
        #
        # WHICH fresh emit (the 38888 regen, 2026-09-28): the one FROM THE EXE AND DAT
        # THE FILE'S OWN HEADER DECLARES. The pinned emit above (b1) is build 38797 and
        # stays asserted exactly; the vault's file may be another registered build's
        # emit (`skilldesc.py --exe X --dat Y --emit-labels`), and comparing that with
        # b1 is a FAIL the file did not earn. Nothing in the header is trusted: the
        # build is re-derived from the named exe's bytes (a non-pristine image is a
        # FAIL by name), the templates digest is recomputed from the named dat, the
        # build must be the BULK skills table's one build (repo + vault, overrides/
        # excluded -- stricter than the emitter's ENG-7, which counts the overrides'
        # stamps too; see bulk_builds below), and then the whole file must equal the emit byte for byte. When
        # the header names the pinned exe and DEFAULT_DAT verbatim, that emit IS b1.
        # MEASURED 2026-09-28: the 38888 pipeline (corpus + analyse + emit) is ~7 s.
        explicit = os.environ.get("RURIK_SKILL_LABELS", "").strip()
        disk = Path(explicit) if explicit else skilldesc.default_labels_path()
        where = "RURIK_SKILL_LABELS" if explicit else "the vault"
        HEADER_KEYS = ("exe", "build", "dat", "templates_sha256")

        def overlay_header(blob):
            """exe / build / dat / templates_sha256 as the generated header DECLARES them."""
            hdr = {}
            for line in blob.decode("utf-8", "replace").splitlines():
                if not line.startswith("# "):
                    break
                key, sep, val = line[2:].partition(": ")
                if sep and key in HEADER_KEYS:
                    hdr[key] = val.split(" ", 1)[0] if key in ("build", "templates_sha256") else val
            return hdr

        _fresh, _exe_build = {}, {}

        def exe_build(path):
            if path not in _exe_build:
                with open(path, "rb") as fh:
                    _exe_build[path] = skilltable.build_of(fh.read())
            return _exe_build[path]

        def fresh_emit(hexe, hdat):
            """(digest, bytes, checker faults) of a fresh emit from this exe + dat,
            the path `skilldesc.main --exe --dat --emit-labels` takes; cached."""
            if (hexe, hdat) not in _fresh:
                if hexe == str(exe) and hdat == str(textrec.DEFAULT_DAT):
                    _fresh[(hexe, hdat)] = (digest, b1, [])       # the pinned emit, same strings
                else:
                    r2, t2, ix2, _e2, _w2 = skilldesc.load_corpus(hexe, hdat)
                    try:
                        hand2 = skilldesc.hand_rows()
                        rep2 = skilldesc.analyse(r2, t2, hand2)
                        rows2, excl2, plain2 = skilldesc.label_rows(rep2, r2, set(hand2))
                        bad2 = skilldesc.check_label_rows(rows2, rep2, set(hand2), r2)
                        d2 = skilldesc.template_digest(t2)
                        p3 = os.path.join(tmp, "header_emit.toml")
                        skilldesc.emit_labels(rows2, excl2, skilltable.build_of(ix2.pe.data), hexe, p3,
                                              plain2, dat=hdat, digest=d2,
                                              hit_gated=skilldesc.hit_gated_served(rep2))
                        _fresh[(hexe, hdat)] = (d2, open(p3, "rb").read(), bad2)
                    finally:
                        ix2.close()
            return _fresh[(hexe, hdat)]

        # The SKILLS TABLE clause is keyed on the BULK table's build -- the rows the repo
        # and the vault's content/ load, with no overrides/ and no RURIK_CONTENT_EXTRA
        # merged over them -- never on every build stamp that is loaded. MEASURED
        # 2026-09-28: the full load on the 38797 vault carries {38797, 38888}, because
        # content/overrides/skills_38888.toml stamps 14 rows 38888 (SLICE-H17b), so
        # "the header's build is one of the loaded builds" could not refuse a 38888
        # overlay on a 38797 bulk table -- the half-swapped state this regen can
        # leave. The bulk load reads {38797} (1333 rows) there and {38888} (1334) on
        # the post-swap vault. Not exactly one build is itself a FAIL by name.
        bulk_builds = skilldesc.skills_table_builds(_content.load(
            overrides_dir=os.path.join(tmp, "no_overrides"), extra_dirs=[]))

        def disk_overlay_faults(blob):
            """Every reason this file is not a fresh emit of what its header declares,
            each named; [] when it is."""
            hdr = overlay_header(blob)
            missing = [k for k in HEADER_KEYS if k not in hdr]
            if missing:
                return [f"HEADER: lacks {missing}"]
            hexe, hdat = hdr["exe"], hdr["dat"]
            if not os.path.isfile(hexe) or not os.path.isfile(hdat):
                return [f"FILES: the header names exe {hexe} / dat {hdat}, not both files"]
            hb = exe_build(hexe)
            if hb is None:
                return [f"NOT PRISTINE: {hexe}'s sha256 matches no registered pristine image "
                        f"in clientscan/pinned.py -- no honest build stamp exists"]
            out = []
            if hdr["build"] != str(hb):
                out.append(f"BUILD: the header says {hdr['build']}, the exe's bytes say {hb}")
            if len(bulk_builds) != 1:
                out.append(f"SKILLS TABLE: the bulk skills table (repo + vault, no overrides) "
                           f"carries builds {sorted(bulk_builds)}, not exactly one -- no build to "
                           f"pair the overlay with")
            elif hb not in bulk_builds:
                out.append(f"SKILLS TABLE: build {hb} is not the bulk skills table's "
                           f"{sorted(bulk_builds)} (repo + vault, overrides/ excluded; the "
                           f"consumers read a label row's numbers from THAT table)")
            d2, fbytes, bad2 = fresh_emit(hexe, hdat)
            if bad2:
                out.append(f"CHECKER: the fresh rows fail check_label_rows: {bad2[:3]}")
            if hdr["templates_sha256"] != d2:
                out.append(f"DIGEST: the header's templates_sha256 {hdr['templates_sha256'][:16]} is "
                           f"not {hdat}'s recomputed {d2[:16]}")
            want = TEMPLATES_SHA256_BY_BUILD.get(hb)
            if want is None:
                out.append(f"PAIR: no registered templates digest for build {hb} -- measure its "
                           f"own exe + archive and add the TEMPLATES_SHA256_BY_BUILD row")
            elif d2 != want:
                out.append(f"PAIR: {hdat} under build {hb}'s exe digests {d2[:16]}, not build "
                           f"{hb}'s registered {want[:16]} -- the archive is not that build's")
            if blob != fbytes:
                out.append("BYTES: the file differs from a fresh emit of its own exe + dat")
            return out

        if disk.is_file():
            blob = disk.read_bytes()
            hdr = overlay_header(blob)
            faults = disk_overlay_faults(blob)
            check(faults == [],
                  f"the overlay ON DISK ({where}: {disk}) is byte-identical to a fresh emit FROM THE "
                  f"EXE AND DAT ITS OWN HEADER DECLARES (build {hdr.get('build')}: re-derived from "
                  f"that exe's bytes, templates digest recomputed, the BULK skills table's one "
                  f"build) -- "
                  f"regenerated, not hand-edited; a mismatch means `python toolkit/clientscan/"
                  f"skilldesc.py --exe <exe> --dat <dat> --emit-labels` is owed (at the merge, "
                  f"into the vault)", faults)
            # SKILLS-LW fix pass (review CD-4): the emitter's --no-hit-gated flag, driven
            # through main() -- the CLI path, not label_rows -- with the header's own exe +
            # dat. It writes the plain set alone: exactly the full emit's rows that carry
            # neither SKILLS-LW mark (the two marks name the set), each row equal to its
            # full-emit row, and a header with no hit-gated count. KNOWN-BAD ARM: the same
            # call WITHOUT the flag writes the full set, byte-identical to the in-process
            # fresh emit -- so a main() that ignored the flag reddens the first check. A
            # DIAGNOSTIC emit, not a revert: the suite pins the full set. Two pipelines.
            if all(k in hdr for k in HEADER_KEYS) and not any(
                    f.startswith(("HEADER:", "FILES:", "NOT PRISTINE:", "SKILLS TABLE:")) for f in faults):
                import contextlib
                import io
                pf, pn = os.path.join(tmp, "cli_full.toml"), os.path.join(tmp, "cli_nohit.toml")
                base = ["--exe", hdr["exe"], "--dat", hdr["dat"], "--emit-labels"]
                with contextlib.redirect_stdout(io.StringIO()):
                    rc_f = skilldesc.main(base + [pf])
                    rc_n = skilldesc.main(base + [pn, "--no-hit-gated"])
                bf = open(pf, "rb").read() if rc_f == 0 and os.path.isfile(pf) else b""
                bn = open(pn, "rb").read() if rc_n == 0 and os.path.isfile(pn) else b""
                tf = tomllib.loads(bf.decode("utf-8")).get("skill_effect", {}) if bf else {}
                tn = tomllib.loads(bn.decode("utf-8")).get("skill_effect", {}) if bn else {}
                lw_marks = {skilldesc.DETAIL_HIT_GATED, skilldesc.DETAIL_CONDITIONAL_DROPPED}
                plain_ids = {s for s, r in tf.items() if not set(r.get("tier_detail") or ()) & lw_marks}
                check(rc_n == 0 and tn and set(tn) == plain_ids and all(tn[s] == tf[s] for s in tn)
                      and len(tn) < len(tf) and b"hit-gated SERVED" not in bn,
                      f"the emitter's --no-hit-gated (main(), build {hdr.get('build')}'s own exe + "
                      f"dat) writes the plain set alone: {len(tn)} rows, exactly the full emit's rows "
                      f"carrying neither HIT_GATED nor CONDITIONAL_DROPPED, each row unchanged, and "
                      f"no hit-gated count in its header",
                      (rc_n, len(tn), len(plain_ids), sorted(set(tn) ^ plain_ids)[:8]))
                check(rc_f == 0 and bf == fresh_emit(hdr["exe"], hdr["dat"])[1] and len(tf) > len(tn),
                      f"KNOWN-BAD ARM: the same main() call WITHOUT --no-hit-gated writes the full set "
                      f"({len(tf)} rows), byte-identical to the in-process fresh emit of that exe + dat",
                      (rc_f, len(tf), len(tn)))
            else:
                LEDGER.skip("the --no-hit-gated CLI emit (2 checks)",
                            f"the on-disk header names no usable exe + dat of the bulk table's build "
                            f"({[f.split(':')[0] for f in faults]}) -- the fault above names it")
            # KNOWN-BAD ARMS on the header, each named: all read the cache above (no reload)
            if faults == [] and all(k in hdr for k in HEADER_KEYS):
                txt = blob.decode("utf-8")
                other = 38888 if hdr["build"] == "38797" else 38797
                arm_b = txt.replace(f"# build: {hdr['build']} ", f"# build: {other} ", 1).encode("utf-8")
                arm_d = txt.replace(hdr["templates_sha256"], "0" * 64, 1).encode("utf-8")
                fake = os.path.join(tmp, "not_pristine.exe")
                with open(fake, "wb") as fh:
                    fh.write(b"MZ" + b"\0" * 1022)
                arm_x = txt.replace(f"# exe: {hdr['exe']}\n", f"# exe: {fake}\n", 1).encode("utf-8")
                fb, fd, fx = (disk_overlay_faults(arm_b), disk_overlay_faults(arm_d),
                              disk_overlay_faults(arm_x))
                check(any(f.startswith("BUILD:") for f in fb) and not any(f.startswith("BUILD:") for f in fd),
                      f"KNOWN-BAD ARM: the header's build typed as {other} is the BUILD fault by name "
                      f"(the stamp is re-derived, never read)", fb)
                check(any(f.startswith("DIGEST:") for f in fd) and not any(f.startswith("DIGEST:") for f in fb),
                      "KNOWN-BAD ARM: a zeroed templates_sha256 is the DIGEST fault by name", fd)
                check(len(fx) == 1 and fx[0].startswith("NOT PRISTINE:"),
                      "KNOWN-BAD ARM: a header naming a non-pristine image is the NOT PRISTINE fault, "
                      "and nothing is emitted from it", fx)
            # KNOWN-BAD ARM, BOTH vaults: a genuine fresh emit of the OTHER registered build
            # of this regen (its own exe + dat, header and bytes self-consistent) over this
            # bulk table is the SKILLS TABLE fault and nothing else -- the clause live in
            # both directions (38888 labels on the 38797 table; 38797 labels on the 38888
            # table). On the 38797 vault this costs one 38888 pipeline (MEASURED ~7 s); on
            # the 38888 vault the other build's emit is the pinned emit b1, free.
            # THE OTHER BUILD IS THE PIN on any regenerated vault, and the newest regen
            # on the pin's own (2026-10-01: a third regen build, 38974, made 'the other of
            # two' ambiguous; on the 38888 vault this was already 38797).
            pair = tuple(sorted(TEMPLATES_SHA256_BY_BUILD))
            only = next(iter(bulk_builds)) if len(bulk_builds) == 1 else None
            obuild = (None if only not in pair else
                      pair[0] if only != pair[0] else pair[-1])
            if obuild is None:
                check(False, f"KNOWN-BAD ARM (other build): the bulk skills table's builds "
                             f"{sorted(bulk_builds)} are not exactly one of {pair} -- no other "
                             f"build to emit")
            else:
                try:
                    if obuild == build:
                        oexe, odat = str(exe), str(textrec.DEFAULT_DAT)
                    else:
                        import pinned
                        oexe = pinned.find(build=obuild)[0]
                        odat = os.path.join(os.path.dirname(oexe), "Gw.dat")
                    ofaults = (disk_overlay_faults(fresh_emit(oexe, odat)[1])
                               if os.path.isfile(odat) else [f"no dat at {odat}"])
                except SystemExit as e:
                    ofaults = [f"pinned.find({obuild}) refused: {str(e).splitlines()[0]}"]
                check(len(ofaults) == 1 and ofaults[0].startswith("SKILLS TABLE:"),
                      f"KNOWN-BAD ARM: a fresh emit of build {obuild} (its own exe + dat) over the "
                      f"bulk skills table of build {sorted(bulk_builds)} is the SKILLS TABLE fault, "
                      f"alone and by name", ofaults)
            # THE PAIR, both vaults. The registry row for the pinned build is the pinned
            # emit's own digest (live: a wrong row reddens here, not only on a swap), and a
            # MIXED pair -- the pinned 38797 exe over the 38888 snapshot's archive, a
            # self-consistent file whose header and bytes agree -- is the PAIR fault by name
            # (on the 38888 vault the SKILLS TABLE fault rides beside it). One extra pipeline.
            check(digest == TEMPLATES_SHA256_BY_BUILD.get(build),
                  f"the registered templates digest for the pinned build {build} is its own exe + "
                  f"archive's recomputed digest", f"{digest[:16]} vs "
                  f"{(TEMPLATES_SHA256_BY_BUILD.get(build) or 'NO ROW')[:16]}")
            try:
                import pinned
                mdat = os.path.join(os.path.dirname(pinned.find(build=38888)[0]), "Gw.dat")
                mfaults = (disk_overlay_faults(fresh_emit(str(exe), mdat)[1])
                           if os.path.isfile(mdat) else [f"no dat at {mdat}"])
            except SystemExit as e:
                mfaults = [f"pinned.find(38888) refused: {str(e).splitlines()[0]}"]
            check(any(f.startswith("PAIR:") for f in mfaults)
                  and not any(f.startswith(("BYTES:", "DIGEST:", "BUILD:")) for f in mfaults),
                  "KNOWN-BAD ARM: a MIXED pair (the pinned 38797 exe over the 38888 archive), "
                  "self-consistent in header and bytes, is the PAIR fault by name -- the archive "
                  "is bound to the exe's build, not only the exe", mfaults)
        elif explicit:
            # the fix pass (ENG-D4C-9): a mistyped explicit path is a FAIL, not a
            # declared skip -- the skip is for the vault's file being absent only
            check(False, f"RURIK_SKILL_LABELS names {disk}, which is not a file -- the explicit "
                         f"path exists to make the on-disk check bite on a branch, so its "
                         f"absence is a failure, never a skip")
        else:
            LEDGER.skip("the overlay on disk (1 check)",
                        f"{disk} absent -- `python toolkit/clientscan/skilldesc.py --emit-labels`")
    ix.close()

sys.exit(LEDGER.verdict())
