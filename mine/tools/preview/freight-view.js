"use strict";

(() => {
  const byId = (id) => document.getElementById(id);
  const heading = byId("game-title");
  const signal = byId("signal");
  const signalLabel = byId("signal-label");
  const tickLabel = byId("tick-label");
  const feedback = byId("freight-feedback");
  const followButton = byId("follow-next");
  const stepButton = byId("step-mode");
  const nextButton = byId("next-handoff");
  const resumeButton = byId("resume-live");
  const handoffFeedback = byId("handoff-feedback");
  const loadFacts = byId("load-facts");
  const route = byId("custody-route");
  const history = byId("freight-history");
  const receipt = byId("receipt-record");
  const saleList = byId("receipt-sales");
  const ledger = route.closest("section");

  // The native drill and cash signs are from assets/hud.txt.
  // Freight vehicle silhouettes are from assets/sprites.txt.
  const stages = {
    drill: ["Drill", "00000000 00010000 00221000 01222200 01221222 01122210 00121000 02222200"],
    cart: ["Gallery cart", "00000000 00030000 02323220 33333333 02323220 02222220 02200220 01300130"],
    lift: ["Shaft lift", "00020000 00222000 03333330 02323230 02323230 02333230 03333330 01111110"],
    crane: ["Surface crane", "00030000 00030000 00021200 00102000 02000200 03333330 02323230 03333330"],
    truck: ["Truck", "00000000 00003220 00003131 22203122 32323333 33333332 02200220 01300130"],
    sale: ["Sale", "00022000 00233200 02320200 00232000 00023200 02023220 00233200 00022000"],
  };

  const stageLabels = {
    pending: "Waiting",
    active: "Holding",
    complete: "Passed",
    split: "Split",
    unknown: "Uncertain",
  };

  const icons = ["", "#e0b97f", "#f5d5a0", "#fff0d2"];

  function makeNode(tag, className, label) {
    const element = document.createElement(tag);
    element.className = className;
    if (label) element.textContent = label;
    return element;
  }

  function makeSymbol(pixels) {
    const icon = makeNode("canvas", "");
    icon.width = 8;
    icon.height = 8;
    const context = icon.getContext("2d");
    if (context) {
      pixels.split(" ").forEach((row, y) => {
        [...row].forEach((color, x) => {
          if (color === "0") return;
          context.fillStyle = icons[Number(color)];
          context.fillRect(x, y, 1, 1);
        });
      });
    }
    const symbol = makeNode("span", "custody-symbol");
    symbol.setAttribute("aria-hidden", "true");
    symbol.append(icon);
    return symbol;
  }

  const rows = new Map();
  Object.entries(stages).forEach(([id, [label, pixels]], index) => {
    const row = makeNode("li", "custody-step");
    const name = makeNode("span", "custody-name", label);
    const amount = makeNode("span", "custody-amount");
    const edge = index ? makeNode("span", "custody-edge") : null;
    row.dataset.stage = id;
    row.dataset.state = "pending";
    if (edge) {
      edge.dataset.edgeTo = id;
      edge.dataset.state = "quiet";
      edge.setAttribute("aria-hidden", "true");
      row.append(edge);
    }
    row.append(makeSymbol(pixels), name, amount);
    route.append(row);
    rows.set(id, {row, amount, edge});
  });

  function setText(element, text) {
    if (element.textContent !== text) element.textContent = text;
  }

  function range(min, max, prefix = "") {
    const lower = `${prefix}${min}`;
    return max > min ? `${lower}–${prefix}${max}` : lower;
  }

  function setSignal(state, label, tick) {
    if (signal.dataset.state !== state) signal.dataset.state = state;
    setText(signalLabel, label);
    tickLabel.hidden = tick == null;
    if (tick != null) setText(tickLabel, `Tick ${tick}`);
  }

  function renderRoute(view) {
    const latest = view.transitions[view.transitions.length - 1];
    const traversed = new Set(view.transitions.filter((edge) => edge.from).map((edge) => edge.to));
    for (const entry of view.stages) {
      const {row, amount, edge} = rows.get(entry.id);
      if (row.dataset.state !== entry.state) row.dataset.state = entry.state;
      const quantity = entry.quantity || entry.quantityMax
        ? `${range(entry.quantity, entry.quantityMax)} ore`
        : "";
      const sold = entry.id === "sale" && (entry.state === "complete" || entry.state === "split");
      const phase = sold ? "Sold" : stageLabels[entry.state];
      const label = entry.state === "pending" ? "" : [phase, quantity].filter(Boolean).join(" · ");
      setText(amount, label);
      const hint = [stages[entry.id][0], phase, entry.detail].filter(Boolean).join(". ");
      if (row.title !== hint) row.title = hint;
      if (edge) {
        const current = latest?.from && latest.to === entry.id;
        const edgeState = current ? "current" : traversed.has(entry.id) ? "observed" : "quiet";
        if (edge.dataset.state !== edgeState) edge.dataset.state = edgeState;
      }
    }
  }

  const listKeys = new WeakMap();

  function replaceList(list, lines) {
    const key = JSON.stringify(lines);
    if (listKeys.get(list) === key) return;
    listKeys.set(list, key);
    list.replaceChildren(...lines.map((line) => makeNode("li", "", line)));
  }

  function renderHistory(transitions) {
    const total = transitions.length;
    setText(byId("history-label"), total ? `Transition history (${total})` : "Transition history");
    byId("history-empty").hidden = total > 0;
    replaceList(history, transitions.map((edge) => {
      const origin = edge.from ? `${stages[edge.from][0]} → ` : "";
      const destination = stages[edge.to][0];
      const quantity = range(edge.quantity, edge.quantityMax);
      return [
        `Tick ${edge.tick} · ${origin}${destination} · ${quantity} ore`,
        edge.detail,
      ].filter(Boolean).join(". ");
    }));
  }

  function renderReceipt(view) {
    receipt.hidden = !view.receipts.length;
    if (receipt.hidden) return;
    const load = view.load;
    setText(byId("receipt-revenue"), range(load.revenue, load.revenueMax, "$"));
    const amount = range(load.sold, load.soldMax);
    setText(byId("receipt-summary"), `${amount} ore from this load · ${view.receipts.length} ${view.receipts.length === 1 ? "shipment" : "shipments"}`);
    replaceList(saleList, view.receipts.map((sale) => {
      const quantity = range(sale.quantity, sale.quantityMax);
      const revenue = range(sale.revenue, sale.revenueMax, "$");
      const shipment = sale.shipmentQuantity === sale.quantity
        ? ""
        : ` · Truck total ${sale.shipmentQuantity} ore / $${sale.shipmentRevenue}`;
      return `Tick ${sale.tick} · ${quantity} ore × $${sale.unitPrice} = ${revenue}${shipment}`;
    }));
  }

  function renderLoad(load) {
    loadFacts.hidden = !load;
    if (!load) return;
    setText(byId("load-source"), `(${load.source.x}, ${load.source.y})`);
    setText(byId("load-grade"), String(load.tier));
    setText(byId("load-quantity"), load.quantity == null ? "Building" : `${load.quantity} ore`);
  }

  function render(view, notice = "") {
    if (feedback.dataset.state !== view.status) feedback.dataset.state = view.status;
    setText(feedback, notice || view.message);
    followButton.disabled = view.status === "offline";
    renderLoad(view.load);
    renderRoute(view);
    renderHistory(view.transitions);
    renderReceipt(view);
  }

  // Keep the emulator's window-level key handlers away from native ledger
  // controls, while leaving those controls' normal activation behavior intact.
  const protectControls = (event) => {
    if (event.target.closest("button, summary, select, input")) event.stopPropagation();
  };
  ledger.addEventListener("keydown", protectControls);
  ledger.addEventListener("keyup", protectControls);
  const canvas = byId("mainCanvas");
  canvas.addEventListener("click", () => canvas.focus({preventScroll: true}));

  if (typeof window.MineFreightTracker !== "function" || typeof window.MineHandoffControl !== "function" ||
      !window.MineHandoffClock) {
    setSignal("offline", "Telemetry unavailable", null);
    feedback.dataset.state = "offline";
    setText(feedback, "The freight tracker failed to load.");
    return;
  }

  const tracker = new window.MineFreightTracker();
  const startStepped = new URL(window.location.href).searchParams.get("step") === "1";
  const controller = new window.MineHandoffControl(window.MineHandoffClock, tracker, startStepped);
  let previousControls;
  let focusOnStop = false;

  function refresh() {
    const view = controller.displayed;
    const step = controller.controls;
    const snapshot = controller.snapshot;
    if (step.edge) {
      const { from, to, quantity, quantityMax } = step.edge;
      const label = from ? `${stages[from][0]} → ${stages[to][0]}` : "Source drill";
      const transfer = `${label} · ${range(quantity, quantityMax)} ore`;
      step.message = step.sharedFrame ? `${transfer}. ${step.message}` : transfer;
    }
    if (view.status === "offline") {
      setSignal("offline", "Telemetry unavailable", null);
    } else if (snapshot?.opening) {
      setSignal("held", snapshot.codex ? "Title Codex" : "Title screen", null);
    } else if (step.state === "held" || view.paused) {
      setSignal("held", "Mine held", view.tick);
    } else if (controller.notice && snapshot && view.status !== "lost") {
      setSignal("held", "Signal held", view.tick);
    } else if (step.state === "advancing") {
      setSignal("live", "Advancing cartridge", view.tick);
    } else if (snapshot) {
      setSignal("live", "Cartridge live", view.tick);
    }
    render(view, controller.notice && !snapshot?.paused && view.status !== "lost" ? controller.notice : "");
    followButton.disabled = view.status === "offline" || view.status === "opening" || step.state === "advancing";
    stepButton.hidden = step.state !== "live";
    stepButton.disabled = !step.canEnter;
    nextButton.disabled = !step.canNext;
    resumeButton.hidden = !step.canResume;
    setText(handoffFeedback, step.message);
    if (focusOnStop && step.state === "held") {
      if (document.activeElement === resumeButton) nextButton.focus();
      focusOnStop = false;
    } else if (step.state === "live") {
      focusOnStop = false;
    }
    const key = JSON.stringify(step);
    if (key !== previousControls) {
      previousControls = key;
      window.dispatchEvent(new CustomEvent("mine:handoff", {detail: step}));
    }
    window.dispatchEvent(new CustomEvent("mine:freight", {
      detail: {...view, step, snapshot: controller.stale ? null : snapshot},
    }));
  }

  window.addEventListener("mine:snapshot", (event) => {
    if (event.detail.schema_version >= 4 && document.title !== "UNDERTAKING") {
      document.title = "UNDERTAKING";
      setText(heading, document.title);
    }
    controller.observe(event.detail);
    refresh();
  });

  window.addEventListener("mine:telemetry-hold", (event) => {
    controller.holdSignal(event.detail, true);
    refresh();
  });

  window.addEventListener("mine:telemetry-error", (event) => {
    controller.loseSignal(event.detail);
    refresh();
  });

  window.addEventListener("keydown", (event) => {
    if (event.key === "Backspace" && controller.state !== "live") {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);
  window.addEventListener("pagehide", () => controller.resume());

  followButton.addEventListener("click", () => {
    controller.followNext();
    refresh();
  });

  function requestStep(action, button) {
    const keepFocus = document.activeElement === button;
    if (!action()) return;
    if (keepFocus && controller.state === "advancing") {
      focusOnStop = true;
      refresh();
      resumeButton.focus();
    } else {
      refresh();
    }
  }

  stepButton.addEventListener("click", () => requestStep(() => controller.enter(), stepButton));
  nextButton.addEventListener("click", () => requestStep(() => controller.next(), nextButton));
  resumeButton.addEventListener("click", () => {
    const keepFocus = document.activeElement === resumeButton;
    controller.resume();
    refresh();
    if (keepFocus && !nextButton.disabled) nextButton.focus();
  });
})();
