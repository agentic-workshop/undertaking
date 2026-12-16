#!/usr/bin/env python3
"""Replay blind-player controller trails against a linked Undertaking ROM."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, PAGES, TABLE, read_symbols

ACCEPTANCE = ROOT / "acceptance"
PRACTICE = ACCEPTANCE / "undertaking-edition/release/Undertaking-Build-001-7ff2f4da.zip"
LESSON = ACCEPTANCE / "undertaking-first-shift/lessons/checkpoints/four-ore-sold.sav"
RED_ABBEY = "Undertaking/Practice/07-Red-Abbey.sav"
PAD = dict(a="a", b="b", d="down", u="up", l="left", r="right", s="start", e="select")
ROUTES = {
    "steward": (120, 3, 6),
    "patrol-local": (160, 4, 14),
    "patrol-travel": (160, 4, 14),
    "patrol-checks": (160, 4, 14),
    "patrol-prefund": (120, 2, 50),
    "loan-offers": (150, 3, 24),
    "loan-control": (150, 3, 24),
}


def digest(data):
    return sha256(data).hexdigest()


def fixture(route):
    if route == "patrol-prefund":
        path = LESSON.with_name("a-spare-hand.sav")
        return str(path.relative_to(ROOT)), path.read_bytes()
    if route in ("loan-offers", "loan-control"):
        path = LESSON.parents[1] / "continuation/checkpoints/51A7-shift-22-first-vote.sav"
        return str(path.relative_to(ROOT)), path.read_bytes()
    if route == "steward":
        with ZipFile(PRACTICE) as archive:
            return RED_ABBEY, archive.read(RED_ABBEY)
    return str(LESSON.relative_to(ROOT)), LESSON.read_bytes()


class Observation:
    """Decode the read-only state using the campaign's packed record layout."""

    def __init__(self, memory, symbols):
        self.memory = memory
        self.realm = symbols["_realm"]
        self.album = symbols["_album"]
        self.hours = self.realm + TABLE["Realm"]["hours"][0]
        self.plan = self.hours + TABLE["Hours"]["plan"][0]
        self.crew = self.hours + TABLE["Hours"]["crew"][0]
        self.holding = self.realm + TABLE["Realm"]["site"][0]

    def read(self, record, base, field, index=0):
        offset, width = TABLE[record][field]
        start = base + offset + index * width
        return int.from_bytes(self.memory[2, start:start + width], "little")

    def snapshot(self):
        state = {field: self.read("Realm", self.realm, field)
                 for field in ("turn", "cash", "receipts", "expenses", "where", "active", "travelling")}
        for field in ("claim", "maturity", "leverage", "loan_terms"):
            state[field] = self.read("Realm", self.realm, field)
        hours = lambda field, index=0: self.read("Hours", self.hours, field, index)
        state.update(quarter=hours("quarter"), works=hours("security"),
                     coal_deliveries=hours("spare"), last_coal_price=hours("spare", 3),
                     automatic_coal_paid=hours("spare", 6) + 256 * hours("spare", 7))
        for field in ("patrol", "timer", "fault", "officer", "cost"):
            state[field] = self.read("Holding", self.holding, field)
        for field in ("known", "letter"):
            ledger = self.holding + TABLE["Holding"][field][0]
            state[f"{field}_shift"] = self.read("Ledger", ledger, "tick")
        state["plan"] = {field: self.read("HoursPlanData", self.plan, field)
                         for field in TABLE["HoursPlanData"]}
        state["crew"] = {field: self.read("HoursCrew", self.crew, field)
                         for field in ("hands", "bunker", "price", "rule", "wages", "usage")}
        state["crew"]["posted"] = sum(self.read("HoursCrew", self.crew, "assigned", index).bit_count()
                                      for index in range(3))
        album = lambda field: self.read("Album", self.album, field)
        state.update(page=PAGES.get(album("page")), subject=album("ref"), tab=album("tab"))
        start = self.album + TABLE["Album"]["line"][0]
        state["text"] = [bytes(self.memory[2, x:x + 40]).split(b"\0", 1)[0].decode("ascii", "replace")
                         for x in range(start, start + 720, 40)]
        return state


def replay(route, rom, symbols, parent):
    out = parent / route
    out.mkdir()
    fixture_name, battery = fixture(route)
    boot, hold, after = ROUTES[route]
    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False, ram_file=BytesIO(battery))
    game.set_emulation_speed(0)
    observation = Observation(game.memory, symbols)
    captures = {}

    def capture(name):
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or name in captures:
            raise ValueError(f"Bad or duplicate capture name: {name}")
        path = out / f"{name}.png"
        game.screen.image.save(path)
        captures[name] = dict(lcd=path.name, sha256=digest(path.read_bytes()), **observation.snapshot())

    try:
        game.tick(boot, True)
        for line in (HERE / f"{route}.pad").read_text().splitlines():
            for token in line.partition("#")[0].split():
                if token.startswith("@"):
                    capture(token[1:])
                elif token.startswith("w"):
                    game.tick(int(token[1:]), True)
                elif token != "quit":
                    chord, _, length = token.partition(":")
                    for button in chord:
                        game.button_press(PAD[button])
                    game.tick(int(length) if length else hold, True)
                    for button in chord:
                        game.button_release(PAD[button])
                    game.tick(after, True)
    finally:
        game.stop(save=False)
    return dict(fixture=fixture_name, fixture_sha256=digest(battery),
                pad_sha256=digest((HERE / f"{route}.pad").read_bytes()), captures=captures)


class Checks:
    def __init__(self, evidence):
        self.captures = evidence["captures"]
        self.results = []

    def field(self, capture, key):
        value = self.captures[capture]
        for part in key.split("."):
            value = value[part]
        return value

    def equal(self, capture, name, seen, expected):
        self.results.append(dict(capture=capture, check=name, seen=seen, expected=expected,
                                 passed=seen == expected))

    def state(self, capture, fields):
        for key, expected in fields.items():
            self.equal(capture, key, self.field(capture, key), expected)

    def delta(self, start, end, key, expected):
        seen = self.field(end, key) - self.field(start, key)
        self.equal(end, f"{key} change from {start}", seen, expected)

    def elapsed(self, start, end, expected):
        def quarters(capture):
            return 4 * self.field(capture, "turn") + self.field(capture, "quarter")

        self.equal(end, f"elapsed quarters from {start}", quarters(end) - quarters(start), expected)

    def text(self, capture, phrase):
        lines = self.field(capture, "text")
        text = " ".join(line.replace("[i]", "").replace("\ufffd", "") for line in lines)
        seen = " ".join(text.split())
        self.results.append(dict(capture=capture, check="cartridge text", expected=phrase,
                                 seen=seen, passed=phrase.casefold() in seen.casefold()))


def check_steward(test):
    test.state("resume-nine-bells", {"where": E["HOME_PIT"], "turn": 9, "crew.hands": 2})
    test.state("hired-third-hand", {"crew.hands": 3, "crew.posted": 2})
    test.delta("resume-nine-bells", "hired-third-hand", "cash", -3)
    test.state("signed-yield", {"plan.mode": 10, "plan.budget": 100, "plan.spent": 0})
    test.state("region-map", {"where": E["HOME_PIT"], "turn": 9})
    test.state("arrived-saint-orra", {"where": E["CITY"], "turn": 10})
    test.text("review-journey", "No fare")
    test.text("visit-in-person", "Visit to work in person")
    test.state("filed-statement", {"turn": 10, "known_shift": 9, "letter_shift": 10})
    test.text("filed-statement", "Report age 1 shift")
    test.elapsed("review-journey", "arrived-saint-orra", 4)
    for capture, shift, spent, fuel, job in (
        ("laid-rails", 10, 4, 3, "Lay rails"),
        ("cut-gallery", 11, 7, 1, "Cut gallery"),
        ("fit-drill", 12, 19, 3, "Fit drill"),
    ):
        test.state(capture, {"where": E["CITY"], "turn": shift, "plan.spent": spent,
                             "crew.bunker": fuel, "crew.wages": 4})
        test.text(capture, job)
    test.state("automatic-coal", {"coal_deliveries": 1, "last_coal_price": 3,
                                  "automatic_coal_paid": 12, "crew.rule": 3})
    test.delta("cut-gallery", "fit-drill", "cash", -24)
    test.delta("resume-nine-bells", "fit-drill", "expenses", 34)
    test.delta("signed-yield", "fit-drill", "crew.usage", 6)
    test.state("withdrew-bid", {"crew.rule": 0, "plan.spent": 19})
    test.state("withdrew-order", {"plan.spent": 19, "crew.posted": 3, "automatic_coal_paid": 12})
    test.elapsed("automatic-coal", "withdrew-order", 0)
    test.delta("automatic-coal", "withdrew-order", "cash", 0)
    test.text("withdrew-order", "Further work stopped")
    test.text("ongoing-wages", "Away payroll $4")
    test.state("discharged-third-hand", {"crew.hands": 2, "crew.posted": 2})
    test.state("zero-wages", {"crew.hands": 0, "crew.posted": 0})
    test.text("zero-wages", "Away payroll $0")
    test.state("work-after-final-shift", {"plan.spent": 19, "crew.wages": 0})
    test.text("work-after-final-shift", "Order withdrawn")
    test.text("work-after-final-shift", "Fit drill")
    test.delta("withdrew-order", "work-after-final-shift", "expenses", 0)
    test.state("fuel-after-final-shift", {"coal_deliveries": 1, "automatic_coal_paid": 12})
    test.text("fuel-after-final-shift", "Manual orders only")


def check_local(test):
    test.state("vault-record", {"where": E["HOME_PIT"], "works": 8, "patrol": 0})
    test.delta("wage-canceled", "vault-record", "cash", -18)
    test.state("patrol-canceled", {"where": E["HOME_PIT"], "works": 8, "patrol": 0})
    test.delta("vault-record", "patrol-canceled", "cash", 0)
    test.elapsed("vault-record", "patrol-canceled", 0)
    test.state("patrol-record", {"where": E["HOME_PIT"], "works": 8, "patrol": 2})
    test.delta("patrol-canceled", "patrol-record", "cash", -12)
    test.text("active-odds", "Patrol checks left 2")


def check_travel(test):
    for capture, place in (
        ("exchange-away", "HOME_PIT"), ("saint-orra", "CITY"),
        ("mine-on-map", "CITY"), ("returned", "HOME_PIT"),
        ("orra-with-patrol", "CITY"), ("active-patrol-remote-details", "CITY"),
    ):
        test.state(capture, {"where": E[place]})
    test.delta("exchange-away", "saint-orra", "turn", 1)
    test.delta("mine-on-map", "returned", "turn", 1)
    test.delta("exchange-away-again", "orra-with-patrol", "turn", 1)
    test.text("details-remote", "Remote odds omit")
    test.state("wage-canceled", {"works": 0, "patrol": 0})
    test.state("wage-record", {"where": E["CITY"], "works": 4, "patrol": 0})
    test.delta("wage-canceled", "wage-record", "cash", -16)
    test.state("patrol-record", {"works": 4, "patrol": 2})
    test.delta("patrol-review", "patrol-record", "cash", -12)
    test.text("patrol-forecast", "Patrol checks left 2")
    test.state("active-patrol-remote-details", {"works": 4, "patrol": 2})
    test.text("active-patrol-remote-details", "Remote odds omit")
    test.text("active-patrol-remote-details", "Visit this")


def check_patrol_checks(test):
    for capture in ("city", "patrol-record", "one-check", "check-paused"):
        test.state(capture, {"where": E["HOME_PIT"]})
    test.state("patrol-record", {"works": 4, "patrol": 2})
    test.state("one-check", {"turn": 10, "patrol": 1, "fault": E["CLEAR"]})
    test.state("check-paused", {"turn": 20, "patrol": 1, "fault": E["STRIKE"]})
    test.text("check-paused", "Check after service resumes")
    test.text("holding-in-arrears", "Arrears")


def check_prefunded_patrol(test):
    test.state("nine-bells", {"where": E["HOME_PIT"], "cash": 27, "works": 0, "patrol": 0})
    test.text("choices", "Build one from each pair")
    test.text("court", "Wage court House pays $16")
    test.text("vault-before", "If you sign, you cannot build the Wage court here.")
    test.elapsed("nine-bells", "reserve", 0)
    test.state("reserve", {"cash": 27, "works": 0, "patrol": 0})
    test.text("reserve", "Mine now $28 To House $14 Mine after $14 Next payroll $8")
    test.text("sent", "House $41 Mine $14")
    test.delta("reserve", "sent", "receipts", 14)
    test.text("vault", "Crime 4 > 0")
    test.state("vault", {"cash": 41, "works": 0})
    test.delta("vault", "vault-receipt", "expenses", 18)
    test.state("built", {"cash": 23, "works": 8, "patrol": 0})
    test.text("built", "Wage court Unavailable")
    test.text("built", "Already built Pay chest vault")
    test.text("watch", "Darkness 1 to 0 Wilds 4 to 0")
    test.text("watch", "Quiet 59 to 64 in 64 Covers quiet checks too.")
    test.delta("watch", "hired", "expenses", 12)
    test.text("hired", "Patrols left 2")
    test.text("final", "House $11 Pit $14")
    test.state("final", {"page": "DESK", "where": E["HOME_PIT"], "cash": 11, "works": 8, "patrol": 2})
    test.elapsed("nine-bells", "final", 3)


def check_offers(test):
    test.state("start", {"turn": 22, "cash": 199, "claim": 0, "leverage": 0})
    test.text("glassworks", "Seat Glassworks")
    for name, payment in (("eberl", 37), ("grau", 40), ("falk", 35), ("lutz", 38)):
        test.text(name, "House of " + name)
        test.text(name, f"Lend $26. In 4 shifts get ${payment}.")
        test.text(name, "Automatic repayment.")
        test.state(name, {"cash": 199, "claim": 0, "quarter": 0})
    test.state("signed", {"cash": 173, "claim": 37, "maturity": 4, "quarter": 1})
    test.delta("start", "signed", "expenses", 26)
    test.text("signed", "Eberl owes $37 Auto payment in 4 shifts.")
    test.text("active", "Filed return $37 Auto payment in 4 shifts")
    test.state("one-left", {"turn": 25, "cash": 212, "claim": 37, "maturity": 1, "leverage": 0})
    test.text("one-left", "Auto payment in 1 shift")
    test.text("shift-twenty-six", "House cash change +$80")
    test.text("shift-twenty-six", "Eberl repaid $37 Profit $11")
    test.equal("shift-twenty-five", "No repayment before the due shift",
               any("repaid" in s.lower() for s in test.field("shift-twenty-five", "text")), False)
    test.state("leverage", {"turn": 26, "cash": 292, "claim": 0, "maturity": 0, "leverage": 1, "loan_terms": 1})
    test.text("leverage", "Leverage 1")
    test.elapsed("start", "leverage", 17)


def check_cancelled_loan(test):
    test.state("start", {"turn": 22, "cash": 199, "claim": 0, "leverage": 0})
    test.text("eberl", "House of Eberl")
    test.text("eberl", "Lend $26. In 4 shifts get $37.")
    test.state("shift-twenty-five", {"turn": 25, "cash": 238, "claim": 0, "maturity": 0})
    test.text("shift-twenty-six", "House cash change +$43")
    test.equal("shift-twenty-six", "No repayment on a cancelled note",
               any("repaid" in s.lower() for s in test.field("shift-twenty-six", "text")), False)
    test.state("leverage", {"turn": 26, "cash": 281, "claim": 0, "maturity": 0, "leverage": 0, "loan_terms": 0})
    test.text("leverage", "Leverage 0")
    test.elapsed("start", "leverage", 16)


def compare_loans(routes):
    signed, control = (routes[k] for k in ("loan-offers", "loan-control"))
    test = Checks(signed)
    test.equal("start", "Same opening journal", control["fixture_sha256"], signed["fixture_sha256"])

    def difference(capture, field="cash"):
        return test.field(capture, field) - control["captures"][capture][field]

    test.equal("shift-twenty-five", "Only the advance has left the House", difference("shift-twenty-five"), -26)
    test.equal("shift-twenty-six", "Extra expenses are exactly the advance",
               difference("shift-twenty-six", "expenses"), 26)
    test.equal("shift-twenty-six", "Gross repayment above other receipts",
               difference("shift-twenty-six", "receipts"), 37)
    test.equal("shift-twenty-six", "Cash profit after four shifts", difference("shift-twenty-six"), 11)
    test.equal("leverage", "Eberl grants one extra leverage", difference("leverage", "leverage"), 1)
    signed["checks"].extend(test.results)


def check(route, evidence):
    test = Checks(evidence)
    {
        "steward": check_steward,
        "patrol-local": check_local,
        "patrol-travel": check_travel,
        "patrol-checks": check_patrol_checks,
        "patrol-prefund": check_prefunded_patrol,
        "loan-offers": check_offers,
        "loan-control": check_cancelled_loan,
    }[route](test)
    return test.results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="ROM with matching adjacent .noi")
    parser.add_argument("--out", type=Path, required=True, help="new evidence directory")
    parser.add_argument("--route", choices=ROUTES, action="append", help="repeat to select routes")
    args = parser.parse_args()
    rom = args.rom.read_bytes()
    noi = args.rom.with_suffix(".noi")
    symbols = read_symbols(noi)
    if "_hours_scroll_begin" not in symbols or not 0xD000 <= symbols.get("_realm", 0) < 0xE000:
        parser.error("expected the matching Hours .noi beside the ROM")
    args.out.mkdir(parents=True, exist_ok=False)
    result = dict(rom_sha256=digest(rom), noi_sha256=digest(noi.read_bytes()), routes={})
    for route in dict.fromkeys(args.route or ROUTES):
        print(f"Replaying {route}", flush=True)
        evidence = replay(route, rom, symbols, args.out)
        evidence["checks"] = check(route, evidence)
        result["routes"][route] = evidence
    if {"loan-control", "loan-offers"} <= result["routes"].keys():
        compare_loans(result["routes"])
    result["passed"] = all(assertion["passed"] for route in result["routes"].values()
                           for assertion in route["checks"])
    path = args.out / "report.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    for route, evidence in result["routes"].items():
        for assertion in evidence["checks"]:
            if not assertion["passed"]:
                print(f'{route}/{assertion["capture"]}: {assertion["check"]}, '
                      f'expected {assertion["expected"]!r}, observed {assertion["seen"]!r}', file=sys.stderr)
    print(f"{'PASS' if result['passed'] else 'FAIL'} {path}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
