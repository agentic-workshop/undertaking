#!/usr/bin/env python3
"""Verify the published guide, its internal destinations, and each cited LCD image."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from PIL import Image
from pypdf import PdfReader
from guide import NAMES, PDF_NAME, PRACTICE_PAGE


def check(release):
    pdf = release / PDF_NAME
    metadata = json.loads(pdf.with_suffix(".json").read_text())
    build = json.loads((release / "bundle.json").read_text())
    assert metadata["pdf_sha256"] == sha256(pdf.read_bytes()).hexdigest()
    assert metadata["rom_sha256"] == build["rom_sha256"] == sha256(
        (release / "undertaking.gbc").read_bytes()).hexdigest()
    dials = {f"clock/lens-3-tick-{tick:02}.png" for tick in (1, 16, 32, 48, 64)}
    witnesses = {
        "title/title.png",
        "arrival/51A7/first-arrival.png",
        "story/ride-for-credit/fitting-quote.png",
        "keeper/01-keeper.png",
        "station/09-discounted-petition.png",
        "machine/3x/tower-needs-hand.png",
        "core/appointment/works-appointment-review.png",
    }
    assert (dials | witnesses).issubset(metadata["frames"])
    with ZipFile(release / (build["build"] + "-checks.zip")) as proof:
        for rel, hashcode in metadata["frames"].items():
            frame = proof.read("Checks/" + rel)
            assert sha256(frame).hexdigest() == hashcode
            expected = (24, 24) if rel in dials else (160, 144)
            assert Image.open(BytesIO(frame)).size == expected, rel
    with ZipFile(release / (build["build"] + ".zip")) as kit:
        assert kit.read("Undertaking/" + pdf.name) == pdf.read_bytes()
    book = PdfReader(pdf)
    n = len(book.pages)
    assert len(book.outline) == metadata["pages"] == n == len(NAMES) == 26
    assert [book.get_destination_page_number(obj) for obj in book.outline] == list(range(n))
    assert [obj.title for obj in book.outline] == [f"{i:02d}   {name}" for i, name in enumerate(NAMES, 1)]
    assert build["rom_sha256"][:8] in book.metadata.subject and "DRAFT" not in book.metadata.subject
    assert book.metadata.title == "Undertaking Build 001 | Controller & Field Guide"
    destinations = {}
    words = 0
    pages = {p.indirect_reference.idnum: i for i, p in enumerate(book.pages, 1)}
    for i, page in enumerate(book.pages, 1):
        text = " ".join(page.extract_text().split())
        assert text and all(old not in text for old in ("DRAFT", "Menu layout", "Take command", "Power Menu", "—", ";"))
        words += len(text.split())
        links = []
        for link in page.get("/Annots", []):
            a = link.get_object()
            assert a["/Subtype"] == "/Link"
            x1, y1, x2, y2 = (float(d) for d in a["/Rect"])
            assert 0 <= x1 < x2 <= page.mediabox.width and 0 <= y1 < y2 <= page.mediabox.height
            target = pages[a["/Dest"][0].idnum]
            links.append(target)
        expected = list(range(2, n+1)) if i == 1 else []
        if i == PRACTICE_PAGE:
            expected.extend([10, 14, 18, 20, 23, 17, 21, 22])
        if i == n:
            expected.extend([5, 6, 7, 8, 9, 10, 11, 14, 17, 24])
        expected.append(1)
        if i != PRACTICE_PAGE:
            expected.append(PRACTICE_PAGE)
        if i != 1:
            expected.append(i-1)
        expected.append(i+1 if i < n else 1)
        assert links == expected, (i, links, expected)
        destinations[i] = links

    with TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-png", "-r", "72", str(pdf), str(Path(tmp) / "p")], check=True)
        images = sorted(Path(tmp).glob("p-*.png"))
        assert len(images) == n
        for path in images:
            with Image.open(path) as im:
                assert im.size == (540, 738) and im.convert("L").getextrema()[0] < 45
    return dict(verdict="pass", rom_sha256=metadata["rom_sha256"], pdf_sha256=metadata["pdf_sha256"],
                rendered=n, words=words, outlines=len(book.outline), dial_crops=len(dials),
                full_lcds=len(metadata["frames"])-len(dials),
                links=sum(map(len, destinations.values())), destinations=destinations)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    p = ArgumentParser(description=__doc__)
    p.add_argument("--release", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    data = check(args.release)
    args.out.write_text(json.dumps(data, indent=2) + "\n")
    print(f"PASS {data['rendered']} pages, {data['full_lcds']} LCDs, "
          f"{data['dial_crops']} dial crops and {data['links']} links")
