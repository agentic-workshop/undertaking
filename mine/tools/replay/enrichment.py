#!/usr/bin/env python3
"""Prove the enrichment features with separate cold-boot native pad recordings."""

import argparse
import json
from pathlib import Path
import re

from native import (CONFIRM_SITE, CONTEXT, FIELD, GALLERY_FLOOR, MINE, Replay,
                    WORLD_WIDTH, digest, ore_stock, require)
from stress import Stress, choose_seed
from verify_input import verify


class FeatureReplay(Stress):
    def __init__(self, rom, out):
        super().__init__(rom, out)
        self.rendered_at = None
        self.oam_at_frame_start = None
        self.tick_observer = None

    def observe(self, state):
        prior = self.previous
        super().observe(state)
        if (self.tick_observer and prior and prior.ui["session"] == state.ui["session"]
                and prior.mine["tick"] != state.mine["tick"]):
            self.tick_observer(prior, state)

    def frame_advance(self, render=False):
        if render and "_wildlife_update" in self.labels:
            self.oam_at_frame_start, _ = self.oam()
        super().frame_advance(render)
        if render:
            self.rendered_at = self.frame

    def tap(self, button, label=None, measure=False, on_settle=None):
        if measure:
            return Replay.tap(self, button, label, measure=True, on_settle=on_settle)
        return super().tap(button, label, on_settle=on_settle)

    def restart(self, seed):
        choose_seed(self, seed)
        return self.previous

    def ore(self, x, y):
        if not self.packed_world:
            return ore_stock(self.topology(), x, y)
        address = self.labels["_world_terrain_cells"] + (y + 1) * WORLD_WIDTH + x
        stock = self.boy.memory[address]
        return stock if stock < GALLERY_FLOOR else 0

    def next_tick(self, render=False):
        goal = self.previous.mine["tick"] + 1
        for _ in range(75):
            self.frame_advance(render=render)
            if self.ready() and self.previous.mine["tick"] == goal:
                if render:
                    # OAM DMA and the LCD must present the settled native update.
                    self.frame_advance(render=True)
                    self.frame_advance(render=True)
                    require(self.ready() and self.previous.mine["tick"] == goal,
                            f"LCD catch-up crossed settled tick {goal}")
                return self.previous
        raise AssertionError(f"no settled tick {goal} after 75 LCD frames in {self.case}")

    def retire_drill(self, x, y, price, *, cancel=False, refusal=None, image=None):
        self.move(x, y)
        self.open_panel("a", CONTEXT, "open drill orders")
        self.choose("SELL DRILL", choices=7)
        before, world = self.previous, self.topology()
        state = self.tap("a", "review drill sale", measure=True)
        if refusal:
            reason, words = refusal
            require(state.ui["interaction"] == CONTEXT and state.ui["last_reason"] == reason
                    and any(words in line for line in self.menu_text()),
                    f"drill retirement returned the wrong refusal: {self.menu_text()}")
            self.no_order_effect(before, world, "drill sale refusal")
            if image:
                self.screen(*image)
            self.close_menus()
            return
        require(state.ui["interaction"] == CONFIRM_SITE and self.read_menu(0) == "SELL DRILL?"
                and any(re.fullmatch(rf"PROCEEDS *\+\${price}", line) for line in self.menu_text()),
                f"drill sale did not quote +${price}: {self.menu_text()}")
        self.no_order_effect(before, world, "drill sale review")
        if image:
            self.screen(*image)
        if cancel:
            state = self.tap("b", "cancel drill sale", measure=True)
            require(state.ui["interaction"] == CONTEXT, "cancel did not return to drill orders")
            self.no_order_effect(before, world, "drill sale cancellation")
            self.close_menus()
            return
        settled = []
        state = self.tap("a", "confirm drill sale", measure=True,
                         on_settle=lambda: settled.append(self.topology()))
        require(state.ui["interaction"] == FIELD and not state.machine(x, y)
                and before.mine["machine_count"] - state.mine["machine_count"] == 1
                and state.mine["salvage"] == before.mine["salvage"] + price
                and state.mine["cash"] == before.mine["cash"] + price
                and all(state.mine[key] == before.mine[key] for key in ("sold", "revenue", "spent")),
                "drill sale failed to remove the machine or miscredited proceeds")
        expected = world["cells"]
        expected[y][x] &= ~0x07
        require(settled[0]["cells"] == expected, "drill sale changed the preserved mine footprint")
        self.check("drill retirement credits salvage and preserves installed track", topology=True)

    def capture_now(self, name, title, **metadata):
        require(self.rendered_at == self.frame, f"{name} needs a freshly rendered LCD frame")
        image = self.boy.screen.image.convert("RGB")
        require(image.size == (160, 144) and len(image.getcolors(256) or []) > 3,
                f"{name} did not capture the native display")
        path = self.out / f"{name}.png"
        image.save(path)
        sprites, peak = self.oam()
        capture = {
            "file": path.name, "title": title, "sha256": digest(path), "case": self.case,
            "frame": self.frame, "tick": self.previous.mine["tick"], "sprites": sprites,
            "camera": self.previous.ui["scroll"], "SCY": self.boy.memory[0xFF42],
            "WY": self.boy.memory[0xFF4A], "WX": self.boy.memory[0xFF4B],
            "peak_scanline_sprites": peak, **metadata,
        }
        self.captures.append(capture)
        return capture


def candidates(field_guide):
    from enrichment_art import art, defence
    from enrichment_minerals import minerals
    from enrichment_plant import plant
    from enrichment_tracks import tracks

    probes = {"living-strata": art, "defence": defence, "minerals": minerals,
              "steam-and-investment": plant, "track-and-tunnels": tracks}
    if field_guide:
        from field_guide import guide

        probes["mine-field-guide"] = guide
    return probes


def run(rom, out, name, probe):
    replay = FeatureReplay(rom, out)
    expected_noi = digest(replay.noi)
    replay.case = name
    failure = None
    proof = None
    try:
        replay.enter_field()
        require(replay.packed_world and replay.defence_model, "cartridge lacks the enrichment ABI")
        require(replay.previous.mine["seed"] == 0x51A7 and replay.previous.ui["session"] == 1,
                "feature probe did not start cold on the default seed")
        proof = probe(replay)
        require(proof and replay.checkpoints and replay.captures and replay.steps,
                f"{name} did not record its verdict, settled states, LCD captures and pad input")
        require(not replay.unmapped, f"{name} saw undefined native state edges: {replay.unmapped[:6]}")
        require(replay.peak_sprites[0] <= 40 and replay.peak_sprites[1] <= 10,
                f"{name} exceeded native OAM limits: {replay.peak_sprites}")
    except Exception as error:
        failure = str(error)
        raise
    finally:
        try:
            require(digest(replay.noi) == expected_noi, "ROM symbol file changed during feature probe")
            replay.save(failure)
        finally:
            replay.boy.stop(save=False)

    record = out / "native-replay.json"
    verified = verify(rom, record)
    independent = out / "independent-input-verification.json"
    independent.write_text(json.dumps(verified, indent=2) + "\n")
    result = {"result": "pass", "feature": name, "rom_sha256": digest(rom),
              "noi_sha256": expected_noi, "input_record_sha256": digest(record),
              "verification_sha256": digest(independent), "observed": proof}
    (out / "feature-results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"PASS {name}: {len(replay.checkpoints)} settled checkpoints, {len(replay.captures)} native LCD captures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/features")
    parser.add_argument("--feature", action="append", help="run only this named feature replay")
    options = parser.parse_args()
    require(digest(options.rom) == options.expected_sha256, "enrichment ROM SHA-256 differs from the candidate")
    labels = options.rom.with_suffix(".noi").read_text()
    probes = candidates("DEF _ui_menu_icon " in labels or "DEF _ui_title_init " in labels)
    for name in options.feature or probes:
        require(name in probes, f"unknown enrichment replay {name!r}")
        run(options.rom, options.out / name, name, probes[name])
        require(digest(options.rom) == options.expected_sha256, "enrichment ROM changed during replay")


if __name__ == "__main__":
    main()
