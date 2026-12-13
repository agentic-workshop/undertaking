#!/usr/bin/env python3
"""Check the optional Saved shifts player offline against the stock cartridge."""
from argparse import ArgumentParser
from base64 import b64decode, b64encode
import json
from pathlib import Path
import re
from shutil import which
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "browser"))
from exchange_pad import KEYS
from player_test import (BUILD, CLOCK, advance, export, key, lcd, open_tab, save_bytes,
                         screen, sha, sizes, validate_slot)

SCENES = ("lamps", "junction", "rents", "pit", "surplus", "election")
ORIGIN = "https://offline.invalid"
KEY = "undertaking.journal.5"


def encoded(data):
    return b64encode(data).decode()


def storage_state(values):
    local = [{"name": k, "value": v} for k, v in values.items()]
    return {"origins": [{"origin": ORIGIN, "localStorage": local}]}


def stock(browser, primary, report, meta, source):
    """Capture Enter, Resume and the first restored view in the ordinary player."""
    state = storage_state({KEY: encoded(source)})
    run = meta["boots"][-1]
    assert run["name"] == "resume" and run["save_sha256"] == sha(source)
    assert [k for f, k in run["pad"][:2]] == ["a", "a"]
    captures = {name: {"frame": event[0]} for name, event in
                zip(("title", "resume", "restored"), run["pad"])}
    with browser.new_context(offline=True, service_workers="block", storage_state=state) as ctx:
        page = open_tab(ctx, primary, report)
        assert save_bytes(page) == source
        shots = page.evaluate("r => replay(r,r.frames,true)", dict(run, captures=captures))
        assert save_bytes(page) == source
        changed = None
        if meta["slug"] in ("lamps", "junction", "rents", "freight"):
            key(page, "Enter", 52)
            key(page, "z", 200)
            changed = save_bytes(page)
            if meta["slug"] == "freight":
                assert changed[4096:] == source[4096:]
                validate_slot(changed, 0, meta["turn"] + 1, 5)
            else:
                assert changed[:4096] == source[:4096]
                validate_slot(changed, 1, meta["turn"] + 1, 5)
        return {v["frame"]: lcd(b64decode(shots[k])) for k, v in captures.items()}, changed


def open_visits(ctx, html, report):
    page = ctx.new_page()
    page.set_default_timeout(8000)
    page.goto(ORIGIN + "/")
    page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
    page.on("request", lambda r: report["external_requests"].append(r.url[:100]))
    page.on("console", lambda msg: report["console"].append(msg.text[:180])
            if msg.type in ("warning", "error") else None)
    # Only the cartridge clock is stepped. The picker uses real animation frames.
    page.evaluate(CLOCK)
    page.set_content(html)
    page.wait_for_function("!document.querySelector('#notice').textContent")
    assert page.url == ORIGIN + "/" and page.title() == "Undertaking · Saved shifts"
    for name in ("player", "rom"):
        assert page.locator(f"meta[name={name}-sha256]").get_attribute("content") == report[name + "_sha256"]
    assert page.locator("#export").is_disabled() and page.locator("#import").is_hidden()
    return page


def press(page, button, touch):
    if touch:
        page.get_by_role("button", name=button.capitalize(), exact=True).tap()
    else:
        page.keyboard.press(KEYS[button])


def browse(page, slug, touch, visits, out):
    scenes = tuple(visits)
    def step(button):
        press(page, button, touch)
        # Observe both the down edge and the following neutral poll.
        page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

    def check(index):
        text = page.locator("canvas").get_attribute("aria-label")
        meta = visits[scenes[index % len(scenes)]]
        assert f"Shift {meta['turn']} House ${meta['cash']}" in text, text
        assert page.locator("[aria-live=polite]").first.text_content() == text
        return text

    index = scenes.index(slug)
    check(0)
    if index == 0:
        # Traverse the complete ring in both directions, including wraparound.
        for direction, delta in (("right", 1), ("left", -1)):
            for i in range(1, len(scenes) + 1):
                step(direction)
                check(delta * i)
    elif touch:
        for i in range(1, len(scenes) - index + 1):
            step("left")
            check(-i)
    else:
        for i in range(1, index + 1):
            step("right")
            check(i)
    story = check(index)
    image = screen(page)
    mode = "touch" if touch else "desktop"
    if index == 0:
        page.screenshot(path=out / f"{mode}-picker.png")
    step("b")
    route = check(index)
    assert visits[slug]["goal"] in route and route != story and screen(page) != image
    if index == 0:
        page.screenshot(path=out / f"{mode}-route.png")
    step("b")
    assert check(index) == story and screen(page) == image
    press(page, "a", touch)
    page.wait_for_function("!!window.draw")
    assert not page.locator("#notice").text_content()


def replay(page, run, expected, touch, out, slug):
    """Send real pad taps on the recorded polls, including same-frame chords."""
    assert run["hold_frames"] == 4  # The wrapper holds every tap for four frames.
    now = 0
    for at, button in run["pad"] + [[run["frames"], None]]:
        if at != now:
            advance(page, at - now)
            now = at
            if at in expected:
                actual = screen(page)
                if lcd(actual) != expected[at]:
                    (out / f"{slug}-{at}-mismatch.png").write_bytes(actual)
                    raise AssertionError((slug, at, sha(lcd(actual)), sha(expected[at])))
                if not touch and at == max(expected):
                    (out / f"{slug}-live.png").write_bytes(actual)
        if button:
            press(page, button, touch)
    assert set(expected) <= {at for at, _ in run["pad"]}
    assert not page.locator("#notice").text_content()


def download(page, touch, turn):
    files = page.locator("#files")
    if touch:
        files.tap()
    else:
        files.click()
    label = page.locator("#save-status").text_content()
    assert label.endswith("Shift " + str(turn)), (label, turn)
    assert page.locator("#import").is_hidden() and page.locator("#rollback").is_hidden()
    if touch:
        with page.expect_download() as event:
            page.locator("#export").tap()
        assert event.value.suggested_filename == "undertaking.sav"
        data = event.value.path().read_bytes()
    else:
        data = export(page)
    # A late dialog close releases all keys and can cancel the next Start.
    page.evaluate("""() => {
        window.closedGuide = false;
        document.querySelector('dialog').addEventListener('close', () => window.closedGuide=true, {once:true})
    }""")
    if touch:
        page.locator("#close").tap()
    else:
        page.locator("#close").click()
    page.wait_for_function("window.closedGuide && document.hasFocus()")
    return data


def exercise(page, m, source, expected, changed, touch, out, runs):
    slug, turn = m["slug"], m["turn"]
    assert download(page, touch, turn) == source
    if touch:
        # Sign a second copy immediately after Resume on the native schedule.
        run = m["roundtrip"]
        frames = {k: v for k, v in expected.items() if k < m["preview_frame"]}
        replay(page, run, frames, True, out, slug)
        signed = download(page, True, turn)
        assert signed != source and sha(signed) == run["save_sha256"]
        runs[slug]["resigned_sha256"] = sha(signed)
    else:
        # Playing the suggested action alone must leave the exported journal intact.
        replay(page, m["boots"][-1], expected, False, out, slug)
        assert download(page, False, turn) == source
        runs[slug] = dict(turn=turn, source_sha256=sha(source), preview_frame=m["preview_frame"],
                          rgb555_sha256=sha(expected[m["preview_frame"]]))
        if changed is not None:
            key(page, "Enter", 52)
            key(page, "z", 200)
            signed = download(page, False, turn + 1)
            assert signed == changed
            runs[slug]["next_shift_sha256"] = sha(signed)


def rejected(ctx, html, source, touch, report):
    # Corrupt a copy in memory. Failure must not fall back to the active House.
    broken = html.replace(encoded(source), encoded(bytes(8192)), 1)
    assert broken != html
    page = open_visits(ctx, broken, report)
    press(page, "a", touch)
    page.locator("#notice").wait_for(state="visible")
    assert "could not be opened" in page.locator("#notice").inner_text()
    assert page.locator("#export").is_disabled() and not page.evaluate("!!window.draw")
    page.close()


def check(args):
    scenes = ("freight",) + SCENES if args.freight else SCENES
    html = args.player.read_bytes().decode()
    primary = (args.build / "Undertaking.html").read_bytes().decode()
    rom = (args.build / "undertaking.gbc").read_bytes()
    for document in (html, primary):
        copies = re.findall(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", document)
        assert len(copies) == 1 and b64decode(copies[0], validate=True) == rom
    report = dict(html_sha256=sha(html.encode()), player_sha256=sha(primary.encode()),
                  rom_sha256=sha(rom), external_requests=[], page_errors=[], console=[], runs={})
    meta, sources, expected, changed = {}, {}, {}, {}
    args.out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        report["chromium"] = browser.version
        for slug in scenes:
            m = meta[slug] = json.loads((args.visits / f"{slug}.json").read_bytes())
            data = sources[slug] = (args.visits / f"{slug}.sav").read_bytes()
            png = (args.visits / f"{slug}.png").read_bytes()
            assert m["slug"] == slug and m["rom_sha256"] == sha(rom)
            assert len(data) == 8192 and sha(data) == m["save_sha256"] and sha(png) == m["image_sha256"]
            expected[slug], changed[slug] = stock(browser, primary, report, m, data)
            expected[slug][m["preview_frame"]] = lcd(png)

        active = {KEY: encoded(sources["pit"]), KEY + ".previous": encoded(sources["rents"])}
        for touch, w, h in ((False, 1280, 800), (True, 390, 844)):
            with browser.new_context(offline=True, service_workers="block", has_touch=touch,
                                     is_mobile=touch, viewport={"width": w, "height": h},
                                     storage_state=storage_state(active)) as ctx:
                ctx.route(ORIGIN + "/", lambda r: r.fulfill(content_type="text/html", body="<html></html>"))
                # The ordinary player stays open on the same origin. Observe transient
                # storage writes as well as its final journal, backup and export.
                witness = open_tab(ctx, primary, report)
                witness.evaluate("""() => { window.writes=[];
                    addEventListener('storage',e=>writes.push(e.key)) }""")
                advance(witness, 200)
                assert save_bytes(witness) == sources["pit"]
                for slug, m in meta.items():
                    page = open_visits(ctx, html, report)
                    if slug == scenes[0] and not touch:
                        report["scales"] = sizes(page)
                        page.set_viewport_size({"width": w, "height": h})
                    browse(page, slug, touch, meta, args.out)
                    exercise(page, m, sources[slug], expected[slug], changed[slug],
                             touch, args.out, report["runs"])
                    page.close()
                    assert witness.evaluate("({...localStorage})") == active
                    assert witness.evaluate("writes") == []
                    print("PASS", slug, w, h, flush=True)

                rejected(ctx, html, sources[scenes[0]], touch, report)
                witness.bring_to_front()
                witness.locator("#files").click()
                assert export(witness) == sources["pit"]
                assert witness.locator("#rollback").is_visible()
                assert witness.evaluate("({...localStorage})") == active and witness.evaluate("writes") == []
        browser.close()
    assert not report["page_errors"] and not report["external_requests"] and not report["console"], report
    assert args.player.read_bytes() == html.encode()
    assert all((args.visits / f"{name}.sav").read_bytes() == data for name, data in sources.items())
    report.update(ordinary_storage_writes=0, corrupt_journals_rejected=2, matched_export_bytes=8192)
    (args.out / "browser.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable acceptance checks")
    parser = ArgumentParser(description=__doc__)
    for name in ("player", "visits", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--freight", action="store_true", help="Check the seven-shift Sixth Bell edition")
    parser.add_argument("--build", type=Path, default=BUILD)
    parser.add_argument("--chromium", default=which("chromium"))
    check(parser.parse_args())
