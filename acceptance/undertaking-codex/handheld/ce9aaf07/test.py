from pathlib import Path
import json,shutil
from zipfile import ZipFile
from playwright.sync_api import sync_playwright, expect
base=Path("acceptance/undertaking-survey/release/ce9aaf07").resolve()
output=Path(__file__).with_name('Chromatic-Check-ce9aaf07.html')
with ZipFile(output.with_suffix(".zip")) as packed:
    assert packed.read(output.name) == output.read_bytes()
journals=base/'visits/journals'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'))
    page=b.new_page(viewport=dict(width=390,height=844))
    errors=[]
    page.on('pageerror',lambda x:errors.append(str(x)))
    def local(route):
        if route.request.url=='https://test.invalid/':
            route.fulfill(path=output,content_type='text/html')
        else:
            errors.append(route.request.url)
            route.abort()
    page.route('**/*',local)
    page.set_default_timeout(5000)
    page.goto('https://test.invalid/')
    assert not errors,errors
    assert page.evaluate('Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)')
    page.locator('details').last.locator('summary').click()
    for w in [320,390,1120]:
        page.set_viewport_size({'width':w,'height':860})
        assert page.evaluate('document.documentElement.scrollWidth')==w
    page.locator('#files').set_input_files([base/'undertaking.gbc',base/'undertaking-volatile.gbc',*sorted(journals.glob("*.sav"))])
    expect(page.locator("#result")).to_contain_text("surplus.sav")
    text=page.inner_text('#result')
    assert 'R8 battery' in text and 'R8 temporary' in text
    assert text.count('Latest passing')==7 and text.count('checksum in B')==2
    for path in journals.glob('*.sav'):
        info=json.loads(path.with_suffix('.json').read_text())
        sub=text.split(path.name+'\n')[1].split('\n\n')[0]
        assert info['seed']+' · shift '+str(info['turn'])+' ·' in sub
    def check(name,raw,expected):
        page.locator('#files').set_input_files(dict(name=name,mimeType='application/octet-stream',buffer=bytes(raw)))
        expect(page.locator("#result")).to_contain_text(name)
        part=page.inner_text('#result').split(name+'\n')[-1]
        assert all(msg in part for msg in expected),part
    check('unknown.gbc',bytes(1048576),['Unknown image'])
    check('short.sav',bytes(8000),['Unexpected size'])
    check('blank.sav',bytes(8192),['blank','No passing'])
    data=bytearray((journals/'election.sav').read_bytes())
    data[4097]^=1
    check('damaged.sav',data,['failed checksum','checksum in A'])
    data[4]^=1
    check('both.sav',data,['No passing'])
    for a in page.locator('a[download]').all():
        with page.expect_download() as job:a.click()
        assert job.value.path().read_bytes()==(journals/job.value.suggested_filename).read_bytes()
    page.locator('textarea').last.fill("Example only · no device")
    with page.expect_download() as job:page.click('#export')
    report=job.value.path().read_text()
    assert "Example only" in report and 'damaged.sav' in report and len(report)<6000
    assert not errors,errors
    print('PASS 3 widths, 6 pictures, both ROMs, 7 reads and byte-identical downloads, 5 negative cases, field notes, no network.')
    b.close()
