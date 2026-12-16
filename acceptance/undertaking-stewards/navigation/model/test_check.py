"""Fixture contracts and single-fault mutations for the menu checker."""
from copy import deepcopy
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check import Model, ROOT, compare, historical_signature, main


ROM = "a" * 64
JOURNAL = "b" * 64
CASH = dict(cash=32, turn=4, quarter=0, where=0, active=0)


def state(page, ref=0, *, tab=0, cursor=0, history=None):
    return dict(page=page, ref=ref, tab=tab, leaf=0, cursor=cursor, details=0, paint=1,
                mark=0, offset=0, code=0, arg=0, result=0, has_bill=0,
                city=71, region_focus=23, lens=0, anchor=255,
                history=history or [])


def edge(source, target, route, command=None, *, row=0, label=None, action=None, opcode=None, kind=None):
    return dict(source=historical_signature(source), target=historical_signature(target),
                source_context=source, target_context=target, button=route[-1], route=route,
                kind=kind, label=label,
                selection=dict(index=row, arg=target["ref"], opcode=opcode, command=command,
                               action=action, label=label or command) if command else None,
                campaign_before=CASH.copy(), campaign_after=CASH.copy())


def report(edges, *, states=(), checkpoint="fixture", journey=None):
    return dict(rom_sha256=ROM, journal_sha256=JOURNAL, checkpoint=checkpoint, journey=journey,
                pending=0, faults=[], states=list(states), edges=edges, boundaries=[])


def errors(result):
    return {finding["code"] for finding in result.findings if finding["severity"] == "error"}


def fixture(reports, build="fixture"):
    result = Model(build, ROOT)
    for item in reports:
        result.consume("fixture", item)
    result.check()
    return result


class MenuContracts(unittest.TestCase):
    def setUp(self):
        self.origin = state("WORKS", 0, cursor=1)
        self.forecast = state("RISK", 0, history=[self.origin])
        self.terms = state("RISK", 0, tab=1, history=[self.origin])
        self.upkeep = state("UPKEEP", 0, history=[self.origin, self.terms])
        self.clean = [
            edge(self.origin, self.forecast, ["a"], "RISK"),
            edge(self.forecast, self.terms, ["a", "right"]),
            edge(self.terms, self.forecast, ["a", "right", "left"]),
            edge(self.forecast, self.origin, ["a", "right", "left", "b"]),
            edge(self.origin, state("DESK"), ["a", "right", "left", "b", "select"]),
        ]

    def test_regular_back_focus_tab_shortcuts(self):
        result = fixture([report(self.clean)])
        self.assertFalse(errors(result))
        self.assertEqual([e["kind"] for e in result.edges],
                         ["navigation", "tab", "tab", "back", "global"])
        self.assertFalse(result.cycle_groups)

    def test_two_rows_with_different_references(self):
        edges = [edge(self.origin, self.forecast, ["a"], "RISK", row=0),
                 edge(self.origin, state("RISK", 1), ["down", "a"], "RISK", row=1)]
        self.assertNotIn("duplicate-choice", errors(fixture([report(edges)])))

    def test_mutated_duplicate_row(self):
        focused = {**self.origin, "cursor": 2}
        edges = [edge(self.origin, self.forecast, ["a"], "RISK", row=0, label="Forecast"),
                 edge(self.origin, focused, ["down"], kind="focus"),
                 edge(focused, self.forecast, ["down", "a"], "RISK", row=1, label="Read odds")]
        result = fixture([report(edges)])
        self.assertIn("duplicate-choice", errors(result))
        finding = next(f for f in result.findings if f["code"] == "duplicate-choice")
        self.assertEqual([w["route"][-1] for w in finding["witnesses"]], ["a", "a"])

    def test_shifted_slot_across_different_parent_lists_is_one_choice(self):
        caller = {**self.origin, "history": [state("DESK")]}
        other = {**self.origin, "history": [state("MINE")]}
        samples = [
            {**caller, "context": caller, "route": ["start"],
             "options": [["RISK", 0, 0, "Forecast"]]},
            {**other, "context": other, "route": ["select"],
             "options": [["WORKS", 0, 0, "Mine Works"], ["RISK", 0, 0, "Forecast"]]},
        ]
        edges = [edge(caller, self.forecast, ["start", "a"], "RISK", row=0, label="Forecast"),
                 edge(other, self.forecast, ["select", "a"], "RISK", row=1, label="Forecast")]
        result = fixture([report(edges, states=samples)])
        self.assertFalse(any(f["code"] == "duplicate-choice" for f in result.findings))
        self.assertFalse(any(f["code"] == "ambiguous-choice-label" for f in result.findings))

    def test_same_complete_choice_tables_support_projected_duplicate(self):
        options = [["RISK", 0, 0, "Forecast"], ["RISK", 0, 0, "Read odds"]]
        caller = {**self.origin, "history": [state("DESK")]}
        other = {**self.origin, "history": [state("MINE")]}
        samples = [{**node, "context": node, "route": [button], "options": options}
                   for button, node in (("start", caller), ("select", other))]
        edges = [edge(caller, self.forecast, ["start", "a"], "RISK", row=0, label="Forecast"),
                 edge(other, self.forecast, ["select", "a"], "RISK", row=1, label="Read odds")]
        result = fixture([report(edges, states=samples)])
        self.assertEqual([f["status"] for f in result.findings if f["code"] == "duplicate-choice"],
                         ["projected"])

    def test_same_actionable_caption_with_distinct_subjects(self):
        source = state("VOTES", tab=1)
        options = [["FACTION", 0, 0, "Guard 4  Union +1"],
                   ["FACTION", 1, 1, " Guard 4 Union +1 "]]
        sample = {**source, "context": source, "route": ["start"], "options": options}
        focus = {**source, "cursor": 1}
        inputs = [
            edge(source, state("FACTION"), ["start", "a"], "FACTION", row=0, label=options[0][-1]),
            edge(source, focus, ["start", "down"], kind="focus"),
            edge(focus, state("FACTION", 1), ["start", "down", "a"], "FACTION", row=1, label=options[1][-1]),
        ]
        result = fixture([report(inputs, states=[sample])])
        self.assertIn("ambiguous-choice-label", errors(result))
        self.assertNotIn("duplicate-choice", errors(result))
        finding = next(f for f in result.findings if f["code"] == "ambiguous-choice-label")
        self.assertEqual(finding["caption"], "Guard 4 Union +1")
        self.assertEqual(len(finding["edges"]), 2)

    def test_caption_check_preserves_reader_links_and_visual_differences(self):
        options = [
            ["MANUAL", 4, 4, "Cover"],
            ["MANUAL", 5, 5, "Cover"],
            ["WORKS", 0, 0, "Open register"],
            ["REPORT", 0, 0, "Open register"],
            ["RISK", 0, 0, "Inspect Coal [Coal]"],
            ["RISK", 1, 1, "Inspect Coal [Ore]"],
            ["RISK", 0, 0, "Review \ufffd"],
            ["RISK", 1, 1, "Review \ufffd"],
        ]
        sample = {**self.origin, "context": self.origin, "route": ["start"], "options": options}
        result = fixture([report([], states=[sample])])
        self.assertNotIn("ambiguous-choice-label", errors(result))

    def test_caption_check_reports_actions_withheld_at_the_boundary(self):
        options = [["REVIEW", "ACT_GUARD", 0, "Review order"],
                   ["REVIEW", "ACT_REPAIR", 0, "Review order"]]
        sample = {**self.origin, "context": self.origin, "route": ["start"], "options": options}
        result = fixture([report([], states=[sample])])
        finding = next(f for f in result.findings if f["code"] == "ambiguous-choice-label")
        self.assertEqual(finding["edges"], [])
        self.assertEqual(finding["witnesses"][0]["route"], ["start"])

    def test_caption_check_leaves_individual_reading_chunks_alone(self):
        source = {**self.forecast, "paint": 2, "details": 1}
        sample = {**source, "context": source, "route": ["start"],
                  "options": [["MANUAL", 4, 4, "Two facts"], ["MANUAL", 5, 5, "Two facts"]]}
        result = fixture([report([], states=[sample])])
        self.assertNotIn("ambiguous-choice-label", errors(result))

    def test_archive_distinguishes_same_label_rows_using_complete_press_order(self):
        sample = {**self.origin, "route": ["start"],
                  "options": [["RISK", 0, 0, "Forecast"], ["RISK", 1, 1, "Forecast"]]}
        first = dict(source=historical_signature(self.origin), target=historical_signature(self.forecast),
                     button="a", label="Forecast")
        second = {**first, "target": historical_signature(state("RISK", 1))}
        complete = fixture([report([first, second], states=[sample])])
        self.assertEqual(errors(complete), {"ambiguous-choice-label"})
        self.assertEqual([e["selection"]["arg"] for e in complete.edges], [0, 1])
        self.assertTrue(all(e["selection"]["precision"] == "archived-order" for e in complete.edges))
        self.assertEqual(complete.coverage["choices"]["witnessed"], 2)
        incomplete = fixture([report([first], states=[sample])])
        self.assertIsNone(incomplete.edges[0]["selection"])
        self.assertEqual(incomplete.coverage["choices"]["unexplained-gap"], 2)

    def test_codex_icon_byte_does_not_encode_the_selected_destination(self):
        library = {**state("CODEX"), "paint": 4}
        sample = {**library, "context": library, "route": ["start"],
                  "options": [["NONE", 4, 4, "A directory entry"]]}
        action = edge(library, state("CODEX", 4), ["start", "a"], "CODEX", opcode=0,
                      label="A directory entry")
        result = fixture([report([action], states=[sample])])
        self.assertFalse(errors(result))
        self.assertEqual(result.coverage["choices"]["witnessed"], 1)

    def test_old_codex_icon_boundary_stays_withheld(self):
        library = {**state("CODEX"), "paint": 4}
        sample = {**library, "context": library, "route": ["start"],
                  "options": [["NONE", 4, 4, "A directory entry"]]}
        source = report([edge(library, self.origin, ["start", "b"])], states=[sample])
        source["boundaries"] = [dict(source=historical_signature(library), source_context=library,
                                     selection=dict(index=0, opcode=0, command=None, action=None,
                                                    arg=4, label="A directory entry"),
                                     route=["start", "a"], reason="No review-only control contract")]
        result = fixture([source])
        self.assertEqual(result.coverage["choices"]["boundary"], 1)
        self.assertFalse(result.boundaries[0]["witnessed"])
        self.assertEqual(result.boundaries[0]["selection"]["command"], "CODEX")

    def test_review_opcode_boundary_has_the_same_effective_command(self):
        sample = {**self.origin, "context": self.origin, "route": ["start"],
                  "options": [["OP_REVIEW", "ACT_WAIT", 1, "Run a shift"]]}
        action = edge(self.origin, state("CONFIRM", 1), ["start", "a"], "REVIEW", opcode=192,
                      action="ACT_WAIT", label="Run a shift")
        result = fixture([report([action], states=[sample])])
        self.assertEqual(result.coverage["choices"]["witnessed"], 1)

    def test_duplicate_analysis_does_not_splice_campaign_guards(self):
        before = edge(self.origin, self.forecast, ["a"], "RISK", row=0)
        after = edge(self.origin, self.forecast, ["a", "b", "down", "a"], "RISK", row=1)
        after["campaign_before"]["turn"] = 5
        after["campaign_after"]["turn"] = 5
        result = fixture([report([before, after])])
        self.assertFalse(any(f["code"] == "duplicate-choice" for f in result.findings))

    def test_repeated_term_is_a_reader_edge(self):
        edges = [edge(self.origin, state("MANUAL", 7), ["a"], "MANUAL", row=0),
                 edge(self.origin, state("MANUAL", 7), ["down", "a"], "MANUAL", row=1)]
        result = fixture([report(edges)])
        self.assertFalse(errors(result))
        self.assertEqual([e["kind"] for e in result.edges], ["definition", "definition"])

    def test_mutated_self_link_keeps_same_view(self):
        bad = edge(self.origin, self.origin, ["a"], "WORKS")
        self.assertIn("self-link", errors(fixture([report([bad])])))

    def test_mutated_same_reference_page_misroute(self):
        bad = edge(self.origin, self.forecast, ["a"], "PLANS")
        self.assertIn("invalid-destination", errors(fixture([report([bad])])))

    def test_mutated_wrong_reference(self):
        bad = edge(self.origin, self.forecast, ["a"], "RISK")
        bad["selection"]["arg"] = 3
        self.assertIn("invalid-destination", errors(fixture([report([bad])])))

    def test_mutated_selection_uses_wrong_opcode(self):
        bad = edge(self.origin, self.forecast, ["a"], "RISK", opcode=0)
        self.assertIn("invalid-selection", errors(fixture([report([bad])])))

    def test_coal_bid_link_decodes_pit_and_standing_tab(self):
        bid = state("SUPPLY", 1, tab=1)
        opened = edge(self.origin, bid, ["a"], "SUPPLY")
        opened["selection"]["arg"] = 129
        self.assertNotIn("invalid-destination", errors(fixture([report([opened])])))
        opened["target_context"] = state("SUPPLY", 1)
        self.assertIn("invalid-destination", errors(fixture([report([opened])])))

    def test_mutated_review_with_wrong_action_and_cash(self):
        quote = {**state("CONFIRM", 0), "code": 4}
        bad = edge(self.origin, quote, ["a"], "REVIEW", kind="quote-open", opcode=195)
        bad["campaign_after"]["cash"] -= 12
        self.assertTrue({"invalid-destination", "unsigned-mutation"} <= errors(fixture([report([bad])])))

    def test_quote_open_is_commit_free_and_back_is_safe(self):
        quote = {**state("CONFIRM", 0, history=[self.forecast]), "code": 30}
        open_quote = edge(self.forecast, quote, ["a"], "REVIEW", kind="quote-open", opcode=222,
                          action="ACT_GUARD", label="Hire patrol $12")
        open_quote["return_probe"] = dict(matched=True, expected=self.forecast, observed=self.forecast,
                                          expected_depth=1, observed_depth=1, route=["a", "b"])
        result = fixture([report([open_quote, edge(quote, self.forecast, ["a", "b"])])])
        self.assertFalse(errors(result))
        self.assertEqual(result.cases["patrol-quote"]["status"], "observed")

    def test_mutated_back_focus_with_incorrect_pass_marker(self):
        bad = deepcopy(self.clean[0])
        bad["return_probe"] = dict(matched=True, expected=self.origin,
                                   observed={**self.origin, "cursor": 0}, route=["a", "b"])
        self.assertIn("unsafe-return", errors(fixture([report([bad])])))

    def test_mutated_bookmark_depth(self):
        bad = deepcopy(self.clean[0])
        bad["return_probe"] = dict(matched=True, expected=self.origin, observed=self.origin,
                                   expected_depth=3, observed_depth=2, route=["a", "b"])
        self.assertIn("unsafe-return", errors(fixture([report([bad])])))

    def test_retained_context_when_cancelling_rail_anchor(self):
        plan = {**state("WORLD", history=[self.origin]), "anchor": 7, "depth": 1}
        opened = edge(self.origin, plan, ["a"], "OP_PLAN")
        opened["selection"]["arg"] = 7
        opened["return_probe"] = dict(
            matched=False, expected=self.origin, observed=dict(page="WORLD", anchor=255,
            map_focus=23, lens=0), expected_depth=0, observed_depth=1, route=["a", "b"],
        )
        result = fixture([report([opened])])
        self.assertNotIn("unsafe-return", errors(result))
        self.assertEqual(result.coverage["contract_checks"]["legacy_anchor_cancels"], 1)

    def test_contextual_patrol_quote_requirement(self):
        sample = {**self.forecast, "context": self.forecast, "route": [],
                  "options": [["REPORT", 0, 0, "Latest ledger"]]}
        report_edge = edge(self.forecast, state("REPORT"), ["a"], "REPORT")
        quote_edge = edge(self.upkeep, {**state("CONFIRM"), "code": 30}, ["down", "a"], "REVIEW",
                          kind="quote-open", opcode=222, action="ACT_GUARD")
        source = report([report_edge, quote_edge], states=[sample])
        result = fixture([source], build="candidate")
        self.assertIn("patrol-quote", errors(result))
        self.assertNotIn("patrol-quote", errors(fixture([source], build="signed")))

    def test_risk_reading_pane_only_contains_definitions(self):
        reading = {**self.forecast, "paint": 2, "details": 1}
        sample = {**reading, "context": reading, "route": [],
                  "options": [["MANUAL", 14, 14, "Patrol"]]}
        definition = edge(reading, state("MANUAL", 14), ["a"], "MANUAL", label="Patrol")
        offered = edge(self.upkeep, {**state("CONFIRM"), "code": 30}, ["down", "a"], "REVIEW",
                       kind="quote-open", opcode=222, action="ACT_GUARD")
        result = fixture([report([definition, offered], states=[sample])], build="candidate")
        self.assertNotIn("patrol-quote", errors(result))
        self.assertEqual(result.cases["patrol-quote"]["comparable_lists_checked"], 0)

    def test_eligible_risk_list_keeps_action_alongside_definitions(self):
        sample = {**self.forecast, "context": self.forecast, "route": [],
                  "options": [["MANUAL", 14, 14, "Patrol"],
                              ["REVIEW", "ACT_GUARD", 0, "Hire patrol $12"]]}
        definition = edge(self.forecast, state("MANUAL", 14), ["a"], "MANUAL", label="Patrol")
        quote = {**state("CONFIRM"), "code": 30}
        offered = edge(self.upkeep, quote, ["right", "a"], "REVIEW",
                       kind="quote-open", opcode=222, action="ACT_GUARD")
        result = fixture([report([definition, offered], states=[sample])], build="candidate")
        self.assertNotIn("patrol-quote", errors(result))
        self.assertEqual(result.cases["patrol-quote"]["comparable_lists_checked"], 1)

    def test_one_eligible_risk_visit_cannot_cover_another_lists_missing_quote(self):
        other = {**self.forecast, "history": [self.upkeep]}
        term = ["MANUAL", 14, 14, "Patrol"]
        samples = [
            {**self.forecast, "context": self.forecast, "route": ["start"],
             "options": [term, ["REVIEW", "ACT_GUARD", 0, "Hire patrol $12"]]},
            {**other, "context": other, "route": ["select"], "options": [term]},
        ]
        quote = {**state("CONFIRM"), "code": 30}
        opened = edge(self.forecast, quote, ["start", "a"], "REVIEW", kind="quote-open",
                      opcode=222, action="ACT_GUARD", row=1, label="Hire patrol $12")
        missing = edge(other, state("MANUAL", 14), ["select", "a"], "MANUAL", label="Patrol")
        offered = edge(self.upkeep, quote, ["right", "a"], "REVIEW", kind="quote-open",
                       opcode=222, action="ACT_GUARD")
        result = fixture([report([opened, missing, offered], states=samples)], build="candidate")
        failures = [f for f in result.findings if f["code"] == "patrol-quote"]
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]["witnesses"][0]["route"], ["select", "a"])

    def test_forward_cannot_drop_unsigned_quote(self):
        quote = state("CONFIRM", 0)
        source = state("WORKS", 0, history=[quote])
        target = state("RISK", 0)
        self.assertIn("unsafe-stack-collapse",
                      errors(fixture([report([edge(source, target, ["a"], "RISK")])])))

    def test_witnessed_cycle_through_tab(self):
        trace = [edge(self.forecast, self.terms, ["right"]),
                 edge(self.terms, self.upkeep, ["right", "down", "a"], "UPKEEP"),
                 edge(self.upkeep, self.forecast, ["right", "down", "a", "a"], "RISK")]
        result = fixture([report(trace)])
        self.assertTrue({"forward-cycle", "risk-upkeep-loop"} <= errors(result))
        self.assertEqual(result.inverse_links[0]["status"], "observed")

    def test_scoped_edges_do_not_splice_journals(self):
        out = edge(self.forecast, self.upkeep, ["a"], "UPKEEP")
        back = edge(self.upkeep, self.forecast, ["a", "a"], "RISK")
        result = fixture([report([out], checkpoint="early"), report([back], checkpoint="late")])
        self.assertNotIn("risk-upkeep-loop", errors(result))
        self.assertFalse(result.cycle_groups)

    def test_separate_routes_remain_projected(self):
        out = edge(self.forecast, self.upkeep, ["a"], "UPKEEP")
        back = edge(self.upkeep, self.forecast, ["select", "down", "a"], "RISK")
        result = fixture([report([out, back])])
        self.assertTrue(any(f["code"] == "risk-upkeep-loop" and f["status"] == "projected"
                            for f in result.findings))
        self.assertNotIn("risk-upkeep-loop", errors(result))

    def test_unexplained_choice(self):
        sample = {**self.origin, "context": self.origin, "route": ["start"],
                  "options": [["RISK", 0, 0, "Forecast"]]}
        result = fixture([report([], states=[sample])])
        self.assertEqual(result.coverage["choices"]["unexplained-gap"], 1)
        self.assertFalse(result.possible[0]["witnessed"])

    def test_scripted_journey_scope_keeps_unselected_rows_as_unplayed(self):
        sample = {**self.origin, "context": self.origin, "route": ["start"],
                  "options": [["RISK", 0, 0, "Forecast"]]}
        result = fixture([report([], states=[sample], journey="read-one-card")])
        self.assertEqual(result.coverage["choices"]["scripted-sample"], 1)
        self.assertEqual(result.possible[0]["coverage"], "scripted-sample")
        self.assertFalse(result.possible[0]["witnessed"])

    def test_comparison_respects_journal_hashes_and_reports_shared_classes(self):
        signed_input = report(self.clean)
        signed = fixture([signed_input], build="signed").export()
        candidate = fixture([deepcopy(signed_input)], build="candidate").export()
        outcome = compare(signed, candidate)
        self.assertEqual(outcome["same_journals"], {"fixture": JOURNAL})
        self.assertEqual(outcome["transition_observations"]["shared"]["tab"]["count"], 2)
        candidate["inputs"][0]["journal_sha256"] = "c" * 64
        self.assertEqual(compare(signed, candidate)["same_journals"], {})

    def test_cmd_status_and_export(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            source, output = path / "report.json", path / "model.json"
            args = ["build", "--build", "fixture", "--output", str(output), str(source)]
            source.write_text(json.dumps(report(self.clean)))
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 0)
                self.assertEqual(main([*args, "--strict-coverage"]), 1)
                self.assertEqual(main([*args, "--rom-sha256", "c" * 64]), 2)
                source.write_text(json.dumps(report([edge(self.origin, self.origin, ["a"], "WORKS")])))
                self.assertEqual(main(args), 1)
            data = json.loads(output.read_text())
            self.assertEqual(data["schema"], "undertaking.menu-lts/v1")
            self.assertFalse(Path(data["inputs"][0]["path"]).is_absolute())
            self.assertNotIn(str(ROOT), json.dumps(data["source_provenance"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
