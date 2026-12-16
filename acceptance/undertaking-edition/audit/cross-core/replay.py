#!/usr/bin/env python3
"""Compare native scene-owned Power Menus in PyBoy and the offline player core."""

from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, TABLE, Run, journal_records

LCD = (160, 144)
CGB_DEPTH = bytes(i >> 3 for i in range(256))
JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
RUNTIME = ROOT / "SignalLostResearchStation/build/web/js"
ROUTE = "scene-menus"
HOLD = 5
SETTLE = 100
STABLE_FRAMES = 8
GALLERY_MENU_Y = 80
# MenuState.previous[12] comprises 11-byte ReturnPoints.
MENU_LIVE = 12 * 11
CASH_AND_TIME = ("cash", "turn", "quarter", "where", "home", "travelling", "active")


def digest(data):
    return sha256(data).hexdigest()


def rgb555(image):
    assert image.size == LCD
    return image.convert("RGB").tobytes().translate(CGB_DEPTH)


def field_addresses(symbols):
    fields = {}
    for record, base, names in (
        ("Album", symbols["_album"], ("page", "ref", "tab", "tabs", "leaf", "leaves",
                                     "cursor", "choices", "art", "start", "last_art", "last_start", "ready", "invalid",
                                     "code", "arg", "depth")),
        ("Realm", symbols["_realm"], tuple(k for k in CASH_AND_TIME if k != "quarter")),
        ("Hours", symbols["_realm"] + TABLE["Realm"]["hours"][0], ("quarter",)),
    ):
        for name in names:
            offset, width = TABLE[record][name]
            fields[name] = (base + offset, width)
    menu = symbols["_menu_state"] + MENU_LIVE
    fields.update(offset=(menu + 4, 1),
                  details=(menu + 5, 1), paint=(menu + 6, 1),
                  tab_wave=(menu + 8, 1))
    # MenuCanvas.tabs_y follows the label and tab geometry arrays.
    fields["tabs_y"] = (symbols["_album"] + TABLE["Album"]["printed"][0] + 320, 1)
    return fields


class Route(Run):
    def __init__(self, out, rom, battery):
        super().__init__(out, battery, rom=rom)
        self.fields = field_addresses(self.s)
        self.pad = []
        self.shots = []
        self.animation = []
        self.latest_hashes = {}
        self.states = {}
        self.gallery_diagnostic = None

    def state(self):
        self.check()
        state = {}
        for label, (address, width) in self.fields.items():
            banked = 0xd000 <= address < 0xe000
            data = bytes(self.m[2, address:address + width] if banked else self.m[address:address + width])
            state[label] = int.from_bytes(data, "little")
        assert not state["tab_wave"], state
        return state

    def position(self):
        state = self.state()
        return {key: state[key] for key in CASH_AND_TIME}

    def press(self, button, observe=False, sample=None):
        frame = self.p.frame_count
        self.pad.append([frame, button, HOLD])
        self.p.button(button, delay=HOLD)
        self.latest_hashes = {}
        if observe or sample:
            for interval in range(SETTLE + 1):
                pixels = rgb555(self.p.screen.image)
                self.latest_hashes[str(frame + interval)] = digest(pixels)
                if sample:
                    sample(interval, pixels)
                if interval < SETTLE:
                    self.advance(1)
        else:
            self.advance(SETTLE)
        self.check()

    def choose(self, op, arg=None):
        index = self.find(op, arg)
        assert index is not None, (op, arg, self.dump())
        for _ in range(self.u("choices")):
            cursor = self.u("cursor")
            if cursor == index:
                break
            self.press("down" if cursor < index else "up")
        assert self.u("cursor") == index, (op, arg, self.dump())
        self.press("a")

    def shot(self, name, page, **want):
        self.check(page)
        frame = self.p.frame_count
        state = self.state()
        assert state.items() >= want.items(), (name, state, want, self.dump())
        png = self.p.screen.image
        assert len(png.getcolors(160 * 144)) > 3, name
        png.save(self.out / f"{name}.png")
        self.states[name] = state
        lcd = digest(rgb555(png))
        self.shots.append(dict(name=name, frame=frame, page=page, start=self.pad[-1][0] if self.latest_hashes else frame,
                               state=state, rgb555_sha256=lcd, observed=dict(self.latest_hashes)))
        return lcd

    def gallery_transition(self):
        frames, ready = [], []

        def sample(interval, pixels):
            frames.append(pixels)
            if (self.settled() and self.page == "CANDIDATES" and self.u("tab") == 3
                    and not self.u("first")):
                ready.append(interval)

        self.press("right", sample=sample)
        assert ready, "Portrait gallery never returned to the input loop"
        row = GALLERY_MENU_Y * LCD[0] * 3
        final = frames[-1]

        def matching(start):
            target = final[start:]
            first, count, run_start = None, 0, None
            for interval in range(ready[0], len(frames)):
                if frames[interval][start:] == target:
                    if not count:
                        run_start = interval
                    count += 1
                    if count == STABLE_FRAMES and first is None:
                        first = run_start
                else:
                    count = 0
            return dict(first_eight_frame_match=first, final_contiguous_match=run_start)

        menu, whole = matching(row), matching(0)
        lower_settled = menu["final_contiguous_match"]
        reference = Image.frombytes("RGB", LCD, final)
        different = Image.new("RGB", LCD)
        for pixels in frames[lower_settled:]:
            diff = ImageChops.difference(reference, Image.frombytes("RGB", LCD, pixels))
            different = ImageChops.lighter(different, diff)
        self.gallery_diagnostic = dict(
            engine="PyBoy", first_menu_ready_interval=ready[0], menu_rows_y=[GALLERY_MENU_Y, LCD[1] - 1],
            lower_menu=menu, full_lcd=whole,
            later_full_lcd_difference_bbox=different.getbbox(),
        )

    def play(self):
        self.press("start")
        self.check("RESUME")
        self.choose("OP_LOAD")
        if self.page == "HOURS_REVIEW":
            self.press("b")
        self.check("TOWN")
        self.press("start")
        self.shot("journal", "GUIDE", start=0, art=0)
        assert E["PG_TERMS"] not in {op for op, _ in self.options()}, self.dump()
        self.press("b")
        initial = self.position()
        self.press("select")
        self.shot("core-go", "DESK", tab=0, start=0)
        for tab, name in enumerate(("staff", "work", "trade", "guide"), 1):
            label = f"core-{name}"
            self.press("right", observe=True)
            self.animation.append(label)
            self.shot(label, "DESK", tab=tab, tabs=5, start=0)
        for _ in range(3):
            self.press("left")
        assert self.u("tab") == 1, self.dump()
        self.choose("PG_OFFICERS", 0)
        self.shot("roster", "OFFICERS", start=0, art=0)
        self.choose("PG_OFFICER", 0)
        portrait = E["I_HOURS_FACE"]
        self.shot("officer-portrait", "OFFICER", start=5, art=portrait)
        self.press("b")
        self.choose("PG_CANDIDATES")
        self.shot("hiring-hall", "CANDIDATES", tab=0, start=0, art=0, tabs_y=3)
        self.choose("PG_CANDIDATE", 13)
        self.shot("candidate-portrait", "CANDIDATE", start=10, ref=13, art=portrait + 13)
        self.choose(E["OP_REVIEW"] + E["ACT_RECRUIT"], 13)
        quote = self.shot("unsigned-quote", "CONFIRM", tab=0, code=E["ACT_RECRUIT"], arg=13, paint=5)
        self.press("right", observe=True)
        self.animation.append("terms-top")
        self.shot("terms-top", "CONFIRM", tab=1, cursor=0, paint=2)
        self.press("down")
        word = self.shot("terms-linked-word", "CONFIRM", tab=1, cursor=1, paint=2)
        op, ref = self.options()[1]
        assert op == E["PG_MANUAL"], self.dump()
        self.press("a")
        self.shot("word-definition", "MANUAL", ref=ref)
        self.press("b")
        returned_word = self.shot("terms-word-return", "CONFIRM", tab=1, cursor=1, paint=2)
        assert word == returned_word, "B did not restore the selected reading frame"
        assert self.states["terms-linked-word"] == self.states["terms-word-return"]
        self.press("left")
        assert self.shot("unsigned-quote-return", "CONFIRM", tab=0, paint=5) == quote
        self.press("b")
        self.shot("quote-cancelled", "CANDIDATE", ref=13)
        assert self.options()[self.u("cursor")] == (E["OP_REVIEW"] + E["ACT_RECRUIT"], 13)
        self.press("b")
        for tab, name in ((1, "hiring-rail"), (2, "hiring-ward")):
            self.press("right", observe=True)
            self.animation.append(name)
            self.shot(name, "CANDIDATES", tab=tab, start=0, art=0, tabs_y=3)
        self.gallery_transition()
        self.animation.append("portrait-gallery")
        self.shot("portrait-gallery", "CANDIDATES", tab=3, leaf=0, start=10, art=E["I_RIDER"], tabs_y=11)
        self.press("down")
        self.shot("portrait-gallery-next", "CANDIDATES", tab=3, leaf=1, start=10, art=E["I_FACE0"], tabs_y=11)
        self.press("left", observe=True)
        self.animation.append("hiring-ward-return")
        self.shot("hiring-ward-return", "CANDIDATES", tab=2, leaf=0, start=0, art=0, tabs_y=3)
        assert self.position() == initial, (initial, self.position())

    def plan(self, name, journal):
        return dict(name=name, battery=b64encode(journal).decode(), frames=self.p.frame_count,
                    pad=self.pad, shots=self.shots, animation=self.animation)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def final_run(hashes, frame, expected, start):
    """Count the consecutive matching frames at the end of a transition."""
    end = frame
    while frame >= start and hashes.get(str(frame)) == expected:
        frame -= 1
    return end - frame


def compare(plan, native, emulated, output, raw, journal_hash, player):
    results = dict(
        rom_sha256=plan["rom_sha256"], symbols_sha256=plan["symbols_sha256"],
        journal=JOURNAL.relative_to(ROOT).as_posix(), journal_sha256=journal_hash,
        pyboy=version("pyboy"), node=subprocess.check_output(["node", "--version"], text=True).strip(),
        binjgb={key: value for key, value in emulated.items() if key != "routes"},
        lcd={"width": 160, "height": 144, "channels": "RGB555", "masked_pixels": 0},
        routes={}, mismatches=[],
    )
    if player:
        results["player"] = player.name
    for route in plan["routes"]:
        name = route["name"]
        other = emulated["routes"][name]
        expected = native[name]
        assert other["captures"].keys() == expected["captures"].keys()
        captures = {}
        for shot in route["shots"]:
            label, frame, start = (shot[key] for key in ("name", "frame", "start"))
            found = other["captures"][label]
            lcd_match = found["rgb555_sha256"] == shot["rgb555_sha256"]
            state_match = found["state"] == shot["state"]
            captures[label] = dict(page=shot["page"], frame=frame, state=shot["state"],
                                   state_match=state_match, lcd_match=lcd_match,
                                   rgb555_sha256=shot["rgb555_sha256"])
            with Image.open(output / "pyboy" / name / f"{label}.png") as pyboy:
                binjgb = Image.frombytes("RGBA", LCD, (raw / name / f"{label}.rgba").read_bytes())
                binjgb.save(output / "binjgb" / name / f"{label}.png")
                diff = ImageChops.difference(Image.frombytes("RGB", LCD, rgb555(pyboy)),
                                             Image.frombytes("RGB", LCD, rgb555(binjgb)))
                assert lcd_match == (diff.getbbox() is None)
                if not lcd_match:
                    captures[label]["binjgb_rgb555_sha256"] = found["rgb555_sha256"]
                    captures[label]["differing_pixels"] = sum(pixel != (0, 0, 0) for pixel in diff.getdata())
                    captures[label]["difference_bbox"] = diff.getbbox()
                    diff.point(lambda x: x * 8).save(output / "binjgb" / name / f"{label}-difference.png")
            if not state_match:
                captures[label]["binjgb_state"] = found["state"]
            if not (lcd_match and state_match):
                results["mismatches"].append(f"{name}/{label}")
            if label in route["animation"]:
                timings = {}
                for engine, hashes in (("pyboy", shot["observed"]), ("binjgb", other["lcd"])):
                    run = final_run(hashes, frame, shot["rgb555_sha256"], start)
                    timings[engine] = frame - start + 1 - run if run else None
                    if run < STABLE_FRAMES:
                        results["mismatches"].append(f"{name}/{label}/{engine}-stable")
                captures[label]["frames_from_press_to_stable_lcd"] = timings
                pyboy_lcd, binjgb_lcd = shot["observed"], other["lcd"]
                first = max(1, start)
                captures[label]["transition_comparison"] = dict(
                    frames_different_at_same_interval=sum(
                        pyboy_lcd[str(i)] != binjgb_lcd[str(i)] for i in range(first, frame + 1)
                    ),
                    pyboy_frames_unmatched_within_one_interval=sum(
                        all(pyboy_lcd[str(i)] != binjgb_lcd[str(candidate)]
                            for candidate in range(max(first, i - 1), min(frame, i + 1) + 1))
                        for i in range(first, frame + 1)
                    ),
                )
        battery_match = expected["battery_sha256"] == other["battery_sha256"] == journal_hash
        if not battery_match:
            results["mismatches"].append(f"{name}/battery")
        results["routes"][name] = dict(
            pad=route["pad"], frames=route["frames"], captures=captures, battery_unchanged=battery_match,
            gallery_readiness=expected["gallery_readiness"],
            pyboy_battery_sha256=expected["battery_sha256"], binjgb_battery_sha256=other["battery_sha256"],
        )
    results["captures"] = sum(len(r["captures"]) for r in results["routes"].values())
    results["verdict"] = "fail" if results["mismatches"] else "pass"
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Linked Hours ROM with adjacent .noi")
    parser.add_argument("--out", required=True, type=Path, help="New directory for PNGs and report.json")
    parser.add_argument("--player", type=Path, help="Use the exact embedded engine from this offline player")
    args = parser.parse_args()
    rom = args.rom.resolve()
    output = args.out.resolve()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    if not rom.with_suffix(".noi").is_file():
        parser.error("The ROM must have its matching adjacent .noi symbols")
    output.mkdir(parents=True)
    journal = JOURNAL.read_bytes()
    assert len(journal) == 8192 and journal_records(journal)
    plan = dict(rom_sha256=digest(rom.read_bytes()), symbols_sha256=digest(rom.with_suffix(".noi").read_bytes()),
                routes=[])
    game = Route(output / "pyboy" / ROUTE, rom, journal)
    try:
        game.play()
        ram = BytesIO()
        game.p.stop(save=True, ram_file=ram)
        native = {ROUTE: dict(captures=game.states, battery_sha256=digest(ram.getvalue()),
                              gallery_readiness=game.gallery_diagnostic)}
        plan["fields"] = game.fields
        plan["routes"].append(game.plan(ROUTE, journal))
    finally:
        game.p.stop(save=False)
    (output / "binjgb" / ROUTE).mkdir(parents=True)
    with TemporaryDirectory(prefix="undertaking-cross-core-") as tmp:
        raw = Path(tmp)
        trace = raw / "plan.json"
        write_json(trace, plan)
        command = ["node", str(HERE / "replay.cjs"), str(RUNTIME), str(rom), str(trace), tmp]
        if args.player:
            command.append(str(args.player.resolve()))
        subprocess.run(command, check=True)
        result = compare(plan, native, json.loads((raw / "binjgb.json").read_text()),
                         output, raw, digest(journal), args.player)
    write_json(output / "report.json", result)
    print(f"{result['verdict'].upper()}: {result['captures']} full LCD comparisons, report {output / 'report.json'}")
    if result["mismatches"]:
        print("Mismatches:", ", ".join(result["mismatches"]), file=sys.stderr)
    return bool(result["mismatches"])


if __name__ == "__main__":
    sys.exit(main())
