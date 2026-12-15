#!/usr/bin/env python3
"""Play one House and its counterfactuals using only the native pad."""

import hashlib
import json
import os
from pathlib import Path
import sys
from argparse import ArgumentParser
from importlib.metadata import version

MINE = Path(__file__).resolve().parents[3] / "mine"
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
import playtest as c
from playtest import E, Run, ROM, TABLE, digest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "household"))
from service import Service, service_stages


class Owner(Service, Run):
    def __init__(self, out, ram, rom):
        super().__init__(out, ram, rom=rom)
        self.pending = []
        self.readings = {}
        self.rom = rom

    def hh(self, name, index=0):
        return self.read("Hours", self.s["_realm"] + TABLE["Realm"]["hours"][0], name, index)

    def current(self):
        leader = self.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["leader"][0]
        return dict(
            shift=self.r("turn"),
            quarter=self.hh("quarter"),
            cash=self.r("cash"),
            debt=self.r("debt"),
            where=self.r("where"),
            clock=self.r("clock"),
            ending=self.r("ending"),
            elected=self.r("victory"),
            crew=self.read("HoursCrew", leader + TABLE["Hours"]["crew"][0], "hands"),
            officer=self.lease(0, "officer"),
            revenue=self.r("receipts"),
            regent=self.r("regent"),
            article=self.hh("article"),
            ratified=self.hh("ratified"),
            kit=self.hh("kit"),
            costs=self.r("expenses"),
            crafted=self.r("crafted"),
            extracted=self.r("extracted"),
            votes=[self.r("votes", i) for i in range(4)],
            faults=[self.lease(i, "fault") for i in range(9)],
            goods=[self.r("inventory", i) for i in range(7)],
            standing=[self.hh("standing", i) for i in range(8)],
            office=[self.hh("office", i) for i in range(4)],
            leader={s: self.read("HoursLeader", leader, s) for s in TABLE["HoursLeader"]},
            science=[self.hh("science", i) for i in range(E["HX_TOTAL"])],
            cases=[self.hh("cases", i) for i in range(E["HOURS_CASES"])],
            earned=[self.hh("relic", i) for i in range(3)],
            used=[self.hh("case_flags", i) for i in range(3)],
            rulings=self.hh("duties"),
            upheld=self.hh("acclaim"),
        )

    def record(self, tag):
        self.pending.append(dict(event=tag, frame=self.p.frame_count, page=self.page, **self.current()))

    def capture(self, name):
        super().capture(name)
        if self.settled():
            self.readings[name] = self.current()
            self.captures[name]["lines"] = [s.replace("\ufffd", "") for s in self.lines() if s]

    def choose(self, code, arg=0):
        self.act(code, arg)
        self.record(code + " " + str(arg))

    def cabinet(self, page, arg=None):
        self.desk()
        self.nav(page, arg)

    def ready(self, amount):
        if self.r("cash") >= amount:
            return
        self.cabinet("SHIFT")
        for _ in range(50):
            if self.r("cash") >= amount:
                break
            self.act("WORK")
        self.record("wages")
        assert self.r("cash") >= amount

    def study(self, tech):
        self.ready(45)
        self.cabinet("SCIENCE")
        self.tab(tech // 4)
        self.nav("TECHNIQUE", tech)
        self.capture("patent-" + str(tech))
        self.choose("RESEARCH", tech)
        assert self.hh("science", tech)

    def first_post(self):
        self.nav("WORKS")
        self.capture("pit-works")
        if self.state(c.intro.CASH) > 24:
            self.choose("WITHDRAW")
        self.ready(12)
        self.cabinet("CANDIDATES")
        self.nav("CANDIDATE", 0)
        self.capture("interview")
        self.choose("RECRUIT")
        self.nav("OFFICER", 0)
        self.capture("shaw")
        self.nav("WATCH", 0)
        self.choose("ASSIGN", 1)
        assert self.lease(0, "officer") == 1
        self.cabinet("CREWS")
        self.choose("CREW", 48)
        self.cabinet("RISK")
        self.capture("forecast")
        self.tab(1)
        self.capture("security")
        self.ready(36)
        self.cabinet("PLANS")
        self.capture("plan")
        self.choose("PLAN", 4)
        self.save("signed")
        self.record("letter")

    def lease_red(self):
        self.travel(1, "roads")
        self.record("arrival")
        self.ready(55)
        self.here()
        self.choose("BUY", 1)
        self.capture("two-pits")
        self.travel(5)
        self.check("TOWN")
        self.record("Saint Orra")
        self.desk()
        self.capture("estate")
        self.nav("SHEET", 16)
        self.capture("home-account")
        self.record("pit")
        self.save("two-pit-book")

    def appraise(self):
        self.cabinet("ORDERS", 0)
        self.capture("filed-order")
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 0)
        self.capture("years")
        self.cabinet("FACTIONS")
        self.capture("families")
        self.nav("FACTION", 0)
        self.capture("terms")

    def market(self, i, n=1):
        if self.r("inventory", i) >= n:
            return
        for attempt in range(12):
            if self.r("inventory", i) >= n:
                return
            self.ready(max(20, self.r("price", i) + 10))
            self.district(4)
            self.nav("GOOD", i)
            if not self.r("supply", i):
                self.act("WORK")
                continue
            self.pick(E["OP_ACTION"] + E["ACT_BUY_GOOD"], i)
            if self.u("mark") >= 128:
                self.key("b")
                self.act("WORK")
                continue
            if "live-offer" not in self.captures:
                self.capture("live-offer")
            self.key("a")
            assert self.u("mark") == 129, self.dump()
            if "live-purchase" not in self.captures:
                self.capture("live-purchase")
            self.key("b")
            if self.page == "WOKE":
                self.pick("OP_HERE")
        raise AssertionError(self.dump())

    def docket(self, id, step):
        self.cabinet("CASES")
        self.tab(id // 6)
        self.nav("CASE", id)
        if step == 0:
            self.capture(f"case-{id}")
        self.leaf(2 if step == 4 else 1)
        self.capture(f"stage-{id}-{step}")
        self.choose("CASE", id | (step << 5))
        assert self.hh("cases", id) == step + 1
        self.capture(f"filed-{id}-{step}")

    def story(self):
        self.appraise()
        self.docket(18, 0)
        self.market(0)
        self.ready(30)
        self.travel(0)
        self.docket(18, 1)
        self.travel(5)
        self.docket(18, 2)
        self.save("before-verdict")
        self.record("pending")

    def verdict(self, private):
        self.docket(18, 4 if private else 3)
        self.cabinet("TREASURY")
        self.tab(3)
        self.nav("RELIC", 18)
        self.capture("blue-tally")
        self.cabinet("FACTIONS")
        self.capture("altered")
        self.save("bread")
        self.record("verdict")

    def redeem(self):
        self.record("Bread on the tally")
        self.district(7)
        self.choose("CREDIT", 1)
        before = self.r("debt")
        self.cabinet("TREASURY")
        self.tab(3)
        self.nav("RELIC", 18)
        self.capture("credit")
        self.choose("RELIC", 18)
        assert self.r("debt") == before - 20 and self.hh("case_flags", 2) & 4
        self.capture("spent")
        self.save("after-reward")

    def promote(self):
        self.ready(45)
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 0)
        self.choose("RANK", 0)
        self.nav("OFFICE", 0)
        self.choose("OFFICE", 1)
        self.capture("appointment")
        self.study(9)
        self.study(11)
        self.record("College")

    def obtain(self, i, n=1):
        if i < 3:
            return self.market(i, n)
        ward = i - 3
        for _ in range(8):
            if self.r("inventory", i) >= n:
                return
            for ingredient in [(0, 1), (1, 2), (3, 0), (5, 4)][ward]:
                self.obtain(ingredient)
            self.ready(25)
            self.district(ward)
            self.repair(ward)
            self.nav("MILL", ward)
            if i == 6 and "binding" not in self.captures:
                self.capture("binding")
            self.choose("MAKE", ward)
            if i == 6 and "crown-seal" not in self.captures:
                self.capture("crown-seal")
        raise AssertionError((i, n, self.dump()))

    def repair(self, ward):
        if self.lease(ward + 5, "fault"):
            self.ready(25)
            self.district(ward)
            self.nav("UPKEEP", ward + 5)
            if "repair" not in self.captures:
                self.capture("repair")
            self.choose("REPAIR", ward + 5)
            self.back("WARD")

    def stock(self):
        self.district(4)
        self.nav("GOOD", 2)
        self.highlight(E["OP_ACTION"] + E["ACT_SELL_GOOD"], 2)
        self.key("a")
        assert 0 < self.u("mark") < 128, self.dump()
        self.key("up")
        self.capture("sell")
        self.key("a")
        self.capture("sale")
        self.back()
        self.record("lot")
        self.ready(55)
        self.district(7)
        self.nav("LOANS")
        self.choose("SETTLE")
        self.obtain(6)
        self.obtain(5)
        self.obtain(3)
        self.obtain(4, 2)
        self.obtain(0)
        self.obtain(1)
        self.obtain(2, 2)
        assert self.r("crafted") >= 7
        self.record("stores")
        self.save("engineering")

    def vote(self):
        for ward in range(3):
            self.ready(48)
            self.district(ward)
            if not ward:
                self.capture("glassworks")
            self.choose("BUY", ward + 5)
            assert self.lease(ward + 5, "owned")
        self.ready(85)
        for i in (1, 2, 0):
            self.ready(36)
            self.district(i)
            self.nav("NOTEBOOK", i)
            self.choose("LEND", i)
        self.ready(85)
        for _ in range(15):
            if sum(self.r("votes", j) >= 3 and not self.lease(j + 5, "fault") for j in range(4)) >= 3:
                break
            for ward in (1, 2, 0):
                if self.r("votes", ward) >= 3 and not self.lease(ward + 5, "fault"):
                    continue
                self.ready(45)
                self.district(ward)
                self.repair(ward)
                if self.r("votes", ward) < 3:
                    if self.r("leverage"):
                        self.choose("MERCY", ward)
                    else:
                        self.choose("CANVASS", ward)
        else:
            raise AssertionError("failed to win three districts")
        self.district(5)
        self.capture("council")
        self.nav("VOTES")
        self.capture("majority")
        self.back("COUNCIL")
        self.record("hustings")
        self.save("ballot")

    def stand(self):
        self.district(5)
        self.choose("STAND")
        self.check("WOKE")
        assert self.r("victory") and self.r("crisis")
        self.capture("awakening")
        self.pick("OP_HERE")
        self.save("after-vote")

    def destiny(self, path):
        # Record exactly what planning knew while every decision was reversible.
        before = self.current()
        self.cabinet("PATHS")
        self.tab(0 if path == 4 else path - 1)
        self.capture("provisions")
        self.leaf(1)
        self.capture("road")
        self.leaf(2)
        self.capture("resolve")
        assert self.current() == before
        if path == 2:
            self.travel(6)
            self.capture("chapel")
            self.nav("OATH")
            self.choose("PACT", (self.r("sleeper") + 1) % 3)
            assert self.r("pact") and self.r("patron") != self.r("sleeper")
        self.finale(1 if path == 4 else path, path == 4)
        self.record("close")
        assert self.r("ending") == path

    def elected_visit(self):
        """The new local Court entrance must survive the change of government."""
        assert self.r("victory") and self.r("clock")
        self.travel(E["PEAK"], "elected-atlas")
        assert "Survey House and summit" in self.captures["elected-atlas"]["lines"]
        self.check("MOUNT")
        before = self.current()
        assert all((E["OP_ACTION"] + E["ACT_RITE"], path) in self.options() for path in (1, 2, 3))
        self.highlight("PG_APPEAL", E["NONE"])
        cursor = self.u("cursor")
        self.capture("provost-at-court")
        self.key("a", "APPEAL")
        assert self.u("tab") == 1 and "Upper Survey House" in self.lines(), self.dump()
        self.capture("heights")
        self.back("MOUNT")
        assert self.u("cursor") == cursor and self.current() == before
        self.nav("PATHS")
        self.leaf(1)
        self.capture("from-the-summit")
        self.back("MOUNT")
        assert self.current() == before
        self.record("The Provost inspected the court and the ascent without starting a rite.")

    def expire(self):
        self.cabinet("SHIFT")
        start = self.current()
        for _ in range(30):
            if not self.r("clock"):
                break
            self.act("WAIT", 3 if self.r("clock") >= 3 else 1)
        self.check("END")
        assert self.r("turn") - start["shift"] == start["clock"] > 0
        assert self.r("ending") == 4 and not self.r("clock")
        self.capture("ending")
        self.nav("SCORE")
        self.capture("score")
        self.record("clock expired")

    def hearing(self):
        self.ready(24)
        self.cabinet("APPEAL", 255)
        self.nav("APPEAL", 0)
        self.capture("sealed-appeal")
        self.travel(E["RELAY"])
        self.docket(0, 0)
        self.travel(E["CITY"])
        self.cabinet("APPEAL", 255)
        self.capture("gaol-register")
        self.nav("APPEAL", 0)
        self.capture("witness")
        self.tab(1)
        self.capture("ruling")
        self.save("evidence")
        self.record("evidence")

    def sentence(self, uphold):
        self.cabinet("APPEAL", 255)
        self.nav("APPEAL", 0)
        self.tab(1)
        old = self.current()
        for which in (1 - uphold, uphold):
            self.pick(E["OP_REVIEW"] + E["ACT_CURATE"], which << 3, "CONFIRM")
            self.capture("quote-uphold" if which else "quote-commute")
            self.pick("PG_MANUAL", target="MANUAL")
            assert "Casebook" in self.lines()
            self.back("CONFIRM")
            if which != uphold:
                self.back("APPEAL")
            assert self.current() == old
        self.pick("OP_ACCEPT", target="NEWS")
        self.capture("sentence")
        self.record("sentence")
        fee = 4 if old["cases"][18] == 4 + uphold else 6
        assert self.r("act_cost") == fee and self.r("act_good") == (3 if uphold else 4)
        assert self.r("act_value") == 1 + uphold
        assert self.hh("duties") == 1 and self.hh("acclaim") == uphold
        assert self.hh("quarter") == (old["quarter"] + 1) % 4
        for i, d in ((4, -4 if uphold else 6), (5, 6 if uphold else -4)):
            assert self.hh("standing", i) == old["standing"][i] + d
        self.back("APPEAL")
        self.capture("closed-appeal")
        self.save("order")

    def review_order(self, uphold):
        self.cabinet("APPEAL", 255)
        self.nav("APPEAL", 0)
        self.tab(1)
        assert self.hh("duties") == 1 and self.hh("acclaim") == uphold
        assert all(op != E["ACT_CURATE"] + E["OP_REVIEW"] for op, _ in self.options())
        assert ("Sentence upheld" if uphold else "Sentence commuted") in self.lines()
        self.capture("filed")
        self.record("cold order")

    def act_at_works(self):
        self.first_post()
        assert self.lease(E["HOME_PIT"], "officer") == 1
        assert self.current()["crew"] == 2 and self.r("extracted") > 0

    def founding(self):
        self.launch(2, seed=0x51A7)
        self.capture("founding-pit")
        self.save("founder")

    def office(self):
        self.promote()
        assert self.current()["leader"]["rank"] == 1
        assert 1 in self.current()["office"]
        self.save("charter")

    def perform(self, method, *args):
        getattr(self, method)(*args)


ENDINGS = [None, "Warden", "Usurper", "Ascendant", "Empty Chair"]


def schedule():
    yield "deed", None, "founding"
    yield "commission", "deed", "act_at_works"
    yield "leases", "commission", "lease_red"
    yield "petition", "leases", "story"
    for private, book in enumerate(("public", "private")):
        yield book, "petition", "verdict", private
        yield book + "-credit", book, "redeem"
        yield book + "-office", book + "-credit", "office"
        yield book + "-stocks", book + "-office", "stock"
        yield book + "-council", book + "-stocks", "vote"
        yield book + "-election", book + "-council", "stand"
        for path in [1, 4] if not private else [2, 3]:
            yield ENDINGS[path].lower().replace(" ", "-"), book + "-election", "destiny", path
        yield book + "-evidence", book, "hearing"
        for uphold, ruling in enumerate(("commute", "uphold")):
            name = book + "-" + ruling
            yield name, book + "-evidence", "sentence", uphold
            yield name + "-check", name, "review_order", uphold
    yield "out-of-time", "public-election", "expire"
    yield "provost-at-court", "public-election", "elected_visit"
    yield from service_stages()


def run_stage(out, rom, name, parent, method, *args, owner_class=Owner, read_only=False):
    ram = (out / parent / "book.sav").read_bytes() if parent else None
    source = json.loads((out / parent / "trace.json").read_text()) if parent else None
    if source:
        assert len(ram) == 8192 and hashlib.sha256(ram).hexdigest() == source["battery_sha256"]
        assert source["rom_sha256"] == digest(rom)
    r = owner_class(out / name, ram, rom)
    try:
        if source:
            before = source["final"]
            r.resume(before["shift"])
            loaded = r.current()
            diff = {k: [before[k], v] for k, v in loaded.items() if v != before[k]}
            assert not diff, (name, diff)
            r.record("cold load")
        r.perform(method, *args)
        final = r.current()
    except Exception:
        print("Failure", name, r.dump(), flush=True)
        r.capture("failure")
        r.p.stop(save=False)
        raise
    proof, battery = r.stop()
    assert len(battery) == 8192 and proof["journal_records"]
    assert all(h["version"] == 7 for h in proof["journal_records"])
    if read_only or method in (
        "review_order",
        "destiny",
        "expire",
        "elected_visit",
        "inspect_veteran",
        "inspect_round",
    ):
        assert battery == ram
    else:
        assert battery != ram
    proof.update(
        rom_sha256=digest(rom),
        symbols_sha256=digest(rom.with_suffix(".noi")),
        battery_sha256=hashlib.sha256(battery).hexdigest(),
        pyboy=version("pyboy"),
        parent=parent,
        readings=r.readings,
        observations=r.pending,
        source_sha256=source["battery_sha256"] if source else None,
        final=final,
        ending=ENDINGS[final["ending"]],
    )
    (r.out / "trace.json").write_text(json.dumps(proof, indent=2) + "\n")
    (r.out / "book.sav").write_bytes(battery)
    print(
        "PASS",
        name,
        "shift",
        final["shift"],
        "quarters",
        final["quarter"],
        "cash",
        final["cash"],
        "inputs",
        len(r.buttons),
        "frames",
        proof["frames"],
        flush=True,
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--start", help="Resume at a named stage, checking its recorded input hash")
    parser.add_argument("--only", action="append", help="Play just this stage from existing parent records")
    a = parser.parse_args()
    tasks = list(schedule())
    names = [s[0] for s in tasks]
    for name in [a.start] + (a.only or []):
        if name and name not in names:
            parser.error("Unknown stage " + name)
    for job in tasks[names.index(a.start) if a.start else 0 :]:
        if not a.only or job[0] in a.only:
            run_stage(a.output.resolve(), a.rom.resolve(), *job)


if __name__ == "__main__":
    main()
