#!/usr/bin/env python3
"""Compare the Exchange on two CGB cores from the same signed Reach deed.

Build the observer as in acceptance/undertaking-reach/cores/README.md.
Run this script with sound.so boot.vmem --out DIR. An existing orders.py
run can be supplied with --pyboy DIR. Use --evidence DIR to select the
location for the small summary and unscaled screenshots.
"""
from argparse import ArgumentParser
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "undertaking-reach/cores")]
import audit
import evidence
import orders
import playtest


# Both harbor scenes animate the same two sets of highlights. These
# coordinates come from skyFlecks in mine/campaign/art/vignettes.mjs.
# The final palette may quantize a fleck to its background colour.
FLECKS = {(18, 30), (19, 30), (20, 30), (62, 29), (121, 33), (144, 31),
          (36, 34), (95, 31), (96, 31), (97, 31), (98, 31), (110, 27)}
PHOTOS = {
    "surplus": ("counter-0", "quote-0", "receipt-0", "after-sales", "ledger"),
    "purchase": ("quote-1", "refusal-1"),
    "overshoot": ("after-repeats",),
    "overbuy": ("after-repeats",),
    "controls": ("warning-tonic",),
}


def monitored(folder, rom, library, boot):
    """Keep the same controller script and observe the CGB-E independently."""
    lib = ct.CDLL(str(library.resolve()))
    samples = {}

    class Observer(playtest.Run):
        def advance(self, frames):
            # The diagnostics in HouseVideo only become valid after it
            # initializes. The CPU and video write observers remain live.
            if self.p.frame_count == 200:
                self.p.tick(frames)
            else:
                super().advance(frames)

        def capture(self, name):
            super().capture(name)
            if name == "restored":
                self.p.live = self.p.frame_count

        def key(self, button, *args, **kwargs):
            self.p.stage = f"{self.page} {button}"
            return super().key(button, *args, **kwargs)

        def stop(self):
            record, battery = super().stop()
            samples[self.out.name] = self.p.observation
            (folder / "monitor.json").write_text(json.dumps(samples, indent=2) + "\n")
            audit.check(self.p.observation)
            return record, battery

    def start(*args, **kwargs):
        return audit.Monitored(lib, boot, *args, **kwargs)

    with patch.object(playtest, "PyBoy", start), patch.object(orders, "Run", Observer):
        result = orders.qualify(folder, rom)
    del result["pyboy"]
    result.update(sameboy="1.0.5 CGB-E", monitor_sha256=playtest.digest(library),
                  boot_sha256=audit.BOOT_HASH)
    (folder / "counter.json").write_text(json.dumps(result, indent=2) + "\n")
    return result, samples


def compare(native, other, dest, result, samples):
    py = evidence.read(other / "counter.json")
    metadata = ("rom_sha256", "symbols_sha256", "deed_sha256", "seed", "opening")
    for key in metadata:
        assert result[key] == py[key], key
    a, b = (evidence.read(d / "pad.json") for d in (native, other))
    assert a.keys() == b.keys() == samples.keys()
    (dest / "screens").mkdir(parents=True, exist_ok=True)
    cases, photos = {}, []
    exact, animated = 0, 0
    for name, route in a.items():
        peer = b[name]
        x, y = result["tests"][name], py["tests"][name]
        assert x["final"] == y["final"]
        assert x["rows_checked"] == y["rows_checked"]
        assert route["journal_records"] == peer["journal_records"]
        assert [press[1:] for press in route["pad"]] == [press[1:] for press in peer["pad"]]
        assert route["captures"].keys() == peer["captures"].keys()
        differences = {}
        for stem, frame in route["captures"].items():
            pair = peer["captures"][stem]
            assert frame["page"] == pair["page"]
            key = Path(name) / (stem + ".png")
            for path, item in ((native / key, frame), (other / key, pair)):
                assert playtest.digest(path) == item["sha256"]
            changes = np.any(audit.rgb555(native / key) != audit.rgb555(other / key), axis=2)
            row, col = np.where(changes)
            if len(row):
                assert frame["page"] in ("GOOD", "MARKET") and set(zip(col, row)) <= FLECKS, key
                animated += 1
                differences[stem] = len(row)
            else:
                exact += 1
            if stem in PHOTOS.get(name, ()):
                target = Path("screens") / f"{name}-{stem}.png"
                copyfile(native / key, dest / target)
                photos.append(dict(path=target.as_posix(), sha256=frame["sha256"],
                                   page=frame["page"], cash=frame["cash"],
                                   shift=frame["turn"], harbor_pixels=len(row)))
        cases[name] = dict(sameboy_frames=route["frames"], pyboy_frames=peer["frames"],
                           presses=len(route["pad"]), lowest_sp=samples[name]["lowest_sp"],
                           ink_rows=x["rows_checked"], widest_text=x["widest_text"],
                           journals=route["journal_records"], harbor_differences=differences)
    assert len(photos) == sum(map(len, PHOTOS.values()))
    summary = {k: result[k] for k in (*metadata, "sameboy", "boot_sha256", "monitor_sha256")}
    summary.update(pyboy=py["pyboy"], totals=evidence.totals(list(samples.values())),
                   sameboy_pad_sha256=playtest.digest(native / "pad.json"),
                   pyboy_pad_sha256=playtest.digest(other / "pad.json"),
                   matched_rgb555=exact, animated_harbor=animated,
                   lots=dict(sameboy=result["comparison"]["lots"], pyboy=py["comparison"]["lots"]),
                   balances={name: result["tests"][name]["final"]
                             for name in ("surplus", "purchase", "overshoot", "overbuy")},
                   cases=cases, screens=photos)
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("PASS", summary["totals"]["frames"], "SameBoy frames,", exact, "exact LCDs,",
          animated, "harbor animation differences,", summary["totals"]["stack_reserve"], "bytes spare")


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions for cartridge checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("observer", type=Path)
    parser.add_argument("vmem", type=Path)
    parser.add_argument("--rom", type=Path, default=playtest.ROM)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pyboy", type=Path)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    boot = bytes.fromhex(args.vmem.read_text())
    assert len(boot) == 2048 and sha256(boot).hexdigest() == audit.BOOT_HASH
    args.out = args.out.resolve()
    other = args.pyboy or args.out / "pyboy"
    if not args.pyboy:
        orders.qualify(other, args.rom)
    native = args.out / "sameboy"
    result, samples = monitored(native, args.rom, args.observer, boot)
    compare(native, other, args.evidence or args.out / "evidence", result, samples)


if __name__ == "__main__":
    main()
