"""Replay the blind Six Coats route from an untouched checkpoint."""

import argparse
import hashlib
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops
from pyboy import PyBoy

INPUTS = (
    "10",  # 000
    "a 80",  # 001
    "a 80",  # 002
    "b",  # 003
    "30",  # 004
    "b 36",  # 005
    "b 30 r 30",  # 006
    "r r r r r r r r 8",  # 007
    "s 25",  # 008
    "d d a 20",  # 009
    "33",  # 010
    "b 32 b 32 x 32",  # 011
    "d d a 40",  # 012
    "r 14",  # 013
    "r 14",  # 014
    "l 8 l 8 a 30",  # 015
    "b 32 u 10",  # 016
    "a 32",  # 017
    "d a 32",  # 018
    "d a 32",  # 019
    "a 32",  # 020
    "b 32 d a 32",  # 021
    "b 32 d a 32",  # 022
    "a 32",  # 023
    "a 40",  # 024
    "d a 32",  # 025
    "b 25 b 30 b 30",  # 026
    "a 32",  # 027
    "b 32 b 32 x 32",  # 028
    "d d a 32",  # 029
    "a 32",  # 030
    "a 32",  # 031
    "b 32",  # 032
    "d d a 32",  # 033
    "a 32 d a 32 d a 32",  # 034
    "a 32",  # 035
    "a 32",  # 036
    "a 32",  # 037
    "d a 32",  # 038
    "40",  # 039
    "r 32",  # 040
    "b 32",  # 041
    "d a 32",  # 042
    "a 32 a 32",  # 043
    "d a 32",  # 044
    "r 32",  # 045
    "b 32 b 32 b 32 b 32",  # 046
    "x 32 r r r 32",  # 047
    "a 32",  # 048
    "d a 32",  # 049
    "a 32",  # 050
    "a 32",  # 051
    "a 32",  # 052
    "a 32 d a 32",  # 053
    "a 32",  # 054
    "a 32",  # 055
    "b 32 b 32 b 32 b 32 u 10",  # 056
    "a 32",  # 057
    "a 32 d a 32",  # 058
    "a 32",  # 059
    "d d a 32",  # 060
    "a 32 a 32",  # 061
    "d a 32",  # 062
    "a 36",  # 063
    "a 32",  # 064
    "a 32",  # 065
    "d d a 32",  # 066
    "b 32 b32 32 u a 32",  # 067
    "a 32",  # 068
    "b 32 b 32 l a 32",  # 069
    "d d a 32",  # 070
    "b 32 a 32",  # 071
    "b 32",  # 072
    "u u a 32 a 5",  # 073
    "b 10",  # 074
    "35",  # 075
    "a 32",  # 076
    "b 32 l a 32",  # 077
    "b 32 l a 32",  # 078
    "a 32 a b 40",  # 079
    "x 32 r r r r 16",  # 080
    "r 8 r 32",  # 081
    "d a 32",  # 082
    "d 32",  # 083
    "a 32",  # 084
    "b 32 r 32",  # 085
    "b 32 l 8 l 8 l 8 l 8 24 d d a 32",  # 086
    "u 10 a 32 d a 32 d a 32",  # 087
    "d d a 32",  # 088
    "d a 32",  # 089
    "30 b 32",  # 090
    "a 32 d 32",  # 091
    "a 60",  # 092
    "u a 32 d 32",  # 093
    "a 60",  # 094
    "b 32",  # 095
    "a 32",  # 096
    "d 32 a 32",  # 097
)

CAPTURES = {
    16: "saints-well-city-map",
    17: "remote-well-actions",
    20: "six-coats-rumour-and-lead",
    22: "remote-testimony-review",
    24: "dove-arrival-file-resume",
    25: "local-testimony-review",
    31: "saint-orra-journey-preview",
    32: "saint-orra-journey-cancelled",
    35: "first-testimony-record",
    44: "iron-depot-missing-salt",
    49: "remote-salt-actions",
    55: "local-exchange-salt-receipt",
    57: "local-well-investigations",
    63: "ticket-stubs-evidence-record",
    64: "ash-chapel-next-lead",
    73: "return-carriage",
    75: "saint-orra-after-back-in-transit",
    92: "return-to-casebook",
}

BUTTONS = {
    "u": "up",
    "d": "down",
    "l": "left",
    "r": "right",
    "a": "a",
    "b": "b",
    "s": "start",
    "x": "select",
}
ROM_SHA256 = "5f47102372f434cef137ad89f17bbe90999c9275e16c61726f6369621095d0fb"
CHECKPOINT_SHA256 = "f90444e77861146c5fc613ae0f7f2d221b1095ae44209b9f7a771514f9fd8a2a"
CHECKPOINT = Path("acceptance/undertaking-first-shift/lessons/checkpoints/back-from-town.sav")


def require_digest(path, expected):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}: {digest}")


def play_step(game, keys):
    for token in keys.split():
        if token.isdecimal():
            game.tick(int(token))
        else:
            frames = int(token[1:] or 1)
            game.button(BUTTONS[token[0]], delay=frames)
            game.tick(frames + 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    script_dir = Path(__file__).resolve().parent
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--workspace", type=Path, default=script_dir.parents[4])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    checkpoint = args.workspace / CHECKPOINT
    require_digest(args.rom, ROM_SHA256)
    require_digest(checkpoint, CHECKPOINT_SHA256)
    args.output.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="well-replay-", dir=args.output) as scratch:
        rom_copy = Path(scratch) / "undertaking.gbc"
        copyfile(args.rom, rom_copy)
        copyfile(checkpoint, rom_copy.with_suffix(".gbc.ram"))
        game = PyBoy(str(rom_copy), window="null", sound_emulated=False)
        try:
            game.set_emulation_speed(0)
            game.tick(120)
            for index, keys in enumerate(INPUTS):
                play_step(game, keys)
                if index not in CAPTURES:
                    continue
                filename = f"{index:03}-{CAPTURES[index]}.png"
                frame = game.screen.image.copy()
                frame.save(args.output / filename)
                with Image.open(script_dir / "lcd" / filename) as recorded:
                    if ImageChops.difference(frame.convert("RGB"), recorded.convert("RGB")).getbbox():
                        raise RuntimeError(f"Replay frame differs: {filename}")
        finally:
            game.stop(save=False)
    print(f"Verified {len(CAPTURES)} native LCD captures across {len(INPUTS)} input stages.")


if __name__ == "__main__":
    main()
