#!/usr/bin/env python3
"""Qualify the lesson shelf with the project's offline fieldbook harness."""
import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copyfile
import sys
from urllib.parse import urldefrag
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from build_lessons import CHAPTERS, EXPECTED_PLAYER, EXPECTED_ROM, EXPECTED_SYMBOLS, MANIFEST, REPO

PAD = dict(A=0, B=1, select=8, start=9, up=12, down=13, left=14, right=15)
KEYS = dict(A="z", B="x", select="Shift", start="Enter",
            up="ArrowUp", down="ArrowDown", left="ArrowLeft", right="ArrowRight")
GAMEPAD = """
if (window !== window.top) {
    const pad = {connected: true, mapping: 'standard', axes: [0, 0],
        buttons: Array.from({length: 16}, () => ({pressed: false}))};
    navigator.getGamepads = () => [pad];
    window.pad = (index, down) => pad.buttons[index].pressed = down;
}
"""


def digest(data):
    return sha256(data).hexdigest()


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO, help="Ono Sendai checkout")
    parser.add_argument("--rom", type=Path, required=True,
                        help="Verified undertaking.gbc alongside undertaking.noi and linked Undertaking.html")
    parser.add_argument("--html", type=Path, required=True, help="Rebuilt LESSONS.html")
    parser.add_argument("--campaign", type=Path, help="Delivered full-game player for the shelf link")
    parser.add_argument("--chromium", type=Path, required=True, help="Playwright Chromium executable")
    parser.add_argument("--out", type=Path, required=True, help="Evidence directory")
    return parser.parse_args()


def main():
    args = parse()
    sys.path.insert(0, str(args.repo.resolve() / "acceptance/undertaking-hours/fieldbook"))
    from check import CLOCK, SENTINELS, STORAGE_PROBE, capture_native, compare, download, lcd, winning_slot

    if (
        digest(args.rom.read_bytes()) != EXPECTED_ROM
        or digest(args.rom.with_suffix(".noi").read_bytes()) != EXPECTED_SYMBOLS
        or digest(args.rom.with_name("Undertaking.html").read_bytes()) != EXPECTED_PLAYER
        or digest(args.html.read_bytes()) != MANIFEST["html_sha256"]
    ):
        raise ValueError("Expected the archived ROM, linked symbols and lesson page")
    dst = args.out.resolve()
    dst.mkdir(parents=True, exist_ok=True)
    html = dst / "LESSONS.html"
    if args.html.resolve() != html:
        copyfile(args.html, html)
    campaign = dst / "Undertaking.html"
    source_player = (args.campaign or args.rom.with_name("Undertaking.html")).resolve()
    if source_player != campaign:
        copyfile(source_player, campaign)

    # Simulate the original main game key, the revised kit's edition key,
    # the previous-save key and an unrelated browser record.
    markers = dict(SENTINELS)
    edition_key = f"undertaking.hours.clock.{EXPECTED_ROM}.7"
    markers[edition_key] = "Clock Edition test journal"
    markers[edition_key + ".previous"] = "Clock Edition previous test journal"
    storage = STORAGE_PROBE.replace("SENTINELS", json.dumps(markers))
    storage = "if (window !== window.top || !location.pathname.endsWith('/Undertaking.html')) {" + storage + "}"
    flags = ["--single-process", "--in-process-gpu", "--no-zygote"] if sys.platform == "darwin" else []
    with TemporaryDirectory(dir=dst, prefix="profile-") as profile, sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            profile, executable_path=str(args.chromium), args=flags, headless=True,
            offline=True, viewport={"width": 1440, "height": 1000}, has_touch=True,
            accept_downloads=True,
        )
        try:
            context.add_init_script(CLOCK)
            context.add_init_script(storage)
            context.add_init_script(GAMEPAD)
            context.route(re.compile(r"^https?://"), lambda route: route.abort())
            page = context.new_page()
            page.set_default_timeout(12000)
            errors, external = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def record_request(request):
                url = urldefrag(request.url).url
                if url not in (html.as_uri(), campaign.as_uri()) and not url.startswith(("blob:", "data:")):
                    external.append(url)

            page.on("request", record_request)
            page.goto(html.as_uri())
            page.bring_to_front()
            assert page.locator('meta[name="rom-sha256"]').get_attribute("content") == EXPECTED_ROM
            slugs = list(MANIFEST["lessons"])
            assert page.locator(".lesson").evaluate_all("cards => cards.map(card => card.id)") == slugs
            assert page.title() == "Undertaking · Clock Edition · Practice lessons"
            assert page.locator("#first-shifts .lesson").last.locator("h3").text_content() == "The widow’s claim"
            assert "Sleeper" not in page.locator("body").inner_text()
            assert page.locator(".lesson").last.get_attribute("id") == "one-more-vote"
            assert "late game" in page.locator("#one-more-vote .shift").text_content().lower()
            assert not page.locator("#lesson-player iframe").count()
            assert page.locator(".lesson img").evaluate_all(
                "(imgs, count) => new Set(imgs.map(i=>i.currentSrc)).size === count && imgs.every(i=>i.complete && i.naturalWidth===160)",
                len(slugs),
            )
            page.screenshot(path=dst / "desktop.png", full_page=True)
            page.screenshot(path=dst / "desktop-first-view.png")
            for width, height in ((320, 568), (390, 844), (560, 760), (768, 1024), (1024, 768), (1440, 1000)):
                page.set_viewport_size({"width": width, "height": height})
                assert page.evaluate("document.documentElement.scrollWidth") == width
                assert page.locator(".lesson").evaluate_all("cards=>cards.every(c=>c.clientWidth===c.scrollWidth)")
                if width == 390:
                    page.screenshot(path=dst / "phone-first-view.png")
                    page.locator("#a-spare-hand").screenshot(path=dst / "phone-lesson.png")
            # Exercise every link, including the keyboard skip and the
            # user's separate full-game route, with Networking set offline.
            links = []
            for link in page.locator("a").all():
                target = link.get_attribute("href")
                if link.evaluate("a=>a.classList.contains('skip')"):
                    link.focus()
                    link.press("Enter")
                    page.wait_for_function("location.hash === '#lesson-list'")
                    links.append(target)
                    continue
                if target == "./Undertaking.html":
                    link.click()
                    page.wait_for_url(campaign.as_uri())
                    page.wait_for_function("!!window.draw")
                    assert page.locator('meta[name="rom-sha256"]').get_attribute("content") == EXPECTED_ROM
                    page.go_back()
                    links.append(target)
                    continue
                summary = link.locator("xpath=ancestor::details/summary")
                if summary.count() and not link.is_visible():
                    summary.click()
                link.click()
                page.wait_for_function("hash => location.hash === hash", arg=target)
                assert page.locator("body" if target == "#top" else target).is_visible()
                assert not page.locator("#lesson-player iframe").count()
                links.append(target)
            page.locator(".controls summary").click()
            assert page.get_by_text("Arrow keys or controller D-pad").is_visible()

            def child_frame():
                iframe = page.locator("#session-frame iframe")
                assert iframe.get_attribute("sandbox") == "allow-scripts allow-downloads"
                assert iframe.get_attribute("allow") == "gamepad *"
                child = iframe.element_handle().content_frame()
                child.wait_for_function("!!window.draw")
                page.wait_for_function("document.activeElement === document.querySelector('#session-frame iframe')")
                assert child.evaluate("self.origin") == "null"
                assert child.locator("#notice").text_content() == ""
                return child

            def export(child, slug):
                child.locator("#files").click()
                name, battery = download(page, child.locator("#export"))
                assert name == f"undertaking-{slug}-lesson.sav"
                child.locator("#close").click()
                return battery

            provenance = MANIFEST["lessons"]
            rendered_saves = json.loads(page.locator("#packed-saves").text_content())
            entries = [entry for _, _, _, group in CHAPTERS for entry in group]
            findings = {}
            for index, entry in enumerate(entries):
                slug, title, shift, quarter, *_ = entry
                page.goto(html.as_uri() + "#" + slug)
                assert page.evaluate("document.querySelector(':target')?.id") == slug
                assert page.locator(f"#{slug} .shift").text_content().startswith(f"Shift {shift} · {quarter}/4 spent")
                assert not page.locator("#session-frame iframe").count()
                opener = page.get_by_role("button", name=f"Play lesson {title}")
                opener.click()
                child = child_frame()
                initial = b64decode(rendered_saves[slug])
                assert digest(initial) == provenance[slug]["journal_sha256"]
                lesson = {"shift": shift}
                native_dst = dst / "native" / slug
                result, native_export, native_quarter = capture_native(
                    args.rom.resolve(), lesson, initial, native_dst, sign=index == 0,
                )
                assert native_quarter == quarter, (slug, native_quarter, quarter)
                matches = compare(child, native_dst, result)
                after = export(child, slug)
                if index == 0:
                    opening = result
                    opening_dir = native_dst
                    assert after != initial
                    assert winning_slot(after) == winning_slot(native_export)
                    offset = 0 if after[4083] == winning_slot(after)[0] else 4096
                    end = offset + 4080
                    size = int.from_bytes(after[end + 10:end + 12], "little")
                    assert after[offset:offset + size] == native_export[offset:offset + size]
                    assert after[end:end + 13] == native_export[end:end + 13]
                else:
                    assert after == initial
                assert child.evaluate("storageTouches") == []

                # Reset replaces the opaque iframe and uses the original
                # signed journal, including after a real in-game save.
                page.locator("#reset-lesson").click()
                restarted = child_frame()
                assert restarted != child
                assert export(restarted, slug) == initial
                assert restarted.evaluate("storageTouches") == []
                page.locator("#close-lesson").click()
                page.locator("#session-frame iframe").wait_for(state="detached")
                assert opener.evaluate("el=>document.activeElement===el")

                # Reopening must read the same original again.
                opener.click()
                reopened = child_frame()
                assert export(reopened, slug) == initial
                page.locator("#close-lesson").click()
                page.locator("#session-frame iframe").wait_for(state="detached")
                assert opener.evaluate("el=>document.activeElement===el")
                findings[slug] = {
                    "shift": shift, "quarter": native_quarter, "native_matches": matches,
                    "original_sha256": digest(initial), "latest_export_sha256": digest(after),
                    "reset_restores_original": True, "reopen_restores_original": True,
                }
                print("PASS", slug, "shift", shift, "quarter", native_quarter, flush=True)

            def play_opening(child, touch=False):
                def check_frame(name):
                    actual = lcd(b64decode(child.evaluate("screenPNG()")))
                    expected = lcd((opening_dir / f"{name}.png").read_bytes())
                    assert actual == expected, (name, "touch" if touch else "keyboard")

                frame = 0
                for source, target in (("title", "ticket"), ("ticket", "restored")):
                    source_frame = opening["captures"][source]["frame"]
                    target_frame = opening["captures"][target]["frame"]
                    child.evaluate("advance", source_frame - frame)
                    check_frame(source)
                    hold = opening["hold_frames"]
                    if touch:
                        child.locator('[data-key="A"]').tap()
                    else:
                        page.keyboard.down("z")
                    child.evaluate("advance", hold)
                    if not touch:
                        page.keyboard.up("z")
                    child.evaluate("advance", target_frame - source_frame - hold)
                    frame = target_frame
                    check_frame(target)

            page.goto(html.as_uri() + "#a-spare-hand")
            page.get_by_role("button", name="Play lesson A spare hand").click()
            child = child_frame()
            child.evaluate("advance(70)")
            page.screenshot(path=dst / "desktop-player-title.png")
            # Real user inputs against the player's own keyboard handlers.
            for name, key in KEYS.items():
                control = child.locator(f'[data-key="{name}"]')
                page.keyboard.down(key)
                child.evaluate("advance(2)")
                assert "on" in control.get_attribute("class").split(), (name, "keyboard")
                page.keyboard.up(key)
                child.evaluate("advance(20)")
            page.locator("#reset-lesson").click()
            child = child_frame()
            play_opening(child)
            page.screenshot(path=dst / "desktop-player-resumed.png")

            # Pointer/touch captures on every stock on-screen control.
            page.set_viewport_size({"width": 390, "height": 844})
            for name in PAD:
                control = child.locator(f'[data-key="{name}"]')
                control.tap()
                child.evaluate("advance(2)")
                assert "on" in control.get_attribute("class").split(), (name, "touch")
                child.evaluate("advance(20)")
            page.locator("#reset-lesson").click()
            child = child_frame()
            play_opening(child, touch=True)
            page.screenshot(path=dst / "phone-player-resumed.png")
            for width, height in ((320, 568), (390, 844), (568, 320), (844, 390), (1440, 900)):
                page.set_viewport_size({"width": width, "height": height})
                expect(page.locator("#close-lesson")).to_be_in_viewport()
                child.wait_for_function("""() => {
                    const box = document.querySelector('canvas').getBoundingClientRect();
                    return box.left >= 0 && box.right <= innerWidth;
                }""")
                assert page.evaluate("document.documentElement.scrollWidth") == width

            # Browser cannot attach a real controller in this disposable
            # profile. Feed standard Gamepad API snapshots to native polling.
            for name, index in PAD.items():
                control = child.locator(f'[data-key="{name}"]')
                child.evaluate("advance(2)")
                child.evaluate("i=>pad(i,true)", index)
                child.evaluate("advance(3)")
                assert "on" in control.get_attribute("class").split(), (name, "gamepad")
                child.evaluate("i=>pad(i,false)", index)
                child.evaluate("advance(18)")
            assert child.evaluate("storageTouches") == []
            page.locator("#close-lesson").click()
            assert page.evaluate("storageTouches") == []
            assert page.evaluate("testStorageSnapshot()") == markers
            assert not errors and not external, (errors, external)
        finally:
            context.close()

    report = {
        "verdict": "pass", "rom_sha256": EXPECTED_ROM, "html_sha256": digest(html.read_bytes()),
        "linked_player_sha256": EXPECTED_PLAYER, "campaign_player_sha256": digest(campaign.read_bytes()),
        "external_requests": external, "page_errors": errors, "storage_untouched": True,
        "links": links, "keyboard": list(KEYS), "touch": list(PAD), "simulated_standard_gamepad": list(PAD),
        "keyboard_resume": True, "touch_resume": True,
        "lessons": findings,
    }
    (dst / "browser.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS offline links, {len(findings)} native checkpoints, export, reset, close and all pads")


if __name__ == "__main__":
    main()
