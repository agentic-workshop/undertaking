#!/usr/bin/env python3
"""Check the standalone book against every recorded route in offline Chromium."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

from blind import CASE_SLUGS

SIZES = [(1440, 1000), (390, 844), (320, 720)]


def read(file):
    return json.loads(file.read_bytes())


def check_save(link, report):
    if report["checkpoint"]:
        assert link.count() == 1
        assert link.get_attribute("download") == Path(report["checkpoint"]).name
        battery = b64decode(link.get_attribute("href").split(",", 1)[1], validate=True)
        assert len(battery) == 8192 and sha256(battery).hexdigest() == report["checkpoint_sha256"]
    else:
        assert link.count() == 0


def inspect_tapes(page, journal, summary):
    """Expand abbreviated arrow runs in the *rendered document* and compare with the native pad."""
    visible = page.locator(".step").evaluate_all("""steps => Object.fromEntries(steps.map(s => [s.id, {
        controls: [...s.querySelectorAll('.choices li')].flatMap(row =>
            row.classList.contains('power') ? ['boot'] :
            row.dataset.button ? Array(Number(row.dataset.inputCount)).fill(row.dataset.button) : []),
        used: Number(s.querySelector('.input-budget').dataset.inputsUsed),
        limit: Number(s.querySelector('.input-budget').dataset.inputLimit),
        images: s.querySelectorAll('img').length,
        empty: [...s.querySelectorAll('.input-action')].filter(el => !el.textContent.trim()).length,
        tape: s.querySelectorAll('.tape kbd').length,
        checks: s.querySelectorAll('tbody tr').length,
        text: s.querySelector('.outcome').textContent
    }]))""")
    totals = dict(goal_count=len(summary["journeys"]), milestones=0, events=0, checks=0,
                  decision_screens=0, power_cycles=0)
    for goal, record in summary["journeys"].items():
        report = read(journal / record["report"])
        session = 1
        article = page.locator(f'article[id="{goal}"]')
        check_save(article.locator(".practice-save"), report)
        for step in report["steps"]:
            key = f"{goal}/{step['id']}"
            observed = visible.pop(key)
            events = report["pad"][step["first_input"]:step["next_input"]]
            expected = []
            for event in events:
                if event["session"] != session:
                    session = event["session"]
                    expected.append("boot")
                    totals["power_cycles"] += 1
                expected.append(event["button"])
            pauses = article.locator(f'section[id="{key}"] .wait-cue')
            assert pauses.count() == int("pause_after_input" in step)
            if pauses.count():
                assert pauses.text_content() == step["pause_after_input"]["cue"]
            assert observed["controls"] == expected, (key, "wrong or missing controls", observed, expected)
            assert observed["tape"] == len(events), (key, "tape")
            assert observed["checks"] == len(step["assertions"]), (key, "assertions")
            assert observed["used"] == step["inputs_used"] <= observed["limit"] == step["input_limit"], key
            assert observed["images"] == 1 + int("witness" in step), (key, "images")
            assert observed["text"].strip() and not observed["empty"], (key, "missing instructions")
            totals["events"] += len(events)
            totals["milestones"] += 1
            totals["checks"] += len(step["assertions"])
            totals["decision_screens"] += observed["images"] - 1
    assert not visible, list(visible)
    return totals


def check_playtest(page, uri, journal, summary, folder, width):
    assert set(CASE_SLUGS) == set(summary["journeys"])
    index = page.locator("#playtest")
    cards = page.locator(".playtest-case")
    chapters = page.locator(".chapter:visible")
    first = CASE_SLUGS[0]
    first_link = index.locator(f'a[href="#playtest/{first}"]')
    first_case = page.locator(f'article[id="playtest/{first}"]')
    page.get_by_role("link", name="Open blind playtest").press("Enter")
    expect(index.locator("h2")).to_be_focused()
    assert not chapters.count() and not page.locator(".index-card:visible").count()
    assert not page.locator("#cartridge").is_visible()
    assert not page.locator(".playtest-case:visible").count()
    assert index.locator("li a").evaluate_all("links => links.map(link => link.getAttribute('href'))") == [
        f"#playtest/{slug}" for slug in CASE_SLUGS
    ]
    assert cards.count() == len(CASE_SLUGS)
    for number, slug in enumerate(CASE_SLUGS, 1):
        card = page.locator(f'article[id="playtest/{slug}"]')
        assert card.locator(".kicker").text_content() == f"Case {number}"
        assert card.locator(".playtest-compare a").get_attribute("href") == "#" + slug
        report = read(journal / summary["journeys"][slug]["report"])
        check_save(card.locator(".practice-save"), report)
        if not report["checkpoint"]:
            assert "51A7" in card.locator(".playtest-setup").text_content()
            assert "leave Tutorial off" in card.locator(".practice-help").last.text_content()

    first_link.press("Enter")
    expect(first_case.locator("h2")).to_be_focused()
    assert not chapters.count() and not index.is_visible()
    expect(first_case.locator(".playtest-setup")).to_contain_text("$27 in the House and $28 in the mine")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if folder:
        page.screenshot(path=folder / f"{width}-case.png", full_page=True)
    save = first_case.locator(".practice-save")
    with page.expect_download() as download:
        save.click()
    assert download.value.suggested_filename == save.get_attribute("download")
    first_report = read(journal / summary["journeys"][first]["report"])
    assert sha256(download.value.path().read_bytes()).hexdigest() == first_report["checkpoint_sha256"]
    first_case.locator(".playtest-observer summary").press("Enter")
    expect(first_case.locator(".playtest-observer p")).to_be_visible()
    outcome = first_case.get_by_role("combobox")
    note = first_case.get_by_role("textbox")
    sample = "Hired a patrol. I expected to pay $12 from the House.\nI had $11 left."
    outcome.select_option(label="Finished without help")
    note.fill(sample)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    with page.expect_download() as notes:
        first_case.get_by_role("button", name="Download case notes").press("Enter")
    assert notes.value.suggested_filename == first + "-playtest.txt"
    record = notes.value.path().read_text(encoding="utf-8")
    for field in (summary["rom_sha256"], save.get_attribute("download"), "Finished without help", sample):
        assert field in record
    if folder:
        page.screenshot(path=folder / f"{width}-observer.png", full_page=True)
    first_case.get_by_role("link", name="Reveal recorded route").press("Enter")
    expect(chapters.locator("h2")).to_be_focused()
    assert chapters.count() == 1 and chapters.get_attribute("id") == first
    assert not page.locator(".playtest-case:visible").count()
    chapters.locator(".chapter-links").first.get_by_role("link", name="Blind playtest case").press("Enter")
    expect(first_case.locator("h2")).to_be_focused()
    assert not chapters.count()

    expect(note).to_have_value(sample)
    expect(outcome).to_have_value("Finished without help")
    second_case = page.locator(f'article[id="playtest/{CASE_SLUGS[1]}"]')
    first_case.locator(".playtest-switch a").press("Enter")
    expect(second_case.locator("h2")).to_be_focused()
    assert not first_case.is_visible() and not chapters.count()
    expect(second_case.locator("textarea")).to_have_value("")
    expect(second_case.locator("select")).to_have_value("Still playing")
    page.go_back()
    expect(first_case.locator("h2")).to_be_focused()
    first_case.get_by_role("link", name="All playtest cases").press("Enter")
    expect(first_link).to_be_focused()

    last = CASE_SLUGS[-1]
    page.goto(uri + "#playtest/" + last)
    page.reload()
    last_case = page.locator(f'article[id="playtest/{last}"]')
    expect(last_case.locator("h2")).to_have_text("Lend to Eberl")
    expect(last_case).to_be_visible()
    assert not chapters.count() and not page.locator(".index-card:visible").count()
    assert page.locator(".playtest-case:visible").count() == 1
    expect(last_case.locator(".playtest-setup")).to_contain_text("$199 in the House")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_browser(browser, uri, width, height, folder, journal, summary):
    context = browser.new_context(viewport=dict(width=width, height=height), offline=True)
    page = context.new_page()
    page.set_default_timeout(7000)
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(uri)
    n = len(summary["journeys"])
    assert page.locator(".index-card:visible").count() == n
    assert not page.locator(".chapter:visible").count()
    assert page.locator('meta[name="undertaking-rom-sha256"]').get_attribute("content") == summary["rom_sha256"]
    results = inspect_tapes(page, journal, summary)
    results["comparison_panels"] = page.locator(".alternate").count()
    page.evaluate("""async () => {await Promise.all([...document.images].map(img => {
        img.loading = "eager"; return img.decode();
    }))}""")
    assert page.evaluate("[...document.images].every(img => img.naturalWidth === 160 && img.naturalHeight === 144)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if folder:
        page.screenshot(path=folder / f"{width}-index.png")
    for slug, entry in summary["journeys"].items():
        card = page.locator(f'a.index-card[href="#{slug}"]')
        card.click()
        heading = page.locator("h2:focus")
        expect(heading).to_have_text(card.locator(".card-title").text_content())
        assert page.locator(".chapter:visible").count() == 1
        assert page.locator(".chapter:visible .step").count() == entry["steps"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, slug)
        if slug in ("fund-patrol-after-vault", "lend-to-eberl-and-collect") and results["comparison_panels"]:
            extra = page.locator(".chapter:visible .alternate")
            expect(extra.locator("img")).to_have_count(2)
            expect(extra).to_contain_text("$41" if slug.startswith("fund-") else "Eberl’s repayment")
            if folder and slug.startswith("lend-"):
                extra.screenshot(path=folder / f"{width}-loans.png")
        if slug == "deliver-an-eberl-waybill":
            name = f"{slug}/collect-the-glass-invoice"
            page.locator(".chapter:visible .step-index summary").click()
            page.locator(f'.chapter:visible a[href="#{name}"]').click()
            expect(page.locator(f'section[id="{name}"] h3')).to_be_focused()
            current = page.locator(f'section[id="{name}"]')
            current.get_by_text("Controller tape", exact=False).click()
            current.get_by_text("Checks and trace", exact=True).click()
            assert current.get_by_text("Transition proof", exact=True).is_visible()
            assert current.locator(".tape kbd:visible").count() == 3
            assert current.locator("img:visible").count() == 2
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.go_back()
            expect(page.locator(f'#{slug} h2')).to_be_focused()
        if slug == "fund-patrol-after-vault" and folder:
            page.screenshot(path=folder / f"{width}-chapter.png")
        page.locator(".chapter:visible .chapter-back").click()
        expect(card).to_be_focused()
    for slug, step, phrase in (("red-abbey-patrol", "cancel-then-hire-patrol", "$12 paid"),
                               ("fund-patrol-after-vault", "verify-two-checks", "$11")):
        page.goto(uri + "#" + slug + "/" + step)
        current = page.locator(f'section[id="{slug}/{step}"]')
        expect(current.locator(".metrics")).to_contain_text(phrase)
        assert current.locator(".choices").is_visible()
        if folder and slug.startswith("fund-"):
            current.evaluate("el => el.scrollIntoView({block:'start'})")
            page.screenshot(path=folder / f"{width}-patrol.png")
    page.goto(uri + "#cartridge")
    expect(page.locator("#cartridge")).to_have_attribute("open", "")
    page.goto(uri)
    check_playtest(page, uri, journal, summary, folder, width)
    assert all(urlsplit(url).scheme in ("data", "file") for url in requests), requests
    assert not errors, errors
    context.close()
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("book", type=Path)
    parser.add_argument("--journeys", required=True, type=Path)
    parser.add_argument("--chromium", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    summary = read(args.journeys / "summary.json")
    uri = args.book.resolve().as_uri()
    with sync_playwright() as session:
        browser = session.chromium.launch(executable_path=args.chromium)
        for w, h in SIZES:
            totals = check_browser(browser, uri, w, h, args.screenshots, args.journeys, summary)
        page = browser.new_page(java_script_enabled=False, offline=True)
        page.goto(uri)
        assert page.locator(".chapter:visible").count() == len(summary["journeys"])
        page.goto(uri + "#playtest/" + CASE_SLUGS[0])
        assert page.locator(".playtest-case:visible").count() == 1
        assert not page.locator(".chapter:visible").count()
        page.get_by_role("link", name="Reveal recorded route").click()
        assert page.locator(".chapter:visible").count() == len(summary["journeys"])
        print(json.dumps(dict(verdict="pass", rom_sha256=summary["rom_sha256"],
                              book_sha256=sha256(args.book.read_bytes()).hexdigest(), chromium=browser.version,
                              viewports=SIZES, http_requests=0, page_errors=0, script_free_reading=True,
                              blind_cases=len(CASE_SLUGS), offline_case_notes=True, **totals),
                         indent=2))
        browser.close()


if __name__ == "__main__":
    main()
