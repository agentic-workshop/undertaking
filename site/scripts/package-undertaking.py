#!/usr/bin/env python3
"""Stage the existing browser player and a qualified cartridge for Sites."""

import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

SITE = Path(__file__).resolve().parents[1]
PREVIEW = SITE.parent / "mine/tools/preview"
sys.path.insert(0, str(PREVIEW))

import serve


def stage_player(rom, evidence):
    replay = evidence / "integration/native-replay.json"
    model = evidence / "model/manifest.json"
    telemetry = serve.telemetry_metadata(rom, replay)
    model_data = serve.read_verified_model(telemetry, replay, model)
    states = json.loads(model_data)["machines"]["MINE_FSM_MODE"]["states"]
    telemetry["has_field_guide"] = states.get("MINE_MODE_CODEX", {}).get("value") == 5

    generated = SITE / ".generated"
    generated.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=generated) as temporary:
        player = Path(temporary) / "player"
        player.mkdir()
        for file in sorted(PREVIEW.iterdir()):
            if file.is_file() and file.suffix in {".html", ".css", ".js", ".json"}:
                name = "play.html" if file.name == "index.html" else file.name
                shutil.copyfile(file, player / name)
        for directory in ("js", "css"):
            shutil.copytree(serve.DEFAULT_RUNTIME / directory, player / directory)
        shutil.copyfile(SITE / "THIRD_PARTY_NOTICES.txt", player / "THIRD_PARTY_NOTICES.txt")
        shutil.copyfile(rom, player / "current.gbc")
        (player / "telemetry.json").write_text(json.dumps(telemetry) + "\n", encoding="utf-8")
        (player / "state-model.json").write_bytes(model_data)

        destination = generated / "player"
        if destination.exists():
            shutil.rmtree(destination)
        player.rename(destination)

    print(f"Packaged Undertaking ROM {telemetry['rom_sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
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
