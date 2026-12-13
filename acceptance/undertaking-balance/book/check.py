"""Exercise the offline book, including every named deed and its saved game link."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from shutil import which
from PIL import Image
import json
from playwright.sync_api import sync_playwright
import pack


def verify(browser, out, kit=None):
    source = (kit or pack.HERE) / "Accounts.html"
    player = (kit or pack.PIT / 'release/visit') / 'Saved-shifts.html'
    reference = pack.document()
    if kit:
        reference = reference.replace('../../undertaking-pit-books/release/visit/Saved-shifts.html',
                                      'Saved-shifts.html')
    assert source.read_bytes() == reference.encode()
    ledger = pack.read(pack.PAD / "ledger.json")
    assert {p.stem for p in (pack.PAD / "lcd").glob("*.png")}==set(ledger['checkpoints'])
    for path in (pack.PAD / "lcd").glob("*.png"):
        with Image.open(path) as capture:
            rgb = capture.convert("RGB").tobytes()
        assert sha256(rgb).hexdigest() == ledger['checkpoints'][path.stem]['rgb_sha256'],path
    context = browser.new_context(offline=True,has_touch=True,viewport={"width":1536,"height":1024})
    errors, requests = [], []
    context.on("request",lambda r: requests.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    def watch(page):
        page.on("pageerror",lambda e: errors.append(str(e)))
    context.on("page", watch)
    page = context.new_page()
    page.goto(source.as_uri())
    def click(name):
        page.get_by_role("button", name=name, exact=True).click(timeout=3000)
    def fits(label):
        result = page.evaluate("""() => {
          const graph=document.querySelector('.chart');
          const r=graph?.getBoundingClientRect();
          const misses=graph?[...graph.querySelectorAll('text')].filter(t=>{
            const b=t.getBoundingClientRect();
            return b.left<r.left-0.2 || b.right>r.right+0.2 || b.top<r.top-0.2 || b.bottom>r.bottom+0.2;
          }).map(t=>t.textContent):[];
          return {overflow:document.documentElement.scrollWidth-innerWidth,
                  clip:misses, title:document.title,
                  left:document.querySelector('header a').getBoundingClientRect().right-innerWidth}
        }""")
        assert result["overflow"]<=0 and not result["clip"] and result["left"]<=0,(label,result)
        page.locator('#screen').evaluate('img=>img.decode()')
        assert page.locator('#screen').evaluate('img=>img.naturalWidth===160 && img.naturalHeight===144'), label
    def shot(name):
        if out:
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=out/(name+".png"),full_page=False)
    def body():
        return page.locator("#view").inner_text()

    assert "$3,344" in body() and "$191" in body() and "$1,436" in body()
    fits("desktop")
    shot("accounts")
    references = pack.investment()
    points=0
    for policy,route in [("Chapel visits","full"),("No Chapel","no-chapel")]:
        click(policy)
        cash = "$1,436" if policy=="Chapel visits" else "$849"
        assert cash in body()
        observed=page.get_by_role("slider").evaluate("""control=>{
            const text=id=>document.getElementById(id).textContent, rows=[];
            for (let i=0;i<=Number(control.max);++i) {
              control.value=i;
              control.dispatchEvent(new Event('input'));
              rows.push([text('when'),text('ward'),text('pits'),
                         ...[...document.querySelectorAll('#figures strong')].map(e=>e.textContent)]);
            }
            return rows;
        }""")
        samples=pack.city(route)['points']
        final=samples[-1]['shift']
        for row,point in zip(observed,samples,strict=True):
            assert row==[f"Shift {point['shift']} of {final}",f"${point['ward']:,}",f"${point['pits']:,}",
                         f"{point['deeds']} / 126",f"${point['cash']:,}",str(point['clock'] or "Asleep")],row
            points+=1
        page.get_by_role("slider").press("Home")
        assert "Shift 11 of" in body() and "$277" in body()
        page.get_by_role("slider").press("ArrowRight")
        assert "Shift 12 of" in body() and "$121" in body()
        page.get_by_role("slider").press("End")
        click("Play ledger")
        page.wait_for_function("document.querySelector('output').innerText.startsWith('Shift 15 ') || +document.querySelector('input').value>2")
        click("Pause ledger")
        page.get_by_role("slider").press("End")
        assert cash in body()
    click("Mine life")
    for name,frame in zip(["Start","One shift","Three more","In transit","Delivered",
                           "Last load","Dry","Three dry","Red Abbey"],pack.mines()["frames"],strict=True):
        click(name)
        text=page.locator(".band b").all_text_contents()
        assert list(map(int,text))==[frame["reserve"],frame["held"]]
        assert page.locator("#screen").get_attribute("src")==frame["src"]
    click("Ichor use")
    compare=pack.tonic()
    for active,who in enumerate(["Post vacant","With Miss Finch"]):
        click(who)
        for i,when in enumerate(["Before work","One shift","Three more"]):
            click(when)
            example=compare[active][i]
            assert page.locator("#screen").get_attribute("src")==example["src"]
            assert page.locator(".pair b").all_text_contents()==[str(c[i]["held"]) for c in compare]
            assert page.locator(".used").count()==compare[1][i]["made"]
            assert page.locator(".numbers strong").all_text_contents()==[
                str(example['salt']),str(example['made']),f"${example['cash']}"]
    shot("ichor")
    click("Next capture")
    assert "Shift 23" in body()
    click("Previous capture")
    assert "Shift 27" in body()
    click("Post vacant")
    assert "vacant" in body() and "$571" in body()
    click("With Miss Finch")
    click("Across deeds")
    fits("Across deeds")
    for i,(label,ore,last,net,lost,visits) in enumerate(pack.mines()["life"]):
        cells=page.locator("tbody tr").nth(i).locator("td").all_inner_texts()
        assert cells == [label,str(int(ore)),str(int(last)),f"${net:g}",str(lost)]
    click("Investments")
    checked=0
    for seed,values in references["Two developed pits"].items():
        page.locator("#seed").select_option(seed)
        for shift in values:
            click("Shift "+shift)
            rows=page.locator("tbody tr").evaluate_all("rs=>rs.map(r=>[...r.cells].map(c=>c.innerText))")
            for title,cash,orders,note,probe in rows:
                expected=references[title][seed][shift]
                assert [int(n.lstrip('$').replace(',','')) for n in (cash,orders,note)]==expected[:3]
                if seed=="all":
                    assert abs(float(probe.rstrip("%"))-100*expected[3]/65536)<=.05001
                else:
                    assert probe==("Passed" if expected[3] else "Blocked")
                checked+=1
    assert checked==264
    click("Trials")
    for title, text in [("Chapel","1,016"),("Exchange","$901"),("Mines","$92.5")]:
        click(title)
        assert text in body()
    sizes=[(1536,1024),(1440,900),(1280,720),(1024,768),(820,900),(768,1024),
           (568,320),(430,932),(390,844),(375,667),(360,800),(320,568)]
    for w,h in sizes:
        page.set_viewport_size({"width":w,"height":h})
        for name in ("City ledger","Mine life","Investments","Trials"):
            click(name)
            fits((w,name))
            if name=="City ledger":
                click("No Chapel")
                fits((w,"No Chapel"))
                click("Chapel visits")
                if w in (320,390): shot(f"phone-{w}")
            if name=="Mine life":
                click("One pit")
                click("Three more")
                if w==390:shot("mine-life")
                click("Ichor use")
                fits((w,"Ichor use"))
                if w in (320,390):shot(f"ichor-{w}")
            if name=="Trials":
                click("Exchange")
                fits((w,"Exchange"))
    click("City ledger")
    click("Next capture")
    first=page.locator("#caption").inner_text()
    click("Previous capture")
    assert first!=page.locator("#caption").inner_text()
    page.get_by_text("How this was measured",exact=True).click()
    assert page.locator("#method").is_visible()
    with page.expect_popup() as popup:
        page.get_by_role("link",name="Play a saved shift").click()
    target=popup.value
    target.wait_for_load_state("load")
    assert target.url==player.as_uri()
    assert target.locator("canvas").count()>=1
    target.wait_for_function("""() => document.querySelector('canvas').getAttribute('aria-label')?.includes('Nine Bells')""")
    assert target.locator("#notice").text_content()==""
    target.close()
    deep=context.new_page()
    deep.goto(source.as_uri()+"#ichor")
    assert deep.get_by_role("heading",name="Where did the Ichor go?").is_visible()
    assert "Shift 27" in deep.locator("#view").inner_text()
    deep.close()
    context.close()
    assert not errors and not requests,(errors,requests)
    return dict(sha256=sha256(source.read_bytes()).hexdigest(),chromium=browser.version,
                viewports=sizes,strategies_checked=checked,shifts_checked=9,ledger_points=points,
                paired_warehouse_states=6,verified_original_lcds=len(ledger['checkpoints']),
                offline_player_link="pass",errors=errors,external_requests=requests)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Optional temporary capture directory")
    parser.add_argument("--kit",type=Path,help="Check the unpacked offline playtest folder")
    args=parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True, executable_path=which("chromium"))
        result=verify(browser,args.out,args.kit.resolve() if args.kit else None)
        browser.close()
    print(json.dumps(result,indent=2))
