"""Run the cartridge qualification replays, or verify their existing receipts."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


TOOLS = Path(__file__).resolve().parent
MINE = TOOLS.parents[1]
FEATURE_REPLAYS = ("living-strata", "defence", "minerals", "steam-and-investment", "track-and-tunnels")
OPENING_REPLAYS = {
    "undertaking": "undertaking.py",
    "undertaking-sky": "undertaking_sky.py",
}


def load(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tape_passed(path, identity, rom_identity, noi_identity):
    recording = path / "native-replay.json"
    verification = path / "independent-input-verification.json"
    verified = load(verification)
    session = load(recording)
    return (
        session["first_failure"] is None and verified["result"] == "pass"
        and session["rom"]["sha256"] == verified["rom_sha256"] == rom_identity
        and session["rom"]["noi_sha256"] == noi_identity
        and identity["input_record_sha256"] == verified["input_record_sha256"] == digest(recording)
        and identity["verification_sha256"] == digest(verification)
        and session["model"]["manifest_sha256"] == digest(path / "transition-manifest.json")
        and not session["model"]["sampled_unmapped"]
        and bool(verified["state_checkpoints"]) and bool(verified["native_images"])
        and all(digest(path / capture["file"]) == capture["sha256"] for capture in session["captures"])
    )


def feature_passed(path, rom_identity, noi_identity):
    result = load(path / "feature-results.json")
    return (
        result["feature"] == path.name and bool(result["observed"]) and result["result"] == "pass"
        and result["rom_sha256"] == rom_identity and result["noi_sha256"] == noi_identity
        and tape_passed(path, result, rom_identity, noi_identity)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--evidence", type=Path, default=MINE / "build/playtest")
    parser.add_argument("--check-existing", action="store_true")
    args = parser.parse_args()
    identity = digest(args.rom)
    common = ["--rom", str(args.rom), "--expected-sha256", identity]
    functional = args.evidence / "integration"
    stress = args.evidence / "stress"
    animation = args.evidence / "animation"
    recording = functional / "native-replay.json"
    verification = functional / "independent-input-verification.json"
    noi = args.rom.with_suffix(".noi")
    labels = noi.read_text()
    floating_panel = "DEF _mine_panel_phase " in labels
    enriched = "DEF _world_surface_buildings " in labels
    opening = "DEF _ui_title_init " in labels
    features = FEATURE_REPLAYS
    if "DEF _ui_menu_icon " in labels or opening:
        features += ("mine-field-guide",)
    if not args.check_existing:
        subprocess.run([sys.executable, TOOLS / "native.py", *common, "--out", functional], check=True)
        subprocess.run([sys.executable, TOOLS / "verify_input.py", recording,
                        "--rom", args.rom, "--report", verification], check=True)
        if floating_panel:
            subprocess.run([sys.executable, TOOLS / "animation.py", *common, "--out", animation], check=True)
            subprocess.run([sys.executable, TOOLS / "verify_input.py", animation / "native-replay.json",
                            "--rom", args.rom, "--report",
                            animation / "independent-input-verification.json"], check=True)
        subprocess.run([sys.executable, TOOLS / "stress.py", *common, "--out", stress], check=True)
        if enriched:
            subprocess.run([sys.executable, TOOLS / "enrichment.py", *common,
                            "--out", args.evidence / "features"], check=True)
        if opening:
            for feature, script in OPENING_REPLAYS.items():
                subprocess.run([sys.executable, TOOLS / script, *common,
                                "--out", args.evidence / "features" / feature], check=True)

    session = load(recording)
    replay = load(verification)
    load_test = load(stress / "stress-results.json")
    performance = session["performance"]
    def visible_timings(group, metric="first_pixel_change_frames"):
        return [tap[metric] for tap in performance["pad_taps"]
                if tap["group"] == group and tap[metric] is not None]

    field_timings = visible_timings("field")
    if opening:
        field_timings = [tap.get("first_field_response_frames") for tap in performance["pad_taps"]
                         if tap["group"] == "field"]
    panel_timings = visible_timings("panel", "first_panel_pixel_change_frames"
                                   if floating_panel else "first_pixel_change_frames")
    restart_timings = visible_timings("shift replacement")
    budget = performance["budgets"]["pad_to_visible_frames"]
    orders = session["construction_orders"]
    built = {(item["action"], item["x"], item["y"], item["charge"]) for item in orders if item["result"] == "built"}
    checks = {
        "ROM identity": identity == session["rom"]["sha256"] == replay["rom_sha256"] == load_test["rom"]["sha256"],
        "fixed-input recording identity": digest(recording) == replay["input_record_sha256"],
        "functional state assertions": session["first_failure"] is None and replay["result"] == "pass",
        "paid expansion route": {("SINK", 10, 8, 8), ("TUNNEL", 11, 8, 2), ("TUNNEL", 12, 8, 2),
                                 ("LAMP", 11, 8, 3), ("RAIL", 11, 8, 4), ("DRILL", 12, 8, 12)} <= built,
        "refused and cancelled orders": {item["result"] for item in orders if item["charge"] == 0}
                                            == {"refused", "cancelled"},
        "model agreement": bool(session["model"]["observed"]) and not session["model"]["sampled_unmapped"],
        "all camera offsets": session["camera_offsets_observed"] == list(range(49)),
        "camera VBlank latch": bool(session["camera_register_updates"]) and all(
            item["settled_frame_delay"] <= 1 for item in session["camera_register_updates"]),
        "active tick pacing": performance["observed"]["active_interval_p95_pass"],
        "visible field input response": bool(field_timings) and all(
            duration is not None and duration <= budget for duration in field_timings),
        "visible contextual panel response": bool(panel_timings) and max(panel_timings) <= budget,
        "visible shift replacement response": len(restart_timings) == 2 and max(restart_timings) <= budget,
        "native OAM budget": performance["observed"]["oam_budgets_pass"],
        "capacity stress": bool(load_test["verdicts"]) and all(load_test["verdicts"].values()),
    }
    if floating_panel:
        reveals = [tap["first_complete_matching_frame"] for tap in performance["pad_taps"]
                   if tap["kind"] == "opening"]
        focus = [tap["first_complete_matching_frame"] for tap in performance["pad_taps"]
                 if tap["kind"] == "focus"]
        reveal_budget = load_test["budgets"]["full_workload_reveal_lcd_frames"]
        checks["panel opening completion"] = bool(reveals) and all(
            duration is not None and duration <= reveal_budget for duration in reveals)
        checks["visible focus completion"] = bool(focus) and all(
            duration is not None and duration <= budget for duration in focus)
        motion = load(animation / "animation-results.json")
        motion_replay = load(animation / "independent-input-verification.json")
        motion_digest = digest(animation / "native-replay.json")
        checks["native floating panel and fixed HUD"] = (
            identity == motion["rom_sha256"] == motion_replay["rom_sha256"]
            and motion_replay["input_record_sha256"] == motion_digest
            and motion["result"] == motion_replay["result"] == "pass"
        )
    if enriched:
        noi_identity = digest(noi)
        checks["candidate symbols and transition manifest"] = (
            session["rom"]["noi_sha256"] == load_test["rom"]["noi_sha256"] == noi_identity
            and session["model"]["manifest_sha256"] == digest(functional / "transition-manifest.json")
        )
        for feature in features:
            checks[f"native feature replay {feature}"] = feature_passed(
                args.evidence / "features" / feature, identity, noi_identity)
    if opening:
        noi_identity = digest(noi)
        for feature in OPENING_REPLAYS:
            checks[f"native feature replay {feature}"] = feature_passed(
                args.evidence / "features" / feature, identity, noi_identity)
        title = args.evidence / "features" / "undertaking"
        cold = load(title / "feature-results.json")["cold_start"]
        checks["cold Start produces the same new game"] = (
            cold["matches_default_new_game"]
            and tape_passed(title / "cold-start", cold, identity, noi_identity)
        )
        sky = args.evidence / "features" / "undertaking-sky"
        result = load(sky / "feature-results.json")
        motion = result["motion"]
        trace = result["observed"]["cycle"]["consecutive_trace"]
        verified = load(sky / "independent-input-verification.json")["consecutive_cycle"]
        checks["archived native wildlife motion"] = (
            digest(sky / motion["file"]) == motion["sha256"]
            and digest(sky / trace["file"]) == trace["sha256"] == verified["trace_sha256"]
            and verified["verified_lcd_frames"] > 0 and verified["verified_gif_frames"] > 0
        )
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return int(not all(checks.values()))


if __name__ == "__main__":
    sys.exit(main())
