"""Offline smoke test of the same ROM with the second, browser-based emulator.

Run from mine/ after house-test and house-player. Needs Playwright, Chromium
and Pillow. No HTTP listener, private browser or file access by the page.
"""
from base64 import b64decode
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import which

from PIL import Image
from playwright.sync_api import sync_playwright


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_player(browser, content, reference, digest):
    errors, requests = [], []
    results = {}
    tab = browser.new_page(viewport={"width": 1280, "height": 800}, has_touch=True)
    tab.context.set_offline(True)
    tab.on("pageerror", lambda exc: errors.append(str(exc)))
    tab.on("request", lambda req: requests.append(req.url[:88]))
    tab.set_content(content)
    tab.wait_for_function("document.getElementById('notice').textContent === ''",timeout=5000)
    assert tab.locator("meta[name=rom-sha256]").get_attribute("content") == digest
    lcd = tab.locator("canvas")
    assert lcd.evaluate("c=>[c.width,c.height]")==[160,144]

    to_five_bits=bytes(v>>3 for v in range(256))

    def pixels():
        encoded = lcd.evaluate("c=>c.toDataURL().split(',')[1]")
        picture = Image.open(BytesIO(b64decode(encoded))).convert("RGB")
        assert picture.size == (160,144)
        return picture.tobytes().translate(to_five_bits)

    def compare(name, region=(0,0,160,144), frames=40):
        # Match a complete portrait at the same blink/lighting phase.
        # For mine orders the framed panel is stable while the sky and
        # freight depend on the exact tick at which the player pressed A.
        x,y,right,bottom=region
        def area(rgb):
            return b"".join(rgb[3*(160*row+x):3*(160*row+right)] for row in range(y,bottom))
        target = Image.open(reference/(name+".png")).convert("RGB")
        a = area(target.tobytes().translate(to_five_bits))
        for _ in range(frames):
            b = area(pixels())
            if a==b:
                results[name]={"rectangle":region, "rgb555_sha256":sha(b)}
                return
            tab.wait_for_timeout(70)
        mismatches=sum(c!=d for c,d in zip(a,b))
        raise AssertionError((name,mismatches,errors,requests,tab.locator("#notice").text_content()))

    def street():
        replay=json.loads((reference/"native-replay.json").read_text())
        phases=set(replay["runs"]["well"]["street_rgb555_sha256"])
        matches=set()
        for _ in range(35):
            match=sha(pixels())
            if match in phases:
                matches.add(match)
                if len(matches)==5:
                    results["street_animation"]={"matched_rgb555_sha256":sorted(matches)}
                    return
            tab.wait_for_timeout(70)
        raise AssertionError(("street animation",len(matches),errors,requests))

    def press(key):
        tab.keyboard.press(key,delay=94)
        tab.wait_for_timeout(95)

    def touch(name):
        tab.get_by_role("button",name=name,exact=True).tap()
        tab.wait_for_timeout(150)

    compare("title")
    press("z")
    compare("inez")
    tab.locator("#scale").click()
    size=lcd.bounding_box()
    assert [size["width"],size["height"]]==[160,144]
    tab.locator("#scale").click()
    tab.set_viewport_size({"width":390,"height":844})
    tab.wait_for_function("document.querySelector('canvas').clientWidth===320",timeout=2000)
    assert tab.evaluate("document.body.scrollWidth<=innerWidth")
    touch("A")
    tab.wait_for_timeout(400)
    touch("A")
    compare("kessel")
    press("x")
    compare("rider",frames=100)
    touch("A")
    tab.wait_for_timeout(400)
    touch("Up")
    compare("saint-orra",(0,112,160,144))
    street()
    press("ArrowRight")
    press("z")
    compare("bell")
    press("z")
    compare("club-note")
    press("x")
    compare("bell")
    press("x")
    tab.wait_for_timeout(420)
    press("ArrowDown")
    press("z")
    compare("beneficiary")
    press("z")
    compare("tithe")
    press("x")
    compare("beneficiary")
    press("x")
    tab.wait_for_timeout(420)
    press("ArrowUp")
    press("ArrowLeft")
    compare("saint-orra",(0,112,160,144))
    press("z")
    compare("vale")
    press("z")
    compare("repair-note")
    press("x")
    compare("vale")
    press("z")
    compare("repair-note")
    press("z")
    compare("receipt")
    touch("A")
    tab.wait_for_timeout(640)
    panel=(8,40,152,104)
    press("z")
    compare("damaged-lift",panel)
    press("z")
    compare("fitting",panel)
    press("z")
    compare("repaired",(80,32,88,40))
    tab.wait_for_timeout(260)
    press("z")
    compare("running-lift",panel)
    press("z")
    # A working lift has House and Town first. A damaged one offers Repair
    # instead. The ledger's bottom three rows only offer an appointment if
    # the lift was actually restored.
    compare("ledger",(0,120,160,144))
    assert not errors and not requests,(errors,requests)
    return dict(screens=results,external_requests=requests,page_errors=errors)


def main():
    build=Path("build/house")
    reference=build/"playtest"
    html=(build/"Undertaking.html").read_text()
    rom=(build/"undertaking-house.gbc").read_bytes()
    binary=re.search(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)",html)
    assert binary and b64decode(binary.group(1))==rom
    assert json.loads((reference/"native-replay.json").read_text())["rom_sha256"]==sha(rom)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=which("chromium"),headless=True)
        receipt=check_player(browser,html,reference,sha(rom))
        receipt.update(engine="Binjgb", chromium=browser.version, rom_sha256=sha(rom),
                       html_sha256=sha(html.encode()))
        browser.close()
    (reference/"offline.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("PASS offline Binjgb, five speakers, moving street, keyboard, touch, repair and embedded SHA",sha(rom))


if __name__=="__main__":
    main()
