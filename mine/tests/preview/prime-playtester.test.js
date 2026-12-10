"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const bindings = require("../../tools/preview/gbstudio.json").customControls;

// Exercise the browser script through its DOM and keyboard interface. The fake
// clock keeps tests independent of animation speed and never runs a cartridge.
function browser({ lockGranted = true } = {}) {
  class Event {
    constructor(type, options = {}) {
      this.type = type;
      Object.assign(this, options);
      this.defaultPrevented = false;
    }
    preventDefault() { this.defaultPrevented = true; }
  }
  class Target {
    constructor() { this.listeners = new Map(); }
    addEventListener(type, listener) {
      const listeners = this.listeners.get(type) || [];
      listeners.push(listener);
      this.listeners.set(type, listeners);
    }
    dispatchEvent(event) {
      for (const listener of this.listeners.get(event.type) || []) listener.call(this, event);
      return !event.defaultPrevented;
    }
  }
  class Element extends Target {
    constructor() {
      super();
      this.textContent = "";
      this.disabled = false;
      this.hidden = false;
      this.dataset = {};
      this.children = [];
    }
    append(...children) { this.children.push(...children); }
    prepend(...children) { this.children.unshift(...children); }
    replaceChildren(...children) { this.children = children; }
    focus() {}
    setAttribute() {}
    removeAttribute() {}
  }
  const elements = Object.fromEntries([
    "prime-playtester-toggle", "prime-playtester-status", "prime-playtester-log",
    "prime-playtester-details", "mainCanvas",
  ].map(id => [id, new Element()]));
  const document = new Target();
  document.visibilityState = "visible";
  document.getElementById = id => elements[id] || null;
  document.createElement = () => new Element();
  const window = new Target();
  window.document = document;
  // The shipped emulator consumes bound keys via preventDefault.
  window.addEventListener("keydown", event => { if (!event.isTrusted) event.preventDefault(); });
  let nextTimer = 1;
  const timers = new Map();
  const setTimeout = callback => { const id = nextTimer++; timers.set(id, callback); return id; };
  const clearTimeout = id => timers.delete(id);
  const lockRequests = [];
  const navigator = { locks: { request: async (name, options, callback) => {
    lockRequests.push({ name, ifAvailable: options.ifAvailable });
    return callback(lockGranted ? { name: "test lock" } : null);
  } } };
  const context = { window, document, navigator, KeyboardEvent: Event, CustomEvent: Event,
    setTimeout, clearTimeout, console, Date, Promise };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../../tools/preview/prime-playtester.js"), "utf8"), context);
  const keys = [];
  for (const type of ["keydown", "keyup"]) window.addEventListener(type, event => {
    keys.push({ type, key: event.key });
  });
  return {
    window, document, elements, keys, Event, lockRequests,
    snapshot(frame = 1, interaction = 0) {
      window.dispatchEvent(new Event("mine:snapshot", { detail: {
        frame, run_id: 1, rom_sha256: "test", ui: { x: 10, y: 4, mode: 1, interaction, session: 1, selection: 0 },
        mine: { seed: 0x51a7, tick: 0, cash: 44, sold: 0, spent: 0 },
        display: { panelPhase: 0 }, machines: [], enemies: [], carts: [],
      } }));
    },
    async flush(limit = 100) {
      for (let i = 0; i < limit; i++) {
        await Promise.resolve();
        const next = timers.entries().next();
        if (next.done) break;
        timers.delete(next.value[0]);
        next.value[1]();
      }
      await Promise.resolve();
    },
  };
}

test("autoplay sends paired events using the shipped cartridge bindings", async () => {
  const app = browser();
  app.snapshot();
  app.elements["prime-playtester-toggle"].dispatchEvent(new app.Event("click"));
  await Promise.resolve();
  app.snapshot(2, 1);
  await Promise.resolve();
  app.snapshot(7, 1);
  await Promise.resolve();
  assert.ok(app.keys.length >= 2, "autoplay should issue a cartridge input");
  assert.equal(app.keys[0].type, "keydown");
  assert.ok(bindings.a.includes(app.keys[0].key), "the first command opens site orders");
  for (let i = 0; i < app.keys.length; i += 2) {
    const [down, up] = app.keys.slice(i, i + 2);
    assert.equal(down.type, "keydown");
    assert.deepEqual(up, { type: "keyup", key: down.key });
    assert.ok(Object.values(bindings).some(keys => keys.includes(down.key)), `${down.key} is a shipped control`);
  }
});

test("a trusted human input stops autoplay without consuming the input", async () => {
  const app = browser();
  app.snapshot();
  app.elements["prime-playtester-toggle"].dispatchEvent(new app.Event("click"));
  await Promise.resolve();
  assert.deepEqual(app.keys, [{ type: "keydown", key: "z" }]);
  const takeover = new app.Event("keydown", { key: "ArrowLeft", isTrusted: true });
  assert.equal(app.window.dispatchEvent(takeover), true);
  assert.deepEqual(app.keys.slice(1), [
    { type: "keyup", key: "z" }, { type: "keydown", key: "ArrowLeft" },
  ], "takeover releases the held key and passes the human key through");
  const afterTakeover = app.keys.length;
  await app.flush();
  assert.equal(app.keys.slice(afterTakeover).filter(event => event.type === "keydown").length, 0,
    "no further automated keydown follows takeover");
  assert.equal(takeover.defaultPrevented, false);
});


test("a denied exclusive lock sends no cartridge input", async () => {
  const app = browser({ lockGranted: false });
  app.snapshot();
  app.elements["prime-playtester-toggle"].dispatchEvent(new app.Event("click"));
  await app.flush();
  assert.deepEqual(app.lockRequests, [{ name: "ono-sendai-prime-playtester", ifAvailable: true }]);
  assert.deepEqual(app.keys, []);
  assert.match(app.elements["prime-playtester-status"].textContent, /active in another view/);
  assert.equal(app.elements["prime-playtester-toggle"].textContent, "Start playtester");
});

test("hiding the tab releases the held key and showing it does not resume playback", async () => {
  const app = browser();
  app.snapshot();
  app.elements["prime-playtester-toggle"].dispatchEvent(new app.Event("click"));
  await Promise.resolve();
  assert.deepEqual(app.keys, [{ type: "keydown", key: "z" }]);
  app.document.visibilityState = "hidden";
  app.document.dispatchEvent(new app.Event("visibilitychange"));
  assert.deepEqual(app.keys, [{ type: "keydown", key: "z" }, { type: "keyup", key: "z" }]);
  assert.match(app.elements["prime-playtester-status"].textContent, /hidden/i);
  app.document.visibilityState = "visible";
  app.document.dispatchEvent(new app.Event("visibilitychange"));
  app.snapshot(2, 1);
  app.snapshot(7, 1);
  await app.flush();
  assert.equal(app.keys.length, 2);
  assert.equal(app.lockRequests.length, 1);
  assert.equal(app.elements["prime-playtester-toggle"].textContent, "Start playtester");
});

test("viewing the log leaves playback running; a game pointer takes control", async () => {
  const app = browser();
  app.snapshot();
  app.elements["prime-playtester-toggle"].dispatchEvent(new app.Event("click"));
  await Promise.resolve();
  const logPointer = new app.Event("pointerdown", {
    isTrusted: true, target: { closest: () => null },
  });
  assert.equal(app.window.dispatchEvent(logPointer), true);
  assert.deepEqual(app.keys, [{ type: "keydown", key: "z" }]);
  assert.equal(app.elements["prime-playtester-toggle"].textContent, "Take control");

  const gamePointer = new app.Event("pointerdown", {
    isTrusted: true, target: { closest: selector => selector.includes("#game") ? app.elements.mainCanvas : null },
  });
  assert.equal(app.window.dispatchEvent(gamePointer), true);
  assert.deepEqual(app.keys, [{ type: "keydown", key: "z" }, { type: "keyup", key: "z" }]);
  assert.equal(gamePointer.defaultPrevented, false);
  assert.match(app.elements["prime-playtester-status"].textContent, /Pointer takeover/);
  app.snapshot(2, 1);
  await app.flush();
  assert.equal(app.keys.length, 2);
});
