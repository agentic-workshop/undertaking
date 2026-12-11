#!/usr/bin/env python3
"""Run the complete instrumented host suite and enforce the ONO-014 gate."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools/coverage"
OUTPUT = ROOT / "build/coverage"
THRESHOLD = 90
MEASURES = ("lines", "branches")
COMPILE_FLAGS = ["-std=c99", "-O0", "-g", "-Wall", "-Wextra", "-Werror", "-pedantic"]
COVERAGE_FLAGS = ["-fprofile-instr-generate", "-fcoverage-mapping"]
ASSET_DECLARATION = re.compile(
    r"^\s*(?:static\s+)?const\s+(?:[A-Za-z_]\w*\s+)+[A-Za-z_]\w*"
    r"(?:\s*\[[^\[\];{}]*\])*\s*=\s*[^;]+;", re.M,
)


class GateError(Exception):
    pass


def rel(path):
    return str(path.relative_to(ROOT))


def tool(name, override):
    if value := os.environ.get(override):
        return shlex.split(value)
    if shutil.which("xcrun"):
        return ["xcrun", name]
    return [name]


def run(command, *, output=None, env=None):
    with (OUTPUT / "commands.log").open("a") as log:
        log.write(shlex.join(command) + "\n")
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    if result.stderr:
        print(result.stderr.rstrip(), file=sys.stderr)
    if output is not None:
        output.write_text(result.stdout)
    if result.returncode:
        if result.stdout:
            print(result.stdout.rstrip())
        raise GateError(f"command exited {result.returncode}: {shlex.join(command)}")
    return result.stdout


def hashes(paths):
    return {rel(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def write_json(name, value):
    (OUTPUT / name).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def check_inventory(inventory, detected):
    sections = ("runtime", "headers", "asset_data")
    listed = [name for section in sections for name in inventory[section]]
    if len(set(listed)) != len(listed):
        raise GateError("duplicate entries in production inventory")
    unlisted = sorted(detected - set(listed))
    missing = sorted(set(listed) - detected)
    if unlisted or missing:
        raise GateError(f"production inventory mismatch (unlisted: {unlisted}, missing: {missing})")
    for section, suffixes in (("runtime", {".c"}), ("asset_data", {".c"}),
                              ("headers", {".h", ".def", ".inc"})):
        for name in inventory[section]:
            if Path(name).suffix.lower() not in suffixes:
                raise GateError(f"incorrect or unsupported source classification in {section}: {name}")
    if not inventory["runtime"] or not inventory["scenarios"]:
        raise GateError("production runtime and scenario inventories must be nonempty")


def load_inventory():
    inventory = json.loads((TOOLS / "inventory.json").read_text())
    paths = [path for directory in (ROOT / "src", ROOT / "assets") for path in directory.rglob("*")
             if path.suffix.lower() in {".c", ".h", ".def", ".inc", ".s", ".asm"}]
    check_inventory(inventory, {rel(path) for path in paths})
    for name in inventory["asset_data"]:
        check_asset_data(name, (ROOT / name).read_text())
    return inventory


def check_asset_data(name, source):
    source = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', "",
                    source, flags=re.DOTALL)
    declarations = re.sub(r"(?m)^\s*#.*$", "", source)
    data_only = ASSET_DECLARATION.sub("", declarations)
    if data_only.strip():
        raise GateError(f"executable or unrecognized declarations in excluded asset data: {name}")


def cov_rows(document):
    if document.get("type") != "llvm.coverage.json.export" or len(document.get("data", [])) != 1:
        raise GateError("unsupported LLVM coverage export format")
    rows = {}
    for entry in document["data"][0]["files"]:
        filename = Path(entry["filename"]).resolve()
        if filename.is_relative_to(ROOT):
            rows[rel(filename)] = {key: entry["summary"][key] for key in MEASURES}
    return rows


def check_counts(expected, actual, inventory, *, enforce_threshold=True):
    runtime = set(inventory["runtime"])
    headers = set(inventory["headers"])
    absent = sorted(runtime - expected.keys())
    unexpected = sorted((expected.keys() | actual.keys()) - runtime - headers)
    unexpected = [name for name in unexpected if name.startswith(("src/", "assets/"))]
    expected_files = (runtime | headers) & expected.keys()
    if absent or unexpected or expected_files - actual.keys():
        missing_measurement = sorted(expected_files - actual.keys())
        raise GateError(f"LLVM production mapping mismatch (absent: {absent}, "
                        f"unmeasured: {missing_measurement}, unexpected: {unexpected})")
    totals = {key: {"count": 0, "covered": 0} for key in MEASURES}
    files = {}
    for name in sorted(expected_files):
        files[name] = {}
        for key in MEASURES:
            count = actual[name][key]["count"]
            covered = actual[name][key]["covered"]
            if count != expected[name][key]["count"] or not 0 <= covered <= count:
                raise GateError(f"invalid LLVM {key} denominator for {name}: {covered}/{count}")
            if name in runtime and key == "lines" and count == 0:
                raise GateError(f"no instrumented executable lines for {name}")
            totals[key]["count"] += count
            totals[key]["covered"] += covered
            files[name][key] = {"count": count, "covered": covered}
    for key in MEASURES:
        if not totals[key]["count"]:
            raise GateError(f"empty production {key} denominator")
    failures = [f"{key}: {value['covered']}/{value['count']}" for key, value in totals.items()
                if 100 * value["covered"] < THRESHOLD * value["count"]]
    result = {"files": files, "totals": totals, "threshold_percent": THRESHOLD, "passed": not failures}
    if failures and enforce_threshold:
        raise GateError(f"coverage below {THRESHOLD}% ({', '.join(failures)})")
    return result


def report_row(name, row):
    values = []
    for key in MEASURES:
        covered, count = row[key]["covered"], row[key]["count"]
        percent = f"{100 * covered / count:.2f}%" if count else "n/a"
        values.append(f"{covered:4}/{count:<4} {percent:>7}")
    return f"{name:<32} {'    '.join(values)}"


def build_and_run(inventory, instrumented):
    compiler = tool("clang", "MINE_HOST_CC")
    flags = [*COMPILE_FLAGS, "-DMINE_HOST=1", "-I", "src", "-I", "tests/host"]
    metric_flags = COVERAGE_FLAGS if instrumented else []
    production = [ROOT / name for name in inventory["runtime"] + inventory["asset_data"]]
    support = sorted(path for path in (ROOT / "tests/host").rglob("*.c")
                     if not path.name.endswith("_test.c"))
    tests = sorted((ROOT / "tests").rglob("*_test.c"))
    scenarios = [rel(path) for path in tests if path.is_relative_to(ROOT / "tests/scenarios")]
    if scenarios != sorted(inventory["scenarios"]):
        raise GateError(f"scenario inventory mismatch: discovered {scenarios}")
    inputs = sorted({*production, *support, *tests, TOOLS / "run.py", TOOLS / "inventory.json",
                     *(ROOT / name for name in inventory["headers"]),
                     *(ROOT / "tests").rglob("*.h")})
    input_hashes = hashes(inputs)
    write_json("inputs.json", {"sha256": input_hashes, "inventory": inventory,
                              "compiler_version": run([*compiler, "--version"]).strip(),
                              "compile_flags": flags, "instrumentation_flags": metric_flags})

    obj_dir = OUTPUT / "objects"
    exe_dir = OUTPUT / "executables"
    prof_dir = OUTPUT / "profiles"
    log_dir = OUTPUT / "test-output"
    for directory in (obj_dir, exe_dir, prof_dir, log_dir):
        directory.mkdir()
    objects = []
    for number, path in enumerate(production + support):
        obj = obj_dir / f"{number:02}_{path.stem}.o"
        main_flag = ["-Dmain=mine_cartridge_main"] if rel(path) == "src/main.c" else []
        cmd = [*compiler, *flags, *metric_flags, *main_flag, "-c", rel(path), "-o", str(obj)]
        run(cmd)
        objects.append(str(obj))

    executables = []
    profiles = []
    programs = {}
    for number, path in enumerate(tests):
        name = f"{number:02}_{path.stem}"
        binary = exe_dir / name
        profile = prof_dir / f"{name}.profraw"
        run([*compiler, *flags, *metric_flags, rel(path), *objects, "-o", str(binary)])
        env = {**os.environ, "LLVM_PROFILE_FILE": str(profile)}
        stdout = run([str(binary)], output=log_dir / f"{name}.log", env=env)
        print(f"PASS {rel(path)}")
        if stdout:
            print(stdout.rstrip())
        executables.append(binary)
        profiles.append(profile)
        programs[name] = {"source": rel(path),
                          "executable_sha256": hashlib.sha256(binary.read_bytes()).hexdigest()}
    if hashes(inputs) != input_hashes:
        raise GateError("a recorded input changed during the run; rerun with stable inputs")
    write_json("executables.json", programs)
    return executables[0], profiles


def coverage(binary, profiles, inventory):
    cov = tool("llvm-cov", "MINE_LLVM_COV")
    profdata = tool("llvm-profdata", "MINE_LLVM_PROFDATA")
    write_json("versions.json", {"llvm_cov": run([*cov, "--version"]).strip(),
                                 "llvm_profdata": run([*profdata, "--version"]).strip()})
    if any(not path.is_file() or path.stat().st_size == 0 for path in profiles):
        raise GateError("an instrumented test did not produce a profile")
    profile = OUTPUT / "merged.profdata"
    run([*profdata, "merge", "-sparse", "-o", str(profile), *map(str, profiles)])
    baseline_out = run([*cov, "export", str(binary), "--empty-profile", "--summary-only"],
                       output=OUTPUT / "baseline.json")
    options = [str(binary), f"--instr-profile={profile}"]
    measured_out = run([*cov, "export", *options], output=OUTPUT / "coverage.json")
    baseline = cov_rows(json.loads(baseline_out))
    measured = cov_rows(json.loads(measured_out))
    result = check_counts(baseline, measured, inventory, enforce_threshold=False)
    write_json("gate.json", result)
    lines = ["Production module                   Executable lines     Branch outcomes"]
    lines.extend(report_row(name, row) for name, row in result["files"].items())
    lines.append(report_row("TOTAL", result["totals"]))
    summary = "\n".join(lines) + "\n"
    (OUTPUT / "summary.txt").write_text(summary)
    print(summary, end="")
    sources = list(result["files"])
    run([*cov, "export", *options, "--format=lcov", "--sources", *sources],
        output=OUTPUT / "coverage.lcov")
    run([*cov, "report", *options, "--show-branch-summary", "--sources", *sources],
        output=OUTPUT / "llvm-report.txt")
    run([*cov, "show", *options, "--show-branches=count", "--sources", *sources],
        output=OUTPUT / "llvm-lines.txt")
    check_counts(baseline, measured, inventory)
    print(f"PASS production coverage at {THRESHOLD}% line and branch thresholds")


def check_rejections():
    inventory = {"runtime": ["src/example.c"], "headers": [], "asset_data": [], "scenarios": ["example"]}
    full = {"count": 10, "covered": 10}
    low = {"count": 10, "covered": 8}
    none = {"count": 0, "covered": 0}
    valid = {"src/example.c": {measure: full for measure in MEASURES}}
    check_counts(valid, valid, inventory)
    check_asset_data("src/art.c", "static const int tiles[][8 * (4 / 2)] = {{0}};\nconst int count = 1;\n")
    tests = {
        "below line threshold": ("below", lambda: check_counts(
            valid, {"src/example.c": {"lines": low, "branches": full}}, inventory)),
        "below branch threshold": ("below", lambda: check_counts(
            valid, {"src/example.c": {"lines": full, "branches": low}}, inventory)),
        "missing source file": ("inventory mismatch", lambda: check_inventory(inventory, set())),
        "unlisted source file": ("inventory mismatch", lambda: check_inventory(
            inventory, {"src/example.c", "src/untested.c"})),
        "misclassified runtime file": ("source classification", lambda: check_inventory(
            {**inventory, "headers": ["src/hidden.c"]}, {"src/example.c", "src/hidden.c"})),
        "executable const asset": ("excluded asset data", lambda: check_asset_data(
            "src/hidden.c", "static const int tile = 1;\nstatic int executable(void) { return tile; }")),
        "missing mapping": ("absent", lambda: check_counts({}, {}, inventory)),
        "missing measurement": ("unmeasured", lambda: check_counts(valid, {}, inventory)),
        "empty branch denominator": ("empty production branches", lambda: check_counts(
            {"src/example.c": {"lines": full, "branches": none}},
            {"src/example.c": {"lines": full, "branches": none}}, inventory)),
        "dropped branches": ("denominator", lambda: check_counts(
            valid, {"src/example.c": {"lines": full, "branches": none}}, inventory)),
    }
    for name, (message, test) in tests.items():
        try:
            test()
        except GateError as error:
            if message not in str(error):
                raise
            print(f"PASS gate rejects {name}")
        else:
            raise GateError(f"gate accepted {name}")


def main():
    global OUTPUT
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--test-only", action="store_true", help="Run tests without instrumentation")
    modes.add_argument("--self-test", action="store_true", help="Check gate rejection cases")
    args = parser.parse_args()
    try:
        if args.self_test:
            check_rejections()
            return 0
        if args.test_only:
            OUTPUT = ROOT / "build/host-tests"
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        OUTPUT.mkdir(parents=True)
        inventory = load_inventory()
        binary, profiles = build_and_run(inventory, not args.test_only)
        if not args.test_only:
            coverage(binary, profiles, inventory)
    except (GateError, OSError, ValueError, KeyError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        if OUTPUT.is_dir() and not args.self_test:
            verdict_path = OUTPUT / "gate.json"
            verdict = json.loads(verdict_path.read_text()) if verdict_path.is_file() else {}
            write_json("gate.json", {**verdict, "passed": False, "failure": str(error)})
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
