import argparse
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlparse
import json
import re
from playwright.sync_api import expect, sync_playwright

parser = argparse.ArgumentParser(description='Check the extracted kit contents page in offline Chromium.')
parser.add_argument('--kit', required=True, type=Path)
parser.add_argument('--chromium', required=True, type=Path)
parser.add_argument('--out', required=True, type=Path)
args=parser.parse_args()
directory=args.kit.resolve(strict=True)
work=args.out.resolve()
if work==directory or directory in work.parents:
    parser.error('Choose an output folder outside the kit.')
work.mkdir(parents=True,exist_ok=True)
start=directory/'START-HERE.html'
browser_path=str(args.chromium.resolve(strict=True))
targets = [
    ('Undertaking.html', 'Undertaking · House of Hours'),
    ('guide/Undertaking-Your-First-Shift.pdf', None),
    ('LESSONS.html', 'Undertaking · Your First Shift · Practice lessons'),
    ('PLAY.html', 'House of Hours · Field Book'),
    ('JOURNAL.html', 'Undertaking · Playtest journal'),
    ('guide/Undertaking-Playthrough-Atlas-Expanded.pdf', None),
]

report = {'start_sha256': sha256(start.read_bytes()).hexdigest(), 'viewports': [], 'navigation': []}
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=browser_path, headless=True)
    context = browser.new_context(offline=True)
    alerts = []
    external = []
    page = context.new_page()
    page.on('pageerror', lambda error: alerts.append(str(error)))
    page.on('request', lambda request: external.append(request.url) if urlparse(request.url).scheme in ('https', 'http') else None)
    for width, height in [(1440, 990), (390, 844), (320, 725), (768, 1024)]:
        page.set_viewport_size({'width': width, 'height': height})
        page.goto(start.as_uri())
        assert page.get_by_role('heading', level=1).inner_text() == 'Undertaking'
        assert page.locator('img').evaluate('(image) => image.complete && image.naturalWidth === 704')
        assert page.locator('script, input, iframe, object, embed').count() == 0
        assert not re.search(r'[—:;]', page.locator('body').inner_text())
        measurement = page.locator('main').evaluate('''(main) => ({
          viewport: innerWidth,
          content: document.documentElement.scrollWidth,
          title: main.querySelector("h1").getBoundingClientRect().width,
          titleScrollWidth: main.querySelector("h1").scrollWidth,
          actionsBottom: main.querySelector(".opening-links").getBoundingClientRect().bottom,
          height: document.documentElement.scrollHeight
        })''')
        assert measurement['content'] == measurement['viewport'], measurement
        assert measurement['titleScrollWidth'] <= measurement['title'] + 1, measurement
        assert measurement['actionsBottom'] < height, measurement
        report['viewports'].append(measurement)
        names = {1440: 'desktop', 390: 'narrow'}
        if width in names:
            page.screenshot(path=work / f'{names[width]}.png', full_page=True)
        assert page.locator('a').count() == len(targets)
        for href, _ in targets:
            page.keyboard.press('Tab')
            assert page.locator(':focus-visible').get_attribute('href') == href
            assert page.locator(':focus-visible').evaluate('(link) => getComputedStyle(link).outlineStyle') == 'solid'

    for href, expected_title in targets:
        page.goto(start.as_uri())
        link = page.locator(f'a[href="{href}"]')
        assert unquote(urlparse(link.evaluate('(link) => link.href')).path) == str(directory / href)
        assert (directory / href).is_file()
        if expected_title:
            if href == 'Undertaking.html':
                page.keyboard.press('Tab')
                page.keyboard.press('Enter')
            else:
                link.click()
            page.wait_for_url((directory / href).as_uri())
            if href == 'JOURNAL.html':
                expect(page.get_by_role('banner')).to_contain_text('Playtest journal', timeout=3000)
                assert page.get_by_role('navigation', name='Journal pages').get_by_role('button').count() == 100
            else:
                expect(page).to_have_title(expected_title, timeout=3000)
        else:
            with page.expect_download(timeout=6000) as output:
                link.click(no_wait_after=True)
            download = output.value
            assert download.suggested_filename == Path(href).name
            with download.path().open('rb') as received:
                assert received.read(5) == b'%PDF-'
            assert sha256(download.path().read_bytes()).digest() == sha256((directory/href).read_bytes()).digest()
        report['navigation'].append({'path': href, 'title': page.title() if expected_title else None, 'result': 'passed'})

    assert not alerts, alerts
    assert not external, external
    report['external_requests'] = external
    report['page_errors'] = alerts
    browser.close()

(work / 'checks.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
