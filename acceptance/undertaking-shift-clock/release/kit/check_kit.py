#!/usr/bin/env python3
"""Test the extracted Clock Edition start page and all portable saves offline."""

from argparse import ArgumentParser
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from bundle import PREVIOUS, digest, parse_checksums

REPO = PREVIOUS.parents[1]
sys.path[:0] = [
    str(PREVIOUS / 'playtest/offline'),
    str(REPO / 'acceptance/undertaking-hours/fieldbook'),
]

from check import CLOCK
from check_examples import check_examples, kit_fingerprints

DESTINATIONS = (
    ('Undertaking.html', 'Undertaking · House of Hours'),
    ('guide/Undertaking-Your-First-Shift.pdf', None),
    ('LESSONS.html', 'Undertaking · Clock Edition · Practice lessons'),
    ('PLAY.html', 'House of Hours · Field Book'),
    ('JOURNAL.html', 'Undertaking · Playtest journal'),
    ('guide/Undertaking-Playthrough-Atlas-Expanded.pdf', None),
)


def check_entry(page, kit, out):
    start = kit / 'START-HERE.html'
    sizes = []
    for width, height in [(1440, 990), (768, 1024), (390, 844), (320, 725)]:
        page.set_viewport_size({'width': width, 'height': height})
        page.goto(start.as_uri())
        expect(page.get_by_role('heading', level=1)).to_have_text('Undertaking')
        expect(page.get_by_role('heading', name='Read the shift clock')).to_be_visible()
        assert page.locator('img').evaluate_all(
            '(images) => images.every(image => image.complete && image.naturalWidth > 0)'
        )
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
        assert page.locator('a').count() == len(DESTINATIONS)
        for href, _ in DESTINATIONS:
            page.keyboard.press('Tab')
            focus = page.locator(':focus-visible')
            assert focus.get_attribute('href') == href
            assert focus.evaluate('(link) => getComputedStyle(link).outlineStyle') == 'solid'
        if width in (1440, 390):
            page.goto(start.as_uri())
            page.screenshot(path=out / f'start-{width}.png', full_page=True)
        sizes.append(measurement)

    page.set_viewport_size({'width': 1440, 'height': 990})
    destinations = []
    for href, title in DESTINATIONS:
        page.goto(start.as_uri())
        link = page.locator(f'a[href="{href}"]')
        assert link.evaluate('(link) => link.href') == (kit / href).as_uri()
        entry = {'path': href}
        if title:
            if href == 'Undertaking.html':
                page.keyboard.press('Tab')
                page.keyboard.press('Enter')
            else:
                link.click()
            page.wait_for_url((kit / href).as_uri())
            if href == 'JOURNAL.html':
                expect(page.get_by_role('banner')).to_contain_text('Playtest journal')
                expect(page.get_by_role('navigation', name='Journal pages').get_by_role('button')).to_have_count(100)
            else:
                expect(page).to_have_title(title)
            entry['title'] = page.title()
        else:
            with page.expect_download() as downloaded:
                link.click()
            pdf = downloaded.value
            assert pdf.suggested_filename == Path(href).name
            assert pdf.path().read_bytes() == (kit / href).read_bytes()
            entry['sha256'] = digest(pdf.path().read_bytes())
        destinations.append(entry)
    return {'viewports': sizes, 'destinations': destinations}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--kit', required=True, type=Path, help='Extracted Clock Edition kit')
    parser.add_argument('--out', required=True, type=Path, help='New or empty evidence folder outside the kit')
    parser.add_argument('--chromium', required=True, type=Path, help='Playwright Chromium executable')
    parser.add_argument('--part', choices=('entry', 'saves', 'all'), default='all')
    args = parser.parse_args()
    kit, out, chromium = (path.resolve(strict=False) for path in (args.kit, args.out, args.chromium))
    if not __debug__:
        parser.error('Run without Python optimization so assertions execute')
    if out.is_relative_to(kit) or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        parser.error('Use a new or empty output folder outside the extracted kit')
    if not chromium.is_file():
        parser.error('Chromium executable was not found')

    manifest = parse_checksums((kit / 'SHA256SUMS').read_bytes())
    before = kit_fingerprints(kit, manifest)
    for name, hexdigest in manifest.items():
        assert digest((kit / name).read_bytes()) == hexdigest, name
    out.mkdir(parents=True, exist_ok=True)
    requests, errors = [], []
    flags = ['--disable-background-networking']
    if sys.platform == 'darwin':
        flags += ['--single-process', '--in-process-gpu', '--no-zygote']

    result = {}
    with TemporaryDirectory(dir=out, prefix='profile-') as profile, sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            profile, executable_path=str(chromium), headless=True, offline=True,
            accept_downloads=True, downloads_path=str(Path(profile) / 'downloads'),
            viewport={'width': 1050, 'height': 850}, args=flags,
        )
        try:
            context.add_init_script(CLOCK)
            context.route(re.compile(r'^https?://'), lambda route: route.abort())
            page = context.new_page()
            page.set_default_timeout(12000)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('request', lambda request: requests.append(request.url)
                    if not request.url.startswith(('file:', 'blob:', 'data:', 'about:')) else None)
            if args.part in ('all', 'entry'):
                result['entry'] = check_entry(page, kit, out)
                print('PASS six starter links and four viewport widths', flush=True)
            if args.part in ('all', 'saves'):
                names = [name for name in before if name.endswith('.sav')]
                saves = check_examples(page, kit, names, Path(profile))
                result.update(
                    save_count=len(saves), pyboy_version=version('pyboy'), saves=saves,
                    each_save_opened_as_copy=True,
                    each_copy_exported_byte_for_byte=True,
                    each_resumed_screen_matched_native=True,
                    campaign_preserved_after_each_reload=True,
                )
            assert not requests and not errors, (requests, errors)
        finally:
            context.close()

    assert not Path(profile).exists()
    assert kit_fingerprints(kit, manifest) == before
    for name, hexdigest in manifest.items():
        assert digest((kit / name).read_bytes()) == hexdigest, name
    result.update(
        verdict='pass', external_requests=requests, page_errors=errors,
        disposable_profile_removed=True, verified_kit_files_unchanged=True,
        rom_sha256=manifest['undertaking.gbc'], symbols_sha256=manifest['undertaking.noi'],
        start_sha256=manifest['START-HERE.html'], kit_html_sha256={
            name: manifest[name] for name, _ in DESTINATIONS if name.endswith('.html')
        },
    )
    (out / 'checks.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
