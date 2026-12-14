#!/usr/bin/env python3
"""Compare the offline trial player with PyBoy through imports, keys and cartridge saves.

Build the trial HTML with house/pack.mjs --campaign --trial from mine/.
Requires Pillow, PyBoy, Playwright and headless Chromium.
"""

from argparse import ArgumentParser
from base64 import b64decode, b64encode
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys

from playwright.sync_api import sync_playwright
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/campaign"))
from player_test import CLOCK, advance, journal_crc, lcd, open_tab, screen, sha, sizes, upload

R8 = ROOT / "acceptance/undertaking-pit-books/release/6de07564"
CODEX = ROOT / "acceptance/undertaking-codex/release/49da9ceb"
KEY = "undertaking.trials.journal.6"
BACKUP = KEY + ".previous"
PAD = {"z": "a", "x": "b", "Enter": "start", "Shift": "select",
       "ArrowRight": "right", "ArrowUp": "up", "ArrowDown": "down"}
AUDIT = """
const read = Storage.prototype.getItem;
window.storageValue = key => read.call(localStorage, key);
window.storageAccess = [];
for (const method of ["getItem", "setItem", "removeItem", "key", "clear"]) {
    const original = Storage.prototype[method];
    Storage.prototype[method] = function(...args) {
        if (this === localStorage) storageAccess.push([method, args[0]]);
        return original.apply(this, args);
    };
}
"""


def record(slot):
    header = slot[-16:]
    size = int.from_bytes(header[10:12], "little")
    assert header[:2] == b"UT" and header[2] in (4, 5, 6)
    assert header[3] ^ header[4] == 255 and header[9] == 0x7c
    assert 0 < size <= 4080 and 0 < header[12] < 8
    assert journal_crc(slot) == int.from_bytes(header[5:7], "little")
    return {
        "version": header[2],
        "sequence": header[3],
        "shift": int.from_bytes(header[7:9], "little"),
    }


def trial_record(data, turn, rules):
    assert len(data) == 8192
    trial, = [slot for slot in (data[:4096], data[4096:]) if slot[-14] == 6]
    meta = record(trial)
    assert meta["shift"] == turn
    assert trial[1008] == rules  # The v6 record extends the 1008-byte v5 Realm.
    return dict(meta, rules=rules)


def native_player(rom, ram=None):
    native = PyBoy(BytesIO(rom), ram_file=BytesIO(ram) if ram else None,
                   window="null", sound_emulated=False)
    native.set_emulation_speed(0)
    return native


def codex_battery():
    """Earn the real published v4 file again from its recorded joypad route."""
    report = json.loads((CODEX / "checks/lending/lending.json").read_text())["current"]
    rom = (CODEX / "undertaking.gbc").read_bytes()
    assert sha(rom) == report["rom_sha256"]
    run = report["replay"]
    native = native_player(rom)
    for frame, key, *hold in run["pad"]:
        native.tick(frame - native.frame_count, True, False)
        native.button(key, delay=hold[0] if hold else run["hold_frames"])
    native.tick(run["frames"] - native.frame_count, True, False)
    out = BytesIO()
    native.stop(save=True, ram_file=out)
    data = out.getvalue()
    assert sha(data) == report["battery_sha256"]
    assert record(data[:4096])["version"] == 4
    return data


class MatchedRun:
    """Send the same pad edges to Chromium and PyBoy and compare stable LCDs."""

    def __init__(self, page, rom, report, ram=None):
        self.page = page
        self.native = native_player(rom, ram)
        self.report = report
        self.step(200)

    def step(self, frames):
        advance(self.page, frames)
        self.native.tick(frames, True, False)

    def key(self, label, frames=48):
        self.page.keyboard.press(label)
        self.native.button(PAD[label], delay=4)
        self.step(frames)

    def chord(self):
        for key in ("z", "x"):
            self.page.keyboard.down(key)
            self.native.button_press(PAD[key])
        self.step(4)
        for key in ("z", "x"):
            self.page.keyboard.up(key)
            self.native.button_release(PAD[key])
        self.step(48)

    def compare(self, label):
        native = BytesIO()
        self.native.screen.image.save(native, format="PNG")
        expected = lcd(native.getvalue())
        actual = lcd(screen(self.page))
        assert actual == expected, (label, self.native.frame_count, sha(actual), sha(expected))
        digest = sha(actual)
        self.report["lcd"][label] = {"frame": self.native.frame_count, "rgb555_sha256": digest}
        return digest

    def save(self, label):
        self.key("Enter")
        self.compare(label + "-journal")
        self.key("z", 230)
        self.compare(label + "-sealed")
        data = saved(self.page)
        out = BytesIO()
        self.native.stop(save=True, ram_file=out)
        assert data == out.getvalue()
        return data


def saved(page, key=KEY):
    value = page.evaluate("key => storageValue(key)", key)
    return b64decode(value) if value else None


def status(page):
    return page.locator("#save-status").text_content()


def close_with(page, button):
    page.evaluate("""() => {
        window.guideClosed = false;
        document.querySelector('dialog').addEventListener('close',
            () => window.guideClosed = true, {once:true});
    }""")
    page.locator(button).click()
    page.wait_for_function("window.guideClosed && document.hasFocus()")


def import_copy(page, data, turn):
    page.locator("#files").click()
    upload(page, data)
    assert page.locator("#transfer").text_content().startswith(f"Open shift {turn}?")
    close_with(page, "#replace")
    assert status(page) == f"Open copy · Shift {turn}"


def download(page, data):
    with page.expect_download() as event:
        page.locator("#export").click()
    assert event.value.suggested_filename == "undertaking-trial.sav"
    assert event.value.path().read_bytes() == data


def isolated(page):
    access = page.evaluate("storageAccess")
    assert access and all(key in (KEY, BACKUP) for _, key in access), access


def verify(context, html, rom, report, v4, r8, r8_backup):
    normal = {
        "undertaking.journal.4": v4, "undertaking.journal.4.previous": v4,
        "undertaking.journal.5": r8, "undertaking.journal.5.previous": r8_backup,
    }
    # Use real origin storage shared by both editions. Track the trial
    # player's actual storage accesses separately from the test's reads.
    seed = context.new_page()
    seed.route("https://offline.invalid/", lambda route: route.fulfill(body="<html></html>"))
    seed.goto("https://offline.invalid/")
    seed.evaluate("values => { for (const [k,v] of Object.entries(values)) localStorage.setItem(k,v); }",
                  {k: b64encode(v).decode() for k, v in normal.items()})
    seed.close()
    context.add_init_script(AUDIT)

    page = open_tab(context, html, report)
    assert page.title() == "Undertaking · Balance Trials"
    assert status(page) == "No saved shift yet"
    fresh = MatchedRun(page, rom, report)
    fresh.compare("fresh-title")
    fresh.key("z")
    fresh.key("Shift")
    origin = fresh.compare("fresh-deed")
    fresh.key("z")
    terms = fresh.compare("fresh-all-five")
    assert origin != terms
    fresh.key("x")
    assert fresh.compare("fresh-back") == origin
    fresh.key("z")
    fresh.key("ArrowUp")
    fresh.key("z")
    fresh.key("ArrowDown")
    assert fresh.compare("fresh-original-rules") != terms
    fresh.key("z")
    assert fresh.compare("fresh-signed") != terms
    assert saved(page) is None and saved(page, BACKUP) is None
    fresh.native.stop(save=False)
    isolated(page)
    report["viewport_scale"] = sizes(page)
    page.close()

    # Opening a real Codex file does not persist it. Sign the trial terms
    # in the game and compare every SRAM byte with the native replay.
    page = open_tab(context, html, report)
    old_turn = record(v4[:4096])["shift"]
    import_copy(page, v4, old_turn)
    old = MatchedRun(page, rom, report, v4)
    old.key("z", 160)
    old.key("z", 160)
    old.compare("v4-imported-terms")
    old.key("z", 160)
    assert saved(page) is None
    first = old.save("v4-to-v6")
    assert first[:4096] == v4[:4096]
    report["v4_migration"] = trial_record(first, old_turn, 31)
    isolated(page)
    page.close()

    # Use the actual released late-city save. Toggle one rule, sign, then
    # use the same A+B chord in both emulators to open the city overview.
    page = open_tab(context, html, report)
    assert status(page) == f"Saved at shift {old_turn}"
    turn = record(r8[4096:])["shift"]
    import_copy(page, r8, turn)
    newer = MatchedRun(page, rom, report, r8)
    newer.key("z", 160)
    newer.key("z", 160)
    inherited_terms = newer.compare("r8-imported-all-five")
    terms_text = lcd(screen(page))[160 * 40 * 3:]
    newer.key("ArrowDown")
    newer.key("z")
    newer.key("ArrowRight")
    newer.compare("r8-unsigned-exchange-clause")
    clause_text = lcd(screen(page))[160 * 40 * 3:]
    newer.key("x")
    newer.key("ArrowUp")
    assert newer.compare("r8-imported-four") != inherited_terms
    newer.key("z", 160)
    city = newer.compare("r8-resumed-city")
    city_status = lcd(screen(page), bottom=True)
    newer.chord()
    assert newer.compare("r8-city-overview") != city
    newer.chord()
    assert newer.compare("r8-city-overview-return") == city
    assert saved(page) == first and saved(page, BACKUP) is None
    latest = newer.save("r8-to-v6")
    assert latest[4096:] == r8[4096:]
    assert saved(page, BACKUP) == first
    report["r8_migration"] = trial_record(latest, turn, 30)
    page.locator("#files").click()
    download(page, latest)
    isolated(page)
    page.close()

    page = open_tab(context, html, report)
    assert status(page) == f"Saved at shift {turn}"
    cold = MatchedRun(page, rom, report, latest)
    cold.key("z", 160)
    cold.key("z", 160)
    cold.compare("v6-cold-resume")
    # The city animates at different phases after signing and a cold load.
    # The status strip retains the same shift and cash.
    assert lcd(screen(page), bottom=True) == city_status
    cold.key("Enter")
    cold.key("ArrowRight")
    for _ in range(3):
        cold.key("ArrowDown")
    cold.key("z")
    cold.compare("v6-review-signed-terms")
    cold.key("ArrowDown")
    cold.key("z")
    cold.compare("v6-review-exchange-clause")
    assert lcd(screen(page))[160 * 40 * 3:] == clause_text
    assert saved(page) == latest
    cold.native.stop(save=False)
    page.locator("#files").click()
    download(page, latest)

    # Reject broken envelopes, then keep a valid legacy fallback even
    # when the newest v6 record has been interrupted or corrupted.
    wrong_salt = bytearray(r8_backup)
    wrong_salt[4082] = 6
    for bad in (b"wrong length", bytes(8192), bytes(wrong_salt)):
        upload(page, bad)
        assert page.locator("#confirm").is_hidden()
        assert "version 4, 5 or 6" in page.locator("#transfer").text_content()
        assert saved(page) == latest and saved(page, BACKUP) == first
    damaged = bytearray(latest)
    damaged[37] ^= 1
    upload(page, bytes(damaged))
    assert page.locator("#transfer").text_content().startswith(f"Open shift {turn}?")
    close_with(page, "#replace")
    fallback = MatchedRun(page, rom, report, damaged)
    fallback.key("z", 160)
    fallback.key("z", 160)
    fallback.compare("r8-fallback-terms")
    assert lcd(screen(page))[160 * 40 * 3:] == terms_text
    fallback.native.stop(save=False)
    assert saved(page) == latest and saved(page, BACKUP) == first

    page.locator("#files").click()
    page.locator("#rollback").click()
    close_with(page, "#replace")
    assert status(page) == f"Saved at shift {turn}"
    page.locator("#files").click()
    assert page.locator("#rollback").text_content() == f"Reopen previous save · Shift {old_turn}"
    page.locator("#rollback").click()
    close_with(page, "#replace")
    assert status(page) == f"Open copy · Shift {old_turn}"
    page.locator("#files").click()
    download(page, first)
    assert saved(page) == latest and saved(page, BACKUP) == first
    isolated(page)
    assert all(saved(page, k) == v for k, v in normal.items())
    page.close()
    report["storage"] = {
        "accessed_trial_keys_only": True,
        "normal_untouched": {k: sha(v) for k, v in normal.items()},
        "trial": {KEY: sha(latest), BACKUP: sha(first)},
        "export_replayed_exactly": True,
        "invalid_imports_rejected": 3,
        "damaged_v6_fell_back_to_v5": True,
    }
    return latest


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--rom", type=Path, help="Require the exact embedded cartridge")
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--normal", type=Path, help="Compare a rebuilt normal player with the release")
    parser.add_argument("--chromium", help="Use an installed Chromium instead of Playwright's browser")
    args = parser.parse_args()
    html = args.html.read_text()
    embedded, = re.findall(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    rom = b64decode(embedded, validate=True)
    if args.rom:
        assert rom == args.rom.read_bytes()
    report = dict(rom_sha256=sha(rom), html_sha256=sha(html.encode()), pyboy=version("pyboy"),
                  page_errors=[], external_requests=[], lcd={})
    if args.normal:
        released = (R8 / "Undertaking.html").read_bytes()
        assert args.normal.read_bytes() == released
        report["normal_rebuilt_matches_release_sha256"] = sha(released)
    with ZipFile(R8 / "Undertaking-Pit-Books-6de07564.zip") as release:
        r8 = release.read("Journals/145-full-register.sav")
        r8_backup = release.read("Journals/000-nine-bells.sav")
    v4 = codex_battery()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, headless=True)
        report["chromium"] = browser.version
        with browser.new_context(offline=True, service_workers="block") as context:
            latest = verify(context, html, rom, report, v4, r8, r8_backup)
        with browser.new_context(offline=True, service_workers="block") as context:
            context.add_init_script(CLOCK)
            page = context.new_page()
            page.on("pageerror", lambda exc: report["page_errors"].append(str(exc)))
            page.on("request", lambda req: report["external_requests"].append(req.url)
                    if not req.url.startswith("file:") else None)
            page.goto(args.html.resolve().as_uri())
            page.wait_for_function("!!window.draw")
            import_copy(page, latest, record(latest[:4096])["shift"])
            transferred = MatchedRun(page, rom, report, latest)
            transferred.key("z", 160)
            transferred.key("z", 160)
            assert transferred.compare("v6-explicit-file-resume") == report["lcd"]["v6-cold-resume"]["rgb555_sha256"]
            transferred.native.stop(save=False)
        assert not report["page_errors"] and not report["external_requests"], report
        browser.close()
    args.evidence.write_text(json.dumps(report, indent=2) + "\n")
    print("PASS isolated storage, v4/v5 imports, v6 reload and export, A+B, and", len(report["lcd"]), "LCD matches")


if __name__ == "__main__":
    main()
