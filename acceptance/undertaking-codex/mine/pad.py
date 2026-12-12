"""ONO-088. Follow the mine articles on the cartridge with ordinary pad inputs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from deep_test import CONTEXT, DISPATCH, FIELD, TECH, Deep
from playtest import ROM, digest, intro


def qualify(folder: Path):
    t = Deep(folder)
    panels, readings = {}, {}

    def panel(label):
        text = t.lens.menu_text()
        t.capture(label)
        panels[label] = text
        return text

    def field(label):
        # Deep.shot checks all eight gauges, both warnings and freight conservation.
        s = t.shot(label)
        readings[label] = {k: s.mine[k] for k in (
            "tick", "cash", "debt", "extracted", "sold", "salvage", "crane_load", "truck_load")}
        readings[label].update(cart=sum(c["load"] for c in s.carts),
                               lift=s.lift["load"], hp=s.lift["hp"], hostiles=s.hostiles())
        return s

    def accounts(label):
        assert t.pad("select") == DISPATCH
        assert t.lens.menu_text()[0] == "MINE OFFICE"
        row, = t.lens.focused_menu_rows()
        assert "ZOOM" in t.lens.read_menu(row)
        t.pad("down")
        t.pad("down")
        t.pad("a")
        assert panel(label + "-status")[0].startswith("MINE STATUS")
        t.pad("right")
        lines = panel(label + "-accounts")
        assert lines[0].startswith("ACCOUNTS")
        assert t.pad("b") == DISPATCH and t.pad("select") == FIELD
        return lines

    try:
        # The ordinary opening checks the rider's delay, quote, signed note,
        # A to fit the drum, $12 fitting charge and B back to the House.
        t.launch(note=1, seed=0x51A7)
        assert t.word(t.h + intro.BROKE) == 32
        assert t.word(t.h + intro.LEARNED) == 42
        t.enter()
        cash = field("opening").mine["cash"]
        assert cash == 40 and "DEBT $0 KEEP $24 SPEND $16" in accounts("first")

        assert t.pad("select") == DISPATCH
        t.focus("RESEARCH")
        assert t.pad("a") == TECH
        t.focus("HAULAGE")
        assert t.pad("a") == TECH
        assert "TILL 40 KEEP 24 USE 16 NEED 2" in panel("refused")
        assert t.pad("b") == DISPATCH and t.pad("select") == FIELD
        start = field("waiting").mine
        assert start["cash"] == cash and 0 < start["extracted"] < 6 and not start["sold"]

        for label, loaded in (
            ("cart", lambda s: any(c["load"] for c in s.carts)),
            ("lift", lambda s: s.lift["load"]),
            ("crane", lambda s: s.mine["crane_load"]),
            ("sale", lambda s: s.mine["sold"]),
        ):
            t.until(loaded, 75)
            assert loaded(field(label))
        assert readings["sale"]["sold"] == 6
        t.buy("HAULAGE")
        assert field("research").mine["cash"] == readings["sale"]["cash"] - 18

        t.tick(500)
        assert field("depleted").mine["sold"] == 48
        t.goto(7, 8)
        assert t.pad("a") == CONTEXT
        t.focus("INFO")
        t.pad("a")
        info = panel("spent-seam")
        assert "SEAM DEPLETED" in info and "SELL DRILL IN SITE ORDERS" in info
        if t.pad("b") != FIELD:
            assert t.pad("b") == FIELD

        # Draw the surplus, wait for real lift wear and spend the reserve
        # on the actual five recovery orders. A repair now needs pit credit.
        t.key("b", "MINE")
        t.nav("WORKS")
        t.act("WITHDRAW")
        t.enter()
        assert field("reserve").mine["cash"] == 24
        t.until(lambda s: s.lift["hp"] < 20, 390)
        assert field("damaged").lift["hp"] < 20
        for order, x, cost in (("TUNNEL", 11, 2), ("TUNNEL", 12, 2), ("LAMP", 11, 3),
                               ("RAIL", 11, 4), ("DRILL", 12, 12)):
            t.buy(order, x, 8)
            assert t.orders[-1][-1] == cost
        assert field("east").mine["cash"] == 1
        t.buy("REPAIR", 10, 4)
        short = field("arrears")
        assert short.mine["debt"] and short.hostiles()
        assert f'DEBT ${short.mine["debt"]} KEEP $24 SPEND $0' in accounts("short")
        t.retire(7, 8)
        cleared = field("salvage")
        assert cleared.mine["salvage"] == 6 and not cleared.mine["debt"]
        assert cleared.machine(12, 8) and not cleared.machine(7, 8)
        assert cleared.hostiles(), "Only the till warning should go out"
    finally:
        trace, _ = t.stop()
    return dict(rom_sha256=digest(ROM), seed="51A7", panels=panels, field=readings,
                orders=t.orders, replay=trace)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    proof = qualify(output)
    (output / "mine.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("PASS", proof["rom_sha256"])
