"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const MineFreightTracker = require("../../tools/preview/freight-tracker");

const EMPTY_LIFT = { y: 4, target: 4, phase: 0, load: 0, tier: 0 };
const SOURCE = { x: 7, y: 8, kind: 1, ore: 0, tier: 1 };
const OTHER_DRILL = { x: 12, y: 8, kind: 1, ore: 0, tier: 2 };

// These fixtures model the sampled post-tick state. The production replay
// separately verifies full travel and dwell times with the cartridge rules.
class Shift {
  constructor() {
    this.tracker = new MineFreightTracker();
    this.snapshot = {
      frame: 100, run_id: 1, paused: false,
      ui: { session: 1 },
      mine: {
        seed: 0x51a7, tick: 10, extracted: 0, sold: 0, revenue: 0,
        crane_load: 0, crane_tier: 0, truck_load: 0, truck_tier: 0, truck_away: 0,
      },
      machines: [
        { x: 9, y: 4, kind: 5, ore: 0, timer: 0, powered: 1 },
        { x: 11, y: 4, kind: 5, ore: 0, timer: 0, powered: 1 },
        { ...SOURCE },
        { ...OTHER_DRILL },
      ],
      carts: [8, 24, 40, 56].map(y => ({ x: 10, y, phase: 0, target: 0, load: 0, tier: 0 })),
      lift: { ...EMPTY_LIFT },
    };
  }

  observe(captureTransition) {
    this.view = this.tracker.update(this.snapshot, undefined, captureTransition);
    return this.view;
  }

  next(change = () => {}, captureTransition) {
    this.snapshot = structuredClone(this.snapshot);
    this.snapshot.frame += 12;
    ++this.snapshot.mine.tick;
    for (const machine of this.snapshot.machines) {
      if (machine.kind === 5 && machine.timer) --machine.timer;
    }
    change(this.snapshot);
    return this.observe(captureTransition);
  }

  extract(ore, drill = 2) {
    return this.next(({ mine, machines }) => {
      machines[drill].ore += ore;
      mine.extracted += ore;
    });
  }

  loadCart(ore, simultaneousExtraction = 0) {
    this.next(({ carts }) => Object.assign(carts[0], { phase: 1, target: 2 }));
    this.next(({ carts }) => Object.assign(carts[0], { x: 8, phase: 2 }));
    return this.next(({ mine, carts, machines }) => {
      // Extraction precedes cart pickup within the same simulation tick.
      mine.extracted += simultaneousExtraction;
      machines[2].ore += simultaneousExtraction - ore;
      Object.assign(carts[0], { phase: 3, load: ore, tier: 1 });
    });
  }

  loadLift(ore) {
    this.next(({ carts, lift }) => {
      Object.assign(carts[0], { x: 10, phase: 4 });
      Object.assign(lift, { phase: 1, target: 8 });
    });
    this.next(({ lift }) => Object.assign(lift, { y: 8, phase: 2 }));
    return this.next(({ carts, lift }) => {
      Object.assign(carts[0], { phase: 0, load: 0, tier: 0 });
      Object.assign(lift, { phase: 3, load: ore, tier: 1, target: 4 });
    });
  }

  dockLift() {
    return this.next(({ lift }) => Object.assign(lift, { y: 4, phase: 4 }));
  }
}

function moveIntoTruck(snapshot, amount) {
  const { mine, machines } = snapshot;
  for (let left = amount; left > 0; left -= 2) {
    const machine = machines.find(item => item.kind === 5 && item.powered && item.timer === 0);
    assert.ok(machine, "fixture needs another crane or transfer interval");
    machine.timer = 3;
  }
  mine.crane_load -= amount;
  mine.truck_load += amount;
  mine.truck_tier = mine.crane_tier;
}

function ship(snapshot, observedUnitPrice) {
  const { mine } = snapshot;
  mine.sold += mine.truck_load;
  mine.revenue += mine.truck_load * observedUnitPrice;
  mine.truck_away = 1;
  mine.truck_load = 0;
  mine.truck_tier = 0;
}

function discharge(snapshot) {
  const { lift, mine } = snapshot;
  mine.crane_load += lift.load;
  mine.crane_tier = lift.tier;
  Object.assign(lift, EMPTY_LIFT);
}

test("same-gallery freight and unrelated truck sales do not claim the followed source", () => {
  const shift = new Shift();
  const { mine, machines } = shift.snapshot;
  // One other drill already buffered, one unrelated grade-two truck aboard.
  machines[3].ore = 2;
  Object.assign(mine, { extracted: 6, truck_load: 4, truck_tier: 2 });
  assert.equal(shift.observe().status, "waiting");

  const first = shift.extract(2);
  assert.deepEqual(first.load.source, { slot: 2, x: 7, y: 8 });
  assert.equal(first.stages[0].state, "active");
  shift.extract(2, 3);
  shift.next(({ carts }) => Object.assign(carts[0], { phase: 1, target: 3 }));
  shift.next(({ carts }) => Object.assign(carts[0], { phase: 2, x: 11 }));
  const otherPickup = shift.next(({ carts, machines }) => {
    machines[3].ore = 0;
    Object.assign(carts[0], { phase: 3, load: 4, tier: 2 });
  });
  assert.equal(otherPickup.stages[0].state, "active");
  assert.equal(otherPickup.stages[1].state, "pending");
  shift.next(({ carts, lift }) => {
    Object.assign(carts[0], { x: 10, phase: 4 });
    Object.assign(lift, { phase: 1, target: 8 });
  });
  shift.next(({ lift }) => Object.assign(lift, { y: 8, phase: 2 }));
  shift.next(({ carts, lift }) => {
    Object.assign(carts[0], { phase: 0, load: 0, tier: 0 });
    Object.assign(lift, { phase: 3, load: 4, tier: 2, target: 4 });
  });
  shift.dockLift();
  shift.next(snapshot => {
    discharge(snapshot);
    moveIntoTruck(snapshot, 4);
    ship(snapshot, 8);
  });
  shift.extract(2);
  shift.extract(2);
  const cart = shift.loadCart(6, 2);
  assert.equal(cart.load.quantity, 6);
  assert.equal(cart.stages[1].state, "active");
  assert.equal(shift.snapshot.machines[2].ore, 2);

  const lift = shift.loadLift(6);
  assert.equal(lift.stages[2].state, "active");
  assert.equal(lift.load.sold, 0);
  assert.deepEqual(lift.receipts, []);
});

test("an assigned slot keeps custody on an arbitrary row until the lift releases it", () => {
  const shift = new Shift();
  shift.snapshot.machines[2].y = 31;
  for (const cart of shift.snapshot.carts) cart.y = 64;
  shift.observe();
  shift.extract(2);
  shift.extract(2);
  shift.extract(2);
  const slot = 2;
  shift.next(({ carts }) => Object.assign(carts[slot], { y: 31, phase: 1, target: 2 }));
  shift.next(({ carts }) => Object.assign(carts[slot], { x: 8, phase: 2 }));
  const loaded = shift.next(({ carts, machines }) => {
    machines[2].ore = 0;
    Object.assign(carts[slot], { phase: 3, load: 6, tier: 1 });
  });
  assert.equal(loaded.load.cartSlot, slot);
  assert.match(loaded.stages[1].detail, /Gallery y 31 · x 8 · Returning/);
  shift.next(({ carts, lift }) => {
    Object.assign(carts[slot], { x: 10, phase: 4 });
    Object.assign(lift, { phase: 1, target: 31 });
  });
  shift.next(({ lift }) => Object.assign(lift, { y: 31, phase: 2 }));

  const inspectOther = new MineFreightTracker();
  inspectOther.snapshot = shift.snapshot;
  inspectOther.trace = structuredClone(shift.tracker.trace);
  const changedSlot = structuredClone(shift.snapshot);
  ++changedSlot.mine.tick;
  [changedSlot.carts[0], changedSlot.carts[slot]] = [changedSlot.carts[slot], changedSlot.carts[0]];
  assert.equal(inspectOther.update(changedSlot).status, "lost");

  const lifted = shift.next(({ carts, lift }) => {
    Object.assign(carts[slot], { y: 64, phase: 0, load: 0, tier: 0 });
    Object.assign(lift, { phase: 3, load: 6, tier: 1, target: 4 });
  });
  assert.equal(lifted.status, "tracking");
  assert.equal(lifted.stages[2].state, "active");
  assert.equal(lifted.transitions.at(-1).detail, "Lift loaded at gallery y 31.");
  assert.equal(lifted.load.cartSlot, undefined);
});

test("compacting the machine table keeps a load with its physical drill site", () => {
  const shift = new Shift();
  shift.snapshot.machines.splice(2, 0, { x: 12, y: 24, kind: 1, ore: 0 });
  shift.observe();
  shift.extract(2, 3);
  shift.extract(2, 3);
  shift.extract(2, 3);
  shift.next(({ carts }) => Object.assign(carts[0], { phase: 1, target: 3 }));
  shift.next(({ carts }) => Object.assign(carts[0], { x: 8, phase: 2 }));
  const loaded = shift.next(({ carts, machines }) => {
    machines.splice(2, 1);
    machines[2].ore = 0;
    Object.assign(carts[0], { target: 2, phase: 3, load: 6, tier: 1 });
  });
  assert.equal(loaded.status, "tracking");
  assert.deepEqual(loaded.load.source, { slot: 2, x: 7, y: 8 });
  assert.equal(loaded.load.cartSlot, 0);
  assert.equal(shift.loadLift(6).stages[2].state, "active");
});

test("observes a heavy drill's four-unit extraction from a cleavable seam", () => {
  const shift = new Shift();
  Object.assign(shift.snapshot.machines[2], { kind: 6, tier: 2 });
  shift.observe();
  const view = shift.extract(4);
  assert.equal(view.status, "tracking");
  assert.equal(view.load.tier, 2);
  assert.equal(view.load.quantity, 4);
  assert.equal(view.transitions[0].quantity, 4);
});

test("capacity can sell two followed units immediately and four on the next truck", () => {
  const shift = new Shift();
  Object.assign(shift.snapshot.mine, { truck_load: 6, truck_tier: 1, extracted: 6 });
  shift.observe();
  shift.extract(2);
  shift.extract(2);
  shift.extract(2);
  shift.loadCart(6, 2);
  shift.loadLift(6);
  shift.dockLift();

  const intermediate = [];
  const first = shift.next(snapshot => {
    discharge(snapshot);
    moveIntoTruck(snapshot, 2);
    ship(snapshot, 5);
  }, view => intermediate.push(view));
  assert.deepEqual(intermediate.map(view => [
    view.transitions.at(-1).to,
    ...view.stages.slice(3).map(stage => [stage.quantity, stage.state]),
    view.receipts.length,
  ]), [
    ["crane", [6, "active"], [0, "pending"], [0, "pending"], 0],
    ["truck", [4, "split"], [2, "split"], [0, "pending"], 0],
    ["sale", [4, "split"], [2, "complete"], [2, "split"], 1],
  ]);
  assert.equal(first.status, "tracking");
  assert.deepEqual(first.stages.slice(3).map(({ id, state, quantity }) => [id, state, quantity]), [
    ["crane", "split", 4], ["truck", "complete", 2], ["sale", "split", 2],
  ]);
  assert.deepEqual(first.transitions.slice(-3).map(({ from, to, tick, quantity }) => [from, to, tick, quantity]), [
    ["lift", "crane", first.tick, 6], ["crane", "truck", first.tick, 2], ["truck", "sale", first.tick, 2],
  ]);
  assert.deepEqual(first.receipts, [{
    tick: first.tick, tier: 1, quantity: 2, quantityMax: 2,
    revenue: 10, revenueMax: 10, shipmentQuantity: 8, shipmentRevenue: 40, unitPrice: 5,
  }]);

  // A menu pauses the game while the second part waits in the crane.
  const held = structuredClone(shift.snapshot);
  held.frame += 20;
  held.paused = true;
  const pauseView = shift.tracker.update(held);
  assert.equal(pauseView.paused, true);
  assert.deepEqual(pauseView.transitions, first.transitions);
  shift.snapshot = { ...held, paused: false };
  shift.next(({ mine }) => { mine.truck_away = 0; });
  shift.next();
  const secondLoading = shift.next(snapshot => moveIntoTruck(snapshot, 4));
  assert.equal(secondLoading.stages[4].quantity, 4);
  assert.equal(secondLoading.load.sold, 2);
  const last = shift.next(snapshot => ship(snapshot, 5));
  assert.equal(last.status, "complete");
  assert.deepEqual(last.receipts.map(receipt => [receipt.quantity, receipt.revenue]), [[2, 10], [4, 20]]);
  assert.equal(last.load.sold, 6);
  assert.equal(last.load.revenue, 30);
  assert.equal(shift.next().status, "complete");
});

test("combined same-grade crane stock carries a receipt allocation range", () => {
  const shift = new Shift();
  Object.assign(shift.snapshot.mine, {
    crane_load: 4, crane_tier: 1, truck_load: 6, truck_tier: 1, extracted: 10,
  });
  shift.observe();
  shift.extract(2);
  shift.extract(2);
  shift.loadCart(4);
  shift.loadLift(4);
  shift.dockLift();

  const first = shift.next(snapshot => {
    discharge(snapshot);
    moveIntoTruck(snapshot, 2);
    ship(snapshot, 5);
  });
  assert.equal(first.status, "tracking");
  assert.deepEqual(first.load, {
    source: { slot: 2, x: 7, y: 8 }, tier: 1, quantity: 4,
    sold: 0, soldMax: 2, revenue: 0, revenueMax: 10,
  });
  assert.equal(first.stages[3].state, "unknown");
  assert.deepEqual(first.receipts.map(receipt => [receipt.quantity, receipt.quantityMax]), [[0, 2]]);

  shift.next(({ mine }) => { mine.truck_away = 0; });
  shift.next();
  shift.next(snapshot => moveIntoTruck(snapshot, 4));
  shift.next();
  shift.next();
  const second = shift.next(snapshot => {
    moveIntoTruck(snapshot, 2);
    ship(snapshot, 5);
  });
  assert.equal(second.status, "complete");
  assert.deepEqual(second.receipts.map(receipt => [receipt.quantity, receipt.quantityMax]), [[0, 2], [2, 4]]);
  assert.equal(second.load.sold, 4);
  assert.equal(second.load.soldMax, 4);
  assert.equal(second.load.revenue, 20);
  assert.equal(second.load.revenueMax, 20);
  assert.match(second.message, /split across sales is uncertain/);
});

test("skipped observations lose the active path and Follow next starts at a new buffer fill", () => {
  const shift = new Shift();
  shift.observe();
  const started = shift.extract(2);
  const gap = shift.next(({ mine }) => { mine.tick += 2; });
  assert.equal(gap.status, "lost");
  assert.deepEqual(gap.transitions, started.transitions);
  assert.equal(gap.stages[0].state, "unknown");
  assert.match(gap.message, /missed/);
  assert.equal(shift.tracker.followNext().status, "waiting");
  assert.equal(shift.extract(2).status, "waiting");
  const next = shift.extract(2, 3);
  assert.deepEqual(next.load.source, { slot: 3, x: 12, y: 8 });
});

test("rewind, replacement and a same-seed new shift handle the previous load", () => {
  const shift = new Shift();
  shift.observe();
  shift.extract(2);
  const offline = shift.tracker.update(null, "Rewound.");
  assert.equal(offline.status, "offline");
  assert.equal(offline.message, "Rewound.");
  assert.equal(shift.observe().status, "lost");

  const replacement = new Shift().snapshot;
  replacement.run_id = 2;
  expectFresh(shift.tracker.update(replacement));

  shift.snapshot = replacement;
  shift.extract(2);
  const restart = new Shift().snapshot;
  restart.run_id = replacement.run_id;
  restart.ui.session = 2;
  expectFresh(shift.tracker.update(restart));
});

function expectFresh(view) {
  assert.equal(view.status, "waiting");
  assert.equal(view.load, null);
  assert.deepEqual(view.receipts, []);
  assert.deepEqual(view.transitions, []);
}

test("wraps the tick counter and rejects a sale without departure", () => {
  const shift = new Shift();
  shift.snapshot.mine.tick = 0xffff;
  shift.observe();
  const wrapped = shift.next(({ mine, machines }) => {
    mine.tick = 0;
    mine.extracted += 2;
    machines[2].ore = 2;
  });
  assert.equal(wrapped.tick, 0);
  assert.equal(wrapped.status, "tracking");
  const impossible = shift.next(({ mine }) => {
    mine.sold = 1;
    mine.revenue = 5;
  });
  assert.equal(impossible.status, "lost");
  assert.deepEqual(impossible.receipts, []);
});
