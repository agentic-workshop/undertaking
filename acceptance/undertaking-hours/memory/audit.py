#!/usr/bin/env python3
"""Check the linked Hours WRAM layout and replay its live memory transfers."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
MINE = HERE.parents[2] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
import playtest as campaign
from qualify_rom import FIXED_SECTIONS, read_symbols, zoom_wram_layout


TOP, FLOOR = 0xE000, 0xDC80
ACCOUNT, ALBUM, VIDEO, HOUSE, READER = 0xD000, 0xD540, 0xDA40, 0xDC10, 0xDC40


def digest(blob):
    return sha256(blob).hexdigest()


def native_sizes(lcc):
    with TemporaryDirectory(prefix="ono172-layout-") as folder:
        output = Path(folder) / "layout.asm"
        subprocess.run([str(lcc), "-DMINE_BANKED_ROM", "-DMINE_HOUSE", "-DMINE_CAMPAIGN",
                        "-DMINE_TRIAL", "-DMINE_HOURS", "-Isrc", "-Ihouse", "-Icampaign",
                        "-S", "-o", str(output), str(HERE / "layout.c")], cwd=MINE, check=True)
        return {key: int(value, 16) for key, value in re.findall(
            r"^_memory_(\w+):\n\s*\.dw #0x([0-9a-f]+)$", output.read_text(), re.M)}


def checked_layout(rom, data, symbols, sizes):
    expected = {"__RAMBANK": ACCOUNT, "_mine_zoom_cache": ACCOUNT,
                "_mine_zoom_oam_roles": 0xD9D8, "_mine_zoom_cache_ceiling": 0xDA00,
                "_realm": ACCOUNT, "_album": ALBUM, "_dormant": ALBUM,
                "_house_video": VIDEO, "_house": HOUSE, "_guide_open": HOUSE + sizes["house"],
                "_reading": READER, ".STACK": TOP, "_shadow_OAM": 0xC000}
    assert {key: symbols[key] for key in expected} == expected
    assert {key for key, address in symbols.items() if ACCOUNT <= address < TOP} == {
        key for key, address in expected.items() if ACCOUNT <= address < TOP}
    link_map = rom.with_suffix(".map").read_text()
    for symbol, address in expected.items():
        if symbol == "_shadow_OAM":
            assert "_shadow_OAM=0xC000" in link_map
        else:
            assert re.search(rf"\b{address:08X}\s+{re.escape(symbol[:9])}", link_map), symbol

    assert READER + sizes["reading"] <= FLOOR
    assert ACCOUNT + sizes["realm"] <= ALBUM
    assert sizes["hours_offset"] + sizes["hours"] == sizes["realm"]
    assert ALBUM + sizes["album"] <= VIDEO
    assert ALBUM + sizes["claim"] <= HOUSE
    assert VIDEO + sizes["house_video"] <= HOUSE
    assert HOUSE + sizes["house"] + 1 <= READER
    assert sizes["cache_rows"] == 10 and sizes["cache_bytes"] == 400
    for record in ("Realm", "Album", "Hours"):
        assert sizes[record.lower()] == campaign.SIZE[record]
    assert sizes["house_copy_offset"] == campaign.TABLE["Realm"]["copy"][0]
    assert sizes["hours_offset"] == campaign.TABLE["Realm"]["hours"][0]
    zoom = zoom_wram_layout(data, symbols, required=True)
    assert zoom["reserved_end"] <= VIDEO and zoom["bank"] == 1
    bookmark_bytes = sizes["realm"] + 3 * (sizes["claim"] - sizes["omitted_bedrock_bytes"])
    bookmark_capacity = 2 * (HOUSE - ACCOUNT)
    assert bookmark_bytes <= bookmark_capacity

    fixed_wram_end = max(symbols[f"s__{name}"] + symbols[f"l__{name}"]
                         for name in ("DATA", "BSS", "INITIALIZED"))
    assert 0xC000 + 160 <= symbols["s__DATA"] <= fixed_wram_end <= ACCOUNT
    fixed_rom_end = max(symbols[f"s__{name}"] + symbols[f"l__{name}"] for name in FIXED_SECTIONS)
    assert fixed_rom_end < 0x4000
    banked = {}
    for name in ("campaign_bank", "campaign_buffer", "campaign_archive", "campaign_fetch",
                 "campaign_act", "campaign_industry", "campaign_save", "campaign_restore",
                 "campaign_play", "page_render", "codex_visit", "codex_journal"):
        bank, address = divmod(symbols["_" + name], 0x10000)
        assert bank == symbols["b_" + name] and 0 < bank < 128 and 0x4000 <= address < 0x8000
        banked[name] = bank

    return {"addresses": {key: hex(value) for key, value in expected.items()},
            "native_sizes_and_offsets": sizes, "camera": zoom, "fixed_rom_free": 0x4000 - fixed_rom_end,
            "fixed_wram_free": ACCOUNT - fixed_wram_end, "banked_rom_routines": banked,
            "stack_floor": hex(FLOOR), "stack_reserved_bytes": TOP - FLOOR,
            "checkpoint_bytes_worst_case": bookmark_bytes, "checkpoint_capacity": bookmark_capacity,
            "free_bytes": dict(account=ALBUM-ACCOUNT-sizes["realm"], album=VIDEO-ALBUM-sizes["album"],
                               claim=HOUSE-ALBUM-sizes["claim"], video=HOUSE-VIDEO-sizes["house_video"],
                               reader=FLOOR-READER-sizes["reading"])}


def move_frame_addresses(data, symbols):
    """Find the private transfer leaf immediately before its public wrapper."""
    bank, wrapper = divmod(symbols["_campaign_bank"], 0x10000)
    offset = bank * 0x4000 + wrapper - 0x4000
    body = data[offset-96:offset]
    entry = body.rindex(bytes.fromhex("47 f0 70 e6 07 4f 7b b7 28"))
    end = body.rindex(bytes.fromhex("7c fe e0 20 f2 c9")) + 5
    assert entry < end == len(body) - 1
    return bank, wrapper - len(body) + entry, wrapper - len(body) + end


class Transfers:
    def __init__(self, run, data):
        self.run = run
        self.pending = None
        self.counts = Counter()
        self.meaningful_hours = 0
        self.low = TOP
        self.low_at = None
        bank, start, stop = move_frame_addresses(data, run.s)
        self.hooks = [f"{bank:02x}:{address:04x}" for address in (start, stop)]
        run.p.hook_register(bank, start, self.enter, None)
        run.p.hook_register(bank, stop, self.leave, None)

    def read(self, bank, start, stop):
        # PyBoy 2.9 disallows an explicit banked slice ending at $E000.
        if stop == TOP:
            return bytes(self.run.m[bank, start:stop-1]) + bytes([self.run.m[bank, stop-1]])
        return bytes(self.run.m[bank, start:stop])

    def enter(self, _):
        regs = self.run.p.register_file
        src, dst, mirror, sp = self.run.m[0xFF70] & 7 or 1, regs.A, regs.E, regs.SP
        assert self.pending is None and src != dst and mirror in (0, 1)
        assert FLOOR <= sp < TOP - 1
        if sp < self.low:
            self.low, self.low_at = sp, [self.run.p.frame_count, src, dst, mirror]
        if mirror:
            assert src in (2, 3, 4, 5) and dst in (2, 3, 4, 5)
            hours = ACCOUNT + campaign.TABLE["Realm"]["hours"][0]
            self.meaningful_hours += self.read(src, hours, ALBUM) != self.read(dst, hours, ALBUM)
        self.pending = (src, dst, mirror, sp, self.read(src if mirror else dst, ACCOUNT, ALBUM),
                        self.read(dst, ALBUM, HOUSE), self.read(src, HOUSE, READER),
                        self.read(dst, READER, FLOOR), self.read(src, sp, TOP))

    def leave(self, _):
        src, dst, mirror, sp, accounts, work, house, reader, stack = self.pending
        stage = self.run.p.frame_count, src, dst, mirror
        assert self.run.m[0xFF70] & 7 == dst and self.run.p.register_file.SP == sp, stage
        assert self.read(dst, ACCOUNT, ALBUM) == accounts, ("accounts", stage)
        assert self.read(dst, ALBUM, HOUSE) == work, ("work area", stage)
        assert self.read(dst, HOUSE, READER) == house, ("house and held guide", stage)
        assert self.read(dst, READER, FLOOR) == reader, ("reader area", stage)
        assert self.read(dst, sp, TOP) == stack, ("live stack", stage)
        self.counts[f"{src}->{dst} · mirror {mirror}"] += 1
        self.pending = None

    def report(self):
        assert self.pending is None
        assert all(self.counts[f"{src}->{dst} · mirror 1"] for pit in (3, 4, 5)
                   for src, dst in ((2, pit), (pit, 2))), self.counts
        assert self.meaningful_hours
        return dict(hooks=self.hooks, transfers=sum(self.counts.values()),
                    directions=dict(sorted(self.counts.items())),
                    changed_hours_destination_prefix=self.meaningful_hours,
                    minimum_entry_sp=hex(self.low), minimum_entry_sp_margin=self.low-FLOOR,
                    minimum_at_frame_src_dst_mirror=self.low_at)


def report_machine(run, sizes, pit_bank=None):
    base = run.sim if pit_bank is None else ALBUM
    def read(address):
        return run.m[address] if pit_bank is None else run.m[pit_bank, address]

    start = base + sizes["machine_offset"]
    width = sizes["machine"]
    machinery = []
    for address in range(start, start + width * sizes["machine_count"], width):
        machine = [read(address + i) for i in range(5)]
        if machine[2]:
            machinery.append(machine)
    lift = base + sizes["lift_offset"]
    seed = base + sizes["mine_seed_offset"]
    return {"seed": read(seed) | (read(seed + 1) << 8), "machines_xy_kind_hp_max_hp": machinery,
            "lift_hp_and_max": [read(lift + sizes[k]) for k in ("lift_hp_offset", "lift_max_hp_offset")]}


def replay(rom, data, sizes, directory, volatile):
    run = campaign.Run(directory, rom=rom)
    transfers = Transfers(run, data)
    try:
        run.launch()
        run.travel(campaign.E["RED_PIT"])
        run.commission(campaign.E["RED_PIT"])
        run.travel(campaign.E["DEEP_PIT"])
        run.commission(campaign.E["DEEP_PIT"])
        run.travel(campaign.E["RED_PIT"])
        run.pick("OP_ENTER", target="field")
        run.key("b", "MINE")
        assert run.r("active") == run.r("where") == campaign.E["RED_PIT"]
        run.shifts(3)
        run.here()
        commissioned = report_machine(run, sizes)
        assert commissioned["machines_xy_kind_hp_max_hp"]
        run.save("red-pit-saved")
        archived = report_machine(run, sizes, pit_bank=4)
        assert archived == commissioned, (archived, commissioned)
        saved_turn = run.r("turn")
        run.travel(campaign.E["HOME_PIT"], "atlas-from-red-pit")
        assert run.r("turn") > saved_turn and run.r("where") == campaign.E["HOME_PIT"]

        run.pick("OP_ENTER", target="field")
        assert run.r("active") == campaign.E["HOME_PIT"]
        run.key("b", "MINE")
        run.shifts(1)

        run.key("start", "GUIDE")
        run.pick("OP_CODEX", target="CODEX")
        run.key("down", "CODEX")
        run.capture("codex-away-from-red-pit")
        run.key("start", "GUIDE")
        run.nav("RESTORE")
        run.pick("OP_LOAD", target="MINE")
        assert run.r("turn") == saved_turn and run.r("where") == run.r("active") == campaign.E["RED_PIT"]
        assert report_machine(run, sizes) == commissioned
        run.pick("OP_ENTER", target="field")
        assert run.m[0xff70] & 7 == 1 and run.m[run.s["_mine_zoom_request"]] == 1
        run.capture("restored-overview")
        run.buttons.append((run.p.frame_count, "a+b, one-frame skew"))
        run.p.button_press("a")
        run.advance(1)
        run.p.button_press("b")
        run.advance(10)
        for button in ("a", "b"):
            run.p.button_release(button)
        run.wait(lambda: run.m[run.s["_mine_frame_settled"]], 90)
        assert run.m[run.s["_mine_zoom_request"]] == 3 and run.m[run.ui+5] == 0
        assert report_machine(run, sizes) == commissioned
        run.capture("restored-detail")
    finally:
        result, battery = run.stop()
    result["edition"] = "Hours volatile" if volatile else "Hours battery"
    result["rom_sha256"] = digest(data)
    result["red_pit_machine_identity"] = commissioned
    result["saved_and_restored_turn"] = saved_turn
    result["transfers"] = transfers.report()
    if volatile:
        assert not battery
        assert any("->7" in key for key in transfers.counts)
    else:
        assert [slot["version"] for slot in result["journal_records"]] == [7]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=campaign.ROM)
    parser.add_argument("--lcc", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    data = rom.read_bytes()
    assert len(data) == 2 * 1024 * 1024 and data[0x134:0x143].rstrip(b"\0") == b"UNDERTAKINGHRS"
    symbols_path = rom.with_suffix(".noi")
    symbols = read_symbols(symbols_path)
    campaign.SYMBOLS = symbols
    sizes = native_sizes(args.lcc.resolve())
    result = {"verdict": "pass", "pyboy": version("pyboy"), "rom_sha256": digest(data),
              "symbols_sha256": digest(symbols_path.read_bytes()),
              "map_sha256": digest(rom.with_suffix(".map").read_bytes()),
              "layout": checked_layout(rom, data, symbols, sizes)}
    args.out.mkdir(parents=True, exist_ok=True)
    for volatile in (False, True):
        image = rom.with_name("undertaking-volatile.gbc") if volatile else rom
        name = "volatile" if volatile else "battery"
        image_data = image.read_bytes()
        assert image_data[0x147:0x14A] == bytes((0x19, 6, 0) if volatile else (0x1B, 6, 2))
        if volatile:
            assert len(image_data) == len(data)
            assert all(left == right for offset, (left, right) in enumerate(zip(data, image_data))
                       if offset not in (0x147, 0x149, 0x14D, 0x14E, 0x14F))
        result[name] = replay(image, image_data, sizes, args.out / name, volatile)
    (args.out / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"ONO-172 memory audit passed for {result['rom_sha256']}")


if __name__ == "__main__":
    main()
