#!/usr/bin/env python3
"""Check Undertaking menu preferences and journal recovery on a battery ROM."""

from argparse import ArgumentParser
from binascii import crc_hqx
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LESSON = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
TRIAL = ROOT / "acceptance/undertaking-trials/journeys/exchange"
LEGACY = {
    4: ROOT / "acceptance/undertaking-hours/player/source-v4.sav",
    5: TRIAL / "source-v5.sav",
    6: TRIAL / "all-v6.sav",
}
SLOT_SIZE = 4096
HEADER = SLOT_SIZE - 16
VIEWS = {"Quarter": (0, 5), "Half": (1, 10), "Full": (2, 0)}

sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
from playtest import Run, SIZE


def digest(data):
    return sha256(data).hexdigest()


@dataclass(frozen=True)
class Record:
    start: int
    header: bytes
    payload: bytes

    @property
    def sequence(self):
        return self.header[3]

    @property
    def turn(self):
        return int.from_bytes(self.header[7:9], "little")

    def report(self):
        return dict(slot=1 + self.start // SLOT_SIZE, version=self.header[2],
                    sequence=self.sequence, turn=self.turn, owned_mine_mask=self.header[12],
                    payload_bytes=len(self.payload), payload_sha256=digest(self.payload),
                    preference_bytes=self.header[13:].hex())


def signed_slots(ram):
    """Check the journal checksum independently of the ROM and its preference."""
    assert len(ram) == 2 * SLOT_SIZE
    records = []
    for start in (0, SLOT_SIZE):
        header = ram[start + HEADER:start + SLOT_SIZE]
        edition, sequence, inverse = header[2:5]
        size = int.from_bytes(header[10:12], "little")
        if not (header[:2] == b"UT" and 4 <= edition <= 7 and sequence ^ inverse == 255
                and header[9] == 0x7C and 0 < header[12] < 8 and 0 < size <= HEADER):
            continue
        payload = ram[start:start + size]
        checksum = crc_hqx(payload, 0xFFFF) ^ sequence ^ (edition if edition > 4 else 0)
        checksum = crc_hqx(header[7:13], checksum)
        if checksum == int.from_bytes(header[5:7], "little"):
            records.append(Record(start, header, payload))
    if len(records) == 2 and not 0 < (records[1].sequence - records[0].sequence) % 256 < 128:
        records.reverse()
    return records


def preference(view):
    setting, _ = VIEWS[view]
    return bytes((0x56, setting, setting ^ 0xA5))


class JournalRun(Run):
    def view(self, expected):
        assert self.m[self.s["_menu_view"]] == VIEWS[expected][0], (expected, self.dump())

    def realm_bytes(self):
        base = self.s["_realm"]
        return bytes(self.m[2, base:base + SIZE["Realm"]])

    def resume_record(self, record, view):
        self.key("a", "RESUME")
        assert f"Last entry   Shift {record.turn}" in self.lines(), self.dump()
        self.view(view)
        self.pick("OP_LOAD")
        self.view(view)
        assert self.r("ready") and self.r("turn") == record.turn, self.dump()
        if record.header[2] == 7:
            assert self.realm_bytes() == record.payload[:SIZE["Realm"]], self.dump()
        return self.account()

    def account(self):
        return dict(seed=f'{self.r("seed"):04X}', cash=self.r("cash"), turn=self.r("turn"),
                    stock=[self.r("inventory", i) for i in range(7)],
                    owned_mines=[i for i in range(3) if self.lease(i, "owned")])

    def open_layout(self, view):
        self.key("start", "GUIDE")
        assert self.u("start") == VIEWS[view][1], self.dump()
        orders = self.options()
        self.nav("TERMS", 0)  # The layout page reuses the Trial page ID.
        active = [line.split()[0] for line in self.lines()
                  if line.endswith("   On") and line.split()[0] in VIEWS]
        assert active == [view], self.dump()
        return orders

    def select_layout(self, view):
        self.pick("OP_RULE", VIEWS[view][0], "TERMS")
        self.view(view)
        assert any(line.startswith(view + " ") and line.endswith("   On")
                   for line in self.lines()), self.dump()
        self.key("b", "GUIDE")
        assert self.u("start") == VIEWS[view][1], self.dump()


def save_with_view(work, rom, source, initial, view):
    previous = signed_slots(source)[-1]
    game = JournalRun(work, rom=rom, ram=source)
    try:
        account = game.resume_record(previous, initial)
        before = game.realm_bytes()
        orders = game.open_layout(initial)
        game.select_layout(view)
        assert game.options() == orders, game.dump()
        assert game.realm_bytes() == before, game.dump()
        game.pick("OP_SAVE", target="FILE")
        assert "SIGNED AND SEALED" in game.lines(), game.dump()
    finally:
        _, signed = game.stop()
    older, written = signed_slots(signed)
    assert older == previous and written.start == SLOT_SIZE - previous.start
    assert written.sequence == (previous.sequence + 1) % 256 and written.turn == previous.turn
    assert written.header[2] == 7 and written.header[13:] == preference(view)
    assert signed[older.start:older.start + SLOT_SIZE] == source[older.start:older.start + SLOT_SIZE]
    if previous.header[2] == 7:
        assert written.payload == previous.payload
        assert written.header[12] == previous.header[12]
    return signed, written, account


def reopen(work, rom, ram, record, view, *, check_restore=False):
    game = JournalRun(work, rom=rom, ram=ram)
    try:
        account = game.resume_record(record, view)
        realm = game.realm_bytes()
        game.open_layout(view)
        if check_restore:
            other = "Half" if view == "Full" else "Full"
            game.select_layout(other)
            game.nav("RESTORE", 0)
            game.pick("OP_LOAD")
            game.view(view)
            assert game.realm_bytes() == realm, game.dump()
            game.open_layout(view)
    finally:
        _, preserved = game.stop()
    assert preserved == ram, "Inspecting, changing and restoring without saving must preserve SRAM"
    return account


def run(work, rom):
    fresh = JournalRun(work, rom=rom)
    try:
        fresh.key("a", "ORIGIN")
        fresh.view("Quarter")
    finally:
        _, empty = fresh.stop()
    assert empty == bytes(2 * SLOT_SIZE)

    source = LESSON.read_bytes()
    older, latest = signed_slots(source)
    assert (older.turn, latest.turn) == (15, 16)
    assert all(record.header[2] == 7 and record.header[13:] == bytes(3)
               for record in (older, latest))
    assert latest.header[12] == 3
    original = reopen(work, rom, source, latest, "Quarter")
    assert original == dict(seed="51A7", cash=39, turn=16, stock=[6, 0, 14, 0, 0, 0, 0], owned_mines=[0, 1])

    layouts = {}
    for view in VIEWS:
        signed, written, before = save_with_view(work, rom, source, "Quarter", view)
        after = reopen(work, rom, signed, written, view, check_restore=True)
        assert before == after == original
        layouts[view] = dict(written.report(), guide_art_rows=VIEWS[view][1],
                             cold_reopened=True, reloaded_after_unsaved_change=True,
                             previous_slot_preserved=True, sram_sha256=digest(signed))
        if view == "Full":
            full = signed

    # Produce a genuine Half save at the older shift, then pair it with
    # the genuine Full save at the newer shift to distinguish both recoveries.
    previous_only = bytearray(source)
    previous_only[latest.start + HEADER] = 0
    earlier, half_record, earlier_account = save_with_view(work, rom, bytes(previous_only), "Quarter", "Half")
    assert half_record.start == 0 and half_record.turn == 15
    paired = earlier[:SLOT_SIZE] + full[SLOT_SIZE:]
    half_record, full_record = signed_slots(paired)
    assert reopen(work, rom, paired, full_record, "Full") == original

    rejected = {}
    bad_preferences = {
        "wrong_marker": bytes((0x55, 2, 0xA7)),
        "wrong_check_byte": bytes((0x56, 2, 0xA6)),
        "out_of_range_with_matching_check": bytes((0x56, 3, 0xA6)),
    }
    for label, data in bad_preferences.items():
        changed = bytearray(paired)
        start = full_record.start + HEADER + 13
        changed[start:start + 3] = data
        surviving_older, newest = signed_slots(changed)
        assert surviving_older == half_record and newest.payload == full_record.payload
        assert newest.sequence == full_record.sequence
        assert reopen(work, rom, bytes(changed), newest, "Quarter") == original
        rejected[label] = dict(preference_bytes=data.hex(), opened_shift=newest.turn, layout="Quarter")

    damaged = bytearray(paired)
    damaged[full_record.start + 37] ^= 1
    assert signed_slots(damaged) == [half_record]
    assert reopen(work, rom, bytes(damaged), half_record, "Half") == earlier_account

    migrations = {}
    for edition, fixture in LEGACY.items():
        image = fixture.read_bytes()
        prior = signed_slots(image)[-1]
        assert prior.header[2] == edition and prior.header[13:] == bytes(3)
        upgraded, record, before = save_with_view(work, rom, image, "Quarter", "Half")
        assert reopen(work, rom, upgraded, record, "Half") == before
        migrations[edition] = dict(fixture=str(fixture.relative_to(ROOT)), input_sha256=digest(image),
                                   written=record.report(), campaign=before, previous_slot_preserved=True)
    return dict(fresh_default="Quarter",
                pre_layout_v7=dict(fixture=str(LESSON.relative_to(ROOT)), sha256=digest(source),
                                   default="Quarter", record=latest.report(), campaign=original),
                saved_layouts=layouts, malformed_preference=rejected,
                damaged_newest=dict(rejected_shift=full_record.turn, recovered=half_record.report(),
                                    recovered_view="Half", campaign=earlier_account),
                earlier_versions=migrations, read_only_sram_preserved=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Linked battery ROM with a sibling .noi")
    parser.add_argument("--out", required=True, type=Path, help="Directory for the compact JSON report")
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    source = rom.read_bytes()
    assert source[0x147:0x14A] == b"\x1b\x06\x02", "Expected an Undertaking Hours battery ROM"
    with TemporaryDirectory(prefix="undertaking-menu-journal-") as scratch:
        work = Path(scratch)
        cartridge = work / "candidate.gbc"
        cartridge.write_bytes(source)
        copyfile(symbols, cartridge.with_suffix(".noi"))
        details = run(work, cartridge)
    result = dict(verdict="pass", rom_sha256=digest(source), symbols_sha256=digest(symbols.read_bytes()),
                  pyboy_version=version("pyboy"), **details)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS native journal compatibility and three layout preferences", result["rom_sha256"])


if __name__ == "__main__":
    main()
