import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { writeFileSync } from "node:fs";
import { launchPreview, withReplay, zoomReplay } from "../../../mine/tests/preview/live-replay.mjs";

const baseline = "18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1";
const fieldBytes = 160 * 128 * 4;

function paletteSize(bytes) {
  const pixels = new Uint32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4);
  return new Set(pixels).size;
}

async function observe(replay, name, key, pressed) {
  const frames = [];
  const canvas = replay.document.getElementById("mainCanvas");
  const start = replay.emulator.ticks;
  replay.key("keydown", key);
  for (let i = 1; i <= 42; i++) {
    if (i === pressed + 1) replay.key("keyup", key);
    await replay.advanceFrame();
    const bytes = canvas.framebuffer;
    assert.equal(bytes.length, 160 * 144 * 4);
    const sample = replay.current();
    frames.push({
      frame: i, elapsedClocks: replay.emulator.ticks - start,
      fieldColours: paletteSize(bytes.subarray(0, fieldBytes)),
      gaugeColours: paletteSize(bytes.subarray(fieldBytes)),
      observedSite: [sample.ui.x, sample.ui.y], observedTick: sample.mine.tick,
      observedCamera: [sample.display.zoom.cameraX, sample.display.zoom.cameraY],
    });
  }
  const runs = [];
  for (const row of frames.filter(row => row.fieldColours === 1 && row.gaugeColours > 1)) {
    if (runs.at(-1)?.last === row.frame - 1) runs.at(-1).last = row.frame;
    else runs.push({ first: row.frame, last: row.frame });
  }
  return { name, key, pressed, runs, frames };
}

const { values } = parseArgs({ options: { out: { type: "string" } } });
const server = await launchPreview(zoomReplay);
try {
  const result = await withReplay(server.url, async replay => {
    assert.equal(replay.boot.rom_sha256, baseline);
    const tap = (key, condition, label) => replay.tap(key, condition, label, 90);
    await tap("z", sample => sample.ui.mode === 1, "start a fresh mine");
    await tap("Shift", sample => sample.ui.interaction === 9, "open the Mine Office");
    await tap("ArrowUp", sample => sample.ui.selection === 2, "select Surface");
    await tap("ArrowDown", sample => sample.ui.selection === 3, "select Zoom");
    const entry = await observe(replay, "surface zoom entry", "z", 4);
    assert.equal(replay.current().display.zoom.scale, 3);
    const moveTo = async (axis, end, key, increment) => {
      while (replay.current().ui[axis] !== end) {
        const next = replay.current().ui[axis] + increment;
        await tap(key, sample => sample.ui[axis] === next, `move ${axis} to ${next}`);
      }
    };
    await moveTo("x", 4, "ArrowLeft", -1);
    await moveTo("y", 6, "ArrowDown", 1);
    const down = await observe(replay, "west surface single step (4,6) to (4,7)", "ArrowDown", 6);
    assert.deepEqual([replay.current().ui.x, replay.current().ui.y], [4, 7]);
    assert.equal(replay.memoryWrites(), 0);
    return {
      rom: replay.boot.rom_sha256, symbols: replay.boot.noi_sha256, runtime: "Binjgb WebAssembly",
      method: "One emulated LCD period per RAF in the shipped keyboard/preview host fixture. Counts describe the published canvas excluding the two HUD rows.",
      writes: replay.memoryWrites(), trials: [entry, down],
    };
  }, { inputs: zoomReplay });
  writeFileSync(values.out ?? fileURLToPath(new URL("./field.json", import.meta.url)), JSON.stringify(result, null, 2) + "\n");
  console.log(result.trials.map(({ name, runs }) => ({ name, runs: JSON.stringify(runs) })));
} finally {
  await server.close();
}
