"""Capture and check v7 geology on the linked cartridge in PyBoy."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay"),
                str(ROOT / "acceptance/undertaking-hours/crowding")]
from deep_test import Deep, Lens
import deep_test
from native import BYTE_FIELDS, MACHINE_FIELDS, WORD_FIELDS
from playtest import E, Run, intro
from replay import LCD, depiction

FIXTURE = {
    "coal": (8, 13, 106, 2),
    "hard-rock": (11, 20, 104, 4),
    "cavern": (14, 23, 105, 1),
    "water": (9, 24, 107, 4),
    "copper": (14, 25, 110, 5),
    "foxfire": (14, 53, 113, 6),
}
CYCLES = {
    "water": (0, 0, 1, 1, 2, 2, 1, 1),
    "copper": (0, 1, 2, 0, 0, 0, 0, 0),
    "foxfire": (0, 0, 0, 0, 0, 1, 2, 0),
}


class Probe(Deep):
    def __init__(self, out, rom):
        deep_test.ROM = rom
        Run.__init__(self, out, rom=rom)
        self.lens = Lens(self)
        self.orders = []
        self.mine_views = {}

    def capture(self, _name):
        pass


def sample(game, site):
    game.wait(game.settled_mine, 180)
    view = game.lens.view()
    assert not view["fallback_reason"] and view["hud"] == 128
    cell = LCD(game, view).cell(site)
    return view, cell


def examine(game, name, scale):
    x, y, tile, palette = FIXTURE[name]
    site = (x, y)
    view, cell = sample(game, site)
    assert view["scale"] == scale
    assert tuple(view["reticle"]) != site
    assert cell["tiles"] and all(attr & 7 == palette for _, attr, _ in cell["tiles"])
    if scale == 1:
        assert cell["tiles"][0][0] == tile
    else:
        assert len(cell["tiles"]) == 9
        assert len(set(depiction(cell))) >= 6
    states, records = {}, {}
    observed = CYCLES.get(name, (0,) * 8)
    for _ in range(20):
        view, cell = sample(game, site)
        phase = view["tick"] & 7
        frame = observed[phase]
        art = depiction(cell)
        assert states.setdefault(frame, art) == art, (name, scale, phase)
        if frame not in records:
            image_name = f"{name}-{scale}x-{frame}.png"
            game.p.screen.image.save(game.out / image_name)
            records[frame] = dict(tick=view["tick"], frame=game.p.frame_count,
                                  box=cell["box"], image=image_name,
                                  tiles=[(attr, ink.hex()) for attr, ink in art])
        if len(states) == len(set(observed)):
            break
        game.tick(view["tick"] + 1)
    assert set(states) == set(observed), (name, scale, records)
    for frame in states:
        if frame:
            assert sum(a != b for a, b in zip(states[0], states[frame])) == 1, (name, scale, frame)
    return records, states


def exhaust(game):
    """Use one last unit of stock to exercise the live drill and row revision."""
    x, y, tile, _ = FIXTURE["foxfire"]
    game.m[game.sim + 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("tech")] |= 1
    for pad in (11, 12, 13):
        game.buy("TUNNEL", pad, y - 1)
        game.buy("LAMP", pad, y - 1)
        game.buy("RAIL", pad, y - 1)
    game.buy("HEAVY DRILL", x, y - 1)
    terrain = game.s["_world_terrain_cells"] + y * 20 + x
    assert game.m[terrain] > 1
    game.m[terrain] = 1
    index = len(game.lens.snapshot().machines) - 1

    assert game.pad("select") == 9
    game.focus("CREW REGISTER")
    game.key("a", "CREWS")
    game.tab(1)
    crew = E["HOME_PIT"] << 6
    game.act("CREW", crew | 26)
    game.act("CREW", crew | index)
    game.back("field")
    game.pad("b")
    assert game.m[terrain] == 1

    # The boiler is already built. Prime its timer to make the final cut
    # independent of the fuel balance left by the preceding captures.
    timer = game.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS) + MACHINE_FIELDS.index("timer")
    game.m[timer] = 64
    before = game.state(intro.EXTRACTED)
    game.until(lambda state: game.m[terrain] == 0, 40)
    assert game.state(intro.EXTRACTED) > before

    game.goto(x - 1, y)
    results = {}
    for scale in (1, 3):
        if scale == 3:
            game.zoom()
        states = []
        for _ in range(9):
            view, cell = sample(game, (x, y))
            assert view["scale"] == scale and (scale == 3 or cell["tiles"][0][0] != tile)
            states.append(depiction(cell))
            game.tick(view["tick"] + 1)
        assert all(state == states[0] for state in states[1:])
        image = f"depleted-{scale}x.png"
        game.p.screen.image.save(game.out / image)
        results[scale] = dict(image=image, tick=view["tick"], stock=game.m[terrain],
                              tiles=[(attr, ink.hex()) for attr, ink in states[0]])
    return dict(final_stock_fixture=1, boiler_timer_fixture=64, extraction_patent_fixture=True,
                extracted_before=before, extracted_after=game.state(intro.EXTRACTED),
                views=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    game = Probe(args.out, args.rom)
    try:
        game.launch(seed=0x51A7)
        game.enter()
        # A funded renderer fixture; changes to the shaft itself use the pad.
        game.m[game.sim:game.sim + 2] = list((800).to_bytes(2, "little"))
        game.sink(52)
        assert game.depth() == 52
        captures = {}
        sink_orders = game.orders[:]
        for name, (x, y, _, _) in FIXTURE.items():
            print("Inspecting", name, flush=True)
            game.goto(x - 1, y)
            small, _ = examine(game, name, 1)
            game.zoom()
            large, frames = examine(game, name, 3)
            if name == "foxfire":
                game.goto(4, y)
                game.goto(x + 1, y)
                view, cell = sample(game, (x, y))
                assert depiction(cell) == frames[CYCLES[name][view["tick"] & 7]]
            game.zoom()
            captures[name] = dict(overview=small, detail=large)
        depleted = exhaust(game)
        report = dict(edition="House of Hours v7", seed="51A7",
                      rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),
                      symbols_sha256=sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
                      funded_fixture=800, sink_orders=sink_orders, other_orders=game.orders[len(sink_orders):],
                      book_orders=game.events, pad=game.buttons, captures=captures, depleted=depleted)
        (args.out / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
        print("Both lenses showed all six terrain types and all nine animation frames.")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
