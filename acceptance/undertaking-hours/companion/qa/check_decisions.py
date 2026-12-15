"""Play both sides of every decision and check failures leave the original journals intact."""

import base64
import json
import os
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

here = Path.cwd() / "acceptance/undertaking-hours"
sys.path.insert(0, str(here / "fieldbook"))
from check import SENTINELS, STORAGE_PROBE
from player_test import lcd

work = Path(os.environ["UTH"])
html = Path(os.environ["JOURNAL"])
out = work / "decisions"
out.mkdir(exist_ok=True)


def check(context):
    context.add_init_script(STORAGE_PROBE.replace("SENTINELS", json.dumps(SENTINELS)))
    page = context.new_page()
    network = []
    errors = []
    page.on(
        "request",
        lambda req: (
            network.append(req.url[:68])
            if not req.url.startswith(("file:", "blob:", "data:", "about:"))
            else None
        ),
    )
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(12000)
    page.goto(html.as_uri())
    page.bring_to_front()
    page.locator("button[data-mode=choice]").click()
    choices = page.evaluate("choices")
    assert len(choices) == 11
    receipts = {}

    def clean():
        assert not child.evaluate("storageTouches")
        page.locator("#session form button").click()
        page.locator("#game iframe").wait_for(state="detached")
        assert (
            not page.evaluate("storageTouches")
            and page.evaluate("testStorageSnapshot()") == SENTINELS
        )
        assert not errors and not network, (errors, network)

    def current():
        return page.locator("#game iframe").element_handle().content_frame()

    def screen():
        return lcd(
            base64.b64decode(
                child.locator("canvas").evaluate("c=>c.toDataURL().split(',')[1]")
            )
        )

    for i, case in enumerate(choices):
        for j, key in enumerate("ab"):
            width, height = [(320, 568), (390, 844), (844, 390), (1280, 860)][
                (i * 2 + j) % 4
            ]
            page.set_viewport_size({"width": width, "height": height})
            option = case[key]
            slug = option["stage"] + "/" + option["meet"]
            page.evaluate("i=>open('choice',String(i))", i)
            assert (
                page.locator(".kicker")
                .inner_text()
                .lower()
                .startswith("same starting journal")
            )
            button = page.locator(f'button[data-stop="{slug}"]')
            button.tap()
            child = current()
            control = child.locator("#handover")
            control.wait_for(state="visible", timeout=90000)
            assert child.evaluate(
                "!held.size&&!!preparing&&Array.from(states.values()).every(s=>!s.min&&!s.down)"
            )
            target = lcd((work / "records" / (slug + ".png")).read_bytes())
            assert target == screen()
            assert child.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            accessible = control.evaluate("""b=>{let r=b.getBoundingClientRect();
                return r.left>=0&&r.right<=innerWidth+1&&r.y>=0&&r.bottom<=innerHeight+1}""")
            if not accessible:
                page.screenshot(path=out / f"small-{i}{key}.png")
            assert accessible, (slug, width, height)
            page.keyboard.press("x")
            page.wait_for_timeout(120)
            assert target == screen()
            if i == 0 and key == "a" or i == 10 and key == "b":
                page.screenshot(path=out / f"{i}{key}.png")
            control.tap()
            print("tapped", slug, width, height, flush=True)
            child.wait_for_function(
                "!preparing&&document.querySelector('#approach').dataset.state==='playing'"
            )
            assert child.evaluate(
                "!held.size&&Array.from(states.values()).every(s=>!s.min&&!s.down)"
            )
            child.locator("#files").tap()
            child.locator("#export").wait_for(state="visible")
            assert child.locator("#export").is_enabled()
            child.locator("#close").tap()
            child.locator("#export").wait_for(state="hidden")
            clean()
            receipts[slug] = {
                "native": sha256(target).hexdigest(),
                "size": [width, height],
                "parent": case["parent"],
            }
        print("Both routes passed", case["title"], flush=True)
    assert len(receipts) == 22
    page.set_viewport_size({"width": 1280, "height": 860})
    page.evaluate("""()=>{open('journey','depths-check');const scene=shot(routes['depths-check']);
     const decoy=shot(routes.deed,'title');pictures[scene.png]=pictures[decoy.png]}""")
    page.locator("#jump").click()
    child = current()
    child.wait_for_function(
        "document.querySelector('#approach')?.dataset.state==='error'", timeout=30000
    )
    assert not child.locator("#handover").is_visible()
    assert (
        "differs from the record" in child.locator("#journeyProgressLabel").inner_text()
    )
    page.screenshot(path=out / "refused.png")
    clean()
    page.reload()
    page.evaluate("()=>jump('bell-rolls','ballot')")
    child = current()
    child.wait_for_function("document.querySelector('#journeyProgress')?.value>0")
    clean()
    page.locator("#jump").click()
    child = current()
    child.locator("#handover").wait_for(state="visible")
    assert screen() == lcd(
        (work / "records/depths-check/cavern-watch.png").read_bytes()
    )
    clean()
    verdict = {
        "journal_sha256": sha256(html.read_bytes()).hexdigest(),
        "matches": receipts,
        "mismatch_refused": True,
        "early_close": True,
        "clean_reopen": True,
        "errors": errors,
        "network": network,
    }
    (out / "decision-check.json").write_text(json.dumps(verdict, indent=2) + "\n")
    print(
        "All 22 choices, invalid target, cancellation, re-open and isolated saves passed",
        flush=True,
    )


with TemporaryDirectory(dir=work) as temp, sync_playwright() as pw:
    browser = pw.chromium.launch_persistent_context(
        temp,
        executable_path=os.environ["CHROMIUM"],
        offline=True,
        headless=True,
        has_touch=True,
        viewport={"width": 1440, "height": 900},
        args=[
            "--single-process",
            "--in-process-gpu",
            "--no-zygote",
            "--disable-background-networking",
        ],
    )
    try:
        check(browser)
    finally:
        browser.close()
