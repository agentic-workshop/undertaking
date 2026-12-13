"""PyBoy half of replay.py. Observe the live ledger and record controller edges."""
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "acceptance/undertaking-reach/balance"),
                str(ROOT / "acceptance/undertaking-exchange/counter")]
from playtest import E, Run, digest
from orders import hold, overshoot, purchase, surplus, traded
from sales import state


class Reader(Run):
    def capture(self, name):
        # The pier's lights change every eight screen polls. Read in the
        # middle of a phase. Both emulators replay these same idle frames.
        if self.page in ("GOOD", "MARKET"):
            self.wait(lambda: 4 <= self.u("frame") % 8 <= 6, 18)
        super().capture(name)


def controls(t):
    before = state(t)
    t.nav("GOOD", 0)
    t.key("left", "GOOD")
    assert t.u("mark") == 8 and t.u("code") == E["ACT_BUY_GOOD"]
    t.capture("buy-all")
    t.back("GOOD")
    assert not t.u("mark") and t.u("cursor") == 0 and state(t) == before
    t.capture("cancelled")
    t.key("down", "GOOD")
    for key, qty in (("right", 1), ("up", 11), ("right", 12), ("left", 11), ("down", 1)):
        t.key(key, "GOOD")
        assert t.u("mark") == qty and t.u("code") == E["ACT_SELL_GOOD"]
        assert not t.u("choices") and state(t) == before
        t.capture(f"sell-{key}-{qty}")
    t.key("a", "GOOD")
    sold = traded(before, 0, False, 1)
    assert t.u("mark") == 129 and state(t) == sold
    t.capture("receipt")
    for key in ("a", "a", "start", "select", "a"):
        t.key(key, "GOOD")
        assert t.u("mark") == 129 and not t.u("choices") and state(t) == sold
    t.capture("still-signed")
    t.back("GOOD")
    assert not t.u("mark") and t.u("cursor") == 1
    t.key("up", "GOOD")
    t.key("a", "GOOD")
    assert not t.u("mark") and state(t) == traded(sold, 0, True, 1)
    t.capture("buy-one")


def record(build, deed, out, scratch):
    rom = build / "undertaking.gbc"
    original = deed.read_bytes()
    history = json.loads(deed.with_name("sales.json").read_bytes())
    opening = history["opening"]
    target = history["tests"]["surplus-30"]
    assert target["sold"] == [23, 16, 11]
    previous = target["final"]
    assert previous["cash"] == 439 and previous["inventory"][:3] == [5, 4, 1]
    report = dict(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
                  deed_sha256=digest(deed), seed="51A7", shift=64, pyboy=version("pyboy"),
                  units=target["sold"], previous_inputs=target["controls"], opening=opening, runs={})
    signed = None
    for name in ("surplus", "resumed", "controls", "purchase", "hold", "overshoot", "overbuy"):
        ram = signed if name == "resumed" else original
        assert ram is not None
        t = Reader(out / name, ram=ram, rom=rom)
        t.resume(64)
        t.district(4)
        assert t.r("seed") == 0x51A7 and state(t) == (previous if name == "resumed" else opening)
        if name == "surplus":
            start = len(t.buttons)
            surplus(t)
            report["sale_inputs"] = len(t.buttons) - start
            assert report["sale_inputs"] < target["controls"]
            assert state(t) == previous and t.page == "MARKET"
            t.save("signed")
        elif name == "resumed":
            t.capture("retained-stock")
        elif name == "controls":
            controls(t)
        elif name == "purchase":
            purchase(t)
        elif name == "hold":
            hold(t)
        else:
            overshoot(t, name == "overbuy")
            assert state(t) == history["tests"][name]["empty"]
        closing = state(t)
        run, battery = t.stop()
        if name == "surplus":
            signed = battery
            (scratch / "signed.sav").write_bytes(signed)
        else:
            assert ram == battery, f"{name} changed persistent memory without saving"
        captures = {key: dict(frame=value["frame"], sha256=value["sha256"])
                    for key, value in run["captures"].items()}
        report["runs"][name] = dict(frames=run["frames"], pad=run["pad"],
                                    hold_frames=run["hold_frames"], captures=captures, closing=closing)
    (scratch / "trace.json").write_text(json.dumps(report))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable acceptance checks")
    record(*map(Path, sys.argv[1:]))
