"""Exercise the saved visit's controls in fresh offline Chromium profiles."""

import json
import re
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

SIZES = ((390, 844), (320, 568), (844, 390), (1280, 830))
MODES = ((False, True), (True, True), (True, False))
VISIT = "depths"
SENTINELS = {
    "undertaking.hours.journal.7": "live test journal",
    "undertaking.hours.journal.7.previous": "previous test journal",
    "separate-test-key": "unrelated record",
}

PROBE = """
(() => {
    const sentinels = SENTINELS;
    window.storageTouches = [];
    if (window === window.top && location.protocol === 'file:') {
        const storage = window.localStorage;
        for (const [key, value] of Object.entries(sentinels)) storage.setItem(key, value);
        window.storageSnapshot = () => Object.fromEntries(
            Array.from({length: storage.length}, (_, i) => storage.key(i))
                .map(key => [key, storage.getItem(key)]));
    }
    for (const name of ['localStorage', 'sessionStorage', 'indexedDB']) {
        Object.defineProperty(window, name, {get() {
            storageTouches.push(name);
            throw Error('Unexpected access to ' + name);
        }});
    }
    if (window === window.top) return;
    window.inputEvents = [];
    for (const type of ['touchstart', 'touchend', 'touchcancel', 'click']) {
        addEventListener(type, event => {
            const button = event.target.closest?.('button');
            inputEvents.push([type, button?.id || button?.dataset.key || event.target.tagName,
                event.touches?.length ?? null]);
        }, true);
    }
})();
"""

CHANGES = """
() => {
    window.actionChanges = [];
    const observer = new MutationObserver(entries => actionChanges.push(
        ...entries.map(entry => entry.target.id || 'journal')));
    observer.observe(document.querySelector('dialog'), {attributes: true, attributeFilter: ['open']});
    for (const id of ['scale', 'pause', 'sound'])
        observer.observe(document.getElementById(id), {attributes: true, attributeFilter: ['aria-pressed']});
}
"""
CLICK_TARGETS = (
    "inputEvents.filter(event => event[0] === 'click').map(event => event[1])"
)


def identify(html):
    page = html.read_bytes()
    (encoded,) = re.findall(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", page)
    return sha256(page).hexdigest(), sha256(
        b64decode(encoded, validate=True)
    ).hexdigest()


def download(page, button, action):
    with page.expect_download() as event:
        getattr(button, action)()
    save = event.value
    assert save.suggested_filename == f"undertaking-{VISIT}-visit.sav"
    return save.path().read_bytes()


def tap(child, result, name, action, state):
    child.evaluate("inputEvents.length = actionChanges.length = 0")
    child.locator(f"#{name}").tap()
    try:
        state()
    finally:
        changes, clicks = child.evaluate(f"[actionChanges, {CLICK_TARGETS}]")
        result.append({"button": name, "clicks": clicks, "changes": changes})
    assert changes == [action] and clicks.count(name) == 1, (name, changes, clicks)


def controls(page, child, result, original):
    journal = child.locator("dialog")
    tap(child, result, "files", "journal", lambda: expect(journal).to_be_visible())
    child.evaluate("inputEvents.length = 0")
    assert download(page, child.locator("#export"), "tap") == original
    clicks = child.evaluate(CLICK_TARGETS)
    result.append({"button": "export", "clicks": clicks})
    assert clicks.count("export") == 1, clicks
    tap(child, result, "close", "journal", lambda: expect(journal).to_be_hidden())

    def pressed(button, value):
        expect(child.locator(f"#{button}")).to_have_attribute("aria-pressed", value)

    tap(child, result, "scale", "scale", lambda: pressed("scale", "true"))
    assert child.locator("canvas").evaluate("canvas => canvas.clientWidth") == 160
    tap(child, result, "scale", "scale", lambda: pressed("scale", "false"))
    tap(
        child,
        result,
        "pause",
        "pause",
        lambda: expect(child.locator("#paused")).to_be_visible(),
    )
    tap(
        child,
        result,
        "paused",
        "pause",
        lambda: expect(child.locator("#paused")).to_be_hidden(),
    )
    tap(child, result, "sound", "sound", lambda: pressed("sound", "true"))
    tap(child, result, "sound", "sound", lambda: pressed("sound", "false"))


def check_inputs(page, child, cdp):
    journal = child.locator("dialog")
    child.locator("#files").click()
    expect(journal).to_be_visible()
    child.locator("#close").click()
    expect(journal).to_be_hidden()
    child.locator("#files").press("Space")
    expect(journal).to_be_visible()
    child.locator("#close").press("Space")
    expect(journal).to_be_hidden()
    page.keyboard.press("Escape")
    expect(child.locator("#paused")).to_be_visible()
    page.keyboard.press("Escape")
    expect(child.locator("#paused")).to_be_hidden()

    def contact(selector, identifier):
        target = child.locator(selector)
        target.scroll_into_view_if_needed()
        assert target.evaluate("""button => {
            const box = button.getBoundingClientRect();
            return button.contains(document.elementFromPoint(
                box.x + box.width / 2, box.y + box.height / 2));
        }"""), selector
        box = target.bounding_box()
        return {
            "id": identifier,
            "x": box["x"] + box["width"] / 2,
            "y": box["y"] + box["height"] / 2,
        }

    def send(kind, *points):
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

    a, b = contact("[data-key=A]", 1), contact("[data-key=B]", 2)
    files, scale = contact("#files", 3), contact("#scale", 4)
    child.evaluate("inputEvents.length = actionChanges.length = 0")
    send("touchStart", files)
    send("touchCancel")
    send("touchStart", files, scale)
    send("touchEnd")
    send("touchStart", files)
    send("touchStart", files, a)
    send("touchEnd")
    page.wait_for_timeout(350)
    events, changes = child.evaluate("[inputEvents, actionChanges]")
    assert ["touchcancel", "files", 0] in events, events
    assert any(kind == "touchstart" and count == 2 for kind, _, count in events), events
    assert changes == [], (events, changes)

    pad = child.locator("[data-key].on")
    expect(pad).to_have_count(0)
    send("touchStart", a, b)
    expect(pad).to_have_count(2)
    page.wait_for_timeout(150)
    held = pad.evaluate_all(
        "buttons => buttons.map(button => button.dataset.key).sort()"
    )
    assert held == ["A", "B"], held
    send("touchEnd")
    expect(pad).to_have_count(0)
    page.keyboard.down("z")
    page.keyboard.down("x")
    expect(pad).to_have_count(2)
    assert (
        pad.evaluate_all("buttons => buttons.map(button => button.dataset.key).sort()")
        == held
    )
    page.keyboard.up("z")
    page.keyboard.up("x")
    expect(pad).to_have_count(0)
    assert child.evaluate("actionChanges") == []
    return {
        "mouse": "journal open and close",
        "keyboard": "journal, pause and A+B",
        "touch_cancel_and_multiple": events,
        "simultaneous_touch_held_and_released": held,
    }


def check_book(playwright, args, key, book, report, original=None):
    for mobile, single_process in MODES:
        flags = ["--disable-background-networking"]
        if single_process:
            flags += ["--single-process", "--in-process-gpu", "--no-zygote"]
        with TemporaryDirectory(dir=args.out, prefix="profile-") as profile:
            context = playwright.chromium.launch_persistent_context(
                profile,
                executable_path=str(args.chromium),
                args=flags,
                headless=True,
                has_touch=True,
                is_mobile=mobile,
                offline=True,
                accept_downloads=True,
                viewport={"width": SIZES[0][0], "height": SIZES[0][1]},
            )
            try:
                context.add_init_script(
                    PROBE.replace("SENTINELS", json.dumps(SENTINELS))
                )
                context.route(re.compile(r"^https?://"), lambda route: route.abort())
                page = context.new_page()
                page.set_default_timeout(6500)
                expect.set_options(timeout=6500)
                errors, external = [], []
                page.on(
                    "pageerror", lambda error, failed=errors: failed.append(str(error))
                )
                page.on(
                    "request",
                    lambda request, calls=external: (
                        calls.append(request.url.split(":", 1)[0])
                        if not request.url.startswith(("file:", "blob:", "data:"))
                        else None
                    ),
                )
                cdp = context.new_cdp_session(page)
                version = cdp.send("Browser.getVersion")["product"]
                assert report.setdefault("chromium", version) == version
                page.bring_to_front()
                page.goto(book.as_uri() + f"#visit-{VISIT}")
                rom = page.locator("meta[name=rom-sha256]").get_attribute("content")
                assert rom == report["rom_sha256"]
                link = page.locator(f"#visit-{VISIT} a[download]")
                embedded = b64decode(
                    link.get_attribute("href").split(",", 1)[1], validate=True
                )
                assert len(embedded) == 8192 and (
                    original is None or original == embedded
                )
                iframe = page.locator("#session-frame iframe")
                opener = page.locator(f"button[data-play={VISIT}]")
                for width, height in SIZES:
                    item = {
                        "mobile": mobile,
                        "single_process": single_process,
                        "width": width,
                        "height": height,
                    }
                    report[key]["configurations"].append(item)
                    page.set_viewport_size({"width": width, "height": height})
                    opener.tap()
                    child = iframe.element_handle().content_frame()
                    child.wait_for_function("""!!document.querySelector('#files.present') &&
                        document.querySelector('#notice').textContent === ''""")
                    assert (
                        iframe.get_attribute("sandbox")
                        == "allow-scripts allow-downloads"
                    )
                    assert child.evaluate("self.origin") == "null"
                    child.evaluate(CHANGES)
                    if key == "before":
                        child.locator("#files").tap()
                        page.wait_for_timeout(350)
                        journal = child.locator("dialog")
                        item["opened"] = journal.is_visible()
                        item["events"] = child.evaluate("inputEvents")
                        if original is None:
                            if not item["opened"]:
                                child.locator("#files").click()
                            original = download(page, child.locator("#export"), "click")
                            assert original == embedded
                        if journal.is_visible():
                            child.locator("#close").click()
                    else:
                        item["taps"] = []
                        controls(page, child, item["taps"], original)
                        if (width, height) == SIZES[0]:
                            item["input_regression"] = check_inputs(page, child, cdp)
                    assert child.evaluate("storageTouches") == []
                    page.locator("#leave-visit").tap()
                    expect(iframe).to_have_count(0)
                assert page.evaluate("storageTouches") == []
                assert page.evaluate("storageSnapshot()") == SENTINELS
                assert not errors and not external, (errors, external)
            finally:
                context.close()
    return original


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("chromium", "before", "after", "out"):
        parser.add_argument(
            f"--{name}", type=lambda value: Path(value).resolve(), required=True
        )
    args = parser.parse_args()
    before, before_rom = identify(args.before)
    after, after_rom = identify(args.after)
    assert before_rom == after_rom, "The companion changed the embedded cartridge"
    args.out.mkdir(parents=True)
    report = {
        "verdict": "fail",
        "rom_sha256": before_rom,
        "visit": VISIT,
        "offline": True,
        "headless": True,
        "has_touch": True,
        "before": {"sha256": before, "configurations": []},
        "after": {"sha256": after, "configurations": []},
    }
    try:
        with sync_playwright() as playwright:
            original = check_book(playwright, args, "before", args.before, report)
            report["before"]["journal_opened"] = sum(
                item["opened"] for item in report["before"]["configurations"]
            )
            report["journal_export_sha256"] = sha256(original).hexdigest()
            check_book(playwright, args, "after", args.after, report, original)
        report.update(verdict="pass", storage_untouched=True)
    finally:
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    configs = len(report["after"]["configurations"])
    print(f"PASS touch controls in {configs} configurations")


if __name__ == "__main__":
    main()
