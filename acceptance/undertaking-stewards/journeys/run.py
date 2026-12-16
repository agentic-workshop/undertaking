#!/usr/bin/env python3
"""Run the Undertaking’s goal journeys on an exact linked cartridge."""

from argparse import ArgumentParser
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
sys.dont_write_bytecode = True
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from driver import Journey, Mismatch, digest
from routes import SCENARIOS
import itinerary

CHECKPOINTS = {
    "51A7-shift-22-first-vote.sav": "359e68eac34858546900e491ad1168b27905c4553f57010aba55534cc93f93d1",
    "a-spare-hand.sav": "693b6ae3b29008b4bdc39762be555172cda60149dd884303e4921d5c2cf316f6",
    "51A7-shift-33-before-the-rite.sav": "38d8f31a8f175efefd1c952e43827672539e5970e29bcea0ddd1efe9ff16ab6f",
    "a-house-patent.sav": "56a5109f45d310613b5de5d3c43966562a12a0475b37d7d7e2b7b029a6d0ca9a",
    "a-second-mine.sav": "e358e69b0d0881297b5c97ad21aebac1965bf651d76e303ed6b890118bdff18d",
    "back-from-town.sav": "f90444e77861146c5fc613ae0f7f2d221b1095ae44209b9f7a771514f9fd8a2a",
    "four-ore-sold.sav": "202432f24eda3e74081697726643fe6630cde441c349dfa69313e86354cfb744",
    "glass-for-white-stair.sav": "882e445073f287e56f06a98c951bd0fea3172deae01a8068eeb37713f88b74bd",
    "the-widows-claim.sav": "57adc47a7c81c3d4615802cd4e37a576c71b3298f69d48749b0a8a6ca2437c8a",
    "two-quiet-watches.sav": "0756482734980c05e615650a70068c0d309710f3dc10d1f0f6eabeabe733c913",
    "undertaking-public-council.sav": "d8ecd8fbf024b5d0ec372dfb297c045fc9be78c6b690cfb804654194e7a3e8a0",
    "undertaking-vacancy.sav": "26b99e32a56315cd3c9b8563db0c73855692f0b6e4ba71d5bd401f76d6b4cae5",
}


def negative_fixtures(rom, output, provenance):
    """Prove that a broken route halts before the next milestone can send input."""
    fixture = SCENARIOS["earn-the-red-abbey-lease"].checkpoint

    def mistyped_choice(journey):
        journey.choose("PG_WORKS", 0, "WORKS", label="Redeem a free manor")

    def impossible_goal(journey):
        journey.check("Impossible House balance", 1000, journey.game.r("cash"))

    cases = (
        ("wrong-choice", mistyped_choice, "Exactly one printed choice"),
        ("wrong-goal", impossible_goal, "Impossible House balance"),
    )
    results = {}
    for name, reject, prediction in cases:
        folder = output / "negative" / name
        journey = Journey(folder, rom, fixture)
        journey.report.update(provenance, journey=name, expected_failure=prediction)
        journey.boot(journey.battery)
        error = None
        try:
            with journey.step("resume-known-save", "Resume the $51 Nine Bells journal"):
                journey.game.key("a", "RESUME")
                journey.game.pick("OP_LOAD")
                journey.check("Known House balance", 51, journey.game.r("cash"))
            with journey.step("reject-the-incorrect-step", "Try a wrong route or an impossible expected result"):
                reject(journey)
            with journey.step("must-not-run", "Detect any continuation after the expected failure"):
                journey.game.key("select", "DESK")
        except (AssertionError, RuntimeError) as caught:
            error = caught
        journey.finish(error)
        failure = journey.report.get("failure", {})
        last = journey.report["steps"][-1]
        passed = (
            failure.get("assertion") == prediction
            and last["id"] == "reject-the-incorrect-step"
            and last["first_input"] == last["next_input"]
            and journey.report["checkpoint_unchanged"]
            and (folder / failure["lcd"]["path"]).is_file()
        )
        results[name] = dict(passed=passed, report=f"negative/{name}/report.json")
        print(f'{"PASS" if passed else "FAIL"} negative fixture {name}', flush=True)
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--journey", choices=SCENARIOS, action="append")
    parser.add_argument("--self-test", action="store_true", help="Also verify rejection of deliberately wrong routes")
    args = parser.parse_args()
    symbols = args.rom.with_suffix(".noi")
    if not (args.rom.is_file() and symbols.is_file()):
        parser.error("Supply a linked ROM with its matching adjacent .noi symbols")
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    if args.journey and len(args.journey) != len(set(args.journey)):
        parser.error("Each journey may be selected once")

    contracts = itinerary.read()
    if contracts.keys() != SCENARIOS.keys():
        parser.error(f"Missing scenarios or itineraries {sorted(contracts.keys() ^ SCENARIOS.keys())}")
    provenance = dict(itineraries_sha256=digest(itinerary.TABLE.read_bytes()), rom_sha256=digest(args.rom.read_bytes()), symbols_sha256=digest(symbols.read_bytes()),
                      emulator="PyBoy", emulator_version=version("pyboy"))
    results = {}
    for name in args.journey or SCENARIOS:
        scenario = SCENARIOS[name]
        journey = Journey(args.out / name, args.rom, scenario.checkpoint, scenario.game_type, contracts[name])
        journey.report.update(provenance, journey=name, goal=scenario.goal, actor=scenario.actor,
                              initial_conditions=scenario.setup)
        error = None
        try:
            if scenario.checkpoint:
                expected = CHECKPOINTS.get(scenario.checkpoint.name)
                seen = journey.report["checkpoint_sha256"]
                if expected != seen:
                    raise Mismatch("Archived checkpoint hash", expected, seen)
            journey.boot(journey.battery)
            scenario.play(journey)
        except (AssertionError, RuntimeError, ValueError, KeyError, IndexError) as caught:
            error = caught
        passed = journey.finish(error)
        results[name] = dict(passed=passed, steps=len(journey.report["steps"]),
                             pad_events=len(journey.report["pad"]), report=f"{name}/report.json")
        print(f'{"PASS" if passed else "FAIL"} {name} ({journey.current})', flush=True)
        if not passed:
            print(str(error), flush=True)
    negatives = negative_fixtures(args.rom, args.out, provenance) if args.self_test else {}
    passed = all(result["passed"] for result in (*results.values(), *negatives.values()))
    summary = dict(provenance, journeys=results, negative_fixtures=negatives, passed=passed)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
