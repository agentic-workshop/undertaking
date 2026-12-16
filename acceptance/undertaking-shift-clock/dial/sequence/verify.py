#!/usr/bin/env python3
"""Witness the linked CGB shift clock through the pad and isolated LCD fixtures."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image, ImageChops
from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[1]
sys.path.insert(0, str(ACCEPTANCE / "playtest/first-shift"))
from driver import Game, E, Run, TABLE, intro
from playback import replay

DIAL_EDGE = 136
OPENING_TAPE = ACCEPTANCE / "playtest/first-shift/opening.json"
DIAL_SIZE = 24
SAMPLE_RATE = 48000
BELL = 0x51
DIGIT_CASES = (0, 1, 9, 10, 99, 100, 999, 1000, 9999, 10000, 23478, 65535)
STEP_NAMES = ("before-orders", "draw-signed", "inez-hired", "inez-posted", "hand-signed")
# Reference plate and font in shade notation. The oracle never reads ROM
# artwork, generated tile patterns, LCD palette registers, or tile RAM.
RGB = ((16, 8, 32), (104, 64, 80), (232, 160, 80), (248, 224, 176))
FIELD_RGB = ((16, 8, 24), (80, 32, 56), (192, 112, 64), (248, 216, 136))
CASING = (
    "000000001222222100000000",
    "000000123111111221000000",
    "000011211000000112110000",
    "000012100000000001210000",
    "000221000000000000122000",
    "012110000000000000011210",
    "011210000000000000012110",
    "120210000000000000012021",
    "130210000000000000012031",
    "120110000000000000011021",
    "011210000000000000012110",
    "001121000000000000121100",
    "010012100000000001210010",
    "021011210000000012110120",
    "001211122111111221112100",
    "000112211222222112211000",
    "012322222222222222222210",
    "110000000000000000000011",
    "210000000000000000000012",
    "310000000000000000000013",
    "210000000000000000000012",
    "110000000000000000000011",
    "012211111111111111112210",
    "000111111111111111111000",
)
# Solid scan lines top to bottom in the upper-right quadrant. The
# other three quadrants are its reflections around the spindle.
QUADRANT = (2, 4, 5, 5, 6, 6)
DIGITS = (
    "###/#.#/#.#/#.#/###",
    ".#./##./.#./.#./###",
    "###/..#/###/#../###",
    "###/..#/###/..#/###",
    "#.#/#.#/###/..#/..#",
    "###/#../###/..#/###",
    "###/#../###/#.#/###",
    "###/..#/..#/.#./.#.",
    "###/#.#/###/#.#/###",
    "###/#.#/###/..#/###",
)


def reference(turn, quarter):
    shades = [list(map(int, row)) for row in CASING]
    for y, width in enumerate(QUADRANT, 2):
        for x in range(12, 12 + width):
            for sector, (u, v) in enumerate(((x, y), (x, 15 - y), (23 - x, 15 - y), (23 - x, y))):
                shades[v][u] = 2 if quarter > sector else 0
    for xy, shade in {
        (11, 2): 1, (11, 3): 1, (11, 12): 1, (11, 13): 1,
        (6, 8): 1, (7, 8): 1, (16, 8): 1, (17, 8): 1,
        (11, 7): 3, (12, 7): 3, (11, 8): 2, (12, 8): 1,
    }.items():
        x, y = xy
        shades[y][x] = shade
    text = str(turn)
    width = len(text) * 4 - 1
    left = (DIAL_SIZE - width) // 2
    for i, char in enumerate(text):
        for y, row in enumerate(DIGITS[int(char)].split("/"), 17):
            for x, ink in enumerate(row, left + i * 4):
                if ink == "#":
                    shades[y][x] = 3
    return shades


def prove(lcd, turn, quarter, y=0):
    dial = lcd.convert("RGB").crop((DIAL_EDGE, y, DIAL_EDGE + DIAL_SIZE, y + DIAL_SIZE))
    palette = FIELD_RGB if y else RGB
    expected = Image.new("RGB", (DIAL_SIZE, DIAL_SIZE))
    expected.putdata([palette[shade] for row in reference(turn, quarter) for shade in row])
    difference = ImageChops.difference(dial, expected)
    assert not difference.getbbox(), (turn, quarter, y, difference.getbbox())
    # Inspect actual ivory pixels in the drum. Every digit occupies its
    # three columns, with a dark one-pixel gap and an unpainted margin.
    glyph = {x for x in range(2, 22) for y in range(17, 22) if dial.getpixel((x, y)) == palette[3]}
    first, last = min(glyph), max(glyph)
    assert first + last == 22 and last - first + 1 == 4 * len(str(turn)) - 1
    assert glyph == {x for x in range(first, last + 1) if (x - first) % 4 != 3}
    return dial


def audible_emulator(*args, **options):
    options.update(sound_emulated=True, sound_sample_rate=SAMPLE_RATE)
    return PyBoy(*args, **options)


class ClockRun(Game):
    def __init__(self, output, rom, audio=False, ram=None):
        self.audio = None if not audio else []
        if audio:
            with patch("playtest.PyBoy", audible_emulator):
                super().__init__(output, rom, ram)
        else:
            super().__init__(output, rom, ram)
        self.readings = {}
        self.faces = {}

    def advance(self, frames):
        if self.audio is None:
            super().advance(frames)
            return
        for _ in range(frames):
            self.p.tick(1, True, True)
            if self.m[0xff26] & 2 and self.m[0xff17] == BELL:
                pcm = self.p.sound.ndarray
                peak = int(pcm[:, 0].max()) - int(pcm[:, 0].min())
                self.audio.append((self.p.frame_count, peak))

    def cold_opening(self):
        tape = json.loads(OPENING_TAPE.read_text())
        for frame, button in tape["pad"]:
            self.advance(frame - self.p.frame_count)
            self.press(button)
        self.advance(tape["end"] - self.p.frame_count)
        assert self.r("seed") == 0x51A7 and self.state(intro.SOLD) == 6

    def field_y(self):
        scanout = self.p.screen.tilemap_position_list
        positions = [y for y in (4, 104) if all(
            line[2:] == [DIAL_EDGE, y] for line in scanout[y:y + DIAL_SIZE]
        )]
        y, = positions
        return y

    def clock(self):
        return self.r("turn"), self.credit("quarter")

    def witness(self, label, expected, *, y=0):
        assert self.clock() == expected, (label, self.clock(), self.dump())
        self.faces[label] = prove(self.p.screen.image, *expected, y=y)
        self.capture(label)
        self.readings[label] = dict(clock=expected, field_timer=self.r("field_timer"),
                                    dial_lcd_origin=[DIAL_EDGE, y], dial_sha256=sha256(
                                        self.faces[label].tobytes()).hexdigest())

    def bell(self, start):
        frames = [frame for frame, amplitude in self.audio[start:] if amplitude]
        assert 4 <= len(frames) <= 7, (start, self.audio, self.dump())
        assert frames == list(range(frames[0], frames[-1] + 1))
        return dict(onset_frame=frames[0], pulse_frames=len(frames),
                    pcm_peak_to_peak=max(amplitude for _, amplitude in self.audio[start:]))


def render_strip(out, name, rows):
    gap = 6
    height = len(rows)
    width = len(rows[0])
    strip = Image.new("RGB", (width * 24 + (width - 1) * gap, height * 24 + (height - 1) * gap), RGB[0])
    for j, row in enumerate(rows):
        for i, tile in enumerate(row):
            strip.paste(tile, ((24 + gap) * i, (24 + gap) * j))
    for scale in (1, 4):
        pixels = strip.resize((strip.width * scale, strip.height * scale), Image.Resampling.NEAREST)
        pixels.save(out / f"{name}-{scale}x.png")


def earned(game):
    game.cold_opening()
    game.choose("Open the pit books", "MINE")
    game.witness("before-orders", (1, 0))
    before_bell = len(game.audio)
    game.choose("Mine works", "WORKS")
    game.choose("Draw surplus", "CONFIRM")
    game.witness("surplus-quoted", (1, 0))
    cash = game.r("cash")
    game.key("b", "WORKS")
    game.witness("surplus-cancelled", (1, 0))
    assert game.r("cash") == cash
    game.choose("Draw surplus", "CONFIRM")
    game.choose("Sign", "WORKS")
    game.witness("draw-signed", (1, 1))
    assert game.r("cash") == cash + 37
    game.choose("Draw surplus", "CONFIRM")
    assert game.find("OP_ACCEPT") is None and any("No surplus to draw" in line for line in game.lines())
    game.key("a", "WORKS")
    game.witness("surplus-refused", (1, 1))
    assert game.r("cash") == cash + 37

    game.key("select", "DESK")
    game.key("right", "DESK")
    game.choose("Search the hiring hall", "CANDIDATES")
    game.choose("Inez Shaw", "CANDIDATE")
    game.choose("Review retainer", "CONFIRM")
    game.choose("Sign", "NEWS")
    game.witness("inez-hired", (1, 2))
    assert game.agent(0, "hired")
    game.choose("Choose an appointment", "OFFICER")
    game.choose("Choose a working post", "WATCH")
    game.choose("Nine Bells", "CONFIRM")
    game.choose("Sign", "NEWS")
    game.witness("inez-posted", (1, 3))
    assert game.lease(E["HOME_PIT"], "officer") == 1

    game.pit_books()
    game.choose("Hands, rigs and coal", "CREWS")
    game.choose("[i] Field payroll", "MANUAL")
    game.witness("payroll-inspected", (1, 3))
    game.key("b", "CREWS")
    game.choose("Hire a hand", "CONFIRM")
    game.witness("hand-quoted", (1, 3))
    assert len(game.audio) == before_bell, game.audio
    signed = game.p.frame_count
    game.choose("Sign")
    game.witness("hand-signed", (2, 0))
    game.advance(100)
    assert game.clock() == (2, 0)
    result = dict(game.bell(before_bell), signed_at_frame=signed)
    assert result["onset_frame"] > signed, result
    return result


def field_and_away(game):
    game.pit_books()
    game.choose("Hands, rigs and coal", "CREWS")
    game.choose("Fuel locker", "SUPPLY")
    before = len(game.audio)
    game.choose("Buy coal x4", "CONFIRM")
    game.choose("Sign", "NEWS")
    game.witness("coal-signed", (2, 1))
    field_timer = game.r("field_timer")
    assert field_timer == 43

    game.pit_books()
    game.choose("Take command", "field")
    game.wait(lambda: game.r("field_timer") > field_timer and game.r("field_timer") < 63, 300)
    initial = game.r("field_timer")
    game.witness("field-first-live-ticks", (2, 1), y=game.field_y())
    game.wait(lambda: game.r("field_timer") == 63, 1000)
    game.witness("field-before-bell", (2, 1), y=game.field_y())
    assert not game.audio[before:]
    assert game.faces["field-before-bell"].tobytes() == game.faces["field-first-live-ticks"].tobytes()
    game.wait(lambda: game.clock() == (3, 1), 80)
    bell_frame = game.p.frame_count
    assert game.r("field_timer") == 0
    game.advance(28)
    game.witness("field-after-bell", (3, 1), y=game.field_y())
    live_bell = game.bell(before)
    assert live_bell["onset_frame"] >= bell_frame

    game.key("b", "MINE")
    game.desk()
    game.nav("SHIFT")
    before = len(game.audio)
    saved_timer = game.r("field_timer")
    game.act("WAIT", 3)
    game.witness("three-away-shifts", (6, 1))
    game.advance(60)
    away_bell = game.bell(before)
    assert game.r("field_timer") == saved_timer

    game.key("start", "GUIDE")
    game.pick("OP_SAVE", target="FILE")
    game.witness("fraction-saved", (6, 1))
    game.key("b", "GUIDE")
    game.key("b", "SHIFT")
    game.act("WAIT", 1)
    game.advance(60)
    game.witness("before-restore", (7, 1))
    before = len(game.audio)
    game.key("start", "GUIDE")
    game.nav("RESTORE")
    game.pick("OP_LOAD")
    game.witness("fraction-restored", (6, 1))
    game.advance(60)
    assert not game.audio[before:]

    before = game.r("turn")
    game.travel(E["CITY"])
    arrived = game.r("turn")
    assert arrived > before
    game.desk()
    game.witness("travel-retained-quarter", (arrived, 1))
    return dict(first_visible_field_tick=initial, tick_64_frame=bell_frame, live_bell=live_bell,
                away_bell=away_bell, away_timer=saved_timer, travel_shifts=arrived-before)


def batch(game):
    Run.resume(game, 20)
    assert game.clock() == (20, 0)
    game.district(4)
    for good, order in (("GLASS", "SELL"), ("CINDER", "BUY"), ("SALT", "BUY")):
        game.nav("GOOD", E[good])
        game.pick(E["OP_ACTION"] + E["ACT_" + order + "_GOOD"], E[good], "GOOD")
        game.key("a", "GOOD")
        assert game.u("mark") == 129
        game.key("b", "GOOD")
        game.key("b", "MARKET")
    game.nav("GOOD", E["GLASS"])
    game.choose("Refine in Glassworks", "MILL")
    game.choose("Make one", "CONFIRM")
    assert any("Time  2/4" in line for line in game.lines())
    game.witness("glass-batch-quoted", (20, 3))
    started = len(game.audio)
    held = game.r("inventory", E["GLASS"])
    game.choose("Sign", "MILL")
    assert game.r("inventory", E["GLASS"]) == held + 1
    game.witness("glass-batch-signed", (21, 1))
    game.advance(60)
    return game.bell(started)


def count_fixture(game):
    """Change only the two live clock fields for the scanout test."""
    game.cold_opening()
    game.choose("Open the pit books", "MINE")
    realm = game.s["_realm"]
    turn_address = realm + TABLE["Realm"]["turn"][0]
    quarter_address = game.hours_base + TABLE["Hours"]["quarter"][0]
    rows = []
    observed = []
    for turn in DIGIT_CASES:
        row = []
        for quarter in range(4):
            game.m[2, turn_address:turn_address + 2] = list(turn.to_bytes(2, "little"))
            game.m[2, quarter_address] = quarter
            game.key("start", "GUIDE")
            assert game.clock() == (turn, quarter)
            dial = prove(game.p.screen.image, turn, quarter)
            row.append(dial)
            observed.append(dict(clock=[turn, quarter], dial_sha256=sha256(dial.tobytes()).hexdigest()))
            game.key("b", "MINE")
        rows.append(row)
    render_strip(game.out, "isolated-numerals", rows)
    return observed


def write_json(path, content):
    path.write_text(json.dumps(content, indent=2) + "\n")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom = args.rom.resolve()
    output = args.out
    output.mkdir(parents=True, exist_ok=True)
    game = ClockRun(output / "earned-lcd", rom, audio=True)
    try:
        first_bell = earned(game)
        timing = field_and_away(game)
        render_strip(output, "earned", [[game.faces[name] for name in STEP_NAMES]])
        for name in STEP_NAMES:
            game.faces[name].save(game.out / f"{name}-dial.png")
        trace = dict(frames=game.p.frame_count, hold_frames=4, rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                     captures=game.captures, pad=game.buttons)
        write_json(game.out / "pad.json", trace)
    finally:
        game.p.stop(save=False)
    cold_replay = replay(rom, game.out)

    source = ACCEPTANCE.parent / "undertaking-first-shift/lessons/checkpoints/glass-for-white-stair.sav"
    journal = source.read_bytes()
    trade = ClockRun(output / "workshop-lcd", rom, audio=True, ram=journal)
    try:
        batch_bell = batch(trade)
        write_json(trade.out / "pad.json", dict(frames=trade.p.frame_count, hold_frames=4,
                   rom_sha256=trace["rom_sha256"], captures=trade.captures, pad=trade.buttons))
    finally:
        trade.p.stop(save=False)

    def seeded_emulator(*args, **options):
        return PyBoy(*args, ram_file=BytesIO(journal), **options)

    with patch("playback.PyBoy", seeded_emulator):
        workshop_replay = replay(rom, trade.out)

    fixture = ClockRun(output, rom)
    try:
        counts = count_fixture(fixture)
    finally:
        fixture.p.stop(save=False)
    earned_count = len(game.readings) + len(trade.readings)
    write_json(output / "report.json", dict(
        pyboy=version("pyboy"),
        sample_rate=SAMPLE_RATE,
        rom_sha256=trace["rom_sha256"],
        symbols_sha256=sha256(rom.with_suffix(".noi").read_bytes()).hexdigest(),
        native_pixels_checked=DIAL_SIZE ** 2 * (earned_count + len(counts)),
        pad_only_replay=cold_replay,
        first_bell=first_bell,
        earned=game.readings,
        field_away_travel=timing,
        workshop=dict(source=source.name, source_sha256=sha256(journal).hexdigest(),
                      batch_bell=batch_bell, lcds=trade.readings, pad_only_replay=workshop_replay),
        volatile_display_fixture=counts,
    ))
    print(f"Verified {earned_count} earned LCDs and {len(counts)} isolated clock cases.")


if __name__ == "__main__":
    main()
