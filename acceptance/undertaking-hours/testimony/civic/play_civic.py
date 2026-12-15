#!/usr/bin/env python3
"""File all six Civic petitions with the native pad and retry the last verdict."""

from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "inquest"))
from play_inquest import E, FERRY_SIXPENCE, RED_THIMBLE, STILL_CLOCK, Inquest, ROM, run_stage


SECOND_SITTING, SECOND_CENSUS = 12, 14
PETITIONS = range(18, 24)
BLUE_TALLY, FARE_CLIP, BREATH_GLASS, SECOND_SEAL, PEW_KEY, BRASS_WEIGHT = PETITIONS
HEIRLOOMS = (
    "Aster's Blue Tally", "Voss's Fare Clip", "Moss's Breath Glass",
    "Arno's Second Seal", "Rill's Pew Key", "Shaw's Brass Weight",
)
FACE_IN_CUSTODY = 1


class Civic(Inquest):
    def case_file(self, case):
        self.cabinet("CASES")
        self.tab(case // 6)
        self.nav("CASE", case)

    def relic(self, identity):
        self.cabinet("TREASURY")
        self.tab(identity // 6)
        self.nav("RELIC", identity)

    def marked(self, field, case):
        return bool(self.hh(field, case // 8) & (1 << (case % 8)))

    def blocked(self, case, step, capture):
        self.case_file(case)
        self.leaf(2 if step == 4 else 1)
        before = self.current()
        self.pick(E["OP_REVIEW"] + E["ACT_CASE"], case | (step << 5), "CONFIRM")
        assert "Earlier evidence required" in self.lines()
        assert self.find("OP_ACCEPT") is None
        self.capture(capture)
        self.back("CASE")
        assert self.current() == before

    def sign(self, action, arg):
        shift, quarter = self.r("turn"), self.hh("quarter")
        super().sign(action, arg)
        assert self.hh("quarter") == (quarter + 1) % 4
        assert self.r("turn") == shift + (quarter == 3)

    def ledgers(self):
        assert self.hh("cases", BLUE_TALLY) == 3
        self.testify(SECOND_SEAL, 0, "CITY", 3)
        self.blocked(SECOND_SEAL, 1, "wage-pledge-waits-for-bread")
        self.testify(BLUE_TALLY, 3, "CITY", 5, effects=(("HF_UNION", 7), ("HF_GLASS", -4)), reconsider=True)
        for tech in ("HX_WATCH", "HX_ARCHIVES", "HX_METALLURGY", "HX_BINDING"):
            self.study(E[tech])

        self.testify(FARE_CLIP, 0, "RELAY", 2)
        self.testify(FARE_CLIP, 1, "DEPOT_YARD", 3, "SALT")
        self.testify(FARE_CLIP, 2, "CITY", 3)
        self.testify(FARE_CLIP, 4, "DEPOT_YARD", 3, effects=(("HF_ENGINE", 6), ("HF_UNION", -3)))

        self.testify(BREATH_GLASS, 0, "CITY", 3)
        self.testify(BREATH_GLASS, 1, "HOME_PIT", 4, "GLASS")
        self.testify(BREATH_GLASS, 2, "CITY", 6)
        self.testify(BREATH_GLASS, 4, "CITY", 4, "TONIC", (("HF_PHYSIC", 6), ("HF_UNION", -4)))

        self.testify(SECOND_SEAL, 1, "CITY", 4)
        self.testify(SECOND_SEAL, 2, "CITY", 5, "SEAL")
        self.testify(SECOND_SEAL, 3, "CITY", 8, effects=(("HF_SEAL", 6), ("HF_BANK", -7)))
        self.relic(SECOND_SEAL)
        seals = self.r("inventory", E["SEAL"])
        self.pick(E["OP_REVIEW"] + E["ACT_RELIC"], SECOND_SEAL, "CONFIRM")
        self.capture("second-seal-terms")
        self.sign("RELIC", SECOND_SEAL)
        assert self.r("act_cost") == 0 and self.r("act_good") == E["SEAL"] and self.r("act_value") == 1
        assert self.r("inventory", E["SEAL"]) == seals + 1 and self.marked("case_flags", SECOND_SEAL)
        self.capture("second-seal-redeemed")
        self.back("RELIC")
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], SECOND_SEAL) is None
        self.save("four-petitions-closed")

    def witnesses(self):
        self.testify(PEW_KEY, 0, "CHAPEL", 3)
        self.testify(PEW_KEY, 1, "CITY", 4, "GLASS")
        self.testify(PEW_KEY, 2, "CHAPEL", 4)
        self.reach_place("CITY")
        self.blocked(PEW_KEY, 3, "burials-wait-for-census")

        assert self.lease(E["HOME_PIT"], "owned") and self.lease(E["RED_PIT"], "owned")
        self.testify(BRASS_WEIGHT, 0, "HOME_PIT", 4)
        self.testify(BRASS_WEIGHT, 1, "RELAY", 5, "COIL")
        self.reach_place("CITY")
        self.blocked(BRASS_WEIGHT, 2, "prop-roll-waits-for-burial")

        self.testify(FERRY_SIXPENCE, 0, "RELAY", 2)
        self.testify(FERRY_SIXPENCE, 1, "DEPOT_YARD", 3, "SALT")
        self.testify(FERRY_SIXPENCE, 2, "CHAPEL", 2)
        self.testify(FERRY_SIXPENCE, 4, "CHAPEL", 3, effects=(("HF_CHAPEL", 6), ("HF_UNION", -4)))
        self.testify(SECOND_SITTING, 0, "CITY", 2)
        self.testify(SECOND_SITTING, 1, "CITY", 3, "SALT")
        self.testify(SECOND_SITTING, 2, "DEPOT_YARD", 3)
        self.testify(SECOND_SITTING, 4, "CITY", 3, "GLASS", (("HF_GLASS", 6), ("HF_UNION", -3)))
        self.testify(SECOND_CENSUS, 0, "CHAPEL", 3)
        self.testify(SECOND_CENSUS, 1, "CITY", 4)
        self.testify(SECOND_CENSUS, 2, "CHAPEL", 4, "GLASS")
        self.testify(SECOND_CENSUS, 3, "CITY", 7, "SEAL", (("HF_CHAPEL", 6), ("HF_BANK", -4)))
        self.testify(PEW_KEY, 3, "CITY", 5, effects=(("HF_UNION", 6), ("HF_CHAPEL", -5)))
        self.save("burial-claim-closed")

    def weight(self):
        self.testify(BRASS_WEIGHT, 2, "CITY", 4)
        self.blocked(BRASS_WEIGHT, 3, "shaw-waits-for-claret-list")
        self.testify(STILL_CLOCK, 0, "DEPOT_YARD", 4)
        self.testify(STILL_CLOCK, 1, "RELAY", 4, "COIL")
        self.testify(STILL_CLOCK, 2, "CITY", 3)
        self.testify(STILL_CLOCK, 4, "CITY", 3, effects=(("HF_ENGINE", 7), ("HF_UNION", -6)))
        self.testify(RED_THIMBLE, 0, "CITY", 3)
        self.testify(RED_THIMBLE, 1, "HOME_PIT", 5, "TONIC")
        self.testify(RED_THIMBLE, 2, "DEPOT_YARD", 4)
        self.testify(RED_THIMBLE, 3, "CITY", 6, effects=(("HF_UNION", 9), ("HF_PHYSIC", -6)))
        self.ready(45)
        self.case_file(BRASS_WEIGHT)
        self.capture("two-verdicts-due")
        assert not self.marked("relic", BRASS_WEIGHT)
        self.save("before-shaws-verdict")

    def brass(self, public):
        if public:
            self.testify(BRASS_WEIGHT, 3, "CITY", 5, effects=(("HF_UNION", 10), ("HF_ENGINE", -7)), reconsider=True)
        else:
            self.testify(BRASS_WEIGHT, 4, "HOME_PIT", 6, effects=(("HF_ENGINE", 7), ("HF_UNION", -6)), reconsider=True)
        self.reach_place("HOME_PIT")
        self.relic(BRASS_WEIGHT)
        pit, wilds = E["HOME_PIT"], 1 << E["HZ_WILDS"]
        assert not self.hh("security", pit) & wilds
        self.pick(E["OP_REVIEW"] + E["ACT_RELIC"], BRASS_WEIGHT, "CONFIRM")
        self.capture("brass-weight-terms")
        self.sign("RELIC", BRASS_WEIGHT)
        assert self.r("act_cost") == 0 and self.r("act_value") == pit
        assert self.hh("security", pit) & wilds and self.marked("case_flags", BRASS_WEIGHT)
        self.capture("brass-weight-fitted")
        self.back("RELIC")
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], BRASS_WEIGHT) is None
        self.sentence_face_in_custody(uphold=not public)
        self.save("all-six-petitions")

    def face_in_custody(self):
        self.cabinet("APPEAL", 255)
        self.nav("APPEAL", FACE_IN_CUSTODY)
        assert "A Face in Custody" in self.lines()
        assert "The Pledged Pew" in self.lines()
        self.tab(1)

    def sentence_face_in_custody(self, uphold):
        self.reach_place("CITY")
        self.ready(15)
        self.face_in_custody()
        before = self.current()
        assert before["cases"][SECOND_SITTING] == 5
        arg = FACE_IN_CUSTODY | (uphold << 3)
        review = E["OP_REVIEW"] + E["ACT_CURATE"]
        self.pick(review, arg ^ 8, "CONFIRM")
        self.capture("appeal-unsigned-option")
        self.back("APPEAL")
        assert self.current() == before
        self.pick(review, arg, "CONFIRM")
        self.capture("appeal-terms")
        self.sign("CURATE", arg)
        fee, good, amount = (5, E["SALT"], 2) if uphold else (6, E["GLASS"], 1)
        glass, chapel = (-5, 6) if uphold else (7, -4)
        assert (self.r("act_cost"), self.r("act_good"), self.r("act_value")) == (fee, good, amount)
        assert self.r("inventory", good) == before["goods"][good] + amount
        assert (self.hh("duties") & 2, self.hh("acclaim") & 2) == (2, 2 if uphold else 0)
        for faction, delta in ((E["HF_GLASS"], glass), (E["HF_CHAPEL"], chapel)):
            assert self.hh("standing", faction) == min(100, max(0, before["standing"][faction] + delta))
        assert self.current()["cases"] == before["cases"] and self.current()["earned"] == before["earned"]
        self.capture("appeal-ruling")
        self.back("APPEAL")

    def verify_filed(self, public):
        assert [self.hh("cases", case) for case in PETITIONS] == [4, 5, 5, 4, 4, 4 if public else 5]
        assert all(self.marked("relic", case) for case in PETITIONS)
        assert self.marked("case_flags", SECOND_SEAL) and self.marked("case_flags", BRASS_WEIGHT)
        assert self.hh("security", E["HOME_PIT"]) & (1 << E["HZ_WILDS"])
        self.cabinet("TREASURY")
        self.tab(3)
        assert all(name in self.lines() for name in HEIRLOOMS)
        self.capture("six-petition-heirlooms")
        self.case_file(BRASS_WEIGHT)
        title = "Open the safety hearing" if public else "Take the repair bond"
        assert title in self.lines()
        self.capture("shaw-verdict-filed")
        self.face_in_custody()
        assert ("Sentence commuted" if public else "Sentence upheld") in self.lines()
        assert not any(op == E["OP_REVIEW"] + E["ACT_CURATE"] for op, _ in self.options())
        self.capture("appeal-filed")


def stages():
    yield "civic-ledgers", "petition", "ledgers"
    yield "civic-witnesses", "civic-ledgers", "witnesses"
    yield "civic-weight", "civic-witnesses", "weight"
    for stage, public in (("civic-hearing", True), ("civic-bond", False)):
        yield stage, "civic-weight", "brass", public
        yield stage + "-check", stage, "verify_filed", public


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--only", action="append", choices=[stage[0] for stage in stages()])
    args = parser.parse_args()
    for stage in stages():
        if not args.only or stage[0] in args.only:
            run_stage(
                args.output.resolve(), args.rom.resolve(), *stage,
                owner_class=Civic, read_only=stage[2] == "verify_filed",
            )


if __name__ == "__main__":
    main()
