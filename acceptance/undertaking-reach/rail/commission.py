"""ONO-111. Run the night mail, then lift two lines in a working network.

Run after building the campaign. Three cold boots use only in-game controls
and the cartridge's two saves. No RAM edits, emulator snapshots or cheats.
"""
import hashlib
import json
import sys
from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import BUILD, E, JOURNAL_VERSION, ROM, Run, digest, distance

# A named route on the public 51A7 deed. The cell numbers, signed prices
# and timetable are fixed expectations, independent of the cartridge code.
PIT, RELAY, CITY, HOSPICE, ABBEY, ORATORY = 0, 4, 5, 8, 10, 18
CELL = {PIT:23, RELAY:15, CITY:17, HOSPICE:145, ABBEY:115, ORATORY:189}
PRICE = {(PIT,CITY):13, (RELAY,CITY):20, (RELAY,ABBEY):26,
         (HOSPICE,ABBEY):23, (CITY,ABBEY):36, (CITY,HOSPICE):35,
         (HOSPICE,ORATORY):19}
NONE = E["NONE"]


def pair(a, b):
    lo, hi = sorted((a,b))
    return hi*(hi-1)//2 + lo


def graph(t):
    return bytes(t.r("rail",i) for i in range(24))


def statement(t):
    values = {key:t.r(key) for key in ("seed","turn","cash","receipts","expenses","rng","home","where")}
    values.update(lines=t.r("rail_data",10),fares=t.r("rail_data",11),links=graph(t).hex(),
                  components=bytes(t.r("rail_data",n) for n in range(10)).hex(),
                  contracts=t.r("contracts") | t.r("contracts",1)<<8,
                  cinder=t.r("inventory"),orders=t.r("freight") | t.r("freight",1)<<8)
    return values


def stamp(t, name):
    t.capture(name)
    t.captures[name].update(screen=t.lines(),statement=statement(t),focus=t.r("focus"),
                            anchor=t.u("anchor"),overlay=t.u("overlay"),leaf=t.u("leaf"))


def lens(t):
    t.check("WORLD")
    old = t.u("overlay"),t.r("focus"),t.u("anchor")
    t.overlay()
    assert (t.u("overlay")^1,t.r("focus"),t.u("anchor")) == old


def atlas(t):
    if t.page!="WORLD":
        t.desk()
        t.nav("WORLD")
    assert t.u("anchor")==NONE


def select(t, a):
    atlas(t)
    t.point(CELL[a])
    t.key("a","RIDE")
    assert t.u("ref")==CELL[a] and t.find("OP_PLAN",a) is not None
    t.pick("OP_PLAN",a,"WORLD")
    assert t.u("anchor")==a and t.r("focus")==CELL[a]


def refusal(t):
    """No funds, an invalid end, cancel and a refusal leave the deed intact."""
    before = statement(t)
    select(t,PIT)
    t.key("a","WORLD")
    t.point(16)
    t.key("a","WORLD")
    assert t.u("anchor")==PIT and t.r("focus")==16
    t.point(CELL[CITY])
    t.key("a","LINK")
    assert t.u("ref")==pair(PIT,CITY) and "short" in t.lines()[13].lower()
    stamp(t,"short")
    t.back("WORLD")
    assert t.u("anchor")==PIT and t.r("focus")==CELL[CITY]
    t.key("a","LINK")
    t.act("CONNECT",pair(PIT,CITY),error="SHORT_CASH")
    t.back("WORLD")
    t.back("WORLD")
    assert statement(t)==before and t.u("anchor")==NONE


def order(t, a, b, fares, label, *, book=False, lift=False, notice=None):
    before = statement(t)
    edge = pair(a,b)
    price = PRICE[tuple(sorted((a,b)))]
    fee = price//3 if lift else price
    if book:
        assert a==CITY
        t.desk()
        t.nav("LINES",NONE)
        if label=="open-city":
            stamp(t,"timetable")
            t.leaf(1)
            stamp(t,"stations")
        t.nav("LINK",edge)
    else:
        select(t,a)
        if label=="branch":
            lens(t)
        t.point(CELL[b])
        assert f"${fee}" in t.lines()[16],t.dump()
        stamp(t,label+"-survey")
        if label=="branch":
            lens(t)
            stamp(t,label+"-detail")
        t.key("a","LINK")
        assert t.u("ref")==edge,t.dump()
    span = distance(CELL[a],CELL[b])
    assert t.lines()[5].endswith(f"${span*3}") and t.lines()[6].endswith(f"${price-10-span*3}"),t.dump()
    assert f"${fee}" in t.lines()[7] and "1 shift" in t.lines()[7],t.dump()
    assert t.lines()[11].endswith(f"${fares}"),t.dump()
    if notice:
        assert notice in t.lines()[12],t.dump()
    stamp(t,label+"-quote")
    assert statement(t)==before
    bitmap = bytearray(graph(t))
    assert bool(bitmap[edge>>3] & (1<<(edge&7)))==lift
    bitmap[edge>>3] ^= 1<<(edge&7)
    t.act("LIFT_LINE" if lift else "CONNECT",edge)
    t.check("LINES" if book else "WORLD")
    assert t.u("anchor")==NONE and graph(t)==bitmap
    after = statement(t)
    assert after["lines"]==before["lines"]+(-1 if lift else 1)
    assert after["fares"]==fares and after["home"]==before["home"]
    assert after["turn"]==before["turn"]+1
    assert after["expenses"]==before["expenses"]+(0 if lift else fee)
    assert after["receipts"]==before["receipts"]+fares+(fee if lift else 0)
    assert after["cash"]==before["cash"]+fares+(fee if lift else -fee)
    stamp(t,label+"-signed")


def trip(t, to, shifts, label, go=True):
    before = statement(t)
    atlas(t)
    cell = CELL[to]
    t.point(cell)
    t.key("a","RIDE")
    assert distance(before["home"],cell)==7
    assert t.lines()[8].endswith("Road" if shifts==4 else "Train")
    assert " ".join(t.lines()[9].split()).startswith(f"Trip {shifts} shift"),t.dump()
    stamp(t,label)
    if go:
        t.act("TRAVEL",cell)
        t.check("TOWN" if to==CITY else "RANGE")
        assert t.r("home")==cell and t.r("turn")==before["turn"]+shifts
    else:
        t.back("WORLD")
        assert before==statement(t)


def freight(t, period, label):
    """Pass one complete service interval. The unattended pit is idle."""
    before = statement(t)
    t.shifts(period or 5)
    after = statement(t)
    assert after["orders"]==before["orders"]==1
    assert after["cinder"]==before["cinder"]+(1 if period else 0),(before,after)
    assert after["turn"]==before["turn"]+(period or 5)
    assert after["cash"]==before["cash"]+(period or 5)*before["fares"]
    stamp(t,label)


def directory(t):
    """Review a shortcut twice, from opposite ends, without signing."""
    before = statement(t)
    stops = []
    for leaf in (1,2,3):
        t.leaf(leaf)
        stops.extend(t.options())
        stamp(t,f"rates-{leaf}")
    assert stops==[(E["PG_LINK"],pair(CITY,n)) for n in range(20) if n!=CITY]
    edge = pair(ORATORY,CITY)
    at = t.find("PG_LINK",edge)
    t.nav("LINK",edge)
    estimate = t.lines()
    assert "Coal Hospice" in estimate[12]
    assert "The Oratory" in estimate[16]
    assert all(line.rstrip()[-2:].isdigit() for line in estimate[3:5]), estimate
    t.pick("OP_STATION",ORATORY,"WORLD")
    assert t.r("focus")==CELL[ORATORY] and t.u("anchor")==E["NONE"]
    t.back("LINK")
    assert t.lines()==estimate and statement(t)==before
    t.back("LINES")
    assert t.u("leaf")==3 and t.u("cursor")==at
    t.leaf(0)
    t.pick("OP_PLAN",CITY,"WORLD")
    assert t.u("anchor")==CITY and t.r("focus")==CELL[CITY]
    t.back("WORLD")
    t.point(CELL[ORATORY])
    t.key("a","RIDE")
    t.nav("LINES",ORATORY)
    t.pick("OP_PLAN",ORATORY,"WORLD")
    assert t.u("anchor")==ORATORY and t.r("focus")==CELL[ORATORY]
    t.point(CELL[CITY])
    t.key("a","LINK")
    assert t.u("ref")==edge and t.lines()[:16]==estimate[:16]
    assert not t.lines()[16] and t.lines()[17]==estimate[17]
    t.pick("OP_BACK",target="WORLD")
    assert t.u("anchor")==ORATORY and t.r("focus")==CELL[CITY]
    t.back("WORLD")
    t.back("LINES")
    t.back("RIDE")
    t.back("WORLD")
    assert t.r("focus")==CELL[ORATORY] and statement(t)==before


def first(t):
    t.launch(note=1,seed=0x51a7)
    refusal(t)
    t.travel(CITY)
    # A paid shift is always available. Let the unattended pit settle so
    # that the following receipts are passenger fares alone.
    t.shifts(earn=290)
    assert t.lease(PIT,"fault")
    trip(t,HOSPICE,4,"road",False)
    order(t,ABBEY,HOSPICE,0,"branch")
    order(t,RELAY,ABBEY,0,"spur")
    order(t,CITY,RELAY,1,"open-city",book=True)
    trip(t,HOSPICE,3,"sleeper",False)
    t.save("charter-saved")


def second(t):
    trip(t,HOSPICE,3,"sleeper-restored")
    stamp(t,"arrival")
    t.act("EXPLORE",CELL[HOSPICE])
    if t.find("PG_SERVICE",HOSPICE) is not None:
        t.nav("SERVICE",HOSPICE)
    t.act("CHARTER",HOSPICE)
    assert t.r("contracts")==1 and t.r("freight")==1
    stamp(t,"coal-hospice")
    freight(t,5,"night-delivery")
    order(t,CITY,ABBEY,2,"loop")
    trip(t,CITY,2,"change")
    order(t,CITY,HOSPICE,3,"direct")
    trip(t,HOSPICE,1,"express")
    freight(t,3,"express-delivery")
    t.save("loops-saved")


def third(t):
    order(t,CITY,HOSPICE,2,"remove-express",book=True,lift=True,notice="Vein Abbey")
    trip(t,CITY,2,"surviving-route",False)
    order(t,HOSPICE,ABBEY,2,"cut",lift=True,notice="Pauses 1 freight order")
    trip(t,CITY,4,"road-restored",False)
    freight(t,0,"idle-order")
    order(t,ABBEY,HOSPICE,2,"restore",notice="Restarts 1 freight order")
    freight(t,4,"resumed")
    order(t,HOSPICE,CITY,3,"rebuild")
    order(t,HOSPICE,ORATORY,4,"south")
    if not t.u("overlay"):
        lens(t)
    stamp(t,"whole-system")
    t.desk()
    t.nav("LINES",NONE)
    stamp(t,"final-ledger")
    assert t.r("rail_data",10)==6 and t.r("rail_data",11)==4
    directory(t)


def cold_boots(folder,rom,trace,first,second,third):
    """Write journal A, load A and write B, load B without saving again."""
    if not __debug__:
        raise RuntimeError("Run without -O")
    proof = dict(rom_sha256=digest(rom),symbols_sha256=digest(rom.with_suffix(".noi")),
                 pyboy=version("pyboy"),seed="51A7",journal=JOURNAL_VERSION,boots=[])
    file, prior = None, None
    for stage in (first,second,third):
        t = Run(folder/stage.__name__,ram=file,rom=rom,trace=trace)
        try:
            if prior:
                t.resume(prior["turn"])
                assert statement(t)==prior
            stage(t)
            prior=statement(t)
        except Exception:
            t.p.screen.image.save(t.out/"failure.png")
            print(t.dump())
            t.p.stop(save=False)
            raise
        record, save = t.stop()
        assert len(save)==8192
        if stage is first:
            assert save[4080:4083]==b"UT"+bytes([JOURNAL_VERSION])
        elif stage is second:
            assert save[:4096]==file[:4096] and save[8176:8179]==b"UT"+bytes([JOURNAL_VERSION])
        else:
            assert save==file
        file=save
        proof["boots"].append(dict(name=stage.__name__,save_sha256=hashlib.sha256(file).hexdigest(),
                                    closing=prior,**record))
    assert digest(rom)==proof["rom_sha256"] and digest(rom.with_suffix(".noi"))==proof["symbols_sha256"]
    return proof


def qualify(folder: Path, rom=ROM, trace=False):
    return cold_boots(folder,rom,trace,first,second,third)


def run(description,folder,report,test):
    parser=ArgumentParser(description=description)
    parser.add_argument("--out",type=Path,default=BUILD/"playtest"/folder)
    parser.add_argument("--rom",type=Path,default=ROM)
    parser.add_argument("--trace",action="store_true")
    args=parser.parse_args()
    evidence=test(args.out,args.rom,args.trace)
    (args.out/report).write_text(json.dumps(evidence,indent=2)+"\n")
    print("PASS",folder,evidence["rom_sha256"],evidence["boots"][-1]["closing"])


if __name__=="__main__":
    run(__doc__,"rail","commission.json",qualify)
