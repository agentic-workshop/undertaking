#!/usr/bin/env python3
"""Verify the packed native Hours cartridge through offline Chromium controls."""
from argparse import ArgumentParser
from base64 import b64decode, b64encode
from binascii import crc_hqx
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MINE = ROOT / "mine"
ROM = MINE / "build/campaign-hours/undertaking.gbc"
V4 = HERE / "source-v4.sav"
OLDER = ROOT / "acceptance/undertaking-trials/journeys/exchange"
FIXTURES = {4: V4, 5: OLDER / "source-v5.sav", 6: OLDER / "all-v6.sav"}
STORAGE = "undertaking.hours.journal.7"
BACKUP = STORAGE + ".previous"
EARLIER_KEYS = {4: "undertaking.journal.4", 5: "undertaking.journal.5", 6: "undertaking.trials.journal.6"}

sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
from player_test import CLOCK, advance, lcd, screen, sizes, upload


def digest(data):
    return sha256(data).hexdigest()


def signed_slots(data):
    assert len(data) == 8192
    slots = []
    for start in (0, 4096):
        header = data[start+4080:start+4096]
        version, sequence, mate = header[2:5]
        size = int.from_bytes(header[10:12], "little")
        if not (header[:2] == b"UT" and 4 <= version <= 7 and sequence ^ mate == 255 and
                header[9] == 124 and 0 < header[12] < 8 and 0 < size <= 4080):
            continue
        body = data[start:start+size]
        crc = crc_hqx(header[7:13], crc_hqx(body, 65535) ^ sequence ^ (version if version > 4 else 0))
        if crc == int.from_bytes(header[5:7], "little"):
            slots.append(dict(start=start, version=version, turn=int.from_bytes(header[7:9], "little"),
                              sequence=sequence, record_sha256=digest(body+header[:13])))
    if len(slots) == 2 and not 0 < ((slots[1]["sequence"]-slots[0]["sequence"]) & 255) < 128:
        slots.reverse()
    return slots


def verify_packer(work, rom):
    html = work / "Undertaking.html"
    cmd = ["node", "house/pack.mjs", "--campaign", "--hours", "--input"]
    run([*cmd, str(rom), "--output", str(html)], cwd=MINE, check=True)
    data = rom.read_bytes()
    assert len(data) == 2*1024*1024 and data[0x147:0x14a] == b"\x1b\x06\x02"
    page = html.read_text()
    embedded = re.search(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", page)
    assert embedded and b64decode(embedded[1], validate=True) == data
    assert f'<meta name="rom-sha256" content="{digest(data)}">' in page
    bad = work / "altered.gbc"
    corrupted = bytearray(data)
    corrupted[-1] ^= 1
    bad.write_bytes(corrupted)
    refused = work / "refused.html"
    candidate = run([*cmd, str(bad), "--output", str(refused)], cwd=MINE, capture_output=True)
    assert candidate.returncode and b"checksum mismatch" in candidate.stderr and not refused.exists()
    wrong = ROOT / "acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.gbc"
    candidate = run([*cmd, str(wrong), "--output", str(refused)], cwd=MINE, capture_output=True)
    assert candidate.returncode and b"Expected the 2 MiB" in candidate.stderr and not refused.exists()
    return html, dict(rom_sha256=digest(data), html_sha256=digest(page.encode()), bytes=len(data),
                      refused=["changed cartridge byte", "Balance Trials cartridge"])


def native_run(folder, rom, data=None, save=True):
    """Independent native LCD/SRAM reference, with all actions sent to the pad."""
    os.environ["UNDERTAKING_HOURS"] = "1"
    from playtest import Run

    play = Run(folder, ram=data, rom=rom)
    try:
        play.capture("title")
        if data:
            play.resume(signed_slots(data)[-1]["turn"])
            if save:
                play.save("signed")
        else:
            play.key("a", "ORIGIN")
            play.key("select", "ORIGIN")
            play.capture("first-deed")
    finally:
        trace, ram = play.stop()
    return trace, ram


def open_file(context, html, result):
    page = context.new_page()
    page.set_default_timeout(12000)
    page.on("pageerror", lambda exc: result["page_errors"].append(str(exc)))
    page.on("request", lambda req: result["external_requests"].append(req.url)
            if not req.url.startswith(("file:", "blob:", "data:")) else None)
    page.add_init_script(CLOCK)
    page.goto(html.as_uri())
    page.bring_to_front()
    page.wait_for_function("!!window.draw")
    assert page.locator("#notice").text_content() == ""
    assert page.title() == "Undertaking · House of Hours"
    assert page.locator("meta[name=rom-sha256]").get_attribute("content") == result["rom_sha256"]
    assert page.evaluate("[storageKey, backupKey]") == [STORAGE, BACKUP]
    return page


def compare(page, folder, trace):
    eyes = {f"{name}@{offset}": {"frame": entry["frame"]+offset}
            for name, entry in trace["captures"].items() for offset in (0, -1, 1)}
    shots = page.evaluate("trace => replay(trace,trace.frames+1,true)", dict(trace, captures=eyes))
    assert shots.keys() == eyes.keys()
    result = {}
    for name in trace["captures"]:
        expected = lcd((folder / f"{name}.png").read_bytes())
        for offset in (0, -1, 1):
            png = b64decode(shots[f"{name}@{offset}"])
            if lcd(png) == expected:
                result[name] = dict(frame_offset=offset, rgb555_sha256=digest(expected))
                break
        else:
            (folder / f"{name}-browser.png").write_bytes(b64decode(shots[f"{name}@0"]))
            raise AssertionError(f"LCD differs for {folder.name}/{name}")
    return result


def get(page, key=STORAGE):
    encoded = page.evaluate("key => localStorage.getItem(key)", key)
    return b64decode(encoded, validate=True) if encoded else None


def export(page, name):
    with page.expect_download() as event:
        page.locator("#export").tap()
    download = event.value
    assert download.suggested_filename == name
    return download.path().read_bytes()


def close_dialog(page, button="#close"):
    page.evaluate("""() => {
        window.closedGuide = false;
        dialog.addEventListener('close', () => window.closedGuide = true, {once:true});
    }""")
    page.locator(button).tap()
    page.wait_for_function("closedGuide")
    assert page.locator("dialog").is_hidden()


def open_copy(page):
    assert page.locator("#confirm").is_visible()
    close_dialog(page, "#replace")


def imports(page, work, references):
    result = {}
    current = None
    fixtures = {version: file.read_bytes() for version, file in FIXTURES.items()}
    old = {EARLIER_KEYS[version]: b64encode(data).decode() for version, data in fixtures.items()}
    page.evaluate("items => Object.entries(items).forEach(([k,v]) => localStorage.setItem(k,v))", old)
    assert get(page) is None and get(page, BACKUP) is None

    for version, data in fixtures.items():
        assert signed_slots(data)[-1]["version"] == version
        page.locator("#files").tap()
        upload(page, data)
        assert page.locator("#confirm").is_visible()
        page.locator("#cancel").tap()
        assert page.locator("#confirm").is_hidden() and get(page) == current
        upload(page, data)
        open_copy(page)
        assert get(page) == current
        page.locator("#files").tap()
        assert export(page, f"undertaking-copy-v{version}.sav") == data
        close_dialog(page)

        trace, ram = references[version]
        result[version] = compare(page, work / f"native-v{version}", trace)
        committed = get(page)
        assert committed is not None and committed != current
        assert signed_slots(committed) == signed_slots(ram)
        assert signed_slots(committed)[-1]["version"] == 7
        assert get(page, BACKUP) == current
        current = committed
        result[version]["input_sha256"] = digest(data)
        result[version]["signed_record"] = signed_slots(current)[-1]
        assert all(page.evaluate("k => localStorage.getItem(k)", key) == value for key, value in old.items())
    return result, current, get(page, BACKUP), old


def corrupt_files(page, work, rom, current, backup):
    page.locator("#files").tap()
    assert export(page, "undertaking-hours.sav") == current
    newest = signed_slots(current)[-1]["start"]
    corrupted = bytearray(current)
    corrupted[newest+37] ^= 1
    # A torn newer page can still leave the older signed page available.
    upload(page, bytes(corrupted))
    assert page.locator("#confirm").is_visible()
    page.locator("#cancel").tap()
    rejections = (b"short", bytes(8192), bytes(corrupted[newest:newest+4096])+bytes(4096))
    for bad in rejections:
        upload(page, bad)
        assert page.locator("#confirm").is_hidden()
        assert "Your current game is unchanged" in page.locator("#transfer").text_content()
        assert get(page) == current and get(page, BACKUP) == backup
    folder = work / "native-fallback"
    fallback = bytes(corrupted)
    trace, _ = native_run(folder, rom, fallback, save=False)
    upload(page, fallback)
    open_copy(page)
    scenes = compare(page, folder, trace)
    assert get(page) == current and get(page, BACKUP) == backup
    return scenes


def presentation(page, work, fresh):
    result = {"integer_scale": sizes(page), "screens": {}}
    advance(page, fresh["captures"]["title"]["frame"])
    title = lcd(screen(page))
    for name,width,height in (("desktop",1440,900), ("narrow",390,844)):
        page.set_viewport_size({"width":width, "height":height})
        png = page.screenshot(path=work / f"{name}.png")
        result["screens"][name] = digest(png)

    page.keyboard.press("Escape")
    assert page.locator("#paused").is_visible()
    page.get_by_role("button", name="A", exact=True).tap()
    advance(page, 8)
    assert lcd(screen(page)) == title
    page.locator("#paused").tap()
    assert page.locator("#paused").is_hidden()
    page.get_by_role("button", name="A", exact=True).tap()
    select_at = fresh["pad"][1][0]
    advance(page, select_at-fresh["pad"][0][0])
    page.keyboard.press("Shift")
    advance(page, fresh["captures"]["first-deed"]["frame"]-select_at)
    assert lcd(screen(page)) == lcd((work / "native-fresh/first-deed.png").read_bytes())
    page.keyboard.down("ArrowRight")
    advance(page, 3)
    assert page.locator("[data-key=right].on").count() == 1
    page.keyboard.up("ArrowRight")
    advance(page, 8)
    assert not page.locator("[data-key].on").count()

    page.locator("#files").tap()
    dialog = page.locator("dialog")
    text = dialog.text_content()
    assert "[i]" in text and "Mine Office" in text and "Cabinet" in text
    assert "trial terms" not in text and "East order" not in text
    result["screens"]["guide"] = digest(page.screenshot(path=work / "guide.png"))
    return result


def verify_browser(playwright, profile, executable, html, work, rom, result):
    def launch():
        # A single process permits a throw-away test profile on macOS runner sandboxes.
        args = ["--single-process", "--in-process-gpu", "--no-zygote"] if sys.platform == "darwin" else []
        return playwright.chromium.launch_persistent_context(
            profile, executable_path=executable, headless=True, args=args, offline=True,
            has_touch=True, viewport={"width":1440,"height":900}, accept_downloads=True,
        )

    fresh, _ = native_run(work / "native-fresh", rom)
    references = {version: native_run(work / f"native-v{version}", rom, fixture.read_bytes())
                  for version, fixture in FIXTURES.items()}

    context = launch()
    context.route(re.compile(r"^https?://"), lambda route: route.abort())
    page = open_file(context, html, result)
    result["chromium"] = context.browser.version if context.browser else page.evaluate("navigator.userAgent")
    result["fresh_lcd"] = compare(page, work / "native-fresh", fresh)
    page.close()
    page = open_file(context, html, result)
    result["presentation"] = presentation(page, work, fresh)
    page.close()

    page = open_file(context, html, result)
    result["imports"], current, backup, older = imports(page, work, references)
    result["torn_slot_fallback_lcd"] = corrupt_files(page, work, rom, current, backup)
    context.close()

    folder = work / "native-restored"
    restored, _ = native_run(folder, rom, current, save=False)
    context = launch()
    context.route(re.compile(r"^https?://"), lambda route: route.abort())
    page = open_file(context, html, result)
    assert get(page) == current and get(page, BACKUP) == backup
    result["reopened_lcd"] = compare(page, folder, restored)
    page.locator("#files").tap()
    assert export(page, "undertaking-hours.sav") == current
    page.locator("#rollback").tap()
    open_copy(page)
    page.locator("#files").tap()
    assert export(page, "undertaking-hours.sav") == backup
    assert get(page) == current and get(page, BACKUP) == backup
    assert all(page.evaluate("k => localStorage.getItem(k)", key) == value for key, value in older.items())
    context.close()
    assert not result["page_errors"] and not result["external_requests"], result
    (work / "current.sav").write_bytes(current)
    (work / "previous.sav").write_bytes(backup)
    result.update(current_sha256=digest(current), previous_sha256=digest(backup),
                  originals_preserved=list(older), bad_files_refused=3, verdict="pass")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Directory for the packed file and browser/native captures")
    parser.add_argument("--rom", type=Path, default=ROM, help="Hours cartridge with a sibling .noi file")
    parser.add_argument("--chromium", help="Optional path to Chromium or its headless shell")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    rom = args.rom.resolve()
    html, result = verify_packer(work, rom)
    result.update(external_requests=[], page_errors=[])
    with TemporaryDirectory(dir=work, prefix="profile-") as profile, sync_playwright() as playwright:
        verify_browser(playwright, profile, args.chromium, html, work, rom, result)
    (work / "browser.json").write_text(json.dumps(result, indent=2)+"\n")
    print("PASS native Hours LCD, offline file, controller, migration, reopen and backup", result["rom_sha256"])


if __name__ == "__main__":
    main()
