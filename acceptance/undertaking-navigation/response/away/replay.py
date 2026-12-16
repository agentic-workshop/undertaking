#!/usr/bin/env python3
"""Exercise the posted crew's away response in the linked Hours cartridge."""

from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import json
import re
import runpy

NAV = Path(__file__).resolve().parents[2]
tech = runpy.run_path(str(NAV / "audit/tech/replay.py"))
from native import BYTE_FIELDS, CART_COUNT, CART_FIELDS, LIFT_FIELDS, MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS

PatentReplay = tech["PatentReplay"]
E, TABLE = tech["E"], tech["TABLE"]
SIZE = runpy.run_path(str(NAV / "journal/replay.py"))["SIZE"]
HASH = tech["digest"]
JOURNAL = tech["JOURNAL"]
WILDS, DARK, POLITICS, CRIME = (E["HZ_" + hazard] for hazard in ("WILDS", "DARK", "POLITICS", "CRIME"))
SHIFT = E["OP_REVIEW"] + E["ACT_WAIT"]
BOILER, DRILL = 0, 2
DECK = 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
LIFT = DECK + MAX_MACHINES * len(MACHINE_FIELDS) + CART_COUNT * len(CART_FIELDS)


@dataclass(frozen=True)
class Scenario:
    name: str
    rank: int
    raw_severity: int
    remaining: int
    hazard: int = WILDS
    site: int = 0
    post: bool = True
    drill_hp: int = 12
    hands: int = 2
    till: int = 3
    debt: int = 0
    gun: str = ""
    armour: bool = False
    hired_guard: bool = False
    crisis: bool = False


def seeded_draw(seed):
    steps = [seed]
    for _ in range(3):
        x = steps[-1]
        x ^= (x << 7) & 0xffff
        x ^= x >> 9
        x ^= (x << 8) & 0xffff
        steps.append(x)
    return steps, (steps[2] >> 8) * 64 >> 8, 1 + ((steps[3] >> 8) * 6 >> 8)


def pick_seed(chances, hazard, raw_severity):
    lo = sum(chances[:hazard])
    hi = lo + chances[hazard]
    assert hi > lo, (hazard, chances)
    for seed in range(1, 0x10000):
        steps, ticket, severity = seeded_draw(seed)
        if lo <= ticket < hi and severity == raw_severity:
            return steps, ticket
    raise AssertionError((chances, hazard, raw_severity))


class AwayReplay(PatentReplay):
    def __init__(self, out, rom, report):
        super().__init__(out, JOURNAL.read_bytes(), rom, report)
        self.address = self.s["_realm"]
        self.hours = self.address + TABLE["Realm"]["hours"][0]
        self.calls = []
        for symbol in ("_campaign_next", "_campaign_random", "_hours_risk_dispatch", "_sim_tick"):
            address = self.s[symbol]
            self.p.hook_register(address >> 16, address & 0xffff, self.observe, symbol)
        self.tap("start", "RESUME")
        self.tap("a", "TOWN")
        assert self.r("where") == E["CITY"] and not self.r("looking"), self.dump()
        self.startup = BytesIO()
        self.p.save_state(self.startup)

    def observe(self, symbol):
        # Remote industry mirrors Realm into the selected mine's WRAM bank.
        rng = self.address + TABLE["Realm"]["rng"][0]
        self.calls.append((symbol, int.from_bytes(bytes(self.m[rng:rng + 2]), "little")))

    def write(self, record, base, field, value, index=0):
        offset, width = TABLE[record][field]
        address = base + offset + index * width
        self.m[2, address:address + width] = value.to_bytes(width, "little")

    def holding(self, site):
        return self.address + TABLE["Realm"]["site"][0] + SIZE["Holding"] * site

    def reset(self, case):
        self.startup.seek(0)
        self.p.load_state(self.startup)
        self.calls.clear()
        self.report["inputs"] = []
        self.write("Hours", self.hours, "science", case.rank, E["HX_DISCIPLINE"])
        self.write("Realm", self.address, "agitation", 0)
        self.write("Realm", self.address, "heat", 0)
        self.write("Realm", self.address, "strikes", 0)
        self.write("Realm", self.address, "turn", 16)
        if case.crisis:
            self.write("Realm", self.address, "crisis", 1)
            self.write("Realm", self.address, "clock", 40)
        for site in range(E["TITLES"]):
            self.write("Holding", self.holding(site), "timer", 20)
            self.write("Holding", self.holding(site), "patrol", 0)

        hold = self.holding(case.site)
        for field, value in dict(owned=1, rank=0, officer=0, fault=0, strength=0, timer=1,
                                 due=0, last=0, charge=0).items():
            self.write("Holding", hold, field, value)
        self.write("Hours", self.hours, "threat", 0, case.site)
        known = hold + TABLE["Holding"]["known"][0]
        self.write("Ledger", known, "incident", 0)
        self.write("Ledger", known, "fault", 0)
        if case.hired_guard:
            leader = self.hours + TABLE["Hours"]["leader"][0]
            self.write("HoursLeader", leader, "xp", 48)
            self.write("HoursLeader", leader, "rank", 2)
            self.write("Hours", self.hours, "science", 2, E["HX_GUNNERY"])
            self.write("Hours", self.hours, "kit", 9 << 4)
            self.write("Holding", hold, "officer", 1)

        if case.site >= E["PITS"]:
            return
        crew = self.hours + TABLE["Hours"]["crew"][0] + SIZE["HoursCrew"] * case.site
        for field, value in dict(hands=case.hands, bunker=0, rule=0, wages=0).items():
            self.write("HoursCrew", crew, field, value)
        self.m[self.sim_memory(case.site, 0, 2)] = case.till.to_bytes(2, "little")
        debt = 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("debt")
        self.m[self.sim_memory(case.site, debt)] = case.debt
        self.m[self.sim_memory(case.site, LIFT + LIFT_FIELDS.index("max_hp"))] = 28 if case.armour else 20
        self.plant(case.site, BOILER, timer=100 if case.gun in ("powered", "broken", "vacant") else 0)
        self.plant(case.site, DRILL, hp=case.drill_hp)
        posts = (1 << DRILL) if case.post else 0
        if case.gun:
            count = self.sim_memory(case.site, 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("machine_count"))
            slot = self.m[count]
            self.plant(case.site, slot, x=9, y=8, kind=4, hp=0 if case.gun == "broken" else 14,
                       max_hp=14, timer=0, powered=0)
            self.m[count] += 1
            if case.gun != "vacant":
                posts |= 1 << slot
        self.m[2, crew:crew + 3] = posts.to_bytes(3, "little")

    def sim_memory(self, site, offset, width=0):
        active = site == self.r("active")
        start = (self.sim if active else self.s["_dormant"]) + offset
        address = slice(start, start + width) if width else start
        return address if active else (E["PIT_BANK"] + site, address)

    def plant(self, site, station, **fields):
        base = DECK + station * len(MACHINE_FIELDS)
        for key, value in fields.items():
            self.m[self.sim_memory(site, base + MACHINE_FIELDS.index(key))] = value

    def sim_word(self, site, field):
        address = self.sim_memory(site, 2 * WORD_FIELDS.index(field), 2)
        return int.from_bytes(bytes(self.m[address]), "little")

    def risk(self, site):
        self.tap("select", "DESK")
        if site < E["PITS"]:
            self.choose("PG_TITLES", "TITLES")
            self.choose("PG_REPORT", "REPORT", site)
            self.tap("right", "REPORT")
        else:
            self.choose("PG_CABINET", "CABINET")
            self.choose("PG_SHEET", "SHEET", E["SHEET_HOUSE"])
            ward = site >= E["DISTRICT"]
            for _ in range(24):
                if self.u("leaf") == 1 + ward:
                    break
                self.tap("down", "SHEET")
            target = E["SHEET_WARD"] + site - E["DISTRICT"] if ward else E["SHEET_SITE"] + site
            self.choose("PG_SHEET", "SHEET", target)
            self.tap("right", "SHEET")
            self.tap("right", "SHEET")
        self.choose("PG_RISK", "RISK", site)
        if self.u("tab"):
            self.tap("left", "RISK")
        lines = [self.line(5 + 2 * hazard) for hazard in range(4)]
        chances = [int(re.search(r"(\d+) in 64", line)[1]) for line in lines]
        return chances

    def close_risk(self, site):
        route = ("REPORT", "TITLES") if site < E["PITS"] else ("SHEET", "SHEET", "CABINET")
        for page in (*route, "DESK", "TOWN"):
            self.tap("b", page)

    def read_notes(self, rank, wilds, discipline):
        self.tap("right", "RISK")
        for _ in range(self.u("choices")):
            self.tap("down", "RISK")
        assert self.u("leaf") == WILDS, self.dump()
        limit = "1" if rank == 0 else f"1-{rank + 1}"
        assert self.line(4) == f"Drill hands may cut severity {limit} by 1.", self.dump()
        assert self.u("choices") <= 12 and not self.u("invalid"), self.dump()
        self.choose("OP_READ", "RISK")
        self.focus("PG_MANUAL", discipline)
        before = self.witness("wilds-away-guard")
        self.tap("a", "MANUAL")
        assert self.line(1) == "Discipline", self.dump()
        self.example("discipline-example", "severity 3 falls to 2")
        self.back("discipline-return", before)
        # The remote hiring notice can precede the odds. Check the
        # printed word and its destination on the current reading.
        rows = [self.u("row", i) for i, pair in enumerate(self.options())
                if pair == (E["PG_MANUAL"], wilds)]
        assert len(rows) == 1 and self.line(rows[0]).replace(tech["INFO"], "").startswith("Wilds"), self.dump()
        self.choose("PG_MANUAL", "MANUAL", wilds, row=rows[0])
        assert self.line(1) == "Wilds", self.dump()
        self.example("wilds-example", "severity 3 incident drops to 2")
        self.tap("b", "RISK")
        self.tap("b", "RISK")

    def example(self, label, text):
        for _ in range(70):
            lines = [self.line(y).replace(tech["INFO"], "") for y in range(3, 17)]
            if text in " ".join(line.strip() for line in lines):
                self.witness(label)
                return
            self.tap("down", "MANUAL")
        raise AssertionError((label, text, self.dump()))

    def exercise(self, case, words=None):
        self.reset(case)
        chances = self.risk(case.site)
        assert "Filed" not in self.line(15), self.dump()
        if words:
            self.read_notes(case.rank, *words)
        self.close_risk(case.site)
        self.tap("select", "DESK")
        self.tap("right", "DESK")
        self.tap("right", "DESK")
        self.choose("PG_SHIFT", "SHIFT")
        self.choose(SHIFT, "CONFIRM", 1)

        steps, ticket = pick_seed(chances, case.hazard, case.raw_severity)
        self.write("Realm", self.address, "rng", steps[0])
        sram = self.account()["journal_sha256"]
        turn = self.r("turn")
        if case.site < E["PITS"]:
            field_tick = self.sim_word(case.site, "tick")
            paid = self.sim_word(case.site, "wages_paid")

        self.calls.clear()
        self.choose("OP_ACCEPT", "WOKE" if case.crisis else "SHIFT")
        dispatches = [i for i, (name, _) in enumerate(self.calls) if name == "_hours_risk_dispatch"]
        assert len(dispatches) == 1, (case, self.calls, self.dump())
        dispatch = dispatches[0]
        assert self.calls[dispatch][1] == steps[3], (case, steps, self.calls)
        draws = [rng for name, rng in self.calls[:dispatch] if name == "_campaign_random"]
        assert draws == steps[:3], (case, steps, draws)
        assert sum(name == "_campaign_next" for name, _ in self.calls) == 1
        assert not any(name == "_sim_tick" for name, _ in self.calls)
        assert self.r("turn") == turn + 1 and self.account()["journal_sha256"] == sram
        filed = case.site >= E["DISTRICT"]
        ledger = "known" if filed else "letter"
        event = self.lease(case.site, "incident", ledger)
        fee = self.lease(case.site, "charge", ledger)
        severity = self.lease(case.site, "strength", ledger)
        expected = E["EV_ESCALATE"] if case.remaining else E["EV_GUARD"]
        assert (event, fee, severity) == (
            expected, 3 + 2 * case.remaining if case.remaining else 0, case.remaining
        ), (case, event, fee, severity, self.dump())
        if not filed:
            assert self.lease(case.site, "incident", "known") == 0
            assert self.lease(case.site, "due") > 0
        result = dict(name=case.name, site=case.site, rank=case.rank, hazard=case.hazard,
                      chances=chances, seed=steps[0], ticket=ticket, rng_at_dispatch=steps[3],
                      raw_severity=case.raw_severity, severity=severity, event=event,
                      incident_charge=fee, filed=filed)
        if case.site < E["PITS"]:
            assert self.sim_word(case.site, "tick") == field_tick
            wages = self.sim_word(case.site, "wages_paid") - paid
            assert wages == (0 if case.remaining else case.hands + 1), (case, wages)
            result.update(wages=wages, field_ticks=0)
        if words:
            self.tap("b", "DESK")
            self.tap("b", "TOWN")
            self.risk(case.site)
            assert "Filed" not in self.line(15), self.dump()
            self.witness("wilds-before-mail")
        return result


def run(rom, out):
    out.mkdir(parents=True, exist_ok=True)
    ids = json.loads((rom.parent / "menu/reader.json").read_text())["ids"]
    words = ids["HI_WILDS"], ids["HI_TECH_BASE"] + E["HX_DISCIPLINE"]
    report = dict(rom_sha256=HASH(rom.read_bytes()), source_journal=JOURNAL.name,
                  journal_sha256=HASH(JOURNAL.read_bytes()), inputs=[], captures={}, returns={})
    game = AwayReplay(out, rom, report)
    try:
        cases = [Scenario(f"rank-{rank}-at-limit", rank, rank + 1, rank) for rank in range(6)]
        cases += [Scenario(f"rank-{rank}-past-limit", rank, rank + 2, rank + 2) for rank in range(5)]
        cases += [
            Scenario("short-payroll", 5, 2, 2, till=2),
            Scenario("debt", 5, 2, 2, debt=1),
            Scenario("idle-crew", 5, 2, 2, post=False),
            Scenario("broken-drill", 5, 2, 2, drill_hp=0),
            Scenario("only-gunner", 5, 2, 2, post=False, gun="cold"),
            Scenario("powered-gun", 5, 3, 2, gun="powered"),
            Scenario("cold-gun", 5, 3, 2, gun="cold"),
            Scenario("broken-gun", 5, 3, 2, gun="broken"),
            Scenario("vacant-gun", 5, 3, 2, gun="vacant"),
            Scenario("armour-and-crew", 5, 3, 1, armour=True),
            Scenario("hired-guard-and-crew", 5, 3, 1, hired_guard=True),
            Scenario("darkness", 5, 3, 3, hazard=DARK),
            Scenario("politics", 5, 3, 3, hazard=POLITICS),
            Scenario("crime", 5, 3, 3, hazard=CRIME),
            Scenario("remote-mine", 5, 3, 2, site=1),
            Scenario("pressure-raises-severity", 1, 2, 3, site=1, crisis=True),
            Scenario("iron-depot", 5, 3, 3, site=E["DEPOT_YARD"]),
            Scenario("city-ward", 5, 3, 3, hazard=POLITICS, site=E["DISTRICT"]),
        ]
        report["cases"] = [game.exercise(case, words if case.name == "rank-2-at-limit" else None)
                           for case in cases]
        assert game.exercise(cases[0]) == report["cases"][0]
    finally:
        game.p.stop(save=False)
    report.pop("inputs")
    report["deterministic_repeat"] = True
    report["verdict"] = "pass"
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.rom.resolve(), args.out.resolve())
