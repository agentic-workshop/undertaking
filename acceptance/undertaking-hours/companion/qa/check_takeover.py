"""Check takeover, saving, and native reload of a journal visit."""

import argparse
import base64
import hashlib
import json
import sys

from companion_browser import SENTINELS, browser_session, download
from player_test import lcd


def receipt_frame(child, reference):
    """Wait for the same animated skyline while keeping the live clock running."""
    expected = base64.b64encode(lcd(reference)).decode("ascii")
    # Capture within the same animation callback that saw the match. A second
    # browser call could sample the next set of ripples above the receipt.
    result = child.wait_for_function(
        """encoded => {
            const canvas = document.querySelector('canvas');
            const actual = canvas.getContext('2d').getImageData(0,0,160,144).data;
            const expected = atob(encoded);
            for (let i=0,j=0; i<actual.length; i++){
                if(i%4!==3 && (actual[i]>>3)!==expected.charCodeAt(j++)) return false;
            }
            return canvas.toDataURL().split(',')[1];
        }""",
        arg=expected,
        polling="raf",
        timeout=15000,
    )
    return base64.b64decode(result.json_value())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    args = parser.parse_args()
    with browser_session(args.tag, clock=False) as session:
        u, w, path, base = session.root, session.output, session.path, session.base
        p, errors, network = session.page, session.errors, session.network
        grab, at = session.grab, session.at
        p.bring_to_front()

        def open_frame():
            child = p.locator("#game iframe").element_handle().content_frame()
            child.locator("#handover").wait_for(state="visible", timeout=60000)
            assert child.evaluate(
                'document.querySelector("#approach").dataset.state==="ready"'
            )
            assert child.evaluate(
                "!held.size&&Array.from(states.values()).every(x=>!x.min&&!x.down)"
            )
            return child

        def shot(name):
            img = base64.b64decode(
                child.locator("canvas").evaluate("c=>c.toDataURL().split(',')[1]")
            )
            (w / (name + ".png")).write_bytes(img)
            return img

        def leave():
            assert not child.evaluate("storageTouches")
            p.locator("#session form button").click()
            p.locator("#game iframe").wait_for(state="detached")
            assert (
                not p.evaluate("storageTouches")
                and p.evaluate("testStorageSnapshot()") == SENTINELS
            )

        def key(s, delay=400):
            p.keyboard.press(s, delay=85)
            p.wait_for_timeout(delay)

        def take():
            child.locator("#handover").click()
            assert child.evaluate("document.activeElement.tagName==='CANVAS'")
            assert child.evaluate("!preparing&&!idle()")
            p.wait_for_timeout(300)

        p.locator("#jump").click()
        child = open_frame()
        original = shot("halt")
        grab("take")
        for width, height in [
            (320, 568),
            (390, 844),
            (844, 390),
            (768, 1024),
            (1440, 930),
        ]:
            at(width, height)
            p.wait_for_timeout(160)
            grab("halt" + str(width))
            assert original == shot("check")
            assert child.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert child.locator("#handover").evaluate(
                "b=>{let r=b.getBoundingClientRect();return r.y>0&&r.bottom<=innerHeight+1}"
            )
        take()
        key("Shift", 900)
        shot("command")
        key("x", 900)
        shot("running")
        assert shot("after") != original
        leave()
        p.locator("[data-mode=choice]").click()
        p.locator('[data-stop="market-exchange/local-offer"]').click()
        child = open_frame()
        grab("counter")
        take()
        key("ArrowLeft")
        shot("one")
        key("z", 600)
        shot("sale")
        key("x", 400)
        shot("price")
        key("Enter", 700)
        shot("guide")
        signature = child.evaluate("JSON.stringify(Array.from(archive))")
        key("z", 0)
        child.wait_for_function(
            "(previous) => JSON.stringify(Array.from(archive)) !== previous",
            arg=signature,
            timeout=15000,
        )
        shot("signed")
        child.locator("#files").click()
        name, saved = download(p, child.locator("#export"))
        (w / "new.sav").write_bytes(saved)
        print("export", name, len(saved), hashlib.sha256(saved).hexdigest(), flush=True)
        assert (
            len(saved) == 8192
            and saved != (u / "records/market-visit/book.sav").read_bytes()
        )
        leave()
        p.locator('[data-stop="market-exchange/local-offer"]').click()
        child = open_frame()
        assert child.evaluate("Array.from(archive)") == list(
            (u / "records/market-visit/book.sav").read_bytes()
        )
        take()
        child.locator("[data-key=A]").tap()
        reference = (u / "records/market-exchange/local-receipt.png").read_bytes()
        (w / "two.png").write_bytes(receipt_frame(child, reference))
        leave()
        p.locator("[data-mode=journey]").click()
        p.evaluate('open("journey","deed");showFrame(0)')
        p.locator("#jump").click()
        child = open_frame()
        assert child.evaluate("!archive && document.querySelector('#export').disabled")
        take()
        key("z", 900)
        shot("new-deed")
        leave()
        assert not errors and not network, (errors, network)
    sys.path.insert(0, str(base / "journeys/market"))
    from play_market import Merchant

    m = Merchant(w / "native", saved, base / "release/undertaking.gbc")
    try:
        m.capture("boot")
        m.resume(20)
        state = m.market_state()
        print(state)
        assert [state[k] for k in ("cash", "quarter", "glass", "seal_spent")] == [
            46,
            1,
            2,
            False,
        ]
        m.warehouse("new-glass", 2)
    finally:
        _trace, check = m.stop()
    assert saved == check
    assert lcd((w / "two.png").read_bytes()) == lcd(reference)
    (w / "altered.json").write_text(
        json.dumps(
            {
                "journal_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "cash_after_reload": state["cash"],
                "state": state,
                "save": hashlib.sha256(saved).hexdigest(),
                "keyboard": True,
                "touch": True,
                "reset": True,
                "browser_errors": errors,
                "network": network,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
