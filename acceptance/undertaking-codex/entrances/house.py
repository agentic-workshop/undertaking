"""ONO-094. Compare House orders before and after reading at the Journal."""
import io
import json
import sys
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
import playtest as game
from playtest import BUILD, E, ROM, TABLE, digest, intro
from camera_test import HOUSE_BYTES

sys.path.insert(0, str(ROOT / "acceptance/undertaking-codex/replay"))
from crawl import Reader, realm_record


def sound_core(*args, **kwargs):
    kwargs.update(sound_emulated=True, sound_sample_rate=48000)
    return PyBoy(*args, **kwargs)


class House(game.Run):
    def __init__(self, folder, rom=ROM, ram=None):
        self.rom = rom
        self.silent = False
        self.silent_frames = self.audible_frames = 0
        with patch.object(game, "PyBoy", sound_core):
            super().__init__(folder, ram=ram, rom=rom)

    def advance(self, frames):
        for _ in range(frames):
            self.p.tick(1, True, True)
            self.min_sp = min(self.min_sp, self.p.register_file.SP)
            assert self.min_sp >= self.stack_floor and self.m[0xff40] & 128
            if self.silent:
                assert not self.m[0xff26] & 128 and not self.p.sound.ndarray.any(), self.p.frame_count
                self.silent_frames += 1
            elif self.p.sound.ndarray.any():
                self.audible_frames += 1

    def capture(self, name):
        # The long route has its own gallery. Retain only a tape anchor
        # here. Save the reader and first caller scanouts below.
        self.captures[name] = dict(frame=self.p.frame_count, page=self.page, rgb=lcd(self))


def sha(data):
    return sha256(bytes(data)).hexdigest()


def lcd(t):
    return sha(t.p.screen.image.convert("RGB").tobytes())


def journal(t):
    # Bank-qualified reads observe even a disabled cartridge RAM window.
    if t.rom == ROM:
        return bytes(t.m[0, 0xa000:0xbfff]) + bytes([t.m[0, 0xbfff]])
    return b"".join(bytes(t.m[b, 0xd000:0xdc00]) for b in (6, 7))


def accounts(t):
    # Cover all holdings, new routes, town blocks and Quill flags,
    # pending letters, RNG, claims, officers, research and the House copy.
    m, s = t.m, t.s
    return dict(realm=sha(realm_record(t)),
                house=[sha(m[b, t.h:t.h+HOUSE_BYTES]) for b in (1, 2)],
                engine=sha(m[t.sim:t.ui]),
                world=sha(m[s["_world_terrain_cells"]:s["_world_surface_buildings"]+20]),
                claims=[sha(m[b, 0xd400:0xdac0]) for b in (3, 4, 5)], journal=sha(journal(t)))


def card(t):
    t.check()
    start = t.s["_album"] + TABLE["Album"]["back"][0]
    n = t.u("depth")
    return dict(page=t.page, ref=t.u("ref"), leaf=t.u("leaf"), cursor=t.u("cursor"),
                city=t.u("city"), focus=t.r("focus"), choices=t.options(),
                anchor=t.u("anchor"), overlay=t.u("overlay"),
                back=list(t.m[2, start:start + n*3]) if n else [],
                text=t.lines(), review=(t.u("code"), t.u("arg")) if t.page == "CONFIRM" else None)


def snap(t):
    f = io.BytesIO()
    t.p.save_state(f)
    return f.getvalue()


@contextmanager
def fork(t):
    # Make an independent pad-only continuation at this exact LCD frame.
    branch = House(t.out, t.rom)
    try:
        branch.p.load_state(io.BytesIO(snap(t)))
        branch.silent = bool(t.r("muted"))
        assert lcd(branch) == lcd(t) and accounts(branch) == accounts(t)
        yield branch
    finally:
        branch.p.stop(save=False)


def focus(t, op, arg=None):
    pos = t.find(op, arg)
    assert pos is not None, (op, arg, t.dump())
    delta = (pos-t.u("cursor")) % t.u("choices")
    for _ in range(min(delta, t.u("choices")-delta)):
        t.key("down" if delta <= t.u("choices")//2 else "up", t.page)
    assert t.u("cursor") == pos
    return pos


def guide(t):
    t.key("start", "GUIDE")
    assert not t.u("leaf")
    for op in ("OP_SAVE", "PG_GOAL", "PG_RECIPES", "PG_PATHS"):
        assert t.find(op) is not None
    row = focus(t, "OP_CODEX")
    assert row == t.u("choices")-1 and "Read Codex" in t.lines()[t.u("row", row)]


class HeldReader(Reader):
    # Hold A through first draw, then hold B or Start through the return.
    hold = 4
    leaving = False
    window_open = False
    first_guide = None

    def tick(self):
        image = super().tick()
        if self.leaving and self.t.settled() and self.t.page == "GUIDE":
            # A ready page can still be staged behind the moth for one
            # VBlank. Count scanouts only after the Window has opened.
            if self.window_open and self.first_guide is None:
                self.first_guide = sha(image.tobytes())
            self.window_open = self.t.m[0xff4a] == 0
        return image

    def press(self, button, hold=4, opening=False):
        return super().press(button, self.hold if opening else hold, opening)

    def send(self, button, hold=4):
        super().send(button, self.hold if button in ("b", "start") else hold)


def visit(t, tag, article, phases):
    r = HeldReader(t, known=bool(t.r("crisis")))
    if tag in ("unsigned", "train", "unread", "clock"):
        r.hold = 180
    book = accounts(t)
    old = card(t)
    r.open()
    assert accounts(t) == book
    if article:
        r.seek(article)
        assert r.history and r.key == article
    if tag == "two-trails":
        assert t.u("depth") == 16
        for _ in range(9):
            r.choose("cinder")
            r.choose("glass")
        assert len(r.history) == 16 and t.u("depth") == 16
    assert accounts(t) == book
    image = t.p.screen.image.copy()
    image.save(t.out / f"{tag}-codex.png")
    start = t.p.frame_count
    r.leaving = True
    elapsed = r.exit("start" if article else "b")
    if r.hold > 4:
        assert max(elapsed, r.moves[0]["ready"]) + 8 < r.hold, "Hold must span the handoff"
    while t.p.frame_count - start < r.hold + 8:
        r.tick()
        assert t.settled() and t.page == "GUIDE"
    assert card(t) == old and accounts(t) == book
    assert r.first_guide in phases and lcd(t) in phases, (tag, "Journal did not redraw")
    return dict(article=article or "contents", exit="start" if article else "b",
                ready=elapsed, first_guide=r.first_guide, moves=r.moves, holds=r.holds)


def return_card(t, expected):
    before = t.p.frame_count
    t.buttons.append((before, "b"))
    t.p.button("b", delay=4)
    t.wait(lambda: t.settled() and t.page == expected, 480)
    ready = t.p.frame_count - before
    # The ready flag can precede the staged Window by one VBlank.
    t.wait(lambda: t.m[0xff4a] == 0, 3)
    t.advance(1)
    first = t.p.screen.image.copy()
    t.advance(5)
    return ready, first


def outcome(t):
    return dict(card=card(t), state=accounts(t), lcd=lcd(t))


def compare(t, tag, article, next_pages, back):
    source, original, before = card(t), accounts(t), snap(t)
    values = {k:t.r(k) for k in ("turn", "cash", "debt", "deadline", "letters", "unread",
                                  "muted", "crisis", "clock", "focus")}
    values.update(due=t.lease(0, "due"), cargo=t.lease(0, "cargo", "letter"),
                  maturity=t.r("maturity", 0), tick=t.state(intro.CLOCK))
    with fork(t) as control:
        guide(control)
        guide_pad = list(control.buttons)
        assert accounts(control) == original
        with fork(control) as read:
            # The illustrated paper has six animated patches. Record a
            # full cycle on the unchanged card, with the right row lit.
            phases = set()
            for _ in range(68):
                phases.add(lcd(control))
                control.advance(1)
            reader = visit(read, tag, article, phases)
            audible = read.audible_frames
            a, plain = return_card(control, t.page)
            b, restored = return_card(read, t.page)
            assert plain.tobytes() == restored.tobytes(), (tag, "first scanout")
            assert card(read) == card(control) == source, (tag, source, card(read))
            assert accounts(read) == accounts(control) == original
            assert lcd(control) == lcd(read)
            restored.save(t.out / f"{tag}-return.png")
            # Both B and the queued A are tested from a fresh copy of
            # the same position, including the original bookmark trail.
            with fork(read) as rb, fork(control) as cb:
                rb.back(back)
                cb.back(back)
                assert outcome(rb) == outcome(cb), (tag, "back")
                if tag == "two-trails":
                    for depth in reversed(range(14)):
                        rb.back()
                        cb.back()
                        assert rb.u("depth") == depth and outcome(rb) == outcome(cb), depth
            for target in next_pages:
                read.key("a", target)
                control.key("a", target)
                assert outcome(read) == outcome(control), (tag, target)
            if read.silent:
                assert read.silent_frames and not read.audible_frames
            else:
                assert read.audible_frames > audible, (tag, "no sound on return")
            if tag == "unsigned":
                assert read.r("cash") == values["cash"] - 23
            elif tag == "offer":
                assert read.r("debt") == 56 and read.r("cash") == values["cash"] + 48
            elif tag == "lease":
                assert read.lease(E["DISTRICT"]+1, "owned") and read.r("cash") < values["cash"]
            elif tag == "payments":
                assert not read.r("maturity", 0) and read.r("leverage") == 1
                assert read.r("debt") == values["debt"] - 8
                assert read.lease(0, "tick", "known") == t.lease(0, "tick", "letter")
            elif tag == "unread":
                assert values["unread"] and not read.r("unread") and not read.r("letters")
            elif tag == "clock":
                assert read.r("clock") == values["clock"] - 1
            elif tag == "roster":
                assert read.u("ref") == 5
            elif tag == "train":
                assert read.r("where") == E["CITY"] and read.r("turn") == 1
            proof = dict(label=tag, route=t.out.name, frame=t.p.frame_count,
                         snapshot=sha(before), page=t.page,
                         leaf=t.u("leaf"), ref=t.u("ref"), cursor=t.u("cursor"), depth=t.u("depth"),
                         city=t.u("city"), anchor=t.u("anchor"), overlay=t.u("overlay"),
                         state=original, conditions=values, reader=reader, back=back, next=next_pages,
                         return_frames=[a,b], first_lcd=sha(restored.tobytes()),
                         silent_frames=read.silent_frames, audible_on_return=read.audible_frames-audible,
                         after={k: read.r(k) for k in ("turn", "cash", "debt", "letters", "clock")},
                         guide_pad=guide_pad, pad=read.buttons, back_pad=rb.buttons)
    assert snap(t) == before
    return proof


def early(t, proof):
    t.launch(note=2, seed=0x51A7)
    t.nav("WORKS")
    t.act("WITHDRAW")
    assert t.r("cash") == 32
    focus(t, E["OP_REVIEW"] + E["ACT_LOCAL_BUILD"], 0)
    proof.append(compare(t, "unsigned", "first_note", ["CONFIRM", "NEWS"], "MINE"))
    t.desk()
    t.nav("OFFICERS")
    t.leaf(1)
    focus(t, "PG_OFFICER", 5)
    proof.append(compare(t, "roster", None, ["OFFICER"], "DESK"))
    t.back("DESK")
    t.nav("WORLD")
    destination = t.r("posts", E["CITY"])
    t.point(destination)
    assert t.r("focus") != t.r("home")
    proof.append(compare(t, "map", "travel_time", ["RIDE"], "DESK"))
    t.key("a", "RIDE")
    proof.append(compare(t, "train", None, ["TOWN"], "WORLD"))
    # Reading about a proposed line must preserve both its uncommitted
    # origin station and its other endpoint under the alternate lens.
    t.pick("OP_PLAN", E["CITY"], "WORLD")
    t.point(t.r("home"))
    t.overlay()
    assert t.u("anchor") == E["CITY"] and t.u("overlay")
    proof.append(compare(t, "rail-plan", "rail_petition", ["LINK"], "WORLD"))
    t.back("WORLD")
    assert t.u("anchor") == E["NONE"] and t.u("overlay")
    t.overlay()
    t.point(destination)
    t.key("a", "RIDE")
    t.act("TRAVEL", destination)
    t.point(t.address(2), True)
    assert t.u("city") == t.address(2) != t.address(4)
    proof.append(compare(t, "town", "wards", ["WARD"], "WORLD"))
    t.overlay()
    proof.append(compare(t, "city-plan", "blocks", ["WARD"], "WORLD"))
    t.overlay()
    t.district(7)
    focus(t, E["OP_REVIEW"] + E["ACT_CREDIT"], 1)
    proof.append(compare(t, "offer", "bank", ["CONFIRM", "NEWS"], "TOWN"))
    t.act("CREDIT", 1)
    t.nav("LOANS")
    t.leaf(1)
    t.nav("NOTEBOOK", 0)
    t.act("LEND", 0)
    t.shifts(3)
    assert t.r("turn") == 4 and t.r("debt") and t.r("deadline") and t.r("maturity", 0) == 1
    assert t.r("unread") and t.r("letters")
    assert t.lease(0, "due") and t.lease(0, "cargo", "letter") and t.lease(0, "bag")
    t.key("start", "GUIDE")
    t.pick("OP_SOUND")
    t.back("NOTEBOOK")
    assert t.r("muted") and not t.m[0xff26] & 128
    t.silent = True
    t.save()
    assert journal(t)[4080:4083] == b"UT" + bytes([game.JOURNAL_VERSION])
    t.desk()
    t.nav("TITLES")
    t.nav("REPORT", 0)
    t.leaf(1)
    focus(t, "PG_POST", 0)
    proof.append(compare(t, "report", "statements", ["POST"], "TITLES"))
    t.back("TITLES")
    t.back("DESK")
    focus(t, "PG_LETTERS")
    proof.append(compare(t, "unread", None, ["LETTERS"], "NOTEBOOK"))
    t.nav("SHIFT")
    proof.append(compare(t, "payments", "lending", ["SHIFT", "SHIFT"], "DESK"))
    # Fill the House trail to the last available slot, then wrap the
    # independent reading trail and recover every live House bookmark.
    t.back("DESK")
    t.nav("TITLES")
    while t.u("depth") < 15:
        if t.page == "TITLES":
            t.nav("REPORT", 0)
        else:
            t.nav("TITLES")
    next_card = "REPORT" if t.page == "TITLES" else "TITLES"
    focus(t, "PG_" + next_card, 0)
    proof.append(compare(t, "two-trails", "glass", [next_card], next_card))
    t.here()
    t.district(1)
    focus(t, E["OP_REVIEW"] + E["ACT_BUY"], E["DISTRICT"]+1)
    proof.append(compare(t, "lease", "support", ["CONFIRM", "WARD"], "TOWN"))


def qualify(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    proof, tapes = [], {}
    t = House(folder / "first")
    try:
        early(t, proof)
        assert journal(t)[4080:4083] == b"UT" + bytes([game.JOURNAL_VERSION])
        signed = journal(t)
    finally:
        tapes["first"], ram = t.stop()
    assert ram == signed
    t = House(folder / "restored", ram=ram)
    try:
        t.resume(4)
        t.check("TOWN")
        assert journal(t) == signed and t.r("muted") and t.r("letters")
        t.desk()
        t.nav("SHIFT")
        proof.append(compare(t, f"v{game.JOURNAL_VERSION}", None, ["SHIFT"], "DESK"))
    finally:
        tapes["restored"], _ = t.stop()
    t = House(folder / "temporary", ROM.with_name("undertaking-volatile.gbc"))
    try:
        t.launch()
        t.desk()
        t.nav("SHIFT")
        t.act("WORK")
        t.save()
        saved = journal(t)
        assert len(saved) == 6144 and any(saved)
        t.act("WORK")
        assert t.r("turn") == 2
        t.back("DESK")
        t.nav("SHIFT")
        focus(t, E["OP_ACTION"] + E["ACT_WORK"])
        proof.append(compare(t, "temporary", "journal", ["SHIFT"], "DESK"))
        t.key("start", "GUIDE")
        t.nav("RESTORE")
        t.pick("OP_LOAD", target="MINE")
        assert t.r("turn") == 1 and journal(t) == saved
    finally:
        tapes["temporary"], _ = t.stop()
    t = House(folder / "late")
    try:
        t.spread()
        t.city()
        t.election(1)
        assert t.r("crisis") and t.r("clock") > 1
        t.desk()
        t.nav("SHIFT")
        proof.append(compare(t, "clock", "clock", ["SHIFT"], "DESK"))
    finally:
        tapes["late"], _ = t.stop()
    return dict(rom_sha256=digest(ROM), symbols_sha256=digest(ROM.with_suffix(".noi")),
                replay="At case frame save the listed route. All fork tapes start at PyBoy frame 200. "
                       "Play guide_pad, then pad. Fork back_pad in place of the first A after leaving "
                       "Journal. Use 4-frame presses unless reader.holds overrides them.",
                volatile_sha256=digest(ROM.with_name("undertaking-volatile.gbc")),
                pyboy=version("pyboy"), cases=proof, routes=tapes)


if __name__ == "__main__":
    assert __debug__, "Run with assertions enabled"
    out = Path(sys.argv[1]) if len(sys.argv)>1 else BUILD / "playtest/codex/house"
    results = qualify(out)
    (out / "house.json").write_text(json.dumps(results, indent=2) + "\n")
    print("PASS", len(results["cases"]), "House caller and next-order pairs")
