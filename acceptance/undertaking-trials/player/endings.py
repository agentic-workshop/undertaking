#!/usr/bin/env python3
"""Replay all four pad recordings against the embedded trial cartridge."""
from argparse import ArgumentParser
from base64 import b64decode
from pathlib import Path
from shutil import which
import json
import re
import sys

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[2] / "mine"
BUILD = MINE / "build/campaign-trial"
sys.path.insert(0, str(MINE / "campaign"))
from player_test import open_tab, run_pad, sha


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=BUILD / "Undertaking.html")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    assert __debug__
    html = args.html.read_text()
    rom = (BUILD / "undertaking.gbc").read_bytes()
    packed = re.findall(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert len(packed) == 1 and b64decode(packed[0], validate=True) == rom
    result = dict(rom_sha256=sha(rom), html_sha256=sha(html.encode()), page_errors=[],
                  external_requests=[], console_errors=[], runs={})
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=which("chromium"), headless=True)
        result["chromium"] = browser.version
        for code, outcome in enumerate(("sealed", "usurped", "ascended", "devoured"), 1):
            directory = BUILD / "playtest" / outcome
            run = json.loads((directory / "run.json").read_text())
            assert run["rom_sha256"] == result["rom_sha256"] and run["final"]["ending"] == code
            with browser.new_context(offline=True, service_workers="block",
                                     viewport=dict(width=1280,height=800)) as context:
                tab = open_tab(context, html, result)
                tab.on("console", lambda e: result["console_errors"].append(e.text)
                       if e.type=="error" else None)
                result["runs"][outcome] = run_pad(tab, run, directory)
        browser.close()
    assert not any(result[k] for k in ("page_errors","external_requests","console_errors"))
    result["totals"] = {key: sum(len(r[key]) for r in result["runs"].values())
                        for key in ("rgb555_sha256","adjacent_frame","mine_animation")}
    args.out.write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    main()
