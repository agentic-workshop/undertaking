#!/usr/bin/env python3
"""Compare all four workshops before and after fitting out the same House.

All changes, including the journals at the fork and after installation, use
the cartridge controls. Both comparison runs take the same orders and the
same shift. A separate branch tests recovery from a shortfall and closure.
Only the upgraded House then stands for Council.
"""
import hashlib
import json
from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path

from playtest import BUILD, E, ROM, Run, digest


NAMES = ("Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal")
CINDER, SALT, ICHOR, GLASS, TONIC, COIL, SEAL = range(7)
RECIPES = ((CINDER, SALT), (SALT, ICHOR), (GLASS, CINDER), (COIL, TONIC))
PLATES = (("Twin mould", 16, GLASS), ("Cutting wheel", 9, TONIC),
          ("Twin phial", 18, GLASS), ("Cold still", 9, COIL),
          ("Governor", 12, GLASS), ("Scrap press", 14, COIL),
          ("Proof die", 10, SEAL), ("Crown stamp", 12, COIL))
REVIEW = E["OP_REVIEW"] + E["ACT_FIT"]
WORKS = E["DISTRICT"]


def books(t):
    fields = ("seed", "turn", "rng", "cash", "receipts", "expenses", "debt",
              "agitation", "research", "crafted", "leverage", "press")
    return dict(inventory=[t.r("inventory", i) for i in range(7)],
                spent=[t.lease(WORKS + w, "spent") for w in range(4)],
                **{field: t.r(field) for field in fields})


def objects(t):
    # The first five slots belong to the ordinary cursor and map markers.
    # Ignore the glint's palette phase when comparing sprite placements.
    oam = t.m[0xfe00:0xfea0]
    return tuple(tuple(oam[i:i+3]) for i in range(20, 160, 4)
                 if 8 < oam[i] < 160 and 0 < oam[i+1] < 168)


def picture(t, label):
    t.capture(label)
    t.captures[label].update(ref=t.u("ref"), leaf=t.u("leaf"), fittings=t.r("press"),
                             rank=t.r("research"), objects=len(objects(t)))


def lock(t, index, reason, page, ref=0):
    before = books(t)
    t.pick(REVIEW, index, "CONFIRM")
    assert t.u("code") == E["ACT_FIT"] and t.u("arg") == index
    assert t.find("OP_ACCEPT") is None and t.find("PG_" + page, ref) == 0
    picture(t, "locked-" + reason)
    t.key("a", page)
    assert t.u("ref") == ref and books(t) == before, t.dump()
    picture(t, "remedy-" + reason)
    if page == "SHIFT":
        t.act("WORK")
        assert t.r("cash") >= PLATES[index][1]
    elif page == "UPKEEP":
        t.act("REPAIR", ref)
        assert not t.lease(ref, "fault") and t.r("cash") < before["cash"]
    elif page == "WARD":
        # Opening another offer must never revive the discarded quote.
        t.pick(E["OP_REVIEW"] + E["ACT_BUY"], WORKS + ref, "CONFIRM")
        t.back("WARD")
    t.back("SOCKET")
    assert t.u("cursor") == index % 2 and t.u("ref") == index // 2


def visit(t, ward, sockets=False):
    t.district(ward)
    t.nav("MILL", ward)
    if sockets:
        t.nav("SOCKET", ward)


def discover(t):
    before = books(t)
    t.key("start", "GUIDE")
    t.nav("PRIMER", E["PR_INDEX"])
    picture(t, "index")
    t.nav("PRIMER", E["PR_SALT"])
    t.nav("RECIPES", SALT)
    assert t.u("ref") == SALT and t.lines()[10] == "Salt"
    t.back("PRIMER")
    t.back("PRIMER")
    t.back("GUIDE")
    t.nav("RECIPES", GLASS)
    # Follow both branches, including the shared Cinder feed to Coil.
    nodes = set()
    for key, good in (("left", CINDER), ("down", SALT), ("down", ICHOR),
                      ("right", TONIC), ("up", GLASS), ("right", COIL), ("right", SEAL)):
        t.key(key, "RECIPES")
        assert t.u("ref") == good and t.lines()[10] == NAMES[good], t.dump()
        assert t.u("art") == E["I_PIPES"] and objects(t)
        nodes.add(objects(t))
        picture(t, "chart-" + NAMES[good].lower())
        if good < GLASS:
            t.key("a", "PRIMER")
            assert t.u("ref") == E["PR_CINDER"] + good
            if good == SALT:
                picture(t, "about-salt")
                t.nav("GOOD", SALT)
                picture(t, "salt-offer")
                t.back("PRIMER")
        else:
            ward = good - GLASS
            assert ("Locked" in t.lines()[14]) == (good >= COIL)
            if good == GLASS:
                initial = len(objects(t))
            t.key("a", "MILL")
            assert t.u("ref") == ward and t.u("art") == E["I_SOCKET"]
            assert (t.find("PG_LAB") is not None) == (good >= COIL)
            picture(t, "guest-" + NAMES[good].lower())
            t.nav("SOCKET", ward)
            if good == GLASS:
                lock(t, 0, "lease", "WARD")
            t.back("MILL")
            t.leaf(1)
            t.nav("RECIPES", good)
            assert t.u("ref") == good
            t.back("MILL")
            assert t.u("leaf") == 1 and t.u("cursor") == t.find("PG_RECIPES", good)
        t.back("RECIPES")
        assert t.u("ref") == good and books(t) == before
    assert len(nodes) == len(NAMES)
    t.back("GUIDE")
    t.back("TOWN")
    return initial


def provision(t):
    t.spread(seed=0x51a7)
    locks = [discover(t)]
    t.district(7)
    cash = t.r("cash")
    t.act("CREDIT", 1)
    assert t.r("cash") == cash + 48 and t.r("debt") == 56 and t.r("creditor") == 1
    # Service the bank and buy components before taking on urban leases.
    t.shifts(earn=290)
    t.shifts(earn=480)
    assert not t.r("debt") and not t.r("creditor")
    for good, target in enumerate((19, 16, 6)):
        t.district(4)
        t.nav("GOOD", good)
        for _ in range(target - t.r("inventory", good)):
            if not t.r("supply", good):
                t.shifts(1)
            t.act("BUY_GOOD", good)
        assert t.r("inventory", good) >= target
    t.shifts(earn=410)
    t.district(0)
    t.commission(WORKS)
    t.nav("MILL", 0)
    t.nav("SOCKET", 0)
    lock(t, 0, "glass", "GOOD", GLASS)
    lock(t, 1, "study", "LAB")
    t.district(6)
    for rank in (1, 2):
        t.act("STUDY")
        assert t.r("research") == rank
        t.key("start", "GUIDE")
        t.nav("RECIPES", GLASS)
        locks.append(len(objects(t)))
        t.key("right", "RECIPES")
        assert t.u("ref") == COIL and "Locked" not in t.lines()[14]
        picture(t, f"rank-{rank}-coil")
        t.key("right", "RECIPES")
        assert t.u("ref") == SEAL and ("Locked" in t.lines()[14]) == (rank == 1)
        picture(t, f"rank-{rank}-seal")
        t.back("GUIDE")
        t.back("LAB")
    assert locks == [locks[2]+2, locks[2]+1, locks[2]], locks
    for w in (1, 2, 3):
        t.district(w)
        t.commission(WORKS+w)
    # Fabricate exactly the parts for eight fittings. The Proof die will
    # use the last Seal, so the review must warn the player.
    for w, quantity in enumerate((7, 2, 4, 1)):
        visit(t, w)
        for _ in range(quantity):
            t.act("MAKE", w)
    assert books(t)["inventory"][GLASS:] == [3, 1, 3, 1]
    assert not t.r("press") and t.r("crafted") == 14
    t.save("original-works")
    return dict(state=books(t), glass_objects_by_rank=locks)


def recover(t, saved):
    # A separate fork spends the House till at the Exchange. A quay job
    # covers the cost, then the ward closes on the eighth shift.
    t.resume(saved["turn"])
    assert books(t) == saved
    for good in (SEAL, COIL, TONIC, GLASS):
        t.district(4)
        t.nav("GOOD", good)
        for _ in range(t.r("supply", good)):
            t.act("BUY_GOOD", good)
    assert t.r("cash") < PLATES[0][1]
    visit(t, 0, sockets=True)
    lock(t, 0, "cash", "SHIFT")
    t.pick(REVIEW, 0, "CONFIRM")
    assert t.find("OP_ACCEPT") == 0
    t.back("SOCKET")
    t.shifts(7)
    assert t.lease(WORKS, "fault")
    lock(t, 0, "closed", "UPKEEP", WORKS)
    cash = t.r("cash")
    t.act("FIT", 0)
    assert t.r("press") == 1 and t.r("cash") == cash - PLATES[0][1]
    picture(t, "restored-service")
    return books(t)


def install(t, saved):
    t.resume(saved["turn"])
    assert books(t) == saved
    for i, (name, cost, part) in enumerate(PLATES):
        ward = i // 2
        if not i % 2:
            visit(t, ward, sockets=True)
            picture(t, f"shop-{ward}-empty")
        before = books(t)
        vacant = len(objects(t))
        t.pick(REVIEW, i, "CONFIRM")
        assert t.lines()[5] == name and f"${cost} + 1 {NAMES[part]}" in t.lines()[8]
        if part == SEAL:
            assert "last Seal" in t.lines()[13]
        picture(t, f"quote-{i}")
        t.pick("OP_BACK", target="SOCKET")
        assert books(t) == before and t.u("cursor") == i % 2
        t.act("FIT", i)
        t.check("SOCKET")
        before["press"] |= 1 << i
        before["inventory"][part] -= 1
        before["cash"] -= cost
        before["expenses"] += cost
        before["spent"][ward] += cost
        assert books(t) == before and len(objects(t)) == vacant + 5, t.dump()
        picture(t, f"fitted-{i}")
        t.pick(REVIEW, i, "CONFIRM")
        assert t.find("OP_ACCEPT") is None and "fitted" in t.lines()[13]
        t.key("a", "SOCKET")
        assert books(t) == before
    assert t.r("press") == 255 and t.r("cash") == saved["cash"] - 100
    t.save("eight-fittings")
    return books(t)


def batches(t, saved):
    t.resume(saved["turn"])
    assert books(t) == saved
    fitted = bool(saved["press"])
    results = []
    for w, (a, b) in enumerate(RECIPES):
        good = w + GLASS
        visit(t, w)
        assert t.lines()[15].endswith("2/2" if fitted else "0/2")
        picture(t, "room-" + NAMES[good].lower())
        before = books(t)
        t.act("MAKE", w)
        units = 2 if fitted and w < 2 else 1
        premium = (4, 0, 6, 10)[w] if fitted else 0
        tremors = 0 if fitted and w in (1, 2) else units
        favour = int(fitted and w == 3)
        before["inventory"][a] -= 1
        before["inventory"][b] -= 1
        before["inventory"][good] += units
        before["cash"] += premium
        before["receipts"] += premium
        before["agitation"] += tremors
        before["crafted"] += units
        before["leverage"] += favour
        assert books(t) == before, (before, books(t))
        assert t.u("mark") == units and t.lines()[13].startswith(f"Made {units} {NAMES[good]}")
        assert ("+$" in t.lines()[13]) == bool(premium)
        if premium:
            assert t.lines()[13].endswith("+$" + str(premium))
        picture(t, "pour-" + NAMES[good].lower())
        moving = objects(t)
        t.advance(52)
        t.check("MILL")
        assert moving != objects(t) and books(t) == before
        picture(t, "made-" + NAMES[good].lower())
        results.append(dict(good=NAMES[good], units=units, paid=premium,
                            tremors=tremors, leverage=favour))

    # Move to the second leaf. The same officer and post run one batch.
    # Check the signed account, independently of mine mail and ward rent.
    site = WORKS + 1
    t.recruit(1, site)
    visit(t, 1)
    t.leaf(1)
    t.act("AUTOMATE", 1)
    assert t.lease(site, "autonomous")
    picture(t, "orders")
    spent, held = t.lease(site, "spent"), t.r("inventory", TONIC)
    t.shifts(1)
    t.act("AUTOMATE", 1)
    bill = {k: t.lease(site, k, "known") for k in ("tick", "units", "cargo", "cost")}
    assert bill["tick"] == t.r("turn") == saved["turn"] + 1
    assert bill["units"] == bill["cargo"] == 1 + fitted == t.r("inventory", TONIC) - held
    assert bill["cost"] == t.lease(site, "spent") - spent == 1 - fitted
    t.desk()
    t.nav("TITLES")
    t.nav("REPORT", site)
    picture(t, "account")
    return dict(hand=results, automatic=bill, state=books(t))


def govern(t):
    # Turn two more Proof die impressions into votes. The usual election
    # route gathers any remaining goods for the ascent.
    for ward in (2, 3, 0, 2, 3):
        visit(t, ward)
        t.act("MAKE", ward)
    assert t.r("leverage") == 3
    t.district(5)
    t.nav("VOTES")
    picture(t, "three-favours")
    t.nav("PRIMER", E["PR_LEVERAGE"])
    picture(t, "about-leverage")
    t.back("VOTES")
    for ward in range(3):
        t.district(ward)
        assert t.r("votes", ward) == 1
        t.act("MERCY", ward)
        assert t.r("votes", ward) == 3
    assert not t.r("leverage")
    t.election(E["SEALED"])
    t.finale(E["SEALED"])
    assert t.r("press") == 255
    return dict(ending=t.r("ending"), state=books(t))


def qualify(folder: Path):
    def play(name, action, battery=None):
        t = Run(folder / name, ram=battery)
        try:
            result = action(t)
        finally:
            trace, ram = t.stop()
        assert len(ram) == 8192
        return dict(result=result, trace=trace, battery_sha256=hashlib.sha256(ram).hexdigest()), ram

    main, original = play("main", provision)
    start = main["result"]["state"]
    control, _ = play("control", lambda t: batches(t, start), original)
    recovery, _ = play("recovery", lambda t: recover(t, start), original)
    fitted, upgraded = play("fitted", lambda t: install(t, start), original)
    assert original != upgraded

    def resume(t):
        production = batches(t, fitted["result"])
        return dict(**production, final=govern(t))

    resumed, _ = play("resume", resume, upgraded)
    plain, improved = control["result"]["state"], resumed["result"]["state"]
    for key in ("turn", "rng", "seed"):
        assert plain[key] == improved[key]
    paid = start["cash"] - fitted["result"]["cash"]
    assert improved["cash"] + paid == plain["cash"] + 21
    assert improved["receipts"] == plain["receipts"] + 20
    assert improved["expenses"] == plain["expenses"] + paid - 1
    assert improved["crafted"] == plain["crafted"] + 3
    assert improved["agitation"] == plain["agitation"] - 2
    assert improved["leverage"] == plain["leverage"] + 1
    return dict(rom_sha256=digest(ROM), symbols_sha256=digest(ROM.with_suffix(".noi")),
                pyboy=version("pyboy"), seed=f"{start['seed']:04X}",
                main=main, control=control, recovery=recovery, fitted=fitted, resume=resumed)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable cartridge assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=BUILD / "workshop")
    out = parser.parse_args().folder
    run = qualify(out)
    (out / "workshop.json").write_text(json.dumps(run, indent=2) + "\n")
    print("PASS", run["rom_sha256"][:12], "seven goods, eight fittings and a sealed ending")
