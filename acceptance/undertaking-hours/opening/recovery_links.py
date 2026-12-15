#!/usr/bin/env python3
"""Follow the coal refusal and live rig diagnosis using the visible pad routes."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path

from replay import deep_test, digest, observe, RIG, ROM, Run


class LinkRun(deep_test.Deep):
    def __init__(self, output, rom):
        Run.__init__(self, output, rom=rom)
        self.lens = deep_test.Lens(self)


def select_line(game, label, target, guided=False):
    """Find a visible selectable caption, follow it with the pad."""
    def captions():
        lines = game.lines()
        return [lines[game.u("row", i)] for i in range(game.u("choices"))]

    for _ in range(36):
        matches = [i for i, caption in enumerate(captions()) if caption.startswith(label)]
        if matches:
            assert len(matches) == 1, (label, game.dump())
            break
        bookmark = selection(game)
        game.key("down", game.page)
        assert selection(game) != bookmark, (label, game.dump())
    else:
        raise AssertionError((label, game.dump()))
    row = matches[0]
    while game.u("cursor") != row:
        game.key("up" if game.u("cursor") > row else "down", game.page)
    bookmark = selection(game)
    if guided:
        game.buttons.append((game.p.frame_count, "a"))
        game.p.button("a", delay=4)
        game.advance(48)
        assert game.page == target, game.dump()
    else:
        game.key("a", target)
    return bookmark


def selection(game):
    return tuple(game.u(field) for field in ("page", "ref", "tab", "leaf", "cursor"))


def require_text(game, *values):
    for value in values:
        assert any(value in line for line in game.lines()), (value, game.dump())


def begin(game, source):
    route = json.loads(source.read_text())
    boundary = route["checkpoints"]["cold-bunker"]
    for frame, key in route["buttons"]:
        if frame >= boundary:
            break
        game.advance(frame - game.p.frame_count)
        game.buttons.append((frame, key))
        game.p.button(key, delay=route["hold_frames"])
    game.advance(boundary - game.p.frame_count)
    game.check("SUPPLY")


def follow(game, lens, capture):
    def values():
        state = observe(game, lens)
        return tuple(state[field] for field in
                     ("shift", "quarter", "field_tick", "house_cash", "pit_cash", "coal", "sold"))

    before = values()
    assert before == (9, 0, 656, 0, 156, 0, 36)
    select_line(game, "Buy coal x4", "CONFIRM")
    require_text(game, "House pays $12", "House cash is too low.", "Find work   $6 a shift")
    capture("quote-find-work")
    select_line(game, "Find work   $6 a shift", "SHIFT", guided=True)
    if game.u("quiet"):
        require_text(game, "The shift bell")
        game.key("a", "SHIFT")
    require_text(game, "Work a gang   +$6")
    assert values() == before
    capture("paid-work")
    select_line(game, "Work a gang", "SHIFT")
    assert values() == (10, 0, 656, 6, 154, 0, 36)
    game.key("a", "SHIFT")
    assert values() == (11, 0, 656, 12, 154, 0, 36)
    capture("coal-funds-earned")

    game.key("b", "SUPPLY")
    assert game.lines()[game.u("row", game.u("cursor"))].startswith("Buy coal x4")
    capture("back-to-bunker")
    select_line(game, "Buy coal x4", "CONFIRM")
    require_text(game, "House cash $12", "House pays $12")
    assert values() == (11, 0, 656, 12, 154, 0, 36)
    select_line(game, "Sign", "NEWS")
    require_text(game, "Coal delivered 4", "Paid by the House $12")
    assert values() == (11, 1, 656, 0, 154, 4, 36)
    capture("coal-paid-from-jobs")
    for target in ("SUPPLY", "CREWS", "MINE"):
        game.key("b", target)

    require_text(game, "Rig wrecked")
    capture("mine-live-warning")
    select_line(game, "Mine sheet", "SHEET")
    require_text(game, "Condition Rig wrecked", "Ore below 29  at 7,8", "Take command to repair")
    assert observe(game, lens)["ore_beneath_rig"] == 29
    capture("state-diagnosis")
    for caption, article, phrase, picture in (
        ("[i] Condition", "Repair", "Take command.", "condition-help"),
        ("[i] Ore below", "Ore reserve", "Ore below includes rock", "ore-below-help"),
    ):
        old = select_line(game, caption, "MANUAL")
        require_text(game, article, phrase)
        capture(picture)
        game.key("b", "SHEET")
        assert selection(game) == old and values() == (11, 1, 656, 0, 154, 4, 36)

    select_line(game, "Take command to repair", "field")
    game.wait(game.settled_mine, 180)
    view = lens.snapshot().ui
    assert (view["x"], view["y"]) == RIG
    capture("direct-command")
    game.pad("a")
    assert any("REPAIR" in line and "$8" in line for line in lens.menu_text())
    capture("command-rig-repair")
    game.pad("a")
    game.pad("a")
    restored = observe(game, lens)
    assert restored["rig_hp"] > 0 and restored["orders_paid"] == 72
    game.tick(restored["field_tick"] + 74)
    renewed = observe(game, lens)
    assert renewed["steam"] and renewed["ore_beneath_rig"] < restored["ore_beneath_rig"]
    capture("command-ore-working")


def replay(rom, source, output):
    deep_test.ROM = rom
    game = LinkRun(output, rom)
    lens = game.lens
    checkpoints = {}
    report = dict(edition="The House of Hours", rom_sha256=digest(rom),
                  symbols_sha256=digest(rom.with_suffix(".noi")), pad_sha256=digest(source),
                  emulator=f'PyBoy {version("pyboy")}', checkpoints=checkpoints, buttons=game.buttons,
                  verdict="fail")

    def capture(name):
        game.capture(name)
        checkpoints[name] = dict(observe(game, lens), selection=selection(game),
                                 reticle=list(game.m[game.ui:game.ui + 2]),
                                 frame=game.p.frame_count,
                                 screenshot_sha256=game.captures[name]["sha256"])

    try:
        begin(game, source)
        follow(game, lens, capture)
        report["verdict"] = "pass"
    except AssertionError:
        report["failure"] = dict(game.dump(), ready=game.u("ready"),
                                 invalid=game.u("invalid"), depth=game.u("depth"))
        game.p.screen.image.save(output / "failure.png")
        raise
    finally:
        (output / "recovery-links.json").write_text(json.dumps(report, indent=2) + "\n")
        game.p.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--pad", type=Path, default=Path(__file__).with_name("pad.json"))
    args = parser.parse_args()
    replay(args.rom.resolve(), args.pad, args.output)
    print("Direct recovery links passed")


if __name__ == "__main__":
    main()
