#!/usr/bin/env python3
"""Check the packaged field book in a disposable offline Chromium profile."""

from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from build import winning_slot

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
from player_test import CLOCK, lcd

SENTINELS = {
    "undertaking.hours.journal.7": "live test journal",
    "undertaking.hours.journal.7.previous": "previous test journal",
    "separate-test-key": "unrelated record",
}

STORAGE_PROBE = """
window.storageTouches = [];
void (() => {
    let real;
    if (!window.frameElement && window === window.top && location.protocol === 'file:') {
        real = window.localStorage;
        for (const [key, value] of Object.entries(SENTINELS)) real.setItem(key, value);
        window.testStorageSnapshot = () => Object.fromEntries(Object.keys(SENTINELS)
            .map(key => [key, real.getItem(key)]));
    }
    for (const name of ['localStorage', 'sessionStorage', 'indexedDB']) {
        Object.defineProperty(window, name, {get() {
            storageTouches.push(name);
            throw Error('Unexpected access to ' + name);
        }});
    }
})();
"""


def digest(data):
    return sha256(data).hexdigest()


def capture_native(rom, visit, battery, out, sign=False):
    os.environ["UNDERTAKING_HOURS"] = "1"
    from playtest import Run, TABLE

    play = Run(out, ram=battery, rom=rom)
    try:
        play.capture("title")
        play.resume(visit["shift"])
        hours = play.s["_realm"] + TABLE["Realm"]["hours"][0]
        quarter = play.read("Hours", hours, "quarter")
        if sign:
            play.save("signed")
    finally:
        trace, new_save = play.stop()
    return trace, new_save, quarter


def download(page, locator):
    with page.expect_download() as event:
        locator.click()
    result = event.value
    return result.suggested_filename, result.path().read_bytes()


def compare(child, out, trace):
    photos = {
        f"{key}@{delta}": {"frame": value["frame"] + delta}
        for key, value in trace["captures"].items()
        for delta in (0, -1, 1)
    }
    shots = child.evaluate("run => replay(run, run.frames + 1, true)", dict(trace, captures=photos))
    result = {}
    for name in trace["captures"]:
        target = lcd((out / (name + ".png")).read_bytes())
        for delta in (0, -1, 1):
            if lcd(b64decode(shots[f"{name}@{delta}"])) == target:
                result[name] = {"frame_offset": delta, "lcd_sha256": digest(target)}
                break
        else:
            (out / f"{name}-browser.png").write_bytes(b64decode(shots[name + "@0"]))
            raise AssertionError(f"LCD mismatch for {out.name}/{name}")
    return result


def close_visit(page, opener):
    page.locator("#leave-visit").click()
    assert not page.locator("#visit-player iframe").count()
    assert opener.evaluate("button => document.activeElement === button")


def check_browser(context, html, rom, visits, work, expect_quarters):
    context.add_init_script(CLOCK)
    context.add_init_script(STORAGE_PROBE.replace("SENTINELS", json.dumps(SENTINELS)))
    context.route(re.compile(r"^https?://"), lambda route: route.abort())
    page = context.new_page()
    page.set_default_timeout(12000)
    errors, external = [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on(
        "request",
        lambda req: (
            external.append(req.url[:100]) if not req.url.startswith(("file:", "blob:", "data:")) else None
        ),
    )
    page.goto(html.as_uri())
    page.bring_to_front()
    assert page.locator("meta[name=rom-sha256]").get_attribute("content") == digest(rom.read_bytes())
    assert page.get_by_role("link", name="Open the campaign").get_attribute("href") == "./Undertaking.html"

    page.screenshot(path=work / "desktop.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth") == 390
    page.screenshot(path=work / "narrow.png", full_page=True)
    page.set_viewport_size({"width": 320, "height": 568})
    assert page.evaluate("document.documentElement.scrollWidth") == 320
    page.set_viewport_size({"width": 1440, "height": 900})
    groups = list(dict.fromkeys(v.get("group", "Visits") for v in visits))
    assert page.locator(".subjects [role=tab]").all_text_contents() == groups
    first_tab = page.locator("#tab-" + visits[0]["id"])
    first_group = [v for v in visits if v.get("group", "Visits") == groups[0]]
    first_tab.focus()
    first_tab.press("End")
    last_tab = page.locator("#tab-" + first_group[-1]["id"])
    assert last_tab.get_attribute("aria-selected") == "true"
    page.keyboard.press("ArrowDown")
    assert first_tab.get_attribute("aria-selected") == "true"
    page.keyboard.press("ArrowUp")
    assert last_tab.get_attribute("aria-selected") == "true"
    page.locator("#subject-0").press("ArrowRight")
    assert page.locator("#chapter-" + str(1 % len(groups))).is_visible()
    page.keyboard.press("ArrowLeft")
    assert last_tab.is_visible() and last_tab.get_attribute("aria-selected") == "true"
    last_tab.focus()
    page.keyboard.press("Home")
    assert first_tab.get_attribute("aria-selected") == "true"
    # Each glyph corresponds to an actual cartridge mark and has a name.
    expected = ["Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal"]
    assert [s.strip() for s in page.locator(".marks button").all_text_contents()] == expected
    for index, name in enumerate(expected):
        mark = page.locator(f"#ware-{index}")
        assert mark.locator("svg path").get_attribute("d").startswith("M")
        mark.click()
        assert page.locator(f"#recipe-{index}").is_visible()
        assert page.locator(".recipe:visible").count() == 1
    page.keyboard.press("ArrowRight")
    assert page.locator("#recipe-0").is_visible()

    findings = {}
    for index, visit in enumerate(visits):
        slug = visit["id"]
        original = visit["save"].read_bytes()
        do_save = index == 0
        out = work / slug
        trace, expected_save, quarter = capture_native(rom, visit, original, out, sign=do_save)
        if expect_quarters:
            assert quarter == visit["quarter"], (slug, quarter, visit["quarter"])
        group = groups.index(visit.get("group", "Visits"))
        page.locator(f"#subject-{group}").click()
        page.locator("#tab-" + slug).click()
        panel = page.locator("#visit-" + slug)
        assert panel.is_visible()
        img = panel.locator("img")
        assert img.evaluate("e => e.naturalWidth === 160 && e.naturalHeight === 144")
        assert b64decode(img.get_attribute("src").split(",", 1)[1]) == visit["image"].read_bytes()
        for width in (320, 390, 720, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth") == width, (slug, width)
            assert panel.evaluate("node => node.scrollWidth === node.clientWidth"), (slug, width)
        if index == len(visits) - 1 or slug in ("depths", "gallery", "protection-patrol", "market-visit"):
            page.locator("#visits").screenshot(path=work / f"{slug}-decision.png")
        name, saved = download(page, panel.locator("a[download]"))
        assert name == f"undertaking-{slug}.sav" and saved == original
        opener = panel.get_by_role("button", name="Play this visit")
        opener.click()
        iframe = page.locator("#visit-player iframe")
        child = iframe.element_handle().content_frame()
        child.wait_for_function("!!window.draw")
        assert iframe.get_attribute("sandbox") == "allow-scripts allow-downloads"
        assert child.evaluate("self.origin") == "null"
        result = compare(child, out, trace)
        child.locator("#files").click()
        name, signed = download(page, child.locator("#export"))
        assert name == f"undertaking-{slug}-visit.sav"
        if do_save:
            assert signed != original, slug
            assert winning_slot(signed) == winning_slot(expected_save), slug
            # Binjgb and the native runner can initialise unsigned padding
            # differently. Compare the full newly signed cartridge page.
            offset = 0 if signed[4083] == winning_slot(signed)[0] else 4096
            end = offset + 4080
            size = int.from_bytes(signed[end + 10 : end + 12], "little")
            assert signed[offset : offset + size] == expected_save[offset : offset + size]
            assert signed[end : end + 13] == expected_save[end : end + 13]
            child.locator("#close").click()
            page.locator("#visit-player").screenshot(path=work / "playing-desktop.png")
            page.set_viewport_size({"width": 390, "height": 844})
            page.locator("#visit-player").screenshot(path=work / "playing-narrow.png")
            assert child.locator("canvas").evaluate("e => e.clientWidth === 160 || e.clientWidth === 320")
            page.set_viewport_size({"width": 1440, "height": 900})
        else:
            assert signed == original, slug
        assert child.evaluate("storageTouches") == []
        close_visit(page, opener)
        if do_save:
            opener.click()
            reopened = page.locator("#visit-player iframe").element_handle().content_frame()
            reopened.wait_for_function("!!window.draw")
            reopened.locator("#files").click()
            assert download(page, reopened.locator("#export"))[1] == original
            close_visit(page, opener)
        findings[slug] = {
            "initial_sha256": digest(original),
            "export_sha256": digest(signed),
            "native_quarter": quarter,
            "rgb555_matches": result,
        }

    shortcuts = []
    for link in page.locator("a.sample:not([hidden])").all():
        detail = link.locator("xpath=ancestor::details")
        if detail.count():
            detail.locator("summary").click()
        target = link.get_attribute("href")
        assert re.fullmatch("#visit-[a-z0-9-]+", target)
        link.click()
        page.wait_for_function("hash => document.activeElement.id === hash.slice(1)", arg=target)
        assert page.locator(target).is_visible()
        assert not page.locator("#visit-player iframe").count()
        assert page.locator("#tab-" + target[7:]).get_attribute("aria-selected") == "true"
        shortcuts.append(target)
        if detail.count():
            detail.locator("summary").click()
    if shortcuts:
        page.goto(html.as_uri() + shortcuts[0])
        page.reload()
        page.locator(shortcuts[0]).wait_for(state="visible")
        assert not page.locator("#visit-player iframe").count()
    assert page.evaluate("storageTouches") == []
    assert page.evaluate("testStorageSnapshot()") == SENTINELS
    assert not errors and not external, (errors, external)
    return dict(
        verdict="pass",
        rom_sha256=digest(rom.read_bytes()),
        fieldbook_sha256=digest(html.read_bytes()),
        page_errors=errors,
        external_requests=external,
        storage_untouched=True,
        subjects=groups,
        ware_marks=expected,
        shortcuts=shortcuts,
        visits=findings,
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--visits", required=True, type=Path)
    parser.add_argument("--chromium", type=Path)
    parser.add_argument(
        "--fixture", action="store_true", help="Skip quarter labels for a prototype manifest"
    )
    args = parser.parse_args()
    manifest = args.visits.resolve()
    visits = json.loads(manifest.read_text())["visits"]
    for visit in visits:
        for field in ("image", "save"):
            visit[field] = manifest.parent / visit[field]
    args.work.mkdir(parents=True, exist_ok=True)
    flags = ["--single-process", "--in-process-gpu", "--no-zygote"] if sys.platform == "darwin" else []
    with TemporaryDirectory(dir=args.work, prefix="profile-") as profile, sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            profile,
            executable_path=str(args.chromium.resolve()) if args.chromium else None,
            headless=True,
            args=flags,
            offline=True,
            viewport={"width": 1440, "height": 900},
            has_touch=True,
            accept_downloads=True,
        )
        try:
            result = check_browser(
                context,
                args.html.resolve(),
                args.rom.resolve(),
                visits,
                args.work,
                expect_quarters=not args.fixture,
            )
        finally:
            context.close()
    (args.work / "browser.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS offline field book, visits, copy export and live journal isolation", result["rom_sha256"])


if __name__ == "__main__":
    main()
