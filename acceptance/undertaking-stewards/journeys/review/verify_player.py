#!/usr/bin/env python3
"""Import and replay Build 002 journey journals in the offline cartridge player."""

from argparse import ArgumentParser
from base64 import b64decode
from binascii import crc_hqx
from collections import defaultdict
from contextlib import contextmanager
from io import BytesIO
import json
from pathlib import Path
import re
import sys

from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "acceptance/undertaking-edition/player"))
from practice import signed_shift
from smoke import CLOCK, SAVE_KEY, Letterpress, Pilot, digest

ARCHIVES = (
    ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints",
    ROOT / "acceptance/undertaking-first-shift/lessons/continuation/checkpoints",
    ROOT / "acceptance/undertaking-hours/release/journals",
)
KEYS = {"a": "z", "b": "x", "start": "Enter", "select": "Shift",
        "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight"}
# The Nine Bells shaft view can show moving sprites and a worker's speech balloon.
# The reticle, fixed scenery outside these boxes and the entire HUD still have to match.
SHAFT_ANIMATION = ((76, 3, 81, 7), (64, 16, 71, 22), (128, 33, 136, 40),
                   (31, 50, 95, 64), (80, 62, 88, 69))
SHAFT_MAX_CHANGED_PIXELS = 640
SHAFT_ANCHORS = {"reticle_center": (81, 7, 94, 16), "hud": (0, 128, 160, 144)}


def read(path):
    return json.loads(path.read_bytes())


def file_under(folder, name):
    path = (folder / name).resolve()
    assert path.is_relative_to(folder.resolve()), f"Unexpected path in journey evidence: {name}"
    return path


def load_journeys(folder, summary):
    starts = defaultdict(list)
    for name, entry in summary["journeys"].items():
        assert re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name), name
        path = file_under(folder, entry["report"])
        detail = read(path)
        assert entry["passed"] is True and detail["passed"] is True, name
        assert detail["journey"] == name, name
        assert all(detail[key] == summary[key] for key in ("rom_sha256", "symbols_sha256", "itineraries_sha256")), name
        sha = detail["checkpoint_sha256"]
        checkpoint = detail["checkpoint"]
        if checkpoint:
            archive = file_under(ROOT, checkpoint)
            assert archive.parent in ARCHIVES and archive.suffix == ".sav", checkpoint
            assert detail["checkpoint_unchanged"] is True and digest(archive.read_bytes()) == sha, checkpoint
        else:
            assert sha is None, name
        starts[sha].append((name, path.parent, detail))
    assert starts, "No successful journey starts"
    return starts


def start_evidence(folder, detail):
    controller = read(file_under(folder, detail["controller_reports"][0]))
    assert controller["rom_sha256"] == detail["rom_sha256"]
    assert controller["journal_sha256"] == detail["checkpoint_sha256"]
    edges = controller["edges"]
    start = edges[1] if detail["checkpoint"] else edges[0]
    assert start["source_context"]["page"] == ("RESUME" if detail["checkpoint"] else "TITLE")
    return start["target_context"]


def visible_start(pilot, name, state, imported):
    lines = [line.strip() for line in state["lines"] if line.strip()]
    page = state["page"]
    # Match fixed labels as well as the balance or another journal-specific line.
    if page == "TOWN":
        phrases = ("F7   Exchange", "Trade & street directory", next(x for x in lines if x.startswith("House $")))
    elif page == "MINE":
        till = next(line[line.index("Pit till "):] for line in lines if "Pit till " in line)
        phrases = (state["title"], "Mine works", till, "Service & patrols")
    elif page == "MOUNT":
        phrases = (state["title"], next(x for x in lines if "shifts left" in x), "Plan the ascent")
    elif page == "ORIGIN" and not imported:
        phrases = ("A NEW DEED", "One mine above Saint Orra.", "Sign the deed")
    else:
        raise AssertionError(f"No LCD check for starting page {page} ({name})")
    pilot.snap(name + "-start", *phrases)


def open_journal(pilot, checkpoint):
    page = pilot.page
    pilot.boot()
    assert pilot.storage() == {}, "Expected a fresh browser context"
    if checkpoint is None:
        return None

    shift = signed_shift(checkpoint.read_bytes())
    pilot.open_guide()
    with page.expect_file_chooser() as choice:
        page.get_by_role("button", name="Import .sav", exact=True).click()
    choice.value.set_files(checkpoint)
    expect(pilot.control("transfer")).to_contain_text(f"Open a copy of shift {shift}?")
    page.get_by_role("button", name="Open copy & restart", exact=True).click()
    expect(page.locator("dialog")).to_be_hidden()
    # Clear focus from the guide button so Enter can reach the joypad.
    page.locator("canvas").click()
    pilot.boot()
    expect(pilot.control("save-status")).to_have_text(f"Open copy · Shift {shift}")
    assert pilot.storage() == {}, "Opening the copy wrote browser storage"
    return shift


def open_start(pilot, name, checkpoint):
    shift = open_journal(pilot, checkpoint)
    pilot.key("z")
    if shift is None:
        return
    pilot.snap(name + "-return-ticket", "Resume the House", f"Last entry   Shift {shift}")
    pilot.key("z", settle=120)
    assert pilot.storage() == {}, f"Opening the copy wrote browser storage: {name}"


def lcd_compare(pilot, folder, label, native, edge):
    """Compare native and browser LCD at the same settled controller boundary."""
    path = file_under(folder, native["path"])
    assert digest(path.read_bytes()) == native["sha256"], path
    assert label not in pilot.report["screens"], label
    actual = Image.open(BytesIO(pilot.snap(label))).convert("RGB")
    with Image.open(path) as image:
        expected = image.convert("RGB")
    assert expected.size == actual.size == (160, 144), label
    # Compare cartridge RGB555 channels. This tolerates differences in how
    # the emulators expand the same 5-bit channel to an 8-bit sample.
    rgb555 = [sample & 0xF8 for sample in range(256)] * 3
    diff = ImageChops.difference(actual.point(rgb555), expected.point(rgb555))
    bounds = diff.getbbox()
    result = pilot.report["screens"][label]
    state = edge["target_context"]
    result.update(native_sha256=native["sha256"], page=state["page"], comparison="pixel-exact")
    if bounds:
        rgb = diff.tobytes()
        changed = sum(bool(r | g | b) for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3]))
        result.update(differing_pixels=changed, difference_bounds=bounds)
        live = state.get("adjacent", {})
        if (state["page"] == "FIELD" and state["active"] == 0 and live.get("working")
                and live.get("reticle") == [10, 4, 0]):
            allowed_area = sum((right - left) * (bottom - top) for left, top, right, bottom in SHAFT_ANIMATION)
            result.update(animation_regions=SHAFT_ANIMATION, maximum_differing_pixels=SHAFT_MAX_CHANGED_PIXELS,
                          static_pixels_checked=160 * 144 - allowed_area, reticle=live["reticle"])
            anchors_match = all(diff.crop(box).getbbox() is None for box in SHAFT_ANCHORS.values())
            for region in SHAFT_ANIMATION:
                diff.paste((0, 0, 0), region)
            if changed <= SHAFT_MAX_CHANGED_PIXELS and anchors_match and diff.getbbox() is None:
                result.update(comparison="static-field-pixels", verified_regions=SHAFT_ANCHORS)
                return
        result["comparison"] = "mismatch"
        pilot.report["lcd_mismatches"].append(label)


def key_schedule(pad, end_frame):
    actions = defaultdict(list)
    for event in pad:
        frame, kind, key = event["frame"], event["event"], KEYS[event["button"]]
        if kind == "tap":
            release = frame + event["hold_frames"]
            assert frame < release <= end_frame, event
            actions[frame].append((key, True))
            actions[release].append((key, False))
        else:
            assert kind in ("press", "release"), event
            actions[frame].append((key, kind == "press"))
    return actions


def replay_tape(pilot, name, folder, detail, session, controller, checkpoint):
    shift = open_journal(pilot, checkpoint)
    number = session["number"]
    pad = [event for event in detail["pad"] if event["session"] == number]
    edges = controller["edges"]
    last = edges[-1]
    end_frame = last["frame"] + last["elapsed_frames"]
    destinations = {edge["pad_events"][-1] + 1: edge for edge in edges}
    captures = defaultdict(list)

    def capture(index, label, native):
        if index in destinations:
            edge = destinations[index]
            frame = edge["frame"] + edge["elapsed_frames"]
            captures[frame].append((label, native, edge))

    for step in detail["steps"]:
        if "witness" in step:
            witness = step["witness"]
            capture(witness["pad_index"], Path(witness["path"]).stem, witness)
        capture(step["next_input"], step["id"], step["lcd"])
    frame = session["boot_frame"]
    assert frame == pad[0]["frame"] == 200, f"Unexpected initial frame in {name}"
    assert edges[0]["target_context"]["page"] == ("ORIGIN" if shift is None else "RESUME"), name
    ticket = edges[0]["frame"] + edges[0]["elapsed_frames"]
    actions = key_schedule(pad, end_frame)
    keyboard, pressed = pilot.page.keyboard, set()
    for boundary in sorted(actions.keys() | captures.keys() | {ticket}):
        if boundary > frame:
            pilot.advance(boundary - frame)
        frame = boundary
        if frame == ticket:
            label = f"{name}-tape-{number}-opening"
            if shift is None:
                pilot.snap(label, "A NEW DEED", "Sign the deed")
            else:
                pilot.snap(label, "Resume the House", f"Last entry   Shift {shift}")
        for label, native, edge in captures[frame]:
            lcd_compare(pilot, folder, f"{name}-{label}", native, edge)
        for key, down in actions[frame]:
            assert down != (key in pressed), (name, frame, key, down)
            if down:
                keyboard.down(key)
                pressed.add(key)
            else:
                keyboard.up(key)
                pressed.remove(key)
    assert not pressed, (name, pressed)
    return len(pad), sum(map(len, captures.values()))


def signed_slots(data):
    """Retain only signed journal content. Unwritten SRAM varies by emulator."""
    assert len(data) == 8192
    slots = {}
    for start in (0, 4096):
        header = data[start + 4080:start + 4096]
        version, sequence, inverse = header[2:5]
        size = int.from_bytes(header[10:12], "little")
        if not (header[:2] == b"UT" and version == 7 and sequence ^ inverse == 255
                and header[9] == 0x7C and 0 < size <= 4080 and 0 < header[12] < 8):
            continue
        payload = data[start:start + size]
        crc = crc_hqx(header[7:13], crc_hqx(payload, 0xFFFF) ^ version ^ sequence)
        if crc == int.from_bytes(header[5:7], "little"):
            slots[start] = header + payload
    assert slots, "Expected at least one valid signed journal slot"
    return slots


def export_journal(pilot, name, folder, session):
    native = file_under(folder, session["saved_battery"]).read_bytes()
    assert digest(native) == session["saved_sha256"], session
    shift = signed_shift(native)
    expect(pilot.control("save-status")).to_have_text(f"Saved at shift {shift}")
    pilot.open_guide()
    with pilot.page.expect_download() as exported:
        pilot.page.get_by_role("button", name="Export .sav", exact=True).click()
    download = exported.value
    assert download.suggested_filename == "undertaking-hours.sav"
    path = pilot.out / f"{name}-tape-{session['number']}.sav"
    download.save_as(path)
    data = path.read_bytes()
    storage = pilot.storage()
    assert storage.keys() == {SAVE_KEY} and b64decode(storage[SAVE_KEY], validate=True) == data, name
    slots = signed_slots(data)
    assert slots == signed_slots(native), (name, "signed browser slots differ from the native save")
    return path, [digest(slot) for slot in slots.values()]


@contextmanager
def player(browser, uri, font, out, report):
    context = browser.new_context(offline=True, service_workers="block")
    try:
        context.add_init_script(CLOCK)
        context.on("request", lambda request: report["external_requests"].append(request.url)
                   if request.url != uri else None)
        context.route(re.compile(r"^(?:https?|wss?)://"), lambda route: route.abort())
        page = context.new_page()
        page.set_default_timeout(7000)
        page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
        page.on("console", lambda event: report["console_errors"].append(event.text)
                if event.type == "error" else None)
        page.goto(uri)
        expect(page.locator('meta[name="rom-sha256"]')).to_have_attribute("content", report["rom_sha256"])
        expect(page.locator("#build-label")).to_have_text("Build 002")
        pilot = Pilot(page, out, font, report)
        yield pilot
        expect(pilot.control("notice")).to_have_text("")
    finally:
        context.close()


def verify_start(browser, uri, font, out, report, group):
    name, _, detail = group[0]
    checkpoint = file_under(ROOT, detail["checkpoint"]) if detail["checkpoint"] else None
    with player(browser, uri, font, out, report) as pilot:
        open_start(pilot, name, checkpoint)
        for goal, folder, journey in group:
            state = start_evidence(folder, journey)
            visible_start(pilot, goal, state, checkpoint is not None)
        report["starts"].append(dict(checkpoint=detail["checkpoint"], sha256=detail["checkpoint_sha256"],
                                     journeys=[goal for goal, _, _ in group], passed=True))
        if checkpoint:
            assert digest(checkpoint.read_bytes()) == detail["checkpoint_sha256"], checkpoint
    print(f"PASS {checkpoint.name if checkpoint else 'blank cartridge'}", flush=True)


def verify_replays(browser, uri, font, out, report, starts):
    for group in starts.values():
        for name, folder, detail in group:
            verify_replay(browser, uri, font, out, report, name, folder, detail)


def verify_replay(browser, uri, font, out, report, name, folder, detail):
    original = file_under(ROOT, detail["checkpoint"]) if detail["checkpoint"] else None
    checkpoint = original
    native_sha = browser_sha = detail["checkpoint_sha256"]
    sessions, event_count, capture_count = [], 0, 0
    mismatch_count = len(report["lcd_mismatches"])
    for session, file in zip(detail["sessions"], detail["controller_reports"], strict=True):
        controller = read(file_under(folder, file))
        sha = digest(checkpoint.read_bytes()) if checkpoint else None
        assert sha == browser_sha and native_sha == session["battery_sha256"] == controller["journal_sha256"], (
            name, session)
        assert controller["rom_sha256"] == detail["rom_sha256"] and controller["session"] == session["number"]
        source = "blank" if checkpoint is None else "archive" if checkpoint == original else "browser-export"
        boot = dict(number=session["number"], source=source, journal_sha256=sha, native_journal_sha256=native_sha)
        with player(browser, uri, font, out, report) as pilot:
            events, captures = replay_tape(pilot, name, folder, detail, session, controller, checkpoint)
            if "saved_battery" in session:
                checkpoint, slot_hashes = export_journal(pilot, name, folder, session)
                native_sha = session["saved_sha256"]
                browser_sha = digest(checkpoint.read_bytes())
                boot.update(export=checkpoint.name, export_sha256=browser_sha, signed_slot_sha256=slot_hashes)
            else:
                assert pilot.storage() == {}, f"Unexpected browser save during {name}"
                # An independent comparison opens the original archive in a fresh context.
                checkpoint = original
                native_sha = browser_sha = detail["checkpoint_sha256"]
        sessions.append(boot)
        event_count += events
        capture_count += captures
    milestones = len(detail["steps"])
    witnesses = sum("witness" in step for step in detail["steps"])
    assert event_count == len(detail["pad"]) and capture_count == milestones + witnesses, name
    passed = len(report["lcd_mismatches"]) == mismatch_count
    report["replays"][name] = dict(passed=passed, controller_events=event_count, milestones=milestones,
                                   decision_screens=witnesses, boots=sessions)
    print(f"{'PASS' if passed else 'FAIL'} replay {name}", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--journeys", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--chromium", type=Path)
    parser.add_argument("--face", type=Path, help="Linked face.h, defaults to the HTML's sibling")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    args.out.mkdir(parents=True, exist_ok=True)
    html = args.html.read_bytes()
    summary = read(args.journeys / "summary.json")
    report = dict(verdict="fail", rom_sha256=summary["rom_sha256"], html_sha256=digest(html),
                  itineraries_sha256=summary["itineraries_sha256"], lcd_pixel_format="RGB555",
                  screens={}, starts=[], replays={}, lcd_mismatches=[],
                  external_requests=[], page_errors=[], console_errors=[])
    try:
        assert summary["passed"] is True, "Unsuccessful native journey summary"
        embedded = re.findall(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
        assert len(embedded) == 1 and digest(b64decode(embedded[0], validate=True)) == summary["rom_sha256"], (
            "Player's embedded ROM differs from the native journey ROM")
        starts = load_journeys(args.journeys, summary)
        font = Letterpress(args.face or args.html.with_name("face.h"))
        with sync_playwright() as session:
            browser = session.chromium.launch(executable_path=args.chromium, args=[
                "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND",
            ])
            try:
                report["chromium"] = browser.version
                uri = args.html.resolve().as_uri()
                for group in starts.values():
                    verify_start(browser, uri, font, args.out, report, group)
                verify_replays(browser, uri, font, args.out, report, starts)
            finally:
                browser.close()
        for error in ("lcd_mismatches", "external_requests", "page_errors", "console_errors"):
            assert not report[error], (error, report[error])
        assert report["replays"].keys() == summary["journeys"].keys(), "Missing browser journeys"
        report["verdict"] = "pass"
        milestones = sum(result["milestones"] for result in report["replays"].values())
        witnesses = sum(result["decision_screens"] for result in report["replays"].values())
        print(f"PASS {len(starts) - int(None in starts)} imported journals, {int(None in starts)} blank start, "
              f"{len(summary['journeys'])} journey starts, {milestones} milestones and {witnesses} witnesses across "
              f"{len(report['replays'])} replays")
    finally:
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
