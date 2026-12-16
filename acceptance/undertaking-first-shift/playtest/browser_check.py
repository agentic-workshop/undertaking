#!/usr/bin/env python3
"""Run the project's isolated browser handover checks against a local kit."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from playwright.sync_api import sync_playwright

SCRATCH = Path(__file__).resolve().parent


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--slug", action="append", required=True, help="route/capture or route")
    args = parser.parse_args()

    root = Path.cwd()
    qa = root / "acceptance/undertaking-hours/companion/qa"
    sys.path.insert(0, str(qa))
    from verify_frames import (
        SENTINELS, STORAGE_PROBE, check_all, choose_cases,
    )

    output = args.log.absolute()
    require = parser.error
    if not output.resolve().is_relative_to(SCRATCH) or output.exists() or output.is_symlink():
        require("Use a new log path inside the scratch kit directory")
    html = args.journal.resolve()
    report = json.loads(args.comparison.read_text())
    if report["verdict"] != "pass":
        require("The engine-level comparison must pass before browser checks")
    expected_rom = f'<meta name="rom-sha256" content="{report["rom_sha256"]}">'
    body = html.read_bytes()
    if expected_rom.encode() not in body:
        require("The replay evidence is for a different cartridge")
    parity = report["routes"]
    hashes = dict(journal_sha256=sha256(body).hexdigest(),
                  checker_sha256=sha256((qa / "verify_frames.py").read_bytes()).hexdigest())
    # Upstream check_all expects the verified native PNGs under work/records.
    with TemporaryDirectory(dir=SCRATCH) as temp, sync_playwright() as pw:
        folder = Path(temp)
        (folder / "records").symlink_to(args.records.resolve(), target_is_directory=True)
        context = pw.chromium.launch_persistent_context(
            folder / "profile", executable_path=args.chromium, headless=True,
            offline=True, viewport={"width": 1440, "height": 930}, has_touch=True,
            args=["--single-process", "--in-process-gpu", "--no-zygote",
                  "--disable-background-networking"],
        )
        try:
            context.add_init_script(STORAGE_PROBE.replace("SENTINELS", json.dumps(SENTINELS)))
            context.route(re.compile(r"^https?://"), lambda request: request.abort())
            page = context.new_page()
            page.set_default_timeout(6000)
            errors, network = [], []
            page.on("pageerror", lambda exc: errors.append(str(exc)))

            def watch(request):
                if not request.url.startswith(("file:", "blob:", "data:", "about:")):
                    network.append(request.url[:160])

            page.on("request", watch)
            page.goto(html.as_uri())
            cases = []
            for slug in args.slug:
                selection = SimpleNamespace(smoke=False, slug=slug, shard=0, count=1)
                cases.extend(choose_cases(page, parity, selection))
            with output.open("x", encoding="utf-8") as log:
                return check_all(page, cases, folder, parity, log, set(), hashes, errors, network)
        finally:
            context.close()


if __name__ == "__main__":
    sys.exit(main())
