#!/usr/bin/env python3
"""Carry Ada's testimony to the Moth Queen with only the native pad."""

from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "inquest"))
from play_inquest import E, Inquest, ROM, run_stage


IRIS_PLATE, BRASS_BOBBIN, CENSUS_THIMBLE, NIGHT_LAMP, SILK_RECEIPT, PEARL_LOCKET = range(12, 18)
MOTH_HEIRLOOMS = sum(1 << case for case in range(IRIS_PLATE, PEARL_LOCKET + 1))


class Moth(Inquest):
    def heirlooms(self, field):
        return sum(self.hh(field, byte) << (8 * byte) for byte in range(3))

    def five_files(self):
        assert self.hh("cases", 0) == 4  # Corda's published crossing roll
        assert self.hh("science", E["HX_ARCHIVES"]) == 1
        self.testify(IRIS_PLATE, 0, "CITY", 2)
        self.testify(IRIS_PLATE, 1, "CITY", 3, "SALT")
        self.testify(IRIS_PLATE, 2, "DEPOT_YARD", 3)
        self.testify(IRIS_PLATE, 3, "CITY", 5, effects=(("HF_UNION", 6), ("HF_GLASS", -4)))

        self.relic(IRIS_PLATE)
        panes = self.r("inventory", E["GLASS"])
        self.pick(E["OP_REVIEW"] + E["ACT_RELIC"], IRIS_PLATE, "CONFIRM")
        self.capture("iris-plate-terms")
        self.sign("RELIC", IRIS_PLATE)
        assert self.r("act_cost") == 0 and self.r("act_value") == 2
        assert self.r("act_good") == E["GLASS"] and self.r("inventory", E["GLASS"]) == panes + 2
        assert self.heirlooms("case_flags") & (1 << IRIS_PLATE)
        self.capture("iris-plate-panes")
        self.back("RELIC")
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], IRIS_PLATE) is None

        self.testify(BRASS_BOBBIN, 0, "DEPOT_YARD", 2)
        self.testify(BRASS_BOBBIN, 1, "CITY", 4, "CINDER")
        self.testify(BRASS_BOBBIN, 2, "CITY", 2)
        self.testify(BRASS_BOBBIN, 3, "CITY", 7, effects=(("HF_UNION", 7), ("HF_CLUB", -4)))
        self.testify(CENSUS_THIMBLE, 0, "CHAPEL", 3)
        self.testify(CENSUS_THIMBLE, 1, "CITY", 1)
        self.testify(CENSUS_THIMBLE, 2, "CHAPEL", 4, "GLASS")
        self.testify(CENSUS_THIMBLE, 3, "CITY", 7, "SEAL", (("HF_CHAPEL", 6), ("HF_BANK", -4)))
        self.testify(NIGHT_LAMP, 0, "CITY", 3)
        self.testify(NIGHT_LAMP, 1, "HOME_PIT", 4, "TONIC")
        self.testify(NIGHT_LAMP, 2, "CITY", 5)
        self.testify(NIGHT_LAMP, 3, "CITY", 6, "TONIC", (("HF_PHYSIC", -3), ("HF_UNION", 6)))
        self.testify(SILK_RECEIPT, 0, "RELAY", 3)
        self.testify(SILK_RECEIPT, 1, "DEPOT_YARD", 5, "COIL")
        self.testify(SILK_RECEIPT, 2, "RELAY", 4)
        self.testify(SILK_RECEIPT, 3, "DEPOT_YARD", 6, effects=(("HF_UNION", 8), ("HF_ENGINE", -4)))
        self.save("five-verdicts-signed")

    def ada_evidence(self):
        self.testify(PEARL_LOCKET, 0, "CHAPEL", 4)
        self.testify(PEARL_LOCKET, 1, "CITY", 5, "GLASS")
        self.testify(PEARL_LOCKET, 2, "CITY", 4, "ICHOR")
        assert self.heirlooms("relic") & MOTH_HEIRLOOMS == MOTH_HEIRLOOMS - (1 << PEARL_LOCKET)

        self.obtain(E["SEAL"], 2)
        self.obtain(E["GLASS"])
        self.obtain(E["TONIC"])
        self.obtain(E["ICHOR"], 2)
        self.vote()
        self.reach_place("CITY")
        self.relic(NIGHT_LAMP)
        physic = E["DISTRICT"] + E["HF_PHYSIC"]
        light = 1 << E["HZ_DARK"]
        assert not self.hh("security", physic) & light
        self.pick(E["OP_REVIEW"] + E["ACT_RELIC"], NIGHT_LAMP, "CONFIRM")
        self.capture("night-lamp-terms")
        self.sign("RELIC", NIGHT_LAMP)
        assert self.r("act_cost") == 0 and self.r("act_value") == physic
        assert self.hh("security", physic) & light
        assert self.heirlooms("case_flags") & (1 << NIGHT_LAMP)
        self.capture("night-lamp-fitted")
        self.stand()
        assert "The Moth Queen" in self.captures["awakening"]["lines"]

        self.reach_place("CHAPEL")
        before = self.current()
        assert 0 < before["clock"] <= 28
        self.here()
        self.check("CHAPEL")
        self.capture("chapel")
        self.pick(E["OP_REVIEW"] + E["ACT_WARD"], 0, "CONFIRM")
        self.capture("chapel-offer-terms")
        self.back("CHAPEL")
        assert self.current() == before
        self.choose("WARD")
        assert self.r("clock") == before["clock"] + 5 - (self.r("turn") - before["shift"])
        assert self.r("inventory", E["TONIC"]) == before["goods"][E["TONIC"]] - 1
        self.capture("chapel-offer-signed")
        self.case_file(PEARL_LOCKET)
        self.capture("ada-two-verdicts")
        self.save("before-ada-verdict")

    def ada_verdict(self, own_lamp):
        if own_lamp:
            self.testify(
                PEARL_LOCKET, 3, "CHAPEL", 6, "GLASS", (("HF_CHAPEL", 7), ("HF_CLUB", -5)), reconsider=True
            )
        else:
            self.testify(
                PEARL_LOCKET, 4, "CITY", 6, "SEAL", (("HF_CLUB", 8), ("HF_CHAPEL", -5)), reconsider=True
            )
        assert self.heirlooms("relic") & MOTH_HEIRLOOMS == MOTH_HEIRLOOMS
        self.cabinet("TREASURY")
        self.tab(2)
        assert all(
            name in self.lines()
            for name in (
                "Iris Plate",
                "Brass Bobbin",
                "Census Thimble",
                "Night Lamp",
                "Silk Receipt",
                "Pearl Locket",
            )
        )
        self.capture("six-moth-heirlooms")
        self.nav("RELIC", PEARL_LOCKET)
        self.capture("pearl-locket-awarded")
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], PEARL_LOCKET) is None
        assert not self.heirlooms("case_flags") & (1 << PEARL_LOCKET)
        self.save("after-ada-verdict")

    def open_gate(self, bonus, testimony):
        self.cabinet("PATHS")
        self.tab(E["ASCENDED"] - 1)
        self.capture("provisions")
        assert any(
            line.startswith("[i] Ichor Need 2  Held ") for line in self.captures["provisions"]["lines"]
        )
        self.leaf(1)
        assert "The clock fits this route." in self.lines()
        self.capture("road")
        self.leaf(2)
        lines = self.lines()
        locket_status = f"+{bonus}" if bonus else "unearned"
        assert f"[i] Pearl Locket {locket_status}" in lines
        resolve = int(next(line for line in lines if "Starting resolve now " in line).split()[-1])
        assert resolve == 8 + bonus
        self.capture("locket-resolve")

        self.travel(E["PEAK"], "ascent")
        self.check("MOUNT")
        assert "The Moth Queen" in self.lines()
        self.capture("summit")
        self.choose("RITE", E["ASCENDED"])
        assert self.r("strength") == resolve
        assert bool(self.heirlooms("case_flags") & (1 << PEARL_LOCKET)) == bool(bonus)
        assert testimony in self.lines()
        self.record("starting resolve verified: " + str(resolve))
        seals = self.r("inventory", E["SEAL"])
        for i, (answer, harm) in enumerate(((2, 5), (2, 3), (0, 0))):
            self.check("CLASH")
            assert self.r("round") == i
            self.capture(f"trial-{i + 1}")
            self.choose("ADVANCE", answer)
            assert self.r("act_value") == harm
            if self.r("ending"):
                break
        self.check("END")
        assert self.r("ending") == E["ASCENDED" if bonus else "DEVOURED"]
        assert self.r("strength") == bonus and self.r("clock") > 0
        assert self.r("round") == (3 if bonus else 2)
        assert self.r("inventory", E["SEAL"]) == seals - bool(bonus)
        self.record("closing resolve verified: " + str(self.r("strength")))
        self.capture("ending")
        self.nav("SCORE", 0)
        self.capture("score")
        if bonus:
            self.nav("SCORE", 1)
            assert "This testimony reached the summit." in self.lines()
            self.capture("last-testimony")
            self.nav("RELIC", PEARL_LOCKET)
            assert "Privilege recorded" in self.lines()
            self.capture("locket-used")


def stages():
    yield "moth-five-files", "bell-evidence", "five_files"
    yield "moth-evidence", "moth-five-files", "ada_evidence"
    yield "moth-own-lamp", "moth-evidence", "ada_verdict", True
    yield "moth-mill", "moth-evidence", "ada_verdict", False
    yield "moth-ascendant", "moth-own-lamp", "open_gate", 3, "Ada keeps her own face now."
    yield "moth-ascendant-mill", "moth-mill", "open_gate", 2, "A hundred hands in one locket."
    yield "moth-gateless", "moth-evidence", "open_gate", 0, "One drop for the left wing."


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
                owner_class=Moth,
                read_only=stage[2] == "open_gate",
            )


if __name__ == "__main__":
    main()
