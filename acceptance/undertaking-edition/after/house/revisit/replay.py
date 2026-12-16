#!/usr/bin/env python3
"""Recheck the Red Abbey cash refusal and two-mine road trip on the final ROM."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re

from playtest import E, Run, TABLE


CHECKPOINTS = (
    Path(__file__).resolve().parents[4] / "undertaking-first-shift/lessons/checkpoints"
)
ROM_HASH = "3e0a4c11a10e5ac949995d4e0e94dc5a537dc16e26836df0f32dc1772259a058"
NINE_BELLS, RED_ABBEY = E["HOME_PIT"], E["RED_PIT"]
PLACES = {NINE_BELLS: "Nine Bells", RED_ABBEY: "Red Abbey"}
PRESS_FRAMES, STEP_FRAMES = 5, 105
LEASE_ROW = "Take the lease    $53"
LOW_CASH_REVIEW = ("House cash $51", "Lease price $53", "House needs $2 more.",
                   "Find work   $6 a shift")
FUNDED_REVIEW = ("House cash $83", "Lease price $53", "House after payment $30", "A Sign")


class HouseReplay(Run):
    def __init__(self, out, rom, checkpoint, expect_fix):
        journal = (CHECKPOINTS / f"{checkpoint}.sav").read_bytes()
        super().__init__(out, journal, rom=rom)
        self.expect_fix = expect_fix
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        self.report = {
            "checkpoint": checkpoint,
            "checkpoint_sha256": sha256(journal).hexdigest(),
            "boot_frames": self.p.frame_count,
            "steps": {},
        }

    def campaign_state(self):
        return (
            self.r("where"),
            self.r("cash"),
            self.r("turn"),
            self.read("Hours", self.hours_base, "quarter"),
            self.lease(NINE_BELLS, "owned"),
            self.lease(RED_ABBEY, "owned"),
        )

    def step(self, label, buttons, page, expected, *visible, capture=False):
        for button in buttons.split():
            self.p.button(button, delay=PRESS_FRAMES)
            self.p.tick(STEP_FRAMES, True, False)
        lines = self.lines()
        screen = "\n".join(lines)
        state = self.campaign_state()
        assert self.page == page and state == expected, (label, self.page, state)
        assert all(text in screen for text in visible), (label, lines)
        where, cash, shift, quarter, nine_bells, red_abbey = state
        row = self.u("row", self.u("cursor")) if self.u("choices") else None
        step = {
            "pad": buttons,
            "frame": self.p.frame_count,
            "page": page,
            "location": PLACES[where],
            "cash": cash,
            "shift": shift,
            "quarter": quarter,
            "leases": nine_bells + red_abbey,
            "witness": list(visible),
        }
        if row is not None and page != "WORLD":
            step["selected"] = lines[row]
        if page == "WORLD":
            step["map_cell_id"] = self.r("focus")
        if capture:
            self.capture(label)
            step["lcd"] = label + ".png"
            step["png_sha256"] = self.captures[label]["sha256"]
        self.report["steps"][label] = step
        return step

    def listed_money(self):
        return re.findall(r"\$\d+", "\n".join(self.lines()))


def approach_lease(game, capture_journey=False):
    start = (NINE_BELLS, 51, 9, 0, 1, 0)
    arrived = (RED_ABBEY, 51, 10, 0, 1, 0)
    game.step("resume-nine-bells", "a a", "MINE", start, "Nine Bells", "House $51")
    game.step("objective", "select a down down a", "GOAL", start, "Lease a second mine")
    game.step("find-red-abbey", "down a", "WORLD", start, "Red Abbey", "Lease $53")
    fare = ("No fare",) if game.expect_fix and capture_journey else ()
    game.step("first-journey", "a a", "RIDE", start, "Trip   1 shift    Arrive 10", *fare,
              capture=capture_journey)
    game.step("arrival-note", "a", "HOURS_REVIEW", arrived, "Another holding", "B Continue")
    return arrived


def lease_refusal(game):
    arrived = approach_lease(game)
    game.step("note-link", "a", "MANUAL", arrived, "Holdings")
    row = game.step("lease-row", "b b", "LAND", arrived, LEASE_ROW, "House $51")
    assert row["selected"] == LEASE_ROW, row
    if game.expect_fix:
        quote = LOW_CASH_REVIEW
    else:
        quote = ("House pays $53", "A Sign  B Cancel  1/4")
    review = game.step("lease-review", "a", "CONFIRM", arrived, *quote, capture=True)
    if game.expect_fix:
        assert review["selected"] == quote[-1], review
        assert (E["OP_ACCEPT"], 0) not in game.options(), game.options()
        term = "Lease price $53"
    else:
        assert game.listed_money() == ["$53"]
        term = "House pays $53"
    game.step("lease-terms", "right", "CONFIRM", arrived, "Order terms", term)
    if game.expect_fix:
        assert game.listed_money() == ["$51", "$53", "$2"]
    else:
        assert game.listed_money() == ["$53"]
    cancel = game.step("cancel-lease", "b", "LAND", arrived, LEASE_ROW)
    assert cancel["selected"] == LEASE_ROW, cancel
    game.step("reopen-lease", "a", "CONFIRM", arrived, *quote)
    if not game.expect_fix:
        refusal = game.step("lease-refusal", "a", "BAD", arrived, "Short of House funds.",
                            "Find work   $6 a shift", capture=True)
        assert game.u("ref") == E["SHORT_CASH"], refusal
    game.step("find-work", "a", "SHIFT", arrived, "Work a gang   +$6")
    game.step("paid-job-review", "down down a", "CONFIRM", arrived, "Your job pays $6",
              "Time    1 shift")
    if game.expect_fix:
        game.step("back-to-review", "b b", "CONFIRM", arrived, *quote)
    else:
        game.step("back-to-refusal", "b b", "BAD", arrived, "Short of House funds.")
    returned = game.step("back-to-lease", "b", "LAND", arrived, LEASE_ROW, "House $51")
    assert returned["selected"] == LEASE_ROW, returned
    if game.expect_fix:
        funded_lease(game, arrived)


def funded_lease(game, arrived):
    funded = (RED_ABBEY, 83, 11, 0, 1, 0)
    signed = (RED_ABBEY, 30, 11, 1, 1, 1)
    game.step("shift-orders", "down down a", "SHIFT", arrived, "Work a gang   +$6")
    game.step("review-paid-job", "down down a", "CONFIRM", arrived,
              "Your job pays $6", "Time    1 shift")
    game.step("take-paid-job", "a", "SHIFT", funded, "House $83")
    game.step("return-funded", "b", "LAND", funded, LEASE_ROW)
    quote = game.step("funded-review", "up up a", "CONFIRM", funded, *FUNDED_REVIEW,
                      capture=True)
    assert quote["selected"] == "Sign", quote
    game.step("sign-funded-lease", "a", "MINE", signed, "Red Abbey", "House $30")


def receipt_state(game):
    return {
        "house_receipts": game.r("receipts"),
        "house_outlay": game.r("expenses"),
        "nine_bells_filed_shift": game.lease(NINE_BELLS, "tick", "known"),
        "nine_bells_dispatched_shift": game.lease(NINE_BELLS, "tick", "letter"),
        "nine_bells_cash_in_transit": game.lease(NINE_BELLS, "bag"),
        "nine_bells_delivery_in_shifts": game.lease(NINE_BELLS, "due"),
    }


def direct_lease(game):
    arrived = approach_lease(game, capture_journey=True)
    funded = (RED_ABBEY, 83, 11, 0, 1, 0)
    signed = (RED_ABBEY, 30, 11, 1, 1, 1)
    lease = game.step("lease-row", "b", "LAND", arrived, LEASE_ROW, "House $51")
    assert lease["selected"] == LEASE_ROW, lease
    review = game.step("lease-review", "a", "CONFIRM", arrived, *LOW_CASH_REVIEW)
    assert review["selected"] == LOW_CASH_REVIEW[-1], review
    game.step("find-work", "a", "SHIFT", arrived, "Work a gang   +$6")
    game.step("paid-job-review", "down down a", "CONFIRM", arrived, "Your job pays $6",
              "Time    1 shift", capture=True)
    before = receipt_state(game)
    game.step("work-paid", "a", "SHIFT", funded, "House $83", "House cash change    +$32",
              capture=True)
    paid = receipt_state(game)
    assert before["nine_bells_cash_in_transit"] == 26
    assert before["nine_bells_delivery_in_shifts"] == 1
    assert paid["nine_bells_filed_shift"] == before["nine_bells_dispatched_shift"] == 10
    assert paid["house_receipts"] - before["house_receipts"] == 6 + 26
    assert paid["house_outlay"] == before["house_outlay"]
    returned = game.step("return-to-lease", "b", "LAND", funded, LEASE_ROW, "House $83")
    assert returned["selected"] == LEASE_ROW, returned
    quote = game.step("funded-review", "a", "CONFIRM", funded, *FUNDED_REVIEW, capture=True)
    assert quote["selected"] == "Sign", quote
    game.step("signed-lease", "a", "MINE", signed, "Red Abbey", "House $30", capture=True)
    assert game.r("act_cost") == 53 and game.r("expenses") - paid["house_outlay"] == 53
    game.report["accounting"] = {
        "before_job": before,
        "after_job": paid,
        "job_wage": 6,
        "nine_bells_remittance_delivered": 26,
        "lease_price": 53,
        "after_lease": receipt_state(game),
    }


def round_trip(game):
    origin = (RED_ABBEY, 88, 16, 2, 1, 1)
    nine_bells = (NINE_BELLS, 105, 17, 2, 1, 1)
    red_abbey = (RED_ABBEY, 105, 18, 2, 1, 1)
    game.step("resume-red-abbey", "a a", "MINE", origin, "Red Abbey", "House $88")

    legs = (
        ("nine-bells", "right down down", origin, nine_bells),
        ("red-abbey", "up up left", nine_bells, red_abbey),
    )
    for label, directions, before, after in legs:
        place = PLACES[after[0]]
        arrival = after[2]
        cell = game.r("posts", after[0])
        game.step(f"{label}-map", "select down down down a", "WORLD", before,
                  PLACES[before[0]], "Here")
        target = game.step(f"{label}-map-target", directions, "WORLD", before,
                           place, "Road  1 shift")
        assert target["map_cell_id"] == cell, target
        trip = f"Trip   1 shift    Arrive {arrival}"
        fare = ("No fare",) if game.expect_fix else ()
        game.step(f"{label}-journey", "a a", "RIDE", before, place, trip,
                  "A Depart  B Cancel", *fare, capture=label == "nine-bells")
        assert game.listed_money() == [f"${before[1]}"]
        game.step(f"{label}-terms", "right", "RIDE", before, "Order terms",
                  f"Arrive {arrival}", *fare)
        assert game.listed_money() == [f"${before[1]}"]
        game.step(f"{label}-back-to-stop", "b", "TERMS", before, place, "Review journey")
        cancel = game.step(f"{label}-cancel", "b", "WORLD", before, place, "Road  1 shift")
        assert cancel["map_cell_id"] == cell, cancel
        game.step(f"{label}-reopen", "a a", "RIDE", before, place, trip)
        game.step(f"{label}-arrival", "a", "MINE", after, place,
                  f"House ${after[1]}", capture=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--expect-fix", action="store_true",
                        help="Check the low-cash quote and the no-fare road label")
    parser.add_argument("--only", choices=("lease",),
                        help="Run the direct corrected lease route into OUT/direct")
    args = parser.parse_args()
    expect_fix = args.expect_fix or args.only == "lease"
    rom_hash = sha256(args.rom.read_bytes()).hexdigest()
    if expect_fix:
        assert rom_hash != ROM_HASH, "Use the corrected ROM"
    else:
        assert rom_hash == ROM_HASH, "Use the matched baseline ROM"
    symbols = args.rom.with_suffix(".noi")
    report = {
        "rom_sha256": rom_hash,
        "noi_sha256": sha256(symbols.read_bytes()).hexdigest(),
        "pyboy": version("pyboy"),
        "press_frames": PRESS_FRAMES,
        "frames_per_button": STEP_FRAMES,
        "routes": {},
    }
    if args.only == "lease":
        out = args.out / "direct"
        routes = ((direct_lease, "a-second-mine"),)
    else:
        out = args.out
        routes = ((lease_refusal, "a-second-mine"), (round_trip, "two-quiet-watches"))
    for route, checkpoint in routes:
        game = HouseReplay(out, args.rom, checkpoint, expect_fix)
        try:
            route(game)
        finally:
            game.p.stop(save=False)
        report["routes"][route.__name__] = game.report
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"House replay passed. Evidence saved in {out}")


if __name__ == "__main__":
    main()
