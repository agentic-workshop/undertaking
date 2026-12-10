"""Check the mine's gauges, Start guide and purchasing power on the native LCD."""

from animation import lcd_palette, verify_bg_pixels
from enrichment_art import atlas
from native import (CONFIRM_SITE, CONTEXT, DISPATCH, FIELD, INFO, PANEL_TEXT_ROWS, PANEL_TEXT_TILES,
                    PANEL_TEXT_X, PANEL_TEXT_Y, TECH, require)
from stress import CASH_RESERVE, SINK


ACTIVE, PAUSED, CODEX = 1, 2, 5
CASH_REFUSAL = 12
GAUGE_ICONS = ("ICON_CASH", "ICON_ORE", "ICON_CREW", "ICON_THREAT", "ICON_POWER", "ICON_CLOCK",
               "ICON_ARROW", "ICON_WORK")
PAGE_TEXT = (
    ("CASH AND ORE", "CASH ON HAND", "OPERATING DEBT", "TOTAL ORE MINED", "ORE SOLD"),
    ("CREW AND THREATS", "1 WORKING / 0 IDLE", "HANDLES FREIGHT", "ACTIVE HOSTILES"),
    ("STEAM AND FUEL", "SUPPLY / DEMAND", "8 SUPPLIED, 2 NEEDED", "COAL TICKS LEFT"),
    ("DEPTH AND TRUCK", "SELECTED CURSOR ROW", "ORE / CAPACITY", "8 ORE OR TIMEOUT"),
    ("RESERVE", "KEEP $24 BACK", "DEBT BLOCKS NORMAL ORDERS", "$20 TO SPEND"),
    ("CREDIT", "FIRST ESSENTIAL COAL", "NON-TURRET REPAIRS", "BORROW TO $48", "PAY DEBT"),
    ("RECOVERY", "STARTER SEAM EMPTY", "BACKUP ROUTE CAN USE RESERVE", "COVER EACH ORDER"),
    ("PLACEMENT", "A OPENS ORDERS", "TUNNEL FROM", "ROCK ABOVE AND BELOW"),
    ("FREIGHT", "LINK RAIL TO SHAFT", "DRILL > CART > LIFT > CRANE", "ONE GRADE PER LOAD"),
)


def gauge_pixels(replay):
    image = replay.boy.screen.image.convert("RGB")
    colors = lcd_palette(replay)
    authored = replay.rom_span("_mine_hud_icons", 16 * len(GAUGE_ICONS))
    gauges = []
    for index, icon in enumerate(GAUGE_ICONS):
        row, column = divmod(index, 4)
        x = column * 5
        tiles = replay.hud_span(row, x, 5)
        attrs = replay.hud_span(row, x, 5, bank=1)
        slot = 149 + index
        require(tiles[0] == slot and attrs[0] == 0x0F,
                f"HUD {icon} is missing or uses the wrong CGB attributes")
        require(bytes(replay.compact_tile(slot)) == authored[index * 16:index * 16 + 16],
                f"HUD {icon} differs from its framed ROM pattern")
        verify_bg_pixels(replay, image, tiles, attrs, x, 16 + row, colors)
        y = 128 + 8 * row
        rims = [set(colors[(attr & 7) * 4 + 1:(attr & 7) * 4 + 3]) for attr in attrs]
        rails = [sum(image.getpixel((column, edge)) in rims[(column // 8) - x]
                     for column in range(x * 8, (x + 5) * 8)) for edge in (y, y + 7)]
        require(min(rails) >= 32, f"HUD {icon} is missing a visible horizontal frame: {rails}")
        gauges.append({"icon": icon, "slot": slot, "x": x * 8, "y": y, "frame_pixels": rails})
    return gauges


def capture_gauges(replay, name, title):
    capture = replay.screen(name, title)
    capture["gauges"] = gauge_pixels(replay)
    replay.check(title, hud_text=capture["hud_text"])
    return {"image": capture["file"], "values": capture["hud_text"], "gauges": capture["gauges"]}


def codex_page(replay, page, art, capture=True):
    title, *terms = PAGE_TEXT[page - 1]
    rows = replay.menu_text()
    require(replay.previous.ui["mode"] == CODEX and replay.panel_phase() == 4
            and replay.read_menu(0, trim=False)[27:] == f"{page}/{len(PAGE_TEXT)}"
            and rows[0].startswith(f"CODEX / {title}") and all(term in " ".join(rows[1:5]) for term in terms)
            and rows[-1] == "L/R PAGE   B BACK   START EXIT",
            f"wrong Codex content or navigation on page {page}: {rows}")
    if not capture:
        return
    shown = replay.screen(f"codex-{page:02}", f"Codex {page}/{len(PAGE_TEXT)}  {title.title()}")
    image = replay.boy.screen.image.convert("RGB")
    colors = lcd_palette(replay)
    for row in range(PANEL_TEXT_ROWS):
        y = PANEL_TEXT_Y + row
        tiles = replay.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES)
        attrs = replay.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES, bank=1)
        verify_bg_pixels(replay, image, tiles, attrs, PANEL_TEXT_X, y, colors)
    icons = []
    if page <= 4:
        pair = GAUGE_ICONS[2 * (page - 1):2 * page]
        for row, name in zip((1, 3), pair):
            x, y = PANEL_TEXT_X - 1, PANEL_TEXT_Y + row
            tile = art[name]
            attrs = replay.panel_map(x, y, bank=1)
            require(replay.panel_map(x, y) == [tile] and attrs[0] & 0x88 == 0x80,
                    f"Codex page {page} omitted or misbanked {name}")
            authored = replay.rom_span("_mine_bg_tiles", (tile + 1) * 16)[tile * 16:]
            require(bytes(replay.compact_tile(tile, 0)) == authored,
                    f"Codex page {page} {name} differs from its current ROM pattern")
            verify_bg_pixels(replay, image, [tile], attrs, x, y, colors)
            icons.append({"name": name, "tile": tile, "pixel": [x * 8, y * 8]})
    else:
        require(all(replay.panel_map(PANEL_TEXT_X - 1, PANEL_TEXT_Y + row)[0] not in
                    {art[name] for name in GAUGE_ICONS} for row in (1, 3)),
                f"Codex page {page} retained a preceding page's gauge icons")
    replay.check(f"Codex page {page} presented", topology=True, menu_text=rows, icons=icons)
    return {"page": page, "image": shown["file"], "rows": rows, "icons": icons}


def browse_codex(replay):
    art = atlas("bg")
    before = replay.previous
    paused = replay.tap("start", "Start opens the pause menu during live freight", measure=True)
    require(paused.ui["mode"] == PAUSED and paused.mine["truck_load"] == 6,
            "Start missed the held starter consignment")
    require(replay.menu_text()[1:4] == ["RESUME", "NEW SHIFT", "INFO / CODEX"],
            "Start changed the prior choices or no longer exposes Info / Codex")
    world = replay.topology()
    replay.choose("INFO / CODEX")
    replay.tap("a", "A enters the Start information codex", measure=True)
    pages = [codex_page(replay, 1, art)]
    replay.tap("left", "Left is bounded at the first guide page", measure=True)
    codex_page(replay, 1, art, capture=False)
    for page in range(2, len(PAGE_TEXT) + 1):
        replay.tap("right", f"Right opens Codex page {page}", measure=True)
        pages.append(codex_page(replay, page, art))
        replay.no_order_effect(paused, world, f"Codex page {page}")
    replay.tap("right", "Right is bounded at the last guide page", measure=True)
    codex_page(replay, len(PAGE_TEXT), art, capture=False)
    replay.tap("left", "Left returns to the preceding guide page", measure=True)
    codex_page(replay, len(PAGE_TEXT) - 1, art, capture=False)
    replay.wait_frames(32)
    replay.no_order_effect(paused, world, "holding the Codex at a freight handoff")
    replay.tap("b", "B returns to the focused Start guide choice", measure=True)
    require(replay.previous.ui["mode"] == PAUSED and replay.focused_menu_rows() == [3],
            "Codex back did not restore Start focus to Info / Codex")
    replay.no_order_effect(paused, world, "return to Start from Codex")
    replay.tap("a", "A reopens the Codex on page one", measure=True)
    codex_page(replay, 1, art, capture=False)
    resumed = replay.tap("start", "Start exits the Codex directly to mining", measure=True)
    require(resumed.ui["mode"] == ACTIVE and all(resumed.ui[key] == before.ui[key]
            for key in ("interaction", "x", "y", "scroll", "session")),
            "Codex exit did not restore the prior field and cursor")
    sold = replay.advance(lambda state: state.mine["sold"] > 0, 500, "held freight sale after Start exit")
    require(sold.mine["sold"] == 6 and sold.mine["revenue"] == 30 and sold.mine["tick"] > paused.mine["tick"],
            "the held consignment did not resume and sell at its exact grade and load")
    replay.check("held freight resumed and sold after the Codex", topology=True)
    return {"held_tick": paused.mine["tick"], "held_truck_load": paused.mine["truck_load"],
            "held_truck_timer": paused.mine["truck_timer"], "pages": pages,
            "resumed_sale_tick": sold.mine["tick"], "ore_sold": sold.mine["sold"],
            "sale_revenue": sold.mine["revenue"]}


def ordinary_order(replay):
    replay.open_panel("select", DISPATCH, "Open the Mine Office before the starter sale")
    replay.activate("RESEARCH", TECH)
    replay.choose("EXTRACTION", choices=4)
    before, world = replay.previous, replay.topology()
    price, cash = 24, before.mine["cash"]
    shortfall = price + CASH_RESERVE - cash
    require(price <= cash and shortfall > 0 and not before.mine["debt"],
            "reserve refusal fixture must have the price in the till and no debt")
    denied = replay.tap("a", "Ask to research Extraction without its reserve", measure=True)
    rows = replay.menu_text()
    notice = f"TILL {cash} KEEP {CASH_RESERVE} USE {cash - CASH_RESERVE} NEED {shortfall}"
    require(denied.ui["interaction"] == TECH and denied.ui["last_reason"] == CASH_REFUSAL
            and notice in rows, f"wrong reserve refusal: {rows}")
    replay.no_order_effect(before, world, "reserve refusal")
    replay.screen("reserve-shortfall", "Extraction price is in the till, with a reserve shortfall")
    replay.compare("MINE_FSM_INTERACTION", TECH, TECH, edge_id="menu_research_unavailable")
    replay.check("reserve refusal preserved mine and ledger", topology=True, menu_text=rows, shortfall=shortfall)
    replay.close_menus()

    replay.move(10, 8)
    replay.open_panel("a", CONTEXT, "Open shaft orders at the existing tip")
    replay.choose("SINK")
    before, world = replay.previous, replay.topology()
    price = 8
    proposed = replay.tap("a", "Preview an affordable shaft extension", measure=True)
    require(proposed.ui["interaction"] == CONFIRM_SITE, "affordable shaft extension did not reach its quote")
    replay.quote("SINK", price)
    quote = replay.menu_text()
    remaining = before.mine["cash"] - price
    funds = f'TILL ${before.mine["cash"]} SPENDABLE ${before.mine["cash"] - CASH_RESERVE}'
    require(funds in [" ".join(line.split()) for line in quote] and remaining >= CASH_RESERVE,
            f"shaft quote did not show till cash and purchasing power: {quote}")
    replay.no_order_effect(before, world, "shaft quote")
    replay.screen("reserve-quote", "Affordable shaft extension and funds after the order")
    settled = []
    committed = replay.tap("a", "Pay for the $8 shaft extension", measure=True,
                           on_settle=lambda: settled.append(replay.topology()))
    require(committed.ui["interaction"] == FIELD and committed.mine["cash"] == remaining
            and committed.mine["spent"] == before.mine["spent"] + price,
            "shaft extension did not debit its exact quoted cost")
    replay.verify_construction(SINK, 10, 8, world, settled[0], before, committed)
    replay.compare("MINE_FSM_CONSTRUCTION", 0, 1, "paid shaft extension", edge_id="construction_commit")
    replay.check("reserve held after the paid extension", topology=True, menu_text=quote)
    return {"denial": {"cash": cash, "required_reserve": CASH_RESERVE, "shortfall": shortfall, "rows": rows},
            "purchase": {"price": price, "after": remaining, "rows": quote}}


def guide(replay):
    require(replay.field_guide and replay.framed_hud and replay.order_funds,
            "candidate lacks the native field guide, framed gauges or purchasing power readouts")
    surface = capture_gauges(replay, "gauges-surface", "Eight gauges on the surface")
    purchase = ordinary_order(replay)
    below = capture_gauges(replay, "gauges-shaft", "Depth gauge follows the selected shaft row")
    replay.return_surface()
    replay.inspect()
    require(replay.previous.ui["interaction"] == INFO and replay.read_menu(0).startswith("LIFT"),
            "A no longer reaches site-specific lift information")
    replay.screen("site-info", "A and Info inspect the selected lift")
    replay.check("contextual A and Info open the selected lift")
    replay.close_menus()
    replay.advance(lambda state: state.mine["truck_load"] == 6 and not state.mine["truck_away"],
                   3000, "loaded starter truck before its first sale")
    truck = capture_gauges(replay, "gauges-loaded", "Loaded truck before the starter sale")
    require(truck["values"][1][3] == "6/8" and below["values"][1][2] != surface["values"][1][2],
            "the loaded freight and selected cursor did not exercise their gauges")
    codex = browse_codex(replay)
    return {"gauges": [surface, below, truck], "purchasing_power": purchase, "guide": codex}
