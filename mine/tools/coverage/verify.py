#!/usr/bin/env python3
"""Run the coverage CLI against failing fixtures and seeded runtime mutations."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
EVIDENCE = ROOT / "build/coverage-checks"
REQUIRED_CHECKS = {
    "low-branch-coverage", "low-line-coverage", "unlisted-runtime", "missing-runtime",
    "steam-distribution-mutation", "shaft-debit-mutation", "panel-skipped-phase-mutation",
    "tunnel-missing-roof-mutation", "defence-short-flight-mutation", "title-bypassed-mutation",
    "zoom-switch-cash-mutation",
}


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


def runtime_mutation(target, fixture, source_file, original, changed, name, expected):
    scripts = stage_runner(target)
    shutil.copytree(ROOT / "src", target / "src")
    shutil.copytree(ROOT / "tests/host", target / "tests/host",
                    ignore=shutil.ignore_patterns("*_test.c"))
    scenario = fixture if fixture.startswith("tests/scenarios/") else "tests/scenarios/interruption_test.c"
    for name_to_copy in {fixture, scenario, "tests/scenarios/scenario_checks.h"}:
        (target / name_to_copy).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name_to_copy, target / name_to_copy)
    inventory = json.loads((TOOLS / "inventory.json").read_text())
    inventory["scenarios"] = [scenario]
    (scripts / "inventory.json").write_text(json.dumps(inventory))
    path = target / source_file
    source = path.read_text()
    if source.count(original) != 1:
        raise RuntimeError(f"review and update {name} for {source_file}")
    path.write_text(source.replace(original, changed))
    verdict = run_rejection(target, name, expected)
    return {"source": source_file, "before": original, "after": changed, "verdict": verdict}


def source_hashes():
    paths = [path for path in (ROOT / "src").rglob("*") if path.is_file()]
    paths.extend(path for path in (ROOT / "tests").rglob("*")
                 if path.is_file() and (path.suffix == ".h" or path.name.endswith("_test.c")
                                        or (path.is_relative_to(ROOT / "tests/host") and path.suffix == ".c")))
    paths.extend((TOOLS / "run.py", TOOLS / "inventory.json", TOOLS / "verify.py"))
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(paths)}


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    inputs = source_hashes()
    receipt = EVIDENCE / "results.json"
    receipt.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix="mine-coverage-guards-") as folder:
        target = Path(folder)
        results = threshold_fixture(target / "thresholds")
        name = "steam-distribution-mutation"
        results[name] = runtime_mutation(
            target / name, "tests/scenarios/interruption_test.c", "src/sim.c",
            "if (!mine_sim.steam_service) mine_sim.power = 0;",
            "if (!mine_sim.steam_service) mine_sim.power |= 0u;", name,
            ["orders-refused", "inject steam=0 freight=1", "check_lift"],
        )
        name = "shaft-debit-mutation"
        results[name] = runtime_mutation(
            target / name, "tests/scenarios/development_test.c", "src/sim.c",
            "    sim_spend(cost);\n    if (kind == B_ARMOURED_LIFT)",
            "    if (kind != B_SINK) sim_spend(cost);\n    if (kind == B_ARMOURED_LIFT)", name,
            ["pilot-exhausted-and-settled", "state->cash == cash - price"],
        )
        name = "panel-skipped-phase-mutation"
        results[name] = runtime_mutation(
            target / name, "tests/host/panel_model_test.c", "src/fsm.def",
            "MINE_PANEL_SEED, MINE_PANEL_ADVANCE, MINE_PANEL_UNFOLD",
            "MINE_PANEL_SEED, MINE_PANEL_ADVANCE, MINE_PANEL_EXPAND", name,
            ["panel_model_test", "Assertion"],
        )
        name = "tunnel-missing-roof-mutation"
        # Darwin prints "function name" and glibc prints a C signature.
        # Match the file, function and failed assertion on either host.
        results[name] = runtime_mutation(
            target / name, "tests/scenarios/free_tunnels_test.c", "src/world.c",
            "if (!rock(world_terrain_cells[y - 2u][x])) {",
            "if (0u && !rock(world_terrain_cells[y - 2u][x])) {", name,
            ["free_tunnels_test.c", "refuse_cut", "Assertion", "sim_build_reason(x, y, B_TUNNEL) == reason"],
        )
        name = "defence-short-flight-mutation"
        results[name] = runtime_mutation(
            target / name, "tests/defence_fx_test.c", "src/sim_combat.c",
            "machine->timer = SHOT_FLIGHT_TICKS;",
            "machine->timer = SHOT_FLIGHT_TICKS - 1u;", name,
            ["defence_fx_test.c", "attack_and_render", "Assertion", "machine->timer == 2"],
        )
        name = "title-bypassed-mutation"
        results[name] = runtime_mutation(
            target / name, "tests/scenarios/interruption_test.c", "src/game.c",
            "    ui_title_init();", "    ui_init();", name,
            ["interruption_test", "ui.mode == MINE_MODE_TITLE"],
        )
        name = "zoom-switch-cash-mutation"
        results[name] = runtime_mutation(
            target / name, "tests/scenarios/zoom_flow_test.c", "src/ui.c",
            "        if (zoom_request_scale(destination_scale(), ui.x, ui.y)) {",
            "        if (zoom_request_scale(destination_scale(), ui.x, ui.y)) {\n"
            "            ((SimState *)sim_state())->cash--;", name,
            ["zoom_flow_test", "memcmp(&left->sim, &right->sim"],
        )
        if source_hashes() != inputs:
            raise RuntimeError("verification inputs changed during run; rerun with stable inputs")
        results["input_sha256"] = inputs
        receipt.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        sys.exit(1)
