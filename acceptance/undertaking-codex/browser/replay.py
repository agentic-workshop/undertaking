#!/usr/bin/env python3
"""Replay the native smoke trace on the offline player, then visit the reader in play.

Use the existing offline test origin, simulated standard Gamepad API and
unmodified HTML. The browser receives no game-state or symbol information.
Run after packing the campaign, recording the Codex smoke trace and playing
the sealed route. Example from the repository root using Playwright and Pillow:
    python3 acceptance/undertaking-codex/browser/replay.py \
        --smoke /tmp/codex/smoke/pad.json --out /tmp/codex/browser
"""
from argparse import ArgumentParser
from base64 import b64decode
import json
from pathlib import Path
import re
from shutil import which
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from player_test import BUILD, advance, lcd, open_tab, screen, sha, standard_pad

KEYS = dict(a="z", b="x", select="Shift", start="Enter", up="ArrowUp",
            down="ArrowDown", left="ArrowLeft", right="ArrowRight")
BUTTONS = dict(a=0, b=1, select=8, start=9, up=12, down=13, left=14, right=15)
AXES = dict(left=(0, -1), right=(0, 1), up=(1, -1), down=(1, 1))


def edge(tab, device, button, down):
    if device == "keyboard":
        (tab.keyboard.down if down else tab.keyboard.up)(KEYS[button])
    elif device == "touch":
        # The player latches a real tap for four cartridge frames.
        if down:
            tab.get_by_role("button", name=button.capitalize(), exact=True).tap()
    elif device == "stick" and button in AXES:
        axis, value = AXES[button]
        tab.evaluate("([i,v])=>pad.axes[i]=v", [axis, value if down else 0])
    else:
        tab.evaluate("([i,d])=>pad.buttons[i].pressed=d", [BUTTONS[button], down])


def reference(path, run, name):
    data = (path.parent / (name + ".png")).read_bytes()
    assert sha(data) == run["captures"][name]["sha256"], name
    return lcd(data)


def replay_title(tab, device, source, run, folder):
    # Keep ALL input edges on the native schedule. Sample adjacent LCD
    # latches too, as in the campaign qualification. No emulator state reads.
    assert run["hold_frames"] == 4 and {b for _, b in run["pad"]} == set(KEYS)
    assert not run.get("holds"), "Expected the four-frame smoke route"
    assert {"contents", "ore-route", "freight-orders", "lift-line"} <= run["captures"].keys()
    events = {}
    for time, button in run["pad"]:
        for at, down in ((time, True), (time + 4, False)):
            assert at not in events, "Expected single taps separated by a neutral frame"
            events[at] = button, down
    eyes = {e["frame"] + d for e in run["captures"].values() for d in (0, -1, 1)}
    images, now = {}, 0
    for at in sorted(set(events) | eyes | {run["frames"] + 1}):
        advance(tab, at - now)
        now = at
        if at in eyes:
            images[at] = screen(tab)
        if at in events:
            button, down = events[at]
            lit = tab.locator("[data-key].on").evaluate_all("s=>s.map(b=>b.dataset.key.toLowerCase())")
            assert lit == ([] if down else [button]), (device, at, button, down, lit)
            edge(tab, device, button, down)
    assert not tab.locator("[data-key].on").count()
    folder.mkdir(parents=True, exist_ok=True)
    matches = {}
    for name, info in run["captures"].items():
        expected = reference(source, run, name)
        n = info["frame"]
        delta = next((d for d in (0, -1, 1) if lcd(images[n+d]) == expected), None)
        (folder / (name + ".png")).write_bytes(images[n + (delta or 0)])
        assert delta is not None, (device, name, n, sha(lcd(images[n])), sha(expected))
        matches[name] = dict(frame=n, lcd_offset=delta, rgb555_sha256=sha(expected))
    print("PASS", device, len(run["pad"]), "inputs,", len(matches), "full LCD matches")
    return matches


def guide(tab, folder):
    # The close button must stay reachable when reading the last controls
    # on a narrow or short screen. The cartridge stays still throughout.
    still, result = screen(tab), {}
    for w, h in ((320, 568), (844, 390)):
        tab.set_viewport_size(dict(width=w, height=h))
        tab.locator("#files").tap()
        dialog = tab.locator("dialog")
        assert dialog.is_visible()
        text = dialog.inner_text().lower()
        for phrase in ("mine tick 32", "sign a loan", "read codex", "info / codex", "house journal",
                       "contents", "recipe map", "machine sockets", "standard gamepad",
                       "quill", "tutorial", "street directory", "neighbourhood", "plot a line",
                       "railway ledger", "charter register"):
            assert phrase in text, phrase
        assert dialog.evaluate("e=>e.scrollWidth===e.clientWidth")
        dialog.evaluate("e=>e.scrollTop=e.scrollHeight")
        assert tab.locator("#close").evaluate("b=>b.getBoundingClientRect().top>=0")
        advance(tab, 60)
        assert screen(tab) == still
        name = f"guide-{w}x{h}.png"
        result[name] = sha(tab.screenshot(path=folder / name))
        tab.locator("#close").tap()
        assert not dialog.is_visible()
    return result


def campaign(tab, source, run, contents, folder):
    # Use the existing sealed campaign to reach the repaired mine. From here
    # the gamepad alone drives the two independent in-game entrances.
    folder.mkdir(parents=True, exist_ok=True)
    tab.evaluate("run=>replay(run,run.captures.overview.frame,false)", run)
    now = run["captures"]["overview"]["frame"]
    actions, shots = [], {}

    def take(name):
        data = screen(tab)
        (folder / (name + ".png")).write_bytes(data)
        shots[name] = dict(frame=now, rgb555_sha256=sha(lcd(data)))
        return lcd(data)

    def press(*buttons):
        nonlocal now
        for button in buttons:
            actions.append([now, button])
            edge(tab, "gamepad", button, True)
        advance(tab, 4)
        assert tab.locator("[data-key].on").count() == len(buttons)
        for button in buttons:
            edge(tab, "gamepad", button, False)
        advance(tab, 76)
        now += 80

    # Skip sun, machinery and the ticking clock, keeping the lift and cursor.
    pit = slice(88*160*3, 128*160*3)
    assert take("mine")[pit] == reference(source, run, "overview")[pit]
    press("start")
    press("up")
    pause = take("mine-pause")
    press("a")
    assert take("mine-contents") == contents
    press("a", "b")
    assert take("reader-chord") == contents
    press("b")
    assert take("mine-restored") == pause
    press("a")
    assert take("mine-reopened") == contents
    press("start")
    assert take("resumed")[pit] == reference(source, run, "overview")[pit]
    press("a", "b")
    assert take("field-chord")[pit] != reference(source, run, "overview")[pit]
    press("a", "b")
    assert take("field-return")[pit] == reference(source, run, "overview")[pit]
    press("b")
    # The officer portrait can blink. Compare every line below the art.
    text = slice(8*8*160*3, None)
    assert take("house")[text] == reference(source, run, "welcome")[text]
    press("start")
    press("up")
    journal = take("journal")
    assert journal != pause
    # The lamp and quill glint every eight frames. Observe the complete
    # idle cycle to require an exact, already-seen full LCD on return.
    phases = [journal]
    for _ in range(8):
        advance(tab, 8)
        now += 8
        phases.append(lcd(screen(tab)))
    assert all(frame[40*160*3:] == journal[40*160*3:] for frame in phases)
    press("a")
    assert take("journal-contents") == contents
    player = sha(tab.screenshot(path=folder / "player.png"))
    press("a")
    assert take("journal-section") != contents
    press("start")
    returned = take("journal-restored")
    assert returned in phases, "Journal did not return to its original page and selected row"
    press("b")
    assert take("house-restored")[text] == reference(source, run, "welcome")[text]
    print("PASS gamepad in the mine and House, caller focus restored")
    return dict(pad=actions, hold_frames=4, captures=shots, player_png_sha256=player,
                journal_phase_match=8*phases.index(returned))


def main():
    if not __debug__:
        raise SystemExit("Use Python without -O for acceptance checks.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", type=Path, required=True, help="Native smoke/pad.json")
    parser.add_argument("--build", type=Path, default=BUILD, help="Packed campaign directory")
    parser.add_argument("--sealed", type=Path, help="Sealed campaign run.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chromium", default=which("chromium"))
    args = parser.parse_args()
    sealed = args.sealed or args.build / "playtest/sealed/run.json"
    smoke = json.loads(args.smoke.read_text())
    run = json.loads(sealed.read_text())
    rom = (args.build / "undertaking.gbc").read_bytes()
    html = (args.build / "Undertaking.html").read_text()
    embedded = re.search(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert embedded and b64decode(embedded[1], validate=True) == rom
    for trace in (smoke, run):
        assert trace["rom_sha256"] == sha(rom), "Stale native trace"
    result = dict(rom_sha256=sha(rom), html_sha256=sha(html.encode()), engine="Binjgb",
                  smoke_sha256=sha(args.smoke.read_bytes()), sealed_sha256=sha(sealed.read_bytes()),
                  pad=smoke["pad"], hold_frames=smoke["hold_frames"],
                  gamepad="simulated standard mapping", browser_origin="offline.invalid",
                  external_requests=[], page_errors=[], title={})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        result["chromium"] = browser.version
        context = browser.new_context(offline=True, has_touch=True, viewport=dict(width=390, height=844))
        for device in ("keyboard", "touch", "gamepad", "stick", "campaign"):
            tab = open_tab(context, html, result)
            tab.bring_to_front()
            if device in ("gamepad", "stick", "campaign"):
                standard_pad(tab)
            if device == "campaign":
                first = reference(args.smoke, smoke, "contents")
                result["campaign"] = campaign(tab, sealed, run, first, args.out / device)
            else:
                result["title"][device] = replay_title(tab, device, args.smoke, smoke, args.out / device)
                if device == "touch":
                    result["guide"] = guide(tab, args.out)
            assert tab.evaluate("localStorage.length") == 0 and not tab.locator("#files.present").count()
            tab.close()
        context.close()
        browser.close()
    assert not result["external_requests"] and not result["page_errors"], result
    checks = [v for mode in result["title"].values() for v in mode.values()]
    result["title_totals"] = dict(events=len(smoke["pad"]) * len(result["title"]),
                                  frames=len(checks), adjacent=sum(q["lcd_offset"] != 0 for q in checks))
    (args.out / "browser.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
