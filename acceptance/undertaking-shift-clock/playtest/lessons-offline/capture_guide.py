#!/usr/bin/env python3
"""Match the Field Edition's five browser screenshot crops."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import sync_playwright


def crop(page, anchor, out, crop_height=None):
    bounds = anchor.bounding_box()
    assert bounds is not None
    if crop_height is not None:
        bounds["height"] = crop_height
    page.screenshot(path=out, clip=bounds, animations="disabled")


def guide_panel(page, frame, out):
    frame.locator("#files").click()
    dialog = frame.locator("dialog[open]")
    dialog.wait_for()
    frame.locator("#close").evaluate("button => button.blur()")
    export = frame.locator("#export").bounding_box()
    top = dialog.bounding_box()["y"]
    crop(page, dialog, out, export["y"] + export["height"] - top + 9)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lesson", type=Path, required=True)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--chromium", type=Path, required=True)
    parser.add_argument("--save", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    lesson_url = args.lesson.resolve().as_uri()
    campaign_url = args.campaign.resolve().as_uri()

    with sync_playwright() as playwright, TemporaryDirectory(dir=out, prefix="profile-") as profile:
        context = playwright.chromium.launch_persistent_context(
            profile, executable_path=str(args.chromium),
            args=["--single-process", "--in-process-gpu", "--no-zygote"],
            headless=True, offline=True, viewport={"width": 1050, "height": 1000},
            device_scale_factor=2,
        )
        context.route(re.compile(r"^https?://"), lambda route: route.abort())
        page = context.new_page()
        page.goto(lesson_url + "#the-widows-claim")
        card = page.locator("#the-widows-claim")
        card.screenshot(path=out / "lesson-card-05.png", animations="disabled")
        card.get_by_role("button", name="Play lesson The widow’s claim").click()
        frame = page.locator("#session-frame iframe").element_handle().content_frame()
        frame.wait_for_function('document.querySelector("#notice")?.textContent === ""')
        modal = page.locator("#lesson-player[open]")
        frame.evaluate("async () => {await document.fonts.ready;}")
        header = frame.locator("main > header").bounding_box()
        clip_height = header["y"] + header["height"] + 7 - modal.bounding_box()["y"]
        crop(page, modal, out / "lesson-session-controls-05-print.png", clip_height)
        guide_panel(page, frame, out / "lesson-guide-05-print.png")
        assert frame.locator("#save-status").text_content() == "Lesson copy · Shift 13"

        page.goto(campaign_url)
        page.wait_for_function('document.querySelector("#notice")?.textContent === ""')
        page.set_viewport_size({"width": 750, "height": 950})
        # Keep the original 4x toolbar width and include the main player controls.
        toolbar = page.locator("main > header")
        toolbar_box = toolbar.bounding_box()
        assert toolbar_box["width"] == 642, toolbar_box
        page.screenshot(path=out / "book-button-1.png", clip=toolbar_box, animations="disabled")

        source = args.campaign.read_text(encoding="utf-8")
        (prefix,) = re.findall(r"const version=7, storageKey='([^']+)'\+version;", source)
        key = f"{prefix}7"
        encoded = b64encode(args.save.read_bytes()).decode("ascii")
        page.evaluate("([key, encoded])=>localStorage.setItem(key, encoded)", [key, encoded])
        page.reload()
        page.wait_for_function('document.querySelector("#notice")?.textContent === ""')
        guide_panel(page, page, out / "campaign-guide-title-print.png")
        assert page.locator("#export").is_enabled()
        assert page.locator("#import").is_enabled()
        context.close()

    report = {}
    for item in sorted(out.glob("*.png")):
        with Image.open(item) as im:
            report[item.name] = {"size": list(im.size), "sha256": sha256(item.read_bytes()).hexdigest()}
    (out / "plates.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
