
"""Recheck each assertion and artifact before accepting saved goal reports.

This module needs only the standard library. It is used by both the suite
collector and the independent transition proof.
"""

from hashlib import sha256
import json
from pathlib import Path

import itinerary
import ledger


ROOT = Path(__file__).resolve().parents[3]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def local(folder, name):
    path = (folder / name).resolve()
    require(path.is_relative_to(folder.resolve()), f"{name} lies outside its report folder")
    return path


def read(path):
    return json.loads(path.read_bytes())


def check_assertions(tag, step):
    require(step["passed"] is True and step["assertions"], f"{tag} has no successful outcome")
    for row in step["assertions"]:
        label = row["assertion"]
        require(label.strip() and row["passed"] is True, f"{tag} failed {label}")
        # JSON values can contain nested flags as well as integer counts. A
        # boolean true must not stand in for one unit delivered, or vice versa.
        require(json.dumps(row["expected"], sort_keys=True) == json.dumps(row["seen"], sort_keys=True),
                f"{tag} result disagrees with {label}")


def check_capture(folder, image, tag):
    path = local(folder, image["path"])
    require(path.read_bytes()[:24] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\xa0\x00\x00\x00\x90",
            f"{tag} expected native 160x144 LCD")
    require(digest(path) == image["sha256"], f"{tag} LCD checksum")


def check_steps(name, detail, expected, folder):
    pad = detail["pad"]
    steps = detail["steps"]
    require([s["id"] for s in steps] == [row.milestone for row in expected],
            f"{name} required milestones changed")
    next_index = 0
    for step, row in zip(steps, expected):
        tag = name + "/" + row.milestone
        check_assertions(tag, step)
        first, end = step["first_input"], step["next_input"]
        require(first == next_index and first < end <= len(pad), f"{tag} invalid input span")
        require(all(e["step"] == row.milestone for e in pad[first:end]), f"{tag} inputs out of order")
        require(0 < step["inputs_used"] <= step["input_limit"] == row.maximum, f"{tag} input limit")
        check_capture(folder, step["lcd"], tag)
        if "pause_after_input" in step:
            pause = step["pause_after_input"]
            require(first <= pause["index"] < end and pause["frames"] > 0 and pause["cue"].strip(),
                    f"{tag} invalid wait instruction")
        if "witness" in step:
            shot = step["witness"]
            require(first <= shot["pad_index"] <= end and shot["caption"].strip()
                    and shot["session"] in {e["session"] for e in pad[first:end]}, f"{tag} misplaced decision")
            check_capture(folder, shot, tag)
        next_index = end
    require(next_index == len(pad), f"{name} unclaimed controller events")


def check_painted_action(name, edge):
    """A scrolled-off list entry is not an available controller action."""
    selected = edge.get("selection")
    source = edge["source_context"]
    if not selected or source.get("paint") not in (1, 5):
        return
    label = f"{name}/{edge['milestone']} action outside the visible menu"
    proof = edge.get("painted_choice")
    require(proof is not None and all(proof[key] == source[key] for key in ("paint", "cursor", "offset", "focus")),
            label)
    require(bool(selected["label"].strip()) and proof["cursor"] == selected["index"]
            and source["choice_row"] == selected["row"] and proof["top"] <= proof["focus"] < 17, label)
    if proof["paint"] == 1:
        offset = proof["cursor"] - proof["offset"]
        require(0 <= offset < proof["visible"] and proof["focus"] == proof["top"] + 2 * offset, label)


def check_sessions(name, detail, folder, expected):
    starts = detail["sessions"]
    files = detail["controller_reports"]
    # There are two distinct kinds of second boot. A control experiment
    # replays the original journal. A REBOOT in an itinerary uses the save
    # written by the player during that journey.
    control = name == "logistics-and-rail-fares"
    reboots = sum(row.path.count("REBOOT") for row in expected)
    require(len(starts) == len(files) == 1 + reboots + int(control), f"{name} wrong number of boots")
    battery = detail["checkpoint_sha256"]
    input_groups = {row.milestone: [] for row in expected}
    for i, (start, path) in enumerate(zip(starts, files), 1):
        record = read(local(folder, path))
        require(start["number"] == record["session"] == i and record["objective"] == name
                and record["journey"] == f"{name}/session-{i}", f"{name} wrong controller session")
        require(start["battery_sha256"] == record["journal_sha256"] == battery,
                f"{name} session {i} started with the wrong save")
        require(all(record[key] == detail[key] for key in ("rom_sha256", "symbols_sha256")),
                f"{name} session {i} on a different cartridge")
        require(record["edges"] and not record["pending"] and not record["faults"],
                f"{name} invalid native session {i}")
        ledger.check_session(record)
        for edge in record["edges"]:
            check_painted_action(name, edge)
            input_groups[edge["milestone"]].append(edge)
        if i < len(files) and not control:
            saved = local(folder, start["saved_battery"])
            battery = digest(saved)
            require(battery == start["saved_sha256"], f"{name} damaged battery save")
        else:
            require("saved_battery" not in start, f"{name} unexpected recovery file")
    for step, row in zip(detail["steps"], expected):
        edges = input_groups[step["id"]]
        observed = [edge["button"] for edge in edges]
        require(len(observed) == step["inputs_used"], f"{name}/{step['id']} incorrect input count")
        ledger.check_step(step, edges[-1], first_edge=edges[0])
        itinerary.check_step(name, row, step, observed)


def check_repayments(folder):
    """Bind each independent note trial to one battery, pad session and set of LCD captures."""
    summary = read(folder / "report.json")
    runs = summary["runs"]
    require(summary["passed"] and set(runs) == {
        "simultaneous-wait", "staggered-wait", "work-and-repeat-loss", "four-family-wait",
    }, "Missing family note trial")
    for name, run in runs.items():
        require(run["passed"] and run["report"] == f"{name}/report.json", f"{name} missing result")
        path = local(folder, run["report"])
        require(digest(path) == run["report_sha256"], f"{name} altered report")
        detail = read(path)
        require(detail["passed"] and detail["journey"] == name and detail["checkpoint_unchanged"]
                and len(detail["sessions"]) == 1, f"{name} failed session")
        require(digest(local(ROOT, detail["checkpoint"])) == detail["checkpoint_sha256"]
                == run["checkpoint_sha256"] == detail["sessions"][0]["battery_sha256"], f"{name} wrong start")
        require(detail["controller_reports"] == ["controller-session-1.json"], f"{name} missing pad")
        controller = local(path.parent, detail["controller_reports"][0])
        require(digest(controller) == run["controller_sha256"], f"{name} altered pad")
        record = read(controller)
        require(record["objective"] == name and not record["pending"] and not record["faults"]
                and record["journal_sha256"] == run["checkpoint_sha256"]
                and all(detail[k] == summary[k] == record[k] for k in ("rom_sha256", "symbols_sha256")),
                f"{name} wrong cartridge or input")
        ledger.check_session(record)
        edges = record["edges"]
        require(edges and [e["button"] for e in edges] == [p["button"] for p in detail["pad"]],
                f"{name} incomplete input sequence")
        first = 0
        for step in detail["steps"]:
            end = step["next_input"]
            tag = f"{name}/{step['id']}"
            require(first == step["first_input"] and first < end <= len(edges), tag)
            require(all(e["milestone"] == step["id"] for e in edges[first:end]), f"{tag} misplaced input")
            check_assertions(tag, step)
            ledger.check_step(step, edges[end - 1], first_edge=edges[first])
            check_capture(path.parent, step["lcd"], tag)
            if "witness" in step:
                check_capture(path.parent, step["witness"], tag)
            first = end
        require(first == len(edges) and run["orders"] == detail["orders"], f"{name} unverified orders")
        for order in run["orders"]:
            receipts = 0
            for note in order["family_payments"]:
                require(note["returned"] - note["principal"] == note["profit"]
                        and order["from_shift"] < note["shift"] <= order["to_shift"], f"{name} payment")
                receipts += note["returned"]
            require(receipts == order["family_receipts"] and
                    receipts + order["other_receipts"] - order["house_expenses"] == order["house_cash_change"],
                    f"{name} cash reconciliation")


def check_report(folder, run, name, contract):
    entry = run["journeys"][name]
    path = local(folder, entry["report"])
    detail = read(path)
    require(entry["passed"] is True and detail["passed"] is True and "failure" not in detail,
            f"{name} unsuccessful goal")
    require(detail["journey"] == name and detail["goal"].strip() and detail["actor"].strip()
            and detail["initial_conditions"].strip(), f"{name} missing scenario")
    require(all(detail[key] == run[key] for key in ("rom_sha256", "symbols_sha256", "itineraries_sha256")),
            f"{name} signature differs from its summary")
    require(len(detail["steps"]) == entry["steps"] > 0 and len(detail["pad"]) == entry["pad_events"] > 0,
            f"{name} incomplete report")
    if detail["checkpoint"] is None:
        require("DEED" in contract[0].authorizations and detail["checkpoint_sha256"] is None, f"{name} blank deed")
    else:
        require(detail["checkpoint_unchanged"] is True and
                digest(local(ROOT, detail["checkpoint"])) == detail["checkpoint_sha256"],
                f"{name} starting journal changed")
    check_steps(name, detail, contract, path.parent)
    check_sessions(name, detail, path.parent, contract)


def check_rejections(folder, run):
    wanted = {"wrong-choice": "Exactly one printed choice", "wrong-goal": "Impossible House balance"}
    require(run["negative_fixtures"].keys() == wanted.keys(), "Missing native rejection test")
    for name, label in wanted.items():
        result = run["negative_fixtures"][name]
        path = local(folder, result["report"])
        detail = read(path)
        failure = detail["failure"]
        last = detail["steps"][-1]
        require(result["passed"] is True and detail["passed"] is False and detail["journey"] == name
                and failure["assertion"] == detail["expected_failure"] == label
                and failure["step"] == last["id"] == "reject-the-incorrect-step"
                and last["first_input"] == last["next_input"] == len(detail["pad"])
                and len(detail["steps"]) == 2 and detail["steps"][0]["passed"] is True
                and detail["checkpoint_unchanged"] is True
                and digest(local(ROOT, detail["checkpoint"])) == detail["checkpoint_sha256"]
                and all(detail[key] == run[key] for key in ("rom_sha256", "symbols_sha256")),
                f"{name} did not reject exactly the expected mistake")
        check_capture(path.parent, failure["lcd"], name)


def inspect(folder, *, negative_tests=True):
    run = read(folder / "summary.json")
    require(run["passed"] is True, "Unsuccessful journey summary")
    contracts = itinerary.read()
    require(run["itineraries_sha256"] == digest(itinerary.TABLE), "Re-run after an itinerary change")
    require(run["journeys"].keys() == contracts.keys(), "Player objective set changed")
    for name, contract in contracts.items():
        check_report(folder, run, name, contract)
    if negative_tests or run["negative_fixtures"]:
        check_rejections(folder, run)
    return run
