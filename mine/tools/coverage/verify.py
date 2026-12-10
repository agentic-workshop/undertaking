#!/usr/bin/env python3
"""Run the coverage CLI against failing fixtures and a seeded runtime mutation."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
EVIDENCE = ROOT / "build/coverage-checks"


def stage_runner(target):
    scripts = target / "tools/coverage"
    scripts.mkdir(parents=True)
    shutil.copy2(TOOLS / "run.py", scripts / "run.py")
    return scripts


def run_rejection(target, name, expected):
    result = subprocess.run([sys.executable, str(target / "tools/coverage/run.py")], cwd=target,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (EVIDENCE / f"{name}.log").write_text(result.stdout)
    verdict = json.loads((target / "build/coverage/gate.json").read_text())
    if result.returncode != 1 or verdict["passed"] or not all(marker in result.stdout for marker in expected):
        raise RuntimeError(f"{name}: wrong result; inspect {EVIDENCE / (name + '.log')}")
    print(f"PASS coverage CLI rejected {name}")
    return verdict


def threshold_fixture(target):
    scripts = stage_runner(target)
    for directory in ("src", "tests/scenarios"):
        (target / directory).mkdir(parents=True)
    source = target / "src/fixture.c"
    test = target / "tests/scenarios/fixture_test.c"
    inventory = {"runtime": ["src/fixture.c"], "headers": [], "asset_data": [],
                 "scenarios": ["tests/scenarios/fixture_test.c"]}
    (scripts / "inventory.json").write_text(json.dumps(inventory))
    source.write_text("int order(int stock) { return stock ? 1 : -1; }\n")
    test.write_text("#include <assert.h>\nint order(int);\n"
                    "int main(void) { assert(order(2) == 1); return 0; }\n")
    raw = {}
    raw["low-branch-coverage"] = run_rejection(target, "low-branch-coverage", ["below 90% (branches: 1/2)"])

    with source.open("a") as change:
        change.write("int unexercised(void) {\n    return 2;\n}\n")
    test.write_text("#include <assert.h>\nint order(int);\n"
                    "int main(void) { assert(order(2) == 1 && order(0) == -1); return 0; }\n")
    raw["low-line-coverage"] = run_rejection(target, "low-line-coverage", ["below 90% (lines:"])
    (target / "src/unlisted.c").write_text("int other(void) { return 0; }\n")
    raw["unlisted-runtime"] = run_rejection(target, "unlisted-runtime", ["unlisted: ['src/unlisted.c']"])
    (target / "src/unlisted.c").unlink()
    source.unlink()
    raw["missing-runtime"] = run_rejection(target, "missing-runtime", ["missing: ['src/fixture.c']"])
    return raw


def steam_mutation(target):
    scripts = stage_runner(target)
    shutil.copytree(ROOT / "src", target / "src")
    shutil.copytree(ROOT / "tests/host", target / "tests/host")
    (target / "tests/scenarios").mkdir()
    scenario = "tests/scenarios/interruption_test.c"
    for name in (scenario, "tests/scenarios/scenario_checks.h"):
        shutil.copy2(ROOT / name, target / name)
    inventory = json.loads((TOOLS / "inventory.json").read_text())
    inventory["scenarios"] = [scenario]
    (scripts / "inventory.json").write_text(json.dumps(inventory))
    original = "if (!mine_sim.steam_service) mine_sim.power = 0;"
    changed = "if (!mine_sim.steam_service) mine_sim.power |= 0u;"
    path = target / "src/sim.c"
    source = path.read_text()
    if source.count(original) != 1:
        raise RuntimeError("review and update the steam-distribution mutation for src/sim.c")
    path.write_text(source.replace(original, changed))
    verdict = run_rejection(target, "steam-distribution-mutation",
                            ["orders-refused", "inject steam=0 freight=1", "check_lift"])
    return {"source": "src/sim.c", "before": original, "after": changed, "verdict": verdict}


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    receipt = EVIDENCE / "results.json"
    receipt.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix="mine-coverage-guards-") as folder:
        target = Path(folder)
        results = threshold_fixture(target / "thresholds")
        results["steam-distribution-mutation"] = steam_mutation(target / "mutation")
        receipt.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        sys.exit(1)
