#!/usr/bin/env python3
"""Measure a full registry while workers, three threats and freight share a view."""

import argparse
from collections import defaultdict
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "crowding"), str(ROOT / "actors")]
from replay import LCD, SURFACE_ORDER, artwork, capture, depiction

DRILL = (7, 8)
SECOND_DRILL = (5, 8)
GUARD = (4, 8)
TRACK_GUARD = (6, 8)
NEAR = ((2, 8), (3, 8), GUARD, SECOND_DRILL, TRACK_GUARD, DRILL, (8, 8), (9, 8), (10, 8))
YARD = tuple((x, 4) for x in SURFACE_ORDER)
BOILER = (8, 4)
CRANE = (11, 4)


def load_actor_probe():
    spec = importlib.util.spec_from_file_location("native_actor_probe", ROOT / "actors" / "replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def contents(game, view):
    """Read the displayed detail map and both native lease bitsets."""
    if view["scale"] != 3:
        return None, {}
    m = game.m
    fields = game.lens.rom_span
    offset = int.from_bytes(fields("_mine_zoom_bg_patterns_offset", 2), "little")
    capacity = int.from_bytes(fields("_mine_zoom_bg_slot_count", 2), "little")
    assert capacity == 350 and offset == 0x520
    base = game.s["_mine_zoom_cache"]
    tags_end = base + offset + 2*capacity
    stride = (capacity + 7)//8
    pin_sets = []
    for plane in range(2):
        ptr = tags_end + stride*plane
        raw = m[1, ptr:ptr + stride]
        pin_sets.append({i for i in range(capacity) if raw[i//8] & (1 << (i % 8))})
    bg = {}
    for y in range(view["y"]//8, view["y"]//8 + 16):
        for x in range(view["x"]//8, view["x"]//8 + 20):
            addr = 0x9800 + 32*(y % 32) + x % 32
            tile, attr = m[0, addr], m[1, addr]
            if attr & 8:
                assert tile >= 160, (x, y, tile, attr)
                slot = tile + 94
            else:
                assert tile not in (61, 62), (x, y, tile, attr)
                slot = tile - (2 if tile > 62 else 0)
            ptr = base + offset + 2*slot
            key = int.from_bytes(bytes(m[1, ptr:ptr+2]), "little")
            assert 0 <= key < 2016, (x, y, tile, attr, slot, key)
            bg[x, y] = (slot, key)
    live = {slot for slot, _ in bg.values()}
    assert any(live <= pins for pins in pin_sets)
    obj_slots = {tile for _, _, _, tile, attr, _, _ in LCD(game, view).oam if attr & 8}
    assert all(tile < 64 for tile in obj_slots)
    return dict(bg_live=len(live), bg_leases=[len(pins) for pins in pin_sets],
                bg_capacity=capacity, obj_live=len(obj_slots), obj_capacity=64), bg


def visible(view, site):
    size = view["scale"]*8
    x, y = site
    return 0 <= x*size - view["x"] <= 160-size and 0 <= y*size - view["y"] <= 128-size


def take(game, name, sites, art, require_combat=False):
    game.wait(game.settled_mine, 180)
    view = game.lens.view()
    state = game.lens.snapshot()
    assert not view["fallback_reason"] and not view["panel"] and view["hud"] == 128
    assert view["reticle"] == [state.ui["x"], state.ui["y"]]
    game.lens.previous = state
    hud = game.lens.verify_hud()
    scan = LCD(game, view)
    assert any(item[5] == 24 for item in scan.oam), ("cursor", name, scan.oam)
    lease, keys = contents(game, view)
    detail = view["scale"] == 3
    observed = defaultdict(dict)
    for enemy in state.enemies:
        kind = enemy["kind"]
        if not kind:
            continue
        if kind < 4:
            tags = {18, 19, 20, 21} if kind == 1 else ({37, 38} if kind == 2 else {39, 40})
            observed[kind]["pieces"] = sum(item[5] in tags for item in scan.oam)
        else:
            for narrow in ((True, False) if detail and kind >= 6 else (False,)):
                for left in (False, True):
                    cut = art.match(scan, enemy, art.atlas, left=left, narrow=narrow)
                    if cut:
                        observed[kind] = cut
                        break
                if observed[kind]:
                    break
    if require_combat:
        assert set(observed) == {1, 6, 7}, (name, state.enemies)
        assert all(cut.get("pieces", 0) for cut in observed.values()), (name, observed, view)
        if detail:
            assert all(observed[kind]["narrow"] for kind in (6, 7)), (name, observed)
    frame, cells = capture(game, name, [site for site in sites if visible(view, site)])
    assert len(frame["oam"]) <= 40 and frame["peak_scanline"] <= 10
    frame["actors"] = dict(observed)
    frame["enemies"] = state.enemies
    frame["leases"] = lease
    frame["hud_text"] = hud
    frame["bg_keys"] = {
        f"{x},{y}": [keys[x*3+u, y*3+v][1] for v in range(3) for u in range(3)]
        for x,y in cells if detail
    }
    return frame, cells


def move_hand(game, order, other=None, hire=False):
    from playtest import E
    assert game.pad("select") == 9
    game.focus("CREW REGISTER")
    game.key("a", "CREWS")
    prefix = E["HOME_PIT"] << 6
    if hire:
        game.act("CREW", prefix | 48)
    game.tab(1)
    if other is not None:
        game.act("CREW", prefix | (24 + other))
    game.act("CREW", prefix | order)
    game.back("field")
    assert game.pad("b") == 0


def prepare(game):
    game.launch()
    game.enter()
    game.m[game.sim:game.sim + 2] = list((800).to_bytes(2, "little"))
    for x in SURFACE_ORDER:
        game.buy("TURRET", x, 4)
    for x in range(6,1,-1):
        game.buy("TUNNEL", x, 8)
        if x in (3,5):
            game.buy("LAMP", x, 8)
    for x in (7,6):
        game.buy("RAIL", x, 8)
    game.buy("DRILL", *SECOND_DRILL)
    for x in (6,4,3,2):
        game.buy("TURRET", x, 8)
    machines = game.lens.snapshot().machines
    assert len(machines) == 24
    slots = {(m["x"], m["y"]): n for n,m in enumerate(machines)}
    game.key("b", "MINE")
    game.nav("WORKS")
    game.act("WITHDRAW")
    game.enter()
    move_hand(game, slots[GUARD], hire=True)
    return slots


def restage(game, cart_address, enemy_address, slots):
    """Start in walking phase and use actual native ticks to render the setup."""
    rivals = [(5, 8, 6, 13, 32, 2, slots[DRILL]),
              (7, 8, 1, 6, 32, 2, slots[DRILL]),
              (8, 8, 7, 19, 32, 2, slots[DRILL])]
    flat = [byte for rival in rivals for byte in rival]
    game.m[enemy_address:enemy_address+len(flat)] = flat
    game.m[cart_address:cart_address+7] = [7,8,2,0,3,0x3f,slots[SECOND_DRILL]]
    tick = game.lens.snapshot().mine["tick"]
    game.tick(tick+1)
    return rivals


def compare_key(shot, site):
    return shot["bg_keys"][f"{site[0]},{site[1]}"]


def stress(game, art, cart_address, enemy_address):
    slots = prepare(game)
    transitions = []

    def lens():
        before = game.lens.view()
        start = game.p.frame_count
        game.zoom()
        after = game.lens.view()
        assert after["reticle"] == before["reticle"] and not after["fallback_reason"]
        transitions.append(dict(scale_from=before["scale"], scale_to=after["scale"],
                                frames=game.p.frame_count-start, tick=after["tick"]))

    game.goto(7, 8)
    overview_ref, base_small = take(game, "controls-1x", NEAR, art)
    lens()
    detail_ref, _ = take(game, "controls-3x", NEAR, art)
    lens()
    assert base_small[GUARD]["tiles"][0][0] == 141
    assert base_small[DRILL]["tiles"][0][0] == 131

    injected = restage(game, cart_address, enemy_address, slots)
    overview, small = take(game, "crowd-1x", YARD + (BOILER, CRANE) + NEAR, art, True)
    lens()
    detail, large = take(game, "crowd-3x", NEAR, art, True)
    assert (overview["simulation_sha256"], overview["world_sha256"]) == (
        detail["simulation_sha256"], detail["world_sha256"])
    assert len(overview["machines"]) == len(detail["machines"]) == 24
    assert small[GUARD]["tiles"][0][0] == 141 and small[DRILL]["tiles"][0][0] == 131
    assert all(small[site]["tiles"][0][0] >= 128 for site in YARD + NEAR[:6])
    assert small[BOILER]["tiles"][0][0] == 48 and small[CRANE]["tiles"][0][0] == 152
    assert not artwork(small[DRILL], {4,5,6,7}) and artwork(small[DRILL], {9})
    guard_keys = compare_key(detail, GUARD)[:6]
    assert set(guard_keys) & art.guards
    assert set(compare_key(detail, DRILL)[:6]) & art.drillers
    assert set(compare_key(detail, SECOND_DRILL)[:6]) - art.drillers
    assert compare_key(detail, DRILL)[6:] != compare_key(detail_ref, DRILL)[6:]
    assert artwork(large[SECOND_DRILL], {57})

    # A regular step moves the fungus to the rail tower. The fixture only
    # exhausts its waiting timer. Native pathfinding supplies the new position.
    game.m[enemy_address+4] = 1
    game.until(lambda s: s.enemies[0]["x"] == 6, 7)
    moved, moved_cells = take(game, "giant-step-3x", NEAR, art, True)
    assert moved["actors"][6]["box"][0] - detail["actors"][6]["box"][0] == 24
    assert artwork(moved_cells[TRACK_GUARD], {57})
    assert len(set(depiction(moved_cells[TRACK_GUARD]))) >= 6

    edges = []
    for x in (4,0,8,13,19,7):
        game.goto(x, 8)
        edge, _ = take(game, f"pan-{x:02d}-3x", NEAR, art)
        edges.append(edge)
    assert edges[1]["view"]["x"] == 0 and edges[4]["view"]["x"] == 320
    assert edges[1]["actors"][6]["box"][0] < 160 < edges[1]["actors"][6]["box"][2]
    assert not any(cut.get("pieces") for cut in edges[4]["actors"].values())
    lens()
    restored, restored_cells = take(game, "return-1x", YARD + NEAR, art)
    assert len(restored["machines"]) == 24
    assert all(restored_cells[site]["tiles"][0][0] >= 128 for site in YARD + NEAR[:6])
    assert (restored["simulation_sha256"],restored["world_sha256"]) == (
        edges[-1]["simulation_sha256"], edges[-1]["world_sha256"])

    # Relieve and reassign through the normal menu. Use the conserved slot
    # identity, then exhaust ore stock and let the actual freight retire.
    move_hand(game, slots[TRACK_GUARD], other=slots[GUARD])
    game.goto(7, 8)
    after_post, transfer = take(game, "post-transfer-1x", NEAR, art)
    assert transfer[GUARD]["tiles"][0][0] == 140 and transfer[TRACK_GUARD]["tiles"][0][0] == 143
    visible_crew = sum(a != b and oa is None and ob is None for a,b,oa,ob in zip(
        small[GUARD]["pixels"], transfer[GUARD]["pixels"], small[GUARD]["owner"], transfer[GUARD]["owner"]))
    assert visible_crew
    game.m[game.s["_world_terrain_cells"] + 9*20 + DRILL[0]] = 0
    game.until(lambda s: not s.machine(*DRILL)["ore"] and not any(
        c["phase"] and c["target"] == slots[DRILL] for c in s.carts), 100)
    game.retire(*DRILL)
    game.goto(7, 8)
    retired1, final_small = take(game, "after-sale-1x", NEAR, art)
    assert len(retired1["machines"]) == 23 and final_small[DRILL]["tiles"][0][0] < 128
    assert final_small[TRACK_GUARD]["tiles"][0][0] == 143
    lens()
    retired3, _ = take(game, "after-sale-3x", NEAR, art)
    assert len(retired3["machines"]) == 23
    assert compare_key(retired3, DRILL)[:6] != compare_key(detail, DRILL)[:6]
    assert set(compare_key(retired3, TRACK_GUARD)[:6]) & art.guards
    lens()
    final, _ = take(game, "after-sale-return-1x", NEAR, art)
    return dict(controls=[overview_ref, detail_ref], crowd=[overview, detail], moved=moved,
                edges=edges, restored=restored, transfer=after_post, retired=[retired1,retired3,final],
                initial_enemies=injected, orders=game.orders, crew_orders=game.events, pad=game.buttons,
                visible_uncovered_crew_pixels=visible_crew, zoom_transitions=transitions,
                min_sp=hex(game.min_sp))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True)
    parser.add_argument("--atlas", type=Path, help="matching build/campaign-hours generated art")
    parser.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    mine = options.mine.resolve()
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    from deep_test import Deep, ROM
    from native import BYTE_FIELDS, WORD_FIELDS, MACHINE_FIELDS, MAX_MACHINES, LAYOUT_SIZE, ENEMY_COUNT, ENEMY_FIELDS
    art = load_actor_probe()
    generated = options.atlas or ROM.parent
    art.atlas = art.layout(generated)
    worker = art.rows((generated / "hours_machinery.h").read_text(), "hours_crew_patterns", 2)
    art.drillers = {n & 2047 for tile in worker[:8] for n in tile}
    art.guards = {n & 2047 for tile in worker[8:] for n in tile}

    class Probe(Deep):
        def capture(self, name):
            pass

    game = Probe(options.out)
    try:
        mb = game.sim + 2*len(WORD_FIELDS) + len(BYTE_FIELDS)
        cb = mb + len(MACHINE_FIELDS)*MAX_MACHINES
        eb = game.sim + LAYOUT_SIZE - ENEMY_COUNT*len(ENEMY_FIELDS)
        result = stress(game, art, cb, eb)
    finally:
        game.p.stop(save=False)
    result.update(rom_sha256=sha256(ROM.read_bytes()).hexdigest(),
                  symbols_sha256=sha256(ROM.with_suffix(".noi").read_bytes()).hexdigest())
    (options.out / "results.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    print("Density replay passed. Native map, actor stamps, leases and exact-scale pair.", flush=True)


if __name__ == "__main__":
    main()
