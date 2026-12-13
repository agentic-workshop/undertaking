#!/usr/bin/env python3
"""Follow ordinary R8 pad controls from the signed shift 11 journal."""
import argparse
import csv
import gzip
import json
import re
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
ROM = ROOT / "acceptance/undertaking-survey/release/ce9aaf07/undertaking.gbc"
SAVE = ROOT / "acceptance/undertaking-balance/pad/visits/shift-11.sav"
ROM_SHA = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
NOI_SHA = "da65523bcd73671ad5874bad55fba108fb59657d3074d273285a4c5dd3f03fbf"
SAVE_SHA = "f6877d2c282eaffdde4b33214db1aff7e9cb057f933deea3220e5e8e1c92e752"

sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
from qualify_rom import read_symbols


def import_symbols(path):
    # Run's helper eagerly loads its current-build default at import.
    # Bind that lookup to the archive so a local build is unnecessary.
    default = ROOT / "mine/build/campaign/undertaking.noi"
    return read_symbols(ROM.with_suffix(".noi") if path == default else path)


with patch("qualify_rom.read_symbols", import_symbols):
    from playtest import E, TABLE, Run, digest, distance, journal_records

WORKS = E["DISTRICT"]
CITY, CHAPEL, PEAK = (E[key] for key in ("CITY", "CHAPEL", "PEAK"))
GLASS, TONIC, COIL, SEAL = (E[key] for key in ("GLASS", "TONIC", "COIL", "SEAL"))
COLS, ROWS = E["TOWN_COLS"], E["TOWN_ROWS"]
CELLS = COLS * ROWS


def coordinate(cell):
    return f"{chr(ord('A') + cell // COLS)}{1 + cell % COLS}"


def nearby(cell):
    x, y = cell % COLS, cell // COLS
    if x:
        yield cell - 1
    if x < COLS - 1:
        yield cell + 1
    if y:
        yield cell - COLS
    if y < ROWS - 1:
        yield cell + COLS


def separation(a, b):
    return abs(a % COLS - b % COLS) + abs(a // COLS - b // COLS)


class Journey(Run):
    def __init__(self, folder):
        super().__init__(folder, ram=SAVE.read_bytes(), rom=ROM)
        self.rows = []
        self.screens = {}
        self.silenced = False
        self.wake_seen = False
        self.legal = set()
        self.ward_cells = {}
        self.block_earned = 0

    def advance(self, frames):
        for _ in range(frames):
            super().advance(1)
            if self.silenced or self.m[0xFF70] & 7 != 2 or not self.u("quiet"):
                continue
            super().advance(12)
            if self.u("quiet"):
                self.capture("quill-off")
                self.buttons.append((self.p.frame_count, "start"))
                self.p.button("start", delay=4)
                super().advance(12)
                assert not self.u("quiet") and not self.r("tutor")
                self.silenced = True

    def capture(self, name):
        super().capture(name)
        self.screens[name] = [s for s in self.lines() if s and s.isprintable()]

    def held(self):
        cells = {c for c in range(CELLS) if self.r("blocks", c // 8) & (1 << (c % 8))}
        assert len(cells) == sum(self.r("city_data", w) for w in range(4))
        return cells | {self.address(w) for w in range(4) if self.lease(WORKS + w, "owned")}

    def seats(self):
        return sum(self.r("votes", w) >= 3 and not self.lease(WORKS + w, "fault") for w in range(4))

    def census(self):
        self.check("TOWN")
        toggled = not self.u("overlay")
        if toggled:
            self.overlay()
        # The full plan draws one face byte for each visible address. The
        # upper bits identify the ward. Face values follow shipped cityplates.
        base = self.s["_album"] + TABLE["Album"]["printed"][0]
        faces = self.m[2, base:base + CELLS]
        edges = self.m[2, base + CELLS:base + 2 * CELLS]
        assert len(faces) == CELLS and all(face != 255 for face in faces)
        assert {i for i, n in enumerate(edges) if n & 16} == self.held()
        surface = [face & 63 for face in faces]
        self.legal = {c for c, n in enumerate(surface) if n < 4 or 15 <= n < 21 or n >= 25}
        self.ward_cells = {c: face >> 6 for c, face in enumerate(faces)}
        if toggled:
            self.overlay()
        return edges, surface

    def mark(self, label, before=None, cash_before=None, action="", argument="", cost=""):
        def cash_delivered(i):
            return self.lease(i, "earned") - self.lease(i, "bag") - self.lease(i, "remitted")

        elapsed = 0 if before is None else self.r("turn") - before
        assert elapsed <= 1 or not any(self.r("city_data", w) for w in range(4))
        if elapsed == 1:
            # No civic concessions are built in this replay. Add the base
            # rent of open wards after each one-shift campaign transaction.
            self.block_earned += sum(
                min((self.r("city_data", w) + 1) // 2, 2 * self.r("votes", w))
                for w in range(4) if not self.lease(WORKS + w, "fault")
            )
        ward_earned = sum(self.lease(WORKS + w, "earned") for w in range(4))
        self.rows.append(dict(
            frame=self.p.frame_count, inputs=len(self.buttons), label=label,
            action=action, argument=argument, action_cost=cost,
            start_shift=self.r("turn") if before is None else before,
            shift=self.r("turn"), clock=self.r("clock"), home=self.r("where"),
            cash_before=self.r("cash") if cash_before is None else cash_before, cash=self.r("cash"),
            receipts=self.r("receipts"), outlay=self.r("expenses"),
            ward_receipts=sum(cash_delivered(WORKS + w) for w in range(4)),
            workshop_earned=ward_earned - self.block_earned, block_earned=self.block_earned,
            home_ore=self.lease(0, "stock", "known"), red_ore=self.lease(1, "stock", "known"),
            pit_reports="".join(str(self.lease(i, "fault", "known")) for i in range(2)),
            ore_sold=self.r("extracted"), deeds=len(self.held()),
            votes="".join(str(self.r("votes", w)) for w in range(4)),
            closures="".join(str(int(bool(self.lease(WORKS + w, "fault")))) for w in range(4)),
            ward_seats=self.seats(), tonic=self.r("inventory", TONIC),
            seal=self.r("inventory", SEAL), resolve=self.r("strength"),
        ))

    def signed(self, action, argument=0, *, label="", cost_photo=None):
        before, cash = self.r("turn"), self.r("cash")
        if cost_photo:
            self.pick(E["OP_REVIEW"] + E["ACT_" + action], argument, "CONFIRM")
            self.capture(cost_photo)
            self.pick("OP_ACCEPT")
        else:
            self.act(action, argument)
        self.mark(label, before, cash, action, argument, self.r("act_cost"))
        if self.page == "WOKE" and action != "STAND":
            assert not self.wake_seen
            self.capture("natural-wake")
            self.wake_seen = True
            self.back()

    def go(self, place):
        self.desk()
        self.nav("WORLD")
        target = self.r("posts", place)
        self.point(target)
        self.key("a", "RIDE")
        # Travel time is confirmed on the actual route card. There are no rail
        # lines in this journey, so independently check the road distance.
        shifts = (distance(self.r("home"), target) + 1) // 2
        assert re.search(rf"Trip\s+{shifts} shifts?", self.lines()[9])
        self.signed("TRAVEL", target)
        assert self.r("where") == place

    def enter(self, cell):
        if self.page != "TOWN":
            self.here()
        self.point(cell, True)
        self.key("a")

    def map_photo(self, name):
        if self.page != "TOWN":
            self.here()
        assert not self.u("overlay")
        self.overlay()
        self.capture(name)
        self.overlay()

    def wait_shift(self, count, label):
        self.desk()
        self.nav("SHIFT")
        self.signed("WAIT", count, label=label)

    def claim_workshops(self):
        for ward in range(4):
            self.district(ward)
            self.signed("BUY", WORKS + ward, cost_photo="first-workshop" if ward == 0 else None)
        assert len(self.held()) == 4

    def market(self, good):
        if self.page == "GOOD":
            if self.u("ref") == good:
                return
            self.back("MARKET")
        if self.page != "MARKET":
            self.district(4)
        self.nav("GOOD", good)

    def procure(self, good, number=1, optional=False):
        self.market(good)
        desired = number - self.r("inventory", good)
        if not desired:
            return
        match = re.search(r"For sale\s+(\d+)\s+Held\s+(\d+)", self.lines()[8])
        assert match and int(match[2]) == number - desired
        if not int(match[1]):
            if optional:
                return
            self.pick(E["OP_ACTION"] + E["ACT_BUY_GOOD"], good, "GOOD")
            assert self.u("result") == E["NO_STOCK"]
            self.capture("seal-sold-out")
            self.mark("Seal order refused with no supply", action="NO_STOCK", argument=good)
            self.back("GOOD")
            self.wait_shift(1, "Seal stock restock")
            return self.procure(good, number)
        count = min(desired, int(match[1]))
        for _ in range(count):
            self.signed("BUY_GOOD", good, label="Rite or Chapel provisions")
        assert self.r("inventory", good) >= number or optional, self.dump()

    def survey_limits(self):
        self.district(5)
        self.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
        self.pick("OP_ACCEPT", target="BAD", allow_error=True)
        assert self.u("result") == E["NEED_VOTES"]
        self.capture("council-refused")
        self.mark("Council declines before three votes", action="NEED_VOTES")
        self.back("COUNCIL")
        self.here()
        _, kinds = self.census()
        cell = next(c for c, n in enumerate(kinds) if 21 <= n <= 24)
        self.enter(cell)
        self.capture("marsh-before-growth")
        self.back("TOWN")
        cell = next(c for c, n in enumerate(kinds) if 9 <= n < 15)
        self.enter(cell)
        self.capture("canal-no-deed")
        self.back("TOWN")

    def close_ward(self, ward):
        self.district(ward)
        if self.lease(WORKS + ward, "fault"):
            self.nav("UPKEEP", WORKS + ward)
            if "ward-closure" not in self.captures:
                self.capture("ward-closure")
            self.signed("REPAIR", WORKS + ward)
            self.back("WARD")
        if not self.r("votes", ward):
            self.signed("CANVASS", ward, label="Restore rent and deed access")

    def land(self, target):
        held = self.held()
        assert len(held) < target
        frontiers = {}
        for cell in self.legal - held:
            if cell in self.ward_cells:
                sides = len(set(nearby(cell)) & held)
                if sides:
                    frontiers[cell] = sides
        if not frontiers:
            return False
        for w in range(4):
            closed = self.lease(WORKS + w, "fault") or not self.r("votes", w)
            if closed and any(self.ward_cells[c] == w for c in frontiers):
                self.close_ward(w)
        cursor = self.u("city")
        # Prefer a nearby connected address to limit pad effort. Use a second
        # frontage as the tie-break because its visible quote is cheaper.
        cell = min(frontiers, key=lambda c: (separation(c, cursor), -frontiers[c], c))
        self.enter(cell)
        assert self.page == "BLOCK", self.dump()
        assert self.find(E["OP_REVIEW"] + E["ACT_BLOCK"], cell) is not None, self.dump()
        self.pick(E["OP_REVIEW"] + E["ACT_BLOCK"], cell, "CONFIRM")
        quote = re.search(r"Take the block\s+\$(\d+)", self.lines()[8])
        assert quote, self.dump()
        cost = int(quote[1])
        if "first-deed-quote" not in self.captures:
            self.capture("first-deed-quote")
            # Actually decline the reviewed deed, then review it afresh.
            shift, cash = self.r("turn"), self.r("cash")
            self.pick("OP_BACK", target="BLOCK")
            assert (self.r("turn"), self.r("cash"), self.held()) == (shift, cash, held)
            self.mark("Decline deed on review", action="DECLINE", argument=coordinate(cell))
            self.pick(E["OP_REVIEW"] + E["ACT_BLOCK"], cell, "CONFIRM")
        if self.find("OP_ACCEPT") is None:
            if "deed-short-cash" not in self.captures:
                self.capture("deed-short-cash")
            self.back("BLOCK")
            self.wait_shift(1, "Wait for rent to bridge deed price")
            return True
        before, cash = self.r("turn"), self.r("cash")
        self.pick("OP_ACCEPT")
        assert self.held() == held | {cell} and self.r("turn") == before + 1
        self.mark(f"{coordinate(cell)} ward {self.ward_cells[cell]}", before, cash, "BLOCK", cell, cost)
        if self.page == "WOKE":
            assert not self.wake_seen
            self.capture("natural-wake")
            self.wake_seen = True
            self.back()
        self.back("TOWN")
        return True

    def buy_tonics(self, held=6):
        if self.r("inventory", TONIC) < held:
            self.procure(TONIC, held, optional=True)
            self.back("MARKET")

    def chapel(self, trip):
        assert self.r("inventory", TONIC)
        self.go(CHAPEL)
        self.check("CHAPEL")
        if trip == 1:
            self.capture("chapel-offer")
        used = 0
        while self.r("inventory", TONIC) and self.r("clock") <= 28:
            before = self.r("clock")
            self.signed("WARD", label=f"Chapel visit {trip}")
            assert self.r("clock") == before + 5
            used += 1
        assert used
        if trip == 1:
            self.capture("chapel-clock-restored")
        self.go(CITY)

    def elect(self):
        for _ in range(15):
            if self.seats() >= 3:
                break
            ward = max((w for w in range(4)
                        if self.r("votes", w) < 3 or self.lease(WORKS + w, "fault")),
                       key=lambda w: self.r("votes", w))
            self.close_ward(ward)
            if self.r("votes", ward) < 3:
                self.district(ward)
                self.signed("CANVASS", ward, label="Secure third Council vote")
        assert self.seats() >= 3
        self.district(5)
        self.nav("VOTES")
        self.capture("council-votes")
        self.back("COUNCIL")
        self.signed("STAND", cost_photo="council-bond")
        self.check("WOKE")
        self.capture("elected")
        self.pick("OP_HERE")

    def finish(self):
        self.go(PEAK)
        self.capture("summit")
        self.signed("RITE", 1)
        for i in range(3):
            self.capture(f"trial-{i+1}")
            self.signed("ADVANCE", label="Pay the displayed Warden offering")
        self.check("END")
        assert self.r("ending") == E["SEALED"], self.dump()
        self.nav("SCORE")
        self.capture("score")


def play(folder, chapel):
    run = Journey(folder)
    run.resume(11)
    assert run.r("cash") == 277 and run.r("seed") == 0x51A7 and run.held() == set()
    assert [run.lease(i, "fault", "known") for i in range(2)] == [0, 0]
    run.mark("Signed shift 11 restored")
    run.go(CITY)
    run.check("TOWN")
    run.map_photo("city-arrival")
    run.survey_limits()
    run.claim_workshops()
    run.wait_shift(3, "Three voluntary shifts, no return to either pit")
    run.here()
    run.census()
    assert run.r("city_stage") == 2 and len(run.legal) == 126
    target = len(run.legal)
    run.mark("Both banks developed")
    run.district(6)
    run.signed("STUDY")
    run.here()
    chapel_trips = 0
    while len(run.held()) < target:
        owned = len(run.held())
        if run.r("turn") >= 24 and not run.r("inventory", SEAL):
            for good in (SEAL, GLASS, COIL):
                run.procure(good)
            run.here()
        # Gather Chapel supplies from regular market surpluses as we buy.
        if chapel and run.r("turn") % 8 == 0 and run.r("inventory", TONIC) < 6:
            run.buy_tonics()
            run.here()
        if run.r("crisis"):
            if not chapel and run.r("clock") <= 5:
                break
            if chapel and run.r("clock") <= 9:
                run.buy_tonics()
                chapel_trips += 1
                run.chapel(chapel_trips)
        assert run.land(target), (len(run.held()), target)
        now = len(run.held())
        if now != owned and now in (24, 48, 64, 72, 96, 120, 126):
            run.mark(f"{now} addresses held")
            print(run.rows[-1], flush=True)
        if now == 72 and "map-majority" not in run.captures:
            run.map_photo("map-majority")
    run.here()
    _, surface = run.census()
    run.map_photo("map-before-election")
    holdings = run.held()
    if chapel:
        assert holdings == run.legal
    with (folder / "addresses.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("address", "ward", "type", "held"))
        for cell, face in enumerate(surface):
            kind = ("workshop" if face < 4 else "block" if cell in run.legal else
                    "civic" if face < 9 else "canal")
            writer.writerow((coordinate(cell), run.ward_cells[cell], kind, int(cell in holdings)))
    if len(run.held()) < target:
        run.mark("Stopped buying to preserve the final travel and ritual window")
    run.desk()
    run.nav("BOOK")
    run.capture("house-ledger")
    run.here()
    if run.r("crisis") and run.r("clock") <= 7 and chapel:
        run.buy_tonics()
        chapel_trips += 1
        run.chapel(chapel_trips)
    run.save("signed-entry")
    run.mark("Late journal signed before Council")
    tenure = run.held()
    run.elect()
    assert run.held() == tenure
    run.finish()
    assert run.held() == tenure
    run.mark("Warden ending")
    metadata, battery = run.stop()
    assert len(battery) == 8192 and journal_records(battery)[-1]["turn"] == next(
        row["shift"] for row in run.rows if row["label"] == "Late journal signed before Council"
    )
    (folder / "pre-election.sav").write_bytes(battery)
    with (folder / "ledger.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=run.rows[0])
        writer.writeheader()
        writer.writerows(run.rows)
    (folder / "lcd-text.json").write_text(json.dumps(run.screens, indent=2) + "\n")
    metadata.update(rom_sha256=ROM_SHA, symbols_sha256=NOI_SHA, initial_save_sha256=SAVE_SHA,
                    sighted_cells=len(run.legal), held_cells=sorted(tenure),
                    chapel_trips=chapel_trips, notices_removed=["Quill"] if run.silenced else [],
                    late_save_sha256=digest(folder / "pre-election.sav"))
    del metadata["actions"]
    pad = metadata.pop("pad")
    (folder / "proof.json").write_text(json.dumps(metadata, indent=2) + "\n")
    with (folder / "pad.tsv.gz").open("wb") as stream:
        stream.write(gzip.compress(("frame\tbutton\n" + "".join(f"{frame}\t{button}\n" for frame, button in pad)).encode(), mtime=0))
    print(run.rows[-1], flush=True)




if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Write a new evidence directory")
    parser.add_argument("--without-chapel", action="store_true")
    args = parser.parse_args()
    assert not (args.output / "proof.json").exists(), "Choose a new evidence directory"
    assert digest(ROM) == ROM_SHA and digest(ROM.with_suffix(".noi")) == NOI_SHA and digest(SAVE) == SAVE_SHA
    play(args.output, chapel=not args.without_chapel)
