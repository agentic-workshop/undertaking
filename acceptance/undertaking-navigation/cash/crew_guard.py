#!/usr/bin/env python3
"""Replay the payroll warning for hiring at local and remote mines."""

from argparse import ArgumentParser
import json
from pathlib import Path

from flows import BYTE_FIELDS, CashRun, E, HOME, LESSONS, RED, TABLE, WORD_FIELDS, digest

HIRE = 48
SHEET_SITE = 16


class CrewRun(CashRun):
    def cash_and_bills(self, pit, cash, debt):
        self.finances_fixture(cash, pit=pit)
        debt_offset = 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("debt")
        if pit == self.r("active"):
            self.m[self.sim + debt_offset] = debt
            self.m[self.s["_repairs_owed"]] = debt
        else:
            self.m[E["PIT_BANK"] + pit, self.s["_dormant"] + debt_offset] = debt
        assert self.pit_account(pit)["debt"] == debt

    def hire_review(self, pit):
        return self.review("CREW", (pit << 6) | HIRE)

    def account_at_pit(self, pit):
        return {**self.account(), "hiring_pit": self.pit_account(pit)}

    def assert_hired(self, before, pit):
        after = self.account_at_pit(pit)
        expected = dict(before, house=before["house"] - 3, expenses=before["expenses"] + 3,
                        quarter=before["quarter"] + 1,
                        hiring_pit=dict(before["hiring_pit"], hands=2))
        if pit == HOME:
            expected["pit"] = expected["hiring_pit"]
        assert after == expected, after
        assert self.m[self.s["_hours_field_pay"]] == expected["pit"]["hands"] * 4
        return after

    def location(self):
        return (self.page, *(self.u(field) for field in ("ref", "tab", "leaf", "cursor")),
                self.selected_op())

    def local_crew(self):
        self.load_practice(2)
        self.one_hand()
        self.open_works()
        self.nav("CREWS", HOME)

    def remote_crew(self):
        self.load_practice(16)
        self.key("select", "DESK")
        self.nav("TITLES", 0)
        self.nav("REPORT", RED)
        self.tab(1)
        self.nav("SHEET", SHEET_SITE + RED)
        self.tab(3)
        self.nav("CREWS", RED)


def safe(game):
    game.local_crew()
    evidence = {}
    for label, cash, debt in (("reported-52", 52, 0), ("exact-expense", 11, 3)):
        game.cash_and_bills(HOME, cash, debt)
        initial = game.account()
        game.hire_review(HOME)
        game.text("House pays $3", "Field payroll $8", "Away payroll $3", "Sign")
        assert game.options() == [(E["OP_ACCEPT"], 0)] and game.account() == initial, game.dump()
        evidence[label] = game.record(label)
        game.back("CREWS")
        assert game.account() == initial
    return evidence


def local_risk(game):
    game.local_crew()
    # Before hiring, $9 covers $3 in unpaid bills and $4 in payroll.
    # The same $9 falls $2 short of the proposed $11 expense line.
    game.cash_and_bills(HOME, 9, 3)
    initial = game.account_at_pit(HOME)
    hire_option = E["OP_REVIEW"] + E["ACT_CREW"], HIRE
    game.highlight(*hire_option)
    origin = game.location()
    game.hire_review(HOME)
    game.text("House pays $3", "Mine after hire $9", "Bills incl. payroll $11",
              "Field payroll $8", "Away payroll $3", "Short $2. Work may stop.",
              "Cancel hire", "Hire anyway")
    assert game.selected_op() == (E["OP_BACK"], 0) and game.account_at_pit(HOME) == initial, game.dump()
    evidence = {"review": game.record("at-risk-review")}
    game.key("a", "CREWS")
    assert game.location() == origin and game.account_at_pit(HOME) == initial

    game.hire_review(HOME)
    game.highlight("OP_ACCEPT")
    game.back("CREWS")
    assert game.location() == origin and game.account_at_pit(HOME) == initial
    evidence["cancelled"] = game.record("at-risk-cancelled")

    game.hire_review(HOME)
    assert game.selected_op() == (E["OP_BACK"], 0)
    game.pick("OP_ACCEPT", target="NEWS")
    game.assert_hired(initial, HOME)
    evidence["signed"] = game.record("at-risk-signed")
    return evidence


def remote_risk(game):
    game.remote_crew()
    filed = 40
    ledger = game.holding_base(RED) + TABLE["Holding"]["known"][0]
    game.write("Ledger", ledger, "till", filed)
    game.cash_and_bills(HOME, 52, 0)
    evidence = {}
    for label, cash, risky in (("remote-safe", 20, False), ("remote-at-risk", 7, True)):
        game.cash_and_bills(RED, cash, 3)
        initial = game.account_at_pit(RED)
        assert initial["hiring_pit"]["hands"] == 1
        game.hire_review(RED)
        game.text("House pays $3", "Field payroll $8")
        if risky:
            game.text(f"Last reported till ${filed}", "Unpaid crews can stop work.")
            assert game.selected_op() == (E["OP_BACK"], 0)
            assert not any(s in row for s in ("Mine after hire", "Bills incl.", "Short $")
                           for row in game.lines()), game.dump()
        else:
            assert game.options() == [(E["OP_ACCEPT"], 0)], game.dump()
        assert game.account_at_pit(RED) == initial
        evidence[label] = {**game.record(label), "hiring_pit": initial["hiring_pit"]}
        game.back("CREWS")
        assert game.u("ref") == RED and game.account_at_pit(RED) == initial
    initial = game.account_at_pit(RED)
    game.hire_review(RED)
    assert game.selected_op() == (E["OP_BACK"], 0)
    game.pick("OP_ACCEPT", target="NEWS")
    signed = game.assert_hired(initial, RED)
    evidence["remote-signed"] = {**game.record("remote-signed"), "hiring_pit": signed["hiring_pit"]}
    return evidence


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    report = dict(verdict="pass", rom_sha256=digest(rom), symbols_sha256=digest(symbols))
    for case, checkpoint in (
        (safe, "checkpoints/a-spare-hand.sav"),
        (local_risk, "checkpoints/a-spare-hand.sav"),
        (remote_risk, "continuation/checkpoints/51A7-shift-16-bakehouse.sav"),
    ):
        save = LESSONS / checkpoint
        game = CrewRun(args.out / case.__name__, rom, ram=save.read_bytes())
        try:
            report[case.__name__] = dict(checkpoint=checkpoint, checkpoint_sha256=digest(save),
                                         result=case(game), pad=game.buttons, steps=game.steps)
        except AssertionError:
            game.p.screen.image.save(game.out / "failure.png")
            (game.out / "failure.json").write_text(json.dumps(game.dump(), indent=2) + "\n")
            raise
        finally:
            game.p.stop(save=False)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(args.out / "report.json")


if __name__ == "__main__":
    main()
