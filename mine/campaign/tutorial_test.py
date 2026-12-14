"""Play Quill's notes through both openings using only cartridge buttons.

Visits are driven by the visible pages and menu entries. The observer reads
the save flags, prices, clock and framebuffer but never supplies game state.
"""
import json
import re
from pathlib import Path

from playtest import BUILD, ROM, ROOT, ROUTES, SIZE, E, Run, digest, intro


LESSONS = re.findall(r"TIP_(\w+)", (ROOT / "tutorial.h").read_text())
assert LESSONS[0] == "NONE" and LESSONS[-1] == "COUNT" and len(LESSONS) == 42


class Guided(Run):
    held = False
    silence_at = ""

    def __init__(self, folder, **kwargs):
        super().__init__(folder, **kwargs)
        self.seen = []
        self.reviews = []
        self.readings = []

    def flags(self):
        return [self.r("tutor", i) for i in range(6)]

    def advance(self, frames):
        for _ in range(frames):
            super().advance(1)
            if self.m[0xff70] & 7 == 2 and self.u("quiet"):
                self.note()

    def frozen(self):
        base = self.s["_realm"]
        return (bytes(self.m[base:base + SIZE["Realm"]]),
                bytes(self.m[self.h:self.h + 44]), bytes(self.m[self.sim:self.sim + 18]),
                self.u("page"), self.u("ref"), self.u("cursor"), self.u("depth"))

    def note(self):
        identifier = self.u("quiet")
        topic = LESSONS[identifier]
        manual = self.page == "TUTOR"
        lines = self.lines()
        start = self.p.frame_count
        assert not self.u("ready") and not self.u("invalid"), self.dump()
        assert all(lines[y] for y in (6, 8, 9, 10, 12, 13, 14, 16)), lines
        assert ("off" in lines[16].lower()) != manual
        if manual:
            self.reviews.append(topic)
        else:
            assert topic not in self.seen, (topic, self.seen)
            self.seen.append(topic)
            assert self.r("tutor")
            assert self.flags()[1+(identifier-1)//8] & (1 << ((identifier-1) % 8))
        super().advance(4)
        before = self.frozen()
        assert self.m[0xff4a] == 0 and self.m[0xff4b] == 7
        assert not any(8 < y < 160 for y in self.m[0xfe00:0xfea0:4])
        if not manual:
            name = "note-" + topic.lower()
            self.capture("again-" + name if name in self.captures else name)
        if self.held:
            # Keep the signature pressed through an entire blink.
            eye = (16, 16, 24, 24)
            opened = self.p.screen.image.crop(eye).tobytes()
            super().advance(86)
            assert opened != self.p.screen.image.crop(eye).tobytes()
            self.p.button_release("a")
            signed, key = self.buttons[-1]
            assert key == "a"
            self.buttons[-1] = (signed, key, self.p.frame_count-signed)
            self.held = False
            super().advance(4)
        super().advance(17 if manual else 81)
        assert before == self.frozen() and self.u("quiet") == identifier, topic
        close = "start" if topic == self.silence_at and not manual else "b" if identifier & 1 else "a"
        self.buttons.append((self.p.frame_count, close))
        self.p.button(close, delay=4)
        super().advance(3)
        assert self.u("quiet") == identifier  # no input leaks through on a hold
        super().advance(4)
        assert not self.u("quiet")
        if close == "start":
            assert not self.r("tutor")
        self.readings.append(dict(id=identifier, lesson=topic, title=lines[6], review=manual,
                                  frame=start, tick=self.state(intro.CLOCK), turn=self.r("turn"),
                                  close=close, body=lines[8:11], prompt=lines[13:15]))

    def sign(self):
        self.key("a", "ORIGIN")
        self.key("select", "ORIGIN")
        assert self.u("intro") == 0 and self.u("draft") == 0x51a7
        for expected in [1, 0, 1]:
            self.key("b", "ORIGIN")
            assert self.u("intro") == expected and self.u("draft") == 0x51a7
        self.capture("guided-deed")
        if self.trial:
            self.key("a","TERMS")
            assert self.u("intro")==1 and self.u("mark")==self.rules
            self.key("down","TERMS")
            self.key("right","CLAUSE")
            self.key("b","TERMS")
            self.key("up","TERMS")
            assert not self.seen and not self.u("cursor")
        self.held = True
        self.buttons.append((self.p.frame_count, "a"))
        self.p.button_press("a")
        self.wait(lambda: self.house(intro.PAGE) == intro.DEED and self.m[self.v + intro.READY], 300)
        self.advance(4)
        assert self.seen == ["DEED"] and not self.held and self.r("seed") == 0x51a7
        assert not self.house(intro.CURSOR)
        self.capture("deed-choice")

    def tutor(self):
        self.key("start", "GUIDE")
        self.leaf(1)
        self.nav("TUTOR")
        self.capture("notes-index")

    def review(self):
        self.tutor()
        before = self.flags(), self.r("turn"), self.r("cash")
        chapters = [p for op, p in self.options() if op == E["PG_TUTOR"]]
        for chapter in chapters:
            self.nav("TUTOR", chapter)
            if chapter == 4:
                self.capture("rail-notes")
            for op, lesson in self.options():
                assert op == E["OP_TUTOR"] and lesson
                self.pick("OP_TUTOR", lesson, "TUTOR")
                assert self.options()[self.u("cursor")] == (op, lesson)
                assert self.reviews[-1] == LESSONS[lesson]
            self.back("TUTOR")
        assert self.reviews == LESSONS[1:-1]
        assert before == (self.flags(), self.r("turn"), self.r("cash"))
        self.back("GUIDE")
        assert self.u("leaf") == 1
        self.back()


def opening(t, local):
    t.sign()
    if local:
        t.tap("down", intro.DEED)
        t.tap("a", duration=106)
        assert t.seen[-1] == "DRILL"
        for key in ["down"] * 4 + ["left"] * 3:
            t.tap(key)
        assert t.m[t.ui:t.ui+2] == [7, 8]
        t.tap("a", duration=28)
        assert t.m[t.ui+5] == 1
        t.capture("drill-orders")
        t.tap("b")
        t.wait(lambda: t.house(intro.PAGE) == intro.EARLY and t.m[t.v+intro.READY], 820)
        t.advance(5)
        assert t.word(t.h+intro.LEARNED) == 32
        t.capture("at-the-pit")
        t.tap("down", intro.EARLY)
        t.tap("a", duration=114)
        assert t.seen == ["DEED", "DRILL", "BILL"]
        t.tap("b", intro.BOOK)
    else:
        t.tap("a", intro.TOWN)
        assert t.seen == ["DEED", "RIDER"]
        t.tap("select", intro.BOOK)
        t.tap("b", intro.TOWN)
        t.news()
        assert t.seen == ["DEED", "RIDER"]
        t.capture("the-rider")
    assert t.word(t.h+intro.BROKE) == 32
    t.tap("a", intro.TOWN)
    assert t.seen[-1] == "CREDIT"
    t.tap("b", intro.TOWN)
    t.tap("up", intro.TOWN)
    t.tap("a", intro.BANK)
    if not local:
        t.tap("down", intro.BANK)
        t.tap("a", intro.OFFER)
        assert t.seen[-1] == "AUDIT"
        t.tap("b", intro.BANK)
        t.tap("up", intro.BANK)
    t.tap("a", intro.OFFER)
    assert t.seen[-1] == "NOTE"
    if not local:
        t.tap("b", intro.BANK)
        t.tap("b", intro.TOWN)
        t.tap("b", intro.TOWN)
        t.tap("left" if t.house(intro.WARD) & 1 else "right", intro.TOWN)
        t.tap("a", intro.WELL)
        t.tap("a", intro.OFFER)
        assert t.seen[-1] == "TITHE"
    t.tap("a", intro.SIGNED)
    assert t.house(intro.LOAN) == (1 if local else 4)
    t.tap("a", duration=122)
    assert t.seen[-1] == "FIT" and t.m[t.ui:t.ui+2] == [10, 4]
    spent = t.state(intro.ORDERS)
    t.tap("a", duration=25)
    t.tap("a", duration=25)
    assert t.m[t.ui+5] == 8 and not t.r("ready")
    t.tap("a", duration=127)
    assert t.seen[-1] == "FREIGHT" and t.r("ready")
    assert t.m[t.sim+intro.LIFT_HP] == 20 and t.state(intro.ORDERS) == spent + 12
    t.capture("working-lift")
    t.key("b", "INTRO")
    assert t.seen[-1] == "HOUSE"
    if local:
        # Quill's shortcut from the repaired lift to the full city.
        t.key("up", "INTRO")
        t.key("a", "RIDE")
        assert t.u("ref") == t.station(E["CITY"])
        t.act("TRAVEL", t.u("ref"))
        t.check("TOWN")
        t.capture("first-city-visit")
        t.travel(E["HOME_PIT"])
    else:
        t.pick("OP_HERE", target="MINE")
    t.nav("WORKS")
    t.nav("SHIFT")
    assert t.seen[-2:] == ["WORKS", "SHIFT"]
    t.act("WAIT", 1)
    assert t.house(intro.SALES) >= 1
    t.save()


def tour(t):
    """Follow the real directions to plot a line, visit Orra and read sockets."""
    t.nav("WORKS")
    t.nav("SHIFT")
    assert t.seen == []  # Already seen before the power cycle
    for _ in range(11):
        t.act("WORK")
    t.desk()
    t.nav("LINES")
    t.pick("OP_PLAN", E["CITY"], "WORLD")
    t.overlay()
    t.point(t.station(0))
    t.key("a", "LINK")
    assert t.seen == ["LINES", "WORLD", "LINK"]
    t.capture("rail-petition")
    before = t.r("turn")
    t.key("a", "WORLD")
    assert t.r("turn") == before+1 and t.u("anchor") == E["NONE"]
    t.desk()
    t.nav("BOOK")
    t.nav("ROLL")
    t.nav("SERVICE", 8)
    t.travel(E["NONE"], hex_id=t.station(8))
    t.act("EXPLORE", t.r("home"))
    t.travel(E["CITY"])
    t.overlay(1)
    t.capture("city-plan")
    t.overlay(-1)
    t.district(4)
    t.nav("GOOD", E["SALT"])
    t.nav("RECIPES")
    t.district(0)
    t.nav("MILL")
    t.nav("SOCKET")
    t.key("a", "CONFIRM")
    t.back("SOCKET")
    t.back("MILL")
    t.back("WARD")
    t.nav("PRECINCT")
    t.pick("OP_LOCATE", t.address(0), "TOWN")
    t.key("right", "TOWN")
    t.key("a", "BLOCK")
    t.district(5)
    t.nav("LOANS")
    t.leaf(1)
    t.nav("NOTEBOOK", 0)
    for topic in ("BOOK", "CHARTER", "RIDE", "RANGE", "TOWN", "MARKET", "RECIPES", "WARD",
                  "MILL", "SOCKET", "PRECINCT", "BLOCK", "COUNCIL", "LOANS", "LEND"):
        assert topic in t.seen, (topic, t.seen)


class Pilgrim(Guided):
    """Reuse the ordinary rival-oath route with guidance enabled."""

    def pick_seed(self, seed):
        self.key("b", "ORIGIN")
        super().pick_seed(seed)

    def tap(self, button, page=intro.FIELD, duration=18):
        # Fitting the drum visits the clerk before returning to the field.
        if not page and (self.house(intro.PAGE) == intro.SIGNED or self.m[self.ui+5] == 8):
            duration = 122
        super().tap(button, page, duration)

    def launch(self, *args, **kwargs):
        super().launch(*args, **kwargs)
        self.nav("UPKEEP")
        self.back("MINE")
        self.desk()
        self.nav("GOAL")
        self.back("DESK")
        self.nav("LETTERS")
        self.back("DESK")
        self.back("MINE")


def qualify(folder: Path, rom=ROM):
    results = dict(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")))

    def end(name, run):
        flags = run.flags()
        replay, battery = run.stop()
        results[name] = dict(flags=flags, notes=run.readings, replay=replay)
        return battery

    for name in ("pit", "rider"):
        t = Guided(folder / name, rom=rom)
        opening(t, name == "pit")
        ram = end(name, t)
    t = Guided(folder / "restored", ram=ram, rom=rom)
    t.resume(1)
    assert t.flags() == results["rider"]["flags"]
    tour(t)
    t.review()
    end("restored", t)

    t = Guided(folder / "retry", ram=ram, rom=rom)
    t.key("a", "RESUME")
    t.pick("OP_LEAVE", 1, "ORIGIN")
    assert t.u("intro") == 1
    t.back("RESUME")
    t.back("ORIGIN")
    assert t.u("intro") == 0
    t.back("RESUME")
    t.pick("OP_LEAVE", 1, "ORIGIN")
    t.silence_at = "DEED"
    t.pick_seed(0x51a7)
    t.launch(fresh=False)
    assert t.seen == ["DEED"] and t.flags() == [0, 1, 0, 0, 0, 0]
    t.tutor()
    t.pick("OP_TUTOR", 0, "TUTOR")
    t.back("GUIDE")
    t.back("MINE")
    t.nav("WORKS")
    assert t.seen == ["DEED", "WORKS"]
    t.key("start", "GUIDE")
    t.leaf(1)
    t.nav("RESTART")
    t.nav("ORIGIN")
    assert t.u("intro") == 1
    t.back("RESTART")
    t.seen.clear()
    t.silence_at = ""
    if t.trial:
        t.pick("OP_NEW", 1, "TERMS")
        assert t.u("mark")==t.r("trial_rules")==t.rules
        t.sign_terms("deed")
    else:
        t.pick("OP_NEW", 1, "deed")
    assert t.seen == ["DEED"] and t.flags() == [1, 1, 0, 0, 0, 0]
    end("retry", t)

    t = Guided(folder / "unguided", rom=rom)
    t.launch()
    assert not t.seen and not any(t.flags())
    end("unguided", t)

    t = Pilgrim(folder / "mountain", rom=rom)
    t.complete(**ROUTES["usurped"])
    assert t.r("ending") == E["USURPED"]
    end("mountain", t)
    topics = {note["lesson"] for case in ("pit", "rider", "restored", "mountain")
              for note in results[case]["notes"] if not note["review"]}
    assert topics == set(LESSONS[1:-1]), topics
    results["contextual_lessons"] = len(topics)
    return results


if __name__ == "__main__":
    out = BUILD / "playtest" / "tutorial"
    report = qualify(out)
    (out / "tutorial.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS guided and unguided deeds, both accidents, all notes and journal recovery")
