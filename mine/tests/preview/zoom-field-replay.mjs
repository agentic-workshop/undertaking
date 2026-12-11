import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { launchPreview, withReplay, zoomReplay } from "./live-replay.mjs";

const width = 160;
const fieldHeight = 128;
const cell = 24;
const fieldPixels = width * fieldHeight;
const responseBudget = 6;
const panBudget = 8;
const subsurfaceTop = 48;
const canvas = replay => replay.document.getElementById("mainCanvas");
const site = ({ ui }) => [ui.x, ui.y];
const camera = ({ display: { zoom } }) => [zoom.cameraX, zoom.cameraY];
const same = (a, b) => a[0] === b?.[0] && a[1] === b?.[1];
const clamp = (value, max) => Math.max(0, Math.min(value, max));
const pixels = ({ framebuffer }) => new Uint32Array(framebuffer.buffer, framebuffer.byteOffset, framebuffer.length / 4);
const reticleArt = new URL("../../assets/zoom/interface.json", import.meta.url);
const { pixels: reticleRows } = JSON.parse(readFileSync(reticleArt)).roles.reticle;

function reticleInk(replay) {
  const sample = replay.current();
  const [x, y] = site(sample).map((value, i) => value * cell - camera(sample)[i]);
  assert(x >= 0 && y >= 0 && x + cell <= width && y + cell <= fieldHeight);
  const frame = pixels(canvas(replay));
  const shades = new Map();
  const ink = [];
  for (const [dy, row] of reticleRows.entries()) {
    for (const [dx, shade] of Array.from(row).entries()) {
      if (shade === ".") continue;
      const colour = frame[(y + dy) * width + x + dx];
      if (shades.has(shade)) assert.equal(colour, shades.get(shade), "the starting reticle has missing or unexpected ink");
      shades.set(shade, colour);
      ink.push([dx, dy, colour]);
    }
  }
  assert.equal(new Set(shades.values()).size, shades.size, "reticle pigments must be distinct on the canvas");
  return ink;
}

function showsReticle(frame, ink, position, scroll, leanY = 0) {
  const [x, y] = position.map((value, i) => value * cell - scroll[i]);
  return x >= 0 && y >= 0 && x + cell <= width && y + cell <= fieldHeight &&
    ink.every(([dx, dy, colour]) => {
      // Each reserved 8px corner can lean up to the viewport's edge.
      const cornerY = clamp(y + (dy & ~7) + leanY, fieldHeight - 8);
      return frame[(cornerY + (dy & 7)) * width + x + dx] === colour;
    });
}

function terrainOverlap(before, after, shift) {
  const height = fieldHeight - shift;
  let field = 0;
  let subsurface = 0;
  for (let y = 0; y < height; ++y) {
    for (let x = 0; x < width; ++x) {
      if (before[(y + shift) * width + x] !== after[y * width + x]) continue;
      ++field;
      if (y >= subsurfaceTop) ++subsurface;
    }
  }
  return { field: field / (width * height), subsurface: subsurface / (width * (height - subsurfaceTop)) };
}

const tap = (replay, key, condition, description) => replay.tap(key, condition, description, 120);
async function enterMine(replay) {
  await tap(replay, "z", ({ ui }) => ui.mode === 1, "start a fresh shift");
}

async function selectZoom(replay) {
  await tap(replay, "Shift", ({ ui }) => ui.interaction === 9, "open the Mine Office");
  await tap(replay, "ArrowUp", ({ ui }) => ui.selection === 2, "select Return to Surface");
  await tap(replay, "ArrowDown", ({ ui }) => ui.selection === 3, "select 3× view");
}

async function move(replay, axis, destination) {
  const current = () => replay.current().ui[axis];
  const delta = Math.sign(destination - current());
  const key = axis === "x" ? (delta > 0 ? "ArrowRight" : "ArrowLeft") : (delta > 0 ? "ArrowDown" : "ArrowUp");
  while (current() !== destination) {
    const expected = current() + delta;
    await tap(replay, key, ({ ui }) => ui[axis] === expected, `move ${axis} to ${expected}`);
  }
}

async function observe(replay, name, keys, pressed, released, ink = null, destination = null) {
  const start = replay.emulator.ticks;
  const frames = [];
  let initialPixels;
  const capture = offset => {
    const raw = canvas(replay).framebuffer;
    assert.equal(raw.length, width * 144 * 4);
    const frame = pixels(canvas(replay));
    const sample = replay.current();
    const observedSite = site(sample);
    const observedCamera = camera(sample);
    const terrainSha256 = replay.digest(raw.subarray(0, width * 40 * 4));
    const before = frames[0];
    let westPanEvidence;
    if (destination) {
      initialPixels ??= frame.slice(0, fieldPixels);
      const retained = terrainOverlap(initialPixels, frame, 0);
      const advanced = terrainOverlap(initialPixels, frame, destination.camera[1] - (before?.observedCamera ?? observedCamera)[1]);
      // The emulator can publish the LCD image before the bridge has a settled sample.
      const overlap = retained.field >= advanced.field ? retained : advanced;
      westPanEvidence = {
        overlap,
        // The old and new reticles project to the same LCD point in this pan.
        // Require the moved terrain as well as all four corners.
        destinationVisible: Boolean(before && advanced.field > retained.field && terrainSha256 !== before.terrainSha256 &&
          advanced.field >= 0.80 && advanced.subsurface >= 0.90 &&
          showsReticle(frame, ink, destination.site, destination.camera)),
        destinationReadback: same(observedSite, destination.site) && same(observedCamera, destination.camera),
        directionCueVisible: Boolean(before && retained.field >= 0.80 && retained.subsurface >= 0.90 &&
          terrainSha256 === before.terrainSha256 && showsReticle(frame, ink, before.observedSite, before.observedCamera, 4)),
      };
    }
    frames.push({
      offset, clocks: replay.emulator.ticks - start, tick: sample.mine.tick, scale: sample.display.zoom.scale,
      fieldColours: new Set(frame.subarray(0, fieldPixels)).size,
      hudColours: new Set(frame.subarray(fieldPixels)).size,
      fieldSha256: replay.digest(raw.subarray(0, fieldPixels * 4)), terrainSha256,
      hudSha256: replay.digest(raw.subarray(fieldPixels * 4)),
      observedSite, observedCamera,
      ...(ink && { observedReticleVisible: showsReticle(frame, ink, observedSite, observedCamera) }),
      ...westPanEvidence,
    });
  };
  capture(0);
  for (const key of keys) replay.key("keydown", key);
  for (let i = 1; i <= pressed + released; ++i) {
    if (i === pressed + 1) for (const key of keys) replay.key("keyup", key);
    await replay.advanceFrame();
    capture(i);
  }
  const steps = [];
  for (const frame of frames) {
    if (!frame.observedReticleVisible || same(frame.observedSite, steps.at(-1)?.site)) continue;
    steps.push({ frame: frame.offset, site: frame.observedSite, camera: frame.observedCamera,
      interval: steps.length ? frame.offset - steps.at(-1).frame : null });
  }
  return {
    name, keys, pressed, released, uniformFieldFrames: frames.filter(frame => frame.fieldColours === 1).map(frame => frame.offset),
    firstDestinationFrame: frames.find(frame => frame.destinationVisible)?.offset ?? null,
    firstDestinationReadbackFrame: frames.find(frame => frame.destinationReadback)?.offset ?? null,
    firstResponseFrame: frames.find(frame => frame.destinationVisible || frame.directionCueVisible)?.offset ?? null,
    steps, frames,
  };
}

async function runMotion(replay) {
  await enterMine(replay);
  await selectZoom(replay);
  const entry = await observe(replay, "surface zoom entry", ["z"], 4, 38);
  assert.equal(replay.current().display.zoom.scale, 3);
  await move(replay, "x", 4);
  await move(replay, "y", 6);
  const from = camera(replay.current());
  const destination = { site: [4, 7], camera: [from[0], Math.max(from[1], 8 * cell - fieldHeight)] };
  assert(!same(from, destination.camera), "single-cell route must scroll the field");
  const ink = reticleInk(replay);
  const single = await observe(replay, "west surface single-cell Down", ["ArrowDown"], 6, 36, ink, destination);
  assert.deepEqual(site(replay.current()), destination.site);
  assert.deepEqual(camera(replay.current()), destination.camera);
  await move(replay, "y", 1);
  await move(replay, "y", 6);
  assert.deepEqual(camera(replay.current()), from, "restore the same west-surface pan threshold for the diagonal");
  const forward = await observe(replay, "hold down and right", ["ArrowDown", "ArrowRight"], 54, 14, ink);
  const reverse = await observe(replay, "hold up and left", ["ArrowUp", "ArrowLeft"], 54, 14, ink);
  assert(single.frames[0].observedReticleVisible && single.firstDestinationFrame !== null &&
    single.frames.at(-1).destinationReadback);
  assert(forward.steps.length > 2 && reverse.steps.length > 2, "held direction drew too few complete reticle steps");
  assert(forward.steps.at(-1).site.every((after, i) => after > forward.steps[0].site[i]));
  assert(reverse.steps.at(-1).site.every((after, i) => after < reverse.steps[0].site[i]));
  const pans = [single, forward, reverse];
  const continuousField = pans.every(trial => !trial.uniformFieldFrames.length &&
    trial.frames.every(frame => frame.hudColours > 1 && frame.scale === 3));
  const overlappingTerrain = single.frames.slice(1, single.firstDestinationFrame + 1)
    .every(frame => frame.overlap.field >= 0.80 && frame.overlap.subsurface >= 0.90);
  const withinBudget = (frame, budget) => frame !== null && frame <= budget;
  const timingPass = withinBudget(single.firstResponseFrame, responseBudget) && withinBudget(single.firstDestinationFrame, panBudget);
  assert.equal(replay.memoryWrites(), 0);
  return { pass: continuousField && overlappingTerrain && timingPass, continuousField, overlappingTerrain,
    timingPass, responseBudget, panBudget,
    destination, motion: pans, deliberateZoomEntry: entry, memoryWrites: replay.memoryWrites() };
}

async function runSurfaceMarkers(replay, stepped) {
  await enterMine(replay);
  if (stepped) {
    await replay.until(() => replay.tracked()?.step.state === "held", "hold the first handoff");
    replay.click("resume-live");
  }
  await move(replay, "x", 15);
  await selectZoom(replay);
  await tap(replay, "z", ({ display }) => display.zoom.scale === 3, "show the 3× crane and truck");
  const marker = id => replay.document.querySelector(`[data-holder=${id}]`);
  const stages = [];
  if (stepped) {
    replay.click("step-mode");
    await replay.until(() => replay.tracked()?.step.state === "held", "hold the surface view");
  }
  for (const [id, worldX, tag] of [["crane", 15, 29], ["truck", 16, 32]]) {
    if (stepped) {
      for (let i = 0; i < 12 && replay.tracked().step.edge?.to !== id; ++i) {
        replay.click("next-handoff");
        await replay.until(() => replay.tracked()?.step.state === "held", `wait for ${id} handoff`, 3500);
      }
      assert.equal(replay.tracked().step.edge?.to, id);
    }
    const sample = await replay.until(() => marker(id)?.dataset.presentation === "sprite",
      `render the 3× marker on the ${id}`, stepped ? 20 : 3500);
    const { x, y, spriteSlot } = marker(id).dataset;
    const [screenX, screenY, slot] = [x, y, spriteSlot].map(Number);
    const entry = sample.display.sprites.find(sprite => sprite.slot === slot);
    assert.deepEqual([entry.x, entry.y, entry.role], [screenX, screenY, tag]);
    const oam = replay.frameOam.get(sample.ticks).slice(slot * 4, slot * 4 + 4);
    assert.deepEqual(oam.slice(0, 3), [screenY + 16, screenX + 8, entry.tile]);
    assert.equal(sample.display.zoom.scale, 3);
    const [cameraX, cameraY] = camera(sample);
    assert.deepEqual([Math.floor((screenX + cameraX + 4) / cell), Math.floor((screenY + cameraY + 4) / cell)], [worldX, 4]);
    assert.equal(sample.mine.tick, replay.tracked().tick);
    stages.push({ id, world: [worldX, 4], screen: [screenX, screenY], slot, oam, frame: sample.frame,
      tick: sample.mine.tick, canvasSha256: replay.digest(canvas(replay).framebuffer) });
  }
  assert.equal(replay.memoryWrites(), 0);
  return { mode: stepped ? "stepped" : "live", stages, memoryWrites: replay.memoryWrites() };
}

const preview = await launchPreview(zoomReplay);
try {
  const result = await withReplay(preview.url, async replay => ({
    romSha256: replay.boot.rom_sha256, noiSha256: replay.boot.noi_sha256, modelSha256: replay.boot.model_sha256,
    nativeReplaySha256: replay.boot.replay_sha256,
    runtime: "Binjgb WebAssembly with the shipped preview, DOM and LCD-period RAF shims",
    assets: { ...replay.hashes, "mine/assets/zoom/interface.json": replay.digest(readFileSync(reticleArt)),
      "mine/tests/preview/zoom-field-replay.mjs": replay.digest(readFileSync(new URL(import.meta.url))) },
    ...await runMotion(replay),
  }), { inputs: zoomReplay });
  result.surfaceMarkers = [];
  for (const stepped of [false, true]) {
    const url = new URL(stepped ? "?step=1" : "", preview.url).href;
    result.surfaceMarkers.push(await withReplay(url, replay => runSurfaceMarkers(replay, stepped),
      { inputs: zoomReplay, captureOam: true }));
  }
  console.log(JSON.stringify(result, null, 2));
  if (!result.pass) process.exitCode = 1;
} finally {
  await preview.close();
}
