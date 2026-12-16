#!/usr/bin/env python3
"""Replay posted hands in the live mine with pad input and native LCD captures."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "acceptance/undertaking-shift-clock/playtest/first-shift"))
from driver import Game

LINE_SOURCE = ROOT / "mine/campaign/menu/voices-lines.mjs"
CHECKPOINTS = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"


def voice_lines():
    source = LINE_SOURCE.read_text()
    groups = json.loads(source.split("export default ", 1)[1].strip().removesuffix(";"))
    return [(key, line) for key, group in groups.items() for line in group["short"]]


def caption(game):
    first, count, graphic, _ = game.m[1, 0xdca0:0xdca4]
    if "_speech_shown" in game.s:
        first, count = count, first
    return first, count, graphic


def phrase_hash(game, first, count):
    slot = 0xfe00 + first * 4
    x, y = game.m[slot + 1] - 8, game.m[slot] - 16
    width = (count - 1) * 8
    image = game.p.screen.image.convert("RGB").crop((x + 1, y + 1, x + width - 1, y + 6))
    return sha256(image.tobytes()).hexdigest()


def round_trip(game, answer, tick):
    first, count, _ = caption(game)
    original_ink = phrase_hash(game, first, count)
    game.key("select", "DESK")
    assert game.lens.snapshot().mine["tick"] == tick
    game.advance(70)
    game.p.button("b", delay=4)
    game.wait(game.settled_mine, 240)
    assert game.lens.snapshot().mine["tick"] == tick
    assert game.m[1, 0xdc70:0xdc74] == answer
    game.advance(2)
    first, count, graphic = caption(game)
    assert count and graphic == answer[0] and game.m[0xfe00 + first * 4]
    assert phrase_hash(game, first, count) == original_ink
    return dict(tick=tick, answer=answer, objects=count, phrase_sha256=original_ink)


def replay(rom, output, scale, pair, check_return):
    checkpoint = CHECKPOINTS / ("four-ore-sold.sav" if pair else "a-spare-hand.sav")
    lines = voice_lines()
    game = Game(output, rom, checkpoint.read_bytes())
    try:
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        game.enter()
        if scale == 3:
            game.goto(10 if pair else 7, 8)
            game.p.button("a", delay=4)
            game.p.button("b", delay=4)
            game.wait(lambda: game.settled_mine() and game.lens.view()["scale"] == 3, 240)
        events = []
        returned = None
        seen = set()
        for _ in range(940 if pair else 580):
            game.advance(1)
            if not game.settled_mine():
                continue
            line, x, y, machine = game.m[1, 0xdc70:0xdc74]
            _, count, graphic = caption(game)
            if not line or line in seen or not count or graphic != line:
                continue
            game.advance(2)
            if [line, x, y, machine] != game.m[1, 0xdc70:0xdc74]:
                continue
            slot, count, graphic = caption(game)
            if not count or graphic != line or not game.m[0xfe00 + slot * 4]:
                continue
            group, text = lines[line - 1]
            seen.add(line)
            name = f"{line:02d}-{group}"
            game.capture(name)
            state = game.lens.snapshot().mine
            events.append(dict(line=line, station=[x, y], machine=machine, text=text,
                               group=group, frame=game.p.frame_count, tick=state["tick"],
                               ore_sold=state["sold"], lcd=name + ".png",
                               objects=count, first_oam=slot))
            if check_return and returned is None:
                returned = round_trip(game, [line, x, y, machine], state["tick"])
        if pair:
            assert len({event["machine"] for event in events}) == 2, events
        else:
            assert sum(event["group"] == "routine_cut" for event in events) >= 2, events
            assert all(event["station"] == [7, 8] for event in events), events
            assert any(event["group"] == "sale" and event["ore_sold"] > events[0]["ore_sold"]
                       for event in events), events
        report = dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                      checkpoint=str(checkpoint.relative_to(ROOT)), scale=scale, events=events)
        if check_return:
            assert returned is not None
            report["round_trip"] = returned
        (output / "calm-shift.json").write_text(json.dumps(report, indent=2) + "\n")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", type=int, choices=(1, 3), default=1)
    parser.add_argument("--pair", action="store_true")
    parser.add_argument("--round-trip", action="store_true")
    args = parser.parse_args()
    replay(args.rom.resolve(), args.output.resolve(), args.scale, args.pair, args.round_trip)
