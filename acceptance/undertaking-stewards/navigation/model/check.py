#!/usr/bin/env python3
"""Compile native Undertaking controller evidence and check the menu contracts."""
import argparse
from collections import Counter, defaultdict, deque
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

from inventory import (action_codes, controller_declarations, controller_transitions, inventory, menu_choice_icons,
                       normalize, MAPS, QUOTES, READERS,
                       REFERENCE_DOMAINS, source_provenance, TERMINALS)

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = "undertaking.menu-lts/v1"
STATE_FIELDS = ("ref", "tab", "leaf", "mark", "code", "arg", "result", "has_bill")
CONTEXT_FIELDS = (*STATE_FIELDS, "page", "raw_page", "cursor", "offset", "details", "paint",
                  "city", "region_focus", "lens", "anchor", "history", "depth", "intended",
                  "draft", "open_cash", "map_focus", "focus", "contextual", "where", "active")
CONTEXTUAL = {"BAD", "CONFIRM", "FREIGHT", "HOURS_REVIEW", "NEWS", "TRACE"}
LIST_PAINT = 1
LIBRARY_PAINT = 4
FORWARD = {"navigation", "selection", "tab", "focus", "reading", "quote"}
IN_PAGE = {"tab", "focus", "reading"}
INTENTIONAL_WORKFLOW = {
    frozenset(("CASES", "TREASURY")): "Both indexes preserve the chapter in navigation.c.",
    frozenset(("WORLD", "REGION")): "Regional reticle and contextual actions are distinct map modes.",
    frozenset(("TOWN", "OVERVIEW")): "City reticle and contextual actions are distinct map modes.",
    frozenset(("OFFICER", "SHEET")): "Personnel record and full sheet provide different reports and actions.",
    frozenset(("ADDRESSES", "PRIVILEGE")): "Street and privilege indexes provide different listings.",
}
TOGGLES = {"OP_SOUND", "OP_TUTOR", "OP_RULE"}
COMMIT_OPS = {"OP_SAVE", "OP_LOAD", "OP_NEW", "OP_ACCEPT"}
EXCHANGE = {"ACT_BUY_GOOD", "ACT_SELL_GOOD"}
CITY = 5  # Place enum in mine/campaign/campaign.h.
WITNESS_LIMIT = 3
CHECKS = {
    "unknown-page": "Observed pages belong to the source inventory.",
    "invalid-destination": "A selected page, exact subject, review or map cell opens its expected destination.",
    "invalid-selection": "The captured selection uses the configured page opcode and action range.",
    "unsafe-return": "Short B restores the caller's bookmark unless source defines an escape or boundary.",
    "rail-anchor-cancel": "B clears an active railway origin before backing out of the map.",
    "unsigned-mutation": "Read-only navigation, quotes and Back preserve campaign position and money.",
    "invalid-tab": "A tab move stays on the same subject and moves by one tab.",
    "unsafe-stack-collapse": "A forward choice preserves protected caller frames.",
    "duplicate-choice": "Different rows in one view do not open the same subject and action.",
    "ambiguous-choice-label": "Actionable rows in one observed list have distinguishable captions.",
    "self-link": "Forward selection cannot reopen the same page and subject without changing its view.",
    "forward-cycle": "Find SCCs on forward edges using tabs, focus and folds as in-page movement.",
    "risk-upkeep-loop": "Find a same-holding Risk to Upkeep to Risk detour.",
    "patrol-quote": "Onsite, feasible coverage opens the corresponding ACT_GUARD quote directly from Risk.",
    "unexplained-gap": "Every applicable configured page, row and destination has evidence or a declared boundary.",
    "native-fault": "Preserve native rendering, bookmark, and explorer faults.",
    "unfinished-sweep": "The input queue is drained.",
    "input-identity": "Report and journal identities remain visible and comparable.",
}


def serial(item):
    return json.dumps(item, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def stable(*parts):
    return sha256(serial(parts).encode()).hexdigest()[:22]


def report_locator(path):
    path = Path(path)
    parts = path.parts[1:] if path.anchor else path.parts
    return "/".join(parts[-2:])


def write_json(path, data, *, compact=False):
    options = {"separators": (",", ":")} if compact else {"indent": 2}
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                            prefix=path.name + ".", delete=False) as out:
        temp_path = Path(out.name)
        try:
            json.dump(data, out, **options)
            out.write("\n")
            out.flush()
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def subject(state):
    page = state["page"]
    value = state.get("ref")
    domain, value = entity(state)
    if page == "TOWN":
        domain, value = "city cell", state.get("city")
    elif page == "WORLD":
        domain, value = "region cell", state.get("region_focus")
    elif page == "CONFIRM":
        domain, value = "order", [state.get("code"), state.get("arg")]
    elif page == "GOOD" and state.get("mark"):
        domain, value = "quantity quote", [value, state["mark"]]
    return f"{domain or page.lower()} {value}" if value is not None else (domain or page.lower())


def entity(state):
    page, ref = state["page"], state.get("ref")
    if page == "SHEET" and isinstance(ref, int):
        # Domain values match enum HoursSheet and the typed dispatch in
        # hours/sheets.c. In particular the crew sheet has separate content.
        if 0 <= ref < 12:
            return "officer", ref
        if 16 <= ref < 25:
            return "holding", ref - 16
        if 32 <= ref < 36:
            return "ward", ref - 32
        if 40 <= ref < 43:
            return "crew", ref - 40
    return REFERENCE_DOMAINS.get(page), ref


def legacy_state(signature):
    page = normalize(signature[0])
    result = {"page": page, "raw_page": signature[0]}
    if page == "FIELD":
        result.update({"where": signature[1], "active": signature[2]})
    else:
        result.update(zip(STATE_FIELDS, signature[1:9]))
        result.update(zip({"TOWN": ("city", "lens"), "WORLD": ("region_focus", "lens", "anchor"),
                           "TRACE": ("region_focus", "lens", "anchor")}.get(page, ()), signature[9:-2]))
        result.update({"details_class": signature[-2], "paint": signature[-1]})
    return result


def historical_signature(state):
    page = normalize(state["page"])
    fields = [state.get(k, 0) if k not in {"code", "arg", "result"} or page in CONTEXTUAL
              else 0 for k in STATE_FIELDS]
    extra = {"TOWN": ("city", "lens"), "WORLD": ("region_focus", "lens", "anchor"),
             "TRACE": ("region_focus", "lens", "anchor")}.get(page, ())
    details = state.get("details", 0)
    return (page, *fields, *(state.get(k) for k in extra), details if details == 15 else details >> 4,
            state.get("paint"))


def context_identity(signature, observed):
    if not observed:
        return signature
    return ("context", signature, {k: observed[k] for k in CONTEXT_FIELDS if k in observed})


def choice_record(option, index, state):
    if isinstance(option, dict):
        result = dict(option)
    else:
        command, action, arg, label = option
        result = dict(index=index, command=command, action=action, arg=arg, label=label)
    if state["page"] == "CODEX" and state.get("paint") == LIBRARY_PAINT:
        result.update(command="CODEX", action=None, encoding="codex-icon")
    if result.get("command") in {"OP_REVIEW", "OP_ACTION"}:
        result["command"] = result["command"].removeprefix("OP_")
    if result.get("command") not in {"REVIEW", "ACTION"} and not str(result.get("action")).startswith("ACT_"):
        result["action"] = None
    result["label"] = (result.get("label") or "").strip()
    return result


def option_identity(row):
    return row.get("command"), row.get("action"), row.get("arg"), row.get("label", "").strip()


def option_table(rows):
    return tuple(option_identity(row) for row in rows)


def matches_row(selection, options):
    slot = selection.get("index")
    return isinstance(slot, int) and 0 <= slot < len(options) and (
        option_identity(selection) == option_identity(options[slot]))


def actionable_caption(row, pressed, icons):
    if not isinstance(row.get("command"), str):
        return None
    command = normalize(row["command"])
    if (row.get("index") is None or command in READERS | {"NONE", "OP_READ", "OP_CODEX"} or
            command == "OP_TUTOR" and row.get("arg") or
            pressed is not None and pressed["kind"] in {"reading", "definition", "lesson"}):
        return None
    text = " ".join(row["label"].lstrip().removeprefix("[i]").split())
    # Archived reports collapse several resource glyphs to this replacement
    # character. A collision involving those bytes needs native pixel evidence.
    if not text or "\ufffd" in text:
        return None
    return text, icons.get(command, icons["default"])


def archive_selections(representatives, edges):
    """Recover same-label rows only when the legacy sweep recorded the whole group."""
    press_counts = Counter((tuple(edge["source"]), edge["label"].strip()) for edge in edges
                           if edge["button"] == "a" and edge.get("label"))
    choices = defaultdict(list)
    for signature, state in representatives.items():
        for index, option in enumerate(state.get("options", ())):
            row = choice_record(option, index, state)
            choices[(signature, row["label"])].append(row)
    return {key: deque(rows if len(rows) == 1 else
                       [{**row, "precision": "archived-order"} for row in rows])
            for key, rows in choices.items()
            if len(rows) == 1 or len(rows) == press_counts[key]}


def action_kind(edge, source, target, selection):
    button = edge["button"].lower()
    command = str(selection.get("command", "")) if selection else ""
    act = str(selection.get("action", "")) if selection else ""
    a, b = source["page"], target["page"]
    declared = {
        "return-probe": "back", "back": "back", "anchor-cancel": "back", "hub": "global", "escape": "global",
        "map-lens": "world", "map-move": "world", "live-entry": "world", "quote-quantity": "focus",
        "quote-open": "quote", "prompt-open": "quote", "tab": "tab", "focus": "focus",
        "deed-sign": "commit", "exchange-sign": "commit", "deed-edit": "focus", "receipt": "terminal",
        "commit": "commit", "setting": "commit", "save": "commit", "restore": "commit",
        "restart": "commit", "title-entry": "world", "map-selection": "selection", "no-selection": "noop",
    }
    if edge.get("kind") in declared:
        return declared[edge["kind"]]
    if button in {"start", "select", "hold-b"}:
        return "global"
    if button == "b" or command == "OP_BACK":
        return "back"
    if button in {"a+b", "b+a"}:
        return "world" if a in MAPS else "back"
    if button in {"right", "left", "down", "up"}:
        if a in MAPS:
            return "world"
        if a == b and source.get("tab") != target.get("tab"):
            return "tab"
        if source.get("leaf") != target.get("leaf") or (
                source.get("details", source.get("details_class")) !=
                target.get("details", target.get("details_class"))):
            return "reading" if source.get("paint") == 2 else "focus"
        return "focus"
    if command in COMMIT_OPS or command in TOGGLES:
        return "commit"
    if command in ("OP_HERE", "OP_ENTER") or b == "FIELD":
        return "world"
    if b == "LESSON":
        return "lesson"
    if b in READERS or command == "OP_CODEX":
        return "definition"
    if command == "OP_READ":
        return "reading"
    if command == "REVIEW" or (b == "GOOD" and (act in EXCHANGE or command in EXCHANGE)
                               and not source.get("mark")):
        return "quote"
    if act.startswith("ACT_") or command.startswith("ACT_") or command == "ACTION":
        return "commit"
    if b in TERMINALS:
        return "terminal"
    if a in MAPS and not selection:
        return "selection"
    if b in QUOTES and a != b:
        return "quote"
    if command == "OP_LEAVE":
        return "terminal"
    if button == "a":
        return "navigation"
    return "unknown"


def format_route(route):
    return [step if isinstance(step, str) else str(step) for step in (route or ())]


class Model:
    def __init__(self, build, source_root):
        self.build = build
        self.inventory = {row["page"]: row for row in inventory(source_root)}
        self.controllers = controller_declarations(source_root)
        self.controller_transitions = controller_transitions(source_root)
        self.action_codes = action_codes(source_root)
        self.choice_icons = menu_choice_icons(source_root)
        self.source_provenance = source_provenance(source_root, tuple(self.inventory.values()), self.controllers)
        self.nodes = {}
        self.edges = []
        self.findings = []
        self.inputs = []
        self.boundaries = []
        self.possible = []
        self.cycle_groups = []
        self.inverse_links = []
        self.cases = {}
        self.expanded_signatures = set()
        self.expanded_visits = {}
        self.choices = Counter()
        self.quality = Counter()

    def add_node(self, input_id, checkpoint, identity, state, route, proof, expanded=False):
        page = normalize(state["page"])
        identity = stable(input_id, identity)
        title = state.get("title") or next((line for line in state.get("lines", ())
                                            if line.strip()), None) or page
        if identity in self.nodes and not expanded:
            return identity
        original = self.nodes.get(identity, {})
        options = [choice_record(row, index, state) for index, row in enumerate(state.get("options", ()))]
        context = {k: state[k] for k in CONTEXT_FIELDS if k in state}
        self.nodes[identity] = {
            **original, **context, "id": identity, "input": input_id, "checkpoint": checkpoint,
            "page": page, "subject": subject({**state, "page": page}), "title": title,
            "labels": [row["label"] for row in options], "options": options,
            "tab_labels": state.get("tab_labels", []), "tabs": state.get("tabs"),
            "leaves": state.get("leaves"), "route": format_route(route),
            "coverage": "expanded" if expanded else "destination-observed",
            "observed": True, "precision": proof,
        }
        return identity

    def finding(self, code, severity, message, *, edges=(), nodes=(), status="observed",
                witnesses=(), group=None, **details):
        refs = list(dict.fromkeys((*nodes, *(e["source"] for e in edges),
                                  *(e["target"] for e in edges if e["target"]))))
        witness_rows = list(witnesses) or [
            dict(checkpoint=e["checkpoint"], route=e["route"], edges=[e["id"]],
                 precision=e["route_precision"]) for e in edges[:WITNESS_LIMIT]]
        edge_ids = [e["id"] for e in edges]
        identifier = stable(code, group, refs, edge_ids, witness_rows, message)
        row = dict(id=identifier, code=code, severity=severity,
                   status=status, message=message, nodes=refs,
                   edges=edge_ids, witnesses=witness_rows, **details)
        self.findings.append(row)

    def consume(self, path, report):
        checkpoint = report["checkpoint"]
        rich = any("source_context" in edge for edge in report["edges"])
        mode = "context" if rich else "historical"
        input_id = stable(checkpoint, report.get("rom_sha256"), report.get("journal_sha256"), mode,
                          report.get("journey"))
        if any(record["id"] == input_id for record in self.inputs):
            raise ValueError(f"Duplicate input ({checkpoint}, {mode}).")
        entry = {key: report.get(key) for key in
                 ("checkpoint", "journey", "rom_sha256", "symbols_sha256", "journal", "journal_sha256",
                  "campaign", "pending", "cap", "automatic_tips", "setup", "map_steps", "format")}
        if entry["journal"] and Path(entry["journal"]).is_absolute():
            entry["journal"] = report_locator(entry["journal"])
        entry.update(id=input_id, path=report_locator(path), precision=mode, states=len(report["states"]),
                     edges=len(report["edges"]), boundaries=len(report.get("boundaries", ())),
                     quote_entries=report.get("quote_entries"), forms=len(report.get("forms", ())),
                     contextual_selections=report.get("contextual_selections"),
                     native_checks=report.get("checks", []))
        self.inputs.append(entry)
        representatives = {}
        for state in report["states"]:
            signature = tuple(state.get("signature") or historical_signature(state))
            self.expanded_signatures.add((input_id, signature))
            representatives.setdefault(signature, state)
            observed = state.get("context")
            node = self.add_node(input_id, checkpoint, context_identity(signature, observed),
                                 {**state, **(observed or {})}, state["route"],
                                 "context" if observed else "abstract", True)
            self.expanded_visits[(node, tuple(state["route"]))] = self.nodes[node]["options"]
        archival_rows = archive_selections(representatives, report["edges"]) if not rich else {}
        for index, raw in enumerate(report["edges"]):
            source_signature, target_signature = tuple(raw["source"]), tuple(raw["target"])
            source_state = representatives.get(source_signature, {})
            target_state = representatives.get(target_signature, {})
            selection = raw.get("selection")
            if not rich and raw["button"] == "a" and raw.get("label"):
                options = archival_rows.get((source_signature, raw["label"].strip()))
                if options:
                    selection = options.popleft()
            route = raw.get("route")
            if route is None:
                old_label = raw.get("label")
                last = f"{raw['button']} ({old_label})" if old_label else raw["button"]
                route = [*source_state.get("route", ()), last]
            route = format_route(route)
            ids = []
            for direction, signature, sample in (("source", source_signature, source_state),
                                                  ("target", target_signature, target_state)):
                observed = raw.get(direction + "_context")
                context = {**legacy_state(signature), **sample, **(observed or {})}
                if direction == "source" and raw.get("kind") == "title-entry":
                    context["page"] = "TITLE"
                identity = context_identity(signature, observed)
                node_route = route if direction == "target" else route[:-1]
                ids.append(self.add_node(input_id, checkpoint, identity, context, node_route,
                                         "context" if observed else "abstract"))
            before, after = (self.nodes[node] for node in ids)
            edge_id = stable(input_id, index, ids, selection)
            if selection is not None:
                selection = choice_record(selection, selection.get("index"), before)
            edge = dict(id=edge_id, source=ids[0], target=ids[1],
                        checkpoint=checkpoint, input=input_id, button=raw["button"].lower(),
                        label=(raw.get("label") or (selection or {}).get("label") or "").strip(),
                        kind=action_kind(raw, before, after, selection),
                        source_kind=raw.get("kind"), disposition=raw.get("disposition"),
                        form_lines=raw.get("form_lines"), isolated_commit=raw.get("isolated_commit", False),
                        selection=selection, route=route,
                        route_precision="literal" if rich and raw.get("route") else "annotated",
                        witnessed=True, campaign_before=raw.get("campaign_before"),
                        campaign_after=raw.get("campaign_after"), return_probe=raw.get("return_probe"),
                        source_signature=list(source_signature), target_signature=list(target_signature))
            self.edges.append(edge)
        for item in report.get("boundaries", ()):
            signature = tuple(item["source"])
            sample = representatives.get(signature, {})
            observed = item.get("source_context") or {}
            context = {**legacy_state(signature), **sample, **observed}
            source = self.add_node(input_id, checkpoint,
                                   context_identity(signature, observed),
                                   context, item.get("route"), "context" if observed else "abstract")
            bound_selection = item.get("selection")
            if bound_selection is not None:
                bound_selection = choice_record(bound_selection, bound_selection.get("index"), context)
            self.boundaries.append({**item, "source": source, "selection": bound_selection,
                                    "checkpoint": checkpoint, "input": input_id, "witnessed": False})
        if report.get("pending"):
            self.finding("unfinished-sweep", "error", f"{checkpoint} has {report['pending']} pending states.")
        for check in report.get("checks", ()):
            if check.get("passed") is False:
                self.finding("native-fault", "error", str(check.get("label") or check),
                             witnesses=[dict(checkpoint=checkpoint, route=check.get("route", []), edges=[])])
        for issue in report.get("faults", ()):
            fault = issue.get("faults") or issue.get("message") or issue.get("failure")
            context = issue.get("source_context", issue)
            messages = fault if isinstance(fault, list) else [str(fault or issue)]
            for message in messages:
                library_fixture = (context.get("page") == "CODEX" and context.get("paint") == LIBRARY_PAINT and
                                   message == "The list contains an unbound destination")
                anchor_fixture = message == "B did not restore the exact opening focus and unsigned campaign" and any(
                    edge["input"] == input_id and edge["return_probe"] and
                    edge["return_probe"].get("route") == issue.get("route") and
                    rail_anchor_cancel(edge, self.nodes[edge["target"]]) for edge in self.edges)
                explanation = None
                if library_fixture:
                    explanation = ("The Codex directory uses the opcode byte for an icon. "
                                   "reader_button selects PG_CODEX and uses the parameter for the subject.")
                elif anchor_fixture:
                    explanation = "The first B clears the rail origin and preserves the existing map bookmark."
                self.finding("native-fault", "info" if explanation else "error", message,
                             status="observer-interpretation" if explanation else "observed",
                             rationale=explanation,
                             witnesses=[dict(checkpoint=checkpoint, route=issue.get("route", []), edges=[])])

    def check(self):
        by_visit = defaultdict(list)
        list_visits = defaultdict(list)
        covered = defaultdict(set)
        exact_covered = defaultdict(set)
        self.focus_origins = {(edge["target"], tuple(edge["route"])): edge["source"]
                              for edge in self.edges if edge["kind"] == "focus" and edge["route"] and
                              edge["source_kind"] in {None, "focus"} and
                              self.nodes[edge["source"]].get("history") == self.nodes[edge["target"]].get("history") and
                              view(self.nodes[edge["source"]]) == view(self.nodes[edge["target"]])}
        for edge in self.edges:
            a, b = (self.nodes[edge[key]] for key in ("source", "target"))
            selection = edge["selection"]
            self.check_edge(edge, a, b)
            if selection is None or edge["button"] != "a":
                continue
            signature = (edge["input"], tuple(edge["source_signature"]))
            covered[signature].add(selection.get("index"))
            visit = self.choice_visit(edge)
            if visit in self.expanded_visits and matches_row(selection, self.expanded_visits[visit]):
                exact_covered[visit].add(selection.get("index"))
            if a.get("paint") == LIST_PAINT and not a.get("details"):
                campaign = serial(campaign_position(edge["campaign_before"]))
                list_visits[(visit, campaign)].append(edge)
            if edge["kind"] in FORWARD - IN_PAGE:
                campaign = serial(campaign_position(edge["campaign_before"]))
                by_visit[(visit, campaign)].append(edge)
        self.check_duplicates(by_visit)
        self.check_choice_labels(list_visits)
        self.check_cycles()
        self.check_coverage(covered, exact_covered)
        self.findings.sort(key=lambda f: (f["code"], f["severity"], f["id"]))

    def choice_visit(self, edge):
        """Follow only measured focus inputs back to this menu visit."""
        point = edge["source"], tuple(edge["route"][:-1])
        while point not in self.expanded_visits and point in self.focus_origins:
            node, route = point
            point = self.focus_origins[point], route[:-1]
        return point

    def check_duplicates(self, by_visit):
        projected = defaultdict(list)
        witnessed = set()
        for (visit, campaign), edges in by_visit.items():
            table = self.expanded_visits.get(visit)
            shared = None
            if table:
                node = self.nodes[visit[0]]
                shared = (node["input"], view(node), campaign, option_table(table))
                # A pooled row must match the complete table observed at
                # the start of its own visit, including its slot and label.
                projected[shared].extend(edge for edge in edges if matches_row(edge["selection"], table))
            for destination, rows in self.duplicate_rows(edges):
                self.report_duplicate(rows, "observed")
                if shared is not None:
                    witnessed.add((shared, destination, tuple(sorted(rows))))
        for group, edges in projected.items():
            for destination, rows in self.duplicate_rows(edges):
                if (group, destination, tuple(sorted(rows))) not in witnessed:
                    self.report_duplicate(rows, "projected")

    def duplicate_rows(self, edges):
        destinations = defaultdict(dict)
        for edge in sorted(edges, key=route_order):
            b = self.nodes[edge["target"]]
            index = edge["selection"].get("index")
            if b["page"] not in self.inventory or index is None:
                continue
            # Folios and the order identity distinguish separate actions.
            key = (*view(b), edge["selection"].get("action") if edge["kind"] == "quote" else None)
            destinations[key].setdefault(index, edge)
        return [(destination, rows) for destination, rows in destinations.items() if len(rows) > 1]

    def report_duplicate(self, rows, status):
        examples = list(rows.values())[:WITNESS_LIMIT]
        labels = ", ".join(repr(e["label"]) for e in examples)
        disposition, note = duplicate_disposition(self.nodes, rows.values())
        self.finding("duplicate-choice", "error" if status == "observed" and not disposition else "warning",
                     f"Several choices in one view open the same destination: {labels}",
                     edges=examples, status=status, count=len(rows), disposition=disposition, rationale=note)

    def check_choice_labels(self, list_visits):
        seen = set()
        visits_with_presses = {visit for visit, _ in list_visits}
        without_presses = (((visit, None), ()) for visit in self.expanded_visits
                           if visit not in visits_with_presses)
        visits = chain(list_visits.items(), without_presses)
        for (visit, _), edges in visits:
            node = self.nodes[visit[0]]
            if node["page"] in READERS or node.get("paint") != LIST_PAINT or node.get("details"):
                continue
            table = self.expanded_visits.get(visit)
            by_index = {}
            for edge in sorted(edges, key=route_order):
                selection = edge["selection"]
                if table is None or matches_row(selection, table):
                    by_index.setdefault(selection.get("index"), edge)
            rows = table if table is not None else [edge["selection"] for edge in by_index.values()]
            labels = defaultdict(list)
            for row in rows:
                pressed = by_index.get(row.get("index"))
                key = actionable_caption(row, pressed, self.choice_icons)
                if key is not None:
                    labels[key].append(row)
            for (label, icon), options in labels.items():
                if len(options) < 2:
                    continue
                signature = (node["input"], view(node), label, icon, option_table(options))
                if signature in seen:
                    continue
                seen.add(signature)
                self.report_choice_label(visit, node, label, icon, options, by_index)

    def report_choice_label(self, visit, node, label, icon, options, by_index):
        options = sorted(options, key=lambda row: row["index"])
        positions = [row["index"] for row in options]
        edges = [by_index[index] for index in positions if index in by_index]
        witness = () if edges else [dict(checkpoint=node["checkpoint"], route=list(visit[1]), edges=[],
                                         precision=node["precision"])]
        self.finding("ambiguous-choice-label", "error",
                     f'{node["page"]} repeats the actionable caption {label!r} in rows '
                     + ", ".join(str(index + 1) for index in positions) + ".",
                     edges=edges, nodes=[node["id"]], witnesses=witness, count=len(positions),
                     caption=label, icon=icon, choices=options)
    def check_edge(self, edge, a, b):
        self.quality["evaluated_edges"] += 1
        selection = edge["selection"] or {}
        opcode = selection.get("opcode")
        if isinstance(opcode, int) and edge["source_kind"] != "map-selection" and (
                a["page"] != "CODEX" or a.get("paint") != LIBRARY_PAINT):
            command = normalize(str(selection.get("command")))
            expected = self.inventory.get(command, {}).get("opcode")
            action = selection.get("action")
            if isinstance(action, str) and action in self.action_codes and command in {"REVIEW", "ACTION"}:
                expected = self.action_codes[action] + (192 if command == "REVIEW" else 128)
            if (expected is not None and opcode != expected or
                    command == "REVIEW" and not 192 <= opcode <= 255 or
                    command == "ACTION" and not 128 <= opcode < 192):
                self.finding("invalid-selection", "error", f"Opcode {opcode} cannot dispatch {command}.",
                             edges=[edge], expected=expected)
        if b["page"] not in self.inventory or b["page"] == "NONE" and edge["kind"] in FORWARD:
            self.finding("invalid-destination", "error",
                         f'{edge["label"] or edge["button"]} opened {b["page"]}.', edges=[edge])
        if edge["kind"] == "tab":
            if page_subject(a) != page_subject(b) or abs(a["tab"] - b["tab"]) != 1:
                self.finding("invalid-tab", "error", "Tab movement left its subject or skipped a tab.",
                             edges=[edge])
        if edge["kind"] == "navigation" and edge["selection"] and view(a) == view(b):
            self.finding("self-link", "error", f'{edge["label"]!r} reopened the same view.', edges=[edge])
        before, after = edge["campaign_before"], edge["campaign_after"]
        if before is not None and after is not None and edge["kind"] in (
                FORWARD | {"back", "definition", "lesson"}):
            if campaign_position(before) != campaign_position(after):
                self.finding("unsigned-mutation", "error", "Browsing or cancelling changed campaign state.",
                             edges=[edge], before=before, after=after)
        probe = edge["return_probe"]
        anchor_cancel = rail_anchor_cancel(edge, b)
        if anchor_cancel:
            self.quality["legacy_anchor_cancels"] += 1
            self.finding("rail-anchor-cancel", "info", "B cleared the planned rail origin and retained the map.",
                         edges=[edge], witnesses=[dict(checkpoint=edge["checkpoint"],
                         route=probe["route"], edges=[edge["id"]], precision=edge["route_precision"])])
        elif probe and "matched" in probe:
            matches_depth = probe.get("expected_depth") == probe.get("observed_depth")
            allowed_depth_change = edge["kind"] == "global" or probe.get("expected_depth") == 12
            matched = (probe["matched"] and probe.get("expected") == probe.get("observed") and
                       probe.get("source_options") == probe.get("restored_options") and
                       (matches_depth or allowed_depth_change))
            self.quality["return_probes_" + ("matched" if matched else "failed")] += 1
            if not matched:
                self.finding("unsafe-return", "error", "Short B failed to restore the exact caller.",
                             edges=[edge], witnesses=[dict(checkpoint=edge["checkpoint"],
                             route=probe.get("route", edge["route"]), edges=[edge["id"]],
                             precision=edge["route_precision"])], actual=probe.get("observed"),
                             expected=probe.get("expected"), expected_depth=probe.get("expected_depth"),
                             actual_depth=probe.get("observed_depth"))
        elif probe and probe.get("reused_route"):
            self.quality["return_probes_reused"] += 1
        # A menu may act as a return link if it resolves to an old stack
        # frame. Dropping a live quote or reader under it is a stronger
        # contract violation than merely returning to an earlier screen.
        old, new = a.get("history"), b.get("history")
        if edge["kind"] in FORWARD and isinstance(old, list) and isinstance(new, list) and len(new) < len(old):
            removed = old[len(new):]
            protected = [frame for frame in removed if protected_frame(frame) and
                         not restores_frame(b, frame)]
            if protected:
                self.finding("unsafe-stack-collapse", "error",
                             "A forward choice discarded a quote, definition or draft bookmark.",
                             edges=[edge], removed=protected)
        expected = expected_destination(edge, a, b, self.inventory)
        self.quality["exact_destination_checks"] += bool(expected)
        if expected and not matches(b, expected):
            self.finding("invalid-destination", "error",
                         f'{edge["label"] or edge["button"]} expected {expected},'
                         f' opened {b["page"]} ref {b.get("ref")}.', edges=[edge], expected=expected)

    def check_cycles(self):
        inputs = defaultdict(list)
        for edge in self.edges:
            if edge["kind"] in FORWARD:
                campaign = serial(campaign_position(edge["campaign_before"]))
                inputs[(edge["input"], campaign)].append(edge)
        risk = []
        patrol = []
        entries = {entry["id"]: entry for entry in self.inputs}
        for (input_id, campaign), index in inputs.items():
            entry = entries[input_id]
            graph = defaultdict(list)
            # In-page inputs may connect branches on different tabs or
            # folios. Normalise menu focus in this projection only.
            for edge in sorted(index, key=route_order):
                a, b = (self.nodes[edge[key]] for key in ("source", "target"))
                if edge["kind"] == "quote" or edge["kind"] in IN_PAGE and page_subject(a) != page_subject(b):
                    continue
                x, y = view(a), view(b)
                if x != y:
                    graph[x].append((y, edge))
            directed = {k: tuple(pair[0] for pair in rows) for k, rows in graph.items()}
            for component in components(directed):
                if len(component) < 2:
                    continue
                internal = [edge for x in sorted(component, key=repr) for y, edge in graph[x]
                            if y in component]
                choices = [e for e in internal if e["kind"] not in IN_PAGE]
                if not choices:
                    continue
                examples = cycles(graph, component, choices, internal, self.nodes)
                if not examples:
                    continue
                self.report_cycle(entry, component, internal, examples)
            self.check_inverse_links(entry, graph)
            route = defaultdict(list)
            for edge in index:
                a, b = (self.nodes[edge[k]] for k in ("source", "target"))
                if a["page"] == "RISK" and b["page"] == "CONFIRM" and (
                        edge["selection"] or {}).get("action") == "ACT_GUARD":
                    patrol.append(edge)
                if a["page"] in {"RISK", "UPKEEP"} and b["page"] in {"RISK", "UPKEEP"}:
                    if a.get("ref") == b.get("ref"):
                        route[view(a)].append((view(b), edge))
            for start in sorted(route, key=repr):
                if start[0] != "RISK":
                    continue
                for end, edge in sorted(route[start], key=lambda pair: route_order(pair[1])):
                    if end[0] != "UPKEEP":
                        continue
                    tail = shortest(route, end, start)
                    # A contextual revisit can reopen another Risk tab.
                    if tail is None:
                        tail = shortest(route, end, predicate=lambda state: state[:2] == start[:2])
                    if tail is None:
                        continue
                    continuous = continuous_tail(route, end, edge, self.nodes,
                                                 lambda state: state[:2] == start[:2])
                    if continuous:
                        tail = continuous
                    chain = [edge, *tail]
                    mark = (entry["id"], start[1], campaign)
                    risk.append((mark, chain))
        risk_shortest = {}
        for mark, chain in sorted(risk, key=lambda case: chain_order(case[1])):
            risk_shortest.setdefault(mark, chain)
        for (_, reference, _), chain in risk_shortest.items():
            a = self.nodes[chain[0]["source"]]
            repro = witness_chain(chain)
            self.finding("risk-upkeep-loop", "error" if repro else "warning",
                         f'Risk and Service & Patrols refer back to each other for holding {reference}.',
                         status="observed" if repro else "projected", edges=chain,
                         witnesses=[repro] if repro else [], subject=a["subject"])
        risk_sources = [edge for edge in self.edges if self.nodes[edge["source"]]["page"] == "RISK"]
        comparable_offers = {}
        for edge in self.edges:
            a, b = (self.nodes[edge[k]] for k in ("source", "target"))
            if a["page"] == "UPKEEP" and b["page"] == "CONFIRM" and (
                    edge["selection"] or {}).get("action") == "ACT_GUARD":
                comparable_offers.setdefault((edge["input"], a["ref"],
                                               serial(campaign_position(edge["campaign_before"]))), edge)
        checked_risk = {}
        for e in risk_sources:
            source = self.nodes[e["source"]]
            if e["button"] != "a" or source.get("paint") != LIST_PAINT or source.get("details"):
                continue
            campaign = serial(campaign_position(e["campaign_before"]))
            offer = comparable_offers.get((e["input"], source["ref"], campaign))
            visit = self.choice_visit(e)
            table = self.expanded_visits.get(visit)
            if offer and table and e["campaign_before"] is not None:
                checked_risk.setdefault((visit, campaign), (e, offer, table))
        lacking_patrol = []
        for e, offer, table in checked_risk.values():
            holding = self.nodes[e["source"]]["ref"]
            if not any(row["command"] == "REVIEW" and row.get("action") == "ACT_GUARD" and
                       row.get("arg") == holding for row in table):
                lacking_patrol.append((e, offer))
        if self.build == "candidate":
            for e, offer in lacking_patrol:
                self.finding("patrol-quote", "error", "Risk lacks a hire quote offered in the same campaign state.",
                             edges=[e, offer], status="observed")
        self.cases = {
            "risk-upkeep-loop": dict(status="found" if risk else "not-observed", checked=len(risk_sources),
                                     edges=[e["id"] for chain in risk_shortest.values() for e in chain]),
            "patrol-quote": dict(status="observed" if patrol else "not-observed", checked=len(risk_sources),
                                 subjects=sorted({self.nodes[e["source"]]["subject"] for e in patrol}),
                                 comparable_lists_checked=len(checked_risk),
                                 comparable_views_without_quote=len(lacking_patrol),
                                 edges=[e["id"] for e in sorted(patrol, key=route_order)]),
        }

    def check_inverse_links(self, entry, graph):
        pairs = defaultdict(list)
        intra = defaultdict(list)
        for source, rows in graph.items():
            for target, edge in rows:
                if edge["kind"] in IN_PAGE:
                    intra[source].append((target, edge))
                elif source[0] != target[0]:
                    pairs[(source[:2], target[:2])].append((source, target, edge))
        completed = set()
        for (a, b), rows in pairs.items():
            if (b, a) not in pairs or (b, a) in completed:
                continue
            completed.add((a, b))
            pair_graph = defaultdict(list, intra)
            for source, target, edge in (*rows, *pairs[(b, a)]):
                pair_graph[source] = [*pair_graph[source], (target, edge)]
            candidates = []
            for source, target, edge in (*rows, *pairs[(b, a)]):
                # Inverse action can return to a remembered tab. A literal
                # round trip to the same subject is reportable independently
                # of exact screen or stack recurrence.
                def goal(state):
                    return state[:2] == source[:2]
                tail = continuous_tail(pair_graph, target, edge, self.nodes, goal)
                if not tail:
                    tail = shortest(pair_graph, target, predicate=goal)
                if tail:
                    candidates.append([edge, *tail])
            if candidates:
                chain = min(candidates, key=chain_order)
                repro = witness_chain(chain)
                self.inverse_links.append(dict(input=entry["id"], checkpoint=entry["checkpoint"],
                                               subjects=[a, b], edges=[e["id"] for e in chain],
                                               status="observed" if repro else "projected",
                                               witness=repro))

    def report_cycle(self, entry, component, internal, examples):
        pages = sorted({state[0] for state in component})
        chain = examples[0]
        repro = witness_chain(chain)
        views = [self.nodes[e["source"]] for e in chain]
        local = same_domain_subject(views)
        page_pair = frozenset(state["page"] for state in views)
        intentional = INTENTIONAL_WORKFLOW.get(page_pair)
        code = "forward-cycle"
        status = "observed" if repro else "projected"
        severity = "info" if intentional or not local else "error" if repro else "warning"
        message = "Forward cycle through " + " → ".join([state["page"] for state in views] + [views[0]["page"]])
        self.finding(code, severity, message, edges=chain, status=status, group=entry["id"],
                     witnesses=[repro] if repro else [], disposition="workflow" if intentional else
                     "same-subject" if local else "cross-context", component_size=len(component),
                     rationale=intentional, joins=cycle_joins(chain, self.nodes) if not repro else [])
        raw_graph = defaultdict(list)
        exact_graph = defaultdict(list)
        for edge in internal:
            raw_graph[tuple(edge["source_signature"])].append(tuple(edge["target_signature"]))
            if all(self.nodes[edge[k]]["precision"] == "context" for k in ("source", "target")):
                exact_graph[edge["source"]].append(edge["target"])
        self.cycle_groups.append(dict(input=entry["id"], checkpoint=entry["checkpoint"], pages=pages,
                                      views=len(component), transitions=len(internal),
                                      same_signature_cycles=sum(len(c) > 1 for c in components(raw_graph)),
                                      same_context_cycles=sum(len(c) > 1 for c in components(exact_graph)),
                                      representative=[e["id"] for e in chain],
                                      disposition="workflow" if intentional else
                                      "same-subject" if local else "cross-context",
                                      notes="Exact context also requires consecutive witnessed routes."))

    def check_coverage(self, covered, exact_covered):
        counts = Counter(node["page"] for node in self.nodes.values() if node["coverage"] == "expanded")
        destinations = Counter(node["page"] for node in self.nodes.values())
        for row in self.inventory.values():
            page = row["page"]
            row.update(states=counts[page], witnessed_nodes=destinations[page],
                       coverage="expanded" if counts[page] else
                       "destination-observed" if destinations[page] else
                       "uncovered-conditional" if row["disposition"] == "conditional" else
                       "declared-boundary" if row["disposition"] != "menu" else "unexplained-gap")
            if row["coverage"] == "unexplained-gap":
                self.finding("unexplained-gap", "warning", f"{page} lacks native evidence in these journals.",
                             status="uncovered", page=page)
        bound = defaultdict(set)
        for row in self.boundaries:
            if row.get("selection") and row.get("source_context"):
                visit = self.choice_visit(row)
                if visit in self.expanded_visits and matches_row(row["selection"], self.expanded_visits[visit]):
                    bound[visit].add(row["selection"].get("index"))
        scripted = {entry["id"] for entry in self.inputs if entry["journey"]}
        gaps = defaultdict(list)
        for visit, options in self.expanded_visits.items():
            node = self.nodes[visit[0]]
            key = (node["input"], historical_signature(node))
            tested = exact_covered[visit] if node["precision"] == "context" else covered[key]
            for row in options:
                index = row.get("index")
                if index in tested:
                    self.choices["witnessed"] += 1
                    row["coverage"] = "witnessed"
                elif index in bound[visit]:
                    self.choices["boundary"] += 1
                    row["coverage"] = "declared-boundary"
                else:
                    if node["input"] in scripted:
                        reason = "This scripted journey checks its selected route."
                        row["coverage"] = "scripted-sample"
                    else:
                        reason = implicit_boundary(node, row, self.inventory)
                        row["coverage"] = "declared-boundary" if reason else "unexplained-gap"
                    self.choices[row["coverage"]] += 1
                    self.possible.append(dict(source=node["id"], checkpoint=node["checkpoint"],
                                              selection=row, coverage=row["coverage"], reason=reason,
                                              witnessed=False))
                    if not reason:
                        gaps[(node["checkpoint"], node["page"], str(row["command"]))].append((node, row))
        for (checkpoint, page, command), missing in gaps.items():
            node, choice = min(missing, key=lambda pair: len(pair[0]["route"]))
            self.finding("unexplained-gap", "warning",
                         f"{checkpoint} {page} exposed {len(missing)} {command} choice(s) without an observed transition.",
                         nodes=[node["id"]], count=len(missing), selection=choice, status="uncovered",
                         witnesses=[dict(checkpoint=checkpoint, route=node["route"], edges=[])])
        broad = {i["id"] for i in self.inputs if i["states"] and not i["journey"] and not i["pending"]}
        unexpanded = {}
        for edge in sorted(self.edges, key=route_order):
            node = self.nodes[edge["target"]]
            target_key = (edge["input"], tuple(edge["target_signature"]))
            if (edge["kind"] in FORWARD and edge["input"] in broad and
                    edge["disposition"] not in {"already-queued", "equivalent-representative", "focus-within-state",
                                                "unchanged", "map-movement-boundary", "live-boundary"} and
                    target_key not in self.expanded_signatures and
                    self.inventory.get(node["page"], {}).get("disposition") == "menu"):
                unexpanded.setdefault((edge["input"], node["page"]), edge)
        for (_, page), edge in unexpanded.items():
            self.finding("unexplained-gap", "warning",
                         f"A completed queue observed {page} without expanding it or declaring a boundary.",
                         edges=[edge], status="uncovered")
        for node in sorted(self.nodes.values(), key=lambda n: (n["input"], n["page"])):
            if node["page"] not in self.inventory:
                self.finding("unknown-page", "error", f'Unknown observed page {node["page"]}.',
                             nodes=[node["id"]])
        self.coverage = dict(inventory_pages=len(self.inventory), expanded_pages=len(counts),
                             adjacent_controller_states=len(self.controllers),
                             adjacent_controller_transitions=len(self.controller_transitions),
                             pages_by_status=dict(sorted(Counter(row["coverage"] for row in
                                                    self.inventory.values()).items())),
                             choices=dict(sorted(self.choices.items())),
                             contract_checks=dict(sorted(self.quality.items())),
                             edge_types=dict(sorted(Counter(e["kind"] for e in self.edges).items())),
                             native_stop_reasons=dict(sorted(Counter(
                                 e["disposition"] for e in self.edges if e["disposition"]).items())),
                             seeded_inputs=len(self.inputs), projected_sccs=len(self.cycle_groups),
                             inverse_links=len(self.inverse_links),
                             declared_choice_boundaries=len(self.boundaries),
                             undeclared_endpoint_gaps=len(unexpanded),
                             limits=[
                                 "Coverage is bounded by checkpoint, seed, guards and projected exploration keys.",
                                 "Historical reports omit most Back, focus, definitions, destructive actions, and caller state.",
                                 "Models list observed endpoints and declared boundaries. A possible sequence requires native replay.",
                                 "Source references are a lexical cross-index, including conditional legacy code.",
                             ])

    def export(self):
        return dict(schema=SCHEMA, build=self.build, inputs=self.inputs,
                    inventory=list(self.inventory.values()), nodes=list(self.nodes.values()),
                    source_provenance=self.source_provenance,
                    controller_declarations=self.controllers,
                    controller_transitions=self.controller_transitions,
                    action_codes=self.action_codes,
                    choice_icons=self.choice_icons,
                    edges=self.edges, boundaries=self.boundaries, possible=self.possible, findings=self.findings,
                    checks=[dict(id=k, description=v, **self.cases.get(k, {})) for k, v in CHECKS.items()],
                    coverage=self.coverage, cycles=self.cycle_groups, inverse_links=self.inverse_links)


def campaign_position(data):
    if isinstance(data, dict):
        return {k: v for k, v in data.items() if k in
                {"cash", "till", "house_cash", "pit_cash", "turn", "quarter", "where",
                 "home", "travelling", "active", "seed", "receipts", "expenses", "extracted",
                 "crafted", "borrowed", "ending", "route", "round", "inventory"}}
    return data


def protected_frame(frame):
    if not isinstance(frame, dict):
        return False
    return normalize(str(frame.get("page", ""))) in {"CONFIRM", "LINK", "RIDE", "MANUAL"} or bool(frame.get("mark"))


def restores_frame(node, frame):
    if normalize(str(frame.get("page", ""))) != node["page"] or frame.get("ref") != node.get("ref"):
        return False
    if node["page"] == "CONFIRM":
        return all(frame.get(k) == node.get(k) for k in ("code", "arg", "mark"))
    return frame.get("mark", 0) == node.get("mark", 0)


def rail_anchor_cancel(edge, target):
    probe = edge.get("return_probe") or {}
    actual = probe.get("observed") or {}
    return (probe.get("matched") is False and (edge.get("selection") or {}).get("command") == "OP_PLAN" and
            target["page"] == actual.get("page") == "WORLD" and isinstance(target.get("anchor"), int) and
            target["anchor"] < 255 and actual.get("anchor") == 255 and
            target.get("region_focus") == actual.get("map_focus") and target.get("lens") == actual.get("lens") and
            isinstance(target.get("depth"), int) and target["depth"] == probe.get("observed_depth"))


def duplicate_disposition(nodes, edges):
    a = nodes[next(iter(edges))["source"]]
    if a["page"] == "TITLES" and all(e["selection"].get("command") == "OP_STREET" and
                                    nodes[e["target"]]["page"] == "RIDE" for e in edges):
        return ("shared-remote-quote",
                "Distinct ward references converge on the same unsigned trip to Saint Orra.")
    if a["page"] == "SHEET" and a.get("ref") == 36 and a.get("tab") == 2:
        return ("repeated-hazard-subject",
                "Several hazards name the same highest-risk holding. Their measurements remain distinct.")
    return None, None


def implicit_boundary(node, row, inv):
    if node["precision"] == "context":
        return None
    command = str(row["command"])
    if node.get("paint") == 2 or normalize(command) in READERS:
        return "Historical graph excludes reader selections. Use the reader and form witnesses."
    if command in COMMIT_OPS | TOGGLES | {"OP_BACK", "OP_TUTOR", "OP_CODEX", "OP_HERE", "OP_DESK", "OP_ADVANCE", "OP_LEAVE"}:
        return "Historical sweep excludes this control or campaign boundary."
    if command in {"REVIEW", "ACTION"} or str(row.get("action", "")).startswith("ACT_"):
        return "Historical sweep omits application of most campaign orders."
    if normalize(command) in inv and inv[normalize(command)]["disposition"] in {"terminal", "campaign", "commit", "setup", "opening"}:
        return "Requires the destination's progression or commit fixture."
    return None


def page_subject(node):
    page = node["page"]
    ref = node.get("ref")
    if page == "WORLD":
        ref = (node.get("region_focus"), node.get("lens"), node.get("anchor"))
    elif page == "TOWN":
        ref = (node.get("city"), node.get("lens"))
    elif page == "CONFIRM":
        ref = (node.get("code"), node.get("arg"))
    elif page == "GOOD":
        ref = (ref, node.get("mark"))
    return page, ref


def view(node):
    return (*page_subject(node), node.get("tab"), node.get("leaf"), node.get("paint"),
            node.get("details", node.get("details_class")))


def route_order(edge):
    return len(edge["route"]), tuple(edge["route"]), edge["id"]


def chain_order(chain):
    trace = witness_chain(chain)
    return not bool(trace), len(chain), len(trace["route"]) if trace else len(chain[0]["route"]), route_order(chain[0])


def witness_chain(chain):
    if not chain:
        return None
    for a, b in zip(chain, chain[1:]):
        if a["input"] != b["input"] or b["route"][:len(a["route"])] != a["route"]:
            return None
        if len(b["route"]) <= len(a["route"]):
            return None
        # Literal route prefixes can contain intervening focus movements.
        # Another selection, tab change, Back or detour is a different route.
        intervening = b["route"][len(a["route"]):-1]
        if any(step.lower() not in {"up", "down", "left", "right"} for step in intervening):
            return None
    return dict(checkpoint=chain[0]["checkpoint"], route=chain[-1]["route"],
                edges=[e["id"] for e in chain],
                precision=chain[-1]["route_precision"])


def cycle_joins(chain, nodes):
    """Explain why a projection can join distinct captured bookmarks."""
    joins = []
    for arriving, departing in zip(chain, chain[1:] + chain[:1]):
        a, b = nodes[arriving["target"]], nodes[departing["source"]]
        old, new = a.get("history"), b.get("history")
        if old is None or new is None:
            proof = "bookmark-context-unrecorded"
        elif old != new:
            proof = "different-bookmark-contexts"
        else:
            proof = "same-captured-bookmark-context"
        joins.append(dict(arriving=arriving["id"], departing=departing["id"], page=a["page"],
                          context=proof))
    return joins


def matches(node, expected):
    return all(node.get(k) == v for k, v in expected.items())


def expected_destination(edge, a, b, inv):
    if edge["button"] != "a":
        return None
    selection = edge["selection"]
    if selection is None or edge["source_kind"] == "map-selection":
        if a["page"] == "WORLD" and a.get("anchor") == 255:
            return {"page": "REGION", "ref": a["region_focus"]}
        if a["page"] == "TOWN":
            city = a.get("city")
            if city not in (58, 84, None):
                return {"page": "OVERVIEW", "ref": city}
            position = edge["campaign_before"]
            if city is not None and isinstance(position, dict):
                # CITY is the first non-pit station in the linked campaign.
                visiting = position.get("where") == CITY and not position.get("travelling")
                if visiting:
                    return {"page": "WELL" if city == 58 else "STATION", "ref": 0}
                return {"page": "OVERVIEW", "ref": city}
        return None
    command = str(selection.get("command", ""))
    arg = selection.get("arg")
    page = normalize(command)
    if a.get("paint") == LIBRARY_PAINT and a["page"] == "CODEX":
        return {"page": "CODEX", "ref": arg}
    if edge["source_kind"] == "no-selection":
        return None
    if b["page"] == "LESSON":
        # A guided interruption has its own pending return route.
        return None
    if command == "OP_READ":
        return dict(page=a["page"], ref=a.get("ref"), tab=a.get("tab"), paint=2)
    if command == "OP_LOCATE":
        return dict(page="TOWN", city=arg)
    if command == "OP_PLAN":
        return dict(page="WORLD", anchor=arg)
    if command == "OP_TRACE":
        return dict(page="TRACE", ref=arg, lens=1)
    if command in {"OP_STATION", "OP_ATLAS"}:
        return {"page": "WORLD"}
    if command == "OP_DESK":
        return {"page": "DESK"}
    position = edge["campaign_before"]
    if command in {"OP_TOWN", "OP_STREET", "OP_SAFE"} and isinstance(position, dict) and "where" in position:
        if position["where"] != CITY:
            return {"page": "RIDE"}
        if command == "OP_STREET":
            return dict(page="WARD", ref=arg)
        return {"page": "TOWN" if command == "OP_TOWN" else "FINANCE"}
    if command == "REVIEW":
        expected = {"page": "CONFIRM", "ref": arg}
        act = selection.get("action")
        if isinstance(act, int):
            expected["code"] = act
        opcode = selection.get("opcode")
        if isinstance(opcode, int) and opcode >= 192:
            expected["code"] = opcode - 192
        return expected
    if command in EXCHANGE or selection.get("action") in EXCHANGE:
        return {"page": "GOOD", "ref": a["ref"]} if a["page"] == "GOOD" else None
    if page == "PRIMER" or command == "OP_CODEX":
        return {"page": "MANUAL" if page == "PRIMER" else "CODEX"}
    if page not in inv:
        return None
    if a["page"] == "OVERVIEW" and a.get("ref") == 84 and page == "SCIENCE":
        return {"page": "STATION", "tab": 1}
    if page == "SUPPLY" and isinstance(arg, int) and 128 <= arg < 131:
        # HOURS_BID_REF addresses the Standing bid tab of the same pit.
        return {"page": "SUPPLY", "ref": arg & 127, "tab": 1}
    if a["page"] == "MOUNT" and page == "APPEAL" and arg == 255:
        return {"page": "APPEAL", "ref": 255, "tab": 1}
    if page in {"CASES", "TREASURY"} and a["page"] == "WELL" and arg in (1, 2, 3):
        return {"page": page, "ref": 0, "tab": arg - 1}
    if page in {"CASES", "TREASURY"} and a["page"] in {"CASES", "TREASURY"}:
        return {"page": page, "ref": 0, "tab": a["tab"]}
    if page in {"WORLD", "TOWN"}:
        # Map subjects live in their reticle and lens, separate from ref.
        return {"page": page}
    expected = {"page": page}
    if arg is not None:
        expected["ref"] = arg
    return expected


def components(graph):
    """Yield strongly connected components using iterative Kosaraju."""
    incoming = defaultdict(list)
    for a, children in graph.items():
        for b in children:
            incoming[b].append(a)
    discovered = set()
    order = []
    for node in graph:
        if node in discovered:
            continue
        discovered.add(node)
        stack = [(node, iter(graph.get(node, ())))]
        while stack:
            here, children = stack[-1]
            there = next(children, None)
            if there is None:
                order.append(here)
                stack.pop()
            elif there not in discovered:
                discovered.add(there)
                stack.append((there, iter(graph.get(there, ()))))
    visited = set()
    for node in reversed(order):
        if node in visited:
            continue
        stack = [node]
        component = set(stack)
        visited.add(node)
        while stack:
            for there in incoming[stack.pop()]:
                if there not in visited:
                    visited.add(there)
                    component.add(there)
                    stack.append(there)
        yield component


def shortest(graph, start, goal=None, *, permitted=None, predicate=None):
    if predicate is None:
        def predicate(node):
            return node == goal
    queue = deque([start])
    previous = {start: None}
    while queue:
        node = queue.popleft()
        if predicate(node):
            trail = []
            while previous[node]:
                node, edge = previous[node]
                trail.append(edge)
            return list(reversed(trail))
        for target, step in graph.get(node, ()):
            if target not in previous and (permitted is None or target in permitted):
                previous[target] = (node, step)
                queue.append(target)
    return None


def same_domain_subject(nodes):
    instances = [entity(n) for n in nodes]
    known = {instance for instance in instances if instance[0] is not None}
    return len(known) == 1 and all(domain is not None for domain, _ in instances)


def continuous_tail(graph, start, first, nodes, goal):
    """Find the shortest captured completion of a previously played edge."""
    queue = deque([(start, first, [])])
    seen = {first["id"]}
    while queue:
        node, previous, chain = queue.popleft()
        if goal(node):
            return chain
        for target, edge in graph.get(node, ()):
            if edge["id"] in seen or not witness_chain((previous, edge)):
                continue
            # A literal route establishes context even when one of the
            # intermediate inputs only moves row focus.
            if nodes[previous["target"]]["page"] != nodes[edge["source"]]["page"]:
                continue
            seen.add(edge["id"])
            queue.append((target, edge, [*chain, edge]))
    return None


def cycles(graph, component, choices, internal, nodes):
    # The graph is finite and this BFS returns the shortest projected
    # completion from each distinct target to its source.
    completions = {}
    all_chains = []
    for edge in internal:
        a, b = (view(nodes[edge[k]]) for k in ("source", "target"))
        observed = continuous_tail(graph, b, edge, nodes, lambda state: state == a)
        if observed and any(e["kind"] not in IN_PAGE for e in (edge, *observed)):
            all_chains.append([edge, *observed])
    for edge in choices:
        a, b = (view(nodes[edge[k]]) for k in ("source", "target"))
        pair = (b, a)
        if pair not in completions:
            completions[pair] = shortest(graph, b, a, permitted=component)
        tail = completions[pair]
        if tail is not None:
            all_chains.append([edge, *tail])
    return sorted(all_chains, key=chain_order)[:WITNESS_LIMIT]


def compare(signed, candidate):
    def inputs(model):
        journals = defaultdict(set)
        for entry in model["inputs"]:
            journals[entry["checkpoint"]].add(entry["journal_sha256"])
        return journals
    def transitions(model):
        nodes = {n["id"]: n for n in model["nodes"]}
        seen = {}
        for e in model["edges"]:
            if e["checkpoint"] not in comparable:
                continue
            x, y = (nodes[e[k]] for k in ("source", "target"))
            selected = e["selection"] or {}
            # Comparison identity ignores focus and stack because only the
            # newer run may record them. Raw evidence keeps both.
            key = (e["checkpoint"], e["kind"], page_subject(x), x.get("tab"),
                   x.get("leaf"), e["button"], selected.get("command"), selected.get("arg"),
                   str(selected.get("action")), page_subject(y), y.get("tab"), y.get("leaf"))
            if key not in seen or route_order(e) < route_order(seen[key]):
                seen[key] = e
        return seen
    a, b = inputs(signed), inputs(candidate)
    comparable = {k: next(iter(a[k])) for k in sorted(a.keys() & b.keys())
                  if len(a[k]) == 1 and None not in a[k] and a[k] == b[k]}
    left, right = map(transitions, (signed, candidate))
    shared = left.keys() & right.keys()
    lost, gained = left.keys() - right.keys(), right.keys() - left.keys()
    def edge_counts(keys, graph):
        counts = Counter(k[1] for k in keys)
        return {kind: dict(count=n, example=min((graph[k] for k in keys if k[1] == kind),
                                                key=route_order)["id"])
                for kind, n in sorted(counts.items())}
    reports = {}
    for build in (signed, candidate):
        if build["build"] in reports:
            raise ValueError("The signed and candidate models need distinct build labels.")
        counts = Counter((row["code"], row["status"], row["severity"]) for row in build["findings"])
        reports[build["build"]] = {
            "rom_sha256": sorted({i["rom_sha256"] for i in build["inputs"]}),
            "checkpoints": sorted(inputs(build)), "coverage": build["coverage"],
            "inputs": [{**{k: entry.get(k) for k in
                           ("checkpoint", "journey", "precision", "journal_sha256", "report_sha256",
                            "pending", "states", "edges")},
                        "path": report_locator(entry["path"]) if entry.get("path") else None}
                       for entry in build["inputs"]],
            "findings": [dict(code=c, status=s, severity=l, count=n) for (c, s, l), n in sorted(counts.items())],
            "cases": {check["id"]: check for check in build["checks"] if "status" in check},
            "pages_without_evidence": sorted(i["page"] for i in build["inventory"] if not i["witnessed_nodes"]),
        }
    return dict(schema="undertaking.menu-comparison/v1", same_journals=comparable, builds=reports,
                unmatched_journals={k: dict(signed=sorted(a.get(k, ()), key=str),
                                            candidate=sorted(b.get(k, ()), key=str))
                                    for k in sorted(a.keys() | b.keys()) if k not in comparable},
                transition_observations=dict(shared=edge_counts(shared, left),
                                             signed_only=edge_counts(lost, left),
                                             candidate_only=edge_counts(gained, right)),
                limits=[f"{len(a.keys() | b.keys()) - len(comparable)} checkpoint names lack a hash match.",
                        "Issue counts depend on evidence precision and do not alone measure regression.",
                        "A missing edge or issue has evidential value only in an equivalent tested context."])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    model = commands.add_parser("build", help="Compile one ROM's reports and test the contracts")
    model.add_argument("--build", required=True)
    model.add_argument("--source-root", type=Path, default=ROOT)
    model.add_argument("--output", type=Path, required=True)
    model.add_argument("--rom-sha256", help="Require the exact ROM used by all input reports")
    model.add_argument("--strict-coverage", action="store_true", help="Treat unexplained gaps and possible loops as failures")
    model.add_argument("reports", type=Path, nargs="+")
    source = commands.add_parser("inventory", help="Export the source-side menu and alias catalogue")
    source.add_argument("--source-root", type=Path, default=ROOT)
    source.add_argument("--output", type=Path, required=True)
    diff = commands.add_parser("compare", help="Compare two exported models")
    diff.add_argument("--signed", type=Path, required=True)
    diff.add_argument("--candidate", type=Path, required=True)
    diff.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "inventory":
            pages = inventory(args.source_root)
            controllers = controller_declarations(args.source_root)
            data = dict(schema="undertaking.menu-inventory/v1", inventory=pages,
                        controller_declarations=controllers,
                        controller_transitions=controller_transitions(args.source_root),
                        action_codes=action_codes(args.source_root),
                        choice_icons=menu_choice_icons(args.source_root),
                        source_provenance=source_provenance(args.source_root, pages, controllers))
            write_json(args.output, data)
            return 0
        if args.command == "compare":
            left, right = (json.loads(path.read_text()) for path in (args.signed, args.candidate))
            if any(model.get("schema") != SCHEMA for model in (left, right)):
                raise ValueError("Compare needs two Undertaking menu model v1 files.")
            write_json(args.output, compare(left, right))
            return 0
        result = Model(args.build, args.source_root)
        roms = set()
        for report in args.reports:
            payload = report.read_bytes()
            raw = json.loads(payload)
            if not isinstance(raw.get("states"), list) or not isinstance(raw.get("edges"), list):
                raise ValueError(f"{report} is not a native sweep report.")
            roms.add(raw.get("rom_sha256"))
            result.consume(report, raw)
            result.inputs[-1]["report_sha256"] = sha256(payload).hexdigest()
        if len(roms) != 1 or not re.fullmatch(r"[0-9a-f]{64}", next(iter(roms)) or ""):
            raise ValueError("One ROM with a valid SHA-256 is required per model.")
        if args.rom_sha256 and roms != {args.rom_sha256}:
            raise ValueError("Input ROM hashes do not match the requested SHA-256.")
        result.check()
        write_json(args.output, result.export(), compact=True)
        verdict = Counter(f["severity"] for f in result.findings)
        print(f"{args.build}: {len(result.nodes)} nodes, {len(result.edges)} edges, "
              f"{len(result.findings)} findings {dict(sorted(verdict.items()))}")
        return int(bool(verdict["error"] or args.strict_coverage and verdict["warning"]))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(f"menu checker: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
