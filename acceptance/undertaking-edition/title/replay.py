#!/usr/bin/env python3
"""Check the title stamp and its controls on an exact CGB ROM in PyBoy."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
from subprocess import check_output
import sys

from PIL import Image, ImageChops
from pyboy import PyBoy


MINE = Path(__file__).resolve().parents[3] / "mine"
CHECKPOINT = (MINE.parent / "acceptance/undertaking-first-shift/lessons/checkpoints"
              / "a-spare-hand.sav")
BUILD_MODULE = MINE / "campaign/hours/build-number.mjs"
GLYPHS = MINE / "assets/glyphs.txt"
NATIVE_SIZE = (160, 144)
DARK = (16, 8, 32)
CREAM = (248, 224, 176)
BRASS = (232, 160, 80)
POINTERS = {"enter": ((59, 107), (100, 107)), "codex": ((43, 123), (116, 123))}
TITLE, TITLE_CODEX = 6, 7


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def build_label():
    return check_output([
        "node", "--input-type=module", "-e",
        "console.log((await import(process.argv[1])).BUILD_LABEL)", BUILD_MODULE.as_uri(),
    ], text=True).strip()


def stamp_pixels(label):
    glyphs = {letter: rows for letter, *rows in map(str.split, GLYPHS.read_text().splitlines())}
    letters = [glyphs[c] if c != " " else None for c in label.upper()]
    width = sum(len(rows[0]) + 1 if rows else 5 for rows in letters) - 1
    left = 80 - width // 2
    stamp = Image.new("RGB", (width, 7), DARK)
    x = 0
    for glyph in letters:
        if glyph is None:
            x += 5
            continue
        for y, row in enumerate(glyph):
            for column, ink in enumerate(row):
                if ink == "1":
                    stamp.putpixel((x + column, y), CREAM)
        x += len(glyph[0]) + 1
    return (left, 133, left + width, 140), stamp


def replay(rom, out, label, checks):
    bounds, expected_stamp = stamp_pixels(label)
    boy = PyBoy(BytesIO(rom), window="null", sound_emulated=False, log_level="ERROR")
    boy.set_emulation_speed(0)

    def advance(frames, button=None):
        if button:
            boy.button(button, delay=2)
        boy.tick(frames, True, False)
        return boy.screen.image.convert("RGB")

    def check_title(frame, focus, step):
        require(frame.size == NATIVE_SIZE, f"{step}: wrong LCD dimensions")
        require(frame.crop(bounds).tobytes() == expected_stamp.tobytes(),
                f"{step}: the LCD stamp does not read {label.upper()}")
        for name, points in POINTERS.items():
            color = BRASS if name == focus else DARK
            require(all(frame.getpixel(point) == color for point in points),
                    f"{step}: incorrect {name} pointers")
        checks.append({"step": step, "frame": boy.frame_count, "focus": focus})

    def menu_and_stamp(frame):
        return frame.crop((0, 102, 160, 144)).tobytes()

    try:
        first = advance(220)
        first.save(out / "title.png")
        check_title(first, "enter", "cold title")

        panorama = (0, 0, 160, 70)
        phases = {first.crop(panorama).tobytes()}
        for _ in range(15):
            image = advance(8)
            phases.add(image.crop(panorama).tobytes())
            require(menu_and_stamp(image) == menu_and_stamp(first), "idle title changed the menu or stamp")
        require(len(phases) > 1, "title panorama did not animate")
        checks.append({"step": "idle animation", "distinct_frames": len(phases)})

        selected = advance(16, "down")
        check_title(selected, "codex", "down selects Read Codex")
        up = advance(16, "up")
        check_title(up, "enter", "up selects Enter")
        require(menu_and_stamp(up) == menu_and_stamp(first), "up did not restore the Enter menu pixels")
        check_title(advance(16, "down"), "codex", "down selects Read Codex again")

        for entry, exit_ in (("a", "b"), ("start", "start")):
            codex = advance(40, entry)
            require(ImageChops.difference(codex, selected).getbbox() and
                    codex.crop(bounds).tobytes() != expected_stamp.tobytes() and
                    len(codex.getcolors(maxcolors=256)) > 3,
                    f"{entry.upper()} did not open the title Codex")
            checks.append({"step": f"{entry.upper()} opens Codex", "frame": boy.frame_count})
            returned = advance(24, exit_)
            check_title(returned, "codex", f"{exit_.upper()} returns to Read Codex")
            require(menu_and_stamp(returned) == menu_and_stamp(selected),
                    f"{exit_.upper()} did not restore the menu and stamp")

        returned.save(out / "title-return.png")
    finally:
        boy.stop(save=False)
    return list(bounds)


def landing_inputs(rom_path, rom, out, label, readings):
    """Time confirmation on the LCD and observe the receiving page and deed."""
    sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
    os.environ["UNDERTAKING_HOURS"] = "1"
    from playtest import E, TABLE
    from qualify_rom import read_symbols

    link = rom_path.with_suffix(".noi")
    require(link.is_file(), "landing replay requires the ROM's adjacent .noi file")
    symbols = read_symbols(link)
    save = CHECKPOINT.read_bytes()
    bounds, stamp = stamp_pixels(label)
    stamp_bytes = stamp.tobytes()

    class Cartridge:
        def __init__(self, journal=None):
            self.boy = PyBoy(BytesIO(rom), window="null", sound_emulated=False, log_level="ERROR",
                             ram_file=BytesIO(journal) if journal else None)
            self.boy.set_emulation_speed(0)
            self.mem = self.boy.memory

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.boy.stop(save=False)

        @property
        def frame(self):
            return self.boy.frame_count

        @property
        def session(self):
            return self.mem[symbols["_ui"] + 8]

        @property
        def mode(self):
            return self.mem[symbols["_ui"] + 4]

        def read(self, symbol, struct, field):
            offset, size = TABLE[struct][field]
            require(size == 1, f"unexpected size for {struct}.{field}")
            return self.mem[2, symbols[symbol] + offset]

        def realm_ready(self):
            return self.read("_realm", "Realm", "ready")

        def lcd(self):
            return self.boy.screen.image.convert("RGB")

        def tick(self, count=1):
            self.boy.tick(count, True, False)

        def until(self, condition, step, limit=150):
            for _ in range(limit + 1):
                if condition():
                    return self.frame
                self.tick()
            raise AssertionError(f"{step} did not settle by frame {self.frame}")

        def press(self, button, frames=2):
            self.boy.button(button, delay=frames)

        def title(self, focus="enter"):
            image = self.lcd()
            return (self.mode == TITLE and image.crop(bounds).tobytes() == stamp_bytes and
                    all(image.getpixel(point) == BRASS for point in POINTERS[focus]))

        def landed(self, page):
            return (self.mem[0xff70] & 7 == 2 and
                    self.read("_album", "Album", "page") == E[f"PG_{page}"] and
                    self.read("_album", "Album", "ready"))

        def confirm(self, case, button, page, hold=2, followup=None, capture=False):
            accepted = shown = departed = None
            begin = self.frame
            self.press(button, hold)
            for _ in range(120):
                self.tick()
                elapsed = self.frame - begin
                image = self.lcd()
                stamped = image.crop(bounds).tobytes() == stamp_bytes
                if shown is None and stamped and all(image.getpixel(p) == CREAM for p in POINTERS["enter"]):
                    shown = elapsed
                    if capture:
                        image.save(out / f"{case}-ack.png")
                if accepted is None and self.session:
                    accepted = elapsed
                if accepted is not None and departed is None and not stamped:
                    departed = elapsed
                if followup and elapsed == followup:
                    self.press("start")
                if elapsed >= hold + 4 and self.landed(page):
                    break
            require(self.landed(page) and self.session == 1 and not self.realm_ready(),
                    f"{case}: Enter did not stop at the unsigned {page.lower()} page")
            require(shown is not None and shown <= 5,
                    f"{case}: Enter acknowledgement took more than five LCD frames")
            require(accepted is not None and departed is not None and shown < departed,
                    f"{case}: Enter acknowledgement did not precede the new page")
            require(followup is None or accepted < followup,
                    f"{case}: A must reach Enter before the second press")
            self.tick(4)
            lcd = self.lcd()
            require(lcd.size == NATIVE_SIZE and lcd.crop(bounds).tobytes() != stamp_bytes and
                    len(lcd.getcolors(maxcolors=256)) > 3,
                    f"{case}: the receiving page was not drawn on the native LCD")
            if capture:
                lcd.save(out / f"{case}-page.png")
            readings.append({"case": case, "button": button, "at_frame": begin,
                             "held_frames": hold, "fallback_start_after_frames": followup,
                             "acknowledged_in_frames": shown, "session_in_frames": accepted,
                             "left_title_in_frames": departed, "page": page.lower(),
                             "page_seen_in_frames": self.frame - begin})

    with Cartridge() as game:
        first_focus = game.until(game.title, "cold Enter focus")
    for button in ("a", "start"):
        with Cartridge() as game:
            game.tick(first_focus - 8)
            require(not game.title(), "Enter focus appeared before the cold probe")
            game.press(button)
            game.tick(12)
            require(game.title() and not game.session,
                    f"{button}: a tap during boot left the later title")
            readings.append({"case": "tap during boot", "button": button,
                             "at_frame": first_focus - 8, "first_focus_frame": first_focus,
                             "title_retained": True})
            game.confirm("cold title after focus", button, "ORIGIN")
        with Cartridge() as game:
            game.tick(first_focus - 2)
            require(not game.title(), "Enter focus appeared before the scanout probe")
            game.confirm("cold title during scanout", button, "ORIGIN")
        with Cartridge(save) as game:
            game.tick(181)
            require(game.title(), "saved title did not show Enter focus")
            game.confirm(f"saved-{button}", button, "RESUME", capture=True)

    with Cartridge(save) as game:
        game.tick(181)
        require(game.title(), "the blind route did not begin at Enter")
        game.confirm("blind route", "a", "RESUME", followup=12)

    with Cartridge() as game:
        game.tick(first_focus)
        game.confirm("held-a", "a", "ORIGIN", hold=80, capture=True)
        game.press("a", 4)
        game.until(lambda: game.session == 2 and not game.landed("ORIGIN"),
                   "a separate press signs the deed")
        readings.append({"case": "a separate press signs the deed", "frame": game.frame})

    for close, confirm in (("b", "a"), ("start", "start")):
        with Cartridge() as game:
            game.until(game.title, "Enter before Codex")
            game.press("down")
            game.until(lambda: game.title("codex"), "Read Codex focus")
            game.press("a")
            game.until(lambda: game.mode == TITLE_CODEX, "open title Codex")
            game.tick(40)
            game.press(close)
            game.until(lambda: game.title("codex"), f"return from Codex with {close}")
            game.press("up")
            game.until(game.title, "Enter focus restored after Codex")
            game.confirm(f"return from Codex with {close}", confirm, "ORIGIN")

    return {"cold_enter_focus_frame": first_focus, "symbols_sha256": sha256(link.read_bytes()).hexdigest(),
            "checkpoint_sha256": sha256(save).hexdigest()}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--build-label", help="expected label for a historical ROM")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rom = args.rom.read_bytes()
    label = args.build_label or build_label()
    report = {"rom_sha256": sha256(rom).hexdigest(), "build_label": label,
              "pyboy": version("pyboy"), "native_size": list(NATIVE_SIZE), "checks": []}
    try:
        require(len(rom) >= 0x150 and rom[0x143] in (0x80, 0xC0),
                "ROM header does not identify a color cartridge")
        report["stamp_bounds"] = replay(rom, args.out, label, report["checks"])
        report["landing_inputs"] = []
        report.update(landing_inputs(args.rom, rom, args.out, label, report["landing_inputs"]))
        report["verdict"] = "pass"
        for name in ("title.png", "title-return.png", "saved-a-ack.png", "saved-a-page.png",
                     "saved-start-ack.png", "saved-start-page.png", "held-a-ack.png", "held-a-page.png"):
            report[name] = sha256((args.out / name).read_bytes()).hexdigest()
    except AssertionError as error:
        report.update(verdict="fail", error=str(error))
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return 0 if report["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
