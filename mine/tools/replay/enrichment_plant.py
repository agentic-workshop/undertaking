"""Play the economy and steam-plant scenarios through the exact ROM's pad."""

from native import BUILD_ACTIONS, CONFIRM_TECH, CONTEXT, DISPATCH, RAIL_MASK, STATUS, TECH, require
from stress import CASH_RESERVE


HAULAGE, EXTRACTION = 0, 1
FAST_CART_TECH, HEAVY_DRILL_TECH = 4, 1
DRILL, RAIL, BOILER, CRANE, HEAVY_DRILL, FAST_CART = (
    BUILD_ACTIONS.index(name) for name in ("DRILL", "RAIL", "BOILER", "CRANE", "HEAVY DRILL", "FAST CART")
)
ECONOMY_SEED = 3
STARTER_DRILL = (7, 8)
SURFACE_BOILER = (8, 4)
GALLERY_BOILER = (13, 24)
DEEP_DRILL = (12, 24)
CART_OUTBOUND = 1
BOILER_CHARGE_TICKS = 32
BOILER_CHARGE_PRICE = 2
SIM_POWER_LIFT = 1
ASSISTING_DRILL = (12, 8)
DRILL_NO_POWER = 3
FREIGHT_PENDING = 21


def accounts(replay, file, title):
    replay.open_panel("select", DISPATCH, "open mine office for accounts")
    replay.activate("ECONOMY", STATUS)
    replay.tap("right", "open accounts page", measure=True)
    state = replay.previous.mine
    rows = replay.menu_text()
    invest = 0 if state["debt"] else max(0, state["cash"] - CASH_RESERVE)
    balance = (f'DEBT ${state["debt"]} KEEP ${CASH_RESERVE} SPEND ${invest}' if replay.order_funds
               else f'DEBT ${state["debt"]} INVEST ${invest}')
    require(rows[0].startswith("ACCOUNTS") and
            f'SOLD {state["sold"]}' in rows[1] and f'ORE SALES ${state["revenue"]}' in rows[2] and
            " ".join(rows[4].split()) == balance,
            f"Accounts do not agree with the freight and reserve ledger: {rows}")
    if replay.order_funds:
        require(" ".join(rows[0].split()) == f'ACCOUNTS TILL ${state["cash"]} 2/2',
                f"Accounts omitted the till balance: {rows}")
    if "salvage" in state:
        require(f'SALVAGE ${state["salvage"]}' in rows[1], f"Accounts omitted the salvage ledger: {rows}")
    replay.screen(file, title)
    replay.check(title, menu_text=rows, invest=invest, reserve=CASH_RESERVE)
    replay.close_menus()
    return {"tick": state["tick"], "cash": state["cash"], "invest": invest,
            "debt": state["debt"], "sold": state["sold"], "revenue": state["revenue"]}


def first_sale(replay):
    ready = replay.advance(lambda state: state.mine["truck_load"] == 6 and
                           not state.mine["truck_away"], 3000, "starter truck docked with six ore")
    require(ready.mine["sold"] == ready.mine["revenue"] == 0, "starter sold before departure")
    replay.check("the loaded starter truck has yet to pay")
    receipt = replay.advance(lambda state: state.mine["sold"] > 0, 500, "starter truck departure")
    require(receipt.mine["sold"] == 6 and receipt.mine["revenue"] == 30 and
            receipt.mine["truck_away"] == 1 and receipt.mine["truck_load"] == 0,
            "starter truck must depart with six ore and credit $30")
    replay.check("the first starter sale pays on departure")
    return ready.mine, receipt.mine


def research(replay, index, bit, label, price, effects):
    replay.open_panel("select", DISPATCH, f"open mine office for {label.lower()}")
    replay.activate("RESEARCH", TECH)
    replay.choose(label, choices=4)
    before = replay.previous.mine
    state = replay.tap("a", f"review {label.lower()} capability", measure=True)
    require(state.ui["interaction"] == CONFIRM_TECH, f"{label} is unavailable after the starter sale")
    replay.quote(label, price)
    rows = replay.menu_text()
    normalized = " ".join(" ".join(row.split()) for row in rows)
    require(all(effect in normalized for effect in effects),
            f"{label} confirmation omitted its passive effect or installed unlock: {rows}")
    replay.screen(f"economy-{label.lower()}-quote", f"{label.title()} capability and quoted cost")
    replay.check(f"{label.title()} quote and capability", menu_text=rows)
    after = replay.tap("a", f"buy {label.lower()} using freight proceeds", measure=True)
    require(after.ui["interaction"] == TECH and after.mine["tech"] == before["tech"] | bit and
            after.mine["cash"] == before["cash"] - price and after.mine["spent"] == before["spent"] + price and
            after.mine["cash"] >= CASH_RESERVE and after.mine["sold"] == before["sold"],
            f"{label} did not debit exactly its quoted price while retaining the reserve")
    replay.check(f"{label.title()} purchased with a physical sale funding the order")
    replay.close_menus()
    return {"tick": after.mine["tick"], "charge": price, "cash_before": before["cash"],
            "cash_after": after.mine["cash"], "tech": after.mine["tech"], "quote_rows": rows}


def cart_crossing(replay, expected):
    def starter_cart_at(state, x):
        cart = state.carts[0]
        return (cart["x"] == x and cart["phase"] == CART_OUTBOUND and cart["timer"] == expected and
                state.machines[cart["target"]]["kind"] in (DRILL, HEAVY_DRILL) and
                (state.machines[cart["target"]]["x"], cart["y"]) == STARTER_DRILL)

    departure = replay.advance(lambda state: starter_cart_at(state, 10), 4800,
                               f"starter cart dispatch at {expected} ticks per cell")
    replay.check(f"starter cart dispatch at {expected} ticks per cell")
    middle = replay.advance(lambda state: starter_cart_at(state, 9), 200, "starter cart reaches column 9")
    dock = replay.advance(lambda state: state.carts[0]["x"] == 8, 200, "starter cart reaches its drill dock")
    ticks = [state.mine["tick"] for state in (departure, middle, dock)]
    require(ticks[1] - ticks[0] == ticks[2] - ticks[1] == expected,
            f"active cart did not move one cell per {expected} ticks: {ticks}")
    replay.check(f"starter cart dock at {expected} ticks per cell",
                 departure_tick=ticks[0], intermediate_tick=ticks[1])
    return {"ticks_per_cell": expected, "dispatch_tick": ticks[0], "middle_tick": ticks[1], "dock_tick": ticks[2]}


def logistics(replay):
    replay.case = "enrichment-logistics"
    replay.restart(ECONOMY_SEED)
    opening_topology = replay.topology_identity()
    opening = accounts(replay, "economy-starting-accounts", "Opening cash, debt and investable reserve")
    require(opening["cash"] == 44 and opening["invest"] == 20 and not opening["debt"],
            f"opening reserve changed: {opening}")
    ordinary = cart_crossing(replay, 4)
    before_sale, receipt = first_sale(replay)
    credited = accounts(replay, "economy-first-sale-accounts", "Starter sale shown in Accounts")
    require(credited["cash"] == receipt["cash"] and not credited["debt"] and
            before_sale["cash"] < CASH_RESERVE + 18 <= receipt["cash"],
            "Haulage had to retain the reserve from the first receipt at the time of sale")
    haulage = research(replay, HAULAGE, FAST_CART_TECH, "HAULAGE", 18,
                       ("CART TICKS/CELL 4 TO 3", "FAST CART BASE $10"))
    passive = cart_crossing(replay, 3)
    replay.move(9, 8)
    require(replay.can_order(10) and replay.previous.mine["sold"] == 6,
            "the first sale must cover the Fast Cart installation without a second receipt")
    replay.build(FAST_CART, price=10,
                 image=("economy-fast-cart-quote", "Installing Fast Cart on the starter rail for $10"))
    replay.check("first sale paid for the Fast Cart rail upgrade", topology=True)
    installed = cart_crossing(replay, 2)
    return {"topology_sha256": opening_topology, "opening_accounts": opening, "first_sale_accounts": credited,
            "haulage": haulage, "fast_cart_install_charge": 10, "cart_crossings": [ordinary, passive, installed]}


def sale_at_grade(replay, unit_price, limit=1000):
    before = replay.previous
    for _ in range(limit):
        state = replay.next_tick()
        units = state.mine["sold"] - before.mine["sold"]
        revenue = state.mine["revenue"] - before.mine["revenue"]
        if units and revenue == units * unit_price:
            require(state.mine["truck_away"] == 1 and state.mine["truck_load"] == 0,
                    "grade-specific revenue was posted before its truck departed")
            return {"tick": state.mine["tick"], "units": units, "revenue": revenue,
                    "cash_before": before.mine["cash"], "truck_load_before": before.mine["truck_load"],
                    "cash": state.mine["cash"], "fuel_paid": state.mine["fuel_paid"],
                    "wages_paid": state.mine["wages_paid"], "spent": state.mine["spent"]}
        before = state
    raise AssertionError(f"no grade-specific truck receipt at ${unit_price} per unit")


def extraction(replay, topology):
    replay.case = "enrichment-extraction"
    replay.restart(ECONOMY_SEED)
    require(replay.topology_identity() == topology, "investment paths did not share starting seed and topology")
    before_sale, receipt = first_sale(replay)
    require(before_sale["cash"] < CASH_RESERVE + 24 <= receipt["cash"],
            "the first sale must make Extraction affordable above reserve")
    capability = research(replay, EXTRACTION, HEAVY_DRILL_TECH, "EXTRACTION", 24,
                          ("DRILL CYCLE 18 TO 14T", "HEAVY DRILL BASE $24"))
    replay.descend(DEEP_DRILL[1])
    replay.open_gallery(DEEP_DRILL[1], DEEP_DRILL[0], 11)
    replay.order(11, DEEP_DRILL[1], RAIL, 6)
    replay.order(*DEEP_DRILL, HEAVY_DRILL, 26)
    drill = replay.previous.machine(*DEEP_DRILL)
    require(drill and drill["tier"] == 2 and drill["connected"], "the paid heavy drill missed its grade-two route")
    replay.check("Extraction funded a connected grade-two Heavy Drill", topology=True)
    replay.inspect()
    replay.screen("economy-heavy-drill", "Grade-two heavy drill on the paid extraction route")
    replay.close_menus()
    sale = sale_at_grade(replay, 8)
    require(sale["units"] == sale["truck_load_before"] == 6 and
            sale["cash_before"] < 22 + CASH_RESERVE <= sale["cash"],
            "the first deep shipment must make a sheltered boiler affordable above reserve")
    replay.check("grade-two freight travels to a paid truck receipt", cash_before_sale=sale["cash_before"])
    replay.move(7, 4)
    replay.build(BOILER, price=22,
                 image=("economy-sheltered-boiler-quote", "Grade-two freight funds a $22 sheltered boiler"))
    replay.check("Extraction route proceeds afford a second sheltered boiler", topology=True)
    return {"capability": capability, "drill": drill, "drill_install_charge": 26, "shipment": sale,
            "subsequent_boiler_install_charge": 22}


def salvage(replay):
    replay.case = "enrichment-drill-salvage"
    replay.restart(ECONOMY_SEED)
    replay.move(*STARTER_DRILL)
    replay.open_panel("a", CONTEXT, "inspect site orders while the starter seam holds ore")
    require(replay.ore(*STARTER_DRILL) > 0 and all("SELL DRILL" not in row for row in replay.menu_text()),
            "a productive starter drill offered a sale order")
    replay.screen("economy-salvage-ore-remains", "Sale unavailable while the starter seam holds ore")
    replay.check("productive drill site orders omit sale")
    replay.close_menus()
    first_sale(replay)
    replay.purchase(EXTRACTION, HEAVY_DRILL_TECH, 24)
    replay.order(*STARTER_DRILL, HEAVY_DRILL, 14)
    drill = replay.previous.machine(*STARTER_DRILL)
    require(drill["drill_basis"] == 26, f"heavy upgrade should retain the starter's documented $12 basis: {drill}")
    replay.order(*STARTER_DRILL, RAIL, 4)
    replay.move(*STARTER_DRILL)
    replay.advance(lambda state: replay.ready() and not replay.ore(*STARTER_DRILL) and
                   (state.machine(*STARTER_DRILL)["ore"] or state.carts[0]["phase"]),
                   7200, "exhausted starter seam with active freight")
    replay.retire_drill(*STARTER_DRILL, 13, refusal=(FREIGHT_PENDING, "WAIT FOR ORE HAULAGE"),
                        image=("economy-salvage-freight-pending", "Sale refused while the exhausted drill still owns freight"))
    replay.advance(lambda state: state.mine["sold"] == 48, 4000, "starter seam fully extracted and sold")
    cart = replay.previous.carts[0]
    require(not replay.ore(*STARTER_DRILL) and not replay.previous.machine(*STARTER_DRILL)["ore"] and
            not cart["phase"] and not freight_in_transit(replay.previous),
            "the starter seam still had freight when reviewing retirement")
    replay.retire_drill(*STARTER_DRILL, 13, cancel=True,
                        image=("economy-salvage-quote", "Exhausted heavy drill is quoted at $13 salvage"))
    require(replay.previous.machine(*STARTER_DRILL)["drill_basis"] == 26,
            "cancelling retirement removed the exhausted drill or changed its basis")
    replay.retire_drill(*STARTER_DRILL, 13)
    x, y = STARTER_DRILL
    require(replay.topology()["cells"][y][x] & RAIL_MASK, "paid starter rail was lost on retirement")
    statement = accounts(replay, "economy-salvage-accounts", "Accounts shows ore sales and separate salvage")
    require(replay.previous.mine["salvage"] == 13 and statement["sold"] == 48 and statement["revenue"] == 240,
            "salvage did not remain separate from $240 in ore receipts")
    return {"drill": STARTER_DRILL, "basis": 26, "proceeds": 13, "accounts": statement}


def inspect_boiler(replay, location, rating, status, file, title):
    require((replay.previous.ui["x"], replay.previous.ui["y"]) == location, "wrong boiler selected")
    replay.inspect()
    machine = replay.previous.machine(*location)
    rows = replay.menu_text()
    risk = "SURFACE / SHELTERED" if location[1] == 4 else "GALLERY / EXPOSED"
    require(machine and machine["kind"] == BOILER and rows[0] == "BOILER" and rows[2] == risk and
            f'HP {machine["hp"]}/{machine["max_hp"]}' in rows[3] and f"STEAM {rating}" in rows[3] and
            f'COAL TICKS {machine["timer"]}' in rows[4] and status in rows[4],
            f"boiler Info did not describe its settled machine state: {rows}, {machine}")
    replay.screen(file, title)
    replay.check(title, menu_text=rows, boiler=machine)
    replay.close_menus()
    return rows


def sheltered_charge(replay):
    replay.case = "enrichment-sheltered-steam"
    replay.restart(ECONOMY_SEED)
    charges = []
    before = replay.previous
    for _ in range(2 * BOILER_CHARGE_TICKS + 3):
        state = replay.next_tick()
        surface, old = state.machine(*SURFACE_BOILER), before.machine(*SURFACE_BOILER)
        if surface["powered"] and not old["timer"]:
            require(surface["timer"] == BOILER_CHARGE_TICKS - 1 and
                    state.mine["fuel_paid"] - before.mine["fuel_paid"] == BOILER_CHARGE_PRICE,
                    "one coal charge must buy 32 firing ticks for $2")
            replay.check("sheltered boiler bought one 32-firing-tick coal charge")
            charges.append(state.mine["tick"])
        elif surface["powered"]:
            require(surface["timer"] == old["timer"] - 1 and state.mine["fuel_paid"] == before.mine["fuel_paid"],
                    "a firing tick must use existing coal before charging again")
        else:
            require(surface["timer"] == old["timer"], "standby consumed sheltered coal")
        if len(charges) == 2:
            break
        before = state
    require(len(charges) == 2 and charges[1] - charges[0] == BOILER_CHARGE_TICKS,
            f"expected two sheltered charge ticks separated by powered work: {charges}")
    replay.move(*SURFACE_BOILER)
    info = inspect_boiler(replay, SURFACE_BOILER, 8, "FIRING", "boiler-sheltered-info",
                          "Sheltered boiler, 8 steam and live coal timer")
    return {"inspect_rows": info, "charge_ticks": charges, "ticks_per_charge": BOILER_CHARGE_TICKS,
            "charge": BOILER_CHARGE_PRICE}


def selected_boiler(state):
    surface = state.machine(*SURFACE_BOILER)
    gallery = state.machine(*GALLERY_BOILER)
    return surface["powered"], gallery["powered"]


def freight_in_transit(state):
    return sum(cart["load"] for cart in state.carts) + state.lift["load"] + (
        state.mine["crane_load"] + state.mine["truck_load"]
    )


def freight_custody(state):
    return [(cart["load"], cart["tier"]) for cart in state.carts] + [
        (state.lift["load"], state.lift["tier"]),
        (state.mine["crane_load"], state.mine["crane_tier"]),
        (state.mine["truck_load"], state.mine["truck_tier"]),
    ]


def gallery_steam(replay):
    replay.case = "enrichment-exposed-steam"
    replay.restart(ECONOMY_SEED)
    first_sale(replay)
    replay.purchase(EXTRACTION, HEAVY_DRILL_TECH, 24)
    replay.order(9, 4, CRANE, 12)
    replay.open_freight_line(8, ASSISTING_DRILL[0], 11)
    replay.descend(GALLERY_BOILER[1])
    replay.open_gallery(GALLERY_BOILER[1], GALLERY_BOILER[0], 11)
    replay.order(11, GALLERY_BOILER[1], RAIL, 6)
    replay.move(*GALLERY_BOILER)
    replay.fund(24)
    replay.move(*GALLERY_BOILER)
    replay.build(BOILER, price=24, image=("boiler-gallery-quote", "Exposed 10-steam boiler order for $24"))
    replay.check("the exposed boiler was installed through its paid site order", topology=True)
    replay.order(*DEEP_DRILL, HEAVY_DRILL, 26)
    replay.move(*GALLERY_BOILER)

    low = replay.advance(lambda state: 0 < state.mine["demand"] <= 8 and selected_boiler(state) == (1, 0),
                         5000, "sheltered dispatch at demand up to eight")
    require(low.mine["power"] == 8, "sheltered dispatch did not supply eight steam")
    low_info = inspect_boiler(replay, GALLERY_BOILER, 10, "STANDBY", "boiler-gallery-standby",
                              "Exposed boiler on standby while sheltered steam meets demand")
    high = replay.advance(lambda state: 8 < state.mine["demand"] <= 10, 5000, "gallery dispatch above eight")
    require(high.mine["power"] == 10 and selected_boiler(high) == (0, 1),
            "a healthy gallery boiler must supply 9–10 demand without a second fire")
    high_info = inspect_boiler(replay, GALLERY_BOILER, 10, "FIRING", "boiler-gallery-firing",
                               "Exposed boiler supplies the higher steam demand")

    gallery_slot = next(index for index, machine in enumerate(replay.previous.machines)
                        if (machine["x"], machine["y"]) == GALLERY_BOILER)
    target = replay.advance(lambda state: state.machine(*GALLERY_BOILER)["powered"] and any(
        enemy["hp"] and enemy["target"] == gallery_slot and enemy["y"] == GALLERY_BOILER[1]
        for enemy in state.enemies
    ), 14000, "hostile targets the firing gallery boiler")
    require(target.machine(*SURFACE_BOILER)["hp"] == target.machine(*SURFACE_BOILER)["max_hp"],
            "the protected surface boiler took gallery combat damage")
    replay.check("hostile chose the exposed firing boiler", gallery_slot=gallery_slot)
    damaged = replay.advance(lambda state: state.machine(*GALLERY_BOILER)["hp"] <
                             state.machine(*GALLERY_BOILER)["max_hp"], 3200, "hostile damages exposed boiler")
    replay.screen("boiler-hostile-damage", "Hostile damage to the exposed boiler")
    replay.check("the exposed boiler took hostile damage")
    disabled = replay.advance(lambda state: not state.machine(*GALLERY_BOILER)["hp"],
                              5500, "hostile disables exposed boiler")
    replay.check("the hostile disabled the exposed boiler without erasing ore")
    disabled_info = inspect_boiler(replay, GALLERY_BOILER, 10, "DISABLED", "boiler-gallery-disabled",
                                   "Exposed boiler disabled after a hostile strike")

    fallback = replay.advance(lambda state: selected_boiler(state) == (1, 0) and state.lift["load"] > 0 and
                              state.mine["powered"] & SIM_POWER_LIFT, 900,
                              "sheltered fallback with a loaded lift")
    require(fallback.mine["power"] == 8 and not fallback.machine(*GALLERY_BOILER)["hp"] and
            fallback.machine(*SURFACE_BOILER)["hp"] == fallback.machine(*SURFACE_BOILER)["max_hp"],
            "the sheltered plant did not sustain lift power during the exposed plant outage")
    replay.check("the sheltered boiler retains power to a loaded lift during the gallery outage",
                 ore_in_transit=freight_in_transit(fallback))
    replay.screen("boiler-fallback-freight", "Cargo retained on sheltered steam with the gallery boiler disabled")
    replay.order(*ASSISTING_DRILL, HEAVY_DRILL, 14)
    replay.move(*GALLERY_BOILER)
    curtailed = replay.advance(lambda state: 8 < state.mine["demand"] <= 10 and
                               selected_boiler(state) == (1, 0), 4000,
                               "sheltered fallback under renewed high demand")
    require(curtailed.mine["power"] == 8 and any(not machine["powered"] and machine["phase"] == DRILL_NO_POWER
            for machine in curtailed.machines if machine["kind"] in (DRILL, HEAVY_DRILL)),
            "the damaged plant failed to reveal a curtailed drill above eight steam")
    replay.check("the disabled gallery boiler leaves a drill short of steam under renewed demand")
    before_repair = replay.previous
    restored = replay.repair(*GALLERY_BOILER)
    after_repair = replay.previous
    repair_price = after_repair.mine["spent"] - before_repair.mine["spent"]
    require(repair_price == 10 and restored["hp"] == restored["max_hp"] and
            after_repair.mine["extracted"] == before_repair.mine["extracted"] and
            after_repair.mine["sold"] == before_repair.mine["sold"] and
            freight_custody(after_repair) == freight_custody(before_repair),
            "the $10 boiler repair changed cargo custody")
    replay.check("paid boiler repair restores integrity with cargo still in custody", repair_price=repair_price)
    recovered = replay.advance(lambda state: 8 < state.mine["demand"] <= 10 and
                               selected_boiler(state) == (0, 1), 5000, "return to gallery dispatch")
    require(recovered.mine["power"] == 10, "repair did not restore 10-steam gallery capacity")
    replay.check("gallery dispatch resumed at the repaired boiler")
    receipt = sale_at_grade(replay, 8)
    require(receipt["units"] == receipt["truck_load_before"] == 6,
            "the repaired shift must deliver a six-ore grade-two consignment")
    replay.check("the working shift posted a further freight sale after boiler repair")
    return {"boiler": GALLERY_BOILER, "install_charge": 24, "low_demand": low.mine["demand"],
            "high_demand": high.mine["demand"], "low_info": low_info, "high_info": high_info,
            "first_damage_tick": damaged.mine["tick"], "disabled_tick": disabled.mine["tick"],
            "disabled_info": disabled_info, "fallback": {"power": fallback.mine["power"],
            "demand": fallback.mine["demand"], "ore_in_transit": freight_in_transit(fallback)},
            "curtailed_demand": curtailed.mine["demand"], "curtailed_tick": curtailed.mine["tick"],
            "repair_price": repair_price, "recovery_tick": recovered.mine["tick"], "receipt": receipt}


def plant(replay):
    logistics_path = logistics(replay)
    return {"seed": ECONOMY_SEED, "logistics": logistics_path,
            "extraction": extraction(replay, logistics_path["topology_sha256"]),
            "drill_salvage": salvage(replay), "sheltered_steam": sheltered_charge(replay),
            "exposed_steam": gallery_steam(replay)}
