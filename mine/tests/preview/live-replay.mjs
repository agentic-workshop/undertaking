import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { Console } from "node:console";
import { createHash, webcrypto } from "node:crypto";
import { once } from "node:events";
import { readFileSync } from "node:fs";
import { relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createContext, runInContext } from "node:vm";

const project = fileURLToPath(new URL("../../..", import.meta.url));
const digest = (data) => createHash("sha256").update(data).digest("hex");
const stages = ["drill", "cart", "lift", "crane", "truck", "sale"];
const LCD_FRAME_MS = 1000 * 70224 / 4194304;
export const panelReplay = {
  rom: process.env.MINE_PREVIEW_REPLAY_ROM ?? "mine/build/ono-sendai-mine.gbc",
  acceptance: process.env.MINE_PREVIEW_REPLAY_ACCEPTANCE ?? "acceptance/mine-panels",
};
export const fieldGuideReplay = {
  ...panelReplay,
  acceptance: process.env.MINE_PREVIEW_REPLAY_ACCEPTANCE ?? "acceptance/mine-field-guide",
};
export const undertakingReplay = {
  ...panelReplay,
  acceptance: process.env.MINE_PREVIEW_REPLAY_ACCEPTANCE ?? "acceptance/undertaking-opening",
};
export const zoomReplay = {
  rom: process.env.MINE_PREVIEW_REPLAY_ROM ?? "acceptance/undertaking-zoom/cartridge/ono-sendai-mine.gbc",
  acceptance: process.env.MINE_PREVIEW_REPLAY_ACCEPTANCE ?? "acceptance/undertaking-zoom",
};
const openingBounds = [[64, 64, 96, 80], [40, 56, 120, 88], [24, 48, 136, 96], [8, 40, 152, 104]];

export function acceptanceForDigest(sha256) {
  for (const acceptance of ["acceptance/undertaking-zoom-fix", "acceptance/undertaking-zoom",
    "acceptance/undertaking-opening", "acceptance/mine-field-guide", "acceptance/mine-enrichment", "acceptance/mine-panels"]) {
    try {
      const record = JSON.parse(readFileSync(resolve(project, acceptance, "integration/native-replay.json"), "utf8"));
      if (record.rom.sha256 === sha256) return acceptance;
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }
  return fieldGuideReplay.acceptance;
}

class Element extends EventTarget {
  constructor(tagName) {
    super();
    this.tagName = tagName;
    this.children = [];
    this.attributes = {};
    this.dataset = {};
    this.style = {
      setProperty(name, value) { this[name] = String(value); },
      removeProperty(name) { delete this[name]; },
    };
    this.hidden = false;
    this.disabled = false;
    this.textContent = "";
    this.clientWidth = 400;
    const classes = new Set();
    this.classList = {
      add: (...values) => values.forEach((value) => classes.add(value)),
      remove: (...values) => values.forEach((value) => classes.delete(value)),
      contains: (value) => classes.has(value),
      toggle(value, enabled) {
        if (enabled) classes.add(value);
        else classes.delete(value);
      },
    };
  }

  get id() { return this.attributes.id; }
  get lastElementChild() { return this.children.filter((child) => child instanceof Element).at(-1); }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
    if (name.startsWith("data-")) {
      const key = name.slice(5).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
      this.dataset[key] = String(value);
    }
    if (name === "hidden" || name === "disabled") this[name] = true;
  }

  removeAttribute(name) {
    delete this.attributes[name];
    if (name === "hidden" || name === "disabled") this[name] = false;
  }

  append(...children) {
    for (const child of children) {
      if (child instanceof Element) {
        const oldChildren = child.parentElement?.children;
        if (oldChildren?.includes(child)) oldChildren.splice(oldChildren.indexOf(child), 1);
        child.parentElement = this;
      }
      this.children.push(child);
    }
  }
  appendChild(child) { this.append(child); return child; }
  prepend(child) { child.parentElement = this; this.children.unshift(child); }
  remove() {
    const siblings = this.parentElement?.children;
    if (siblings) siblings.splice(siblings.indexOf(this), 1);
  }
  replaceChildren(...children) { this.children = []; this.append(...children); }
  focus() {}

  closest(selector) {
    const tags = selector.split(",").map((tag) => tag.trim());
    for (let node = this; node; node = node.parentElement) {
      if (tags.includes(node.tagName)) return node;
    }
    return null;
  }

  querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }

  querySelectorAll(selector) {
    const match = /^([\w-]+)?(?:#([\w-]+))?(?:\[([\w-]+)(?:=["']?([\w-]+)["']?)?\])?$/.exec(selector);
    assert(match, `unsupported replay DOM selector ${selector}`);
    const [, tag, id, attr, value] = match;
    const found = [];
    for (const child of this.children) {
      if (typeof child === "string") continue;
      const actual = attr?.startsWith("data-")
        ? child.dataset[attr.slice(5).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())]
        : child.attributes[attr];
      if ((!tag || child.tagName === tag) && (!id || child.id === id) &&
          (!attr || actual !== undefined && (!value || actual === value))) {
        found.push(child);
      }
      found.push(...child.querySelectorAll(selector));
    }
    return found;
  }

  getContext(kind) {
    assert.equal(kind, "2d");
    return {
      createImageData: (width, height) => ({ data: new Uint8ClampedArray(width * height * 4) }),
      putImageData: ({ data }) => { this.framebuffer = data.slice(); },
      drawImage() {},
      fillRect() {},
    };
  }
}

function parseDocument(html) {
  const document = new Element("#document");
  document.documentElement = {};
  document.createElement = (tag) => new Element(tag);
  document.createElementNS = (_namespace, tag) => new Element(tag);
  document.getElementById = (id) => document.querySelector(`#${id}`);
  document.readyState = "loading";
  document.visibilityState = "visible";
  const stack = [document];
  const voidElements = new Set(["link", "meta", "img", "input", "br", "hr"]);
  for (const match of html.matchAll(/<\/?([a-z][\w-]*)\b([^>]*)>/gi)) {
    const [source, tag, attributes] = match;
    if (source.startsWith("</")) {
      assert.equal(stack.pop().tagName, tag, "unbalanced replay markup");
      continue;
    }
    const element = document.createElement(tag);
    for (const [, name, quoted, single, bare] of attributes.matchAll(/([\w-]+)(?:=(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) {
      element.setAttribute(name, quoted ?? single ?? bare ?? "");
    }
    stack.at(-1).append(element);
    if (!voidElements.has(tag)) stack.push(element);
  }
  document.body = document.querySelector("body");
  return document;
}

class SilentAudio {
  sampleRate = 48000;
  currentTime = 0;
  state = "running";
  suspend() {}
  resume() {}
  createBuffer(_channels, size) { return { getChannelData: () => new Float32Array(size) }; }
  createBufferSource() { return { connect() {}, start() {} }; }
}

export async function launchPreview({ rom, acceptance } = panelReplay) {
  const server = spawn("python3", ["mine/tools/preview/serve.py", "--port", "0", "--rom", rom,
    "--acceptance-dir", acceptance], {
    cwd: project, stdio: ["ignore", "pipe", "inherit"],
  });
  const exit = once(server, "exit");
  try {
    const output = await Promise.race([
      once(server.stdout, "data").then(([chunk]) => String(chunk)),
      exit.then(([code]) => { throw new Error(`preview exited with code ${code}`); }),
    ]);
    const [url] = output.match(/http:\/\/127\.0\.0\.1:\d+\//) ?? [];
    assert(url, `no preview URL in ${output}`);
    return { url, close: () => { server.kill(); return exit; } };
  } catch (error) {
    server.kill();
    throw error;
  }
}

export async function closeMineStatus(tap) {
  await tap("x", ({ ui }) => ui.interaction === 9, "B returns to the Mine Office");
  return tap("x", ({ ui }) => ui.interaction === 0, "B returns to the mine");
}

export async function restartShift(tap, session, edit) {
  await tap("Enter", ({ ui }) => ui.mode === 2, "Start pauses the shift");
  await tap("ArrowDown", ({ ui }) => ui.mode === 2, "select New Shift");
  await tap("z", ({ ui }) => ui.mode === 3, "open the seed editor");
  if (edit) await edit();
  await tap("z", ({ ui }) => ui.mode === 4, "review the seed");
  return tap("z", ({ ui }) => ui.session === session && ui.mode === 1, "confirm the new shift");
}

export async function panelOpening(replay, button, isOpen) {
  const { current, advanceFrame, document, key } = replay;
  const initial = current();
  assert.equal(initial.display.panelPhase, 0, "a panel is already open before the reveal");
  const byId = id => document.getElementById(id);
  const canvas = byId("mainCanvas");
  const initialPixels = canvas.framebuffer;
  const overlay = byId("ore-overlay");
  const frames = [];
  let opened;
  key("keydown", button);
  try {
    for (let remaining = 24; remaining > 0; --remaining) {
      await advanceFrame();
      const state = current();
      const { panel, panelPhase, windowY, scrollY, viewScroll } = state.display;
      if (!opened && isOpen(state)) {
        opened = state;
        key("keyup", button);
      }
      assert.equal(windowY, 128, "the HUD moved during the reveal");
      assert.equal(scrollY, initial.display.scrollY, "opening a panel moved the field");
      assert.equal(viewScroll, initial.ui.scroll, "the renderer presented another mine row");
      assert.equal(state.ui.scroll, initial.ui.scroll, "opening a panel moved the camera");
      if (panelPhase && frames.at(-1)?.phase !== panelPhase) {
        const { left, top, right, bottom } = panel;
        const bounds = [left, top, right, bottom];
        assert.deepEqual(bounds, openingBounds[panelPhase - 1], "unexpected panel bounds");
        assert.match(overlay.style.clipPath, /^polygon\(evenodd,/);
        assert(overlay.style.clipPath.includes(`${left * 100 / 160}% ${top * 100 / 144}%`));
        const holders = overlay.querySelectorAll("[data-holder]").map(({ dataset }) => dataset.holder);
        const pixels = canvas.framebuffer;
        const changedRows = Array(128).fill(0);
        const changedColumns = Array(160).fill(0);
        for (let y = 0; y < 128; ++y) {
          for (let x = 0; x < 160; ++x) {
            const i = (y * 160 + x) * 4;
            if (pixels[i] === initialPixels[i] && pixels[i + 1] === initialPixels[i + 1] &&
                pixels[i + 2] === initialPixels[i + 2]) continue;
            ++changedRows[y];
            ++changedColumns[x];
          }
        }
        // Ignore a changing 8px field tile carried over from the last live frame.
        const spansPanel = count => count > 8;
        const changed = [changedColumns.findIndex(spansPanel), changedRows.findIndex(spansPanel),
          changedColumns.findLastIndex(spansPanel) + 1, changedRows.findLastIndex(spansPanel) + 1];
        assert.deepEqual(changed, bounds, "the framebuffer and reported panel bounds differ");
        frames.push({ phase: panelPhase, bounds, frame: state.frame, revealFrame: state.frame - initial.frame,
          scroll: viewScroll, holders, changedPixels: changed, canvasSha256: digest(pixels) });
      }
      if (panelPhase === openingBounds.length) break;
    }
  } finally {
    if (!opened) key("keyup", button);
  }
  assert(opened, "the panel did not open in response to pad input");
  assert.deepEqual(frames.map(({ phase }) => phase), [1, 2, 3, 4], "reveal phases were missed");
  assert.equal(new Set(frames.map(({ canvasSha256 }) => canvasSha256)).size, 4,
    "the LCD did not show distinct images during the reveal");
  return { opened, frames };
}

export async function withReplay(url, run, { allowTelemetryLoss = false, captureOam = false, inputs = panelReplay } = {}) {
  const hashes = {};
  const jsSources = new Map();
  const requested = new Map();
  async function fetchAsset(path, options) {
    const asset = new URL(path, url);
    assert.equal(asset.origin, new URL(url).origin, "unexpected external preview request");
    const response = await fetch(asset, options);
    assert(response.ok, `GET ${asset.pathname}: ${response.status}`);
    const contents = await response.arrayBuffer();
    hashes[asset.pathname] = digest(Buffer.from(contents));
    return new Response(contents, { status: response.status, headers: response.headers });
  }

  const page = await (await fetchAsset("/")).text();
  assert.match(page, /<dt>A · Site orders<\/dt><dd><kbd>Z<\/kbd>/);
  assert.match(page, /<dt>Select · Mine Office<\/dt><dd><kbd>Shift<\/kbd>/);
  const document = parseDocument(page);
  for (const sheet of document.querySelectorAll("link[href]")) {
    await fetchAsset(sheet.attributes.href);
  }
  for (const script of document.querySelectorAll("script[src]")) {
    const src = script.attributes.src;
    jsSources.set(src, await (await fetchAsset(src)).text());
  }
  const windowEvents = new EventTarget();
  const snapshots = [];
  const states = [];
  const errors = [];
  const holds = [];
  const handoffs = [];
  windowEvents.addEventListener("mine:snapshot", (event) => snapshots.push(event.detail));
  windowEvents.addEventListener("mine:freight", (event) => states.push(structuredClone(event.detail)));
  windowEvents.addEventListener("mine:telemetry-error", (event) => errors.push(event.detail));
  windowEvents.addEventListener("mine:telemetry-hold", (event) => holds.push(event.detail));
  windowEvents.addEventListener("mine:handoff", (event) => handoffs.push(structuredClone(event.detail)));
  let rafId = 0;
  let intervalId = 0;
  const verificationDigests = [];
  const resizeObservers = new Map();
  const callbacks = new Map();
  const intervals = new Map();
  const timers = new Set();
  let frame = 0;
  let time = 0;
  let clockOffset = 0;
  const browser = createContext({
    document, CustomEvent, Event, URL, TextDecoder, WebAssembly, AbortSignal, queueMicrotask,
    console: new Console({ stdout: process.stderr, stderr: process.stderr }),
    location: new URL(url),
    navigator: { userAgent: "iPhone", getGamepads: () => [],
      locks: { request: async (_name, _options, callback) => callback({}) } },
    KeyboardEvent: class extends Event {
      constructor(type, options) {
        super(type, options);
        this.key = options.key;
      }
    },
    AudioContext: SilentAudio,
    Option: class extends Element {
      constructor(label, value) {
        super("option");
        this.textContent = label;
        this.value = value;
      }
    },
    ResizeObserver: class {
      constructor(callback) { this.callback = callback; }
      observe(target) { resizeObservers.set(target, this.callback); }
    },
    localStorage: { getItem: () => null, setItem() {} },
    performance: { now: () => time },
    crypto: { subtle: {
      digest(...args) {
        const pending = webcrypto.subtle.digest(...args);
        verificationDigests.push(pending);
        return pending;
      },
    } },
    fetch(path, options) {
      const pending = fetchAsset(path, options);
      requested.set(new URL(path, url).pathname, pending);
      return pending;
    },
    setTimeout(callback, delay, ...args) {
      const id = setTimeout(() => { timers.delete(id); callback(...args); }, delay);
      timers.add(id);
      return id;
    },
    clearTimeout(id) { clearTimeout(id); timers.delete(id); },
    setInterval(callback, period) {
      intervals.set(++intervalId, { callback, period, next: time + period });
      return intervalId;
    },
    clearInterval(id) { intervals.delete(id); },
    addEventListener: windowEvents.addEventListener.bind(windowEvents),
    removeEventListener: windowEvents.removeEventListener.bind(windowEvents),
    dispatchEvent: windowEvents.dispatchEvent.bind(windowEvents),
    requestAnimationFrame(callback) { callbacks.set(++rafId, callback); return rafId; },
    cancelAnimationFrame(id) { callbacks.delete(id); },
  });
  browser.window = browser;
  const current = () => snapshots.at(-1);
  const tracked = () => states.at(-1);
  function key(type, value) {
    const event = new Event(type, { cancelable: true });
    Object.defineProperty(event, "key", { value });
    windowEvents.dispatchEvent(event);
    assert(event.defaultPrevented, `${value} was unhandled by the shipped keyboard binding`);
  }
  async function advanceFrame(elapsed = LCD_FRAME_MS, { skipRaf } = {}) {
    ++frame;
    clockOffset += elapsed - LCD_FRAME_MS;
    time = frame * LCD_FRAME_MS + clockOffset;
    const scheduled = [...callbacks];
    callbacks.clear();
    for (const [id, callback] of scheduled) {
      if (id === skipRaf) callbacks.set(id, callback);
      else callback(time);
    }
    for (const interval of intervals.values()) {
      if (interval.next > time) continue;
      interval.next += interval.period;
      interval.callback();
    }
    // A real RAF callback's microtasks drain before the next animation frame.
    await new Promise(setImmediate);
    if (!allowTelemetryLoss) {
      assert.deepEqual(errors, [], "the bridge reported an error");
      assert.deepEqual(holds, [], "the bridge held emulator telemetry during native gameplay");
    }
  }
  async function until(condition, label, limit = 180) {
    for (let i = 0; i < limit; ++i) {
      await advanceFrame();
      if (current() && condition(current())) return current();
    }
    throw new Error(`timed out at frame ${frame}, tick ${current()?.mine?.tick}, mode ${current()?.ui.mode}, awaiting ${label}`);
  }
  async function tap(value, condition, label, limit = 20) {
    const previousFrame = current().frame;
    key("keydown", value);
    const state = await until((state) => state.frame > previousFrame && condition(state), label, limit);
    key("keyup", value);
    // A render may run across several LCD frames. Leave one full observed
    // game update for the released button before the next key press.
    let firstReleased;
    await until((sample) => {
      if (sample.frame === state.frame) return false;
      firstReleased ??= sample.frame;
      return sample.frame > firstReleased;
    }, `release ${value}`, 20);
    return state;
  }
  function click(id) {
    const element = document.getElementById(id);
    assert(element && !element.disabled && !element.hidden, `cannot click #${id}`);
    // The runtime's capture listener starts audio before the target handles a click.
    windowEvents.dispatchEvent(new Event("click"));
    element.dispatchEvent(new Event("click"));
  }

  try {
    for (const [src, source] of jsSources) {
      document.currentScript = { src: new URL(src, url).href };
      runInContext(source, browser, { filename: src });
    }
    document.currentScript = null;
    document.readyState = "interactive";
    document.dispatchEvent(new Event("DOMContentLoaded"));
    windowEvents.dispatchEvent(new Event("load"));

    // HTTP fetch and the browser crypto service complete independently of RAF.
    for (let i = 0; i < 1000 && !callbacks.size && !errors.length; ++i) {
      await new Promise((resolve) => setTimeout(resolve, 5));
    }
    assert(callbacks.size, "the shipped runtime did not start an animation loop");
    assert(requested.has("/state-model.json"), "the view did not load the machine state model");
    await requested.get("/state-model.json");
    await new Promise(setImmediate);
    const verified = (await Promise.all(verificationDigests)).map(bytes => Buffer.from(bytes).toString("hex"));
    assert(verified.includes(hashes["/current.gbc"]), "the bridge did not verify the ROM given to the emulator");
    assert(verified.includes(hashes["/state-model.json"]), "the view did not verify the state model bytes");

    const emulator = runInContext("emulator", browser);
    let memoryWrites = 0;
    let runCalls = 0;
    const frameOam = new Map();
    const frameRegisters = new Map();
    const originalWrite = emulator.module._emulator_write_mem;
    const originalRun = emulator.module._emulator_run_until_f64;
    emulator.module._emulator_write_mem = (...args) => {
      ++memoryWrites;
      return originalWrite(...args);
    };
    emulator.module._emulator_run_until_f64 = (...args) => {
      ++runCalls;
      const result = originalRun(...args);
      if (captureOam && (result & 1)) {
        // Live RAF can continue past VBlank into a period when OAM is inaccessible.
        const [handle] = args;
        const bytes = Array.from({ length: 160 }, (_, offset) =>
          emulator.module._emulator_read_mem(handle, 0xfe00 + offset));
        const registers = [0xff43, 0xff42, 0xff4b, 0xff4a, 0xff40].map(address =>
          emulator.module._emulator_read_mem(handle, address));
        frameOam.set(emulator.ticks, bytes);
        frameRegisters.set(emulator.ticks, registers);
        if (frameOam.size > 32) {
          const oldest = frameOam.keys().next().value;
          frameOam.delete(oldest);
          frameRegisters.delete(oldest);
        }
      }
      return result;
    };
    await until((state) => state.opening || state.ui.session === 1, "cold boot");
    const boot = current();
    if (boot.schema_version >= 4) {
      assert.deepEqual([boot.ui.mode, boot.ui.title_selection, boot.ui.session, boot.mine], [6, 0, 0, null]);
    } else {
      assert.deepEqual([boot.mine.seed, boot.mine.cash, boot.mine.tick], [0x51a7, 44, 0]);
    }
    assert.equal(boot.rom_sha256, hashes["/current.gbc"]);
    assert.equal(boot.rom_sha256, digest(readFileSync(resolve(project, inputs.rom))));
    const noiPath = resolve(project, inputs.rom.replace(/\.gbc$/, ".noi"));
    const symbols = readFileSync(noiPath, "ascii");
    assert.equal(boot.noi_sha256, digest(symbols));
    const modelPath = resolve(project, inputs.acceptance, "model/manifest.json");
    const replayPath = resolve(project, inputs.acceptance, "integration/native-replay.json");
    hashes["mine/tools/preview/serve.py"] = digest(readFileSync(`${project}/mine/tools/preview/serve.py`));
    for (const path of [noiPath, modelPath, replayPath]) {
      hashes[relative(project, path)] = digest(readFileSync(path));
    }
    assert.equal(hashes[relative(project, modelPath)], hashes["/state-model.json"]);
    assert.equal(boot.replay_sha256, hashes[relative(project, replayPath)]);
    if (boot.schema_version >= 3) assert.equal(boot.model_sha256, hashes["/state-model.json"]);
    const symbolsByName = new Map(Array.from(symbols.matchAll(/^DEF (\w+) (0x[\da-f]+)$/gim),
      ([, name, address]) => [name, Number(address)]));
    const symbol = name => {
      const address = symbolsByName.get(name);
      assert(Number.isInteger(address), `symbol ${name} was not emitted by the linker`);
      return address;
    };
    const address = symbol("_mine_sim");
    const read = (address) => emulator.module._emulator_read_mem(emulator.e, address);
    const readByte = (offset) => read(address + offset);
    const readWord = (offset) => readByte(offset) + 256 * readByte(offset + 1);

    return await run({ boot, click, key, tap, until, advanceFrame, document,
      emulator, hashes, snapshots, states, errors, holds, handoffs, resizeObservers, current, tracked,
      symbol, read, readWord, digest, frameOam, frameRegisters, frame: () => frame, memoryWrites: () => memoryWrites,
      runCalls: () => runCalls });
  } finally {
    for (const id of timers) clearTimeout(id);
  }
}

function runLive(url) {
  return withReplay(url, async replay => {
    const { boot, document, resizeObservers, current, tracked, read, readWord, symbol,
      until, tap, advanceFrame, snapshots, states, memoryWrites, hashes, frame } = replay;
    const freightDuringMenu = () => {
      const { snapshot: _snapshot, ...freight } = tracked();
      return freight;
    };
    const panel = document.querySelector("#machine-model");
    const graphSlot = [...resizeObservers.keys()][0];
    panel.open = true;
    panel.dispatchEvent(new Event("toggle"));
    await until(() => graphSlot.querySelector("svg"), "the machine state graph");
    assert.equal(graphSlot.querySelector("svg").attributes.viewBox, "0 0 360 150");
    const picker = panel.querySelector("select");
    assert(picker.children.some(option => option.textContent === "Gallery 1 cart"));
    assert(!picker.children.some(option => option.textContent === "Gallery 2 cart"), "unopened gallery shown in picker");
    const milestones = [];
    let frozenMenu;
    const predicates = [
      ({ machines }) => machines.some(({ x, y, ore }) => x === 7 && y === 8 && ore > 0),
      ({ carts }) => carts[0].load === 6 && carts[0].x !== 10,
      ({ lift }) => lift.load === 6 && lift.y > 4,
      ({ mine }) => mine.crane_load > 0,
      ({ mine }) => mine.truck_load === 6 && mine.truck_away === 0,
      ({ mine }) => mine.sold > 0,
    ];
    for (const [index, stage] of stages.entries()) {
      const state = await until(predicates[index], stage, 2200);
      const tracker = tracked();
      assert(tracker?.load, `tracker has no load at ${stage}`);
      assert.equal(tracker.load.tier, 1);
      assert.deepEqual({ x: tracker.load.source.x, y: tracker.load.source.y }, { x: 7, y: 8 });
      assert(tracker.transitions.some(({ to }) => to === stage), `tracker missed ${stage}`);
      const node = document.querySelector(`[data-stage=${stage}]`);
      const expectedState = { crane: "split", sale: "complete" }[stage] ?? "active";
      assert.equal(node.dataset.state, expectedState, `view did not update ${stage}`);
      assert.equal(document.querySelector("#receipt-record").hidden, stage !== "sale");
      const edge = document.querySelector(`[data-edge-to=${stage}]`);
      if (edge) assert.equal(edge.dataset.state, stage === "crane" ? "observed" : "current");
      const { tick, sold, revenue, cash, fuel_paid, wages_paid, crane_load, truck_load } = state.mine;
      milestones.push({
        stage, frame: state.frame, tick, sold, revenue, cash, fuel_paid, wages_paid,
        drill: state.machines.find(({ x, y }) => x === 7 && y === 8).ore,
        cart: state.carts[0].load, lift: state.lift.load, crane: crane_load, truck: truck_load,
      });
      if (stage === "lift") {
        const lifted = () => document.querySelector("[data-holder=lift]");
        await until(() => lifted(), "the tracked lift is visible before the Office opens");
        const { frames: officeReveal } = await panelOpening(replay, "Shift",
          ({ ui }) => ui.interaction === 9 && ui.selection === 0);
        assert.deepEqual(officeReveal.at(-1).holders, [], "the loaded lift overlaps the settled panel");
        const opened = await tap("z", ({ ui }) => ui.interaction === 5, "A opens Mine Status");
        assert(opened.paused, "the bridge missed the frozen mine menu");
        assert.equal(document.querySelector("#signal").dataset.state, "held");
        const frozen = freightDuringMenu();
        const sampleCount = snapshots.length;
        for (let i = 0; i < 90; ++i) await advanceFrame();
        assert(snapshots.length > sampleCount, "the bridge stopped reporting during the native menu");
        assert.equal(current().mine.tick, opened.mine.tick);
        assert.deepEqual(freightDuringMenu(), frozen, "tracker changed while the native simulation was frozen");
        frozenMenu = { tick: opened.mine.tick, frames: 90, settledSamples: snapshots.length - sampleCount,
          officeReveal };
        await closeMineStatus(tap);
        assert.equal(current().paused, false);
        assert.equal(document.querySelector("#signal").dataset.state, "live");
        await until(({ display }) => display.panelPhase === 0 && lifted(),
          "the ore highlight returns as the panel closes");
      }
    }

    const sale = current();
    assert.deepEqual(milestones.map(({ tick }) => tick), [18, 65, 87, 98, 104, 109]);
    const expectedReceipt = { tick: 109, tier: 1, quantity: 6, revenue: 30, unitPrice: 5 };
    assert.equal(tracked().status, "complete");
    assert.equal(tracked().load.quantity, 6);
    assert.deepEqual(tracked().transitions.map(({ to }) => to), [
      "drill", "cart", "lift", "crane", "truck", "truck", "truck", "sale",
    ]);
    assert.deepEqual(tracked().transitions.map(({ tick, quantity }) => [tick, quantity]), [
      [18, 2], [65, 6], [87, 6], [98, 6], [98, 2], [101, 2], [104, 2], [109, 6],
    ]);
    assert.equal(tracked().receipts.length, 1);
    assert.deepEqual(Object.fromEntries(Object.keys(expectedReceipt).map((key) => [key, tracked().receipts[0][key]])),
      expectedReceipt);
    assert.equal(sale.mine.cash, 62);
    assert.equal(sale.mine.fuel_paid, 8);
    assert.equal(sale.mine.wages_paid, 4);
    assert.equal(sale.mine.truck_away, 1);
    assert.equal(sale.mine.truck_load, 0);
    assert.deepEqual([readWord(0), readWord(4), readWord(6), readWord(14)], [62, 6, 30, 109],
      "tracked sale differs from an independent read of the running cartridge");
    assert.equal(memoryWrites(), 0, "preview wrote to cartridge memory");
    assert.equal(document.querySelector("[data-stage=sale]").dataset.state, "complete");
    assert(!document.querySelector("#receipt-record").hidden, "the view hid the first sale receipt");
    assert.equal(document.querySelector("#receipt-revenue").textContent, "$30");
    assert.match(document.querySelector("#receipt-sales").children[0].textContent, /6 ore × \$5 = \$30/);
    const completed = tracked();
    const awayNode = () => graphSlot.querySelector("[data-model-state=MINE_TRUCK_AWAY]");
    const departEdge = () => graphSlot.querySelector("[data-edge=truck_depart]");
    await until(() => awayNode()?.classList.contains("mm-node-current"), "truck away highlighted in machine graph");
    assert(departEdge()?.classList.contains("mm-edge-current"), "machine graph did not highlight departure");
    graphSlot.clientWidth = 200;
    resizeObservers.get(graphSlot)();
    await until(() => graphSlot.querySelector("svg").attributes.viewBox === "0 0 150 98",
      "compact machine state graph");
    assert(awayNode().classList.contains("mm-node-current"));
    assert(departEdge().classList.contains("mm-edge-current"));
    await until(({ mine }) => mine.tick === 111, "sale receipt retained during subsequent simulation");
    assert.deepEqual(tracked().receipts, completed.receipts);
    assert.deepEqual(tracked().transitions, completed.transitions);

    async function descendTo(y) {
      for (let row = current().ui.y + 1; row <= y; row++) {
        await tap("ArrowDown", ({ ui }) => ui.y === row, `move to shaft row ${row}`);
      }
    }

    async function placeSiteOrder(label, price) {
      const { opened, frames: siteReveal } = await panelOpening(replay, "z", ({ ui }) => ui.interaction === 1);
      assert(opened.paused);
      const quoted = await tap("z", ({ ui }) => ui.interaction === 10, `quote ${label}`);
      assert.equal(quoted.mine.spent, opened.mine.spent, "quotation spent cash");
      assert.equal(quoted.mine.tick, opened.mine.tick, "mine tick advanced inside contextual order");
      const placed = await tap("z", ({ ui }) => ui.interaction === 0, `confirm ${label}`);
      assert.equal(placed.mine.spent - quoted.mine.spent, price, `paid exactly for ${label}`);
      await until(({ display }) => display.panelPhase === 0, "the paid order closes the panel");
      return { placed, siteReveal };
    }

    await descendTo(8);
    await placeSiteOrder("sink to y12", 8);
    await descendTo(12);
    await placeSiteOrder("sink to y16", 9);
    await descendTo(16);
    await placeSiteOrder("sink to y20", 10);
    await descendTo(20);
    await tap("ArrowLeft", ({ ui }) => ui.x === 9, "move onto the west tunnel face");
    const { placed: shallow, siteReveal } = await placeSiteOrder("open a y20 landing", 3);
    assert.deepEqual([shallow.carts[1].y, shallow.carts[1].landing], [20, 20]);
    const landingAddress = symbol("_world_chosen_levels");
    assert.equal(read(landingAddress + 1), 20, "shallow landing differs from native world RAM");
    await until(() => picker.children.some(option => option.value === "cart:20"), "opened cart appears in machine picker");
    assert(!picker.children.some(option => option.value === "cart:24"), "unselected elevation appeared as a cart");
    assert.deepEqual(tracked().receipts, completed.receipts, "construction cleared an earlier sale");

    const restart = await restartShift(tap, 2,
      () => tap("Shift", ({ ui }) => ui.mode === 3, "copy the current seed in the editor"));
    assert.deepEqual([restart.mine.seed, restart.mine.tick, restart.mine.cash], [boot.mine.seed, 0, 44]);
    assert.deepEqual([restart.carts[1].y, restart.carts[1].landing], [24, 0]);
    assert.equal(tracked().status, "waiting");
    assert.deepEqual(tracked().receipts, [], "the previous shift receipt persisted after restarting");
    assert(document.querySelector("#receipt-record").hidden, "the last shift's receipt remained visible");
    const fresh = await restartShift(tap, 3);
    assert.notEqual(fresh.mine.seed, restart.mine.seed, "the fresh seed repeats the last shift");
    assert.deepEqual([fresh.mine.tick, fresh.mine.cash], [0, 44]);

    for (const [index, state] of snapshots.entries()) {
      const { mine, machines, carts, lift } = state;
      const bufferedOre = mine.crane_load + mine.truck_load + lift.load +
        machines.reduce((sum, machine) => sum + machine.ore, 0) +
        carts.reduce((sum, cart) => sum + cart.load, 0);
      assert.equal(mine.extracted, mine.sold + bufferedOre, `ore conservation at tick ${mine.tick}`);
      assert.equal(44 + mine.revenue, mine.cash + mine.fuel_paid + mine.wages_paid + mine.spent,
        `cash ledger at tick ${mine.tick}`);
      const previous = snapshots[index - 1];
      if (previous?.ui.session === state.ui.session) {
        assert(mine.tick === previous.mine.tick || mine.tick === previous.mine.tick + 1,
          `missed settled tick before ${mine.tick}`);
      }
      if (mine.tick < 109) {
        assert.equal(mine.sold, 0, `early sale at tick ${mine.tick}`);
        assert.equal(mine.revenue, 0, `early gross revenue at tick ${mine.tick}`);
      }
    }
    assert(states.filter(({ tick }) => tick != null && tick < 109).every(({ receipts }) => receipts.length === 0),
      "tracker recorded an early receipt");
    assert.equal(memoryWrites(), 0, "the preview wrote to cartridge memory");
    return {
      feature: "ONO-020",
      result: "pass",
      tester: "Codex live-preview replay",
      environment: { node: process.version, engine: "Binjgb WebAssembly", browserHost: "Node VM with DOM and RAF shims" },
      fsmDefinitionSha256: boot.fsm_sha256,
      assets: Object.fromEntries(Object.entries({
        ...hashes,
        "mine/tests/preview/live-replay.mjs": digest(readFileSync(new URL(import.meta.url))),
      }).sort()),
      frames: frame(),
      snapshotCount: snapshots.length,
      frozenMenu,
      siteReveal,
      memoryWrites: memoryWrites(),
      machineGraph: { widePanel: true, compactPanel: true, truckDepartureHighlighted: true },
      milestones,
      transitions: completed.transitions,
      receipt: completed.receipts[0],
      shallowLanding: { tick: shallow.mine.tick, cartY: shallow.carts[1].y, totalSpent: shallow.mine.spent },
      restartSameSeed: { seed: restart.mine.seed, tick: restart.mine.tick, cash: restart.mine.cash, receiptCleared: true },
      restartFreshSeed: { seed: fresh.mine.seed, tick: fresh.mine.tick, cash: fresh.mine.cash },
    };
  });
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const preview = await launchPreview();
  try {
    console.log(JSON.stringify(await runLive(preview.url), null, 2));
  } finally {
    await preview.close();
  }
}
