"""Native pad proof of shared track, exact ore custody and supported free-depth cuts."""

from native import GALLERY_FLOOR, RAIL_MASK, STRUCTURE_MASK, require
from stress import BOILER, DRILL, LAMP, RAIL, TUNNEL, TURRET

ARC = 7
FAST_CART = 8
ROOF_REFUSAL = (18, "NEEDS ROCK ABOVE")
FLOOR_REFUSAL = (19, "NEEDS ROCK BELOW")


class Shipments:
    """Follow settled holder changes through the grade-one plant in FIFO order."""

    def __init__(self, replay, drills):
        self.replay = replay
        self.stocks = {site: replay.ore(*site) for site in drills}
        self.carts = {}
        self.lift = None
        self.waiting = []
        self.sold = []

    def observe(self, before, state):
        mine, prior = state.mine, before.mine
        tick = mine["tick"]
        stocks = {site: self.replay.ore(*site) for site in self.stocks}
        for slot, (old, cart) in enumerate(zip(before.carts, state.carts)):
            if not old["load"] and cart["load"]:
                drill = state.machines[cart["target"]]
                site = drill["x"], drill["y"]
                if site in stocks:
                    source = before.machine(*site)
                    mined = self.stocks[site] - stocks[site]
                    dock = site[0] + (1 if site[0] < 10 else -1)
                    require(source["ore"] + mined - drill["ore"] == cart["load"]
                            and cart["tier"] == 1 and cart["x"] == dock and cart["y"] == site[1],
                            f"pickup at {site} did not debit the exact loaded ore")
                    self.carts[slot] = {"source": site, "cart": slot, "units": cart["load"],
                                        "dock": dock, "pickup_tick": tick, "loaded_columns": [dock]}
                    self.replay.check(f"cart picks up {cart['load']} ore at drill {site}", topology=True)
            shipment = self.carts.get(slot)
            if shipment and cart["load"]:
                columns = shipment["loaded_columns"]
                if columns[-1] != cart["x"]:
                    require(abs(columns[-1] - cart["x"]) == 1, "cart skipped a loaded track cell")
                    columns.append(cart["x"])
            if old["load"] and not cart["load"]:
                require(not before.lift["load"] and state.lift["load"] == old["load"]
                        and state.lift["y"] == old["y"] and state.lift["tier"] == old["tier"],
                        "loaded cart lost cargo at the shaft")
                self.lift = self.carts.pop(slot, None)
                if self.lift:
                    self.lift["lift_tick"] = tick
                    self.replay.check(f"lift takes the {self.lift['source']} cart batch")

        lift_delivered = before.lift["load"] - state.lift["load"]
        sold = mine["sold"] - prior["sold"]
        require(mine["revenue"] - prior["revenue"] == 5 * sold,
                "grade-one sale ledger disagrees with its physical load")
        lifted = max(0, lift_delivered)
        trucked = prior["crane_load"] + lifted - mine["crane_load"]
        require(trucked >= 0 and prior["truck_load"] + trucked == mine["truck_load"] + sold,
                "surface plant lost cargo between lift, crane, truck and sale")
        if lifted and self.lift:
            require(before.lift["y"] == state.lift["y"] == 4 and lifted == self.lift["units"],
                    "lift unloaded before presenting its whole tracked batch at the surface")
            self.waiting.append({**self.lift, "crane_tick": tick,
                                 "after_sold": prior["sold"] + prior["truck_load"] + prior["crane_load"],
                                 "truck_ticks": []})
            self.replay.check(f"surface crane accepts the {self.lift['source']} batch")
            self.lift = None

        for batch in self.waiting:
            first, last = batch["after_sold"], batch["after_sold"] + batch["units"]
            prev_trucked = prior["sold"] + prior["truck_load"]
            all_trucked = mine["sold"] + mine["truck_load"]
            if max(prev_trucked, first) < min(all_trucked, last):
                batch["truck_ticks"].append(tick)
            if mine["sold"] >= last:
                require(sold and mine["truck_away"] and batch["truck_ticks"],
                        "tracked cargo received credit without a truck departure")
                self.sold.append({**batch, "sale_tick": tick, "revenue": 5 * batch["units"]})
                self.replay.check(f"truck sells tracked ore from drill {batch['source']}")
        self.waiting = [batch for batch in self.waiting if mine["sold"] < batch["after_sold"] + batch["units"]]
        self.stocks = stocks


def shared_track(replay):
    replay.case = "two west drills and a boiler share the track"
    # Fund this paid route while the first drill still has ore. The untracked
    # boiler and starter drill are both installed before their rails go down.
    replay.fund(82)
    for x in range(6, 1, -1):
        replay.order(x, 8, TUNNEL, 2 + (9 - x) // 2)
    replay.order(4, 8, LAMP, 3)
    replay.order(5, 8, BOILER, 22)
    for x in range(7, 1, -1):
        replay.order(x, 8, RAIL, 4)
    require(replay.ore(2, 8) >= 18 and replay.ore(7, 8) > 0, "shared grade-one fixture has no ore")
    replay.order(2, 8, DRILL, 12)
    replay.move(5, 8)
    row = replay.topology()["cells"][8]
    require(all(row[x] & RAIL_MASK == 0x08 for x in range(2, 10))
            and [row[x] & STRUCTURE_MASK for x in (2, 5, 7)] == [1, 2, 1]
            and all(replay.previous.machine(x, 8)["connected"] for x in (2, 7)),
            "track or machinery was lost from a shared pad")
    replay.check("both connected drills, boiler and complete trunk", topology=True)
    replay.screen("01-rail-and-boiler", "Two drills share continuous rail through a boiler")

    shipments = Shipments(replay, [(2, 8), (7, 8)])
    replay.tick_observer = shipments.observe
    replay.advance(lambda state: len({batch["source"] for batch in shipments.sold}) == 2,
                   8500, "both west drills sell independently accounted shipments")
    first_sales = {}
    for batch in shipments.sold:
        first_sales.setdefault(batch["source"], batch)
    outer = first_sales[(2, 8)]
    require(outer["loaded_columns"] == list(range(3, 11))
            and first_sales[(7, 8)]["loaded_columns"] == [8, 9, 10],
            "cart did not physically cross both the boiler and the inner drill")

    # Keep the deeper drill on that same trunk and place a paired defence over
    # existing rail. Its capacitor becomes the cart's original service stop.
    replay.purchase(1, bit=1, price=24)
    replay.purchase(3, bit=2, price=28)
    replay.order(4, 8, TURRET, 16)
    replay.order(4, 8, ARC, 18)
    row = replay.topology()["cells"][8]
    require(row[4] & STRUCTURE_MASK == 5 and row[3] & STRUCTURE_MASK == 6
            and all(row[x] & RAIL_MASK == 0x08 for x in (3, 4)), "Arc placement broke its shared track")
    replay.purchase(0, bit=4, price=18)
    replay.order(5, 8, FAST_CART, 10)
    row = replay.topology()["cells"][8]
    require(row[5] == GALLERY_FLOOR | 0x10 | 2, "Fast Cart upgrade changed the boiler site")
    replay.check("boiler with fast track and paired Arc with plain track", topology=True)
    replay.move(4, 8)
    replay.screen("02-arc-on-track", "Arc and capacitor retain track over the outer drill route")
    commissioned = replay.previous.mine["tick"]
    replay.advance(lambda state: any(batch["source"] == (2, 8) and batch["pickup_tick"] >= commissioned
                                     for batch in shipments.sold),
                   8500, "outer drill ships through the Arc, capacitor and fast boiler track")
    replay.tick_observer = None
    later = next(batch for batch in shipments.sold
                 if batch["source"] == (2, 8) and batch["pickup_tick"] >= commissioned)
    require(later["loaded_columns"] == outer["loaded_columns"], "neither Arc component may break cart continuity")
    return {"first_sales": list(first_sales.values()), "sale_after_arc_and_fast_track": later}


def support_and_arbitrary_freight(replay):
    replay.restart(0x51A7)
    replay.case = "arbitrary galleries keep local roof and floor"
    replay.fund(106)
    replay.descend(28)
    replay.move(11, 20)
    replay.build(TUNNEL, price=3, cancel=True, image=("03-two-high-quote", "Two-cell excavation quote at depth 20"))
    replay.order(11, 20, TUNNEL, 3)
    replay.move(11, 22)
    replay.build(TUNNEL, refusal=ROOF_REFUSAL, image=("04-saved-roof", "This cut would leave no rock overhead"))
    replay.order(11, 23, TUNNEL, 3)
    replay.order(9, 21, TUNNEL, 3)
    replay.order(9, 28, TUNNEL, 4)
    replay.move(9, 26)
    replay.build(TUNNEL, refusal=FLOOR_REFUSAL, image=("05-saved-floor", "This cut would leave no rock underneath"))
    replay.order(9, 25, TUNNEL, 4)
    world = replay.topology()
    require(world["cells"][21][11] < GALLERY_FLOOR and world["cells"][26][9] < GALLERY_FLOOR
            and world["gallery_rows"] == [8, 20, 21, 23, 25, 28],
            "staggered galleries did not preserve both intact partitions")
    replay.check("lower-first and upper-first cuts retained the two partitions", topology=True)

    # Non-nominal depth 11 has Grade 1 in the default seed at x7. Its local
    # roof is the intact ore-bearing floor of the starter drift.
    for x in (9, 8, 7):
        replay.order(x, 11, TUNNEL, 2 + (9 - x) // 2)
    replay.order(8, 11, LAMP, 3)
    for x in (9, 8):
        replay.order(x, 11, RAIL, 4)
    require(replay.ore(7, 11) >= 6, "arbitrary service row lacks the surveyed ore")
    replay.order(7, 11, DRILL, 12)
    require(replay.previous.machine(7, 11)["connected"], "shaft did not connect free-depth work to its drill")
    shipped = Shipments(replay, [(7, 11)])
    replay.tick_observer = shipped.observe
    replay.advance(lambda state: bool(shipped.carts), 2500, "shared fleet assigns a cart at depth 11")
    replay.screen("06-arbitrary-depth-cart", "A native cart leaves the depth-11 drill with ore")
    replay.advance(lambda state: bool(shipped.sold), 4000, "free-depth ore reaches the surface truck")
    replay.tick_observer = None
    require(shipped.sold[0]["loaded_columns"] == [8, 9, 10], "non-nominal cart skipped its shaft route")
    replay.check("arbitrary-depth credit issued on truck departure", topology=True)
    return {"staggered_rows": world["gallery_rows"], "arbitrary_row_sale": shipped.sold[0]}


def tracks(replay):
    return {"shared_track": shared_track(replay), "tunnel_support": support_and_arbitrary_freight(replay)}
