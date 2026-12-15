#!/usr/bin/env python3
"""Follow the Stag's right of passage to an Usurper rite with the native pad."""

from argparse import ArgumentParser
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "inquest"))
from play_inquest import E, Inquest, ROM, run_stage


PEG, TINE, LANTERN, WATER_KEY, MILEPOST, RING = range(6, 12)


class Stag(Inquest):
    def case_file(self, case):
        self.cabinet("CASES")
        self.tab(1)
        self.nav("CASE", case)

    def relic(self, identity):
        self.cabinet("TREASURY")
        self.tab(1)
        self.nav("RELIC", identity)

    def marked(self, field, identity):
        return bool(self.hh(field, identity // 8) & (1 << (identity % 8)))

    def ruling(self, case, site, fee, backer, gain, rival, loss, good=None):
        self.testify(case, 3, site, fee, good, ((backer, gain), (rival, loss)))

    def milk_and_hounds(self):
        self.testify(PEG, 0, "HOME_PIT", 2)
        self.testify(PEG, 1, "HOME_PIT", 3, "SALT")
        self.testify(PEG, 2, "CITY", 4)
        self.ruling(PEG, "HOME_PIT", 6, "HF_UNION", 5, "HF_ENGINE", -3)
        self.testify(TINE, 0, "CHAPEL", 3)
        self.testify(TINE, 1, "RELAY", 4, "CINDER")
        self.testify(TINE, 2, "CITY", 5)
        self.ruling(TINE, "CHAPEL", 7, "HF_CHAPEL", 6, "HF_CLUB", -5)
        self.relic(TINE)
        before = self.r("leverage")
        self.capture("tine-available")
        self.choose("RELIC", TINE)
        assert self.marked("case_flags", TINE)
        assert self.r("leverage") == before + 3
        self.capture("tine-spent")
        self.save("after-the-horn")

    def commission_line(self):
        first, last = sorted((E["CITY"], E["DEPOT_YARD"]))
        pair = last * (last - 1) // 2 + first
        self.cabinet("LINES")
        self.tab(1)
        self.nav("LINK", pair)
        quote = next(line for line in self.lines() if line.startswith("New track"))
        price = int(re.search(r"\$(\d+)", quote)[1])
        if self.r("cash") < price:
            self.ready(price)
            self.cabinet("LINES")
            self.tab(1)
            self.nav("LINK", pair)
        self.capture("depot-line")
        self.choose("CONNECT", pair)
        assert self.r("rail", pair // 8) & (1 << (pair % 8))

    def signals_and_sluice(self):
        self.reach_place("CITY")
        self.obtain(E["GLASS"])
        self.testify(LANTERN, 0, "DEPOT_YARD", 3)
        self.testify(LANTERN, 1, "RED_PIT", 5, "GLASS")
        self.testify(LANTERN, 2, "DEPOT_YARD", 4)
        self.ruling(LANTERN, "CITY", 8, "HF_UNION", 7, "HF_ENGINE", -6)
        self.study(E["HX_DRAINAGE"])
        self.obtain(E["COIL"])
        self.commission_line()
        self.testify(WATER_KEY, 0, "RELAY", 5)
        self.testify(WATER_KEY, 1, "RELAY", 5, "COIL")
        self.testify(WATER_KEY, 2, "CITY", 4)
        self.ruling(WATER_KEY, "RELAY", 8, "HF_UNION", 6, "HF_BANK", -6)
        self.save("after-the-sluice")

    def hungry_mile(self):
        self.testify(MILEPOST, 0, "RELAY", 3)
        self.testify(MILEPOST, 1, "DEPOT_YARD", 5, "SALT")
        self.testify(MILEPOST, 2, "CITY", 5)
        self.ruling(MILEPOST, "CITY", 8, "HF_UNION", 7, "HF_ENGINE", -7, "SEAL")
        self.reach_place("DEPOT_YARD")
        self.relic(MILEPOST)
        before = self.hh("standing", E["HF_ENGINE"])
        self.capture("milepost-available")
        self.choose("RELIC", MILEPOST)
        assert self.marked("case_flags", MILEPOST)
        assert self.hh("standing", E["HF_ENGINE"]) == before + 13
        self.capture("milepost-spent")
        self.save("after-the-milepost")

    def old_bond(self):
        self.testify(RING, 0, "CHAPEL", 4)
        self.testify(RING, 1, "HOME_PIT", 6, "SALT")
        self.reach_place("CITY")
        self.obtain(E["SEAL"], 2)
        self.obtain(E["TONIC"], 2)
        self.obtain(E["SALT"])
        self.vote()
        self.testify(RING, 2, "CITY", 3)
        self.ready(60)
        self.case_file(RING)
        self.capture("the-bond-is-ready")
        assert not self.marked("relic", RING)
        self.save("before-the-right-of-way")

    def road_verdict(self, public):
        if public:
            self.testify(RING, 3, "CITY", 10, "SEAL", (("HF_UNION", 9), ("HF_BANK", -8)), reconsider=True)
        else:
            self.testify(RING, 4, "CITY", 9, "SEAL", (("HF_BANK", 8), ("HF_UNION", -7)), reconsider=True)
        self.cabinet("FACTIONS")
        self.tab(1)
        self.nav("FACTION", E["HF_BANK"])
        self.tab(1)
        assert ("Testimony heard" if public else "Private bargain") in self.lines()
        self.capture("bank-reaction")
        self.cabinet("TREASURY")
        self.tab(1)
        self.capture("six-stag-heirlooms")
        self.nav("RELIC", RING)
        self.capture("passing-ring-awarded")
        assert all(self.marked("relic", identity) for identity in range(PEG, RING + 1))
        assert not self.marked("case_flags", RING)
        assert self.find(E["OP_REVIEW"] + E["ACT_RELIC"], RING) is None
        self.save("after-the-right-of-way")

    def swear(self):
        self.stand()
        self.reach_place("CHAPEL")
        self.here()
        self.nav("OATH")
        self.capture("ash-chapel-offers-an-oath")
        assert self.r("sleeper") == 2
        self.choose("PACT", 1)
        assert self.r("pact") and self.r("patron") == 1
        self.save("oath-to-the-stag")

    def crown(self, bonus, final_tribute=False):
        self.cabinet("PATHS")
        self.tab(1)
        self.leaf(1)
        assert "The clock fits this route." in self.lines()
        self.rite_resolve(bonus)
        self.capture("resolve-before-ascent")
        self.travel(E["PEAK"], "ascent")
        self.capture("summit")
        self.nav("PATHS")
        self.tab(1)
        resolve = self.rite_resolve(bonus)
        assert resolve == 7 + bonus
        self.capture("resolve-at-summit")
        self.back("MOUNT")
        self.choose("RITE", E["USURPED"])
        assert self.r("strength") == resolve
        assert self.marked("case_flags", RING) == bool(bonus)
        # Risk the same terms on each branch. The last defiance costs three.
        final = (0, 0) if final_tribute else (2, 3)
        for i, (answer, damage) in enumerate(((1, 1), (2, 5), final)):
            self.check("CLASH")
            assert self.r("round") == i
            self.capture(f"trial-{i + 1}")
            if not i:
                parley = {
                    3: "The wet road remembers you.",
                    2: "Your door remembers the herd.",
                    0: "One last taste of summer.",
                }
                assert parley[bonus] in self.lines()
            self.choose("ADVANCE", answer)
            assert self.r("act_value") == damage
        self.check("END")
        left = max(0, resolve - 6 - final[1])
        assert self.r("ending") == E["USURPED" if left else "DEVOURED"]
        assert self.r("strength") == left
        self.capture("ending")
        self.nav("SCORE")
        self.capture("score")
        self.nav("SCORE", 1)
        assert ("This testimony reached the summit." in self.lines()) == bool(bonus)
        self.capture("last-testimony")

    def rite_resolve(self, bonus):
        self.leaf(2)
        lines = self.lines()
        assert any(
            ("Passing Ring +" + str(bonus) if bonus else "Passing Ring unearned") in line for line in lines
        )
        return int(next(line for line in lines if "Starting resolve now" in line).split()[-1])


def stages():
    yield "stag-hounds", "private-stocks", "milk_and_hounds"
    yield "stag-sluice", "stag-hounds", "signals_and_sluice"
    yield "stag-mile", "stag-sluice", "hungry_mile"
    yield "stag-bond", "stag-mile", "old_bond"
    yield "stag-public", "stag-bond", "road_verdict", True
    yield "stag-private", "stag-bond", "road_verdict", False
    for branch, bonus, parent in (
        ("public", 3, "stag-public"),
        ("private", 2, "stag-private"),
        ("ringless", 0, "stag-bond"),
    ):
        yield "stag-oath-" + branch, parent, "swear"
        yield "stag-crown-" + branch, "stag-oath-" + branch, "crown", bonus
    yield "stag-crown-tribute", "stag-oath-private", "crown", 2, True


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
                owner_class=Stag,
                read_only=stage[2] == "crown",
            )


if __name__ == "__main__":
    main()
