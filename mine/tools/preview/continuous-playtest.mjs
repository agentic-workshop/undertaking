import { createHash } from "node:crypto";
import { readFile, mkdir, rename, unlink, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { parseArgs } from "node:util";
import { acceptanceForDigest, launchPreview, withReplay } from "../../tests/preview/live-replay.mjs";

const { values } = parseArgs({ options: {
  rom: { type: "string", default: "mine/build/ono-sendai-mine.gbc" },
  "acceptance-dir": { type: "string" },
  "expected-sha256": { type: "string" },
  journal: { type: "string", default: "mine/build/playtest/continuous.json" },
  cycles: { type: "string" },
  stop: { type: "boolean" },
} });
const journal = resolve(values.journal);
const pidPath = `${journal}.pid`;
const stopPath = `${journal}.stop`;
if (values.stop) {
  const [pidText, state] = await Promise.all([readFile(pidPath, "utf8"), readFile(journal, "utf8")]);
  const pid = Number(pidText.trim());
  if (!Number.isSafeInteger(pid) || pid <= 1 || JSON.parse(state).pid !== pid) {
    throw new Error("The playtest journal and PID file do not agree.");
  }
  await writeFile(stopPath, `${pid}\n`, { mode: 0o600 });
  process.exit(0);
}

const expected = values["expected-sha256"];
const maxCycles = values.cycles == null ? Infinity : Number(values.cycles);
if (!/^[0-9a-f]{64}$/.test(expected ?? "") ||
    (values.cycles != null && (!Number.isSafeInteger(maxCycles) || maxCycles < 1))) {
  throw new Error("Supply --expected-sha256 with the accepted cartridge digest and, optionally, --cycles with a positive count.");
}

const inputs = { rom: resolve(values.rom), acceptance: resolve(values["acceptance-dir"] ?? acceptanceForDigest(expected)) };
const stagedJournal = `${journal}.${process.pid}.tmp`;
const quit = new AbortController();
let events = [];
const framesPerBatch = 4;
const frameMilliseconds = 1000 * 70224 / 4194304;
const maxFramesPerCycle = 20000;
let cycles = 0;
let preview;

try {
  const previous = JSON.parse(await readFile(journal, "utf8"));
  if (previous.rom_sha256 === expected && Number.isSafeInteger(previous.cycles) && Array.isArray(previous.events)) {
    cycles = previous.cycles;
    events = previous.events.slice(-64);
  }
} catch (error) {
  if (error.code !== "ENOENT") throw error;
}

const lastCycle = cycles + maxCycles;

async function checkForStop() {
  try {
    const request = await readFile(stopPath, "utf8");
    if (request.trim() === String(process.pid)) quit.abort();
  } catch (error) {
    if (error.code !== "ENOENT") quit.abort(error);
  }
}

async function save(status, event) {
  if (event) {
    const previous = events.at(-1);
    if (previous?.cycle === event.cycle && previous.message === event.message) {
      previous.repeats = (previous.repeats ?? 1) + 1;
    } else {
      events.push(event);
      if (events.length > 64) events.shift();
    }
  }
  const data = { rom_sha256: expected, pid: process.pid, status, cycles, updated_at: new Date().toISOString(), events };
  await writeFile(stagedJournal, `${JSON.stringify(data, null, 2)}\n`, { mode: 0o600 });
  await rename(stagedJournal, journal);
}

async function playCycle(url, seen) {
  const cycle = cycles + 1;
  return withReplay(url, async ({ boot, document, click, advanceFrame, memoryWrites, snapshots, states, handoffs }) => {
    if (boot.rom_sha256 !== expected) throw new Error("The preview loaded a different cartridge.");
    const log = document.getElementById("prime-playtester-log");
    const toggle = document.getElementById("prime-playtester-toggle");
    click("prime-playtester-toggle");
    let elapsed = performance.now();
    let replaced = false;
    try {
      for (let frame = 0; frame < maxFramesPerCycle; frame += framesPerBatch) {
        quit.signal.throwIfAborted();
        for (let offset = 0; offset < framesPerBatch; ++offset) await advanceFrame();
        for (const history of [snapshots, states, handoffs]) {
          if (history.length > 96) history.splice(0, history.length - 96);
        }
        for (const row of [...log.children].reverse()) {
          const message = row.textContent;
          if (message.startsWith("Observed") && message.includes("51A8 → 51A7")) replaced = true;
          if (seen.has(message)) continue;
          seen.add(message);
          if (seen.size > 96) seen.delete(seen.values().next().value);
          await save("playing", { cycle, message });
        }
        if (replaced) break;
        if (toggle.textContent !== "Take control") {
          throw new Error(document.getElementById("prime-playtester-status").textContent);
        }
        const now = performance.now();
        elapsed = Math.max(elapsed + framesPerBatch * frameMilliseconds, now + 8);
        await sleep(elapsed - now, undefined, { signal: quit.signal });
      }
      if (!replaced || memoryWrites()) throw new Error("The cycle missed its seed replay or wrote to emulator memory.");
    } finally {
      if (toggle.textContent === "Take control") click("prime-playtester-toggle");
    }
  }, { inputs });
}

const hash = createHash("sha256").update(await readFile(inputs.rom)).digest("hex");
if (hash !== expected) throw new Error(`The cartridge at ${inputs.rom} is ${hash}, expected ${expected}.`);
await mkdir(dirname(journal), { recursive: true });
await writeFile(pidPath, `${process.pid}\n`, { flag: "wx", mode: 0o600 });
process.once("SIGINT", () => quit.abort());
process.once("SIGTERM", () => quit.abort());
const stopMonitor = setInterval(checkForStop, 500);
stopMonitor.unref();

try {
  await save("starting");
  preview = await launchPreview(inputs);
  let retryDelay = 5000;
  const seen = new Set(events.filter(event => event.cycle === cycles + 1).map(event => event.message));
  while (!quit.signal.aborted && cycles < lastCycle) {
    const starting = Date.now();
    try {
      await playCycle(preview.url, seen);
      cycles += 1;
      seen.clear();
      await save("between shifts");
      retryDelay = 5000;
      if (cycles < lastCycle) await sleep(1200, undefined, { signal: quit.signal });
    } catch (error) {
      if (quit.signal.aborted) break;
      await save("waiting to retry", { cycle: cycles + 1, message: `Recovery: ${error.message}` });
      if (Date.now() - starting > 60000) retryDelay = 5000;
      await sleep(retryDelay, undefined, { signal: quit.signal }).catch(error => {
        if (!quit.signal.aborted) throw error;
      });
      retryDelay = Math.min(retryDelay * 2, 30000);
    }
  }
} finally {
  clearInterval(stopMonitor);
  try {
    if (preview) await preview.close();
    await save(quit.signal.aborted ? "stopped" : cycles === lastCycle ? "completed" : "ended");
  } finally {
    await unlink(stopPath).catch(error => {
      if (error.code !== "ENOENT") throw error;
    });
    await unlink(pidPath);
  }
}
