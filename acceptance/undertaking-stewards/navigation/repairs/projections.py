#!/usr/bin/env python3
"""Replay Build 002's projected Plans and Orders cycles from both observed starts."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
spec = spec_from_file_location("stewards_observer", HERE.parent / "observe/sweep.py")
observer = module_from_spec(spec)
spec.loader.exec_module(observer)
native = observer.native

PAGES = {"PLANS", "ORDERS"}
BUTTONS = {"a", "b", "start", "select", "up", "down", "left", "right"}
INPUT_IDENTITY = ("checkpoint", "rom_sha256", "symbols_sha256", "journal", "journal_sha256", "setup")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_cases(data):
    model = json.loads(data)
    require(model["schema"] == "undertaking.menu-lts/v1" and model["build"] == "candidate",
            "Expected a candidate menu model")
    findings = [finding for finding in model["findings"]
                if (finding["code"], finding["severity"], finding["status"]) ==
                ("forward-cycle", "warning", "projected")]
    require(len(findings) == 6 and len({f["id"] for f in findings}) == 6,
            "Expected six distinct projected forward-cycle warnings from Build 002")
    wanted = {edge for finding in findings for edge in finding["edges"]}
    edges = {edge["id"]: edge for edge in model["edges"] if edge["id"] in wanted}
    inputs = {entry["id"]: entry for entry in model["inputs"]}
    cases = []
    for finding in findings:
        pair = [edges[key] for key in finding["edges"]]
        require(len(pair) == 2, f"{finding['id']} does not contain two component edges")
        a, b = pair
        require(a["input"] == b["input"] and a["source_signature"] == b["target_signature"] and
                b["source_signature"] == a["target_signature"] and
                {e["source_signature"][0] for e in pair} == PAGES and
                a["source_signature"][1] == b["source_signature"][1],
                f"{finding['id']} does not describe a same-holding Plans and Orders pair")
        for edge, reverse in ((a, b), (b, a)):
            expected = dict(checkpoint=edge["checkpoint"], route=edge["route"],
                            precision=edge["route_precision"], edges=[edge["id"]])
            require(edge["witnessed"] and expected in finding["witnesses"] and edge["button"] == "a",
                    f"Missing matching press witness for {edge['id']}")
            cases.append((finding["id"], inputs[edge["input"]], edge, reverse["selection"]))
    return cases


def source_evidence(cases, evidence_root, identity):
    by_report = defaultdict(list)
    for _, entry, edge, _ in cases:
        require(all(entry[key] == identity[key] for key in identity),
                f"ROM or symbols differ from the model input for {edge['id']}")
        by_report[evidence_root / entry["path"]].append((entry, edge))

    evidence = {}
    for path, records in by_report.items():
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        report = json.loads(data)
        for entry, edge in records:
            require(digest == entry["report_sha256"] and
                    all(report[key] == entry[key] for key in INPUT_IDENTITY),
                    f"Source report identity mismatch for {path}")
            literal = edge["route_precision"] == "literal"
            require(edge["route"][:len(report["setup"])] == report["setup"],
                    f"Route disagrees with the report's checkpoint setup for {edge['id']}")
            matches = [raw for raw in report["edges"]
                       if raw["source"] == edge["source_signature"] and
                       raw["target"] == edge["target_signature"] and
                       raw["button"] == "a" and (raw.get("label") or "").strip() == edge["label"] and
                       (not literal or raw.get("route") == edge["route"])]
            require(len(matches) == 1, f"Expected one source transition for {edge['id']}")
            raw, = matches
            if literal:
                require(raw["selection"] == edge["selection"], f"Source selection differs for {edge['id']}")
            else:
                require(edge["route"][-1] == f"a ({raw['label']})" and
                        any(state["route"] == edge["route"][:-1] and
                            state["page"] == raw["source"][0] and state["ref"] == raw["source"][1]
                            for state in report["states"]),
                        f"Missing archive route for {edge['id']}")
            evidence[edge["id"]] = raw
    return evidence


class Route:
    def __init__(self, game, evidence):
        self.game = game
        self.inputs = evidence["inputs"] = []

    def tap(self, button):
        require(button in BUTTONS, f"Unsupported button {button!r}")
        self.inputs.append(dict(button=button, frame=self.game.p.frame_count))
        native.press(self.game, button)

    def focus(self, index):
        game = self.game
        opening = native.signature(game)
        while game.u("cursor") != index:
            cursor = game.u("cursor")
            self.tap("down" if cursor < index else "up")
            require(native.signature(game) == opening and abs(game.u("cursor") - index) < abs(cursor - index),
                    f"Cannot highlight row {index} from {game.dump()}")

    def step(self, token, *, press=True):
        game = self.game
        if token in BUTTONS:
            if press:
                self.tap(token)
            return
        if token == "start (Journal)":
            self.tap("start")
            require(game.page == "GUIDE", game.dump())
        elif token == "right (Journal Options)":
            self.tap("right")
            require(game.page == "GUIDE" and "Options" in native.read_state(game)["tab_labels"][game.u("tab")],
                    game.dump())
        elif token == "a (turn tutorial tips off)":
            index = game.find("OP_TUTOR", 0)
            require(index is not None, game.dump())
            self.focus(index)
            self.tap("a")
            require(not game.r("tutor"), game.dump())
        else:
            require(token.startswith("a (") and token.endswith(")"), f"Unsupported annotation {token!r}")
            label = token[3:-1].strip()
            choices = [i for i, option in enumerate(native.labels(game, game.lines())) if option[3].strip() == label]
            require(len(choices) == 1, f"Expected one {label!r} choice in {game.dump()}")
            self.focus(choices[0])
            if press:
                self.tap("a")


def bookmark(game):
    state = observer.context(game)
    require(not state["invalid"], game.dump())
    return dict(pointer=observer.pointer(state), depth=state["depth"], history=state["history"],
                choices=native.labels(game, game.lines()))


def replay(game, edge, reverse, raw, evidence):
    route = Route(game, evidence)
    for step in edge["route"][:-1]:
        route.step(step)
    route.step(edge["route"][-1], press=False)
    require(list(native.signature(game)) == edge["source_signature"], f"Unexpected caller {game.dump()}")
    picked = observer.selection(game)
    require(picked and all(picked[key] == val for key, val in edge["selection"].items()),
            f"Wrong selected row. Expected {edge['selection']}, observed {picked}")
    evidence["selected"] = picked
    caller = evidence["caller"] = bookmark(game)
    opening = evidence["campaign"] = observer.campaign(game)
    if edge["route_precision"] == "literal":
        require(observer.context(game) == raw["source_context"], "Caller differs from the recorded native bookmark")
        require(opening == raw["campaign_before"], "Campaign differs from the native witness")

    native.render(game, game.out / "caller.png")
    route.tap("a")
    require(list(native.signature(game)) == edge["target_signature"], f"Unexpected destination {game.dump()}")
    require(observer.campaign(game) == opening, "Forward choice changed the campaign")
    if edge["route_precision"] == "literal":
        require(observer.context(game) == raw["target_context"], "Arrival differs from the recorded native bookmark")
    evidence["arrival"] = bookmark(game)
    native.render(game, game.out / "arrival.png")

    target_page, holding = edge["target_signature"][:2]
    start_tab = game.u("tab")
    require(start_tab == 0, "Projected component should arrive on the first tab")
    tabs = evidence["tabs"] = []
    inverse = (native.E[f"PG_{edge['source_signature'][0]}"], reverse["arg"])
    found = False
    for tab in range(game.u("tabs")):
        if tab:
            route.tap("right")
        require((game.page, game.u("ref"), game.u("tab"), game.u("leaves")) ==
                (target_page, holding, tab, 1), "Unexpected tab or continuation in arrival view")
        choices = game.options()
        tabs.append(dict(tab=tab, choices=native.labels(game, game.lines())))
        require(observer.campaign(game) == opening, "Inspecting the arrival tab changed the campaign")
        if inverse in choices:
            route.focus(choices.index(inverse))
            before_inverse = bookmark(game)
            require(observer.selection(game)["label"] == reverse["label"], "Inverse link caption changed")
            route.tap("a")
            require((game.page, game.u("ref")) == tuple(edge["source_signature"][:2]),
                    "Inverse link did not return to the original subject")
            require(observer.campaign(game) == opening, "Inverse choice changed the campaign")
            found = True
            route.tap("b")
            require(bookmark(game) == before_inverse, "Back after the inverse link did not restore its caller")

    for _ in range(game.u("tab")):
        route.tap("left")
    require(game.u("tab") == start_tab, "Could not restore the arrival tab before Back")
    route.tap("b")
    evidence["back"] = bookmark(game)
    require(evidence["back"] == caller, "Back did not restore the caller's choice, pointer and bookmark stack")
    require(observer.campaign(game) == opening, "Back changed the campaign")
    native.render(game, game.out / "back.png")
    evidence["outcome"] = "forward-round-trip" if found else "reverse-link-absent"
    evidence["back_restored"] = evidence["campaign_unchanged"] = True


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, help="Root for source reports. Defaults to the ROM directory.")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions to run native controller checks")

    rom = args.rom.resolve()
    model = args.model.read_bytes()
    identity = {"rom_sha256": native.digest(rom), "symbols_sha256": native.digest(rom.with_suffix(".noi"))}
    cases = load_cases(model)
    raw = source_evidence(cases, args.evidence_root or rom.parent, identity)
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(**identity, model_sha256=sha256(model).hexdigest(), pyboy=version("pyboy"), runs=[])
    for warning, entry, edge, reverse in cases:
        journal = ROOT / "acceptance" / entry["journal"]
        ram = journal.read_bytes()
        require(sha256(ram).hexdigest() == entry["journal_sha256"], f"Checkpoint changed at {journal}")
        run = dict(warning=warning, edge=edge["id"], route=edge["route"], precision=edge["route_precision"],
                   checkpoint=entry["checkpoint"], journal=entry["journal"], journal_sha256=entry["journal_sha256"],
                   source_report=entry["path"], source_report_sha256=entry["report_sha256"],
                   screenshots=f"{warning}/{edge['id']}")
        report["runs"].append(run)
        game = native.Run(args.out / run["screenshots"], ram, trace=False, rom=rom)
        try:
            replay(game, edge, reverse, raw[edge["id"]], run)
        except (AssertionError, ValueError, RuntimeError) as error:
            run.update(outcome="replay-failed", error=str(error), screen=game.dump())
            native.render(game, game.out / "failure.png")
        finally:
            game.p.stop(save=False)
        print(warning, entry["checkpoint"], *edge["source_signature"][:2], run["outcome"], flush=True)
    report["passed"] = all(run["outcome"] == "reverse-link-absent" for run in report["runs"])
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
