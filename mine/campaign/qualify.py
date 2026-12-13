#!/usr/bin/env python3
"""Run the cartridge checks against one linked ROM and its symbols.

Each suite writes a report next to its own unscaled emulator captures. A
selected replay can be rerun with the suite name as a positional argument.
Only a complete pass writes the combined qualification index.
"""
import importlib.util
import json
import sys
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

# A spawned worker inherits the parent’s replay helpers on sys.path.
# Resolve this campaign's playtest.py before tools/replay/playtest.py.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from playtest import BUILD, MINE, ROM, ROOT, digest, inspect

PROOFS = MINE.parent / "acceptance" / "undertaking-campaign"
REACH = MINE.parent / "acceptance" / "undertaking-reach"
EXCHANGE = MINE.parent / "acceptance" / "undertaking-exchange"
# Name, source module, report path relative to the playtest root.
SUITES = {
    "deep": (ROOT / "deep_test.py", "deep/pad.json"),
    "capital": (REACH / "campaign/capital.py", "capital/capital.json"),
    "saturation": (REACH / "rail/saturation.py", "saturation/saturation.json"),
    "campaign": (ROOT / "playtest.py", "campaign.json"),
    "sprites": (ROOT / "sprite_test.py", "sprites/qualification.json"),
    "camera": (ROOT / "camera_test.py", "camera/qualification.json"),
    "chord": (ROOT / "chord_test.py", "chord/qualification.json"),
    "passages": (ROOT / "passage_test.py", "passages/passages.json"),
    "epilogues": (ROOT / "epilogue_test.py", "epilogues/epilogues.json"),
    "weather": (ROOT / "weather_test.py", "weather/weather.json"),
    "industrial": (ROOT / "industrial_test.py", "industrial/industrial.json"),
    "playtests": (PROOFS / "playtests/regression.py", "regression/regression.json"),
    "country": (PROOFS / "country/country_replay.py", "country-replay/country.json"),
    "journal": (PROOFS / "journal/journal_replay.py", "journal/journal.json"),
    "portraits": (ROOT / "portrait_test.py", "portraits/portraits.json"),
    "risk": (ROOT / "risk_test.py", "risk/risk.json"),
    "lending": (ROOT / "lending_test.py", "lending/lending.json"),
    "returns": (ROOT / "return_test.py", "returns/returns.json"),
    "score": (ROOT / "audio_test.py", "score/score.json"),
    "foundry": (PROOFS / "foundry/graphics.py", "foundry/graphics.json"),
    "workshop": (ROOT / "workshop_test.py", "workshop/workshop.json"),
    "pages": (ROOT / "pages_test.py", "pages/pages.json"),
    "maps": (REACH / "replays/maps.py", "maps/maps.json"),
    "rail": (REACH / "rail/commission.py", "rail/commission.json"),
    "frontier": (REACH / "frontier/enterprise.py", "frontier/enterprise.json"),
    "streets": (REACH / "town/neighbourhoods.py", "streets/neighbourhoods.json"),
    "panorama": (REACH / "town/panorama.py", "panorama/panorama.json"),
    "tutorial": (ROOT / "tutorial_test.py", "tutorial/tutorial.json"),
    "route": (ROOT / "route_test.py", "route/route.json"),
    "approach": (ROOT / "approach_test.py", "approach/approach.json"),
    "tenders": (ROOT / "tenders_test.py", "tenders/tenders.json"),
    "counter": (EXCHANGE / "counter/orders.py", "counter/counter.json"),
    "recovery": (EXCHANGE / "city/recovery.py", "recovery/recovery.json"),
    "restart": (EXCHANGE / "restart/check.py", "restart/restart.json"),
    "mishap": (ROOT / "mishap_test.py", "mishap/mishap.json"),
    "opening": (PROOFS / "opening/prompts.py", "opening/prompts.json"),
    "continuity": (ROOT / "continuity_test.py", "continuity/continuity.json"),
    "playback": (ROOT / "playback.py", "deep/reproduction.json"),
}


def run(name, output, hashes):
    script, report = SUITES[name]
    path = output / report
    folder = path.parent
    folder.mkdir(parents=True, exist_ok=True)
    assert (digest(ROM), digest(ROM.with_suffix(".noi"))) == hashes, "Cartridge changed during the run"
    spec = importlib.util.spec_from_file_location("suite_" + name, script)
    source = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = source
    spec.loader.exec_module(source)
    if name == "playback":
        evidence = source.replay(ROM, folder)
    elif name == "continuity":
        evidence = source.qualify(folder, output / "deep")
    else:
        evidence = source.qualify(folder)
    assert (digest(ROM), digest(ROM.with_suffix(".noi"))) == hashes
    assert evidence.setdefault("rom_sha256", hashes[0]) == hashes[0]
    path.write_text(json.dumps(evidence, indent=2) + "\n")
    return dict(report=report, sha256=digest(path), source=script.relative_to(MINE.parent).as_posix(),
                source_sha256=digest(script))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable the cartridge checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=BUILD / "playtest")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--keep-going", action="store_true", help="Report every independent failure")
    parser.add_argument("suites", nargs="*", metavar="suite", help=", ".join(SUITES))
    args = parser.parse_args()
    chosen = args.suites or list(SUITES)
    if set(chosen) - SUITES.keys() or len(set(chosen)) != len(chosen):
        parser.error("Choose distinct suites from " + ", ".join(SUITES))
    report = inspect()
    hashes = report["rom_sha256"], report["symbols_sha256"]
    root = args.out.resolve()
    results = {}
    failed = []
    print("Testing", hashes[0], flush=True)
    # Queue the independent playback and hands-off branches only after
    # the original deep-shaft tape has been closed and verified.
    after = {"continuity", "playback"} if "deep" in chosen else set()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(run, name, root, hashes): name for name in chosen if name not in after}
        while pending:
            job = next(as_completed(pending))
            name = pending.pop(job)
            try:
                results[name] = job.result()
            except Exception:
                print("FAILED", name, flush=True)
                if args.keep_going:
                    import traceback
                    traceback.print_exc()
                    failed.append(name)
                    continue
                for other in pending:
                    other.cancel()
                raise
            print("PASS", name, flush=True)
            if name == "deep":
                for child in chosen:
                    if child in after:
                        pending[pool.submit(run, child, root, hashes)] = child
    if failed:
        raise SystemExit("Failed suites: " + ", ".join(failed))
    if set(results) == SUITES.keys():
        report["suites"] = {name: results[name] for name in SUITES}
        (root / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", len(results), "suites", flush=True)


if __name__ == "__main__":
    main()
