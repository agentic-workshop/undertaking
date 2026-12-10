"""Run the cartridge qualification replays, or verify their existing receipts."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


TOOLS = Path(__file__).resolve().parent
MINE = TOOLS.parents[1]


def load(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--evidence", type=Path, default=MINE / "build/playtest")
    parser.add_argument("--check-existing", action="store_true")
    args = parser.parse_args()
    identity = hashlib.sha256(args.rom.read_bytes()).hexdigest()
    common = ["--rom", str(args.rom), "--expected-sha256", identity]
    functional = args.evidence / "integration"
    stress = args.evidence / "stress"
    recording = functional / "native-replay.json"
    verification = functional / "independent-input-verification.json"
    if not args.check_existing:
        subprocess.run([sys.executable, TOOLS / "native.py", *common, "--out", functional], check=True)
        subprocess.run([sys.executable, TOOLS / "verify_input.py", recording,
                        "--rom", args.rom, "--report", verification], check=True)
        subprocess.run([sys.executable, TOOLS / "stress.py", *common, "--out", stress], check=True)

    session = load(recording)
    replay = load(verification)
    load_test = load(stress / "stress-results.json")
    performance = session["performance"]
    timings = [tap["first_pixel_change_frames"] for tap in performance["pad_taps"]
               if tap["first_pixel_change_frames"] is not None]
    checks = {
        "ROM identity": identity == session["rom"]["sha256"] == replay["rom_sha256"] == load_test["rom"]["sha256"],
        "fixed-input recording identity": hashlib.sha256(recording.read_bytes()).hexdigest() == replay["input_record_sha256"],
        "functional state assertions": session["first_failure"] is None and replay["result"] == "pass",
        "model agreement": bool(session["model"]["observed"]) and not session["model"]["sampled_unmapped"],
        "all camera offsets": session["camera_offsets_observed"] == list(range(49)),
        "camera VBlank latch": bool(session["camera_register_updates"]) and all(
            item["settled_frame_delay"] <= 1 for item in session["camera_register_updates"]),
        "active tick pacing": performance["observed"]["active_interval_p95_pass"],
        "visible input response": bool(timings) and max(timings) <= 6,
        "native OAM budget": performance["observed"]["oam_budgets_pass"],
        "capacity stress": bool(load_test["verdicts"]) and all(load_test["verdicts"].values()),
    }
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return int(not all(checks.values()))


if __name__ == "__main__":
    sys.exit(main())
