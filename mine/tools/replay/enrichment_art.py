"""Native LCD evidence for seeded scenery and the two defence animations."""

from hashlib import sha256
import re
from struct import unpack

from native import FIELD, MINE, cursor_visible, require
from stress import BOILER, DRILL, RAIL, TURRET


SEED_A, SEED_B = 0x51A7, 0x51A8
SURFACE_X, SURFACE_Y = 10, 4
STARTER_BOILER = (8, 4)
TURRET_SITE = (13, 8)
ARC = 7
LOWERED, RISING, FIRING, IMPACT = range(4)
MATERIAL_ROWS = (5, 6, 10, 11, 12)
AMBIENT = {
    "rook": ("ROOK0", "ROOK1"),
    "bat": ("BAT0", "BAT1"),
    "plume": ("PLUME0", "PLUME1", "PLUME2"),
}
PLUME_PHASE = (0, 1, 2, 1)


def atlas(layer):
    source = (MINE / "src/art_assets.c").read_text()
    array = source.split(f"{layer}_tiles[", 1)[1].split("};", 1)[0]
    names = re.findall(r"/\* ([A-Z][A-Z0-9_]+) \*/", array)
    require(names and len(set(names)) == len(names), f"invalid generated {layer} atlas")
    return {name: index for index, name in enumerate(names)}


def framebuffer(replay):
    return replay.boy.screen.image.convert("RGB")


def present(replay):
    """Render the current tick after the native VBlank and shadow OAM transfer."""
    tick = replay.previous.mine["tick"]
    for _ in range(2):
        replay.frame_advance(render=True)
    require(replay.ready() and replay.previous.mine["tick"] == tick,
            f"LCD catch-up crossed settled tick {tick}")


def palette(replay, layer, index):
    data = replay.rom_span(f"_mine_{layer}_palettes", (index + 1) * 8)[index * 8:]
    return [tuple(((value >> shift) & 31) * 8 for shift in (0, 5, 10))
            for value in unpack("<4H", data)]


def shades(pattern, flags):
    for y in range(8):
        row = 7 - y if flags & 0x40 else y
        low, high = pattern[row * 2:row * 2 + 2]
        for x in range(8):
            bit = x if flags & 0x20 else 7 - x
            yield x, y, ((low >> bit) & 1) | 2 * ((high >> bit) & 1)


def object_pixels(replay, sprite):
    _, x, y, tile, flags = sprite
    start = 0x8000 + tile * 16
    pattern = bytes(replay.boy.memory[(flags >> 3) & 1, start:start + 16])
    expected = replay.rom_span("_mine_obj_tiles", (tile + 1) * 16)[tile * 16:]
    require(pattern == expected, f"OBJ tile {tile} in VRAM differs from its ROM pattern")
    return {(x + dx, y + dy): shade for dx, dy, shade in shades(pattern, flags)
            if shade and 0 <= x + dx < 160 and 0 <= y + dy < 128}


def object_sample(replay, sprite, objects, image):
    slot, x, y, tile, flags = sprite
    pixels = object_pixels(replay, sprite)
    colors = palette(replay, "obj", flags & 7)
    # Earlier OBJ slots can legitimately cover parts of a pulse or a spark.
    covered = set()
    for earlier in objects:
        if earlier[0] >= slot:
            break
        if abs(earlier[1] - x) < 8 and abs(earlier[2] - y) < 8:
            covered.update(object_pixels(replay, earlier))
    visible = {position: shade for position, shade in pixels.items() if position not in covered}
    require(visible, f"OBJ tile {tile} has no unoccluded LCD pixels at ({x}, {y})")
    require(all(image.getpixel(position) == colors[shade] for position, shade in visible.items()),
            f"OBJ tile {tile} pixels do not match LCD at ({x}, {y}): {sprite}")
    return {"slot": slot, "pixel": [x, y], "tile": tile, "flags": flags,
            "visible_pixels": len(visible),
            "lcd_sha256": sha256(image.crop((x, y, x + 8, y + 8)).tobytes()).hexdigest()}


def background(replay, x, y, count):
    require(0 <= y - replay.previous.ui["scroll"] < 16, f"world row {y} outside displayed BG")
    start = 0x9800 + (y & 31) * 32 + x
    tiles = replay.boy.memory[0, start:start + count]
    attributes = replay.boy.memory[1, start:start + count]
    return list(zip(tiles, attributes))


def ore_sample(replay, bg):
    ore_x, ore_y = 7, 9
    tile, flags = background(replay, ore_x, ore_y, 1)[0]
    stock = replay.ore(ore_x, ore_y - 1)
    require(stock and tile in {bg["ORE_LOW_A"], bg["ORE_LOW_B"]},
            "starter ore lost its dedicated artwork under the seeded strata")
    image = framebuffer(replay)
    pattern = replay.rom_span("_mine_bg_tiles", (tile + 1) * 16)[tile * 16:]
    colors = palette(replay, "bg", flags & 7)
    x, y = position(replay, ore_x, ore_y)
    require(all(image.getpixel((x + dx, y + dy)) == colors[shade]
                for dx, dy, shade in shades(pattern, flags)),
            "starter ore pixels differ from the selected cartridge pattern and palette")
    return {"cell": [ore_x, ore_y], "stock": stock, "tile": tile, "flags": flags,
            "lcd_sha256": sha256(image.crop((x, y, x + 8, y + 8)).tobytes()).hexdigest()}


def field_hud(replay):
    ui = replay.previous.ui
    require(replay.boy.memory[0xFF42] == (ui["scroll"] & 31) * 8
            and replay.boy.memory[0xFF4A] == 128 and replay.boy.memory[0xFF4B] == 7,
            "native camera or HUD moved away from the settled game state")
    require(ui["interaction"] == FIELD and cursor_visible(framebuffer(replay), ui["x"], ui["y"], ui["scroll"]),
            "the settled field did not display the active cursor")
    return replay.verify_hud()


def materials(replay):
    image = framebuffer(replay)
    scroll = replay.previous.ui["scroll"]
    cells = [background(replay, 0, y, 7) for y in MATERIAL_ROWS]
    lcd = b"".join(image.crop((0, 8 * (y - scroll), 56, 8 * (y - scroll + 1))).tobytes()
                   for y in MATERIAL_ROWS)
    tile_bytes = bytes(value for row in cells for cell in row for value in cell)
    return {"world_rows": MATERIAL_ROWS, "columns": [0, 6], "tiles_and_attributes": cells,
            "map_sha256": sha256(tile_bytes).hexdigest(), "lcd_sha256": sha256(lcd).hexdigest()}


def ambient_objects(replay, tiles, objects=None):
    if objects is None:
        objects, scanline = replay.oam()
        require(len(objects) <= 40 and scanline <= 10, "ambient pass exceeds CGB object limits")
    for family, names in AMBIENT.items():
        sprites = [obj for obj in objects if obj[3] in {tiles[name] for name in names}]
        # Additional steam sources may have their own plume. These samples follow the starter.
        if family == "plume":
            sprites = [obj for obj in sprites if obj[1] == STARTER_BOILER[0] * 8]
        require(len(sprites) <= 1, f"ambient pass drew duplicate {family} sprites")
        yield family, sprites[0] if sprites else None


def ambient_sample(replay, tiles):
    objects, scanline = replay.oam()
    require(len(objects) <= 40 and scanline <= 10, "ambient pass exceeds CGB object limits")
    image = framebuffer(replay)

    def sample(oam):
        return {name: object_sample(replay, sprite, oam, image) if sprite else None
                for name, sprite in ambient_objects(replay, tiles, oam)}

    # The LCD can finish a frame using OAM latched before the next VBlank DMA.
    try:
        return sample(objects)
    except AssertionError:
        previous = replay.oam_at_frame_start
        if previous is None or previous == objects:
            raise
        return sample(previous)


def hillside(replay):
    image = framebuffer(replay)
    scroll = replay.previous.ui["scroll"]
    # At the left edge of the camp, the bare ridge has no building or sprite in front.
    pixels = [image.getpixel((0, world_y - scroll * 8)) for world_y in range(20, 32)]
    ground = pixels[-1]
    if "_settlement_sky" in replay.labels:
        column = []
        for row in (2, 3):
            (tile, flags), = background(replay, 0, row, 1)
            pattern = replay.compact_tile(tile, (flags >> 3) & 1)
            column.extend(shade for x, _, shade in shades(pattern, flags) if x == 0)
        levels = column[4:]
        require(levels[0] == 0 and levels[-1] != 0, "distant ridge did not show a bare horizon")
        border = next(index for index, shade in enumerate(levels) if shade)
        require(len(set(levels[border:])) == 1 and all(color == ground for color in pixels[border:]),
                "distant ridge horizon has a broken edge")
        sky = pixels[border - 1]
        require(sky != ground, "sky and ground merge at the horizon")
    else:
        sky = pixels[0]
        require(sky != ground and set(pixels) == {sky, ground}, "distant ridge did not show a bare horizon")
        border = pixels.index(ground)
        require(all(color == ground for color in pixels[border:]), "distant ridge horizon has a broken edge")
    return {"world_y": 20 + border, "camera": scroll, "sky_rgb": sky, "ground_rgb": ground}


def initial_surface(replay, suffix, tiles, bg):
    state = replay.previous
    require(state.ui["scroll"] == 0 and state.mine["tick"] == 0,
            f"{suffix} did not begin at tick zero with the surface in view")
    shot = replay.screen(f"strata-{suffix}", f"Unworked surface and strata for seed {state.mine['seed']:04X}")
    sample = materials(replay)
    loam, subsoil = sample["tiles_and_attributes"][:2]
    require({tile for tile, _ in loam} == {bg["SOIL_A"], bg["SOIL_B"]}
            and {tile for tile, _ in subsoil} == {bg["SUBSOIL_A"], bg["SUBSOIL_B"]},
            "surface cut does not show both loam and rooted subsoil patterns")
    steam = replay.previous.machine(*STARTER_BOILER)
    require(steam and steam["hp"] and not steam["powered"]
            and dict(ambient_objects(replay, tiles))["plume"] is None,
            "inactive starter boiler drew a plume")
    require(replay.previous.mine["tick"] == 0, "seed identity sample lost its tick-zero state")
    infrastructure = {"shaft_head": background(replay, 10, 4, 1)[0],
                      "starter_tracks_and_shaft_tip": background(replay, 8, 8, 3)}
    replay.check(f"unworked strata {suffix}", topology=True, material=sample,
                 infrastructure=infrastructure)
    return {"seed": state.mine["seed"], "material": sample, "capture": shot,
            "infrastructure": infrastructure, "topology_sha256": replay.topology_identity()}


def art(replay):
    tiles, bg = atlas("obj"), atlas("bg")
    routed_wildlife = "_wildlife_update" in replay.labels
    first_a = initial_surface(replay, "a1", tiles, bg)
    first_daylight = hillside(replay)
    replay.restart(SEED_B)
    seed_b = initial_surface(replay, "b", tiles, bg)
    course = background(replay, 0, 15, 7)
    bedding = [bg[f"BEDDING_{suffix}"] for suffix in "ABCD"]
    require([tile for tile, _ in course] == [bedding[(x + 1) % 4] for x in range(7)],
            "seed 51A8 lacks its continuous row 15 bedding pattern")
    replay.restart(SEED_A)
    second_a = initial_surface(replay, "a2", tiles, bg)
    require(first_a["material"] == second_a["material"]
            and first_a["capture"]["sha256"] == second_a["capture"]["sha256"]
            and first_a["topology_sha256"] == second_a["topology_sha256"],
            "returning to seed A did not reproduce the original world and native LCD")
    require(first_a["material"]["map_sha256"] != seed_b["material"]["map_sha256"]
            and first_a["material"]["lcd_sha256"] != seed_b["material"]["lcd_sha256"],
            "switching the seed left both native material samples unchanged")
    require(first_a["infrastructure"] == seed_b["infrastructure"],
            "changing the seed shifted the starter tracks or shaft artwork")

    variants = {name: set() for name in AMBIENT}
    animation = []
    for _ in range(14 if routed_wildlife else 12):
        state = replay.next_tick(render=True)
        sprites = ambient_sample(replay, tiles)
        if routed_wildlife:
            rook, bat = sprites["rook"], sprites["bat"]
            if rook:
                rook_x, rook_y = rook["pixel"]
                require(-7 <= rook_x < 160 and 0 <= rook_y < 16,
                        f"rook left the surface sky: {rook}")
            if bat:
                bat_x, bat_y = bat["pixel"]
                require(56 <= bat_x <= 80 and 55 <= bat_y <= 64,
                        f"bat left the starter shaft and gallery headroom: {bat}")
        else:
            require(sprites["rook"] and sprites["bat"], "surface rook or starter gallery bat missing")
            rook_x, rook_y = sprites["rook"]["pixel"]
            bat_x, bat_y = sprites["bat"]["pixel"]
            require(17 * 8 <= rook_x < 160 and 0 <= rook_y < 16
                    and bat_x in (64, 72) and bat_y == 56,
                    f"ambient creature left its expected sky or headroom: {sprites}")
        plume = sprites["plume"]
        steam = state.machine(*STARTER_BOILER)
        if plume:
            expected_tile = tiles[f"PLUME{PLUME_PHASE[state.mine['tick'] % len(PLUME_PHASE)]}"]
            require(steam["powered"] and steam["hp"] and plume["pixel"][1] == 16
                    and plume["tile"] == expected_tile,
                    "starter plume drifted from the camp stack or missed its four-tick cadence")
        require(bool(plume) == bool(steam["powered"] and steam["hp"]),
                "plume disagrees with starter boiler operation")
        sample = {"tick": state.mine["tick"], "frame": replay.frame, "steam": steam,
                  "sprites": sprites, "hud_text": field_hud(replay)}
        animation.append(sample)
        changed = False
        for name, sprite in sprites.items():
            if sprite and sprite["tile"] not in variants[name]:
                variants[name].add(sprite["tile"])
                changed = True
        if changed:
            replay.capture_now(f"strata-motion-{state.mine['tick']:02}",
                               "Rook, bat and steam silhouettes at the native simulation cadence",
                               ambient=sprites)
    require(variants["plume"] == {tiles[name] for name in AMBIENT["plume"]},
            f"ambient steam did not show every native motion frame: {variants['plume']}")
    for name in ("rook", "bat"):
        require(bool(variants[name]) if routed_wildlife else
                variants[name] == {tiles[item] for item in AMBIENT[name]},
                f"ambient {name} motion did not appear in the sample: {variants[name]}")
    require(replay.topology_identity() == second_a["topology_sha256"],
            "the first ambient frames changed the untouched geology or equipment")

    prior, topology = replay.previous, replay.topology()
    prior_ambient = animation[-1]["sprites"]
    replay.tap("a", "open site panel over the bat")
    panel_capture = replay.screen("strata-panel", "Site panel masks the bat and leaves sky ambient visible")
    panel_ambient = ambient_sample(replay, tiles)
    replay.no_order_effect(prior, topology, "opening the ambient panel")
    require(prior_ambient["bat"] and panel_ambient["bat"] is None,
            "the panel did not cover the bat in its visible route")
    if routed_wildlife:
        replay.wait_frames(12)
        present(replay)
        require(ambient_sample(replay, tiles) == panel_ambient,
                "ambient motion continued during the open panel")
    else:
        require(all(panel_ambient[name] and panel_ambient[name]["tile"] == prior_ambient[name]["tile"]
                    for name in ("rook", "plume")), "panel did not freeze the ambient phase")
    replay.tap("b", "close site panel and reveal the bat")
    restored = replay.screen("strata-panel-closed", "Closing the panel restores the bat and exposed field")
    restored_bat = ambient_sample(replay, tiles)["bat"]
    require(replay.previous.mine["tick"] == prior.mine["tick"] and restored_bat
            and (routed_wildlife or restored_bat["tile"] == prior_ambient["bat"]["tile"]),
            "closing the panel did not restore the frozen bat")
    replay.check("panel froze environmental motion and restored the bat", topology=True,
                 before=prior_ambient, during=panel_ambient)

    ridge_at_surface = hillside(replay)
    replay.move(SURFACE_X, 16)
    ridge_capture = replay.screen("strata-hillside-parallax", "The distant ridge moves half as far as the mine")
    ridge_shifted = hillside(replay)
    require(ridge_shifted["camera"] == 1 and ridge_shifted["world_y"] == ridge_at_surface["world_y"] + 4
            and ("_settlement_sky" in replay.labels or all(
                ridge_at_surface[key] == ridge_shifted[key] for key in ("sky_rgb", "ground_rgb"))),
            f"distant ridge did not follow the half-speed camera step: {ridge_at_surface}, {ridge_shifted}")
    replay.check("one camera step moved the hillside by half a tile", topology=True, hillside=ridge_shifted)

    replay.move(SURFACE_X, 63)
    deep = replay.screen("strata-depth", "Unworked deep strata after scrolling the camera")
    require(replay.previous.ui["scroll"] == 48 and not any(dict(ambient_objects(replay, tiles)).values()),
            "surface ambient appeared in the deep camera")
    replay.return_surface()
    surface = replay.screen("strata-camera-return", "Seeded strata after returning the camera to the surface")
    returned = materials(replay)
    require(replay.previous.ui["scroll"] == 0 and returned == first_a["material"],
            "scrolling away and back changed an unworked material tile or pixel")
    replay.check("camera returned to the original seeded strata", topology=True, material=returned)

    starter_ore = ore_sample(replay, bg)

    state = replay.advance(lambda state: any(cart["load"] for cart in state.carts),
                           2000, "working starter cart takes a load beneath the bat")
    present(replay)
    cart = next(cart for cart in state.carts if cart["load"])
    cargo = effect_samples(replay, {tiles["CART_LOAD_LOW"], tiles["CART_LOAD_HIGH"]},
                           position(replay, cart["x"], cart["y"]))
    require(len(cargo) == 1 and (routed_wildlife or ambient_sample(replay, tiles)["bat"]),
            "the working gallery did not show its loaded cart or expected ambient artwork")
    busy = replay.capture_now("strata-working-gallery", "A loaded cart travels through the starter gallery",
                              cargo=cargo[0], hud_text=field_hud(replay))
    replay.check("active freight is visible in the native gallery", topology=True)
    lift_cable = cable_motion(replay, tiles)
    daylight = daylight_cycle(replay, first_daylight, first_a["material"])

    def idle_steam(state):
        boiler = state.machine(*STARTER_BOILER)
        return boiler["hp"] and boiler["timer"] and not boiler["powered"] and not state.mine["demand"]

    replay.advance(idle_steam, 10000, "working boiler goes idle with fuel remaining")
    present(replay)
    require(dict(ambient_objects(replay, tiles))["plume"] is None,
            "idle starter boiler continued emitting a live steam plume")
    idle = replay.capture_now("strata-boiler-idle", "The intact boiler retains fuel while steam demand is idle",
                              boiler=replay.previous.machine(*STARTER_BOILER), hud_text=field_hud(replay))
    replay.check("the intact and fuelled starter boiler goes idle without a plume", topology=True)

    settlement = settlement_growth(replay, tiles)
    return {"seeds": [first_a, seed_b, second_a], "bedding_51a8_world_row_15": course,
            "motion": animation, "panel": [panel_capture, restored], "camera": [deep, surface],
            "parallax": {"before": ridge_at_surface, "after": ridge_shifted, "capture": ridge_capture},
            "working_gallery": busy, "cable": lift_cable, "daylight": daylight,
            "boiler_idle": idle, "settlement": settlement,
            "visible_starter_ore": starter_ore}


def settlement_growth(replay, tiles):
    def stage(name, expected):
        image = framebuffer(replay)
        state = replay.previous
        phase = replay.read("_settlement_stage", 1)[0]
        require(phase == expected, f"the settled {name} showed settlement phase {phase}")
        upper_map = [background(replay, 0, row, 20) for row in range(SURFACE_Y + 1)]
        map_bytes = bytes(value for row in upper_map for cell in row for value in cell)
        steam_plants = [[unit["x"], unit["y"]] for unit in state.machines if unit["kind"] == BOILER]
        return {"name": name, "phase": phase, "upper_map": upper_map, "steam_plants": steam_plants,
                "upper_map_sha256": sha256(map_bytes).hexdigest(),
                "upper_lcd_sha256": sha256(image.crop((0, 0, 160, 40)).tobytes()).hexdigest(),
                "revenue": state.mine["revenue"], "tech": state.mine["tech"],
                "plume": ambient_sample(replay, tiles)["plume"]}

    camp = stage("camp", 0)
    require(camp["tech"] == 0 and camp["steam_plants"] == [list(STARTER_BOILER)],
            "the camp evidence did not begin with the starter's unresearched single boiler")

    replay.purchase(1, bit=1, price=24)
    workshop_capture = replay.screen("settlement-workshop", "Sales and Extraction support the workshop")
    workshop = stage("workshop", 1)
    require(workshop["revenue"] >= 30 and workshop["tech"] == 1
            and workshop["steam_plants"] == camp["steam_plants"],
            "the workshop evidence did not meet its initial sales and research milestones")
    replay.check("sales and research support the workshop settlement", topology=True, settlement=workshop)

    replay.purchase(3, bit=2, price=28)
    replay.order(7, SURFACE_Y, BOILER, 22)
    replay.move(SURFACE_X, SURFACE_Y)
    town_capture = replay.screen("settlement-town", "Sales, two technologies and a second boiler support the town")
    town = stage("town", 2)
    require(town["revenue"] >= 120 and town["tech"] == 3
            and town["steam_plants"] == [list(STARTER_BOILER), [7, SURFACE_Y]],
            "the town evidence did not meet its revenue, research and installed steam milestones")
    stages = (camp, workshop, town)
    require(all(len({sample[metric] for sample in stages}) == len(stages)
                for metric in ("upper_map_sha256", "upper_lcd_sha256")),
            "the settlement milestones failed to produce three distinct native skylines")
    replay.check("revenue, research and installed steam support the town", topology=True, settlement=town)

    replay.advance(lambda state: state.machine(*STARTER_BOILER)["powered"],
                   3500, "town's starter boiler burns fuel above the upgraded workshops")
    present(replay)
    powered = []
    plume_tiles = {tiles[name] for name in AMBIENT["plume"]}
    for offset in range(4):
        if offset:
            replay.next_tick(render=True)
        steam = replay.previous.machine(*STARTER_BOILER)
        puffs = effect_samples(replay, plume_tiles)
        require(steam["powered"] and len(puffs) == 3 and puffs[0]["pixel"] == [64, 8]
                and all(puff["pixel"][0] < 64 for puff in puffs[1:]),
                "working town should show a fixed stack plume and two puffs drifting left")
        shot = replay.capture_now(f"settlement-town-steam-{offset}",
                                  "The active town stack emits from its raised mouth",
                                  puffs=puffs, hud_text=field_hud(replay))
        powered.append(shot)
    require(len({tuple(puff["pixel"][0] for puff in shot["puffs"][1:]) for shot in powered}) > 1,
            "town smog held still across four powered simulation ticks")
    replay.check("working town boiler emits from the extended stack and the smog drifts", topology=True)
    return {"stages": [camp, workshop | {"capture": workshop_capture}, town | {"capture": town_capture}],
            "powered_town": powered}


def daylight_cycle(replay, initial, underground):
    def sample(name, tick):
        require(replay.previous.mine["tick"] <= tick, f"missed the daylight sample at tick {tick}")
        replay.until_tick(tick)
        present(replay)
        horizon = hillside(replay)
        require(materials(replay) == underground, f"{name} changed the settled subsurface pixels")
        shot = replay.capture_now(f"strata-daylight-{name}", f"Camp at {name}",
                                  hillside=horizon, hud_text=field_hud(replay))
        replay.check(f"camp changes to {name} without recolouring underground", topology=True, hillside=horizon)
        return {"phase": name, "tick": tick, "hillside": horizon, "capture": shot["file"]}

    dusk = sample("dusk", 104 if "_settlement_sky" in replay.labels else 127)
    before, topology = replay.previous, replay.topology()
    replay.tap("a", "pause at dusk before the light cycle changes")
    replay.wait_frames(36)
    present(replay)
    replay.no_order_effect(before, topology, "pausing at the daylight transition")
    require(hillside(replay) == dusk["hillside"], "paused scenery advanced to night")
    replay.tap("b", "resume the daylight cycle")
    later = [sample("night", 128), sample("dawn", 192), sample("day", 256)]
    require(len({frame["hillside"]["sky_rgb"] for frame in [dusk, *later]}) == 4
            and later[-1]["hillside"] == initial,
            "the four visible lighting phases did not return to the original daylight")
    return {"initial_day": initial, "phases": [dusk, *later]}


def distance(origin, target):
    return abs(origin[0] - target[0]) + abs(origin[1] - target[1])


def position(replay, world_x, world_y):
    return [world_x * 8, (world_y - replay.previous.ui["scroll"]) * 8]


def cable_motion(replay, tiles):
    def depth_sample(depth):
        state = replay.advance(lambda snapshot: snapshot.lift["y"] == depth,
                               3000, f"operating lift cage reaches world row {depth}")
        present(replay)
        image = framebuffer(replay)
        cage = effect_samples(replay, {tiles[name] for name in ("LIFT_L", "LIFT_CARGO", "LIFT_ARMOURED")},
                              position(replay, SURFACE_X, depth))
        require(len(cage) == 1, f"rope fixture did not present the live lift at row {depth}")
        line = [image.getpixel((84, y)) for y in range(32, depth * 8)]
        map_cells = [background(replay, SURFACE_X, y, 1)[0] for y in range(4, 8)]
        rope_cells = [(157 if y == 4 else 158 + (y & 1), 0x0B) for y in range(4, depth)]
        require(map_cells[:len(rope_cells)] == rope_cells
                and all(tile not in (157, 158, 159) for tile, flags in map_cells[len(rope_cells):])
                and set(line) == {palette(replay, "bg", 3)[3]},
                f"lifting cable did not reach exactly the live cage at row {depth}")
        sample = {"cage": cage[0], "lift": state.lift, "cable_color": line[0],
                  "tip_world_y": depth * 8, "shaft_cells": map_cells,
                  "background_below_cage": image.getpixel((84, 58))}
        shot = replay.capture_now(f"strata-winding-cable-row-{depth}",
                                 f"The winding cable follows the cage to row {depth}", **sample)
        replay.check(f"winding cable reaches the cage at row {depth}", topology=True, cable=sample)
        return {**sample, "capture": shot["file"]}

    deeper = depth_sample(8)
    raised = depth_sample(5)
    require(raised["cable_color"] == deeper["cable_color"] == deeper["background_below_cage"]
            and raised["background_below_cage"] != deeper["background_below_cage"],
            "the winding cable remained visible below the raised cage")
    return {"deeper": deeper, "raised": raised}


def effect_samples(replay, tiles, origin=None):
    objects, _ = replay.oam()
    image = framebuffer(replay)
    return [object_sample(replay, sprite, objects, image)
            for sprite in objects if sprite[3] in tiles and (origin is None or sprite[1:3] == origin)]


def defence_frame(replay, prefix, stage, target_slot, pose_tiles, effect_tiles):
    state = replay.previous
    turret = state.machine(*TURRET_SITE)
    pad, _ = background(replay, *TURRET_SITE, 1)[0]
    origin = position(replay, *TURRET_SITE)
    poses = effect_samples(replay, pose_tiles, origin)
    require(len(poses) == 1, f"{prefix} {stage} did not show its expected pose inside the emplacement: {poses}")
    effects = effect_samples(replay, effect_tiles)
    sample = {
        "stage": stage, "tick": state.mine["tick"], "machine": turret, "world_cell": TURRET_SITE,
        "pad_tile": pad, "pose": poses[0], "effects": effects, "target_slot": target_slot,
        "target": state.enemies[target_slot] if target_slot is not None else None,
        "enemy_hp": [enemy["hp"] for enemy in state.enemies], "hud_text": field_hud(replay),
    }
    capture = replay.capture_now(f"{prefix}-{stage}", f"{prefix.upper()} {stage.replace('-', ' ')}", **sample)
    replay.check(f"{prefix} {stage.replace('-', ' ')}", topology=True, animation=sample)
    return {**sample, "capture": capture["file"]}


def hold_shot_in_panel(replay, projectile, prefix):
    before, topology = replay.previous, replay.topology()
    replay.tap("a", "open a site panel over the in-flight shot")
    capture = replay.screen(f"{prefix}-shot-covered", "The site panel obscures the paused projectile")
    require(not effect_samples(replay, projectile), "projectile appeared over the site panel")
    # Hold the panel longer than a simulation interval to distinguish pause from a delayed hit.
    replay.wait_frames(24)
    replay.no_order_effect(before, topology, "holding the firing state in the panel")
    replay.tap("b", "close the site panel and reveal the shot")
    present(replay)
    replay.no_order_effect(before, topology, "revealing the paused firing state")
    require(effect_samples(replay, projectile), "closing the panel did not restore the suspended shot")
    replay.check("panel paused and hid the in-flight shot", topology=True)
    return capture


def firing_cycle(replay, kind, tiles):
    basic = kind == TURRET
    turret_name, prefix = ("TURRET", "turret") if basic else ("ARC", "arc")
    lowered = {tiles[f"{turret_name}_{direction}"] for direction in ("L", "R")}
    rising = {tiles[f"{turret_name}_LIFT_R"]}
    raised = {tiles[f"{turret_name}_RAISED_R"]}
    projectile = {tiles[name] for name in (("SHOT0", "SHOT1") if basic else ("ARC_PULSE0", "ARC_PULSE1"))}
    sparks = {tiles["SPARK0"], tiles["SPARK1"]}
    all_effects = projectile | sparks
    replay.move(15, TURRET_SITE[1])
    for _ in range(24):
        state = replay.next_tick(render=True)
        machine = state.machine(*TURRET_SITE)
        require(machine and machine["hp"] and machine["kind"] == kind, f"paid {prefix} is not installed intact")
        if machine["phase"] == LOWERED:
            break
    else:
        raise AssertionError(f"{prefix} never lowered before acquisition")
    initial = defence_frame(replay, prefix, "lowered", None, lowered, all_effects)
    require(not initial["effects"], f"idle {prefix} was already rendering a projectile or spark")

    # Keep the state immediately before acquisition. Defence runs before threats can move.
    for _ in range(360):
        before = replay.previous
        state = replay.next_tick()
        if state.machine(*TURRET_SITE)["phase"] == RISING:
            present(replay)
            break
    else:
        raise AssertionError(f"{prefix} did not acquire a target in the next 360 ticks")
    first_tick = state.mine["tick"]
    lock = state.machine(*TURRET_SITE)["connected"] & 3
    threat_range = 5 if basic else 8
    in_range = [(distance(TURRET_SITE, (enemy["x"], enemy["y"])), slot)
                for slot, enemy in enumerate(before.enemies) if enemy["hp"]
                and distance(TURRET_SITE, (enemy["x"], enemy["y"])) <= threat_range]
    require(in_range and lock == min(in_range)[1] + 1,
            f"{prefix} did not lock the nearest live enemy in range: {in_range}, lock {lock}")
    target_slot = lock - 1
    raised_first = defence_frame(replay, prefix, "rising", target_slot, rising, all_effects)
    require(not raised_first["effects"] and raised_first["machine"]["powered"]
            and raised_first["enemy_hp"] == [enemy["hp"] for enemy in before.enemies],
            f"{prefix} launched or dealt damage during acquisition")

    flight = []
    panel_capture = None
    for stage, elapsed in (("launch", 1), ("travel", 2)):
        replay.next_tick(render=True)
        sample = defence_frame(replay, prefix, stage, target_slot, raised, projectile)
        machine = sample["machine"]
        require(machine["phase"] == FIRING and machine["powered"] and machine["connected"] & 3 == lock
                and sample["tick"] == first_tick + elapsed and sample["enemy_hp"] == raised_first["enemy_hp"],
                f"{prefix} did not keep its powered lock and intact target during {stage}")
        target = position(replay, sample["target"]["x"], sample["target"]["y"])
        origin = position(replay, *TURRET_SITE)
        weight = 2 * elapsed - 1
        expected_position = [((4 - weight) * start + weight * end) // 4
                             for start, end in zip(origin, target)]
        require(sample["effects"] and sample["effects"][0]["pixel"] == expected_position,
                f"{prefix} projectile missed the expected point {expected_position} during {stage}")
        closest = min(distance(effect["pixel"], target) for effect in sample["effects"])
        flight.append({**sample, "line_endpoints": [origin, target], "distance_to_target_pixels": closest})
        if basic and stage == "launch":
            panel_capture = hold_shot_in_panel(replay, projectile, prefix)
    require(flight[1]["distance_to_target_pixels"] < flight[0]["distance_to_target_pixels"],
            f"{prefix} projectile did not close on its target before impact")

    before_impact = replay.previous
    replay.next_tick(render=True)
    impact = defence_frame(replay, prefix, "impact", target_slot, raised, sparks)
    machine = impact["machine"]
    old_target = before_impact.enemies[target_slot]
    world_hit = [old_target["x"], old_target["y"]]
    expected_damage = 2 if basic else 5
    expected_hp = flight[1]["enemy_hp"].copy()
    expected_hp[target_slot] = max(0, expected_hp[target_slot] - expected_damage)
    require(machine["phase"] == IMPACT and impact["tick"] == first_tick + 3
            and impact["enemy_hp"] == expected_hp,
            f"{prefix} applied the wrong damage or changed a second target at impact")
    require([machine["connected"] >> 2, machine["tier"]] == world_hit
            and any(effect["pixel"] == position(replay, *world_hit) for effect in impact["effects"]),
            f"{prefix} spark did not appear at the pre-threat-update impact cell {world_hit}")

    state = replay.next_tick(render=True)
    recovery = defence_frame(replay, prefix, "recovery", None, lowered, all_effects)
    require(state.machine(*TURRET_SITE)["phase"] == LOWERED and recovery["enemy_hp"] == expected_hp
            and not recovery["effects"], f"{prefix} recovery repeated damage or leaked its effect")
    require(len({frame["pad_tile"] for frame in (initial, raised_first, *flight, impact, recovery)}) == 1,
            f"{prefix} moved the fixed emplacement during elevation")

    interval = 12 if basic else 8
    require(expected_hp[target_slot] > 0, f"{prefix} first target cannot demonstrate repeat cadence")
    for _ in range(interval - 1):
        state = replay.next_tick()
        repeating = state.machine(*TURRET_SITE)
        require((repeating["phase"] == IMPACT) == (state.mine["tick"] == impact["tick"] + interval),
                f"{prefix} repeat impact did not occur after its {interval}-tick cooldown")
    require(state.enemies[target_slot]["hp"] == max(0, expected_hp[target_slot] - expected_damage),
            f"{prefix} repeat shot missed the original live target")
    replay.check(f"{prefix} repeat shot preserved the {interval}-tick impact cadence", topology=True)
    return {"stages": [initial, raised_first, *flight, impact | {"hit_cell": world_hit}, recovery],
            "repeat_impact_tick": state.mine["tick"], "panel": panel_capture,
            "eligible_targets_at_acquisition": sorted(in_range), "projectile_tiles": sorted(projectile)}


def defence(replay):
    tiles, bg = atlas("obj"), atlas("bg")
    replay.open_gallery(8, 14, 12)
    replay.order(11, 8, RAIL, 4)
    replay.order(12, 8, DRILL, 12)
    replay.order(*TURRET_SITE, TURRET, 16)
    basic = firing_cycle(replay, TURRET, tiles)

    replay.purchase(1, bit=1, price=24)
    replay.purchase(3, bit=2, price=28)
    replay.order(7, SURFACE_Y, BOILER, 22)
    # Seed 51A7 sends a vine before the ooze. The ooze will survive the first
    # Arc hit and keep the same target alive through the repeat-impact test.
    replay.advance(lambda state: state.mine["wave"] == 2 and not state.hostiles(),
                   9000, "basic turret clears the second shallow wave before the Arc upgrade")
    replay.order(*TURRET_SITE, ARC, 18)
    arc = firing_cycle(replay, ARC, tiles)
    require(set(basic["projectile_tiles"]).isdisjoint(arc["projectile_tiles"]),
            "basic and Arc projectiles use overlapping art")
    require(basic["stages"][0]["pad_tile"] == arc["stages"][0]["pad_tile"] == bg["TURRET_PAD"],
            "the Arc upgrade did not preserve the fixed turret pad")
    return {"basic": basic, "arc": arc}
