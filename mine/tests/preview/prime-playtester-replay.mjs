import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { fieldGuideReplay, launchPreview, panelReplay, withReplay } from "./live-replay.mjs";

const project = fileURLToPath(new URL("../../..", import.meta.url));
const enrichment = "acceptance/mine-enrichment";

function replayInputs() {
  if (process.env.MINE_PREVIEW_REPLAY_ACCEPTANCE) return fieldGuideReplay;
  const digest = createHash("sha256").update(readFileSync(resolve(project, fieldGuideReplay.rom))).digest("hex");
  for (const acceptance of [fieldGuideReplay.acceptance, enrichment, panelReplay.acceptance]) {
    const path = resolve(project, acceptance, "integration/native-replay.json");
    if (existsSync(path) && JSON.parse(readFileSync(path, "utf8")).rom.sha256 === digest) {
      return { ...fieldGuideReplay, acceptance };
    }
  }
  return fieldGuideReplay;
}

test("the playtester runs three distinct shifts through the shipped keyboard handler", async context => {
  const inputs = replayInputs();
  const preview = await launchPreview(inputs);
  try {
    await withReplay(preview.url, async replay => {
      const { boot, document, click, advanceFrame, current, memoryWrites } = replay;
      const toggle = document.getElementById("prime-playtester-toggle");
      const log = document.getElementById("prime-playtester-log");
      const observed = phrase => log.children.some(row => row.textContent.includes(phrase));
      const failures = () => log.children.filter(row => /^(Stopped|Mismatch)/.test(row.textContent));
      const enriched = boot.schema_version === 3;
      const finalCheckpoint = enriched ? "East depth 10 opened first" : "The cart chose depth 24";

      click("prime-playtester-toggle");
      for (let frame = 0; frame < 20000; ++frame) {
        await advanceFrame();
        if (failures().length || (observed("51A8 → 51A7") && observed(finalCheckpoint))) break;
      }

      assert.deepEqual(failures().map(row => row.textContent), []);
      const expected = [
        "Lift Info held the shift clock",
        "Right and Left switched pages",
        "Sold six units for $30",
        "51A7 → 51A7",
        "51A7 → 51A8",
        "51A8 → 51A7",
      ];
      const routeChecks = enriched ? [
        "A second Rail shared the drill pad",
        "Lift freed its cart slot",
        "failed the roof guard and charged $0",
        "East depth 10 opened first",
        "Cart crossed in three ticks after research",
      ] : [
        "The $31 route has a connected drill",
        "Cart and lift moved six east ore",
        "Haulage unlocked Fast Cart for $18",
        "A live wave damaged the drill",
        "Repair restored 12 HP",
        "The cart chose depth 20",
        "The cart chose depth 24",
      ];
      for (const phrase of [...expected, ...routeChecks]) assert(observed(phrase), `Missing observation: ${phrase}`);
      if (boot.has_field_guide) assert(observed("The field guide held the shift clock and cash"));
      assert.equal(log.children.filter(row => row.textContent.includes("Depth 63 and camera offset 48 clamped")).length, 2);
      assert.equal(current().ui.session, 4);
      assert.equal(toggle.textContent, "Take control");
      click("prime-playtester-toggle");
      await advanceFrame();
      assert.equal(toggle.textContent, "Start playtester");
      assert.equal(memoryWrites(), 0);
      context.diagnostic(JSON.stringify({
        result: "pass", romSha256: boot.rom_sha256, noiSha256: boot.noi_sha256,
        modelSha256: boot.model_sha256, nativeReplaySha256: boot.replay_sha256, memoryWrites: memoryWrites(),
        completedRoutes: 3, session: current().ui.session, fieldGuide: boot.has_field_guide,
        checkpoints: [...log.children].reverse().slice(-48).map(row => row.textContent),
      }));
    }, { inputs });
  } finally {
    await preview.close();
  }
});
