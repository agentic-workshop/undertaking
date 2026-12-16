#!/usr/bin/env python3
"""Replay signed mine cash orders on a linked Undertaking Hours cartridge."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[1]
LESSONS = ACCEPTANCE / "undertaking-first-shift/lessons"
sys.path.insert(0, str(ACCEPTANCE / "undertaking-shift-clock/playtest/first-shift"))

from driver import E, Game, TABLE, intro
from native import BYTE_FIELDS, WORD_FIELDS, digest
from playtest import SIZE

HOME = E["HOME_PIT"]
RED = E["RED_PIT"]
PIT_ALL = 0x80
DISCHARGE_IDLE = 49  # HOURS_CREW_DISCHARGE for Nine Bells
HOLD_BACK_FRAMES = 40


class CashRun(Game):
    def key(self, button, expected=None, allow_error=False):
        if expected == "field":
            return super().key(button, expected, allow_error)
        super().key(button, None, allow_error)
        if self.page == "HOURS_REVIEW":
            # This visit's optional linked lesson. B reads no order.
            before = self.stamp()
            super().key("b", expected, allow_error)
            assert self.stamp() == before
        if expected:
            self.check(expected)

    def load_practice(self, expected_turn):
        self.key("a", "RESUME")
        self.pick("OP_LOAD", target="MINE")
        assert self.r("turn") == expected_turn, self.dump()
        assert self.r("where") == self.r("active") == HOME and not self.r("looking")

    def crew_base(self, pit):
        return self.hours_base + TABLE["Hours"]["crew"][0] + pit * SIZE["HoursCrew"]

    def holding_base(self, pit):
        return self.s["_realm"] + TABLE["Realm"]["site"][0] + pit * SIZE["Holding"]

    def write(self, record, base, field, value):
        offset, width = TABLE[record][field]
        self.m[2, base + offset:base + offset + width] = list(value.to_bytes(width, "little"))

    def finances_fixture(self, cash, *, pit=HOME):
        """Set money and hold the incident meter while the cash cases run."""
        if pit == self.r("active"):
            self.m[self.sim:self.sim + 2] = list(cash.to_bytes(2, "little"))
        else:
            address = self.s["_dormant"]
            self.m[E["PIT_BANK"] + pit, address:address + 2] = list(cash.to_bytes(2, "little"))
        self.write("Holding", self.holding_base(pit), "timer", 100)
        assert self.pit_account(pit)["cash"] == cash

    def pit_account(self, pit=HOME):
        if pit == self.r("active"):
            state = self.lens.snapshot().mine
        else:
            address = self.s["_dormant"]
            bank = E["PIT_BANK"] + pit
            span = 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
            raw = bytes(self.m[bank, address:address + span])
            assert len(raw) == span
            state = {
                name: int.from_bytes(raw[2 * i:2 * i + 2], "little")
                for i, name in enumerate(WORD_FIELDS)
            }
            state.update(zip(BYTE_FIELDS, raw[2 * len(WORD_FIELDS):]))
        return {
            **{name: state[name] for name in ("cash", "debt", "sold", "revenue", "wages_paid")},
            **{name: self.lease(pit, name) for name in ("fault", "due", "bag", "remitted", "gross")},
            "hands": self.read("HoursCrew", self.crew_base(pit), "hands"),
        }

    def account(self):
        return dict(
            house=self.r("cash"), expenses=self.r("expenses"), receipts=self.r("receipts"),
            turn=self.r("turn"), quarter=self.credit("quarter"),
            note_paid=self.word(self.h + intro.PAID), pit=self.pit_account(),
        )

    def selected_op(self):
        return self.options()[self.u("cursor")]

    def review(self, action, arg):
        code = E["ACT_" + action]
        option = E["OP_REVIEW"] + code, arg
        self.pick(*option, target="CONFIRM")
        assert (self.u("code"), self.u("arg")) == (code, arg), self.dump()
        return option

    def text(self, *expected):
        rows = [" ".join(line.split()) for line in self.lines()]
        for fragment in expected:
            assert any(fragment in row for row in rows), (fragment, self.dump())

    def record(self, name, *, field=False):
        self.capture(name)
        result = dict(self.captures[name], account=self.account())
        if not field:
            result["controls"] = self.options()
            result["selected"] = self.selected_op() if self.options() else None
            result["text"] = self.lines()
        return result

    def one_hand(self):
        assert self.pit_account()["hands"] == 2
        self.nav("WORKS", HOME)
        self.nav("CREWS", HOME)
        self.review("CREW", DISCHARGE_IDLE)
        self.pick("OP_ACCEPT", target="NEWS")
        assert self.pit_account()["hands"] == 1
        assert self.m[self.s["_hours_field_pay"]] == 4
        self.back("CREWS")
        self.back("WORKS")
        self.back("MINE")

    def open_works(self):
        self.nav("WORKS", HOME)
        assert self.u("ref") == HOME

    def hold_back_to_field(self):
        self.buttons.append((self.p.frame_count, f"hold b {HOLD_BACK_FRAMES}"))
        self.p.button("b", delay=HOLD_BACK_FRAMES)
        self.advance(HOLD_BACK_FRAMES + 2)
        self.wait(self.settled_mine, 180)
        assert self.r("looking") and not self.house(intro.PAGE)

    def books_from_field(self):
        self.key("b", "MINE")
        assert not self.r("looking")

    def run_one(self, review_name):
        self.nav("SHIFT", 0)
        self.review("WAIT", 1)
        self.text("Run the holdings", "1 shift")
        review = self.record(review_name)
        self.pick("OP_ACCEPT", target="SHIFT")
        return review


def spare(game):
    game.load_practice(2)
    game.one_hand()
    game.finances_fixture(52)
    game.open_works()
    initial = game.account()
    assert initial["pit"]["debt"] == 0
    game.text(f"House ${initial['house']}", "Mine $52", "Next bills $4", "Send spare cash $42")
    evidence = {"opening": game.record("spare-opening")}
    game.review("WITHDRAW", HOME)
    game.text("Mine now $52", "To House $42", "Mine after $10", "Next payroll $4")
    assert game.account() == initial
    evidence["review"] = game.record("spare-review")
    game.pick("OP_ACCEPT", target="WORKS")
    result = game.account()
    assert result == dict(initial, house=initial["house"] + 42, receipts=initial["receipts"] + 42,
                          quarter=initial["quarter"] + 1, pit=dict(initial["pit"], cash=10)), result
    game.text(f"House ${result['house']}", "Mine $10", "Next bills $4")
    evidence["signed"] = game.record("spare-signed")
    return evidence


def send_all(game):
    game.load_practice(2)
    game.one_hand()
    game.finances_fixture(52)
    # Keep the hold-to-field excursion clear of a live payroll or a bell.
    game.m[game.s["_payroll_timer"]] = 96
    game.write("Realm", game.s["_realm"], "field_timer", 0)
    game.open_works()
    initial = game.account()
    bit = PIT_ALL | HOME

    option = game.review("WITHDRAW", bit)
    game.text("Mine now $52", "To House $52", "Mine after $0",
              "Next payroll $4", "The mine will be short by $4")
    assert game.selected_op() == (E["OP_BACK"], 0), game.dump()
    evidence = {"default_cancel": game.record("send-all-default")}
    game.key("a", "WORKS")
    assert game.selected_op() == option and game.account() == initial
    evidence["cancelled_by_a"] = game.record("send-all-cancelled-a")

    game.review("WITHDRAW", bit)
    game.back("WORKS")
    assert game.selected_op() == option and game.account() == initial
    evidence["cancelled_by_b"] = game.record("send-all-cancelled-b")

    game.review("WITHDRAW", bit)
    game.highlight("OP_ACCEPT")
    game.hold_back_to_field()
    assert game.account() == initial, game.account()
    evidence["held_back_to_field"] = game.record("send-all-held-back", field=True)
    game.books_from_field()
    game.open_works()
    assert game.account() == initial

    game.review("WITHDRAW", bit)
    game.pick("OP_ACCEPT", target="WORKS")
    sent = game.account()
    assert sent == dict(initial, house=initial["house"] + 52, receipts=initial["receipts"] + 52,
                        quarter=initial["quarter"] + 1, pit=dict(initial["pit"], cash=0)), sent
    game.text("Mine $0", "Next bills $4")
    evidence["signed"] = game.record("send-all-signed")

    game.back("MINE")
    evidence["strike_shift_review"] = game.run_one("send-all-away-shift-review")
    stopped = game.account()
    assert stopped["house"] == sent["house"] and stopped["turn"] == sent["turn"] + 1
    assert stopped["pit"]["debt"] == 2 and stopped["pit"]["fault"] == E["STRIKE"]
    for field in ("cash", "sold", "revenue", "wages_paid"):
        assert stopped["pit"][field] == sent["pit"][field], stopped
    evidence["strike"] = game.record("send-all-away-strike")

    game.back("MINE")
    game.open_works()
    game.text("Mine $0", "Unpaid bills $2", "Next bills $6")
    game.review("WITHDRAW", bit)
    game.text("Pay the unpaid bills first.")
    assert game.find("OP_ACCEPT") is None and game.account() == stopped
    evidence["refused"] = game.record("send-all-arrears-refusal")
    game.nav("UPKEEP", HOME)
    game.review("RELIEVE", HOME)
    game.text("Restore service $2", "Add $24 to the pit till.", "House pays $26")
    assert game.account() == stopped
    evidence["relief_review"] = game.record("send-all-relief-review")
    game.pick("OP_ACCEPT", target="NEWS")
    recovery = game.account()
    assert recovery["house"] == stopped["house"] - 26
    assert recovery["expenses"] == stopped["expenses"] + 26
    assert recovery["turn"] == stopped["turn"] and recovery["quarter"] == stopped["quarter"] + 1
    assert recovery["pit"]["cash"] == 24 and recovery["pit"]["debt"] == 0
    assert recovery["pit"]["wages_paid"] == stopped["pit"]["wages_paid"] + 2
    assert not recovery["pit"]["fault"]
    evidence["recovered"] = game.record("send-all-relief-signed")
    return evidence


def pending(account):
    return account["bag"] + account["remitted"]


def automatic(game):
    game.load_practice(16)
    assert game.lease(RED, "owned")
    for pit in (HOME, RED):
        game.finances_fixture(52, pit=pit)
        game.write("HoursCrew", game.crew_base(pit), "bunker", 8)
        game.write("HoursCrew", game.crew_base(pit), "rule", 0)
    game.write("Realm", game.s["_realm"], "field_timer", 0)
    game.m[game.s["_payroll_timer"]] = 1
    before_field = game.account()
    assert before_field["pit"]["hands"] == 2 and game.pit_account(RED)["hands"] == 1
    assert game.m[game.s["_hours_field_pay"]] == 8
    game.pick("OP_ENTER", target="field")
    game.wait(lambda: game.pit_account()["wages_paid"] != before_field["pit"]["wages_paid"], 100)
    field = game.account()
    assert field["pit"]["cash"] == 44 and field["pit"]["wages_paid"] == before_field["pit"]["wages_paid"] + 8
    assert field["pit"]["sold"] == before_field["pit"]["sold"] and field["turn"] == before_field["turn"]
    evidence = {"live_payroll": game.record("automatic-live-payroll", field=True)}
    game.books_from_field()
    opening = game.account()
    remote = game.pit_account(RED)
    evidence["before_shift"] = game.record("automatic-before-shift")
    evidence["shift_review"] = game.run_one("automatic-review-shift")
    after = game.account()
    red_after = game.pit_account(RED)
    assert after["turn"] == opening["turn"] + 1 and after["quarter"] == opening["quarter"]
    details = {}
    for name, before, actual, wages, keep in (
        ("nine_bells", opening["pit"], after["pit"], 3, 14),
        ("red_abbey", remote, red_after, 2, 10),
    ):
        gross = actual["revenue"] - before["revenue"]
        assert gross > 0 and actual["sold"] > before["sold"], (name, before, actual)
        assert actual["wages_paid"] - before["wages_paid"] == wages and not actual["debt"]
        assert actual["cash"] == keep, (name, actual)
        details[name] = dict(before=before, after=actual, away_wages=wages,
                             gross=gross, sent=before["cash"] + gross - wages - keep)
    # The archived mine posts its new sale by letter. The previously
    # outstanding letter arrives on this bell, as in the original save.
    assert remote["due"] == 1 and red_after["due"]
    assert pending(red_after) - pending(remote) + remote["bag"] == details["red_abbey"]["sent"]
    assert after["note_paid"] == opening["note_paid"]
    assert after["house"] - opening["house"] == details["nine_bells"]["sent"] + remote["bag"]
    game.text("House cash change")
    evidence["after_shift"] = game.record("automatic-after-shift")
    game.back("MINE")
    game.open_works()
    game.text(f"House ${after['house']}", "Mine $14", "Next bills $8")
    assert game.account() == after
    evidence["after_works"] = game.record("automatic-after-works")
    return dict(evidence, settlement=details)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", choices=("spare", "send-all", "automatic"), action="append")
    args = parser.parse_args()
    rom = args.rom.resolve()
    assert rom.with_suffix(".noi").is_file(), "The ROM needs matching .noi symbols."
    cases = {
        "spare": (spare, LESSONS / "checkpoints/a-spare-hand.sav",
                  {"pit_cash": 52, "incident_timer": 100}),
        "send-all": (send_all, LESSONS / "checkpoints/a-spare-hand.sav",
                     {"pit_cash": 52, "incident_timer": 100, "payroll_timer": 96, "field_timer": 0}),
        "automatic": (automatic, LESSONS / "continuation/checkpoints/51A7-shift-16-bakehouse.sav",
                      {"pit_cash_each": 52, "incident_timer_each": 100, "coal_each": 8,
                       "standing_coal_bid_each": 0, "payroll_timer": 1, "field_timer": 0}),
    }
    report = dict(verdict="pass", rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")))
    for name in args.case or cases:
        play, save, fixture = cases[name]
        game = CashRun(args.out / name, rom, ram=save.read_bytes())
        try:
            report[name] = dict(checkpoint=save.name, checkpoint_sha256=digest(save), fixture=fixture,
                                result=play(game), pad=game.buttons, steps=game.steps)
        except AssertionError:
            game.p.screen.image.save(game.out / "failure.png")
            (game.out / "failure.json").write_text(json.dumps(dict(game.dump(), pad=game.buttons), indent=2) + "\n")
            raise
        finally:
            game.p.stop(save=False)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(args.out / "report.json")


if __name__ == "__main__":
    main()
