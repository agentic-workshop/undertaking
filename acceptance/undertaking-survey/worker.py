"""Verify the local Sites worker with the release's two player shortcuts."""
from argparse import ArgumentParser
from base64 import b64decode
import json
from pathlib import Path
from shutil import which
import sys

from playwright.sync_api import sync_playwright

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME.parent / "undertaking-campaign/site"))
from browser import (CHECKS, PLAYER, ROM, advance, lcd, loopback, open_worker, sha)


def trial(tab, name, payload, out):
    source = (CHECKS.parent / "visits/journals" / (name + ".sav")).read_bytes()
    assert sha(source) == payload["loaded_sha256"]
    advance(tab, 200)
    tab.locator("#files").click()
    assert tab.locator("#save-status").inner_text() == "No saved shift yet"
    with tab.expect_file_chooser() as chooser:
        tab.get_by_role("button", name="Import .sav").click()
    chooser.value.set_files(dict(name=name+".sav", mimeType="application/octet-stream", buffer=source))
    tab.locator("#confirm").wait_for(state="visible")
    tab.evaluate("""() => document.querySelector('dialog').addEventListener('close',
        () => window.importReady=true, {once:true})""")
    tab.get_by_role("button", name="Load & restart").click()
    tab.wait_for_function("window.importReady && document.hasFocus()")
    tape = payload["replay"]
    frames = tab.evaluate("r=>replay(r,r.frames,true)", tape)
    assert frames.keys() == tape["captures"].keys()
    assert tab.evaluate("localStorage.length") == 0
    stamps = {}
    for key, capture in tape["captures"].items():
        reference = (CHECKS / "quick" / name / (key+".png")).read_bytes()
        assert sha(reference) == capture["sha256"]
        data = b64decode(frames[key])
        assert lcd(reference) == lcd(data), (name, key)
        stamps[key] = sha(lcd(data))
    tab.screenshot(path=out/(name+".png"))
    return dict(journal=sha(source), presses=len(tape["pad"]), rgb555=stamps)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--url", type=loopback, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    paths = json.loads((CHECKS/"quick/directions.json").read_text())
    assert paths["rom_sha256"] == ROM
    result = dict(rom_sha256=ROM, html_sha256=PLAYER, requests=[], errors=[],
                  blocked=[], external_requests=[], favicon=[])
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=which("chromium"), headless=True)
        result["chromium"] = chrome.version
        for slug, width, height in (("junction", 1280, 800), ("lamps", 390, 844)):
            ctx = chrome.new_context(viewport=dict(width=width, height=height),
                                     has_touch=True, service_workers="block")
            tab = open_worker(ctx, args.url, result)
            result[slug] = trial(tab, slug, paths[slug], args.out)
            ctx.close()
            print("PASS", slug, result[slug]["presses"], "buttons", len(result[slug]["rgb555"]), "LCD captures")
        chrome.close()
    assert not result["errors"] and not result["blocked"] and not result["external_requests"]
    (args.out/"browser.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
