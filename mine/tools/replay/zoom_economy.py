#!/usr/bin/env python3
"""Qualify exact-cartridge economy equivalence across 1×, 3× and mixed pad runs."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from struct import unpack

from native import (
    ACTIVE, BUILD, BUILD_ACTIONS, CONFIRM_BUILD, CONFIRM_REPAIR, CONFIRM_SITE, CONFIRM_TECH,
    CONTEXT, DISPATCH, FIELD, GALLERY_FLOOR, LAYOUT_SIZE, MAX_MACHINES, MINE, RAIL_MASK,
    STRUCTURE_MASK, TECH, WORLD_HEIGHT, WORLD_WIDTH, Replay, digest, require, site_lit, symbols,
)
from stress import choose_seed


ZOOM = "_mine_zoom_telemetry"
ZOOM_REQUEST = "_mine_zoom_request"
DISPLAY_SERIAL = "_mine_view_serial"
OVERVIEW, DETAIL = 1, 3
DRILL, RAIL, TURRET, ARC, SINK, TUNNEL, LAMP = (
    BUILD_ACTIONS.index(label) for label in ("DRILL", "RAIL", "TURRET", "ARC TURRET", "SINK", "TUNNEL", "LAMP")
)
STARTER = (7, 8)
RESERVE = 24
SIM_SIZE = LAYOUT_SIZE + 2 + MAX_MACHINES
ORDER_PANELS = (CONTEXT, BUILD, TECH, CONFIRM_SITE, CONFIRM_BUILD, CONFIRM_TECH, CONFIRM_REPAIR)


def json_write(path, payload):
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


class EconomyReplay(Replay):
    def __init__(self, rom, noi, out, lane):
        super().__init__(rom, noi, out)
        self.lane = lane
        self.scale = OVERVIEW
        self.observations = []
        self.transactions = []
        self.view_changes = []
        self.ticks = []

    def observe_camera(self):
        # View readback below uses its own layout and both hardware axes.
        return

    def state_hash(self):
        state = b"".join(bytes(self.read(label, size)) for label, size in (
            ("_mine_sim", SIM_SIZE), ("_world_terrain_cells", WORLD_HEIGHT * WORLD_WIDTH),
            ("_world_shaft_depth", 1), ("_world_surface_buildings", WORLD_WIDTH),
        ))
        return sha256(state).hexdigest()

    def observe(self, state):
        prior = self.previous
        self.previous = state
        mine = state.mine
        cargo = mine["crane_load"] + mine["truck_load"] + state.lift["load"]
        cargo += sum(cart["load"] for cart in state.carts)
        cargo += sum(machine["ore"] for machine in state.machines)
        require(mine["extracted"] == mine["sold"] + cargo, f"ore imbalance at tick {mine['tick']}")
        starting_cash = 44 if state.ui["session"] else 0
        require(starting_cash + mine["revenue"] + mine["salvage"] ==
                mine["cash"] + mine["spent"] + mine["fuel_paid"] + mine["wages_paid"],
                f"cash imbalance at tick {mine['tick']}")
        if not prior or prior.ui["session"] != state.ui["session"] or prior.mine["tick"] != mine["tick"]:
            if prior and prior.ui["session"] == state.ui["session"]:
                require(prior.mine["tick"] + 1 == mine["tick"], f"missed tick {prior.mine['tick'] + 1}")
            self.ticks.append({"session": state.ui["session"], "tick": mine["tick"],
                               "canonical_sha256": self.state_hash()})

    def tap(self, button, label=None, measure=False, on_settle=None):
        # Native menus can be decoded from their backed VRAM. Pixel measurements
        # live in the separate visual replay and do not affect this pad schedule.
        before = self.previous
        is_transaction = (button == "a" and before and before.ui["mode"] == ACTIVE and
                          before.ui["interaction"] in ORDER_PANELS)
        if not is_transaction:
            return super().tap(button, label, on_settle=on_settle)
        before_identity = self.state_hash()

        def record():
            after = self.previous
            self.transactions.append({
                "case": self.case, "label": label, "frame": self.frame,
                "canonical": {"site": self.site(), "before_tick": before.mine["tick"],
                              "after_tick": after.mine["tick"], "before_sha256": before_identity,
                              "after_sha256": self.state_hash(), "interaction": after.ui["interaction"],
                              "refusal_reason": after.ui["last_reason"]},
            })
            if on_settle:
                on_settle()

        return super().tap(button, label, on_settle=record)

    def view(self):
        if ZOOM not in self.labels:
            return None  # Only the historical 1× development smoke uses this path.
        layout, scale, x, y, scx, scy, rx, ry, hud, panel, tick, generation, reason = unpack(
            "<BBHHBBBBBBHBB", bytes(self.read(ZOOM, 16)))
        require(layout == 1, f"unsupported zoom telemetry layout {layout}")
        return {"scale": scale, "x": x, "y": y, "scx": scx, "scy": scy,
                "reticle": [rx, ry], "hud": hud, "panel": panel, "tick": tick,
                "generation": generation, "fallback_reason": reason}

    def site(self):
        return [self.previous.ui[key] for key in ("x", "y")]

    def panel_map(self, x, y, count=1, bank=0):
        if not count:
            return []
        row = (self.boy.memory[0xFF42] // 8 + y) & 31
        column = (self.boy.memory[0xFF43] // 8 + x) & 31
        address = 0x9800 + row * 32
        first = min(count, 32 - column)
        tiles = self.boy.memory[bank, address + column:address + column + first]
        if first < count:
            tiles.extend(self.boy.memory[bank, address:address + count - first])
        return tiles

    def settled_view(self, scale):
        if ZOOM not in self.labels:
            require(scale == OVERVIEW, "detail is unavailable")
            if not self.ready():
                self.settle()
            return None
        for _ in range(180):
            view = self.view() if self.ready() else None
            if view and view["scale"] == scale and view["reticle"] == self.site() and (
                    view["tick"] == self.previous.mine["tick"] and view["hud"] == 128 and
                    view["panel"] == self.panel_phase() and not view["fallback_reason"] and
                    view["scx"] == self.boy.memory[0xFF43] and view["scy"] == self.boy.memory[0xFF42] and
                    view["hud"] == self.boy.memory[0xFF4A]):
                serial = self.read(ZOOM_REQUEST, 4)[3]
                if serial and self.read(DISPLAY_SERIAL, 1)[0] == serial:
                    return view
            self.frame_advance()
        raise AssertionError(f"{scale}× did not settle at {self.site()} in {self.case}: {self.view()}")

    def exact_tick(self, tick):
        state = self.until_tick(tick)
        require(state.mine["tick"] == tick, f"{self.case} missed its logical tick {tick}")
        self.settled_view(self.scale)
        require(self.previous.mine["tick"] == tick, f"view settlement crossed logical tick {tick}")
        return self.previous

    def checkpoint(self, label, **details):
        view = self.settled_view(self.scale)
        state = self.previous
        self.observations.append({
            "label": label, "case": self.case, "frame": self.frame, "view": view,
            "canonical": {"site": self.site(), "session": state.ui["session"],
                          "sha256": self.state_hash(), "world": self.topology(),
                          "mine": state.mine, "machines": state.machines, "carts": state.carts,
                          "lift": state.lift, "enemies": state.enemies, **details},
        })
        return state

    def switch_scale(self, scale, from_office=False):
        site = self.site()
        before = self.state_hash()
        tick = self.previous.mine["tick"]
        prior = self.settled_view(self.scale)
        start = self.frame
        if not from_office:
            self.open_panel("select", DISPATCH, "open Mine Office to change projection")
        self.choose(f"ZOOM TO {scale}X", choices=5)

        def check_request():
            require(self.site() == site and self.previous.mine["tick"] == tick and self.state_hash() == before,
                    "zoom request changed the site, tick or canonical mine state")

        result = self.tap("a", f"select {scale}× at {site}", on_settle=check_request)
        require(result.ui["interaction"] == FIELD, "zoom selection did not return to the field")
        view = self.settled_view(scale)
        require(self.site() == site, "settled scale switch moved the reticle")
        presented = self.state_hash()
        expected = before if view["tick"] == tick else self.ticks[-1]["canonical_sha256"]
        require(presented == expected, "scale latch changed the canonical mine state")
        require(prior["generation"] != view["generation"], "view generation did not advance on a scale switch")
        self.scale = scale
        self.view_changes.append({"case": self.case, "start_frame": start, "frame": self.frame,
                                  "before": prior, "after": view, "request_canonical_sha256": before,
                                  "presented_canonical_sha256": presented})

    def mixed_scale(self, scale):
        target = self.previous.mine["tick"] + 3
        if self.lane == "mixed":
            self.switch_scale(scale)
        self.exact_tick(target)

    def begin(self, case, seed):
        self.case = case
        if self.previous is None:
            self.enter_field()
        if self.previous.mine["seed"] != seed or self.previous.mine["tick"]:
            choose_seed(self, seed)
        self.scale = OVERVIEW
        self.exact_tick(0)
        self.checkpoint("shift initialization")
        if self.lane == "detail":
            self.switch_scale(DETAIL)
        self.exact_tick(3)
        self.checkpoint("shift opening")

    def follow(self, axis, coordinate):
        current = self.previous.ui[axis]
        step = 1 if coordinate > current else -1
        backward, forward = ("left", "right") if axis == "x" else ("up", "down")
        button = forward if step == 1 else backward
        for destination in range(current + step, coordinate + step, step):
            self.tap(button, f"move selection to {axis}={destination}")
            self.settled_view(self.scale)
            require(self.previous.ui[axis] == destination,
                    f"{button} did not move exactly one logical cell to {axis}={destination}")

    def at_site(self, x, y):
        # Give every lane the same logical order time. The reticle may take
        # different LCD frame counts to travel and settle in the two views.
        cx, cy = self.site()
        distance = abs(x - cx) + abs(y - cy)
        target = self.previous.mine["tick"] + 4 + distance
        self.follow("x", x)
        self.follow("y", y)
        self.exact_tick(target)
        return target

    def wait_for(self, predicate, label, limit=12000):
        state = self.advance(lambda state: self.ready() and predicate(state), limit, label)
        self.exact_tick(state.mine["tick"])
        require(predicate(self.previous), f"{label} disappeared during presentation")
        return self.previous

    def fund(self, price):
        return self.wait_for(lambda state: not state.mine["debt"] and state.mine["cash"] >= RESERVE + price,
                             f"${price} investable cash")

    def stock(self, x, y):
        cell = self.boy.memory[self.labels["_world_terrain_cells"] + (y + 1) * WORLD_WIDTH + x]
        return cell if cell < GALLERY_FLOOR else 0

    def order(self, x, y, kind, price=None, refusal=None, cancel=False):
        if price is not None:
            self.fund(price)
        tick = self.at_site(x, y)
        label = BUILD_ACTIONS[kind]
        self.checkpoint(f"before {label}", action={"target": [x, y], "kind": kind})
        self.build(kind, price=price, refusal=refusal, cancel=cancel)
        order = self.orders[-1]
        require(order["tick"] == tick, f"{label} was issued outside its matched logical tick")
        self.exact_tick(tick + 2)
        self.checkpoint(f"after {label}", order={key: value for key, value in order.items()
                                                if key not in ("frame", "commit_frame")})

    def buy(self, index, bit=None, price=None):
        if price is not None:
            self.fund(price)
        tick = self.exact_tick(self.previous.mine["tick"] + 1).mine["tick"]
        state = self.checkpoint("before research", research=index)
        world = self.topology()
        self.research(index, bit=bit, price=price, refusal=price is None)
        if price is None:
            self.no_order_effect(state, world, "locked research")
        self.exact_tick(tick + 2)
        self.checkpoint("after research", research=index)

    def repair_site(self, x, y):
        tick = self.at_site(x, y)
        self.checkpoint("before repair")
        self.repair(x, y)
        self.exact_tick(tick + 2)
        self.checkpoint("after repair")

    def retire(self, price, refusal=False):
        require(self.site() == list(STARTER), "retirement fixture moved away from its drill")
        self.open_panel("a", CONTEXT, "open starter drill orders")
        self.choose("SELL DRILL", choices=6)
        before = self.checkpoint("before retirement decision")
        world = self.topology()
        review = self.tap("a", "review retiring the starter drill")
        self.no_order_effect(before, world, "retirement review")
        if refusal:
            require(review.ui["interaction"] == CONTEXT and review.ui["last_reason"] == 21 and
                    any("WAIT FOR ORE HAULAGE" in line for line in self.menu_text()),
                    "retirement must refuse an exhausted drill with outstanding freight")
            self.checkpoint("retirement refused", reason=21)
            self.close_menus()
            return
        require(review.ui["interaction"] == CONFIRM_SITE and self.read_menu(0) == "SELL DRILL?" and
                any("PROCEEDS +$" + str(price) in " ".join(line.split()) for line in self.menu_text()),
                f"retirement did not quote ${price}: {self.menu_text()}")
        settled = []
        result = self.tap("a", "retire the exhausted starter drill",
                          on_settle=lambda: settled.append(self.topology()))
        require(result.ui["interaction"] == FIELD and not result.machine(*STARTER) and
                result.mine["machine_count"] == before.mine["machine_count"] - 1 and
                result.mine["salvage"] == before.mine["salvage"] + price and
                result.mine["cash"] == before.mine["cash"] + price and
                all(result.mine[key] == before.mine[key] for key in ("sold", "revenue", "spent")),
                "retirement removed the wrong machine or miscredited its proceeds")
        x, y = STARTER
        world["cells"][y][x] &= ~STRUCTURE_MASK
        require(settled[0]["cells"] == world["cells"], "retirement changed the retained track or another cell")
        self.exact_tick(before.mine["tick"] + 2)
        self.checkpoint("retirement paid", salvage=price)

    def record(self, failure):
        if self.steps:
            self.steps[-1]["frames"] = self.frame - self.steps[-1]["frame"]
        json_write(self.out / "economy-pad-replay.json", {
            "lane": self.lane, "first_failure": failure, "steps": self.steps, "frames": self.frame,
            "ticks": self.ticks, "checkpoints": self.observations, "view_changes": self.view_changes,
            "transactions": self.transactions,
        })


def first_sale_after_cart(replay, office_open):
    if office_open:
        if replay.lane == "mixed":
            replay.switch_scale(DETAIL, from_office=True)
        else:
            replay.close_menus()
    stages = (
        ("ascending lift", lambda state: (state.lift["load"] == 6 and state.lift["tier"] == 1 and
                                          state.lift["y"] > 4)),
        ("crane transfer", lambda state: state.mine["crane_load"] > 0),
        ("docked truck", lambda state: (state.mine["truck_load"] == 6 and state.mine["truck_tier"] == 1 and
                                        not state.mine["truck_away"])),
    )
    for label, condition in stages:
        state = replay.wait_for(condition, label)
        require(not state.mine["sold"] and not state.mine["revenue"], f"truck paid before {label}")
        require(not any(cart["load"] for cart in state.carts) and
                state.lift["load"] + state.mine["crane_load"] + state.mine["truck_load"] == 6,
                f"first cargo changed holders incorrectly at {label}")
        if label == "crane transfer":
            require(not state.lift["load"] and state.mine["crane_tier"] == 1 and
                    (not state.mine["truck_load"] or state.mine["truck_tier"] == 1),
                    "surface transfer changed the lift's grade-one cargo")
        replay.checkpoint(label)
        if label == "ascending lift":
            replay.open_panel("select", DISPATCH, "pause the loaded lift in Mine Office")
            if replay.lane == "mixed":
                replay.switch_scale(OVERVIEW, from_office=True)
            else:
                replay.close_menus()
    state = replay.wait_for(lambda state: state.mine["sold"] > 0, "starter truck sale")
    require(state.mine["sold"] == 6 and state.mine["revenue"] == 30 and
            state.mine["truck_away"] == 1 and state.mine["truck_load"] == 0,
            "first sale must be six grade-one units credited on truck departure")
    replay.checkpoint("first physical sale")


def verify_loaded_recovery(replay, path, first_checkpoint, save_frame, scale):
    restored = EconomyReplay(replay.rom, replay.noi, replay.out / "loaded-recovery", replay.lane)
    failure = None
    try:
        with path.open("rb") as state:
            restored.boy.load_state(state)
        restored.case = replay.case
        restored.frame = save_frame
        restored.scale = scale
        require(restored.ready(), "loaded emulator checkpoint was not saved at a settled boundary")
        restored.observe(restored.snapshot())
        require(restored.previous.ui["interaction"] == DISPATCH and
                any(cart["load"] for cart in restored.previous.carts), "restored checkpoint lost the loaded cart")
        restored.checkpoint("loaded cart in Mine Office")
        first_sale_after_cart(restored, office_open=True)
        expected = [sample["canonical"] for sample in replay.observations[first_checkpoint:]]
        actual = [sample["canonical"] for sample in restored.observations]
        require(actual == expected, "loaded save restoration changed canonical handoffs or sale")
        start_tick = expected[0]["mine"]["tick"]
        require(restored.ticks == [record for record in replay.ticks if record["tick"] >= start_tick],
                "loaded save restoration changed the per-tick freight state")
        json_write(restored.out / "loaded-recovery.json", {
            "result": "pass", "snapshot_sha256": digest(path), "initial_frame": save_frame,
            "matching_checkpoints": len(expected), "matching_ticks": len(restored.ticks),
            "rom_sha256": digest(replay.rom),
            "noi_sha256": digest(replay.noi),
        })
    except Exception as error:
        failure = str(error)
        raise
    finally:
        restored.record(failure)
        restored.boy.stop(save=False)


def starter_freight(replay, restore=False):
    replay.begin("starter freight", 0x51A7)
    replay.at_site(8, 8)
    replay.wait_for(lambda state: state.machine(*STARTER)["ore"] > 0, "starter drill buffer")
    replay.checkpoint("starter drill buffer")
    replay.wait_for(lambda state: any(cart["load"] == 6 and cart["x"] != 10 for cart in state.carts),
                    "starter cart loaded")
    replay.exact_tick(replay.previous.mine["tick"] + 1)
    replay.open_panel("select", DISPATCH, "pause the loaded cart in Mine Office")
    loaded = [cart for cart in replay.previous.carts if cart["load"]]
    require(len(loaded) == 1 and loaded[0]["load"] == 6 and loaded[0]["tier"] == 1 and
            [loaded[0][key] for key in ("x", "y")] == replay.site(),
            "loaded cart did not remain at the surveyed drill dock")
    first_checkpoint = len(replay.observations)
    replay.checkpoint("loaded cart in Mine Office")
    save_frame = replay.frame
    scale = replay.scale
    path = replay.out / "loaded-cart.pyboy-state"
    if restore:
        with path.open("wb") as save:
            replay.boy.save_state(save)
    first_sale_after_cart(replay, office_open=True)
    if restore:
        verify_loaded_recovery(replay, path, first_checkpoint, save_frame, scale)


def expansion(replay):
    replay.case = "excavation, lighting, routes and repair"
    replay.order(10, 8, SINK, 8, cancel=True)
    replay.order(10, 8, SINK, 8)
    replay.mixed_scale(DETAIL)
    replay.order(11, 8, TUNNEL, 2)
    replay.order(11, 8, RAIL, refusal=(15, "NEEDS A LAMP"))
    replay.order(12, 8, TUNNEL, 2)
    replay.order(11, 8, LAMP, 3)
    require(site_lit(replay.topology(), 12, 8), "second east pad did not inherit lighting")
    replay.order(12, 8, DRILL, refusal=(10, "NEEDS ROUTE"))
    replay.order(11, 8, RAIL, 4)
    replay.order(12, 8, DRILL, 12)
    require(replay.previous.machine(12, 8)["connected"], "east drill did not connect to the shaft")
    replay.wait_for(lambda state: state.machine(12, 8)["hp"] < state.machine(12, 8)["max_hp"],
                    "damage to east drill")
    replay.repair_site(12, 8)
    replay.mixed_scale(OVERVIEW)
    replay.order(10, 12, SINK, 9)
    replay.order(11, 16, TUNNEL, 3)
    replay.order(11, 14, TUNNEL, refusal=(19, "NEEDS ROCK BELOW"))


def arc_and_retirement(replay):
    replay.begin("collision, Arc footprint and retirement", 3)
    replay.buy(3)
    replay.buy(1, 1, 24)
    replay.order(*STARTER, RAIL, 4)
    replay.order(8, 8, TURRET, 16)
    replay.buy(3, 2, 28)
    replay.order(8, 8, ARC, refusal=(5, "OCCUPIED"))
    replay.mixed_scale(DETAIL)
    replay.at_site(*STARTER)
    replay.wait_for(lambda state: not replay.stock(*STARTER) and
                    (state.machine(*STARTER)["ore"] or state.carts[0]["phase"]),
                    "exhausted starter drill with outstanding haulage")
    replay.retire(6, refusal=True)
    replay.wait_for(lambda state: state.mine["sold"] == 48, "all starter ore sold")
    replay.retire(6)
    replay.order(8, 8, ARC, 18)
    row = replay.topology()["cells"][8]
    require(row[8] & STRUCTURE_MASK == 5 and row[7] & STRUCTURE_MASK == 6 and
            all(row[x] & RAIL_MASK == 8 for x in (7, 8)) and site_lit(replay.topology(), 7, 8),
            "Arc or capacitor failed to preserve shared rail and lighting")
    replay.checkpoint("Arc and capacitor share lit track")


def run_lane(rom, noi, out, lane):
    replay = EconomyReplay(rom, noi, out, lane)
    failure = None
    try:
        starter_freight(replay, restore=lane == "mixed")
        expansion(replay)
        arc_and_retirement(replay)
        return replay.observations, replay.transactions, replay.ticks
    except Exception as error:
        failure = f"{replay.case}, LCD frame {replay.frame}: {error}"
        raise AssertionError(f"{lane}: {failure}") from error
    finally:
        replay.record(failure)
        replay.boy.stop(save=False)


def equivalent(reference, candidate, lane, sample_type):
    require(len(reference) == len(candidate), f"{lane} recorded different numbers of matched checkpoints")
    for expected, actual in zip(reference, candidate):
        require((expected["case"], expected["label"]) == (actual["case"], actual["label"]),
                f"{lane} changed the order of logical actions")
        require(expected["canonical"] == actual["canonical"],
                f"{lane} {sample_type} differs from 1× at {actual['case']}: {actual['label']}")


def equivalent_ticks(reference, candidate, lane):
    require(len(reference) == len(candidate), f"{lane} recorded different numbers of settled ticks")
    for expected, actual in zip(reference, candidate):
        require(expected == actual, f"{lane} differs from the 1× state at session {actual['session']}, "
                                    f"tick {actual['tick']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--noi", type=Path, help="defaults to the .noi adjacent to --rom")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/zoom-economy")
    args = parser.parse_args()
    noi = args.noi or args.rom.with_suffix(".noi")
    require(digest(args.rom) == args.expected_sha256, "ROM hash differs from the exact qualification candidate")
    require(digest(noi) == args.expected_noi_sha256, "NOI hash differs from the exact qualification candidate")
    labels = symbols(noi)
    require({ZOOM, ZOOM_REQUEST, DISPLAY_SERIAL, "_mine_frame_settled", "_world_surface_buildings",
             "_sim_retire_drill"} <= labels.keys(),
            "qualification requires the integrated zoom layout and current economy symbols")
    args.out.mkdir(parents=True, exist_ok=True)
    require(not any(args.out.iterdir()), f"use an empty evidence directory: {args.out}")
    report = {"rom": {"file": str(args.rom), "sha256": args.expected_sha256},
              "noi": {"file": str(noi), "sha256": args.expected_noi_sha256},
              "pyboy": version("pyboy"), "driver_sha256": digest(Path(__file__)), "lanes": {}}
    try:
        reference, reference_transactions, reference_ticks = run_lane(args.rom, noi, args.out / "overview", "overview")
        report["lanes"]["overview"] = {"checkpoints": len(reference), "ticks": len(reference_ticks),
                                       "transactions": len(reference_transactions)}
        for lane in ("detail", "mixed"):
            checkpoints, transactions, ticks = run_lane(args.rom, noi, args.out / lane, lane)
            equivalent(reference, checkpoints, lane, "checkpoint")
            equivalent(reference_transactions, transactions, lane, "transaction")
            equivalent_ticks(reference_ticks, ticks, lane)
            report["lanes"][lane] = {"checkpoints": len(checkpoints), "ticks": len(ticks),
                                      "transactions": len(transactions)}
        report["result"] = "pass"
    except Exception as error:
        report.update(result="fail", first_failure=str(error))
        raise
    finally:
        json_write(args.out / "zoom-economy.json", report)


if __name__ == "__main__":
    main()
