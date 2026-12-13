#!/usr/bin/env python3
"""Drive the local production worker with Chromium and the released tapes.

python3 -B acceptance/undertaking-campaign/site/browser.py \
    --url http://127.0.0.1:18807/ --out /tmp/site-proof

Requires Playwright, Chromium and Pillow. All profiles are disposable. The
only retained evidence is JSON and PNG. No existing player save is used.
"""
from argparse import ArgumentParser
from base64 import b64decode
import json
from pathlib import Path
import re
from shutil import which
import sys
import subprocess
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
CODEX = ROOT / "acceptance/undertaking-codex"

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "site/scripts"))
from campaign_release import RELEASE, ROM_SHA256 as ROM

CHECKS = ROOT / RELEASE / "checks"
PLAYER = json.loads((CHECKS / "kit.json").read_text())["files"]["Undertaking.html"]

sys.path.insert(0, str(CODEX / "browser"))
from replay import replay_title, reference
from player_test import CLOCK, advance, export, key, lcd, save_bytes, screen, sha, tap, validate_slot


def loopback(value):
    u = urlsplit(value)
    if (u.scheme not in ("http", "https") or u.hostname not in ("127.0.0.1", "localhost", "::1")
            or u.username is not None or u.password is not None or u.path not in ("", "/")
            or u.query or u.fragment):
        raise ValueError("Use a loopback worker root URL")
    host = "[::1]" if u.hostname == "::1" else u.hostname
    default = 443 if u.scheme == "https" else 80
    port = f":{u.port}" if u.port is not None and u.port != default else ""
    return f"{u.scheme}://{host}{port}/"


def open_worker(context, root, proof):
    """Allow only local GETs, including each redirect hop, before dispatch."""
    tab = context.new_page()
    tab.set_default_timeout(15_000)
    tab.on("pageerror", lambda e: proof["errors"].append(str(e)))
    tab.on("console", lambda m: proof["errors"].append(m.text) if m.type == "error" else None)
    # Unlike a Playwright route, CDP pauses the redirected request as well.
    dev = context.new_cdp_session(tab)

    def observe(event):
        response = event["response"]
        if response["url"] == root + "favicon.ico":
            proof["favicon"].append(response["status"])

    dev.on("Network.responseReceived", observe)
    dev.send("Network.enable")

    def before(event):
        req = event["request"]
        paths = ("", "play.html", "play") if event["resourceType"] == "Document" else ("favicon.ico",)
        if req["method"] != "GET" or req["url"] not in [root + p for p in paths]:
            proof["blocked"].append(req["url"])
            if not req["url"].startswith(root):
                proof["external_requests"].append(req["url"])
            dev.send("Fetch.failRequest", dict(requestId=event["requestId"], errorReason="BlockedByClient"))
            return
        proof["requests"].append(urlsplit(req["url"]).path)
        dev.send("Fetch.continueRequest", dict(requestId=event["requestId"]))

    dev.on("Fetch.requestPaused", before)
    dev.send("Fetch.enable", {"patterns":[{"urlPattern":"*", "requestStage":"Request"}]})
    # Control only RAF timestamps. Use the worker's actual document and script.
    tab.add_init_script("(()=>{" + CLOCK + "})()")
    delivered = tab.goto(root)
    assert delivered and delivered.status == 200
    chain = []
    request = delivered.request
    while request:
        response = request.response()
        assert request.method == "GET" and response
        if chain:
            assert urljoin(request.url, response.headers["location"]) == root + chain[0][1].lstrip("/")
        chain.insert(0, [response.status, urlsplit(request.url).path])
        request = request.redirected_from
    assert chain in ([[307,"/"],[200,"/play.html"]], [[307,"/"],[307,"/play.html"],[200,"/play"]]), chain
    assert chain == proof.setdefault("route", chain)
    html = delivered.body()
    assert sha(html) == PLAYER, "Unexpected player response"
    match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert match and b64decode(match[1], validate=True) == (ROOT/RELEASE/"undertaking.gbc").read_bytes()
    assert tab.locator("meta[name=rom-sha256]").get_attribute("content") == ROM
    tab.wait_for_function("!!window.draw")
    assert not tab.locator("#notice").inner_text()
    tab.bring_to_front()
    return tab


def town_save(tab, out, run, shift):
    town = run["captures"]["town"]
    tab.evaluate("r=>replay(r,r.captures.town.frame,false)", run)
    image = screen(tab)
    assert lcd(image) == reference(CHECKS/"sealed/run.json", run, "town")
    (out/"town.png").write_bytes(image)
    assert town["turn"] == shift
    key(tab, "Enter")
    tap(tab, "A", 230)
    tab.locator("#files").click()
    assert tab.locator("#save-status").inner_text() == f"Saved at shift {shift}"
    source = export(tab)
    assert source == save_bytes(tab)
    return source


def resume(tab, out, shift):
    advance(tab, 200)
    tap(tab, "A", 96)
    key(tab, "z", 180)
    # PyBoy 2.9.0 cold boots after the same two orders in native.py.
    # The old and new towns visibly differ in both the turn and House cash.
    towns = {9: "b4f75988c22043233c7e325c63a485e86fadaeb562be0bdfa9f6fa1978b763f6",
             10: "11d35132398d9297f63e167cdabe0ace16e21e31a9736ee43035de3c27dbd2d2"}
    image = screen(tab)
    (out/f"town-{shift}.png").write_bytes(image)
    assert sha(lcd(image)) == towns[shift], (shift, sha(lcd(image)))


def exchange(tab, out, source, shift):
    advance(tab, 200)
    tab.locator("#files").click()
    assert tab.locator("#save-status").inner_text() == "No saved shift yet"
    with tab.expect_file_chooser() as chooser:
        tab.get_by_role("button", name="Import .sav").click()
    chooser.value.set_files(dict(name="undertaking.sav", mimeType="application/octet-stream", buffer=source))
    tab.locator("#confirm").wait_for(state="visible")
    assert tab.locator("#transfer").text_content().startswith(f"Open shift {shift}?")
    tab.screenshot(path=out/"import.png")
    tab.evaluate("""() => document.querySelector('dialog').addEventListener('close',
        () => window.guideClosed=true, {once:true})""")
    tab.get_by_role("button", name="Load & restart").click()
    tab.wait_for_function("window.guideClosed && document.hasFocus()")
    resume(tab, out, shift)
    assert tab.evaluate("localStorage.length") == 0, "Trial import committed before Save"

    # Repeat the release's shift 9 → 10 order and journal signature.
    tap(tab, "Select")
    for _ in range(3):
        key(tab, "ArrowUp", 15)
    key(tab, "z")
    key(tab, "z")
    key(tab, "Enter")
    (out/"journal.png").write_bytes(screen(tab))
    key(tab, "z", 232)
    (out/"signed.png").write_bytes(screen(tab))
    tab.locator("#files").click()
    assert tab.locator("#save-status").inner_text() == f"Saved at shift {shift+1}"
    tab.screenshot(path=out/"export.png")
    saved = export(tab)
    assert saved == save_bytes(tab)
    return saved


def check(data, index, turn):
    assert len(data) == 8192
    page = data[4096*index:4096*(index+1)]
    assert page[4080:4083] == b"UT\x05"
    assert int.from_bytes(page[:2], "little") == 0x51a7
    assert int.from_bytes(page[2:4], "little") == turn
    validate_slot(data, index, turn, 5)


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable acceptance checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--url", type=loopback, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chromium", default=which("chromium"))
    parser.add_argument("--pyboy", help="Python with PyBoy for cross-core byte comparisons")
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    smoke = CHECKS/"codex/book/smoke/pad.json"
    run = json.loads(smoke.read_text())
    sealed = json.loads((CHECKS/"sealed/run.json").read_text())
    qualified = json.loads((CHECKS/"offline.json").read_text())
    assert run["rom_sha256"] == sealed["rom_sha256"] == qualified["rom_sha256"] == ROM
    assert sha((ROOT/RELEASE/"undertaking.gbc").read_bytes()) == ROM and qualified["html_sha256"] == PLAYER
    journal = qualified["journal"]
    assert journal["version"] == 5
    first, second = journal["turns"]
    proof = dict(rom_sha256=ROM, html_sha256=PLAYER, smoke_sha256=sha(smoke.read_bytes()),
                 reader_inputs=len(run["pad"]), sealed_sha256=sha((CHECKS/"sealed/run.json").read_bytes()),
                 requests=[], errors=[], blocked=[], external_requests=[], favicon=[])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        proof["chromium"] = browser.version
        profile = dict(viewport={"width":1280,"height":800}, has_touch=True, service_workers="block")
        context = browser.new_context(**profile)
        tab = open_worker(context, args.url, proof)
        proof["reader"] = replay_title(tab, "keyboard", smoke, run, out/"reader")
        assert "return" in proof["reader"] and all(v["lcd_offset"] == 0 for v in proof["reader"].values())
        tab.screenshot(path=out/"returned.png")
        public = CHECKS/"codex/book/public/pad.json"
        native = json.loads(public.read_text())
        assert native["rom_sha256"] == ROM
        for title, leaf in (("contents", "contents-1"), ("ore-route", "ore_route-1")):
            assert lcd((out/"reader"/(title+".png")).read_bytes()) == reference(public, native, leaf)
        key(tab, "z")
        assert lcd(screen(tab)) == reference(public, native, "contents-1")
        tab.screenshot(path=out/"codex.png")
        # Return on the same frame as the tape, before the title animation advances.
        assert run["pad"][-1][1] == "start"
        key(tab, "Enter", run["frames"] + 1 - run["pad"][-1][0])
        assert lcd(screen(tab)) == reference(smoke, run, "return")
        assert tab.evaluate("localStorage.length") == 0
        tab.close()
        tab = open_worker(context, args.url, proof)
        source = town_save(tab, out, sealed, first)
        check(source, 0, first)
        assert sha(source) == journal["imported_sha256"]
        context.close()

        context = browser.new_context(**profile)
        tab = open_worker(context, args.url, proof)
        saved = exchange(tab, out, source, first)
        assert source[:4096] == saved[:4096] and saved != source
        check(saved, 0, first)
        check(saved, 1, second)
        assert sha(saved) == journal["saved_sha256"], sha(saved)
        tab.close()
        tab = open_worker(context, args.url, proof)
        resume(tab, out, second)
        tab.locator("#files").click()
        assert tab.locator("#save-status").inner_text() == f"Saved at shift {second}"
        assert export(tab) == saved
        cold = {str(n):sha(lcd((out/f"town-{n}.png").read_bytes())) for n in (first, second)}
        proof["journal"] = dict(version=5, bytes=len(source), shifts=[first,second],
                                import_sha256=sha(source), export_sha256=sha(saved),
                                cold_match=True, cold_rgb555_sha256=cold)
        context.close()
        browser.close()
    if args.pyboy:
        run = subprocess.run([args.pyboy, "-B", str(Path(__file__).with_name("native.py")), "--worker"],
                             input=source+saved, stdout=subprocess.PIPE, check=True)
        proof["native"] = json.loads(run.stdout)
        assert proof["native"]["cold_rgb555_sha256"] == cold
        assert proof["native"]["identical_after_transfer"] == sha(saved)
    assert not proof["errors"] and not proof["blocked"], (proof["errors"], proof["blocked"])
    assert all(s in (200, 204) for s in proof["favicon"]), proof["favicon"]
    images = ["returned","codex","town","import","journal","signed","export",f"town-{first}",f"town-{second}"]
    images.extend("reader/" + name for name in proof["reader"])
    proof["screenshots"] = {n+".png":sha((out/(n+".png")).read_bytes()) for n in images}
    (out/"browser.json").write_text(json.dumps(proof,indent=2)+"\n")
    print("PASS", proof["route"], PLAYER, proof["journal"])


if __name__ == "__main__":
    main()
