#!/usr/bin/env python3
"""Reach a four-workshop cash stall and compare wait and paid work by CGB pad."""
import argparse
import gzip
import json
import re
import sys
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "city"))
from play_city import CITY, COIL, E, GLASS, PEAK, ROM, SEAL, TONIC, WORKS
from play_city import City, Run, coordinate, digest, journal_records, nearby

ROM_SHA = "4367a4aabe71d3d2dd140d6906c7fe9ee9501e10511c1135f1cc4172f8384924"
WARDS = range(4)
WAGE = 9


class Cash(City):
    def __init__(self, output, rom, battery=None):
        Run.__init__(self, output, ram=battery, rom=rom, rules=E["T_ALL"])
        self.silenced = False
        self.wake_seen = False
        self.rows = []
        self.screens = {}
        self.visits = 0
        self.chapel_cap = 2
        self.last_sale = -1

    def capture(self, name):
        # The route can visit hundreds of pages. Keep only the decision evidence.
        pass

    def save_visit(self, name, **decision):
        # The city route also offers a Chapel journal. Save only the cash decision here.
        pass

    def witness(self, name):
        Run.capture(self, name)
        self.screens[name] = [line for line in self.lines() if line and line.isprintable()]

    def ward_faults(self):
        return [self.lease(WORKS + w, "fault") for w in WARDS]

    def books(self):
        return {
            **{key: self.r(key) for key in ("seed", "turn", "cash", "receipts", "expenses",
                                           "where", "clock", "trial_rules", "ending")},
            "deeds": len(self.held()),
            "ward_faults": self.ward_faults(),
            "ward_pending": sum(self.lease(WORKS + w, "bag") + self.lease(WORKS + w, "remitted")
                                for w in WARDS),
            "pit_pending": sum(self.lease(w, "bag") + self.lease(w, "remitted") for w in range(2)),
        }

    def please_pay(self, action, argument):
        code = E["ACT_" + action]
        review, order = E["OP_REVIEW"] + code, E["OP_ACTION"] + code
        before = self.books()
        if self.seek(order, argument, review) is None:
            self.pick(review, argument, "CONFIRM")
            if self.find("OP_ACCEPT") is None:
                self.back()
                assert self.books() == before
                return False
            self.pick("OP_ACCEPT", allow_error=True)
        else:
            self.pick(order, argument, allow_error=True)
        if self.page == "BAD":
            assert self.u("result") == E["SHORT_CASH"], self.dump()
            self.back()
            if self.page == "CONFIRM":
                self.back()
            assert self.books() == before
            return False
        while self.page in ("NEWS", "WOKE") and not self.r("ending"):
            self.back()
        return True

    def shift_order(self, action):
        self.desk()
        self.nav("SHIFT")
        self.signed(action, 1 if action == "WAIT" else 0)

    def purchase_opening(self, action, argument):
        while True:
            self.here()
            if action == "LOCAL_BUILD":
                self.nav("WORKS", argument)
            if self.please_pay(action, argument):
                return
            self.shift_order("WORK")

    def opening(self, seed):
        self.launch(note=2, seed=seed)
        self.nav("WORKS", E["HOME_PIT"])
        self.act("WITHDRAW", E["HOME_PIT"])
        self.purchase_opening("LOCAL_BUILD", E["HOME_PIT"])
        self.go(E["RED_PIT"])
        self.purchase_opening("BUY", E["RED_PIT"])
        self.purchase_opening("LOCAL_BUILD", E["RED_PIT"])
        self.go(CITY)
        assert all(self.lease(w, "owned") for w in range(2)) and not self.held()
        for w in WARDS:
            while True:
                self.liquidate()
                self.district(w)
                if self.please_pay("BUY", WORKS + w):
                    break
                self.shift_order("WORK")
        assert len(self.held()) == 4

    def care(self, ward):
        self.district(ward)
        self.nav("UPKEEP", WORKS + ward)
        quote = re.search(r"Restore service\s+\$(\d+)", self.lines()[11])
        assert quote, self.dump()
        return int(quote[1])

    def repair_prices(self):
        return [self.care(w) for w in WARDS]

    def restore_access(self):
        for w in WARDS:
            if self.lease(WORKS + w, "fault"):
                self.care(w)
                if not self.please_pay("REPAIR", WORKS + w):
                    self.shift_order("WAIT")
                return True
            if not self.r("votes", w):
                self.district(w)
                if not self.please_pay("CANVASS", w):
                    self.shift_order("WAIT")
                return True
        return False

    def acquire(self):
        self.here()
        edges, faces = self.census()
        held = self.held()
        seed = self.r("seed")
        candidates = []
        for cell in self.legal - held:
            sides = len(set(nearby(cell)) & held)
            ward = self.ward_cells[cell]
            if not sides or self.lease(WORKS + ward, "fault") or not self.r("votes", ward):
                continue
            dice = (seed + 113 * cell) & 255
            dice = ((dice ^ (dice >> 3)) + (seed >> 8)) & 255
            variant = ((dice ^ (dice << 3)) & 255) >> 6
            adjustment = -3 if sides > 1 else 4 if edges[cell] & 128 else 0
            candidates.append((self.base_price(cell, faces[cell]) + variant + adjustment, cell))
        if not candidates:
            self.shift_order("WAIT")
            return
        price, cell = min(candidates)
        self.enter(cell)
        self.pick(E["OP_REVIEW"] + E["ACT_BLOCK"], cell, "CONFIRM")
        quote = re.search(r"Take the block\s+\$(\d+)", self.lines()[8])
        assert quote and int(quote[1]) == price, (cell, price, self.dump())
        if self.find("OP_ACCEPT") is None:
            self.back("BLOCK")
            self.shift_order("WAIT")
        else:
            self.pick("OP_ACCEPT")
            assert self.held() == held | {cell}
            if self.page == "WOKE":
                self.wake_seen = True
                self.back()

    def ready_stall(self):
        state = self.books()
        if (state["cash"] >= 17 or not all(state["ward_faults"]) or state["ward_pending"]
                or state["pit_pending"] or (self.r("crisis") and state["clock"] < 5)
                or not all(self.lease(w, "fault") for w in range(2))):
            return None
        quotes = self.repair_prices()
        if state["cash"] < min(quotes):
            return quotes
        return None

    def estate(self, seed):
        self.opening(seed)
        while not self.r("ending") and self.r("turn") < 210:
            self.liquidate()
            if not self.r("research"):
                self.district(6)
                if not self.please_pay("STUDY", 0):
                    self.shift_order("WAIT")
                    continue
            if self.r("turn") >= 24:
                for good in (GLASS, COIL, SEAL):
                    self.stock(good, 1)
            quotes = self.ready_stall()
            if quotes:
                return quotes
            if self.r("turn") % 8 == 0:
                self.stock(TONIC, 6 * self.next_price(), 50)
            reserve = self.ride_length(CITY, PEAK) + 6
            if self.respite(reserve):
                continue
            if self.r("crisis") and self.r("clock") <= reserve:
                break
            if not self.restore_access():
                self.acquire()
        return None

    def stage_stall(self, seed):
        self.opening(seed)
        for _ in range(40):
            before = self.books()
            if (all(before["ward_faults"]) and not before["ward_pending"] and not before["pit_pending"]
                    and all(self.lease(w, "fault") for w in range(2))):
                break
            self.shift_order("WAIT")
        else:
            raise AssertionError(self.books())
        quotes = self.repair_prices()
        purchases = []
        while self.r("cash") >= min(quotes):
            candidates = [(self.r("price", good), good) for good in range(E["GOODS"])
                          if self.r("supply", good) and self.r("inventory", good) < 99
                          and 0 < self.r("price", good) <= self.r("cash")]
            assert candidates, self.books()
            price, good = max(candidates)
            self.market(good)
            self.signed("BUY_GOOD", good)
            purchases.append([good, price])
        assert self.ready_stall() == quotes, self.books()
        self.staging = {"before_purchases": before, "purchases": purchases}
        return quotes


def finish_trace(game):
    state = game.books()
    replay, battery = game.stop()
    assert len(battery) == 8192
    trace = {key: replay[key] for key in ("frames", "pad", "hold_frames", "captures", "journal_records")}
    trace["screens"] = game.screens
    return state, trace, battery


def fork(output, rom, battery, initial, ward, bill, action):
    game = Cash(output, rom, battery)
    game.resume(initial["turn"])
    assert game.page != "TERMS" and game.books() == initial, game.dump()
    history = []
    for _ in range(2):
        before = game.books()
        game.shift_order(action)
        after = game.books()
        assert after["turn"] == before["turn"] + 1
        assert after["expenses"] == before["expenses"] and after["ward_faults"] == before["ward_faults"]
        gain = 0 if action == "WAIT" else WAGE
        assert after["receipts"] == before["receipts"] + gain and after["cash"] == before["cash"] + gain
        history.append(after)
    game.witness(action.lower() + "-receipt")
    assert game.care(ward) == bill
    before = game.books()
    game.witness(action.lower() + "-repair-quote")
    if action == "WAIT":
        game.pick(E["OP_ACTION"] + E["ACT_REPAIR"], WORKS + ward, "BAD", allow_error=True)
        assert game.u("result") == E["SHORT_CASH"] and game.books() == before
        game.witness("wait-repair-returned")
    else:
        game.act("REPAIR", WORKS + ward)
        after = game.books()
        faults = before["ward_faults"].copy()
        faults[ward] = E["CLEAR"]
        assert after["ward_faults"] == faults and after["turn"] == before["turn"]
        assert after["expenses"] == before["expenses"] + bill and after["cash"] == before["cash"] - bill
        game.witness("work-repair-cleared")
    final, trace, final_battery = finish_trace(game)
    assert final_battery == battery, "The control sessions should not write the journal"
    return {"after_shifts": history, "after_repair_order": final}, trace


def record(game, output, rom, seed, quotes):
    initial = game.books()
    bill = min(quotes)
    ward = quotes.index(bill)
    address = coordinate(game.address(ward))
    assert game.care(ward) == bill
    game.witness("repair-at-stall")
    game.here()
    game.save("stall-journal")
    state, prepare_trace, battery = finish_trace(game)
    assert state == initial
    records = journal_records(battery)
    assert records[-1]["turn"] == state["turn"] and records[-1]["version"] == 6
    journal = output / "cash-stall.sav"
    journal.write_bytes(battery)
    print(f"Saved {journal}, pad playback reached shift {state['turn']} with ${state['cash']}",
          flush=True)
    wait, wait_trace = fork(output, rom, battery, initial, ward, bill, "WAIT")
    work, work_trace = fork(output, rom, battery, initial, ward, bill, "WORK")
    traces = {"prepare": prepare_trace, "wait": wait_trace, "work": work_trace}
    tapes = {name: trace.pop("pad") for name, trace in traces.items()}
    (output / "pad.json.gz").write_bytes(gzip.compress(json.dumps(tapes, separators=(",", ":")).encode(), mtime=0))
    proof = {
        "rom_sha256": digest(rom),
        "symbols_sha256": digest(rom.with_suffix(".noi")),
        "pyboy_version": version("pyboy"),
        "deed": f"{seed:04X}",
        "staging": getattr(game, "staging", None),
        "initial": initial,
        "repair_ward": ward,
        "repair_address": address,
        "all_repair_prices": quotes,
        "journal": {"file": journal.name, "bytes": len(battery), "sha256": digest(journal)},
        "wait": wait,
        "work": work,
        "replays": traces,
    }
    (output / "proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("Wait", wait, "\nWork", work, flush=True)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--seed", type=lambda text: int(text, 16), action="append")
    parser.add_argument("--stage", action="store_true", help="Wait for closures and spend down at the Exchange")
    return parser.parse_args()


def main():
    args = parse_args()
    rom = args.rom.resolve()
    assert digest(rom) == ROM_SHA
    for seed in args.seed or [0x0341 if args.stage else 0x133E]:
        game = Cash(args.output, rom)
        result = game.stage_stall(seed) if args.stage else game.estate(seed)
        print(f"{seed:04X}", game.books(), result, flush=True)
        if result:
            record(game, args.output, rom, seed, result)
            break
        game.p.stop(save=False)
    else:
        raise SystemExit("No qualifying four-workshop stall on the selected deeds.")


if __name__ == "__main__":
    main()
