import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { closeMineStatus, fieldGuideReplay, launchPreview, restartShift, undertakingReplay, withReplay } from "./live-replay.mjs";

const inputs = process.argv.includes("--undertaking") ? undertakingReplay : fieldGuideReplay;
const stepped = process.argv.includes("--step");
const site = { x: 12, y: 9 };
const cartTiles = new Set([9, 10]);
const liftTiles = new Set([13]);
// MineObjTile values in art_assets.h.
const turretTiles = { lowered: [14, 15], raising: [49], raised: [50], shot: [22, 23], spark: [26, 27] };

function edgeKey({ from, to, tick, quantity }) {
  return [from, to, tick, quantity];
}

function verifyLedgers(snapshots) {
  for (const [index, { mine, machines, carts, lift, ui }] of snapshots.entries()) {
    if (!mine) continue;
    const stock = mine.crane_load + mine.truck_load + lift.load +
      machines.reduce((sum, machine) => sum + machine.ore, 0) +
      carts.reduce((sum, cart) => sum + cart.load, 0);
    assert.equal(mine.extracted, mine.sold + stock, `ore conservation at tick ${mine.tick}`);
    assert.equal(44 + mine.revenue + mine.salvage, mine.cash + mine.fuel_paid + mine.wages_paid + mine.spent,
      `cash conservation at tick ${mine.tick}`);
    const previous = snapshots[index - 1];
    if (previous?.ui.session === ui.session) {
      assert(mine.tick === previous.mine.tick || mine.tick === previous.mine.tick + 1,
        `missed settled tick before ${mine.tick}`);
    }
  }
}

async function runEnrichment(replay) {
  const { boot, current, tracked, until, tap, click, advanceFrame, document, resizeObservers,
    emulator, snapshots, hashes, digest, read, readWord, symbol, frameOam, runCalls, memoryWrites } = replay;
  const byId = id => document.getElementById(id);
  const canvasHash = () => digest(byId("mainCanvas").framebuffer);
  const byStage = id => document.querySelector(`[data-stage=${id}]`);
  const marker = id => document.querySelector(`[data-holder=${id}]`);
  assert(boot.schema_version >= 3);

  const panel = byId("machine-model");
  panel.open = true;
  panel.dispatchEvent(new Event("toggle"));
  const picker = panel.querySelector("select");
  const graphSlot = [...resizeObservers.keys()][0];
  const graphTitle = () => graphSlot.querySelector("title")?.textContent;
  const graphState = () => graphSlot.querySelectorAll("[data-model-state]")
    .find(node => node.classList.contains("mm-node-current"))?.dataset.modelState;
  const graphEdge = () => graphSlot.querySelectorAll("[data-edge]")
    .find(node => node.classList.contains("mm-edge-current"))?.dataset.edge;

  async function inspectTitle() {
    function verifyOpening(label) {
      assert.equal(current().mine, null);
      assert.equal(current().ui.session, 0);
      assert.equal(current().carts, undefined);
      assert.equal(tracked().status, "opening");
      assert.deepEqual([tracked().seed, tracked().tick, tracked().load], [null, null, null]);
      assert.equal(document.title, "UNDERTAKING");
      assert.equal(byId("game-title").textContent, document.title);
      assert.equal(byId("signal-label").textContent, label);
      assert(byId("tick-label").hidden && byId("receipt-record").hidden && byId("resume-live").hidden);
      for (const control of ["step-mode", "next-handoff", "follow-next"]) assert(byId(control).disabled);
      assert(tracked().stages.every(({ state }) => state === "pending"));
      assert.equal(tracked().step.state, "live");
      assert.equal(byId("ore-overlay").children.length, 0);
      assert.deepEqual(picker.children.map(({ value }) => value), ["", "session"]);
    }
    const title = ({ ui }) => ui.mode === 6;
    const choice = selection => sample => title(sample) && sample.ui.title_selection === selection;
    const page = number => ({ ui, codex }) => ui.mode === 7 && codex?.origin === "title" && codex.page === number;
    const settle = async (graph, label) => {
      await until(({ display }) => display.windowY === 0 && graphState() === graph, `${label} graph and LCD`);
      for (let i = 0; i < 4; i++) await advanceFrame();
      verifyOpening(label);
      return canvasHash();
    };
    const titleHash = await settle("MINE_MODE_TITLE", "Title screen");
    for (let i = 0; i < 120; i++) await advanceFrame();
    verifyOpening("Title screen");
    assert.equal(canvasHash(), titleHash);
    assert(!emulator.isPaused, "the stepped URL took the cartridge clock before title input");
    await tap("x", choice(0), "B does not dismiss the title");
    await tap("ArrowDown", choice(1), "select Read Codex");
    const selectedHash = await settle("MINE_MODE_TITLE", "Title screen");
    assert.notEqual(titleHash, selectedHash);
    await tap("z", page(0), "open the Codex from title");
    const pages = [await settle("MINE_MODE_TITLE_CODEX", "Title Codex")];
    assert.equal(graphEdge(), "session_open_title_codex");
    await tap("ArrowLeft", page(0), "stop at the first title Codex page");
    assert.equal(await settle("MINE_MODE_TITLE_CODEX", "Title Codex"), pages[0]);
    for (let i = 1; i < 9; i++) {
      await tap("ArrowRight", page(i), `title Codex page ${i + 1}`);
      pages.push(await settle("MINE_MODE_TITLE_CODEX", "Title Codex"));
    }
    assert.equal(new Set(pages).size, 9);
    await tap("ArrowRight", page(8), "stop at the last title Codex page");
    assert.equal(await settle("MINE_MODE_TITLE_CODEX", "Title Codex"), pages.at(-1));
    await tap("x", choice(1), "B returns to title with Read Codex selected");
    assert.equal(await settle("MINE_MODE_TITLE", "Title screen"), selectedHash);
    await tap("Enter", page(0), "Start reopens the title Codex at page one");
    assert.equal(await settle("MINE_MODE_TITLE_CODEX", "Title Codex"), pages[0]);
    await tap("Enter", choice(1), "Start returns to title from its Codex");
    await tap("ArrowUp", choice(0), "select New Game");
    const fresh = await tap(stepped ? "Enter" : "z", ({ ui }) => ui.mode === 1 && ui.session === 1,
      "start the first shift from title with the pad", 60);
    assert.deepEqual([fresh.mine.seed, fresh.mine.tick, fresh.mine.cash, fresh.ui.x, fresh.ui.y],
      [0x51a7, 0, 44, 10, 4]);
    assert(fresh.carts.every(cart => cart.y === 64 && cart.phase === 0 && !cart.load));
    picker.value = "session";
    picker.dispatchEvent(new Event("change"));
    await until(() => graphState() === "MINE_MODE_ACTIVE", "Active session on the state graph");
    assert.equal(graphEdge(), "session_new_game");
    picker.value = "";
    picker.dispatchEvent(new Event("change"));
    return { frame: boot.frame, idleFrames: 120, defaultSha256: titleHash, selectedSha256: selectedHash,
      pageSha256: pages, confirmButton: stepped ? "Start" : "A", firstShift: fresh.ui.session,
      firstShiftSeed: fresh.mine.seed, firstShiftTick: fresh.mine.tick };
  }

  const title = boot.opening ? await inspectTitle() : undefined;
  if (!title) assert(boot.carts.every(cart => cart.y === 64 && cart.phase === 0 && !cart.load));
  function nativeSprites(state) {
    const bytes = frameOam.get(state.ticks);
    assert(bytes, `no native OAM capture for frame ${state.frame}`);
    return Array.from({ length: 40 }, (_, slot) => {
      const offset = slot * 4;
      return { x: bytes[offset + 1] - 8, y: bytes[offset] - 16, tile: bytes[offset + 2] };
    });
  }
  const options = () => picker.children.filter(option => option.value.startsWith("cart:slot:"));
  await until(() => options().length === 4, "four persistent cart slots in the machine picker");
  assert.deepEqual(options().map(({ textContent }) => textContent),
    [1, 2, 3, 4].map(slot => `Cart ${slot} (unassigned)`));

  async function advanceToHold(to, delay, records) {
    const before = runCalls();
    const state = await until(() => tracked()?.step.state === "held" || tracked()?.status === "lost",
      `step to ${to ?? "the next transfer"}`, 3500);
    const { edge, sharedFrame } = tracked().step;
    assert(edge, tracked().message);
    if (to) assert.equal(edge.to, to, `observed step instead of ${to}`);
    assert(emulator.isPaused);
    const checkpoint = () => [emulator.ticks, runCalls(), canvasHash(), tracked().transitions.length];
    const held = checkpoint();
    for (let i = 0; i < delay; i++) await advanceFrame(i % 2 ? 64 : undefined);
    assert.deepEqual(checkpoint(), held, `held ${to} step advanced the emulator or graph`);
    const prior = records.at(-1);
    if (prior?.edge[2] === edge.tick) {
      assert(sharedFrame);
      assert.equal(held[1], prior.emulatorCalls, "same-frame edge executed the cartridge");
      assert.equal(held[2], prior.canvasSha256);
    }
    records.push({ edge: edgeKey(edge), frame: state.frame, nativeTicks: held[0], emulatorCalls: held[1],
      advancedCartridge: held[1] !== before, canvasSha256: held[2], idleRafs: delay, sharedFrame });
    return state;
  }

  const pilotHolds = [];
  if (stepped) {
    await advanceToHold("drill", 12, pilotHolds);
    for (const to of ["cart", "lift", "crane", "truck", "truck", "truck", "sale"]) {
      click("next-handoff");
      await advanceToHold(to, 12, pilotHolds);
    }
    assert(pilotHolds.some(hold => hold.sharedFrame && !hold.advancedCartridge),
      "the two starter transfers must share a held framebuffer");
  }
  const firstSale = await until(() => tracked()?.status === "complete", "pilot freight sold", 3600);
  assert.deepEqual([tracked().load.source.x, tracked().load.source.y], [7, 8]);
  assert(tracked().receipts.length > 0);
  assert.equal(byStage("sale").dataset.state, "complete");
  if (stepped) click("resume-live");

  const beforeMenu = tracked().receipts;
  await tap("Shift", ({ ui }) => ui.interaction === 9, "open Mine Office");
  const status = await tap("z", ({ ui }) => ui.interaction === 5, "open Economy status");
  const panelReady = await until(({ display }) => display.panelPhase === 4, "Economy status panel settles");
  // The reported phase commits at VBlank. Capture the frame rendered from
  // that phase, including its raster palette, before checking the hold.
  await until(({ frame, display }) => frame > panelReady.frame && display.panelPhase === 4,
    "the LCD presents the committed Economy panel");
  const menuHash = canvasHash();
  for (let i = 0; i < 30; i++) {
    await advanceFrame();
    assert.equal(canvasHash(), menuHash, "Mine Status changed while native simulation was paused");
  }
  assert.equal(current().mine.tick, status.mine.tick);
  assert.deepEqual(tracked().receipts, beforeMenu);
  const paused = { tick: status.mine.tick, phase: current().display.panelPhase, sha256: menuHash };
  await closeMineStatus(tap);
  await until(({ mine }) => mine.cash >= 64 && !mine.debt, "pilot proceeds fund the row-9 orders", 3600);

  async function move(button, axis, destination) {
    const direction = Math.sign(destination - current().ui[axis]);
    while (current().ui[axis] !== destination) {
      const next = current().ui[axis] + direction;
      await tap(button, ({ ui }) => ui[axis] === next, `move ${axis} to ${next}`);
    }
  }

  const orders = [];
  async function order(label, price, buildSelection = null) {
    const opened = await tap("z", ({ ui }) => ui.interaction === 1, `open Site Orders for ${label}`);
    assert.equal(opened.ui.selection, 0);
    const inBuild = buildSelection !== null;
    if (inBuild) {
      await tap("z", ({ ui }) => ui.interaction === 2, `open Build for ${label}`);
      for (let selection = 1; selection <= buildSelection; selection++) {
        await tap("ArrowDown", ({ ui }) => ui.interaction === 2 && ui.selection === selection,
          `select ${label} in Build`);
      }
    }
    const quote = await tap("z", ({ ui }) => ui.interaction === (inBuild ? 6 : 10), `quote ${label}`);
    assert(quote.paused && quote.mine.spent === opened.mine.spent);
    assert.equal(quote.mine.tick, opened.mine.tick);
    const quoteSha256 = canvasHash();
    const placed = await tap("z", ({ ui }) => ui.interaction === 0, `confirm ${label}`);
    const charge = placed.mine.spent - quote.mine.spent;
    assert.equal(charge, price, `${label} charges its expected price`);
    assert.equal(quote.mine.cash - placed.mine.cash, charge, `${label} must debit cash once`);
    orders.push({ label, x: placed.ui.x, y: placed.ui.y, charge, quoteSha256, commitFrame: placed.frame });
    return placed;
  }

  await move("ArrowDown", "y", 8);
  await order("Sink", 8);
  await move("ArrowDown", "y", site.y);
  await move("ArrowRight", "x", 11);
  const terrain = (x, y) => read(symbol("_world_terrain_cells") + y * 20 + x);
  const profile = x => [site.y - 2, site.y - 1, site.y, site.y + 1].map(y => terrain(x, y));
  function excavatedProfile(x, before) {
    const after = profile(x);
    assert.deepEqual(after, [before[0], 0xc0, 0x80, before[3]], `row ${site.y} cut at x ${x}`);
    return { x, before, after };
  }
  const westColumn = profile(11);
  await order("First east tunnel", 2);
  const cutGeometry = [excavatedProfile(11, westColumn)];
  await move("ArrowRight", "x", site.x);
  const eastColumn = profile(site.x);
  await order("Second east tunnel", 2);
  cutGeometry.push(excavatedProfile(site.x, eastColumn));
  assert(eastColumn[3] > 0 && eastColumn[3] < 0x80, "the tunnel retained its grade-one deposit");
  await move("ArrowLeft", "x", 11);
  await order("Lamp", 3);
  await order("Rail", 4, 0);
  await move("ArrowRight", "x", site.x);

  // Keep a partial buffer in the starter drill while arming the next load.
  // The newly constructed drill starts filling independently below it.
  await until(({ machines, carts, lift }) => {
    const starter = machines.find(({ x, y, kind }) => x === 7 && y === 8 && kind === 1);
    return starter?.ore >= 2 && starter.ore < 6 && carts.every(cart => cart.y === 64) && lift.phase === 0;
  }, "pilot buffer between loads", 2400);
  await order("Drill", 12, 0);
  const drill = current().machines.find(({ x, y, kind }) => x === site.x && y === site.y && kind === 1);
  assert(drill && drill.connected, "arbitrary-row drill has a physical rail connection");
  assert.equal(drill.ore, 0, "the new drill has not yet transferred ore");

  if (stepped) click("next-handoff");
  else click("follow-next");
  const holds = [];
  async function observeHandoff(to, delay = 0) {
    if (stepped) return advanceToHold(to, delay, holds);
    return until(() => tracked()?.transitions.some(edge => edge.to === to) || tracked()?.status === "lost",
      `live ${to} handoff`, 3500);
  }

  function verifyMarker(id, state, tiles) {
    const node = marker(id);
    assert(node, `the ${id} has no ore overlay`);
    const point = [+node.dataset.x, +node.dataset.y];
    const world = [+node.dataset.worldX, +node.dataset.worldY];
    assert.equal(node.dataset.presentation, "sprite");
    assert(state.display.sprites.some(({ x, y, tile }) => x === point[0] && y === point[1] && tiles.has(tile)));
    assert.equal(world[1], point[1] / 8 + state.ui.scroll);
    assert(nativeSprites(state).some(({ x, y, tile }) => x === point[0] && y === point[1] && tiles.has(tile)),
      `${id} overlay does not match native OAM`);
    return { id, point, world, quantity: +node.dataset.quantity };
  }

  function hasLoadedSprite(id, state, tiles) {
    const node = marker(id);
    if (!node) return false;
    const matches = ({ x, y, tile }) => x === +node.dataset.x && y === +node.dataset.y && tiles.has(tile);
    return state.display.sprites.some(matches) && nativeSprites(state).some(matches);
  }

  async function inspectFieldGuide(slot) {
    if (stepped) click("resume-live");
    const field = current().ui;
    const pause = await tap("Enter", ({ ui }) => ui.mode === 2, "pause with ore in the cart");
    assert(pause.carts[slot].load > 0, "the cart must still hold its ore when Pause opens");
    const custody = () => {
      const { load, stages, receipts, status, transitions } = tracked();
      return { load, stages, receipts, status, transitions };
    };
    const held = custody();
    assert.equal(held.status, "tracking");
    assert.equal(held.load.cartSlot, slot);
    const guide = ({ ui }) => ui.mode === 5;
    async function readPage() {
      await until(({ ui, display, codex }) => ui.mode === 5 && (codex ? display.windowY === 0 : display.panelPhase === 4),
        "the guide display settles");
      for (let frame = 0; frame < 4; frame++) await advanceFrame();
      assert(current().paused);
      assert.deepEqual(current().mine, pause.mine);
      assert.deepEqual(current().carts, pause.carts);
      assert.deepEqual(custody(), held);
      assert.equal(byId("signal").dataset.state, "held");
      assert(byId("step-mode").disabled && byId("next-handoff").disabled);
      if (title) assert.equal(byId("ore-overlay").children.length, 0);
      return canvasHash();
    }
    await tap("ArrowUp", ({ ui }) => ui.mode === 2, "select Info from the pause menu");
    await tap("z", guide, "open the field guide");
    const pages = [await readPage()];
    if (title) {
      picker.value = "session";
      picker.dispatchEvent(new Event("change"));
      await until(() => graphState() === "MINE_MODE_CODEX", "Pause Codex on the session graph");
      assert.equal(graphEdge(), "session_open_codex");
      picker.value = `cart:slot:${slot}`;
      picker.dispatchEvent(new Event("change"));
    }
    await tap("ArrowLeft", guide, "try to page back at the guide entry");
    assert.equal(await readPage(), pages[0]);
    for (let page = 2; page <= 9; page++) {
      await tap("ArrowRight", guide, `advance to guide page ${page}`);
      pages.push(await readPage());
    }
    assert.equal(new Set(pages).size, 9, "the guide must render nine distinct images");
    await tap("ArrowRight", guide, "try to advance past the last guide page");
    assert.equal(await readPage(), pages.at(-1));
    await tap("ArrowLeft", guide, "go back one guide page");
    assert.equal(await readPage(), pages.at(-2));
    await tap("x", ({ ui }) => ui.mode === 2, "B returns to Pause");
    await tap("z", guide, "A reopens Info from the preserved Pause selection");
    assert.equal(await readPage(), pages[0], "the field guide reopens on page 1");
    const resumed = await tap("Enter", ({ ui }) => ui.mode === 1 && ui.interaction === field.interaction,
      "Start returns to the mine");
    assert.deepEqual([resumed.ui.x, resumed.ui.y, resumed.ui.scroll, resumed.ui.session],
      [field.x, field.y, field.scroll, field.session]);
    assert.equal(byId("signal").dataset.state, "live");
    assert(!byId("step-mode").disabled);
    return { tick: pause.mine.tick, cartSlot: slot, cartOre: pause.carts[slot].load,
      pageSha256: pages, resumedTick: resumed.mine.tick };
  }

  await observeHandoff("drill", 18);
  assert.equal(tracked().status, "tracking", tracked().message);
  assert.deepEqual([tracked().load.source.x, tracked().load.source.y], [site.x, site.y]);
  assert.equal(byStage("drill").dataset.state, "active");
  if (stepped) click("next-handoff");

  await observeHandoff("cart", 18);
  const slot = tracked().load.cartSlot;
  const cartState = await until(state => hasLoadedSprite("cart", state, cartTiles) &&
    graphTitle()?.startsWith(`Cart ${slot + 1} (row ${site.y})`), "graph and sprite identify the loaded cart");
  assert(Number.isInteger(slot) && cartState.carts[slot].y === site.y);
  assert.equal(cartState.carts[slot].target, tracked().load.source.slot);
  const id = `cart:slot:${slot}`;
  assert(options().some(option => option.value === id && option.textContent === `Cart ${slot + 1} (row ${site.y})`));
  const cartMarker = verifyMarker("cart", current(), cartTiles);
  assert.equal(cartMarker.world[1], site.y);
  assert.equal(graphState(), "MINE_FREIGHT_RETURNING");
  assert.equal(graphEdge(), "freight_depart");
  const loadedCartGraph = { state: graphState(), edge: graphEdge() };
  picker.value = id;
  picker.dispatchEvent(new Event("change"));
  const fieldGuide = boot.has_field_guide ? await inspectFieldGuide(slot) : undefined;
  if (stepped) click("next-handoff");

  await observeHandoff("lift", 18);
  await until(state => hasLoadedSprite("lift", state, liftTiles), "loaded shaft lift shown at handoff");
  const liftMarker = verifyMarker("lift", current(), liftTiles);
  assert.equal(current().carts[slot].y, 64);
  assert.equal(current().carts[slot].load, 0);
  assert(!marker("cart"));
  assert.equal(picker.value, id, "cart picker lost slot identity when the cart released the row");
  assert.match(graphTitle(), new RegExp(`Cart ${slot + 1} \\(unassigned\\) · Idle`));
  assert.equal(graphState(), "MINE_FREIGHT_IDLE");
  assert.equal(graphEdge(), "freight_transfer");
  const releasedCartGraph = { state: graphState(), edge: graphEdge() };
  picker.value = "";
  picker.dispatchEvent(new Event("change"));

  if (stepped) {
    for (const to of ["crane", "truck"]) {
      click("next-handoff");
      await observeHandoff(to, 12);
    }
    for (let remaining = 9; tracked().status !== "complete" && remaining > 0; remaining--) {
      click("next-handoff");
      await observeHandoff(undefined, 12);
    }
  } else {
    await until(() => tracked().status === "complete" || tracked().status === "lost", "live row-9 sale", 5400);
  }
  const sale = current();
  const final = tracked();
  assert.equal(final.status, "complete", final.message);
  assert.deepEqual([...new Set(final.transitions.map(({ to }) => to))], ["drill", "cart", "lift", "crane", "truck", "sale"]);
  assert.equal(final.load.sold, final.load.quantity);
  assert.equal(final.load.soldMax, final.load.quantity);
  assert.deepEqual([readWord(4), readWord(6), readWord(14)], [sale.mine.sold, sale.mine.revenue, sale.mine.tick]);
  assert.equal(byId("receipt-record").hidden, false);
  assert(!marker("cart") && !marker("lift"));
  if (stepped) click("resume-live");

  await until(({ mine }) => mine.cash >= 46 && !mine.debt, "production funds the defence orders", 3600);
  await move("ArrowRight", "x", 13);
  await order("Turret tunnel", 3);
  await order("Turret", 16, 1);
  const defenceId = `defence:13,${site.y}`;
  await until(() => picker.children.some(option => option.value === defenceId), "turret appears in machine picker");
  picker.value = defenceId;
  picker.dispatchEvent(new Event("change"));
  const defence = [];
  for (const [phase, node, edge] of [
    [1, "MINE_DEFENCE_RISING", "defence_acquire"],
    [2, "MINE_DEFENCE_FIRING", "defence_fire"],
    [3, "MINE_DEFENCE_IMPACT", "defence_hit"],
    [0, "MINE_DEFENCE_DOWN", "defence_settle"],
  ]) {
    const logic = await until(({ machines }) => graphState() === node && graphEdge() === edge &&
      machines.some(({ x, y, kind, phase: actual }) => x === 13 && y === site.y && kind === 4 && actual === phase),
      `the graph observes ${edge} at the turret`, 6500);
    const turret = logic.machines.find(({ x, y, kind }) => x === 13 && y === site.y && kind === 4);
    const barrel = phase === 1 ? turretTiles.raising : phase ? turretTiles.raised : turretTiles.lowered;
    const effects = phase === 2 ? turretTiles.shot : phase === 3 ? turretTiles.spark : [];
    let sprites;
    const sample = await until(state => {
      const { mine, ui } = state;
      const visible = nativeSprites(state);
      const barrelSprite = visible.find(({ x, y, tile }) =>
        x === 104 && y === (site.y - ui.scroll) * 8 && barrel.includes(tile));
      const effect = visible.find(({ x, y, tile }) => effects.includes(tile) &&
        (phase !== 3 || (x === (turret.connected >> 2) * 8 && y === (turret.tier - ui.scroll) * 8)));
      if (mine.tick !== logic.mine.tick || !barrelSprite || (effects.length && !effect)) return false;
      sprites = effect ? [barrelSprite, effect] : [barrelSprite];
      return true;
    }, `native sprites settle for ${edge}`, 15);
    defence.push({ phase, node, edge, tick: sample.mine.tick, sprites, canvasSha256: canvasHash() });
  }
  assert.deepEqual(defence.map(({ tick }) => tick - defence[0].tick), [0, 1, 3, 4]);

  const restart = await restartShift(tap, 2,
    () => tap("Shift", ({ ui }) => ui.mode === 3, "copy the pilot seed"));
  assert.equal(restart.mine.seed, 0x51a7);
  assert(restart.carts.every(cart => cart.y === 64 && cart.phase === 0 && !cart.load));
  assert.equal(tracked().status, "waiting");
  assert.equal(byId("receipt-record").hidden, true);
  verifyLedgers(snapshots);
  assert.equal(memoryWrites(), 0);

  return {
    feature: title ? "ONO-039" : boot.has_field_guide ? "ONO-035" : "ONO-032",
    result: "pass", mode: stepped ? "stepped" : "live",
    environment: { node: process.version, engine: "Binjgb WebAssembly", browserHost: "Node VM with DOM and RAF shims" },
    romSha256: boot.rom_sha256, noiSha256: boot.noi_sha256, fsmDefinitionSha256: boot.fsm_sha256,
    modelSha256: boot.model_sha256, nativeReplaySha256: boot.replay_sha256,
    assets: Object.fromEntries(Object.entries({ ...hashes,
      "mine/tests/preview/enrichment-replay.mjs": digest(readFileSync(new URL(import.meta.url))),
      "mine/tests/preview/live-replay.mjs": digest(readFileSync(new URL("./live-replay.mjs", import.meta.url))),
    }).sort()),
    snapshotCount: snapshots.length, memoryWrites: memoryWrites(), orders, cutGeometry, source: final.load.source,
    pilotSale: { tick: firstSale.mine.tick, sold: firstSale.mine.sold, revenue: firstSale.mine.revenue, holds: pilotHolds },
    title, paused, fieldGuide, cartPickerId: id, loadedCartGraph, releasedCartGraph, cartMarker, liftMarker, holds, defence,
    transitions: final.transitions, receipts: final.receipts, load: final.load,
    restart: { seed: restart.mine.seed, tick: restart.mine.tick, receiptCleared: true },
  };
}

const preview = await launchPreview(inputs);
try {
  const url = new URL(stepped ? "?step=1" : "", preview.url).href;
  const result = await withReplay(url, runEnrichment, { inputs, captureOam: true });
  console.log(JSON.stringify(result, null, 2));
} finally {
  await preview.close();
}
