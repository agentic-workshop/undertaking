"""Challenge the independently reviewed flow contracts without an emulator."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import itinerary


ACTIONS = {1: "GUARD", 2: "BUY_GOOD", 3: "WITHDRAW"}


def move(previous, current, *, step="hire", kind="link", button="a", selection=None, **source):
    return {"milestone": step, "source_context": {"page": previous, **source},
            "target_context": {"page": current}, "kind": kind, "button": button, "selection": selection}


def hire(ref=0, code=1):
    return move("CONFIRM", "NEWS", code=code, arg=ref, selection={"command": "OP_ACCEPT"}, kind="commit")


def replay(edges, contract, *, after_power_cycle=None):
    steps = [{"id": request.milestone} for request in contract]
    data = [{"edges": edges}]
    if after_power_cycle is not None:
        data.append({"edges": after_power_cycle})
    return itinerary.validate("player", steps, data, contract, ACTIONS)


class PlayerContracts(unittest.TestCase):
    def setUp(self):
        self.before = move("RISK", "CONFIRM")
        self.contract = [itinerary.Expected("hire", 5, ("RISK", "CONFIRM", "NEWS"), ("GUARD(0)",))]

    def test_page_and_signature_check_accepts_a_direct_route(self):
        report = replay([self.before, hire()], self.contract)
        self.assertEqual(report["hire"]["inputs"], 2)

    def test_resurrecting_the_old_forward_loop_is_a_failure(self):
        route = [move("RISK", "UPKEEP"), move("UPKEEP", "RISK"), self.before, hire()]
        with self.assertRaisesRegex(ValueError, "screen sequence"):
            replay(route, self.contract)

    def test_unnecessary_focus_travel(self):
        arrows = [move("RISK", "RISK", kind="focus", button="down")] * 4
        with self.assertRaisesRegex(ValueError, "Reviewed limit"):
            replay([*arrows, self.before, hire()], self.contract)

    def test_correct_goal_at_wrong_mine(self):
        with self.assertRaisesRegex(ValueError, "GUARD\\(1\\)"):
            replay([self.before, hire(1)], self.contract)

    def test_correct_screen_after_different_signature(self):
        with self.assertRaisesRegex(ValueError, "WITHDRAW"):
            replay([self.before, hire(code=3)], self.contract)

    def test_refusal_is_neither_a_payment_nor_a_free_retry_with_side_effects(self):
        edge = hire()
        edge["target_context"] = {"page": "BAD", "ref": 12}
        edge["campaign_before"] = edge["campaign_after"] = {"cash": 39, "quarter": 1}
        self.assertEqual(itinerary.authorization(edge, ACTIONS), "REFUSED_GUARD(0)")
        edge["campaign_after"] = {"cash": 39, "quarter": 2}
        with self.assertRaisesRegex(ValueError, "refused order"):
            itinerary.authorization(edge, ACTIONS)

    def test_duplicate_charge_on_same_screen(self):
        repeated = move("CONFIRM", "CONFIRM", kind="commit", code=1, arg=0, selection={"command": "OP_ACCEPT"})
        with self.assertRaisesRegex(ValueError, "signed orders"):
            replay([self.before, repeated, hire()], self.contract)

    def test_substituting_a_larger_order_in_the_market(self):
        wanted = [itinerary.Expected("hire", 1, ("GOOD",), ("BUY_GOOD(1,x1)",))]
        with self.assertRaisesRegex(ValueError, "x2"):
            replay([move("GOOD", "GOOD", code=2, ref=1, mark=130, kind="exchange-sign")], wanted)

    def test_unclassified_authority_cannot_pass_as_reading(self):
        with self.assertRaisesRegex(ValueError, "Unclassified"):
            itinerary.authorization(move("CONFIRM", "NEWS", kind="unknown-action"), ACTIONS)

    def test_discontinuous_screen(self):
        with self.assertRaisesRegex(ValueError, "did not continue"):
            replay([move("RISK", "SECURITY"), hire()], self.contract)

    def test_orphan_button_after_goal(self):
        with self.assertRaisesRegex(ValueError, "unclaimed"):
            replay([self.before, hire(), move("NEWS", "NEWS", step="unexpected")], self.contract)

    def test_reordered_observations_behind_correct_headings(self):
        second = itinerary.Expected("read", 1, ("NEWS", "RISK"), ())
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            replay([move("NEWS", "RISK", step="read"), self.before, hire()], self.contract + [second])

    def test_skipped_milestone(self):
        with self.assertRaisesRegex(ValueError, "omitted"):
            itinerary.validate("safety", [], [], self.contract, ACTIONS)

    def test_reload_requires_a_real_second_boot(self):
        wanted = [itinerary.Expected("hire", 2, ("GUIDE", "FILE", "REBOOT", "TITLE", "RESUME"), ())]
        save, load = move("GUIDE", "FILE"), move("TITLE", "RESUME")
        replay([save], wanted, after_power_cycle=[load])
        with self.assertRaisesRegex(ValueError, "did not continue"):
            replay([save, load], wanted)

    def test_signed_loan_must_match_offer(self):
        edge = move("OPENING_LEDGER", "OPENING_LEDGER", adjacent={"offer": 1, "loan": 0})
        edge["target_context"]["adjacent"] = {"loan": 2}
        with self.assertRaisesRegex(ValueError, "financing offer"):
            itinerary.authorization(edge, ACTIONS)

    def test_selector_must_be_visible_on_the_screen(self):
        source = dict(page="RISK", paint=1, offset=2, cursor=3, focus=6, choice_row=10)
        edge = dict(milestone="hire", source_context=source, painted_choice=dict(source, top=4, visible=4),
                    selection=dict(row=10, index=3, label="Hire patrol $12"))
        evidence.check_painted_action("review", edge)
        for bad in (dict(visible=1), dict(offset=1), dict(cursor=4), dict(focus=255)):
            broken = dict(edge, painted_choice={**edge["painted_choice"], **bad})
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "outside the visible menu"):
                evidence.check_painted_action("review", broken)

    def test_unexpected_result_inside_passed_step(self):
        for predicted, actual, passed in ((11, 11, False), (11, 10, True), ([True], [1], True)):
            with self.subTest(predicted=predicted, actual=actual, passed=passed):
                step = dict(passed=True, assertions=[dict(assertion="Balance after patrol",
                                                          expected=predicted, seen=actual, passed=passed)])
                with self.assertRaisesRegex(ValueError, "Balance after patrol"):
                    evidence.check_assertions("patrol", step)

    def test_no_same_page_detour_even_if_steps_and_charge_still_agree(self):
        buttons = ("down", "down", "a", "a")
        target = itinerary.Expected("hire", 4, ("RISK", "CONFIRM", "NEWS"), ("GUARD(0)",), buttons)
        arrow = move("RISK", "RISK", kind="focus", button="down")
        replay([arrow, arrow, self.before, hire()], [target])
        for bad in ([arrow, dict(arrow, button="up")], [dict(arrow, button="right"), arrow]):
            with self.subTest(controls=bad), self.assertRaisesRegex(ValueError, "changed the controls"):
                replay([*bad, self.before, hire()], [target])

    def test_expected_result_must_survive_with_measured_value_and_type(self):
        contract = itinerary.read()["steward-builds-while-away"]
        step = next(row for row in contract if row.milestone == "work-while-cato-builds")
        account = dict(zip(itinerary.ACCOUNT, step.account))
        actual = [dict(assertion=k, expected=v, seen=v, passed=True) for k, v in step.results]
        self.assertIn("A new connected drill finished while the owner worked at Nine Bells", actual[0]["assertion"])
        itinerary.check_step("build", step, dict(account_after=account, assertions=actual), step.buttons)
        for replacement in (dict(assertion="OK"), dict(expected=1, seen=1), dict(expected=False, seen=False),
                            dict(passed=False), dict(seen=False)):
            edited = [{**actual[0], **replacement}, *actual[1:]]
            with self.subTest(change=replacement), self.assertRaisesRegex(ValueError, "connected drill"):
                itinerary.check_step("build", step, dict(account_after=account, assertions=edited), step.buttons)

    def test_correct_buttons_wrong_accounts_or_clock(self):
        step = itinerary.read()["fund-patrol-after-vault"][-1]
        account = dict(zip(itinerary.ACCOUNT, step.account))
        actual = [dict(assertion=k, expected=v, seen=v, passed=True) for k, v in step.results]
        for key in itinerary.ACCOUNT:
            edited = {**account, key: account[key] + 1}
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, f"expected {key}"):
                itinerary.check_step("watch", step, dict(account_after=edited, assertions=actual), step.buttons)

    def test_empty_duplicate_or_invalid_review_rows(self):
        row = 'hire\t2\tRISK CONFIRM NEWS\tGUARD(0)\ta a\t12 24 12 2 1 0 0\t{"patrol":2}\n'
        with TemporaryDirectory() as folder:
            path = Path(folder)/"test.tsv"
            path.write_text("[goal]\n" + row)
            self.assertEqual(itinerary.read(path)["goal"][0].maximum, 2)
            for bad in ("", "[goal]\n", "[goal]\n" + row * 2, "[goal]\n" + row + "[goal]\n" + row, row,
                        *("[goal]\n" + row.replace(old, new) for old, new in
                          (("\t2\t", "\t0\t"), ("RISK CONFIRM NEWS", "  "), ("a a", "a"),
                           ("a a", "a magic"), ("12 24", "12"), ("2 1 0 0", "2 4 0 0"),
                           ('{"patrol":2}', "-")))):
                path.write_text(bad)
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    itinerary.read(path)

    def test_primary_regression_is_bound_to_both_specific_mines(self):
        actual = itinerary.read()
        for goal, effect in (("fund-patrol-after-vault", "GUARD(0)"), ("red-abbey-patrol", "GUARD(1)")):
            guards = [act for row in actual[goal] for act in row.authorizations if act.startswith("GUARD(")]
            self.assertEqual(guards, [effect])


if __name__ == "__main__":
    unittest.main(verbosity=2)
