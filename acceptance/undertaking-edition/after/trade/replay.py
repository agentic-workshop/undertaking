#!/usr/bin/env python3
"""Replay ONO-272's two trade journeys on the linked GBC cartridge."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path

from playtest import E, Run, TABLE

ROOT = Path(__file__).resolve().parents[4]
CHECKPOINT = (ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"
              / "glass-for-white-stair.sav")
BUTTONS = {"a": "a", "b": "b", "d": "down", "e": "select",
           "l": "left", "r": "right", "u": "up"}


class TradeReplay(Run):
    def __init__(self, out, rom, checkpoint):
        super().__init__(out, checkpoint, rom=rom)
        self.scenes = {}
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]

    def pad(self, steps, name):
        for step in steps:
            if step == ".":
                self.p.tick(120, render=True, sound=False)
            elif step == "B":
                self.p.button("b", delay=40)
                self.p.tick(120, render=True, sound=False)
            else:
                self.p.button(BUTTONS[step], delay=1)
                self.p.tick(28, render=True, sound=False)
        image = self.p.screen.image
        assert image.size == (160, 144)
        path = self.out / f"{len(self.scenes) + 1:02d}-{name}.png"
        image.save(path)
        self.scenes[name] = {
            "file": path.name,
            "pad": steps,
            "frame": self.p.frame_count,
            "sha256": sha256(path.read_bytes()).hexdigest(),
            "page": self.page,
            "context": self.u("ref"),
            "tab": self.u("tab"),
            "row": self.u("cursor"),
            "cash": self.r("cash"),
            "shift": self.r("turn"),
            "quarter": self.read("Hours", self.hours_base, "quarter"),
            "stock": {good: self.r("inventory", E[good])
                      for good in ("CINDER", "SALT", "GLASS", "COIL")},
        }

    def resume(self):
        self.pad("a.", "return-ticket")
        self.pad("a.", "street")
        self.pad("aa", "exchange")
        start = self.scenes["exchange"]
        assert (start["cash"], start["shift"], start["quarter"]) == (32, 20, 0), start
        assert start["stock"] == {"CINDER": 9, "SALT": 0, "GLASS": 3, "COIL": 0}, start

    def restored(self, earlier, later):
        keys = ("page", "context", "tab", "row")
        assert all(self.scenes[earlier][key] == self.scenes[later][key] for key in keys), (
            self.scenes[earlier], self.scenes[later]
        )

    def unchanged(self, earlier, later):
        keys = ("cash", "shift", "quarter", "stock")
        assert all(self.scenes[earlier][key] == self.scenes[later][key] for key in keys), (
            self.scenes[earlier], self.scenes[later]
        )


def glass_comparison(game):
    game.resume()
    game.pad("ddd", "glass-row")
    game.pad("ad", "sell-lot")
    game.pad("ar", "two-glass-quote")
    game.pad("b", "sell-lot-return")
    game.restored("sell-lot", "sell-lot-return")
    game.pad("dd", "review-quay-work")
    game.pad("a", "quay-quote")
    game.pad("b", "quay-return")
    game.restored("review-quay-work", "quay-return")
    game.pad("d", "compare-freight")
    game.pad("a", "freight-office")
    game.pad("a.", "freight-terms")
    game.pad("a.", "shift-definition")
    assert game.scenes["shift-definition"]["page"] == "MANUAL"
    game.pad("b.", "shift-definition-return")
    game.restored("freight-terms", "shift-definition-return")
    game.pad("b", "freight-terms-return")
    game.restored("freight-office", "freight-terms-return")
    game.pad("d", "express-row")
    game.pad("a.", "express-quote")
    game.pad("b", "express-return")
    game.restored("express-row", "express-return")
    game.pad("b", "compare-freight-return")
    game.restored("compare-freight", "compare-freight-return")
    game.pad("b", "glass-row-return")
    game.restored("glass-row", "glass-row-return")
    game.pad("errrdddarada", "metallurgy-held-exit-origin")
    assert game.scenes["metallurgy-held-exit-origin"]["page"] == "TECHNIQUE"
    game.pad("B", "metallurgy-held-exit")
    game.restored("street", "metallurgy-held-exit")
    for name in game.scenes.keys() - {"return-ticket", "street"}:
        game.unchanged("exchange", name)


def coil_and_quay(game):
    game.resume()
    game.pad("errrddd", "workshop-recipes-row")
    game.pad("a", "glass-recipe")
    game.pad("d", "tonic-recipe")
    game.pad("ur", "coil-recipe")
    game.pad("ad", "metallurgy-required")
    game.pad("a", "metallurgy")
    game.pad("da", "patent-quote")
    game.pad("a", "patent-receipt")
    game.pad("a.", "patent-reading")
    game.pad("bbb", "make-one")
    game.unchanged("exchange", "patent-quote")
    patent = game.scenes["patent-receipt"]
    assert (patent["cash"], patent["shift"], patent["quarter"]) == (12, 20, 1), patent
    game.pad("a", "coil-quote")
    game.pad("b", "coil-cancel")
    game.restored("make-one", "coil-cancel")
    game.unchanged("make-one", "coil-cancel")
    game.pad("aa", "coil-made")
    game.pad("b", "coil-recipe-return")
    game.restored("coil-recipe", "coil-recipe-return")
    made = game.scenes["coil-recipe-return"]
    assert (made["cash"], made["shift"], made["quarter"]) == (8, 20, 3), made
    assert made["stock"] == {"CINDER": 8, "SALT": 0, "GLASS": 2, "COIL": 1}, made
    game.pad("b", "workshop-recipes-return")
    game.restored("workshop-recipes-row", "workshop-recipes-return")
    game.pad("bddddd", "coil-lot-row")
    game.pad("ad", "coil-sell")
    game.pad("a", "coil-sell-quote")
    game.pad("b", "coil-sell-cancel")
    game.restored("coil-sell", "coil-sell-cancel")
    game.unchanged("coil-sell", "coil-sell-cancel")
    game.pad("dd", "quay-row")
    game.pad("a", "quay-quote")
    game.pad("a.", "quay-signed")
    game.restored("quay-row", "quay-signed")
    signed = game.scenes["quay-signed"]
    assert (signed["cash"], signed["shift"], signed["quarter"]) == (18, 21, 3), signed
    assert signed["stock"] == made["stock"], signed
    game.pad("a", "quay-balance")
    game.pad("bd", "compare-coil")
    game.pad("aa.", "coil-freight-terms")
    game.pad("bdddddd", "waybill-row")
    game.pad("a.r", "waybill-terms")
    game.pad("a.", "waybill-terms-reading")
    game.pad("bb", "waybill-row-return")
    game.restored("waybill-row", "waybill-row-return")
    game.pad("b", "compare-coil-return")
    game.restored("compare-coil", "compare-coil-return")
    game.pad("b", "coil-lot-row-return")
    game.restored("coil-lot-row", "coil-lot-row-return")
    game.unchanged("quay-signed", "coil-lot-row-return")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    assert args.rom.with_suffix(".noi").is_file(), "Use the ROM with its adjacent .noi symbols"
    save = CHECKPOINT.read_bytes()
    evidence = {
        "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
        "checkpoint_sha256": sha256(save).hexdigest(),
        "pyboy": version("pyboy"),
        "routes": {},
    }
    for journey in (glass_comparison, coil_and_quay):
        game = TradeReplay(args.out / journey.__name__, args.rom, save)
        try:
            journey(game)
        finally:
            game.p.stop(save=False)
            evidence["routes"][journey.__name__] = game.scenes
            (args.out / "observed.json").write_text(json.dumps(evidence, indent=2) + "\n")
    assert CHECKPOINT.read_bytes() == save
    print(f"ONO-272 passed. LCD captures and state at {args.out}")


if __name__ == "__main__":
    main()
