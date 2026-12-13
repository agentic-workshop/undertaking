#!/usr/bin/env python3
"""Verify the isolated Pit Books HTML with offline Chromium and ordinary inputs."""

from argparse import ArgumentParser
from base64 import b64decode, b64encode
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from player_test import BUILD, CLOCK, advance, export, lcd, open_tab, screen, sha, validate_slot

ORIGIN = "https://offline.invalid/"
KEY = "undertaking.journal.5"
CONTROL = {"a": ("z", "A"), "b": ("x", "B"), "right": ("ArrowRight", "Right"),
           "left": ("ArrowLeft", "Left"), "down": ("ArrowDown", "Down"),
           "up": ("ArrowUp", "Up"), "start": ("Enter", "Start"), "select": ("Shift", "Select")}


def press(page, button, touch=False):
    key, label = CONTROL[button]
    if touch:
        page.get_by_role("button", name=label, exact=True).tap()
    else:
        page.keyboard.press(key)


def visit_picker(page, scene, index, touch=False, output=None):
    canvas = page.locator("canvas")
    for _ in range(index):
        press(page, "right", touch)
        page.evaluate("() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
    assert scene["title"] in canvas.get_attribute("aria-label")
    assert f"Shift {scene['turn']} House ${scene['cash']}" in canvas.get_attribute("aria-label")
    if output:
        canvas.screenshot(path=output / f"{scene['slug']}-picker.png")
    press(page, "b", touch)
    page.wait_for_function("canvas => canvas.getAttribute('aria-label').includes('story.')",
                           arg=canvas.element_handle())
    assert scene["goal"] in canvas.get_attribute("aria-label")
    if output:
        canvas.screenshot(path=output / f"{scene['slug']}-guide.png")
    press(page, "a", touch)
    page.wait_for_function("!!window.draw")
    assert page.locator("#notice").text_content() == ""


def diagnostics(page, report):
    page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
    page.on("request", lambda request: report["external_requests"].append(request.url)
            if not request.url.startswith("file:") else None)
    page.on("console", lambda message: report["console_errors"].append(message.text)
            if message.type == "error" else None)


def open_picker(context, html, report):
    page = context.new_page()
    page.set_default_timeout(10000)
    page.route(ORIGIN, lambda route: route.fulfill(content_type="text/html", body="<html></html>"))
    page.goto(ORIGIN)
    diagnostics(page, report)
    page.evaluate(CLOCK)
    page.set_content(html)
    page.wait_for_function("!document.querySelector('#notice').textContent")
    return page


def download(page, scene, turn):
    book = page.locator("#files")
    book.click()
    assert page.locator("#save-status").text_content() == f"{scene['title']} · Shift {turn}"
    assert page.locator("#import").is_hidden() and page.locator("#rollback").is_hidden()
    assert page.locator("#visit-route > li").all_text_contents() == scene["steps"]
    result = page.locator("#visit-result")
    assert result.is_hidden()
    page.locator("#visit-spoilers summary").click()
    assert result.is_visible() and result.text_content() == scene["result"]
    page.locator("#visit-spoilers summary").click()
    data = export(page)
    page.evaluate("""() => {
      window.guideClosed=false;
      document.querySelector('dialog').addEventListener('close',()=>window.guideClosed=true,{once:true});
    }""")
    page.locator("#close").click()
    page.wait_for_function("window.guideClosed && document.hasFocus()")
    return data


def compare_lcd(page, scene, run, native, output):
    # Keep the input schedule exact. Record a one-frame LCD latch difference if found.
    captures = run["captures"]
    eyes = {}
    for label, capture in captures.items():
        for offset in (-1, 0, 1):
            eyes[f"{label}:{offset}"] = {"frame": capture["frame"] + offset}
    route = dict(run, captures=eyes)
    readback = page.evaluate("route => replay(route,route.frames+1,true)", route)
    record = {}
    for label, capture in captures.items():
        reference = (native / scene["slug"] / f"{label}.png").read_bytes()
        assert sha(reference) == capture["sha256"]
        target = lcd(reference)
        for offset in (0, -1, 1):
            bio = b64decode(readback[f"{label}:{offset}"])
            if lcd(bio) == target:
                record[label] = {"offset": offset, "rgb555_sha256": sha(target)}
                break
        else:
            actual = b64decode(readback[f"{label}:0"])
            (output / f"{scene['slug']}-{label}-mismatch.png").write_bytes(actual)
            raise AssertionError((scene["slug"], label, capture["frame"], sha(lcd(actual)), sha(target)))
    return record


def touch_lcd(page, slug, run, label, native, start):
    end = run["captures"][label]["frame"]
    now = start
    for frame, button in run["pad"]:
        if frame >= end:
            break
        if frame >= start:
            advance(page, frame - now)
            press(page, button, touch=True)
            now = frame
    advance(page, end - now)
    actual = lcd(screen(page))
    expected = lcd((native / slug / (label + ".png")).read_bytes())
    assert actual == expected and page.url.startswith("file:"), (slug, label)
    return sha(actual), end


def check_local_file(browser, html_path, scenes, runs, native, output, report):
    resumes, tonic_receipts = {}, {}
    with browser.new_context(offline=True, service_workers="block", has_touch=True,
                             is_mobile=True, viewport={"width": 390, "height": 844}) as context:
        context.add_init_script(CLOCK)
        for index, scene in enumerate(scenes):
            slug = scene["slug"]
            run = runs[slug]
            page = context.new_page()
            diagnostics(page, report)
            page.goto(html_path.resolve().as_uri())
            page.wait_for_function("!document.querySelector('#notice').textContent")
            if index == 0:
                page.screenshot(path=output / "touch-picker.png")
            visit_picker(page, scene, index, touch=True)
            resumes[slug], restored = touch_lcd(page, slug, run, "restored", native, 0)
            # The paired cold title and first screen look alike. Their first
            # receipts prove the touch picker really loaded the selected save.
            if "order_observations" in run:
                tonic_receipts[slug], _ = touch_lcd(page, slug, run, "after-one", native, restored)
            page.close()
            print(f"Pass {slug} direct-file touch resume", flush=True)
    report["local_touch_cold_resumes"] = resumes
    report["local_touch_tonic_one_shift"] = tonic_receipts


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=Path, default=HERE / "Saved-shifts.html")
    parser.add_argument("--build", type=Path, default=BUILD)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chromium")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    scenes = json.loads((HERE / "scenes.json").read_text())
    native = json.loads((args.native / "native.json").read_text())
    player = args.player.read_text()
    stock = (args.build / "Undertaking.html").read_text()
    rom = (args.build / "undertaking.gbc").read_bytes()
    for html in (player, stock):
        payloads = re.findall(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
        assert len(payloads) == 1 and b64decode(payloads[0], validate=True) == rom
    assert sha(rom) == native["rom_sha256"]
    sources = {s["slug"]: (ROOT / s["save"]).read_bytes() for s in scenes}
    storage = {KEY: b64encode(sources["red-abbey"]).decode(),
               KEY + ".previous": b64encode(sources["council"]).decode()}
    state = {"origins": [{"origin": ORIGIN.rstrip("/"), "localStorage":
                         [{"name": key, "value": value} for key, value in storage.items()]}]}
    report = dict(player_sha256=sha(player.encode()), stock_sha256=sha(stock.encode()),
                  rom_sha256=sha(rom), symbols_sha256=native["symbols_sha256"],
                  playwright=version("playwright"), pyboy=native["pyboy"],
                  external_requests=[], page_errors=[], console_errors=[], visits={})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        report["chromium"] = browser.version
        with browser.new_context(offline=True, service_workers="block", storage_state=state,
                                 viewport={"width": 1280, "height": 800}) as context:
            witness = open_tab(context, stock, report)
            witness.evaluate("() => {window.writes=[];addEventListener('storage',e=>writes.push(e.key))}")
            for index, scene in enumerate(scenes):
                slug, turn = scene["slug"], scene["turn"]
                page = open_picker(context, player, report)
                assert page.title() == "Undertaking · Pit Books saved shifts"
                assert page.locator("#export").is_disabled()
                if index == 0:
                    for button, target in (("left", scenes[-1]), ("right", scene)):
                        press(page, button)
                        page.wait_for_function("title => document.querySelector('canvas').ariaLabel.startsWith(title + ' ')",
                                               arg=target["title"])
                        page.evaluate("() => new Promise(resolve=>requestAnimationFrame(resolve))")
                    report["picker_wrap"] = True
                    page.screenshot(path=args.out / "desktop-picker.png")
                visit_picker(page, scene, index, output=args.out)
                source = download(page, scene, turn)
                assert source == sources[slug] and sha(source) == scene["save_sha256"]
                run = native["visits"][slug]
                matched = compare_lcd(page, scene, run, args.native, args.out)
                report["visits"][slug] = {"turn": turn, "source_sha256": sha(source), "lcd": matched}
                if turn == 0:
                    changed = download(page, scene, 4)
                    assert changed == (args.native / slug / "signed.sav").read_bytes()
                    validate_slot(changed, 0, 0, 5)
                    validate_slot(changed, 1, 4, 5)
                    report["visits"][slug]["resigned_sha256"] = sha(changed)
                else:
                    assert download(page, scene, turn) == source
                assert page.evaluate("Object.fromEntries(Object.entries(window.localStorage))") == storage
                assert witness.evaluate("window.writes") == []
                page.close()
                print(f"Pass {slug} in offline Chromium", flush=True)
            assert witness.evaluate("Object.fromEntries(Object.entries(window.localStorage))") == storage
        check_local_file(browser, args.player, scenes, native["visits"],
                         args.native, args.out, report)
    assert not report["external_requests"] and not report["page_errors"] and not report["console_errors"], report
    report["stock_storage_unchanged"] = True
    (args.out / "browser.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
