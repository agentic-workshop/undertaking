"""ONO-115. Trade with all four kinds of outlying station by controller.

The only input to the second boot is the cartridge's 8 KiB battery image.
The check reads the books, orders, stock, prices and cash without modifying
RAM, the clock or the random stream.
"""
from pathlib import Path
import json
import sys
from argparse import ArgumentParser

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import BUILD, E, ROM, Run, digest

FREIGHT, SPA, TIMBER, NORTH = 9, 11, 14, 17
CITY, SALT, TONIC, COIL = 5, 1, 4, 5
NAMES = {FREIGHT: "white-stair", SPA: "linden-baths", TIMBER: "fir-cross", NORTH: "lacuna"}


def record(t):
    reading = {field:t.r(field) for field in
               ("seed","turn","home","where","cash","receipts","expenses","insight","agitation","rng")}
    for field, count in (("contracts",2), ("freight",2), ("outer",24), ("rail",24)):
        reading[field] = int.from_bytes(bytes(t.r(field, i) for i in range(count)), "little")
    reading["stock"] = [t.r("inventory", i) for i in range(7)]
    reading["prices"] = [t.r("price", i) for i in range(7)]
    return reading


def capture(t, name):
    t.capture(name)
    t.captures[name].update(statement=record(t), rows=t.lines())


def registered(t, n):
    t.desk()
    t.nav("BOOK")
    t.nav("ROLL")
    t.leaf((n-8)//3)
    assert t.find("PG_SERVICE", n) is not None
    t.nav("SERVICE", n)


def review(t, action, n, name):
    before = record(t)
    t.pick(E["OP_REVIEW"]+E["ACT_"+action], n, "CONFIRM")
    capture(t, name)
    t.back("SERVICE")
    assert record(t)==before


def acquire(t, n):
    title = NAMES[n]
    registered(t, n)
    before = record(t)
    h = t.station(n)
    t.pick("OP_STATION", n, "WORLD")
    assert t.r("focus")==h
    capture(t, title+"-map")
    t.back("SERVICE")
    assert record(t)==before
    t.nav("RIDE", h)
    t.act("TRAVEL", h)
    t.check("RANGE")
    assert t.r("home")==h and t.r("where")==E["NONE"]
    capture(t, title+"-arrival")
    t.nav("SERVICE", n)
    assert t.find("OP_HERE") is not None and t.find(E["OP_REVIEW"]+E["ACT_CHARTER"]) is None
    t.pick("OP_HERE", target="RANGE")
    first = record(t)
    t.pick(E["OP_ACTION"]+E["ACT_EXPLORE"], h, "NEWS")
    survey = record(t)
    assert survey["outer"]==first["outer"] | (1<<(h-35)) and survey["outer"]!=first["outer"]
    assert survey["turn"]==first["turn"]+1
    assert 9<=t.r("act_value")<=15 and f'+${t.r("act_value")}' in t.lines()[9]
    capture(t, title+"-grant")
    t.nav("SERVICE", n)
    review(t, "CHARTER", n, title+"-deed")
    t.act("CHARTER", n)
    t.check("SERVICE")
    signed = record(t)
    assert signed["turn"]==survey["turn"]+1
    bit = 1<<(n-8)
    assert signed["contracts"]==survey["contracts"]|bit
    auto = n in (TIMBER, FREIGHT)
    assert signed["freight"]==survey["freight"]|(bit if auto else 0)
    assert "Needs a line" in t.lines()[11]
    capture(t, title+"-no-line")
    t.back("RANGE")
    assert t.find(E["OP_ACTION"]+E["ACT_EXPLORE"], h) is None
    t.nav("SERVICE", n)
    t.pick("OP_PLAN", n, "WORLD")
    assert t.u("anchor")==n
    t.point(t.station(CITY))
    t.key("a", "LINK")
    edge = n*(n-1)//2 + CITY
    assert t.u("ref")==edge
    assert record(t)==signed
    t.act("CONNECT", edge)
    t.back("SERVICE")
    assert "Every 3 shifts" in t.lines()[11]
    assert bool(record(t)["freight"]&bit)==auto
    if not auto:
        # A charter grants a right to shipment. Selling workshop stock
        # always requires a distinct, cancellable standing order.
        assert "Orders off" in t.lines()[12]
        review(t, "SERVICE", n, title+"-authority")
        before = record(t)
        t.act("SERVICE", n)
        assert record(t)=={**before, "freight": before["freight"]|bit}
    capture(t, title+"-running")
    return dict(station=n, hex=h, before=first, survey=survey, charter=signed, running=record(t))


def observe(t, n):
    before = record(t)
    times = []
    for _ in range(3):
        prior = record(t)
        t.shifts(1)
        new = record(t)
        assert new["turn"]==prior["turn"]+1
        due = new["turn"]%3 == n%3
        if n in (SPA, NORTH):
            product, extra = (TONIC, 10) if n==SPA else (COIL, 13)
            assert prior["stock"][product] >= int(due)
            assert new["stock"][product]==prior["stock"][product]-int(due)
            if due:
                assert new["receipts"]-prior["receipts"] >= prior["prices"][product]+extra
                if n==NORTH:
                    assert new["insight"]==min(9,prior["insight"]+1)
                    assert new["agitation"]>prior["agitation"]
        elif n==FREIGHT:
            assert new["stock"][SALT]>=prior["stock"][SALT]+int(due)
        elif due:
            assert new["receipts"]-prior["receipts"]>=4
        if due:
            times.append(new["turn"])
    assert len(times)==1
    if n in (SPA, NORTH):
        t.act("SERVICE", n)
        assert not (record(t)["freight"] & (1<<(n-8)))
    return dict(station=n, before=before, due=times, after=record(t))


def qualify(folder):
    folder = Path(folder)
    trades, events = [], []
    t = Run(folder/"outward")
    try:
        t.launch(seed=0x51a7)
        t.travel(CITY)
        t.district(6)
        t.shifts(earn=240)
        t.act("STUDY")
        t.obtain(TONIC, 2)
        t.obtain(COIL, 2)
        assert t.r("inventory", TONIC)>=2 and t.r("inventory", COIL)>=2
        t.shifts(earn=325)
        for n in (TIMBER, FREIGHT, SPA, NORTH):
            trades.append(acquire(t, n))
            events.append(observe(t, n))
        t.back("RANGE")
        t.save("registered")
        signed = record(t)
        assert signed["home"]==t.station(NORTH)
        assert signed["contracts"]==sum(1<<(n-8) for n in NAMES)
        assert signed["freight"]==sum(1<<(n-8) for n in (TIMBER,FREIGHT))
    except Exception:
        print(t.dump(), file=sys.stderr)
        raise
    finally:
        first, save = t.stop()
    assert len(save)==8192
    t = Run(folder/"return", ram=save)
    try:
        t.resume(signed["turn"])
        t.check("RANGE")
        assert record(t)==signed
        t.desk()
        t.nav("BOOK")
        t.nav("ROLL")
        for leaf in range(4):
            t.leaf(leaf)
            capture(t, "register-"+str(leaf+1))
        assert record(t)==signed
        t.nav("SERVICE", NORTH)
        t.act("SERVICE", NORTH)
        events.append(observe(t, NORTH))
        assert t.r("inventory", COIL)==0
        t.act("SERVICE", NORTH)
        assert "Needs Coil" in t.lines()[12]
        capture(t, "no-stock")
        before = record(t)
        t.desk()
        t.nav("SHIFT")
        t.leaf(2)
        loads = t.lines()
        assert "NEXT TRAIN LOADS" in loads[0] and "Running" in loads[4], loads
        assert "Tonic" in loads[9] and "Coil" in loads[10] and "/ 0" in loads[10], loads
        capture(t, "next-loads")
        t.nav("ROLL")
        t.back("SHIFT")
        assert t.u("leaf")==2 and t.lines()==loads and before==record(t)
        t.leaf(0)
        t.shifts(3)
        assert record(t)["insight"]==before["insight"]
        t.here()
        record_before = record(t)
        destination = t.station(CITY)
        t.desk()
        t.nav("WORLD")
        t.point(destination)
        t.key("a", "RIDE")
        ticket = t.lines()
        assert ticket[8].endswith("Train") and "1 shift " in ticket[9], ticket
        capture(t, "express-ticket")
        # Return to the selected station and let the chart centre there.
        # This starts the engine on the same beat on both LCD cores.
        t.back("WORLD")
        assert t.r("focus")==destination and record(t)==record_before
        capture(t, "return-express")
        t.key("a", "RIDE")
        assert t.lines()==ticket
        t.act("TRAVEL", destination)
        t.check("TOWN")
        assert t.r("home")==destination and t.r("where")==CITY
        assert t.r("turn")==before["turn"]+4
        t.district(6)
        capture(t, "survey-notes")
        assert t.r("insight")>=2
        t.act("STUDY")
        assert t.r("research")==2 and t.r("insight")==before["insight"]-1
        final = record(t)
    except Exception:
        print(t.dump(), file=sys.stderr)
        raise
    finally:
        second, _ = t.stop()
    return dict(rom_sha256=digest(ROM), acquisitions=trades, shipments=events, reboot=signed,
                last=final, outward=first, return_to_orra=second)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=BUILD/"playtest/frontier")
    output = parser.parse_args().out
    report = qualify(output)
    (output/"enterprise.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Charter register, four trades, delivery, cold boot, stock limit and College passed.")
