"""Play the two extra drills, maximum opening spend and nearest armour route."""
import json
from importlib.metadata import version
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

mine = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(mine / "campaign"))
from deep_test import Deep
from mishap_test import accounts
from native import CONTEXT, CONFIRM_REPAIR, FIELD
from playtest import ROM, digest, intro


def enter_pit(t):
    # Avoid the usual post-transition idle frames. This is a race against
    # the first $2 coal charge. The deed returns to the lift on every visit.
    assert t.house(intro.PAGE) == intro.DEED
    t.p.button("b", delay=4)
    t.advance(5)
    t.wait(t.settled_mine, 180)
    assert not t.state(intro.CLOCK) and t.m[t.ui:t.ui+2] == [10, 4]


def rush(t, x):
    # Both axes can move on a single press. Release on each sampled edge.
    for i in range(4):
        keys = ["down"]
        if i < abs(x - 10):
            keys.append("right" if x > 10 else "left")
        for key in keys:
            t.p.button_press(key)
        t.wait(lambda: t.m[t.s["_mine_pad_sample"]] & 8, 12)
        for key in keys:
            t.p.button_release(key)
        t.wait(lambda: not t.m[t.s["_mine_pad_sample"]], 12)
    assert t.m[t.ui:t.ui+2] == [x, 8] and not t.state(intro.CLOCK)


def try_case(t, label, seed, orders, spent, ore):
    t.key("a", "ORIGIN")
    t.pick_seed(seed)
    for i, (order, x) in enumerate(orders):
        if i:
            t.tap("b", intro.DEED)
        enter_pit(t)
        if x is None:
            t.buy(order)
        else:
            rush(t, x)
            t.buy(order, x, 8)
    assert t.state(intro.ORDERS) == spent and not t.state(intro.CLOCK)
    initial = accounts(t)
    t.wait(lambda: t.house(intro.PAGE) == intro.EARLY and t.m[t.v+intro.READY], 900)
    t.advance(4)
    broke = accounts(t)
    assert broke["tick"] == 32 and not broke["hp"] and not broke["loan"]
    assert broke["extracted"] == ore and broke["cash"] == 42-spent
    assert broke["drum"] == 42+(20-spent)//2 and not t.r("ready")
    assert not any(broke[k] for k in ("sold", "debt", "power", "wages", "crew"))
    t.capture("accident")
    result = dict(case=label, seed=f"{seed:04X}", opening_orders=t.orders.copy(),
                  pre_coal=initial, wreck=broke)
    if label != "armour":
        return result

    # Haulage was paid before the quote. Shop for a second advance after
    # the largest advance, with a broken lift and no fitting order yet.
    t.tap("a", intro.TOWN)
    t.tap("up", intro.TOWN)
    t.tap("left" if t.house(intro.WARD) & 1 else "right", intro.TOWN)
    t.tap("a", intro.CLUB)
    t.tap("a", intro.OFFER)
    t.tap("a", intro.SIGNED)
    t.tap("a", duration=70)
    signed = accounts(t)
    assert signed["loan"] == 3 and signed["cash"] == 69 and not signed["drum"]
    t.tap("b", intro.BOOK)
    t.tap("a", intro.TOWN)
    t.tap("up", intro.TOWN)
    t.tap("a", intro.VISIT)
    assert accounts(t) == signed
    t.tap("b", intro.TOWN)
    t.tap("b", intro.TOWN)
    t.tap("a", intro.STATION)
    t.tap("a", duration=70)
    assert accounts(t) == signed
    t.buy("ARMOUR")
    assert t.pad("a") == CONTEXT
    t.focus("ARMOUR LIFT")
    before = accounts(t)
    assert t.pad("a") == CONTEXT and accounts(t) == before
    denied = t.lens.menu_text()
    assert denied[-1] == "TILL 41 KEEP 24 USE 17 NEED 5" and not t.r("ready")
    t.capture("upgrade-refused")
    assert t.pad("b") == FIELD
    t.buy("SINK", 10, 8)
    t.buy("SINK", 10, 12)
    low = accounts(t)
    t.advance(720)
    assert accounts(t) == low and low["tick"] == 32 and low["cash"] == 24
    t.goto(10, 4)
    assert t.pad("a") == CONTEXT and t.pad("a") == CONFIRM_REPAIR
    assert t.pad("a") == FIELD
    fixed = accounts(t)
    assert t.r("ready") and fixed["hp"] == 20 and fixed["loan"] == 3
    assert fixed["cash"] == 12 and fixed["orders"] == low["orders"]+12 and not fixed["debt"]
    t.capture("fitted")
    return dict(result, signed=signed, second_advance=False, refused_lcd=denied,
                refusal_png_sha256=digest(t.out / "upgrade-refused.png"),
                prefit=low, idle_frames=720, fitted=fixed)


if __name__ == "__main__":
    assert __debug__
    assert digest(ROM) == "d000a433e855309543f4794b0932a8418dd8e552b3f644b780d98fab88e34423"
    assert digest(ROM.with_suffix(".noi")) == "b50544a36306e4f71dc652c48e995807eb79b782500ed85532f9074ff48cd300"
    cases = [
        ("rail", 7, [("DRILL", 8)], 12, 4),
        ("west", 2, [("RAIL", 7), ("TUNNEL", 6), ("DRILL", 6)], 19, 4),
        ("limit", 7, [("HAULAGE", None), ("TUNNEL", 11)], 20, 2),
        ("armour", 7, [("HAULAGE", None)], 18, 2),
    ]
    results = []
    with TemporaryDirectory() as tmp:
        for case in cases:
            t = Deep(Path(sys.argv[2] if len(sys.argv)>2 else tmp) / case[0])
            try:
                results.append(try_case(t, *case))
            finally:
                t.stop()
    print(json.dumps(dict(cartridge=digest(ROM), symbols=digest(ROM.with_suffix(".noi")),
                          pyboy=version("pyboy"), cases=results), indent=2))
