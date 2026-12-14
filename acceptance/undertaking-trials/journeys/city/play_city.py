#!/usr/bin/env python3
"""Play the Saint Orra estate route on the trial cartridge using pad inputs."""
import argparse
import csv
import gzip
import json
import re
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ARCHIVE = ROOT / "acceptance/undertaking-balance/pad"
sys.path[:0] = [str(ARCHIVE / "land"), str(ROOT / "mine/campaign"),
                str(ROOT / "mine/tools/replay")]
from journey import (CHAPEL, CITY, COIL, E, GLASS, PEAK, SAVE, SAVE_SHA, SEAL,
                     TONIC, WORKS, Journey, coordinate, nearby)
from playtest import ROM, Run, digest, distance, journal_records


class City(Journey):
    def __init__(self, output, rom, rules, chapel_cap):
        Run.__init__(self, output, ram=SAVE.read_bytes(), rom=rom, rules=rules)
        self.silenced = False
        self.wake_seen = False
        self.rows = []
        self.screens = {}
        self.saved_visits = {}
        self.visits = 0
        self.chapel_cap = chapel_cap if rules & E["T_CHAPEL"] else 1
        self.last_sale = -1

    def sign_terms(self, target=None):
        self.capture("import-terms")
        super().sign_terms(target)

    def snapshot(self):
        return dict(
            shift=self.r("turn"), cash=self.r("cash"), clock=self.r("clock"),
            receipts=self.r("receipts"), expenses=self.r("expenses"), deeds=len(self.held()),
            tonics=self.r("inventory", TONIC), seats=self.seats(), resolve=self.r("strength"),
            pit_books="".join(str(self.lease(i, "fault", "known")) for i in range(2)),
            pits_live="".join(str(self.lease(i, "fault")) for i in range(2)),
            gross=sum(self.lease(WORKS + w, "earned") for w in range(4)),
            ward_spent=sum(self.lease(WORKS + w, "spent") for w in range(4)),
            ward_pending=sum(self.lease(WORKS + w, "bag") + self.lease(WORKS + w, "remitted")
                             for w in range(4)),
        )

    def record(self, action, arg, label, before, cost=""):
        after = self.snapshot()
        assert after["cash"] + after["expenses"] + before["receipts"] == (
            before["cash"] + before["expenses"] + after["receipts"])
        self.rows.append(dict(frame=self.p.frame_count, action=action, argument=arg,
                              label=label, quoted=cost,
                              **{f"before_{k}": v for k, v in before.items()}, **after))

    def mark(self, label):
        self.record("", "", label, self.snapshot())

    def signed(self, action, argument=0, *, label="", cost_photo=None):
        before = self.snapshot()
        if cost_photo:
            self.pick(E["OP_REVIEW"] + E["ACT_" + action], argument, "CONFIRM")
            self.capture(cost_photo)
            self.pick("OP_ACCEPT")
        else:
            self.act(action, argument)
        cost = self.r("act_cost") if action in ("BUY", "BLOCK", "REPAIR", "STUDY", "CANVASS", "STAND") else ""
        self.record(action, argument, label, before, cost)
        if self.page == "WOKE" and action != "STAND":
            assert not self.wake_seen, self.dump()
            self.capture("natural-wake")
            self.wake_seen = True
            self.back()

    def wait_for(self, label):
        self.wait_shift(1, label)

    def save_visit(self, name, **decision):
        self.save(f"{name}-journal")
        # Read the exact one-bank battery after the ordinary SRAM write.
        # PyBoy requires an exclusive slice end below 0xC000 for bank reads.
        battery = bytes(self.m[0, 0xA000:0xBFFF]) + bytes([self.m[0, 0xBFFF]])
        records = journal_records(battery)
        assert any(r["turn"] == self.r("turn") and r["version"] == 6 for r in records)
        path = self.out / f"{name}.sav"
        path.write_bytes(battery)
        self.saved_visits[name] = dict(frame=self.p.frame_count, sha256=digest(path),
                                       where=self.r("where"), **self.snapshot(), **decision)

    def stock(self, good, number, reserve=0):
        while (self.r("inventory", good) < number and self.r("supply", good)
               and self.r("cash") >= self.r("price", good) + reserve):
            self.market(good)
            self.signed("BUY_GOOD", good)

    def liquidate(self):
        shift = self.r("turn")
        if shift < 22 or shift == self.last_sale:
            return
        self.last_sale = shift
        for good in range(E["RAW"]):
            if not self.r("inventory", good) or self.r("supply", good) == 99:
                continue
            self.market(good)
            op = E["OP_ACTION"] + E["ACT_SELL_GOOD"]
            row = self.seek(op, good)
            assert row is not None, self.dump()
            while self.u("cursor") != row:
                self.key("down", "GOOD")
            before = self.snapshot()
            held = self.r("inventory", good)
            self.key("left", "GOOD")
            quantity = self.u("mark")
            assert 0 < quantity < 100, self.dump()
            first_ichor = good == E["ICHOR"] and "ichor-lot-quote" not in self.captures
            if first_ichor:
                self.capture("ichor-lot-quote")
            self.key("a", "GOOD")
            assert self.r("turn") == shift and self.r("inventory", good) == held - quantity
            if first_ichor:
                self.capture("ichor-lot-post")
            self.record("SELL_LOT", good, f"{quantity} units", before)
            self.back("GOOD")

    def ride_length(self, origin, destination):
        return (distance(self.r("posts", origin), self.r("posts", destination)) + 1) // 2

    def next_price(self):
        return min(self.visits + 1, self.chapel_cap)

    def respite(self, reserve):
        if not self.r("crisis") or self.r("clock") > reserve + 4:
            return False
        road = self.ride_length(CITY, CHAPEL)
        if self.r("clock") <= road:
            return False
        price = self.next_price()
        self.stock(TONIC, 6 * price)
        usable = self.r("inventory", TONIC) // price
        if not usable or self.r("clock") + 5 * usable <= 2 * road + reserve:
            self.mark("Chapel stock or purse cannot buy the required travel window")
            return False
        self.go(CHAPEL)
        self.check("CHAPEL")
        trip = self.visits + 1
        if trip <= 3:
            self.capture(f"chapel-{trip}-quote")
        if trip == 2:
            self.save_visit("repeat-chapel", price=price)
            self.mark("Saved before signing a repeat Chapel offering")
        offerings = 0
        while self.r("inventory", TONIC) >= price and self.r("clock") <= 28:
            clock, stock, shift = self.r("clock"), self.r("inventory", TONIC), self.r("turn")
            self.signed("WARD", label=f"Visit {trip}")
            assert (self.r("clock"), self.r("inventory", TONIC), self.r("turn")) == (clock + 5, stock - price, shift)
            offerings += 1
            if trip == 2 and offerings == 1:
                self.capture("chapel-2-first-offering")
        if trip <= 3:
            self.capture(f"chapel-{trip}-post")
        self.visits = trip
        self.go(CITY)
        return True

    def restore_ward(self):
        for w in range(4):
            item = WORKS + w
            if self.lease(item, "fault"):
                self.district(w)
                self.nav("UPKEEP", item)
                self.priced("REPAIR", item)
                return True
            if not self.r("votes", w):
                self.district(w)
                self.priced("CANVASS", w)
                return True
        return False

    def priced(self, action, arg=0, photo=None):
        code = E["ACT_" + action]
        if self.seek(E["OP_REVIEW"] + code, arg) is None:
            price = self.r("price", arg) if action == "BUY_GOOD" else None
            assert price is None or self.r("cash") >= price, self.dump()
            self.signed(action, arg)
            return True
        self.pick(E["OP_REVIEW"] + code, arg, "CONFIRM")
        if photo:
            self.capture(photo)
        if self.find("OP_ACCEPT") is None:
            self.back()
            self.wait_for(f"Wait for cash for {action.lower()}")
            return False
        before = self.snapshot()
        self.pick("OP_ACCEPT")
        self.record(action, arg, "", before, self.r("act_cost"))
        if self.page == "WOKE" and action != "STAND":
            assert not self.wake_seen
            self.capture("natural-wake")
            self.wake_seen = True
            self.back()
        return True

    def base_price(self, cell, face):
        if face < 17:
            return 14
        if face < 21:
            return 7
        if face < 41:
            return (6, 10, 11, 9)[(face - 25) // 4]
        if face < 47 or 55 <= face <= 58 or face == 62:
            return 11
        if face < 59:
            return 8
        # Shared road-surface faces do not distinguish quays from avenues.
        # Derive the two river banks for this row from the signed deed seed.
        y, x = divmod(cell, 13)
        hints = self.r("seed") >> (10 if y < 5 else 12)
        mouth, reach = (7 if hints & 1 else 5), (7 if hints & 2 else 5)
        d = min(y, 10 - y)
        outer = mouth if d <= 1 else 6 if d == 5 else reach
        inner = mouth if not d else 6 if d >= 4 else reach
        return 11 if x + 1 == min(inner, outer) or x == max(inner, outer) + 1 else 8

    def acquire(self):
        self.here()
        edges, faces = self.census()
        held = self.held()
        candidates = {}
        for cell in self.legal - held:
            sides = len(set(nearby(cell)) & held)
            if not sides:
                continue
            seed = self.r("seed")
            dice = (seed + 113 * cell) & 255
            dice = ((dice ^ (dice >> 3)) + (seed >> 8)) & 255
            variant = ((dice ^ (dice << 3)) & 255) >> 6
            adjustment = -3 if sides > 1 else 4 if edges[cell] & 128 else 0
            candidates[cell] = self.base_price(cell, faces[cell]) + variant + adjustment
        if not candidates:
            self.wait_for("Wait for a purchasable frontier")
            return
        cell = min(candidates, key=lambda c: (candidates[c], c))
        self.enter(cell)
        self.pick(E["OP_REVIEW"] + E["ACT_BLOCK"], cell, "CONFIRM")
        quote = re.search(r"Take the block\s+\$(\d+)", self.lines()[8])
        assert quote and int(quote[1]) == candidates[cell], (cell, candidates[cell], self.dump())
        ward = self.ward_cells[cell]
        fourth = self.r("city_data", ward) == 3 and "fourth-block-quote" not in self.captures
        mature = self.r("city_data", ward) >= 20 and "mature-estate-quote" not in self.captures
        if fourth:
            self.back("BLOCK")
            self.save_visit("fourth-block", address=coordinate(cell), cell=cell, price=candidates[cell])
            self.pick(E["OP_REVIEW"] + E["ACT_BLOCK"], cell, "CONFIRM")
            self.capture("fourth-block-quote")
        if mature:
            self.capture("mature-estate-quote")
        if self.find("OP_ACCEPT") is None:
            self.back("BLOCK")
            self.wait_for("Wait for cash for a deed")
            return
        before = self.snapshot()
        self.pick("OP_ACCEPT")
        assert self.held() == held | {cell}
        self.record("BLOCK", cell, coordinate(cell), before, candidates[cell])
        if self.page == "WOKE":
            self.capture("natural-wake")
            self.wake_seen = True
            self.back()
        if fourth or mature:
            self.district(ward)
            self.nav("PRECINCT", ward)
            self.capture("fourth-block-post" if fourth else "mature-estate-post")
        if len(self.held()) in (24, 48, 72, 96, 120, 126):
            print(self.rules, self.snapshot(), flush=True)

    def save_map(self):
        self.here()
        _, faces = self.census()
        holdings = self.held()
        with (self.out / "addresses.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("address", "ward", "kind", "held"))
            for cell, face in enumerate(faces):
                kind = "workshop" if face < 4 else "block" if cell in self.legal else "civic" if face < 9 else "canal"
                writer.writerow((coordinate(cell), self.ward_cells[cell], kind, int(cell in holdings)))
        self.map_photo("city-before-election")

    def play(self):
        self.resume(11)
        assert self.r("seed") == 0x51A7 and self.r("cash") == 277 and not self.held()
        assert [self.lease(i, "fault", "known") for i in range(2)] == [0, 0]
        self.mark("Signed shift 11 restored")
        self.go(CITY)
        self.claim_workshops()
        while not self.r("ending") and len(self.held()) < 126:
            self.liquidate()
            if not self.r("research"):
                self.district(6)
                if not self.priced("STUDY"):
                    continue
            if self.r("turn") >= 24:
                for good in (GLASS, COIL, SEAL):
                    self.stock(good, 1)
            if self.r("turn") % 8 == 0:
                self.stock(TONIC, 6 * self.next_price(), 50)
            reserve = self.ride_length(CITY, PEAK) + 6
            if self.respite(reserve):
                continue
            if self.r("crisis") and self.r("clock") <= reserve:
                self.mark("Leave land to preserve the summit window")
                break
            if not self.restore_ward():
                self.acquire()
        self.save_map()
        while not self.r("victory") and not self.r("ending"):
            self.liquidate()
            reserve = self.ride_length(CITY, PEAK) + 2
            if self.r("crisis") and self.r("clock") <= reserve:
                if self.respite(reserve):
                    continue
                self.mark("Missed the summit window")
                while not self.r("ending"):
                    self.wait_for("See the clock to its resolution")
                break
            for good in (GLASS, COIL, SEAL):
                self.stock(good, 1)
            if not all(self.r("inventory", good) for good in (GLASS, COIL, SEAL)):
                self.wait_for("Wait for Warden provisions")
                continue
            if self.seats() >= 3:
                self.district(5)
                if "council-quote" not in self.captures:
                    self.capture("council-quote")
                self.priced("STAND")
                continue
            ward = max((w for w in range(4) if self.r("votes", w) < 3 or self.lease(WORKS + w, "fault")),
                       key=lambda w: self.r("votes", w))
            self.district(ward)
            if self.lease(WORKS + ward, "fault"):
                self.nav("UPKEEP", WORKS + ward)
                self.priced("REPAIR", WORKS + ward)
            else:
                self.priced("CANVASS", ward)
        if self.r("victory") and not self.r("ending"):
            self.capture("elected")
            self.pick("OP_HERE")
            self.save_visit("before-ascent")
            self.mark("Saved with Council victory before the Warden ascent")
            tenure = self.held()
            self.finish()
            assert self.held() == tenure
        else:
            self.check("END")
            self.nav("SCORE")
            self.capture("score")
        self.mark("Warden ending" if self.r("ending") == E["SEALED"] else "Empty Chair ending")


def write_evidence(run, output, rom):
    proof, battery = run.stop()
    (output / "visits.sav").write_bytes(battery)
    proof.update(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
                 initial_save_sha256=SAVE_SHA, rules=run.rules, chapel_trips=run.visits,
                 pyboy_version=version("pyboy"), expected_chapel_cap=run.chapel_cap,
                 saved_visits=run.saved_visits,
                 visits_sha256=digest(output / "visits.sav"))
    pad = proof.pop("pad")
    proof.pop("actions")
    with (output / "ledger.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=run.rows[0])
        writer.writeheader()
        writer.writerows(run.rows)
    (output / "lcd-text.json").write_text(json.dumps(run.screens, indent=2) + "\n")
    (output / "proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    tape = "frame\tbutton\n" + "".join(f"{frame}\t{button}\n" for frame, button in pad)
    (output / "pad.tsv.gz").write_bytes(gzip.compress(tape.encode(), mtime=0))
    print(run.rules, run.rows[-1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--rules", type=int, default=E["T_ALL"])
    parser.add_argument("--chapel-cap", type=int, choices=(1, 2, 3), default=2)
    args = parser.parse_args()
    assert not args.output.exists(), "Choose a fresh evidence directory"
    assert digest(SAVE) == SAVE_SHA and journal_records(SAVE.read_bytes())[-1]["turn"] == 11
    game = City(args.output, args.rom.resolve(), args.rules, args.chapel_cap)
    game.play()
    write_evidence(game, args.output, args.rom.resolve())
