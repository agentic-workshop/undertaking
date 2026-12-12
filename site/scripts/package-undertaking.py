#!/usr/bin/env python3
"""Stage the existing browser player and a qualified cartridge for Sites."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

SITE = Path(__file__).resolve().parents[1]
PREVIEW = SITE.parent / "mine/tools/preview"
sys.path.insert(0, str(PREVIEW))

import serve


@contextmanager
def staged():
    """Replace only the generated player, once the staged files pass their checks."""
    generated = SITE / ".generated"
    generated.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=generated) as temporary:
        player = Path(temporary) / "player"
        player.mkdir()
        shutil.copyfile(SITE / "THIRD_PARTY_NOTICES.txt", player / "THIRD_PARTY_NOTICES.txt")
        yield player
        destination = generated / "player"
        if destination.exists():
            shutil.rmtree(destination)
        player.rename(destination)


def stage_campaign():
    # Use the reviewed cartridge, never an untracked developer build. The
    # House player contains the emulator and handles its own battery files.
    release = SITE.parent / "acceptance/undertaking-codex/release/49da9ceb"
    kit = json.loads((release / "checks/kit.json").read_text())
    rom = release / "undertaking.gbc"
    digest = sha256(rom.read_bytes()).hexdigest()
    if digest != kit["files"][rom.name] or not digest.startswith(release.name):
        raise ValueError("Campaign cartridge does not match the reviewed release")
    with staged() as player:
        shutil.copyfile(SITE / "campaign.ico", player / "favicon.ico")
        page = player / "play.html"
        subprocess.run(
            ["node", "house/pack.mjs", "--campaign", "--input", rom, "--output", page],
            cwd=SITE.parent / "mine", check=True,
        )
        if sha256(page.read_bytes()).hexdigest() != kit["files"]["Undertaking.html"]:
            raise ValueError("Campaign player differs from the reviewed offline HTML")
    print(f"Packaged House campaign {digest}")


def stage_player(rom, evidence):
    replay = evidence / "integration/native-replay.json"
    model = evidence / "model/manifest.json"
    telemetry = serve.telemetry_metadata(rom, replay)
    model_data = serve.read_verified_model(telemetry, replay, model)
    states = json.loads(model_data)["machines"]["MINE_FSM_MODE"]["states"]
    telemetry["has_field_guide"] = states.get("MINE_MODE_CODEX", {}).get("value") == 5

    with staged() as player:
        for file in sorted(PREVIEW.iterdir()):
            if file.is_file() and file.suffix in {".html", ".css", ".js", ".json"}:
                name = "play.html" if file.name == "index.html" else file.name
                shutil.copyfile(file, player / name)
        for directory in ("js", "css"):
            shutil.copytree(serve.DEFAULT_RUNTIME / directory, player / directory)
        shutil.copyfile(rom, player / "current.gbc")
        (player / "telemetry.json").write_text(json.dumps(telemetry) + "\n", encoding="utf-8")
        (player / "state-model.json").write_bytes(model_data)

    print(f"Packaged Undertaking ROM {telemetry['rom_sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", action="store_true", help="Build the pinned House playtest")
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.campaign:
        if args.rom or args.evidence:
            parser.error("--campaign uses its own reviewed ROM and evidence.")
        try:
            stage_campaign()
        except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
            parser.error(f"Could not package the campaign: {error}")
        return
    if (args.rom is None) != (args.evidence is None):
        parser.error("Provide --rom and --evidence together for a different build.")

    rom = args.rom or serve.ROM
    evidence = args.evidence or serve.default_acceptance(rom)
    try:
        stage_player(rom, evidence)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(f"Could not package cartridge {rom} using evidence at {evidence}: {error}")


if __name__ == "__main__":
    main()
