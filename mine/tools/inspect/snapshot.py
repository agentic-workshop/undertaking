#!/usr/bin/env python3
"""Capture the seeded mine after a simulation tick or a scripted joypad frame."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


MINE = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(MINE / "tools"))
from fsm_graph import DEFINITION, SETTLEMENT, load_definition, read_definition, require, settlement_projection, trace_matches  # noqa: E402

# GBDK joypad bits, in the same order as the public masks in ui.h.
BUTTONS = {name: 1 << bit for bit, name in enumerate(
    ("RIGHT", "LEFT", "UP", "DOWN", "A", "B", "SELECT", "START")
)}
HISTORY_MACHINES = {"construction": "MINE_FSM_CONSTRUCTION", "retirement": "MINE_FSM_RETIREMENT"}
PANEL = "MINE_FSM_PANEL"
SITE_MACHINES = {"MINE_FSM_DEFENCE", "MINE_FSM_DRILL"}
MAX_FRAME = (1 << 32) - 1


def number(text):
    return int(text, 16 if text.lower().startswith("0x") else 10)


def input_interval(text):
    try:
        parts = text.upper().split(":")
        if len(parts) not in (2, 3):
            raise ValueError
        first, buttons, *hold = parts
        count = number(hold[0]) if hold else 1
        start = number(first)
        end = start + count - 1
        names = set(buttons.split("+"))
        if not 1 <= start <= end <= MAX_FRAME or not names <= BUTTONS.keys():
            raise ValueError
        return {
            "first_frame": start,
            "last_frame": end,
            "buttons": [name for name in BUTTONS if name in names],
        }
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"invalid input {text!r}. Use FRAME:BUTTON[+BUTTON][:FRAMES]") from error


def capture(seed, unit, stop, inputs):
    compiler = shlex.split(os.environ.get("HOST_CC", "cc"))
    require(compiler, "HOST_CC is empty")
    sources = sorted(path.relative_to(MINE) for path in (MINE / "src").glob("*.c")
                     if path.name != "main.c")
    support = [Path("tests/host/fake_gbdk.c"), Path("tools/inspect/capture.c"),
               Path("tools/inspect/snapshot.py"), Path("tools/fsm_graph.py")]
    headers = [path.relative_to(MINE) for path in (
        *(MINE / "src").glob("*.h"), *(MINE / "src").glob("*.def"),
        *(MINE / "tests/host").rglob("*.h"),
    )]
    measured = sorted({*sources, *support, *headers})
    before = source_hashes(measured)
    input_args = []
    for interval in inputs:
        mask = sum(BUTTONS[button] for button in interval["buttons"])
        input_args.extend(map(str, (interval["first_frame"], interval["last_frame"], mask)))
    with tempfile.TemporaryDirectory(prefix="mine-snapshot-") as directory:
        binary = Path(directory) / "capture"
        subprocess.run([
            *compiler, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
            "-DMINE_HOST=1", "-DMINE_FSM_TRACE", "-Isrc", "-Itests/host", *sources,
            "tests/host/fake_gbdk.c", "tools/inspect/capture.c", "-o", binary,
        ], cwd=MINE, check=True)
        output = subprocess.run([binary, str(seed), unit, str(stop), *input_args],
                                text=True, stdout=subprocess.PIPE, check=True).stdout
    require(source_hashes(measured) == before, "inspector input changed during capture")
    return output, before


def source_hashes(paths):
    return {path.as_posix(): hashlib.sha256((MINE / path).read_bytes()).hexdigest() for path in paths}


def state_record(machines, fields):
    machine_code = fields.pop("machine")
    state_code = fields.pop("state")
    require(machine_code in machines, f"runtime reported unknown machine {machine_code}")
    machine = machines[machine_code]
    state_id = next((state_id for state_id, state in machine.states.items()
                     if state.value == state_code), None)
    require(state_id is not None, f"runtime reported unknown state {state_code} for {machine.id}")
    return {
        "machine": machine.id,
        "state": state_id,
        "state_code": state_code,
        "label": machine.states[state_id].label,
        "fields": fields,
    }


def enrich(model, settlement, source, definition_hash, requested, inputs):
    snapshot = {
        "schema_version": 3,
        "definition_sha256": definition_hash,
        "requested": requested,
        "input": inputs,
    }
    equipment = {}
    instances = {}
    menu_lines = []
    history = dict.fromkeys(HISTORY_MACHINES)
    machines = {machine.value: machine for machine in model.machines.values()}
    for line in source.splitlines():
        section, *items = line.split("\t")
        if section == "menu_line":
            require(len(items) == 1, "invalid captured menu line")
            menu_lines.append(items[0].rstrip())
            continue
        key = items.pop(0) if section in {"instance", "equipment", *HISTORY_MACHINES} else None
        fields = {}
        for item in items:
            name, raw = item.split("=", 1)
            require(name not in fields, f"duplicate field {name} in {section}")
            fields[name] = raw if name == "transition" else int(raw)

        if section == "snapshot":
            require("frame" not in snapshot, "duplicate snapshot boundary")
            snapshot.update(fields)
        elif section == "world":
            require("world" not in snapshot, "duplicate world context")
            snapshot["world"] = fields
        elif section == "equipment":
            require(key not in equipment, f"duplicate equipment site {key}")
            equipment[key] = fields
        elif section == "instance":
            require(key not in instances, f"duplicate runtime instance {key}")
            instances[key] = state_record(machines, fields)
        elif section in HISTORY_MACHINES:
            require(history[section] is None, f"duplicate {section} record")
            transition = fields.pop("transition")
            trace = " ".join(str(fields[name]) for name in ("machine", "from", "event", "state"))
            require(trace_matches(model, f"{trace} {transition}")[2] == 1,
                    f"{section} did not emit a declared transition")
            attempt = {"key": key, "transition": transition, **state_record(machines, fields)}
            require(attempt["machine"] == HISTORY_MACHINES[section], f"{section} record names a different machine")
            history[section] = attempt
        else:
            raise ValueError(f"unknown capture record {section}")

    require("world" in snapshot and "frame" in snapshot, "missing capture boundary or world context")
    world = snapshot["world"]
    stages = {code: name for name, code in settlement["states"].items()}
    require(world["settlement_stage"] in stages, "unknown settlement stage")
    snapshot["settlement"] = {
        "stage": stages[world["settlement_stage"]],
        "stage_code": world["settlement_stage"],
        "surface_visible": bool(world["surface_visible"]),
        "light_phase": (snapshot["tick"] // settlement["light_ticks"]) % 4,
    }
    exposed = {instance["machine"] for instance in instances.values()}
    expected = model.machines.keys() - set(HISTORY_MACHINES.values())
    missing = expected - exposed - SITE_MACHINES
    unexpected = exposed - expected
    require(not (missing or unexpected),
            f"runtime domains differ from fsm.def: missing {sorted(missing)}, unexpected {sorted(unexpected)}")
    snapshot["instances"] = instances
    snapshot["equipment"] = equipment
    snapshot["menu_lines"] = menu_lines
    snapshot.update({f"last_{section}_attempt": attempt for section, attempt in history.items()})
    return snapshot


def render(model, snapshot, definition_link):
    world = snapshot["world"]
    settlement = snapshot["settlement"]
    histories = {machine: snapshot[f"last_{section}_attempt"] for section, machine in HISTORY_MACHINES.items()}
    lines = [
        "# Mine state snapshot",
        "",
        f"Seed `0x{snapshot['seed']:04x}` · Tick {snapshot['tick']} · "
        f"Frame {snapshot['frame']} · Session {snapshot['session']}",
        "",
        f"Cash {world['cash']} · Project spending {world['spent']} · Revenue {world['revenue']} · "
        f"Salvage {world['salvage']} · Shaft bottom {world['shaft_bottom']}",
        f"Surface settlement {settlement['stage'].title()} · Daylight phase {settlement['light_phase']}",
        "",
        "Blue nodes hold one or more runtime instances at capture. Gold marks the last observed",
        "construction or retirement result in this session. The JSON export lists each instance and its counters.",
        "",
        f"All states and transitions come from [fsm.def](<{definition_link}>).",
    ]

    for machine in model.machines.values():
        rows = [(key, row) for key, row in snapshot["instances"].items() if row["machine"] == machine.id]
        attempt = histories.get(machine.id)
        is_transient = machine.id in histories
        if is_transient and attempt:
            rows = [(attempt["key"], attempt)]

        lines.extend(("", f"## {machine.title}", ""))
        if rows:
            lines.extend(("| Instance | State |", "| --- | --- |"))
            lines.extend(f"| `{key}` | {row['label']} |" for key, row in rows)
            if is_transient:
                fields = attempt["fields"]
                if "price" in fields:
                    quote = f"Quote {fields['price']} · Spending before order {fields['spent_before']}"
                else:
                    quote = (f"Salvage quote {fields['salvage_quote']} · "
                             f"Salvage before order {fields['salvage_before']}")
                lines.extend(("", f"Observed on frame {fields['frame']} at simulation tick "
                                  f"{fields['tick']} via `{attempt['transition']}`.", "",
                              f"{quote} · Cash before order {fields['cash_before']} · "
                              f"Shaft bottom before order {fields['shaft_bottom_before']}"))
            if machine.id == "MINE_FSM_ZOOM":
                fields = rows[0][1]["fields"]
                if not fields["settled"]:
                    lines.extend(("", "A display update is pending. The following projection "
                                      "describes the last settled presentation."))
                if fields["scale"]:
                    lines.extend(("", f"The {fields['scale']}× field starts at world pixel "
                                      f"({fields['camera_x_pixels']}, {fields['camera_y_pixels']}). "
                                      f"The reticle marks site ({fields['reticle_x']}, {fields['reticle_y']})."))
                else:
                    lines.extend(("", "The handheld is displaying a full-screen page."))
                lines.extend(("", f"Displayed generation {fields['generation']} · Tick {fields['tick']} · "
                                  f"SCX {fields['scx']} · SCY {fields['scy']}"))
            if machine.id == PANEL:
                _, row = rows[0]
                fields = row["fields"]
                lines.extend(("", f"Committed bounds in pixels `{fields['x_pixels']}, "
                                  f"{fields['y_pixels']}, {fields['width_pixels']}, "
                                  f"{fields['height_pixels']}` (left, top, width, height).",
                              "", f"Requested menu rows {fields['requested_menu_rows']} · "
                                  f"HUD window registers WX {fields['hud_wx_register']} · "
                                  f"WY {fields['hud_wy_register']}"))
        elif is_transient:
            lines.append("No attempt has run in this session.")
        else:
            lines.append("No installed instances at capture.")
        lines.extend(("", "```mermaid", "stateDiagram-v2"))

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
        active = {row["state"] for _, row in rows}
        if active:
            color = "fill:#ffdc94,stroke:#9c5200" if is_transient else "fill:#b6e0ff,stroke:#075985"
            lines.append(f"    classDef observed {color},color:#151515")
            for identity in machine.states:
                if identity in active:
                    lines.append(f"    class {aliases[identity]} observed")
        lines.append("```")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=number, required=True, help="initial mine seed, decimal or 0x hex")
    stop = parser.add_mutually_exclusive_group(required=True)
    stop.add_argument("--tick", type=number, help="stop at the first settled frame of this simulation tick")
    stop.add_argument("--frame", type=number, help="stop after this many game frames, including held frames")
    parser.add_argument("--input", type=input_interval, action="append", default=[],
                        metavar="FRAME:BUTTON[+BUTTON][:FRAMES]", help="hold buttons over a 1-based frame interval")
    parser.add_argument("--json", type=Path, help="write the JSON snapshot here. Default is standard output")
    parser.add_argument("--graph", type=Path, help="also write a Markdown graph with highlighted states")
    args = parser.parse_args()
    if not 0 <= args.seed <= 0xffff:
        parser.error("--seed must fit in 16 bits")
    if args.tick is not None and not 0 <= args.tick <= 0xffff:
        parser.error("--tick must fit in 16 bits")
    if args.frame is not None and not 0 <= args.frame <= MAX_FRAME:
        parser.error("--frame must fit in 32 bits")
    if args.json and args.graph and args.json.resolve() == args.graph.resolve():
        parser.error("--json and --graph need different paths")
    inputs = sorted(args.input, key=lambda interval: interval["first_frame"])
    if any(left["last_frame"] >= right["first_frame"] for left, right in zip(inputs, inputs[1:])):
        parser.error("input intervals cannot overlap. Combine simultaneous buttons with +")

    unit, target = ("tick", args.tick) if args.tick is not None else ("frame", args.frame)
    try:
        definition = read_definition().encode("utf-8")
        model = load_definition(definition.decode("utf-8"))
        settlement = settlement_projection(SETTLEMENT.read_text(encoding="utf-8"))
        raw, sources = capture(args.seed, unit, target, inputs)
        requested = {"initial_seed": args.seed, unit: target}
        definition_hash = hashlib.sha256(definition).hexdigest()
        require(definition == read_definition().encode("utf-8"), "model definition changed before capture")
        require(sources["src/settlement.h"] == settlement["source_sha256"], "settlement definition changed before capture")
        result = enrich(model, settlement, raw, definition_hash, requested, inputs)
        result["sources_sha256"] = sources
        output = json.dumps(result, indent=2) + "\n"
        if args.graph:
            relative_definition = Path(os.path.relpath(DEFINITION, args.graph.parent.resolve())).as_posix()
            args.graph.write_text(render(model, result, relative_definition), encoding="utf-8")
        if args.json:
            args.json.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Snapshot failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
