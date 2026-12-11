"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const { project, attach } = require("../../tools/preview/ore-markers");

function stage(id, quantity = 6, quantityMax = quantity, state = "active") {
  return { id, quantity, quantityMax, state };
}

function sprite(tile, x, y) {
  return { tile, x: x * 8, y: y * 8 };
}

function sample(stages) {
  return {
    status: "tracking",
    load: { source: { slot: 1, x: 7, y: 8 }, cartSlot: 0, tier: 1, quantity: 6 },
    stages,
    snapshot: {
      ui: { scroll: 0, mode: 1, interaction: 0 },
      display: { scrollY: 0, windowY: 128, expectedWindowY: 128, windowX: 7, lcdControl: 0xe3, sprites: [] },
      machines: [{ x: 8, y: 8, kind: 1, tier: 1 }, { x: 7, y: 8, kind: 6, tier: 1 }],
      carts: [{ x: 8, y: 8, tier: 1, target: 1, load: 6 }],
      lift: { y: 7, load: 6, tier: 1 },
    },
  };
}

function coordinates(result) {
  return result.markers.map(({ id, x, y, worldX, worldY }) => [id, x, y, worldX, worldY]);
}

test("marks the source drill by its verified slot, kind, grade and cell", () => {
  const view = sample([stage("drill", 2), stage("cart", 6, 6, "complete")]);
  const { display, machines } = view.snapshot;
  display.sprites = [sprite(4, 8, 8), sprite(7, 7, 8)];
  const result = project(view);
  assert.deepEqual(coordinates(result), [["drill", 56, 64, 7, 8]]);
  assert.equal(result.description, "Source drill · 2 ore.");
  assert.equal(result.markers[0].presentation, "sprite");

  display.sprites.pop();
  assert.equal(project(view).markers[0].presentation, "site");
  for (const replacement of [undefined, { kind: 5 }, { tier: 2 }, { x: 8 }, { y: 9 }]) {
    machines[1] = replacement && { x: 7, y: 8, kind: 6, tier: 1, ...replacement };
    const unavailable = project(view);
    assert.deepEqual(unavailable.markers, []);
    assert.match(unavailable.description, /location unavailable/);
  }
});

test("projects the actual cart and lift sprites while their logical positions update", () => {
  const view = sample([stage("cart")]);
  const { carts, display, lift } = view.snapshot;
  display.sprites = [sprite(9, 9, 8), sprite(11, 10, 7), sprite(9, 10, 10), sprite(24, 8, 8)];
  assert.deepEqual(coordinates(project(view)), [["cart", 72, 64, 9, 8]]);
  display.sprites[0] = sprite(9, 8, 8);
  assert.deepEqual(coordinates(project(view)), [["cart", 64, 64, 8, 8]]);

  const cart = carts[0];
  for (const replacement of [{ y: 24 }, { tier: 2 }, { target: 2 }, { load: 0 }]) {
    carts[0] = { ...cart, ...replacement };
    assert.equal(project(view).markers.length, 0);
  }

  view.stages = [stage("lift")];
  lift.y = 6;
  assert.deepEqual(coordinates(project(view)), [["lift", 80, 56, 10, 7]]);
  display.sprites[1] = sprite(13, 10, 6);
  assert.deepEqual(coordinates(project(view)), [["lift", 80, 48, 10, 6]]);
  display.sprites[1] = sprite(13, 9, 6);
  assert.match(project(view).description, /waiting for the mine view/);
});

test("3× markers keep the same cart and lift anchors when their OAM pieces change order", () => {
  const view = sample([stage("cart"), stage("lift")]);
  const { display } = view.snapshot;
  Object.assign(display, { scrollX: 96, scrollY: 144, zoom: {
    scale: 3, cellPixels: 24, cameraX: 96, cameraY: 144, hudVisible: true,
    field: { left: 0, top: 0, right: 160, bottom: 128 },
  } });
  display.sprites = [
    { role: 9, slot: 0, x: 112, y: 56 }, { role: 9, slot: 1, x: 96, y: 56 },
    { role: 13, slot: 2, x: 152, y: 40 }, { role: 13, slot: 3, x: 152, y: 24 },
    { role: 9, slot: 4, x: 104, y: 32 }, { role: 13, slot: 5, x: 128, y: 32 },
  ];
  const anchors = [["cart", 96, 56, 8, 8], ["lift", 152, 24, 10, 7]];
  assert.deepEqual(coordinates(project(view)), anchors);
  display.sprites.reverse();
  assert.deepEqual(coordinates(project(view)), anchors);
  assert.deepEqual(project(view).markers.map(marker => marker.spriteSlot), [1, 3]);

  display.panel = { left: 88, top: 48, right: 104, bottom: 64 };
  assert.deepEqual(coordinates(project(view)), [["cart", 112, 56, 8, 8], anchors[1]]);
});

test("projects detail cargo through both wrapped camera axes using the displayed view", () => {
  const view = sample([stage("drill"), stage("cart"), stage("lift")]);
  const { display, machines, carts, lift } = view.snapshot;
  const cameraX = 288;
  const cameraY = 1024;
  display.zoom = { scale: 3, cellPixels: 24, cameraX, cameraY, hudVisible: true,
    field: { left: 0, top: 0, right: 160, bottom: 128 } };
  // ui.scroll is the overview bookmark and has no bearing on detail projection.
  display.scrollX = cameraX & 255;
  display.scrollY = cameraY & 255;
  Object.assign(view.load.source, { x: 13, y: 47 });
  Object.assign(machines[1], view.load.source);
  Object.assign(carts[0], { x: 14, y: 47 });
  lift.y = 45;
  display.sprites = [{ tile: 133, role: 9, slot: 3, x: 56, y: 115 },
    { tile: 9, role: 0, slot: 4, x: 56, y: 112 }];
  assert.deepEqual(coordinates(project(view)), [["drill", 32, 112, 13, 47], ["cart", 56, 115, 14, 47]]);
  assert.equal(project(view).markers[1].spriteSlot, 3);
  assert.match(project(view).description, /Shaft lift · 6 ore · outside the view/);
  display.panel = { left: 28, top: 112, right: 37, bottom: 120 };
  assert.deepEqual(coordinates(project(view)), [["cart", 56, 115, 14, 47]]);
  display.scrollX = 0;
  assert.equal(project(view).markers.length, 0);
});

test("uses the assigned cart slot on a deep row and removes the marker when it releases the row", () => {
  const view = sample([stage("cart")]);
  const { carts, display, ui } = view.snapshot;
  view.load.source.y = 47;
  view.load.cartSlot = 2;
  carts[2] = { ...carts[0], y: 47 };
  Object.assign(carts[0], { y: 46 });
  Object.assign(ui, { scroll: 35 });
  Object.assign(display, { viewScroll: 35, scrollY: 24, sprites: [sprite(9, 8, 11), sprite(9, 9, 12)] });
  assert.deepEqual(coordinates(project(view)), [["cart", 72, 96, 9, 47]]);

  carts[0].y = 47;
  carts[2].y = 64;
  assert.deepEqual(project(view).markers, []);
  assert.match(project(view).description, /location unavailable/);
});

test("the wrapped camera, actual window edge and hardware display control gate markers", () => {
  const view = sample([stage("cart")]);
  const { display, ui, carts } = view.snapshot;
  view.load.source.y = 40;
  carts[0].y = 40;
  assert.match(project(view).description, /below the view/);
  ui.scroll = 32;
  display.sprites = [sprite(9, 8, 8)];
  assert.deepEqual(coordinates(project(view)), [["cart", 64, 64, 8, 40]]);

  ui.scroll = 36;
  ui.interaction = 1;
  display.windowY = display.expectedWindowY = 40;
  display.sprites = [sprite(9, 8, 4)];
  assert.match(project(view).description, /waiting for the mine view/);
  display.scrollY = 32;
  assert.equal(project(view).markers[0].labelRow, "bottom");
  ui.interaction = 5;
  display.windowY = display.expectedWindowY = 0;
  assert.match(project(view).description, /behind the cartridge menu/);
  assert.equal(project(view).markers.length, 0);

  ui.scroll = 40;
  ui.interaction = 0;
  display.windowY = display.expectedWindowY = 128;
  display.scrollY = 64;
  display.sprites = [sprite(9, 8, 0)];
  assert.equal(project(view).markers[0].labelRow, "top");
  for (const field of [{ windowY: 136 }, { expectedWindowY: undefined }, { lcdControl: 0x63 }, { windowX: 8 }]) {
    view.snapshot.display = { ...display, ...field };
    assert.equal(project(view).markers.length, 0);
  }
  delete view.snapshot.display;
  assert.equal(project(view).markers.length, 0);

  view.snapshot.display = display;
  ui.scroll = 41;
  display.scrollY = 72;
  display.sprites = [];
  assert.match(project(view).description, /above the view/);
});

test("does not mistake a wrapped camera return for its old window", () => {
  const view = sample([stage("drill")]);
  const { ui, display } = view.snapshot;
  display.windowY = 40; // The preceding context window at camera offset 32.
  assert.equal(project(view).markers.length, 0);
  display.windowY = 128;
  assert.deepEqual(coordinates(project(view)), [["drill", 56, 64, 7, 8]]);
  display.viewScroll = 32; // The floating panel does not move WY.
  assert.equal(project(view).markers.length, 0);
  assert.match(project(view).description, /waiting for the mine view/);
  display.viewScroll = 0;
  assert.deepEqual(coordinates(project(view)), [["drill", 56, 64, 7, 8]]);

  ui.mode = 2;
  display.windowY = display.expectedWindowY = 72;
  assert.equal(project(view).markers.length, 1);
  for (const mode of [3, 4]) {
    ui.mode = mode;
    display.windowY = display.expectedWindowY = 80;
    assert.equal(project(view).markers.length, 1);
  }
});

test("clips only the committed panel at each stage of its centred reveal", () => {
  const view = sample([stage("drill"), stage("lift", 2, 2, "split")]);
  const { display } = view.snapshot;
  display.sprites = [sprite(7, 7, 8), sprite(13, 10, 7)];
  const shown = () => project(view).markers.map(marker => marker.id);
  assert.deepEqual(shown(), ["drill", "lift"]);

  display.panel = { left: 64, top: 64, right: 96, bottom: 80 };
  assert.deepEqual(shown(), ["drill", "lift"]);
  assert.equal(project(view).markers[0].labelSide, "left");
  assert.equal(project(view).markers[1].labelRow, "bottom");

  display.panel = { left: 40, top: 56, right: 120, bottom: 88 };
  assert.deepEqual(shown(), []);
  assert.match(project(view).description, /Source drill · 6 ore · behind the cartridge menu/);
  assert.match(project(view).description, /Shaft lift · 2 ore · behind the cartridge menu/);
});

test("retains ore above, below and beside a settled panel and excludes the HUD", () => {
  const view = sample([stage("cart")]);
  const { display, carts } = view.snapshot;
  display.panel = { left: 8, top: 40, right: 152, bottom: 104 };
  const place = (x, y) => {
    view.load.source.y = y;
    carts[0].y = y;
    display.sprites = [sprite(9, x, y)];
    return project(view).markers[0];
  };
  assert.equal(place(8, 4).labelRow, "bottom");
  assert.equal(place(8, 13).labelRow, "top");
  assert.equal(place(0, 8).labelSide, "hidden");
  assert.equal(place(19, 8).labelSide, "hidden");
  assert.equal(place(1, 8), undefined);
  assert.equal(place(8, 16), undefined);

  view.stages = [stage("lift")];
  display.sprites = [{ tile: 13, x: 80, y: 36 }];
  assert.equal(project(view).markers.length, 1, "a partially occluded holder still has a visible portion");
});

test("split and uncertain quantities get separate labels at the hook and truck", () => {
  const view = sample([stage("crane", 4, 4, "split"), stage("truck", 1, 2, "unknown")]);
  view.snapshot.display.sprites = [sprite(29, 15, 4), sprite(32, 16, 4), sprite(0, 11, 4)];
  const result = project(view);
  assert.deepEqual(coordinates(result), [["crane", 120, 32, 15, 4], ["truck", 128, 32, 16, 4]]);
  assert.deepEqual(result.markers.map(marker => [marker.labelSide, marker.amount, marker.uncertain]),
    [["left", "4", false], ["right", "1–2", true]]);
  assert.match(result.description, /Crane hook · 4 ore\. Truck · 1–2 ore \(uncertain\)/);

  view.snapshot.display.sprites.shift();
  const pendingCraneSprite = project(view);
  assert.deepEqual(coordinates(pendingCraneSprite), coordinates(result));
  assert.equal(pendingCraneSprite.markers[0].presentation, "site");
  assert.match(pendingCraneSprite.description, /Crane hook · 4 ore · machine site/);

  view.stages = [stage("crane", 0, 2, "unknown"), stage("truck", 0, 0, "complete")];
  assert.equal(project(view).markers[0].amount, "0–2");
  assert.equal(project(view).markers.length, 1);
});

test("a selected intermediate at a shared frame can identify a visible machine site", () => {
  const view = sample([stage("crane")]);
  view.step = { state: "held", sharedFrame: true, edge: { from: "lift", to: "crane" } };
  assert.equal(project(view).markers[0].presentation, "site");
  assert.match(project(view).description, /shared frame at the machine site/);
  view.stages = [stage("truck")];
  assert.equal(project(view).markers.length, 0);
  view.step.edge = { from: "crane", to: "truck" };
  assert.equal(project(view).markers[0].presentation, "site");
  view.step.sharedFrame = false;
  assert.equal(project(view).markers.length, 0);
});

test("sales, passed holders, telemetry gaps and a new follow never leave a false marker", () => {
  const view = sample([stage("crane", 4, 4, "complete"), stage("sale", 2)]);
  view.snapshot.display.sprites = [sprite(29, 15, 4), sprite(32, 16, 4)];
  assert.deepEqual(project(view).markers, []);
  view.status = "complete";
  assert.equal(project(view).description, "All 6 ore sold.");
  assert.equal(project(view).markers.length, 0);
  for (const status of ["lost", "offline"]) {
    view.status = status;
    assert.equal(project(view).description, "Ore location unavailable.");
    assert.equal(project(view).markers.length, 0);
  }
  assert.equal(project({ status: "waiting" }).description, "");
  assert.deepEqual(project({ status: "tracking" }).markers, []);
  assert.equal(project({ status: "tracking" }).description, "Ore location unavailable.");
});

test("the renderer preserves positioned nodes and clears them on follow-next", () => {
  class Element {
    style = {};
    dataset = {};
    textContent = "";
    children = [];
    append(child) { this.children.push(child); }
    replaceChildren(...children) { this.children = children; }
  }

  const overlay = new Element();
  const location = new Element();
  const document = {
    getElementById: id => id === "ore-overlay" ? overlay : location,
    createElement: () => new Element(),
  };
  const window = new EventTarget();
  const render = detail => window.dispatchEvent(new CustomEvent("mine:freight", { detail }));
  attach(document, window);

  const view = sample([stage("crane", 1, 4, "unknown")]);
  view.snapshot.display.sprites = [sprite(29, 15, 4)];
  render(view);
  const [marker] = overlay.children;
  assert.equal(marker.className, "ore-marker");
  assert.equal(marker.style.left, "75%");
  assert.equal(parseFloat(marker.style.top), 32 / 144 * 100);
  assert.equal(marker.dataset.quantity, 1);
  assert.equal(marker.dataset.quantityMax, 4);
  assert.equal(marker.dataset.state, "uncertain");
  assert.equal(marker.children[0].textContent, "1–4");
  assert.equal(overlay.style.clipPath, `inset(0 0 ${16 / 144 * 100}% 0)`);
  assert.equal(location.hidden, false);
  render(view);
  assert.equal(overlay.children[0], marker);
  view.snapshot.display.panel = { left: 8, top: 40, right: 152, bottom: 104 };
  render(view);
  const top = 40 * 100 / 144;
  const bottom = 104 * 100 / 144;
  const field = 128 * 100 / 144;
  assert.equal(overlay.style.clipPath, `polygon(evenodd, 0 0, 100% 0, 100% ${field}%, 0 ${field}%, 0 0, ` +
    `5% ${top}%, 95% ${top}%, 95% ${bottom}%, 5% ${bottom}%, 5% ${top}%)`);
  assert.equal(overlay.children.length, 1);
  render({ status: "waiting" });
  assert.equal(location.hidden, true);
  assert.equal(overlay.children.length, 0);
});
