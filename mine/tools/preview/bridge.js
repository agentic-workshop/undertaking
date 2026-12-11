/* Observe the GB Studio preview's own Binjgb instance. Load before js/script.js. */
(() => {
  "use strict";

  // GBDK field order and widths from the native replay reader.
  const words = "cash extracted sold revenue fuel_paid wages_paid spent tick seed".split(" ");
  const bytes = ("debt power demand powered fuel tech wave machine_count steam_service " +
    "freight_service labour_service crew truck_load truck_tier truck_timer truck_away crane_load crane_tier").split(" ");
  const machineFields = "x y kind hp max_hp timer ore powered tier phase connected".split(" ");
  const cartFields = "x y load tier phase timer target".split(" ");
  const liftFields = "y target load tier phase timer hp max_hp".split(" ");
  const enemyFields = "x y kind hp timer phase target".split(" ");
  const uiFields = "x y scroll selection mode interaction viewport last_reason session".split(" ");
  const activeMode = 1;
  const lastLegacyMode = 4;
  const codexMode = 5;
  const titleMode = 6;
  const titleCodexMode = 7;
  const machineSlots = 24;
  const cartSlots = 4;
  const legacyCartRows = [[8], [20, 24], [36, 40], [52, 56]];
  const unassignedY = 64;
  const enemySlots = 3;
  const simSize = words.length * 2 + bytes.length + machineSlots * machineFields.length +
    cartSlots * cartFields.length + liftFields.length + enemySlots * enemyFields.length;
  const salvageAndBasisSize = 2 + machineSlots;
  const telemetryVersion = 1;
  const telemetryBytes = 17;
  const oamSlots = 40;
  const hardwareTilePixels = 8;
  const fieldWidth = 160;
  const fieldHeight = 128;
  const mineWidth = 20;
  const mineHeight = 64;
  const awaitingLimit = 180;
  const staleAfterMs = 1500;
  const newFrame = 1;
  const audioBufferFull = 2;
  const untilTicks = 4;
  const clocksPerFrame = 70224;
  const framesPerSeek = 8;
  const wramStart = 0xc000;
  const wramEnd = 0xe000;

  let current;
  let nextRunId = 0;
  let lastStatus;
  let handoffClock;
  let listenersReady = document.readyState === "complete";
  let draining = false;
  const events = [];

  function flush() {
    if (!listenersReady || draining || !events.length) return;
    draining = true;
    queueMicrotask(() => {
      draining = false;
      for (const [type, detail] of events.splice(0)) {
        window.dispatchEvent(new CustomEvent(`mine:${type}`, { detail }));
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    listenersReady = true;
    flush();
  }, { once: true });

  function publish(type, detail) {
    events.push([type, detail]);
    flush();
  }

  function status(type, detail) {
    if (detail === lastStatus) return;
    lastStatus = detail;
    publish(type, detail);
  }

  function check(condition, message) {
    if (!condition) throw new Error(message);
  }

  function resumeLive() {
    const clock = handoffClock;
    if (!clock) return;
    handoffClock = null;
    if (clock.animation != null) cancelAnimationFrame(clock.animation);
    const { player } = clock;
    if (emulator !== player || player.isRewinding) return;
    player.windowBlur();
    player.resume();
  }

  async function seekFrames(clock) {
    clock.animation = null;
    const { player, run } = clock;
    if (handoffClock !== clock) return;
    if (emulator !== player || current !== run || player.isRewinding || !player.isPaused) {
      fail(run, new Error("The cartridge clock changed while advancing to a handoff."));
      return;
    }
    try {
      for (let index = 0; index < framesPerSeek && handoffClock === clock && clock.seeking; index++) {
        player.runUntil(player.ticks + clocksPerFrame);
        // Let the settled snapshot reach the tracker before another LCD frame runs.
        await Promise.resolve();
      }
      if (emulator === player) player.video.renderTexture();
      if (handoffClock === clock && clock.seeking) {
        clock.animation = requestAnimationFrame(() => seekFrames(clock));
      }
    } catch (error) {
      fail(run, error);
    }
  }

  window.MineHandoffClock = {
    seek() {
      const run = current;
      const player = emulator;
      if (!run?.verified || run.failed || player?.e !== run.handle || player.isRewinding ||
          (player.isPaused && !handoffClock)) return false;
      if (!handoffClock) {
        // Emulator.pause() enters rewind. Keep its current CPU and joypad callback.
        player.cancelAnimationFrame();
        handoffClock = { player, run, animation: null, seeking: false };
      }
      player.audio.pause();
      player.windowBlur();
      const clock = handoffClock;
      clock.seeking = true;
      if (clock.animation == null) clock.animation = requestAnimationFrame(() => seekFrames(clock));
      return true;
    },
    hold(snapshot) {
      const clock = handoffClock;
      if (!clock || clock.run !== current || current.previous !== snapshot ||
          clock.player.ticks !== snapshot.ticks) return false;
      clock.seeking = false;
      return true;
    },
    resume: resumeLive,
  };

  async function metadata() {
    const response = await fetch("/telemetry.json", {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    check(response.status !== 409, "The ROM, symbols and state model need a matching native replay record.");
    check(response.ok, `Build metadata is unavailable (HTTP ${response.status}).`);
    const data = await response.json();
    const isDigest = value => typeof value === "string" && /^[\da-f]{64}$/.test(value);
    const dynamicCarts = data?.schema_version >= 3;
    const hasTitle = data?.schema_version >= 4;
    const hasZoom = data?.schema_version === 5;
    const replayDigestOk = isDigest(data?.replay_sha256);
    check([1, 2, 3, 4, 5].includes(data?.schema_version) && isDigest(data.rom_sha256) && isDigest(data.noi_sha256) &&
      isDigest(data.fsm_sha256) && (data.replay_sha256 === undefined || replayDigestOk) &&
      (!dynamicCarts || (replayDigestOk && isDigest(data.model_sha256))) &&
      (data.has_field_guide === undefined || typeof data.has_field_guide === "boolean") &&
      Number.isInteger(data.rom_bytes) && data.rom_bytes >= 0x8000,
    "The preview returned an unsupported build identity.");

    const { _mine_sim: sim, _ui: ui, _mine_window_y: windowTarget, _mine_panel_phase: panelPhase,
      _codex_page: codexPage, _mine_frame_settled: frameSettled, _mine_ambient_busy: ambientBusy,
      _mine_view_scroll: viewScroll, _world_chosen_levels: levels, _mine_zoom_telemetry: zoomTelemetry,
      _mine_zoom_oam_roles: zoomOamRoles,
      _vsync: waitStart, ".remove_VBL": waitEnd, s__DATA: dataStart, l__DATA: dataSize } = data.symbols ?? {};
    const floating = data.schema_version >= 2;
    const simBytes = simSize + (dynamicCarts ? salvageAndBasisSize : 0);
    const regions = [[sim, simBytes], [ui, uiFields.length + Number(hasTitle)], [windowTarget, 1]];
    if (hasTitle) regions.push([codexPage, 1]);
    if (frameSettled !== undefined) regions.push([frameSettled, 1]);
    if (ambientBusy !== undefined) regions.push([ambientBusy, 1]);
    if (hasZoom) {
      check(frameSettled !== undefined, "Zoom telemetry needs the settled frame signal.");
      check(Number.isInteger(zoomOamRoles) && zoomOamRoles >= 0xd000 && zoomOamRoles + oamSlots <= wramEnd,
        "The linked zoom object roles are outside banked work RAM.");
      regions.push([zoomTelemetry, telemetryBytes]);
    }
    if (!dynamicCarts) regions.push([levels, cartSlots]);
    let panels = [null];
    if (floating) {
      regions.push([panelPhase, 1], [viewScroll, 1]);
      const bounds = data.panel_bounds;
      check(Array.isArray(bounds) && bounds.length === 5 && bounds.every((rect, phase) =>
        Array.isArray(rect) && rect.length === 4 && rect.every(value => Number.isInteger(value) && value >= 0) &&
        (phase === 0 ? rect.every(value => value === 0) :
          rect[2] > 0 && rect[3] > 0 && rect[0] + rect[2] <= 20 && rect[1] + rect[3] <= 16)),
      "The native panel bounds are outside the mine field.");
      panels = [null, ...bounds.slice(1).map(([x, y, width, height]) => ({
        left: x * 8, top: y * 8, right: (x + width) * 8, bottom: (y + height) * 8,
      }))];
    }
    regions.sort(([left], [right]) => left - right);
    check([waitStart, waitEnd, dataStart, dataSize].every(Number.isInteger) &&
      waitStart >= 0x100 && waitStart < waitEnd && waitEnd <= 0x4000 &&
      dataStart >= wramStart && dataSize > 0 && dataStart + dataSize <= 0xd000 &&
      sim + simBytes <= ui &&
      regions.every(([base, size], index) =>
        Number.isInteger(base) && base >= dataStart &&
        base + size <= (regions[index + 1]?.[0] ?? dataStart + dataSize)),
    "The linked symbols do not fit the native replay layout.");
    return { ...data, sim, ui, windowTarget, panelPhase, panels, viewScroll, levels, waitStart, waitEnd,
      codexPage, frameSettled, ambientBusy, dynamicCarts, floating, hasTitle, hasZoom, zoomTelemetry, zoomOamRoles };
  }

  function settled(read, module, handle, build) {
    if (build.frameSettled !== undefined) return read(build.frameSettled) === 1;
    // The LCD may cross a frame boundary during ambient art. The native
    // renderer marks this interval after the UI and simulation have settled.
    if (build.ambientBusy !== undefined && read(build.ambientBusy) === 1) return true;
    let pc = module._emulator_get_PC(handle);
    // Binjgb can report the new frame after interrupt entry. The stacked
    // return address identifies the exact code that VBlank interrupted.
    if (pc === 0x40 && read(0xff44) === 144 && (read(0xff41) & 3) === 1) {
      const sp = module._emulator_get_SP(handle);
      if (sp < wramStart || sp + 1 >= wramEnd) return false;
      pc = read(sp) | (read(sp + 1) << 8);
    }
    return pc >= build.waitStart && pc < build.waitEnd;
  }

  function validCartRows(carts, dynamicCarts) {
    if (!dynamicCarts) {
      return carts[0].landing === 8 && carts.every(cart => legacyCartRows[cart.slot].includes(cart.y) &&
        (cart.landing ? cart.landing === cart.y : !cart.phase && !cart.load));
    }
    const assignedRows = carts.filter(cart => cart.phase).map(cart => cart.y);
    return new Set(assignedRows).size === assignedRows.length && carts.every(cart =>
      cart.phase ? cart.y < unassignedY : cart.y === unassignedY && !cart.load);
  }

  function decode(read, build) {
    let address = build.ui;
    const record = fields => {
      const values = {};
      for (const field of fields) values[field] = read(address++);
      return values;
    };
    const ui = record(uiFields);
    if (ui.mode === 0) return null;
    const lastMode = build.hasTitle ? titleCodexMode : build.has_field_guide ? codexMode : lastLegacyMode;
    const opening = build.hasTitle && (ui.mode === titleMode || ui.mode === titleCodexMode);
    const book = build.hasTitle && (ui.mode === codexMode || ui.mode === titleCodexMode);
    if (build.hasTitle) ui.title_selection = read(address);
    const codex = book ? { origin: opening ? "title" : "pause", page: read(build.codexPage) } : null;
    check(ui.mode <= lastMode && (!build.hasTitle || ui.title_selection <= 1) && (!codex || codex.page < 9),
      "Readback is outside the native title and Codex layout.");
    if (opening) {
      check(ui.session === 0, "The cartridge reported a shift while on the title screen.");
      const display = decodeDisplay(read, build, true, ui, 0);
      return display && { ui, opening, ...(codex && { codex }), mine: null, paused: true, display };
    }
    address = build.sim;
    const ledger = {};
    for (const field of words) ledger[field] = read(address++) | (read(address++) << 8);
    const mine = Object.assign(ledger, record(bytes));
    const machines = Array.from({ length: machineSlots }, () => record(machineFields))
      .slice(0, mine.machine_count);
    const carts = Array.from({ length: cartSlots }, (_, slot) => {
      const cart = record(cartFields);
      const landing = build.dynamicCarts ? (cart.y < unassignedY ? cart.y : 0) : read(build.levels + slot);
      return { ...cart, slot, landing };
    });
    const lift = record(liftFields);
    const enemies = Array.from({ length: enemySlots }, () => record(enemyFields));
    mine.salvage = 0;
    if (build.dynamicCarts) {
      mine.salvage = read(address++) | (read(address++) << 8);
      for (const machine of machines) machine.basis = read(address++);
    }
    check(ui.interaction <= 10 && ui.x < 20 && ui.y < 64 && ui.scroll < 64 &&
      mine.machine_count <= machineSlots && mine.truck_away <= 1 &&
      mine.truck_load <= 8 && mine.truck_tier <= 3 && mine.crane_load <= 8 && mine.crane_tier <= 3 &&
      machines.every(machine => machine.kind >= 1 && machine.kind <= 9 && machine.x < 20 && machine.y < 64) &&
      validCartRows(carts, build.dynamicCarts) && carts.every(cart => cart.x < 20 && cart.phase <= 4 &&
        cart.load <= 6 && cart.tier <= 3 && (cart.phase === 0 || cart.target < machines.length)) &&
      lift.phase <= 4 && lift.y < 64 && lift.target < 64 && lift.load <= 6 && lift.tier <= 3,
    "Readback is outside the native replay layout.");
    const stored = mine.truck_load + mine.crane_load + lift.load +
      carts.reduce((total, cart) => total + cart.load, 0) +
      machines.reduce((total, machine) => total + machine.ore, 0);
    check(((mine.extracted - mine.sold - stored) & 0xffff) === 0 &&
      ((44 + mine.revenue + mine.salvage - mine.cash - mine.spent - mine.fuel_paid - mine.wages_paid) & 0xffff) === 0,
    "The ore or cash ledger does not balance in the settled readback.");
    const display = decodeDisplay(read, build, book, ui, mine.tick);
    return display && { ui, mine, machines, carts, lift, enemies, ...(codex && { codex }), display,
      paused: ui.mode !== activeMode || ui.interaction !== 0 };
  }

  function decodeZoom(read, address, display, fullscreen, ui, tick) {
    const bytes = Array.from({ length: telemetryBytes }, (_, offset) => read(address + offset));
    const [version, scale, xLo, xHi, yLo, yHi, scrollX, scrollY, reticleX, reticleY,
      windowY, panelPhase, tickLo, tickHi, generation, fallback, phase] = bytes;
    check(version === telemetryVersion && (fullscreen ? scale === 0 && phase <= 4 :
      (scale === 1 || scale === 3) && phase <= 1), "The settled native zoom telemetry layout is unsupported.");
    const cameraX = xLo | xHi << 8;
    const cameraY = yLo | yHi << 8;
    const simulationTick = tickLo | tickHi << 8;
    const cellPixels = hardwareTilePixels * scale;
    const field = fullscreen ? null : { left: 0, top: 0, right: fieldWidth, bottom: fieldHeight };
    check(fullscreen || (phase === Number(scale === 3) && cameraX % hardwareTilePixels === 0 &&
      cameraY % hardwareTilePixels === 0 && cameraX <= mineWidth * cellPixels - fieldWidth &&
      cameraY <= mineHeight * cellPixels - fieldHeight), "The native zoom camera is outside the mine.");
    // VBlank can begin before the game's register latch. Publish only a
    // complete observation whose recorded presentation matches the hardware.
    if (scrollX !== display.scrollX || scrollY !== display.scrollY || windowY !== display.expectedWindowY ||
        windowY !== display.windowY ||
        panelPhase !== display.panelPhase || tick !== simulationTick ||
        (!fullscreen && (reticleX !== ui.x || reticleY !== ui.y || windowY !== fieldHeight ||
          scrollX !== (cameraX & 0xff) || scrollY !== (cameraY & 0xff)))) return null;
    return { scale, cellPixels, cameraX, cameraY, field, reticleX, reticleY, simulationTick, generation, fallback, phase,
      hudVisible: !fullscreen && (display.lcdControl & 0xa0) === 0xa0, panelVisible: Boolean(panelPhase) };
  }

  function decodeDisplay(read, build, fullscreen, ui, tick) {
    // The full-screen title and book reuse the cartridge Window. The mine
    // renderer's panel and scroll targets are dormant until the field returns.
    const expectedWindowY = fullscreen ? 0 : read(build.windowTarget);
    const { floating } = build;
    const phase = floating && !fullscreen ? read(build.panelPhase) : 0;
    const viewScroll = floating && !fullscreen ? read(build.viewScroll) : null;
    check(fullscreen || (floating ? expectedWindowY === 128 && phase < build.panels.length &&
      (build.hasZoom || viewScroll <= 48) :
      expectedWindowY <= 128 && expectedWindowY % 8 === 0),
      "The requested viewport is outside the native replay layout.");
    const display = { scrollY: read(0xff42), windowY: read(0xff4a), expectedWindowY, windowX: read(0xff4b),
      lcdControl: read(0xff40), viewScroll, panelPhase: phase, panel: build.panels[phase], sprites: [] };
    if (build.hasZoom) {
      display.scrollX = read(0xff43);
      display.zoom = decodeZoom(read, build.zoomTelemetry, display, fullscreen, ui, tick);
      if (!display.zoom) return null;
    }
    const detail = display.zoom?.scale === 3;
    if (detail && (read(0xff70) & 7) > 1) return null;
    for (let slot = 0; !fullscreen && slot < oamSlots; slot++) {
      const address = 0xfe00 + slot * 4;
      const y = read(address);
      const x = read(address + 1);
      if (x > 0 && x < 168 && y > 0 && y < 160) {
        const sprite = { x: x - 8, y: y - 16, tile: read(address + 2) };
        if (detail) {
          sprite.slot = slot;
          sprite.role = read(build.zoomOamRoles + slot);
        }
        display.sprites.push(sprite);
      }
    }
    return display;
  }

  function fail(run, error) {
    run.failed = true;
    run.awaiting.length = 0;
    if (run === current) {
      resumeLive();
      status("telemetry-error", error.message);
    }
  }

  function present(snapshot) {
    lastStatus = null;
    publish("snapshot", snapshot);
  }

  function watchFrame(run, module, build, frameEvent) {
    const { handle } = run;
    const ticks = module._emulator_get_ticks_f64(handle);
    if (ticks < run.lastClock) {
      run.previous = null;
      run.awaiting.length = 0;
      status("telemetry-error", "The emulator clock moved backwards. Freight observation restarted.");
    }
    run.lastClock = ticks;
    if (!frameEvent) return;
    run.frame += 1;
    if (emulator?.isRewinding || (emulator?.isPaused && handoffClock?.run !== run)) return;
    const read = address => module._emulator_read_mem(handle, address);
    if (!settled(read, module, handle, build)) return;
    const state = decode(read, build);
    if (!state) return;

    const prior = run.previous;
    if (state.mine && prior?.mine && state.ui.session === prior.ui.session) {
      check(state.mine.seed === prior.mine.seed, "The mine seed changed within the same session.");
      if (((state.mine.tick - prior.mine.tick) & 0xffff) > 1) {
        status("telemetry-error", "A simulation tick was missed. Freight observation restarted.");
        run.awaiting.length = 0;
      }
    }
    const snapshot = { ...state, run_id: run.id, frame: run.frame, ticks, schema_version: build.schema_version,
      has_field_guide: Boolean(build.has_field_guide),
      rom_sha256: build.rom_sha256, noi_sha256: build.noi_sha256, fsm_sha256: build.fsm_sha256,
      replay_sha256: build.replay_sha256, model_sha256: build.model_sha256 };
    run.previous = snapshot;
    run.lastSampleAt = performance.now();
    if (run.verified) {
      present(snapshot);
    } else {
      check(run.awaiting.length < awaitingLimit, "The ROM could not be verified before freight sampling began.");
      run.awaiting.push(snapshot);
    }
    return run.verified;
  }

  function instrument(module, build) {
    const required = ["_emulator_new_simple", "_emulator_run_until_f64", "_emulator_get_PC",
      "_emulator_get_SP", "_emulator_get_ticks_f64", "_emulator_read_mem"];
    check(required.every(name => typeof module[name] === "function") && module.HEAP8,
      "This Binjgb runtime does not support read-only freight telemetry.");
    const create = module._emulator_new_simple;
    const runUntil = module._emulator_run_until_f64;

    module._emulator_new_simple = function (data, size, ...args) {
      const handle = create.call(this, data, size, ...args);
      if (current) {
        resumeLive();
        status("telemetry-error", "The emulator was replaced. Freight observation restarted.");
      }
      const run = { handle, id: ++nextRunId, frame: 0, lastClock: -1,
        lastSampleAt: performance.now(), awaiting: [] };
      current = run;
      (async () => {
        check(handle && size === build.rom_bytes, "The running ROM size differs from its build identity.");
        // Slice copies the exact ROM bytes at the pointer given to Binjgb.
        const rom = module.HEAP8.slice(data, data + size);
        check(rom.byteLength === size, "The running ROM could not be read back from Binjgb.");
        const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", rom));
        const hex = Array.from(hash, byte => byte.toString(16).padStart(2, "0")).join("");
        check(hex === build.rom_sha256, "The running ROM SHA-256 differs from its linked symbol record.");
        if (run !== current || run.failed) return;
        run.verified = true;
        for (const snapshot of run.awaiting.splice(0)) present(snapshot);
      })().catch(error => fail(run, error));
      return handle;
    };

    module._emulator_run_until_f64 = function (handle, ...args) {
      let result = runUntil.call(this, handle, ...args);
      const run = current;
      if (run?.handle === handle && !run.failed) {
        try {
          const settledFrame = watchFrame(run, module, build, result & newFrame);
          if (handoffClock?.run === run) {
            result &= ~audioBufferFull;
            // The web runtime's runUntil loop returns on this flag after uploading the frame.
            if (settledFrame) result |= untilTicks;
          }
        } catch (error) {
          fail(run, error);
        }
      }
      return result;
    };

    setInterval(() => {
      const run = current;
      if (!run || run.failed || !run.verified) return;
      if (!emulator || emulator.e !== run.handle) {
        fail(run, new Error("The live emulator stopped. Freight observation ended."));
      } else if (handoffClock?.run === run && !handoffClock.seeking) {
        return;
      } else if (emulator.isRewinding || (emulator.isPaused && handoffClock?.run !== run)) {
        status("telemetry-hold", "The emulator is paused. Freight telemetry is frozen.");
      } else if (performance.now() - run.lastSampleAt > staleAfterMs) {
        status("telemetry-hold", "Waiting for a settled cartridge frame.");
      }
    }, 200);
  }

  const createModule = Binjgb;
  Binjgb = async (...args) => {
    const buildReady = metadata().catch(error => {
      status("telemetry-error", error.message);
      return null;
    });
    const moduleReady = createModule(...args).catch(error => {
      status("telemetry-error", "The Binjgb runtime could not start.");
      throw error;
    });
    const [module, build] = await Promise.all([moduleReady, buildReady]);
    if (build) {
      try {
        instrument(module, build);
      } catch (error) {
        status("telemetry-error", error.message);
      }
    }
    return module;
  };
})();
