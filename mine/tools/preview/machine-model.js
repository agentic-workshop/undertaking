(() => {
  "use strict";

  const panel = document.getElementById("machine-model");
  const body = document.getElementById("machine-model-body");
  const modelIds = {
    freight: "MINE_FSM_FREIGHT",
    drill: "MINE_FSM_DRILL",
    truck: "MINE_FSM_TRUCK",
    defence: "MINE_FSM_DEFENCE",
    session: "MINE_FSM_MODE",
    zoom: "MINE_FSM_ZOOM",
  };
  const layouts = {
    freight: { width: 360, height: 129, points: [[53, 23], [180, 23], [307, 23], [307, 103], [180, 103]] },
    drill: { width: 360, height: 150, points: [[53, 23], [180, 23], [307, 23], [70, 124], [290, 124]], hub: [180, 79] },
    truck: { width: 360, height: 76, points: [[90, 38], [270, 38]] },
    defence: { width: 360, height: 158, points: [[77, 39], [283, 39], [283, 119], [77, 119]] },
    session: { width: 510, height: 255,
      points: [[84, 28], [255, 28], [255, 127], [425, 127], [425, 218], [255, 218], [84, 127], [84, 218]] },
    zoom: { width: 510, height: 250, points: [[84, 38], [425, 38], [84, 137], [425, 137], [255, 218]],
      hub: [255, 84] },
  };

  function element(tag, className, value = "") {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = value;
    return node;
  }

  function vector(tag, attributes, parent) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [attribute, value] of Object.entries(attributes)) node.setAttribute(attribute, value);
    parent?.append(node);
    return node;
  }

  function compileModel(model) {
    const states = Object.entries(model.states).map(([id, state]) => ({ ...state, id }));
    states.sort((left, right) => left.value - right.value);
    const byId = new Map(states.map(state => [state.id, state]));
    const byValue = new Map(states.map(state => [state.value, state]));
    if (!byId.has(model.initial) || model.edges.some(edge =>
      (edge.source !== "*" && !byId.has(edge.source)) || !byId.has(edge.target))) {
      throw new Error("The machine model has an unknown state.");
    }
    return { ...model, states, byId, byValue };
  }

  function readInstances(sample) {
    const instances = new Map();
    const dynamicCarts = sample.schema_version >= 3;
    const add = (id, label, type, state, kind = type) => {
      instances.set(id, { id, label, type, state, kind });
    };
    if (sample.schema_version >= 4) add("session", "Session", "session", sample.ui.mode);
    if (sample.opening) return instances;
    if (sample.display.zoom?.field) add("zoom", "Mine view", "zoom", sample.display.zoom.phase);
    for (const [slot, cart] of sample.carts.entries()) {
      if (dynamicCarts) {
        const assignment = cart.landing ? `row ${cart.y}` : "unassigned";
        add(`cart:slot:${slot}`, `Cart ${slot + 1} (${assignment})`, "freight", cart.phase);
      } else if (cart.landing) {
        add(`cart:${cart.y}`, `Gallery ${slot + 1} cart`, "freight", cart.phase);
      }
    }
    add("lift", "Shaft lift", "freight", sample.lift.phase);
    for (const { x, y, kind, phase } of sample.machines) {
      if (kind === 1 || kind === 6) {
        const label = kind === 6 ? "Heavy drill" : "Drill";
        add(`drill:${x},${y}`, `${label} (${x}, ${y})`, "drill", phase, kind);
      } else if (dynamicCarts && (kind === 4 || kind === 7)) {
        const label = kind === 7 ? "Arc turret" : "Turret";
        add(`defence:${x},${y}`, `${label} (${x}, ${y})`, "defence", phase, kind);
      }
    }
    add("truck", "Surface truck", "truck", sample.mine.truck_away);
    return instances;
  }

  function borderPoint([x, y], [towardX, towardY], width, gap) {
    const dx = towardX - x;
    const dy = towardY - y;
    const scale = 1 / Math.max(Math.abs(dx) / (width / 2 + gap), Math.abs(dy) / (16 + gap));
    return [x + dx * scale, y + dy * scale];
  }

  function edgePath(source, target, width, bend) {
    const dx = target[0] - source[0];
    const dy = target[1] - source[1];
    const length = Math.hypot(dx, dy);
    if (!length) {
      const [x, y] = source;
      return `M ${x + 20} ${y - 18} C ${x + 50} ${y - 27} ${x - 50} ${y - 27} ${x - 20} ${y - 18}`;
    }
    const middle = [(source[0] + target[0]) / 2 - dy / length * bend,
      (source[1] + target[1]) / 2 + dx / length * bend];
    const start = borderPoint(source, middle, width, 2);
    const end = borderPoint(target, middle, width, 4);
    return `M ${start.join(" ")} Q ${middle.join(" ")} ${end.join(" ")}`;
  }

  function drawGraph(model, type, compact) {
    const layout = layouts[type];
    const wideNodes = type === "session" || type === "zoom";
    const nodeWidth = wideNodes ? 124 : type === "defence" ? 112 : compact ? 96 : 98;
    const width = compact ? (wideNodes ? 182 : 150) : layout.width;
    const height = compact ? 49 * (model.states.length + Number(Boolean(layout.hub))) : layout.height;
    const points = new Map(model.states.map((state, index) => [state.id,
      compact ? [wideNodes ? 76 : 60, 25 + 49 * (index + Number(Boolean(layout.hub)))] : layout.points[index]]));
    if (layout.hub) points.set("*", compact ? [wideNodes ? 76 : 60, 25] : layout.hub);
    const svg = vector("svg", { class: compact ? "mm-diagram mm-diagram-compact" : "mm-diagram",
      viewBox: `0 0 ${width} ${height}`, role: "img", "aria-labelledby": "mm-graph-title" });
    const title = vector("title", { id: "mm-graph-title" }, svg);
    const defs = vector("defs", {}, svg);
    for (const [id, className] of [["mm-arrow", "mm-arrow"], ["mm-arrow-current", "mm-arrow-current"]]) {
      const arrow = vector("marker", { id, viewBox: "0 0 8 8", refX: 7, refY: 4, markerWidth: 8, markerHeight: 8, markerUnits: "userSpaceOnUse", orient: "auto" }, defs);
      vector("path", { class: className, d: "M 0 0 L 8 4 L 0 8 Z" }, arrow);
    }

    const links = vector("g", {}, svg);
    const edgeNodes = new Map();
    for (const edge of model.edges) {
      const source = points.get(edge.source);
      const target = points.get(edge.target);
      const reverse = model.edges.some(other => edge.source === other.target && edge.target === other.source);
      let path;
      if (compact && (edge.source === "*" || ["freight", "defence"].includes(type) && target[1] < source[1])) {
        const rail = edge.source === "*" ? width - 17 : 129;
        path = `M ${source[0] + nodeWidth / 2 + 2} ${source[1]} H ${rail} V ${target[1]} H ${target[0] + nodeWidth / 2 + 4}`;
      } else {
        path = edgePath(source, target, nodeWidth, reverse ? (compact ? 31 : 30) : 0);
      }
      const connector = vector("path", { d: path, class: "mm-edge", "data-edge": edge.id }, links);
      vector("title", {}, connector).textContent = edge.id;
      edgeNodes.set(edge.id, connector);
    }

    const stateNodes = new Map();
    for (const [id, [x, y]] of points) {
      const node = vector("g", { class: id === "*" ? "mm-node mm-wildcard" : "mm-node", "data-model-state": id }, svg);
      vector("rect", { x: x - nodeWidth / 2, y: y - 16, width: nodeWidth, height: 32, rx: 3 }, node);
      vector("text", { x, y, "text-anchor": "middle", "dominant-baseline": "central" }, node).textContent =
        model.byId.get(id)?.label ?? "Any state";
      stateNodes.set(id, node);
    }
    return { svg, title, links, edgeNodes, stateNodes };
  }

  function describeEdges(model, list) {
    list.replaceChildren(...model.edges.map(edge => {
      const source = model.byId.get(edge.source)?.label ?? "Any state";
      const target = model.byId.get(edge.target).label;
      const row = element("li", "mm-edge-record");
      row.append(element("strong", "", `${source} → ${target}`), element("code", "", edge.id),
        element("span", "", edge.guard), element("span", "", edge.outcome));
      return row;
    }));
  }

  const pickerLabel = element("label", "mm-picker", "Machine");
  const picker = element("select", "");
  const current = element("p", "mm-current");
  const graphSlot = element("div", "mm-graph-slot");
  const recent = element("p", "mm-recent");
  const edges = element("details", "mm-transitions");
  const edgeList = element("ul", "mm-edge-list");
  pickerLabel.append(picker);
  edges.append(element("summary", "", "Model transitions"), edgeList);
  body.append(pickerLabel, current, graphSlot, recent,
    element("p", "mm-sampling", "Settled samples can omit intermediate states and self-transitions."), edges);

  let snapshot;
  let machines = new Map();
  let freight;
  let models;
  let definitionDigest;
  let modelDigest;
  let modelFailed = false;
  let telemetryFailed = false;
  let held = false;
  let handoffHeld = false;
  let selected = "";
  let renderedPicker = "";
  let drawnType;
  let drawnCompact;
  let graph;
  let renderPending = false;

  function automaticInstance() {
    if (snapshot?.opening || snapshot?.codex) return machines.get("session");
    const { source, cartSlot } = freight?.load ?? {};
    if (source && freight.snapshot === snapshot) {
      const stage = freight.stages.findLast(item => item.quantity > 0 &&
        (item.state === "active" || item.state === "split"));
      if (stage?.id === "cart") {
        const id = snapshot.schema_version >= 3 ? `cart:slot:${cartSlot}` : `cart:${source.y}`;
        return machines.get(id);
      }
      if (stage?.id === "lift") return machines.get("lift");
      if (["crane", "truck", "sale"].includes(stage?.id) || freight.status === "complete") return machines.get("truck");
      return machines.get(`drill:${source.x},${source.y}`);
    }
    return [...machines.values()].find(instance => instance.type === "drill") ?? machines.get("lift");
  }

  function describeChange(instance, model) {
    const change = instance.change;
    if (!change) return { text: "No state change observed yet." };
    const before = model.byValue.get(change.before);
    const after = model.byValue.get(change.after);
    const endpoints = before && after ? `${before.label} → ${after.label}` : "Unknown state change";
    if (change.gap) {
      const text = before && before === after ? `State matched across a sampling gap at tick ${change.tick}.` :
        `${endpoints} across a sampling gap at tick ${change.tick}.`;
      return { text };
    }
    const matches = model.edges.filter(edge => edge.target === after?.id && (edge.source === before?.id || edge.source === "*"));
    const byFrame = instance.type === "session" || instance.type === "zoom";
    const clock = byFrame ? `frame ${change.frame}` : `tick ${change.tick}`;
    if (!before || matches.length !== 1) return { text: `${endpoints} at ${clock}. Edge undetermined.` };
    return { text: `Last change at ${clock} · ${endpoints}`, edge: matches[0].id };
  }

  function render() {
    renderPending = false;
    if (!panel.open) return;
    const catalog = [...machines.values()].map(({ id, label }) => [id, label]);
    const signature = JSON.stringify(catalog);
    if (signature !== renderedPicker) {
      picker.replaceChildren(new Option("Automatic", ""), ...catalog.map(([id, label]) => new Option(label, id)));
      renderedPicker = signature;
    }
    const instance = machines.get(selected) ?? automaticInstance();
    picker.value = machines.has(selected) ? selected : "";
    const mismatch = snapshot && definitionDigest && (snapshot.fsm_sha256 !== definitionDigest ||
      snapshot.model_sha256 != null && snapshot.model_sha256 !== modelDigest);
    const model = models?.[instance?.type];
    const ready = Boolean(model && !telemetryFailed && !mismatch);
    picker.disabled = graphSlot.hidden = recent.hidden = edges.hidden = !ready;
    if (!ready) {
      current.textContent = modelFailed || mismatch || (models && instance) ? "Machine model unavailable." : telemetryFailed ? "Machine telemetry unavailable." :
        !models ? "Loading machine model." : "Waiting for cartridge state.";
      return;
    }

    const compact = graphSlot.clientWidth < 290;
    if (drawnType !== instance.type || drawnCompact !== compact) {
      graph = drawGraph(model, instance.type, compact);
      graphSlot.replaceChildren(graph.svg);
      if (drawnType !== instance.type) describeEdges(model, edgeList);
      drawnType = instance.type;
      drawnCompact = compact;
    }
    const state = model.byValue.get(instance.state);
    const view = instance.type === "zoom" ? snapshot.display.zoom : null;
    const camera = view ? ` · Camera ${view.cameraX}, ${view.cameraY} px · Generation ${view.generation}` : "";
    const currentText = `${instance.label} · ${state?.label ?? "Unknown state"}` +
      camera + ((held && instance.type !== "session") || handoffHeld ? " · Paused" : "");
    if (current.textContent !== currentText) current.textContent = currentText;
    if (graph.title.textContent !== currentText) graph.title.textContent = currentText;
    const change = describeChange(instance, model);
    if (recent.textContent !== [change.text, change.edge].filter(Boolean).join(" ")) {
      recent.textContent = change.text;
      if (change.edge) recent.append(" ", element("code", "", change.edge));
    }
    for (const [id, node] of graph.stateNodes) node.classList.toggle("mm-node-current", id === state?.id);
    for (const [id, connector] of graph.edgeNodes) connector.classList.toggle("mm-edge-current", id === change.edge);
    const active = graph.edgeNodes.get(change.edge);
    if (active && graph.links.lastElementChild !== active) graph.links.append(active);
  }

  function scheduleRender() {
    if (renderPending || !panel.open) return;
    renderPending = true;
    requestAnimationFrame(render);
  }

  window.addEventListener("mine:snapshot", ({ detail }) => {
    const tick = detail.mine?.tick;
    const sameCartridge = snapshot && snapshot.run_id === detail.run_id && snapshot.rom_sha256 === detail.rom_sha256 &&
      detail.frame >= snapshot.frame && detail.ticks >= snapshot.ticks;
    const sameShift = sameCartridge && snapshot.ui.session === detail.ui.session &&
      snapshot.mine?.seed === detail.mine?.seed;
    const steps = sameShift && detail.mine ? (tick - snapshot.mine.tick + 65536) % 65536 : 0;
    const next = readInstances(detail);
    if (!sameShift) {
      freight = undefined;
      selected = "";
    }
    for (const [id, machine] of next) {
      const isSession = machine.type === "session";
      const byFrame = isSession || machine.type === "zoom";
      if (!(isSession ? sameCartridge : sameShift)) continue;
      const prior = machines.get(id);
      if (!prior || prior.kind !== machine.kind) continue;
      if ((!byFrame && steps > 1) || prior.state !== machine.state) {
        machine.change = { before: prior.state, after: machine.state,
          tick, frame: detail.frame, gap: !byFrame && steps !== 1 };
      } else {
        machine.change = prior.change;
      }
    }
    snapshot = detail;
    machines = next;
    telemetryFailed = false;
    held = Boolean(detail.paused);
    scheduleRender();
  });

  window.addEventListener("mine:freight", ({ detail }) => {
    freight = detail;
    handoffHeld = detail.step?.state === "held";
    scheduleRender();
  });
  window.addEventListener("mine:telemetry-error", () => {
    telemetryFailed = true;
    snapshot = undefined;
    machines.clear();
    scheduleRender();
  });
  window.addEventListener("mine:telemetry-hold", () => {
    held = true;
    scheduleRender();
  });
  picker.addEventListener("change", () => {
    selected = picker.value;
    scheduleRender();
  });
  panel.addEventListener("toggle", scheduleRender);
  new ResizeObserver(scheduleRender).observe(graphSlot);

  fetch("/state-model.json")
    .then(async response => {
      if (!response.ok) throw new Error("The machine model could not be loaded.");
      const bytes = await response.arrayBuffer();
      const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
      modelDigest = Array.from(digest, byte => byte.toString(16).padStart(2, "0")).join("");
      return JSON.parse(new TextDecoder().decode(bytes));
    })
    .then(manifest => {
      if (manifest.schema_version !== 1) throw new Error("The machine model schema is unsupported.");
      definitionDigest = manifest.definition_sha256;
      models = Object.fromEntries(Object.entries(modelIds)
        .filter(([type, id]) => !["defence", "session", "zoom"].includes(type) || manifest.machines[id])
        .map(([type, id]) => [type, compileModel(manifest.machines[id])]));
    })
    .catch(() => { modelFailed = true; })
    .finally(scheduleRender);
})();
