"""Check starter service across editions and the early Hours cavern by pad."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "mine/campaign"), str(root / "mine/tools/replay")]
from deep_test import Deep
from playtest import HOURS, TRIAL, ROM, Run, digest, intro


def replay(out):
    run = Deep(out) if HOURS else Run(out, rules=15 if TRIAL else None)
    try:
        run.launch(seed=0x51A7)
        run.act("WAIT", 1)
        starter = (run.house(intro.SALES), run.state(intro.SOLD), run.state(intro.SALES_GROSS))
        assert starter == (1, 3, 15), starter
        report = dict(rom_sha256=digest(ROM), seed="51A7",
                      first_sale=dict(count=starter[0], ore=starter[1], gross=starter[2]))
        if not HOURS:
            return report

        for _ in range(3):
            run.act("WAIT", 1)
        run.nav("WORKS")
        run.act("DEPOSIT")
        run.act("DEPOSIT")
        run.enter()
        run.sink(24)
        assert run.depth() == 24
        assert [order[-1] for order in run.orders] == [8, 9, 10, 11]
        report["sink_orders"] = run.orders
        terrain = run.s["_world_terrain_cells"]
        assert run.m[terrain + 24 * 20 + 14] == 0x80
        assert run.m[terrain + 23 * 20 + 14] == 0xc0
        run.goto(14, 24)
        run.zoom()
        run.capture("cavern")
        run.zoom()
        denials = {}
        for x, y, label, text in (
            (9, 24, "water", "NEEDS DRAINAGE"),
            (11, 20, "hard-rock", "HARD ROCK"),
        ):
            run.goto(x, y)
            run.pad("a")
            lines = run.lens.menu_text()
            assert text in lines, lines
            before = run.state(intro.ORDERS)
            run.pad("a")
            assert run.state(intro.ORDERS) == before
            assert run.m[terrain + y * 20 + x] == 0
            run.capture(label)
            run.pad("b")
            denials[label] = dict(x=x, y=y, panel=lines)
        report.update(depth=run.depth(), denials=denials, buttons=run.buttons)
        return report
    finally:
        run.p.stop(save=False)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    print(json.dumps(replay(output), indent=2))
