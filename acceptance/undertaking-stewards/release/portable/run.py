#!/usr/bin/env python3
"""Run the packaged Undertaking controller checks and build the player book."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
STAGE = ROOT / "mine/build/campaign-hours"
PLAYER = STAGE / "Undertaking.html"
VERIFIER = ROOT / "acceptance/undertaking-stewards/verify.py"


def checked_player():
    name = PLAYER.relative_to(ROOT).as_posix()
    lines = (ROOT / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    data = PLAYER.read_bytes()
    player_entries = [line for line in lines if line.endswith("  " + name)]
    if player_entries != [f"{sha256(data).hexdigest()}  {name}"]:
        raise ValueError(f"Packaged player checksum mismatch for {name}")
    return data


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New directory for test results")
    parser.add_argument("--browser", action="store_true", help="Also replay the journeys in Chromium")
    parser.add_argument("--chromium", type=Path, help="Optional path to a Chromium executable")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(STAGE):
        parser.error("Choose an output directory outside the packaged build")
    try:
        player = checked_player()
        args.out.mkdir(parents=True)
        (out / PLAYER.name).write_bytes(player)
    except FileExistsError:
        parser.error(f"Output already exists at {args.out}. Choose a new directory.")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    command = [sys.executable, "-B", VERIFIER, "--flows", "--out", out]
    if args.browser:
        command.append("--browser")
    if args.chromium:
        command.extend(("--chromium", args.chromium.resolve()))
    return subprocess.run(command, cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
