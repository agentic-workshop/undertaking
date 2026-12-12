#!/usr/bin/env python3
"""Replay the three-pit journal test with the ModRetro boot ROM on SameBoy."""

from argparse import ArgumentParser
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine"))
from campaign import playtest

BOOT_HASH = "01a7f5653241af177ab16959231121745cc25915b10cd6773dfe68d7a6b67cdb"
KEYS = "right left up down a b select start".split()
FIELDS = ("lowest_sp rom_bank_max svbk_mask svbk_writes banked_irqs "
          "vram_writes blocked_vram palette_writes blocked_palette "
          "ram_reads ram_writes ram_enabled double_speed").split()


class Console:
    """Expose just the pad, addresses and pixel reads used by the campaign replay."""

    def __init__(self, lib, boot, missing, rom, *, ram_file, **kwargs):
        data = rom.read()
        save = ram_file.read() if ram_file else None
        assert len(data) == 1048576 and len(boot) == 2048
        assert save is None or len(save) == 8192
        lib.start(data, boot, int(missing), save)
        self.lib = lib
        self.frame_count = self.hold = self.mask = 0
        self.memory = self.screen = self.register_file = self

    def set_emulation_speed(self, speed):
        assert speed == 0  # Already in unthrottled mode.

    def __getitem__(self, key):
        if isinstance(key, tuple):
            bank, addr = key
            return self.lib.peek(addr, bank)
        if isinstance(key, slice):
            return [self.lib.peek(i, 0) for i in range(key.start, key.stop)]
        return self.lib.peek(key, 0)

    @property
    def SP(self):
        return self.lib.stack_pointer()

    @property
    def image(self):
        pixels = ct.create_string_buffer(160 * 144 * 4)
        self.lib.copy_pixels(pixels)
        return Image.frombytes("RGBA", (160, 144), pixels.raw)

    def button(self, name, delay):
        self.mask = 1 << KEYS.index(name)
        self.hold = delay

    def tick(self, frames, *args):
        for _ in range(frames):
            self.lib.tick(self.mask if self.hold > 0 else 0)
            self.frame_count += 1
            self.hold -= 1

    def stats(self):
        values = (ct.c_uint32 * len(FIELDS))()
        self.lib.read_stats(values)
        stats = dict(zip(FIELDS, values))
        assert stats["lowest_sp"] >= 0xdc40 and stats["rom_bank_max"] < 64, stats
        assert stats["blocked_palette"] == stats["blocked_vram"] == 0, stats
        assert stats["double_speed"] and not stats["ram_enabled"], stats
        return dict(frames=self.frame_count, **stats)


class Route(playtest.Run):
    def advance(self, frames):
        # The initial A press first sets the House page, then initializes
        # HouseVideo. Its diagnostic byte is undefined during this handoff.
        # The C observer still checks PPU timing and stack use throughout.
        if self.p.frame_count == 200:
            self.p.tick(frames)
        else:
            super().advance(frames)

    def state_key(self):
        assert all(self.lease(i, "owned") for i in range(3))
        return {k: self.r(k) for k in ("seed", "turn", "cash", "active", "where")}


def trial(lib, boot, folder, rom, missing=False):
    volatile = rom.name == "undertaking-volatile.gbc"
    bookmark = missing or volatile
    save = None
    with patch.object(playtest, "PyBoy", lambda *a, **kw: Console(lib, boot, missing, *a, **kw)):
        game = Route(folder, rom=rom)
        try:
            assert game.page == "opening-0"
            game.spread()
            game.travel(2)
            game.commission(2)
            game.shifts(3)
            state = game.state_key()
            assert game.p.stats()["ram_writes"] == 0
            game.key("start", "GUIDE")
            game.pick("OP_SAVE", target="FILE")
            title = "TEMPORARY BOOKMARK" if bookmark else "SIGNED AND SEALED"
            assert any(title in row for row in game.lines()), game.lines()
            game.back("GUIDE")
            game.back()
            game.shifts(3)
            assert game.r("turn") == state["turn"] + 3
            game.key("start", "GUIDE")
            game.nav("RESTORE")
            game.pick("OP_LOAD")
            assert game.state_key() == state
            run = game.p.stats()
            assert run["banked_irqs"] > 0 and run["rom_bank_max"] >= 32
            assert run["svbk_mask"] & 0x3e == 0x3e
            if bookmark:
                assert run["svbk_mask"] & 0xc0 == 0xc0
            if volatile:
                assert run["ram_reads"] == run["ram_writes"] == 0
            else:
                assert run["ram_reads"] > 0 and run["ram_writes"] > 0
            if not bookmark:
                data = ct.create_string_buffer(8192)
                assert lib.save_image(data) == 0
                save = data.raw
        finally:
            lib.finish()
        # Start a fresh emulator. Only the persistent case receives a save.
        cold = Route(folder, ram=save, rom=rom)
        try:
            if bookmark:
                cold.key("a", "ORIGIN")
            else:
                cold.resume(state["turn"])
                assert cold.state_key() == state
            restart = cold.p.stats()
            assert restart["ram_writes"] == 0
        finally:
            lib.finish()
    return dict(rom=rom.name, sha256=playtest.digest(rom), missing_ram=missing,
                message=title, restored=state, run=run,
                cold_boot="new deed" if bookmark else "resumed", restart=restart)


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("observer", type=Path)
    parser.add_argument("vmem", type=Path)
    args = parser.parse_args()
    lib = ct.CDLL(str(args.observer.resolve()))
    boot = bytes.fromhex(args.vmem.read_text())
    assert sha256(boot).hexdigest() == BOOT_HASH
    primary = playtest.ROM
    volatile = primary.with_name("undertaking-volatile.gbc")
    with TemporaryDirectory() as temp:
        trials = [trial(lib, boot, Path(temp), path, missing)
                  for path, missing in ((primary, False), (primary, True), (volatile, False))]
    print(json.dumps(dict(model="SameBoy 1.0.5 CGB-E", boot_sha256=BOOT_HASH, trials=trials), indent=2))


if __name__ == "__main__":
    main()
