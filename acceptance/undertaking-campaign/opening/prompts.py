#!/usr/bin/env python3
"""ONO-075. Read the offer and repair cards off a fresh cartridge LCD, then play the terms.

Run from any directory with the campaign Python and an optional output directory.
Each trial starts at the title. Inputs and elapsed time are the only causes of change.
"""
import json
import re
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mine" / "campaign"))
from playtest import BUILD, E, ROM, Run, SYMBOLS, digest, intro


REPAIR, GROWTH, CLUB, TITHE = range(1, 5)
NO_AUDIT, CALLED, CLEAR = range(3)
ADVANCE = {REPAIR: 64, GROWTH: 80, CLUB: 88, TITHE: 80}
# The two deeds in this test open on a steady market.
DUE = {REPAIR: 76, GROWTH: 88, CLUB: 128, TITHE: 3}


def fonts():
    """Read the proportional letterpress and compact field typefaces."""
    source = (BUILD / "face.h").read_text()

    def table(name):
        body = source.split(name + " = {", 1)[1].split("};", 1)[0]
        return bytes(map(int, re.findall(r"\d+", body)))

    widths, face = table("advance[]"), table("face[][8][8]")
    assert len(face) == len(widths) * 64
    # Each glyph has eight pre-shifted copies. Use only the unshifted one.
    letters = {chr(i + 32): (width, face[i*64:i*64+8]) for i, width in enumerate(widths)}
    address = SYMBOLS["_mine_panel_font"]
    offset = (address >> 16) * 0x4000 + (address & 0x3fff)
    raw = ROM.read_bytes()[offset:offset + 95*6]
    compact = {raw[i:i+6]: chr(32 + i//6) for i in range(0, len(raw), 6)}
    return letters, compact


class Opening(Run):
    def __init__(self, out, note, typefaces):
        super().__init__(out)
        self.note = note
        self.due = DUE[note]
        self.letters, self.compact = typefaces
        self.verified = {}

    def verify_row(self, label, row, *spans, left=0):
        """Compare ink positions in the scanned LCD row including the spaces between words."""
        expected = set()
        for x, text in spans:
            if x is None:
                x = 155 - sum(self.letters[c][0] for c in text)
            for c in text:
                width, bitmap = self.letters[c]
                for y, bits in enumerate(bitmap):
                    expected.update((x + dx, y) for dx in range(width) if bits & (128 >> dx))
                x += width
            assert x <= 161, text
        pixels = self.p.screen.image.load()
        actual = {(x, y) for x in range(left, 160) for y in range(8) if pixels[x, row*8+y][0] > 128}
        assert expected == actual, (label, row, spans, sorted(actual ^ expected)[:8])
        self.verified.setdefault(label, {})[str(row)] = [s for _, s in spans]

    def pair(self, label, row, a, b):
        self.verify_row(label, row, (6, a), (None, b))

    def panel(self, label, rows):
        """Decode the 30 compact characters of each visible field panel line."""
        pixels = self.p.screen.image.load()
        lines = []
        for y in range(48, 48 + rows*8, 8):
            line = ""
            for x in range(24, 144, 4):
                ink = bytes(sum((pixels[x+i, y+j][0] > 128) << (3-i) for i in range(4))
                            for j in range(1, 7))
                line += self.compact[ink]
            lines.append(line.rstrip())
        self.verified[label] = lines
        return lines

    def offer(self):
        n = self.note
        assert self.house(intro.OFFER_ID) == n and not self.house(intro.LOAN)
        self.before = self.word(self.h + intro.TILL)
        if n == GROWTH:
            self.verify_row("offer", 11, (6, "Advance"), (47, "$80"), (115, "Due"), (None, "$88"))
            self.pair("offer", 12, "1/4 per sale", "May audit on sale 2")
            self.pair("offer", 13, "No new drill at audit", "+$40 due")
        else:
            self.pair("offer", 11, "Advance", f"${ADVANCE[n]}")
            if n == TITHE:
                self.pair("offer", 12, "Your price", "3 whole loads")
                self.pair("offer", 13, "First claim", "All proceeds")
            else:
                self.pair("offer", 12, "Total due", f"${DUE[n]}")
                self.pair("offer", 13, "Per sale", "One half" if n == CLUB else "One quarter")
        self.verify_row("offer", 15, (14, "Give my word" if n == TITHE else "Sign the note"), left=14)
        self.verify_row("offer", 16, (14, "Reconsider"), left=14)

    def tap(self, button, page=intro.FIELD, duration=18):
        super().tap(button, page, duration)
        if page == intro.SIGNED:
            self.capture("signed")
            assert self.house(intro.DUE) == DUE[self.note] and self.house(intro.DRUM) == 0
            till = self.before + ADVANCE[self.note] - 52
            assert self.word(self.h + intro.TILL) == till
            self.pair("signed", 11, "Supplier paid", "$52")
            self.pair("signed", 12, "Known till", f"${till}")
            self.pair("signed", 13, "A to fix lift", "Then B opens House")
            self.verify_row("signed", 15, (14, "Return to the mine"), left=14)
            self.verify_row("signed", 16, (14, "Stay in town"), left=14)
        elif page == intro.FIELD and self.m[self.ui+5] == 1:
            self.capture("lift")
            header, repair, house = self.panel("lift", 3)
            assert header.startswith("LIFT ") and repair.split() == ["REPAIR", "$12"]
            assert house == "HOUSE AND TOWN"

    def capture(self, name):
        # Keep the frames that teach the controls or disclose the contract.
        if name in ("title", "deed", "inez", "saint-orra", "accident", "creditor"):
            return
        super().capture(name)
        if name == "offer":
            self.offer()
        elif name == "fitting":
            header, price, _, controls = self.panel(name, 4)
            assert header == "FIX LIFT? THEN B OPENS HOUSE" and price.split() == ["REPAIR", "$12"]
            assert controls.split() == ["A", "CONFIRM", "B", "CANCEL"]
        elif name == "welcome":
            assert self.buttons[-1][1] == "b" and self.page == "INTRO"
            assert self.find("OP_HERE") is not None
        if self.house(intro.PAGE) == 16:
            self.verified[name] = [line for line in self.lines() if line]

    def sale(self, history, audit, travel=False):
        gross = self.state(intro.SALES_GROSS)
        due = self.house(intro.DUE)
        paid = self.word(self.h + intro.PAID)
        if travel:
            # The next hex is empty on both test deeds. The trip takes one shift.
            self.travel(E["NONE"], hex_id=self.r("home") + 1)
        else:
            self.act("WAIT", 1)
        gross = self.state(intro.SALES_GROSS) - gross
        number = len(history) + 1
        assert gross > 0 and self.house(intro.SALES) == number == self.r("turn")
        fee = 40 if number == 2 and audit == CALLED else 0
        share = gross // (1 if self.note == TITHE else 2 if self.note == CLUB else 4)
        assert self.word(self.h + intro.PAID) == paid + share
        assert self.house(intro.DUE) == due + fee - (1 if self.note == TITHE else share)
        assert self.house(intro.AUDIT) == audit
        history.append(dict(sale=number, gross=gross, fee=fee, collected=share, paid=paid+share,
                            balance=self.house(intro.DUE), inspection=audit, delivery=self.lease(0, "due")))

    def statement(self, label, sale, visible_audit):
        """Read only the last delivered report, even if a newer fee exists at the pit."""
        self.desk()
        self.nav("BOOK")
        self.nav("NOTE")
        known = {k: self.lease(0, k, "known") for k in ("tick", "balance", "note", "audit")}
        assert known == dict(tick=sale["sale"], balance=sale["balance"], note=sale["paid"],
                            audit=visible_audit), known
        self.capture(label)
        lines = self.lines()
        due = sale["balance"]
        due_text = (f"{due} load" + ("s" if due != 1 else "")) if self.note == TITHE else f"${due}"
        assert lines[7].endswith(due_text) and lines[8].endswith(f"${sale['paid']}"), lines
        if self.note == GROWTH:
            message = {NO_AUDIT: "Sale 2 may test expansion.", CALLED: "Misuse found. $40 called.",
                       CLEAR: "Inspection passed.", E["AUDIT_SKIPPED"]: "No inspection on sale 2."}
            assert lines[11] == message[visible_audit], lines
            assert ("No new drill? $40 called." in lines) == (visible_audit == NO_AUDIT)
            self.desk()
            self.nav("GOAL")
            self.capture(label + "-goal")
            lines = self.lines()
            if visible_audit == NO_AUDIT:
                assert "Sale 2 may test your claim." in lines and "East drill or risk $40." in lines
            else:
                assert "Run shifts for dividends." in lines and not any("Sale 2" in l for l in lines)

    def play(self, seed, audit, remote=False):
        self.launch(note=self.note, seed=seed)
        assert self.house(intro.SALES) == 0 and self.house(intro.DUE) == self.due
        if audit == CLEAR:
            self.nav("WORKS")
            self.act("WITHDRAW")
            self.back("MINE")
        history = []
        self.sale(history, NO_AUDIT)
        if audit == CLEAR:
            # The East gallery is ordered between the first and second sale.
            self.nav("WORKS")
            before = self.r("cash")
            self.act("LOCAL_BUILD")
            assert self.r("cash") == before - 23 and self.house(intro.SALES) == 1
            start = self.s["_world_terrain_cells"] + 8*20 + 11
            rail, drill = self.m[start:start+2]
            assert rail & 0x38 == 0x28 and drill & 0xc7 == 0x81
            self.capture("east-built")
            self.back("MINE")
        self.sale(history, audit, travel=remote)
        if remote:
            assert history[-1]["delivery"] == 1
            self.statement("in-transit", history[0], NO_AUDIT)
            self.desk()
            self.nav("SHIFT")
            self.sale(history, audit)
        delivered = E["AUDIT_SKIPPED"] if self.note == GROWTH and not audit else audit
        self.statement("second-sale", history[1], delivered)
        if not remote:
            self.here()
            self.sale(history, audit)
        if self.note == TITHE:
            self.statement("paid", history[2], NO_AUDIT)
            assert not self.house(intro.DUE)
        return history


def qualify(folder):
    rom_hash = digest(ROM)
    typefaces = fonts()
    results = {}
    for label, note, seed, audit, remote in (
        ("growth-fee", GROWTH, 0x51A7, CALLED, False),
        ("growth-built", GROWTH, 0x51A7, CLEAR, False),
        ("growth-quiet", GROWTH, 0x51A6, NO_AUDIT, False),
        ("post-fee", GROWTH, 0x51A7, CALLED, True),
        ("post-quiet", GROWTH, 0x51A6, NO_AUDIT, True),
        ("repair", REPAIR, 0x51A7, NO_AUDIT, False),
        ("club", CLUB, 0x51A7, NO_AUDIT, False),
        ("tithe", TITHE, 0x51A7, NO_AUDIT, False),
    ):
        t = Opening(Path(folder) / label, note, typefaces)
        try:
            sales = t.play(seed, audit, remote)
        finally:
            trace, _ = t.stop()
        results[label] = dict(seed=f"{seed:04X}", loan=note, due=t.due, sales=sales,
                              verified=t.verified, trace=trace)
    assert digest(ROM) == rom_hash
    return dict(rom_sha256=rom_hash, pyboy=version("pyboy"), probe_sha256=digest(Path(__file__)),
                method="Pad only from cold boot. Native LCD text checks and read-only account probes.",
                routes=results, passed=True)


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "opening"
    evidence = qualify(output)
    (output / "prompts.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print("PASS", len(evidence["routes"]), "opening paths", evidence["rom_sha256"][:12])
