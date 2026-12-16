#!/usr/bin/env python3
"""Verify the extracted House of Hours browser kit using a new offline profile."""

import argparse
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import expect, sync_playwright

CHECKSUMS = Path(__file__).with_name("KIT-SHA256SUMS")
HTML_FILES = {"Undertaking.html", "LESSONS.html", "PLAY.html", "JOURNAL.html"}
CAMPAIGN_EXPORT = "Export .sav"
LESSON_EXPORT = "Export lesson .sav"
VISIT_EXPORT = "Export visit .sav"


def advance(frame, n):
    frame.evaluate("n => advance(n)", n)


def press(page, frame, key, n=40):
    page.keyboard.down(key)
    advance(frame, 6)
    page.keyboard.up(key)
    advance(frame, n)


def enter_game(page, frame):
    frame.locator("canvas").click()
    advance(frame, 230)
    press(page, frame, "z", 65)
    press(page, frame, "z", 200)


def save_game(page, frame):
    frame.locator("canvas").click()
    press(page, frame, "Enter", 35)
    press(page, frame, "z", 120)


def download(page, control):
    with page.expect_download() as event:
        control.click()
    file = event.value
    data = file.path().read_bytes()
    assert len(data) == 8192
    return file.suggested_filename, data


def export_game(page, frame, label):
    frame.locator("#files").click()
    button = frame.locator("#export")
    expect(button).to_have_text(label)
    exported = download(page, button)
    frame.locator("#close").click()
    return exported


def battery_from_browser(page):
    encoded = page.evaluate("localStorage.getItem(storageKey)")
    return b64decode(encoded) if encoded else None


def rollback_backup(page):
    encoded = page.evaluate("localStorage.getItem(backupKey)")
    return b64decode(encoded) if encoded else None


def use_open_dialog(page):
    detail = page.locator("#transfer").inner_text()
    assert "Restarting loses unsaved play." in detail
    assert "Save in the game when you are ready to keep this copy." in detail
    expect(page.locator("#replace")).to_have_text("Open copy & restart")
    page.locator("#replace").click()
    assert page.evaluate("trial")


def import_game(page, fixture):
    page.locator("#files").click()
    expect(page.locator("#dialog-title")).to_have_text("Guide & journal")
    importer = page.get_by_role("button", name="Import .sav", exact=True)
    with page.expect_file_chooser() as chooser:
        importer.click()
    chooser.value.set_files(fixture)
    expect(page.locator("#replace")).to_be_visible()
    use_open_dialog(page)


def child_session(page, selector, live=True):
    iframe = page.locator(selector)
    assert iframe.get_attribute("sandbox") == "allow-scripts allow-downloads"
    frame = iframe.element_handle().content_frame()
    if live:
        frame.wait_for_function("!!window.draw")
    assert frame.evaluate("self.origin === 'null'")
    return frame


def digest(data):
    return sha256(data).hexdigest()


def lcd_png(src):
    image = Image.open(BytesIO(b64decode(src.split(",")[1]))).convert("RGB")
    assert image.size == (160, 144)
    return image.tobytes().translate(bytes(value >> 3 for value in range(256)))


def kit_checksums(kit):
    actual = {}
    for line in CHECKSUMS.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split(maxsplit=1)
        path = kit / relative
        if not path.is_file():
            raise ValueError(f"Missing kit file: {relative}")
        if path.resolve() != path:
            raise ValueError(f"Expected an extracted file, found a symlink: {relative}")
        checksum = digest(path.read_bytes())
        if checksum != expected:
            raise ValueError(f"{relative}: expected {expected}, found {checksum}")
        actual[relative] = checksum
    journals = {path.relative_to(kit).as_posix() for path in (kit / "journals").glob("*.sav")}
    if journals != actual.keys() - HTML_FILES:
        raise ValueError("Expected the sixteen original .sav checkpoints in journals/")
    return actual


def check_browser(page, kit):
    results = {}

    def visit(file, anchor=""):
        page.goto((kit / file).as_uri() + anchor)
        page.bring_to_front()

    visit("Undertaking.html")
    page.wait_for_function("!!window.draw")
    first_seed = kit / "journals" / "undertaking-deed.sav"
    second_seed = kit / "journals" / "undertaking-commission.sav"
    assert battery_from_browser(page) is None

    import_game(page, first_seed)
    assert battery_from_browser(page) is None
    enter_game(page, page)
    save_game(page, page)
    assert not page.evaluate("trial"), page.locator("#flash").inner_text()
    first = battery_from_browser(page)
    assert first and first != first_seed.read_bytes()
    assert export_game(page, page, CAMPAIGN_EXPORT) == ("undertaking-hours.sav", first)
    print("PASS campaign signed save and normal export", flush=True)

    page.reload()
    page.wait_for_function("!!window.draw")
    assert export_game(page, page, CAMPAIGN_EXPORT) == ("undertaking-hours.sav", first)
    import_game(page, second_seed)
    assert battery_from_browser(page) == first
    assert export_game(page, page, CAMPAIGN_EXPORT)[1] == second_seed.read_bytes()
    page.reload()
    page.wait_for_function("!!window.draw")
    assert export_game(page, page, CAMPAIGN_EXPORT)[1] == first
    print("PASS opening an imported copy leaves the saved campaign intact after reload", flush=True)

    import_game(page, second_seed)
    enter_game(page, page)
    save_game(page, page)
    assert not page.evaluate("trial")
    second = battery_from_browser(page)
    assert second and second != first and second != second_seed.read_bytes()
    assert rollback_backup(page) == first
    page.reload()
    page.wait_for_function("!!window.draw")
    assert export_game(page, page, CAMPAIGN_EXPORT)[1] == second

    page.locator("#files").click()
    rollback = page.locator("#rollback")
    expect(rollback).to_have_text("Reopen previous save · Shift 0")
    rollback.click()
    use_open_dialog(page)
    assert battery_from_browser(page) == second
    assert export_game(page, page, CAMPAIGN_EXPORT)[1] == first
    enter_game(page, page)
    save_game(page, page)
    assert not page.evaluate("trial")
    restored = battery_from_browser(page)
    assert restored and restored != second
    assert rollback_backup(page) == second
    print("PASS rollback opens as a trial and saving it replaces the browser save, keeping one previous copy", flush=True)
    results["campaign"] = {
        "controls": ["Guide & journal", CAMPAIGN_EXPORT, "Import .sav",
                     "Open copy & restart", "Reopen previous save · Shift 0"],
        "filename": "undertaking-hours.sav",
        "first_signed_sha256": digest(first),
        "replacement_sha256": digest(second),
        "restored_sha256": digest(restored),
    }

    visit("LESSONS.html", "#the-widows-claim")
    lesson_opener = page.locator("#the-widows-claim button")
    lesson_opener.click()
    lesson_frame = "#session-frame iframe"
    lesson = child_session(page, lesson_frame)
    lesson_name, lesson_initial = export_game(page, lesson, LESSON_EXPORT)
    enter_game(page, lesson)
    save_game(page, lesson)
    changed_name, lesson_after = export_game(page, lesson, LESSON_EXPORT)
    assert lesson_name == changed_name == "undertaking-the-widows-claim-visit.sav"
    assert lesson_initial != lesson_after
    reset_lesson = page.get_by_role("button", name="Reset lesson", exact=True)
    close_lesson = page.get_by_role("button", name="Close lesson", exact=True)
    reset_lesson.click()
    assert export_game(page, child_session(page, lesson_frame), LESSON_EXPORT)[1] == lesson_initial
    close_lesson.click()
    page.locator(lesson_frame).wait_for(state="detached")
    lesson_opener.click()
    assert export_game(page, child_session(page, lesson_frame), LESSON_EXPORT)[1] == lesson_initial
    close_lesson.click()
    results["lesson"] = {
        "controls": ["Reset lesson", "Close lesson", LESSON_EXPORT],
        "filename": lesson_name,
        "starter_sha256": digest(lesson_initial),
        "signed_copy_sha256": digest(lesson_after),
    }
    print("PASS lesson reopens and resets to original before and after a signed export", flush=True)

    visit("PLAY.html", "#visit-deed")
    play_opener = page.locator("#visit-deed button[data-play]")
    original = first_seed.read_bytes()
    download_link = page.get_by_role("link", name="Download .sav for First steam", exact=True)
    assert download(page, download_link) == (first_seed.name, original)
    play_opener.click()
    play_iframe = "#session-frame iframe"
    player = child_session(page, play_iframe)
    name, play_initial = export_game(page, player, VISIT_EXPORT)
    assert play_initial == original
    enter_game(page, player)
    save_game(page, player)
    after_name, play_after = export_game(page, player, VISIT_EXPORT)
    assert name == after_name == "undertaking-deed-visit.sav"
    assert play_after != play_initial
    close_visit = page.get_by_role("button", name="Close visit", exact=True)
    close_visit.click()
    page.locator(play_iframe).wait_for(state="detached")
    play_opener.click()
    assert export_game(page, child_session(page, play_iframe), VISIT_EXPORT)[1] == original
    close_visit.click()
    results["visit"] = {
        "controls": ["Download .sav", VISIT_EXPORT, "Close visit"],
        "filename": name,
        "starter_sha256": digest(play_initial),
        "signed_copy_sha256": digest(play_after),
    }
    print("PASS Field Book visit save and close/reopen", flush=True)

    visit("JOURNAL.html")
    page.locator("#find").fill("Shaw takes the works")
    page.locator("#list").get_by_role("button", name=re.compile("Shaw takes the works")).click()
    for _ in range(3):
        page.locator("#stepL").click()
    assert page.locator("#cap").inner_text() == "Restored"
    jump = page.get_by_role("button", name="Play this screen")
    replay_iframe = "#game iframe"
    journal_close = page.get_by_role("button", name="Close visit", exact=True)
    baseline = lcd_png(page.locator("#lcd").get_attribute("src"))

    def replay():
        jump.click()
        frame = child_session(page, replay_iframe, live=False)
        handover = frame.get_by_role("button", name="Take over", exact=True)
        expect(handover).to_be_visible(timeout=30000)
        expect(frame.locator("#journeyProgressLabel")).to_have_text("Screen matched · Game paused")
        current = frame.locator("canvas").evaluate("c => c.toDataURL()")
        assert lcd_png(current) == baseline
        handover.click()
        frame.wait_for_function("!!window.draw")
        return frame

    journal = replay()
    replay_name, replay_initial = export_game(page, journal, VISIT_EXPORT)
    save_game(page, journal)
    _, replay_after = export_game(page, journal, VISIT_EXPORT)
    assert replay_after != replay_initial
    journal_close.click()
    page.locator(replay_iframe).wait_for(state="detached")
    journal = replay()
    assert export_game(page, journal, VISIT_EXPORT)[1] == replay_initial
    journal_close.click()
    results["replay"] = {
        "controls": ["Play this screen", "Screen matched · Game paused", "Take over",
                     VISIT_EXPORT, "Close visit"],
        "filename": replay_name,
        "starter_sha256": digest(replay_initial),
        "signed_copy_sha256": digest(replay_after),
        "matched_lcd_rgb555_sha256": digest(baseline),
    }
    visit("Undertaking.html")
    page.wait_for_function("!!window.draw")
    assert battery_from_browser(page) == restored and rollback_backup(page) == second
    for name, battery in ((lesson_name, lesson_after), (after_name, play_after), (replay_name, replay_after)):
        import_game(page, {"name": name, "mimeType": "application/octet-stream", "buffer": battery})
        assert export_game(page, page, CAMPAIGN_EXPORT)[1] == battery
        assert battery_from_browser(page) == restored and rollback_backup(page) == second
        page.reload()
        page.wait_for_function("!!window.draw")
    results["imported_disposable_exports"] = [lesson_name, after_name, replay_name]
    print("PASS lesson, visit, and replay export all reopen as campaign trial copies", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path, help="Directory containing the extracted browser kit")
    parser.add_argument("--chromium", required=True, type=Path, help="Playwright Chromium executable")
    parser.add_argument("--out", required=True, type=Path, help="New or empty evidence directory outside the kit")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so verification assertions execute")
    kit, chromium, out = (path.resolve() for path in (args.kit, args.chromium, args.out))
    if not chromium.is_file():
        parser.error(f"Chromium executable was not found: {chromium}")
    if out.is_relative_to(kit) or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        parser.error("Use a new or empty output directory outside the extracted kit")
    player_tests = Path.cwd() / "mine/campaign"
    if not (player_tests / "player_test.py").is_file():
        parser.error("Run this command from the Ono Sendai checkout root")
    sys.path.insert(0, str(player_tests))
    from player_test import CLOCK

    try:
        before = kit_checksums(kit)
    except ValueError as error:
        parser.error(str(error))
    out.mkdir(parents=True, exist_ok=True)

    flags = ["--disable-background-networking"]
    if sys.platform == "darwin":
        flags += ["--single-process", "--in-process-gpu", "--no-zygote"]
    requests, errors = [], []
    with TemporaryDirectory(dir=out, prefix="profile-") as profile, sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            profile, executable_path=str(chromium), headless=True, offline=True,
            accept_downloads=True, downloads_path=str(Path(profile) / "downloads"),
            viewport={"width": 1050, "height": 850}, args=flags,
        )
        try:
            context.add_init_script(CLOCK)
            context.route(re.compile(r"^https?://"), lambda route: route.abort())
            page = context.new_page()
            page.set_default_timeout(10000)
            page.on("pageerror", lambda error: errors.append(str(error)))

            def record_request(request):
                if not request.url.startswith(("file:", "data:", "blob:", "about:")):
                    requests.append(request.url)

            page.on("request", record_request)
            results = check_browser(page, kit)
            assert not requests and not errors, (requests, errors)
        finally:
            context.close()

    assert kit_checksums(kit) == before
    report = {
        "verdict": "pass",
        "kit_html_sha256": {name: before[name] for name in sorted(HTML_FILES)},
        "original_journal_count": len(before.keys() - HTML_FILES),
        "kit_unchanged": True,
        "disposable_profile_removed": True,
        **results,
        "external_requests": requests,
        "page_errors": errors,
    }
    with (out / "verified-controls.json").open("x", encoding="utf-8") as result:
        json.dump(report, result, ensure_ascii=False, indent=2)
        result.write("\n")
    print("PASS playback, campaign isolation, digest verification, and profile cleanup", flush=True)


if __name__ == "__main__":
    main()
