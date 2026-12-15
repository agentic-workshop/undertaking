#!/usr/bin/env python3
"""Follow the Bell's testimony to the Warden rite using the native pad."""

from argparse import ArgumentParser
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "journeys"))
from play import E, Owner, ROM, run_stage


FERRY_SIXPENCE, STILL_CLOCK, RED_THIMBLE, DEAD_STAMP, HUSH_PIPE, NAME_CLAPPER = range(6)


class Inquest(Owner):
    def reach_place(self, site):
        if self.r("where") != E[site]:
            self.travel(E[site])

    def case_file(self, case):
        self.cabinet("CASES")
        self.nav("CASE", case)

    def relic(self, identity):
        self.cabinet("TREASURY")
        self.nav("RELIC", identity)

    def sign(self, action, arg):
        self.pick("OP_ACCEPT", target="NEWS")
        self.events.append([self.p.frame_count, action, arg, self.r("turn"), self.r("cash")])
        self.record(f"{action} {arg}")

    def testify(self, case, step, site, fee, good=None, effects=(), reconsider=False):
        if good and not self.r("inventory", E[good]):
            self.reach_place("CITY")
            self.obtain(E[good])
        self.reach_place(site)
        self.ready(fee)
        self.case_file(case)
        self.leaf(2 if step == 4 else 1)
        previous = self.current()
        label = f"case-{case}-{step}"
        arg = case | (step << 5)
        review = E["OP_REVIEW"] + E["ACT_CASE"]
        self.pick(review, arg, "CONFIRM")
        self.capture(label + "-terms")
        if reconsider:
            self.back("CASE")
            assert self.current() == previous
            self.pick(review, arg, "CONFIRM")
        self.sign("CASE", arg)
        assert self.hh("cases", case) == step + 1
        assert self.r("act_cost") == fee
        assert self.r("act_good") == E[good or "NONE"]
        assert self.r("act_value") == (1 if good else 0)
        if self.r("turn") == previous["shift"]:
            assert self.r("cash") == previous["cash"] - fee
            if good:
                assert self.r("inventory", E[good]) == previous["goods"][E[good]] - 1
        for faction, delta in effects:
            index = E[faction]
            expected = min(100, max(0, previous["standing"][index] + delta))
            actual = self.hh("standing", index)
            assert actual == expected, (faction, actual, expected)
        if step >= 3:
            assert self.hh("relic", case // 8) & (1 << (case % 8))
            self.capture(label + "-verdict")
        self.back("CASE")

    def strix_evidence(self):
        self.study(E["HX_WATCH"])
        self.study(E["HX_ARCHIVES"])
        self.testify(FERRY_SIXPENCE, 0, "RELAY", 2)
        self.testify(FERRY_SIXPENCE, 1, "DEPOT_YARD", 3, "SALT")
        self.testify(FERRY_SIXPENCE, 2, "CHAPEL", 2)
        self.testify(FERRY_SIXPENCE, 3, "CITY", 5, effects=(("HF_UNION", 8), ("HF_ENGINE", -5)))
        self.testify(STILL_CLOCK, 0, "DEPOT_YARD", 2)
        self.testify(STILL_CLOCK, 1, "RELAY", 4, "COIL")
        self.testify(STILL_CLOCK, 2, "CITY", 3)
        assert not self.hh("relic") & (1 << STILL_CLOCK)
        self.save("before-strix-verdict")

    def strix_verdict(self, private):
        if private:
            self.testify(
                STILL_CLOCK, 4, "CITY", 3, effects=(("HF_ENGINE", 7), ("HF_UNION", -6)), reconsider=True
            )
        else:
            self.testify(
                STILL_CLOCK,
                3,
                "DEPOT_YARD",
                5,
                "CINDER",
                (("HF_UNION", 7), ("HF_ENGINE", -6)),
                reconsider=True,
            )
        self.relic(STILL_CLOCK)
        self.capture("still-clock-earned")
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], STILL_CLOCK) is None
        self.save("after-strix-verdict")

    def last_roll(self):
        self.testify(RED_THIMBLE, 0, "CITY", 3)
        self.testify(RED_THIMBLE, 1, "HOME_PIT", 5, "TONIC")
        self.testify(RED_THIMBLE, 2, "DEPOT_YARD", 4)
        self.testify(RED_THIMBLE, 3, "CITY", 6, effects=(("HF_UNION", 9), ("HF_PHYSIC", -6)))
        self.testify(DEAD_STAMP, 0, "CITY", 3)
        self.testify(DEAD_STAMP, 1, "CHAPEL", 4, "GLASS")
        self.testify(DEAD_STAMP, 2, "DEPOT_YARD", 5)
        self.testify(DEAD_STAMP, 3, "CITY", 6, effects=(("HF_BANK", -9), ("HF_CLUB", 6)))
        self.testify(HUSH_PIPE, 0, "CITY", 4)
        self.testify(HUSH_PIPE, 1, "DEPOT_YARD", 5, "COIL")
        self.testify(HUSH_PIPE, 2, "HOME_PIT", 5)
        self.testify(HUSH_PIPE, 3, "HOME_PIT", 6, effects=(("HF_UNION", 9), ("HF_PHYSIC", -7)))
        self.testify(NAME_CLAPPER, 0, "CHAPEL", 4)
        self.testify(NAME_CLAPPER, 1, "CITY", 3, "CINDER")
        self.testify(NAME_CLAPPER, 2, "CHAPEL", 4)
        self.testify(NAME_CLAPPER, 3, "CITY", 7, "SEAL", (("HF_CHAPEL", 10), ("HF_CLUB", -8)))
        assert self.hh("relic") & 0x3F == 0x3F
        if self.r("debt"):
            self.ready(self.r("debt") + 5)
            self.district(7)
            self.nav("LOANS")
            self.choose("SETTLE")
        # A Seal uses Coil and Glass. Coil also uses Glass.
        for good in ("SEAL", "COIL", "GLASS"):
            self.obtain(E[good])
        self.vote()
        assert all(self.r("inventory", E[good]) for good in ("GLASS", "COIL", "SEAL"))

    def plan_warden_road(self, name, fits):
        self.cabinet("PATHS")
        self.tab(0)
        self.leaf(1)
        lines = self.lines()
        status = "The clock fits this route." if fits else "The clock is too short."
        assert status in lines, lines
        self.capture(name)

    def chapel_deadline(self):
        self.district(5)
        assert not self.hh("case_flags") & (1 << DEAD_STAMP)
        self.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
        terms = next(line for line in self.lines() if line.startswith("Bond "))
        bond, rate = map(int, re.findall(r"\$(\d+)", terms))
        working = sum(
            self.lease(pit, "owned") and not self.lease(pit, "fault", "known") for pit in range(E["PITS"])
        )
        assert bond == (2 - working) * rate - 12
        self.capture("bond-with-stamp")
        self.back("COUNCIL")
        self.stand()
        assert self.r("act_cost") == bond
        assert self.hh("case_flags") & (1 << DEAD_STAMP)
        self.record("Dead Stamp credited to the election")
        self.reach_place("CHAPEL")
        self.cabinet("PATHS")
        self.tab(0)
        self.leaf(1)
        quoted = next(line for line in self.lines() if "Bells before last trial" in line)
        threshold = int(quoted.split()[-1])
        assert self.r("clock") > threshold > 2
        self.cabinet("SHIFT")
        while self.r("clock") > threshold:
            self.act("WAIT", 3 if self.r("clock") - threshold >= 3 else 1)
        self.plan_warden_road("road-without-relief", fits=False)
        self.relic(STILL_CLOCK)
        self.capture("clock-unspent")
        self.save("before-clock")

    def ring_clock(self):
        self.relic(STILL_CLOCK)
        old = self.current()
        assert not self.hh("case_flags") & (1 << STILL_CLOCK)
        self.pick(E["OP_REVIEW"] + E["ACT_RELIC"], STILL_CLOCK, "CONFIRM")
        self.capture("six-shifts-quoted")
        self.back("RELIC")
        assert self.current() == old
        self.pick(E["OP_REVIEW"] + E["ACT_RELIC"], STILL_CLOCK, "CONFIRM")
        self.sign("RELIC", STILL_CLOCK)
        elapsed = self.r("turn") - old["shift"]
        assert self.r("act_cost") == 0 and self.r("act_value") == 6
        assert elapsed == 0 and self.r("clock") == old["clock"] + 6
        assert self.r("inventory", E["TONIC"]) == old["goods"][E["TONIC"]]
        assert self.hh("case_flags") & (1 << STILL_CLOCK)
        self.capture("six-shifts-credited")
        self.back("RELIC")
        self.capture("clock-spent")
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], STILL_CLOCK) is None
        self.save("after-clock")

    def warden_rite(self, relief):
        self.plan_warden_road("warden-road", fits=relief)
        self.leaf(2)
        lines = self.lines()
        self.capture("clapper-resolve")
        assert any("Name Clapper +3" in line for line in lines)
        resolve = int(next(line for line in lines if "Starting resolve now" in line).split()[-1])
        self.travel(E["PEAK"], "ascent")
        self.check("MOUNT")
        self.capture("summit")
        self.choose("RITE", E["SEALED"])
        assert self.r("strength") == resolve
        assert self.hh("case_flags") & (1 << NAME_CLAPPER)
        assert "You brought both rolls, then." in self.lines()
        for i in range(3):
            self.check("CLASH")
            assert self.r("round") == i
            self.capture(f"trial-{i + 1}")
            self.choose("ADVANCE", 0)
            if self.r("ending"):
                break
        self.check("END")
        assert self.r("ending") == E["SEALED" if relief else "DEVOURED"]
        assert self.r("round") == (3 if relief else 2) and self.r("strength")
        assert self.r("clock") == (6 if relief else 0)
        self.capture("ending")
        self.nav("SCORE")
        self.capture("score")


def stages():
    yield "bell-evidence", "public-office", "strix_evidence"
    yield "bell-public", "bell-evidence", "strix_verdict", False
    yield "bell-private", "bell-evidence", "strix_verdict", True
    yield "bell-rolls", "bell-public", "last_roll"
    yield "bell-chapel", "bell-rolls", "chapel_deadline"
    yield "bell-clock", "bell-chapel", "ring_clock"
    yield "bell-warden", "bell-clock", "warden_rite", True
    yield "bell-clockless", "bell-chapel", "warden_rite", False


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--only", action="append", choices=[stage[0] for stage in stages()])
    args = parser.parse_args()
    for stage in stages():
        if not args.only or stage[0] in args.only:
            run_stage(
                args.output.resolve(),
                args.rom.resolve(),
                *stage,
                owner_class=Inquest,
                read_only=stage[2] == "warden_rite",
            )


if __name__ == "__main__":
    main()
