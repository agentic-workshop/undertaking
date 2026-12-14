"""Exercise the offline Accounts edition in a clean, headless Chromium context."""
import argparse
import json
import shutil
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import sync_playwright

import pack


def verify(browser, source, proof, screenshots, player):
    context = browser.new_context(offline=True, has_touch=True, viewport={"width": 1536, "height": 1024})
    page = context.new_page()
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    context.on("request", lambda request: requests.append(request.url)
               if request.url.startswith(("https://", "http://")) else None)
    page.goto(source.as_uri())
    view = page.locator("#view")
    figure = page.locator("#gallery")

    def button(label, scope=page):
        return scope.get_by_role("button", name=label, exact=True)

    def click(label, scope=page):
        button(label, scope).click(timeout=3000)

    def image_is(item):
        screen = figure.locator("img")
        assert screen.get_attribute("src") == item["src"], item["title"]
        assert screen.evaluate("async img => { await img.decode(); return img.naturalWidth === 160 && img.naturalHeight === 144; }")
        assert figure.locator("#caption").inner_text() == f"{item['title']} · Shift {item['shift']}"

    def fits(label, capture=False):
        layout = page.evaluate("""() => {
          const image=document.querySelector('.lcd');
          const chart=document.querySelector('.chart');
          const boundaries=chart?.getBoundingClientRect();
          const clipped=chart?[...chart.querySelectorAll('text')].filter(text=>{
            const b=text.getBoundingClientRect();
            return b.left < boundaries.left-.2 || b.right > boundaries.right+.2 ||
              b.top < boundaries.top-.2 || b.bottom > boundaries.bottom+.2;
          }).map(text=>text.textContent):[];
          return {
            overflow:document.documentElement.scrollWidth-innerWidth,
            clipped,
            tables:[...document.querySelectorAll('.tableClip')].filter(t=>
              !t.closest('details:not([open])') && t.clientWidth && t.scrollWidth-t.clientWidth>1
            ).length,
            native: image.naturalWidth === 160 && image.naturalHeight === 144,
            sharp: getComputedStyle(image).imageRendering === 'pixelated'
          };
        }""")
        assert layout["overflow"] <= 0 and not layout["clipped"] and not layout["tables"], (label, layout)
        assert layout["native"] and layout["sharp"], (label, layout)
        if capture and screenshots:
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=screenshots / (label + ".png"), full_page=True)

    assert view.get_by_text("$396", exact=True).is_visible()
    assert view.get_by_text("$1,719", exact=True).is_visible()
    image_is(proof["city"]["combined"]["captures"]["score"])
    fits("accounts", capture=True)
    for mode, key in (("House cash", "cash"), ("Spending", "spent")):
        click(mode, view)
        assert button(mode, view).evaluate("button => button === document.activeElement")
        series = view.get_by_role("slider").evaluate("""control=>{
          const rows=[];
          for (let i=0;i<=Number(control.max);++i) {
            control.value=i;
            control.dispatchEvent(new Event('input'));
            rows.push(['combined-value','control-value','when'].map(id=>document.getElementById(id).textContent));
          }
          return rows;
        }""")
        for shift, (row, combined, control) in enumerate(zip(
                series, proof["city"]["combined"]["points"], proof["city"]["control"]["points"], strict=True), 11):
            assert row == [f"${combined[key]:,}", f"${control[key]:,}", f"Shift {shift} of 150"], (mode, shift, row)
        fits(mode)
    slider = view.get_by_role("slider")
    slider.press("Home")
    assert "Shift 11 of 150" == view.locator("#when").inner_text()
    slider.press("ArrowRight")
    assert "Shift 12 of 150" == view.locator("#when").inner_text()
    click("Play ledger", view)
    page.wait_for_function("Number(document.querySelector('#scrub').value) > 3")
    click("Pause ledger", view)
    click("House cash", view)
    for key, item in proof["city"]["combined"]["captures"].items():
        click(item["title"], view)
        assert view.locator("#when").inner_text() == f"Shift {item['shift']} of 150"
        click("Combined", figure)
        image_is(item)
        click("Control", figure)
        counterpart = proof["city"]["control"]["captures"][key]
        image_is(counterpart)
        assert item["shift"] == counterpart["shift"]
    click("Previous capture", figure)
    image_is(proof["city"]["control"]["captures"]["council-quote"])
    click("Next capture", figure)
    image_is(proof["city"]["control"]["captures"]["score"])

    click("Council")
    for charter, label in (("2/2", "Playable 2 / 2"), ("3/3", "Calibration 3 / 3")):
        click(label, view)
        click("Clear all", view)
        page.get_by_role("checkbox", name="Chapel escalation").check()
        assert page.get_by_role("checkbox", name="Chapel escalation").is_checked()
        click("Enable all", view)
        assert view.get_by_role("checkbox", checked=True).count() == 5
        cases = view.locator("#rule-form").evaluate("""form=>{
          const boxes=[...form.querySelectorAll('input')];
          const all=[];
          for (let mask=0;mask<32;++mask) {
            boxes.forEach((box,i)=>{box.checked=Boolean(mask & (1<<i))});
            boxes[0].dispatchEvent(new Event('change',{bubbles:true}));
            all.push([...document.querySelectorAll('.bar-line span:last-child')].map(label=>label.textContent));
          }
          return all;
        }""")
        for mask, visible in enumerate(cases):
            expected = []
            for group in ("sample", "holdout"):
                group_rows = proof["matrix"][charter][group]
                for route, key in (("warden", "wardens"), ("estate", "both")):
                    for selected in (str(mask), "0"):
                        row = group_rows[selected][route]
                        expected.append(f"{row[key]:,} / {row['deeds']:,}")
            assert visible == expected, (charter, mask, visible)
    assert page.get_by_text("The Council routes leave the permit unsigned.", exact=False).is_visible()
    fits("council", capture=True)

    click("Cap sensitivity")
    for group, name in (("sample", "1,024 matched"), ("holdout", "128 held out"), ("all", "All deeds")):
        click(name, view)
        for outcome, metric in (("both", "Full ownership and Warden"), ("wardens", "Warden")):
            click(metric, view)
            rows = view.get_by_role("row").all_inner_texts()[1:]
            assert len(rows) == 6
            for row in rows:
                cap, estate, guarded = row.split("\t")
                case = proof["caps"][cap.replace(" ", "")][group]
                for route, text in (("estate", estate), ("guarded", guarded)):
                    assert text == f"{case[route][outcome]:,} / {case[route]['deeds']:,}"
    fits("caps", capture=True)

    click("Mine life")
    assert view.get_by_role("row", name="East built 183 249").is_visible()
    assert view.get_by_role("row", name="Shaw deaths 171 43").is_visible()
    assert view.get_by_role("row", name="Paid service 0 175").is_visible()
    click("Revoked", figure)
    image_is(proof["warrant"]["captures"]["02-no-build"])
    click("Signed", figure)
    image_is(proof["warrant"]["captures"]["02-remote-charge"])
    click("Shift 72", view)
    assert "By shift 72" in view.inner_text()
    click("Shift 48", view)
    fits("home", capture=True)
    click("Two pits", view)
    assert view.get_by_role("row", name="Median purse $424 $433.50 $266", exact=True).is_visible()
    click("24", view)
    assert view.get_by_role("row", name="Median purse $369.50 $235 $120", exact=True).is_visible()
    click("21 Ichor", view)
    assert view.get_by_text("$399", exact=True).is_visible()
    assert view.get_by_text("$208", exact=True).is_visible()
    for arm, label in (("all", "All five"), ("classic", "Classic")):
        click(label, figure)
        for key in ("Quote", "Receipt"):
            click(key, view)
            image_is(proof["exchange"][arm]["captures"][key.lower()])
    fits("ichor", capture=True)

    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        for tab, label in (("City ledger", "accounts"), ("Mine life", "ichor"),
                           ("Council", "council"), ("Cap sensitivity", "caps")):
            click(tab)
            figure.locator("img").evaluate("img => img.decode()")
            fits(f"{label}-{width}", capture=True)
            if label == "ichor":
                click("Home pit", view)
                figure.locator("img").evaluate("img => img.decode()")
                fits(f"home-{width}", capture=True)
                click("Two pits", view)
                fits(f"two-pit-{width}")
                click("21 Ichor", view)

    link = page.get_by_role("link", name="Play a saved shift")
    assert link.get_attribute("href") == "Saved-shifts.html"
    player_verified = "relative link"
    if player:
        with page.expect_popup() as popup:
            link.click()
        target = popup.value
        target.wait_for_load_state("load")
        assert target.url == source.with_name("Saved-shifts.html").as_uri()
        target.locator("canvas").first.wait_for(state="visible")
        target.close()
        player_verified = "offline player opened"
    context.close()
    assert not errors and not requests, (errors, requests)
    return dict(sha256=sha256(source.read_bytes()).hexdigest(), rom=proof["rom"],
                chromium=browser.version, widths=[1536, 390, 320], city_points=280, city_pairs=8,
                checked_charters=64, checked_caps=6, sale_units=21, player=player_verified,
                page_errors=errors, external_requests=requests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Temporary destination for browser evidence")
    parser.add_argument("--kit", type=Path, help="Use Accounts.html and Saved-shifts.html from an offline kit")
    parser.add_argument("--player", action="store_true", help="Also open the adjacent offline player")
    args = parser.parse_args()
    directory = args.kit.resolve() if args.kit else pack.OUT.parent
    source = directory / pack.OUT.name
    assert source.read_bytes() == pack.document().encode("utf-8")
    proof = pack.evidence()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        result = verify(browser, source, proof, args.out, args.player or args.kit is not None)
        browser.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
