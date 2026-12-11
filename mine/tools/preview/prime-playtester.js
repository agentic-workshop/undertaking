(() => {
  "use strict";

  const toggle = document.getElementById("prime-playtester-toggle");
  const status = document.getElementById("prime-playtester-status");
  const log = document.getElementById("prime-playtester-log");
  const details = document.getElementById("prime-playtester-details");
  const canvas = document.getElementById("mainCanvas");
  const resumeLive = document.getElementById("resume-live");
  const keys = { A: "z", B: "x", Start: "Enter", Select: "Shift", Up: "ArrowUp",
    Down: "ArrowDown", Left: "ArrowLeft", Right: "ArrowRight" };
  const mode = { active: 1, pause: 2, seed: 3, review: 4, codex: 5, title: 6, titleCodex: 7 };
  const panel = { field: 0, site: 1, build: 2, research: 3, info: 4, economy: 5,
    buildQuote: 6, researchQuote: 7, repairQuote: 8, office: 9, siteQuote: 10 };
  const panelLabels = ["the field", "Site Orders", "Build", "Research", "Info", "Economy",
    "a build quote", "a research quote", "a repair quote", "Mine Office", "a site order quote"];
  const reason = { locked: 3, route: 10, funds: 12, dark: 15, roof: 18, floor: 19 };
  const matchesPanel = (id, selection) => ({ ui }) => ui.mode === mode.active &&
    ui.interaction === id && (selection == null || ui.selection === selection);
  const hex = value => value.toString(16).padStart(4, "0").toUpperCase();
  const machineAt = (sample, x, y) => sample.machines.find(machine => machine.x === x && machine.y === y);
  const hostiles = sample => sample.enemies.filter(enemy => enemy.kind).length;

  let latest;
  let active;
  let available = false;

  class PlayMismatch extends Error {}

  function record(result, label, observation, commands = []) {
    if (!latest) return;
    const { rom_sha256: rom, frame, ui, mine } = latest;
    const row = document.createElement("li");
    row.dataset.rom = rom;
    const session = mine ? `Seed ${hex(mine.seed)} · Shift ${ui.session}` :
      ui.mode === mode.titleCodex ? "Title Codex" : "Title";
    const clock = mine ? `Frame ${frame} · Tick ${mine.tick}` : `Frame ${frame}`;
    row.textContent = `${result} · ${session} · ${rom.slice(0, 12)} · ${clock} · ${label}. ${observation}` +
      (commands.length ? ` · Pad ${commands.join(" ")}` : "");
    log.prepend(row);
    while (log.children.length > 48) log.lastElementChild.remove();
  }

  function dispatch(type, key) {
    return !window.dispatchEvent(new KeyboardEvent(type, { key, bubbles: true, cancelable: true }));
  }

  function release(run) {
    if (!run.key) return;
    const key = run.key;
    run.key = null;
    dispatch("keyup", key);
  }

  function stop(message) {
    const run = active;
    if (!run) return;
    active = null;
    release(run);
    run.waiter?.finish(new Error(message));
    toggle.textContent = "Start playtester";
    toggle.setAttribute("aria-pressed", "false");
    status.textContent = message;
  }

  function waitFor(run, predicate, timeout, label) {
    if (active !== run) return Promise.reject(new Error("Playtest stopped."));
    if (predicate(latest)) return Promise.resolve(latest);
    return new Promise((resolve, reject) => {
      const frame = latest.frame;
      const timer = setTimeout(() => {
        const Failure = latest.frame > frame ? PlayMismatch : Error;
        const { x, y, mode: currentMode, interaction, selection, last_reason: denial } = latest.ui;
        finish(new Failure(`Timed out waiting for ${label}. Observed ${panelLabels[interaction]}, ` +
          `mode ${currentMode}, selection ${selection}, reason ${denial ?? 0}, at (${x}, ${y}).`));
      }, timeout);
      function finish(error, sample) {
        clearTimeout(timer);
        run.waiter = null;
        if (error) reject(error);
        else resolve(sample);
      }
      run.waiter = { predicate, finish };
    });
  }

  function assert(condition, message) {
    if (!condition) throw new PlayMismatch(message);
  }

  async function tap(run, button, expected, label) {
    if (active !== run || document.visibilityState !== "visible") {
      throw new Error("The playtest lost its visible view.");
    }
    const before = latest.frame;
    const direction = keys[button].startsWith("Arrow");
    const minimumFrames = expected ? 1 : 3;
    run.commands.push(button);
    run.key = keys[button];
    let observed;
    try {
      if (!dispatch("keydown", run.key)) throw new Error(`The cartridge did not bind ${button}.`);
      observed = await waitFor(run, sample => sample.frame >= before + minimumFrames &&
        (!expected || expected(sample)), direction ? 215 : 1250, label);
    } finally {
      release(run);
    }
    await waitFor(run, sample => sample.frame >= observed.frame + 5 &&
      (sample.display.panelPhase === 0 || sample.display.panelPhase === 4), 1350, "a released, settled screen");
    return observed;
  }

  async function checkpoint(run, label, action) {
    status.textContent = label;
    run.commands = [];
    const observation = await action();
    record("Observed", label, observation, run.commands);
  }

  async function observe(run, predicate, maxTicks, label) {
    const endTick = latest.mine.tick + maxTicks;
    const sample = await waitFor(run, current => predicate(current) || current.mine.tick >= endTick,
      maxTicks * 290 + 5000, label);
    assert(predicate(sample), `No ${label} by tick ${sample.mine.tick}.`);
    return sample;
  }

  async function go(run, x, y) {
    assert(matchesPanel(panel.field)(latest), "The reticle is behind a menu.");
    while (latest.ui.x !== x || latest.ui.y !== y) {
      const at = latest.ui;
      const vertical = at.y !== y;
      const axis = vertical ? "y" : "x";
      const forward = at[axis] < (vertical ? y : x);
      const next = at[axis] + (forward ? 1 : -1);
      await tap(run, vertical ? (forward ? "Down" : "Up") : (forward ? "Right" : "Left"),
        ({ ui }) => ui[axis] === next, `reticle ${axis} ${next}`);
    }
  }

  async function open(run, button, id, selection) {
    const label = panelLabels[id] + (selection == null ? "" : ` with selection ${selection + 1}`);
    return tap(run, button, matchesPanel(id, selection), label);
  }

  async function choose(run, id, target) {
    while (latest.ui.selection < target) await open(run, "Down", id, latest.ui.selection + 1);
    while (latest.ui.selection > target) await open(run, "Up", id, latest.ui.selection - 1);
  }

  async function order(run, { index = 0, build = false, cost, refusal, cancel = false, repair = false }) {
    const before = latest.mine.spent;
    await open(run, "A", panel.site, 0);
    if (build) await open(run, "A", panel.build, 0);
    const list = build ? panel.build : panel.site;
    const quote = repair ? panel.repairQuote : build ? panel.buildQuote : panel.siteQuote;
    await choose(run, list, index);
    if (refusal) {
      await tap(run, "A", ({ ui }) => ui.interaction === list && ui.last_reason === refusal,
        `refusal ${refusal}`);
    } else {
      await open(run, "A", quote);
      if (cancel) await open(run, "B", list);
      else await open(run, "A", panel.field);
    }
    if ((refusal || cancel) && build) await open(run, "B", panel.site);
    if (refusal || cancel) await open(run, "B", panel.field);
    const spent = latest.mine.spent - before;
    assert(cost == null || spent === cost, `Expected $${cost} spent, observed $${spent}.`);
    return spent;
  }

  async function field(run) {
    for (let attempts = 0; attempts < 5 && !matchesPanel(panel.field)(latest); ++attempts) {
      const prior = latest.ui;
      await tap(run, "B", ({ ui }) => ui.mode !== prior.mode || ui.interaction !== prior.interaction,
        "return to the mine field");
    }
    assert(matchesPanel(panel.field)(latest), "The mine field could not be reached.");
  }

  async function restart(run, seed, cancelReview) {
    await field(run);
    const prior = await tap(run, "Start", ({ ui }) => ui.mode === mode.pause, "pause menu");
    await tap(run, "Down", null, "New Shift selected");
    await tap(run, "A", ({ ui }) => ui.mode === mode.seed, "seed editor");
    await tap(run, "Select", null, "copy the active seed");
    for (const [index, digit] of Array.from(hex(seed)).entries()) {
      const from = parseInt(hex(prior.mine.seed)[index], 16);
      const distance = (parseInt(digit, 16) - from + 16) % 16;
      for (let press = 0; press < Math.min(distance, 16 - distance); ++press) {
        await tap(run, distance <= 8 ? "Up" : "Down", null, "edit seed digit");
      }
      if (index < 3 && seed !== prior.mine.seed) await tap(run, "Right", null, "next seed digit");
    }
    await tap(run, "A", ({ ui }) => ui.mode === mode.review, "restart review");
    if (cancelReview) {
      await tap(run, "B", ({ ui }) => ui.mode === mode.seed, "cancel restart review");
      assert(latest.mine.tick === prior.mine.tick && latest.ui.session === prior.ui.session,
        "Cancelling the review changed the shift.");
      await tap(run, "A", ({ ui }) => ui.mode === mode.review, "reopened restart review");
    }
    const fresh = await tap(run, "A", ({ ui }) => ui.mode === mode.active &&
      ui.session !== prior.ui.session, "new shift");
    assert(fresh.mine.seed === seed && fresh.mine.cash === 44 && fresh.mine.spent === 0 &&
      fresh.mine.sold === 0 && fresh.mine.tick === 0,
      `New Shift returned seed ${hex(fresh.mine.seed)} at tick ${fresh.mine.tick}.`);
    assert(fresh.ui.x === 10 && fresh.ui.y === 4, "New Shift did not reset the reticle to the surface.");
    return `Seed ${hex(prior.mine.seed)} → ${hex(seed)}. Fresh accounts and surface reticle.`;
  }

  async function startAtTitle(run, seed) {
    const isTitle = ({ ui }) => ui.mode === mode.title;
    const titleOption = (option) => sample => isTitle(sample) && sample.ui.title_selection === option;
    const bookPage = page => ({ ui, codex }) => ui.mode === mode.titleCodex && codex?.page === page;
    await checkpoint(run, "Read the title Codex", async () => {
      if (!isTitle(latest)) await tap(run, "B", isTitle, "return to title");
      if (!latest.ui.title_selection) await tap(run, "Down", titleOption(1), "Read Codex selected");
      await tap(run, "A", bookPage(0), "title Codex page one");
      await tap(run, "Right", bookPage(1), "title Codex page two");
      await tap(run, "Left", bookPage(0), "title Codex page one again");
      await tap(run, "B", titleOption(1), "return to Read Codex");
      assert(latest.ui.session === 0 && latest.mine === null, "Reading from title started a shift.");
      return "The Codex returned to the title with Read Codex selected and no shift started.";
    });

    await checkpoint(run, "Start New Game from title", async () => {
      await tap(run, "Up", titleOption(0), "New Game selected");
      const fresh = await tap(run, "Start", matchesPanel(panel.field), "first shift");
      assert(fresh.ui.session === 1 && fresh.ui.x === 10 && fresh.ui.y === 4 && fresh.mine.seed === seed &&
        fresh.mine.tick === 0 && fresh.mine.cash === 44 && fresh.mine.spent === 0 && fresh.mine.sold === 0,
      "New Game did not begin at the seeded surface with fresh accounts.");
      return `New Game started seed ${hex(seed)} at tick 0 with $44.`;
    });
  }

  async function starter(run) {
    await checkpoint(run, "Inspect the surface lift", async () => {
      await open(run, "A", panel.site, 0);
      await open(run, "Up", panel.site, 1);
      await open(run, "A", panel.info);
      const held = latest;
      await waitFor(run, sample => sample.frame >= held.frame + 24, 1250, "open lift information");
      assert(latest.mine.tick === held.mine.tick, "The shift advanced while inspecting the lift.");
      await open(run, "B", panel.site, 1);
      await open(run, "B", panel.field);
      return "Lift Info held the shift clock for 24 LCD frames.";
    });

    await checkpoint(run, "Read both Economy pages", async () => {
      await open(run, "Select", panel.office, 0);
      await open(run, "A", panel.economy, 0);
      await open(run, "Right", panel.economy, 1);
      await open(run, "Left", panel.economy, 0);
      await open(run, "B", panel.office, 0);
      await open(run, "B", panel.field);
      return "Right and Left switched pages. B returned to the field.";
    });

    if (latest.has_field_guide) {
      await checkpoint(run, "Read the field guide", async () => {
        const paused = await tap(run, "Start", ({ ui }) => ui.mode === mode.pause, "pause menu");
        await tap(run, "Up", null, "Info selected");
        await tap(run, "A", ({ ui }) => ui.mode === mode.codex, "field guide");
        const page = latest.codex ? target => sample => sample.codex?.origin === "pause" &&
          sample.codex.page === target : () => null;
        await tap(run, "Right", page(1), "next guide page");
        await tap(run, "Left", page(0), "previous guide page");
        await tap(run, "B", ({ ui }) => ui.mode === mode.pause, "return to pause menu");
        assert(latest.mine.tick === paused.mine.tick && latest.mine.cash === paused.mine.cash,
          "The shift advanced during the field guide.");
        await tap(run, "A", ({ ui }) => ui.mode === mode.codex, "reopen the field guide");
        await open(run, "Start", panel.field);
        return "The field guide held the shift clock and cash. Start returned to the field.";
      });
    }

    await checkpoint(run, "Follow the first starter sale", async () => {
      const sold = await observe(run, sample => sample.mine.sold >= 6, 160, "starter sale");
      assert(sold.mine.sold === 6 && sold.mine.revenue === 30, "The first sale did not clear six units for $30.");
      return `Sold six units for $30 at tick ${sold.mine.tick}. Till $${sold.mine.cash}.`;
    });
  }

  async function shallow(run) {
    await checkpoint(run, "Quote and build the first east route", async () => {
      await go(run, 10, 8);
      await order(run, { cost: 0, cancel: true });
      await order(run, { cost: 8 });
      await go(run, 11, 8);
      await order(run, { cost: 2 });
      // The unlit site lists Lamp above Build. Try Rail in the Build palette.
      await open(run, "A", panel.site, 0);
      await choose(run, panel.site, 1);
      await open(run, "A", panel.build, 0);
      const before = latest.mine.spent;
      await tap(run, "A", ({ ui }) => ui.interaction === panel.build && ui.last_reason === reason.dark,
        "unlit Rail refusal");
      assert(latest.mine.spent === before, "The refused Rail order charged the mine.");
      await open(run, "B", panel.site, 1);
      await open(run, "B", panel.field);
      await go(run, 12, 8);
      await order(run, { cost: 2 });
      await go(run, 11, 8);
      await order(run, { cost: 3 });
      await go(run, 12, 8);
      await order(run, { build: true, cost: 0, refusal: reason.route });
      await go(run, 11, 8);
      await order(run, { build: true, cost: 4 });
      await go(run, 12, 8);
      await order(run, { build: true, cost: 12 });
      assert(machineAt(latest, 12, 8)?.connected, "The east drill was installed without transport.");
      return "Cancelled Sink and both refusals charged $0. The $31 route has a connected drill.";
    });

    await checkpoint(run, "Ship ore from the new east drill", async () => {
      const slot = latest.machines.findIndex(machine => machine.x === 12 && machine.y === 8);
      await observe(run, sample => sample.carts[0].target === slot && sample.carts[0].load === 6,
        145, "east cart loaded");
      const lift = await observe(run, sample => sample.lift.load === 6 && sample.lift.y === 8 &&
        sample.carts[0].load === 0, 110, "east cart transfers six to the lift");
      const paid = await observe(run, sample => sample.mine.sold >= lift.mine.sold + 6 +
        lift.mine.crane_load + lift.mine.truck_load, 150, "east shipment sold");
      return `Cart and lift moved six east ore. Revenue totals $${paid.mine.revenue}.`;
    });

    await checkpoint(run, "Test Armour prerequisite and buy Haulage", async () => {
      await open(run, "Select", panel.office, 0);
      await choose(run, panel.office, 1);
      await open(run, "A", panel.research, 0);
      await choose(run, panel.research, 2);
      const spent = latest.mine.spent;
      await tap(run, "A", ({ ui }) => ui.interaction === panel.research && ui.last_reason === reason.locked,
        "Armour prerequisite refusal");
      assert(latest.mine.spent === spent, "The refused Armour order charged the mine.");
      await choose(run, panel.research, 0);
      await open(run, "A", panel.researchQuote);
      await open(run, "A", panel.research);
      assert(latest.mine.tech & 4 && latest.mine.spent - spent === 18, "Haulage did not unlock for $18.");
      await open(run, "B", panel.office, 1);
      await open(run, "B", panel.field);
      return "Armour was locked. Haulage unlocked Fast Cart for $18.";
    });

    await checkpoint(run, "Watch an attack on the east drill", async () => {
      const hit = await observe(run, sample => hostiles(sample) &&
        machineAt(sample, 12, 8)?.hp < machineAt(sample, 12, 8)?.max_hp, 340, "east drill damaged");
      return `A live wave damaged the drill at (12, 8) to ${machineAt(hit, 12, 8).hp} HP.`;
    });

    await checkpoint(run, "Deploy a Turret and repair the drill", async () => {
      await go(run, 13, 8);
      await order(run, { cost: 3 });
      await order(run, { build: true, index: 2, cost: 16 });
      await observe(run, sample => machineAt(sample, 13, 8)?.timer > 0, 80, "turret fire");
      await observe(run, sample => !hostiles(sample), 100, "wave cleared");
      await go(run, 12, 8);
      const spent = await order(run, { repair: true });
      const repaired = machineAt(latest, 12, 8);
      assert(repaired.hp === repaired.max_hp, "Repair did not restore drill health.");
      return `Turret fired and the wave cleared. Repair restored ${repaired.hp} HP for $${spent}.`;
    });
  }

  async function landing(run, depth) {
    await checkpoint(run, `Commit the depth-${depth} landing`, async () => {
      for (let tip = 8; tip < depth; tip += 4) {
        const price = 8 + (tip - 8) / 4;
        await observe(run, sample => sample.mine.cash >= price + 25, 150, "funding for another Sink");
        await go(run, 10, tip);
        await order(run, { cost: price });
      }
      const side = depth === 20 ? 9 : 11;
      await go(run, side, depth);
      await order(run, { cost: 2 + Math.floor((depth - 8) / 8) });
      assert(latest.carts[1].landing === depth, `The cart did not choose depth ${depth}.`);
      if (depth === 20) {
        await go(run, 10, 20);
        if (latest.mine.cash < 35) await order(run, { cost: 0, refusal: reason.funds });
        await observe(run, sample => sample.mine.cash >= 35, 150, "funding for the lower alternate");
        await order(run, { cost: 11 });
      }
      const alternate = depth === 20 ? 24 : 20;
      await go(run, side, alternate);
      await open(run, "A", panel.site, 0);
      await open(run, "A", panel.info);
      await open(run, "B", panel.site, 0);
      await open(run, "B", panel.field);
      assert(latest.carts[1].landing === depth, "The closed alternate changed the cart landing.");
      return `The cart chose depth ${depth}. The depth-${alternate} site offered Info only.`;
    });

    await bottom(run);
  }

  async function bottom(run) {
    await checkpoint(run, "Check the bottom and the Surface shortcut", async () => {
      await go(run, 10, 63);
      await tap(run, "Down", null, "bottom bound");
      assert(latest.ui.y === 63 && latest.ui.scroll === 48 && latest.display.windowY === 128,
        "The bottom cursor, camera or fixed HUD moved beyond its limit.");
      await open(run, "Select", panel.office, 0);
      await open(run, "Up", panel.office, 2);
      await open(run, "A", panel.field);
      assert(latest.ui.y === 4 && latest.ui.scroll === 0, "Surface did not restore the surface viewport.");
      return "Depth 63 and camera offset 48 clamped. Surface returned to offset 0.";
    });
  }

  async function arbitraryFreight(run) {
    await checkpoint(run, "Build the row-9 recovery route", async () => {
      await observe(run, sample => sample.mine.cash >= 64 && !sample.mine.debt, 140, "recovery funding");
      await go(run, 10, 8);
      await order(run, { cost: 8 });
      await go(run, 11, 9);
      await order(run, { cost: 2 });
      await go(run, 12, 9);
      await order(run, { cost: 2 });
      await go(run, 11, 9);
      await order(run, { cost: 3 });
      await order(run, { build: true, cost: 4 });
      await go(run, 12, 9);
      await order(run, { build: true, cost: 12 });
      assert(machineAt(latest, 12, 9)?.connected, "Row 9 has no connected drill.");
      await order(run, { index: 1, cost: 4 });
      assert(machineAt(latest, 12, 9)?.connected, "Laying rail at the drill displaced its equipment.");
      return "Paid Sink, two Tunnel cuts, Lamp, Rail and Drill. A second Rail shared the drill pad.";
    });

    await checkpoint(run, "Follow the row-9 drill to its sale", async () => {
      const slot = latest.machines.findIndex(machine => machine.x === 12 && machine.y === 9);
      const loaded = await observe(run, sample => sample.carts.some(cart => cart.y === 9 &&
        cart.target === slot && cart.load === 6), 145, "row-9 cart pickup");
      const lift = await observe(run, sample => sample.lift.y === 9 && sample.lift.load === 6 &&
        sample.carts.every(cart => cart.y !== 9), 120, "row-9 lift takeover");
      const paid = await observe(run, sample => sample.mine.sold >= lift.mine.sold + 6 +
        lift.mine.crane_load + lift.mine.truck_load, 150, "row-9 shipment sold");
      return `Cart took six ore at tick ${loaded.mine.tick}. Lift freed its cart slot at tick ${lift.mine.tick}. ` +
        `Truck sold that shipment by tick ${paid.mine.tick}.`;
    });

    await checkpoint(run, "Test the roof buffer below the row-9 tunnel", async () => {
      await go(run, 11, 10);
      await order(run, { cost: 0, refusal: reason.roof });
      return "An overlapping lower cut failed the roof guard and charged $0.";
    });
  }

  async function tunnelLimits(run) {
    await checkpoint(run, "Excavate lower first and check the other side", async () => {
      await go(run, 10, 8);
      await order(run, { cost: 8 });
      await go(run, 11, 10);
      await order(run, { cost: 2 });
      await go(run, 11, 8);
      await order(run, { cost: 0, refusal: reason.floor });
      await go(run, 9, 11);
      await order(run, { cost: 2 });
      return "East depth 10 opened first, east depth 8 failed the floor guard, and west depth 11 opened independently.";
    });
    await bottom(run);
  }

  async function logistics(run) {
    async function crossing(expected) {
      const slot = latest.machines.findIndex(machine => machine.x === 7 && machine.y === 8);
      const approaching = (sample, x) => sample.carts.some(cart => cart.y === 8 && cart.phase === 1 &&
        cart.target === slot && cart.x === x && cart.timer === expected);
      const start = await observe(run, sample => approaching(sample, 10), 170, "starter cart departure");
      const middle = await observe(run, sample => approaching(sample, 9), 12, "starter cart crosses rail");
      assert(middle.mine.tick - start.mine.tick === expected, `Expected ${expected} ticks for the starter cart to cross.`);
      return middle.mine.tick;
    }

    await checkpoint(run, "Buy and measure the Fast Cart installation", async () => {
      const sold = latest.mine.sold;
      const initialCash = latest.mine.cash;
      const initialSpend = latest.mine.spent;
      await open(run, "Select", panel.office, 0);
      await choose(run, panel.office, 1);
      await open(run, "A", panel.research, 0);
      await open(run, "A", panel.researchQuote);
      await open(run, "A", panel.research);
      assert(latest.mine.spent - initialSpend === 18 && (latest.mine.tech & 4) !== 0,
        "Haulage did not unlock for $18.");
      await open(run, "B", panel.office, 1);
      await open(run, "B", panel.field);
      const passive = await crossing(3);
      await go(run, 9, 8);
      await order(run, { cost: 10 });
      assert(latest.mine.sold === sold && latest.mine.cash >= 24,
        "The first receipt did not fund both upgrades above the reserve.");
      const installed = await crossing(2);
      return `The $${initialCash} till funded $18 Haulage and $10 Fast Cart. ` +
        `Cart crossed in three ticks after research at tick ${passive}, and in two after installation at tick ${installed}.`;
    });
    await bottom(run);
  }

  async function play(run) {
    let seed = 0x51a7;
    if (latest.opening) await startAtTitle(run, seed);
    if (latest.mine.seed !== seed || !matchesPanel(panel.field)(latest) || latest.mine.tick > 12 || latest.mine.spent ||
        latest.ui.x !== 10 || latest.ui.y !== 4) {
      await checkpoint(run, "Start the baseline seed", () => restart(run, seed, false));
    }
    const routes = latest.schema_version >= 3 ? [arbitraryFreight, tunnelLimits, logistics] :
      [shallow, replay => landing(replay, 20), replay => landing(replay, 24)];
    let route = 0;
    let consecutiveMismatches = 0;
    while (active === run) {
      try {
        await starter(run);
        await routes[route](run);
        consecutiveMismatches = 0;
      } catch (error) {
        if (active !== run || !(error instanceof PlayMismatch)) throw error;
        record("Mismatch", status.textContent, error.message, run.commands);
        if (++consecutiveMismatches === routes.length) throw new Error("Each playtest route diverged. Check the log.");
      }
      if (route !== 0) seed = route === 1 ? (seed & 0xfff0) | ((seed + 1) & 15) : (seed & 0xfff0) | ((seed - 1) & 15);
      await checkpoint(run, route === 0 ? "Replay the same seed" : "Play an edited seed",
        () => restart(run, seed, true));
      route = (route + 1) % 3;
    }
  }

  toggle.addEventListener("click", () => {
    if (active) {
      stop("Playtester stopped. You have control.");
      canvas.focus({ preventScroll: true });
      return;
    }
    if (!available || document.visibilityState !== "visible") return;
    if (resumeLive && !resumeLive.hidden || latest.opening && new URL(window.location.href).searchParams.get("step") === "1") {
      status.textContent = "Resume live play before starting the playtester.";
      return;
    }
    if (!navigator.locks) {
      status.textContent = "This view cannot reserve playtester control.";
      return;
    }
    const run = { rom: latest.rom_sha256, id: latest.run_id, key: null, waiter: null, commands: [] };
    active = run;
    details.hidden = false;
    toggle.textContent = "Take control";
    toggle.setAttribute("aria-pressed", "true");
    status.textContent = "Starting playtester.";
    canvas.focus({ preventScroll: true });
    navigator.locks.request("ono-sendai-prime-playtester", { ifAvailable: true }, async lock => {
      if (active !== run) return;
      if (!lock) {
        stop("The playtester is active in another view.");
        return;
      }
      await play(run);
    }).catch(error => {
      if (active !== run) return;
      record("Stopped", status.textContent, error.message, run.commands);
      stop(error.message);
    });
  });

  window.addEventListener("mine:snapshot", event => {
    const sample = event.detail;
    const run = active;
    if (run && (sample.rom_sha256 !== run.rom || sample.run_id !== run.id)) {
      stop("The loaded cartridge changed. Start playtester to use this build.");
    }
    latest = sample;
    if (!available) {
      available = true;
      toggle.disabled = false;
    }
    if (active?.waiter?.predicate(sample)) active.waiter.finish(null, sample);
  });

  for (const eventType of ["mine:telemetry-error", "mine:telemetry-hold"]) {
    window.addEventListener(eventType, () => {
      stop("Playtest paused because cartridge telemetry was interrupted.");
      available = false;
      toggle.disabled = true;
    });
  }

  window.addEventListener("keydown", event => {
    if (!event.isTrusted || !active) return;
    stop("Keyboard takeover. You have control.");
  }, true);
  window.addEventListener("pointerdown", event => {
    if (event.isTrusted && event.target.closest?.("#game, #controller, .handoff-buttons")) {
      stop("Pointer takeover. You have control.");
    }
  }, true);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "visible") stop("Preview hidden. Start playtester when you return.");
  });
  window.addEventListener("pagehide", () => stop("Preview closed."));
})();
