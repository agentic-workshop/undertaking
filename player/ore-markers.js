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
  // Detail tile numbers are allocated dynamically; the renderer records the
  // original object role beside each presented OAM slot.
  const detailRoles = {
    drill: [4, 5, 6, 7, 41],
    cart: [9, 10],
    lift: [13],
    crane: [29],
    truck: [32, 33],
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
    if (!display || display.windowX !== 7 || (display.lcdControl & 0xe6) !== 0xe2 ||
        !Number.isInteger(display.expectedWindowY) || display.windowY !== display.expectedWindowY) return false;
    const { zoom } = display;
    if (zoom) {
      return zoom.field && zoom.hudVisible && display.scrollX === (zoom.cameraX & 0xff) &&
        display.scrollY === (zoom.cameraY & 0xff);
    }
    return display.scrollY === (ui.scroll % ringRows) * tileSize &&
      (display.viewScroll == null || display.viewScroll === ui.scroll);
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

  function detailSpritePosition(id, position, display) {
    const { cameraX, cameraY, cellPixels, field } = display.zoom;
    const { panel } = display;
    const centerX = (position.x + 0.5) * cellPixels;
    const centerY = (position.y + 0.5) * cellPixels;
    let nearest;
    let nearestDistance = Infinity;
    for (const sprite of display.sprites) {
      if (!detailRoles[id].includes(sprite.role)) continue;
      const screenX = sprite.x + tileSize / 2;
      const screenY = sprite.y + tileSize / 2;
      if (screenX < field.left || screenX >= field.right || screenY < field.top || screenY >= field.bottom ||
          (panel && screenX >= panel.left && screenX < panel.right &&
            screenY >= panel.top && screenY < panel.bottom)) continue;
      const x = screenX + cameraX;
      const y = screenY + cameraY;
      const dx = Math.abs(Math.floor(x / cellPixels) - position.x);
      const dy = Math.abs(Math.floor(y / cellPixels) - position.y);
      // The cart owns its row and the lift owns its shaft. The preceding cell
      // can still be visible when the simulation position has just advanced.
      const sameHolder = (dx === 0 && dy === 0) || (id === "cart" && dx === 1 && dy === 0) ||
        (id === "lift" && dx === 0 && dy === 1);
      if (!sameHolder) continue;
      const distance = (dx + dy) * cellPixels + Math.abs(x - centerX) + Math.abs(y - centerY);
      // A composed sprite has several entries with the same role. Resolve
      // equally close pieces by screen position so OAM order cannot move the marker.
      if (distance < nearestDistance || (distance === nearestDistance &&
          (sprite.y < nearest.y || (sprite.y === nearest.y && sprite.x < nearest.x)))) {
        nearest = sprite;
        nearestDistance = distance;
      }
    }
    return nearest;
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

    const { zoom } = display;
    const cellPixels = zoom?.cellPixels ?? tileSize;
    const cameraX = zoom?.cameraX ?? 0;
    const cameraY = zoom?.cameraY ?? ui.scroll * tileSize;
    const offset = (cellPixels - tileSize) / 2;
    const proposed = { x: position.x * cellPixels - cameraX + offset, y: position.y * cellPixels - cameraY + offset };
    const detail = zoom?.scale === 3;
    const sprite = detail ? detailSpritePosition(id, position, display) : spritePosition(id, proposed.x, proposed.y, display);
    const { x, y } = sprite ?? proposed;
    const anchorX = x + tileSize / 2;
    const anchorY = y + tileSize / 2;
    const fieldY = zoom ? anchorY : y;
    if (fieldY < (zoom?.field.top ?? 0)) return `${nameAndQuantity} · above the view`;
    if (fieldY >= (zoom?.field.bottom ?? fieldHeight)) return `${nameAndQuantity} · below the view`;
    if (zoom && (anchorX < zoom.field.left || anchorX >= zoom.field.right)) {
      return `${nameAndQuantity} · outside the view`;
    }
    const panel = display.panel;
    const bottom = y + tileSize;
    const right = x + tileSize;
    const behindPanel = panel && (zoom ? anchorX >= panel.left && anchorX < panel.right &&
      anchorY >= panel.top && anchorY < panel.bottom :
      x >= panel.left && right <= panel.right && y >= panel.top && bottom <= panel.bottom);
    if ((zoom ? anchorY >= display.windowY : bottom > display.windowY) || behindPanel) {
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
      id, x, y, worldX: Math.floor((anchorX + cameraX) / cellPixels), worldY: Math.floor((anchorY + cameraY) / cellPixels),
      quantity: stage.quantity, quantityMax: stage.quantityMax, amount, uncertain,
      presentation: sprite ? "sprite" : "site",
      ...(sprite?.slot !== undefined && { spriteSlot: sprite.slot }),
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
          ...(marker.spriteSlot !== undefined && { spriteSlot: marker.spriteSlot }),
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
