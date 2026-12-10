import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { closeMineStatus, launchPreview, panelOpening, restartShift, withReplay } from "./live-replay.mjs";

const expectedStops = [
  { edge: [null, "drill", 18, 2], holders: { drill: [7, 8, 2] } },
  { edge: ["drill", "cart", 65, 6], holders: { cart: [8, 8, 6] } },
  { edge: ["cart", "lift", 87, 6], holders: { lift: [10, 8, 6] } },
  { edge: ["lift", "crane", 98, 6], holders: { crane: [15, 4, 6] } },
  { edge: ["crane", "truck", 98, 2], holders: { crane: [15, 4, 4], truck: [16, 4, 2] } },
  { edge: ["crane", "truck", 101, 2], holders: { crane: [15, 4, 2], truck: [16, 4, 4] } },
  { edge: ["crane", "truck", 104, 2], holders: { truck: [16, 4, 6] } },
  { edge: ["truck", "sale", 109, 6], holders: {} },
];
const holderTiles = { drill: [4, 5, 6, 7], cart: [9, 10], lift: [13], crane: [29], truck: [32] };

const edgeKey = (edge) => edge && [edge.from, edge.to, edge.tick, edge.quantity];
const sameEdge = (edge, expected) => JSON.stringify(edgeKey(edge)) === JSON.stringify(expected);
const active = ({ state, id }) => id !== "sale" && ["active", "split", "unknown"].includes(state);

async function runHandoff(url) {
  return withReplay(url, async replay => {
    const { document, emulator, hashes, read, readWord, snapshots, states,
      errors, holds, handoffs, tracked, current, click, key, tap, until, advanceFrame, digest, memoryWrites, runCalls } = replay;
    const byId = (id) => document.getElementById(id);
    const markers = () => byId("ore-overlay").querySelectorAll("[data-holder]");
    const location = () => byId("ore-location").textContent;
    const mode = () => tracked()?.step?.state;
    const status = () => byId("handoff-feedback").textContent;
    const display = () => tracked().snapshot;
    const buttonEnabled = (id) => !byId(id).hidden && !byId(id).disabled;
    const canvas = () => byId("mainCanvas").framebuffer;
    const picture = () => digest(canvas());
    const actualOam = () => Array.from({ length: 40 }, (_, index) => {
      const record = 0xfe00 + index * 4;
      return { x: read(record + 1) - 8, y: read(record) - 16, tile: read(record + 2) };
    });
    assert(byId("mainCanvas").attributes["aria-describedby"].split(/\s+/).includes("ore-location"));

    function measureMarker(node, holder, [x, y, quantity]) {
      const { worldX, worldY, x: screenX, y: screenY, quantity: min, quantityMax: max,
        state, presentation } = node.dataset;
      assert.deepEqual([+worldX, +worldY, +min, +max], [x, y, quantity, quantity], `${holder} marker data`);
      const expectedPoint = [x * 8, (y - display().ui.scroll) * 8];
      assert.deepEqual([+screenX, +screenY], expectedPoint, `${holder} marker projection`);
      assert.equal(parseFloat(node.style.left), expectedPoint[0] * 100 / 160);
      assert.equal(parseFloat(node.style.top), expectedPoint[1] * 100 / 144);
      const { windowY, panel } = display().display;
      assert(+screenY >= 0 && +screenY + 8 <= windowY, `${holder} marker overlaps the HUD`);
      assert(!panel || +screenY + 8 <= panel.top || +screenY >= panel.bottom ||
        +screenX + 8 <= panel.left || +screenX >= panel.right, `${holder} marker overlaps the panel`);
      assert.equal(state, "certain");
      assert.match(location(), new RegExp(`\\b${quantity}\\b`));
      assert.equal(presentation, "sprite", `${holder} was rendered as a site`);
      const sprite = display().display.sprites.find(({ x, y, tile }) =>
        x === +screenX && y === +screenY && holderTiles[holder].includes(tile));
      assert(sprite, `no renderer sprite at the ${holder} marker`);
      assert(actualOam().some(({ x, y, tile }) => x === +screenX && y === +screenY && tile === sprite.tile),
        `${holder} sprite readback is absent from native OAM`);
      return { holder, world: [x, y], screen: expectedPoint, ore: quantity, presentation };
    }

    function confirmMarkers(holders) {
      const visible = markers();
      const expected = Object.keys(holders);
      assert.deepEqual(visible.map(({ dataset }) => dataset.holder).sort(), expected.toSorted());
      const areas = Array.from(tracked().stages.filter(active), ({ id }) => id);
      assert.deepEqual(areas.sort(), expected.toSorted(), "markers and graph disagree on custody");
      return visible.map((node) => {
        const holder = node.dataset.holder;
        const stage = tracked().stages.find(({ id }) => id === holder);
        const quantity = holders[holder][2];
        assert.deepEqual([stage.quantity, stage.quantityMax], [quantity, quantity], `${holder} graph amounts`);
        const row = document.querySelector(`[data-stage=${holder}]`);
        assert.equal(row.dataset.state, expected.length > 1 ? "split" : "active");
        assert.match(row.children.at(-1).textContent, new RegExp(`\\b${quantity} ore\\b`));
        return measureMarker(node, holder, holders[holder]);
      });
    }

    async function checkHeld(frames, expectedHolds = 0) {
      assert(emulator.isPaused && !emulator.isRewinding, "holder view did not stop normal emulation");
      assert.equal(emulator.ticks, display().ticks, "emulator advanced past the displayed settled frame");
      assert.equal(current().frame, display().frame);
      assert.equal(readWord(14), display().mine.tick);
      const capture = () => ({ ticks: emulator.ticks, sampleCount: snapshots.length,
        emulatorCalls: runCalls(), canvas: picture(), freight: tracked(), location: location(), status: status() });
      const before = capture();
      assert(canvas().some(Boolean), "no renderer pixels on the canvas");
      for (let frame = 0; frame < frames; ++frame) await advanceFrame();
      assert.deepEqual(capture(), before, "held HUD, graph, canvas or emulator moved across idle RAFs");
      assert.deepEqual(errors, [], "unexpected telemetry errors during a handoff");
      assert.equal(holds.length, expectedHolds, "intentional step hold tripped the stale-telemetry watchdog");
      return { frame: display().frame, nativeTicks: emulator.ticks, idleRafs: frames,
        emulatorCalls: runCalls(), canvasSha256: picture(), status: status() };
    }

    const movingHolders = { cart: new Set(), lift: new Set() };
    async function waitForStop(expected, limit = 900) {
      for (let frame = 0; frame < limit; ++frame) {
        // A delayed RAF may contain several LCD boundaries. The runner must still stop on the observed one.
        await advanceFrame(frame % 11 === 7 ? 64 : undefined);
        for (const { dataset } of markers()) {
          if (Object.hasOwn(movingHolders, dataset.holder)) {
            movingHolders[dataset.holder].add(`${dataset.worldX},${dataset.worldY}`);
          }
        }
        if (mode() === "held" && sameEdge(tracked().step.edge, expected)) return;
      }
      throw new Error(`No hold for ${expected.join("/")} at tick ${current()?.mine.tick}, last state: ${status()}`);
    }

    const stops = [];
    for (const [index, { edge, holders }] of expectedStops.entries()) {
      const before = { calls: runCalls(), ticks: emulator.ticks };
      if (index) click("next-handoff");
      await waitForStop(edge);
      const view = tracked();
      assert.deepEqual(handoffs.at(-1), view.step, "handoff controls disagree with the displayed freight state");
      assert.deepEqual(edgeKey(view.transitions.at(-1)), edge, "graph edge differs from the held handoff");
      assert.equal(view.transitions.length, index + 1, "a single action skipped or repeated a custody edge");
      const snapshot = display();
      const { tick, crane_load: crane, truck_load: truck, sold, revenue } = snapshot.mine;
      assert.equal(tick, edge[2]);
      assert.equal(snapshot.ui.session, 1);
      assert.equal(snapshot.mine.seed, 0x51a7);
      assert.equal(buttonEnabled("resume-live"), true, "cannot resume from a settled stop");
      assert.equal(buttonEnabled("next-handoff"), true, "cannot advance to another handoff from a settled stop");
      if (tick === 98) {
        assert.deepEqual([snapshot.lift.load, crane, truck], [0, 4, 2]);
        if (index === 3) {
          assert.equal(view.step.sharedFrame, true);
          assert.match(status(), /intermediate|same.*frame|share.*(?:frame|image)/i);
        } else {
          assert.equal(runCalls(), before.calls, "same-frame transfer advanced native emulation");
          assert.equal(emulator.ticks, before.ticks);
          assert.equal(picture(), stops.at(-1).canvasSha256, "same-frame transfer replaced the held canvas");
        }
      }
      assert.equal(byId("receipt-record").hidden, tick < 109);
      if (tick < 109) assert.deepEqual([sold, revenue], [0, 0]);
      const holderMarkers = confirmMarkers(holders);
      stops.push({ edge, sharedFrame: Boolean(view.step.sharedFrame), trackedMarkers: holderMarkers,
        native: { crane, truck, sold, revenue }, ...await checkHeld([0, 3, 4, 7].includes(index) ? 125 : 6) });
    }

    for (const [holder, positions] of Object.entries(movingHolders)) {
      assert(positions.size > 1, `${holder} did not move on the overlay while seeking its next handoff`);
    }

    assert.equal(tracked().status, "complete");
    assert.equal(tracked().receipts.length, 1);
    assert.equal(byId("receipt-revenue").textContent, "$30");
    assert.match(byId("receipt-sales").children[0].textContent, /6 ore × \$5 = \$30/);
    assert.match(location(), /6 ore sold/i);
    assert.deepEqual([readWord(0), readWord(4), readWord(6), readWord(14)], [62, 6, 30, 109]);
    const completedReceipt = tracked().receipts[0];

    key("keydown", "ArrowRight");
    key("keyup", "ArrowRight");
    await checkHeld(3);
    click("resume-live");
    await until(({ mine }) => mine.tick >= 111, "live simulation resumes after the sale");
    assert.equal(mode(), "live");
    assert.deepEqual(tracked().receipts, [completedReceipt]);
    const resumed = { tick: current().mine.tick, frame: current().frame, receiptRetained: true };

    const restart = await restartShift(tap, 2, async () => {
      await tap("Shift", ({ ui }) => ui.mode === 3, "copy the current seed in the editor");
      await tap("ArrowUp", ({ ui }) => ui.mode === 3, "increase the first seed digit");
    });
    assert.deepEqual([restart.mine.seed, restart.mine.tick, restart.mine.cash], [0x61a7, 0, 44]);
    assert.deepEqual(tracked().transitions, []);
    assert.deepEqual(tracked().receipts, []);
    assert.equal(markers().length, 0);
    assert.equal(byId("receipt-record").hidden, true);

    await until(() => markers().some(({ dataset }) => dataset.holder === "drill"), "fresh tracked drill on the new shift", 800);
    assert.equal(mode(), "live", "the query flag rearmed stepping during a native restart");
    assert.equal(tracked().transitions.length, 1);
    const freshLoad = { seed: restart.mine.seed, tick: current().mine.tick, source: tracked().load.source };

    key("keydown", "ArrowDown");
    const panned = await until(({ ui }) => ui.scroll > freshLoad.source.y && /above/i.test(location()),
      "pad scrolls the tracked drill above the field", 650);
    key("keyup", "ArrowDown");
    assert.equal(markers().length, 0);
    assert.match(location(), /above/i);
    assert.equal(panned.display.scrollY, (panned.ui.scroll % 32) * 8);
    const offscreen = { nativeScroll: panned.ui.scroll, location: location() };

    key("keydown", "ArrowUp");
    await until(({ ui }) => ui.scroll <= freshLoad.source.y, "pad returns to the tracked drill", 650);
    key("keyup", "ArrowUp");
    await until(() => markers().length === 1, "marker returns to the visible mine field");
    const [drillMarker] = markers();
    const returned = measureMarker(drillMarker, "drill", [freshLoad.source.x, freshLoad.source.y, tracked().load.quantity]);

    const inspectStatus = () => tap("z", ({ ui }) => ui.interaction === 5, "A opens Mine Status");
    for (let row = current().ui.y + 1; row <= 19; row++) {
      await tap("ArrowDown", ({ ui }) => ui.y === row, `move the reticle to row ${row}`);
    }
    assert.equal(markers().length, 1, "the source left the field before the Office opened");
    const { frames: visibleReveal } = await panelOpening(replay, "Shift", ({ ui }) => ui.interaction === 9);
    assert.deepEqual(visibleReveal.map(({ holders }) => holders), [["drill"], ["drill"], ["drill"], ["drill"]]);
    const openStatus = await inspectStatus();
    assert(openStatus.paused);
    assert.equal(markers().length, 1, "the panel hid the visible drill above its frame");
    const statusMarker = measureMarker(markers()[0], "drill",
      [freshLoad.source.x, freshLoad.source.y, tracked().load.quantity]);
    assert.equal(buttonEnabled("step-mode"), false, "step mode trapped native menu navigation");
    await closeMineStatus(tap);
    await until(({ display }) => display.panelPhase === 0, "the Office closes");

    key("keydown", "ArrowUp");
    await until(({ ui }) => ui.scroll === 0, "shift the native cursor and camera to the surface");
    key("keyup", "ArrowUp");
    await until(() => markers().length === 1, "marker returns to the surface camera");
    const { frames: coveredReveal } = await panelOpening(replay, "Shift", ({ ui }) => ui.interaction === 9);
    assert.deepEqual(coveredReveal.map(({ holders }) => holders), [["drill"], [], [], []],
      "the drill remains visible beside the smallest phase and disappears once covered");
    const coveredStatus = await inspectStatus();
    assert.equal(markers().length, 0, "the drill highlight overlaps the panel");
    const hiddenInMenu = location();
    assert.match(hiddenInMenu, /behind the cartridge menu/i);
    assert.equal(buttonEnabled("step-mode"), false, "step mode trapped native menu navigation");
    const nativeMenu = { visibleReveal, coveredReveal, statusMarker, hiddenInMenu,
      visibleAtTick: openStatus.mine.tick, hiddenAtTick: coveredStatus.mine.tick };
    await closeMineStatus(tap);
    await until(() => markers().length === 1, "marker returns after native menu cancellation");

    click("step-mode");
    await until(() => mode() === "held", "in-page Step mode freezes a live cartridge");
    const buttonHold = await checkHeld(8);
    click("next-handoff");
    await until(() => mode() === "advancing", "Next handoff starts seeking");
    click("resume-live");
    await until(() => tracked().transitions.length >= 2, "resumed live mode crosses a pending handoff", 900);
    assert.equal(mode(), "live", "cancelled seek stopped on a stale edge");
    assert(!emulator.isPaused);

    // Delay the runner's RAF without blocking the bridge watchdog or the rest of the page.
    const stalledFrame = current().frame;
    const stalledTicks = emulator.ticks;
    for (let frame = 0; frame < 125; ++frame) {
      await advanceFrame(undefined, { skipRaf: emulator.rafCancelToken });
    }
    assert.equal(current().frame, stalledFrame);
    assert.equal(emulator.ticks, stalledTicks);
    assert.equal(holds.length, 1);
    assert.match(holds[0], /settled cartridge frame/i);
    assert.equal(markers().length, 0, "a stale marker outlived native telemetry");
    assert.equal(buttonEnabled("step-mode"), false);
    const stale = { nativeTicks: stalledTicks, delayedRafs: 125, hold: holds[0], location: location() };
    await until(() => byId("signal").dataset.state === "live" && markers().length > 0,
      "fresh observations restore the live overlay");
    assert.deepEqual(errors, []);

    const secondSale = await until(() => tracked().status === "complete", "the new shift sells its first followed load", 1700);
    click("step-mode");
    await until(() => mode() === "held", "the newly completed trace can be held");
    click("next-handoff");
    const following = await until(() => mode() === "held" && tracked().step.edge?.to === "drill",
      "Next handoff picks up newly observed ore after a completed load", 500);
    assert.equal(following.ui.session, secondSale.ui.session);
    assert(following.mine.tick > secondSale.mine.tick);
    assert.equal(tracked().transitions.length, 1);
    assert.equal(tracked().receipts.length, 0);
    assert.equal(markers().length, 1);
    assert.equal(markers()[0].dataset.holder, "drill");
    const followedAfterSale = { saleTick: secondSale.mine.tick, next: edgeKey(tracked().step.edge),
      receiptCleared: byId("receipt-record").hidden, ...await checkHeld(8, 1) };
    assert(followedAfterSale.receiptCleared);
    assert.equal(memoryWrites(), 0);

    for (const { mine, machines, carts, lift } of snapshots) {
      const ore = mine.crane_load + mine.truck_load + lift.load +
        machines.reduce((sum, machine) => sum + machine.ore, 0) +
        carts.reduce((sum, cart) => sum + cart.load, 0);
      assert.equal(mine.extracted, mine.sold + ore, `ore ledger at tick ${mine.tick}`);
      assert.equal(44 + mine.revenue, mine.cash + mine.fuel_paid + mine.wages_paid + mine.spent,
        `cash ledger at tick ${mine.tick}`);
    }

    return {
      feature: "ONO-020",
      result: "pass",
      tester: "Codex handoff-preview replay",
      environment: { node: process.version, engine: "Binjgb WebAssembly", browserHost: "Node VM with DOM and RAF shims" },
      fsmDefinitionSha256: current().fsm_sha256,
      assets: Object.fromEntries(Object.entries({ ...hashes,
        "mine/build/ono-sendai-mine.noi": current().noi_sha256,
        "mine/tests/preview/handoff-replay.mjs": digest(readFileSync(new URL(import.meta.url))),
        "mine/tests/preview/live-replay.mjs": digest(readFileSync(new URL("./live-replay.mjs", import.meta.url))),
      }).sort()),
      snapshotCount: snapshots.length,
      freightUpdates: states.length,
      memoryWrites: memoryWrites(),
      stops,
      movingHolders: Object.fromEntries(Object.entries(movingHolders).map(([holder, positions]) => [holder, [...positions]])),
      receipt: completedReceipt,
      resumed,
      restart: { seed: restart.mine.seed, tick: restart.mine.tick, cash: restart.mine.cash, receiptCleared: true },
      freshLoad,
      nativePad: { offscreen, returned, nativeMenu },
      inPageControls: { buttonHold, cancelledSeekContinued: true },
      stale,
      followedAfterSale,
    };
  }, { allowTelemetryLoss: true });
}

const preview = await launchPreview();
try {
  console.log(JSON.stringify(await runHandoff(new URL("?step=1", preview.url).href), null, 2));
} finally {
  await preview.close();
}
