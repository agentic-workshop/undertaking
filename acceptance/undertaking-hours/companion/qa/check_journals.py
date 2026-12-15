"""Check journal navigation, layout, and archived visits."""

import argparse
import hashlib
import json

from companion_browser import SENTINELS, browser_session, compare, download


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    with browser_session(args.tag, clock=True) as session:
        u, w, path = session.root, session.output, session.path
        p, errors, network = session.page, session.errors, session.network
        grab, at = session.grab, session.at
        assert p.locator(".entry").count() == 100
        grab("launch")
        assert p.locator("#lcd").evaluate(
            "img => img.naturalWidth === 160 && img.naturalHeight === 144"
        )
        assert "giant" in p.locator(".lead").inner_text()
        assert p.locator("#lcd").evaluate("n=>n.offsetWidth") == 480
        assert p.evaluate(
            "Object.values(routes).map(r=>routes[r.parent||'deed'].state).map(s=>s.shift*4+s.quarter).every((x,i,a)=>i===0||x>=a[i-1])"
        )
        p.keyboard.press("ArrowLeft")
        assert p.locator("#cap").inner_text() == "Cold workings"
        p.keyboard.press("ArrowRight")
        assert p.locator("#cap").inner_text() == "Cavern watch"
        p.locator("button[data-mode=choice]").click()
        assert p.locator(".entry").count() == 11
        grab("compare")
        p.locator("button[data-mode=feature]").click()
        assert p.locator(".entry").count() == 69
        grab("features")
        p.locator("#find").fill("ono 183")
        assert p.locator(".entry").count() == 1
        p.locator("#find").press("Enter")
        assert "ONO-183" in p.locator(".kicker").inner_text()
        p.locator("#back").click()
        assert "ONO-212" in p.locator(".kicker").inner_text()
        p.locator("button[data-mode=journey]").click()
        p.locator("#group").select_option("Mines")
        assert 1 < p.locator(".entry").count() < 100
        p.locator("#group").select_option("")
        for width, height in (
            (1366, 768),
            (1200, 812),
            (1040, 910),
            (980, 820),
            (830, 900),
            (768, 1024),
            (750, 900),
            (390, 844),
            (320, 568),
        ):
            at(width, height)
            if width in (1200, 390, 320, 768):
                grab("screen" + str(width))
        at(390, 844)
        p.locator(".mobileIndex").click()
        p.locator(".closeIndex").click()
        assert p.locator("#reading").is_visible()
        assert p.locator("#lcd").evaluate("n=>n.offsetWidth") == 320
        p.locator(".mobileIndex").click()
        p.locator("#find").fill("Stag")
        grab("index")
        p.locator(".entry").first.click()
        p.locator("[data-mode=choice]").click()
        grab("choice-mobile")
        p.locator("[data-mode=feature]").click()
        grab("features-mobile")
        at(1440, 930)
        p.locator(".about").click()
        grab("guide")
        p.locator("#guide form button").click()
        p.locator("[data-mode=journey]").click()
        p.locator("#find").fill("The fourth wave")
        p.locator(".entry").first.click()
        assert p.locator("[data-play]").first.get_attribute("data-play") == "depths"
        with p.expect_download() as d:
            p.locator("button[data-save]").first.click()
        assert (
            d.value.path().read_bytes() == (u / "records/depths/book.sav").read_bytes()
        )
        print(
            "key navigation, filters, matching journal and layouts passed",
            errors,
            network,
            flush=True,
        )
        p.locator("[data-play]").first.click()
        child = p.locator("#session iframe").element_handle().content_frame()
        child.wait_for_function("!!window.draw")
        assert child.evaluate("storageTouches") == []
        p.locator("#session form button").click()
        p.wait_for_function('document.querySelector("#game iframe")===null')
        assert not errors and not network, (errors, network)
        if args.all:
            issues = []
            for width in (320, 390, 768, 960, 1221, 1440):
                p.set_viewport_size({"width": width, "height": 920})
                bad = p.evaluate("""()=>{const errors=[];const root=document.getElementById("reading");
    for(const variant of ["journey","feature","choice"]){
     mode=variant;
     for(const key of Object.keys(model[variant])){
       id=key;
       if(variant==="journey")routePage();else if(variant==="choice")choicePage();else featurePage();
       if(root.scrollWidth>root.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)errors.push([variant,key,root.scrollWidth-root.clientWidth]);
       for(const link of document.querySelectorAll("#page [data-go]")){const [m,k]=link.dataset.go.split("/");if(!Object.hasOwn(model[m],k))errors.push([variant,key,"bad target"])}
     }}
     return errors}""")
                print("width", width, len(bad), "issues", bad[:4], flush=True)
                issues.extend((width, a) for a in bad)
            assert not issues, issues[:3]
            p.goto(path.as_uri())
            p.reload()
            routeData = p.evaluate("routes")
            verified = {}
            for key, x in routeData.items():
                parent = x["parent"] or "deed"
                if parent in verified:
                    continue
                p.evaluate('(key)=>open("journey",key)', key)
                btn = p.locator(".play").first
                assert btn.get_attribute("data-play") == parent
                btn.click()
                iframe = p.locator("#game iframe")
                assert (
                    iframe.get_attribute("sandbox") == "allow-scripts allow-downloads"
                )
                frame = iframe.element_handle().content_frame()
                frame.wait_for_function("!!window.draw")
                trace = json.loads((u / "records" / key / "trace.json").read_text())
                if key == "deed":
                    key = "commission"
                    trace = json.loads((u / "records" / key / "trace.json").read_text())
                expected = {
                    k: v
                    for k, v in trace["captures"].items()
                    if k in ("ticket", "restored")
                }
                if len(expected) != 2:
                    print("missing start", key, list(trace["captures"])[:3], flush=True)
                    raise AssertionError
                end = max(t["frame"] for t in expected.values())
                tape = dict(
                    trace,
                    captures=expected,
                    frames=end + 2,
                    pad=[b for b in trace["pad"] if b[0] < end],
                )
                screens = compare(frame, u / "records" / key, tape)
                frame.locator("#files").click()
                _filename, battery = download(p, frame.locator("#export"))
                assert battery == (u / "records" / parent / "book.sav").read_bytes()
                assert frame.evaluate("storageTouches") == []
                if parent == "depths":
                    grab("playing")
                p.locator("#session form button").click()
                p.wait_for_function('document.querySelector("#game iframe")===null')
                verified[parent] = {
                    "route": key,
                    "captures": screens,
                    "export_sha256": hashlib.sha256(battery).hexdigest(),
                }
                if len(verified) % 10 == 0:
                    print("saved visits checked", len(verified), flush=True)
            assert len(verified) == 66, len(verified)
            assert (
                p.evaluate("storageTouches") == []
                and p.evaluate("testStorageSnapshot()") == SENTINELS
            )
            assert not errors and not network, (errors, network)
            (w / "verification.json").write_text(
                json.dumps(
                    {
                        "journal_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "visits": verified,
                        "errors": errors,
                        "network": network,
                    }
                )
            )
            print(
                "66 parent books copied, resumed, compared and exported in isolation",
                flush=True,
            )


if __name__ == "__main__":
    main()
