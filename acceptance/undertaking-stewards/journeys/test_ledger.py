"""Challenge the House ledger checks without replaying the cartridge."""

import json
import unittest

import ledger


def snapshot(**changes):
    values = dict(cash=39, receipts=231, expenses=192, turn=16, quarter=1, where=5, active=0,
                  seed=20903, extracted=41, crafted=0, borrowed=48, home=17, travelling=0,
                  ending=0, route=0, round=0, inventory=[6, 0, 14, 0, 0, 0, 0])
    values.update(changes)
    return values


def account(campaign):
    fields = ("cash", "receipts", "expenses", "turn", "quarter", "where", "active")
    return {key: campaign[key] for key in fields} | {
        "elapsed_quarters": 4 * campaign["turn"] + campaign["quarter"]}


def press(before, after, **changes):
    record = dict(milestone="settle", pad_events=[4], frame=60, elapsed_frames=45,
                  button="a", kind="commit", source_context={"page": "CONFIRM"},
                  target_context={"page": "NEWS"}, campaign_before=before, campaign_after=after)
    record.update(changes)
    return record


def session(boot, *edges):
    return {"journey": "example/session-1", "boot_observation": {"campaign": boot}, "edges": edges}


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.before = snapshot()
        self.after = snapshot(cash=35, expenses=196, quarter=2)
        self.edge = press(self.before, self.after)
        self.step = dict(id="settle", first_input=4, next_input=5,
                         account_before=account(self.before), account_after=account(self.after))

    def test_accepts_live_and_serialized_endpoints(self):
        ledger.check_step(self.step, self.edge, first_edge=self.edge)
        serialized = json.loads(json.dumps({"step": self.step, "edge": self.edge}))
        ledger.check_step(serialized["step"], serialized["edge"])

    def test_cannot_report_a_different_but_balanced_outcome(self):
        self.step["account_after"].update(cash=36, expenses=195)
        with self.assertRaisesRegex(ValueError, "native cash is 35, reported 36"):
            ledger.check_step(self.step, self.edge)

    def test_cannot_rebase_an_outcome_on_a_fabricated_opening_balance(self):
        self.step["account_before"].update(cash=40, receipts=232)
        with self.assertRaisesRegex(ValueError, "before of milestone: native cash"):
            ledger.check_step(self.step, self.edge, first_edge=self.edge)

    def test_checks_elapsed_quarters_in_both_ledgers(self):
        for side in ("before", "after"):
            with self.subTest(side=side):
                key = f"account_{side}"
                changed = dict(self.step[key], elapsed_quarters=4)
                with self.assertRaisesRegex(ValueError, "turn and quarter give"):
                    ledger.check_step(dict(self.step, **{key: changed}), self.edge)

    def test_rejects_numeric_lookalikes_in_both_sources(self):
        self.step["account_before"]["quarter"] = True
        with self.assertRaisesRegex(ValueError, "account_before.quarter"):
            ledger.check_step(self.step, self.edge)
        self.step["account_before"]["quarter"] = 1
        self.after["cash"] = 35.0
        with self.assertRaisesRegex(ValueError, "native ledger.cash"):
            ledger.check_step(self.step, self.edge)

    def test_requires_final_physical_press(self):
        with self.assertRaisesRegex(ValueError, "expected physical pad index 5, saw 4"):
            ledger.check_step(dict(self.step, next_input=6), self.edge)

    def test_cannot_hide_cash_loss_in_a_continuous_commit(self):
        self.after["cash"] = 36
        with self.assertRaisesRegex(ValueError, "House cash changed"):
            ledger.check_session(session(self.before, self.edge))

    def test_counters_that_saturate_explain_only_their_own_direction(self):
        before = snapshot(receipts=65534, expenses=0)
        after = snapshot(cash=41, receipts=65535, expenses=0)
        ledger.check_session(session(before, press(before, after)))
        after["cash"] = 39
        with self.assertRaisesRegex(ValueError, "House cash changed"):
            ledger.check_session(session(before, press(before, after)))

    def test_campaign_cannot_change_between_physical_edges(self):
        displaced = dict(self.after, quarter=3)
        next_press = press(displaced, displaced, kind="back", button="b", frame=125, pad_events=[5])
        with self.assertRaisesRegex(ValueError, "between observed inputs in quarter"):
            ledger.check_session(session(self.before, self.edge, next_press))

    def test_unsigned_reading_cannot_advance_time(self):
        after = dict(self.before, quarter=2)
        with self.assertRaisesRegex(ValueError, "read changed campaign fields quarter"):
            ledger.check_session(session(self.before, press(self.before, after, kind="read")))

    def test_restoring_a_journal_replaces_the_power_on_ledger(self):
        blank = snapshot(cash=0, receipts=0, expenses=0, turn=0, quarter=0, active=0, where=0)
        restore = press(blank, self.before, kind="restore", selection={"command": "OP_LOAD"},
                        source_context={"page": "RESUME"}, target_context={"page": "MINE"})
        ledger.check_session(session(blank, restore))
        restore["selection"]["command"] = "OP_SAVE"
        with self.assertRaisesRegex(ValueError, "restore changed campaign"):
            ledger.check_session(session(blank, restore))

    def test_live_wait_advances_time_on_the_observed_edge(self):
        after = dict(self.before, turn=17)
        edge = press(self.before, after, kind="live-entry", elapsed_frames=1255,
                     source_context={"page": "MINE"}, target_context={"page": "FIELD"})
        ledger.check_session(session(self.before, edge))
        edge["elapsed_frames"] = 0
        with self.assertRaisesRegex(ValueError, "without any elapsed frames"):
            ledger.check_session(session(self.before, edge))


if __name__ == "__main__":
    unittest.main()
