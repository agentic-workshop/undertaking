#!/usr/bin/env python3
"""Check Undertaking journal compatibility and menu controls on a battery ROM."""

from argparse import ArgumentParser
from binascii import crc_hqx
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from traceback import print_exc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHECKPOINTS = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"
LESSON = CHECKPOINTS / "a-house-patent.sav"
TRIAL = ROOT / "acceptance/undertaking-trials/journeys/exchange"
LEGACY = {
    4: ROOT / "acceptance/undertaking-hours/player/source-v4.sav",
    5: TRIAL / "source-v5.sav",
    6: TRIAL / "all-v6.sav",
}
SLOT_SIZE = 4096
HEADER = SLOT_SIZE - 16
OLD_PREFERENCES = {name: bytes((0x56, setting, setting ^ 0xA5))
                   for setting, name in enumerate(("Quarter", "Half", "Full"))}

sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
from playtest import E, Run, SIZE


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
                    reserved_bytes=self.header[13:].hex())


def signed_slots(ram):
    """Decode checksummed slots independently of the ROM."""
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


def replace_reserved(ram, record, value):
    start = record.start + HEADER + 13
    return ram[:start] + value + ram[start + 3:]


class JournalRun(Run):
    def realm_bytes(self):
        base = self.s["_realm"]
        return bytes(self.m[2, base:base + SIZE["Realm"]])

    def resume_record(self, record):
        self.key("a", "RESUME")
        assert f"Last entry   Shift {record.turn}" in self.lines(), self.dump()
        self.pick("OP_LOAD")
        assert self.r("ready") and self.r("turn") == record.turn, self.dump()
        if record.header[2] == 7:
            assert self.realm_bytes() == record.payload[:SIZE["Realm"]], self.dump()
        return self.account()

    def account(self):
        return dict(seed=f'{self.r("seed"):04X}', cash=self.r("cash"), turn=self.r("turn"),
                    stock=[self.r("inventory", i) for i in range(7)],
                    owned_mines=[i for i in range(3) if self.lease(i, "owned")])

    def check_orders(self, *names):
        assert [op for op, _ in self.options()] == [E[name] for name in names], self.dump()
        assert all("Menu layout" not in line for line in self.lines()), self.dump()

    def menu_state(self):
        return dict(art_rows=self.u("start"), art=self.u("art"), lines=self.lines())

    def open_journal(self):
        self.key("start", "GUIDE")
        self.tab(0)
        self.check_orders("OP_SAVE", "PG_GOAL", "PG_MANUAL", "PG_MANUAL", "OP_CODEX", "PG_TUTOR")
        return self.menu_state()

    def open_options(self):
        self.tab(1)
        self.check_orders("OP_SOUND", "OP_TUTOR", "PG_RESTORE", "PG_RESTART")
        assert "[Options]" in self.lines()[0], self.dump()
        return self.menu_state()


def resave(work, rom, source, previous):
    game = JournalRun(work, rom=rom, ram=source)
    try:
        account = game.resume_record(previous)
        realm = game.realm_bytes()
        game.open_journal()
        game.pick("OP_SAVE", target="FILE")
        assert "SIGNED AND SEALED" in game.lines(), game.dump()
    finally:
        _, signed = game.stop()
    older, written = signed_slots(signed)
    assert older == previous and written.start == SLOT_SIZE - previous.start
    assert written.sequence == (previous.sequence + 1) % 256 and written.turn == previous.turn
    assert written.header[2] == 7 and written.header[13:] == bytes(3)
    original_slot = slice(older.start, older.start + SLOT_SIZE)
    assert signed[original_slot] == source[original_slot]
    assert written.payload[:SIZE["Realm"]] == realm
    assert written.header[12] == previous.header[12]
    if previous.header[2] == 7:
        assert written.payload == previous.payload
    return signed, written, account


def browse(work, rom, source, record, *, exercise_options=False):
    game = JournalRun(work, rom=rom, ram=source)
    try:
        account = game.resume_record(record)
        realm = game.realm_bytes()
        journal = game.open_journal()
        options = game.open_options()
        assert game.realm_bytes() == realm, game.dump()
        if exercise_options:
            muted, tutorial = game.r("muted"), game.r("tutor")
            game.pick("OP_SOUND", 0, "GUIDE")
            assert game.r("muted") == muted ^ 1, game.dump()
            game.pick("OP_TUTOR", 0, "GUIDE")
            assert game.r("tutor") == tutorial ^ 1, game.dump()
            game.nav("RESTART", 0)
            game.key("b", "GUIDE")
            game.nav("RESTORE", 0)
            game.pick("OP_LOAD", 0)
            assert game.realm_bytes() == realm, game.dump()
            game.key("select", "DESK")
            game.tab(4)
            game.check_orders("PG_GUIDE", "PG_MANUAL", "PG_MANUAL", "OP_CODEX", "PG_TUTOR")
            game.nav("GUIDE", 0)
            game.open_options()
    finally:
        _, preserved = game.stop()
    assert preserved == source, "Browsing and loading without saving must preserve SRAM"
    return account, dict(journal=journal, options=options)


def city_overview(work, rom):
    source = (CHECKPOINTS / "a-spare-hand.sav").read_bytes()
    game = JournalRun(work, rom=rom, ram=source)
    try:
        game.resume_record(signed_slots(source)[-1])
        assert game.r("tutor") == 1, game.dump()
        game.key("start", "GUIDE")
        game.pick("OP_TUTOR", 0, "GUIDE")
        game.key("b", "MINE")
        game.key("select", "DESK")
        assert game.find("OP_SIGN_RULES", 0) is None, game.dump()
        game.nav("MINE", E["HOME_PIT"])
        game.key("b", "DESK")
        assert game.find("PG_MINE", E["HOME_PIT"]) == game.u("cursor"), game.dump()
        game.nav("TOWN", 0)
        game.key("right", "TOWN")
        overlay = game.u("overlay")
        game.p.button("a", delay=4)
        game.p.button("b", delay=4)
        game.advance(8)
        game.wait(game.settled, 480)
        game.check("TOWN")
        assert game.u("overlay") == overlay ^ 1, game.dump()
        game.key("a", "CLAUSE")  # The city overview uses the Trial clause page ID.
        assert "Review journey to Orra" in game.lines(), game.dump()
        game.pick("OP_TOWN", 0, "RIDE")
        game.key("b", "CLAUSE")
        game.key("b", "TOWN")
    finally:
        _, preserved = game.stop()
    assert preserved == source
    return dict(city_map=True, map_lens=True, journey_review=True, mine_books=True)


def recover(work, rom, source, newest, older):
    cases = {"payload": newest.start + 37, "checksummed_turn": newest.start + HEADER + 7}
    results = {}
    for label, offset in cases.items():
        damaged = bytearray(source)
        damaged[offset] ^= 1
        assert signed_slots(damaged) == [older]
        account, _ = browse(work, rom, bytes(damaged), older)
        results[label] = dict(rejected=newest.report(), recovered=older.report(), campaign=account)
    return results


def run(work, rom):
    fresh = JournalRun(work, rom=rom)
    try:
        assert "_menu_view" not in fresh.s, "The retired menu preference is still present"
        fresh.key("a", "ORIGIN")
    finally:
        _, empty = fresh.stop()
    assert empty == bytes(2 * SLOT_SIZE)

    source = LESSON.read_bytes()
    older, latest = signed_slots(source)
    assert (older.turn, latest.turn) == (15, 16)
    assert all(record.header[2] == 7 and record.header[13:] == bytes(3)
               for record in (older, latest))
    assert latest.header[12] == 3
    original, original_menus = browse(work, rom, source, latest, exercise_options=True)
    assert original == dict(seed="51A7", cash=39, turn=16, stock=[6, 0, 14, 0, 0, 0, 0], owned_mines=[0, 1])

    preferences = {}
    for name, encoded in OLD_PREFERENCES.items():
        image = replace_reserved(source, older, OLD_PREFERENCES["Full"])
        image = replace_reserved(image, latest, encoded)
        _, previous = signed_slots(image)
        assert browse(work, rom, image, previous) == (original, original_menus)
        signed, written, account = resave(work, rom, image, previous)
        assert account == original and browse(work, rom, signed, written) == (original, original_menus)
        preferences[name] = dict(read=previous.report(), written=written.report(),
                                 previous_slot_preserved=True, sram_sha256=digest(signed))
        if name == "Full":
            slot_two = signed
            slot_two_current = written
            slot_two_previous = previous

    ignored = {}
    for label, data in {
        "wrong_marker": bytes((0x55, 2, 0xA7)),
        "wrong_check_byte": bytes((0x56, 2, 0xA6)),
        "out_of_range_with_matching_check": bytes((0x56, 3, 0xA6)),
    }.items():
        changed = replace_reserved(source, latest, data)
        surviving, newest = signed_slots(changed)
        assert surviving == older and newest.payload == latest.payload
        assert newest.sequence == latest.sequence
        assert browse(work, rom, changed, newest) == (original, original_menus)
        ignored[label] = newest.report()

    # Probe both slot directions with the same historical v7 campaign.
    recovered = {
        "newest_slot_1": recover(work, rom, source, latest, older),
        "newest_slot_2": recover(work, rom, slot_two, slot_two_current, slot_two_previous),
    }

    migrations = {}
    for edition, fixture in LEGACY.items():
        image = fixture.read_bytes()
        prior = signed_slots(image)[-1]
        assert prior.header[2] == edition and prior.header[13:] == bytes(3)
        upgraded, record, before = resave(work, rom, image, prior)
        after, _ = browse(work, rom, upgraded, record)
        assert after == before
        migrations[edition] = dict(fixture=str(fixture.relative_to(ROOT)), input_sha256=digest(image),
                                   read=prior.report(), written=record.report(), campaign=before,
                                   previous_slot_preserved=True)

    return dict(v7=dict(fixture=str(LESSON.relative_to(ROOT)), sha256=digest(source),
                        record=latest.report(), campaign=original, menus=original_menus),
                legacy_preferences=preferences, ignored_reserved_bytes=ignored,
                damaged_newest=recovered, earlier_versions=migrations,
                options=dict(sound_toggle=True, tutorial_toggle=True, restart_cancel=True,
                             restored_saved_values=True, core_guide=True),
                map_actions=city_overview(work, rom), read_only_sram_preserved=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Linked battery ROM with a sibling .noi")
    parser.add_argument("--out", required=True, type=Path, help="Directory for the JSON report")
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    source = rom.read_bytes()
    result = dict(rom_sha256=digest(source), symbols_sha256=digest(symbols.read_bytes()),
                  pyboy_version=version("pyboy"))
    try:
        assert source[0x147:0x14A] == b"\x1b\x06\x02", "Expected an Undertaking Hours battery ROM"
        with TemporaryDirectory(prefix="undertaking-journal-") as scratch:
            work = Path(scratch)
            result.update(run(work, rom))
        result["verdict"] = "pass"
    except AssertionError as error:
        result.update(verdict="fail", error=str(error))
        print_exc()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["verdict"].upper(), "native journal compatibility", result["rom_sha256"])
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
