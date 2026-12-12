#!/usr/bin/env python3
"""ONO-082. Verify A+B at the native LCD and on every mine panel, pad only."""
import json
import sys
from importlib.metadata import version
from pathlib import Path

if __package__:
    from .deep_test import Deep
    from .camera_test import Camera
    from .playtest import ROM, digest, intro
else:
    from deep_test import Deep
    from camera_test import Camera
    from playtest import ROM, digest, intro
from native import (ACTIVE, PAUSED, SEED_EDITOR, RESTART_CONFIRM, FIELD, CONTEXT, BUILD, TECH,
                    INFO, STATUS, CONFIRM_BUILD, CONFIRM_TECH, CONFIRM_REPAIR, DISPATCH, CONFIRM_SITE)


class Chords(Deep):
    def __init__(self, folder):
        super().__init__(folder)
        self.cases = []
        self.holds = []
        self.request = self.s["_mine_zoom_request"]

    def settled_mine(self):
        """Wait for the pad, panel and camera, including pauses over a field or order."""
        return (self.lens.ready() and not self.house(intro.PAGE)
                and self.lens.panel_phase() == (4 if self.panel() else 0)
                and not self.m[self.s["_mine_panel_rows_pending"]]
                and not self.m[self.s["_mine_view_pending"]]
                and not self.m[self.s["_mine_zoom_switching"]]
                and self.lens.pad_matches(""))

    def panel(self):
        return self.m[self.ui+4:self.ui+6] != [ACTIVE, FIELD]

    def identity(self):
        # Cursor, selection, mode, menu, refusal, session and title selection.
        # Overview scroll and viewport may change as an off-centre site comes into view.
        u = self.m[self.ui:self.ui+10]
        return u[:2] + u[3:6] + u[7:] + [self.r("active"), self.state(intro.SEED),
                                      self.state(intro.ORDERS)]

    def ready_view(self):
        view = self.lens.view()
        m, s = self.m, self.s
        scale, tx, ty, serial = m[self.request:self.request+4]
        assert serial == m[s["_mine_view_serial"]] != 0
        assert view["scale"] == scale in (1, 3) and not view["fallback_reason"]
        assert view["reticle"] == m[self.ui:self.ui+2]
        assert view["panel"] == self.lens.panel_phase() and view["tick"] == self.state(intro.CLOCK)
        assert m[0xff4a:0xff4c] == [128, 7] and m[0xff40] == 0xe3
        for axis, tile, cell, extent, bound, reg in (
                ("x", tx, view["reticle"][0], 160, 20, 0xff43),
                ("y", ty, view["reticle"][1], 128, 64, 0xff42)):
            origin = view[axis]
            assert origin == tile * 8 and 0 <= origin <= bound * 8 * scale - extent
            assert 0 <= cell * 8 * scale - origin <= extent - 8 * scale
            assert view["sc"+axis] == m[reg] == (origin & 255)
        self.lens.previous = self.lens.snapshot()
        self.lens.verify_hud()
        return view

    def menu(self):
        if not self.panel():
            return [], []
        return self.lens.menu_text(), self.lens.focused_menu_rows()

    def switch(self, label, gap=0, held=4, repeat=None, phase=None):
        """Positive gap starts A first, negative starts B first. All times are LCD frames."""
        self.wait(self.settled_mine, 180)
        before = self.ready_view()
        guard = self.identity()
        text, focus = self.menu()
        frozen = Camera.canonical(self) if self.panel() else None
        old = before["scale"]
        target = 4 - old
        if phase is not None:
            # Issue the chord even when the next tick's redraw is still in progress.
            self.advance(phase)
        busy = not self.lens.ready()
        start = self.p.frame_count
        if repeat:
            other = "a" if repeat == "b" else "b"
            # Roll one button off and tap it twice again while the other never comes up.
            events = [(0, other, 90), (0, repeat, 38), (48, repeat, 4), (65, repeat, 5)]
        else:
            events = [(max(-gap, 0), "a", held), (max(gap, 0), "b", held)]
        released = max(f+n for f, _, n in events)
        requests = [old]
        blank, shutter, pending = [], [], 0
        latched = shutter_tick = None
        for dt in range(released + 100):
            for at, key, duration in events:
                if dt == at:
                    self.holds.append((start+dt, key, duration))
                    self.p.button(key, delay=duration)
            self.advance(1)
            frame = self.p.frame_count
            assert not self.m[1,self.h+intro.PAGE], (label, frame, "left mine")
            assert self.identity() == guard, (label, frame, guard, self.identity())
            lcd = self.m[0xff40]
            assert lcd in (0xe3, 0xe9) and self.m[0xff4a:0xff4c] == [128, 7], (label, frame)
            if lcd & 8:
                shutter.append(frame)
                assert not latched, (label, frame, "shutter after latch")
            if self.m[self.request] != requests[-1]:
                requests.append(self.m[self.request])
                assert requests == [old, target], (label, frame, requests)
            if self.m[self.s["_mine_view_pending"]]:
                pending += 1
            if self.m[self.s["_mine_zoom_switching"]]:
                tick = self.state(intro.CLOCK)
                if shutter_tick is None:
                    shutter_tick = tick
                assert tick == shutter_tick, (label, frame, "tick during shutter")
            raw = memoryview(self.p.screen.image.tobytes()).cast("I")
            if len(set(raw[:160*128])) == 1:
                blank.append(frame)
                assert not latched, (label, frame, "blank after latch")
            assert len(set(raw[160*128:])) > 1, (label, frame, "hidden HUD")
            self.oam()
            if (self.lens.ready() and self.lens.view()["scale"] == target
                    and not self.m[self.s["_mine_zoom_switching"]] and not latched):
                latched = frame
            tail = 1 if phase is not None else 4
            if latched and frame >= max(start+released, latched)+tail and self.settled_mine():
                break
        else:
            raise AssertionError((label, start, requests, self.lens.view(), self.identity()))
        assert requests == [old, target], (label, requests)
        assert not shutter or shutter[-1] - shutter[0] + 1 == len(shutter), (label, shutter)
        after = self.ready_view()
        assert after["generation"] == (before["generation"]+1) & 255 and after["scale"] == target
        assert not frozen or frozen == Camera.canonical(self), (label, "paused state changed")
        # The Office lists the destination, which must follow the newly selected scale.
        expected = [row.replace(f"ZOOM TO {target}X", f"ZOOM TO {old}X") for row in text]
        assert self.menu() == (expected, focus), (label, expected, focus, self.menu())
        assert self.p.screen.tilemap_position_list[0] == [after["scx"],after["scy"],0,128]
        if phase is None:
            self.capture(label)
            self.captures[label].update(page="FIELD", scale=target, site=after["reticle"])
        self.cases.append(dict(name=label, start=start, end=frame, buttons=events,
                               from_scale=old, to_scale=target, site=after["reticle"],
                               mine=self.r("active"), mode=guard[3], interaction=guard[4],
                               selection=guard[2], panel=expected, focus=focus,
                               paused_sha256=frozen, settled_frames=latched-start,
                               busy_at_press=busy, pending_frames=pending,
                               shutter_frames=len(shutter), uniform_frames=len(blank)))

    def action(self, key, interaction=FIELD, mode=ACTIVE):
        observed = self.pad(key)
        assert observed == interaction and self.m[self.ui+4] == mode, (
            self.p.frame_count, key, self.identity(), self.menu())

    def opening(self):
        self.key("a", "ORIGIN")
        self.pick_seed(0x51a7)
        self.tap("a", intro.TOWN)
        self.news()
        for key, page in [("a", intro.TOWN), ("up", intro.TOWN), ("a", intro.BANK),
                          ("down", intro.BANK), ("a", intro.OFFER), ("a", intro.SIGNED)]:
            self.tap(key, page)
        self.buttons.append((self.p.frame_count, "a"))
        self.p.button("a", delay=4)
        self.advance(5)
        self.wait(self.settled_mine, 220)
        assert self.house(intro.LOAN) == 2 and not self.m[self.sim+intro.LIFT_HP]
        self.switch("broken")
        self.switch("broken-return", gap=2)
        self.action("start", mode=PAUSED)
        self.action("down", mode=PAUSED)
        self.switch("new-deed", gap=-2)
        self.action("a", mode=SEED_EDITOR)
        self.action("right", mode=SEED_EDITOR)
        self.switch("seed")
        self.action("a", mode=RESTART_CONFIRM)
        self.switch("restart", gap=-1)
        self.action("b", mode=SEED_EDITOR)
        self.action("b", mode=PAUSED)
        self.action("b")
        self.action("a", CONTEXT)
        self.switch("damaged-lift", gap=1)
        self.action("a", CONFIRM_REPAIR)
        cost = self.state(intro.ORDERS)
        self.switch("repair", repeat="a")
        self.switch("repair-return", gap=2)
        assert not self.m[self.sim+intro.LIFT_HP]
        self.action("a")
        assert self.state(intro.ORDERS) == cost+12 and self.m[self.sim+intro.LIFT_HP] == 20
        self.switch("repaired", held=60)
        self.switch("repaired-return", gap=-2)
        self.key("b", "INTRO")
        self.pick("OP_HERE", target="MINE")
        self.enter()

    def office(self):
        self.action("select", DISPATCH)
        self.switch("office")
        self.action("down", DISPATCH)
        self.switch("office-house", repeat="b")
        self.action("down", DISPATCH)
        self.action("a", STATUS)
        self.action("right", STATUS)
        self.switch("accounts", gap=2)
        self.action("b", DISPATCH)
        self.action("down", DISPATCH)
        self.action("a", TECH)
        self.action("down", TECH)
        self.switch("research", gap=-2)
        self.action("a", CONFIRM_TECH)
        self.switch("research-order", gap=1)
        self.action("b", TECH)
        self.action("b", DISPATCH)
        self.action("select")
        self.zoom()
        assert self.lens.view()["scale"] == 1

    def orders_and_edges(self):
        self.goto(11,8)
        self.action("a", CONTEXT)
        self.focus("TUNNEL")
        self.action("a", CONFIRM_SITE)
        self.switch("tunnel-order", gap=-2)
        self.action("b", CONTEXT)
        self.action("b")
        self.goto(12,4)
        self.action("a", CONTEXT)
        self.focus("INFO")
        self.action("a", INFO)
        self.switch("inspect", gap=-1)
        self.action("b", CONTEXT)
        self.focus("BUILD")
        self.action("a", BUILD)
        self.switch("build", gap=1)
        self.action("a", CONFIRM_BUILD)
        self.switch("boiler-order", repeat="a")
        self.action("start", CONFIRM_BUILD, PAUSED)
        self.action("down", CONFIRM_BUILD, PAUSED)
        self.switch("paused-order", held=76)
        self.action("start", CONFIRM_BUILD)
        self.switch("resume-order", gap=2)
        cost = self.state(intro.ORDERS)
        self.action("a")
        assert self.state(intro.ORDERS) == cost+22
        assert self.m[self.s["_world_surface_buildings"]+12] == 3
        self.goto(15,11)
        self.switch("off-center", gap=-2)
        self.switch("off-center-return", gap=2)
        # Alternate at the first safe opportunity, then sweep 0..19 LCD frames
        # of skew between switches in each direction. Include busy scanouts.
        for i in range(40):
            self.switch(f"cadence-{i:02}", gap=(0,1,-1,2,-2)[i%5], phase=i//2)
        self.goto(19,63)
        self.switch("edge")
        self.switch("edge-return", repeat="b")
        self.action("start", mode=PAUSED)
        self.action("down", mode=PAUSED)
        self.switch("house-journal", gap=-2)
        self.action("b")
        self.key("b", "MINE")
        self.travel(1)
        self.commission(1)
        self.pick("OP_ENTER", target="field")
        assert self.r("active") == 1 and self.lease(1,"owned")
        self.switch("second-mine", gap=1)
        self.switch("second-return", gap=-1)
        self.key("b", "MINE")


def qualify(folder: Path):
    if not __debug__:
        raise RuntimeError("Chord qualification requires Python assertions")
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    t = Chords(folder)
    try:
        t.opening()
        t.office()
        t.orders_and_edges()
    finally:
        report, _ = t.stop()
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    assert {c["interaction"] for c in t.cases} == set(range(11))
    assert {c["mode"] for c in t.cases} == {ACTIVE, PAUSED, SEED_EDITOR, RESTART_CONFIRM}
    report.pop("hold_frames")
    report.update(passed=True, rom_sha256=hashes[0], symbols_sha256=hashes[1],
                  stats={name:dict(peak=max(c[name] for c in t.cases),
                                   total=sum(c[name] for c in t.cases))
                         for name in ("settled_frames","pending_frames","shutter_frames","uniform_frames")},
                  busy_inputs=sum(c["busy_at_press"] for c in t.cases),
                  pyboy=version("pyboy"), seed="51A7", loan=2, probe_sha256=digest(Path(__file__)),
                  method="Cold boot. All input by pad. Frame-boundary LCD, OAM and memory reads.",
                  pad_fields=["frame","key","held_frames"],
                  pad=sorted([(f,k,4) for f,k in t.buttons] + t.holds), cases=t.cases)
    return report


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv)>1 else ROM.parent / "chord"
    result = qualify(output)
    (output/"qualification.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS", len(result["cases"]), "A+B switches in", result["frames"], "frames", output)
