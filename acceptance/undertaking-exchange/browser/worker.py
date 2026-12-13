#!/usr/bin/env python3
"""Replay a verified Exchange trace on the local production worker."""
from argparse import ArgumentParser
import json
from pathlib import Path
from shutil import which
import sys

from playwright.sync_api import sync_playwright

from exchange_pad import DEED, DEED_SHA, ROOT, exercise, profiles
from player_test import sha

sys.path.insert(0, str(ROOT / "acceptance/undertaking-campaign/site"))
from browser import PLAYER, ROM, loopback, open_worker


def check(args):
    evidence = json.loads((args.consumer / "browser.json").read_bytes())
    pad = (args.consumer / "pad.json").read_bytes()
    deed = DEED.read_bytes()
    assert (evidence["rom_sha256"], evidence["html_sha256"]) == (ROM, PLAYER), (
        "Use the local worker and consumer report for the pinned campaign")
    assert sha(deed) == DEED_SHA == evidence["deed_sha256"]
    assert sha(pad) == evidence["pad_sha256"]
    runs = json.loads(pad)
    assert set(runs) == set(evidence["runs"])
    proof = dict(rom_sha256=ROM, html_sha256=PLAYER, deed_sha256=DEED_SHA,
                 pad_sha256=sha(pad), requests=[], errors=[], blocked=[], external_requests=[],
                 favicon=[], cases={})
    args.out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        proof["chromium"] = browser.version
        for chain in profiles(runs):
            with browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True,
                                     service_workers="block") as context:
                signed = None
                for name in chain:
                    page = open_worker(context, args.url, proof)
                    run = runs[name]
                    saved = exercise(page, name, run, args.consumer, args.out,
                                     deed, evidence["signed_sha256"])
                    if name == "surplus":
                        signed = saved
                        proof["signed_sha256"] = sha(signed)
                    if name == "resumed":
                        assert saved == signed
                    proof["cases"][name] = dict(
                        inputs=len(run["pad"]), frames=run["frames"],
                        rgb555_sha256={k: v["rgb555_sha256"] for k, v in run["captures"].items()})
        browser.close()
    assert not proof["errors"] and not proof["blocked"] and not proof["external_requests"]
    assert all(status in (200, 204) for status in proof["favicon"])
    cases = proof["cases"].values()
    proof["totals"] = dict(boots=len(cases), inputs=sum(c["inputs"] for c in cases),
                           frames=sum(c["frames"] for c in cases),
                           exact_lcds=sum(len(c["rgb555_sha256"]) for c in cases),
                           matched_save_bytes=len(deed))
    assert proof["totals"] == evidence["totals"]
    (args.out / "worker.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("PASS local worker", ROM, proof["totals"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable acceptance checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, type=loopback)
    parser.add_argument("--consumer", required=True, type=Path, help="Output directory of replay.py")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--chromium", default=which("chromium"))
    check(parser.parse_args())
