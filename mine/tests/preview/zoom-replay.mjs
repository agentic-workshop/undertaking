import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { closeMineStatus, launchPreview, withReplay, zoomReplay } from "./live-replay.mjs";

const args = parseArgs({ allowPositionals: true, options: { step: { type: "boolean" }, compare: { type: "boolean" } } });
const { step: stepped, compare } = args.values;
const [route = "mixed"] = args.positionals;

const plain = value => JSON.parse(JSON.stringify(value));
const reticle = sample => [sample.ui.x, sample.ui.y];
const canonical = ({ mine, machines, carts, lift, enemies }) => plain({ mine, machines, carts, lift, enemies });
const edgeKey = ({ from, to, tick, quantity }) => [from, to, tick, quantity];
const expectedGraphState = { 1: "MINE_ZOOM_OVERVIEW", 3: "MINE_ZOOM_DETAIL" };
const freightGraphState = ["MINE_FREIGHT_IDLE", "MINE_FREIGHT_OUTBOUND", "MINE_FREIGHT_LOADING",
  "MINE_FREIGHT_RETURNING", "MINE_FREIGHT_UNLOADING"];

async function runZoom(replay) {
  const { boot, current, tracked, until, click, advanceFrame, document, resizeObservers,
    emulator, snapshots, hashes, digest, frameOam, frameRegisters, errors, runCalls, memoryWrites } = replay;
  const tap = (key, condition, label, limit = 80) => replay.tap(key, condition, label, limit);
  assert.equal(boot.schema_version, 5);
  assert.equal(boot.display.zoom.scale, 0);
  assert.equal(boot.display.windowY, 0);
  assert.equal(boot.display.zoom.field, null);
  const byId = id => document.getElementById(id);
  const marker = id => document.querySelector(`[data-holder=${id}]`);
  const canvasHash = () => digest(byId("mainCanvas").framebuffer);
  const stages = [];
  const switches = [];
  const holds = [];
  const orders = [];

  const graph = byId("machine-model");
  graph.open = true;
  graph.dispatchEvent(new Event("toggle"));
  const graphSlot = [...resizeObservers.keys()][0];
  const picker = graph.querySelector("select");
  const graphState = () => graphSlot.querySelectorAll("[data-model-state]")
    .find(node => node.classList.contains("mm-node-current"))?.dataset.modelState;

  function verifyFrame(sample) {
    const { display, mine } = sample;
    const { zoom, scrollX, scrollY, windowY, windowX, lcdControl } = display;
    assert.deepEqual(frameRegisters.get(sample.ticks), [scrollX, scrollY, windowX, windowY, lcdControl]);
    assert.equal(windowY, 128);
    assert.equal(windowX, 7);
    assert(zoom.hudVisible);
    assert.equal(zoom.panelVisible, Boolean(display.panel));
    assert.equal(zoom.simulationTick, mine.tick);
    assert.deepEqual(plain(zoom.field), { left: 0, top: 0, right: 160, bottom: 128 });
    assert.deepEqual([zoom.reticleX, zoom.reticleY], reticle(sample));
    assert.deepEqual([zoom.cameraX & 255, zoom.cameraY & 255], [scrollX, scrollY]);
    const [x, y] = reticle(sample);
    const left = x * zoom.cellPixels - zoom.cameraX;
    const top = y * zoom.cellPixels - zoom.cameraY;
    assert(left >= 0 && left + zoom.cellPixels <= 160);
    assert(top >= 0 && top + zoom.cellPixels <= 128);
    return { frame: sample.frame, tick: mine.tick, clock: sample.ticks, scale: zoom.scale,
      camera: [zoom.cameraX, zoom.cameraY], registers: [scrollX, scrollY, windowX, windowY, lcdControl],
      generation: zoom.generation, reticle: reticle(sample), canvasSha256: canvasHash() };
  }

  async function changeScale(destination) {
    const office = ({ ui }) => ui.mode === 1 && ui.interaction === 9;
    await tap("Shift", office, "open Mine Office");
    await tap("ArrowUp", ({ ui }) => ui.interaction === 9 && ui.selection === 2, "select Return to Surface");
    const before = await tap("ArrowDown", ({ ui }) => ui.interaction === 9 && ui.selection === 3,
      `select Zoom to ${destination}×`);
    const after = await tap("z", ({ ui, display }) => ui.interaction === 0 && display.zoom.scale === destination,
      `present the ${destination}× mine`, 120);
    assert.deepEqual(reticle(after), reticle(before));
    assert(after.mine.tick === before.mine.tick || after.mine.tick === before.mine.tick + 1);
    if (after.mine.tick === before.mine.tick) assert.deepEqual(canonical(after), canonical(before));
    assert.notEqual(after.display.zoom.generation, before.display.zoom.generation);
    const shown = await until(({ frame, display }) => frame > after.frame && display.zoom.scale === destination,
      "a complete LCD frame of the new view");
    switches.push({ ...verifyFrame(shown), latchedFrame: after.frame, latchedTick: after.mine.tick,
      from: before.display.zoom.scale, requestTick: before.mine.tick });
  }

  async function move(key, axis, destination) {
    const delta = Math.sign(destination - current().ui[axis]);
    while (current().ui[axis] !== destination) {
      const next = current().ui[axis] + delta;
      await tap(key, ({ ui }) => ui[axis] === next, `move reticle ${axis} to ${next}`, 60);
    }
  }

  async function purchase(label, price, buildSelection) {
    const opened = await tap("z", ({ ui }) => ui.interaction === 1, `open Site Orders for ${label}`);
    const inBuild = buildSelection !== undefined;
    if (inBuild) {
      await tap("z", ({ ui }) => ui.interaction === 2, `open Build for ${label}`);
      for (let selection = 1; selection <= buildSelection; selection++) {
        await tap("ArrowDown", ({ ui }) => ui.interaction === 2 && ui.selection === selection, `select ${label}`);
      }
    }
    const quote = await tap("z", ({ ui }) => ui.interaction === (inBuild ? 6 : 10), `quote ${label}`);
    assert.equal(quote.mine.tick, opened.mine.tick);
    assert.equal(quote.mine.spent, opened.mine.spent);
    const committed = await tap("z", ({ ui }) => ui.interaction === 0, `confirm ${label}`);
    assert.deepEqual(reticle(committed), reticle(quote));
    assert(committed.mine.tick === quote.mine.tick || committed.mine.tick === quote.mine.tick + 1);
    assert.equal(committed.mine.spent - quote.mine.spent, price);
    const change = field => committed.mine[field] - quote.mine[field];
    const cashDebit = -change("cash") + change("revenue") + change("salvage") -
      change("fuel_paid") - change("wages_paid");
    assert.equal(cashDebit, price);
    orders.push({ label, site: reticle(committed), charge: price, tick: committed.mine.tick,
      quoteTick: quote.mine.tick, scale: committed.display.zoom.scale });
  }

  async function verifyGraph(scale) {
    picker.value = "zoom";
    picker.dispatchEvent(new Event("change"));
    await until(() => graphState() === expectedGraphState[scale], `machine graph shows the ${scale}× view`);
    const title = graphSlot.querySelector("title").textContent;
    const { cameraX, cameraY, generation } = current().display.zoom;
    assert(title.includes(`Camera ${cameraX}, ${cameraY} px · Generation ${generation}`));
    for (const edge of graphSlot.querySelectorAll("[data-edge]")) {
      assert.doesNotMatch(edge.attributes.d, /NaN|undefined/);
    }
  }

  async function holdAfter(action, requireEdge) {
    const callsBefore = runCalls();
    action();
    const sample = await until(() => tracked()?.step.state === "held", "hold a settled browser frame", 3500);
    const { edge, sharedFrame } = tracked().step;
    if (requireEdge) assert(edge);
    const still = () => [emulator.ticks, runCalls(), canvasHash(), tracked().transitions.length];
    const before = still();
    for (let frame = 0; frame < 12; frame++) await advanceFrame(frame % 2 ? 64 : undefined);
    assert.deepEqual(still(), before);
    assert(emulator.isPaused);
    const prior = holds.at(-1);
    if (edge && prior?.edge?.[2] === edge.tick && prior.frame === sample.frame) {
      assert(sharedFrame);
      assert.equal(prior.emulatorCalls, runCalls());
      assert.equal(prior.canvasSha256, canvasHash());
    }
    holds.push({ ...verifyFrame(sample), edge: edge ? edgeKey(edge) : null, sharedFrame,
      emulatorCalls: runCalls(), advanced: runCalls() > callsBefore });
  }

  async function observeStage(id) {
    const arrived = () => stepped ? tracked()?.step.edge?.to === id : tracked()?.transitions.some(edge => edge.to === id);
    if (stepped) {
      if (tracked().step.state === "live") await holdAfter(() => click("step-mode"), false);
      for (let remaining = 16; !arrived() && remaining > 0; remaining--) {
        await holdAfter(() => click("next-handoff"), true);
      }
      assert(arrived(), `step did not observe ${id}`);
    } else {
      await until(arrived, `live ${id} handoff`, 3500);
    }
  }

  async function verifyMarker(id) {
    const cartSlot = tracked().load.cartSlot;
    picker.value = id === "cart" ? `cart:slot:${cartSlot}` : "lift";
    picker.dispatchEvent(new Event("change"));
    const sample = await until(state => marker(id)?.dataset.presentation === "sprite" &&
      graphState() === freightGraphState[(id === "cart" ? state.carts[cartSlot] : state.lift).phase],
    `same-frame native ${id} marker and machine graph`);
    const { display } = sample;
    const { zoom } = display;
    const node = marker(id);
    const [x, y, worldX, worldY] = ["x", "y", "worldX", "worldY"].map(key => Number(node.dataset[key]));
    assert.deepEqual([worldX, worldY], [Math.floor((x + 4 + zoom.cameraX) / zoom.cellPixels),
      Math.floor((y + 4 + zoom.cameraY) / zoom.cellPixels)]);
    const oam = frameOam.get(sample.ticks);
    const visible = sprite => sprite.x === x && sprite.y === y;
    const native = (sprite, slot) => oam[slot * 4] === y + 16 && oam[slot * 4 + 1] === x + 8 &&
      oam[slot * 4 + 2] === sprite.tile;
    if (zoom.scale === 3) {
      const slot = Number(node.dataset.spriteSlot);
      assert(Number.isInteger(slot));
      const sprite = display.sprites.find(sprite => sprite.slot === slot && visible(sprite));
      assert(sprite && native(sprite, slot));
      assert((id === "cart" ? [9, 10] : [13]).includes(sprite.role));
    } else {
      assert(display.sprites.some(sprite => visible(sprite) &&
        oam.some((_, i) => i % 4 === 0 && native(sprite, i / 4))));
    }
    assert.equal(tracked().tick, sample.mine.tick);
    stages.push({ id, quantity: Number(node.dataset.quantity), point: [x, y], world: [worldX, worldY],
      graphState: graphState(), ...verifyFrame(sample) });
  }

  await tap("z", ({ ui }) => ui.mode === 1 && ui.session === 1, "start Undertaking from title");
  assert.equal(current().display.zoom.scale, 1);
  if (stepped) {
    await holdAfter(() => {}, true);
    assert.equal(tracked().step.edge.to, "drill");
    click("resume-live");
  }
  await move("ArrowDown", "y", 8);
  if (route === "detail") await changeScale(3);
  await verifyGraph(route === "detail" ? 3 : 1);
  if (stepped) assert(!tracked().transitions.some(({ to }) => to === "cart"));

  await observeStage("cart");
  await verifyMarker("cart");
  if (stepped) click("resume-live");
  if (route === "mixed") {
    await changeScale(3);
    await verifyGraph(3);
    await verifyMarker("cart");
  }

  await until(({ carts }) => carts.some(cart => cart.load > 0 && cart.x === 9 && cart.y === 8),
    "the loaded cart reaches the area covered by the Economy panel");
  await tap("Shift", ({ ui }) => ui.interaction === 9, "open Mine Office with a loaded cart");
  const menu = await tap("z", ({ ui }) => ui.interaction === 5, "open Economy with a loaded cart");
  const panelReady = await until(({ display }) => display.panelPhase === 4, "settle the centred economy panel");
  const obscured = await until(({ frame, display }) => frame > panelReady.frame && display.panelPhase === 4,
    "render a complete LCD frame of the Economy panel");
  assert.equal(obscured.mine.tick, menu.mine.tick);
  assert.equal(tracked().tick, menu.mine.tick);
  assert.equal(tracked().status, "tracking");
  assert(obscured.carts.some(cart => cart.load > 0));
  assert(!marker("cart"), "the Economy panel still shows a cart marker");
  assert.match(byId("ore-location").textContent, /behind the cartridge menu/);
  const clipped = verifyFrame(obscured);
  await closeMineStatus(tap);
  await verifyMarker("cart");

  await observeStage("lift");
  await verifyMarker("lift");
  if (route === "mixed") {
    if (stepped) click("resume-live");
    await changeScale(1);
    await verifyGraph(1);
    await verifyMarker("lift");
  }
  const offscreen = [];
  await observeStage("crane");
  if (route === "detail") {
    const sample = await until(() => /Crane hook.*above the view/.test(byId("ore-location").textContent),
      "the tracked crane remains above the detail view");
    assert(!marker("crane"), "the offscreen crane still shows a marker");
    assert.match(byId("ore-location").textContent, /Crane hook.*above the view/);
    offscreen.push({ id: "crane", ...verifyFrame(sample) });
  }
  await observeStage("truck");
  if (route === "detail") {
    const sample = await until(() => /Truck.*above the view/.test(byId("ore-location").textContent),
      "the tracked truck remains above the detail view");
    assert(!marker("truck"), "the offscreen truck still shows a marker");
    assert.match(byId("ore-location").textContent, /Truck.*above the view/);
    offscreen.push({ id: "truck", ...verifyFrame(sample) });
  }
  await observeStage("sale");
  const { receipts, transitions, load } = tracked();
  assert.equal(tracked().status, "complete");
  assert.equal(load.sold, 6);
  assert.deepEqual([...new Set(transitions.map(edge => edge.to))], ["drill", "cart", "lift", "crane", "truck", "sale"]);
  assert.equal(current().mine.sold, 6);
  assert.equal(current().mine.revenue, 30);
  if (stepped) assert(holds.some(hold => hold.sharedFrame && !hold.advanced));
  const saleTick = receipts.at(-1).tick;
  if (stepped) click("resume-live");

  await until(({ mine }) => mine.cash >= 64 && !mine.debt, "pilot proceeds fund the row-9 gallery", 3600);
  await purchase("Sink", 8);
  await move("ArrowDown", "y", 9);
  await move("ArrowRight", "x", 11);
  await purchase("First east tunnel", 2);
  await move("ArrowRight", "x", 12);
  await purchase("Second east tunnel", 2);
  await move("ArrowLeft", "x", 11);
  await purchase("Lamp", 3);
  await purchase("Rail", 4, 0);
  await move("ArrowRight", "x", 12);
  await until(({ machines, carts, lift }) => {
    const starter = machines.find(({ x, y, kind }) => x === 7 && y === 8 && kind === 1);
    return starter?.ore >= 2 && starter.ore < 6 && carts.every(cart => cart.y === 64) && lift.phase === 0;
  }, "pilot buffer between loads", 2400);
  await purchase("Drill", 12, 0);
  assert(current().machines.some(({ kind, x, y, connected }) => kind === 1 && x === 12 && y === 9 && connected));
  click("follow-next");
  await observeStage("cart");
  assert.deepEqual([tracked().load.source.x, tracked().load.source.y], [12, 9]);
  await verifyMarker("cart");
  if (route === "mixed") {
    if (stepped) click("resume-live");
    await changeScale(3);
    await verifyMarker("cart");
  }
  await observeStage("lift");
  await verifyMarker("lift");
  await observeStage("sale");
  const paidShipment = tracked();
  assert.equal(paidShipment.status, "complete");
  assert.equal(paidShipment.load.sold, 6);
  assert.deepEqual([...new Set(paidShipment.transitions.map(edge => edge.to))], ["drill", "cart", "lift", "crane", "truck", "sale"]);
  assert.equal(paidShipment.receipts.at(-1).shipmentRevenue, 30);
  const pans = [];
  if (route !== "overview") {
    if (stepped) click("resume-live");
    await move("ArrowRight", "x", 19);
    assert.equal(current().display.zoom.cameraX, 320);
    pans.push(verifyFrame(current()));
    await move("ArrowDown", "y", 12);
    const down = verifyFrame(current());
    assert(down.camera[1] > pans[0].camera[1]);
    pans.push(down);
    await move("ArrowLeft", "x", 0);
    assert.equal(current().display.zoom.cameraX, 0);
    pans.push(verifyFrame(current()));
  }
  assert.equal(memoryWrites(), 0);
  assert.deepEqual(errors, []);

  const series = new Map();
  for (const sample of snapshots) {
    const tick = sample.mine?.tick;
    if (tick === undefined || tick > saleTick || series.has(tick)) continue;
    series.set(tick, digest(JSON.stringify(canonical(sample))));
  }
  assert.deepEqual([...series.keys()], Array.from({ length: saleTick + 1 }, (_, tick) => tick));
  return { result: "pass", route, mode: stepped ? "stepped" : "live",
    environment: { node: process.version, engine: "Binjgb WebAssembly", browserHost: "Node VM with DOM and RAF shims" },
    romSha256: boot.rom_sha256, noiSha256: boot.noi_sha256, modelSha256: boot.model_sha256,
    fsmDefinitionSha256: boot.fsm_sha256, nativeReplaySha256: boot.replay_sha256,
    assets: { ...hashes, "mine/tests/preview/zoom-replay.mjs": digest(readFileSync(new URL(import.meta.url))) },
    snapshots: snapshots.length, memoryWrites: memoryWrites(), switches, clipped, offscreen, stages, holds, receipts, pans,
    transitions, orders, paidShipment: { source: paidShipment.load.source, receipts: paidShipment.receipts,
      transitions: paidShipment.transitions }, canonicalSha256ByTick: [...series.values()] };
}

if (compare) {
  const records = args.positionals.map(path => JSON.parse(readFileSync(path)));
  assert.equal(records.length, 6, "provide the three routes in live and stepped mode");
  assert.equal(new Set(records.map(record => `${record.route}:${record.mode}`)).size, 6);
  const charges = sample => sample.orders.map(({ label, site, charge }) => ({ label, site, charge }));
  const paidTransfers = sample => sample.paidShipment.transitions.map(({ from, to, quantity, quantityMax }) =>
    ({ from, to, quantity, quantityMax }));
  for (const record of records) {
    assert.equal(record.result, "pass");
    assert.equal(record.romSha256, records[0].romSha256);
    assert.equal(record.noiSha256, records[0].noiSha256);
    assert.equal(record.modelSha256, records[0].modelSha256);
    assert.deepEqual(record.canonicalSha256ByTick, records[0].canonicalSha256ByTick);
    assert.deepEqual(record.transitions, records[0].transitions);
    assert.deepEqual(charges(record), charges(records[0]));
    assert.deepEqual(record.paidShipment.source, records[0].paidShipment.source);
    assert.deepEqual(paidTransfers(record), paidTransfers(records[0]));
  }
  console.log(JSON.stringify({ result: "pass", runs: records.length, romSha256: records[0].romSha256,
    matchedCanonicalTicks: records[0].canonicalSha256ByTick.length }, null, 2));
} else {
  assert(["overview", "detail", "mixed"].includes(route) && args.positionals.length <= 1);
  const preview = await launchPreview(zoomReplay);
  try {
    const url = new URL(stepped ? "?step=1" : "", preview.url).href;
    console.log(JSON.stringify(await withReplay(url, runZoom, { inputs: zoomReplay, captureOam: true }), null, 2));
  } finally {
    await preview.close();
  }
}
