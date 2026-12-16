#!/usr/bin/env python3
"""Replay the protection and family trials on the second emulator, frame for frame."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright
from verify_player import (ROOT, Letterpress, digest, file_under, key_schedule, lcd_compare,
                           open_journal, player, read, verify_replay)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evidence


def protection(browser, uri, font, out, report, base):
    run = read(base / "patrol/report.json")["runs"]["safer-mining"]
    fixture = file_under(ROOT, run["checkpoint"])
    assert digest(fixture.read_bytes()) == run["checkpoint_sha256"]
    # Run.key in campaign/playtest.py records the down frame and releases
    # the button four frames later. A picture precedes input at its frame.
    tape = [dict(event="tap", frame=n, button=button, hold_frames=4) for n, button in run["buttons"]]
    shots = defaultdict(list)
    for name, image in run["captures"].items():
        shots[image["frame"]].append((name, image))
    frame = 200
    assert tape[0]["frame"] == frame and max(shots) > tape[-1]["frame"]
    actions = key_schedule(tape, max(shots))
    with player(browser, uri, font, out, report) as pilot:
        assert open_journal(pilot, fixture) == 2
        for boundary in sorted(shots.keys() | actions.keys()):
            if boundary > frame:
                pilot.advance(boundary - frame)
            frame = boundary
            for name, shot in shots[boundary]:
                lcd_compare(pilot, base / "patrol/safer-mining", name,
                            {**shot, "path": name + ".png"}, {"target_context": {"page": shot["page"]}})
            for key, down in actions[boundary]:
                if down:
                    pilot.page.keyboard.down(key)
                else:
                    pilot.page.keyboard.up(key)
        assert not pilot.storage()
    report["replays"]["safer-mining"] = dict(
        controller_events=len(tape), decision_screens=len(run["captures"]), milestones=0,
        checkpoint_sha256=run["checkpoint_sha256"], passed=not report["lcd_mismatches"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--qa", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chromium", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    qa = args.qa.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    evidence.check_repayments(qa / "repayments")
    html = qa / "Undertaking.html"
    rom = evidence.digest(qa / "undertaking.gbc")
    symbols = evidence.digest(qa / "undertaking.noi")
    summary = read(qa / "repayments/report.json")
    report = dict(verdict="fail", rom_sha256=rom, symbols_sha256=symbols, html_sha256=evidence.digest(html),
                  inputs={}, lcd_pixel_format="RGB555", screens={}, replays={}, lcd_mismatches=[],
                  external_requests=[], page_errors=[], console_errors=[])
    try:
        for key in ("repayments", "patrol"):
            path = qa / key / "report.json"
            native = read(path)
            assert native["passed"] and native["rom_sha256"] == rom and native["symbols_sha256"] == symbols
            report["inputs"][key] = evidence.digest(path)
        font = Letterpress(qa / "face.h")
        with sync_playwright() as session:
            browser = session.chromium.launch(executable_path=args.chromium, args=[
                "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND"])
            try:
                report["chromium"] = browser.version
                protection(browser, html.as_uri(), font, out, report, qa)
                for name, trial in summary["runs"].items():
                    path = file_under(qa / "repayments", trial["report"])
                    verify_replay(browser, html.as_uri(), font, out, report, name, path.parent, read(path))
            finally:
                browser.close()
        for key in ("lcd_mismatches", "external_requests", "page_errors", "console_errors"):
            assert not report[key], (key, report[key])
        assert all(row["passed"] for row in report["replays"].values())
        count = sum(row["milestones"] + row["decision_screens"] for row in report["replays"].values())
        assert count == sum(row.get("comparison") == "pixel-exact" for row in report["screens"].values())
        report["pixel_exact"] = count
        report["verdict"] = "pass"
        print(f"PASS {len(report['replays'])} additional controller replays and {count} matching LCDs")
    finally:
        (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
