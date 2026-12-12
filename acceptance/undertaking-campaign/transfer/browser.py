#!/usr/bin/env python3
r"""ONO-100. Round-trip two live journals through the pinned offline player.

python3 browser.py --release OLD.gbc --player OLD.html --candidate NEW.gbc \
    --pyboy /path/to/python --out proof

For OLD.gbc and OLD.html, run these commands from the root of a disposable
archive of playtest/chromatic-0e8d9167.

    mkdir -p mine/build/campaign
    cp acceptance/undertaking-campaign/cartridge/undertaking.gbc mine/build/campaign/
    (cd mine && node house/pack.mjs --campaign)

Use undertaking.gbc and Undertaking.html from the archive's mine/build/campaign.
NEW.gbc is the current battery-backed build. Supply --candidate-player NEW.html
to play the middle shift through its own offline player too. The original
HTML still handles both ends of the exchange.

The main interpreter needs Playwright and Pillow. Set --pyboy, PYBOY_PYTHON
or REPLAY_PYTHON to a Python with PyBoy and Pillow. Chromium can be specified
with --chromium, on PATH, or supplied by Playwright. No .noi files needed.
All saves are created by the cartridge. Neither input ROM directory is written.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter, SUPPRESS
from base64 import b64decode
from binascii import crc_hqx
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import re
from shutil import which
import subprocess
import sys

RELEASE = "0e8d91670c61e73651c4a0a1208bf910c46a9a03ec48a88bb8f4fcb754c7504f"
CHECKPOINT_HTML = "6beb16490024e6e3ffda460c6eba8dd634e18ed9a4e4b9a3037acce1cececef6"
WORKS = ["select", "up", "up", "up", "a"]
QUAY = WORKS + ["down", "down", "a"]
KEY = {"a": "z", "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft",
       "right": "ArrowRight", "start": "Enter", "select": "Shift"}

# Pad edges through the first town visit from checkpoint/sealed/run.json.
# Keeping this short prefix here lets the test run beside either build.
INTRO = [
    (200, "a"), (232, "select"), (240, "a"), (269, "a"), (500, "a"), (521, "up"),
    (542, "a"), (563, "down"), (584, "a"), (605, "a"), (626, "a"), (694, "a"),
    (719, "a"), (737, "a"), (769, "b"), (798, "a"), (822, "a"), (845, "a"),
    (855, "down"), (863, "down"), (871, "a"), (889, "a"), (909, "b"), (930, "select"),
    (953, "up"), (961, "up"), (969, "up"), (977, "a"), (1000, "down"), (1008, "a"),
    (1020, "down"), (1028, "a"), (1037, "b"), (1060, "b"), (1083, "down"), (1091, "down"),
    (1099, "a"), (1119, "select"), (1143, "down"), (1151, "down"), (1159, "down"), (1167, "a"),
    (1196, "a"), (1214, "a"), (1222, "a"), (1241, "a"), (1259, "a"), (1279, "select"),
    (1303, "down"), (1311, "a"), (1327, "left"), (1337, "up"), (1345, "up"), (1353, "a"),
    (1376, "a"), (1398, "a"), (1416, "a"), (1444, "select"), (1467, "up"), (1475, "up"),
    (1483, "up"), (1491, "a"), (1514, "down"), (1522, "a"), (1539, "b"), (1561, "b"),
    (1583, "select"), (1606, "down"), (1614, "a"), (1631, "right"), (1641, "right"), (1649, "down"),
    (1657, "a"), (1679, "a"),
]


def digest(data):
    return sha256(data).hexdigest()


def identities(args):
    previous = args.release.read_bytes()
    candidate = args.candidate.read_bytes()
    assert digest(previous) == RELEASE, "Use the 0e8d9167 cartridge for --release"
    assert candidate != previous, "Specify a distinct candidate for the cross-version check"
    assert len(candidate) > 0x149 and candidate[0x147] == 0x1b and candidate[0x149] == 2, (
        "Expected MBC5 + battery and 8 KiB RAM")

    def embedded(path, rom):
        html = path.read_bytes()
        match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
        assert match and b64decode(match[1], validate=True) == rom, f"Wrong cartridge in {path}"
        return digest(html)

    original = embedded(args.player, previous)
    return dict(release_sha256=RELEASE, candidate_sha256=digest(candidate),
                html_sha256=original, identical_checkpoint_html=original == CHECKPOINT_HTML,
                candidate_html_sha256=embedded(args.candidate_player, candidate) if args.candidate_player else None)


def battery(out, name):
    data = (out / (name + ".sav")).read_bytes()
    assert len(data) == 8192, (name, len(data))
    return data


def slot(data, index):
    """Check the v4 marker, complement, length, CRC and two-pit save body."""
    page = data[4096*index:4096*(index+1)]
    header = page[-16:]

    def word(src, n):
        return int.from_bytes(src[n:n+2], "little")

    assert header[:3] == b"UT\x04" and header[3] ^ header[4] == 255
    assert header[9] == 0x7c and header[12] == 3
    n = word(header, 10)
    assert 0 < n <= 4080
    crc = crc_hqx(header[7:13], crc_hqx(page[:n], 0xffff) ^ header[3])
    assert crc == word(header, 5)
    assert word(page, 0) == 0x51a7 and word(page, 2) == word(header, 7)
    return dict(sequence=header[3], shift=word(page, 2), cash=word(page, 4), seed="51A7",
                owned_mask=header[12], length=n, crc16=f"{crc:04x}", payload_sha256=digest(page[:n]))


def native(args):
    from pyboy import PyBoy
    out = args.out

    def play(rom, source, label, order=None):
        # No path-based automatic .ram access, snapshots, symbols or game edits.
        ram = BytesIO(battery(out, source)) if source else None
        game = PyBoy(BytesIO(rom.read_bytes()), ram_file=ram, window="null", sound_emulated=False)
        game.set_emulation_speed(0)

        def step(button, frames=40, capture=None):
            if button:
                game.button(button, delay=4)
            assert game.tick(frames, True, False)
            if capture:
                game.screen.image.save(out / f"{label}-{capture}.png")

        if source:
            step(None, 200)
            step("a", 96, "resume")
            step("a", 180, "town")
        else:
            # Start each press at the recorded frame, including the final
            # return to town. A single tick call still runs all intervening frames.
            for frame, key in INTRO:
                step(None, frame - game.frame_count)
                game.button(key, delay=4)
            step(None, 1700 - game.frame_count)

        if order is None:
            game.stop(save=False)
            return
        for key in order:
            step(key)
        step("start", 40, "journal")
        if label == "candidate-12":
            # The Save order is still on the first page. Check the return
            # after inspecting options before committing the next shift.
            step("right", 40, "options")
            step("left", 40, "journal-back")
        step("a", 250, "signed")
        if label == "candidate-12":
            # The decorative seal glints asynchronously. Preserve the first
            # screen and search one whole animation cycle for an exact match.
            from PIL import Image
            target = Image.open(out / "control-12-signed.png").convert("RGBA").tobytes()
            for extra in range(65):
                if extra:
                    step(None, 1)
                if game.screen.image.convert("RGBA").tobytes() == target:
                    game.screen.image.save(out / "candidate-12-phase.png")
                    (out / "seal-offset.txt").write_text(str(extra) + "\n")
                    break
            else:
                raise AssertionError("No matching confirmation screen in one animation cycle")
        with (out / (label + ".sav")).open("xb") as dest:
            game.stop(ram_file=dest)

    old, new = args.release, args.candidate
    if args.phase == "source":
        (out / "pyboy.txt").write_text(version("pyboy") + "\n")
        play(old, None, "native-09", [])
        play(old, "native-09", "native-10", WORKS + ["a"])
        # An independent, all-native control follows the exact same orders,
        # including one extra signature on shift 11 to compare the live state.
        play(old, "native-10", "control-11", QUAY)
        play(old, "control-11", "control-resigned", [])
        play(old, "control-resigned", "control-12", QUAY)
        play(old, "control-12", "control-13", QUAY)
    elif args.phase == "candidate":
        play(new, "browser-11", "candidate-resigned", [])
        play(new, "candidate-resigned", "candidate-12", QUAY)
        play(new, "candidate-12", "candidate-cold")
    else:
        play(old, "browser-12" if args.candidate_player else "candidate-12", "return-13", QUAY)
        play(new, "browser-13", "final-cold")
        play(old, "control-13", "control-cold")


def transfer(engine, args, source, shift, *, candidate=False):
    """A new profile imports a file, plays a shift and exports through the UI."""
    out = args.out
    url = "https://offline.invalid/Undertaking.html"
    stamp = f"browser-{shift+1}"
    errors, requests = [], []
    context = engine.new_context(offline=True, accept_downloads=True, viewport=dict(width=1100, height=820))
    # An offline, isolated origin allows storage and reload. The route serves
    # the original HTML bytes from memory. Only the animation clock is driven.
    player = args.candidate_player if candidate else args.player
    context.route(url, lambda route: route.fulfill(content_type="text/html", body=player.read_bytes()))
    context.add_init_script("""
        const raf = window.requestAnimationFrame;
        window.requestAnimationFrame = cb => cb.name==='frame' ? (window.draw=cb) : raf(cb);
        let frame = 0;
        window.stepLCD = n => {for(let i=0;i<n;i++) draw(frame++ * (70224*1000/4194304 + 1e-8));};
    """)
    context.on("request", lambda r: requests.append(r.url[:120]) if r.url != url else None)

    def open_player():
        page = context.new_page()
        page.set_default_timeout(30000)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        page.bring_to_front()
        page.wait_for_function("!!window.draw")
        assert page.locator("#notice").text_content() == ""
        return page

    def step(button, frames=40, screen=None):
        tab.keyboard.press(KEY[button])
        tab.evaluate("n => stepLCD(n)", frames)
        if screen:
            data = tab.locator("canvas").evaluate("e => e.toDataURL().split(',')[1]")
            (out / (screen + ".png")).write_bytes(b64decode(data))

    def continue_game(label):
        tab.evaluate("stepLCD(200)")
        step("a", 96, label + "-resume")
        step("a", 180, label + "-town")

    def guide():
        tab.locator("#files").click()
        return tab.locator("#save-status").text_content()

    def close_guide(label):
        # A native dialog posts its close event asynchronously. Let the
        # player's release handler finish before pressing the next key.
        tab.evaluate("""() => {
            window.guideClosed = false;
            document.querySelector('dialog').addEventListener('close',
                () => window.guideClosed = true, {once:true});
        }""")
        tab.get_by_role("button", name=label, exact=True).click()
        tab.wait_for_function("window.guideClosed && document.hasFocus()")

    def download(name):
        with tab.expect_download() as event:
            tab.get_by_role("button", name="Export .sav", exact=True).click()
        item = event.value
        assert item.suggested_filename == "undertaking.sav"
        item.save_as(out / (name + ".sav"))
        return battery(out, name)

    tab = open_player()
    tab.evaluate("stepLCD(200)")
    assert guide() == "No saved shift yet"
    with tab.expect_file_chooser() as chooser:
        tab.get_by_role("button", name="Import .sav", exact=True).click()
    chooser.value.set_files(out / (source + ".sav"))
    tab.locator("#confirm").wait_for(state="visible")
    confirmation = tab.locator("#transfer").text_content()
    assert confirmation.startswith(f"Open shift {shift}?")
    tab.screenshot(path=out / f"import-{shift}.png")
    close_guide("Load & restart")
    continue_game(f"browser-{shift}")
    trial = guide()
    assert trial.endswith(f"Shift {shift}")
    assert download(f"imported-{shift}") == battery(out, source)
    close_guide("Close")
    for key in QUAY:
        step(key)
    step("start", 40, stamp + "-journal")
    if candidate:
        step("right", 40, stamp + "-options")
        step("left", 40, stamp + "-journal-back")
    step("a", 250, stamp + "-signed")
    committed = guide()
    assert committed == f"Saved at shift {shift+1}", committed
    tab.screenshot(path=out / f"export-{shift+1}.png")
    backup = download(stamp)
    tab.close()

    tab = open_player()
    continue_game(f"reopen-{shift+1}")
    assert guide() == committed
    assert download(f"reopen-{shift+1}") == backup
    tab.close()
    context.close()
    assert not errors and not requests, (errors, requests)
    return dict(source=source, confirmation=confirmation, trial=trial, committed=committed,
                errors=errors, unexpected_requests=requests, download_sha256=digest(backup))


def check_saves(out, both):
    # First file on each line was written by the pinned native control.
    # Both journal pages and all unused bytes must survive every exchange.
    saves = {}
    previous = None
    for sequence, shift, control, others in [
        (1, 9, "native-09", []),
        (2, 10, "native-10", ["imported-10"]),
        (3, 11, "control-11", ["browser-11", "reopen-11"]),
        (4, 11, "control-resigned", ["candidate-resigned"] + (["imported-11"] if both else [])),
        (5, 12, "control-12", ["candidate-12", "imported-12"] + (["browser-12", "reopen-12"] if both else [])),
        (6, 13, "control-13", ["return-13", "browser-13", "reopen-13"]),
    ]:
        current = battery(out, control)
        i = (sequence - 1) % 2
        active = slot(current, i)
        assert (active["sequence"], active["shift"]) == (sequence, shift)
        if previous:
            fallback = slice(4096*(1-i), 4096*(2-i))
            assert current[fallback] == previous[fallback]
            if sequence == 4:
                assert active["payload_sha256"] == slot(current, 1-i)["payload_sha256"]
        for name in others:
            actual = battery(out, name)
            assert actual == current, (name, control, digest(actual), digest(current))
        pages = [slot(current, n) if sequence > 1 or n == i else None for n in range(2)]
        saves[control] = dict(bytes=len(current), sha256=digest(current), slots=pages, identical=others)
        print("PASS", control, "shift", shift, "cash", active["cash"], "equivalent files", len(others), flush=True)
        previous = current
    return saves


def check_lcd(out, both):
    from PIL import Image
    pixels = bytes(i >> 3 for i in range(256))

    def lcd(name):
        image = Image.open(out / (name + ".png")).convert("RGB")
        assert image.size == (160, 144)
        return image.tobytes().translate(pixels)

    frames = {}
    checks = [
        ("control-11-town", "browser-10-town"),
        ("control-11-journal", "browser-11-journal"),
        ("control-11-signed", "browser-11-signed"),
        ("reopen-11-town", "candidate-resigned-town"),
        ("candidate-resigned-town", "candidate-12-town"),
        ("control-12-signed", "candidate-12-phase"),
        ("candidate-cold-town", "browser-12-town"),
        ("candidate-cold-town", "return-13-town"),
        ("control-13-town", "return-13-town"),
        ("control-13-signed", "browser-13-signed"),
        ("control-cold-town", "reopen-13-town"),
        ("control-cold-town", "final-cold-town"),
    ]
    if both:
        # The ticket and town precede the extra shift. The journal follows it.
        checks.extend(("candidate-12-" + name, "browser-11-" + name)
                      for name in ("resume", "town"))
        checks.extend(("candidate-12-" + name, "browser-12-" + name)
                      for name in ("journal", "options", "journal-back", "signed"))
        checks.append(("candidate-cold-town", "reopen-12-town"))
    for left, right in checks:
        screen = lcd(left)
        assert screen == lcd(right), (left, right)
        frames[left + " + " + right] = digest(screen)
    a, b = lcd("control-12-signed"), lcd("candidate-12-signed")
    assert a[40*160*3:] == b[40*160*3:], "Signed text changed"
    seal = dict(changed_pixels=sum(a[i:i+3] != b[i:i+3] for i in range(0, len(a), 3)),
                exact_after_frames=int((out / "seal-offset.txt").read_text()), same_text=True)
    journal = check_journal(lcd)
    print("PASS", len(frames), "full LCD matches. Shift 12 decorative seal", seal)
    return dict(rgb555_sha256=frames, seal=seal, journal=journal)


def check_journal(lcd):
    """Follow the existing commands across the candidate journal's new pages."""
    old, guide, options, back = (lcd(name) for name in (
        "control-12-journal", "candidate-12-journal", "candidate-12-options",
        "candidate-12-journal-back"))
    stride = 160 * 3

    def row(image, n):
        return image[n*8*stride:(n+1)*8*stride]

    # The glint above the title moves while turning pages. Everything from
    # the title down, including the Save cursor, must return pixel for pixel.
    assert guide[40*stride:] == back[40*stride:]
    if row(guide, 17) == row(old, 17):
        # A single-page candidate uses right and left to move the cursor.
        assert guide[40*stride:] == old[40*stride:]
        assert row(options, 9) != row(guide, 9)
        return dict(pages=1, body_sha256=digest(guide[40*stride:]))

    # Date, seed, saved shift, Save, Objective and Controls survive in place.
    for i in range(6, 12):
        assert row(old, i) == row(guide, i), i
    for i in (6, 7):
        assert row(old, i) == row(options, i), i
    assert row(old, 13) == row(guide, 14)       # Paths
    assert row(old, 15) == row(options, 13)     # New deed
    assert row(old, 16) == row(options, 11)     # Restore
    # Sound is now the selected order. Include its new cursor, x=0..8,
    # using the original Save cursor and the original Sound label.
    cursor, sound = row(old, 9), row(old, 14)
    expected = b"".join(cursor[i:i+27] + sound[i+27:i+stride] for i in range(0, len(sound), stride))
    assert row(options, 9) == expected
    assert row(guide, 17) != row(options, 17)
    return dict(pages=2, body_sha256=digest(guide[40*stride:]),
                options_sha256=digest(options[40*stride:]))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions when running the transfer check")
    parser = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    parser.add_argument("--release", type=Path, required=True, help="Pinned 0e8d9167 cartridge")
    parser.add_argument("--candidate", type=Path, required=True, help="New cartridge with battery RAM")
    parser.add_argument("--player", type=Path, required=True, help="Offline HTML embedding the pinned ROM")
    parser.add_argument("--candidate-player", type=Path, help="Offline HTML embedding the new cartridge")
    parser.add_argument("--out", type=Path, required=True, help="New or empty proof directory")
    parser.add_argument("--pyboy", default=os.getenv("PYBOY_PYTHON") or os.getenv("REPLAY_PYTHON")
                        or os.getenv("PYTHON") or sys.executable, help="Python interpreter with PyBoy")
    parser.add_argument("--chromium", help="Chromium executable (auto-detect by default)",
                        default=os.getenv("CHROMIUM") or which("chromium")
                        or which("chromium-browser") or which("google-chrome"))
    parser.add_argument("--phase", choices=["source", "candidate", "finish"], help=SUPPRESS)
    args = parser.parse_args()
    original = identities(args)
    if args.phase:
        native(args)
        return

    from playwright.sync_api import sync_playwright
    if args.chromium:
        args.chromium = which(args.chromium)
        if not args.chromium:
            parser.error("Chromium executable not found")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("Use an empty --out folder to keep previous saves and evidence intact")

    def run(stage):
        subprocess.run([args.pyboy, "-B", __file__, *sys.argv[1:], "--phase", stage], check=True)
        assert identities(args) == original, "Input changed during verification"

    report = dict(**original, script_sha256=digest(Path(__file__).read_bytes()),
                  method="Raw v4 SRAM, controller input, manual file chooser and downloads, cold boots.",
                  scope="Offline Chromium origin and PyBoy. No file URL storage, physical cartridge or flash retention test.")
    run("source")
    report["pyboy"] = (out / "pyboy.txt").read_text().strip()
    with sync_playwright() as p:
        engine = p.chromium.launch(executable_path=args.chromium, headless=True)
        report["chromium"] = engine.version
        report["forward"] = transfer(engine, args, "native-10", 10)
        run("candidate")
        if args.candidate_player:
            report["middle"] = transfer(engine, args, "control-resigned", 11, candidate=True)
        report["return"] = transfer(engine, args, "browser-12" if args.candidate_player else "candidate-12", 12)
        engine.close()
    run("finish")
    report["saves"] = check_saves(out, bool(args.candidate_player))
    report["lcd"] = check_lcd(out, bool(args.candidate_player))
    report["passed"] = True
    (out / "browser.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", out / "browser.json")


if __name__ == "__main__":
    main()
