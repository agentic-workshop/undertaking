"""Build the White Stair line, win the Council and seal Mount Orra.

Run against the built cartridge with PyBoy. The second boot starts from
the game's own battery image. All changes enter through the controller.
"""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import BUILD, E, JOURNAL_VERSION, ROM, Run, digest, distance

CITY, STAIR, STAIR_HEX = 5, 9, 183
EXPRESS = STAIR*(STAIR-1)//2 + CITY
GLASSWORKS, COUNCIL = 5, 5
B4, B5, C5 = 16, 17, 30
CINDER, SALT, GLASS, COIL, SEAL = 0, 1, 3, 5, 6


class Capital(Run):
    """Reconcile the visible quotes, salt stock and turn-based receipts."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ledger = []

    def books(self):
        record = {k:self.r(k) for k in ("seed","turn","home","where","cash","expenses","receipts",
                  "debt","borrowed","extracted","crafted","research","chartered","city_stage",
                  "agitation","sleeper","crisis","clock","victory","strength","ending","rng")}
        for field, size in (("inventory",7),("votes",4),("city_data",8)):
            record[field] = [self.r(field,i) for i in range(size)]
        for field, size in (("rail",24),("blocks",18),("contracts",2),("freight",2)):
            record[field] = bytes(self.r(field,i) for i in range(size)).hex()
        record["lines"] = self.r("rail_data",10)
        record["fares_per_shift"] = self.r("rail_data",11)
        record["glassworks"] = {k:self.lease(GLASSWORKS,k,"known")
                                for k in ("gross","stock","till","sway","fault")}
        return record

    def capture(self, name):
        # The city and atlas cursors pulse on different schedules. Read both
        # midway through a pulse for exact comparisons with the browser core.
        if self.page=="TOWN":
            self.wait(lambda: 5<=self.u("frame")%16<=10,24)
        elif self.page=="WORLD":
            self.wait(lambda: 8<=self.u("frame")%32<=24,32)
        super().capture(name)
        if not self.page.startswith("opening-") and self.page not in ("ORIGIN","RESUME"):
            self.captures[name].update(screen=self.lines(),books=self.books())

    def act(self, action, arg=0, error=None):
        turn, receipts, salt = self.r("turn"), self.r("receipts"), self.r("inventory",SALT)
        cash, expenses = self.r("cash"), self.r("expenses")
        if action=="CANVASS":
            base = 10+2*self.r("votes",arg)
            debt = self.r("debt")
            assert "Save $4" in self.lines()[10] and f"${base-4}" in self.lines()[10]
        super().act(action,arg,error)
        assert not error
        now = self.r("turn")
        # This one-line company earns fares from the commissioning shift.
        # Neither pit produces Salt on this deed. White Stair sends its sample
        # once, then a lot on each third shift after the signed charter.
        fares = (now-turn)*self.r("rail_data",11)
        incoming = self.r("receipts")-receipts
        outgoing = self.r("expenses")-expenses
        assert incoming>=fares and self.r("cash")==cash+incoming-outgoing
        delivery = (now//3-turn//3) if self.r("freight")&2 else 0
        sample = int(action=="EXPLORE" and self.r("act_good")==SALT)
        used = int(action=="MAKE" and arg in (0,1))
        assert self.r("inventory",SALT)==salt+sample+delivery-used, self.dump()
        cost = self.r("act_cost")
        saved = base-cost if action=="CANVASS" else 0
        if action=="CANVASS":
            assert saved==4 and outgoing==cost+debt-self.r("debt"), self.dump()
        self.ledger.append(dict(action=action,arg=arg,start=turn,end=now,cost=cost,
                           receipts=incoming,expenses=outgoing,cash=self.r("cash"),
                           fares=fares,sample=sample,delivered=delivery,used=used,saved=saved))


def express(t):
    t.spread(note=2,seed=0x51a7)
    assert t.r("where")==CITY and t.lease(0,"owned") and t.lease(1,"owned")
    assert t.station(STAIR)==STAIR_HEX and distance(t.station(CITY),STAIR_HEX)==7
    assert not t.r("inventory",SALT)
    t.district(7)
    t.act("CREDIT",1)
    assert t.r("debt")==56 and t.r("act_value")==48
    t.capture("rail-credit")
    t.desk()
    t.nav("WORLD")
    t.point(STAIR_HEX)
    t.key("a","RIDE")
    assert t.lines()[8].endswith("Road") and "Trip 4 shifts" in " ".join(t.lines()[9].split())
    t.capture("before-rail")
    t.back("WORLD")
    t.point(t.station(CITY))
    t.key("a","RIDE")
    t.pick("OP_PLAN",CITY,"WORLD")
    t.point(STAIR_HEX)
    t.capture("surveyor")
    t.key("a","LINK")
    assert t.u("ref")==EXPRESS and "$47" in t.lines()[7]
    t.capture("petition")
    t.act("CONNECT",EXPRESS)
    assert t.r("act_cost")==47 and t.r("rail_data",10)==t.r("rail_data",11)==1
    assert t.r("rail",EXPRESS//8)==1<<(EXPRESS%8)
    t.overlay()
    t.capture("white-stair-line")
    t.overlay()
    t.key("a","RIDE")
    assert t.lines()[8].endswith("Train") and "Trip 1 shift" in " ".join(t.lines()[9].split())
    t.capture("after-rail")
    start = t.r("turn")
    t.act("TRAVEL",STAIR_HEX)
    t.check("RANGE")
    assert t.r("turn")==start+1
    t.act("EXPLORE",STAIR_HEX)
    assert t.r("inventory",SALT)==1
    t.nav("SERVICE",STAIR)
    t.act("CHARTER",STAIR)
    assert t.r("act_cost")==20 and t.r("contracts")==t.r("freight")==2
    assert "Every 3 shifts" in t.lines()[11]
    t.capture("white-stair-charter")
    start = t.r("turn")
    t.travel(CITY)
    assert t.r("turn")==start+1
    receipts = t.r("receipts")
    t.shifts(3)
    # With both pits silent, three shifts must pay exactly three fares.
    assert t.r("inventory",SALT)==2 and t.r("receipts")==receipts+3
    t.shifts(earn=105)


def patronage(t):
    # The west side of Council is on an avenue. Sponsor it before
    # acquiring the southern quay, so signing that second deed earns favour.
    t.obtain(CINDER)
    t.district(0)
    t.commission(GLASSWORKS)
    t.recruit(1,GLASSWORKS)
    t.here()
    assert t.address(COUNCIL)==B5
    t.point(B4,True)
    t.key("a","BLOCK")
    t.capture("avenue-offer")
    t.act("BLOCK",B4)
    t.act("IMPROVE",B4)
    assert t.r("city_data",4)==B4+1 and t.r("act_good")==CINDER
    t.nav("PRIVILEGE",COUNCIL)
    t.capture("one-side-lit")
    t.pick("OP_LOCATE",C5,"TOWN")
    t.key("a","BLOCK")
    t.pick(E["OP_REVIEW"]+E["ACT_BLOCK"],C5,"CONFIRM")
    assert "Earn Council privilege" in t.lines()[13]
    t.capture("quay-deed")
    t.back("BLOCK")
    t.act("BLOCK",C5)
    assert t.r("city_data")==t.r("votes")==2 and t.lease(GLASSWORKS,"gross","known")==5
    t.back("TOWN")
    t.point(B5,True)
    assert "$4 less" in t.lines()[15]
    t.capture("city-control")
    t.overlay()
    t.capture("privilege-star")
    t.overlay()
    t.save("signed-books")


def election(t):
    t.district(0)
    t.capture("canvass-discount")
    t.act("CANVASS",0)
    assert t.r("votes")==3 and not t.r("debt")
    t.district(6)
    t.act("STUDY")
    t.act("STUDY")
    assert t.r("research")==2
    t.nav("RECIPES")
    t.capture("recipes")
    # One Seal to stand, plus Glass and a Coil for the first two trials.
    # No raw or finished material changes hands at the Exchange.
    t.obtain(SEAL)
    t.capture("first-seal")
    for ware in (GLASS,COIL,GLASS):
        t.obtain(ware)
    assert t.r("crafted")==7 and all(t.r("inventory",n)==1 for n in (SEAL,COIL,GLASS))
    assert t.r("city_stage")==1
    t.shifts(earn=110)
    assert t.r("city_stage")==2
    # Reopen both mines. The Council waives the bond when it has
    # received statements from two working pits.
    for pit in (1,0):
        t.travel(pit)
        assert t.lease(pit,"fault")
        t.fix(pit)
        t.capture("reopened-pit-"+str(pit))
    t.travel(CITY)
    t.capture("city-expanded")
    t.district(0)
    t.fix(GLASSWORKS)
    t.shifts(earn=130)
    for ward in (1,2):
        t.district(ward)
        t.commission(GLASSWORKS+ward)
        for _ in range(2):
            t.act("CANVASS",ward)
    t.election(1)
    assert t.r("victory") and all(t.r("votes",w)>=3 for w in range(3))
    assert all(not t.lease(i,"fault","known") for i in (0,1))
    t.finale(1)
    assert t.r("ending")==E["SEALED"] and all(t.r("inventory",i)==0 for i in (SEAL,COIL,GLASS))


def qualify(folder: Path, rom=ROM, trace=False):
    if not __debug__:
        raise RuntimeError("Run without -O to enable the cartridge checks")
    symbols = rom.with_suffix(".noi")
    report = dict(rom_sha256=digest(rom),symbols_sha256=digest(symbols),seed="51A7",
                  pyboy=version("pyboy"),journal=JOURNAL_VERSION,boots=[])
    ram = None
    for name in ("opening","election"):
        t = Capital(folder/name,ram=ram,rom=rom,trace=trace)
        try:
            if name=="opening":
                express(t)
                patronage(t)
            else:
                signed = report["boots"][0]["closing"]
                t.resume(signed["turn"])
                assert t.books()==signed
                election(t)
            closing = t.books()
            assert closing["receipts"]-closing["expenses"]==closing["cash"]
        except Exception:
            print(t.dump(),file=sys.stderr)
            raise
        finally:
            result, ram = t.stop()
        assert len(ram)==8192
        if name=="opening":
            assert [s["turn"] for s in result["journal_records"]]==[closing["turn"]]
        else:
            assert sha256(ram).hexdigest()==report["boots"][0]["save_sha256"]
        report["boots"].append(dict(name=name,closing=closing,ledger=t.ledger,
                                    save_sha256=sha256(ram).hexdigest(),**result))
    ledger = [r for boot in report["boots"] for r in boot["ledger"]]
    assert not any(r["action"] in ("BUY_GOOD","SELL_GOOD","LIFT_LINE") for r in ledger)
    assert next(r["cost"] for r in ledger if r["action"]=="STAND")==0
    totals = {k:sum(r[k] for r in ledger) for k in ("fares","sample","delivered","used","saved")}
    assert totals["used"]==4 and totals["saved"]>=20 and totals["fares"]>0
    assert totals["delivered"]+totals["sample"]-totals["used"]==closing["inventory"][SALT]
    assert digest(rom)==report["rom_sha256"] and digest(symbols)==report["symbols_sha256"]
    report.update(closing=closing,totals=totals,ending="SEALED")
    return report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=BUILD/"playtest/capital")
    parser.add_argument("--rom",type=Path,default=ROM)
    parser.add_argument("--trace",action="store_true")
    args = parser.parse_args()
    result = qualify(args.out,args.rom,args.trace)
    (args.out/"capital.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS",result["ending"],result["rom_sha256"],result["totals"])
