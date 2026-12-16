#!/usr/bin/env python3
"""Verify the family advance review and signature on an Hours cartridge."""

from argparse import ArgumentParser
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[1]
CHECKPOINT = (ACCEPTANCE / "undertaking-first-shift/lessons/continuation/checkpoints"
              / "51A7-shift-22-first-vote.sav")
sys.path.insert(0, str(ACCEPTANCE / "undertaking-shift-clock/playtest/first-shift"))

from driver import E, Game, TABLE
from native import digest
from playtest import SIZE

WARD = 0
LEND = E["ACT_LEND"]
REVIEW = (E["OP_REVIEW"] + LEND, WARD)
FIND_WORK = (E["PG_SHIFT"], 0)
SIGN = (E["OP_ACCEPT"], 0)
ADVANCE = 26
RETURN = 37


class FamilyRun(Game):
    def account(self):
        return {
            **{name: self.r(name) for name in (
                "where", "cash", "expenses", "receipts", "turn", "leverage", "loan_terms",
            )},
            "quarter": self.credit("quarter"),
            "claim": [self.r("claim", ward) for ward in range(E["WARDS"])],
            "maturity": [self.r("maturity", ward) for ward in range(E["WARDS"])],
        }

    def set_house_cash(self, cash):
        offset, width = TABLE["Realm"]["cash"]
        address = self.s["_realm"] + offset
        self.m[2, address:address + width] = list(cash.to_bytes(width, "little"))
        assert self.r("cash") == cash

    def selected_op(self):
        return self.options()[self.u("cursor")] if self.options() else None

    def text(self, *fragments):
        # The renderer marks linked words with a non-ASCII glyph.
        screen = " ".join(" ".join(self.lines()).replace("\ufffd", "").split())
        for fragment in fragments:
            assert fragment in screen, (fragment, self.dump())

    def review(self):
        assert self.page == "NOTEBOOK" and self.u("ref") == WARD, self.dump()
        assert self.selected_op() == REVIEW, self.dump()
        self.key("a", "CONFIRM")

    def check_review(self, cash):
        assert (self.u("code"), self.u("arg"), self.u("tab")) == (LEND, WARD, 0), self.dump()
        self.text("House of Eberl", f"House cash ${cash}", f"Lend ${ADVANCE}. In 4 shifts get ${RETURN}.")
        if self.automatic:
            self.text("Automatic repayment.")
        if cash < ADVANCE:
            self.text(f"House needs ${ADVANCE - cash} more.", "Find work $9 a shift")
            assert self.selected_op() == FIND_WORK and SIGN not in self.options(), self.dump()
        else:
            self.text(f"House after payment ${cash - ADVANCE}", "A Sign B Cancel 1/4")
            assert self.selected_op() == SIGN and FIND_WORK not in self.options(), self.dump()

    def terms(self):
        assert (self.page, self.u("code"), self.u("arg"), self.u("tab")) == ("CONFIRM", LEND, WARD, 1)
        self.text("Order terms", "House of Eberl", "First note at family rates.")
        assert SIGN not in self.options() and FIND_WORK not in self.options(), self.dump()

    def evidence(self, case, name):
        self.capture(name)
        case["screens"][name] = {
            **self.captures[name],
            "png": str(Path(self.out.name) / (name + ".png")),
            "order": [self.u("code"), self.u("arg")],
            "tab": self.u("tab"),
            "text": self.lines(),
            "controls": self.options(),
            "selected": self.selected_op(),
            "account": self.account(),
        }

    def enter_family_book(self, route=None):
        self.key("a", "RESUME")
        self.pick("OP_LOAD", target="TOWN")
        assert self.stamp() == (22, 0, 199, 0x51A7, E["CITY"]), self.dump()
        self.text("Exchange", "House $199")
        self.key("select", "DESK")
        self.tab(3)
        self.nav("FINANCE")
        self.nav("LOANS")
        self.tab(1)
        self.highlight("PG_NOTEBOOK", WARD)
        assert self.selected() == "Eberl", self.dump()
        if route is not None:
            self.evidence(route, "advances")
        self.key("a", "HOURS_REVIEW")
        self.back("NOTEBOOK")
        self.text("Eberl", "Review family note", "Give $26 Due $37")
        assert not self.r("maturity", WARD) and not self.r("claim", WARD), self.dump()
        self.highlight(*REVIEW)
        if route is not None:
            self.evidence(route, "open-note")

    def repayments(self, turn):
        base = self.s["_realm"] + TABLE["Realm"]["log"][0]
        events = []
        for slot in range(self.r("notices")):
            record = base + slot * SIZE["Chronicle"]
            row = {name: self.read("Chronicle", record, name)
                   for name in ("tick", "kind", "ref", "value")}
            if (row["tick"], row["kind"], row["ref"]) == (turn, E["EV_REPAID"], E["DISTRICT"] + WARD):
                events.append(row)
        return events


def short_cash(game, case, before):
    # A on the funded action's former slot must open a paid job list.
    game.key("a", "SHIFT")
    game.pick(E["OP_REVIEW"] + E["ACT_WORK"], 0, "CONFIRM")
    game.text("Your job pays $9", "Time 1 shift")
    game.evidence(case, "quay-job-review")
    game.key("right", "CONFIRM")
    game.text("Order terms", "Your job pays $9")
    game.back("SHIFT")
    game.back("CONFIRM")
    game.check_review(before["cash"])
    assert game.account() == before, game.dump()
    game.evidence(case, "review-after-work")
    game.key("right", "CONFIRM")
    game.terms()
    game.back("NOTEBOOK")
    assert game.selected_op() == REVIEW and game.account() == before, game.dump()
    game.review()
    game.check_review(before["cash"])
    assert game.account() == before, game.dump()
    game.back("NOTEBOOK")
    assert game.selected_op() == REVIEW and game.account() == before, game.dump()


def cancel_funded(game, case, before, linked_terms):
    if linked_terms:
        game.key("right", "CONFIRM")
        game.terms()
        # Follow the actual reading link in Terms and verify that Back
        # restores the same Terms and the same link.
        link = next((op for op, label in zip(game.options(), game.labels())
                     if "Family notes and due dates" in label), None)
        assert link and link[0] == E["PG_MANUAL"], game.dump()
        game.pick(*link, target="MANUAL")
        if game.automatic:
            game.text("You lend a family $26.", "House cash automatically.")
        else:
            game.text("A loan to a family costs $26")
        game.back("CONFIRM")
        game.terms()
        assert game.selected_op() == link and game.account() == before, game.dump()
        game.evidence(case, "terms-after-definition")
    game.back("NOTEBOOK")
    assert game.selected_op() == REVIEW and game.account() == before, game.dump()
    game.review()
    game.check_review(before["cash"])
    assert game.account() == before, game.dump()


def sign(game, case, before):
    game.key("a", "NEWS")
    expected = {
        **before,
        "cash": before["cash"] - ADVANCE,
        "expenses": before["expenses"] + ADVANCE,
        "quarter": before["quarter"] + 1,
        "claim": [RETURN, *before["claim"][1:]],
        "maturity": [4, *before["maturity"][1:]],
    }
    assert game.account() == expected, (expected, game.account())
    game.text(f"House ${expected['cash']}", "Eberl owes $37" if game.automatic else "You hold the note.",
              game.countdown + ".", "Paid $26")
    game.evidence(case, "signed")
    game.back("NOTEBOOK")
    game.text("Filed return $37", game.countdown)
    assert game.find(*REVIEW) is None and game.account() == expected, game.dump()


def run_shifts(game, count):
    before = game.account()
    game.pick(E["OP_REVIEW"] + E["ACT_WAIT"], count, "CONFIRM")
    game.text("Run the holdings", f"Time {count} " + ("shift" if count == 1 else "shifts"))
    assert game.account() == before and game.selected_op() == SIGN, game.dump()
    game.key("a", "SHIFT")
    assert game.r("turn") == before["turn"] + count and game.credit("quarter") == before["quarter"], game.dump()


def collect(game, case):
    signed = game.account()
    game.pick("OP_READ", target="NOTEBOOK")
    game.text("Details", "Filed return $37", game.countdown)
    game.evidence(case, "filed-note")
    game.back("NOTEBOOK")
    assert game.account() == signed, game.dump()
    game.nav("SHIFT")
    run_shifts(game, 3)
    pending = game.account()
    assert pending["maturity"][WARD] == 1 and pending["claim"][WARD] == RETURN, pending
    assert (pending["leverage"], pending["loan_terms"]) == (signed["leverage"], signed["loan_terms"]), pending
    assert not game.repayments(pending["turn"])
    game.evidence(case, "after-three-shifts")

    run_shifts(game, 1)
    paid = game.account()
    events = game.repayments(paid["turn"])
    assert len(events) == 1 and events[0]["value"] == RETURN, events
    assert paid["claim"][WARD] == paid["maturity"][WARD] == 0, paid
    assert paid["loan_terms"] == (pending["loan_terms"] | (1 << WARD)), paid
    assert paid["leverage"] == pending["leverage"] + 1, paid
    receipt_increase = paid["receipts"] - pending["receipts"]
    expense_increase = paid["expenses"] - pending["expenses"]
    assert receipt_increase >= RETURN, (pending, paid)
    assert paid["cash"] - pending["cash"] == receipt_increase - expense_increase, (pending, paid)
    case["repayment"] = {
        "shift": paid["turn"],
        "family": "Eberl",
        "note_paid": events[0]["value"],
        "other_receipts": receipt_increase - RETURN,
        "expenses": expense_increase,
        "house_before_shift": pending["cash"],
        "house_after_shift": paid["cash"],
    }
    if game.automatic:
        game.text("Eberl repaid $37 Profit $11", f"House cash change +${receipt_increase - expense_increase}")
    game.evidence(case, "after-collection")
    game.back("NOTEBOOK")
    game.text("Eberl", "Review family note", "Leverage 1")
    assert game.find(*REVIEW) is not None and game.account() == paid, game.dump()
    game.evidence(case, "note-available-again")


def run_case(game, case, cash, linked_terms):
    game.enter_family_book()
    if cash is not None:
        game.set_house_cash(cash)
    before = game.account()
    game.review()
    game.evidence(case, "review")
    game.check_review(before["cash"])
    assert game.account() == before, game.dump()
    if before["cash"] < ADVANCE:
        short_cash(game, case, before)
    else:
        cancel_funded(game, case, before, linked_terms)
        sign(game, case, before)


def practice_route(game, case):
    game.enter_family_book(case)
    before = game.account()
    game.review()
    game.check_review(before["cash"])
    assert game.account() == before, game.dump()
    game.evidence(case, "review")
    sign(game, case, before)
    collect(game, case)


def capped_return(game, case):
    """Exercise the House limit without changing the ordinary controller fixture."""
    game.enter_family_book()
    start = game.account()
    game.review()
    sign(game, case, start)
    game.nav("SHIFT")
    run_shifts(game, 3)
    fixture = case["fixture"]
    game.set_house_cash(fixture["cash_before_shift_26"])
    before = game.account()
    assert before["claim"][WARD] == RETURN and before["maturity"][WARD] == 1
    run_shifts(game, 1)
    after = game.account()
    credited = fixture["credited"]
    balance = "Profit" if credited >= ADVANCE else "Loss"
    assert after["turn"] == 26 and after["cash"] == 65535 and after["leverage"] == 1, after
    assert after["claim"][WARD] == after["maturity"][WARD] == 0, after
    assert [r["value"] for r in game.repayments(26)] == [credited], game.dump()
    expenses = after["expenses"] - before["expenses"]
    receipts = after["receipts"] - before["receipts"]
    assert expenses == 8 and receipts == after["cash"] - before["cash"] + expenses
    game.text(f"Eberl credit ${credited} {balance} ${abs(credited - ADVANCE)}",
              "Cash limit $65535 cut payment.", f"House cash change +${receipts - expenses}")
    game.evidence(case, "cash-limit")
    game.key("right", "SHIFT")
    game.key("left", "SHIFT")
    game.pick("OP_READ", target="SHIFT")
    game.text(f"Eberl credit ${credited}", "Cash limit $65535 cut payment.")
    assert game.account() == after, game.dump()
    game.evidence(case, "cash-limit-details")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Hours ROM with adjacent .noi symbols")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not rom.is_file() or not symbols.is_file():
        parser.error("--rom needs a cartridge image and its adjacent .noi symbols")
    args.out.mkdir(parents=True, exist_ok=True)
    report = {
        "rom_sha256": digest(rom),
        "symbols_sha256": digest(symbols),
        "checkpoint": CHECKPOINT.name,
        "checkpoint_sha256": digest(CHECKPOINT),
        "pyboy": version("pyboy"),
        "cases": {},
        "verdict": "pass",
    }
    battery = CHECKPOINT.read_bytes()
    cases = (
        ("short-one-dollar", {"house_cash": 25}, lambda game, case: run_case(game, case, 25, False)),
        ("exact-cash", {"house_cash": 26}, lambda game, case: run_case(game, case, 26, False)),
        ("ordinary-cash", {}, lambda game, case: run_case(game, case, None, True)),
        ("practice-maturity", {}, practice_route),
    )
    if "_hours_note_returns" in symbols.read_text():
        # Only these synthetic boundary cases set cash just before the final bell.
        cases += (
            ("no-room", {"cash_before_shift_26": 65535, "credited": 0}, capped_return),
            ("partial-loss", {"cash_before_shift_26": 65492, "credited": 3}, capped_return),
            ("partial-profit", {"cash_before_shift_26": 65465, "credited": 30}, capped_return),
        )
    for name, fixture, play in cases:
        case = {"fixture": fixture, "screens": {}}
        report["cases"][name] = case
        game = FamilyRun(args.out / name, rom, battery)
        # Build 002 added payment statements. The cartridge compatibility
        # header and the journal version are shared with Build 001.
        game.automatic = "_hours_note_returns" in game.s
        game.countdown = "Auto payment in 4 shifts" if game.automatic else "Collect in 4 shifts"
        try:
            play(game, case)
            case["verdict"] = "pass"
        except AssertionError as error:
            case.update(verdict="fail", error=str(error), state=game.dump())
            game.p.screen.image.save(game.out / "failure.png")
            report["verdict"] = "fail"
        finally:
            case["pad"] = game.buttons
            case["steps"] = game.steps
            game.p.stop(save=False)
    path = args.out / "report.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{report['verdict'].upper()} {path}")
    return int(report["verdict"] == "fail")


if __name__ == "__main__":
    sys.exit(main())
