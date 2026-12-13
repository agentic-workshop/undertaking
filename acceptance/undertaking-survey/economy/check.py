"""Offline interaction and native table integrity checks for the delivered survey book."""
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def exercise(browser, path, width):
    page = browser.new_page(viewport={"width": width, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    home = "https://offline.invalid/"

    def offline(route):
        if route.request.url == home:
            route.fulfill(path=path, content_type="text/html")
        else:
            errors.append(route.request.url)
            route.abort()

    page.route("**/*", offline)
    page.goto(home)
    page.locator("#bins button").first.wait_for(timeout=15000)
    assert page.evaluate("""async () => {
        const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
        const hex = Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
        return hex===report.data_sha256 && data.length===report.unpacked_bytes
    }""")
    deed = page.locator("#deed")

    def visit(code):
        deed.fill(code)
        deed.press("Enter")
        assert deed.input_value() == code.upper()

    def alternate():
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        picture = "document.querySelector('canvas').toDataURL()"
        before = page.evaluate(picture)
        old = page.inner_text("#journey")
        page.locator("#choices button[aria-pressed=false]").first.click()
        assert before != page.evaluate(picture) and old != page.inner_text("#journey")
        assert page.locator("#choices button[aria-pressed=true]").count() == 1

    assert "$15" in page.inner_text("#headline")
    alternate()
    visit("0000")
    page.click("#prev")
    assert deed.input_value() == "FFFF"
    page.click("#next")
    assert deed.input_value() == "0000"
    visit("0045")
    assert "$16" in page.inner_text("#choices") and "express" in page.inner_text("#headline")
    visit("66d5")
    assert "$66" in page.inner_text("#headline")
    visit("51a7")
    page.click("#city")
    assert "$5 more" in page.inner_text("#summary")
    alternate()
    visit("fd10")
    assert "$11 less" in page.inner_text("#summary")
    page.locator("#bins button:enabled").last.click()
    assert deed.input_value() != "FD10"
    preset = page.locator("#presets button").last
    code = preset.inner_text()[:4]
    preset.press("Enter")
    assert deed.input_value() == code
    page.click("#rail")
    assert deed.input_value() == code
    assert not errors, errors
    page.close()
    print("Passed offline at", width, "px")


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for w in (1350, 390, 320):
            exercise(b, Path(sys.argv[1]).resolve(), w)
        b.close()
