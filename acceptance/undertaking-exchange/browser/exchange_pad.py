"""Keyboard input and full LCD assertions shared by both Exchange players."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from player_test import advance, export, lcd, save_bytes, screen, sha, validate_slot

DEED = ROOT / "acceptance/undertaking-reach/release/69e50c3b/checks/economy/deed.sav"
DEED_SHA = "4a8dcaab5749a4976016a66fe0484528531d83a48e6dedf166c92bf235193a04"
KEYS = dict(a="z", b="x", select="Shift", start="Enter", up="ArrowUp",
            down="ArrowDown", left="ArrowLeft", right="ArrowRight")


def import_copy(page, original):
    """Use the file picker and wait for the dialog's input-release callback."""
    assert page.evaluate("localStorage.length") == 0
    page.locator("#files").click()
    with page.expect_file_chooser() as event:
        page.get_by_role("button", name="Import .sav").click()
    event.value.set_files(dict(name="deed.sav", mimeType="application/octet-stream", buffer=original))
    page.locator("#confirm").wait_for(state="visible")
    assert page.locator("#transfer").inner_text().startswith("Open shift 64?")
    page.evaluate("""() => document.querySelector('dialog').addEventListener(
        'close', () => window.importClosed=true, {once:true})""")
    page.get_by_role("button", name="Load & restart").click()
    page.wait_for_function("window.importClosed && document.hasFocus()")
    assert page.evaluate("localStorage.length") == 0, "Import alone must not commit a journal"


def play(page, run, directory, out):
    """Apply real key edges on the native schedule and compare every LCD pixel."""
    events, eyes = {}, {}
    for frame, button, *hold in run["pad"]:
        frames = hold[0] if hold else run["hold_frames"]
        assert frames >= 4
        events.setdefault(frame, []).append((button, True))
        events.setdefault(frame + frames, []).append((button, False))
    for name, data in run["captures"].items():
        eyes.setdefault(data["frame"], []).append(name)
    now, held = 0, set()
    for frame in sorted(events.keys() | eyes.keys() | {run["frames"]}):
        assert now <= frame <= run["frames"]
        if frame > now:
            advance(page, frame - now)
        now = frame
        for name in eyes.get(frame, ()):
            data = run["captures"][name]
            image = directory / (name + ".png")
            native, actual = image.read_bytes(), screen(page)
            assert sha(native) == data["sha256"]
            expected, got = lcd(native), lcd(actual)
            if expected != got:
                (out / f"{directory.name}-{name}.browser.png").write_bytes(actual)
                raise AssertionError((directory.name, name, frame, sha(expected), sha(got)))
            assert data.setdefault("rgb555_sha256", sha(expected)) == sha(expected)
        # Verify the wrapper actually latched each press, including the
        # deliberate extra A presses that must leave the cartridge unchanged.
        if frame in events:
            lit = page.locator("[data-key].on").evaluate_all(
                "buttons=>buttons.map(b=>b.dataset.key.toLowerCase())")
            assert set(lit) == held, (directory.name, frame, lit, held)
        for button, pressed in events.get(frame, ()):
            key = page.keyboard.down if pressed else page.keyboard.up
            key(KEYS[button])
            if pressed:
                held.add(button)
            else:
                held.remove(button)
    assert not held and page.locator("[data-key].on").count() == 0
    assert not page.locator("#notice").inner_text()


def profiles(runs):
    """The signed surplus and its cold reopen alone share a browser profile."""
    yield ("surplus", "resumed")
    for name in runs:
        if name not in ("surplus", "resumed"):
            yield (name,)


def exercise(page, name, run, images, out, deed, signed_sha256):
    page.bring_to_front()
    if name == "resumed":
        assert sha(save_bytes(page)) == signed_sha256, "Browser failed to retain the signed journal"
    else:
        import_copy(page, deed)
    play(page, run, images / name, out)
    saved = None
    if name in ("surplus", "resumed"):
        page.locator("#files").click()
        saved = export(page)
        assert saved == save_bytes(page) and sha(saved) == signed_sha256
        assert saved[:4096] == deed[:4096]
        validate_slot(saved, 1, 64, 5)
    else:
        assert page.evaluate("localStorage.length") == 0, name
    page.close()
    print("PASS", name, len(run["pad"]), "keyboard inputs,",
          len(run["captures"]), "same-frame native LCDs")
    return saved
