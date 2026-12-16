#!/usr/bin/env python3
"""Replay the Hours protection, trade and Depths routes with Clock Edition LCD checks."""

from argparse import ArgumentParser
from pathlib import Path
import sys

HOURS = Path(__file__).resolve().parents[3] / "undertaking-hours"
sys.path[:0] = [str(HOURS / "journeys" / name) for name in ("protection", "market", "depths")]

from play_depths import Depths
from play_market import Merchant, STAGES
from play_protection import ABBEY, HAZARDS, Protection, protection_stages, run_stage


class ClockProtection(Protection):
    def forecast(self, name=None):
        self.check("RISK")
        self.tab(0)
        lines = self.lines()
        assert lines[1] == "Red Abbey"
        for row, hazard in zip(range(4, 12, 2), HAZARDS):
            assert lines[row].startswith(f"[i] {hazard} ")
            assert lines[row + 1].endswith(" in 64"), self.dump()
        odds = tuple(int(lines[row].strip().removesuffix(" in 64")) for row in range(5, 12, 2))
        assert sum(odds) <= 64
        if self.r("where") == ABBEY:
            patrol = self.lease(ABBEY, "patrol")
            assert lines[3] == f"Patrols left {patrol}   Quiet {64 - sum(odds)} in 64", self.dump()
        else:
            assert lines[2] == "Remote patrol use can vary."
            assert lines[3] == "Odds per check before repairs"
        if name:
            self.capture(name)
            self.observe(name, odds=odds)
        return odds


class ClockMerchant(Merchant):
    def expect_lines(self, *lines):
        # The Express receipt and waybill now call the spent seal a stamp. The route
        # separately checks the same seal flag and tests the repeat offer.
        updated = {
            "Family seal spent for this book.": "Family stamp spent.",
            "The family seal is spent.": "Family stamp spent.",
        }
        super().expect_lines(*(updated.get(line, line) for line in lines))


class ClockDepths(Depths):
    def observe(self, event, capture=False):
        if event != "first-natural-wave":
            return super().observe(event, capture)

        arrival = self.lens.snapshot()
        assert arrival.mine["wave"] == 1 and arrival.hostiles()
        # The first draw can still be updating the wave sprites. Capture
        # inside the next settled tick while the attackers are on screen.
        self.tick(arrival.mine["tick"] + 1)
        self.advance(6)
        wave = super().observe(event, capture)
        assert wave.mine["wave"] == 1 and wave.hostiles()
        return wave


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=("protection", "market", "depths"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--only", action="append")
    args = parser.parse_args()
    if args.group == "protection":
        owner = ClockProtection
        stages = [(stage[:3], stage[3]) for stage in protection_stages()]
    elif args.group == "market":
        owner = ClockMerchant
        stages = [(stage, stage[2] == "check_sale") for stage in STAGES]
    else:
        owner = ClockDepths
        stages = [
            (("depths", "gallery", "sign_before_giant"), False),
            (("depths-check", "depths", "cold_visit"), True),
        ]
    if args.only and not set(args.only) <= {stage[0] for stage, _ in stages}:
        parser.error("Unknown stage for this group.")
    for stage, read_only in stages:
        if not args.only or stage[0] in args.only:
            run_stage(args.output.resolve(), args.rom.resolve(), *stage,
                      owner_class=owner, read_only=read_only)


if __name__ == "__main__":
    main()
