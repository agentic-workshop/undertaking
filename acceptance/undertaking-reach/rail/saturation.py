"""ONO-111 optional full-network controller test. Takes about a minute.

Run after building the campaign. Open a new deed, build every line, reload
the busiest possible network, lift every line, then reload the empty map.
Only button presses and the two cartridge saves carry progress between boots.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commission import CITY, ROM, atlas, cold_boots, graph, lens, pair, run, stamp, statement


def tickets(lines):
    """Count destinations and loops independently using ordinary sets."""
    served = {CITY}
    while True:
        old = len(served)
        for a,b in lines:
            if a in served or b in served:
                served.update((a,b))
        if len(served)==old:
            break
    stops = len(served)-1
    loops = sum(a in served for a,b in lines)-stops
    return (stops+2)//3+min(2,loops)


def review(t, lines, lift):
    """A line about to be lifted must stay visible over a crowded chart."""
    n = len(lines)
    before = statement(t)
    atlas(t)
    t.point(t.station(18))
    stamp(t,"detail")
    lens(t)
    stamp(t,"panorama")
    if lift:
        assert n==190
        t.key("a","RIDE")
        t.pick("OP_PLAN",18,"WORLD")
        # The Oratory to Lacuna crosses 17 hexes of overlapping track.
        t.point(t.station(17))
        assert "Lift" in t.lines()[16] and t.u("overlay")
        stamp(t,"review-chart")
        lens(t)
        stamp(t,"review-detail")
        t.key("a","LINK")
        assert t.u("ref")==pair(18,17)
        stamp(t,"review-quote")
        t.back("WORLD")
        t.back("WORLD")
    assert statement(t)==before


def commission(t,a,b,lines,lift):
    if not lift and t.r("cash")<164:
        t.shifts(earn=350)
    edge = pair(a,b)
    before = statement(t)
    t.nav("LINK",edge)
    quote = int(re.search(r"\$(\d+)",t.lines()[7])[1])
    if lift:
        assert quote==lines.pop((a,b))//3
    else:
        assert (a,b) not in lines
        lines[(a,b)] = quote
    fares = tickets(lines)
    assert t.lines()[11].endswith(f"${fares}")
    t.act("LIFT_LINE" if lift else "CONNECT",edge)
    t.check("LINES")
    after = statement(t)
    assert after["turn"]==before["turn"]+1
    assert after["cash"]==before["cash"]+fares+(quote if lift else -quote)
    assert after["lines"]==len(lines) and after["fares"]==fares
    assert int.from_bytes(graph(t),"little")==sum(1<<pair(u,v) for u,v in lines)


def round_trip(t, lines, lift):
    for station in range(19,0,-1):
        atlas(t)
        t.point(t.station(station))
        if station in (18,17,14,11,7,3):
            lens(t)
            stamp(t,f"connections-{len(lines)}")
            lens(t)
        t.key("a","RIDE")
        t.nav("LINES",station)
        for dest in range(station):
            commission(t,station,dest,lines,lift)
    t.leaf(0)
    stamp(t,"empty" if lift else "complete")
    assert graph(t)==(bytes(24) if lift else bytes([255]*23+[63]))
    if lift:
        assert not any(t.r("rail_data",k) for k in range(12))
    else:
        assert t.r("rail_data",11)==9 and t.lines()[8].endswith("171")
    t.save("file")


def qualify(folder: Path, rom=ROM, trace=False):
    lines = {}

    def build(t):
        t.launch(note=1,seed=0x51a7)
        t.travel(CITY)
        t.shifts(earn=350)
        assert t.lease(0,"fault")
        round_trip(t,lines,False)

    def lift(t):
        review(t,lines,True)
        round_trip(t,lines,True)

    def verify(t):
        review(t,lines,False)
        assert not lines and not any(graph(t))

    return cold_boots(folder,rom,trace,build,lift,verify)


if __name__=="__main__":
    run(__doc__,"saturation","saturation.json",qualify)
