#!/usr/bin/env python3
"""Verify portable import, separate save storage, and a live cartridge replay."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
from shutil import copyfile
import sys
import tempfile

from playwright.sync_api import sync_playwright

SCRATCH = Path(__file__).resolve().parent
HISTORICAL_KEY = "undertaking.hours.journal.7"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--chromium", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if not args.report.resolve().is_relative_to(SCRATCH) or args.report.exists() or args.report.is_symlink():
        parser.error("Use a new report path inside the scratch kit directory")

    repo = Path.cwd()
    hours = repo / "acceptance/undertaking-hours"
    sys.path[:0] = [str(hours / "player"), str(hours / "fieldbook")]
    from check import CLOCK, compare, download

    edition = args.edition.resolve()
    binary = (edition / "undertaking.gbc").read_bytes()
    rom = digest(binary)
    html = edition / "Undertaking.html"
    contents = html.read_bytes()
    assert f'<meta name="rom-sha256" content="{rom}">'.encode() in contents
    embedded = re.findall(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", contents)
    assert len(embedded) == 1 and base64.b64decode(embedded[0], validate=True) == binary
    isolated_key = "undertaking.hours.visual." + rom + ".7"
    record = args.records.resolve() / "commission"
    trace = json.loads((record / "trace.json").read_bytes())
    assert trace["rom_sha256"] == rom and trace["parent"] == "deed"
    checkpoint = edition / "journals/undertaking-deed.sav"
    assert digest(checkpoint.read_bytes()) == trace["source_sha256"]
    expected = (record / "book.sav").read_bytes()
    assert digest(expected) == trace["battery_sha256"]
    historical = base64.b64encode((hours / "release/journals/undertaking-deed.sav").read_bytes()).decode()
    errors, external = [], []
    with tempfile.TemporaryDirectory(dir=SCRATCH) as temp, sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(
            temp, executable_path=str(args.chromium), headless=True, offline=True,
            accept_downloads=True, viewport={"width": 1440, "height": 900},
            args=["--single-process", "--in-process-gpu", "--no-zygote",
                  "--disable-background-networking"],
        )
        try:
            context.add_init_script(CLOCK)
            context.add_init_script(
                "void (() => { if (location.href === " + json.dumps(html.as_uri()) + ") {"
                "localStorage.setItem(" + json.dumps(HISTORICAL_KEY) + ", " + json.dumps(historical) + ");"
                "localStorage.setItem(" + json.dumps(HISTORICAL_KEY + ".previous") + ", 'separate historical backup');"
                "}})();"
            )
            context.route(re.compile(r"^https?://"), lambda route: route.abort())
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("request", lambda req: external.append(req.url)
                    if not req.url.startswith(("file:", "data:", "blob:", "about:")) else None)
            page.goto(html.as_uri())
            page.wait_for_function("!!window.draw")
            assert page.evaluate("storageKey") == isolated_key
            assert page.evaluate("archive === null")
            page.locator("#files").click()
            page.locator("#upload").set_input_files(checkpoint)
            page.locator("#replace").click()
            assert page.evaluate("trial === true")
            assert page.evaluate("localStorage.getItem(storageKey)") is None
            assert page.evaluate("pack(archive)") == base64.b64encode(checkpoint.read_bytes()).decode()
            # Replay the genuine commission pad trace from the imported deed.
            reference = Path(temp) / "native-reference"
            reference.mkdir()
            for label in trace["captures"]:
                file = f"{label}.png"
                copyfile(record / file, reference / file)
            captures = compare(page, reference, trace)
            assert page.evaluate("trial === false")
            assert page.evaluate("localStorage.getItem(storageKey)") == base64.b64encode(expected).decode()
            page.locator("#files").click()
            name, exported = download(page, page.locator("#export"))
            assert name == "undertaking-hours.sav" and exported == expected
            assert page.evaluate("(key) => localStorage.getItem(key)", HISTORICAL_KEY) == historical
            assert page.evaluate("(key) => localStorage.getItem(key)", HISTORICAL_KEY + ".previous") == "separate historical backup"
            assert not errors and not external, (errors, external)
        finally:
            context.close()
    report = dict(verdict="pass", rom_sha256=rom, player_sha256=digest(html.read_bytes()),
                  imported_sha256=digest(checkpoint.read_bytes()), exported_sha256=digest(exported),
                  historical_storage_unchanged=True, screenshots=captures, network=external, errors=errors)
    with args.report.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
    print("PASS standalone import, controller replay, save, export, and independent storage")


if __name__ == "__main__":
    main()
