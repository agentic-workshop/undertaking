"""Verify the saved-shift selector and its embedded, unmodified cartridge offline."""
from argparse import ArgumentParser
from base64 import b64encode, b64decode
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import json
import re
import shutil

from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
TRIALS=HERE.parents[1]
PRIOR=TRIALS.parent/"undertaking-pit-books/release/visit/check.py"
spec=spec_from_file_location("visit_checks",PRIOR)
checks=module_from_spec(spec)
spec.loader.exec_module(checks)


def pad(page,key,touch=False):
    checks.press(page,key,touch)
    page.evaluate("() => new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")


def choose(page,pair,side,run,folder,touch=False):
    canvas=page.locator("canvas")
    key=pair["id"]+("-control" if side else "")
    label=pair["labels"][side]
    ready=run["captures"]["restored"]
    desc=canvas.get_attribute("aria-label")
    assert desc.startswith(f"{pair['title']} {label} Shift {ready['turn']} House ${ready['cash']}"),desc
    assert all(line in desc for line in pair["story"])
    assert page.locator("#export").is_disabled()
    if not touch:
        canvas.screenshot(path=folder/(key+".png"))
    pad(page,"b",touch)
    steps=pair.get("other",pair["short"]) if side else pair["short"]
    assert all(line in canvas.get_attribute("aria-label") for line in steps)
    if not touch:
        canvas.screenshot(path=folder/(key+"-route.png"))
    pad(page,"a",touch)
    page.wait_for_function("!!window.draw")
    assert page.locator("#notice").text_content()==""


def export(page,pair,side,shift):
    page.locator("#files").click()
    label=pair["labels"][side]
    assert page.locator("#save-status").text_content()==f"{label} · Shift {shift}"
    assert page.locator("#import").is_hidden() and page.locator("#rollback").is_hidden()
    steps=pair.get("otherGuide",pair["guide"]) if side else pair["guide"]
    assert page.locator("#visit-route > li").all_text_contents()==steps
    assert page.locator("#visit-result").is_hidden()
    page.locator("#outcome summary").click()
    assert page.locator("#visit-result").inner_text()==pair["results"][side]
    page.locator("#outcome summary").click()
    with page.expect_download() as download:
        page.locator("#export").click()
    assert download.value.suggested_filename=="undertaking-trial.sav"
    data=download.value.path().read_bytes()
    page.evaluate("""() => {
      window.closedBook=false;
      document.querySelector('dialog').addEventListener('close',()=>window.closedBook=true,{once:true});
    }""")
    page.locator("#close").click()
    page.wait_for_function("window.closedBook && document.hasFocus()")
    return data


def desktop(browser,html,pairs,runs,args,proof):
    a=b64encode((TRIALS/"charter/trial.sav").read_bytes()).decode()
    b=b64encode((TRIALS/"journeys/exchange/source-v5.sav").read_bytes()).decode()
    storage={key+suffix:value for key,value in (("undertaking.journal.5",b),
             ("undertaking.trials.journal.6",a)) for suffix in ("",".previous")}
    state={"origins":[{"origin":checks.ORIGIN.rstrip("/"),"localStorage":
           [{"name":key,"value":val} for key,val in storage.items()]}]}
    with browser.new_context(offline=True,service_workers="block",storage_state=state,
                             viewport={"width":1280,"height":800}) as ctx:
        watcher=ctx.new_page()
        watcher.route(checks.ORIGIN,lambda r:r.fulfill(content_type="text/html",body="<html></html>"))
        watcher.goto(checks.ORIGIN)
        watcher.evaluate("() => { window.writes=[]; addEventListener('storage',e=>writes.push(e.key)) }")
        for index,pair in enumerate(pairs):
            for side in range(2):
                slug=pair["id"]+("-control" if side else "")
                run=runs[slug]
                page=checks.open_picker(ctx,html,proof)
                assert page.title()=="Undertaking · Saved shifts"
                if not index and not side:
                    pad(page,"left")
                    assert pairs[-1]["title"] in page.locator("canvas").get_attribute("aria-label")
                    pad(page,"right")
                    page.screenshot(path=args.out/"desktop.png")
                for _ in range(index):
                    pad(page,"right")
                if side:
                    pad(page,"down")
                choose(page,pair,side,run,args.out)
                turn=run["captures"]["restored"]["turn"]
                before=export(page,pair,side,turn)
                assert before==(TRIALS/run["path"]).read_bytes()
                matched=checks.compare_lcd(page,{"slug":slug},run,args.native,args.out)
                after=export(page,pair,side,4 if not turn else turn)
                assert checks.sha(after)==run["final_sha256"]
                assert watcher.evaluate("window.writes")==[]
                assert page.evaluate("Object.fromEntries(Object.entries(window.localStorage))")==storage
                proof["visits"][slug]=dict(shift=turn,initial=checks.sha(before),
                                          exported=checks.sha(after),lcd=matched)
                page.close()
                print("PASS keyboard",slug,len(matched),"LCDs",flush=True)


def touch(browser,pairs,runs,args,proof):
    with browser.new_context(has_touch=True,is_mobile=True,offline=True,service_workers="block",
                             viewport={"width":390,"height":844}) as ctx:
        ctx.add_init_script(checks.CLOCK)
        for pair in pairs:
            for side in range(2):
                slug=pair["id"]+("-control" if side else "")
                page=ctx.new_page()
                page.set_default_timeout(9000)
                checks.diagnostics(page,proof)
                page.goto(args.player.resolve().as_uri()+"#"+slug)
                page.wait_for_function("!document.querySelector('#notice').textContent")
                if slug=="sale":
                    pad(page,"down",True)
                    pad(page,"up",True)
                    page.screenshot(path=args.out/"phone.png")
                run=runs[slug]
                choose(page,pair,side,run,args.out,True)
                proof["visits"][slug]["touch"]=checks.touch_lcd(page,slug,run,"restored",args.native,0)[0]
                if slug=="sale":
                    page.locator("#files").tap()
                    page.locator("#another summary").tap()
                    page.locator("#swap-copy").tap()
                    page.wait_for_function("document.querySelector('canvas').ariaLabel?.startsWith('21 Ichor Classic ')")
                    assert page.url.endswith("#sale-control") and not page.evaluate("!!window.draw")
                    proof["change_side_from_book"]=True
                page.close()
        print("PASS offline file links, touch picker and",2*len(pairs),"cold resumes")


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--native",required=True,type=Path)
    parser.add_argument("--player",type=Path,default=HERE.parent/"Saved-shifts.html")
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--chromium",default=shutil.which("chromium"))
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    native=json.loads((args.native/"native.json").read_text())
    pairs=json.loads((HERE/"decisions.json").read_text())
    html=args.player.read_text()
    payloads=re.findall(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)",html)
    assert len(payloads)==1 and checks.sha(b64decode(payloads[0],validate=True))==native["rom"]
    proof=dict(rom=native["rom"],player=checks.sha(args.player.read_bytes()),
               page_errors=[],external_requests=[],console_errors=[],visits={})
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=args.chromium)
        proof["chromium"]=browser.version
        desktop(browser,html,pairs,native["visits"],args,proof)
        touch(browser,pairs,native["visits"],args,proof)
        browser.close()
    assert all(not proof[name] for name in ("page_errors","external_requests","console_errors")),proof
    proof["storage_unchanged"]=True
    (args.out/"browser.json").write_text(json.dumps(proof,indent=2)+"\n")


if __name__=="__main__":
    main()
