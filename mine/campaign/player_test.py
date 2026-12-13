#!/usr/bin/env python3
"""Qualify the packed cartridge in a fresh offline Chromium context.

After campaign-qualify, run python3 campaign/player_test.py from mine/.
Requires Playwright, Chromium and Pillow. All game input uses the player's
normal pad events. The harness controls only animation timestamps.
Pass --all-endings to match every complete sibling playthrough and verify
the native camera, maps, railway, frontier, city and tutorial replays.
"""
from argparse import ArgumentParser
from base64 import b64decode
from binascii import crc_hqx
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import which

from PIL import Image
from playwright.sync_api import sync_playwright


BUILD = Path(__file__).resolve().parents[1] / "build" / "campaign"
REFERENCE = BUILD / "playtest" / "sealed"
TO_FIVE = bytes(i >> 3 for i in range(256))

# Keep Playwright's own RAF callbacks intact. Give Binjgb exactly one
# 70,224-tick frame per step, at the same pad edges as the PyBoy run.
CLOCK = """
const realRAF = window.requestAnimationFrame;
window.requestAnimationFrame = cb => cb.name === 'frame' ? (window.draw = cb) : realRAF(cb);
let next = 0;
window.advance = count => {
    for(let i=0; i<count; i++) draw(next++ * (70224*1000/4194304 + 1e-8));
};
window.screenPNG = () => document.querySelector('canvas').toDataURL().split(',')[1];
window.replay = (run,until,capture) => {
    const lookup = {a:'KeyZ',b:'KeyX',select:'ShiftLeft',start:'Enter',left:'ArrowLeft',
                    right:'ArrowRight',up:'ArrowUp',down:'ArrowDown'};
    const keys = new Map(), eyes = new Map(), shots = {};
    for(const [at,key,hold=run.hold_frames] of run.pad) {
        for(const [frame,event] of [[at,'keydown'],[at+hold,'keyup']]){
            if(!keys.has(frame)) keys.set(frame,[]);
            keys.get(frame).push(new KeyboardEvent(event,{code:lookup[key]}));
        }
    }
    for(const [name,entry] of Object.entries(run.captures)){
        if(!eyes.has(entry.frame)) eyes.set(entry.frame,[]);
        eyes.get(entry.frame).push(name);
    }
    for(let n=0; n<=until; n++) {
        if(capture && eyes.has(n)) for(const name of eyes.get(n)) shots[name]=screenPNG();
        if(n===until) break;
        if(keys.has(n)) for(const event of keys.get(n)) window.dispatchEvent(event);
        advance(1);
    }
    return shots;
};
void 0;
"""


def sha(data):
    return sha256(data).hexdigest()


def lcd(data, bottom=False):
    image = Image.open(BytesIO(data)).convert("RGB")
    assert image.size == (160, 144)
    if bottom:
        image = image.crop((0, 112, 160, 144))
    return image.tobytes().translate(TO_FIVE)


def screen(tab):
    return b64decode(tab.evaluate("screenPNG()"))


def open_tab(context, html, result, storage=True):
    page = context.new_page()
    page.set_default_timeout(12000)
    if storage:
        # A synthetic, empty origin gives each fresh tab the browser's real
        # localStorage. It is fulfilled in memory. There is no HTTP server.
        page.route("https://offline.invalid/", lambda r: r.fulfill(content_type="text/html", body="<html></html>"))
        page.goto("https://offline.invalid/")
    page.on("pageerror", lambda exc: result["page_errors"].append(str(exc)))
    page.on("request", lambda req: result["external_requests"].append(req.url[:80]))
    page.evaluate(CLOCK)
    page.set_content(html)
    page.wait_for_function("!!window.draw")
    assert page.locator("#notice").text_content() == ""
    assert page.locator("meta[name=rom-sha256]").get_attribute("content") == result["rom_sha256"]
    return page


def run_pad(page, run, reference=REFERENCE):
    # LCD latches can straddle a capture boundary. Record adjacent-frame
    # matches separately. Do not insert waits or change any pad input.
    eyes = dict(run["captures"])
    for name, entry in run["captures"].items():
        for delta in (-1,1):
            eyes[f"{name}@{delta}"] = {"frame":entry["frame"]+delta}
    frames = page.evaluate("run => replay(run,run.frames+1,true)", dict(run,captures=eyes))
    assert eyes.keys()==frames.keys()
    assert {"title","overview","region","town","awakening","ending","score"} <= frames.keys()
    exact, shifted, moving = {},{},{}
    for name, entry in run["captures"].items():
        actual = lcd(b64decode(frames[name]))
        picture = (reference / (name + ".png")).read_bytes()
        assert sha(picture) == entry["sha256"]
        expected = lcd(picture)
        if actual==expected:
            exact[name]=sha(actual)
            continue
        delta = next((d for d in (-1,1) if lcd(b64decode(frames[f"{name}@{d}"]))==expected),None)
        if delta is not None:
            shifted[name]=dict(frame_offset=delta,rgb555_sha256=sha(expected))
            continue
        # The direct mine view runs its own sun, sky and worker phases.
        # Every order, amount, HUD pixel and all other scenes must match.
        assert name in ("fitting","overview"), (reference.name,name,entry["frame"],sha(actual),sha(expected))
        changed = {i//3 for i,(a,b) in enumerate(zip(actual,expected)) if a!=b}
        light,actors=0,0
        for n in changed:
            x,y = n%160,n//160
            assert y<40 or (name=="overview" and 24<=x<136 and y<80), (name,x,y)
            if y<40 and max(abs(actual[j]-expected[j]) for j in range(n*3,n*3+3))<=1:
                light+=1
            else:
                actors+=1
        # Bound moving worker, sun and winding-wheel pixels to four tiles.
        assert actors<=4*8*8, (reference.name,name,actors)
        moving[name]=dict(sky_one_level=light,moving_pixels=actors,
                          binjgb_sha256=sha(actual),pyboy_sha256=sha(expected))
    print("PASS",reference.name,len(run["pad"]),"inputs,",len(exact),"same-frame LCD matches,",
          len(shifted),"adjacent-frame,",len(moving),"mine animation offsets")
    return dict(frames=run["frames"],pad_events=len(run["pad"]),rgb555_sha256=exact,
                adjacent_frame=shifted,mine_animation=moving)


def advance(page, frames):
    page.evaluate("n => advance(n)", frames)


def key(page, key, frames=40):
    page.keyboard.press(key)
    advance(page, frames)


def tap(page, name, frames=40):
    page.get_by_role("button", name=name, exact=True).tap()
    advance(page, frames)


def sizes(page):
    checks = {}
    for w,h in [(1440,900), (1280,720), (390,844), (320,568), (520,640), (844,390), (568,320)]:
        page.set_viewport_size({"width":w, "height":h})
        page.wait_for_timeout(80)
        for native in [False,True]:
            if native:
                page.locator("#scale").click()
            fit = page.evaluate("""() => {
                const rect = e=>e.getBoundingClientRect();
                const buttons = [...document.querySelectorAll('main button:not([hidden]),canvas')].map(rect);
                const lcd = rect(document.querySelector('canvas'));
                const clipped = buttons.some(b=>b.left<0||b.top<0||b.right>innerWidth||b.bottom>innerHeight);
                const overlaps = buttons.some((a,i)=>buttons.slice(0,i).some(b=>
                    a.right>b.left&&b.right>a.left&&a.bottom>b.top&&b.bottom>a.top));
                return [document.documentElement.scrollWidth,document.documentElement.scrollHeight,
                        lcd.width/160,lcd.height/144,clipped,overlaps];
            }""")
            assert fit[:2] == [w,h] and fit[2]==fit[3] and fit[2]>=1 and int(fit[2])==fit[2], fit
            assert fit[4:]==[False,False], (w,h,native,fit)
            if native:
                assert fit[2]==1
                page.locator("#scale").click()
            else:
                checks[f"{w}x{h}"] = fit[2]
    page.set_viewport_size({"width":390, "height":844})
    return checks


def journal_crc(slot):
    h=slot[-16:]
    n=int.from_bytes(h[10:12],"little")
    crc=crc_hqx(slot[:n],0xffff)
    return crc_hqx(h[7:13],crc ^ h[3] ^ (h[2] if h[2]>=5 else 0))


def validate_slot(data, number, shift, version=None):
    assert len(data)==8192 and number in (0,1)
    slot = data[4096*number:4096*(number+1)]
    h = slot[-16:]
    size = int.from_bytes(h[10:12],"little")
    assert h[:2] == b"UT" and h[2] in (4,5) and h[3]^h[4]==255 and h[9]==0x7c and 0<h[12]<8
    assert version is None or h[2]==version
    assert int.from_bytes(h[7:9],"little")==shift and 0<size<=4080
    assert journal_crc(slot)==int.from_bytes(h[5:7],"little")


def upload(page, data):
    page.locator("#upload").set_input_files({"name":"undertaking.sav", "mimeType":"application/octet-stream", "buffer":data})
    page.wait_for_function("document.querySelector('#transfer').textContent.length>0")


def save_bytes(page):
    return b64decode(page.evaluate("localStorage.getItem(storageKey)"))


def export(page):
    with page.expect_download() as event:
        page.locator("#export").click()
    assert event.value.suggested_filename == "undertaking.sav"
    return event.value.path().read_bytes()


def resume(page):
    advance(page, 200)
    tap(page, "A", 96)
    key(page, "z", 180)
    town = (REFERENCE / "town.png").read_bytes()
    assert lcd(town, True)==lcd(screen(page), True)


def persistence(context, html, result, run):
    town=run["captures"]["town"]
    shift=town["turn"]
    tab=open_tab(context,html,result)
    tab.evaluate("o => replay(o.run,o.end,false)", {"run":run,"end":town["frame"]})
    assert lcd(screen(tab)) == lcd((REFERENCE / "town.png").read_bytes())
    key(tab,"Enter")
    tap(tab,"A",230)
    assert tab.locator("#files.present").count()
    assert tab.evaluate("localStorage.length") == 1
    first=save_bytes(tab)
    assert len(first)==8192
    validate_slot(first,0,shift,5)
    tab.close()

    tab=open_tab(context,html,result)
    resume(tab)
    # Start another manual save through the House desk, close during
    # the write, cold-load the previous good town, and finish a new save.
    def save_next(page):
        tap(page,"Select")
        for _ in range(3):
            key(page,"ArrowUp",15)
        key(page,"z")
        key(page,"z")
        key(page,"Enter")
        key(page,"z",12)
        assert first==save_bytes(page), "An unfinished save displaced the previous record."

    save_next(tab)
    tab.close()
    tab=open_tab(context,html,result)
    resume(tab)
    save_next(tab)
    advance(tab,220)
    second=save_bytes(tab)
    assert first[:4096]==second[:4096] and first!=second
    validate_slot(second,1,shift+1,5)

    tab.locator("#files").tap()
    assert export(tab)==second
    # Reject corrupt saves, then require explicit confirmation of a good import.
    wrong_version=bytearray(first)
    wrong_version[4082]=4
    for bad in [b"bad",bytes(8192),bytes(wrong_version)]:
        upload(tab,bad)
        assert tab.locator("#confirm").is_hidden() and second==save_bytes(tab)
    upload(tab,first)
    tab.locator("#cancel").tap()
    assert second==save_bytes(tab)
    # The header and CRC are valid but this turn differs from the body.
    # The cartridge rejects the payload. The browser journal must survive.
    mismatch = bytearray(first)
    header = memoryview(mismatch)[4080:4096]
    header[7:9] = (200).to_bytes(2, "little")
    header[5:7] = journal_crc(mismatch[:4096]).to_bytes(2, "little")
    validate_slot(mismatch, 0, 200, 5)
    upload(tab, bytes(mismatch))
    tab.locator("#replace").tap()
    advance(tab, 240)
    assert save_bytes(tab) == second
    tab.locator("#files").tap()
    tab.locator("#rollback").tap()
    tab.locator("#replace").tap()
    tab.locator("#files").tap()
    assert export(tab) == second
    upload(tab,first)
    tab.locator("#replace").tap()
    assert not tab.locator("dialog").is_visible() and second==save_bytes(tab)
    resume(tab)
    assert second==save_bytes(tab)
    key(tab,"Enter")
    tap(tab,"A",230)
    third = save_bytes(tab)
    validate_slot(third,1,shift,5)
    assert third not in (first,second)
    tab.close()
    tab=open_tab(context,html,result)
    tab.locator("#files").click()
    tab.locator("#rollback").click()
    tab.locator("#replace").click()
    tab.locator("#files").click()
    assert export(tab)==second and save_bytes(tab)==third
    tab.close()

    # No localStorage (sandboxed or private tab). Import a file whose
    # newest record got damaged and recover the original older shift.
    damaged = bytearray(second)
    damaged[4096+37]^=1
    tab=open_tab(context,html,result,False)
    tab.locator("#files").click()
    upload(tab,bytes(damaged))
    tab.locator("#replace").click()
    resume(tab)
    tab.locator("#files").click()
    assert "unavailable" in tab.locator("#storage").text_content()
    assert export(tab)==bytes(damaged)
    tab.close()
    return {"bytes":len(first),"version":5,"turns":[shift,shift+1],"crc_valid_slots":2,
            "restored_after_interruption":shift,"recovered_after_corruption":shift,
            "saved_sha256":sha(second),"imported_sha256":sha(first),
            "committed_sha256":sha(third),"rollback_sha256":sha(second)}


def previous_deed(context, html, result):
    """Move the Codex release's real signed loans into the Reach and compare all RAM."""
    folder = REFERENCE.parent / "lending"
    report = json.loads((folder / "lending.json").read_text())
    assert report["rom_sha256"] == result["rom_sha256"]
    source, expected = [(folder / route / "journal.sav").read_bytes() for route in ("codex","upgraded")]
    assert sha(source)==report["codex"]["battery_sha256"]==report["upgraded"]["loaded_sha256"]
    assert sha(expected)==report["upgraded"]["battery_sha256"]
    first,second = (report[k]["saved"]["turn"] for k in ("codex","upgraded"))
    validate_slot(source,0,first,4)
    validate_slot(expected,1,second,5)
    assert expected[:4096]==source[:4096]
    tab = open_tab(context,html,result)
    assert tab.evaluate("localStorage.length")==0
    tab.locator("#files").click()
    upload(tab,source)
    tab.locator("#replace").click()
    assert tab.evaluate("localStorage.length")==0, "Opening a copy must not commit it"
    trace=report["upgraded"]["replay"]
    tab.evaluate("run => replay(run,run.frames,false)", trace)
    tab.locator("#files").click()
    actual=export(tab)
    assert actual==save_bytes(tab)==expected, (sha(actual),sha(expected))
    assert tab.evaluate("localStorage.getItem('undertaking.journal.4')===null")
    tab.close()
    return dict(versions=[4,5], shifts=[first,second], bytes=len(actual),
                source_sha256=sha(source), cartridge_match_sha256=sha(actual))


def standard_pad(page):
    page.evaluate("""() => {
        const pad = window.pad = {buttons:Array.from({length:16},()=>({pressed:false})),axes:[0,0],
                                  connected:true, mapping:'standard'};
        Object.defineProperty(navigator,'getGamepads',{value:()=>[pad]});
    }""")


def chord_controls(page):
    page.bring_to_front()
    page.set_viewport_size({"width":390,"height":844})
    standard_pad(page)
    cdp = page.context.new_cdp_session(page)

    def contacts():
        # A resize can move the controls between two separate box reads.
        # Sample the same painted layout for both fingers. The game's
        # synthetic frame clock stays still while the browser lays out.
        return page.evaluate("""async () => {
            await new Promise(resolve => requestAnimationFrame(resolve));
            return ['A','B'].map((key, i) => {
                const button = document.querySelector(`button[data-key="${key}"]`);
                const box = button.getBoundingClientRect();
                const x = box.x + box.width / 2, y = box.y + box.height / 2;
                if (!button.contains(document.elementFromPoint(x, y)))
                    throw Error(`Touch centre misses ${key} at ${x},${y}`);
                return {id:i+1, x, y};
            });
        }""")

    def chord(device, down):
        if device == "keyboard":
            send = page.keyboard.down if down else page.keyboard.up
            send("z")
            send("x")
        elif device == "touch":
            # Dispatch both touch contacts before the next emulated frame.
            cdp.send("Input.dispatchTouchEvent", {"type":"touchStart" if down else "touchEnd",
                                                  "touchPoints":contacts() if down else []})
        else:
            page.evaluate("p => pad.buttons[0].pressed = pad.buttons[1].pressed = p", down)

    return cdp,chord


def mine_zoom(page, run, camera):
    # Compare the actual LCD against independently recorded PyBoy frames.
    # Rows 88..127 include the enlarged lift, pit buildings and cursor,
    # clear of the animated sky, workers and ticking counters.
    normal = (REFERENCE / "overview.png").read_bytes()
    detail = (REFERENCE.parent / "camera" / "3x" / "headframe.png").read_bytes()
    assert sha(normal) == run["captures"]["overview"]["sha256"]
    assert sha(detail) == camera["routes"]["3x"]["captures"]["headframe"]["sha256"]

    def field(data):
        return lcd(data)[88*160*3:128*160*3]

    expected = {"1x": field(normal), "3x": field(detail)}
    assert expected["1x"] != expected["3x"]
    cdp,chord = chord_controls(page)
    page.evaluate("run => replay(run,run.captures.overview.frame,false)", run)
    assert field(screen(page)) == expected["1x"]
    checks = {}
    for device in ("keyboard","touch","gamepad"):
        checks[device] = {}
        for zoom in ("3x","1x"):
            chord(device, True)
            advance(page, 4)
            assert page.locator("[data-key=A].on, [data-key=B].on").count() == 2, device
            chord(device, False)
            advance(page, 36)
            assert not page.locator("[data-key].on").count(), device
            actual = field(screen(page))
            assert actual == expected[zoom], (device,zoom,sha(actual),sha(expected[zoom]))
            checks[device][zoom] = sha(actual)
    cdp.detach()
    return {"rows":[88,127], "rgb555_sha256":checks}


def map_zoom(context, html, result):
    """Follow the native trace up to the map, then use the three live controls."""
    root = REFERENCE.parent / "maps"
    maps = json.loads((root / "maps.json").read_text())
    assert maps["rom_sha256"] == result["rom_sha256"]
    run = maps["zoom"]
    assert run["hold_frames"] == 4
    checks = {}
    for area in ("world","town"):
        labels = [f"{area}-{mode}" for mode in ("detail","overview","return")]
        frames = [run["captures"][label]["frame"] for label in labels]
        expected = []
        for label in labels:
            image = (root / "zoom" / (label+".png")).read_bytes()
            assert sha(image) == run["captures"][label]["sha256"]
            expected.append(lcd(image))
        assert expected[0] != expected[1] != expected[2]
        events = [(n,k) for n,k in run["pad"] if frames[0] <= n < frames[2]]
        assert events == [(n,k) for n in frames[:2] for k in ("a","b")]
        checks[area] = {}
        for device in ("keyboard","touch","gamepad"):
            tab = open_tab(context,html,result,False)
            cdp,chord = chord_controls(tab)
            tab.evaluate("a=>replay(a.run,a.stop,false)",dict(run=run,stop=frames[0]))
            assert lcd(screen(tab)) == expected[0], (area,device,"before")
            matches = {}
            for i in (1,2):
                chord(device,True)
                advance(tab,4)
                assert tab.locator("[data-key=A].on, [data-key=B].on").count() == 2
                chord(device,False)
                advance(tab,frames[i]-frames[i-1]-4)
                assert not tab.locator("[data-key].on").count()
                actual = lcd(screen(tab))
                assert actual == expected[i], (area,device,labels[i],sha(actual),sha(expected[i]))
                matches[labels[i]] = sha(actual)
            checks[area][device] = matches
            cdp.detach()
            tab.close()
    # Repeat the exact long contacts from the native pad. A held D-pad
    # crosses several redraws. A+B overlaps the curtain and is released
    # unevenly, then a fresh single tap must open the selected location.
    held = maps["held"]["replay"]
    assert sum(len(edge)==3 for edge in held["pad"])==10
    tab = open_tab(context,html,result,False)
    pictures = tab.evaluate("run=>replay(run,run.frames,true)",held)
    repeated = {}
    for area in ("world","town"):
        for stage in ("edge","held","single"):
            label = f"{area}-{stage}"
            picture = (root/"held"/(label+".png")).read_bytes()
            assert sha(picture)==held["captures"][label]["sha256"]
            actual = lcd(b64decode(pictures[label]))
            assert actual==lcd(picture), (label,sha(actual),sha(lcd(picture)))
            repeated[label]=sha(actual)
    tab.close()
    return dict(frames=run["frames"], rgb555_sha256=checks, held_frames=held["frames"],
                held_rgb555_sha256=repeated)


def reach_replays(browser, html, result, root=REFERENCE.parent):
    """One fresh browser profile per deed. Keep its real journal across boots."""
    runs = {}
    frames = presses = captures = signatures = 0

    def report(name):
        data = json.loads((root / (name+".json")).read_text())
        assert data["rom_sha256"]==result["rom_sha256"], (name,"stale cartridge")
        return data

    def profile(folder, chain):
        nonlocal frames, presses, captures, signatures
        context = browser.new_context(viewport=dict(width=1280,height=800),has_touch=True,offline=True)
        previous = None
        for leaf, run in chain:
            name = f"{folder}/{leaf}"
            tab = open_tab(context,html,result)
            if previous is not None:
                assert save_bytes(tab)==previous, (name,"journal lost between boots")
            shots = tab.evaluate("run => replay(run,run.frames,true)",run)
            assert shots.keys()==run["captures"].keys()
            exact = {}
            for label, meta in run["captures"].items():
                picture = (root / name / (label+".png")).read_bytes()
                assert sha(picture)==meta["sha256"]
                expected, actual = lcd(picture), lcd(b64decode(shots[label]))
                assert actual==expected, (name,label,meta["frame"],sha(actual),sha(expected))
                exact[label] = sha(actual)
            # Fresh SRAM can have a different power-on fill on each machine.
            # Compare every byte the cartridge wrote, including all 13 bytes
            # of the signed header. Unwritten padding is outside the record.
            records = run["journal_records"]
            if records:
                previous = save_bytes(tab)
                for record in records:
                    number, size = record["number"], record["size"]
                    validate_slot(previous,number,record["turn"],5)
                    slot = previous[4096*number:4096*(number+1)]
                    assert size==int.from_bytes(slot[4090:4092],"little")
                    assert sha(slot[:size]+slot[4080:4093])==record["sha256"], (name,number)
            else:
                assert tab.evaluate("localStorage.getItem(storageKey)===null")
            frames += run["frames"]
            presses += len(run["pad"])
            captures += len(exact)
            signatures += len(records)
            runs[name] = dict(rgb555_sha256=exact,journal_records=records)
            tab.close()
        context.close()

    for folder, book in (("rail","commission"),("streets","neighbourhoods")):
        data = report(f"{folder}/{book}")
        profile(folder,[(run["name"],run) for run in data["boots"]])
    front = report("frontier/enterprise")
    profile("frontier",[("outward",front["outward"]),("return",front["return_to_orra"])])
    guide = report("tutorial/tutorial")
    # The rider signs the tutorial save
    # used for the tour and restart. Each other opening starts from boot.
    for chain in (("pit",),("rider","restored","retry"),("unguided",),("mountain",)):
        profile("tutorial",[(leaf,guide[leaf]["replay"]) for leaf in chain])
    return dict(boots=len(runs), frames=frames, pad_events=presses, identical_frame=captures,
                signed_records=signatures, routes=runs)


def devices(page):
    page.bring_to_front()
    advance(page,200)
    still=screen(page)
    presentation={}
    for name,width,height in [("desktop",1440,900),("mobile",390,844)]:
        page.set_viewport_size({"width":width,"height":height})
        page.wait_for_function("size=>document.querySelector('canvas').clientWidth===size",
                               arg=640 if name=="desktop" else 320)
        filename="player-"+name+".png"
        picture=page.screenshot(path=BUILD/"playtest"/filename)
        presentation[filename]=sha(picture)
    key(page,'Escape',24)
    assert page.locator('#paused').is_visible()
    tap(page,'A',104)
    assert still==screen(page)
    page.locator('#paused').tap()
    advance(page,16)
    assert page.locator('#paused').is_hidden()
    # A synthetic standard pad drives the same API as a physical one.
    # Observe PCM at the output without replacing the Web Audio destination.
    page.evaluate("""() => {
        const start = AudioBufferSourceNode.prototype.start;
        window.music = 0;
        AudioBufferSourceNode.prototype.start = function(...args) {
            if (this.buffer.getChannelData(0).some(v=>v)) window.music++;
            return start.apply(this,args);
        };
    }""")
    standard_pad(page)
    page.locator("#sound").click()
    page.wait_for_function("audio?.state==='running'")
    for i,keyname in [(0,'A'), (8,'select'), (12,'up'), (13,'down'), (14,'left'),
                      (15,'right'), (9,'start'), (1,'B')]:
        ctrl=page.locator('[data-key="'+keyname+'"]')
        page.evaluate("i=>pad.buttons[i].pressed=true",i)
        advance(page,4)
        assert ctrl.evaluate("b=>b.classList.contains('on')"),keyname
        page.evaluate("i=>pad.buttons[i].pressed=false",i)
        advance(page,72)
        assert not ctrl.evaluate("b=>b.classList.contains('on')"),keyname
    page.locator("#sound").click()
    assert page.locator('#sound').get_attribute('aria-pressed')=='false'
    page.evaluate("pad.axes[0]=-1; pad.axes[1]=1")
    advance(page,3)
    assert page.locator("[data-key=left].on, [data-key=down].on").count()==2
    page.evaluate("pad.connected=false")
    advance(page,3)
    assert page.locator("[data-key].on").count()==0
    page.locator("#files").click()
    page.evaluate("pad.connected=true; pad.buttons[0].pressed=true; pad.axes=[0,0]")
    # A dialog's close event is queued. Do not advance the synthetic frame
    # clock until the browser has actually dispatched the release handler.
    page.evaluate("""() => {
        window.closedFiles = false;
        document.querySelector('dialog').addEventListener('close',
            () => window.closedFiles = true, {once:true});
    }""")
    page.locator("#close").click()
    page.wait_for_function("window.closedFiles")
    advance(page,8)
    assert not page.locator("[data-key=A].on").count()
    page.evaluate("pad.buttons[0].pressed=false")
    advance(page,4)
    page.evaluate("pad.buttons[0].pressed=true")
    advance(page,4)
    assert page.locator("[data-key=A].on").count()==1
    page.evaluate('window.dispatchEvent(new Event("blur"))')
    frozen = screen(page)
    advance(page,60)
    assert screen(page)==frozen and not page.locator("[data-key].on").count()
    page.evaluate('pad.connected=false; window.dispatchEvent(new Event("focus"))')
    advance(page,4)
    assert page.evaluate("music")>0
    return {'screens':presentation,'inputs':'simulated standard gamepad, touch and keyboard',
            'audio':'nonzero PCM', 'pause':'LCD held'}

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--all-endings",action="store_true",help="Also compare sibling campaigns through the score page")
    args=parser.parse_args()
    rom = (BUILD / "undertaking.gbc").read_bytes()
    html = (BUILD / "Undertaking.html").read_text()
    run = json.loads((REFERENCE / "run.json").read_text())
    embedded = re.search(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)",html)
    assert embedded and b64decode(embedded.group(1))==rom
    if "rom_sha256" in run:
        assert run["rom_sha256"]==sha(rom)
    result={"engine":"Binjgb","rom_sha256":sha(rom),"html_sha256":sha(html.encode()),
            "page_errors":[],"external_requests":[]}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=which("chromium"),headless=True)
        result["chromium"]=browser.version
        context=browser.new_context(viewport=dict(width=1280,height=800),has_touch=True,offline=True)
        tab=open_tab(context,html,result)
        result.update(run_pad(tab,run))
        result["viewport_scale"]=sizes(tab)
        print("PASS integer scales and usable controls",result["viewport_scale"])
        tab.close()
        if args.all_endings:
            result["other_endings"]={}
            for trace in sorted(REFERENCE.parent.glob("*/run.json")):
                if trace.parent==REFERENCE:
                    continue
                other=json.loads(trace.read_text())
                if not {"title", "awakening", "ending", "score"}.issubset(other.get("captures", {})):
                    continue
                if "rom_sha256" in other:
                    assert other["rom_sha256"]==sha(rom), (trace, "stale ROM")
                tab=open_tab(context,html,result)
                result["other_endings"][trace.parent.name]=run_pad(tab,other,trace.parent)
                tab.close()
        tab=open_tab(context,html,result,False)
        routes=[result,*result.get("other_endings",{}).values()]
        total={field:sum(len(route[field]) for route in routes) for field in
               ("rgb555_sha256","adjacent_frame","mine_animation")}
        result["totals"]={"routes":len(routes), "snapshots":sum(total.values()),
                          "identical_frame":total["rgb555_sha256"],
                          "adjacent_frame":total["adjacent_frame"],
                          "mine_animation":total["mine_animation"],
                          "frames":sum(route["frames"] for route in routes),
                          "pad_events":sum(route["pad_events"] for route in routes)}
        print("PASS combined LCD checks", result["totals"])
        result["controls"]=devices(tab)
        print("PASS simulated gamepad, pause and Web Audio output")
        tab.close()
        camera_path = REFERENCE.parent/"camera"/"qualification.json"
        camera = json.loads(camera_path.read_text()) if camera_path.exists() else {}
        if args.all_endings or camera.get("rom_sha256") == result["rom_sha256"]:
            assert camera.get("rom_sha256") == result["rom_sha256"], "Run camera qualification for this ROM"
            tab=open_tab(context,html,result,False)
            result["mine_zoom"]=mine_zoom(tab,run,camera)
            print("PASS mine 1x to 3x and back with Z+X, two fingers and simulated gamepad")
            tab.close()
        result["journal"]=persistence(context,html,result,run)
        print("PASS save, load, transfer and checksum fallback",result["journal"]["turns"])
        context.close()
        if args.all_endings:
            context=browser.new_context(viewport=dict(width=390,height=844),has_touch=True,offline=True)
            result["map_zoom"]=map_zoom(context,html,result)
            print("PASS regional and city overview controls on keyboard, touch and simulated gamepad")
            result["previous_deed"]=previous_deed(context,html,result)
            print("PASS offline v4 transfer to v5 and complete 8192-byte comparison")
            context.close()
            reach = result["reach_replays"] = reach_replays(browser,html,result)
            print("PASS Reach", reach["boots"], "boots,", reach["identical_frame"],
                  "same-frame LCDs,", reach["signed_records"], "signed records")
        assert not result["page_errors"] and not result["external_requests"],result
        browser.close()
    (BUILD/"playtest"/"offline.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS embedded cartridge",result["rom_sha256"])


if __name__=="__main__":
    main()
