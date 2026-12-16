#!/usr/bin/env python3
"""Qualify Build 002, or run just the controller journeys with --flows."""

from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAV = HERE / "navigation"
sys.path.insert(0, str(HERE / "journeys"))
import evidence
spec = spec_from_file_location("edition", HERE.parent / "undertaking-edition/verify.py")
edition = module_from_spec(spec)
spec.loader.exec_module(edition)

CHECKPOINTS = ("early", "staff", "civic")
TRACES = ("risk", "rail", "ride", "exchange", "city", "chapel", "codex", "system",
          "patrol-receipt", "awakening", "freight", "terminal")
FLOWS = ("journeys", "repayments", "repairs", "patrol", "instruction", "paths", "field-path", "model-tests", "itinerary-tests", "ledger-tests", "blind")
PY = [sys.executable, "-B"]


def jobs(out, chromium=None):
    """Keep the previous release checks. Replace its retired patrol detour."""
    tasks = edition.jobs(out, chromium)
    rom = out / "undertaking.gbc"
    for name, script, summary in (
        ("journeys", "journeys/run.py", "summary.json"),
        ("repayments", "journeys/repayments.py", "report.json"),
        ("repairs", "navigation/repairs/replay.py", "report.json"),
        ("patrol", "navigation/patrol/replay.py", "report.json"),
        ("instruction", "instruction/replay.py", "verdict.json"),
        ("blind", "playtests/replay.py", "report.json"),
    ):
        args = PY + [HERE / script, "--rom", rom, "--out", out / name]
        if name == "journeys":
            args.append("--self-test")
        tasks[name] = (args, [out / name / summary])
    tasks["paths"] = (PY + [NAV / "observe/journeys.py", "--rom", rom, "--output", out / "paths"],
                      [out / "paths" / name / "report.json" for name in TRACES])
    field = out / "paths/field"
    tasks["field-path"] = (PY + [NAV / "observe/field.py", "--rom", rom, "--output", field],
                           [field / "report.json"])
    tasks["itinerary-tests"] = (PY + [HERE / "journeys/test_itinerary.py"], [])
    tasks["ledger-tests"] = (PY + [HERE / "journeys/test_ledger.py"], [])
    tasks["model-tests"] = (PY + [NAV / "model/test_check.py"], [])
    tasks["planner"] = (["sh", HERE / "planner/check.sh"], [])
    for checkpoint in CHECKPOINTS:
        name = "observe-" + checkpoint
        tasks[name] = (PY + [NAV / "observe/sweep.py", "--rom", rom, "--output", out / name,
                              "--checkpoint", checkpoint, "--families"], [out / name / "report.json"])
    return tasks


def inspect(label, path, expected):
    digest = edition.inspect_report(label, path, expected)
    if label not in FLOWS and not label.startswith("observe-"):
        return digest
    data = json.loads(path.read_bytes())
    folder = path.parents[2 if label in ("paths", "field-path") else 1]
    symbols = edition.digest(folder / "undertaking.noi")
    assert data.get("symbols_sha256", data.get("noi_sha256")) == symbols, f"{label} symbols"
    if label == "journeys":
        evidence.inspect(path.parent)
    elif label == "repayments":
        evidence.check_repayments(path.parent)
    elif label == "blind":
        assert data["passed"] and set(data["routes"]) == {
            "steward", "patrol-local", "patrol-travel", "patrol-checks", "patrol-prefund",
            "loan-offers", "loan-control",
        }
        for name, route in data["routes"].items():
            assert route["pad_sha256"] == edition.digest(HERE / "playtests" / (name + ".pad"))
            assert route["checks"] and all(c["passed"] and c["seen"] == c["expected"]
                                           if c["check"] != "cartridge text"
                                           else c["passed"] and c["expected"].casefold() in c["seen"].casefold()
                                           for c in route["checks"])
            for capture in route["captures"].values():
                assert edition.digest(path.parent / name / capture["lcd"]) == capture["sha256"]
    elif label in ("paths", "field-path"):
        assert data["journey"] == path.parent.name and data["edges"] and data["checks"]
        assert all(row["passed"] for row in data["checks"]), data["journey"]
    elif label.startswith("observe-"):
        assert data["queue_closed"] and data["families"] and data["edges"]
    elif label == "instruction":
        assert set(data["passed"]) == {"appoint", "standing", "cold-resume", "legacy-on-candidate"}
    elif label in ("patrol", "repairs"):
        assert data["passed"] and data["runs"]
        if label == "patrol":
            safety = data["runs"]["safer-mining"]
            assert safety["observed"] == dict(cancel_restores_plan_selection_and_state_on_both_tabs=True,
                                            paid_for_vault=18, paid_for_patrol=12, remaining_house_cash=11)
            assert {"safer-mining-0-quote", "safer-mining-1-quote", "patrol-hired-with-vault",
                    "service-points-to-patrols-and-works", "pay-chest-vault-built"} <= safety["captures"].keys()
            for name, run in data["runs"].items():
                assert edition.digest(evidence.local(ROOT, run["checkpoint"])) == run["checkpoint_sha256"]
                for item, capture in run["captures"].items():
                    evidence.check_capture(path.parent, dict(path=f"{name}/{item}.png", sha256=capture["sha256"]), name)
    return digest


def challenge_receipts(out, rom):
    """A bad result or changed controller tape must fail even after a good replay."""
    rejected = []
    # Change isolated copies only. Never mutate the developer's captured game.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(out / "undertaking.noi", root / "undertaking.noi")
        for key in ("patrol", "repayments"):
            shutil.copytree(out / key, root / key)
            inspect(key, root / key / "report.json", rom)

        def reject(label, key, relative, alter):
            path = root / key / relative
            original = path.read_bytes()
            changed = alter(original)
            assert changed != original, label
            path.write_bytes(changed)
            try:
                inspect(key, root / key / "report.json", rom)
            except (AssertionError, ValueError):
                rejected.append(label)
            else:
                raise AssertionError(f"Accepted {label}")
            finally:
                path.write_bytes(original)

        def wrong_cost(raw):
            data = json.loads(raw)
            data["runs"]["safer-mining"]["observed"]["paid_for_patrol"] += 1
            return json.dumps(data).encode()

        def wrong_return(raw):
            data = json.loads(raw)
            order = next(item for item in data["runs"]["simultaneous-wait"]["orders"] if item["family_payments"])
            order["family_payments"][0]["profit"] = order["house_cash_change"]
            return json.dumps(data).encode()

        reject("patrol-charge", "patrol", "report.json", wrong_cost)
        reject("missing-patrol-pixels", "patrol", "safer-mining/patrol-hired-with-vault.png", lambda b: b[:-1])
        reject("house-change-as-profit", "repayments", "report.json", wrong_return)
        reject("altered-input", "repayments", "simultaneous-wait/controller-session-1.json", lambda b: b + b" ")
        reject("damaged-report-image", "repayments", "four-family-wait/four-family-repayments-restored.png",
               lambda b: b[:-2])
    return rejected


def prove(argv):
    """Use independently explored routes to measure the goal tests on the same ROM."""
    ap = ArgumentParser(description=prove.__doc__)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--source-root", default=ROOT, type=Path)
    ap.add_argument("--signed", type=Path, help="Also compare to an exported signed release model and draw the atlas")
    ap.add_argument("--flows", action="store_true", help="Use targeted routes alone during development")
    args = ap.parse_args(argv)
    out = args.out.resolve()
    rom = edition.digest(out / "undertaking.gbc")
    reports = [out / "paths" / name / "report.json" for name in (*TRACES, "field")]
    if not args.flows:
        for group in ("sweep", "observe"):
            reports.extend(out / f"{group}-{key}/report.json" for key in CHECKPOINTS)
    inspect("journeys", out / "journeys/summary.json", rom)
    protection = inspect("patrol", out / "patrol/report.json", rom)
    payments = inspect("repayments", out / "repayments/report.json", rom)
    rejected = challenge_receipts(out, rom)
    alternatives = out / "blind/report.json"
    inspect("blind", alternatives, rom)
    for path in reports:
        inspect("paths" if path.parents[1].name == "paths" else path.parent.name, path, rom)
    target = out / ("flow-proof" if args.flows else "proof")
    target.mkdir(exist_ok=True)
    independent = target / "independent.json"
    check = NAV / "model/check.py"
    base = [check, "build", "--build", "candidate", "--source-root", args.source_root,
            "--rom-sha256", rom]
    subprocess.run(PY + base + ["--output", independent, *reports], check=True)
    subprocess.run(PY + [HERE / "journeys/conformance.py", "--journeys", out / "journeys",
                         "--reference", independent, "--source-root", args.source_root, "--out", target], check=True)
    goal_files = []
    summary = json.loads((out / "journeys/summary.json").read_bytes())
    for row in summary["journeys"].values():
        path = out / "journeys" / row["report"]
        goal_files.extend(path.parent / rel for rel in json.loads(path.read_bytes())["controller_reports"])
    candidate = target / "candidate.json"
    subprocess.run(PY + base + ["--output", candidate, *reports, *goal_files], check=True)
    additional = []
    if not args.flows:
        pairs = target / "projections"
        subprocess.run(PY + [NAV / "repairs/projections.py", "--model", candidate,
                             "--rom", out / "undertaking.gbc", "--out", pairs], check=True)
        additional = ["--projections", pairs / "report.json"]
    if args.signed:
        pair = ["--signed", args.signed.resolve(), "--candidate", candidate]
        subprocess.run(PY + [check, "compare", *pair, "--output", target / "comparison.json"], check=True)
        subprocess.run(PY + [NAV / "atlas/build_atlas.py", *pair, *additional, "--output", target / "index.html"], check=True)
    subprocess.run(PY + [HERE / "journeys/review/build_book.py", "--journeys", out / "journeys",
                         "--conformance", target / "conformance.json", "--alternatives", alternatives,
                         "--output", target / "Player-Journeys.html"],
                   check=True)
    files = ("independent.json", "goal-model.json", "candidate.json", "conformance.json", "coverage.md",
             "Player-Journeys.html")
    if additional:
        files += ("projections/report.json",)
    if args.signed:
        files += ("comparison.json", "index.html")
    certificate = dict(rom_sha256=rom, symbols_sha256=edition.digest(out/"undertaking.noi"),
                       observed_reports=len(reports), objective_sessions=len(goal_files),
                       scope="journeys" if args.flows else "six sweeps and journeys",
                       comparison_sha256=edition.digest(args.signed) if args.signed else None,
                       alternatives_sha256=edition.digest(alternatives), repayments_sha256=payments,
                       patrol_sha256=protection, rejected_receipts=rejected,
                       files={name: edition.digest(target/name) for name in files})
    (target / "manifest.json").write_text(json.dumps(certificate, indent=2) + "\n")
    print("Controller proof saved in", target)


def review(argv):
    """Replay all goal tapes in the offline player. Check the book and any atlas on desktop and phone."""
    ap = ArgumentParser(description=review.__doc__)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--flows", action="store_true", help="Use the shorter flow-proof evidence set")
    ap.add_argument("--chromium", type=Path)
    args = ap.parse_args(argv)
    out = args.out.resolve()
    proof = out / ("flow-proof" if args.flows else "proof")
    manifest = json.loads((proof / "manifest.json").read_bytes())
    assert manifest["rom_sha256"] == edition.digest(out / "undertaking.gbc")
    assert manifest["symbols_sha256"] == edition.digest(out / "undertaking.noi")
    for name, checksum in manifest["files"].items():
        assert edition.digest(proof / name) == checksum, f"Proof changed: {name}"
    journeys = out / "journeys"
    assert manifest["alternatives_sha256"] == inspect("blind", out / "blind/report.json", manifest["rom_sha256"])
    assert manifest["patrol_sha256"] == inspect("patrol", out / "patrol/report.json", manifest["rom_sha256"])
    assert manifest["repayments_sha256"] == inspect("repayments", out / "repayments/report.json", manifest["rom_sha256"])
    evidence.inspect(journeys)
    model = json.loads((proof / "conformance.json").read_bytes())
    assert model["journey_summary_sha256"] == edition.digest(journeys / "summary.json")
    for name, checksum in model["reports_sha256"].items():
        assert edition.digest(journeys / name / "report.json") == checksum, name

    target = proof / "browser"
    target.mkdir(exist_ok=True)
    flags = ["--chromium", args.chromium.resolve()] if args.chromium else []
    scripts = HERE / "journeys/review"
    subprocess.run(PY + [scripts / "verify_player.py", "--html", out / "Undertaking.html",
                         "--journeys", journeys, "--out", target / "player", *flags], check=True)
    player = json.loads((target / "player/report.json").read_bytes())
    assert player["verdict"] == "pass"
    subprocess.run(PY + [scripts / "verify_receipts.py", "--qa", out, "--out", target / "receipts",
                         *flags], check=True)
    reports = ["player/report.json", "receipts/report.json"]

    def browser_check(script, name, page, extra=()):
        result = subprocess.run(PY + [script, proof / page, *extra, "--screenshots", target / name,
                                      *flags], check=True, stdout=subprocess.PIPE)
        record = json.loads(result.stdout)
        assert not record["http_requests"]
        if name == "book":
            assert record["offline_case_notes"] and record["blind_cases"] == len(model["reports_sha256"])
            assert record["comparison_panels"] == 2
        record["html_sha256"] = edition.digest(proof / page)
        (target / (name+".json")).write_text(json.dumps(record, indent=2) + "\n")
        reports.append(name + ".json")
        print("PASS offline", page)

    browser_check(scripts / "verify_book.py", "book", "Player-Journeys.html", ("--journeys", journeys))
    if "index.html" in manifest["files"]:
        browser_check(NAV / "atlas/verify_atlas.py", "atlas", "index.html")
    certificate = dict(rom_sha256=manifest["rom_sha256"], html_sha256=player["html_sha256"], verdict="pass",
                       proof_sha256=edition.digest(proof / "manifest.json"),
                       reports={p: edition.digest(target / p) for p in reports})
    (target / "verification.json").write_text(json.dumps(certificate, indent=2) + "\n")
    print("Browser checks saved in", target)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    argv = sys.argv[1:]
    if argv in (["-h"], ["--help"]):
        print(__doc__ + "\n\n"
              "  --flows --out DIR      Run goals, repayments, patrol, steward, return and model tests.\n"
              "                         Build the journey book and transition proof in DIR/flow-proof.\n"
              "  --flows --browser      Also replay the pad inputs and check the book in Chromium.\n"
              "  review --out DIR       Check a finished proof in Chromium. Add --flows for a fast run.\n"
              "  --out DIR              Run the full cartridge and browser suite.\n"
              "  prove --out DIR        Check full exploration against goal scripts after a complete run.\n"
              "  prove --help           List options for comparison with another cartridge.\n")
    if argv and argv[0] == "review":
        review(argv[1:])
    elif argv and argv[0] == "prove":
        prove(argv[1:])
    else:
        quick = "--flows" in argv
        run_browser = "--browser" in argv
        if run_browser:
            argv.remove("--browser")
            if not quick:
                raise SystemExit("Use --browser with --flows or run review after a full proof.")
        if quick:
            if any(flag in argv for flag in ("--only", "--except-for")):
                raise SystemExit("Choose --flows or an explicit suite list.")
            argv.remove("--flows")
            argv.extend(("--only", *FLOWS))
        edition.main(argv, job_factory=jobs, inspect=inspect)
        if quick:
            p = ArgumentParser(add_help=False)
            p.add_argument("--out", required=True)
            p.add_argument("--chromium")
            args, rest = p.parse_known_args(argv)
            prove(["--out", args.out, "--flows"])
            if run_browser:
                flags = ["--chromium", args.chromium] if args.chromium else []
                review(["--out", args.out, "--flows", *flags])
