#!/usr/bin/env python3
"""ONO-137. Price the entire cut and ride the longest possible survey."""
import hashlib
import json
import re
import sys
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "undertaking-reach/rail"))
from commission import CITY, E, NONE, ROM, Run, atlas, digest, graph, pair, stamp, statement
from playtest import SIZE, TABLE, distance
from saturation import tickets

# On deed 51A7 only one pair across this cut occupies adjoining hexes.
# Both petitions run between the outer ends, a full 17 hexes apart.
LEFT = (17, 15, 13, 9, 16, 12, 2, 3, 7, 1)
RIGHT = (4, 19, 14, 10, 8, 5, 0, 6, 11, 18)
PATH = LEFT + RIGHT
EXPRESS = pair(PATH[0], PATH[-1])
BRIDGE = pair(LEFT[-1], RIGHT[0])


class Survey(Run):
    """Count frames from button-down to the first ready frame after busy."""
    samples = None
    measures = None

    def capture(self, name):
        # The shared opening checks normally write their own title sequence.
        if self.measures is not None:
            super().capture(name)

    def panel(self):
        if self.box:
            return self.p.screen.image.crop(self.box).tobytes()

    def advance(self, frames):
        if self.samples is None:
            super().advance(frames)
            return
        for _ in range(frames):
            super().advance(1)
            self.samples.append((self.settled(), self.p.register_file.SP))
            if self.box:
                self.pixels.append(self.panel())

    def press(self, label, button, target):
        # The caption on TRACE is static while its train moves. On LINK
        # use the quote and summary above the active row. Zoom has no new
        # caption, so rely on ready and a map pixel test for those presses.
        self.box = None if button == "a+b" else (
            (0, 112, 160, 136) if target == "TRACE" else (0, 24, 160, 104))
        self.pixels = [self.panel()]
        self.samples = []
        start = self.p.frame_count
        if button == "a+b":
            self.overlay()
            self.check(target)
        else:
            self.key(button, target)
        samples, self.samples = self.samples, None
        first = next(i for i, (ready, _) in enumerate(samples, 1) if not ready)
        ready = next(i for i, (done, _) in enumerate(samples, 1) if i > first and done)
        assert all(done for done, _ in samples[ready-1:])
        low = min(sp for _, sp in samples)
        measure = dict(label=label, button=button, frame=start, busy_at=first,
                       ready_at=ready, including_guard=len(samples),
                       min_sp=hex(low), margin=low-self.stack_floor)
        if self.box:
            final = self.pixels[-1]
            assert final != self.pixels[0], label
            measure["panel_at"] = 1 + max(i for i, data in enumerate(self.pixels) if data != final)
        self.measures.append(measure)

    def deed(self, ignore_focus=False):
        start = self.s["_realm"]
        data = bytes(self.m[2, start:start+SIZE["Realm"]])
        if ignore_focus:
            offset, width = TABLE["Realm"]["focus"]
            return data[:offset] + data[offset+width:]
        return data


def directory(t, origin):
    atlas(t)
    t.point(t.station(origin))
    t.key("a", "RIDE")
    t.nav("LINES", origin)
    assert t.u("ref") == origin


def sign(t, lines, a, b):
    """Verify the exact charge and passengers, including the signature shift."""
    edge = pair(a, b)
    assert t.u("ref") == edge and t.u("leaf") == 0
    price = int(re.search(r"New track +\$(\d+)", t.lines()[7])[1])
    old = statement(t)
    assert (a, b) not in lines
    lines[a, b] = price
    fares = tickets(lines)
    assert t.lines()[11].endswith(f"${fares}")
    if edge == BRIDGE:
        assert t.options()[t.u("cursor")] == (E["OP_ACTION"]+E["ACT_CONNECT"], edge)
        t.press("sign", "a", "LINK")
        t.events.append([t.p.frame_count, "CONNECT", edge, t.r("turn"), t.r("cash")])
    else:
        t.act("CONNECT", edge)
    new = statement(t)
    assert int.from_bytes(graph(t), "little") == sum(1 << pair(*line) for line in lines)
    assert new["lines"] == len(lines) and new["fares"] == fares
    assert new["turn"] == old["turn"] + 1 and new["cash"] == old["cash"] + fares - price
    assert new["expenses"] == old["expenses"] + price
    assert new["receipts"] == old["receipts"] + fares
    return price


def branches(t):
    assert sorted(PATH) == list(range(20))
    t.launch(note=1, seed=0x51a7)
    t.measures = []
    t.travel(CITY)
    t.shifts(earn=350)
    assert t.lease(0, "fault") and not any(graph(t))
    lines = {}
    for path in (LEFT, RIGHT):
        for a, b in zip(path, path[1:]):
            if t.r("cash") < 164:
                t.shifts(earn=350)
            directory(t, a)
            t.nav("LINK", pair(a, b))
            sign(t, lines, a, b)
            t.check("LINES")
    assert len(lines) == 18 and t.r("rail_data", 11) == 3
    return lines


def auction(t):
    """Use the real rate sheets independently of the petition's suggestion."""
    prices, names = {}, {}
    before = t.deed(ignore_focus=True)
    for a in reversed(LEFT):
        directory(t, a)
        for leaf in range(1, 4):
            t.leaf(leaf)
            names[a] = t.lines()[0].split("   ")[1]
            for i, (op, edge) in enumerate(t.options()):
                b = (leaf-1)*7 + i
                if b >= a:
                    b += 1
                assert (op, edge) == (E["PG_LINK"], pair(a, b))
                if b not in RIGHT:
                    continue
                row = t.lines()[4+i]
                quote = re.fullmatch(r"- +\$(\d+) +(.+)", row)
                assert quote and edge not in prices, row
                prices[edge] = int(quote[1])
                names.setdefault(b, quote[2])
                assert names[b] == quote[2]
    assert len(prices) == 100 and t.deed(ignore_focus=True) == before
    assert distance(t.station(PATH[0]), t.station(PATH[-1])) == 17
    ordered = sorted((prices[pair(a, b)], i+1+j, pair(a, b))
                     for i, a in enumerate(LEFT) for j, b in enumerate(reversed(RIGHT)))
    assert ordered[0] == (13, 19, BRIDGE) and ordered[1][0] == 16
    assert prices[EXPRESS] == 73
    stamp(t, "rates")
    t.names = [names[i] for i in range(20)]
    return dict(rows=LEFT, columns=RIGHT, stations=t.names,
                prices=[[prices[pair(a, b)] for b in RIGHT] for a in LEFT],
                candidates=len(prices), winner=ordered[0][2], minimum=ordered[0][0],
                next_price=ordered[1][0], direct=prices[EXPRESS])


def compare(t, paid):
    assert (t.page, t.u("ref"), t.u("leaf")) == ("LINK", EXPRESS, 1)
    assert t.options()[0] == (E["OP_TRACE"], NONE if paid else BRIDGE)
    text = [" ".join(row.split()) for row in t.lines()]
    assert text[11] == "Changes 18 Sleeper 3 shifts", t.dump()
    if paid:
        assert text[6] == "Existing route $0" and text[8] == "Direct express $73"
        assert t.find("PG_LINK") is None
    else:
        assert text[6] == "Cheapest new link $13"
        assert text[7].endswith("Red Abbey") and text[8].endswith("Dove Relay")
        assert text[9] == "Direct $73 Save $60"
        assert t.find("PG_LINK", BRIDGE) == 1


def survey(t, paid):
    phase = "paid" if paid else "unsigned"
    compare(t, paid)
    stamp(t, phase)
    # Repeated visits via Select fill the 16-slot history. A full push
    # evicts the oldest entry. The petition must remain on top.
    trace_depth = min(16, t.u("depth")+1)
    original, fixed = t.deed(), t.deed(True)
    t.press(phase+"-open", "a", "TRACE")

    def leg(i, scale):
        a, b = PATH[i:i+2]
        assert t.deed(True) == fixed
        assert (t.u("mark"), t.u("draft"), t.u("depth")) == (i, 19, trace_depth)
        assert t.lines()[14].endswith(t.names[a]) and t.lines()[15].endswith(t.names[b])
        assert (t.u("anchor"), t.r("focus"), t.u("overlay")) == (a, t.station(b), scale)
        status = "Proposed $13" if i == 9 and not paid else "In service"
        assert " ".join(t.lines()[16].split()) == f"Leg {i+1}/19 {status}", t.dump()
        if i in (0, 9, 18):
            stamp(t, f"{phase}-{i+1}-{'atlas' if scale else 'detail'}")

    for i in range(19):
        if i:
            t.press(f"{phase}-{i+1}", "right", "TRACE")
        leg(i, 1)
        box = (0, 8, 160, 112)
        wide = t.p.screen.image.convert("RGB").crop(box).tobytes()
        t.press(f"{phase}-{i+1}-detail", "a+b", "TRACE")
        leg(i, 0)
        close = t.p.screen.image.convert("RGB").crop(box).tobytes()
        assert sum(x != y for x, y in zip(wide, close)) > len(wide)//4
        t.press(f"{phase}-{i+1}-atlas", "a+b", "TRACE")
        assert t.u("overlay") and t.u("mark") == i and t.deed(True) == fixed
        restored = t.p.screen.image.convert("RGB").crop(box).tobytes()
        assert sum(x != y for x, y in zip(wide, restored)) < len(wide)//10
    t.press(phase+"-wrap", "right", "TRACE")
    assert t.u("mark") == 0 and t.u("anchor") == PATH[0]
    t.press(phase+"-reverse", "left", "TRACE")
    assert t.u("mark") == 18 and t.r("focus") == t.station(PATH[-1])
    t.press(phase+"-back", "b", "LINK")
    compare(t, paid)
    assert t.u("depth") == trace_depth-1 and t.u("cursor") == 0
    assert not t.u("overlay") and t.u("anchor") == NONE and t.deed() == original


def qualify(out):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    t = Survey(out)
    try:
        lines = branches(t)
        prices = auction(t)
        t.nav("LINK", EXPRESS)
        stamp(t, "direct")
        original = t.deed()
        before = statement(t)
        t.press("search", "right", "LINK")
        assert t.deed() == original
        survey(t, False)
        t.key("down", "LINK")
        t.press("review", "a", "LINK")
        assert t.u("ref") == BRIDGE and t.u("leaf") == 0
        stamp(t, "bridge")
        t.press("decline", "b", "LINK")
        compare(t, False)
        assert t.u("cursor") == 1 and t.deed() == original
        t.press("review-again", "a", "LINK")
        assert t.deed() == original
        price = sign(t, lines, LEFT[-1], RIGHT[0])
        assert price == prices["minimum"]
        assert t.r("rail_data", 11) == 7
        after = statement(t)
        signed = t.deed()
        compare(t, True)
        t.back("LINES")
        assert any("3 $73 The Oratory" in " ".join(x.split()) for x in t.lines())
        stamp(t, "connected")
        t.nav("LINK", EXPRESS)
        t.press("existing", "right", "LINK")
        survey(t, True)
        t.back("LINES")
        assert t.deed() == signed
    finally:
        result, _ = t.stop()
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    return dict(rom_sha256=hashes[0], symbols_sha256=hashes[1], pyboy=version("pyboy"),
                auction=prices, route=PATH, unsigned=before, signed=after,
                unsigned_realm_sha256=hashlib.sha256(original).hexdigest(),
                signed_realm_sha256=hashlib.sha256(signed).hexdigest(),
                stack_floor=hex(t.stack_floor), timings=t.measures, run=result)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    trial = qualify(output)
    (output / "stress.json").write_text(json.dumps(trial, indent=2) + "\n")
    print("PASS", trial["rom_sha256"], trial["timings"][0], trial["run"]["sampled_stack_margin"])
