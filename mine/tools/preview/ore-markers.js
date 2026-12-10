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
  const interactionMenuRows = [0, 11, 11, 7, 10, 16, 6, 6, 6];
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
    const { source, tier } = load;
    switch (id) {
    case "drill": {
      const machine = snapshot.machines[source.slot];
      if (machine && drillKinds.includes(machine.kind) && machine.tier === tier &&
          machine.x === source.x && machine.y === source.y) return machine;
      break;
    }
    case "cart":
      return snapshot.carts.find(cart => cart.y === source.y && cart.tier === tier &&
        cart.target === source.slot && cart.load > 0);
    case "lift":
      return { x: shaftX, y: snapshot.lift.y };
    case "crane":
      return { x: craneHookX, y: surfaceY };
    case "truck":
      return { x: truckX, y: surfaceY };
    }
  }

  function hasViewport(display, ui) {
    // Match the viewport queued by ui_menu_rows() against the rendered one.
    // Both registers matter when a return to surface wraps SCY to the same value.
    let menuRows = interactionMenuRows[ui.interaction];
    if (ui.mode === 2) menuRows = 7;
    if (ui.mode >= 3) menuRows = 6;
    return display && display.scrollY === (ui.scroll % ringRows) * tileSize &&
      display.windowX === 7 && (display.lcdControl & 0xe6) === 0xe2 &&
      display.windowY === fieldHeight - menuRows * tileSize;
  }

  function spritePosition(id, x, y, display) {
    return display.sprites.find(sprite => {
      if (!spriteTiles[id].includes(sprite.tile)) return false;
      // A cart has one instance per gallery row. The only shaft lift can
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
    if (y + tileSize > display.windowY) return `${nameAndQuantity} · behind the cartridge menu`;

    const intermediate = view.step?.sharedFrame && view.step.edge?.to === id;
    // The drill foundation and crane hook remain visible when the sprite is
    // culled or the last LCD image predates a cargo update.
    const fixedSite = id === "drill" || id === "crane";
    if (!sprite && !intermediate && !fixedSite) return `${nameAndQuantity} · waiting for the mine view`;

    markers.push({
      id, x, y, worldX: x / tileSize, worldY: y / tileSize + ui.scroll,
      quantity: stage.quantity, quantityMax: stage.quantityMax, amount, uncertain,
      presentation: sprite ? "sprite" : "site",
      labelSide: id === "truck" || x < screenWidth / 2 ? "right" : "left",
      labelRow: y === 0 ? "top" : y + tileSize === display.windowY ? "bottom" : "center",
    });
    if (sprite) return nameAndQuantity;
    return `${nameAndQuantity} · ${intermediate ? "shared frame at the machine site" : "machine site"}`;
  }

  function project(view) {
    const markers = [];
    const { snapshot } = view;
    const windowY = snapshot?.display?.windowY ?? fieldHeight;
    let description = "";
    if (view.status === "lost" || view.status === "offline" || (view.status === "tracking" && !snapshot)) {
      description = "Ore location unavailable.";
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
    return { markers, description, windowY };
  }

  function attach(document, window) {
    const overlay = document.getElementById("ore-overlay");
    const location = document.getElementById("ore-location");
    let lastMap;
    window.addEventListener("mine:freight", event => {
      const { markers, description, windowY } = project(event.detail);
      if (location.textContent !== description) location.textContent = description;
      location.hidden = !description;

      const map = JSON.stringify([windowY, markers]);
      if (map === lastMap) return;
      lastMap = map;
      overlay.style.clipPath = `inset(0 0 ${(screenHeight - windowY) * 100 / screenHeight}% 0)`;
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
