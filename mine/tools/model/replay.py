#!/usr/bin/env python3
"""Build traced host tests and archive their checked runtime transition records."""

import argparse
from collections import Counter
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


MINE = Path(__file__).resolve().parents[2]
ARCHIVE = MINE.parent / "acceptance/undertaking-zoom/model"
sys.dont_write_bytecode = True
sys.path.insert(0, str(MINE / "tools"))
from fsm_graph import (DEFINITION, GRAPH, SETTLEMENT, load_definition, read_definition, render,
                       settlement_projection, trace_matches)  # noqa: E402


FLAGS = ["-std=c99", "-O0", "-Wall", "-Wextra", "-Werror", "-pedantic", "-DMINE_HOST=1",
         "-DMINE_FSM_TRACE", "-Isrc", "-Itests/host"]
RUNTIME_REQUIRED_MACHINES = (
    "MINE_FSM_MODE", "MINE_FSM_PANEL", "MINE_FSM_DEFENCE", "MINE_FSM_RETIREMENT", "MINE_FSM_ZOOM",
)
RUNTIME_REQUIRED_TRANSITIONS = ("menu_zoom",)


def call(command, **kwargs):
    return subprocess.run(command, cwd=MINE, text=True, check=True, **kwargs)


def local(path):
    return path.relative_to(MINE).as_posix()


def pack(trace):
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as archive:
        archive.write(trace.encode("ascii"))
    return buffer.getvalue()


def summary(model, trace):
    count, rejected, seen, missing = trace_matches(model, trace)
    matched_ids = transition_counts(trace)
    return {"records": count, "undefined_events": rejected,
            "observed_transition_ids": len(matched_ids),
            "transition_ids": sum(len(machine.edges) for machine in model.machines.values()),
            "observed_edges": seen, "modeled_edges": seen + len(missing), "unobserved_edges": missing,
            "transition_counts": matched_ids}


def transition_counts(trace):
    tokens = (line.split() for line in trace.splitlines())
    return dict(sorted(Counter(row[4] for row in tokens if row[4] != "-").items()))


def build_replay(temporary, compiler, sources, source_tests, model):
    objects = {}
    for index, path in enumerate(sources):
        target = temporary / f"object-{index}.o"
        rename_main = ["-Dmain=mine_cartridge_main"] if local(path) == "src/main.c" else []
        call([*compiler, *FLAGS, *rename_main, "-c", local(path), "-o", str(target)])
        objects[local(path)] = str(target)

    runs = {}
    sections = []
    fixture = ""
    for index, path in enumerate(source_tests):
        identity = local(path)
        binary = temporary / f"test-{index}"
        if identity == "tests/fsm_test.c":
            call([*compiler, *FLAGS, identity, objects["src/fsm.c"], "-o", str(binary)])
            fixture = call([str(binary), "--trace"], capture_output=True).stdout
            continue

        call([*compiler, *FLAGS, identity, *objects.values(), "-o", str(binary)])
        output = temporary / f"trace-{index}.tsv"
        call([str(binary)], env={**os.environ, "MINE_FSM_TRACE_PATH": str(output)}, capture_output=True)
        trace = output.read_text(encoding="ascii") if output.is_file() else ""
        sections.append(trace)
        records = len(trace.splitlines())
        runs[identity] = {"records": records, "transition_counts": transition_counts(trace)}
        print(f"PASS {identity} ({records} trace records)")

    runtime = "".join(sections)
    report = {"runtime_tests": runs, "runtime": summary(model, runtime), "table_fixture": summary(model, fixture)}
    if report["table_fixture"]["unobserved_edges"] or not report["table_fixture"]["undefined_events"]:
        raise ValueError("table fixture must exercise each declared edge and undefined events")
    if report["runtime"]["undefined_events"]:
        raise ValueError("runtime emitted undefined state and event pairs")
    required_edges = {edge.id for name in RUNTIME_REQUIRED_MACHINES for edge in model.machines[name].edges}
    if absent := set(RUNTIME_REQUIRED_TRANSITIONS) - report["runtime"]["transition_counts"].keys():
        raise ValueError("runtime replay must observe required input routes: " + ", ".join(sorted(absent)))
    missing = [edge for edge in report["runtime"]["unobserved_edges"]
               if edge.partition("[")[0] in required_edges]
    if missing:
        raise ValueError("runtime replay must observe each required transition: " + ", ".join(missing))
    report["required_runtime_machines"] = list(RUNTIME_REQUIRED_MACHINES)
    report["required_runtime_transitions"] = list(RUNTIME_REQUIRED_TRANSITIONS)
    return runtime, fixture, report


def input_hashes(paths):
    return {local(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def snapshot(temporary, compiler):
    production = sorted((MINE / "src").glob("*.c"))
    support = sorted(path for path in (MINE / "tests/host").rglob("*.c")
                     if not path.name.endswith("_test.c"))
    sources = [*production, *support, MINE / "tools/model/trace_sink.c"]
    tests = sorted((MINE / "tests").rglob("*_test.c"))
    includes = [*(MINE / "src").glob("*.h"), *(MINE / "src").glob("*.def"), *(MINE / "tests").rglob("*.h")]
    inputs = {*sources, *tests, *includes, MINE / "tools/fsm_graph.py", Path(__file__).resolve()}
    before = input_hashes(inputs)
    definition = read_definition(DEFINITION)
    model = load_definition(definition)
    graph = GRAPH.read_text(encoding="utf-8")
    settlement = settlement_projection(SETTLEMENT.read_text(encoding="utf-8"))
    if graph != render(model, settlement):
        raise ValueError("generated FSM graph is stale")
    manifest = temporary / "manifest.json"
    call([sys.executable, "tools/fsm_graph.py", "--check", "--self-test", "--manifest", str(manifest)])
    runtime, fixture, report = build_replay(temporary, compiler, sources, tests, model)
    if before != input_hashes(inputs) or graph != GRAPH.read_text(encoding="utf-8"):
        raise ValueError("an input changed during replay")
    report["source_sha256"] = before
    report["graph_sha256"] = hashlib.sha256(graph.encode("utf-8")).hexdigest()
    report["compile_flags"] = FLAGS
    report["compiler"] = call([*compiler, "--version"], capture_output=True).stdout.splitlines()[0]
    return {"manifest.json": manifest.read_bytes(), "runtime.tsv.gz": pack(runtime),
            "table-fixture.tsv.gz": pack(fixture), "summary.json": (json.dumps(report, indent=2) + "\n").encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE, help="archive directory")
    parser.add_argument("--check", action="store_true", help="replay and compare with the archive")
    args = parser.parse_args()
    compiler = shlex.split(os.environ.get("MINE_HOST_CC", "clang"))
    try:
        with tempfile.TemporaryDirectory(prefix="ono-mine-model-") as temp:
            files = snapshot(Path(temp), compiler)
        if args.check:
            for name, data in files.items():
                if (args.out / name).read_bytes() != data:
                    raise ValueError(f"replay differs from archive {name}")
        else:
            args.out.mkdir(parents=True, exist_ok=True)
            for name, data in files.items():
                (args.out / name).write_bytes(data)
        for key in ("runtime", "table_fixture"):
            result = json.loads(files["summary.json"])[key]
            print(f"{key} matched {result['records']} records and "
                  f"{result['observed_edges']}/{result['modeled_edges']} modeled edges")
        return 0
    except subprocess.CalledProcessError as error:
        if error.stdout:
            print(error.stdout, end="", file=sys.stderr)
        if error.stderr:
            print(error.stderr, end="", file=sys.stderr)
        print(f"FSM replay failed in {shlex.join(error.cmd)}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"FSM replay failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
