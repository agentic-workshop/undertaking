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
    assert len(set(images)) == len(images) == report["unique_pngs"]
    assert report["captures"] == len(report["sources"])
    for path, item in report["sources"].items():
        original = (BUILD / path).read_bytes()
        assert sha256(original).hexdigest() == item["sha256"]
        assert images[item["image"]] == original
    plates = [p for sec in packed["sections"] for p in sec["plates"]] + packed["afterwords"]
    assert {s["image"] for p in plates for s in p["shots"]} == set(range(len(images)))
    return images, packed["sections"], packed["afterwords"]


def check_replays(images, sections, afterwords):
    # The dedicated routes must use the real captured frames, including
    # before/after shots, without making a hidden image public.
    manifest = OUT / "qualification.json"
    suites = json.loads(manifest.read_text())["suites"] if manifest.exists() else {}
    groups = {s["name"]: s["plates"] for s in sections}
    hidden = {s["image"] for group in [*groups.values(), afterwords]
              for p in group if p["secret"] for s in p["shots"]}
    counts = {}
    for source, title, path in [("chord", "A+B", "chord/qualification.json"),
                                ("passages", "Passages", "passages/passages.json")]:
        if source not in suites and not (OUT / path).exists():
            continue
        data = json.loads((OUT / suites.get(source, {}).get("report", path)).read_text())
        plates = groups[title]
        assert not any(p["secret"] for p in plates)
        shots = [s for p in plates for s in p["shots"]]
        assert not hidden.intersection(s["image"] for s in shots)
        if source == "chord":
            # The opening deed is already in the seed playthrough.
            expected = {n: c for n, c in data["captures"].items() if n != "deed"}
            assert [p["shots"][0]["name"] for p in plates[:3]] == ["repaired", "sky-before", "second-mine"]
            assert [s["name"] for s in plates[1]["shots"]] == ["sky-before", "sky-detail", "deep-overview", "sky-return"]
            counts["switches"] = len(data["cases"])
        else:
            assert [p["shots"][0]["name"] for p in plates] == [c["label"] for c in data["cards"]]
            expected = {}
            for plate, card in zip(plates, data["cards"]):
                key = card["label"]
                assert plate["shots"][0]["label"] == {"book": "Journal", "coach": "Coach", "train": "Train"}[card["plate"]]
                if key == "express":
                    assert card["plate"] == "train" and card["shifts"] == 1
                run = data["restored" if key == "reopening" else "outbound"]
                for name in (key, key + "-before", key + "-after"):
                    expected[name] = run["captures"][name]
            counts["passages"] = len(data["cards"])
        assert len(shots) == len(expected)
        assert {s["name"] for s in shots} == set(expected)
        for shot in shots:
            meta = expected[shot["name"]]
            assert shot["frame"] == meta["frame"]
            assert sha256(images[shot["image"]]).hexdigest() == meta["sha256"]
        counts[source + "_captures"] = len(shots)
    return counts


def check_reach(report, sections):
    """Match each new view back to a named, signed-off capture from this ROM."""
    chapters = {s["name"]: s["plates"] for s in sections}
    topics = ["Survey to empire", "The Surveyors", "Saint Orra", "The Sixth Bell", "The Exchange", "Recovery & restart",
              "Railways", "Enterprises", "The Salt Line", "Field notes"]
    plates = [p for title in topics for p in chapters.get(title, [])]
    shots = {(p["seed"], s["name"], s["frame"], s["shift"], s["image"])
             for p in plates for s in p["shots"] if "seed" not in s}
    # A cross-deed comparison reuses the original public views from each
    # campaign, so verify the shot's own seed as well as its frame.
    for shot in (s for p in plates for s in p["shots"] if "seed" in s):
        route = chapters["Seed " + shot["seed"]]
        source = next(s for p in route if not p["secret"] for s in p["shots"] if s["name"] == shot["name"])
        assert shot == dict(source, seed=shot["seed"], label=shot["seed"])
    hidden = {s["image"] for section in sections for p in section["plates"]
              if p["secret"] for s in p["shots"]}
    assert not hidden.intersection(s["image"] for p in plates if not p["secret"] for s in p["shots"])
    manifest = OUT / "qualification.json"
    suites = json.loads(manifest.read_text())["suites"] if manifest.exists() else {}
    required = {
        "route": {"bridge/express", "bridge/compare", "bridge/proposed-first", "bridge/proposed-zoom",
                     "bridge/proposed-second", "bridge/proposed-third", "bridge/proposed-last", "bridge/offer",
                     "bridge/connected", "bridge/timetable", "loop/through", "loop/refused",
                     "loop/lift", "loop/diversion", "loop/alternate-first", "loop/survives"},
        "approach": {"route/canal", "route/corner", "route/destination", "route/plan-3",
                     "route/mark-C3", "route/ribbon-C3", "route/mark-C1", "route/ribbon-C1",
                     "route/C3-quote", "route/plan-2", "route/C2-quote", "route/C2-signed",
                     "route/plan-1", "route/C1-signed", "route/arrived", "reload/restored-goal"},
        "tenders": {"setup/now", "setup/next", "setup/preview", "setup/atlas", "setup/empty",
                    "setup/stock", "setup/terms", "invoice/offer", "invoice/confirm", "invoice/receipt",
                    "sponsor/confirm", "sponsor/receipt", "reload/still-spent", "reload/petition",
                    "reload/connected", "reload/receipt"},
        "maps": {"world-overview", "world-detail", "town-overview", "town-detail", "quote-1"},
        "streets": {"one-door-plan", "block-5-plan", "suspended-street", "both-banks-plan"},
        "panorama": {"privilege", "bridge", "bridge-plan"},
        "rail": {"branch-survey", "branch-signed", "sleeper", "change", "express", "whole-system"},
        "saturation": {"connections-19", "complete", "review-chart", "empty"},
        "frontier": {name + "-running" for name in ("fir-cross", "white-stair", "linden-baths", "lacuna")},
        "capital": {"rail-credit", "white-stair-line", "white-stair-charter", "privilege-star",
                    "restored", "canvass-discount", "first-seal", "votes", "awakening", "ending", "score"},
        "tutorial": {"guided-deed", "notes-index", "at-the-pit", "the-rider",
                     "note-deed", "note-lines", "note-town", "note-clash"},
        # Both sides of a trade use receipt-0. A restart can also produce
        # identical notes on several deeds. Verify the actual branch as well.
        "counter": {"surplus/counter-0", "controls/maximum-sell", "surplus/quote-0",
                    "surplus/receipt-0", "surplus/receipt-1", "surplus/receipt-2", "surplus-resume/ledger",
                    "purchase/receipt-0", "purchase/refusal-0", "purchase/receipt-1", "purchase/refusal-1"},
        "recovery": {"0BB0/terms", "0BB0/opposed", "0BB0/favour-spent",
                     "8FFF/raid", "8FFF/closed", "8FFF/closed-remedy", "8FFF/repaired",
                     "8FFF/no-support", "8FFF/stalled-lot", "8FFF/stalled-remedy", "8FFF/collecting"},
        "restart": {"guided-same/pause-new-deed", "guided-same/confirm", "guided-same/again-note-deed",
                    "stopped/new-deed", "guided-reroll/again-note-drill", "guided-reroll/note-rider",
                    "guided-reroll/station-quarter", "guided-same/journal", "resume/ticket", "resume/restored"},
    }
    assert required.keys() & suites.keys() <= report["reviewed"].keys()
    verified, counts = set(), {}
    for name, entry in report["reviewed"].items():
        path = BUILD / entry["report"]
        raw = path.read_bytes()
        data = json.loads(raw)
        assert sha256(raw).hexdigest() == entry["sha256"]
        assert data["rom_sha256"] == entry["rom_sha256"]
        if (BUILD / "undertaking.gbc").exists():
            assert sha256((BUILD / "undertaking.gbc").read_bytes()).hexdigest() == entry["rom_sha256"]
        if name in suites:
            assert path == OUT / suites[name]["report"] and entry["sha256"] == suites[name]["sha256"]
        if name == "tutorial":
            runs = {k: v["replay"] for k, v in data.items() if isinstance(v, dict) and "replay" in v}
            notes = chapters["Field notes"]
            assert [p["lesson"] for p in notes] == list(range(1, data["contextual_lessons"] + 1))
            assert [p["lesson"] for p in notes if p["secret"]] == [38, 39, 40]
            for note in notes:
                source = next(n for group in ("pit", "rider", "restored", "mountain")
                              for n in data[group]["notes"] if n["id"] == note["lesson"] and not n["review"])
                assert note["title"] == source["title"]
                assert note["shots"][0]["name"] == "note-" + source["lesson"].lower()
                assert note.get("prompt", note["caption"]) == " ".join(source["prompt"])
                if "body" in source:
                    assert note["caption"] == " ".join(source["body"])
        elif name == "maps":
            runs = {"walks": data["replay"], "zoom": data["zoom"]}
        elif name == "frontier":
            runs = {"outward": data["outward"], "return": data["return_to_orra"]}
            required[name].update({"express-ticket", "next-loads"} & runs["return"]["captures"].keys())
        elif name == "panorama":
            runs = {"": data["replay"]}
        elif name in {"route", "approach"}:
            runs = {k: v["replay"] for k, v in data.items() if isinstance(v, dict) and "replay" in v}
            if name == "route":
                assert data["route"] == [5, 4, 10, 8]
                assert data["loop"]["after"]["edges"] == [14, 49, 53]
                assert data["bridge"]["saved_sha256"] == data["loop"]["loaded_sha256"]
            else:
                assert [p["cost"] for p in data["route"]["purchases"]] == [11, 9, 11]
                assert data["route"]["saved"]["support"][0] == 3
                assert data["route"]["saved_sha256"] == data["reload"]["loaded_sha256"]
        elif name == "tenders":
            runs = {k: v["replay"] for k, v in data.items() if isinstance(v, dict) and "replay" in v}
            assert [data[k]["quoted"] for k in ("invoice", "sponsor", "reload")] == [36, 12, 43]
            assert data["sponsor"]["after"]["votes"][0] == 3
            assert data["reload"]["loaded_sha256"] == data["sponsor"]["saved_sha256"]
        elif name == "counter":
            tape = path.with_name("pad.json").read_bytes()
            assert sha256(tape).hexdigest() == entry["pad_sha256"]
            runs = json.loads(tape)
            assert runs.keys() == data["tests"].keys()
            for folder, run in runs.items():
                assert run["journal_records"] == data["tests"][folder]["journal_records"]
            lots, singles = (data["comparison"][k] for k in ("lots", "singles"))
            assert lots["sold"] == singles["sold"] == [23, 16, 11]
            assert lots["controls"] < singles["controls"]
            assert all(str(run["controls"]) in chapters["The Exchange"][1]["caption"]
                       for run in (lots, singles))
            assert runs["surplus-resume"]["captures"]["ledger"]["cash"] == 439
            assert runs["purchase"]["captures"]["refusal-1"]["cash"] == 4
        elif name == "restart":
            cases = data["cases"]
            runs = {k: v["replay"] for k, v in cases.items()}
            assert cases["guided-same"]["flags"] == cases["resume"]["flags"]
            assert cases["guided-reroll"]["seed_after"] != cases["guided-reroll"]["seed_before"]
            assert not cases["stopped"]["flags_after"][0]
        else:
            runs = {run["name"]: run for run in data["boots"]}
        if name == "recovery":
            votes = runs["0BB0"]["captures"]
            assert [votes[k]["support"] for k in ("terms", "opposed", "favour-spent")] == [1, 1, 3]
            raid = runs["8FFF"]["captures"]
            assert raid["repaired"]["expenses"] - raid["closed"]["expenses"] == 7
            assert raid["no-support"]["support"] == 0 and raid["collecting"]["support"] == 1
        if name == "streets" and "privilege" in runs:
            required[name].update({"earned-street", "earned-plan", "benefits", "withdrawn-plan"})
        if name == "capital":
            trail = chapters["The Salt Line"]
            assert [p["secret"] for p in trail] == [False] * 8 + [True] * 2
            sequence = [s["name"] for p in trail if p["secret"] for s in p["shots"]]
            assert sequence == ["awakening", "ascent", "summit", "trial-1", "trial-2", "trial-3", "ending", "score"]
        used = set()
        for folder, run in runs.items():
            for key, meta in run["captures"].items():
                image = (path.parent / folder / (key + ".png")).relative_to(BUILD).as_posix()
                item = report["sources"].get(image)
                if not item:
                    continue
                assert item["sha256"] == meta["sha256"]
                verified.add((meta["seed"], key, meta["frame"], meta["turn"], item["image"]))
                used.add(f"{folder}/{key}" if name in {"counter", "recovery", "restart", "tenders", "route", "approach"} else key)
        assert required[name] <= used, (name, required[name] - used)
        counts[name] = len(used)
    assert shots == verified
    return counts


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

    # The first two comparisons lead from the 3× headframe to the return
    # skyline. Exercise both the desktop tab and the keyboard shortcut.
    if any(group["name"] == "A+B" for group in sections):
        page.get_by_role("button", name="A+B", exact=True).click()
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=OUT / "album-headframe.png")
        press("ArrowRight")
        for label in ("1× start", "3×", "Row 63", "1× back"):
            assert page.locator('.choices [aria-pressed="true"]').inner_text() == label
            if label == "1× back":
                page.screenshot(path=OUT / "album-skyline.png")
            press("v")
        assert page.locator('.choices [aria-pressed="true"]').inner_text() == "1× start"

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

    # The finder searches exactly what the reader can see, including the
    # clerk's text and a named view within a comparison. Typing never pages.
    groups = {s["name"]: s["plates"] for s in sections}
    dialog = page.get_by_role("dialog", name="Find a plate")
    query = page.get_by_role("searchbox")
    matches = page.locator("#results button")
    page.locator("select").focus()
    press("/")
    assert dialog.is_visible() and query.evaluate("q => q === document.activeElement")
    assert matches.count() == len(sections)
    query.press_sequentially("vf/77 impossible")
    assert matches.count() == 0 and header.inner_text() == first["title"]
    assert not page.locator("#viewer").is_visible()
    if "The Salt Line" in groups:
        query.fill("Inez answers from below")
        assert matches.count() == 0
    if "Field notes" in groups:
        query.fill("Keep your resolve")
        assert matches.count() == 0
        query.fill("Plot a railway")
        assert matches.count() == 1
        press("ArrowDown")
        assert matches.first.evaluate("b => b === document.activeElement")
        press("ArrowUp")
        assert query.evaluate("q => q === document.activeElement")
        press("Enter")
        assert header.inner_text() == "Plot a railway"
        assert page.locator("#section").inner_text().lower() == "field notes"
        note = groups["Field notes"][23]
        if "prompt" in note:
            assert page.locator("#prompt span").inner_text() == note["prompt"]
            assert page.locator("#caption").inner_text() == note["caption"]
        press("/")
        query.fill("rail")
        page.screenshot(path=OUT / "album-search.png")
    page.locator("#dismiss").click()
    assert not dialog.is_visible()
    # Find a particular view directly by keyboard, including the mixed-seed
    # chapter. A reader must be able to tell which comparison is on screen.
    for chapter, title, words, label in (
            ("The Exchange", "Three lots, fifty measures", "fifty measures ichor", "Ichor"),
            ("Recovery & restart", "A vote for the Glassworks", "0BB0 rival", "Rival"),
            ("Recovery & restart", "Starting over", "starting over tips off", "Tips off")):
        if not any(p["title"] == title for p in groups.get(chapter, [])):
            continue
        press("/")
        query.fill(words)
        assert matches.count() == 1
        press("Enter")
        assert header.inner_text() == title
        assert page.locator("#section").inner_text().lower() == chapter.lower()
        assert page.locator('.choices [aria-pressed="true"]').inner_text() == label
        assert screen.get_attribute("alt") == f"{title} · {label} game screenshot"
    if "Enterprises" in groups:
        press("/")
        query.fill("Linden Baths")
        press("Enter")
        assert header.inner_text() == "Linden Baths"
        assert not page.locator("#prompt").is_visible()
        if any(p["title"] == "Next train loads" for p in groups["Enterprises"]):
            press("/")
            query.fill("next train loads")
            press("Enter")
            assert header.inner_text() == "Next train loads"
            assert page.locator('.choices [aria-pressed="true"]').inner_text() == "Timetable"
    if any(p["title"] == "The first branch" for p in groups.get("Railways", [])):
        page.locator("#find").click()
        query.fill("branch hospice petition")
        assert matches.count() == 1
        matches.first.click()
        assert header.inner_text() == "The first branch"
        assert page.locator('.choices [aria-pressed="true"]').inner_text() == "Petition"
        press("v")
        assert page.locator('.choices [aria-pressed="true"]').inner_text() == "Built"
    if "Survey to empire" in groups:
        page.get_by_role("button", name="Survey to empire", exact=True).click()
        assert header.inner_text() == groups["Survey to empire"][0]["title"]
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=OUT / "album-reach.png")
        if "Seed CAFE" in groups and any(p["title"] == "The banks at F7" for p in groups["Survey to empire"]):
            press("/")
            query.fill("banks F7 CAFE")
            press("Enter")
            assert header.inner_text() == "The banks at F7"
            assert "CAFE" in page.locator("#facts").inner_text()
            assert page.locator("article .download").get_attribute("download") == "Undertaking-CAFE-town.png"
            press("v")
            assert "CAFE" not in page.locator("#facts").inner_text()
    press("/")
    query.fill(first["seed"])
    assert matches.count() > 0
    press("Escape")
    assert not dialog.is_visible()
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
        assert page.locator("nav").bounding_box()["height"] <= 52
        assert strip.count() == len(secret)
        verify_choices(secret)
        assert [p["title"] for p in secret] == strip.evaluate_all("buttons => buttons.map(b => b.title)")
        strip.last.click()
        assert header.inner_text() == secret[-1]["title"]
        if "The Salt Line" in groups:
            press("/")
            query.fill("Inez answers from below")
            # A second match may quote this line in its epilogue. The title
            # match comes first and each photograph appears only once.
            assert matches.filter(has_text="Inez answers from below").count() == 1
            press("Enter")
            assert header.inner_text() == "Inez answers from below"
        if "Field notes" in groups:
            press("/")
            query.fill("Keep your resolve")
            assert matches.count() == 1
            press("Enter")
            assert header.inner_text() == "Keep your resolve"
        lock.click()
        assert matches.count() == 0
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
        assert page.locator("nav").bounding_box()["height"] <= 52, w
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), w
        assert size["x"] >= 0 and size["x"] + size["width"] <= w, (w, size)
        assert size["width"] % 160 == 0 and size["height"] == size["width"] * 144 / 160
        assert screen.evaluate("img => getComputedStyle(img).imageRendering") == "pixelated"
        sizes[w] = int(size["width"] // 160)
        if w in (320, 390, 640):
            page.locator("#find").click()
            assert dialog.is_visible()
            assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight")
            assert page.locator("#results").evaluate("el => el.scrollWidth <= el.clientWidth")
            query.fill("Keep your resolve")
            assert matches.count() == 0
            query.fill("Salt")
            if "Field notes" in groups:
                assert matches.count() > 0
                if w == 390:
                    page.screenshot(path=OUT / "album-search-mobile.png")
            page.locator("#dismiss").click()
    page.select_option("select", "0")
    strip.nth(1).click()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=OUT / "album-mobile.png", full_page=True)
    with Image.open(OUT / "album-mobile.png") as picture:
        assert picture.width == 390 and picture.height >= 844
    # Returning from a phone-width window must uncover both the active
    # collection tab and its selected frame in the horizontal strips.
    topic = max(i for i, s in enumerate(sections) if not s["name"].startswith("Seed "))
    page.select_option("select", str(topic))
    strip.last.click()
    page.set_viewport_size({"width": 1050, "height": 780})
    page.evaluate("new Promise(resolve => requestAnimationFrame(() => resolve()))")
    for row, selected in [("#chapters", "[aria-pressed=true]"), ("#strip", "[aria-current]")]:
        bounds = page.locator(row).bounding_box()
        active = page.locator(row + " " + selected).bounding_box()
        assert bounds["x"] <= active["x"] + 1
        assert active["x"] + active["width"] <= bounds["x"] + bounds["width"] + 1
    assert not errors, errors
    assert not requests, requests
    return dict(unspoiled_choices_checked=checked, hidden_plates=len(secret),
                revealed_choices_checked=sum(len(p["shots"]) for p in secret), scales=sizes,
                external_requests=len(requests), download_matches=True, pixel_match=True,
                search_checked=True)


def main():
    assert __debug__, "Run without -O so the checks are active"
    html = (BUILD / "Playtest-Album.html").read_text(encoding="utf-8")
    report = json.loads((OUT / "album.json").read_text())
    images, sections, afterwords = check_inputs(html, report)
    replays = check_replays(images, sections, afterwords)
    reach = check_reach(report, sections)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=which("chromium"), headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 850}, offline=True)
        result = exercise(context.new_page(), html, images, sections, afterwords)
        result.update(passed=True, replays=replays, reach=reach, chromium=browser.version, html_sha256=report["html_sha256"],
                      captures=report["captures"], unique_pngs=len(images))
        browser.close()
    (OUT / "album-qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS", result)


if __name__ == "__main__":
    main()
