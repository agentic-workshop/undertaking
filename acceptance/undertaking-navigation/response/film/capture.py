#!/usr/bin/env python3
"""Capture the native Undertaking gallery encounter at the 3× mine scale."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

sys.dont_write_bytecode = True
spec = spec_from_file_location(
    "encounter_replay", Path(__file__).resolve().parents[1] / "integration/replay.py"
)
replay = module_from_spec(spec)
spec.loader.exec_module(replay)

LCD_SIZE = (160, 144)
DISPLAY_SIZE = (480, 432)
LCD_CLOCK = 4_194_304
CYCLES_PER_FRAME = 70_224
RANK = 5
QUIET_FRAMES = 85
TAIL_FRAMES = 12
FRAME_LIMIT = 1_440


def capture(game):
    game.enter()
    game.goto(*replay.SCENE)
    game.zoom()
    game.stage(False, False)
    game.tick_one()
    game.advance(1)

    view = game.lens.view()
    assert view["scale"] == 3 and view["hud"] == 128
    origin = game.p.frame_count
    changes, events, impacts = [], {}, []
    speech_frames = Counter()
    speech_end = None
    previous_foe_hp = 0

    for offset in range(FRAME_LIMIT):
        if offset == QUIET_FRAMES:
            game.beast(0, replay.ATTACK)
        if offset:
            game.advance(1)
        assert game.p.frame_count == origin + offset
        assert not game.house(replay.intro.PAGE) and not game.m[game.ui + 5]

        image = game.p.screen.image.convert("RGB")
        assert image.size == LCD_SIZE
        rgb = image.tobytes()
        if not changes or changes[-1][1] != rgb:
            changes.append((offset, rgb))

        state = game.sample()
        phase, foe_hp = state["phase"], state["foe_hp"]
        speech = state["speech"]
        marker = dict(frame=offset, game_frame=state["frame"], tick=state["tick"],
                      drill_hp=state["drill_hp"], foe_hp=foe_hp)
        for name, condition in (
            ("steps_away", phase == replay.READY),
            ("sidearm_flash", phase == replay.FLASH),
            ("drill_impact", state["drill_hp"] < 12),
            ("creature_falls", state["foe_phase"] == replay.DESTROYED),
            ("hand_returns", phase == replay.RETURN),
            ("drill_resumes", "hand_returns" in events and phase == replay.WORK
             and state["drill_phase"] == replay.RUNNING),
        ):
            if condition:
                events.setdefault(name, marker)
        if foe_hp < previous_foe_hp:
            assert state["response_hits"] == 1 and foe_hp == previous_foe_hp - 1
            impacts.append(marker)
        previous_foe_hp = foe_hp
        if speech and game.bubble_objects(game.objects_on_lcd()[0]):
            group = speech["group"]
            speech_frames[group] += 1
            events.setdefault(f"speech_{group}", dict(marker, words=speech["words"]))
        if speech_end is None and "speech_after_fight" in events:
            if not speech or speech["group"] != "after_fight":
                speech_end = offset
        if speech_end is not None and offset - speech_end >= TAIL_FRAMES:
            break
    else:
        raise AssertionError("The crew did not finish its recovery line within the clip budget")

    steps, flash, damage, falls, returns, resumes = (
        events[name]["frame"] for name in (
            "steps_away", "sidearm_flash", "drill_impact", "creature_falls", "hand_returns", "drill_resumes"
        )
    )
    assert events["speech_routine_cut"]["frame"] < QUIET_FRAMES < steps < flash < damage < falls < returns < resumes
    assert len(impacts) == replay.ATTACK[3] and impacts[0]["frame"] == flash and impacts[-1]["frame"] == falls
    assert resumes < events["speech_after_fight"]["frame"] < speech_end
    assert speech_frames["routine_cut"] >= 48 and speech_frames["after_fight"] >= 72
    end_view = game.lens.view()
    for key in ("scale", "x", "y", "reticle", "hud", "panel", "fallback_reason"):
        assert view[key] == end_view[key], (key, view, end_view)
    assert not end_view["fallback_reason"]
    return changes, offset + 1, dict(view=view, events=events, creature_impacts=impacts,
                                     visible_speech_frames=dict(speech_frames),
                                     first_game_frame=origin, last_game_frame=origin + offset,
                                     contact_staged_at_frame=QUIET_FRAMES)


def encode(changes, frame_count):
    native = [Image.frombytes("RGB", LCD_SIZE, rgb) for _, rgb in changes]
    colors = set()
    for image in native:
        counts = image.getcolors(256)
        assert counts is not None, "The LCD frame exceeds the exact GIF palette"
        colors.update(color for _, color in counts)
    assert len(colors) <= 256, "The clip exceeds the exact GIF palette"
    palette = bytes(value for color in sorted(colors) for value in color)
    reference = Image.new("P", (1, 1))
    reference.putpalette(palette)
    frames = [image.quantize(palette=reference, dither=Image.Dither.NONE)
              .resize(DISPLAY_SIZE, Image.Resampling.NEAREST) for image in native]

    # GIF timestamps use centiseconds. Two centiseconds keeps short changes
    # above common viewer delay clamps. Each longer hold returns to LCD time.
    durations, elapsed_cs, max_error = [], 0, 0
    for endpoint in [offset for offset, _ in changes[1:]] + [frame_count]:
        ideal_cs = endpoint * CYCLES_PER_FRAME * 100
        rounded_cs = (ideal_cs + LCD_CLOCK // 2) // LCD_CLOCK
        next_cs = max(rounded_cs, elapsed_cs + 2)
        durations.append((next_cs - elapsed_cs) * 10)
        max_error = max(max_error, abs(next_cs * LCD_CLOCK - ideal_cs))
        elapsed_cs = next_cs
    assert max_error <= CYCLES_PER_FRAME * 100, "GIF timing drift exceeds one LCD frame"

    buffer = BytesIO()
    frames[0].save(buffer, format="GIF", save_all=True, append_images=frames[1:],
                   palette=palette, duration=durations, disposal=1, loop=0, optimize=False)
    buffer.seek(0)
    with Image.open(buffer) as check:
        assert check.size == DISPLAY_SIZE and check.n_frames == len(native) and check.info["loop"] == 0
        for index, source in enumerate(native):
            check.seek(index)
            assert check.info["duration"] == durations[index]
            expected = source.resize(DISPLAY_SIZE, Image.Resampling.NEAREST)
            assert check.convert("RGB").tobytes() == expected.tobytes(), index
    timing = dict(native_frames=frame_count, gif_frames=len(frames), exact_rgb_colors=len(colors),
                  lcd_rate_hz=LCD_CLOCK / CYCLES_PER_FRAME,
                  native_duration_ms=frame_count * CYCLES_PER_FRAME * 1000 / LCD_CLOCK,
                  gif_duration_ms=sum(durations), max_transition_error_ms=max_error * 10 / LCD_CLOCK)
    return buffer.getvalue(), timing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not rom.is_file() or not symbols.is_file():
        parser.error("--rom requires a linked Undertaking ROM and its adjacent .noi symbols")

    with TemporaryDirectory(prefix="undertaking-film-") as temp:
        folder = Path(temp)
        journal, turn, _ = replay.make_journal(rom, folder, False)
        game = replay.Encounter(folder / "gallery", rom, ram=journal)
        try:
            game.resume(turn)
            crew = game.configure((replay.DRILL,), RANK)
            changes, frame_count, evidence = capture(game)
        finally:
            game.p.stop(save=False)
    gif, timing = encode(changes, frame_count)
    report = dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(), symbols_sha256=sha256(symbols.read_bytes()).hexdigest(),
                  fixture_journal_sha256=sha256(journal).hexdigest(), gif_sha256=sha256(gif).hexdigest(),
                  native_size=LCD_SIZE, gif_size=DISPLAY_SIZE, rank=RANK, crew=crew,
                  pyboy=version("pyboy"), pillow=version("pillow"), timing=timing, **evidence)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "encounter.gif").write_bytes(gif)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{args.out / 'encounter.gif'} ({DISPLAY_SIZE[0]}×{DISPLAY_SIZE[1]}, {timing['gif_duration_ms'] / 1000:.2f} s)")


if __name__ == "__main__":
    main()
