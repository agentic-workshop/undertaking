"""Replay Build 001 evidence from repository-root paths and archived pad inputs."""

import argparse
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from pyboy import PyBoy


BASELINE = Path(__file__).resolve().parent
ROOT = BASELINE.parents[2]
RELEASE = ROOT / "acceptance/undertaking-edition/release"
LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"
ROM_SHA = "7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c"
SYMBOL_SHA = "953f637e5cca57edc0672854da81d49cc3f8a2b0b2e3a05e3c7deb6b02b473ef"
PRACTICE_CHAINS = (
    ("01-before", "02-work", "03-return"),
    ("11-equipped", "12-equipped-away", "13-equipped-return", "14-equipped-verify"),
)
SIMULATION_CASES = {
    "a-spare-hand-0-natural": "a-spare-hand",
    "a-spare-hand-2-natural": "a-spare-hand",
    "a-spare-hand-4-no-wage-long": "a-spare-hand",
    "a-spare-hand-2-bid-no-wage-long": "a-spare-hand",
    "two-quiet-watches-2-natural": "two-quiet-watches",
    "two-quiet-watches-2-funded-bid-no-wage-long": "two-quiet-watches",
    "orphan-hill-2": "two-quiet-watches",
    "orphan-hill-5": "two-quiet-watches",
    "orphan-hill-6": "two-quiet-watches",
    "dormant-red": "two-quiet-watches",
    "renew-after-dry": "a-spare-hand",
}


def digest(data):
    return sha256(data).hexdigest()


def replay(rom, battery, pad, photos, last_frame):
    """Advance an independent emulator using only inputs, framebuffer and SRAM."""
    actions = dict(pad)
    assert len(actions) == len(pad)
    boy = PyBoy(BytesIO(rom), window="null", sound_emulated=False, ram_file=BytesIO(battery))
    boy.set_emulation_speed(0)
    output = BytesIO()
    try:
        for frame in sorted(actions.keys() | photos.keys() | {last_frame}):
            if frame > boy.frame_count:
                boy.tick(frame - boy.frame_count, True, False)
            for label, data in photos.get(frame, ()):
                expected = Image.open(BytesIO(data)).convert("RGBA")
                assert expected.size == (160, 144), label
                assert boy.screen.image.convert("RGBA").tobytes() == expected.tobytes(), label
            if frame in actions:
                boy.button(actions[frame], delay=4)
    finally:
        boy.stop(save=True, ram_file=output)
    return output.getvalue(), len(actions), sum(map(len, photos.values()))


def player(rom):
    with ZipFile(RELEASE / "Undertaking-Build-001-7ff2f4da.zip") as kit:
        practice = kit.read("Undertaking/Practice/07-Red-Abbey.sav")
    inputs = images = saves = 0
    with ZipFile(BASELINE / "controller-replay.zip") as archive:
        expected_saves = json.loads(archive.read("battery-sha256.json"))
        saved = {}

        def phase_replay(phase, battery):
            tape = json.loads(archive.read(f"{phase}/pad.json"))
            assert tape["rom_sha256"] == ROM_SHA and tape["hold_frames"] == 4
            photos = defaultdict(list)
            for name, capture in tape["captures"].items():
                key = f"{phase}/{name}.png"
                data = archive.read(key)
                assert digest(data) == capture["sha256"], key
                photos[capture["frame"]].append((key, data))
            result = replay(rom, battery, tape["pad"], photos, tape["frames"])
            assert len(result[0]) == 8192 and digest(result[0]) == expected_saves[phase], phase
            return result

        for chain in PRACTICE_CHAINS:
            battery = practice
            for phase in chain:
                battery, pressed, matched = phase_replay(phase, battery)
                saved[phase] = battery
                inputs += pressed
                images += matched
                saves += 1
        _, remote_inputs, remote_images = phase_replay("15-remote-book", saved["12-equipped-away"])
        _, help_inputs, help_images = phase_replay("16-ui-notes", practice)
    return dict(inputs=inputs, identical_lcds=images, identical_batteries=saves,
                supplementary_inputs=remote_inputs + help_inputs,
                supplementary_lcds=remote_images + help_images,
                supplementary_batteries=2)


def in_person(rom):
    case = BASELINE / "in-person-nine-bells"
    battery = (LESSONS / "a-spare-hand.sav").read_bytes()
    tape = json.loads((case / "pad.json").read_text())
    report = json.loads((case / "report.json").read_text())
    photos = defaultdict(list)
    for path in sorted(case.glob("*.png")):
        photos[report[path.stem]["frame"]].append((str(path.name), path.read_bytes()))
    _, pressed, matched = replay(rom, battery, tape, photos, report["after"]["frame"])
    return dict(inputs=pressed, identical_lcds=matched)


def simulation(rom):
    inputs = images = 0
    fixtures = {
        "a-spare-hand": "693b6ae3b29008b4bdc39762be555172cda60149dd884303e4921d5c2cf316f6",
        "two-quiet-watches": "0756482734980c05e615650a70068c0d309710f3dc10d1f0f6eabeabe733c913",
    }
    with ZipFile(BASELINE / "simulation-replay.zip") as archive:
        paths = archive.namelist()
        for case, fixture in SIMULATION_CASES.items():
            battery = (LESSONS / (fixture + ".sav")).read_bytes()
            assert digest(battery) == fixtures[fixture], fixture
            tape = json.loads(archive.read(f"{case}/pad.json"))
            report = json.loads(archive.read(f"{case}/report.json"))
            photos = defaultdict(list)
            for key in paths:
                if not key.startswith(case + "/") or not key.endswith(".png"):
                    continue
                name = Path(key).stem
                if name in report:
                    photos[report[name]["frame"]].append((key, archive.read(key)))
            assert photos, case
            _, pressed, matched = replay(
                rom, battery, tape, photos, max(snapshot["frame"] for snapshot in report.values())
            )
            inputs += pressed
            images += matched
    return dict(cases=len(SIMULATION_CASES), inputs=inputs, identical_lcds=images)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("controller", "simulation", "all"), default="all")
    args = parser.parse_args()
    rom = (RELEASE / "undertaking.gbc").read_bytes()
    assert digest(rom) == ROM_SHA
    assert digest((RELEASE / "undertaking.noi").read_bytes()) == SYMBOL_SHA
    result = {"rom_sha256": ROM_SHA, "symbols_sha256": SYMBOL_SHA}
    if args.suite in ("controller", "all"):
        result["controller"] = player(rom)
    if args.suite in ("simulation", "all"):
        result["simulation"] = simulation(rom)
        result["in_person"] = in_person(rom)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
