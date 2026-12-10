"""Qualify mineral identities, cutting and freight from paid cartridge play."""

from hashlib import sha256
from struct import unpack

from PIL import Image

from animation import verify_bg_pixels
from art.export import load_tiles, pack_2bpp
from native import (CONFIRM_REPAIR, CONTEXT, FIELD, PANEL_TEXT_ROWS, PANEL_TEXT_TILES,
                    PANEL_TEXT_X, PANEL_TEXT_Y, require, rom_location)
from stress import HEAVY_DRILL, RAIL

EXTRACTION = 1
EXTRACTION_PRICE = 24
LOCKED = 3
RUNNING = 1
CART_CAPACITY = 6
DRILL_BUFFER = 8
FOXFIRE_SLOT = 7
FOXFIRE_BANK = 1
FOXFIRE_ADDRESS = 0x9000 + FOXFIRE_SLOT * 16


def _palette_colors(replay):
    palettes = unpack("<32H", bytes(replay.read("_mine_bg_palettes", 64)))
    return [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10)) for color in palettes]


def _sample_tile(replay, x, y):
    image = replay.boy.screen.image.convert("RGB")
    screen_y = y - replay.previous.ui["scroll"]
    require(0 <= screen_y < 16, f"mineral ({x},{y}) outside the native map")
    tile, = replay.panel_map(x, screen_y)
    attr, = replay.panel_map(x, screen_y, bank=1)
    bank = (attr >> 3) & 1
    addr = (0x8000 + tile * 16 if replay.boy.memory[0xFF40] & 0x10
            else 0x9000 + (tile if tile < 128 else tile - 256) * 16)
    pattern = bytes(replay.boy.memory[bank, addr:addr + 16])
    palette = _palette_colors(replay)[(attr & 7) * 4:((attr & 7) + 1) * 4]
    patch = image.crop((x * 8, screen_y * 8, (x + 1) * 8, (screen_y + 1) * 8))
    rendered = Image.new("RGB", (8, 8))
    rows = list(zip(pattern[::2], pattern[1::2]))
    if attr & 0x40:
        rows.reverse()
    bits = range(8) if attr & 0x20 else range(7, -1, -1)
    rendered.putdata([palette[((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)]
                      for lo, hi in rows for bit in bits])
    require(rendered.tobytes() == patch.tobytes(), f"mineral LCD pixels differ from CGB tile at ({x},{y})")
    return {"tick": replay.previous.mine["tick"], "map_tile": tile, "bank": bank,
            "attributes": attr, "pattern": pattern.hex(), "lcd_crop_sha256": sha256(patch.tobytes()).hexdigest()}


def _require_authored_pattern(sample, name, bank=0):
    source = "terrain.txt" if name == "ORE_RICH" else "minerals.txt"
    tile = next(tile for tile in load_tiles(source) if tile.name == name)
    expected = bytes(pack_2bpp(tile)).hex()
    require(sample["bank"] == bank and sample["pattern"] == expected,
            f"native mineral cell did not present {name}: {sample}")


def _survey(replay, prefix, x, y, selected_y, name, grade, stock, effect):
    replay.move(x, selected_y)
    state = replay.inspect()
    lines = replay.menu_text()
    machine = state.machine(x, selected_y)
    position = f"X {x}  DRILL ROW {y}"
    title = "ORE SURVEY"
    if machine:
        steam = "ON" if machine["powered"] else "OFF"
        position = f'X {x} D{y} HP {machine["hp"]}/{machine["max_hp"]} L{machine["ore"]} STEAM {steam}'
        title = "HEAVY DRILL"
    if stock is None:
        stock = replay.ore(x, y)
        require(stock, "the live drill had no stock left to inspect")
    expected = [title, position, name, f"GRADE {grade} {stock} LEFT ${(5, 8, 12)[grade - 1]}/ORE", effect, "B BACK"]
    require(lines == expected,
            f"incorrect mineral Inspect at {x},{selected_y}: {lines}")
    capture = replay.screen(prefix, f"{name.title()} at drill row {y}, inspected at depth {selected_y}")
    image = replay.boy.screen.image.convert("RGB")
    colors = _palette_colors(replay)
    for row in range(PANEL_TEXT_ROWS):
        screen_y = PANEL_TEXT_Y + row
        tiles = replay.panel_map(PANEL_TEXT_X, screen_y, PANEL_TEXT_TILES)
        attrs = replay.panel_map(PANEL_TEXT_X, screen_y, PANEL_TEXT_TILES, bank=1)
        verify_bg_pixels(replay, image, tiles, attrs, PANEL_TEXT_X, screen_y, colors)
    replay.wait_frames(20)
    require(replay.previous.mine == state.mine and replay.ore(x, y) == stock
            and replay.menu_text() == lines, "mineral Inspect did not pause the current shift")
    replay.check(f"{prefix} verifies paused native Inspect", topology=True, inspect_lines=lines, stock=stock)
    replay.close_menus()
    return {"capture": capture["file"], "lines": lines, "paused_ticks": 0}


def _vram_writer(replay, routine, signature, write_offset):
    code = replay.rom_span(routine, 68)
    require(code.count(signature) == 1, f"expected one GBDK STAT poll and write in {routine}")
    return rom_location(replay.labels[routine] + code.index(signature) + write_offset)


def _foxfire_frames(replay, x, y):
    boy = replay.boy
    pattern_bank, pattern_pc = _vram_writer(replay, "_set_bkg_data", bytes.fromhex("f041e60220fa2a1213"), 7)
    map_bank, map_pc = _vram_writer(replay, ".set_xy_tt", bytes.fromhex("f041e60220fa7b0223"), 7)
    pattern_writes, scene_map_writes = [], []

    def pattern_write(_):
        registers = boy.register_file
        address = registers.D * 256 + registers.E
        require(boy.memory[0xFF40] & 0x80, "Foxfire field enabled a pattern write with LCD off")
        pattern_writes.append([address, boy.memory[0xFF4F] & 1, boy.memory[0xFF41] & 3])

    def map_write(_):
        registers = boy.register_file
        address = registers.B * 256 + registers.C
        if 0x9800 <= address < 0x9C00:
            scene_map_writes.append(address)

    boy.hook_register(pattern_bank, pattern_pc, pattern_write, None)
    boy.hook_register(map_bank, map_pc, map_write, None)
    samples = []
    paused = None
    try:
        for phase in range(8):
            pattern_writes.clear()
            scene_map_writes.clear()
            replay.next_tick(render=True)
            sample = _sample_tile(replay, x, y + 1)
            require(sample["tick"] % 8 == phase
                    and (sample["map_tile"], sample["bank"]) == (FOXFIRE_SLOT, FOXFIRE_BANK),
                    f"Foxfire lost its designated CGB pattern slot: {sample}")
            expected = list(range(FOXFIRE_ADDRESS, FOXFIRE_ADDRESS + 16)) if phase in (1, 2) else []
            mineral_writes = [address for address, _, _ in pattern_writes if 0x9000 <= address < 0x9800]
            require(mineral_writes == expected
                    and all(bank == FOXFIRE_BANK and mode != 3
                            and (address in expected or replay.framed_hud and 0x8800 <= address < 0x8950)
                            for address, bank, mode in pattern_writes)
                    and not scene_map_writes,
                    f"Foxfire wrote outside its pattern or during transfer: {pattern_writes}, {scene_map_writes}")
            sample["pattern_writes"] = list(pattern_writes)
            if phase in (0, 1, 2):
                names = ("base", "glint", "restored")
                capture = replay.capture_now(f"foxfire-{names[phase]}", f"Foxfire {names[phase]}",
                                             deposit=[x, y], deposit_tile=sample)
                sample["capture"] = capture["file"]
            samples.append(sample)
            if phase == 1:
                paused = replay.tap("start", "pause on Foxfire's glint")
                require(paused.mine["tick"] == sample["tick"], "Foxfire pause crossed the glint tick")
                replay.wait_frames(20)
                require(replay.previous.mine == paused.mine
                        and bytes(replay.compact_tile(FOXFIRE_SLOT)).hex() == sample["pattern"]
                        and pattern_writes == sample["pattern_writes"],
                        "Foxfire advanced or uploaded a pattern while the shift was paused")
                replay.tap("b", "resume after Foxfire's paused glint")
    finally:
        boy.hook_deregister(pattern_bank, pattern_pc)
        boy.hook_deregister(map_bank, map_pc)
    return {"deposit": [x, y], "frames": samples, "paused_glint_tick": paused.mine["tick"],
            "pattern_writer": {"rom_bank": pattern_bank, "pc": hex(pattern_pc)},
            "map_writer": {"rom_bank": map_bank, "pc": hex(map_pc)},
            "pattern_writes_fields": ["vram_address", "vram_bank", "lcd_mode"],
            "scene_map_writes_during_sampled_ticks": 0}


def _foxfire_glint(replay, x, y):
    replay.move(x - 1, y + 1)
    tick = replay.previous.mine["tick"]
    replay.until_tick(tick + 7 - tick % 8)
    proof = _foxfire_frames(replay, x, y)
    samples = proof["frames"]
    base, glint = samples[:2]
    _require_authored_pattern(base, "ORE_FOXFIRE", bank=FOXFIRE_BANK)
    _require_authored_pattern(glint, "ORE_FOXFIRE_GLINT", bank=FOXFIRE_BANK)
    require(len({sample["attributes"] for sample in samples}) == 1
            and base["pattern"] != glint["pattern"]
            and base["lcd_crop_sha256"] != glint["lcd_crop_sha256"]
            and all((sample["pattern"], sample["lcd_crop_sha256"])
                    == (base["pattern"], base["lcd_crop_sha256"]) for sample in samples[2:]),
            f"Foxfire glint did not return to its static silhouette: {samples}")
    replay.check("Foxfire glints on one of eight native ticks", topology=True, **proof)
    return proof


def _repair_lift(replay, return_x, return_y):
    replay.move(10, 4)
    replay.open_panel("a", CONTEXT, "open damaged lift actions")
    replay.activate("REPAIR", CONFIRM_REPAIR)
    before = replay.previous
    price = 2 + (before.lift["max_hp"] - before.lift["hp"]) // 2
    replay.quote("REPAIR", price)
    repaired = replay.tap("a", "pay for lift repair")
    require(repaired.ui["interaction"] == FIELD and repaired.lift["hp"] == repaired.lift["max_hp"]
            and repaired.lift["load"] == before.lift["load"]
            and repaired.mine["spent"] == before.mine["spent"] + price,
            "lift repair changed cargo or did not charge its stated price")
    replay.record_budget("repair", x=10, y=4, price=price)
    replay.move(return_x, return_y)


def _first_stroke(replay, x, y, grade, initial_stock, interval, yield_limit):
    state = replay.previous
    machine = state.machine(x, y)
    require(machine["kind"] == HEAVY_DRILL and machine["tier"] == grade
            and machine["connected"] and machine["hp"] and machine["ore"] == 0
            and replay.ore(x, y) == initial_stock,
            f"unsettled first stroke fixture: {machine}")
    powered_ticks = machine["timer"]
    initial_tick = state.mine["tick"] - powered_ticks
    timers = []
    for _ in range(96):
        replay.next_tick()
        state = replay.previous
        machine = state.machine(x, y)
        if machine["phase"] == RUNNING:
            require(machine["powered"], f"stroke progressed without steam: {machine}")
            powered_ticks += 1
        timers.append([state.mine["tick"], machine["phase"], machine["powered"], machine["timer"]])
        remaining = replay.ore(x, y)
        if remaining != initial_stock:
            require(remaining == initial_stock - yield_limit and powered_ticks == interval
                    and machine["timer"] == 0 and machine["ore"] == yield_limit,
                    f"incorrect first mineral stroke at ({x},{y}): {remaining}, {machine}, {timers}")
            proof = {"grade": grade, "drill": [x, y], "powered_ticks": powered_ticks,
                     "elapsed_ticks": state.mine["tick"] - initial_tick, "units": yield_limit,
                     "before_stock": initial_stock, "after_stock": remaining, "samples": timers}
            replay.check("first Heavy Drill stroke", topology=True, stroke=proof)
            return proof
    raise AssertionError(f"no powered first stroke at ({x},{y})")


def _ship(replay, x, y, grade, rate, stock, full_deposit=False):
    needed = stock if full_deposit else CART_CAPACITY
    sold, trace, sales, stocks = 0, {}, [], []
    remaining = replay.ore(x, y)

    def observe(previous, state):
        nonlocal remaining, sold
        mine = state.mine
        tick = mine["tick"]
        before_remaining, remaining = remaining, replay.ore(x, y)
        if before_remaining != remaining:
            drill = state.machine(x, y)
            before_drill = previous.machine(x, y)
            cut = min(4 if grade == 2 else 3, before_remaining, DRILL_BUFFER - before_drill["ore"])
            require(0 < cut == before_remaining - remaining
                    and drill["ore"] <= DRILL_BUFFER and not drill["timer"],
                    f"mineral buffer or stock cap failed: {before_remaining} to {remaining}, {drill}")
            stocks.append({"tick": tick, "units": before_remaining - remaining, "left": remaining,
                           "drill_buffer": drill["ore"]})
        for name, amount in (
            ("cart", next((cart["load"] for cart in state.carts if cart["y"] == y
                           and cart["x"] != 10 and cart["tier"] == grade and cart["load"]), 0)),
            ("lift", state.lift["load"] if state.lift["tier"] == grade and state.lift["y"] > 4 else 0),
            ("crane", mine["crane_load"] if mine["crane_tier"] == grade else 0),
            ("truck", mine["truck_load"] if mine["truck_tier"] == grade and not mine["truck_away"] else 0),
        ):
            if amount and name not in trace:
                trace[name] = {"tick": tick, "units": amount}
                replay.check(f"grade {grade} in {name}", cargo=amount)
        units = mine["sold"] - previous.mine["sold"]
        credits = mine["revenue"] - previous.mine["revenue"]
        if not units:
            require(not credits, f"revenue appeared without a physical sale: {mine}")
        elif credits == units * rate:
            prior = previous.mine
            require(prior["truck_tier"] == grade and not prior["truck_away"]
                    and 0 < prior["truck_load"] <= units and mine["truck_away"] and not mine["truck_load"],
                    f"grade {grade} ledger increment missed its truck departure: {prior} -> {mine}")
            sold += units
            sales.append({"tick": tick, "units": units, "revenue": credits})
            replay.check(f"grade {grade} truck paid on departure", sale=sales[-1])
        else:
            require(grade != 1 and credits == units * 5, f"unexpected grade in mineral shift: {mine}")

    start = replay.previous.mine["tick"]
    replay.tick_observer = observe
    try:
        while sold < needed and replay.previous.mine["tick"] - start < 850:
            if replay.previous.machine(x, y)["hp"] <= 3 and remaining:
                replay.repair(x, y)
                replay.record_budget("repair", x=x, y=y)
            if replay.previous.lift["hp"] <= 5:
                _repair_lift(replay, x, y)
            replay.next_tick()
    finally:
        replay.tick_observer = None
    require(sold >= needed and list(trace) == ["cart", "lift", "crane", "truck"],
            f"incomplete grade {grade} freight: {trace}, sales {sales}, remaining {remaining}")
    if full_deposit:
        require(sold == stock and not remaining and sales[-1]["units"] < CART_CAPACITY,
                f"depletion did not pay for exactly {stock} units including a partial load: {sales}")
        replay.check("depleted deposit and final partial consignment", topology=True, paid_units=sold)
    return {"grade": grade, "dollars_per_unit": rate, "stock_changes": stocks,
            "freight": trace, "sales": sales, "remaining": remaining, "units_paid": sold}


def _cleavable(replay):
    replay.case = "Cleavable Copper at an arbitrary depth"
    replay.restart(3)
    x, y, stock = 13, 29, 23
    replay.move(x - 1, y + 1)
    replay.next_tick(render=True)
    static = _sample_tile(replay, x, y + 1)
    _require_authored_pattern(static, "ORE_CLEAVABLE")
    replay.capture_now("cleavable-buried", "Parallel copper blades under an arbitrary drill row",
                       deposit=[x, y], deposit_tile=static)
    legacy_survey = _survey(replay, "cleavable-legacy-inspect", 14, 24, 24, "CLEAVABLE COPPER", 2, 61,
                            "HEAVY: 4 ORE PER CUT")
    buried_survey = _survey(replay, "cleavable-buried-inspect", x, y, y + 1, "CLEAVABLE COPPER", 2, stock,
                            "HEAVY: 4 ORE PER CUT")
    replay.advance(lambda state: state.mine["sold"] >= 48, 8200, "pilot sales pay for arbitrary-row works")
    replay.descend(32)
    replay.open_gallery(y, x, 12)
    for column in range(11, x):
        replay.order(column, y, RAIL, 6)
    replay.move(x, y)
    replay.build(HEAVY_DRILL, refusal=(LOCKED, "NEEDS EXTRACTION RESEARCH"),
                 image=("cleavable-heavy-drill-denied", "Extraction research is required for the Heavy Drill"))
    exposed_survey = _survey(replay, "cleavable-lit-inspect", x, y, y, "CLEAVABLE COPPER", 2, stock,
                             "HEAVY: 4 ORE PER CUT")
    replay.move(x - 1, y + 1)
    replay.next_tick(render=True)
    exposed = _sample_tile(replay, x, y + 1)
    require(exposed["pattern"] == static["pattern"] and exposed["attributes"] & 7 == 5
            and static["attributes"] & 7 != 5, "exposing the Cleavable Copper seam changed its shape or ore color")
    replay.capture_now("cleavable-exposed", "Exposed Cleavable Copper beneath the lit gallery",
                       deposit=[x, y], deposit_tile=exposed)
    replay.purchase(EXTRACTION, 1, EXTRACTION_PRICE)
    replay.order(x, y, HEAVY_DRILL, 26)
    stroke = _first_stroke(replay, x, y, 2, stock, 14, 4)
    live_survey = _survey(replay, "cleavable-live-inspect", x, y, y, "CLEAVABLE COPPER", 2, None,
                          "HEAVY: 4 ORE PER CUT")
    freight = _ship(replay, x, y, 2, 8, stock, full_deposit=True)
    replay.move(x - 1, y + 1)
    replay.next_tick(render=True)
    depleted = _sample_tile(replay, x, y + 1)
    require(depleted["pattern"] != static["pattern"] and not replay.ore(x, y),
            "depleted Cleavable Copper still showed the original seam")
    replay.capture_now("cleavable-depleted", "Rock beneath the drill after the last $8-per-unit shipment",
                       deposit=[x, y], deposit_tile=depleted)
    return {"seed": 3, "buried_tile": static, "exposed_tile": exposed, "depleted_tile": depleted,
            "legacy_survey": legacy_survey, "buried_survey": buried_survey,
            "exposed_survey": exposed_survey, "live_survey": live_survey,
            "stroke": stroke, "freight": freight}


def _deep_seam(replay, seed, name, stroke_ticks):
    replay.case = f"{name.title()} at depth 56 on seed {seed}"
    replay.restart(seed)
    x, y, stock = 12, 56, replay.ore(12, 56)
    foxfire = name == "FOXFIRE"
    require(stock == (113 if foxfire else 115), f"incorrect deep fixture stock {stock}")
    glint = _foxfire_glint(replay, x, y) if foxfire else None
    slug = "foxfire" if foxfire else "violet"
    effect = "+8 STOCK / +2 TICKS" if foxfire else "NEEDS HEAVY DRILL"
    buried = _survey(replay, f"{slug}-buried-inspect", x, y, y + 1, name, 3, stock, effect)
    # Two shallow grade-one seams supply the cash needed to sink to row 56.
    replay.open_freight_line(8, 12, 12)
    replay.purchase(EXTRACTION, 1, EXTRACTION_PRICE)
    replay.fund(227)
    replay.descend(y)
    replay.open_gallery(y, x, x)
    replay.order(11, y, RAIL, 10)
    exposed = _survey(replay, f"{slug}-exposed-inspect", x, y, y, name, 3, stock, effect)
    replay.move(x - 1, y + 1)
    replay.next_tick(render=True)
    if foxfire and replay.previous.mine["tick"] % 8 == 1:
        replay.next_tick(render=True)
    ore_tile = _sample_tile(replay, x, y + 1)
    _require_authored_pattern(ore_tile, "ORE_FOXFIRE" if foxfire else "ORE_RICH", bank=int(foxfire))
    require(ore_tile["attributes"] & 7 == 6, f"exposed {name} missed the violet ore palette")
    replay.capture_now(f"{slug}-exposed", f"Exposed {name.title()} beneath the lit gallery",
                       deposit=[x, y], deposit_tile=ore_tile)
    replay.order(x, y, HEAVY_DRILL, 30)
    stroke = _first_stroke(replay, x, y, 3, stock, stroke_ticks, 3)
    freight = _ship(replay, x, y, 3, 12, stock)
    return {"seed": seed, "stroke": stroke, "freight": freight, "glint": glint,
            "buried_survey": buried, "exposed_survey": exposed, "exposed_tile": ore_tile}


def minerals(replay):
    cleavable = _cleavable(replay)
    foxfire = _deep_seam(replay, 58, "FOXFIRE", 16)
    violet = _deep_seam(replay, 2, "VIOLET ORE", 14)
    require(foxfire["exposed_tile"]["pattern"] != violet["exposed_tile"]["pattern"],
            "Foxfire and ordinary Violet ore shared a static silhouette")
    return {"cleavable_copper": cleavable, "foxfire": foxfire, "ordinary_violet": violet}
