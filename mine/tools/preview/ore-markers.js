"use strict";

(() => {
  // Native geometry and tiles from render.c, hal.c, world.h and art_assets.h.
  const tileSize = 8;
  const screenWidth = 160;
  const screenHeight = 144;
  const fieldHeight = 128;
  const ringRows = 32;
  const surfaceY = 4;
  const shaftX = 10;
  const craneHookX = 15;
  const truckX = 16;
  const drillKinds = [1, 6];
  const spriteTiles = {
    drill: [4, 5, 6, 7],
    cart: [8, 9, 10],
    lift: [11, 13, 34],
    crane: [29],
    truck: [32],
  };
  const names = {
    drill: "Source drill", cart: "Gallery cart", lift: "Shaft lift",
    crane: "Crane hook", truck: "Truck",
  };

  function worldPosition(id, snapshot, load) {
    const { source, tier, cartSlot } = load;
    switch (id) {
    case "drill": {
      const machine = snapshot.machines[source.slot];
      if (machine && drillKinds.includes(machine.kind) && machine.tier === tier &&
          machine.x === source.x && machine.y === source.y) return machine;
      break;
    }
    case "cart": {
      const cart = snapshot.carts[cartSlot];
      if (cart?.y === source.y && cart.tier === tier && cart.target === source.slot && cart.load > 0) return cart;
      break;
    }
    case "lift":
      return { x: shaftX, y: snapshot.lift.y };
    case "crane":
      return { x: craneHookX, y: surfaceY };
    case "truck":
      return { x: truckX, y: surfaceY };
    }
  }

  function hasViewport(display, ui) {
    // The raw row distinguishes two ring positions that have the same SCY.
    // Older cartridges instead pair the moving WY register with their requested SCY.
    return display && display.scrollY === (ui.scroll % ringRows) * tileSize &&
      (display.viewScroll == null || display.viewScroll === ui.scroll) &&
      display.windowX === 7 && (display.lcdControl & 0xe6) === 0xe2 &&
      Number.isInteger(display.expectedWindowY) && display.windowY === display.expectedWindowY;
  }

  function spritePosition(id, x, y, display) {
    return display.sprites.find(sprite => {
      if (!spriteTiles[id].includes(sprite.tile)) return false;
      // Freight dispatch allows at most one active cart per row. The lift may
      // still be drawn on its preceding row while its new position is in RAM.
      if (id === "cart") return sprite.y === y;
      if (id === "lift") return sprite.x === x;
      return sprite.x === x && sprite.y === y;
    });
  }

  function locate(stage, view, snapshot, markers) {
    const id = stage.id;
    const amount = stage.quantity === stage.quantityMax
      ? String(stage.quantity)
      : `${stage.quantity}–${stage.quantityMax}`;
    const uncertain = stage.state === "unknown";
    const nameAndQuantity = `${names[id]} · ${amount} ore${uncertain ? " (uncertain)" : ""}`;
    const position = worldPosition(id, snapshot, view.load);
    if (!position) return `${nameAndQuantity} · location unavailable`;

    const { display, ui } = snapshot;
    if (!hasViewport(display, ui)) return `${nameAndQuantity} · waiting for the mine view`;

    const proposed = { x: position.x * tileSize, y: (position.y - ui.scroll) * tileSize };
    const sprite = spritePosition(id, proposed.x, proposed.y, display);
    const { x, y } = sprite ?? proposed;
    if (y < 0) return `${nameAndQuantity} · above the view`;
    if (y >= fieldHeight) return `${nameAndQuantity} · below the view`;
    const panel = display.panel;
    const bottom = y + tileSize;
    const right = x + tileSize;
    if (bottom > display.windowY || (panel && x >= panel.left && right <= panel.right &&
        y >= panel.top && bottom <= panel.bottom)) {
      return `${nameAndQuantity} · behind the cartridge menu`;
    }

    const intermediate = view.step?.sharedFrame && view.step.edge?.to === id;
    // The drill foundation and crane hook remain visible when the sprite is
    // culled or the last LCD image predates a cargo update.
    const fixedSite = id === "drill" || id === "crane";
    if (!sprite && !intermediate && !fixedSite) return `${nameAndQuantity} · waiting for the mine view`;

    let labelSide = id === "truck" || x < screenWidth / 2 ? "right" : "left";
    let labelRow = y === 0 ? "top" : bottom === display.windowY ? "bottom" : "center";
    if (panel) {
      if (bottom === panel.top) labelRow = "bottom";
      if (y === panel.bottom) labelRow = "top";
      if (y < panel.bottom && bottom > panel.top) {
        if (right === panel.left) labelSide = x === 0 ? "hidden" : "left";
        if (x === panel.right) labelSide = right === screenWidth ? "hidden" : "right";
      }
    }
    markers.push({
      id, x, y, worldX: x / tileSize, worldY: y / tileSize + ui.scroll,
      quantity: stage.quantity, quantityMax: stage.quantityMax, amount, uncertain,
      presentation: sprite ? "sprite" : "site",
      labelSide, labelRow,
    });
    if (sprite) return nameAndQuantity;
    return `${nameAndQuantity} · ${intermediate ? "shared frame at the machine site" : "machine site"}`;
  }

  function project(view) {
    const markers = [];
    const { snapshot } = view;
    const windowY = snapshot?.display?.windowY ?? fieldHeight;
    const panel = snapshot?.display?.panel ?? null;
    let description = "";
    if (view.status === "lost" || view.status === "offline" || (view.status === "tracking" && !snapshot)) {
      description = "Ore location unavailable.";
    } else if (snapshot?.codex) {
      return { markers, description, windowY: 0, panel: null };
    } else if (view.status === "complete") {
      description = `All ${view.load.quantity} ore sold.`;
    } else if (view.status === "tracking") {
      const locations = [];
      for (const stage of view.stages) {
        if (Object.hasOwn(names, stage.id) && stage.quantityMax > 0 &&
            ["active", "split", "unknown"].includes(stage.state)) {
          locations.push(locate(stage, view, snapshot, markers));
        }
      }
      description = locations.join(". ");
      if (description) description += ".";
    }
    return { markers, description, windowY, panel };
  }

  function clipPath(windowY, panel) {
    const field = windowY * 100 / screenHeight;
    if (!panel) return `inset(0 0 ${(screenHeight - windowY) * 100 / screenHeight}% 0)`;
    const left = `${panel.left * 100 / screenWidth}%`;
    const right = `${panel.right * 100 / screenWidth}%`;
    const top = `${panel.top * 100 / screenHeight}%`;
    const bottom = `${panel.bottom * 100 / screenHeight}%`;
    // The second loop cuts the cartridge panel out of the visible field.
    return `polygon(evenodd, 0 0, 100% 0, 100% ${field}%, 0 ${field}%, 0 0, ` +
      `${left} ${top}, ${right} ${top}, ${right} ${bottom}, ${left} ${bottom}, ${left} ${top})`;
  }

  function attach(document, window) {
    const overlay = document.getElementById("ore-overlay");
    const location = document.getElementById("ore-location");
    let lastMap;
    window.addEventListener("mine:freight", event => {
      const { markers, description, windowY, panel } = project(event.detail);
      if (location.textContent !== description) location.textContent = description;
      location.hidden = !description;

      const clip = clipPath(windowY, panel);
      const map = JSON.stringify([clip, markers]);
      if (map === lastMap) return;
      lastMap = map;
      overlay.style.clipPath = clip;
      overlay.replaceChildren(...markers.map(marker => {
        const node = document.createElement("span");
        node.className = "ore-marker";
        node.style.left = `${marker.x * 100 / screenWidth}%`;
        node.style.top = `${marker.y * 100 / screenHeight}%`;
        Object.assign(node.dataset, {
          holder: marker.id, quantity: marker.quantity, quantityMax: marker.quantityMax,
          x: marker.x, y: marker.y, worldX: marker.worldX, worldY: marker.worldY,
          state: marker.uncertain ? "uncertain" : "certain", presentation: marker.presentation,
          side: marker.labelSide, row: marker.labelRow,
        });
        const label = document.createElement("span");
        label.className = "ore-marker-amount";
        label.textContent = marker.amount;
        node.append(label);
        return node;
      }));
    });
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { project, attach };
  if (typeof window !== "undefined") attach(document, window);
})();
