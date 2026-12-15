#!/usr/bin/env python3
"""Hear six appeals and cold-read their orders using the native pad."""

from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "inquest"))
from play_inquest import E, Inquest, ROM, run_stage


@dataclass(frozen=True)
class Hearing:
    title: str
    parent: int
    support: int
    venue: str
    witness: str
    uphold: bool
    fee: int
    good: str
    amount: int
    favoured: str
    rise: int
    opposed: str
    fall: int
    outcome: tuple[str, str]

    @property
    def place(self):
        return "PEAK" if self.venue == "Upper Survey House" else "CITY"

    @property
    def verdict(self):
        return "Sentence upheld" if self.uphold else "Sentence commuted"


HEARINGS = {
    2: Hearing(
        "Forty Blank Keys", 3, 21, "Ashgate Gaol", "Eda Price, dividend clerk",
        False, 7, "COIL", 1, "HF_BANK", 7, "HF_CLUB", 5,
        ("Eda leaves to audit the keys.", "The Bank keeps her daybook."),
    ),
    3: Hearing(
        "The Gaoler's Milk", 6, 19, "Ashgate Gaol", "Mrs Peel, with a pail",
        False, 4, "SALT", 2, "HF_CHAPEL", 8, "HF_ENGINE", 4,
        ("Her lad works the chapel dairy.", "The carter keeps the bent pin."),
    ),
    4: Hearing(
        "The Snow Watch", 1, 20, "Upper Survey House", "Otta Vale, night porter",
        True, 7, "CINDER", 2, "HF_UNION", 8, "HF_ENGINE", 6,
        ("Vale rings until the thaw.", "The Union claims her own name."),
    ),
    5: Hearing(
        "The Sluice Boundary", 9, 23, "Upper Survey House", "Sima Reed, chain bearer",
        True, 6, "SALT", 2, "HF_BANK", 6, "HF_SEAL", 5,
        ("Reed sits out the term indoors.", "The Bank holds the cellar plan."),
    ),
    6: Hearing(
        "The Van on the Shelf", 16, 8, "Upper Survey House", "Miss Finch, with a waybill",
        True, 7, "COIL", 2, "HF_ENGINE", 7, "HF_CLUB", 5,
        ("Elin keeps the watch till spring.", "The Board pays for a new lamp."),
    ),
    7: Hearing(
        "Beds Above the Mist", 20, 4, "Upper Survey House", "Dr. Moss, with a bed roll",
        False, 8, "TONIC", 2, "HF_PHYSIC", 8, "HF_GLASS", 5,
        ("Brant makes beds in the village.", "The fever roll opens to the girls."),
    ),
}


class Court(Inquest):
    def case_file(self, case):
        self.cabinet("CASES")
        self.tab(case // 6)
        self.nav("CASE", case)

    def hearing_card(self, identity, local=False):
        if local:
            self.mount_register()
        else:
            self.cabinet("APPEAL", E["NONE"])
            self.tab(identity // 4)
        self.nav("APPEAL", identity)

    def mount_register(self):
        if self.page != "MOUNT":
            self.here()
        self.check("MOUNT")
        assert "Upper Survey House open." in self.lines(), self.dump()
        assert "Survey House hearings" in self.lines(), self.dump()
        self.highlight("PG_APPEAL", E["NONE"])
        opening = self.current()
        row = self.u("cursor")
        self.capture("survey-house-entry")
        self.key("a", "APPEAL")
        assert self.u("ref") == E["NONE"] and self.u("tab") == 1, self.dump()
        self.capture("heights-register")
        self.back("MOUNT")
        assert self.u("cursor") == row and self.find("PG_APPEAL", E["NONE"]) == row, self.dump()
        self.capture("survey-house-return")
        self.key("a", "APPEAL")
        assert self.u("tab") == 1 and self.current() == opening, self.dump()

    def open_hearing(self, identity, site, fee):
        hearing = HEARINGS[identity]
        self.hearing_card(identity)
        assert "Supporting testimony due." in self.lines(), self.dump()
        self.capture("sealed-hearing")
        self.nav("CASE", hearing.support)
        assert "Rumour" in self.lines(), self.dump()
        self.capture("supporting-file-link")
        self.testify(hearing.support, 0, site, fee)

    def hearing_readings(self, identity, local=False):
        hearing = HEARINGS[identity]
        self.hearing_card(identity, local=local)
        assert hearing.title in self.lines() and hearing.venue in self.lines(), self.dump()
        assert hearing.witness in self.lines(), self.dump()
        for case in (hearing.parent, hearing.support):
            assert self.find("PG_CASE", case) is not None, self.dump()

    def reach_hearing(self, identity):
        hearing = HEARINGS[identity]
        place = E[hearing.place]
        if self.r("where") == place:
            return

        self.tab(1)
        before = self.current()
        self.pick(E["OP_REVIEW"] + E["ACT_CURATE"], identity | (hearing.uphold << 3), "CONFIRM")
        assert "Travel to the hearing to sign." in self.lines(), self.dump()
        assert self.find("OP_ACCEPT") is None, self.dump()
        self.capture("wrong-venue")
        self.back("APPEAL")
        assert self.current() == before

        self.pick("OP_ATLAS", place, "WORLD")
        assert self.r("focus") == self.r("posts", place)
        self.wait(lambda: 8 <= self.u("frame") % 32 <= 24, 32)
        if hearing.place == "PEAK":
            assert "Survey House open. Peak shut." in self.lines(), self.dump()
        self.capture("venue-on-atlas")
        self.key("a", "RIDE")
        if hearing.place == "PEAK":
            assert "Survey House open. Peak shut." in self.lines(), self.dump()
        self.capture("journey-to-venue")
        self.act("TRAVEL", self.r("posts", place))
        assert self.r("where") == place and not self.r("ending")

    def assert_filed(self, identity):
        hearing = HEARINGS[identity]
        self.tab(1)
        assert hearing.verdict in self.lines(), self.dump()
        self.assert_terms(hearing, filed=True)
        assert all(op != E["OP_REVIEW"] + E["ACT_CURATE"] for op, _ in self.options())
        assert self.hh("duties") & (1 << identity)
        assert bool(self.hh("acclaim") & (1 << identity)) == hearing.uphold

    def assert_terms(self, hearing, filed=False):
        lines = [line.replace("\ufffd", "") for line in self.lines()]
        ware = hearing.good.capitalize()
        fee_label = "Fee paid" if filed else "Fee"
        goods_label = "Received" if filed else "Receive"
        assert f"[i] {fee_label}  ${hearing.fee}" in lines, self.dump()
        assert f"[i] {goods_label}  {hearing.amount} {ware}" in lines, self.dump()
        assert all(line in lines for line in hearing.outcome), self.dump()

    def sentence_at(self, identity):
        hearing = HEARINGS[identity]
        self.hearing_readings(identity)
        self.capture("witness")
        self.reach_hearing(identity)
        self.ready(hearing.fee)

        self.hearing_card(identity, local=hearing.place == "PEAK")
        self.tab(1)
        prior = self.current()
        assert not self.r("crisis") and not (prior["rulings"] & (1 << identity))
        action = E["OP_REVIEW"] + E["ACT_CURATE"]
        chosen = identity | (hearing.uphold << 3)
        self.pick(action, chosen ^ 8, "CONFIRM")
        self.capture("other-order")
        self.back("APPEAL")
        assert self.current() == prior

        self.pick(action, chosen, "CONFIRM")
        self.capture("chosen-order")
        self.assert_terms(hearing)
        assert self.current() == prior
        self.sign("CURATE", chosen)
        self.capture("sentence")
        assert hearing.title in self.lines() and hearing.verdict in self.lines(), self.dump()
        self.assert_terms(hearing, filed=True)
        assert self.r("act_cost") == hearing.fee
        good = E[hearing.good]
        assert self.r("act_good") == good and self.r("act_value") == hearing.amount

        final = self.current()
        mask = 1 << identity
        assert final["rulings"] == prior["rulings"] | mask
        assert final["upheld"] == prior["upheld"] | (mask if hearing.uphold else 0)
        assert final["quarter"] == (prior["quarter"] + 1) % 4
        assert final["shift"] == prior["shift"] + (prior["quarter"] == 3)
        assert final["cases"] == prior["cases"] and final["earned"] == prior["earned"]
        assert final["goods"][good] == prior["goods"][good] + hearing.amount
        if final["shift"] == prior["shift"]:
            assert final["cash"] == prior["cash"] - hearing.fee

        favoured, opposed = E[hearing.favoured], E[hearing.opposed]
        assert final["standing"][favoured] == min(100, prior["standing"][favoured] + hearing.rise)
        assert final["standing"][opposed] == max(0, prior["standing"][opposed] - hearing.fall)
        self.nav("APPEAL", identity)
        self.assert_filed(identity)
        self.capture("filed-order")
        self.save("signed-journal")

    def cold_read(self, identity):
        self.hearing_readings(identity, local=HEARINGS[identity].place == "PEAK")
        self.assert_filed(identity)
        self.capture("cold-order")
        self.record("cold order")

    def blank_keys(self):
        self.testify(2, 0, "CITY", 3)
        self.testify(2, 1, "HOME_PIT", 5, "TONIC")
        self.testify(2, 2, "DEPOT_YARD", 4)
        self.testify(2, 3, "CITY", 6)
        self.testify(3, 0, "CITY", 3)
        self.testify(3, 1, "CHAPEL", 4, "GLASS")
        self.testify(3, 2, "DEPOT_YARD", 5)
        self.testify(3, 3, "CITY", 6)
        self.open_hearing(2, "CITY", 3)
        self.sentence_at(2)

    def gaolers_milk(self):
        self.open_hearing(3, "RELAY", 2)
        self.sentence_at(3)

    def snow_watch(self):
        self.open_hearing(4, "CITY", 3)
        self.sentence_at(4)

    def sluice_boundary(self):
        self.open_hearing(5, "HOME_PIT", 4)
        self.sentence_at(5)

    def shelf_van(self):
        self.testify(6, 0, "HOME_PIT", 2)
        self.testify(6, 1, "HOME_PIT", 3, "SALT")
        self.testify(6, 2, "CITY", 3)
        self.testify(6, 3, "HOME_PIT", 6)
        self.testify(7, 0, "CHAPEL", 3)
        self.testify(7, 1, "RELAY", 4, "CINDER")
        self.testify(7, 2, "CITY", 4)
        self.testify(7, 3, "CHAPEL", 7)
        self.open_hearing(6, "DEPOT_YARD", 3)
        self.sentence_at(6)

    def mist_beds(self):
        self.testify(20, 1, "HOME_PIT", 4, "GLASS")
        self.testify(20, 2, "CITY", 6)
        self.testify(20, 4, "CITY", 4, "TONIC")
        self.open_hearing(7, "CITY", 4)
        self.sentence_at(7)


def stages():
    for identity, name, parent, method in (
        (2, "court-keys", "bell-private", "blank_keys"),
        (3, "court-milk", "stag-sluice", "gaolers_milk"),
        (4, "court-snow", "court-keys", "snow_watch"),
        (5, "court-boundary", "court-milk", "sluice_boundary"),
        (6, "court-van", "moth-five-files", "shelf_van"),
        (7, "court-beds", "court-snow", "mist_beds"),
    ):
        yield name, parent, method
        yield name + "-check", name, "cold_read", identity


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
                owner_class=Court,
                read_only=stage[2] == "cold_read",
            )


if __name__ == "__main__":
    main()
