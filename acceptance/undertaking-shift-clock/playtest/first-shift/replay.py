#!/usr/bin/env python3
"""Run the guided 51A7 campaign on the Undertaking cartridge and export evidence."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path

from manual import export_frames
from route import Opening, Ore, Town, Cart, Abbey, Warden

STAGES = (
    ("01-first", Opening, ("boot", "first_session"), 2, "a-spare-hand"),
    ("02-ore", Ore, ("resume", "ore"), 4, "four-ore-sold"),
    ("03-town", Town, ("resume", "bread"), 7, "back-from-town"),
    ("04-cart", Cart, ("resume", "works"), 9, "fast-cart-and-coal-order"),
    ("05-abbey", Abbey, ("resume", "lease_red"), 13, "the-widows-claim"),
    ("06-warden", Warden, ("continuous",), 33, "51A7-shift-33-before-the-rite"),
)
WITNESSES = (
    ("gallery-witness", Ore, "gallery_witness", "four-ore-sold"),
    ("ward-witness", Town, "ward_witness", "four-ore-sold"),
    ("title-witness", Cart, "preview_title", "fast-cart-and-coal-order"),
)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rom", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--through", choices=[s[0] for s in STAGES], default=STAGES[-1][0])
    args = cli.parse_args()
    args.out.mkdir(parents=True)
    saves = args.out / "checkpoints"
    saves.mkdir()
    ram = None
    report = {"rom": sha256(args.rom.read_bytes()).hexdigest(),
              "symbols": sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
              "pyboy": version("pyboy"), "stages": {}}
    for name, cls, methods, journal, save in STAGES:
        game = cls(args.out / name, args.rom, ram)
        try:
            for method in methods:
                getattr(game, method)()
            assert game.r("seed") == 0x51A7 and game.r("turn") == journal, game.dump()
        except BaseException:
            game.p.screen.image.save(game.out / "failure.png")
            print(game.dump(), flush=True)
            (game.out / "failed-pad.json").write_text(json.dumps(game.buttons) + "\n")
            game.p.stop(save=False)
            raise
        trace, ram = game.stop()
        assert any(record["turn"] == journal for record in trace["journal_records"]), trace
        if save in game.saved:
            assert game.saved[save] == ram
        signed = {**game.saved, save: ram}
        for filename, battery in signed.items():
            (saves / (filename + ".sav")).write_bytes(battery)
        export_frames(args.out, name, game.checkpoints)
        trace["readings"] = game.checkpoints
        trace["steps"] = game.steps
        if game.orders:
            trace["field_orders"] = game.orders
        (game.out / "trace.json").write_text(json.dumps(trace, indent=2) + "\n")
        report["stages"][name] = {"presses": len(trace["pad"]), "lcds": len(game.checkpoints),
                                   "journal": journal, "sha256": sha256(ram).hexdigest(),
                                   "saves": {filename: sha256(battery).hexdigest()
                                             for filename, battery in signed.items()}}
        if name == "06-warden":
            common = ("seed", "shift", "quarter", "clock", "house_cash", "ending")
            for label, frame, fields in (
                ("warden", "05-warden-ending-spoiler", (*common, "resolve")),
                ("restored_summit", "08-summit-restored", (*common, "inventory")),
            ):
                report[label] = {field: game.checkpoints[frame][field] for field in fields}
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"PASS {name} at shift {journal}", flush=True)
        if args.through == name:
            break
    if args.through == STAGES[-1][0]:
        report["witnesses"] = {}
        for name, cls, method, source in WITNESSES:
            saved = (saves / (source + ".sav")).read_bytes()
            game = cls(args.out / name, args.rom, saved)
            try:
                getattr(game, method)()
                export_frames(args.out, name, game.checkpoints)
                branch = {"hold_frames": 4, "pad": game.buttons, "readings": game.checkpoints}
                (game.out / "trace.json").write_text(json.dumps(branch, indent=2) + "\n")
                report["witnesses"][name] = {"presses": len(game.buttons), "lcds": len(game.checkpoints)}
            finally:
                game.p.stop(save=False)
        report["manual_frame_copies"] = len(json.loads((args.out / "manual-frames.json").read_text()))
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
