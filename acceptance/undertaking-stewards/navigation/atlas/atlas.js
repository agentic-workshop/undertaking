"use strict";

(async () => {
  const $ = (id) => document.getElementById(id);
  const collator = new Intl.Collator("en", { numeric: true, sensitivity: "base" });
  const number = new Intl.NumberFormat("en");
  const labels = {
    signed: "Signed · Build 001",
    candidate: "Candidate · Build 002",
  };
  const headings = {
    map: ["Menu atlas", "Choose a screen to inspect its controller actions and return paths."],
    compare: ["Flow comparison", "Compare cartridge evidence for the signed release and the navigation candidate."],
    coverage: ["Evidence and coverage", "See the scope of the controller model, its tests and its remaining gaps."],
  };
  const cases = new Map([
    ["risk-upkeep-loop", ["Risk and upkeep", "Inspect the route between a mine’s risk information and service actions."]],
    ["patrol-quote", ["Patrol hire", "Inspect access to a patrol quote and the return to its originating screen."]],
    ["exact-back", ["Controller Back", "Inspect whether Back restores the original screen and controller context."]],
    ["forward-cycle", ["Forward cycles", "Look for action sequences that return to the same subject without Back."]],
    ["duplicate-choice", ["Duplicate actions", "Look for actions on one screen that reach the same destination."]],
    ["ambiguous-choice-label", ["Ambiguous labels", "Find rows whose printed labels make it hard to tell the actions apart."]],
    ["self-link", ["Self links", "Look for actions aimed at the current page and subject."]],
    ["wrong-destination", ["Wrong destinations", "Inspect menu openings that failed to enter the expected destination."]],
    ["unexplained-gap", ["Evidence gaps", "Inspect active source views without a cartridge witness."]],
  ]);
  const contractNames = {
    "unknown-page": "Recognized pages",
    "invalid-destination": "Expected destination",
    "invalid-selection": "Valid row dispatch",
    "unsafe-return": "Restore the caller",
    "rail-anchor-cancel": "Cancel the railway starting point",
    "unsigned-mutation": "Preserve money and position while browsing",
    "invalid-tab": "Change tab within the current subject",
    "unsafe-stack-collapse": "Keep protected return screens",
    "native-fault": "Native capture findings",
    "unfinished-sweep": "Finish the exploration queue",
    "input-identity": "Report and journal identities",
  };
  const kindNames = {
    back: "Back",
    commit: "Commit",
    definition: "Definition",
    global: "Global shortcut",
    lesson: "Lesson",
    navigation: "Forward navigation",
    noop: "No change",
    quote: "Quote",
    reading: "Read",
    focus: "Move focus within a screen",
    selection: "Select a map or diagram entry",
    tab: "Change tab",
    terminal: "Terminal",
    "title-entry": "Title screen entry",
    unknown: "Unknown",
    world: "World movement",
  };
  const filters = { query: "", family: "", proof: "", kind: "" };
  const history = { entries: [], index: -1 };
  const state = { role: "candidate", view: "map", caseId: "risk-upkeep-loop", goalId: "", selection: null, edge: null };
  const expandedLegs = new Set();
  const legSize = 5;
  const cataloguePageSize = 72;

  function element(tag, classes, content) {
    const node = document.createElement(tag);
    if (classes) node.className = classes;
    if (content !== undefined) node.textContent = content;
    return node;
  }

  function button(text, action, classes = "plain-button") {
    const control = element("button", classes, text);
    control.type = "button";
    control.addEventListener("click", action);
    return control;
  }

  function words(value) {
    return String(value ?? "").replace(/^PG_/, "").replace(/[_-]+/g, " ").toLowerCase()
      .replace(/\b[a-z]/g, (letter) => letter.toUpperCase());
  }

  function searchText(value) {
    return String(value).toLowerCase().normalize("NFKD").replace(/[\p{M}'’]/gu, "")
      .replace(/&/g, " and ").replace(/[^\p{L}\p{N}$]+/gu, " ").trim();
  }

  function display(value) {
    if (value === undefined || value === null || value === "") return "";
    if (Array.isArray(value)) return value.map(display).filter(Boolean).join(", ");
    if (typeof value === "object") return Object.entries(value)
      .map(([key, item]) => [words(key), display(item)])
      .filter(([, item]) => item)
      .map(([key, item]) => key + " " + item)
      .join(" · ");
    return String(value);
  }

  function indexAdd(index, id, record) {
    if (!index.has(id)) index.set(id, []);
    index.get(id).push(record);
  }

  function readModel(raw, goalTitles = {}, projections) {
    const model = { ...raw, byNode: new Map(), byEdge: new Map(), out: new Map(), in: new Map(), pages: new Map() };
    model.projectionRuns = new Map();
    for (const run of projections?.runs || []) indexAdd(model.projectionRuns, run.warning, run);
    const inventory = new Map(raw.inventory.map((page) => [String(page.page), page]));
    const populated = new Set(raw.nodes.map((node) => String(node.page)));
    const initialNodes = [...raw.nodes];
    const titles = new Map();
    const actionLabels = new Map();
    for (const edge of raw.edges) {
      model.byEdge.set(String(edge.id), edge);
      indexAdd(model.out, String(edge.source), edge);
      indexAdd(model.in, String(edge.target), edge);
      if (edge.label) {
        indexAdd(actionLabels, String(edge.source), edge.label);
        if (edge.source !== edge.target) indexAdd(actionLabels, String(edge.target), edge.label);
      }
    }
    for (const node of raw.nodes) {
      if (node.title && searchText(node.title) !== searchText(String(node.page))) {
        const key = String(node.page) + ":" + node.ref;
        if (!titles.has(key)) titles.set(key, new Set());
        titles.get(key).add(node.title);
      }
    }
    for (const page of raw.inventory) {
      if (!populated.has(String(page.page))) {
        initialNodes.push({ id: "source:" + page.page, page: page.page, observed: false, atlasSource: true });
      }
    }
    model.nodes = initialNodes.map((node) => {
      const page = inventory.get(String(node.page)) || {};
      const canonical = page.canonical ?? node.canonical ?? node.page;
      const title = String(node.title || page.title || words(canonical) || "Unidentified screen");
      const family = String(node.family || page.family || "Unclassified");
      const proof = typeof node.observed === "boolean"
        ? node.observed
        : !node.atlasSource && Boolean(node.checkpoint || node.observed);
      const knownTitles = titles.get(String(node.page) + ":" + node.ref);
      const aliases = knownTitles?.size === 1 ? [...knownTitles] : [];
      const searchable = searchText([
        node.page, node.ref, canonical, title, aliases, node.subject, node.labels, node.options, node.tab_labels,
        [...new Set(actionLabels.get(String(node.id)))], family, node.checkpoint, page.source, page.disposition, node.id,
      ].map(display).join(" "));
      const entry = { ...node, title, family, canonical, sourcePage: page, proof, searchable };
      indexAdd(model.pages, String(node.page), entry);
      model.byNode.set(String(node.id), entry);
      return entry;
    });
    model.families = [...new Set(model.nodes.map((node) => node.family))]
      .sort((a, b) => collator.compare(words(a), words(b)));
    model.kinds = [...new Set(model.edges.map(moveKind))]
      .sort((a, b) => collator.compare(kindLabel(a), kindLabel(b)));
    indexGoals(model, goalTitles);
    return model;
  }

  function indexGoals(entry, titles) {
    entry.goals = new Map();
    entry.goalInputs = new Map();
    entry.activePageEvidence = new Map();
    for (const input of entry.inputs) {
      const match = /^(.+)\/session-(\d+)$/.exec(input.journey || "");
      if (input.format !== "undertaking-goal-controller-observations/v1" || !match) continue;
      const [, goalId, number] = match;
      if (!entry.goals.has(goalId)) {
        entry.goals.set(goalId, { id: goalId, title: titles[goalId] || words(goalId), sessions: [], pages: new Map(), states: 0 });
      }
      const goal = entry.goals.get(goalId);
      const session = { input, number: Number(number), edges: [] };
      goal.sessions.push(session);
      entry.goalInputs.set(input.id, { goal, session });
    }
    if (!entry.goals.size) return;
    const inputs = new Map(entry.inputs.map((input) => [input.id, input]));
    for (const node of entry.nodes) {
      if (!node.proof) continue;
      const objective = entry.goalInputs.get(node.input);
      if (objective) {
        objective.goal.states += 1;
        if (!objective.goal.pages.has(node.page)) objective.goal.pages.set(node.page, node);
      }
      const input = inputs.get(node.input);
      if (node.sourcePage.disposition !== "menu" || !input) continue;
      const mode = objective ? "goal" : input.journey ? "route" : "exploration";
      const evidence = entry.activePageEvidence.get(node.page) || new Set();
      evidence.add(mode);
      entry.activePageEvidence.set(node.page, evidence);
    }
    for (const edge of entry.edges) {
      if (edge.witnessed) entry.goalInputs.get(edge.input)?.session.edges.push(edge);
    }
    for (const goal of entry.goals.values()) goal.sessions.sort((first, second) => first.number - second.number);
  }

  let models;
  function model() {
    return models[state.role];
  }

  function currentNode() {
    return model().byNode.get(String(state.selection));
  }

  function defaultNode(entry) {
    return entry.nodes.find((node) => node.proof && node.route?.length === 0)
      || entry.nodes.find((node) => node.proof)
      || entry.nodes[0];
  }

  function kindLabel(kind) {
    return kindNames[kind] || words(kind || "unknown");
  }

  function moveKind(edge) {
    return edge.source_kind === "title-entry" ? "title-entry" : edge.kind || "unknown";
  }

  function changed(from, to, key) {
    return from && to && from[key] !== undefined && to[key] !== undefined && from[key] !== to[key];
  }

  function edgeLabel(edge, entry = model()) {
    if (edge.label) return display(edge.label);
    if (edge.kind === "selection") return edge.source_kind === "map-selection"
      ? "Open selected map entry" : "Open selected entry";
    if (edge.kind !== "focus") return kindLabel(moveKind(edge));
    if (edge.source_kind === "quote-quantity") return "Change quote quantity";
    if (edge.source_kind === "deed-edit") return "Edit deed";
    const from = edgeEndpoint(edge, "in", entry);
    const to = edgeEndpoint(edge, "out", entry);
    if (changed(from, to, "map_focus")) return "Move map cursor";
    if (changed(from, to, "cursor")) return "Move row highlight";
    if (changed(from, to, "leaf")) return "Change reading page";
    if (changed(from, to, "offset")) return "Scroll within the screen";
    return "Move focus within the screen";
  }

  function buildOptionList(select, entries, label) {
    while (select.options.length > 1) select.remove(1);
    for (const value of entries) {
      const item = element("option", "", label(value));
      item.value = value;
      select.append(item);
    }
  }

  function updateOptions() {
    const entry = model();
    buildOptionList($("family"), entry.families, words);
    buildOptionList($("kind"), entry.kinds, kindLabel);
    if (!entry.families.includes(filters.family)) filters.family = "";
    if (!entry.kinds.includes(filters.kind)) filters.kind = "";
    $("search").value = filters.query;
    $("family").value = filters.family;
    $("observed").value = filters.proof;
    $("kind").value = filters.kind;
    document.querySelector(`input[name="build"][value="${state.role}"]`).checked = true;
  }

  function setLocation() {
    const params = new URLSearchParams({ build: state.role, view: state.view });
    if (state.selection !== null) params.set("screen", state.selection);
    if (state.view === "compare") params.set("case", state.caseId);
    if (state.goalId && state.view === "coverage") params.set("goal", state.goalId);
    if (state.edge !== null && state.view === "map") params.set("move", state.edge);
    window.history.replaceState(null, "", "#" + params.toString());
  }

  function remember() {
    history.entries.splice(history.index + 1);
    history.entries.push({ role: state.role, selection: state.selection, edge: state.edge });
    history.index = history.entries.length - 1;
  }

  function traverse(offset) {
    const next = history.entries[history.index + offset];
    if (!next) return;
    history.index += offset;
    Object.assign(state, next);
    state.view = "map";
    expandedLegs.clear();
    renderView();
    announceSelection();
  }

  function announceSelection() {
    const node = currentNode();
    const edge = model().byEdge.get(String(state.edge));
    $("live").textContent = [
      screenCaption(node), nodeContext(node), edge && edgeLabel(edge), labels[state.role],
    ].filter(Boolean).join(". ");
  }

  function choose(id, { role = state.role, edge = null, aim = "" } = {}) {
    const roleChanged = role !== state.role;
    const changed = roleChanged || String(state.selection) !== String(id) || state.edge !== edge;
    if (roleChanged || state.view !== "map") {
      Object.assign(filters, { query: "", family: "", proof: "", kind: "" });
    }
    Object.assign(state, { role, view: "map", selection: id, edge });
    if (changed) {
      expandedLegs.clear();
      remember();
    }
    renderView();
    announceSelection();
    if (aim === "diagram") $("focus-heading")?.focus();
    if (aim === "inspector") $("move-heading")?.focus();
  }

  function switchBuild(role) {
    const before = currentNode();
    const entry = models[role];
    const peers = entry.pages.get(String(before?.page)) || [];
    const matched = peers.find((node) => String(node.ref) === String(before?.ref) &&
      String(node.tab) === String(before?.tab) && String(node.leaf) === String(before?.leaf) &&
      String(node.cursor) === String(before?.cursor));
    state.role = role;
    state.selection = (matched || peers[0] || defaultNode(entry))?.id ?? null;
    state.edge = null;
    expandedLegs.clear();
    remember();
    renderView();
    announceSelection();
  }

  function switchView(view) {
    state.view = view;
    renderView(true);
  }

  function renderView(focusTitle = false) {
    for (const view of Object.keys(headings)) {
      $(view + "-view").hidden = state.view !== view;
    }
    for (const link of document.querySelectorAll("[data-view]")) {
      if (link.dataset.view === state.view) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    const [title, description] = headings[state.view];
    $("view-title").textContent = title;
    $("view-description").textContent = description;
    $("build-selector").hidden = state.view === "compare";
    updateOptions();
    if (state.view === "map") renderMap();
    if (state.view === "compare") renderCompare();
    if (state.view === "coverage") renderCoverage();
    setLocation();
    if (focusTitle) {
      $("view-title").tabIndex = -1;
      $("view-title").focus();
    }
  }

  function screenCaption(node) {
    if (!node) return "";
    const page = words(node.canonical);
    return page && collator.compare(node.title, page) !== 0 ? page + " · " + node.title : page || node.title;
  }

  function nodeContext(node) {
    if (!node) return "";
    const subject = display(node.subject);
    const context = [
      subject === node.title ? "" : subject,
      node.ref !== undefined && node.ref !== null && !subject.endsWith(" " + node.ref)
        ? "ref " + display(node.ref) : "",
      node.tab !== undefined && node.tab !== null ? (node.tab_labels?.[node.tab] || "tab " + display(node.tab)) : "",
      node.leaf !== undefined && node.leaf !== null ? "leaf " + display(node.leaf) : "",
      Number.isInteger(node.cursor) && node.map_focus == null ? "row " + (node.cursor + 1) : "",
      node.map_focus == null ? "" : "map point " + display(node.map_focus),
      node.checkpoint,
      Array.isArray(node.route) && node.route.length ? number.format(node.route.length) + " inputs" : "",
    ];
    return context.filter(Boolean).join(" · ");
  }

  function evidenceBadge(observed) {
    return element("span", "badge " + (observed ? "observed" : "unobserved"),
      observed ? "Observed" : "Unobserved");
  }

  function renderCatalogue(revealSelected = false, resetScroll = false) {
    const list = $("screen-list");
    const openGroups = [...list.querySelectorAll("details[open]")].map((item) => item.dataset.page);
    const scrollTop = resetScroll ? 0 : list.scrollTop;
    const query = searchText(filters.query);
    const tokens = query.split(/\s+/).filter(Boolean);
    const pages = new Map();
    let count = 0;
    for (const node of model().nodes) {
      if (filters.family && node.family !== filters.family) continue;
      if (filters.proof && node.proof !== (filters.proof === "yes")) continue;
      if (!tokens.every((token) => node.searchable.includes(token))) continue;
      indexAdd(pages, String(node.page), node);
      count += 1;
    }
    $("catalogue-count").textContent = [
      number.format(pages.size) + (pages.size === 1 ? " screen" : " screens"),
      number.format(count) + (count === 1 ? " state" : " states"),
    ].join(" · ");
    const activeFilters = Boolean(filters.query || filters.family || filters.proof);
    $("clear-screen-filters").hidden = !activeFilters;
    $("catalogue-selection-note").hidden = !activeFilters || [...pages.values()].some(
      (nodes) => nodes.some((node) => node.id === state.selection));
    list.replaceChildren();
    if (pages.size === 0) {
      list.append(element("p", "empty", "No screens match these filters."));
      return;
    }
    const ranked = [...pages.entries()].map(([page, nodes]) => {
      const name = searchText(words(nodes[0].canonical));
      let rank = 3;
      if (query && name === query) rank = 0;
      else if (query && nodes.some((node) => searchText(node.title) === query)) rank = 1;
      else if (query && name.startsWith(query)) rank = 2;
      return { page, nodes, name, rank };
    });
    ranked.sort((first, second) => first.rank - second.rank || collator.compare(first.name, second.name));
    for (const [groupIndex, { page, nodes, rank }] of ranked.entries()) {
      const details = element("details", "screen-group");
      details.dataset.page = page;
      const name = words(nodes[0].canonical) || nodes[0].title;
      const summary = element("summary", "", name + " · " + number.format(nodes.length));
      details.append(summary);
      const chosen = nodes.findIndex((node) => node.id === state.selection);
      const selected = chosen >= 0;
      const populateGroup = () => {
        if (details.childElementCount > 1) return;
        const group = element("ul");
        const pager = element("div", "catalogue-pager");
        const renderPage = (offset, focus = false) => {
          group.replaceChildren();
          const end = Math.min(offset + cataloguePageSize, nodes.length);
          for (const node of nodes.slice(offset, end)) {
            const option = button("", () => choose(node.id, { aim: "diagram" }), "screen-choice");
            option.append(element("strong", "", node.title));
            const context = nodeContext(node);
            const proof = node.proof ? "Observed" : "Unobserved";
            option.append(element("small", "", [context, proof].filter(Boolean).join(" · ")));
            if (node.id === state.selection) option.setAttribute("aria-current", "true");
            const row = element("li");
            row.append(option);
            group.append(row);
          }
          if (nodes.length > cataloguePageSize) {
            const previous = button("←", () => renderPage(offset - cataloguePageSize, true));
            const next = button("→", () => renderPage(end, true));
            previous.setAttribute("aria-label", "Previous states for " + name);
            next.setAttribute("aria-label", "Next states for " + name);
            previous.disabled = offset === 0;
            next.disabled = end === nodes.length;
            const range = number.format(offset + 1) + "–" + number.format(end) + " of " + number.format(nodes.length);
            pager.replaceChildren(previous, element("span", "", range), next);
          }
          if (focus) group.querySelector("button")?.focus();
        };
        details.append(pager, group);
        const offset = selected ? Math.floor(chosen / cataloguePageSize) * cataloguePageSize : 0;
        renderPage(offset);
      };
      const topResult = query && groupIndex === 0 && (rank < 3 || ranked.length === 1);
      details.open = selected || (!resetScroll && openGroups.includes(page)) || Boolean(topResult);
      if (details.open) populateGroup();
      details.addEventListener("toggle", () => {
        if (details.open) populateGroup();
      });
      list.append(details);
    }
    list.scrollTop = scrollTop;
    if (revealSelected) {
      const selected = list.querySelector('[aria-current="true"]');
      if (selected) {
        const item = selected.getBoundingClientRect();
        const region = list.getBoundingClientRect();
        if (item.top < region.top || item.bottom > region.bottom) {
          list.scrollTop += item.top - region.top - 30;
        }
      }
    }
  }

  function edgeEndpoint(edge, direction, entry = model()) {
    return entry.byNode.get(String(direction === "in" ? edge.source : edge.target));
  }

  function renderLeg(edges, direction, box) {
    const incoming = direction === "in";
    const leg = element("div", "graph-leg");
    const title = incoming ? "Incoming" : "Outgoing";
    leg.append(element("div", "graph-leg-title",
      (incoming ? "↑ " : "↓ ") + title + " · " + number.format(edges.length)));
    if (edges.length === 0) {
      leg.append(element("p", "empty", filters.kind ? "No matching moves." : "No recorded moves."));
      box.append(leg);
      return;
    }
    const items = element("ul", "graph-list");
    const expanded = expandedLegs.has(direction);
    for (const edge of expanded ? edges : edges.slice(0, legSize)) {
      const target = edgeEndpoint(edge, direction);
      const row = element("li");
      const control = button("", () => {
        choose(target?.id ?? state.selection, { edge: edge.id, aim: "inspector" });
      }, "graph-move");
      const action = element("div", "move-row");
      if (edge.button !== undefined && edge.button !== null && edge.button !== "") {
        action.append(element("kbd", "", display(edge.button)));
      }
      action.append(element("span", "move-label", edgeLabel(edge)));
      const endpoint = (incoming ? "From " : "To ") + (screenCaption(target) || "undocumented destination");
      control.append(action, element("div", "move-target", endpoint));
      control.append(element("div", "move-kind", [kindLabel(moveKind(edge)), target && nodeContext(target)].filter(Boolean).join(" · ")));
      control.dataset.edgeId = String(edge.id);
      control.setAttribute("aria-pressed", String(state.edge === edge.id));
      row.append(control);
      items.append(row);
    }
    leg.append(items);
    if (edges.length > legSize) {
      const text = expanded ? "Show fewer " + title.toLowerCase()
        : "Show " + number.format(edges.length - legSize) + " more " + title.toLowerCase();
      const toggle = button(text, () => {
        if (expanded) expandedLegs.delete(direction);
        else expandedLegs.add(direction);
        renderDiagram();
        const control = $(direction + "-more");
        control?.focus();
      });
      toggle.id = direction + "-more";
      toggle.setAttribute("aria-expanded", String(expanded));
      leg.append(toggle);
    }
    box.append(leg);
  }

  function renderDiagram() {
    const entry = model();
    const node = currentNode();
    const box = $("diagram-body");
    box.replaceChildren();
    if (!node) {
      $("diagram-count").textContent = "No selected state";
      box.append(element("p", "empty", "This model has no screen state."));
      return;
    }
    const incoming = entry.in.get(String(node.id)) || [];
    const outgoing = entry.out.get(String(node.id)) || [];
    const filterMoves = (moves) => moves.filter((edge) => !filters.kind || moveKind(edge) === filters.kind);
    const focus = element("div", "focus-card");
    const heading = element("h3", "", node.title);
    heading.id = "focus-heading";
    heading.tabIndex = -1;
    const caption = element("div", "focus-caption");
    const pageName = words(node.canonical);
    if (pageName && collator.compare(pageName, node.title) !== 0) caption.append(element("span", "", pageName));
    caption.append(evidenceBadge(node.proof));
    focus.append(caption, heading);
    if (nodeContext(node)) focus.append(element("p", "", nodeContext(node)));
    const legs = element("div", "graph-legs");
    renderLeg(filterMoves(incoming), "in", legs);
    renderLeg(filterMoves(outgoing), "out", legs);
    const edgeCount = new Set([...filterMoves(incoming), ...filterMoves(outgoing)].map((edge) => edge.id)).size;
    $("diagram-count").textContent = number.format(edgeCount) + (edgeCount === 1 ? " move" : " moves");
    box.append(focus, legs);
  }

  function renderDomain() {
    const domain = filters.family;
    const wrapper = $("domain-summary");
    const box = $("domain-body");
    box.replaceChildren();
    wrapper.hidden = !domain;
    if (!domain) return;
    const entry = model();
    const connections = new Map();
    let internal = 0;
    for (const edge of entry.edges) {
      if (filters.kind && moveKind(edge) !== filters.kind) continue;
      const from = edgeEndpoint(edge, "in", entry)?.family;
      const to = edgeEndpoint(edge, "out", entry)?.family;
      if (from !== domain && to !== domain) continue;
      if (from === to) {
        internal += 1;
        continue;
      }
      const peer = from === domain ? to : from;
      const counts = connections.get(peer) || { in: 0, out: 0 };
      counts[from === domain ? "out" : "in"] += 1;
      connections.set(peer, counts);
    }
    $("domain-caption").textContent = words(domain) + " domain · " + number.format(internal) +
      " internal moves · " + number.format(connections.size) + " external groups";
    if (connections.size === 0) {
      box.append(element("p", "empty", "No cross-domain moves match this filter."));
      return;
    }
    const edges = element("ul", "domain-connections");
    const peers = [...connections].sort(([, first], [, second]) => second.in + second.out - first.in - first.out);
    for (const [peer, counts] of peers) {
      const row = element("li");
      if (peer) {
        row.append(button(words(peer), () => {
          filters.family = peer;
          $("family").value = peer;
          renderCatalogue();
          renderDomain();
          $("domain-caption").focus();
        }));
      } else {
        row.append(element("strong", "", "Missing endpoint"));
      }
      row.append(element("span", "",
        number.format(counts.in) + " incoming · " + number.format(counts.out) + " outgoing"));
      edges.append(row);
    }
    box.append(edges);
  }

  function renderMap() {
    const node = currentNode();
    $("atlas-back").disabled = history.index <= 0;
    $("atlas-forward").disabled = history.index >= history.entries.length - 1;
    $("context-line").textContent = [words(node?.family), screenCaption(node), labels[state.role]].filter(Boolean).join(" / ");
    renderCatalogue(true);
    renderDomain();
    renderDiagram();
    renderInspector();
  }

  function fields(items) {
    const list = element("dl", "field-list");
    for (const [name, value] of items) {
      const text = display(value);
      if (text !== "") list.append(element("dt", "", name), element("dd", "", text));
    }
    return list;
  }

  function routeItem(step) {
    if (typeof step === "object" && step !== null) {
      return display(step.button ?? step.input ?? step.label ?? step);
    }
    return display(step);
  }

  function showRoute(parent, route, checkpoint, title = "Native input from checkpoint", precision) {
    if (checkpoint === undefined && route === undefined) return;
    const details = element("details", "evidence-details");
    details.append(element("summary", "", title));
    if (checkpoint !== undefined) details.append(element("div", "", "Checkpoint · " + display(checkpoint)));
    if (precision) details.append(element("div", "", "Route precision · " + words(precision)));
    if (Array.isArray(route) && route.length) {
      const inputs = element("div", "route");
      for (const step of route) inputs.append(element("kbd", "", routeItem(step)));
      details.append(inputs);
    } else if (Array.isArray(route)) {
      details.append(element("div", "", "Ready at checkpoint."));
    } else if (route !== undefined && route !== null) {
      details.append(element("div", "", display(route)));
    }
    parent.append(details);
  }

  function inspectorSection(title) {
    const section = element("section", "inspector-section");
    section.append(element("h3", "", title));
    return section;
  }

  function renderInspector() {
    const box = $("inspect-body");
    box.replaceChildren();
    const entry = model();
    const node = currentNode();
    if (!node) {
      box.append(element("p", "empty", "Select a screen to inspect its context."));
      return;
    }
    const move = entry.byEdge.get(String(state.edge));
    if (move) {
      const section = inspectorSection(edgeLabel(move));
      const heading = section.firstElementChild;
      heading.id = "move-heading";
      heading.tabIndex = -1;
      const source = edgeEndpoint(move, "in", entry);
      const target = edgeEndpoint(move, "out", entry);
      section.append(fields([
        ["Input", move.button], ["Type", kindLabel(moveKind(move))], ["Model move type", move.kind],
        ["From", screenCaption(source) || move.source],
        ["To", screenCaption(target) || move.target], ["Activated row", move.selection?.label],
        ["Pressed row number", Number.isInteger(move.selection?.index) ? move.selection.index + 1 : ""],
        ["Cost", move.cost], ["Return", move.return_context ?? move.return],
        ["Cash before", move.campaign_before?.cash], ["Cash after", move.campaign_after?.cash],
        ["Evidence", typeof move.witnessed === "boolean" ? (move.witnessed ? "Observed" : "Unobserved") : ""],
      ]));
      showRoute(section, move.route, move.checkpoint, undefined, move.route_precision);
      if (Array.isArray(move.form_lines) && move.form_lines.length) {
        dataDetails(section, "Form as displayed", move.form_lines.join("\n"));
      }
      dataDetails(section, "Recorded return check", move.return_probe);
      dataDetails(section, "Transition record", Object.fromEntries(Object.entries(move).filter(
        ([key]) => !["route", "label", "button", "checkpoint", "kind"].includes(key))));
      const routeLinks = element("div", "route-links");
      if (source && source.id !== node.id) routeLinks.append(button("View caller", () => choose(source.id, { edge: move.id, aim: "diagram" })));
      if (target && target.id !== node.id) routeLinks.append(button("View destination", () => choose(target.id, { edge: move.id, aim: "diagram" })));
      section.append(routeLinks);
      box.append(section);
    }
    const objective = entry.goalInputs.get(move?.input ?? node.input);
    if (objective) {
      const journey = inspectorSection("Player goal");
      journey.append(fields([["Goal", objective.goal.title], ["Session", objective.session.number]]));
      journey.append(button("Review goal route", () => {
        state.goalId = objective.goal.id;
        switchView("coverage");
        $("player-goal").focus();
      }));
      box.append(journey);
    }
    const focus = inspectorSection("Screen context");
    focus.append(fields([
      ["Page", node.canonical], ["Domain", words(node.family)], ["Subject", node.subject], ["Reference", node.ref],
      ["Tab", node.tab_labels?.[node.tab] ?? node.tab], ["Leaf", node.leaf],
      ["Highlighted row", Number.isInteger(node.cursor) && node.map_focus == null ? node.cursor + 1 : ""],
      ["Details", node.details],
      ["Paint", node.paint], ["Observed", node.proof ? "Yes" : "No"], ["Source", node.sourcePage.source],
      ["Disposition", words(node.sourcePage.disposition)], ["Source coverage", words(node.sourcePage.coverage)],
      ["Boundary", node.sourcePage.boundary], ["State precision", words(node.precision)],
      ["Visible tabs", node.tab_labels], ["Tab count", node.tabs], ["Leaf count", node.leaves],
      ["Row label", node.options?.find((option) => option.index === node.cursor)?.label
        || (node.map_focus == null ? node.labels?.[node.cursor] : "")],
      ["Caller depth", node.depth], ["Map focus", node.map_focus],
    ]));
    const options = Array.isArray(node.labels) ? node.labels : [];
    if (options.length) {
      const detail = element("details", "evidence-details");
      detail.append(element("summary", "", "Screen labels"));
      const list = element("ul", "trace-steps");
      for (const option of options) list.append(element("li", "", display(option)));
      detail.append(list);
      focus.append(detail);
    }
    showRoute(focus, node.route, node.checkpoint);
    const stateFields = Object.fromEntries(["id", "input", "offset", "anchor", "lens", "code", "arg", "mark",
      "result", "city", "region_focus", "has_bill", "coverage", "raw_page", "map_focus", "focus", "depth", "tab", "cursor",
      "history", "draft", "open_cash", "contextual"].filter((key) => node[key] !== undefined)
      .map((key) => [key, node[key]]));
    dataDetails(focus, "Controller state record", stateFields);
    dataDetails(focus, "Source references", node.sourcePage.source_references);
    dataDetails(focus, "Selection records", node.options);
    const boundaries = (entry.boundaries || []).filter((boundary) => String(boundary.source) === String(node.id));
    if (boundaries.length) dataDetails(focus, "Bounded actions", boundaries);
    box.append(focus);
    const findings = entry.findings.filter((finding) =>
      (finding.nodes || []).some((id) => String(id) === String(node.id)));
    if (findings.length) {
      const issues = inspectorSection("Test findings");
      const list = element("ul", "test-list");
      for (const finding of findings) {
        const item = element("li");
        renderFinding(item, finding, entry);
        list.append(item);
      }
      issues.append(list);
      box.append(issues);
    }
  }

  function statusBadge(status, severity, preferredStyle) {
    const value = display(status || severity);
    const level = value.toLowerCase();
    const style = preferredStyle || (/fail|error|violat|block|unsafe/.test(level) ? "fail"
      : /pass|closed|clear|^observed$/.test(level) ? "observed"
        : /warn|gap|partial|observ|project|uncover/.test(level) ? "warn" : "");
    const label = level === "not-observed" ? "Unobserved" : words(value);
    return element("span", ("badge " + style).trim(), label);
  }

  function goToEdge(edge, entry) {
    const node = edgeEndpoint(edge, "in", entry) || edgeEndpoint(edge, "out", entry);
    choose(node?.id ?? defaultNode(entry)?.id ?? null, { role: entry.build, edge: edge.id, aim: "inspector" });
  }

  function showTrace(parent, edgeIds, entry, title, includeRoutes = false) {
    if (!Array.isArray(edgeIds) || edgeIds.length === 0) return;
    const details = element("details", "evidence-details");
    details.append(element("summary", "", title || "Moves in the witness"));
    const rows = element(includeRoutes ? "ul" : "ol", "trace-steps");
    for (const edgeId of edgeIds) {
      const edge = typeof edgeId === "object" ? edgeId : entry.byEdge.get(String(edgeId));
      if (!edge) {
        rows.append(element("li", "", display(edgeId)));
        continue;
      }
      const row = element("li");
      if (edge.button) row.append(element("kbd", "", display(edge.button)), " ");
      row.append(edgeLabel(edge, entry));
      const source = edgeEndpoint(edge, "in", entry);
      const target = edgeEndpoint(edge, "out", entry);
      if (source || target) row.append(" · " + (screenCaption(source) || "?") + " → " + (screenCaption(target) || "?"));
      if (entry.byEdge.has(String(edge.id))) {
        row.append(button("In map", () => goToEdge(edge, entry)));
      }
      if (includeRoutes) showRoute(row, edge.route, edge.checkpoint, "Input for this move", edge.route_precision);
      rows.append(row);
    }
    details.append(rows);
    parent.append(details);
  }

  function showWitnesses(parent, data, entry) {
    const witnesses = Array.isArray(data.witnesses) ? data.witnesses : [];
    if (data.trace && Array.isArray(data.trace)) showTrace(parent, data.trace, entry, "Trace");
    showRoute(parent, data.route, data.checkpoint);
    const projected = data.status === "projected";
    const moveTitle = projected ? "Moves used by the projection"
      : witnesses.length ? "Moves in the witness" : "Recorded moves · inspect input for each";
    showTrace(parent, data.edges, entry, moveTitle, projected || witnesses.length === 0);
    for (const [index, witness] of witnesses.entries()) {
      if (witness.route !== undefined || witness.checkpoint !== undefined) {
        showRoute(parent, witness.route, witness.checkpoint, "Witness " + (index + 1) + " · native input", witness.precision);
      }
      showTrace(parent, witness.edges ?? witness.trace, entry, "Witness " + (index + 1) + " · moves");
    }
  }

  function contractTitle(id) {
    return contractNames[id] || cases.get(id)?.[0] || words(id);
  }

  function renderConflictingRows(parent, finding, entry) {
    if (!Array.isArray(finding.choices) || !finding.choices.length) return;
    const choices = element("ol", "conflicting-rows");
    for (const choice of finding.choices) {
      const row = element("li");
      const position = Number.isInteger(choice.index) ? "Row " + (choice.index + 1) + " · " : "";
      row.append(element("strong", "", position + (choice.label || finding.caption || "Unlabelled action")));
      const edge = (finding.edges || []).map((id) => entry.byEdge.get(String(id)))
        .find((move) => move?.selection?.index === choice.index);
      const target = edge && edgeEndpoint(edge, "out", entry);
      if (target) row.append(element("span", "", "Opens " + screenCaption(target)));
      const dispatch = [choice.command, choice.action, choice.arg].map(display).filter(Boolean).join(" · ");
      if (dispatch) row.append(element("code", "", dispatch));
      if (edge) {
        const inspect = button("Inspect row", () => goToEdge(edge, entry));
        if (Number.isInteger(choice.index)) inspect.setAttribute("aria-label", "Inspect row " + (choice.index + 1));
        row.append(inspect);
      }
      choices.append(row);
    }
    parent.append(choices);
  }

  function renderProjectionSummary(parent, findings, entry) {
    const groups = findings.map((finding) => entry.projectionRuns.get(finding.id)).filter(Boolean);
    if (!groups.length) return;
    const loops = groups.filter((runs) => runs.some((run) => run.outcome === "forward-round-trip")).length;
    const replays = groups.flat().length;
    const summary = element("section", "projection-summary");
    summary.append(element("h3", "", "Native replay of Plans and Orders"));
    summary.append(element("p", "", [
      number.format(groups.length) + " projected warnings",
      number.format(loops) + " forward loops reproduced",
      number.format(replays) + " individual moves verified",
    ].join(" · ")));
    summary.append(element("p", "", "Both starts were replayed for each warning. Back restored the caller and campaign state stayed unchanged in every replay."));
    parent.append(summary);
  }

  function renderProjectionVerdict(parent, runs) {
    const verdict = element("div", "projection-verdict");
    const reproduced = runs.some((run) => run.outcome === "forward-round-trip");
    verdict.append(element("strong", "", reproduced
      ? "Native replay reproduced a forward loop" : "Native replay did not reproduce a forward loop"));
    verdict.append(element("p", "", "Both opening moves were verified. Back restored the caller and campaign state stayed unchanged."));
    for (const run of runs) {
      const caller = words(run.caller.pointer.page);
      const arrival = words(run.arrival.pointer.page);
      const outcome = run.outcome === "forward-round-trip" ? "Loop reproduced" : "Reverse choice absent";
      showRoute(verdict, run.inputs, run.checkpoint, caller + " → " + arrival + " · " + outcome);
    }
    parent.append(verdict);
  }

  function renderFinding(parent, finding, entry) {
    parent.dataset.findingId = finding.id;
    const label = finding.caption || contractTitle(finding.code || finding.id || "Test finding");
    const title = element("h3", "", label);
    parent.append(title);
    if (finding.status || finding.severity) {
      if (finding.severity) parent.append(statusBadge(finding.severity));
      if (finding.status && finding.status !== finding.severity) parent.append(statusBadge(finding.status));
    }
    const message = display(finding.message || finding.description);
    if (message) parent.append(element("p", "", message));
    if (finding.status === "projected") {
      const runs = entry.projectionRuns.get(finding.id);
      parent.append(element("p", "finding-note",
        "The checker combined recorded moves from separate visits or contexts." +
        (runs ? "" : " Replay the complete route to confirm the finding.")));
      if (runs) renderProjectionVerdict(parent, runs);
    }
    if (finding.disposition || finding.rationale) {
      parent.append(element("p", "finding-note", [words(finding.disposition), finding.rationale].filter(Boolean).join(" · ")));
    }
    if (finding.code === "ambiguous-choice-label") renderConflictingRows(parent, finding, entry);
    showWitnesses(parent, finding, entry);
    for (const id of finding.nodes || []) {
      const node = entry.byNode.get(String(id));
      if (node && node.id !== state.selection && !(finding.edges || []).length) {
        const row = element("p");
        row.append(button(node.title, () => choose(node.id, { role: entry.build, aim: "diagram" })));
        parent.append(row);
      }
    }
  }

  function dataDetails(parent, name, value) {
    if (value === undefined || value === null) return;
    if (Array.isArray(value) && value.length === 0) return;
    if (typeof value === "object" && Object.keys(value).length === 0) return;
    const preference = element("details", "evidence-details");
    preference.append(element("summary", "", name));
    preference.addEventListener("toggle", () => {
      if (preference.open && preference.childElementCount === 1) {
        preference.append(element("pre", "data-block", typeof value === "string" ? value : JSON.stringify(value, null, 2)));
      }
    });
    parent.append(preference);
  }

  function renderCheck(parent, check, entry) {
    const row = element("section", "check-row");
    const title = check.title || contractTitle(check.id);
    row.append(element("h3", "", title || "Check"));
    if (check.id) row.append(element("code", "contract-id", check.id));
    if (check.status || check.verdict || check.result) {
      const status = check.status ?? check.verdict ?? check.result;
      let tone;
      if (status === "found" && check.id === "risk-upkeep-loop") tone = "fail";
      if (status === "found" && check.id === "patrol-quote") tone = "observed";
      row.append(statusBadge(status, undefined, tone));
    }
    if (Number.isInteger(check.checked)) {
      row.append(element("p", "", number.format(check.checked) + " contexts checked"));
    }
    if (Number.isInteger(check.comparable_views_without_quote)) {
      row.append(element("p", "", number.format(check.comparable_views_without_quote) + " comparable views without a quote"));
    }
    if (Array.isArray(check.subjects) && check.subjects.length) {
      row.append(element("p", "", "Evidence subjects · " + display(check.subjects)));
    }
    for (const value of [check.description || check.message, check.summary, check.limitations]) {
      if (display(value)) row.append(element("p", "", display(value)));
    }
    showWitnesses(row, check, entry);
    const handled = new Set(["id", "title", "code", "status", "verdict", "result", "description", "message",
      "summary", "limitations", "witnesses", "route", "checkpoint", "edges", "trace", "checked",
      "comparable_views_without_quote", "subjects"]);
    const supporting = Object.fromEntries(Object.entries(check).filter(([key]) => !handled.has(key)));
    dataDetails(row, "Check details", supporting);
    parent.append(row);
  }

  function caseMatches(item, caseId) {
    const related = {
      "exact-back": ["unsafe-return", "invalid-back", "rail-anchor-cancel", "unsafe-stack-collapse"],
      "wrong-destination": ["invalid-destination", "invalid-selection", "unknown-page"],
    };
    const keys = [caseId, ...(related[caseId] || [])];
    if ([item.id, item.code, item.case, item.case_id, item.check].some((key) => keys.includes(key))) return true;
    return (Array.isArray(item.cases) ? item.cases : []).includes(caseId);
  }

  function panel(title) {
    const section = element("section", "panel");
    const heading = element("div", "panel-title");
    heading.append(element("h2", "", title));
    section.append(heading);
    return section;
  }

  function comparisonRoute(parent, entry, checks, findings) {
    let route;
    let witness;
    if (state.caseId === "risk-upkeep-loop") {
      for (const finding of findings.filter((item) => item.status === "observed")) {
        for (const item of finding.witnesses || []) {
          const moves = (item.edges || []).map((id) => entry.byEdge.get(String(id)));
          if (item.precision === "literal" && Array.isArray(item.route) && moves.length > 1 &&
            moves.every((edge, index) => edge?.witnessed && edge.input === moves[0].input &&
              Array.isArray(edge.route) && edge.route.every((input, step) => input === item.route[step]) &&
              (index === 0 || moves[index - 1].route.length < edge.route.length))) {
            route = moves;
            witness = item;
            break;
          }
        }
        if (route) break;
      }
    }
    if (state.caseId === "patrol-quote") {
      const quotes = checks.flatMap((check) => check.edges || [])
        .map((id) => entry.byEdge.get(String(id)))
        .filter((edge) => edge?.witnessed && edge.kind === "quote" && edgeEndpoint(edge, "out", entry));
      const returnFor = (quote) => (entry.out.get(String(quote.target)) || []).find((edge) =>
        edge.witnessed && edge.kind === "back" && edge.target === quote.source && edge.input === quote.input &&
        Array.isArray(quote.route) && Array.isArray(edge.route) && edge.route.length === quote.route.length + 1 &&
        quote.route.every((input, step) => input === edge.route[step]));
      const quote = quotes.find(returnFor) || quotes[0];
      if (quote) {
        const cancel = returnFor(quote);
        const endpoint = cancel || quote;
        route = cancel ? [quote, cancel] : [quote];
        witness = { route: endpoint.route, checkpoint: endpoint.checkpoint, precision: endpoint.route_precision };
      }
    }
    if (!route) return;
    const example = element("section", "case-journey");
    example.append(element("h3", "", "Controller witness"));
    const flow = element("ol", "case-flow");
    const start = edgeEndpoint(route[0], "in", entry);
    flow.append(element("li", "case-start", [screenCaption(start), display(start?.subject)].filter(Boolean).join(" · ")));
    for (const [index, edge] of route.entries()) {
      const previous = route[index - 1];
      if (previous && edge.route.length - previous.route.length > 1) {
        const reposition = element("li", "case-reposition", "Between these moves ");
        for (const input of witness.route.slice(previous.route.length, edge.route.length - 1)) {
          reposition.append(element("kbd", "", routeItem(input)));
        }
        flow.append(reposition);
      }
      const item = element("li");
      const control = button("", () => goToEdge(edge, entry), "case-link");
      control.append(element("kbd", "", display(edge.button)),
        element("span", "", edgeLabel(edge, entry)),
        element("strong", "", "↓ " + screenCaption(edgeEndpoint(edge, "out", entry))));
      item.append(control);
      flow.append(item);
    }
    example.append(flow);
    showRoute(example, witness.route, witness.checkpoint, "Replay from checkpoint", witness.precision);
    parent.append(example);
  }

  function renderCompare(moveFocus = false) {
    const chooser = $("case-select");
    chooser.replaceChildren();
    for (const [key, [name]] of cases) {
      const choice = button(name, () => {
        state.caseId = key;
        renderCompare(true);
        setLocation();
      });
      choice.id = "case-" + key;
      choice.setAttribute("aria-pressed", String(state.caseId === key));
      chooser.append(choice);
    }
    const content = $("compare-content");
    content.replaceChildren();
    content.append(element("p", "compare-note", cases.get(state.caseId)[1]));
    for (const [role, entry] of Object.entries(models)) {
      const section = panel(labels[role]);
      const hashes = [...new Set(entry.inputs.map((input) => input.rom_sha256).filter(Boolean))];
      if (hashes.length) {
        const caption = hashes.length === 1 ? "ROM " + hashes[0].slice(0, 12) : number.format(hashes.length) + " ROM identities";
        const identity = element("code", "total", caption);
        identity.title = hashes.join(", ");
        section.querySelector(".panel-title").append(identity);
      }
      const body = element("div", "comparison-body");
      const checks = entry.checks.filter((check) => caseMatches(check, state.caseId));
      const findings = entry.findings.filter((finding) => caseMatches(finding, state.caseId));
      renderProjectionSummary(body, findings, entry);
      for (const check of checks) renderCheck(body, check, entry);
      comparisonRoute(body, entry, checks, findings);
      if (findings.length) {
        const list = element("ol", "test-list");
        for (const finding of findings) {
          const item = element("li");
          renderFinding(item, finding, entry);
          list.append(item);
        }
        body.append(list);
      }
      if (!findings.length && checks.length && !checks.some((check) => check.status || check.verdict || check.result)) {
        body.append(element("p", "result-count", "0 findings in the supplied evidence."));
      } else if (!checks.length && !findings.length) {
        body.append(element("p", "", "This evidence contains no result for the selected case."));
      }
      section.append(body);
      content.append(section);
    }
    if (moveFocus) $("case-" + state.caseId)?.focus();
  }

  function coverageMetric(value, label) {
    const metric = element("div", "metric");
    metric.append(element("strong", "", number.format(value)), element("span", "", label));
    return metric;
  }

  function coverageCounts(parent, title, values) {
    if (!values || !Object.keys(values).length) return;
    const section = inspectorSection(title);
    const entries = Object.entries(values).map(([key, value]) => [
      key === "not-witnessed" ? "Unobserved" : words(key),
      typeof value === "number" ? number.format(value) : value,
    ]);
    section.append(fields(entries));
    parent.append(section);
  }

  function renderGoalSession(session, entry) {
    const { input, edges } = session;
    const sessionBox = element("details", "evidence-details goal-session");
    const caption = "Session " + session.number + " · " + number.format(edges.length) + " witnessed moves";
    sessionBox.append(element("summary", "", caption));
    sessionBox.addEventListener("toggle", () => {
      if (!sessionBox.open || sessionBox.childElementCount > 1) return;
      if (!edges.length) {
        sessionBox.append(element("div", "", "0 witnessed moves in this session."));
        return;
      }
      const continuous = edges.every((edge, index) => edge.route_precision === "literal"
        && Array.isArray(edge.route) && edge.route.length === index + 1
        && (index === 0 || edges[index - 1].route.every((step, position) => step === edge.route[position])));
      if (continuous) {
        showRoute(sessionBox, edges[edges.length - 1].route, input.checkpoint, "Replay the full session", "literal");
      }
      showTrace(sessionBox, edges.map((edge) => edge.id), entry,
        continuous ? "Recorded controller steps" : "Recorded moves · inspect input for each", !continuous);
      dataDetails(sessionBox, "Session evidence record", fieldsForSession(input));
    });
    return sessionBox;
  }

  function fieldsForSession(input) {
    const { journey, report_sha256, journal, journal_sha256, rom_sha256 } = input;
    return { journey, report_sha256, journal, journal_sha256, rom_sha256 };
  }

  function renderGoalDetail(entry) {
    const box = $("goal-detail");
    box.replaceChildren();
    const goal = entry.goals.get(state.goalId);
    if (!goal) return;
    const moves = goal.sessions.reduce((sum, session) => sum + session.edges.length, 0);
    box.append(element("p", "goal-counts", [
      [goal.pages.size, "screen"], [goal.states, "observed state"], [goal.sessions.length, "session"], [moves, "witnessed move"],
    ].map(([count, label]) => number.format(count) + " " + label + (count === 1 ? "" : "s")).join(" · ")));
    const pages = element("details", "evidence-details goal-screens");
    pages.append(element("summary", "", "Screens reached · " + number.format(goal.pages.size)));
    const names = [...goal.pages.values()].sort((first, second) => collator.compare(screenCaption(first), screenCaption(second)));
    const screenList = element("ul", "goal-screen-list");
    for (const node of names) {
      const item = element("li");
      item.append(button(screenCaption(node), () => choose(node.id, { aim: "diagram" })));
      screenList.append(item);
    }
    pages.append(screenList);
    box.append(pages);
    for (const session of goal.sessions) box.append(renderGoalSession(session, entry));
  }

  function renderGoalMatrix(entry) {
    const box = $("goal-matrix");
    box.replaceChildren(element("h3", "", "Evidence for active menu families"));
    box.append(element("p", "",
      "Counts show distinct active source menu pages. A page may appear in several columns. Opening a screen records that visit. Choice coverage counts evidence for the listed commands."));
    const table = element("table", "coverage-table goal-table");
    table.setAttribute("aria-label", "Evidence for active menu families");
    const head = element("thead");
    const header = element("tr");
    for (const name of ["Family", "Player goals", "Route checks", "Exploration"]) {
      const cell = element("th", "", name);
      cell.scope = "col";
      header.append(cell);
    }
    head.append(header);
    table.append(head);
    const familyPages = new Map();
    for (const page of entry.inventory.filter((item) => item.disposition === "menu")) {
      indexAdd(familyPages, page.family || "Unclassified", page.page);
    }
    const rows = element("tbody");
    const order = [...familyPages.keys()].sort((first, second) => collator.compare(first, second));
    for (const family of order) {
      const row = element("tr");
      const title = element("th", "", words(family));
      title.scope = "row";
      row.append(title);
      const pages = familyPages.get(family);
      for (const mode of ["goal", "route", "exploration"]) {
        const count = pages.filter((page) => entry.activePageEvidence.get(page)?.has(mode)).length;
        row.append(element("td", "", number.format(count)));
      }
      rows.append(row);
    }
    table.append(rows);
    box.append(table);
  }

  function renderGoals(entry) {
    const hide = !entry.goals.size;
    $("goal-panel").hidden = hide;
    if (hide) return;
    const goals = [...entry.goals.values()].sort((first, second) => collator.compare(first.title, second.title));
    if (!entry.goals.has(state.goalId)) state.goalId = goals[0].id;
    const select = $("player-goal");
    select.replaceChildren(...goals.map((goal) => {
      const option = element("option", "", goal.title);
      option.value = goal.id;
      return option;
    }));
    select.value = state.goalId;
    const sessions = goals.reduce((sum, goal) => sum + goal.sessions.length, 0);
    $("goals-count").textContent = number.format(goals.length) + " goals · " + number.format(sessions) + " sessions";
    renderGoalDetail(entry);
    renderGoalMatrix(entry);
  }

  function renderCoverage() {
    const entry = model();
    renderGoals(entry);
    const states = entry.nodes.filter((node) => !node.atlasSource);
    const observed = states.filter((node) => node.proof);
    const observedPages = new Set(observed.map((node) => String(node.page)));
    const reached = entry.inventory.filter((page) => observedPages.has(String(page.page))).length;
    const unreached = entry.inventory.filter((page) => !observedPages.has(String(page.page)));
    const boundaries = unreached.filter((page) => page.coverage === "declared-boundary");
    const moveTypes = {};
    let witnessed = 0;
    for (const edge of entry.edges) {
      const type = kindLabel(moveKind(edge));
      moveTypes[type] = (moveTypes[type] || 0) + 1;
      if (edge.witnessed === true) witnessed += 1;
    }
    $("coverage-summary").replaceChildren(
      coverageMetric(reached, "Source pages reached"),
      coverageMetric(boundaries.length, "Declared boundaries unreached"),
      coverageMetric(observed.length, "Controller states observed"),
      coverageMetric(witnessed, "Controller moves witnessed"),
    );
    const content = $("coverage-content");
    content.replaceChildren();
    const inventory = panel("Source inventory by domain");
    const inventoryBody = element("div", "coverage-body");
    inventoryBody.append(element("p", "",
      number.format(entry.inventory.length) + " source pages. One page can have many controller states."));
    if (boundaries.length) {
      inventoryBody.append(element("p", "", "Unreached declared boundaries · " +
        boundaries.map((page) => page.title || words(page.page)).join(", ")));
    }
    if (unreached.length > boundaries.length) {
      inventoryBody.append(element("p", "", number.format(unreached.length - boundaries.length) +
        " other source pages lack an observed state."));
    }
    if (states.length > observed.length || entry.edges.length > witnessed) {
      inventoryBody.append(element("p", "", "The model includes " + number.format(states.length) +
        " controller states and " + number.format(entry.edges.length) + " controller moves in total."));
    }
    const table = element("table", "coverage-table");
    table.setAttribute("aria-label", "Source inventory by domain");
    const head = element("thead");
    const header = element("tr");
    for (const label of ["Domain", "Observed", "Source entries"]) {
      const cell = element("th", "", label);
      cell.scope = "col";
      header.append(cell);
    }
    head.append(header);
    table.append(head);
    const rows = element("tbody");
    const groups = new Map();
    for (const page of entry.inventory) indexAdd(groups, String(page.family || "Unclassified"), page);
    for (const family of [...groups.keys()].sort((first, second) => collator.compare(first, second))) {
      const group = groups.get(family);
      const seen = group.filter((page) => observedPages.has(String(page.page))).length;
      const row = element("tr");
      const domain = element("th");
      domain.scope = "row";
      domain.append(button(words(family), () => {
        Object.assign(filters, { query: "", family, proof: "", kind: "" });
        switchView("map");
      }));
      row.append(domain, element("td", "", number.format(seen)), element("td", "", number.format(group.length)));
      rows.append(row);
    }
    table.append(rows);
    inventoryBody.append(table);
    const coverage = entry.coverage || {};
    coverageCounts(inventoryBody, "Source page status", coverage.pages_by_status);
    coverageCounts(inventoryBody, "Choice coverage", coverage.choices);
    const types = Object.fromEntries(Object.entries(moveTypes).sort(([a], [b]) => collator.compare(a, b)));
    coverageCounts(inventoryBody, "Controller move types", types);
    if (Array.isArray(coverage.limits) && coverage.limits.length) {
      const limitations = inspectorSection("Coverage limits");
      const items = element("ul", "trace-steps");
      for (const limit of coverage.limits) items.append(element("li", "", limit));
      limitations.append(items);
      inventoryBody.append(limitations);
    }
    dataDetails(inventoryBody, "Model coverage and declared limitations", entry.coverage);
    dataDetails(inventoryBody, "Input checkpoints and ROM identities", entry.inputs);
    dataDetails(inventoryBody, "Other model limitations", entry.limitations);
    dataDetails(inventoryBody, "Controller boundaries", entry.boundaries);
    dataDetails(inventoryBody, "Adjacent controller states", entry.controller_declarations);
    dataDetails(inventoryBody, "Declared adjacent controller transitions", entry.controller_transitions);
    dataDetails(inventoryBody, "Forward component analysis", entry.cycles);
    inventory.append(inventoryBody);
    content.append(inventory);
    const checks = panel("Model checks and findings");
    const checkBody = element("div", "coverage-body");
    renderProjectionSummary(checkBody, entry.findings, entry);
    coverageCounts(checkBody, "Executed contracts", coverage.contract_checks);
    if (!entry.checks.length) checkBody.append(element("p", "", "The model lists no checks."));
    for (const check of entry.checks) renderCheck(checkBody, check, entry);
    const findings = element("details", "evidence-details");
    findings.append(element("summary", "", number.format(entry.findings.length) + " recorded findings"));
    const results = element("ol", "test-list");
    findings.addEventListener("toggle", () => {
      if (!findings.open || results.childElementCount) return;
      for (const finding of entry.findings) {
        const item = element("li");
        renderFinding(item, finding, entry);
        results.append(item);
      }
    });
    findings.append(results);
    checkBody.append(findings);
    checks.append(checkBody);
    content.append(checks);
  }

  function clearScreenFilters() {
    Object.assign(filters, { query: "", family: "", proof: "" });
    updateOptions();
    renderCatalogue(true, true);
    renderDomain();
    $("search").focus();
    $("live").textContent = "Screen filters cleared.";
  }

  function install() {
    $("clear-screen-filters").addEventListener("click", clearScreenFilters);
    $("player-goal").addEventListener("change", () => {
      state.goalId = $("player-goal").value;
      renderGoalDetail(model());
      setLocation();
    });
    $("search").addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;
      const firstGroup = $("screen-list").querySelector("details");
      if (!firstGroup) return;
      event.preventDefault();
      firstGroup.open = true;
      firstGroup.querySelector("summary").focus();
    });
    $("atlas-back").addEventListener("click", () => traverse(-1));
    $("atlas-forward").addEventListener("click", () => traverse(1));
    for (const control of document.querySelectorAll("[data-view]")) {
      control.addEventListener("click", () => switchView(control.dataset.view));
    }
    for (const control of document.querySelectorAll('input[name="build"]')) {
      control.addEventListener("change", () => {
        if (control.checked) switchBuild(control.value);
      });
    }
    for (const [id, key] of [["search", "query"], ["family", "family"], ["observed", "proof"], ["kind", "kind"]]) {
      const control = $(id);
      control.addEventListener(id === "search" ? "input" : "change", () => {
        filters[key] = control.value;
        if (id === "kind") {
          expandedLegs.clear();
          renderDomain();
          renderDiagram();
        } else {
          renderCatalogue(false, true);
          if (id === "family") renderDomain();
          $("live").textContent = $("catalogue-count").textContent + " match the screen filters.";
        }
      });
    }
  }

  try {
    const compressed = Uint8Array.from(atob($("atlas-data").textContent), (byte) => byte.charCodeAt(0));
    const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip"));
    const data = await new Response(stream).json();
    models = {
      signed: readModel(data.signed, data.goal_titles),
      candidate: readModel(data.candidate, data.goal_titles, data.projections),
    };
    const initial = new URLSearchParams(location.hash.slice(1));
    if (Object.hasOwn(models, initial.get("build"))) state.role = initial.get("build");
    if (Object.hasOwn(headings, initial.get("view"))) state.view = initial.get("view");
    if (cases.has(initial.get("case"))) state.caseId = initial.get("case");
    if (model().goals.has(initial.get("goal"))) state.goalId = initial.get("goal");
    state.selection = (model().byNode.get(initial.get("screen")) || defaultNode(model()))?.id ?? null;
    state.edge = model().byEdge.get(initial.get("move"))?.id ?? null;
    remember();
    install();
    renderView();
  } catch (error) {
    $("fault").hidden = false;
    $("fault").textContent = "The controller model could not be loaded. " + error.message;
    throw error;
  }
})();
