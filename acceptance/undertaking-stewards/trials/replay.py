#!/usr/bin/env python3
"""Compare production on an exact cartridge through ordinary controller input."""

import argparse
from dataclasses import asdict, dataclass, replace
from importlib.metadata import version
from pathlib import Path
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[3]
MINE = ROOT / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
sys.dont_write_bytecode = True
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test
from native import LAYOUT_SIZE, MAX_MACHINES, WORLD_HEIGHT, WORLD_WIDTH
from playtest import E, SIZE, TABLE, Run, digest

CHECKPOINTS = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"
RELEASE = ROOT / "acceptance/undertaking-edition/release/undertaking.gbc"
STANDING = 8


@dataclass(frozen=True)
class Case:
    name: str
    mode: int
    bid: int = 0
    extra_hands: int = 0
    coal: int = 0
    paid_jobs: bool = False
    horizon: int = 60
    fixture: str = "a-spare-hand"
    seed: int = 0x51A7
    remote: bool = False
    orphan: bool = False
    lifecycle: bool = False
    recall: bool = False


def cases():
    result = []
    for rule, mode in (("control", 0), ("project", 2), ("standing", 2 | STANDING)):
        for market, bid in (("manual", 0), ("bid", 4)):
            result.append(Case(f"nine-{rule}-{market}", mode, bid))
        result.append(Case(f"nine-{rule}-bid-aggressive", mode, 4, extra_hands=2))
        result.append(Case(f"nine-{rule}-paid", mode, paid_jobs=True, horizon=30))
        result.append(Case(f"red-{rule}-bid", mode, 4, extra_hands=1, coal=12,
                           fixture="two-quiet-watches"))
        result.append(Case(f"red-{rule}-dormant", mode, 4, extra_hands=1, coal=12,
                           fixture="two-quiet-watches", remote=True, horizon=55))
    for name, mode in (("control", 0), ("project", 3), ("standing", 3 | STANDING)):
        result.append(Case(f"orphan-{name}-protection", mode, 4, extra_hands=1,
                           fixture="two-quiet-watches", orphan=True, horizon=70))
    for seed in (0x1629, 0xC31D):
        for rule, mode in (("project", 2), ("standing", 2 | STANDING)):
            result.append(Case(f"deed-{seed:04x}-{rule}", mode, 4, extra_hands=1,
                               fixture="", seed=seed))
    result.append(Case("nine-standing-lifecycle", 2 | STANDING, 4, horizon=30,
                       lifecycle=True))
    result.append(Case("nine-standing-recalled", 2 | STANDING, 4, horizon=30, recall=True))
    result.append(Case("nine-standing-fuel", 4 | STANDING, horizon=55))
    for rule, mode in (("project", 4), ("standing", 4 | STANDING)):
        result.append(Case(f"red-{rule}-fuel-cold", mode, extra_hands=1, horizon=45,
                           fixture="two-quiet-watches"))
    return result


class Game(Run):
    def __init__(self, folder, rom, battery=None):
        super().__init__(folder, ram=battery, rom=rom)
        deep_test.ROM = rom
        self.lens = deep_test.Lens(self)
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]

    def open_page(self, page, ref=None):
        self.pick("PG_" + page, ref)
        if self.page == "HOURS_REVIEW":
            self.back(page)
        self.check(page)

    def back_to(self, page):
        for _ in range(12):
            if self.page == page:
                return
            self.back()
        raise AssertionError(self.dump())

    def sign(self, action, arg, name):
        self.pick(E["OP_REVIEW"] + E["ACT_" + action], arg, "CONFIRM")
        terms = [line for line in self.lines() if line]
        self.capture(f"{name}-quote")
        self.pick("OP_ACCEPT")
        self.capture(f"{name}-signed")
        if self.page == "NEWS":
            self.back()
        return terms

    def plans(self, pit):
        self.back_to("MINE")
        self.open_page("WORKS", pit)
        self.open_page("PLANS", pit)

    def open_supply(self, pit):
        self.back_to("MINE")
        self.open_page("SUPPLY", pit)

    def hire_hand(self, pit, label):
        self.back_to("MINE")
        self.open_page("WORKS", pit)
        self.open_page("CREWS", pit)
        self.sign("CREW", (pit << 6) | 48, label)

    def enter_shifts(self):
        self.back_to("MINE")
        self.open_page("SHIFT")

    def hire_steward(self, pit):
        self.open_page("UPKEEP", pit)
        self.open_page("POST", pit)
        self.open_page("CANDIDATES", 0)
        self.open_page("CANDIDATE", 0)
        self.sign("RECRUIT", 0, "retainer")
        self.back_to("POST")
        self.sign("ASSIGN", (pit << 4) | 1, "appointment")
        self.back_to("MINE")
        assert self.lease(pit, "officer")

    def measure(self, pit):
        plan_base = self.hours_base + TABLE["Hours"]["plan"][0] + pit * SIZE["HoursPlanData"]
        crew_base = self.hours_base + TABLE["Hours"]["crew"][0] + pit * SIZE["HoursCrew"]
        plan = {key: self.read("HoursPlanData", plan_base, key) for key in TABLE["HoursPlanData"]}
        crew = {key: self.read("HoursCrew", crew_base, key) for key in TABLE["HoursCrew"]}
        crew["assigned"] = [self.read("HoursCrew", crew_base, "assigned", i) for i in range(3)]
        active = self.r("active")
        if pit == active:
            snapshot = self.lens.snapshot()
            topology = self.lens.topology()
        else:
            snapshot, topology = self.archived(pit)
        return dict(
            shift=self.r("turn"), quarter=self.read("Hours", self.hours_base, "quarter"),
            where=self.r("where"), active=active, looking=self.r("looking"),
            house_cash=self.r("cash"), house_receipts=self.r("receipts"), house_expense=self.r("expenses"),
            fault=self.lease(pit, "fault"), steward=self.lease(pit, "officer"),
            until_check=self.lease(pit, "timer"), plan=plan, crew=crew, topology=topology,
            **{key: value for key, value in asdict(snapshot).items() if key != "ui"},
        )

    def archived(self, pit):
        base = self.s["_dormant"]
        bank = 3 + pit
        terrain = base + LAYOUT_SIZE + 2 + MAX_MACHINES
        depth = terrain + (WORLD_HEIGHT + 1) * WORLD_WIDTH
        field = self.lens.read

        def read(label, count):
            if label == "_mine_sim":
                return self.m[bank, base:base + count]
            return field(label, count)

        self.lens.read = read
        try:
            snapshot = self.lens.snapshot()
        finally:
            self.lens.read = field
        return snapshot, dict(
            shaft_bottom=self.m[bank, depth],
            cells=[list(self.m[bank, terrain + y * WORLD_WIDTH:terrain + (y + 1) * WORLD_WIDTH])
                   for y in range(WORLD_HEIGHT)],
            surface_buildings=list(self.m[bank, depth - WORLD_WIDTH:depth]),
        )


def opening(game, case):
    if case.fixture:
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
    else:
        game.launch(note=1, seed=case.seed)
        game.enter_shifts()
        for _ in range(10):
            if game.r("cash") >= 55:
                break
            game.act("WORK")
        game.back_to("MINE")
        game.hire_steward(game.r("active"))
    if case.orphan:
        pit = E["DEEP_PIT"]
        game.travel(pit, "to-orphan-hill")
        game.sign("BUY", pit, "lease-orphan-hill")
        game.open_page("UPKEEP", pit)
        game.open_page("POST", pit)
        game.sign("ASSIGN", (pit << 4) | 2, "transfer-cato")
        game.back_to("MINE")
    return game.r("active")


def setup(game, case, pit):
    for n in range(case.extra_hands):
        game.hire_hand(pit, f"hire-{n + 1}")
    if case.coal:
        game.open_supply(pit)
        game.sign("FUEL", pit | (4 if case.coal == 12 else 0), "initial-coal")
    if case.bid:
        game.open_supply(pit)
        game.tab(1)
        game.sign("PLEDGE", pit | (case.bid << 2), "standing-bid")
    if case.mode:
        game.plans(pit)
        if case.mode & STANDING:
            game.tab(1)
        return game.sign("PLAN", (pit << 4) | case.mode, "mandate")
    return []


def signature(sample):
    return {key: sample[key] for key in ("shift", "house_cash", "fault", "steward", "plan",
                                        "crew", "topology", "mine", "machines", "lift")}


def near_reset(game, folder, rom, pit):
    before = game.measure(pit)
    game.save("saved-mandate")
    after = game.measure(pit)
    assert signature(before) == signature(after)
    trace, battery = game.stop()
    (folder / "before-reset.sav").write_bytes(battery)
    game = Game(folder / "after-reload", rom, battery)
    game.resume(before["shift"])
    assert signature(game.measure(pit)) == signature(after), "signed mandate changed after battery reload"
    return game, trace


def trial(case, rom, folder):
    folder.mkdir(parents=True, exist_ok=True)
    fixture = (CHECKPOINTS / f"{case.fixture}.sav") if case.fixture else None
    game = Game(folder / "session", rom, fixture.read_bytes() if fixture else None)
    log = dict(case=asdict(case), rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
               fixture_sha256=digest(fixture) if fixture else None, emulator=version("pyboy"),
               states={}, pad={})
    try:
        pit = opening(game, case)
        states = log["states"]
        states["opening"] = game.measure(pit)
        log["order_terms"] = setup(game, case, pit)
        states["on_file"] = game.measure(pit)
        if case.remote:
            game.travel(E["DEEP_PIT"], "to-orphan-hill")
            game.sign("BUY", E["DEEP_PIT"], "lease-orphan-hill")
            assert game.r("active") == E["DEEP_PIT"] and game.r("where") == E["DEEP_PIT"]
        game.enter_shifts()
        states["first"] = game.measure(pit)
        previous = states["first"]
        paid = 0
        for i in range(1, case.horizon + 1):
            if case.paid_jobs:
                paid += 9 if game.r("where") == E["CITY"] else 6
                game.act("WORK")
            else:
                game.act("WAIT", 1)
            now = states[f"shift-{i:02}"] = game.measure(pit)
            assert now["shift"] == previous["shift"] + 1 and not now["looking"]
            assert now["mine"]["tick"] == states["first"]["mine"]["tick"]
            assert now["crew"]["hands"] == states["first"]["crew"]["hands"]
            assert now["crew"]["rule"] == case.bid
            assert now["plan"]["spent"] <= now["plan"]["budget"]
            if not (case.lifecycle and i > 10):
                assert now["plan"]["spent"] >= previous["plan"]["spent"]
            if i in (1, 5, 20, case.horizon):
                game.capture(f"shift-{i:02}")
            if case.lifecycle and i == 5:
                game, trace = near_reset(game, folder, rom, pit)
                log["pad"]["before_reset"] = trace
                states["reloaded"] = game.measure(pit)
                game.enter_shifts()
            if case.lifecycle and i == 10:
                game.plans(pit)
                game.open_page("ORDERS", pit)
                game.sign("PLAN", pit << 4, "withdraw")
                states["withdrawn"] = game.measure(pit)
                game.enter_shifts()
            if case.recall and i == 10:
                game.back_to("MINE")
                game.open_page("UPKEEP", pit)
                game.open_page("POST", pit)
                game.sign("ASSIGN", pit << 4, "recall-steward")
                states["recalled"] = game.measure(pit)
                assert states["recalled"]["steward"] == 0
                game.enter_shifts()
                now = states["recalled"]
            previous = now
        log["paid_job_income"] = paid
        states["end"] = game.measure(pit)
        if case.lifecycle:
            assert states["end"]["plan"]["spent"] == states["withdrawn"]["plan"]["spent"]
            assert states["end"]["topology"]["surface_buildings"] == states["withdrawn"]["topology"]["surface_buildings"]
            def shape(s):
                return [[x if x >= 128 else 0 for x in row] for row in s["topology"]["cells"]]
            assert shape(states["end"]) == shape(states["withdrawn"])
        if case.recall:
            assert states["end"]["plan"]["result"] == 5
            assert states["end"]["plan"]["spent"] == states["recalled"]["plan"]["spent"]
        if case.remote:
            game.travel(pit, "return-to-red-abbey")
            states["return"] = game.measure(pit)
            assert game.r("active") == pit and game.r("where") == pit
            assert states["return"]["mine"]["sold"] >= states["end"]["mine"]["sold"]
        game.plans(pit)
        game.open_page("ORDERS", pit)
        log["work_orders"] = [line for line in game.lines() if line]
        game.capture("end-work-orders")
    finally:
        log["pad"]["final"] = game.buttons
        log["captures"] = game.captures
        (folder / "trace.json").write_text(json.dumps(log, separators=(",", ":")) + "\n")
        game.p.stop(save=False)
    print(case.name, "sold", states["first"]["mine"]["sold"], states["end"]["mine"]["sold"],
          "House", states["first"]["house_cash"], states["end"]["house_cash"],
          "plans", states["end"]["plan"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--rom", type=Path, default=RELEASE)
    parser.add_argument("--baseline", action="store_true", help="Skip standing mandates for Build 001")
    parser.add_argument("--case", action="append", choices=[case.name for case in cases()])
    parser.add_argument("--horizon", type=int, help="Override the number of recorded away shifts")
    args = parser.parse_args()
    if args.horizon is not None and args.horizon < 15:
        parser.error("--horizon must be at least 15 shifts")
    rom = args.rom.resolve()
    if args.baseline:
        assert digest(rom) == digest(RELEASE)
    selected = [case for case in cases() if not args.case or case.name in args.case]
    for case in selected:
        if args.baseline and case.mode & STANDING:
            continue
        if args.horizon is not None:
            case = replace(case, horizon=args.horizon)
        trial(case, rom, args.out.resolve() / case.name)


if __name__ == "__main__":
    main()
