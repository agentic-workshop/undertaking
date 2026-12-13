#!/usr/bin/env python3
"""Check every public leaf, destination and index label of a packed Field Codex."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


def sha(data):
    return sha256(data).hexdigest()


def clean(text):
    return " ".join(text.split())


def inventory(records, folder):
    expected, search = {}, []
    for r in records:
        for i, p in enumerate(r["pages"]):
            name = f'{r["key"]}-{i+1}.png'
            labels = [clean(t["text"]) for t in p["runs"] if t["role"] in ("link", "item")]
            links = [[label, "#" + records[j]["key"] + "/1"] for label, j in zip(labels, p["targets"], strict=True)]
            expected[name] = dict(title=clean(r["title"]), png=sha((folder/name).read_bytes()), links=links)
            if r["kind"] == "index":
                search.extend([label, clean(records[j]["title"])] for label, j in zip(labels, p["targets"]))
    return expected, search


def reject_bad_inputs(args):
    # Supply just the first leaf in a disposable crawl. Failure must occur
    # at that leaf and must not leave an HTML file.
    with TemporaryDirectory() as scratch:
        folder = Path(scratch) / "public"
        folder.mkdir()
        (folder/"pad.json").write_bytes((args.public/"pad.json").read_bytes())
        index = json.loads((args.public/"index.json").read_text())
        output = Path(scratch)/"bad.html"
        command = ["node", Path(__file__).with_name("gallery.mjs"), "--manifest", args.manifest,
                   "--public", folder, "--out", output]
        image = (args.public/"contents-1.png").read_bytes()
        for known, reason in [(True, "Revealed text"), (False, "Changed capture")]:
            index["screens"]["contents-1"]["known"] = known
            (folder/"index.json").write_text(json.dumps(index))
            (folder/"contents-1.png").write_bytes(image if known else image[:-1])
            failed = run(command, capture_output=True, text=True)
            assert failed.returncode and reason in failed.stderr and not output.exists(), failed.stderr


def crawl(tab, count):
    # Read the displayed document only. The gallery's next button visits
    # the leaves in subject order. Keep each run below browser history limits.
    return tab.evaluate("""async limit => {
        const q = id => document.getElementById(id);
        const result = [];
        for (let i = 0; i < limit; i++) {
            const image = q('screen'), download = q('download');
            await image.decode();
            const box = image.getBoundingClientRect(), scale = box.width/160;
            if (image.naturalWidth!==160 || image.naturalHeight!==144 ||
                scale!==box.height/144 || !Number.isInteger(scale) || scale<1 ||
                getComputedStyle(image).imageRendering!=='pixelated' ||
                box.left<0 || box.right>innerWidth || download.href!==image.src ||
                document.documentElement.scrollWidth>innerWidth)
                throw Error('Display or download changed at '+download.download);
            const bytes = Uint8Array.from(atob(image.src.split(',')[1]), c=>c.charCodeAt(0));
            const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
            result.push([download.download, {
                title:q('title').textContent,
                png:Array.from(digest,b=>b.toString(16).padStart(2,'0')).join(''),
                links:[...q('links').children].map(link=>[link.querySelector('span').textContent,link.hash])
            }]);
            if(q('next').disabled) break;
            q('next').click();
        }
        return { result, next:location.hash, last:q('next').disabled &&
                 result.at(-1)[0]===q('download').download };
    }""", count)


def lookup(tab, queries):
    tab.keyboard.press("/")
    missing = tab.evaluate("""queries => {
        const field=document.querySelector('#query');
        return queries.filter(([name,title])=>{
            field.value=name;
            field.dispatchEvent(new Event('input',{bubbles:true}));
            return ![...document.querySelectorAll('#results button span')].some(b=>b.textContent===title);
        });
    }""", queries)
    assert not missing, missing
    tab.locator("#find .close").click()


def moves(tab, out, expected):
    def check(name):
        tab.wait_for_function("name=>document.querySelector('#download').download===name", arg=name)
        tab.locator("#screen").evaluate("img=>img.decode()")

    def find(label, name):
        tab.keyboard.press("/")
        tab.locator("#query").fill(label)
        tab.keyboard.press("Enter")
        check(name)

    check("contents-1.png")
    photos = {}

    def snap(name):
        photos[name] = sha(tab.screenshot(path=out/name))

    snap("desktop.png")
    find("Empty truck", "stalled_loads-1.png")
    tab.keyboard.press("ArrowRight")
    check("stalled_loads-2.png")
    tab.keyboard.press("b")
    check("stalled_loads-1.png")
    tab.keyboard.press("ArrowDown")
    tab.keyboard.press("Enter")
    check("lift-1.png")
    tab.locator("#back").click()
    check("stalled_loads-1.png")
    assert tab.evaluate("document.activeElement.getAttribute('href')") == "#lift/1"
    tab.locator("#forward").click()
    check("lift-1.png")
    tab.go_back()
    check("stalled_loads-1.png")
    tab.keyboard.press("Home")
    check("contents-1.png")
    tab.locator("#subjects").select_option(label="Freight")
    check("freight-1.png")
    tab.get_by_role("link", name=re.compile("Ore route")).click()
    check("ore_route-1.png")
    tab.locator("#native").click()
    assert tab.locator("#screen").bounding_box()["width"] == 160
    tab.keyboard.press("z")
    assert tab.locator("#screen").bounding_box()["width"] >= 480
    with tab.expect_download() as download:
        tab.locator("#download").click()
    assert download.value.suggested_filename == "ore_route-1.png"
    assert sha(download.value.path().read_bytes()) == expected["ore_route-1.png"]["png"]
    snap("freight.png")
    for term, topic in (("Resume tips", "guided"), ("Buy a block", "blocks"),
                        ("Plot a line", "rail_petition"), ("Charter register", "charters"),
                        ("Freight orders", "freight_orders")):
        find(term, topic + "-1.png")
    snap("freight-orders.png")
    find("No dividend", "dividends-1.png")
    tab.locator("#az").click()
    check("ranges-1.png")
    tab.locator("#links a").first.click()
    check("index_ABC-1.png")
    tab.locator("#pages button").nth(2).click()
    check("index_ABC-3.png")
    tab.keyboard.press("?")
    assert tab.locator("#keys").is_visible()
    tab.keyboard.press("Escape")
    for w, h in [(390, 844), (320, 568), (844, 390)]:
        tab.set_viewport_size(dict(width=w, height=h))
        tab.locator("#contents").tap()
        check("contents-1.png")
        tab.locator("#search").tap()
        tab.locator("#query").fill("Inez")
        tab.locator("#results button").first.tap()
        check("steward-1.png")
        tab.locator("#native").tap()
        assert tab.locator("#screen").bounding_box()["width"] == 160
        tab.locator("#fit").tap()
        assert tab.locator("#screen").bounding_box()["width"] >= 320
        if w == 390:
            snap("phone.png")
        tab.locator("#next").tap()
        check("steward-2.png")
        tab.locator("#prev").tap()
        check("steward-1.png")
        tab.locator("#back").tap()
        check("steward-2.png")
    return photos


def main():
    if not __debug__:
        raise SystemExit("Run acceptance checks without -O.")
    parser = ArgumentParser(description=__doc__)
    for arg in ("manifest", "public", "gallery", "out"):
        parser.add_argument("--"+arg, type=Path, required=True)
    parser.add_argument("--chromium", default=which("chromium"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    reject_bad_inputs(args)
    manifest = json.loads(args.manifest.read_text())
    html = args.gallery.read_text()
    expected, queries = inventory(manifest["records"], args.public)
    source = re.findall(r'"image":"data:image/png;base64,([A-Za-z0-9+/=]+)"', html)
    assert sorted(sha(b64decode(p, validate=True)) for p in source) == sorted(v["png"] for v in expected.values())
    tape = json.loads((args.public/"pad.json").read_text())
    assert tape["rom_sha256"] in html and sha(args.manifest.read_bytes()) in html
    errors, requests = [], []
    origin = "https://offline.invalid/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        context = browser.new_context(offline=True, has_touch=True)
        context.route(origin, lambda route: route.fulfill(content_type="text/html", body=html))
        context.on("request", lambda r: requests.append(r.url) if r.url != origin else None)

        def open_gallery(w, h, fragment=""):
            page = context.new_page()
            page.set_default_timeout(12_000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_viewport_size(dict(width=w, height=h))
            page.goto(origin+fragment)
            page.wait_for_function("document.querySelector('#screen').naturalWidth===160")
            return page

        remaining = dict(expected)
        fragment = ""
        sizes = [(1440,900), (390,844), (320,568), (844,390), (1024,768), (1280,800)]
        for w,h in sizes:
            tab = open_gallery(w,h,fragment)
            batch = crawl(tab,(len(expected)+len(sizes)-1)//len(sizes))
            for name, sample in batch["result"]:
                assert remaining.pop(name) == sample, (name, sample)
            print("PASS",w,h,len(batch["result"]),"pages")
            tab.close()
            fragment = batch["next"]
            if batch["last"]:
                break
        assert not remaining and batch["last"], list(remaining)
        tab = open_gallery(1280,800)
        lookup(tab, queries)
        photos = moves(tab, args.out, expected)
        tab.close()
        version = browser.version
        context.close()
        browser.close()
    assert not requests and not errors, (requests, errors)
    result = dict(rom_sha256=tape["rom_sha256"], manifest_sha256=sha(args.manifest.read_bytes()),
                  gallery_sha256=sha(args.gallery.read_bytes()), chromium=version,
                  leaves=len(expected), links=sum(len(v["links"]) for v in expected.values()),
                  index_labels=len(queries), sizes=sizes, screenshots=photos,
                  rejected=["private disclosure", "truncated PNG"],
                  external_requests=requests, page_errors=errors)
    (args.out/"gallery.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS",result["leaves"],"public leaves,",result["links"],"links,",len(queries),"index labels")


if __name__ == "__main__":
    main()
