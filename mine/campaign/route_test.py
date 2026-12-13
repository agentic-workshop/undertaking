#!/usr/bin/env python3
"""ONO-133. Compare, trace and sign a cheaper railway from the R7 junction save."""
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


JUNCTION = MINE.parent / "acceptance/undertaking-bell/release/f942cd2e/visits/journals/junction.sav"
# The deed already has Dove Relay – Vein Abbey – Coal Hospice.
ROUTE = (E["CITY"], 4, 10, 8)
NAMES = ("Saint Orra", "Dove Relay", "Vein Abbey", "Coal Hospice")
BRIDGE, EXPRESS = 14, 33
BRANCH = [BRIDGE, 49, 53]


def accounts(t):
    fields = ("seed", "turn", "cash", "receipts", "expenses", "rng", "home", "where", "debt")
    edges = [n for n in range(190) if t.r("rail", n // 8) & (1 << (n % 8))]
    assert len(edges) == t.r("rail_data", 10)
    return dict({k: t.r(k) for k in fields}, edges=edges, fares=t.r("rail_data", 11),
                freight=[t.r("freight", i) for i in range(2)],
                inventory=[t.r("inventory", i) for i in range(E["GOODS"])])


def petition(t, pair=EXPRESS, leaf=0):
    t.check("LINK")
    assert (t.u("ref"), t.u("leaf")) == (pair, leaf), t.dump()


def trace(t, name, toggle):
    """Follow the three legs both ways, including both ends and both scales."""
    petition(t, leaf=1)
    assert t.u("cursor") == 0 and t.options()[0] == (E["OP_TRACE"], toggle), t.dump()
    before = accounts(t)
    focus, depth = t.r("focus"), t.u("depth")
    t.key("a", "TRACE")

    def leg(i, scale, capture=None):
        start, end = ROUTE[i:i+2]
        assert t.u("depth") == depth + 1
        assert (t.u("mark"), t.u("anchor"), t.r("focus"), t.u("overlay")) == (
            i, start, t.station(end), scale), t.dump()
        assert accounts(t) == before
        if capture:
            label = f"{name}-{capture}"
            status = "Proposed $20" if toggle == BRIDGE and i == 0 else "In service"
            sample(t, label, NAMES[i], NAMES[i+1], f"Leg {i+1}/3", status)
            t.captures[label].update(leg=i, origin=start, destination=end, overlay=scale,
                                     focus=t.r("focus"))

    leg(0, 1, "first")
    # The survey light follows the departure even when the stored
    # track was drawn in the opposite direction. Station 5 is east of 4.
    light = []
    for _ in range(32):
        t.advance(1)
        y, x, tile, _ = t.m[0xfe18:0xfe1c]
        if y:
            assert tile == 26
            light.append((x, y))
    deltas = [b[0] - a[0] for a, b in zip(light, light[1:])]
    assert set(light) == {(x, 72) for x in range(68, 83, 2)}, light
    assert set(deltas) == {-2, 0, 14} and deltas.count(14) == 1, light
    assert accounts(t) == before
    t.captures[name+"-first"]["lantern"] = light
    # Ignore the toolbar and footer. A few flashing pixels cannot count
    # as a zoom when the atlas itself has failed to change.
    area = (0, 8, 160, 112)
    atlas = t.p.screen.image.convert("RGB").crop(area).tobytes()
    t.overlay()
    leg(0, 0, "zoom")
    close = t.p.screen.image.convert("RGB").crop(area).tobytes()
    assert sum(a != b for a, b in zip(atlas, close)) > len(atlas) // 4
    for button in ("select", "start"):
        t.key(button, "TRACE")
        leg(0, 0)
    t.key("right", "TRACE")
    leg(1, 0, "second")
    t.key("down", "TRACE")
    leg(2, 0, "third")
    t.overlay()
    leg(2, 1, "last")
    t.key("a", "TRACE")
    leg(0, 1)
    t.key("left", "TRACE")
    leg(2, 1)
    t.key("up", "TRACE")
    leg(1, 1)
    t.back("LINK")
    petition(t, leaf=1)
    assert (t.u("cursor"), t.u("depth"), t.r("focus")) == (0, depth, focus)
    assert t.u("anchor") == E["NONE"] and not t.u("overlay")
    assert accounts(t) == before


def connect(t):
    t.resume(18)
    opened = accounts(t)
    assert opened["edges"] == [49, 53] and opened["cash"] == 41 and opened["fares"] == 0
    t.desk()
    t.nav("LINES", E["NONE"])
    t.nav("LINK", EXPRESS)
    petition(t)
    sample(t, "express", "Saint Orra", "Coal Hospice", "$35", "Restarts 1 freight order")
    t.key("right", "LINK")
    sample(t, "compare", "Dove Relay", "$20", "Direct $35 Save $15", "Changes 2")
    trace(t, "proposed", BRIDGE)

    t.key("down", "LINK")
    assert t.options()[t.u("cursor")] == (E["PG_LINK"], BRIDGE)
    t.key("a", "LINK")
    petition(t, BRIDGE)
    sample(t, "offer", "Dove Relay", "Saint Orra", "$20", "Restarts 1 freight order")
    t.back("LINK")
    petition(t, leaf=1)
    assert t.u("cursor") == 1 and accounts(t) == opened
    sample(t, "unsigned", "$20")

    t.key("a", "LINK")
    petition(t, BRIDGE)
    assert accounts(t) == opened
    t.act("CONNECT", BRIDGE)
    petition(t, leaf=1)
    paid = accounts(t)
    assert paid == dict(opened, turn=19, cash=22, expenses=opened["expenses"] + 20,
                        receipts=opened["receipts"] + 1, edges=BRANCH, fares=1)
    assert t.find("PG_LINK", BRIDGE) is None
    sample(t, "connected", "Existing route $0", "Dove Relay", "Changes 2")
    t.back("LINES")
    sample(t, "timetable", "3 $35 Coal Hospice")
    t.nav("LINK", BRIDGE)
    t.key("right", "LINK")
    petition(t, BRIDGE, 1)
    assert t.find("OP_TRACE") is None
    sample(t, "cut", "No train after removal")
    t.back("LINES")
    t.back("DESK")
    t.save()
    assert accounts(t) == paid
    return dict(opened=opened, saved=paid)


def diversion(t, saved):
    t.resume(19)
    assert accounts(t) == saved
    t.desk()
    t.nav("LINES", E["NONE"])
    t.nav("LINK", EXPRESS)
    sample(t, "through", "Train 3 to 1 shift", "House short $13")
    t.key("right", "LINK")
    trace(t, "paid", E["NONE"])
    t.key("left", "LINK")
    t.pick(E["OP_ACTION"] + E["ACT_CONNECT"], EXPRESS, "BAD", allow_error=True)
    assert t.u("result") == E["SHORT_CASH"]
    sample(t, "refused", "Short of House funds")
    t.back("LINK")
    petition(t)
    assert accounts(t) == saved
    t.back("LINES")
    t.back("DESK")

    # Two wages and the branch fares bring the express within reach.
    t.shifts(earn=35)
    ready = accounts(t)
    assert ready["turn"] == 21 and ready["cash"] == 42
    t.nav("LINES", E["NONE"])
    t.nav("LINK", EXPRESS)
    t.act("CONNECT", EXPRESS)
    t.check("LINES")
    built = accounts(t)
    assert built["turn"] == 22 and built["cash"] == 9
    assert built["expenses"] - ready["expenses"] == 35
    assert built["receipts"] - ready["receipts"] == 2
    assert built["edges"] == sorted(BRANCH + [EXPRESS]) and built["fares"] == 2
    t.nav("LINK", EXPRESS)
    sample(t, "lift", "Train 1 to 3 shifts", "+$11", "Fares per shift $2 to $1")
    t.key("right", "LINK")
    sample(t, "diversion", "Dove Relay", "Trace the detour", "Changes 2")
    trace(t, "alternate", EXPRESS)
    t.key("left", "LINK")
    t.act("LIFT_LINE", EXPRESS)
    t.check("LINES")
    after = accounts(t)
    assert after["turn"] == 23 and after["cash"] == 21
    assert after["expenses"] == built["expenses"] and after["receipts"] - built["receipts"] == 12
    assert after["edges"] == BRANCH and after["fares"] == 1
    sample(t, "survives", "3 $35 Coal Hospice")
    return dict(restored=saved, ready=ready, built=built, after=after)


def qualify(folder):
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    source = json.loads(JUNCTION.with_suffix(".json").read_text())
    assert digest(JUNCTION) == source["save_sha256"]
    bridge = boot(folder / "bridge", JUNCTION, connect)
    loop = boot(folder / "loop", folder / "bridge/journal.sav", diversion, bridge["saved"])
    assert loop["loaded_sha256"] == bridge["saved_sha256"]
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    return dict(rom_sha256=hashes[0], symbols_sha256=hashes[1], pyboy=version("pyboy"),
                source=str(JUNCTION.relative_to(MINE.parent)), route=ROUTE, bridge=bridge, loop=loop)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable cartridge assertions")
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "route-run"
    trial = qualify(out)
    (out / "route.json").write_text(json.dumps(trial, indent=2) + "\n")
    print("PASS", trial["rom_sha256"], "$20 bridge, journal reload, $35 express and diversion")
