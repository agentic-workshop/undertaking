#!/usr/bin/env python3
"""Open the extracted play kit in offline Chromium. Compare practice 06 with PyBoy."""
from argparse import ArgumentParser
from base64 import b64decode
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile
from PIL import Image
from playwright.sync_api import expect, sync_playwright
from practice import signed_shift, stage, verify_copy, WATCH, PRACTICE
from smoke import CLOCK, Pilot, Letterpress, digest


def unpack(path, out):
    # Read only this edition's fixed kit names. Never unpack device saves in place.
    kit = out / "Undertaking"
    kit.mkdir()
    expected = {"Undertaking.html", "undertaking.gbc", "Undertaking-Power-Menu.pdf",
                "Before-the-Fungus.mp4", "START-HERE.txt"}
    expected.update("Practice/" + row[0] for row in PRACTICE)
    with ZipFile(path) as z:
        assert sorted(z.namelist()) == sorted("Undertaking/" + name for name in expected | {"SHA256SUMS"})
        assert z.testzip() is None
        sums = z.read("Undertaking/SHA256SUMS").decode().splitlines()
        assert len(sums) == len(expected)
        for line in sums:
            fingerprint, filename = line.split("  ")
            expected.remove(filename)
            blob = z.read("Undertaking/" + filename)
            assert digest(blob) == fingerprint
            dest = kit / filename
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(blob)
    assert not expected
    shifts = [signed_shift((kit / "Practice" / r[0]).read_bytes()) for r in PRACTICE]
    assert shifts == [r[2] for r in PRACTICE]
    html = (kit / "Undertaking.html").read_bytes()
    embedded = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert embedded and b64decode(embedded[1], validate=True) == (kit / "undertaking.gbc").read_bytes()
    return kit, shifts


def compare_image(expected, image):
    # Compare five bits per colour channel, for all 23040 LCD pixels.
    with Image.open(expected) as reference, Image.open(BytesIO(image)) as captured:
        assert reference.size == captured.size == (160, 144)
        a = reference.convert("RGB").tobytes()
        b = captured.convert("RGB").tobytes()
    return sum(any((a[n+c] ^ b[n+c]) & 248 for c in range(3)) for n in range(0, len(a), 3))


def play(page, kit, out, route, report):
    lens = f"{route['scale']}x"
    game = Pilot(page, out, None, report)
    url = (kit / "Undertaking.html").resolve().as_uri()
    page.on("pageerror", lambda exc: report["page_errors"].append(str(exc)))
    page.on("request", lambda req: report["external_requests"].append(req.url) if req.url != url else None)
    page.goto(url)
    game.boot()
    before = game.storage()
    game.open_guide()
    with page.expect_file_chooser() as chooser:
        game.control("import").click()
    chooser.value.set_files(kit / "Practice" / "06-Before-the-Fungus.sav")
    expect(game.control("transfer")).to_contain_text("Open a copy of shift 5?")
    game.control("replace").click()
    game.boot()
    clock = 200
    held = set()
    todo = {}
    keys = {"a": "z", "b": "x", "left": "ArrowLeft", "down": "ArrowDown"}
    for frame, button in route["controller"]:
        todo.setdefault(frame, {})["press"] = [keys[b] for b in button.split("+")]
        todo.setdefault(frame + 4, {})["release"] = True
    for label, sample in route["captures"].items():
        todo.setdefault(sample["frame"], {}).setdefault("captures", []).append(label)
    matches = report["comparisons"][lens] = {}
    for frame, task in sorted(todo.items()):
        game.advance(frame - clock)
        clock = frame
        if task.get("release"):
            for key in sorted(held):
                page.keyboard.up(key)
            held.clear()
        for label in task.get("captures", []):
            png = game.snap(lens + "-" + label)
            reference = WATCH / lens / (label + ".png")
            matches[label] = compare_image(reference, png)
        for key in task.get("press", ()):
            page.keyboard.down(key)
            held.add(key)
    assert not held and before == game.storage()


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to test the kit.")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--kit", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path, help="New empty folder")
    ap.add_argument("--face", type=Path, help="Matching face.h for all eight copy and restore checks")
    ap.add_argument("--chromium", type=Path, help="Optional headless Chromium binary")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data = json.loads((WATCH / "report.json").read_text())
    kit, shifts = unpack(args.kit, args.out)
    assert digest((kit / "undertaking.gbc").read_bytes()) == data["rom_sha256"]
    assert digest((kit / "Practice/06-Before-the-Fungus.sav").read_bytes()) == data["journal_sha256"]
    record = dict(rom_sha256=data["rom_sha256"], kit_sha256=digest(args.kit.read_bytes()),
                  player_sha256=digest((kit / "Undertaking.html").read_bytes()), signed_shifts=shifts,
                  screens={}, comparisons={}, external_requests=[], page_errors=[], verdict="fail")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium, args=[
                "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND"])
            record["chromium"] = browser.version
            if args.face:
                font = Letterpress(args.face)
                # All kit members were checked before this point. stage() checks
                # existing files against the original journals and never overwrites.
                entries = {"manifest": []}
                stage(kit, entries)
                route_files = entries["manifest"]
                assert len(route_files) == len(PRACTICE)
                record["resumes"] = route_files
                for i, (entry, case) in enumerate(zip(route_files, PRACTICE)):
                    assert entry["path"] == "Practice/" + case[0] and shifts[i] == entry["shift"]
                    verify_copy(browser, (kit / "Undertaking.html").resolve().as_uri(),
                                kit, font, record, entry, case[-1], route_files[i-1], route_files[i-2])
                assert all(e["offline_resume"] == "pass" and e["prior_storage_unchanged"]
                           for e in route_files)
            for route in data["restored"]:
                context = browser.new_context(offline=True, service_workers="block")
                context.add_init_script(CLOCK)
                try:
                    play(context.new_page(), kit, args.out, route, record)
                finally:
                    context.close()
            browser.close()
        print(record["comparisons"])
        assert not record["external_requests"] and not record["page_errors"]
        assert all(not any(m.values()) for m in record["comparisons"].values())
        record["verdict"] = "pass"
    finally:
        (args.out / "kit-qa.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
