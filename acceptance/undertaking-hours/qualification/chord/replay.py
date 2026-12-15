#!/usr/bin/env python3
"""Qualify the Hours cartridge's A+B input with native LCD observations."""

import argparse
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys


MINE = Path(__file__).resolve().parents[4] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test
from chord_test import Chords
from deep_test import Lens
from native import (ACTIVE, CONFIRM_REPAIR, CONFIRM_SITE, CONTEXT, DISPATCH, FIELD, GALLERY_FLOOR,
                    PANEL_PHASE_BOUNDS, PAUSED, RESTART_CONFIRM, SEED_EDITOR, STATUS)
from playtest import E, ROM, Run, digest, intro


class HoursChords(Chords):
    def __init__(self, folder, rom):
        deep_test.ROM = rom
        Run.__init__(self, folder, rom=rom)
        self.lens = Lens(self)
        self.cart = rom.read_bytes()
        self.emblem = None
        self.cases = []
        self.holds = []
        self.request = self.s["_mine_zoom_request"]
        self.commands = []
        self.reveal_switch = None
        self.mixed = []
        self.maps = []

    def opening(self):
        self.key("a", "ORIGIN")
        self.pick_seed(0x51A7)
        self.tap("a", intro.TOWN)
        self.news()
        for key, page in (("a", intro.TOWN), ("up", intro.TOWN), ("a", intro.BANK),
                          ("down", intro.BANK), ("a", intro.OFFER), ("a", intro.SIGNED)):
            self.tap(key, page)
        self.tap("a", duration=68)
        self.wait(self.settled_mine, 220)
        assert self.house(intro.LOAN) == 2 and not self.m[self.sim + intro.LIFT_HP]

        self.action("start", mode=PAUSED)
        self.action("down", mode=PAUSED)
        self.action("a", mode=SEED_EDITOR)
        self.action("right", mode=SEED_EDITOR)
        self.switch("edit-seed")
        self.action("a", mode=RESTART_CONFIRM)
        self.switch("restart-confirmation", repeat="b")
        self.action("b", mode=SEED_EDITOR)
        self.action("b", mode=PAUSED)
        self.action("b")

        self.action("a", CONTEXT)
        self.action("a", CONFIRM_REPAIR)
        cost = self.state(intro.ORDERS)
        self.pair("lift-repair", repeat="a")
        assert self.state(intro.ORDERS) == cost and not self.m[self.sim + intro.LIFT_HP]
        self.action("a")
        assert self.state(intro.ORDERS) == cost + 12 and self.m[self.sim + intro.LIFT_HP] == 20
        self.key("b", "INTRO")
        self.pick("OP_HERE", target="MINE")
        self.enter()

    def held(self, events, frames):
        """Yield observations at every frame boundary during explicit key holds."""
        start = self.p.frame_count
        edges = defaultdict(list)
        for at, key, duration in events:
            assert 0 <= at < at + duration < frames
            self.holds.append((start + at, key, duration))
            edges[at].append((key, True))
            edges[at + duration].append((key, False))
        for elapsed in range(frames):
            for key, on in edges[elapsed]:
                (self.p.button_press if on else self.p.button_release)(key)
            self.advance(1)
            yield elapsed + 1

    def viewpoint(self):
        return self.m[self.ui:self.ui + 2]

    def order_guard(self):
        topology = self.lens.topology()
        # Solid cells below this tag can contain ore consumed during ordinary ticks.
        structures = bytes(cell if cell >= GALLERY_FLOOR else 0 for row in topology["cells"] for cell in row)
        buildings = bytes(topology["surface_buildings"])
        machine_sites = [[machine[key] for key in ("x", "y", "kind", "tier")]
                         for machine in self.lens.snapshot().machines]
        return dict(seed=self.state(intro.SEED), orders=self.state(intro.ORDERS),
                    lift_hp=self.m[self.sim + intro.LIFT_HP], cash=self.r("cash"),
                    turn=self.r("turn"), lease=self.r("active"), where=self.r("where"),
                    shaft=self.depth(), machines=machine_sites,
                    structures_sha256=sha256(structures + buildings).hexdigest())

    def command_underlay(self):
        """Read the world tiles and attributes under the expanded Command panel."""
        left, top, right, bottom = (bound // 8 for bound in PANEL_PHASE_BOUNDS[-1])
        return bytes(tile for bank in (0, 1) for row in range(top, bottom)
                     for tile in self.lens.panel_map(left, row, right - left, bank=bank))

    def command_transition(self, label, button, start_mode, end_mode, move):
        """Watch a Command transition while an overview direction is held."""
        before = self.ready_view()
        assert before["scale"] == 1 and self.m[self.ui + 5] == start_mode
        events = [(0, "right", 10), (4, button, 4)]
        guard = self.order_guard()
        start = self.p.frame_count
        phases = [(0, before["panel"])]
        reticles = [(0, before["reticle"])]
        for elapsed in self.held(events, 32):
            assert self.house(intro.PAGE) == intro.FIELD and self.m[self.request] == 1
            assert self.m[self.ui + 4] == ACTIVE
            assert self.m[self.ui + 5] in (start_mode, end_mode)
            assert self.m[0xff40] == 0xe3 and self.m[0xff4a:0xff4c] == [128, 7]
            self.oam()
            phase = self.lens.panel_phase()
            if phase != phases[-1][1]:
                phases.append((elapsed, phase))
            reticle = self.viewpoint()
            if reticle != reticles[-1][1]:
                reticles.append((elapsed, reticle))
        self.wait(self.settled_mine, 100)
        after = self.ready_view()
        x, y = before["reticle"]
        expected = [[x, y], [x + 1, y]] if move else [[x, y]]
        assert [cell for _, cell in reticles] == expected, (label, reticles)
        assert after["reticle"] == expected[-1]
        assert self.m[self.ui + 5] == end_mode and guard == self.order_guard()
        expected_phases = list(range(5)) if end_mode else [4, 0]
        assert [phase for _, phase in phases] == expected_phases, (label, phases)
        self.capture(label)
        self.commands.append(dict(name=label, start=start, buttons=events, phases=phases,
                                  reticles=reticles, before=before, after=after, guard=guard))

    def command_checks(self):
        self.goto(11, 8)
        underlay = self.command_underlay()
        assert len(underlay) == 288
        self.command_transition("open-command-held-right", "select", FIELD, DISPATCH, move=True)
        assert self.command_underlay() != underlay
        self.focus("PATENT BOOK")
        self.pair("patent-command", repeat="b")
        self.focus("MINE STATUS")
        self.action("a", STATUS)
        self.action("right", STATUS)
        self.action("right", STATUS)
        self.pair("fuel-status")
        self.action("b", DISPATCH)
        self.focus("ZOOM TO 3X")
        self.pair("scrolled-command-zoom")
        self.command_transition("close-command-held-right", "b", DISPATCH, FIELD, move=False)
        assert self.command_underlay() == underlay, "Command dismissal left stale map tiles or attributes"
        self.commands[-1]["restored_tile_and_attribute_bytes"] = len(underlay)
        self.chord_during_reveal()

    def chord_during_reveal(self):
        """Press the chord after Command starts opening, before it settles."""
        before = self.ready_view()
        guard = self.order_guard()
        assert before["scale"] == 1 and not before["panel"]
        select_frame = self.p.frame_count
        self.buttons.append((select_frame, "select"))
        self.p.button("select", delay=4)
        self.advance(5)
        self.wait(lambda: 0 < self.lens.panel_phase() < 4, 20)
        start = self.p.frame_count
        phase = self.lens.panel_phase()
        events = [(0, "a", 8), (0, "b", 8)]
        requests = [(0, before["scale"])]
        for elapsed in self.held(events, 65):
            assert self.house(intro.PAGE) == intro.FIELD and self.viewpoint() == before["reticle"]
            assert self.m[self.ui + 3:self.ui + 6] == [0, ACTIVE, DISPATCH]
            assert self.m[0xff40] in (0xe3, 0xe9) and self.m[0xff4a:0xff4c] == [128, 7]
            self.oam()
            scale = self.m[self.request]
            if scale != requests[-1][1]:
                requests.append((elapsed, scale))
        self.wait(self.settled_mine, 120)
        after = self.ready_view()
        assert [scale for _, scale in requests] == [1, 3]
        assert after["scale"] == 3 and after["panel"] == 4
        self.focus("MINE STATUS")
        assert guard == self.order_guard()
        self.capture("chord-during-command-reveal")
        self.reveal_switch = dict(select_frame=select_frame, chord_frame=start, phase_at_press=phase,
                                  buttons=events, requests=requests, before=before, after=after, guard=guard)
        self.switch("command-after-reveal")
        self.action("b")

    def mixed_switch(self, label, direction, delta, first, gap, direction_hold=12, chord_at=4):
        """Switch lenses with a real direction hold still down across A+B."""
        self.wait(self.settled_mine, 180)
        before = self.ready_view()
        target = 4 - before["scale"]
        guard = self.order_guard()
        second = "b" if first == "a" else "a"
        events = [(0, direction, direction_hold), (chord_at, first, 43),
                  (chord_at + gap, second, 6), (chord_at + 24, second, 4)]
        start = self.p.frame_count
        changes = [(0, before["reticle"])]
        requests = [(0, before["scale"])]
        prior_shutter = False
        shutter_frames = 0
        for elapsed in self.held(events, 110):
            assert self.house(intro.PAGE) == intro.FIELD, (label, elapsed, self.page)
            assert self.m[self.ui + 4:self.ui + 6] == [ACTIVE, FIELD], (label, elapsed)
            self.oam()
            lcd = self.m[0xff40]
            assert lcd in (0xe3, 0xe9) and self.m[0xff4a:0xff4c] == [128, 7]
            raw = self.p.screen.image.tobytes()
            hud_start = 160 * 128 * 4
            assert len(set(memoryview(raw).cast("I")[160 * 128:])) > 1, (label, elapsed, "HUD blank")
            if prior_shutter:
                assert sha256(raw[:hud_start]).hexdigest() == self.emblem, (label, elapsed, "shutter changed")
                shutter_frames += 1
            prior_shutter = lcd == 0xe9
            if changes[-1][1] != self.viewpoint():
                changes.append((elapsed, self.viewpoint()))
            if requests[-1][1] != self.m[self.request]:
                requests.append((elapsed, self.m[self.request]))
        self.wait(self.settled_mine, 180)
        after = self.ready_view()
        moves = changes[1:]
        assert moves and moves[0][0] < chord_at + gap, (label, changes)
        assert moves[-1][0] <= direction_hold, (label, changes)
        for (_, (x, y)), (_, cell) in zip(changes, moves):
            assert cell == [x + delta[0], y + delta[1]], (label, changes)
        if direction_hold > 14:
            assert len(moves) >= 3 and moves[1][0] - moves[0][0] >= 14, (label, changes)
            assert all(next_move[0] - move[0] >= 5 for move, next_move in zip(moves[1:], moves[2:])), (
                label, changes)
        else:
            assert len(moves) == 1, (label, changes)
        assert [scale for _, scale in requests] == [before["scale"], target], (label, requests)
        assert shutter_frames > 0
        assert after["scale"] == target and after["reticle"] == moves[-1][1]
        observed_guard = self.order_guard()
        assert guard == observed_guard, (label, guard, observed_guard)
        self.capture(label)
        self.mixed.append(dict(name=label, start=start, buttons=events, reticles=changes,
                               requests=requests, shutter_frames=shutter_frames,
                               before=before, after=after, guard=guard))

    def gallery_checks(self):
        self.mixed_switch("gallery-overview-held-down", "down", (0, 1), "a", 1)
        self.mixed_switch("gallery-detail-held-up", "up", (0, -1), "b", 1)
        self.mixed_switch("gallery-overview-repeating-right", "right", (1, 0), "b", 0,
                          direction_hold=42, chord_at=19)
        self.mixed_switch("gallery-detail-repeating-left", "left", (-1, 0), "a", 0,
                          direction_hold=42, chord_at=19)
        self.goto(11, 8)
        self.action("a", CONTEXT)
        self.focus("TUNNEL")
        self.action("a", CONFIRM_SITE)
        self.switch("tunnel-quote", repeat="a")
        self.action("start", CONFIRM_SITE, PAUSED)
        self.action("down", CONFIRM_SITE, PAUSED)
        self.switch("paused-tunnel-quote", held=56)
        self.action("start", CONFIRM_SITE)
        self.action("b", CONTEXT)
        self.action("b")

    def map_switch(self, label, page, first):
        self.check(page)
        fields = ("city", "ref", "anchor", "cursor", "tab", "leaf", "depth")
        def guard():
            return ([self.u(field) for field in fields],
                    [self.r(field) for field in ("focus", "where", "home", "turn", "cash")],
                    self.m[self.request:self.request + 4])

        start = self.p.frame_count
        before = guard()
        pixels = self.p.screen.image.tobytes()
        overlay = self.u("overlay")
        second = "a" if first == "b" else "b"
        events = [(0, first, 55), (1, second, 8), (20, second, 5), (42, second, 6)]
        changes = [(0, overlay)]
        windows = [(0, self.m[0xff4a])]
        for elapsed in self.held(events, 95):
            assert self.page == page and guard() == before, (label, elapsed, self.dump())
            if self.u("overlay") != changes[-1][1]:
                changes.append((elapsed, self.u("overlay")))
            window, wx = self.m[0xff4a:0xff4c]
            assert self.m[0xff40] & 0x80 and window in (0, 144) and wx == 7, (label, elapsed, window, wx)
            if window != windows[-1][1]:
                windows.append((elapsed, window))
            self.oam()
        self.check(page)
        assert [value for _, value in changes] == [overlay, 1 - overlay], (label, changes)
        assert [window for _, window in windows] == [0, 144, 0], (label, windows)
        changed_pixels = sum(a != b for a, b in zip(memoryview(pixels).cast("I"),
                                                   memoryview(self.p.screen.image.tobytes()).cast("I")))
        assert changed_pixels > 100, (label, changed_pixels)
        self.capture(label)
        self.maps.append(dict(name=label, start=start, page=page, buttons=events, changes=changes,
                              window=windows, changed_pixels=changed_pixels,
                              spot=dict(zip(fields, before[0])), realm=before[1], mine_request=before[2]))

    def map_checks(self):
        self.key("b", "MINE")
        self.desk()
        self.nav("WORLD")
        self.capture("atlas-before")
        self.map_switch("atlas-overlay", "WORLD", "b")
        self.map_switch("atlas-overlay-return", "WORLD", "a")
        self.back("DESK")
        self.travel(E["CITY"])
        self.check("TOWN")
        self.capture("city-before")
        self.map_switch("city-overlay", "TOWN", "a")
        self.map_switch("city-overlay-return", "TOWN", "b")


def main():
    if not __debug__:
        raise RuntimeError("Chord qualification requires Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    noi = rom.with_suffix(".noi")
    hashes = digest(rom), digest(noi)
    game = HoursChords(args.out, rom)
    try:
        game.opening()
        game.command_checks()
        game.gallery_checks()
        game.map_checks()
    except Exception as error:
        game.p.screen.image.save(args.out / "first-failure.png")
        failure = dict(frame=game.p.frame_count, error=str(error), page=game.page,
                       ui=game.m[game.ui:game.ui + 10], request=game.m[game.request:game.request + 4],
                       rom_sha256=hashes[0], symbols_sha256=hashes[1],
                       pad=sorted([(f, key, 4) for f, key in game.buttons] + game.holds))
        (args.out / "first-failure.json").write_text(json.dumps(failure, indent=2) + "\n")
        raise
    finally:
        report, _ = game.stop()
    assert hashes == (digest(rom), digest(noi))
    report.pop("hold_frames")
    report.update(passed=True, rom_sha256=hashes[0], symbols_sha256=hashes[1],
                  pyboy=version("pyboy"), seed="51A7", loan=2,
                  probe_sha256=digest(Path(__file__)),
                  overview_release_sampler="_hal_overview_hold_mask" in game.s,
                  method="Cold boot, pad inputs, LCD frame and read-only memory samples.",
                  pad_fields=["frame", "key", "held_frames"],
                  pad=sorted([(f, key, 4) for f, key in game.buttons] + game.holds),
                  mine_switches=game.cases, command_transitions=game.commands,
                  command_reveal_switch=game.reveal_switch, mixed_switches=game.mixed, map_switches=game.maps,
                  shutter_rgba_sha256=game.emblem)
    (args.out / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS {len(game.cases) + len(game.mixed) + 1} mine switches, {len(game.commands)} Command transitions, "
          f"{len(game.maps)} map toggles in {report['frames']} LCD frames")


if __name__ == "__main__":
    main()
