"""Follow a refused order's help link, then retry from its original row."""
import json
from pathlib import Path

from playtest import BUILD, E, ROM, Run, digest


def bookmark(t):
    return dict(page=t.page, ref=t.u("ref"), cursor=t.u("cursor"),
                depth=t.u("depth"), city=t.u("city"))


def returned(t, mark):
    t.back(mark["page"])
    assert bookmark(t) == mark, (mark, t.dump())


def refuse_quash(t):
    t.key("a", "CONFIRM")
    t.key("a", "BAD", allow_error=True)
    assert t.u("result") == E["NEED_BOOKS"]


def hearing(t):
    t.district(8)
    t.act("TRADE")
    club = bookmark(t)
    t.key("a", "CONFIRM")
    t.key("a", "NEWS")
    t.nav("LOANS")
    assert t.r("hearing") == 4 and not t.r("leverage")

    review = E["OP_REVIEW"] + E["ACT_QUASH"]
    t.pick(review, 0, "CONFIRM")
    t.back("LOANS")
    order = bookmark(t)
    turn = t.r("turn")
    refuse_quash(t)
    returned(t, order)
    refuse_quash(t)
    t.key("up", "BAD", allow_error=True)
    t.pick("OP_BACK", target="LOANS")
    assert bookmark(t) == order and t.r("turn") == turn
    refuse_quash(t)
    t.capture("writ-rejected")
    t.nav("DEMAND")

    # Earn both favours through the offered link. Take one paid shift at
    # the quay so another commission would run out the clock.
    for n in (1, 2):
        item = E["GLASS"] + t.r("deal")
        t.nav("GOOD", item)
        if n == 1:
            t.act("WORK")
        t.act("BUY_GOOD", item)
        t.back("DEMAND")
        t.pick(E["OP_ACTION"] + E["ACT_CONTRACT"], 0, "NEWS")
        assert t.r("leverage") == n and t.r("hearing") == 3 - n
        t.capture(f"commission-{n}")
        t.key("a", "DEMAND")

    returned(t, order)
    assert t.u("cursor") == t.find(review)
    t.capture("last-shift")
    t.key("a", "CONFIRM")
    t.key("a", "NEWS")
    assert t.r("turn") == turn + 3
    assert not any(t.r(k) for k in ("leverage", "fine", "hearing"))
    t.capture("dismissed")
    t.back("LOANS")
    returned(t, club)
    t.back("TOWN")
    assert t.u("city") == club["city"]
    return dict(order=order, refused=turn, dismissed=t.r("turn"))


def steward(t):
    ward, officer = 1, 1
    site = E["DISTRICT"] + ward
    t.district(ward)
    t.commission(site)
    t.nav("MILL", ward)
    automate = E["OP_ACTION"] + E["ACT_AUTOMATE"]
    t.pick(automate, ward, "BAD", allow_error=True)
    assert t.u("result") == E["NO_OFFICER"]
    t.capture("vacant")
    t.back("MILL")
    order = bookmark(t)
    assert t.u("cursor") == t.find(automate, ward)
    for key, page in (("select", "DESK"), ("start", "GUIDE")):
        t.key("a", "BAD", allow_error=True)
        t.key(key, page)
        returned(t, order)

    t.key("a", "BAD", allow_error=True)
    t.nav("OFFICERS")
    t.nav("OFFICER", officer)
    t.act("HIRE", officer)
    t.nav("WATCH", officer)
    t.act("ASSIGN", 8 * site + officer + 1)
    assert t.lease(site, "officer") == officer + 1
    t.back("OFFICERS")
    returned(t, order)
    t.capture("ready-to-order")
    t.key("a", "MILL")
    assert t.lease(site, "autonomous")
    t.capture("standing-order")
    t.back("WARD")
    t.back("TOWN")
    assert t.u("city") == order["city"] and t.r("street", order["city"]) == ward
    t.capture("same-ward")
    return dict(order=order, site=site, officer=officer)


def qualify(folder: Path):
    t = Run(folder)
    try:
        t.launch(note=2, seed=0x9B46)
        t.nav("WORKS")
        t.act("WITHDRAW")
        t.act("LOCAL_BUILD")
        t.travel(E["CITY"])
        t.shifts(earn=20)
        t.district(6)
        t.act("STUDY")
        # By shift 24 the Exchange can stock all four commission goods.
        assert t.r("turn") <= 24
        t.shifts(24 - t.r("turn"))
        writ = hearing(t)
        mill = steward(t)
    finally:
        replay, _ = t.stop()
    return dict(rom_sha256=digest(ROM), writ=writ, mill=mill, replay=replay)


if __name__ == "__main__":
    out = BUILD / "playtest" / "returns"
    result = qualify(out)
    (out / "returns.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS refused orders return to the writ and workshop")
