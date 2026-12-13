#!/usr/bin/env python3
"""Compare the offline Exchange player with the same cartridge in PyBoy."""

from argparse import ArgumentParser
from base64 import b64decode
import json
import os
from pathlib import Path
import re
from shutil import which
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from exchange_pad import DEED, DEED_SHA, exercise, profiles
from player_test import BUILD, open_tab, sha, validate_slot


def compare(args):
    player = args.build / "Undertaking.html"
    rom = (args.build / "undertaking.gbc").read_bytes()
    html, deed = player.read_bytes(), DEED.read_bytes()
    match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert match and b64decode(match[1], validate=True) == rom, "Cartridge and player differ"
    assert sha(deed) == DEED_SHA and deed[:2] == b"\xa7\x51"
    validate_slot(deed, 0, 64, 5)
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        subprocess.run([args.pyboy, "-B", str(Path(__file__).with_name("native.py")),
                        str(args.build), str(DEED), str(args.out), tmp], check=True)
        report = json.loads((Path(tmp) / "trace.json").read_bytes())
        signed = (Path(tmp) / "signed.sav").read_bytes()
    assert report["rom_sha256"] == sha(rom) and report["deed_sha256"] == DEED_SHA
    assert report["symbols_sha256"] == sha((args.build / "undertaking.noi").read_bytes())
    assert signed != deed and signed[:4096] == deed[:4096]
    validate_slot(signed, 1, 64, 5)
    report.update(html_sha256=sha(html), signed_sha256=sha(signed), page_errors=[], external_requests=[])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        report["chromium"] = browser.version
        for chain in profiles(report["runs"]):
            with browser.new_context(offline=True, service_workers="block",
                                     viewport={"width": 1280, "height": 800}) as context:
                for name in chain:
                    page = open_tab(context, html.decode(), report)
                    actual = exercise(page, name, report["runs"][name], args.out, args.out,
                                      deed, report["signed_sha256"])
                    if actual is not None:
                        assert actual == signed, "Mismatch in the 8192-byte save"
        browser.close()
    assert not report["page_errors"] and not report["external_requests"], (
        report["page_errors"], report["external_requests"])
    assert player.read_bytes() == html and DEED.read_bytes() == deed
    assert (args.build / "undertaking.gbc").read_bytes() == rom
    runs = list(report["runs"].values())
    report["totals"] = dict(boots=len(runs), frames=sum(r["frames"] for r in runs),
                            inputs=sum(len(r["pad"]) for r in runs),
                            exact_lcds=sum(len(r["captures"]) for r in runs),
                            matched_save_bytes=len(signed))
    # Keep the scorecard short while retaining every input and image hash.
    trace = args.out / "pad.json"
    trace.write_text(json.dumps(report["runs"], indent=2) + "\n")
    report["pad_sha256"] = sha(trace.read_bytes())
    for run in runs:
        run["inputs"] = len(run.pop("pad"))
        run["exact_lcds"] = len(run.pop("captures"))
        del run["hold_frames"]
    (args.out / "browser.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", report["rom_sha256"], report["totals"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable acceptance checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=BUILD, help="Directory holding .gbc, .noi and HTML")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--chromium", default=which("chromium"))
    parser.add_argument("--pyboy", default=os.environ.get("REPLAY_PYTHON") or sys.executable,
                        help="Python interpreter with PyBoy and Pillow")
    args = parser.parse_args()
    args.build = args.build.resolve()
    compare(args)
