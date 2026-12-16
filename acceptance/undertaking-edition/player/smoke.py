#!/usr/bin/env python3
"""Exercise the packed cartridge with Chromium's real keyboard and file APIs."""

from argparse import ArgumentParser
from base64 import b64decode, b64encode
from binascii import crc_hqx
from contextlib import contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import re
from subprocess import check_output
from threading import Thread

from PIL import Image
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
BUILD_MODULE = ROOT / "mine/campaign/hours/build-number.mjs"
TITLE_GLYPHS = ROOT / "mine/assets/glyphs.txt"
LEGACY_KEY = "undertaking.navigation.journal.7"
# Schedule the unmodified cartridge runner in finite frame blocks.
# Leave Chromium's other animation callbacks and input events alone.
CLOCK = """
const actualRAF = window.requestAnimationFrame;
window.requestAnimationFrame = cb => cb.name === 'frame' ? (window.padFrame=cb) : actualRAF(cb);
let padTick = 0;
window.advancePad = count => {
  for (let i=0;i<count;i++) padFrame(padTick++ * (70224*1000/4194304 + 1e-8));
};
"""


def digest(data):
    return sha256(data).hexdigest()


def build_label():
    return check_output([
        "node", "--input-type=module", "-e",
        "console.log((await import(process.argv[1])).BUILD_LABEL)", BUILD_MODULE.as_uri(),
    ], text=True).strip()


# Build 002 can store a standing order which Build 001 cannot read.
# Do not allow a browser playtest to replace that older save.
SAVE_KEY = LEGACY_KEY if build_label() == "Build 001" else "undertaking.stewards.journal.7"


def check_title(pilot, name, label):
    expect(pilot.control("build-label")).to_be_visible()
    expect(pilot.control("build-label")).to_have_text(label)
    expect(pilot.page).to_have_title(f"Undertaking · House of Hours · {label}")
    png = pilot.snap(name)
    image = Image.open(BytesIO(png)).convert("RGB")
    glyphs = {char: rows for char, *rows in map(str.split, TITLE_GLYPHS.read_text().splitlines())}
    rows = [
        "".join("00000" if char == " " else glyphs[char][y] + "0" for char in label.upper())[:-1]
        for y in range(7)
    ]
    width = len(rows[0])
    left = 80 - width // 2
    pixels = image.crop((left, 133, left + width, 140))
    colors = sorted((color for _, color in pixels.getcolors(2) or ()), key=sum)
    assert len(colors) == 2, (name, label, colors)
    pixel = pixels.load()
    assert all((pixel[x, y] == colors[-1]) == (bit == "1")
               for y, row in enumerate(rows) for x, bit in enumerate(row)), (name, label)
    pilot.report["screens"][name]["title_stamp"] = {"label": label, "position": [left, 133]}
    return png


@contextmanager
def local_player(html):
    class Player(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Player) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


class Letterpress:
    """Match visible, same-color glyphs in the final 160×144 canvas."""

    def __init__(self, header):
        text = header.read_text()
        advance = text.split("advance[] = {", 1)[1].split("};", 1)[0]
        face = text.split("face[][8][8] = {", 1)[1].split("};", 1)[0]
        widths = [int(v) for v in re.findall(r"\d+", advance)]
        shapes = [int(v) for v in re.findall(r"\d+", face)]
        assert len(shapes) == len(widths) * 64
        self.font = {
            chr(i + 32): (width, shapes[i * 64:i * 64 + 8])
            for i, width in enumerate(widths)
        }

    def find(self, image, text):
        on, off = [], []
        x = 0
        for char in text:
            width, rows = self.font[char]
            for y, bits in enumerate(rows[:7]):
                for dx in range(width):
                    (on if bits & (128 >> dx) else off).append(y * 160 + x + dx)
            x += width
        rgb = image.convert("RGB").tobytes()
        colors = list(zip(rgb[::3], rgb[1::3], rgb[2::3]))
        # Skip a candidate as soon as any ink pixel differs. Also require
        # a clear background, so a solid area cannot count as a match.
        first, *ink = on
        for y in range(137):
            for left in range(161 - x):
                base = y * 160 + left
                color = colors[base + first]
                if all(colors[base + p] == color for p in ink) and all(
                    colors[base + p] != color for p in off
                ):
                    return [left, y]
        return None


class Pilot:
    def __init__(self, page, out, font, report):
        self.page, self.out, self.font, self.report = page, out, font, report

    def control(self, name):
        return self.page.locator(f"#{name}")

    def advance(self, frames):
        self.page.evaluate("n => advancePad(n)", frames)

    def boot(self):
        self.page.wait_for_function("!!window.padFrame")
        expect(self.control("notice")).to_have_text("")
        self.advance(200)

    def key(self, key, duration=4, settle=80):
        self.page.keyboard.down(key)
        self.advance(duration)
        self.page.keyboard.up(key)
        self.advance(settle)

    def snap(self, name, *words, absent=()):
        png = b64decode(self.page.locator("canvas").evaluate(
            "canvas => canvas.toDataURL().split(',')[1]"
        ))
        (self.out / f"{name}.png").write_bytes(png)
        im = Image.open(BytesIO(png))
        assert im.size == (160, 144)
        phrases = {}
        for word in words:
            match = self.font.find(im, word)
            assert match is not None, (name, word)
            phrases[word] = match
        for word in absent:
            assert self.font.find(im, word) is None, (name, word)
        self.report["screens"][name] = {"sha256": digest(png), "text_pixels": phrases}
        return png

    def storage(self):
        return self.page.evaluate("Object.fromEntries(Object.entries(localStorage))")

    def keyboard_activate(self, button):
        for _ in range(16):
            if button.evaluate("e => e === document.activeElement"):
                self.page.keyboard.press("Enter")
                return
            self.page.keyboard.press("Tab")
        raise AssertionError(f"{button} is missing from the tab order")

    def open_guide(self, keyboard=False):
        if keyboard:
            self.keyboard_activate(self.control("files"))
        else:
            self.control("files").click()
        expect(self.page.locator("dialog")).to_be_visible()

    def close_guide(self):
        self.page.keyboard.press("Escape")
        expect(self.page.locator("dialog")).to_be_hidden()
        self.advance(4)

    def choose_file(self, path):
        with self.page.expect_file_chooser() as choice:
            self.control("import").click()
        choice.value.set_files(path)
        expect(self.control("transfer")).to_contain_text(re.compile(r"shift 16", re.I))
        expect(self.control("replace")).to_be_visible()


def newest_slot(data):
    signed = []
    for start in (0, 4096):
        slot = data[start:start + 4096]
        h = slot[4080:]
        version, seq, inverse = h[2:5]
        size = int.from_bytes(h[10:12], "little")
        if not (h[:2] == b"UT" and version == 7 and seq ^ inverse == 255
                and h[9] == 0x7C and 0 < h[12] < 8 and 0 < size <= 4080):
            continue
        crc = crc_hqx(slot[:size], 0xFFFF) ^ version ^ seq
        if crc_hqx(h[7:13], crc) == int.from_bytes(h[5:7], "little"):
            signed.append((start, h, slot[:size]))
    assert len(signed) == 2
    a, b = signed
    return b if 0 < (b[1][3] - a[1][3]) % 256 < 128 else a


def resume(pilot, stamp):
    pilot.key("z")
    pilot.snap(stamp, "Resume the House", "Last entry")
    pilot.key("z", settle=120)
    pilot.snap(stamp + "-town", "Trade & street directory")


def replay_journal(pilot, fixture, report):
    source = fixture.read_bytes()
    assert len(source) == 8192
    other = {
        key: b64encode(source).decode() for key in (
            "undertaking.journal.7",
            "undertaking.hours.journal.7",
            "undertaking.hours.journal.7.previous",
            "undertaking.hours.clock.546c5bca21190c0caa6509afb5088961b81561e07c2d38f17e5b96d7f7b762f5.7",
        )
    }
    if SAVE_KEY != LEGACY_KEY:
        for key in (LEGACY_KEY, LEGACY_KEY + ".previous"):
            other[key] = b64encode(source).decode()
    page = pilot.page
    page.evaluate("prior => Object.entries(prior).forEach(([k,v])=>localStorage.setItem(k,v))", other)
    page.reload()
    pilot.boot()
    title = check_title(pilot, "title", report["build_label"])
    pilot.open_guide(keyboard=True)
    expect(pilot.control("save-status")).to_have_text("No saved shift yet")
    expect(pilot.control("export")).to_be_disabled()
    guide = page.locator("dialog")
    expect(guide).to_contain_text(re.compile(r"\bCore\b"))
    expect(guide).to_contain_text(re.compile(r"\bHold\s+(?:\w+\s+){0,2}B\b", re.I))
    expect(guide).not_to_contain_text(re.compile(r"menu layout|picture strip|menus only", re.I))
    expect(guide).to_contain_text("Save to cartridge")
    expect(guide).to_contain_text("Resume the House")
    guide.screenshot(path=pilot.out / "guide.png")

    pilot.choose_file(fixture)
    pilot.control("cancel").click()
    expect(pilot.control("confirm")).to_be_hidden()
    assert pilot.storage() == other
    pilot.close_guide()
    after_cancel = pilot.snap("after-cancel")
    button_area = (40, 100, 120, 143)
    assert Image.open(BytesIO(after_cancel)).crop(button_area).tobytes() == (
        Image.open(BytesIO(title)).crop(button_area).tobytes()
    )
    pilot.open_guide()
    pilot.choose_file(fixture)
    pilot.control("replace").click()
    expect(guide).to_be_hidden()
    pilot.advance(200)
    expect(pilot.control("save-status")).to_have_text("Open copy · Shift 16")
    expect(pilot.control("files")).to_have_class(re.compile(r"\bwarning\b"))
    assert pilot.storage() == other
    resume(pilot, "imported-v7")
    # Use both physical keyboard bindings and a visible pad button.
    page.get_by_role("button", name="Select", exact=True).click()
    pilot.advance(80)
    pilot.snap("core-go", "Core", "Holdings", "Region")
    pilot.key("ArrowRight")
    pilot.snap("core-staff", "Core", "Company roster", "Hiring hall")
    pilot.key("ArrowRight")
    pilot.snap("core-work", "Core", "Run shifts and paid jobs", "Patents and research")
    pilot.key("ArrowRight")
    pilot.key("ArrowRight")
    pilot.snap("core-guide", "Journal and options", "Controller guide", absent=("Menu layout",))
    pilot.key("ArrowDown")
    pilot.key("z")
    pilot.snap("controller-guide", "Menu controls")
    pilot.key("x")
    pilot.snap("tap-b-core-guide", "Journal and options", "Controller guide")
    page.keyboard.down("x")
    pilot.advance(64)
    pilot.snap("held-b-town", "Trade & street directory")
    page.keyboard.up("x")
    pilot.advance(30)
    pilot.snap("released-b-town", "Trade & street directory")
    assert pilot.storage() == other
    start = page.get_by_role("button", name="Start", exact=True)
    pilot.keyboard_activate(start)
    pilot.advance(80)
    pilot.snap("journal", "Journal", "Save to cartridge", absent=("Menu layout",))
    pilot.key("z", settle=150)
    pilot.snap("signed", "SIGNED AND SEALED")
    expect(pilot.control("save-status")).to_have_text("Saved at shift 16")
    expect(pilot.control("files")).to_have_class(re.compile(r"\bpresent\b"))
    expect(pilot.control("files")).not_to_have_class(re.compile(r"\bwarning\b"))
    stored = pilot.storage()
    assert {k: v for k, v in stored.items() if k != SAVE_KEY} == other
    data = b64decode(stored[SAVE_KEY])
    assert len(data) == 8192
    old_at, old_h, old_payload = newest_slot(source)
    new_at, new_h, new_payload = newest_slot(data)
    assert new_at == 4096 - old_at and new_h[3] == (old_h[3] + 1) % 256
    assert new_h[7:13] == old_h[7:13] and new_payload == old_payload
    assert old_h[13:] == new_h[13:] == bytes(3)
    assert source[old_at:old_at + 4096] == data[old_at:old_at + 4096]
    pilot.open_guide()
    with page.expect_download() as exported:
        pilot.control("export").click()
    download = exported.value
    assert download.suggested_filename == "undertaking-hours.sav"
    assert Path(download.path()).read_bytes() == data
    pilot.close_guide()

    page.reload()
    pilot.boot()
    expect(pilot.control("save-status")).to_have_text("Saved at shift 16")
    color = pilot.control("files").evaluate("e => getComputedStyle(e, '::after').backgroundColor")
    red, green, blue = [int(v) for v in re.findall(r"\d+", color)]
    assert green > max(red, blue), color
    expect(pilot.control("files")).to_have_class(re.compile(r"\bpresent\b"))
    expect(pilot.control("files")).not_to_have_class(re.compile(r"\bwarning\b"))
    resume(pilot, "reloaded")
    pilot.key("Enter")
    pilot.key("ArrowRight")
    options = pilot.snap("reloaded-options", "Sound", "Tutorial", "Load saved shift",
                         absent=("Menu layout",))
    saved_ink = Image.open(BytesIO(options))
    sound_labels = [text for text in ("Sound   On", "Sound   Off") if pilot.font.find(saved_ink, text)]
    assert len(sound_labels) == 1, ("reloaded-options", sound_labels)
    saved_sound = sound_labels[0]
    unsaved_sound = "Sound   Off" if saved_sound.endswith("On") else "Sound   On"
    pilot.key("z")
    pilot.snap("unsaved-sound", unsaved_sound)
    for _ in range(2):
        pilot.key("ArrowDown")
    pilot.key("z")
    pilot.snap("restore-confirmation", "BREAK THE SEAL", "Restore the House")
    pilot.key("z")
    pilot.snap("restore-cancelled", unsaved_sound, "Load saved shift")
    pilot.key("z")
    pilot.snap("restore-confirmation-again", "BREAK THE SEAL", "Restore the House")
    pilot.key("ArrowDown")
    pilot.key("z", settle=120)
    pilot.snap("restored-town", "Trade & street directory")
    pilot.key("Enter")
    pilot.key("ArrowRight")
    pilot.snap("restored-options", saved_sound, "Load saved shift", absent=("Menu layout",))
    assert pilot.storage() == stored

    report.update(
        source_v7_sha256=digest(source),
        exported_sav_sha256=digest(data),
        exported_name=download.suggested_filename,
        saved_indicator_background=color,
        untouched_storage_keys=sorted(other),
        navigation_storage_key=SAVE_KEY,
        restored_sound=saved_sound.split()[-1],
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--face", type=Path, help="Linked face.h, defaults to the ROM's sibling")
    parser.add_argument("--chromium", type=Path, help="Alternative installed headless executable")
    args = parser.parse_args()
    rom = args.rom.read_bytes()
    html = args.html.read_bytes()
    embedded = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert embedded and b64decode(embedded[1], validate=True) == rom, "Packed ROM differs"
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(rom_sha256=digest(rom), html_sha256=digest(html), build_label=build_label(),
                  screens={}, external_requests=[], page_errors=[], verdict="fail")
    font = Letterpress(args.face or args.rom.with_name("face.h"))

    try:
        with sync_playwright() as playwright, local_player(html) as origin:
            browser = playwright.chromium.launch(
                executable_path=args.chromium, args=[
                    "--disable-background-networking",
                    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                ],
            )
            report["chromium"] = browser.version
            stand_alone = browser.new_context(offline=True)
            stand_alone.add_init_script(CLOCK)
            page = stand_alone.new_page()
            page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
            page.on("request", lambda req: report["external_requests"].append(req.url)
                    if req.url != args.html.resolve().as_uri() else None)
            page.goto(args.html.resolve().as_uri())
            file_pilot = Pilot(page, args.out, font, report)
            file_pilot.boot()
            standalone = check_title(file_pilot, "offline-file-title", report["build_label"])
            page.locator("main").screenshot(path=args.out / "offline-player.png")
            assert len(Image.open(BytesIO(standalone)).getcolors(maxcolors=160 * 144)) >= 20
            stand_alone.close()

            context = browser.new_context(accept_downloads=True, service_workers="block")
            context.add_init_script(CLOCK)

            def block_extra_requests(route):
                request = route.request
                if request.is_navigation_request() and request.url == origin:
                    route.continue_()
                else:
                    report["external_requests"].append(request.url)
                    route.abort()

            context.route("**/*", block_extra_requests)
            page = context.new_page()
            page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
            page.goto(origin)
            expect(page.locator("meta[name=rom-sha256]")).to_have_attribute(
                "content", report["rom_sha256"]
            )
            pilot = Pilot(page, args.out, font, report)
            replay_journal(pilot, FIXTURE, report)
            assert not report["external_requests"] and not report["page_errors"], report
            context.close()
            browser.close()
        report["verdict"] = "pass"
    finally:
        (args.out / "smoke.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS {len(report['screens'])} LCD captures, {report['rom_sha256']}")


if __name__ == "__main__":
    main()
