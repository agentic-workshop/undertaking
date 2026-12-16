#!/usr/bin/env python3
"""Buy Discipline I–V with the pad and check the journal and crew links."""

from argparse import ArgumentParser
from binascii import crc_hqx
from pathlib import Path
import json
import runpy

NAV = Path(__file__).resolve().parents[2]
tech = runpy.run_path(str(NAV / "audit/tech/replay.py"))
journal = runpy.run_path(str(NAV / "journal/replay.py"))
PatentReplay = tech["PatentReplay"]
E, TABLE = tech["E"], tech["TABLE"]
signed_slots, SIZE = journal["signed_slots"], journal["SIZE"]
SOURCE = tech["JOURNAL"]
DIGEST = tech["digest"]
DISCIPLINE, RECRUITING, MENTORING = (E["HX_" + name] for name in ("DISCIPLINE", "RECRUITING", "MENTORING"))
REVIEW = E["OP_REVIEW"] + E["ACT_RESEARCH"]
RANKS = ("0", "I", "II", "III", "IV", "V")
PRICES = {
    DISCIPLINE: (17, 26, 39, 56, 77),
    RECRUITING: (12, 21, 34, 51, 72),
    MENTORING: (14, 23, 36),
}


def funded(source):
    """Seed only the test budget in the latest signed v7 record."""
    record = signed_slots(source)[-1]
    assert record.header[2] == 7 and record.header[12] == 3
    cash, size = TABLE["Realm"]["cash"]
    budget = bytearray(record.payload)
    budget[cash:cash + size] = (600).to_bytes(size, "little")
    header = bytearray(record.header)
    check = crc_hqx(budget, 0xFFFF) ^ record.sequence ^ header[2]
    header[5:7] = crc_hqx(header[7:13], check).to_bytes(2, "little")
    save = bytearray(source)
    end = record.start + 4096
    save[record.start:record.start + len(budget)] = budget
    save[end - len(header):end] = header
    return bytes(save)


class DisciplineReplay(PatentReplay):
    def load(self):
        self.tap("start", "RESUME")
        self.tap("a", "TOWN")

    def science(self):
        self.tap("select", "DESK")
        for _ in range(2):
            self.tap("right", "DESK")
        self.choose("PG_SCIENCE", "SCIENCE")
        for _ in range(4):
            self.tap("right", "SCIENCE")
        assert self.u("tab") == 4, self.dump()

    def crews(self, pit, rank, term, label):
        self.tap("select", "DESK")
        self.choose("PG_TITLES", "TITLES")
        self.choose("PG_REPORT", "REPORT", pit)
        self.tap("right", "REPORT")
        self.choose("PG_ORDERS", "ORDERS", pit)
        self.choose("PG_PLANS", "PLANS", pit)
        self.choose("PG_CREWS", "CREWS", pit)
        self.choose("OP_READ", "CREWS")
        self.focus("PG_MANUAL", term)
        original = self.witness(label + "-link")
        lines = " ".join(self.line(y) for y in range(17)).replace(tech["INFO"], "")
        assert f"{rank}/5" in lines and f"1 damage every {12 - rank} ticks" in lines, self.dump()
        self.tap("a", "MANUAL")
        assert self.u("ref") == term and self.line(1) == "Discipline", self.dump()
        self.witness(label + "-patent")
        self.back(label + "-returned", original)
        self.tap("b", "CREWS")
        for page in ("PLANS", "ORDERS", "REPORT", "TITLES", "DESK", "TOWN"):
            self.tap("b", page)

    def buy(self, study, rank, term=None):
        label = f"rank-{rank}"
        self.choose("PG_TECHNIQUE", "TECHNIQUE", study)
        available = self.account()
        assert available["ranks"][study] == rank - 1, self.dump()
        price = PRICES[study][rank - 1]
        self.choose(REVIEW, "CONFIRM", study)
        assert self.line(10) == f"House pays ${price}", self.dump()
        assert self.line(11) == f"House after fee ${available['cash'] - price}", self.dump()
        assert self.account() == available, "Opening a quote changed House records."
        if study == DISCIPLINE:
            assert self.line(5).split() == ["Held", RANKS[rank - 1], "Next", RANKS[rank]]
            assert self.line(6) == f"1 damage every {12 - rank} ticks"
            assert self.line(7) == f"Corruption pressure -{rank}"
            assert self.line(8) == f"Needs Recruiting {RANKS[rank]}"
            assert self.line(12) == "Drill stops until hand returns."
            self.witness(label + "-quote")
            if term is not None:
                self.tap("right", "CONFIRM")
                self.focus("PG_MANUAL", term)
                original = self.witness("quote-linked-term")
                self.tap("a", "MANUAL")
                assert self.u("ref") == term and self.line(1) == "Discipline"
                self.back("quote-linked-return", original)
                self.tap("left", "CONFIRM")
        self.choose("OP_ACCEPT", "NEWS")
        actual = self.account()
        expected = available["ranks"].copy()
        expected[study] = rank
        assert actual["ranks"] == expected, self.dump()
        assert self.r("act_cost") == price and self.r("act_value") == rank, self.dump()
        if study == DISCIPLINE:
            logs = self.s["_realm"] + TABLE["Realm"]["log"][0]
            recorded = [
                tuple(self.read("Chronicle", logs + i * SIZE["Chronicle"], key)
                      for key in ("kind", "ref", "value"))
                for i in range(E["LOG_SIZE"])
            ]
            assert (E["EV_STUDY"], study, rank) in recorded, (rank, recorded)
            self.report["purchases"].append(dict(rank=rank, price=price, strike_interval=12-rank,
                                                 journal_entry=[E["EV_STUDY"], study, rank]))
            self.witness(label + "-receipt")
        self.tap("b", "TECHNIQUE")
        self.tap("b", "SCIENCE")


def run(rom, out):
    source = SOURCE.read_bytes()
    starting = funded(source)
    original = signed_slots(starting)[-1]
    term = json.loads((rom.parent / "menu/reader.json").read_text())["ids"]["HI_TECH_BASE"] + DISCIPLINE
    report = {
        "rom_sha256": DIGEST(rom.read_bytes()), "source": SOURCE.name,
        "source_sha256": DIGEST(source), "fixture_sha256": DIGEST(starting),
        "fixture_house_cash": 600, "inputs": [], "captures": {}, "returns": {}, "purchases": [],
    }
    game = DisciplineReplay(out, starting, rom, report)
    try:
        game.load()
        before = game.account()
        assert before["ranks"][DISCIPLINE] == 0 and before["cash"] == 600
        game.crews(0, 0, term, "untrained")
        game.science()
        game.choose("PG_TECHNIQUE", "TECHNIQUE", DISCIPLINE)
        assert game.find(REVIEW, DISCIPLINE) is None, game.dump()
        assert game.line(11) == "Needs Recruiting I", game.dump()
        game.tap("b", "SCIENCE")
        for rank in range(1, 6):
            if rank > 2:
                game.buy(MENTORING, rank - 2)
            game.buy(RECRUITING, rank)
            game.buy(DISCIPLINE, rank, term if rank == 1 else None)
        assert game.account()["journal_sha256"] == before["journal_sha256"]
        game.tap("b", "DESK")
        game.tap("b", "TOWN")
        game.save("save-trained-house")
        report["trained"] = game.account()
    finally:
        _, saved = game.stop()

    older, newest = signed_slots(saved)
    assert older == original and newest.header[2] == 7
    assert newest.header[12] == original.header[12] and newest.sequence == (original.sequence + 1) % 256
    report["journal"] = [older.report(), newest.report()]
    report["restore"] = dict(inputs=[], captures={}, returns={})
    restored = DisciplineReplay(out / "restore", saved, rom, report["restore"])
    try:
        restored.load()
        assert restored.account() == report["trained"]
        restored.crews(0, 5, term, "nine-bells-trained")
        restored.crews(1, 5, term, "red-abbey-trained")
    finally:
        restored.p.stop(save=False)
    report["verdict"] = "pass"
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.rom.resolve(), args.out)
