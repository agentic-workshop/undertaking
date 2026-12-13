#!/usr/bin/env python3
"""Compare the six published Exchange visits on both physical-save ROMs.

Run with the PyBoy interpreter, -B and --out DIR. Feed each original
timestamped button edge including chords. Never write to the source files.
"""
import json
import sys
from argparse import ArgumentParser
from binascii import crc_hqx
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
R6 = ROOT / "acceptance/undertaking-exchange"
ARCHIVE = R6 / "release/1d7fb4c5"
WITNESS = ARCHIVE / "undertaking.gbc"
VISITS = R6 / "visits/1d7fb4c5/journals"
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, ROM, Run, SIZE, digest, intro
from deep_test import Lens

SLUGS = ("lamps", "junction", "rents", "pit", "surplus", "election")


def book(t):
    addr = t.s["_realm"]
    return bytes(t.m[2, addr:addr+SIZE["Realm"]])


def payload(data, number, turn):
    """Read the signed sequence, length and CRC even if both dates agree."""
    assert len(data) == 8192
    start = 4096*((number-1) % 2)
    slot = data[start:start+4096]
    h = slot[-16:]
    assert h[:5] == b"UT\x05" + bytes((number, number ^ 255))
    assert int.from_bytes(h[7:9], "little") == turn and h[9] == 0x7c
    size = int.from_bytes(h[10:12], "little")
    assert SIZE["Realm"] < size <= 4080 and 0 < h[12] < 8
    crc = crc_hqx(slot[:size], 0xffff)
    assert crc_hqx(h[7:13], crc ^ h[3] ^ h[2]) == int.from_bytes(h[5:7], "little")
    return slot[:size]


def preview(t, slug):
    if slug == "pit":
        lens = Lens(t)
        state, view = lens.snapshot(), lens.view()
        assert view["scale"] == 3 and view["reticle"] == [10, 8] and not view["fallback_reason"]
        assert view["tick"] == state.mine["tick"] == 114 and view["hud"] == 128
        assert t.m[t.s["_world_shaft_depth"]] == 12 and len(state.machines) == 13
        assert (t.r("turn"), t.r("cash"), state.mine["sold"], state.mine["cash"]) == (95, 53, 24, 149)
        assert (state.lift["y"], state.lift["target"]) == (6, 8)
        assert [(c["x"], c["y"], c["load"]) for c in state.carts[:2]] == [(10, 8, 6), (8, 12, 0)]
        return dict(scale=3, tick=view["tick"], depth=12, pit_cash=149, sold=24)
    t.check()
    lines = t.lines()
    if slug == "rents":
        assert t.u("city") == 43 and "Rents halted" in lines[15] and not t.r("votes")
    elif slug == "election":
        assert t.u("city") == 17 and "Votes 3/3" in lines[7] and "Seal 1" in lines[7]
    elif slug == "lamps":
        assert "$4 less" in lines[15] and t.r("votes") == 2
    elif slug == "junction":
        assert "Dove Relay" in lines[15] and "$20" in lines[16] and t.r("rail_data", 10) == 2
    elif slug == "surplus":
        assert t.u("mark") == 23 and "$138" in lines[10] and t.r("inventory") == 28
    return dict(page=t.page, turn=t.r("turn"), cash=t.r("cash"))


def outcome(t, slug, orders):
    turn, cash = t.r("turn"), t.r("cash")
    if slug == "pit":
        assert (turn, cash) == (95, 53) and t.m[t.s["_world_shaft_depth"]] == 16
        assert Lens(t).view()["scale"] == 3
        assert t.state(intro.ORDERS)-orders == 9 and Lens(t).snapshot().mine["cash"] == 140
        return dict(turn=turn, cash=cash, depth=16, pit_cash=140, cost=9)
    t.check()
    result = dict(page=t.page, turn=turn, cash=cash)
    if slug == "lamps":
        assert (turn, cash, t.r("votes"), t.r("act_cost")) == (23, 53, 3, 10)
        result.update(support=3, cost=10)
    elif slug == "rents":
        assert (turn, cash, t.r("votes"), t.r("act_cost")) == (20, 67, 1, 10)
        assert t.lease(E["DISTRICT"], "gross", "known") == 3
        result.update(support=1, cost=10, gross=3)
    elif slug == "junction":
        assert (turn, cash, t.r("act_cost"), t.r("inventory")) == (19, 22, 20, 1)
        assert (t.r("rail_data", 10), t.r("rail_data", 11), t.r("freight")) == (3, 1, 1)
        result.update(cost=20, lines=3, fares=1, cinder=1)
    elif slug == "surplus":
        assert (turn, cash, t.r("inventory"), t.r("supply")) == (64, 254, 5, 31)
        assert "SOLD" in t.lines()[5] and "$138" in t.lines()[10]
        result.update(sold=23, proceeds=138, cinder=5)
    elif slug == "election":
        assert (turn, cash) == (42, 170) and t.page == "WOKE"
        assert t.r("victory") and t.r("crisis") and not t.r("ending")
        result.update(elected=True, surety=0)
    return result


def controls(t, old):
    # R6's common commands start at 70. R7 shifted them to make room
    # for new pages. Only normalize these raw menu IDs for comparison.
    if not t.settled():
        return []
    return [(op+10 if old and 70 <= op <= 89 else op, arg) for op, arg in t.options()]


def replay(folder, rom, battery, spec):
    slug = spec["slug"]
    old = rom == WITNESS
    tape = spec["boots"][-1]
    assert tape["name"] == "resume" and tape["hold_frames"] == 4
    assert tape["save_sha256"] == spec["save_sha256"]
    t = Run(folder, ram=battery, rom=rom)
    history, gestures = [], []
    try:
        for i, (frame, key) in enumerate(tape["pad"]):
            t.advance(frame-t.p.frame_count)
            assert t.p.frame_count == frame
            if i == 2:
                t.check("MINE" if slug == "pit" else "TOWN")
                assert sha256(book(t)).hexdigest() == spec["realm_sha256"]
                assert (t.r("turn"), t.r("cash"), t.r("seed")) == (spec["turn"], spec["cash"], int(spec["seed"], 16))
                assert not (t.r("loan_terms") & 0xf0 or t.r("victory") or t.r("ending"))
            if frame == spec["preview_frame"]:
                assert gestures == spec["preview"]
                order_count = t.state(intro.ORDERS)
                scene = preview(t, slug)
                t.capture("preview")
            if i == len(tape["pad"])-1:
                if slug == "junction":
                    assert "$20" in t.lines()[7] and "Restarts 1 freight order" in t.lines()[12]
                if slug == "election":
                    assert "Bond due   $0" in t.lines()[12]
                if slug in ("rents", "lamps"):
                    assert t.u("cursor") == 1 and "$10" in t.lines()[10]
                    if slug == "lamps":
                        assert t.u("city") == 29 and "Save $4" in t.lines()[10]
            history.append((t.page, t.u("cursor"), controls(t, old), sha256(book(t)).hexdigest()))
            if i and frame == t.buttons[-1][0]:
                gestures[-1] += "+" + key
            else:
                gestures.append(key)
            t.buttons.append((frame, key))
            t.p.button(key, delay=tape["hold_frames"])
            if not old and slug == "surplus" and frame == spec["preview_frame"]:
                # Dock water advances one LCD frame later. Keep the recorded
                # A edge on frame 448 and test both complete screens.
                t.advance(1)
                t.capture("dock")
        assert gestures == spec["preview"] + spec["action"]
        t.advance(tape["frames"]-t.p.frame_count)
        assert t.p.frame_count == tape["frames"]
        result = outcome(t, slug, order_count)
        t.capture("outcome")
        if slug == "pit":
            for capture in t.captures.values():
                capture.update(page="FIELD", scale=3)
        history.append((t.page, t.u("cursor"), controls(t, old), sha256(book(t)).hexdigest()))
        if not old and slug == "junction":
            # Wait for the first scheduled Coal Hospice delivery.
            t.shifts(3)
            assert (t.r("turn"), t.r("inventory")) == (22, 1)
            t.shifts(1)
            assert (t.r("turn"), t.r("inventory"), t.r("cash")) == (23, 2, 26)
            t.district(4)
            t.nav("GOOD", E["CINDER"])
            t.capture("freight")
    finally:
        log, unchanged = t.stop()
    assert unchanged == battery
    captures = log["captures"]
    if captures["preview"]["sha256"] != spec["image_sha256"]:
        assert not old and slug == "surplus"
        assert captures["dock"]["sha256"] == spec["image_sha256"]
        with Image.open(folder/"preview.png") as a, Image.open(folder/"dock.png") as b:
            diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
        assert diff.getbbox() == (18, 29, 145, 35)
        assert sum(count for count, rgb in diff.getcolors() if any(rgb)) == 11
        captures["preview"].update(changed_pixels=11, bounds=diff.getbbox(), match_frame=captures["dock"]["frame"])
    return history, dict(scene=scene, outcome=result, captures=captures, pad=log["pad"], frames=log["frames"])


def resign(folder, rom, source, number, turn, expected=None):
    """Two fresh boots. A second signature proves which slot was selected,
    even when the two slots have an identical turn and compressed payload."""
    original = source.read_bytes()
    data = payload(original, number, turn)
    battery = original
    boots = []
    for name in ("import", "cold"):
        t = Run(folder / name, ram=battery, rom=rom)
        try:
            t.resume(turn)
            assert book(t) == data[:SIZE["Realm"]]
            if expected:
                for key, value in expected.items():
                    if isinstance(value, list):
                        assert [t.r(key, i) for i in range(len(value))] == value
                    else:
                        assert t.r(key) == value
            t.save()
        finally:
            log, echo = t.stop()
        start = ((number-1) % 2)*4096
        assert battery[start:start+4096] == echo[start:start+4096]
        number += 1
        assert payload(echo, number, turn) == data
        boots.append(dict(sequence=number, save_sha256=sha256(echo).hexdigest(),
                          pad=log["pad"], frames=log["frames"], captures=log["captures"]))
        battery = echo
    assert source.read_bytes() == original
    return dict(source=str(source.relative_to(ROOT)), save_sha256=digest(source),
                payload_bytes=len(data), payload_sha256=sha256(data).hexdigest(), boots=boots)


def visit(dest, rom, slug):
    source = VISITS / (slug+".sav")
    meta, image = source.with_suffix(".json"), source.with_suffix(".png")
    spec = json.loads(meta.read_text())
    assert spec["slug"] == slug and spec["rom_sha256"] == digest(WITNESS)
    assert spec["save_sha256"] == digest(source) and spec["image_sha256"] == digest(image)
    folder = dest / slug
    battery = source.read_bytes()
    with TemporaryDirectory() as scratch:
        old, ref = replay(Path(scratch), WITNESS, battery, spec)
    current, run = replay(folder, rom, battery, spec)
    assert old == current, slug
    assert ref["pad"] == run["pad"][:len(ref["pad"])]
    assert ref["scene"] == run["scene"] and ref["outcome"] == run["outcome"]
    assert ref["captures"]["outcome"]["sha256"] == run["captures"]["outcome"]["sha256"]
    if slug == "junction":
        run["delivery"] = dict(turn=23, cinder=2, cash=26)
    number = 2 if slug == "election" else 1
    copies = resign(folder, rom, source, number, spec["turn"])
    assert copies["boots"][0]["save_sha256"] == spec["roundtrip"]["save_sha256"]
    assert source.read_bytes() == battery
    print("PASS", slug, run["outcome"], flush=True)
    return dict(metadata_sha256=digest(meta), preview_sha256=spec["image_sha256"],
                witness_outcome_sha256=ref["captures"]["outcome"]["sha256"],
                realm_sha256=spec["realm_sha256"], compared_states=len(old),
                witness_end_frame=spec["boots"][-1]["frames"], resave=copies, **run)


def qualify(dest, rom):
    assert digest(WITNESS) == "1d7fb4c57ce418ccf5e3c209dca4cda2e6faf3fd4ffbbc74021822c59679a54f"
    files = [rom, rom.with_suffix(".noi"), WITNESS, WITNESS.with_suffix(".noi")]
    hashes = [digest(p) for p in files]
    counter = ARCHIVE / "checks/counter"
    legacy = json.loads((counter / "counter.json").read_text())
    assert hashes[2:] == [legacy["rom_sha256"], legacy["symbols_sha256"]]
    assert digest(VISITS/"surplus.sav") == legacy["deed_sha256"] == digest(ARCHIVE/"checks/baseline/deed.sav")
    visits = {s: visit(dest, rom, s) for s in SLUGS}
    # These two other published R6 journals each have two different
    # balances signed on shift 64. A turn-only comparison would miss this.
    counter_saves = {}
    for case in ("surplus", "purchase"):
        source = counter / case / "signed.sav"
        expected = legacy["tests"][case]["final"]
        counter_saves[case] = resign(dest/"counter"/case, rom, source, 2, 64, expected)
    assert hashes == [digest(p) for p in files]
    summary = dict(passed=True, pyboy=version("pyboy"), rom_sha256=hashes[0], symbols_sha256=hashes[1],
                   witness_rom_sha256=hashes[2], witness_symbols_sha256=hashes[3],
                   hold_frames=4, visits=visits, counter=counter_saves,
                   controls="R6 common menu commands 70..89 correspond to R7 commands 80..99. Pad timing unchanged.",
                   dock="The original surplus preview is checked at frame 448 and again at frame 449. "
                        "The A press stays on frame 448. The final receipt matches at the original frame.")
    (dest/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print("PASS", hashes[0], "six visits and two additional Exchange journals", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.out, args.rom)
