#!/usr/bin/env python3
"""Rebuild the pinned Pit Books candidate or check its existing qualification outputs."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

EVIDENCE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_hash(path, expected):
    require(digest(path) == expected, f"SHA-256 differs for {path}")


def check_products(build, receipt):
    products = {}
    for name, proof in receipt["products"].items():
        expected = proof["clean"]
        target = build / name
        require(target.stat().st_size == expected["bytes"], f"Byte count differs for {name}")
        check_hash(target, expected["sha256"])
        products[name] = expected["sha256"]
    print(f"PASS {len(products)} candidate products")
    return products


def rebuild(checkout, scratch, receipt):
    manifest = EVIDENCE / receipt["source_manifest"]["name"]
    check_hash(manifest, receipt["source_manifest"]["sha256"])
    snapshot = scratch / "source"
    snapshot.mkdir()
    files = load(manifest)
    for name, expected in files.items():
        target = snapshot / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(checkout / name, target)
        check_hash(target, expected["sha256"])
    print(f"PASS {len(files)} source hashes", flush=True)
    with (scratch / "build.log").open("wb") as log:
        subprocess.run(receipt["command"], cwd=snapshot, stdout=log, stderr=subprocess.STDOUT,
                       check=True)
    check_products(snapshot / "mine/build/campaign", receipt)


def check_run_reports(checkout, records, expected_records, folder, report_key):
    require(records.keys() == expected_records.keys(), f"Report list differs for {folder.name}")
    for name, record in records.items():
        original = expected_records[name]
        require(record["source"] == original["source"], f"Source path differs for {name}")
        require(record["source_sha256"] == original["source_sha256"],
                f"Source hash differs for {name}")
        check_hash(checkout / record["source"], record["source_sha256"])
        check_hash(folder / record[report_key], record["sha256"])


def check_qualification(checkout, build, products):
    playtest = build / "playtest"
    campaign = load(playtest / "qualification.json")
    saved_campaign = load(EVIDENCE / "qualification.json")
    for key in saved_campaign.keys() - {"suites"}:
        require(campaign[key] == saved_campaign[key], f"Campaign report differs at {key}")
    for field, product in (("rom_sha256", "undertaking.gbc"), ("symbols_sha256", "undertaking.noi"),
                           ("volatile_sha256", "undertaking-volatile.gbc")):
        require(campaign[field] == products[product], f"Campaign report does not match {product}")
    check_run_reports(checkout, campaign["suites"], saved_campaign["suites"], playtest, "report")

    offline = load(playtest / "offline.json")
    saved_offline = load(EVIDENCE / "offline.json")
    require(offline["rom_sha256"] == products["undertaking.gbc"], "Offline ROM hash differs")
    require(offline["html_sha256"] == products["Undertaking.html"], "Offline player hash differs")
    require(not offline["page_errors"] and not offline["external_requests"],
            "Offline test records page errors or external requests")
    for field in ("totals", "mine_zoom", "journal", "previous_deed"):
        require(offline[field] == saved_offline[field], f"Offline report differs at {field}")
    reach = offline["reach_replays"]
    for field in ("boots", "identical_frame", "signed_records"):
        require(reach[field] == saved_offline["reach_replays"][field],
                f"Offline Reach report differs at {field}")

    album = load(playtest / "album-qa.json")
    require(album["passed"] and album["external_requests"] == 0, "Album checks failed")
    check_hash(build / "Playtest-Album.html", album["html_sha256"])

    codex_out = build / "codex-proof"
    codex = load(codex_out / "qualification.json")
    saved_codex = load(EVIDENCE / "codex-qualification.json")
    require(codex["build"].keys() == saved_codex["build"].keys(), "Codex build list differs")
    for name, expected in codex["build"].items():
        target = playtest / "sealed/run.json" if name == "run.json" else build / name
        check_hash(target, expected)
    check_run_reports(checkout, codex["checks"], saved_codex["checks"], codex_out, "log")
    require(codex["reports"].keys() == saved_codex["reports"].keys(), "Codex report list differs")
    for name, expected in codex["reports"].items():
        check_hash(codex_out / name, expected)
    print(f"PASS {len(campaign['suites'])} campaign suites, offline player, album, "
          f"and {len(codex['checks'])} Codex checks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    build_parser = commands.add_parser("rebuild", help="build in an existing empty scratch directory")
    build_parser.add_argument("scratch", type=Path)
    check_parser = commands.add_parser("check", help="verify a completed codex-qualify build")
    check_parser.add_argument("--build", type=Path, default=Path("mine/build/campaign"))
    check_parser.add_argument("--products-only", action="store_true")
    args = parser.parse_args()
    receipt = load(EVIDENCE / "clean-rebuild.json")
    checkout = args.checkout.resolve()
    try:
        if args.command == "rebuild":
            rebuild(checkout, args.scratch.resolve(), receipt)
        else:
            build = checkout / args.build
            products = check_products(build, receipt)
            if not args.products_only:
                check_qualification(checkout, build, products)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Verification failed. {error}\n")


if __name__ == "__main__":
    main()
