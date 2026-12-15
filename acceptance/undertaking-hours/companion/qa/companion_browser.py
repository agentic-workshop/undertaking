"""Shared isolated browser setup for the companion journal checks."""

import json
import os
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path.cwd() / "acceptance" / "undertaking-hours"
sys.path.insert(0, str(BASE / "fieldbook"))
from check import CLOCK, SENTINELS, STORAGE_PROBE, compare, download  # noqa: F401


@dataclass
class BrowserSession:
    root: Path
    output: Path
    path: Path
    base: Path
    page: object
    errors: list
    network: list

    def grab(self, name):
        self.page.screenshot(path=self.output / (name + ".png"))

    def at(self, width, height):
        self.page.set_viewport_size({"width": width, "height": height})
        assert self.page.evaluate(
            "document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert self.page.evaluate(
            "document.getElementById('reading').scrollWidth <= document.getElementById('reading').clientWidth + 1"
        ), width


@contextmanager
def browser_session(tag, *, clock):
    root = Path(os.environ["UTH"])
    output = root / ("journey-" + tag)
    output.mkdir(exist_ok=True)
    path = Path(os.environ["JOURNAL"]).resolve()
    with tempfile.TemporaryDirectory(dir=root) as tmp, sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(
            tmp,
            executable_path=os.environ["CHROMIUM"],
            headless=True,
            offline=True,
            viewport={"width": 1440, "height": 930},
            has_touch=True,
            accept_downloads=True,
            args=[
                "--single-process",
                "--in-process-gpu",
                "--no-zygote",
                "--disable-background-networking",
            ],
        )
        try:
            if clock:
                context.add_init_script(CLOCK)
            context.add_init_script(
                STORAGE_PROBE.replace("SENTINELS", json.dumps(SENTINELS))
            )
            page = context.new_page()
            errors, network = [], []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on(
                "request",
                lambda req: (
                    network.append(req.url[:56])
                    if not req.url.startswith(("file:", "data:", "blob:"))
                    else None
                ),
            )
            page.set_default_timeout(6000)
            page.goto(path.as_uri())
            print("boot", page.title(), errors, flush=True)
            assert not errors
            yield BrowserSession(root, output, path, BASE, page, errors, network)
        finally:
            context.close()
