#!/usr/bin/env python3
"""Stage the practice journals and verify controller resume in the offline player."""

from argparse import ArgumentParser
from base64 import b64decode, b64encode
from binascii import crc_hqx
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from smoke import CLOCK, ROOT, SAVE_KEY, Letterpress, Pilot, digest


LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons"
WATCH = Path(__file__).resolve().parents[1] / "response/practice"
EXCHANGE = ("F7   Exchange", "Trade & street directory")
NINE_BELLS = ("Nine Bells", "Mine works")
PRACTICE = (
    ("01-Nine-Bells.sav", "a-spare-hand", 2, "Nine Bells", NINE_BELLS),
    ("02-Cavern-Watch.sav", "the-cavern-watch", 66, "Nine Bells", NINE_BELLS),
    ("03-Patents.sav", "a-house-patent", 16, "Saint Orra Exchange", EXCHANGE),
    ("04-Workshop.sav", "glass-for-white-stair", 20, "Saint Orra Exchange", EXCHANGE),
    ("05-Council.sav", "one-more-vote", 49, "Saint Orra Exchange", EXCHANGE),
    ("06-Before-the-Fungus.sav", "before-the-fungus", 5, "Nine Bells", NINE_BELLS),
    ("07-Red-Abbey.sav", "a-second-mine", 9, "Nine Bells", NINE_BELLS),
    ("08-Family-Loan.sav", "first-vote", 22, "Saint Orra Exchange", EXCHANGE),
)


def signed_shift(data):
    """Read the latest signed v7 slot, including a journal saved only once."""
    assert len(data) == 8192, "Expected an 8 KiB journal"
    signed = []
    for offset in (0, 4096):
        slot = data[offset:offset + 4096]
        header = slot[4080:]
        version, seq, inverse = header[2:5]
        size = int.from_bytes(header[10:12], "little")
        if not (header[:2] == b"UT" and version == 7 and seq ^ inverse == 255
                and header[9] == 0x7C and 0 < header[12] < 8 and 0 < size <= 4080):
            continue
        crc = crc_hqx(slot[:size], 0xFFFF) ^ version ^ seq
        if crc_hqx(header[7:13], crc) == int.from_bytes(header[5:7], "little"):
            signed.append((seq, int.from_bytes(header[7:9], "little")))
    assert signed, "No valid signed v7 slot"
    first = signed[0]
    last = signed[-1]
    return last[1] if 0 < (last[0] - first[0]) % 256 < 128 else first[1]


def stage(out, report):
    lessons = json.loads((LESSONS / "manifest.json").read_text(encoding="utf-8"))["lessons"]
    practice = out / "Practice"
    practice.mkdir(exist_ok=True)
    for name, lesson, shift, location, _ in PRACTICE:
        if lesson == "before-the-fungus":
            recorded = json.loads((WATCH / "report.json").read_text(encoding="utf-8"))
            source = WATCH / recorded["starter_save"]
            facts = dict(recorded["checkpoint"], journal_sha256=recorded["journal_sha256"])
        elif lesson == "first-vote":
            continuation = LESSONS / "continuation"
            route = json.loads((continuation / "controller.json").read_text())["routes"][lesson]
            source = continuation / route["checkpoint"]
            facts = dict(shift=22, quarter=0, journal_sha256=route["result"])
        else:
            source = LESSONS / "checkpoints" / f"{lesson}.sav"
            facts = lessons[lesson]
        data = source.read_bytes()
        fingerprint = digest(data)
        assert fingerprint == facts["journal_sha256"], source
        assert signed_shift(data) == facts["shift"] == shift, source

        target = practice / name
        try:
            with target.open("xb") as output:
                output.write(data)
        except FileExistsError:
            if target.read_bytes() != data:
                raise ValueError(f"Existing journal differs from the fixture: {target}")

        report["manifest"].append(dict(
            path=str(target.relative_to(out)), source=str(source.relative_to(ROOT)),
            version=7, bytes=len(data), sha256=fingerprint, shift=shift,
            quarter=facts["quarter"], location=location,
        ))


def verify_copy(browser, url, out, font, report, entry, words, previous, backup):
    path = out / entry["path"]
    shift = entry["shift"]
    storage = {
        SAVE_KEY: b64encode((out / previous["path"]).read_bytes()).decode("ascii"),
        SAVE_KEY + ".previous": b64encode((out / backup["path"]).read_bytes()).decode("ascii"),
    }
    context = browser.new_context(offline=True, service_workers="block")
    try:
        context.add_init_script(CLOCK)
        context.on("request", lambda req: report["external_requests"].append(req.url)
                   if req.url != url else None)
        page = context.new_page()
        page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
        page.goto(url)
        expect(page.locator("meta[name=rom-sha256]")).to_have_attribute(
            "content", report["rom_sha256"]
        )
        pilot = Pilot(page, out, font, report)
        pilot.boot()
        page.evaluate("saved => Object.entries(saved).forEach(([k,v]) => localStorage.setItem(k,v))",
                      storage)
        page.reload()
        pilot.boot()
        expect(pilot.control("save-status")).to_have_text(f"Saved at shift {previous['shift']}")

        pilot.open_guide()
        with page.expect_file_chooser() as choice:
            pilot.control("import").click()
        choice.value.set_files(path)
        expect(pilot.control("transfer")).to_contain_text(f"Open a copy of shift {shift}?")
        pilot.control("replace").click()
        expect(page.locator("dialog")).to_be_hidden()
        pilot.boot()
        expect(pilot.control("save-status")).to_have_text(f"Open copy · Shift {shift}")
        assert pilot.storage() == storage, f"Import changed browser storage for {path.name}"

        pilot.key("z")
        pilot.snap(path.stem + "-return-ticket", "Resume the House", f"Last entry   Shift {shift}")
        pilot.key("z", settle=120)
        pilot.snap(path.stem + "-resumed", *words)
        assert pilot.storage() == storage, f"Resume changed browser storage for {path.name}"

        # The return ticket describes the signed slot. Mail's heading uses
        # the active campaign clock, so it also detects a fallback on load.
        page.get_by_role("button", name="Select", exact=True).click()
        pilot.advance(80)
        pilot.key("z")
        for _ in range(3):
            pilot.key("ArrowDown")
        pilot.key("z")
        first = pilot.snap(path.stem + "-open-mail")
        if font.find(Image.open(BytesIO(first)), "Signed and dated") is not None:
            pilot.key("x")
        pilot.snap(path.stem + "-live-shift", f"Shift   {shift}    Latest first")

        page.reload()
        pilot.boot()
        expect(pilot.control("save-status")).to_have_text(f"Saved at shift {previous['shift']}")
        assert pilot.storage() == storage, f"Reload changed browser storage for {path.name}"
        assert digest(path.read_bytes()) == entry["sha256"], f"Staged journal changed: {path.name}"
        assert digest((ROOT / entry["source"]).read_bytes()) == entry["sha256"], entry["source"]
        entry.update(offline_resume="pass", resumed_shift=shift, prior_save_shift=previous["shift"],
                     prior_storage_unchanged=True)
    finally:
        context.close()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--face", type=Path, help="Linked face.h, defaults to the ROM's sibling")
    parser.add_argument("--chromium", type=Path, help="Alternative installed headless executable")
    parser.add_argument("--stage-only", action="store_true", help="Stage journals without opening Chromium")
    args = parser.parse_args()
    rom = args.rom.read_bytes()
    html = args.html.read_bytes()
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(rom_sha256=digest(rom), html_sha256=digest(html), manifest=[], screens={},
                  page_errors=[], external_requests=[], verdict="fail")

    try:
        embedded = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
        assert embedded and b64decode(embedded[1], validate=True) == rom, "Packed ROM differs"
        stage(args.out, report)
        if args.stage_only:
            report["verdict"] = "staged"
            print(f"Staged {len(report['manifest'])} journals in {args.out / 'Practice'}")
            return

        font = Letterpress(args.face or args.rom.with_name("face.h"))
        url = args.html.resolve().as_uri()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=args.chromium, args=[
                    "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND",
                ],
            )
            try:
                report["chromium"] = browser.version
                entries = report["manifest"]
                for i, (entry, case) in enumerate(zip(entries, PRACTICE)):
                    verify_copy(browser, url, args.out, font, report, entry, case[-1],
                                entries[i - 1], entries[i - 2])
            finally:
                browser.close()
        assert not report["external_requests"] and not report["page_errors"], report
        report["verdict"] = "pass"
        print(f"PASS {len(report['manifest'])} offline resumes, {report['rom_sha256']}")
    finally:
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
