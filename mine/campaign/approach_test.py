#!/usr/bin/env python3
"""ONO-134. Choose C1 instead of D4 and extend the Glassworks one deed at a time."""
import json
import sys
from importlib.metadata import version
from pathlib import Path

if __package__:
    from .playtest import BUILD, E, MINE, ROM, digest
    from .tenders_test import boot, sample
else:
    from playtest import BUILD, E, MINE, ROM, digest
    from tenders_test import boot, sample


LAMPS = MINE.parent / "acceptance/undertaking-bell/release/f942cd2e/visits/journals/lamps.sav"
C1, C2, C3, C4, D3, D4 = 26, 27, 28, 29, 41, 42
TAKE = E["OP_REVIEW"] + E["ACT_BLOCK"]


def accounts(t):
    fields = ("seed", "turn", "cash", "receipts", "expenses", "rng", "where")
    return dict({k: t.r(k) for k in fields},
                lots=[i for i in range(E["TOWN_SIZE"]) if t.r("blocks", i // 8) & (1 << (i % 8))],
                districts=[t.r("city_data", i) for i in range(8)],
                support=[t.r("votes", i) for i in range(E["WARDS"])],
                spent=t.lease(E["DISTRICT"], "spent"))


def inspect(t, cell):
    t.point(cell, town=True)
    t.key("a", "BLOCK")
    assert t.u("ref") == cell, t.dump()


def survey(t):
    # An unleased workshop, a canal and a diagonal from the owned workshop.
    for cell, name, words in ((70, "unleased", "Lease the workshop first"),
                              (58, "canal", "Cross at either bridge"),
                              (D3, "corner", "No shared boundary")):
        inspect(t, cell)
        assert t.find(TAKE) is None and t.find(E["OP_ACTION"] + E["ACT_BLOCK"]) is None
        assert (t.find("PG_APPROACH", cell) is not None) == (cell == D3)
        sample(t, name, words)
        t.back("TOWN")
        assert t.u("city") == cell
    t.point(C1, town=True)
    t.key("left", "TOWN")
    assert t.u("city") == C1
    sample(t, "west-edge", "C1 Harrow Avenue")
    inspect(t, C1)
    assert t.options()[:2] == [(E["OP_LOCATE"], D4), (E["PG_APPROACH"], C1)], t.dump()
    assert t.find(TAKE) is None
    sample(t, "destination", "C1", "No shared boundary", "Find open front D4", "Plan approach")


def plan(t, first, cost):
    t.check("APPROACH")
    assert t.u("ref") == C1
    assert t.options()[0] == (E["PG_BLOCK"], first), t.dump()
    # The shortest possible route runs due west. Look at the printed list
    # separately from both the menu targets and the destination heading.
    count = first - C1 + 1
    chain = " > ".join(f"C{i}" for i in range(count, 0, -1))
    assert t.lines()[6] == chain, t.dump()
    assert ("Mark goal" in t.lines()[16]) == (first != C1)
    length = "1 block 1 shift" if count == 1 else f"{count} blocks {count} shifts"
    sample(t, f"plan-{count}", "APPROACH TO C1", f"Held edge C{count+1}", length,
           f"Inspect C{count} ${cost}", f"Mark next block C{count}")


def review(t, cell, cost):
    t.key("a", "BLOCK")
    assert t.u("ref") == cell and t.options()[0] == (TAKE, cell), t.dump()
    assert f"Take block ${cost}" in " ".join(t.lines()[11].split()), t.dump()
    t.key("a", "CONFIRM")
    assert t.u("arg") == cell and t.u("code") == E["ACT_BLOCK"]
    assert t.options()[0][0] == E["OP_ACCEPT"]


def tacks(t):
    """Read hardware sprites, not the lot list behind the page."""
    obj = t.m[0xfe00:0xfea0]
    return sorted((x, y, tile % 2) for y, x, tile, attr in zip(*[iter(obj)]*4)
                  if y and 82 <= tile <= 85 and (attr & 7) == 2)


def street_row(t):
    at = 0x9c00 + 3 * 32 + 1  # city plan, C1 to C4, both VRAM planes
    return [(t.m[0, at+i], t.m[1, at+i]) for i in range(4)]


def extend(t):
    t.resume(22)
    assert t.page == "TOWN" and t.r("seed") == 0x51A7 and t.address(0) == C4
    opened = accounts(t)
    assert opened["lots"] == [16, 30] and opened["cash"] == 61
    assert not tacks(t)
    t.overlay()
    plain = street_row(t)
    t.overlay()
    survey(t)
    t.nav("APPROACH", C1)
    for cell, label in ((C3, "C3"), (C1, "C1")):
        t.pick("OP_LOCATE", cell, "TOWN")
        assert t.u("city") == cell
        sample(t, "mark-"+label, label+" Harrow Avenue", "Amber pins to C1")
        assert tacks(t) == [(12, 67, 1), (36, 67, 0), (60, 67, 0)], tacks(t)
        t.overlay(gap=-1)
        ribbon = street_row(t)
        assert not tacks(t)
        assert ribbon[3] == plain[3] and ribbon[1] == ribbon[2] != ribbon[0], ribbon
        assert all(ribbon[i] != plain[i] for i in range(3)), (ribbon, plain)
        sample(t, "ribbon-"+label, "Survey to C1")
        t.overlay(gap=1)
        assert tacks(t) == [(12, 67, 1), (36, 67, 0), (60, 67, 0)]
        t.back("APPROACH")
        assert t.u("ref") == C1
    t.key("down", "APPROACH")
    assert t.u("cursor") == 0
    review(t, C3, 11)
    sample(t, "unsigned", "C3 Harrow Avenue", "Take the block $11", "Sign deed", "Decline")
    t.back("BLOCK")
    assert t.u("ref") == C3
    t.back("APPROACH")
    assert t.u("ref") == C1
    t.back("BLOCK")
    assert t.u("ref") == C1 and t.u("cursor") == t.find("PG_APPROACH", C1)
    t.back("TOWN")
    assert t.u("city") == C1 and accounts(t) == opened
    sample(t, "cancelled", "C1 Harrow Avenue", "House $61")
    assert not tacks(t)
    t.overlay()
    assert street_row(t) == plain
    t.overlay()

    inspect(t, C1)
    t.nav("APPROACH", C1)
    purchases = []
    before = opened
    for cell, cost, rent in ((C3, 11, "$2 to $4"), (C2, 9, "$4 to $4"), (C1, 11, "$4 to $5")):
        label = f"C{cell-C1+1}"
        plan(t, cell, cost)
        assert rent in t.lines()[11] and ("+1 support" in t.lines()[11]) == (cell == C1)
        review(t, cell, cost)
        sample(t, label+"-quote", label, f"Take the block ${cost}", f"Ward rents {rent} / shift",
               "Allow one shift.", "Sign deed")
        assert accounts(t) == before
        t.key("a", "BLOCK")
        after = accounts(t)
        assert t.u("ref") == cell and t.find(TAKE) is None
        assert after["lots"] == sorted(before["lots"] + [cell])
        assert after["districts"][0] == before["districts"][0] + 1
        assert after["districts"][1:] == before["districts"][1:]
        assert after["turn"] == before["turn"] + 1
        assert after["support"][0] == before["support"][0] + (cell == C1)
        # Rents and other shifts settle on the same tick. The workshop's
        # capital account isolates the cost of this deed from that cash flow.
        assert after["spent"] - before["spent"] == t.r("act_cost") == cost
        assert after["cash"] == after["receipts"] - after["expenses"]
        t.events.append([t.p.frame_count, "BLOCK", cell, after["turn"], after["cash"]])
        purchases.append(dict(address=label, cost=cost, after=after))
        sample(t, label+"-signed", label, "Ours")
        t.back("APPROACH")
        assert t.u("ref") == C1 and accounts(t) == after
        before = after
    sample(t, "arrived", "Goal held C1")
    assert t.find("PG_BLOCK") is None and t.find(TAKE) is None
    t.back("BLOCK")
    assert t.u("ref") == C1 and t.find("PG_APPROACH") is None
    assert after["support"][0] == 3 and after["cash"] == 51
    t.back("TOWN")
    t.save()
    assert accounts(t) == after
    return dict(opened=opened, purchases=purchases, saved=after)


def reload(t, saved):
    t.resume(saved["turn"])
    assert accounts(t) == saved
    inspect(t, C1)
    assert t.find("PG_APPROACH") is None and t.find(TAKE) is None
    sample(t, "restored-goal", "C1 Harrow Avenue", "Support 3/5 Ours")
    return dict(restored=accounts(t))


def qualify(folder):
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    source = json.loads(LAMPS.with_suffix(".json").read_text())
    assert digest(LAMPS) == source["save_sha256"]
    route = boot(folder / "route", LAMPS, extend)
    restored = boot(folder / "reload", folder / "route/journal.sav", reload, route["saved"])
    assert restored["loaded_sha256"] == route["saved_sha256"]
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    return dict(rom_sha256=hashes[0], symbols_sha256=hashes[1], pyboy=version("pyboy"),
                source=str(LAMPS.relative_to(MINE.parent)), route=route, reload=restored)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable cartridge assertions")
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "approach-run"
    trial = qualify(out)
    (out / "approach.json").write_text(json.dumps(trial, indent=2) + "\n")
    print("PASS", trial["rom_sha256"], "C3, C2 and C1 signed and restored for $31 in three shifts")
