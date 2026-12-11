"use strict";

(() => {
  // sim.h, world.h, fsm.def and sim_freight.c define the inspected layout and order.
  const DRILL = 1;
  const CRANE = 5;
  const HEAVY_DRILL = 6;
  const IDLE = 0;
  const LOADING = 2;
  const RETURNING = 3;
  const UNLOADING = 4;
  const SURFACE_Y = 4;
  const CART_CAPACITY = 6;
  const CRANE_CAPACITY = 8;
  const TRUCK_CAPACITY = 8;
  const CRANE_BATCH = 2;
  const CRANE_WAIT = 3;
  const HEAVY_DRILL_MAX_YIELD = 4;
  const PHASES = ["Idle", "Outbound", "Loading", "Returning", "Unloading"];
  const STAGES = ["drill", "cart", "lift", "crane", "truck", "sale"];

  class ObservationError extends Error {}

  function verify(condition, message) {
    if (!condition) throw new ObservationError(message);
  }

  function difference(after, before) {
    return (after - before) & 0xffff;
  }

  function isDrill(machine) {
    return machine && (machine.kind === DRILL || machine.kind === HEAVY_DRILL);
  }

  function sameLocation(first, second) {
    return first && second && first.x === second.x && first.y === second.y;
  }

  function siteKey(machine) {
    return `${machine.x},${machine.y}`;
  }

  function switched(before, after, from, to) {
    return before.phase === from && after.phase === to;
  }

  function balances(snapshot) {
    const { mine, machines, carts, lift } = snapshot;
    return [
      mine.extracted, mine.sold, mine.revenue,
      mine.crane_load, mine.truck_load, lift.load,
      ...carts.map(cart => cart.load),
      machines.reduce((total, machine) => total + machine.ore, 0),
    ];
  }

  function observeDrills(before, after, priorSites) {
    const pickups = new Map();
    for (const [index, cart] of after.carts.entries()) {
      const prior = before.carts[index];
      if (!switched(prior, cart, LOADING, RETURNING)) continue;
      const machine = after.machines[cart.target];
      verify(sameLocation(before.machines[prior.target], machine) && prior.y === cart.y && isDrill(machine) &&
        machine.y === cart.y && machine.tier === cart.tier &&
        !prior.load && cart.load > 0 && !pickups.has(cart.target) &&
        cart.load === Math.min(CART_CAPACITY, machine.ore + cart.load),
      "A cart pickup could not be matched to its source drill.");
      pickups.set(cart.target, { cart, slot: index });
    }

    const started = [];
    let extracted = 0;
    for (const [slot, machine] of after.machines.entries()) {
      if (!isDrill(machine)) continue;
      const prior = priorSites.get(siteKey(machine));
      const priorOre = isDrill(prior) ? prior.ore : 0;
      const pickedUp = pickups.get(slot)?.cart.load ?? 0;
      // Drills run before carts. A pickup can hide extraction on the same tick.
      const increase = machine.ore + pickedUp - priorOre;
      verify(increase >= 0 && increase <= (machine.kind === HEAVY_DRILL ? HEAVY_DRILL_MAX_YIELD : 2),
        "The drill inventories did not reconcile with the observed cart pickups.");
      extracted += increase;
      if (!priorOre && increase) started.push({ slot, machine, amount: increase });
    }
    verify(extracted === difference(after.mine.extracted, before.mine.extracted),
      "The drill inventories did not reconcile with the extraction ledger.");
    return { pickups, started };
  }

  function observeLift(before, after) {
    const prior = before.lift;
    const lift = after.lift;
    let pickup = null;
    let drop = null;
    if (switched(prior, lift, LOADING, RETURNING)) {
      const matches = before.carts.flatMap((cart, slot) => {
        const next = after.carts[slot];
        const source = before.machines[cart.target];
        return cart.y === prior.y && switched(cart, next, UNLOADING, IDLE) &&
          !next.load && cart.load > 0 && lift.load === cart.load && lift.tier === cart.tier &&
          isDrill(source) && source.y === cart.y && source.tier === cart.tier
          ? [{ cart, slot, source }] : [];
      });
      verify(matches.length === 1 && prior.y === prior.target && lift.target === SURFACE_Y && !prior.load,
      "The lift pickup could not be matched to the waiting cart.");
      [pickup] = matches;
    }
    if (switched(prior, lift, UNLOADING, IDLE)) {
      verify(prior.y === SURFACE_Y && !lift.load && prior.load > 0,
        "The lift discharge could not be matched to the surface crane.");
      drop = prior;
    }
    verify(pickup || drop || prior.load === lift.load,
      "Lift cargo changed without an observed transfer.");
    return { pickup, drop };
  }

  function observeSurface(before, after, drop, priorSites) {
    const prior = before.mine;
    const next = after.mine;
    const sold = difference(next.sold, prior.sold);
    const revenue = difference(next.revenue, prior.revenue);
    const deposited = drop?.load ?? 0;
    const available = prior.crane_load + deposited;
    const tier = prior.crane_load ? prior.crane_tier : drop?.tier;
    const moved = available - next.crane_load;
    const loaded = prior.truck_load + moved;
    const truckTier = prior.truck_load ? prior.truck_tier : tier;

    // Several machines can each transfer at most two units, before the truck sells.
    let craneBatches = 0;
    if (moved > 0) {
      craneBatches = after.machines.filter(machine => {
        const priorMachine = priorSites.get(siteKey(machine));
        const timer = priorMachine?.kind === CRANE ? priorMachine.timer : 0;
        return machine.kind === CRANE && machine.powered &&
          machine.timer === CRANE_WAIT && timer <= 1;
      }).length;
    }
    verify(available <= CRANE_CAPACITY && moved >= 0 && moved <= craneBatches * CRANE_BATCH &&
      loaded <= TRUCK_CAPACITY && loaded === next.truck_load + sold &&
      (!deposited || !prior.crane_load || drop.tier === tier) &&
      (!next.crane_load || next.crane_tier === tier) &&
      (!moved || (!prior.truck_away && tier === truckTier)) &&
      (!next.truck_load || next.truck_tier === truckTier),
    "The surface inventories did not reconcile with the bounded crane and truck transfers.");

    const hasDeparture = !prior.truck_away && Boolean(next.truck_away);
    const unitPrice = sold ? revenue / sold : 0;
    verify(hasDeparture === Boolean(sold) &&
      (sold ? !next.truck_load && unitPrice > 0 && Number.isInteger(unitPrice) : !revenue),
    "The truck departure did not reconcile with the sales ledger.");
    return {
      available, moved, tier,
      sale: sold ? { tier: truckTier, shipmentQuantity: sold, shipmentRevenue: revenue, unitPrice } : null,
    };
  }

  function range(rows, key) {
    const amounts = rows.map(row => row[key]);
    return { min: Math.min(...amounts), max: Math.max(...amounts) };
  }

  function exact(amount) {
    return { min: amount, max: amount };
  }

  function uniqueDistributions(rows) {
    return Array.from(new Map(rows.map(row =>
      [[row.crane, row.truck, row.sold, row.revenue].join(":"), row])).values());
  }

  function oreLabel(quantity) {
    if (quantity.min === quantity.max) return `${quantity.min} ore`;
    return `${quantity.min}–${quantity.max} ore`;
  }

  class MineFreightTracker {
    constructor() {
      this.snapshot = null;
      this.trace = null;
      this.failure = "";
      this.offline = "";
    }

    followNext() {
      this.trace = null;
      this.failure = "";
      return this.view();
    }

    update(snapshot, error = "Live freight telemetry is unavailable.", captureTransition) {
      if (!snapshot) {
        this.offline = error;
        if (this.trace && !this.trace.complete) this.failure ||= error;
        return this.view();
      }

      const before = this.snapshot;
      const wasOffline = this.offline;
      this.snapshot = snapshot;
      this.offline = "";

      if (snapshot.opening || before?.opening) return this.followNext();
      if (!before) return this.view();
      if (before.run_id !== snapshot.run_id ||
          before.ui.session !== snapshot.ui.session || before.mine.seed !== snapshot.mine.seed ||
          before.rom_sha256 !== snapshot.rom_sha256) {
        return this.followNext();
      }
      if (wasOffline || this.failure || this.trace?.complete) return this.view();

      // Selling a drained drill compacts the native machine table. The site
      // keeps its identity while the source and cart target get new ordinals.
      const trace = this.trace;
      if (trace?.location === "drill" || trace?.location === "cart") {
        const slot = snapshot.machines.findIndex(machine => isDrill(machine) && sameLocation(machine, trace.source));
        if (slot !== -1) trace.source.slot = slot;
      }

      const ticks = difference(snapshot.mine.tick, before.mine.tick);
      try {
        verify(!(snapshot.frame < before.frame) && !(snapshot.ticks < before.ticks),
          "The emulator clock moved backwards.");
        if (ticks === 0) {
          const previousBalances = balances(before);
          verify(balances(snapshot).every((amount, index) => amount === previousBalances[index]),
            "Freight changed between observations without a simulation tick.");
          return this.view();
        }
        verify(ticks === 1 && !snapshot.paused,
          "A simulation tick was missed or the freight observation was interrupted.");
        this.captureTransition = captureTransition;
        this.inspect(before, snapshot);
      } catch (error) {
        if (!(error instanceof ObservationError)) throw error;
        this.failure = error.message;
      } finally {
        this.captureTransition = undefined;
      }
      return this.view();
    }

    inspect(before, after) {
      const priorSites = new Map(before.machines.map(machine => [siteKey(machine), machine]));
      const { pickups, started } = observeDrills(before, after, priorSites);
      const { pickup, drop } = observeLift(before, after);
      const surface = observeSurface(before, after, drop, priorSites);
      const tick = after.mine.tick;
      if (!this.trace) {
        if (!started.length) return;
        const { slot, machine, amount } = started[0];
        this.trace = {
          source: { slot, x: machine.x, y: machine.y },
          tier: machine.tier, quantity: Math.min(CART_CAPACITY, amount),
          location: "drill", transitions: [], receipts: [], surface: null, complete: false,
        };
        this.record(null, "drill", tick, exact(this.trace.quantity), "Drill buffer began filling.");
      }

      const trace = this.trace;
      const source = after.machines[trace.source.slot];
      if (trace.location === "drill") {
        verify(isDrill(source) && sameLocation(source, trace.source) && source.tier === trace.tier,
          "The source drill could no longer be identified.");
        const pickupAtDrill = pickups.get(trace.source.slot);
        const cart = pickupAtDrill?.cart;
        trace.quantity = cart?.load ?? Math.min(CART_CAPACITY, source.ore);
        if (cart) {
          trace.cartSlot = pickupAtDrill.slot;
          trace.location = "cart";
          this.record("drill", "cart", tick, exact(cart.load), `Cart loaded at x ${cart.x}, y ${cart.y}.`);
        }
      }
      if (trace.location === "cart" && pickup?.slot === trace.cartSlot &&
          sameLocation(pickup.source, trace.source) && pickup.cart.y === trace.source.y &&
          pickup.cart.tier === trace.tier && pickup.cart.load === trace.quantity) {
        trace.location = "lift";
        this.record("cart", "lift", tick, exact(pickup.cart.load), `Lift loaded at gallery y ${pickup.cart.y}.`);
      } else if (trace.location === "cart") {
        const cart = after.carts[trace.cartSlot];
        verify(cart?.y === trace.source.y && cart.load === trace.quantity && cart.tier === trace.tier &&
          cart.target === trace.source.slot,
          "The followed cart unloaded without a matching lift pickup.");
      }
      if (trace.location === "lift" && drop) {
        verify(drop.load === trace.quantity && drop.tier === trace.tier,
          "The surface discharge did not match the followed lift load.");
        trace.location = "crane";
        trace.surface = [{ crane: drop.load, truck: 0, sold: 0, revenue: 0 }];
        this.record("lift", "crane", tick, exact(drop.load), "Lift discharged into the crane buffer.");
      } else if (trace.location === "lift") {
        verify(after.lift.load === trace.quantity && after.lift.tier === trace.tier,
          "The followed lift load changed without a surface discharge.");
      }
      if (trace.surface) this.advanceSurface(surface, tick);
    }

    record(from, to, tick, quantity, detail) {
      this.trace.transitions.push({ from, to, tick, quantity: quantity.min, quantityMax: quantity.max, detail });
      if (this.captureTransition) this.captureTransition(this.view(true));
    }

    advanceSurface(surface, tick) {
      const trace = this.trace;
      let distributions = trace.surface;
      if (surface.moved && distributions.some(row => row.crane)) {
        verify(surface.tier === trace.tier, "The crane transfer had a different ore grade.");
        const shifted = [];
        for (const row of distributions) {
          // C stores aggregate same-grade inventory. Enumerate every attribution
          // consistent with the transfer, without assuming an order for mixed ore.
          const min = Math.max(0, surface.moved - (surface.available - row.crane));
          const max = Math.min(surface.moved, row.crane);
          for (let amount = min; amount <= max; amount++) {
            shifted.push({ ...row, crane: row.crane - amount, truck: row.truck + amount, amount });
          }
        }
        const moved = range(shifted, "amount");
        distributions = uniqueDistributions(shifted.map(({ amount, ...row }) => row));
        trace.surface = distributions;
        this.record("crane", "truck", tick, moved,
          `Crane placed ${surface.moved} ore aboard in total.`);
      }
      const sale = surface.sale;
      if (sale && distributions.some(row => row.truck)) {
        verify(sale.tier === trace.tier, "The truck shipment had a different ore grade.");
        const moved = range(distributions, "truck");
        trace.receipts.push({
          ...sale, tick, quantity: moved.min, quantityMax: moved.max,
          revenue: moved.min * sale.unitPrice, revenueMax: moved.max * sale.unitPrice,
        });
        distributions = uniqueDistributions(distributions.map(row => ({
          crane: row.crane, truck: 0, sold: row.sold + row.truck,
          revenue: row.revenue + row.truck * sale.unitPrice,
        })));
        trace.surface = distributions;
        trace.complete = distributions.every(row => row.sold === trace.quantity);
        this.record("truck", "sale", tick, moved,
          `Truck sold ${sale.shipmentQuantity} ore for $${sale.shipmentRevenue} in total.`);
      }
    }

    view(atTransition = false) {
      const { snapshot, trace } = this;
      const paused = Boolean(snapshot?.paused);
      const tick = snapshot?.mine?.tick ?? null;
      const seed = snapshot?.mine?.seed ?? null;
      const status = this.offline ? "offline" : this.failure ? "lost" :
        snapshot?.opening ? "opening" : trace?.complete ? "complete" : trace ? "tracking" : "waiting";
      const sold = trace?.surface ? range(trace.surface, "sold") : exact(0);
      const revenue = trace?.surface ? range(trace.surface, "revenue") : exact(0);
      const uncertain = trace?.receipts.some(receipt => receipt.quantity !== receipt.quantityMax);
      let message = "Waiting for a drill buffer to start filling.";
      if (snapshot?.opening) message = "Choose New Game on the cartridge to start a shift.";
      if (trace) message = "Following the observed load.";
      if (uncertain) message = "Same-grade ore mixed. Individual sales may share credit for this load.";
      if (trace?.complete) message = uncertain
        ? "The full load sold. Its split across sales is uncertain."
        : "The full load sold.";
      if (this.failure) message = this.failure;
      if (this.offline) message = this.offline;

      return {
        status, tick, seed, paused, message,
        load: trace && {
          source: { ...trace.source }, tier: trace.tier, quantity: trace.quantity,
          ...(trace.location === "cart" && { cartSlot: trace.cartSlot }),
          sold: sold.min, soldMax: sold.max, revenue: revenue.min, revenueMax: revenue.max,
        },
        stages: this.stages(sold, atTransition),
        transitions: trace?.transitions.map(event => ({ ...event })) ?? [],
        receipts: trace?.receipts.map(receipt => ({ ...receipt })) ?? [],
      };
    }

    stages(sold, atTransition) {
      const { snapshot, trace } = this;
      if (!trace) return STAGES.map(id => ({ id, state: "pending", quantity: 0, quantityMax: 0, tick: null, detail: "" }));

      const current = trace.surface ? {
        crane: range(trace.surface, "crane"), truck: range(trace.surface, "truck"), sale: sold,
      } : { [trace.location]: exact(trace.quantity) };
      const split = Object.values(current).filter(amount => amount.max).length > 1;
      const cart = snapshot.carts[trace.cartSlot];
      const machine = snapshot.machines[trace.source.slot];
      const details = {
        drill: `Drill at x ${trace.source.x}, y ${trace.source.y} · Tier ${trace.tier}`,
        cart: `Gallery y ${trace.source.y}`,
        lift: "Shaft lift",
        crane: "Surface buffer",
        truck: "Surface transport",
        sale: `${oreLabel(sold)} from this load sold`,
      };
      if (!this.failure) {
        if (current.drill && !atTransition) details.drill += ` · ${machine?.ore ?? 0} of 8 ore buffered`;
        if (current.cart && cart) details.cart += ` · x ${cart.x} · ${PHASES[cart.phase]}`;
        if (current.lift) details.lift += ` · y ${snapshot.lift.y} · ${PHASES[snapshot.lift.phase]}`;
        if (current.crane?.max && !atTransition) details.crane += ` · ${snapshot.mine.crane_load} of 8 ore total`;
        if (current.truck?.max && !atTransition) details.truck += ` · ${snapshot.mine.truck_load} of 8 ore aboard`;
      }

      return STAGES.map(id => {
        const visits = trace.transitions.filter(event => event.to === id);
        const lastVisit = visits.at(-1);
        let state = "pending";
        let quantity = exact(0);
        if (lastVisit) {
          state = "complete";
          quantity = exact(trace.quantity);
          if (id === "truck") {
            quantity = range(trace.surface.map(row => ({ shipped: row.truck + row.sold })), "shipped");
          }
        }
        if (current[id]?.max) {
          quantity = current[id];
          if (this.failure && !trace.complete) state = "unknown";
          else if (quantity.min !== quantity.max) state = "unknown";
          else if (id === "sale" && trace.complete) state = "complete";
          else state = split ? "split" : "active";
        }
        return {
          id, state, quantity: quantity.min, quantityMax: quantity.max,
          tick: lastVisit?.tick ?? null, detail: details[id],
        };
      });
    }
  }

  if (typeof module !== "undefined" && module.exports) module.exports = MineFreightTracker;
  if (typeof window !== "undefined") window.MineFreightTracker = MineFreightTracker;
})();
