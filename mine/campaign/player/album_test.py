"""Check the offline playtest album with system Python, Playwright, Chromium and Pillow."""
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from shutil import which

from PIL import Image
from playwright.sync_api import sync_playwright

BUILD = Path(__file__).resolve().parents[2] / "build" / "campaign"
OUT = BUILD / "playtest"


def check_inputs(html, report):
    packed = json.loads(html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0])
    assert sha256(html.encode()).hexdigest() == report["html_sha256"]
    images = [b64decode(data, validate=True) for data in packed["images"]]
    assert len(set(images)) == report["unique_pngs"]
    for path, item in report["sources"].items():
        original = (BUILD / path).read_bytes()
        assert sha256(original).hexdigest() == item["sha256"]
        assert images[item["image"]] == original
    plates = [p for sec in packed["sections"] for p in sec["plates"]] + packed["afterwords"]
    assert {s["image"] for p in plates for s in p["shots"]} == set(range(len(images)))
    return images, packed["sections"], packed["afterwords"]


def exercise(page, html, images, sections, afterwords):
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url[:80]))
    page.set_default_timeout(20000)
    page.set_content(html)
    page.evaluate("""async () => {
        const photos = JSON.parse(document.querySelector('#data').textContent).images;
        await Promise.all(photos.map(async src => {
            const img = new Image();
            img.src = 'data:image/png;base64,' + src;
            await img.decode();
            if (img.naturalWidth !== 160 || img.naturalHeight !== 144) throw Error('Invalid dimensions');
        }));
    }""")
    screen = page.locator("#screen")
    strip = page.locator("#strip button")
    header = page.locator("#title")
    press = page.keyboard.press
    assert not page.locator("#viewer").is_visible()
    assert page.locator("#lock").get_attribute("aria-pressed") == "false"

    def verify_choices(plates):
        shown = page.evaluate("""() => {
            const images = JSON.parse(document.querySelector('#data').textContent).images;
            const index = () => images.indexOf(document.querySelector('#screen').src.split(',')[1]);
            return [...document.querySelectorAll('#strip button')].map(button => {
                button.click();
                const choices = [...document.querySelectorAll('.choices button')];
                return [document.querySelector('#title').textContent,
                        choices.length ? choices.map(c => { c.click(); return index(); }) : [index()]];
            });
        }""")
        assert shown == [[p["title"], [s["image"] for s in p["shots"]]] for p in plates]

    # Each entry, expression, lens and map must be reachable before any spoilers.
    checked = 0
    for n, section in enumerate(sections):
        page.select_option("select", str(n))
        public = [p for p in section["plates"] if not p["secret"]]
        assert strip.count() == len(public)
        verify_choices(public)
        checked += sum(len(p["shots"]) for p in public)
        strip.first.click()
        press("End")
        assert header.inner_text() == public[-1]["title"]
        press("ArrowRight")
        assert header.inner_text() == public[0]["title"]
        press("ArrowLeft")
        assert header.inner_text() == public[-1]["title"]
        press("Home")
        assert header.inner_text() == public[0]["title"]

    page.select_option("select", "0")
    first = sections[0]["plates"][0]
    page.evaluate("window.scrollTo(0,0)")
    desktop = page.screenshot(path=OUT / "album-desktop.png")
    # Confirm the rendered pixels match the source at integer scale without smoothing.
    box = screen.bounding_box()
    left, top = (int(box[k] + 0.5) for k in ("x", "y"))
    lcd = Image.open(BytesIO(desktop)).crop((left, top, left + 480, top + 432)).convert("RGB")
    source = Image.open(BytesIO(images[first["shots"][0]["image"]])).convert("RGB")
    assert (box['width'], box['height']) == (480, 432)
    assert lcd.tobytes() == source.resize(lcd.size, Image.Resampling.NEAREST).tobytes()
    with page.expect_download() as saved:
        page.locator("article .download").click()
    assert saved.value.suggested_filename.endswith(".png")
    assert saved.value.path().read_bytes() == images[first["shots"][0]["image"]]
    screen.click()
    assert page.locator("#viewer").is_visible()
    old = page.locator("#large").bounding_box()["width"]
    page.locator("#plus").click()
    assert page.locator("#large").bounding_box()["width"] == old + 160
    press("-")
    assert page.locator("#large").bounding_box()["width"] == old
    press("ArrowRight")
    assert page.locator("#viewTitle").inner_text().startswith(sections[0]["plates"][1]["title"])
    press("Escape")
    assert not page.locator("#viewer").is_visible()
    press("f")
    assert page.locator("#viewer").is_visible()
    press("f")

    # A variant must be switchable even when the original image fills the window.
    for n, group in enumerate(sections):
        if group["name"] != "Officers":
            continue
        page.select_option("select", str(n))
        screen.click()
        previous = page.locator("#large").get_attribute("src")
        page.locator("#cycle").click()
        assert page.locator("#viewTitle").inner_text().endswith("Speak")
        assert page.locator("#large").get_attribute("src") != previous
        press("v")
        assert page.locator("#viewTitle").inner_text().endswith("Glint")
        press("Escape")
    page.select_option("select", "0")

    # The lock needs a second, intentional action. Neither return nor escape reveals.
    ordered = sorted(sections, key=lambda s: not s["name"].startswith("Seed "))
    secret = [p for section in ordered for p in section["plates"] if p["secret"]] + afterwords
    if secret:
        lock = page.locator("#lock")
        for cancel in ["Escape", "Enter"]:
            lock.click()
            assert page.locator("#cancel").evaluate("el => el === document.activeElement")
            press(cancel)
            assert lock.get_attribute("aria-pressed") == "false"
            assert not page.locator("#spoilers").is_visible()
        lock.click()
        page.locator("#reveal").click()
        assert lock.get_attribute("aria-pressed") == "true"
        assert strip.count() == len(secret)
        verify_choices(secret)
        assert [p["title"] for p in secret] == strip.evaluate_all("buttons => buttons.map(b => b.title)")
        strip.last.click()
        assert header.inner_text() == secret[-1]["title"]
        lock.click()
        assert page.locator("option").count() == len(sections)
        assert strip.count() == len(sections[0]["plates"])
        assert header.inner_text() == first["title"]

    # Check native pixel steps and a complete mobile screenshot without external requests.
    sizes = {}
    for w, h in [(1920, 1080), (1440, 900), (1280, 850), (1024, 768), (820, 740),
                 (768, 1024), (640, 360), (320, 568), (360, 800), (390, 844)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("new Promise(resolve => requestAnimationFrame(() => resolve()))")
        size = screen.bounding_box()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), w
        assert size["x"] >= 0 and size["x"] + size["width"] <= w, (w, size)
        assert size["width"] % 160 == 0 and size["height"] == size["width"] * 144 / 160
        assert screen.evaluate("img => getComputedStyle(img).imageRendering") == "pixelated"
        sizes[w] = int(size["width"] // 160)
    page.select_option("select", "0")
    strip.nth(1).click()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=OUT / "album-mobile.png", full_page=True)
    with Image.open(OUT / "album-mobile.png") as picture:
        assert picture.width == 390 and picture.height >= 844
    assert not errors, errors
    assert not requests, requests
    return dict(unspoiled_choices_checked=checked, hidden_plates=len(secret),
                revealed_choices_checked=sum(len(p["shots"]) for p in secret), scales=sizes,
                external_requests=len(requests), download_matches=True, pixel_match=True)


def main():
    assert __debug__, "Run without -O so the checks are active"
    html = (BUILD / "Playtest-Album.html").read_text(encoding="utf-8")
    report = json.loads((OUT / "album.json").read_text())
    images, sections, afterwords = check_inputs(html, report)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=which("chromium"), headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 850}, offline=True)
        result = exercise(context.new_page(), html, images, sections, afterwords)
        result.update(passed=True, chromium=browser.version, html_sha256=report["html_sha256"],
                      captures=report["captures"], unique_pngs=len(images))
        browser.close()
    (OUT / "album-qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS", result)


if __name__ == "__main__":
    main()
