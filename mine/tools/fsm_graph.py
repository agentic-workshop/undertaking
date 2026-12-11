#!/usr/bin/env python3
"""Validate the cartridge's transition definition and render or check its model."""

import argparse
import csv
from dataclasses import asdict, dataclass, field
import hashlib
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[2]
DEFINITION = ROOT / "mine/src/fsm.def"
SETTLEMENT = ROOT / "mine/src/settlement.h"
GRAPH = ROOT / "references/undertaking-zoom-state-machine.md"
ROW = re.compile(r"^MINE_([A-Z_]+)\((.*)\)$")
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*$")
LOCAL_INCLUDE = re.compile(r'^#include "([A-Za-z_][A-Za-z_0-9]*\.def)"$', re.MULTILINE)


@dataclass
class State:
    value: int
    label: str
    terminal: bool


@dataclass
class Edge:
    id: str
    source: str
    event: str
    target: str
    guard: str
    outcome: str


@dataclass
class Machine:
    id: str
    value: int
    title: str
    owner: str
    initial: str
    states: dict = field(default_factory=dict)
    events: dict = field(default_factory=dict)
    edges: list = field(default_factory=list)
    rules: list = field(default_factory=list)

    def transition_sources(self, edge):
        return self.states if edge.source == "*" else (edge.source,)


@dataclass
class Model:
    machines: dict = field(default_factory=dict)
    links: list = field(default_factory=list)
    stages: list = field(default_factory=list)

    def transitions(self):
        for machine in self.machines.values():
            for edge in machine.edges:
                for state in machine.transition_sources(edge):
                    yield machine, state, edge


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def define_identity(mapping, key, value):
    require(IDENTIFIER.fullmatch(key), f"invalid identifier {key!r}")
    require(key not in mapping, f"duplicate identifier {key}")
    mapping[key] = value


def read_definition(path=DEFINITION):
    """Read the cartridge definition including its same-directory fragments."""
    def expand(source, ancestors):
        def include(match):
            fragment = source.with_name(match[1])
            require(fragment not in ancestors, f"recursive definition include {fragment.name}")
            return expand(fragment, (*ancestors, fragment))
        return LOCAL_INCLUDE.sub(include, source.read_text(encoding="utf-8"))
    return expand(path, (path,))


def load_definition(source):
    model = Model()
    current = None
    code = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    for raw_line in code.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = ROW.fullmatch(line)
        require(match, f"invalid definition row {line}")
        operation, items = match.groups()
        values = next(csv.reader([items], skipinitialspace=True))

        if operation == "MACHINE":
            require(current is None, "machine missing MINE_MACHINE_END")
            identity, value, title, owner, initial = values
            current = Machine(identity, int(value), title, owner, initial)
            define_identity(model.machines, identity, current)
        elif operation == "MACHINE_END":
            require(current is not None and not values, "unexpected MINE_MACHINE_END")
            current = None
        elif operation == "LINK":
            left, left_event, right, right_event, condition = values
            model.links.append((left, left_event, right, right_event, condition))
        elif operation == "STAGE":
            function, description = values
            model.stages.append((function, description))
        else:
            require(current is not None and current.id == values[0], f"machine scope mismatch in {line}")
            arguments = values[1:]
            if operation == "STATE":
                identity, value, label, policy = arguments
                require(policy in {"NORMAL", "TERMINAL"}, f"invalid policy {policy}")
                define_identity(current.states, identity, State(int(value), label, policy == "TERMINAL"))
            elif operation == "EVENT":
                identity, value = arguments
                define_identity(current.events, identity, int(value))
            elif operation == "RULE":
                (description,) = arguments
                require(description, f"empty machine rule in {current.id}")
                current.rules.append(description)
            else:
                require(operation in {"EDGE", "ANY_EDGE"}, f"unknown operation {operation}")
                if operation == "ANY_EDGE":
                    arguments.insert(1, "*")
                require(len(arguments) == 6, f"invalid edge fields in {line}")
                current.edges.append(Edge(*arguments))

    require(current is None, "last machine missing MINE_MACHINE_END")
    validate(model)
    return model


def validate(machine_model):
    machines = machine_model.machines
    require(0 < len(machines) <= 255, "invalid number of machines")
    # The cartridge uses ordered rows and a directly indexed state bitset.
    require([row.value for row in machines.values()] == list(range(len(machines))),
            "machine codes must be contiguous and ordered from zero")
    enum_ids = set(machines)
    all_edges = set()
    for machine in machines.values():
        validate_machine(machine, enum_ids, all_edges)
    require(len(all_edges) <= 255, "transition count exceeds cartridge index size")

    require(len({row[:4] for row in machine_model.links}) == len(machine_model.links),
            "duplicate cross-machine link")
    for left, left_event, right, right_event, condition in machine_model.links:
        require(left in machines and right in machines and condition, "invalid cross-machine link")
        require((left, left_event) != (right, right_event), "cross-machine link repeats its own event")
        require(left_event in machines[left].events and right_event in machines[right].events,
                "cross-machine link references an unknown event")

    stage_ids = set()
    for name, description in machine_model.stages:
        require(IDENTIFIER.fullmatch(name) and name not in stage_ids and description,
                f"invalid or duplicate stage {name}")
        stage_ids.add(name)


def validate_machine(machine, enum_ids, all_edges):
    states = machine.states
    events = machine.events
    for identity in (*states, *events):
        require(identity not in enum_ids, f"duplicate enum identifier {identity}")
        enum_ids.add(identity)
    for values, upper in (([state.value for state in states.values()], 15), (list(events.values()), 254)):
        require(len(set(values)) == len(values) and all(0 <= value <= upper for value in values),
                f"duplicate or invalid state/event values in {machine.id}")
    require(machine.title and machine.owner, f"missing inventory for {machine.id}")
    require(machine.initial in states and not states[machine.initial].terminal,
            f"invalid initial state for {machine.id}")

    allowed = set()
    adjacency = {state: set() for state in states}
    for edge in machine.edges:
        require(IDENTIFIER.fullmatch(edge.id) and edge.id not in all_edges,
                f"invalid or duplicate transition ID {edge.id}")
        all_edges.add(edge.id)
        require(edge.source == "*" or edge.source in states, f"unknown source on {edge.id}")
        require(edge.target in states, f"unknown target on {edge.id}")
        require(edge.event in events, f"unknown event on {edge.id}")
        require(edge.guard and edge.outcome, f"missing guard or outcome on {edge.id}")
        for source in machine.transition_sources(edge):
            event_key = (source, edge.event)
            require(not states[source].terminal, f"transition from terminal state {source}")
            require(event_key not in allowed, f"nondeterministic transition {event_key}")
            allowed.add(event_key)
            adjacency[source].add(edge.target)

    require(set(events) == {event for _, event in allowed}, f"unused event in {machine.id}")
    reachable = {machine.initial}
    pending = [machine.initial]
    while pending:
        targets = adjacency[pending.pop()] - reachable
        reachable.update(targets)
        pending.extend(targets)
    require(reachable == set(states), f"unreachable states in {machine.id}: {set(states) - reachable}")
    for state, exits in adjacency.items():
        require(exits or states[state].terminal, f"nonterminal state has no exits: {state}")


def settlement_projection(source):
    constants = {name: int(raw) for name, raw in re.findall(r"\bSETTLEMENT_([A-Z_]+)\s*=\s*(\d+)\b", source)}
    return {
        "source": "mine/src/settlement.h",
        "source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "states": {name.lower(): constants[name] for name in ("CAMP", "WORKSHOP", "TOWN")},
        "workshop_revenue": constants["WORKSHOP_REVENUE"],
        "town_revenue": constants["TOWN_REVENUE"],
        "town_boilers": constants["TOWN_BOILERS"],
        "light_ticks": constants["LIGHT_TICKS"],
    }


def render(model, settlement):
    lines = [
        "# Mine runtime state machines",
        "",
        "Generated from [fsm.def](../mine/src/fsm.def) and [zoom_fsm.def](../mine/src/zoom_fsm.def).",
        "The cartridge compiles the same transition tables.",
        "Regenerate with `python3 mine/tools/fsm_graph.py --write`.",
        "",
        "Callers evaluate the guard before emitting its event. The current state and event select",
        "one transition. An undefined pair preserves the current state. A self-edge can record",
        "a valid event that leaves the discrete state unchanged. Construction creates a fresh",
        "attempt for each request, and a new mine initializes every machine instance.",
        "",
        "## Tick order",
        "",
        "The main loop steps the simulation while the session is active and the field is open.",
        "The simulation increments its tick before these stages. The definition supplies the call order.",
        "",
    ]
    for index, (function, description) in enumerate(model.stages, 1):
        lines.append(f"{index}. `{function}`. {description}.")
    lines.extend(("", "## Cross-machine events", "",
                  "| Emitted event | Follow-on event | Condition |", "| --- | --- | --- |"))
    for left, left_event, right, right_event, condition in model.links:
        lines.append(f"| {model.machines[left].title} · `{left_event}` | "
                     f"{model.machines[right].title} · `{right_event}` | {condition} |")

    for machine in model.machines.values():
        lines.extend(("", f"## {machine.title}", "", f"Runtime source `{machine.owner}`.", ""))
        for rule in machine.rules:
            lines.extend((rule, ""))
        lines.extend(("```mermaid", "stateDiagram-v2"))
        aliases = {identity: f"S{state.value}" for identity, state in machine.states.items()}
        for identity, state in machine.states.items():
            lines.append(f'    state "{state.label}" as {aliases[identity]}')
        lines.append(f"    [*] --> {aliases[machine.initial]}")
        for edge in machine.edges:
            for source in machine.transition_sources(edge):
                lines.append(f"    {aliases[source]} --> {aliases[edge.target]}: {edge.id}")
        for identity, state in machine.states.items():
            if state.terminal:
                lines.append(f"    {aliases[identity]} --> [*]")
        lines.extend(("```", "", "| Transition ID | Event | Guard | Outcome |",
                      "| --- | --- | --- | --- |"))
        for edge in machine.edges:
            lines.append(f"| `{edge.id}` | `{edge.event}` | {edge.guard} | {edge.outcome} |")
    lines.extend(("", "## Surface settlement", "",
                  "The renderer derives this stage from shipped revenue, acquired research and installed boilers.",
                  "It updates when the surface is visible. The current shift retains Town once built.",
                  "The stage and cutoffs come from [settlement.h](../mine/src/settlement.h).", "",
                  "```mermaid", "stateDiagram-v2",
                  "    [*] --> Camp",
                  f"    Camp --> Workshop: ${settlement['workshop_revenue']} in ore sales and one research",
                  "    Camp --> Town: First surface view after the town conditions are met",
                  f"    Workshop --> Town: ${settlement['town_revenue']} in ore sales, two research advances and {settlement['town_boilers']} boilers",
                  "    Workshop --> Camp: New shift",
                  "    Town --> Camp: New shift",
                  "```", "",
                  f"Surface daylight cycles through four phases every {settlement['light_ticks']} simulation ticks. "
                  "A menu freezes the cycle. Deep views restore the underground rock palette."))
    return "\n".join(lines) + "\n"


def trace_matches(model, source):
    expected = {
        (machine.value, machine.states[state].value, machine.events[edge.event]): (
            machine.states[edge.target].value, edge.id
        )
        for machine, state, edge in model.transitions()
    }
    accepted = set()
    rejected = 0
    records = 0
    for number, line in enumerate(source.splitlines(), 1):
        if not line.strip():
            continue
        tokens = line.split()
        require(len(tokens) == 5, f"malformed trace line {number}")
        machine, current, event, result = map(int, tokens[:4])
        require(all(0 <= value < 256 for value in (machine, current, event, result)),
                f"trace line {number} contains a non-byte value")
        identity = tokens[4]
        key = (machine, current, event)
        allowed = expected.get(key, (current, "-"))
        require((result, identity) == allowed, f"trace line {number} expected {allowed}, got {(result, identity)}")
        if identity == "-":
            rejected += 1
        else:
            accepted.add(key)
        records += 1

    require(records > 0, "empty runtime trace")
    unobserved = set(expected) - accepted
    missing = sorted(f"{expected[key][1]}[{key[1]}]" for key in unobserved)
    return records, rejected, len(accepted), missing


def self_test(definition):
    baseline = load_definition(definition)
    machine, source, edge = next(baseline.transitions())
    valid_line = (f"{machine.value} {machine.states[source].value} {machine.events[edge.event]} "
                  f"{machine.states[edge.target].value} {edge.id}")
    require(trace_matches(baseline, valid_line)[2] == 1, "known trace rejected")
    fixture = """
MINE_MACHINE(FIRST, 0, "First", "first.c", FIRST_READY)
MINE_STATE(FIRST, FIRST_READY, 0, "Ready", NORMAL)
MINE_STATE(FIRST, FIRST_BUSY, 1, "Busy", NORMAL)
MINE_EVENT(FIRST, FIRST_BEGIN, 0)
MINE_EVENT(FIRST, FIRST_STOP, 1)
MINE_EDGE(FIRST, first_start, FIRST_READY, FIRST_BEGIN, FIRST_BUSY, "Ready", "Started")
MINE_EDGE(FIRST, first_stop, FIRST_BUSY, FIRST_STOP, FIRST_READY, "Done", "Stopped")
MINE_MACHINE_END()
MINE_MACHINE(SECOND, 1, "Second", "second.c", SECOND_READY)
MINE_STATE(SECOND, SECOND_READY, 0, "Ready", NORMAL)
MINE_STATE(SECOND, SECOND_DONE, 1, "Done", TERMINAL)
MINE_EVENT(SECOND, SECOND_END, 0)
MINE_EDGE(SECOND, second_end, SECOND_READY, SECOND_END, SECOND_DONE, "Done", "Ended")
MINE_MACHINE_END()
MINE_LINK(FIRST, FIRST_STOP, SECOND, SECOND_END, "First machine just stopped")
"""
    load_definition(fixture)
    faults = (
        ("duplicate transition", "first_stop,", "first_start,"),
        ("dangling state", 'FIRST_BEGIN, FIRST_BUSY, "Ready"', 'FIRST_BEGIN, NO_STATE, "Ready"'),
        ("invalid initial", '"first.c", FIRST_READY', '"first.c", NO_STATE'),
        ("unknown cross-machine event", "MINE_LINK(FIRST, FIRST_STOP", "MINE_LINK(FIRST, NO_EVENT"),
        ("terminal departure", '"Busy", NORMAL)', '"Busy", TERMINAL)'),
        ("unreachable state", "FIRST_BEGIN, FIRST_BUSY,", "FIRST_BEGIN, FIRST_READY,"),
        ("nondeterministic transition", "MINE_EDGE(FIRST, first_stop", "MINE_EDGE(FIRST, collision, FIRST_READY, FIRST_BEGIN, FIRST_BUSY, \"Ready\", \"Started\")\nMINE_EDGE(FIRST, first_stop"),
    )
    for fault, original, replacement in faults:
        try:
            load_definition(fixture.replace(original, replacement, 1))
        except ValueError:
            continue
        raise ValueError(f"validator accepted {fault}")
    for bad_trace in (valid_line.replace(edge.id, "unknown_transition"), "255 255 255 0 -", ""):
        try:
            trace_matches(baseline, bad_trace)
        except ValueError:
            continue
        raise ValueError(f"validator accepted invalid trace {bad_trace!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--write", action="store_true", help="regenerate the published Markdown graph")
    operation.add_argument("--check", action="store_true", help="fail if the published graph is stale")
    parser.add_argument("--manifest", type=Path, help="write the deterministic JSON model")
    parser.add_argument("--trace", type=Path, help="verify machine/current/event/result/id trace records")
    parser.add_argument("--require-all", action="store_true", help="require all modeled edges in the trace")
    parser.add_argument("--self-test", action="store_true", help="exercise definition and trace rejection cases")
    args = parser.parse_args()
    if args.require_all and not args.trace:
        parser.error("--require-all needs --trace")

    try:
        source = read_definition()
        model = load_definition(source)
        settlement = settlement_projection(SETTLEMENT.read_text(encoding="utf-8"))
        if args.self_test:
            self_test(source)
            print("Model checker fixtures passed")
        if args.write:
            GRAPH.write_text(render(model, settlement), encoding="utf-8")
        if args.check:
            require(GRAPH.read_text(encoding="utf-8") == render(model, settlement), "state machine graph is stale")
        if args.manifest:
            manifest = {"schema_version": 1, "definition_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
                        **asdict(model), "presentation": {"settlement": settlement}}
            args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        if args.trace:
            records, rejected, observed, missing = trace_matches(model, args.trace.read_text(encoding="utf-8"))
            print(f"Trace matched {records} records, {rejected} rejections, "
                  f"{observed} of {observed + len(missing)} distinct modeled edges")
            if missing:
                print("Unobserved transitions: " + ", ".join(missing))
            require(not args.require_all or not missing, "trace does not cover every modeled edge")
        print(f"Validated {len(model.machines)} machines and {sum(len(m.edges) for m in model.machines.values())} transition IDs")
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"FSM model check failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
