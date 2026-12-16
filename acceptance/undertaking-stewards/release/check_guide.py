#!/usr/bin/env python3
"""Verify the final field guide, navigation, cartridge images and PDF rendering."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image
from pypdf import PdfReader
from guide import NAMES, PDF_NAME


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(pdf, evidence, render):
    data = json.loads(pdf.with_suffix(".json").read_text())
    assert data["pdf_sha256"] == digest(pdf)
    assert data["rom_sha256"] == digest(evidence / "undertaking.gbc")
    doc = PdfReader(pdf)
    n = len(NAMES)
    assert len(doc.pages) == len(doc.outline) == data["pages"] == n
    assert data["rom_sha256"][:8] in doc.metadata.subject
    assert doc.metadata.title == "Undertaking Build 002 | Controller & Field Guide"
    assert [doc.get_destination_page_number(item) for item in doc.outline] == list(range(n))
    assert [item.title for item in doc.outline] == [f"{i:02d}   {name}" for i, name in enumerate(NAMES, 1)]
    clocks = {f"clock/lens-3-tick-{tick:02}.png" for tick in (1, 16, 32, 48, 64)}
    must_include = {"title/title.png", "arrival/51A7/first-arrival.png", "keeper/01-keeper.png",
                    "lending/practice-maturity/after-collection.png",
                    "patrol/safer-mining/service-offers-patrols-and-permanent-works.png",
                    "instruction/standing/one-project-modes.png", "instruction/standing/standing-modes.png",
                    "journeys/nine-bells-first-income/reopen-the-paid-note.png",
                    "journeys/fund-patrol-after-vault/compare-pay-chest.png",
                    "journeys/red-abbey-payroll-strike/abbey-arrears-quote.png",
                    "blind/steward/fit-drill.png", "blind/steward/three-posted-drills.png"}
    assert (must_include | clocks) <= data["frames"].keys()
    for name, expected in data["frames"].items():
        path = evidence / name
        assert digest(path) == expected, name
        with Image.open(path) as image:
            assert image.size == ((24, 24) if name in clocks else (160, 144)), name
    lookup = {page.indirect_reference.idnum: i for i, page in enumerate(doc.pages, 1)}
    lesson_terms = {
        22: ("automatically after four shifts", "Eberl repaid $37", "Profit $11", "$51 from other sources", "$8 in bills"),
        29: ("press Right for Protection", "Hire patrol $12"),
        30: ("Permanent works and gear", "Pay chest vault $18"),
        34: ("Safer mining", "shallow, well-lit routes", "Service & patrols", "press Right for Protection"),
    }
    destinations = {}
    words = 0
    for i, page in enumerate(doc.pages, 1):
        text = " ".join(page.extract_text().split())
        words += len(text.split())
        assert "BUILD 002" in text and not any(v in text for v in ("BUILD 001", "DRAFT", "—", ";", "blocks Wage court")), i
        for term in lesson_terms.get(i, ()):
            assert term in text, (i, term)
        targets = []
        for ref in page.get("/Annots", []):
            link = ref.get_object()
            assert link["/Subtype"] == "/Link"
            x, y, x2, y2 = map(float, link["/Rect"])
            assert 0 <= x < x2 <= page.mediabox.width and 0 <= y < y2 <= page.mediabox.height
            targets.append(lookup[link["/Dest"][0].idnum])
        expected = list(range(2, n + 1)) if i == 1 else []
        if i == 25:
            expected.extend([10, 14, 18, 20, 23, 17, 21, 22])
        if i == 26:
            expected.extend([5, 6, 7, 8, 9, 10, 11, 14, 17, 24])
        expected.append(1)
        if i != 25:
            expected.append(25)
        if i != 1:
            expected.append(i - 1)
        expected.append(i + 1 if i < n else 1)
        assert targets == expected, (i, targets, expected)
        destinations[i] = targets
    render.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-r", "96", pdf, render / "p"], check=True)
    contact = None
    for i in range(n):
        if i % 12 == 0:
            contact = Image.new("RGB", (4 * 276, 3 * 375), "#d9ccb4")
        with Image.open(render / f"p-{i+1:02}.png") as img:
            assert img.size == (720, 984), img.size
            assert img.convert("L").getextrema()[0] < 45
            img.thumbnail((270, 369))
            contact.paste(img, ((i % 4) * 276 + 3, (i % 12 // 4) * 375 + 3))
        if (i + 1) % 12 == 0 or i == n - 1:
            if i == n - 1 and n % 12:
                contact = contact.crop((0, 0, min(n % 12, 4) * 276, ((n % 12 + 3) // 4) * 375))
            contact.save(render / f"contact-{i//12+1}.png")
    return dict(verdict="pass", rom_sha256=data["rom_sha256"], pdf_sha256=data["pdf_sha256"],
                rendered=n, words=words, outlines=n, dial_crops=len(clocks),
                full_lcds=len(data["frames"])-len(clocks), links=sum(map(len, destinations.values())),
                destinations=destinations)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--render", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions")
    result = check(args.folder / PDF_NAME, args.evidence, args.render)
    (args.folder / "guide-check.json").write_text(json.dumps(result, indent=2)+"\n")
    print(f'PASS {result["rendered"]} pages, {result["words"]} words, {result["full_lcds"]} LCDs, '
          f'{result["dial_crops"]} clock images and {result["links"]} links')
